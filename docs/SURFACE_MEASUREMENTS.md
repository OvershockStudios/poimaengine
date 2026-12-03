# Measure hand-to-item surface gaps

<!-- SPDX-License-Identifier: Apache-2.0 -->

Use `runtime.surface.measure` to check a chosen point on a rigid or skinned mesh
against the nearest point on an item mesh. The engine uses the committed joint
transforms and the drawable's skin palette at one guarded tick. It samples the
same indexed geometry used for drawing without opening a window.

Use this check alongside [grip frame comparisons](POSE_FRAME_COMPARISON.md).
Frame comparisons measure bones and authored offsets. Surface measurement
includes the vertex deformation from the actual skin weights.

## Select a surface point

Find the live drawable entity, such as the `SkinnedMesh` child of an instantiated
rig node. Select a source by cooked vertex index or by cooked triangle ordinal
and three barycentric weights in index order. Each weight is in 0–1 and the sum
must be within 1e-8 of one. Ordinals start at zero and refer to the cooked model
hash. Import can rewrite the original mesh's vertex indices.

Find the drawable's cooked model hash and primitive in its `SkinnedMesh` or
`StaticMesh` component. Call `asset.mesh.triangles` with `asset` and
`primitive` to enumerate the triangle ordinals and their three vertex indices
in winding order. Pass `offset` and `limit` to page up to 64 rows. Join
the resulting indices with the vertex positions and skin weights from
[`asset.animation.sample`](ANIMATION_ASSETS.md#import-and-inspect). This keeps
surface selections tied to the model identity.

Select the target drawable and, optionally, a list of its triangle ordinals.
Use a handle-only triangle selection when the blade or guard shares the same
drawable. Omitting the list checks the entire target. Up to 32 pairs and
32,768 target triangle checks fit in one request, including repeated searches.
Each explicit target list permits 1–4,096 distinct ordinals. For exact distance
ties the lowest ordinal wins, independent of request order.
`triangle_checks` reports the total number of target triangles examined.

```json
{
  "session_id": "10000000000000000000000000000001",
  "tick": 42,
  "structure_revision": 1,
  "pairs": [{
    "source": {
      "entity": "a0000000000000000000000000000012",
      "triangle": 7,
      "barycentric": [0.4, 0.3, 0.3]
    },
    "target": {
      "entity": "b0000000000000000000000000000012",
      "triangles": [12, 13, 14, 15]
    },
    "distance_limit_m": 0.006
  }]
}
```

Use the current session, tick and live entity IDs in the method parameters.
If a drawable was spawned or replaced, include the structure revision from the
same observation. Targets can be rigid or skinned indexed drawables. A mesh
component with `visible:false` or an implicit render box rejects. Source and target
can share a drawable. Supply disjoint triangle regions when measuring one part
of a mesh against another.

## Interpret the measurement

Use [sampled attachment guards](ITEM_ATTACHMENTS.md#require-contact-at-sampled-points)
to require these distances during a handoff. A guard measures the proposed
batch pose before the transfer takes effect.

Each row reports the sampled world-space source point and the closest target
point with its triangle ordinal and barycentric coordinates. `world_delta_m`
points from target to source. `distance_m` is its length. The optional
`within_distance_limit` result compares that length with an inclusive limit in
0–1e9 metres. Omit the limit if you only need a measurement.

Triangle normals follow winding in world space. `normal_offset_m` is the signed
projection of the separation onto the target normal. An open or inconsistently
wound surface can have either sign. An inside/outside classification requires
additional geometry information. `normal_alignment` is the dot product of the
two triangle normals. It returns null for a vertex source or when either triangle
has no reliable normal. Collapsed triangles can still supply an edge or point
witness. They report a null normal and target normal offset when selected.

The read uses committed geometry before camera-specific foreground offsets,
clearance and presentation interpolation. Inspect matching native player and
side views for visible grip quality. Material alpha and rasterization can
change which parts of a sampled triangle are visible. This method measures a
selected point against the selected surface. Whole-hand intersection and
automatic contact corrections require separate checks.

Unknown entities return `-32004`. Malformed selectors, unavailable drawable
geometry and exceeded work limits return `-32602`. A stale tick or structure
revision returns `-32009`. A missing or mismatched session returns `-32030`.
Simulation-disabled builds return `-32003`. World coordinates outside ±1e12
or unevaluable skin transforms return `-32040`. Inspection leaves the committed
tick and saves alone. This method is outside runtime-game-session v1.

## Run the analytic fixture

```sh
python3 tests/runtime_surface_measure.py --binary build/linux-game/poima \
  --output build/surface-measure-check
```

On Windows use the native executable. From WSL add `--windows-interop`.
The fixture covers posed vertices, edge projection, collapsed faces, topology
and tick guards, target selection bounds and complete save equality around reads.

## Track sampled pads through a grip

The [grip review tool](PLAYBOOKS.md#review-a-grip-through-an-interrupted-action)
can add per-pad analysis with `--pads PROFILE.json`. Capture its existing
paired `runtime.observe` and `runtime.surface.measure` logs at consecutive
committed ticks. Use a stable vertex or barycentric sample for each hand
pad and restrict its target query to the corresponding item triangles.
Use a rigid unscaled item frame. The profile indexes the matched probes
in their logged order, starting at zero.

```json
{
  "pads": [{
    "name": "index pad",
    "probe": 0,
    "outward_normal": [0, 1, 0],
    "phases": [
      {"first": 12, "last": 20, "state": "planted"},
      {"first": 21, "last": 24, "state": "sliding"},
      {"first": 25, "last": 26, "state": "free"}
    ]
  }]
}
```

All ranges are inclusive. Each pad's declared phases cover the entire
requested interval without gaps. Calibrate the unit normal in the item's
local frame on an outward-wound surface. Use a small continuous patch so
its returned normals stay in the same hemisphere. Replace the example
normal, ticks and probe index with those from the reviewed rig.

The report gives signed local gap, unsigned distance, normal alignment
when available, and changes in gap and contact at each tick. Each planted
interval uses its first measured hand point as the local drift reference.
The tool separates displacement along the authored normal from displacement
in its tangent plane and reports the accumulated tangential travel.
Sliding and free phases still show gap and contact changes. The reported
contact sample counts use the existing `--contact-mm` distance threshold.
Normal alignment can be unavailable for an authored vertex sample. Signed
gap is unavailable when the selected target triangle has no usable normal.

These sparse measurements establish local geometric witnesses. They cannot
estimate whole-hand penetration, contact area, force or the final
viewmodel composition. Confirm visible contact in matched native footage.

## Classify a sampled contact patch

Use the same paired logs with the grip review tool's `--patches PROFILE.json`
option. Include several stable vertex or barycentric probes across each
region of the hand that should support the item. Separate the heel of the
palm from the fingers. Avoid counting duplicate seam vertices as independent
samples. Each probe needs an explicit target triangle selection for the
intended face.

```json
{
  "penetration_mm": 1,
  "patches": [
    {"name": "index pad", "probes": [0, 1, 2], "outward_normal": [0, 0, 1]},
    {"name": "palm", "probes": [3, 4], "outward_normal": [0, 0, 1]}
  ]
}
```

Probe numbers are zero-based in the matched request order for the chosen
hand and item drawables. Assign each probe to at most one patch. Calibrate
each outward unit direction in the item's orthogonal local axes. A patch
should span one coherent surface. For opposite sides of a handle, supply
separate patches with their corresponding directions. The same workflow
works with a player viewmodel or a third-person camera.

```sh
python3 scripts/review_grip_motion.py requests.jsonl responses.jsonl \
  --session "$SESSION" --camera "$CAMERA" --hand "$WRIST" \
  --item "$HANDLE_DRAWABLE" --finger-drawable "$SKIN" \
  --first 12 --last 24 --contact-mm 3 --patches patches.json
```

The tool checks the pairing of the committed tick, revision and selectors.
It confirms the chosen triangle and recomputes the logged distance and
signed gap from the returned points and normal. Each patch row gives its
classification, per-class counts, and the distances for every sample.

- `contact` means the radial distance is within `--contact-mm` and the
  negative signed offset is within the authored penetration tolerance.
- `separation` means the distance exceeds the contact limit without
  meeting the penetration rule. Tangential distance beyond the contact
  limit is separation even for a negative signed offset.
- `penetration` means the sample lies farther behind the authored face
  than the tolerance while its tangential gap stays within the contact
  limit.
- `invalid` means the selected triangle has no usable normal, or its
  normal is outside the expected outward hemisphere. Contradictory
  measurement fields reject the input.

Both distance and penetration thresholds are inclusive on the contact side.
A patch is invalid if any of its samples is invalid. Otherwise it reports
penetration if any sample penetrates, contact if all samples meet the contact
limits, `partial_contact` if some samples meet them, and separation if none
do. This leaves the individual observations available when a patch contains
mixed samples.

The original-geometry fixture exercises these categories using actual native
JSON-RPC, including a closest point beyond a target edge and a collapsed
target triangle.

```sh
python3 tests/grip_patch_review_native.py --binary build/linux-game/poima \
  --output build/grip-patch-check
```

The synthetic skinned strip checks the classification and its invalid
cases. On an imported rig, measure several distinct points across each
posed region and verify matched views through approach and interruption.
This tool measures finite samples against authored surfaces. Whole-hand
or self-intersection, contact area, forces, and visual plausibility need
separate checks.
