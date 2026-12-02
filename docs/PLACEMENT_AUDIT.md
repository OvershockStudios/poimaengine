# Audit prop contact with a support surface

<!-- SPDX-License-Identifier: Apache-2.0 -->

Use `tools/placement_audit.py` to check selected rocks, paving and other
static dressing against the collision surface at a fixed simulation tick.
The tool transforms chosen points from each prop's entity-local coordinates
to world coordinates and runs a downward native collider ray at each point.
It reports signed vertical distances and retains the original query fields
and hit details. The tool does not change authored entities or step time.

## Choose contact points and surfaces

Start with the prop's intended support policy. For an irregular rock, pick
points on the intended bearing patches. For a slab, pick several points along
the lower face, including downhill and uphill edges. For imported models,
use the actual primitive entity and express the selected mesh coordinates in
that entity's local space. A bounding-box corner or an entity origin can be
empty space and should be used only when it lies on the intended surface.

Supply the IDs of the colliders intended to provide support. For terrain,
identify the applicable [cooked tile entities](TERRAIN.md#author-terrain-in-a-world)
and check that the rendered and collider components bind the intended tile
asset and primitive. A collision-only proxy can be a valid contact surface
for gameplay. Its measured height cannot establish that a rendered substrate
sits at that height. Recheck the player view if the concern is visual.

Use these placement policies:

| Policy | Required witness points |
| --- | --- |
| `grounded` | At least two contact points with distinct world footprints. |
| `overhang` | At least one contact point and a separate overhang sample. |
| `spanning` | At least two contact points with distinct world footprints and a separate overhang sample. Give each pier sample its own support IDs when pier identity matters. |

Each target can also include `exposure` samples. For example, pair a lower-edge
contact point with a top-edge exposure point at the same footprint. The lower
edge can be embedded while the top edge stands well above the terrain.
Exposure is a measured signed distance with no pass threshold.

## Run a headless audit

Create a plan like this example. Replace the entity IDs and point coordinates
with the intended placements.

```json
{
  "format": "poima.placement-audit-plan.v1",
  "targets": [{
    "entity": "00000000000000000000000000000010",
    "policy": "grounded",
    "support_entities": ["00000000000000000000000000000001"],
    "samples": [
      {
        "name": "downhill edge",
        "role": "contact",
        "local": [-0.4, -0.25, 0.0],
        "above_m": 0.25,
        "below_m": 0.6,
        "max_clearance_m": 0.025,
        "max_embed_m": 0.025,
        "min_up_normal": 0.7
      },
      {
        "name": "uphill edge",
        "role": "contact",
        "local": [0.4, -0.25, 0.0],
        "above_m": 0.25,
        "below_m": 0.6,
        "max_clearance_m": 0.025,
        "max_embed_m": 0.025,
        "min_up_normal": 0.7
      }
    ]
  }]
}
```

Use Python 3.11 or later and a native Poima CLI exposing
[`runtime.surface.raycast`](PHYSICS_INTERACTIONS.md#name-a-collision-surface).
The world path follows the executable's native path syntax. The CLI starts
and stops its own runtime at tick zero.

```bash
python tools/placement_audit.py PATH_TO_POIMA plan.json \
  --world PATH_TO_WORLD --output audit.json --trace-directory audit-wire
```

Use `--endpoint ENDPOINT --session SESSION_ID --tick TICK` in place of
`--world` to attach to an existing shared headless host. Hold the runtime at
the given tick while auditing. The tool guards entity reads by tick and
structure revision, guards raycasts by tick, and checks session, content,
revision and control identity before and after. Reported transforms belong
to the live runtime, including when it reports a stale authored source.
A stale guard or changed observation identity fails the audit without
publishing a result. This is a bounded series of reads, so keep an attached
owner settled during collection. Closing the audit client detaches it from
the shared host. `--output` and the optional trace directory must be new paths.

A plan may have 1–64 targets and 2–32 samples per target. Each sample can
narrow the target's `support_entities` list by declaring its own nonempty
subset. The list applies to the **nearest** native hit. If a different
collider intervenes, the sample is unknown and identifies that collider.
The ray ignores the target's own collider automatically. Add its collider
children or separate proxy IDs explicitly to `ignore_entities` if they are
part of the same prop. Each target may name up to 127 additional ignored
IDs. An ignored ID cannot be an intended support. Do not exclude unrelated
obstructions merely to obtain a desired result.

## Interpret a result

The signed gap is the point's world height minus the accepted hit height.
For contact samples, a positive gap above `max_clearance_m` reports
`clearance`. A negative gap below `-max_embed_m` reports `embedded`.
Values inside those limits report `supported`. Choose tolerances in meters
for the scale and authoring intent. `above_m` and `below_m` define the
upward and downward search distances from the selected point and must
exceed their respective contact tolerances. `min_up_normal` is the smallest
accepted Y component of the native hit normal.

| Observation | Interpretation |
| --- | --- |
| No collider within the ray | A contact point is unknown. An overhang sample reports `open_within_search`. |
| Ray starts inside a solid collider | Unknown. Increase the upward search only if doing so still isolates the intended substrate. |
| Nearest collider is outside the allowed IDs or the normal is too shallow | Unknown. Inspect the original native hit. Mesh hits use winding normals. |
| Accepted hit beneath an overhang | `allowed_clearance` when the signed gap exceeds `max_clearance_m`, otherwise `unexpected_contact`. In this role the threshold defines the clearance to exceed. |
| Accepted hit beneath an exposure point | `measured`. Compare the gap with the intended edge treatment and observed view. |

The target status summarizes required contact and overhang samples. It
reports `mixed_defect` when measured clearance and embedding coexist, or
when an overhang contact accompanies another measured defect. A measured
defect is retained even when some samples are unknown. An unknown result
blocks a supported summary. Exposure rows do not affect the target status.
A successful process exit means the tool wrote a report, regardless of
whether the report found placement issues.

These measurements apply to the selected rays and search distances. They
cannot establish footprint-wide support, volumetric penetration, stability
under physics, collision/render parity, or whether a gap exists beyond the
query interval. Move or add samples to investigate an isolated result.
Retain the plan, report and optional original wire log so the corrected
placement can be checked at its new revision.

For supported static props that need a small vertical correction, use the
[reviewed grounding workflow](GROUND_PLACEMENTS.md).

Run the original fixture with a supporting CLI using
`python tests/placement_audit_contract.py PATH_TO_POIMA --output NEW_DIRECTORY`.
It checks a rotated and nonuniformly scaled prop, clearance, burial, exposed
height, a blocked nearest hit, the underside of a span, a sloped cooked
terrain collider, and stale-tick rejection through the shared host.
