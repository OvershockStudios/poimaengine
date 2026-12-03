# Review character motion

[Task playbooks](../PLAYBOOKS.md)

Use separate first-person and third-person checks when both perspectives matter.
For a movement-quality pass, choose a licensed motion capture take or filmed
performance with comparable intent, speed and load. Review the in-game take at
normal speed for weight, anticipation, contact, follow-through and recovery.
Then use slow playback and joint or contact readouts to locate defects. Compare
both an isolated action and the transitions into and out of it.

## First person

For an imported rig, [measure each hand in its wrist frame](../../examples/hand-grip/README.md#measure-a-named-imported-hand-pose) before choosing finger joints for a grip. A partial report identifies joints that need a corrected mapping.

If a grip looks twisted, [check the wrist and individual finger joints against their neutral rotations](../../examples/hand-grip/README.md#review-wrist-and-finger-limits-against-neutral). Set the limit frame from the imported rig and compare a known-good pose with the suspect pose.

In first person, verify the static rest and equipped poses before adding motion.
Check the arm roots, wrist and palm transforms, hand-to-prop grip and viewmodel
clearance from the player camera and from front, side and top. Then replay the
action at normal speed, including interruption, recovery and camera motion.
For a multi-step grip, record which hand or socket owns the item and where each
hand should touch it at each phase. Transfer a rigid item at the agreed contact
tick and verify that it follows the new anchor. [Item attachments](../ITEM_ATTACHMENTS.md)
Use [frame comparisons](../POSE_FRAME_COMPARISON.md)
to compare requested and achieved wrist, palm
and finger positions in item space. Then sample the visible finger pad against
the chosen handle triangles at the same tick. Keep the sampled surface point
fixed when comparing a grip before and after adjustment. [Surface measurements](../SURFACE_MEASUREMENTS.md)
Use those samples as [handoff contact limits](../ITEM_ATTACHMENTS.md#require-contact-at-sampled-points)
when changing which hand holds the item.
Check the fingers for clipping and the elbow
for flips as the hand lets go, reaches and regrips. Check the final mixed joint
rotations against the equipped pose and calibrated hinge or swing/twist limits.
[Committed joint angles](../JOINT_POSE_CHECKS.md)
Use a complete reload and a
bow draw and release as separate checks when qualifying these capabilities.
For a visible first-person body, inspect look-down views during standing,
crouching, stepping and turning. Check leg placement against actual ground and
keep the local camera clear of the head and overlapping foreground meshes.
Use [camera poses](../CAMERA_POSES.md) and [viewmodel clearance](../VIEWMODEL_CLEARANCE.md)
to inspect their separate engine controls.

### Join an imported idle and tool action

Read the authored take list and sample both sides of each join. Compare the
wrist, palm, and digit landmarks in the player camera's frame. A foreground
point on a camera that looks along local negative Z has signed near clearance
`-z - near`. Use the active world or viewmodel lens for the draw path, and
check the deformed triangles when a wrist or fingertip approaches the plane.
The shoulder can sit behind the eye while the visible forearm still enters
from the intended edge of the image. Use front, top, and side captures to
check that relationship.

Author the action sequence with explicit clip times and use the stock
`runtime.step` animation crossfade at an abrupt join. Supply the incoming
clip, its time, loop and play state, and the chosen `blend_ticks`. Leave
the later joins at their own measured settings. For a moving destination,
a crossfade advances the destination clock during the blend. Schedule the
next authored event from that clock. [Playback and crossfades](../RUNTIME_ANIMATION.md#timed-crossfades)

Some imported rigs hide a tool by scaling its controlling bone down. A pose
blend interpolates that scale too. Compare every tool triangle against the
player frustum while the scale is changing. If the tool appears during that
interval, shift the visibility change to a fully occluded pose or use an
explicit draw transition. Check the returned empty pose and capture the
same input sequence at normal speed through both joins.

If the player view crops an otherwise sound hand pose, compare a small
rig-root placement change while holding the player camera and lens fixed.
Move the grip and tool together. Recheck the near plane through the moving
take and the tool's visibility during the transition. An idle placement
that reveals more of the hand can also expose a tool while it changes scale.

For an authored grip that already follows the prop, measure pads through the
use clip before replacing finger animation. A small hinge correction can
be a held one-key additive clip masked to the joint. Use the rest pose
as its reference, then ramp the layer weight on once it can improve contact
and off before opening the hand. Check both the fitted pad and other vertices
on that digit at the tightest contact and during both ramps. Keep the original
thumb or finger motion in the base clip.
[Author a hinge clip](../ANIMATION_ASSETS.md#author-joint-rotation-clips) ·
[Drive the layer weight](../RUNTIME_ANIMATION.md#layer-commands-and-weight-ramps)

Review empty-handed idle independently of the equipped pose. Compare the
digit silhouettes against a relaxed hand reference and inspect what the wrists
and forearms contribute. An empty-hand correction can use its own joint mask
and weight ramp. Bring that weight to zero before the first visible grip and
restore it after the tool leaves view. Compare equipped transforms and contact
with the layer disabled at the same ticks.

### Review a grip through an interrupted action

Record `runtime.observe` with `entity_fields: ["world_matrix"]` for the
camera, hand and item drawable on every committed tick of the held phase.
Record `runtime.surface.measure` on those same ticks with the same source
vertices and target drawable or triangle set. Supply the exact session, tick
and structure revision to both reads. Retain the paired native JSONL
requests and responses. Use one complete pair per tick in the phase you
intend to measure. A tick with complete measurements both before and after
a transfer has two valid revisions, so the analyzer reports it as ambiguous.

```sh
python3 scripts/review_grip_motion.py requests.jsonl responses.jsonl \
  --session "$SESSION" --camera "$CAMERA" --hand "$HAND" \
  --item "$CONTACT_DRAWABLE" --finger-drawable "$SKIN" \
  --first 8 --last 58 --contact-mm 5 > grip-review.json
```

The report lists every selected fingertip distance, the peak translation and
shortest rotation between consecutive hand poses in camera space, and drift
of the item drawable's frame relative to the hand. Give it the contact limit
calibrated for the actual prop. The tool rejects incomplete intervals,
ambiguous revisions and changing probes. Valid observations outside the
limit appear in the report for the caller to evaluate. Review a capture at
one frame per fixed tick alongside this committed-pose report to see visual
effects from presentation poses, clipping and depth. Use
[patch classification](../SURFACE_MEASUREMENTS.md#classify-a-sampled-contact-patch)
to distinguish front-side contact, separation and penetration across
several samples on a finger or palm.

When a base action displaces the fingers during a hold, sample the calibrated
grip into an override layer on the finger joints. Place any additive grip
adjustments after the override. Keep shoulder, elbow and wrist motion in the
base action. Release the prop at the committed contact tick and start taking
weight out of the grip layer as the fingers open. Recheck poses and render
frames during an interruption and the return out of the action.
[Measured example](../evidence/m2-first-person-grip-motion.json)

Use the [static grip recipe](../../examples/hand-grip/README.md) to stage
individual finger segments before reviewing their contact on the intended
prop and rig. With calibrated two-hinge fingers and flat handle faces, the
[planar fitter](../../examples/hand-grip/README.md#fit-an-imported-planar-grip)
can author that clip from imported contact triangles. Check held-out pad
points in native playback, including during release. The [oriented pickup camera review](../evidence/m2-oriented-pickup-visual.md)
shows why a sampled pickup verdict and the approach path need separate checks.

For a moving prop, [author the opening track](../../examples/hand-grip/README.md#author-an-opening-track-for-a-moving-handoff) and check the prop transform immediately before and after attachment and release. Inspect contact during wrist rotation and the prop’s velocity after release.

For a staged clip and a full-size placed prop, use the authored socket
pickup. Both pickup and return preserve the item frame at transfer.
[Authored socket pickup](../../examples/hand-grip/README.md#pick-up-a-placed-prop-with-an-authored-clip)

Use the [reach and pickup example](../../examples/reach-pickup/README.md) to
drive the same contact check from game input. Its compiled gameplay combines
a timed reach, oriented IK, a finger layer and recoverable native pickup.

### Review a blocked reach

Record one `runtime.observe` for the camera, shoulder, elbow and wrist
and one `runtime.attachment.outcomes` for every tick of the take.
Give both reads the same session, tick and structure revision. The outcome
read may return an empty list. Include the same observations before contact,
on the blocked tick and during the return or retry.

```sh
python3 scripts/review_grip_motion.py requests.jsonl responses.jsonl \
  --reach --session "$SESSION" --camera "$CAMERA" \
  --shoulder "$SHOULDER" --elbow "$ELBOW" --hand "$WRIST" --item "$ITEM" \
  --first 168 --last 200 > reach-review.json
```

The report measures camera-relative elbow and wrist steps, wrist rotation,
camera travel per tick and both arm segment lengths. The item outcome is
included at the exact tick it was recorded. A clearance result alone cannot
measure the size of the pose change. Use the measurements and fixed-tick
frames together to review what the player sees.
Use [pose clearance](../POSE_CLEARANCE.md) with calibrated shoulder, forearm,
palm or finger segments to distinguish endpoint overlap from a conservative
obstruction between clear poses. Record one batch of clearance observations
per tick and submit the committed points from the prior reply with the same
segment definitions. Add `--clearance` to the command above to include each
blocking segment and obstacle, its contact phase, and penetration in
millimetres. The review rejects missing samples, changed segment definitions or
a previous pose that differs from the preceding reply. Use one uninterrupted
structure revision per clearance review.
[Measured imported rig](../evidence/m2-imported-pickup-motion.json)

## Third person

When a limb seems to spin between frames, compare its local orientation
step and signed chart wrap with the
[joint twist reviewer](../JOINT_POSE_CHECKS.md#review-twist-across-ticks).
Keep every committed tick when possible. A returning pose can conceal a
full turn in a sparse take.

For third person, select a visible weight shift or contact to verify. Keep the
same camera, clips and player inputs across takes. Compare the pose and movement
through a start, turn, stop or action. For a gait change, use [phase matching](../ANIMATION_PHASE_SYNC.md)
and check the supporting foot, body travel and follow-through across the whole
blend. Use [grounding observations](../FOOT_PLANTING.md) for planted contacts and
[physical pose diagnostics](../PHYSICAL_POSE_DIAGNOSTICS.md) for joint-angle limits.


### Diagnose a boot that clips a stair

Inspect the heel, center and toe on the same committed pose. A center probe can land beyond the stair edge while the heel still intersects the tread. Feed the sampled joints, weighted boot markers and support triangles into the [sole placement fitter](../../examples/locomotion-yard/README.md#fit-a-manual-sole-placement). Inspect its rejected placements for a reach limit, a joint limit, or a marker outside the allowed clearance. Change the landing site or body position when the requested pose exceeds the rig’s limits.

For a returned fit, apply the IK entry to the sampled pose and measure the three skinned markers again. Then replay the approach and release at normal speed: a valid landing pose alone says nothing about whether the boot clears the step during the swing or the other leg supports the body.

### Compare walking contacts through a stop

Use a calibrated rig with `plant_lock` enabled on the foot slots. Keep the
authored terrain, rig and control inputs fixed. Change only the stop blend
duration when testing that adjustment. Start the recording before the
transition and end after both takes settle. Use the same tick window.

For every committed tick, record these native calls in this order on one
session. Retain the paired request and reply JSONL from the same stream.

1. Read `runtime.entity` for the actor driving body travel. Include
   `session_id`, `tick` and `structure_revision`.
2. Read `runtime.observe` for all candidate support entities with the same
   guards, explicit `ids` and `entity_fields: ["world_matrix"]`. Track both
   supports through a transfer so the previous sole can be expressed in the
   new support's frame. Other entity reads can precede this support read.
3. Read `runtime.ik` once for each foot with `session_id`, `tick`,
   `entity`, `slot`, `include_grounding: true` and
   `include_planting: true`. This method has no structure revision argument.
   Finish these reads before changing runtime state.
4. Advance with one guarded `runtime.step` before sampling the next tick.
   Keep the selected window at one authored and structure revision.

```sh
python3 scripts/review_foot_motion.py take-a.stdin.ndjson take-a.stdout.ndjson \
  --session "$SESSION" --actor "$ACTOR" --rig "$RIG" --slots 1 2 \
  --support "$FLOOR" --first 100 --last 140 > take-a.json
```

Repeat for the adjusted take. Pass `--support` once per candidate support.
Compare `steps_sha256_excluding_base_blend_duration`, the reported
`base_blends` and per-tick actor positions, alongside your original authored
inputs. The digest compares the recorded step parameters and discounts only the
session and request identifiers and the selected rig's base blend duration.

Use `--csv` to chart both feet by tick. Plot `sole_step_tangent_mm` and
`sole_step_normal_mm` separately around each plant or release. Use
`anchor_error_tangent_mm` and `weight` to distinguish full-weight stance
drift from a departure during the fade. The signed normal axis follows
the contact surface. `support_up_mm` is the rigid support's local vertical
axis. A blank value indicates that neither tick supplied an anchor.
Review body travel alongside the foot curves. At normal speed, compare
the same path and control input in matched side and three-quarter views
with one captured frame per fixed tick. Keep the headless measurements
as the contact record for those timings.
[Measured Knight stop example](../evidence/m2-knight-stop-contact.json)

## Review player-camera framing from sampled vertices

`python3 scripts/review_camera_framing.py samples.json --output report.json` checks
labeled world-space points against the actual perspective camera at each
sampled tick. Supply `format: "poima.camera-framing.samples.v1"` and a
`samples` array. Each sample has a unique integer `tick`, nonempty `phase`,
column-major rigid `camera_world` matrix, `lens` (`vertical_fov_degrees`,
`aspect`, `near`, `far`), and `groups`, an object mapping labels to nonempty
arrays of world-space `[x,y,z]` points. Use the effective player or viewmodel
lens and same-boundary camera and deformed vertex observations; retain their
native request, response, session and revision identities separately. For example, a single point one metre ahead of the camera can be recorded as follows.


```json
{"format":"poima.camera-framing.samples.v1","samples":[{"tick":1,"phase":"draw","camera_world":[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],"lens":{"vertical_fov_degrees":60,"aspect":1.7777777778,"near":0.02,"far":100},"groups":{"hand":[[0,0,-1]]}}]}
```

The report counts points outside each plane and the fraction inside all
planes for each group and phase-labeled tick. Plane counts overlap.

Add `--viewport 1920 1080` to report continuous pixel bounds for each group
in a v2 report. Supply the dimensions of the active camera viewport in the
capture. The projection maps to that rectangle with origin at its top left,
X increasing right, Y increasing down, and the far edges at `width` and
`height`. Bounds use only points inside all six frustum planes. Points
behind the camera, outside the near or far plane, or offscreen contribute
to the plane counts but do not extend pixel bounds. Points on the planes
are included. The tool does not clip triangles or add intersection
vertices. A group with no in-frustum points has null bounds. A single point
has zero width and height. Omit `--viewport` to keep the v1 report.

Use width and height to identify small projected subjects, such as
distant tree samples whose bounds are under one pixel even though every
point is inside the frustum. Label separately framed subjects separately.
These are sample extents. They do not measure rendered area, occlusion,
backface visibility, or transparency. Triangles can also cross a plane
even when no sampled vertex is inside it. Inspect matching native rendered
frames and normal-speed action separately, and check sampling and observation
identity before comparing takes.
