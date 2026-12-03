<!-- SPDX-License-Identifier: Apache-2.0 -->
# Ground existing static props

Use `tools/ground_placements.py` to propose and review small vertical
corrections to existing scene dressing. It uses the authored world and the
same contact points and native collider rays as the
[placement audit](PLACEMENT_AUDIT.md). Use
[foliage scatter](FOLIAGE_SCATTER.md) to plan new terrain instances from a pivot.

## Generate witness points from a flat base

Use `plan-flat-base` for an existing cooked rigid `StaticMesh` whose intended
bearing surface is its local minimum-Y plane. It reads the primitive bound to
the authored entity and uses the actual cooked vertex coordinates, including
any offset from the entity origin. Inspect the asset's `nodes` section to find
a model node that binds the selected primitive. Supply the intended cooked
terrain collider IDs for each prop and choose a clearance tolerance that
accounts for any deliberate elevation. The ray search extends farther than
the corresponding tolerances.

```json
{
  "format": "poima.flat-base-contact-input.v1",
  "targets": [{
    "entity": "00000000000000000000000000000010",
    "node": 0,
    "support_entities": ["00000000000000000000000000000001"],
    "above_m": 0.25,
    "below_m": 0.6,
    "max_clearance_m": 0.025,
    "max_embed_m": 0.025,
    "min_up_normal": 0.7
  }]
}
```

```sh
python tools/ground_placements.py plan-flat-base PATH_TO_POIMA flat-base.json \
  --world PATH_TO_WORLD --output contact-plan.json --trace-directory base-wire
```

