# Review character motion

[Task playbooks](../PLAYBOOKS.md)

Use separate first-person and third-person checks when both perspectives matter.
For a movement-quality pass, choose a licensed motion capture take or filmed
performance with comparable intent, speed and load. Review the in-game take at
normal speed for weight, anticipation, contact, follow-through and recovery.
Then use slow playback and joint or contact readouts to locate defects. Compare
both an isolated action and the transitions into and out of it.

## First person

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
effects from presentation poses, clipping and depth.

When a base action displaces the fingers during a hold, sample the calibrated
grip into an override layer on the finger joints. Place any additive grip
adjustments after the override. Keep shoulder, elbow and wrist motion in the
base action. Release the prop at the committed contact tick and start taking
weight out of the grip layer as the fingers open. Recheck poses and render
frames during an interruption and the return out of the action.
[Measured example](../evidence/m2-first-person-grip-motion.json)

Use the [static grip recipe](../../examples/hand-grip/README.md) to stage
individual finger segments before reviewing their contact on the intended
prop and rig.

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

For third person, select a visible weight shift or contact to verify. Keep the
same camera, clips and player inputs across takes. Compare the pose and movement
through a start, turn, stop or action. For a gait change, use [phase matching](../ANIMATION_PHASE_SYNC.md)
and check the supporting foot, body travel and follow-through across the whole
blend. Use [grounding observations](../FOOT_PLANTING.md) for planted contacts and
[physical pose diagnostics](../PHYSICAL_POSE_DIAGNOSTICS.md) for joint-angle limits.
