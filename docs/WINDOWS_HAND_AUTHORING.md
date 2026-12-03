# Measure and author imported hand poses on Windows

<!-- SPDX-License-Identifier: Apache-2.0 -->

The Windows Creator package includes `poima-hand.cmd` beside `poima.exe`.
Run it by absolute path from the agent's Windows shell. It uses the
package's Python and native engine, with no need to install Python, a .NET
SDK, or a compiler. Use a saved world containing the cooked model.
Close Creator or use a separate copy of the saved project before starting
the command, since it opens its own world service.

## Measure named finger chains

Put the model's cooked asset SHA-256 in a profile JSON file. Use exact node
names or indices from the model, ordered from the wrist toward the fingertip.
This example uses the imported rest pose as the reference and samples an
optional clip as the comparison. Omit `comparison` to measure one pose.

```json
{
  "asset": "<cooked model SHA-256>",
  "hands": {
    "right": {
      "wrist": "Wrist.R",
      "digits": {"index": ["Index1.R", "Index2.R", "Index3.R"]},
      "reference": {"time": 0},
      "comparison": {"clip": "Idle Right", "time": 0}
    }
  }
}
```

```powershell
& 'D:\Poima\poima-hand.cmd' measure --world 'D:\Project\world.json' --profile 'D:\Project\hand.json' --require-complete
```

The JSON report gives native local transforms, wrist-relative coordinates
and adjacent joint spans. Inspect any unresolved, ambiguous or
out-of-order joints. With `--require-complete`, a partial report is still
printed and the command exits with code 2. Joint measurements do not
measure the deformed finger-pad surface.

## Author a pose from a complete review

Pass the JSON report from `measure --require-complete` as `--review` and a
separate pose recipe as `--recipe`. Use the same saved world and cooked
model hash. The recipe selects one wrist by `side` and each joint by its
reviewed digit and one-based segment index. Choose the `reference` sample
or a recorded `comparison`. An optional adjustment gives a unit axis in
the joint's local frame and an angle from −90 to 90 degrees.

```json
{
  "asset": "<same cooked model SHA-256 as the review>",
  "side": "right",
  "name": "Index grip pose",
  "joints": [
    {"digit": "index", "segment": 1, "sample": "reference"},
    {
      "digit": "index",
      "segment": 2,
      "sample": "comparison",
      "adjustment": {"axis": [1, 0, 0], "degrees": 12}
    }
  ]
}
```