Review the generated audit plan, then use it with `propose` below. The command
accepts up to 16 selected entities and up to 4,096 cooked vertices per primitive.
It emits every distinct lowest vertex, requiring 3–32 such vertices with a
noncollinear XZ footprint. Regenerate the plan if the mesh binding changes.
For feet or other bearing surfaces,
choose [explicit local witnesses](PLACEMENT_AUDIT.md#choose-contact-points-and-surfaces).
Multiple points can report different gaps on a slope. When no common vertical
shift satisfies the tolerances, inspect the pose and contact geometry.

## Sample the near base of an uneven rock

For an irregular cooked rigid rock whose underside is near its mesh-local
minimum Y, use the same input fields with format
`poima.near-base-contact-input.v1` and add `base_band_m` to each target.
Choose a band from 0.001 to 1,000 meters in the cooked mesh's local
coordinates. For example, `"base_band_m": 0.10` includes vertices up to
0.10 m above the lowest vertex before the entity's scale, rotation and
translation are applied. Search distances and contact tolerances remain
world-space meters.

```sh
python tools/ground_placements.py plan-near-base PATH_TO_POIMA near-base.json \
  --world PATH_TO_WORLD --output contact-plan.json --trace-directory base-wire
```

The generated plan retains the lowest vertex at each distinct local XZ in the
band. It requires 3–32 distinct footprints that are noncollinear. Open the
plan to see which parts of the rock it samples before running `propose`.
The contact measurements cover those locations. Triangles between samples,
overhanging geometry above the selected band, rendered contact, and physical
stability require separate inspection. For a deliberate overhang, choose
[explicit overhang witnesses](PLACEMENT_AUDIT.md#choose-contact-points-and-surfaces).
A deliberate clearance can use a tolerance that accepts its measured gap.

In a proposal, an unknown ray, such as a sample beyond the terrain edge,
refuses correction. Conflicting per-sample tolerances also refuse a move.
These reports retain the original rays and indicate where to inspect the
pose or bearing geometry. To apply to one selected rock, create a fresh
proposal from a plan containing only that target.

## Review dense near-base geometry

Use `review-near-base` with the same input as `plan-near-base` when the
selected band contains more than 32 distinct vertex footprints. It reads up
to 4,096 cooked vertices per primitive and measures at most 32 rays per
selected entity. The review records evidence for manual placement and
cannot be applied as a grounding proposal.

```sh
python tools/ground_placements.py review-near-base PATH_TO_POIMA near-base.json \
  --world PATH_TO_WORLD --output coverage.json --trace-directory coverage-wire
```

The tool uses the authored pose to spread points across the world XZ
footprint. It starts from the lowest world-space candidate, the footprint's
X and Z extremes, and a candidate near its center. It fills remaining
slots with the candidate whose nearest selected point is farthest away.
Equal distances use the sorted local vertex order. The frozen runtime verifies
the same authored pose before the report is published.

Each coverage row gives the candidate, selected and unprobed footprint
counts. It also gives the largest horizontal distance from an unprobed
candidate to its nearest selected point, and the local coordinate of an
unprobed candidate at that distance. The native audit records which selected
rays hit an intended collider. A missing ray still counts as a selected
location. These distances describe cooked vertex sampling. Gaps between
vertices, unsampled triangles, geometry outside the near-base band and
features smaller than the probe spacing can still need inspection.

## Propose

Supply a [placement audit plan](PLACEMENT_AUDIT.md#run-a-headless-audit)
with at least two distinct contact footprints for each grounded prop. Sample
the actual underside and name the expected support colliders. Choose
clearance and embed tolerances in meters for the prop and intended finish.
An optional exposure point can give context about a visible edge.
The tool uses explicit entity IDs and report fields from the native service.

Use Python 3.11 or later and a native simulation-enabled Poima executable.
Provide the world path in the executable's platform syntax. Use
`--project PATH_TO_MANIFEST` in place of `--world PATH_TO_WORLD` to launch
from a project manifest. Use the same executable and source path for all three
commands.

```sh
python tools/ground_placements.py propose PATH_TO_POIMA contact-plan.json \
  --world PATH_TO_WORLD --output grounding.json --trace-directory proposal-wire
```

The tool opens its own native writer and starts a frozen simulation at
authored tick zero. Proposal mode leaves authored content unchanged. It
retains the reviewed source, before measurements and shifted probe results.
Each eligible entity has one outcome.

| Outcome | Meaning |
| --- | --- |
| `proposed` | Known static contact rays admit a common bounded correction and still hit the same support after moving the probes. The report includes the original Transform, replacement Transform and signed world-Y shift. |
| `unchanged` | All required contacts already meet tolerance. |
| `refused` | An unsupported entity or contact, intentional overhang or span, incompatible tolerances, excessive movement, ambiguous evidence, or another reason recorded on the row. |

For a measured signed gap `g`, the allowed vertical shift is
`[-max_embed_m - g, max_clearance_m - g]`. The tool intersects the interval
for every required contact and selects the smallest shift in the usable
intersection. It leaves a 20 micrometer inset at each contact bound for
numeric precision. The default correction cap is 0.15 m in either direction.
Set `--max-shift-m` from 0.001 to 0.5 m to choose a different cap. A cap
cannot force a correction that disagrees with the measurements.

Candidates are static leaves with an ordinary static or primitive mesh.
Static box and mesh collision are supported. Animated, dynamic, scripted and
unknown owner components, moving support ancestry, targets named as support,
entities with children, and plans that ignore external collider proxies are refused. The tool uses the full inverse parent
linear transform to express world-up in local coordinates. World XZ, local
rotation and local scale stay fixed. Local X or Z can change under a tilted
parent. Singular or ill-conditioned conversions are refused.

## Apply and verify

Review the proposed targets and corrections first. Select a smaller batch by
editing the contact plan and generating a fresh proposal. Keep the proposal
file intact.

```sh
python tools/ground_placements.py apply PATH_TO_POIMA grounding.json \
  --world PATH_TO_WORLD --output applied.json --trace-directory apply-wire
```

Apply starts a new native owner, rechecks the source revision, runtime
content and original rays, and previews the transaction before committing. It
publishes the reviewed corrections together in one transaction. The ordered
transaction contains both the unchanged prior values and final values, so
the exact native receipt also identifies the rollback poses. The report then
records a second set of native measurements in a fresh runtime opened on the
committed revision. `verified` means all required contacts are supported at
the expected shifted positions and match the expected support entity and
surface. The output includes the commit receipt and the verification report.

If remeasurement fails, the tool attempts a guarded compensating transaction
for the recorded targets. `verification_failed_restored` means the edit
committed and the original Transform values were subsequently restored.
`verification_failed_restore_unconfirmed` means the commit receipt is known
and recovery needs inspection. Both return process status 2 and retain the
original receipt and verification details. Review coupled props individually
when an entire batch is restored. Compensation advances the authored
revision and leaves history of both transactions.

Use a new output and optional trace path for each invocation. The tool
reserves the output path before native work, so a refused or interrupted
operation can leave an empty file. Keep the proposal and original trace if a transport is interrupted. Re-run the exact
apply against the same source with a fresh output path. At the original
revision it rechecks the plan before submitting. At the expected committed
revision it requires the exact persisted native receipt and remeasures.
Further revisions or a missing matching receipt cause refusal. A replayed
receipt by itself does not verify the current placement.

## Restore

```sh
python tools/ground_placements.py rollback PATH_TO_POIMA grounding.json \
  --world PATH_TO_WORLD --output restored.json --trace-directory restore-wire
```

Restore requires the exact committed apply receipt and its resulting revision.
It writes only the recorded prior Transforms. It can replay its own receipt
at the resulting restore revision. An intervening edit prevents restore.
Inspect the new authored state and make a new reviewed edit in that case.
The native [transaction receipt window](WORLD_SERVICE.md#iteration-conflicts-and-retries)
bounds recovery. These commands use an exclusive authored world session;
close any editor or owner already writing that world before starting.
Attached runtime edits and progressed simulation are outside this tool's scope.

## Qualification and limits

Run the stock CLI fixture with a new output directory.

```sh
python tests/ground_placements_contract.py PATH_TO_POIMA --output NEW_DIRECTORY
```

From WSL against a Windows executable, add `--windows-interop`. The fixture
retains the original native requests and replies for the float, embed, parent
conversion, refusal, fresh-process receipt replay, tamper rejection, stale
edit and recovery cases.

The result applies to selected points and colliders. Spot checks don't
establish footprint-wide support, volumetric collision, static stability, or
rendered ground contact. Use the intended matching collider and render asset,
and review the result from the player camera. Props with exact zero tolerance
or query results on unstable collider boundaries may need manual editing.

To exercise flat-base plan generation, run
`python tests/terrain_contact_plan.py PATH_TO_POIMA --output NEW_DIRECTORY`.
The Windows 0.0.523 headless fixture measured four cooked witnesses per prop
on one sloped heightfield. An offset-base block measured 0.10 m clear and a
second block measured 0.08 m embedded. The proposal lowered the first by
0.08002 m and raised the second by 0.06002 m, and a fresh runtime measured both
within the authored 0.02 m tolerance after apply. The third block's deliberate
0.20 m clearance was within its 0.24 m tolerance and its transform stayed
unchanged. Add `--windows-interop` when launching the Windows CLI from WSL.

Run `python tests/terrain_rock_contact_plan.py PATH_TO_POIMA --output NEW_DIRECTORY`
to exercise the uneven-rock workflow. On the Windows 0.0.523 headless CLI,
repeat planning produced identical witness plans for four placements of one
asymmetric offset rock on sloped cooked terrain. A guarded apply raised only
the selected embedded rock by 0.06502 m and remeasured its five contacts
within tolerance in a fresh owner. A rock with deliberate clearance kept
its pose. The terrain-edge overhang had a missing hit, and another rock had
both excess clearance and embedding with no common vertical shift. Both
were refused. Add `--windows-interop` when launching the Windows CLI from
WSL.

Run `python tests/terrain_dense_contact_review.py PATH_TO_POIMA --output NEW_DIRECTORY`
for the dense review fixture. The stock Windows 0.0.523 headless CLI cooked
3,744 vertices for the original asymmetric rock. The review chose 32 of
625 distinct near-base footprints, measured a roughly 0.35 m gap above a
central terrain depression and reported missing rays past a terrain edge.
The intact-ground control passed its sampled tolerances. The fixture
independently checks each ray against the authored heightfield triangles and
each reported coverage distance against the original rock vertices. Use
`--windows-interop` from WSL.
