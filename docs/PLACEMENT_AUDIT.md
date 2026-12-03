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

## Compare actual rendered depth with collision

Use `tools/placement_visual_depth.py` when a prop is seated against the
collider but appears buried or floating in the player view. Material
tessellation can move the opaque surface while leaving collision unchanged.
This tool captures native opaque depth and raycasts at each reconstructed
rendered point's world X/Z. It starts its own runtime at tick zero, does
not edit the world or step time, and retains the native capture, raw wire
and report. It requires a Vulkan host with single-sample scene products.

Author a diagnostic camera in a copy of the scene. Keep its view clear
of props, overhangs, characters and other foreground geometry at each
measured pixel. A straight-down camera centered on a chosen bearing
point with odd viewport dimensions puts the center pixel directly above
that point. Leave the tested terrain collider and render material active.

```json
{
  "format": "poima.placement-visual-depth-plan.v1",
  "camera": "00000000000000000000000000000001",
  "viewport": [401, 321],
  "support_entities": ["00000000000000000000000000000005"],
  "above_m": 0.35,
  "below_m": 0.7,
  "samples": [
    {
      "name": "bearing point",
      "pixel": [200, 160],
      "isolated_control": "Verified terrain alone at this pixel in the diagnostic view"
    }
  ]
}
```

```sh
python tools/placement_visual_depth.py PATH_TO_POIMA plan.json \
  --world NATIVE_WORLD_PATH --output NEW_DIRECTORY
```

From WSL with a Windows host, use a native Windows world path and add
`--windows-interop` for capture path translation. Use `--gpu` to select
the renderer adapter. A plan allows 1–64 distinct samples.

Pixels are zero-based `[x, y]` from the top-left of the captured viewport.
The tool unprojects the pixel center `(x + 0.5, y + 0.5)` using raw
device depth, the captured perspective lens and its world transform, with
local −Z forward and world +Y up. The report records the actual sampled
world point. Moving the surface can change sampled X/Z at an off-center
pixel, even with a fixed camera.

`visual_minus_collision_y_m` is positive when the opaque surface is
above the collider and negative when it is below. At the same verified
bearing X/Z, subtract this offset from the physical placement gap to
estimate the vertical visual gap. Sky and far-plane results, misses,
inside origins and wrong nearest colliders are inconclusive. The depth
product has no rendered entity ID. Supply `isolated_control` only for a
verified substrate-only pixel. Omit it for an ambiguous pixel, including
one with a visible prop in front of the substrate. The report retains the
raw depth and ray but leaves the attributed offset null in that case.

The result describes the selected pixels of this native capture. It does
not measure the complete footprint, recover a surface hidden by an
occluder, or infer relief from a source texture. Compare displaced and
flat material controls at the same center bearing point when diagnosing
material relief. Inspect the native draw diagnostics when the active
adapter or patch budget may have fallen back to the base mesh.

The focused native fixture is
`python tests/placement_visual_depth_contract.py PATH_TO_POIMA --output NEW_DIRECTORY`.

On Windows 0.0.523, two 401×321 AMD Vulkan captures of the same sloped
cooked tile measured less than 0.001 mm of baseline offset at the two
isolated pixels. With 80 mm material relief, they measured 79.999 mm at
the center and 80.002 mm off-center. The center collider hit stayed at
the same world point. A render-only box, an unexpected nearer collider
and a sky pixel all returned inconclusive in both captures.

## Select rendered witnesses from prop bearings

First generate a physical plan with
[`plan-flat-base` or `plan-near-base`](GROUND_PLACEMENTS.md#generate-witness-points-from-a-flat-base)
and run the headless placement audit. This uses cooked prop vertices and
native bearing rays. Then provide the audit and a visual-depth report
from a diagnostic copy with the prop removed from view. Keep the support
collider and the rendered terrain configuration being evaluated. The
first report for that camera can be a calibration capture with a sky
pixel. The checker uses the reported camera and viewport to suggest
terrain pixels from the bearing rays.

```sh
python tools/placement_bearing_review.py physical-audit.json substrate-depth/visual-depth.json \
  --output bearing-review.json
```

Both reports must have the same world ID. By default the checker also
requires matching recorded ticks, authored, material and structure
revisions, and content hashes. A diagnostic copy with a prop hidden or
material changed will usually have a different recorded state. To compare
it deliberately, add `--reference-comparison`. The result labels that
comparison hypothetical and records both states and executable hashes.
Even when the recorded state matches, every gap is relative to the
supplied rendered reference. Independently maintained copies can differ,
and matching identifiers and revisions do not certify shared material
state.

The output's `suggested_plan` can be used for a subsequent visual-depth
capture. Inspect the isolated camera view and declare substrate-only
pixels with `isolated_control` before attributing a result. Suggested
pixels are projections of native collider hits. Under perspective, relief
and pixel rounding can cause a suggested pixel to sample a different
world X/Z. If needed, center an overhead diagnostic camera at a selected
bearing footprint and use an odd viewport. The checker compares up to 64
bearing witnesses per invocation.

The comparison reports `visual_gap_m` when an isolated depth sample is
within 0.01 mm horizontally of the bearing point and both rays agree on
collider ID, surface tag, height within 0.1 mm, and normal within a vector
distance of 0.001. The gap is prop bearing height minus rendered height and
uses the original audit's clearance and embed tolerances. Unsupported or
unmatched bearings remain inconclusive in the report. Results apply to
individual witnesses, with no whole-prop verdict or extrapolation across
the footprint. Preserve matching support geometry in the diagnostic copy.
The agreement checks establish local correspondence and do not identify
rendered entities.

On a sloped cooked tile, Linux 0.0.599 audited four automatic bearing
points from an imported solid slab at three heights. The independently
retained Windows 0.0.523 AMD terrain references supplied one coincident
rendered point per audit. The other three points remained inconclusive
for rendering.

| Slab height relative to collider | Matched visual gap, undisplaced | Matched visual gap, 80 mm relief |
|---|---:|---:|
| Seated | 0 mm, supported | −80 mm, embedded |
| Raised 80 mm | +80 mm, clearance | 0 mm, supported |
| Raised 160 mm | +160 mm, clearance | +80 mm, clearance |

To repeat, run `tests/placement_bearing_review_contract.py` with the
terrain world and both visual-depth reports from the preceding fixture.
It authors the slab into its own copy and retains the original reports
and native ray readbacks.
