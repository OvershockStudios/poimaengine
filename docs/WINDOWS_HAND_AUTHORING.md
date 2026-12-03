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

The measurement profile, calibrated grip profile and planar recipe have
different schemas. Use the existing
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
The package inventory check covers the wrapper and dependencies through
`python3 tests/desktop_native_payload.py`.