```powershell
$hand = 'D:\Poima\poima-hand.cmd'
$review = & $hand measure --world 'D:\Project\world.json' --profile 'D:\Project\hand.json' --require-complete
if ($LASTEXITCODE -ne 0) { throw 'The hand review did not complete.' }
[System.IO.File]::WriteAllText('D:\Project\hand-review.json', ($review -join "`n"))
& $hand pose --world 'D:\Project\world.json' --review 'D:\Project\hand-review.json' --recipe 'D:\Project\pose.json'
```

The command re-measures the imported model and requires the complete
report and wrist mapping to match. It rejects renamed or duplicate
selections, an unavailable sample, a mismatched asset, or a changed
report before cooking. It derives rotations from the fresh measurement,
then returns the new cooked model digest and clip index. Supplying
`compatible_clips` with base clip indices also returns a masked layer.
Apply the returned model and layer separately to update the scene.

## Probe a fingertip against a planar handle

Run `probe` with a fingertip profile naming the cooked skinned mesh,
wrist, distal joint, reference pose and sampled pose. Supply the outward
facing direction, minimum distal skin weight and patch depth. The
profile's handle is a finite rectangular face in model coordinates.
See the [fingertip probe profile](https://github.com/OvershockStudios/poimaengine/tree/main/examples/hand-grip#probe-a-fingertip-against-a-planar-handle)
for the exact fields.

```powershell
& 'D:\Poima\poima-hand.cmd' probe --world 'D:\Project\world.json' --profile 'D:\Project\fingertip.json'
```

The JSON report keeps the reference patch's cooked face ordinals fixed
across poses. It reports signed gaps for points projected inside the
handle face and counts missed projections as `outside_face`. An
`outside_face` sample remains in the report and carries no signed gap.
Use this report to review the selected patch and its coverage before
running committed runtime surface measurements.

## Review wrist and finger limits against neutral

Set the saved AnimationRig's clip, sample time and layers to the pose you
want to check. The review opens a fresh native session and reads the
committed pose at tick zero. Supply the rig entity ID, its cooked model
hash, the wrist and a list of wrist or descendant joints. The neutral
sample can be model rest or an explicit clip and time on the same asset.
Each joint limit uses radians. An optional XYZW `limit_frame` gives the
calibrated local limit axes. See the
[neutral-relative review profile](https://github.com/OvershockStudios/poimaengine/tree/main/examples/hand-grip#review-wrist-and-finger-limits-against-neutral)
for a complete example.

```powershell
& 'D:\Poima\poima-hand.cmd' review --world 'D:\Project\world.json' --profile 'D:\Project\limits.json' --require-within
```

The command reports native limit status and the suggested correction for
each joint, with degree summaries for inspection. It leaves the authored
pose unchanged. With `--require-within`, an out-of-limit or indeterminate
result prints the JSON report and exits with code 2. Use `--ticks N` to
sample tick zero and then advance up to 240 fixed ticks. For example,
`--ticks 12` checks 13 committed poses and reports the first violation
and peak correction for each joint. The report covers sampled ticks.

## Stage a grip or fit a planar handle

`stage` takes an existing calibrated grip profile with explicit node
indices and local joint rotations. `fit` takes a planar handle recipe
with grip anchors, face planes and pad samples. Both cook a derived
model asset and print its identity and the layer to apply. Neither
replaces the source model or applies the layer to the scene.

```powershell
& 'D:\Poima\poima-hand.cmd' stage --world 'D:\Project\world.json' --profile 'D:\Project\grip.json'
& 'D:\Poima\poima-hand.cmd' fit --world 'D:\Project\world.json' --recipe 'D:\Project\handle.json'
```

The measurement profile, pose recipe, calibrated grip profile and planar
recipe have different schemas. Use the existing
[hand authoring examples](https://github.com/OvershockStudios/poimaengine/tree/main/examples/hand-grip)
for their fields and the native layer application steps.

## Qualification

The command was exercised on Windows with the authoring files overlaid
beside the native engine and bundled Python extracted from the 0.0.602
Windows package. The original 0.0.602 package predates these commands.
The host PATH contained only Windows system directories. The trial
ran outside the package directory, with no Python, .NET SDK or C++
compiler on PATH.

The complete bilateral report matched the retained named-joint
measurements. A profile with an unresolved name emitted the retained
partial report and exited with code 2 under `--require-complete`.
The saved world bytes were unchanged in both measurements. On a
separate original four-pad fixture, `fit` and `stage` each produced a
derived cooked model with the reported digest. These checks cover
command startup, imported joint inspection and derived asset authoring.
They do not measure rendered hand appearance.

The 0.0.602 native executable SHA-256 was
`9c94931ab4a65fb2dee3f0de874307be712d3945bbdd7e419ffc9aaadea0602e`.
The embedded Python executable SHA-256 was
`7c2fc2b303a4ee3cc14cc17b47bc6e8bca98c78792edd123b846a560da44b203`.
The same Windows overlay ran `pose` against a fresh measurement and
matched the direct writer's JSON, clip 22 and cooked model SHA-256
`6a0cc8d58aaa734fb247e01287a79c9456cee39f06f9ba6bfa2214420d9f9b90`.
Changing a rotation in the supplied review failed before a new asset
was written. The scene file remained byte-identical.

The 0.0.623 authoring files were also tested with the same 0.0.602
Windows engine and bundled Python. At tick zero, `review --require-within`
accepted all three joints and exited 0. With `--ticks 12` the same pose
reported a first finger violation at tick 4 and exited 2. Across 13
samples, it reported 34 within-limit and five outside-limit joint
observations. Its discrete fields matched the retained Linux report.
After excluding fresh session IDs, the largest numeric difference was
`5.33e-15`. The Windows `probe` report matched the retained native
report exactly, including one touching sample and eight outside-face
samples with null gaps, and exited 0. The saved world and cooked asset
hashes stayed unchanged in both fixtures.

The package inventory check covers the wrapper and dependencies through
`python3 tests/desktop_native_payload.py`.
