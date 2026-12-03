# Author a static grip

<!-- SPDX-License-Identifier: Apache-2.0 -->

Use a static grip layer to close individual finger segments around a lantern
handle, mug or another held prop while a base clip moves the arm. The recipe
cooks one parent-local rotation per selected joint and derives the layer mask
from those same joints. The native animation layer owns the resulting pose,
weight ramp and save state.

## Stage the pose

Inspect the imported model with `asset.inspect` using `section: "nodes"`. Find
the wrist and the fingers' model node indices. Sample time zero without a clip
using `asset.animation.sample` to see the rest-local transforms. Calibrate the
prop's attachment offset and each finger against that prop. Record the cooked
source model hash, since indices and axes are specific to that model.

Save a profile as JSON. This example specifies two joints. List every segment
you intend to control.

```json
{
  "asset": "<cooked model hash>",
  "name": "Lantern handle",
  "wrist": 1,
  "slot": 1,
  "compatible_clips": [0, 1],
  "joints": [
    {"node": 4, "rotation": [-0.2588190451, 0, 0, 0.9659258263]},
    {
      "node": 5,
      "hinge": {"axis": [1, 0, 0], "minimum_degrees": -75, "maximum_degrees": 10},
      "degrees": -46
    }
  ]
}
```

Use an absolute parent-local XYZW quaternion for a multi-axis pose. A hinge
uses a normalized rest-local axis and an offset in degrees from the model's
rest rotation. Each selected node must be a strict wrist descendant. Select
finger joints explicitly so sockets and other descendants stay outside the
mask.

```sh
python3 examples/hand-grip/author.py --binary /path/to/poima \
  --world /path/to/world.json --profile grip.json > staged-grip.json
```

The recipe accepts up to 64 joints and checks up to 32 base clips. It checks
the cooked channel declarations before cooking. It uses paginated channel
metadata when the native service advertises it. A base clip with translation or scale keys on a selected finger is
incompatible because a standard override layer blends the full local
transform toward the authored baseline for unkeyed properties. Use this layer
only over the checked clips, with unmodified finger baselines and without
other layers or procedural controls changing the same joints. Excluded
descendants retain their local pose and can inherit movement from an affected
ancestor.

## Use the staged grip

The command returns an immutable derived `asset` and a complete zero-weight
`layer`. It leaves the authored world unchanged. Instantiate that asset and
add the layer to the new wrapper's `AnimationRig.layers` in a guarded
[world transaction](../../docs/RUNTIME_ANIMATION.md#masked-animation-layers).
Use an unused layer slot. Start the rig with one of the checked clips.

Bind the item to the wrist or a dedicated grip socket using the calibrated
offset. Set the grip layer's `weight` and `weight_blend_ticks` through
`runtime.step.animations`. Keep the staged clip paused at time zero. Use the
same layer and target weight zero to open, including when another ramp is
still running. For compiled gameplay, use `GameContext.SetAnimationLayer` with
the ordinary [masked layer controls](../../docs/RUNTIME_ANIMATION.md#compiled-layer-controls).

Read joint-local rotations with
[`runtime.pose.joints`](../../docs/JOINT_POSE_CHECKS.md). Compare the wrist
and prop socket with [`runtime.pose.compare`](../../docs/POSE_FRAME_COMPARISON.md).
For a skinned hand, sample the pads against actual handle triangles using
[`runtime.surface.measure`](../../docs/SURFACE_MEASUREMENTS.md). During a
direct service transfer, use [oriented contact limits](../../docs/ITEM_ATTACHMENTS.md#require-contact-at-sampled-points)
to gate the handoff on the intended side and facing of the authored pad and
handle. Keep a distance limit to constrain tangential misses at handle edges.
Coordinate layer weight and attachment ownership independently. Opening the pose leaves
the existing attachment in place until gameplay transfers or releases the
prop.

## Smooth interruptions in C#

The optional `Poima.StaticGripGame` module drives the staged grip through
the existing masked-layer service. It controls one dedicated override slot
with a paused, zero-duration clip at time zero. Keep native weight and clip
transitions off that slot. Other slots and the moving base clip keep their
own playback. The standalone module is a sample for a test world. In an
existing game, use the [animation source package](../../packages/animation/README.md)
in the game's own callback.

Build the module with the same .NET SDK and matching Poima gameplay assembly
as your [CoreCLR host](../../docs/MANAGED_GAMEPLAY.md#build).

```sh
dotnet build examples/hand-grip/Poima.StaticGripGame.csproj -c Release
```

Load the type `Poima.HandGrip.StaticGripGame` with `runtime.gameplay.load`.
Set its `Rig` entity, configured `Slot`, staged `Clip`, and `TransitionTicks`
from 1 to 3,600. Set `Closed` to integer 0 or 1. Edit `Closed` and
`TransitionTicks` at the same committed tick to change the target and duration.
The other fields hold the current plan and are restored with the game save.
The module reads its committed layer state before writing. It stages a new
weight only as needed, with the same frozen clip controls.

The weight curve begins with the current speed, approaches a cruise speed,
and eases to rest at the exact requested endpoint. The two ramps take up to
two ticks each. Near a weight bound, the entry ramp shortens so a reversal
stays in the unit interval. Continuing briefly in the previous direction
can be necessary to preserve velocity. Ramps soften the early response and
can raise the middle speed if the motion must finish in the same time.

On the segmented fixture the maximum change between consecutive local
rotation steps fell from 9.33° to 4.67°. Peak rotation in one tick rose from
7.0° to 9.33° at the same duration. Spending two more ticks on opening
restored a 7.0° cruise step. This control smooths layer weight. A moving
base rotation, blend, or IK solve can still affect final angular motion.
[Compiled motion evidence](../../docs/evidence/interruptible-hand-grip.md)

## Keep the forearm on the arm driver

Mount a rigid forearm to the joint or entity that owns forearm movement.
Attach the palm and fingers below the wrist so they inherit wrist flex.
Align the distal end of the forearm to the wrist origin in the reference pose.
For a rigid forearm of length `L` along local +Y with a wrist origin at
`[0, y, 0]` in the driver frame, place the forearm center at
`[0, y - L/2, 0]` in that frame. A rig with wrist translation needs forearm
motion or skinning that follows the translating joint.

In the original segmented lantern fixture, the driver is the rig's body node
and the wrist flexes at a fixed offset in that frame. The old wrist-owned box
swung its proximal end off the intended arm line by up to 60.04 mm. The
body-owned box keeps that endpoint on the arm while the camera, wrist, palm,
fingers and lantern keep identical committed transforms through the grip,
opening and interrupted regrip. The proximal endpoint is an analytic arm
marker. Anatomical elbow and shoulder deformation require a skinned rig.

```sh
python3 tests/static_grip_forearm.py --binary /path/to/poima \
  --output build/static-grip-forearm
```

On a Windows Vulkan build, add `--gpu` to retain matched player and oblique
frames at each tick and front, side and top views of the neutral and equipped
poses. [Native comparison](../../docs/evidence/static-hand-grip.md#forearm-ownership-and-the-player-silhouette)

## Reproduce the first-person fixture

```sh
python3 tests/static_hand_grip.py --binary /path/to/poima \
  --output build/static-hand-grip
```

This check reuses the original analytic ribbon rig with 15 articulated
segments and native box markers for a hand and a lantern. It uses an ordinary
scene draw so the same committed pose is available to a player-position camera
and to front, side and top cameras. It compares local transforms against a
second rig on the same moving base take, tests anchor alignment across a
release and regrip, and checks full save archives after cold restore and
continuation. The output retains the profile, cooked assets, requests, replies
and a report. It checks the authored transforms and anchor alignment of the
segmented fixture. A skinned human grip requires its own contact calibration
and motion review on the intended rig. See the
[first-person review playbook](../../docs/playbooks/character-motion.md).

[Native verification on Windows and Ubuntu](../../docs/evidence/static-hand-grip.md)

Add `--gpu` with the adapter index on a Windows Vulkan build to capture both
static poses in all four cameras and the selected action phases in the player
camera. Pass `--motion` with `--gpu` to capture the player and oblique views at every
committed action tick. The filenames carry the tick number so a fixed-rate
editor can play them in order at 60 fps. Add `--windows-interop` when invoking
the Windows executable from WSL.

## Measure a fitted grip on different geometry

The [four-digit contact experiment](../../docs/evidence/hand-contact-fit.md)
compares reference-rotation transfer with a grip fitted to planar contact
patches and baked into the ordinary masked layer. It uses original skinned
test geometry, independent surface samples and an interrupted replay.
Treat the test's thresholds as fixture calibration.

## Fit an imported planar grip

Use `fit_planar.py` if the destination hand already has calibrated hinge
axes and the prop has explicitly selected planar contact faces. Import the
hand and prop into the project's cooked asset store first. Inspect their node,
primitive and triangle IDs with `asset.inspect` and `asset.mesh.triangles`.
The recipe uses those immutable cooked IDs.

```json
{
  "asset": "<cooked hand hash>",
  "wrist": 0,
  "hand_mesh": {"node": 9, "primitive": 0},
  "prop": {
    "asset": "<cooked prop hash>",
    "node": 0,
    "primitive": 0,
    "item_to_wrist": {"position": [0, 0.018, -0.014], "rotation": [0, 0, 0, 1]}
  },
  "digits": [
    {
      "proximal": 1,
      "distal": 2,
      "axis_wrist": [1, 0, 0],
      "proximal_limits_deg": [5, 70],
      "distal_limits_deg": [5, 95],
      "preferred_proximal_deg": 20,
      "pad_triangle": 0,
      "target_triangles": [0, 1]
    }
  ],
  "compatible_clips": [0],
  "slot": 1,
  "name": "Fitted planar grip"
}
```

The hand needs one to four separate direct wrist-to-proximal-to-distal
chains. Both hinges on a digit use its stated unit wrist-space axis.
The wrist and hinge rest bases must be rigid and unscaled. Each selected
skinned pad triangle must be weighted entirely to that digit's distal
node. Each prop patch uses one to eight triangles on a rigid drawable
with coplanar positions and consistent outward winding. The prop mount
maps points in the prop model frame into the wrist frame. Supply metres
and a unit XYZW quaternion. Play the configured rig with a rigid wrist
frame, the checked clips and matching grip attachment.

```sh
python3 examples/hand-grip/fit_planar.py --binary /path/to/poima \
  --world /path/to/world.json --recipe grip-fit.json \
  --trace-directory /path/to/fresh-wire-directory > fitted-grip.json
```

The optional trace directory retains the native reads and authoring
request. From WSL with a Windows CLI, add `--windows-interop` and use a
Windows-visible world. The command samples the imported pad's rest
geometry, aligns its normal to the selected prop face and tries bounded
proximal angles on a 0.25° grid. The preferred angle breaks equal gap
scores. The centre target is 0.4 mm clear of the face, with 0.5 mm of fit
error allowed. Both additional sample projections must lie inside the
selected finite triangles. They must remain within 3 mm of the face,
stay within 1 mm of allowed penetration, and face within 25° of
opposed normals.

The result includes the new cooked `asset`, a complete paused zero-weight
`layer`, the exact authored `joints`, the normalized prop mount, and
predicted gaps and normal residuals for each digit. Install the returned
asset and layer as in [Use the staged grip](#use-the-staged-grip). Configure
the matching mount on the prop attachment. Check native pad contacts
during the actual approach, hold and release for your game. The tool
leaves the authored world bytes intact and performs no runtime writes.

Unsupported pad weights, hinge chains or target geometry produce a
diagnostic before clip authoring. A fit also refuses when the bounded
search misses the declared face or contact limits. This command fits
selected planar pads in one static pose. Curved grips and automatic anatomical
calibration require another authoring path. [Verified CLI recipes](../../docs/evidence/hand-contact-fit.md#imported-planar-grip-command)

### Fit pads with shared hinge weights

Set `"pad_skinning": "proximal-distal"` at the top level of a planar grip
recipe to allow vertices weighted across the two declared hinge nodes.
Omitting the field keeps distal-only fitting. In shared mode, every
nonzero weight must belong to the declared proximal or distal node.
For all participating joints, the product of the model-rest joint
transform and its cooked inverse bind must agree within 0.000001 per
matrix component. This common bind frame lets the fitter start from
the engine's sampled rest vertices. An unrelated influence or a
different bind frame refuses the recipe before cooking.

The shared mode evaluates both hinge offsets on a 0.5° grid within
their declared limits. It blends each vertex position using its own
cooked weights and checks the resulting triangle normal and pad samples
against the same finite planar face. The reported angles, predicted
signed gaps and normal residual describe that static fitted pose.
Use native readback to review the intended motion as well.

This option supports shared weights across the declared two-hinge
chain. Curved handle patches, weighting to other chains and authored
rest poses with mismatched bind frames require another authoring path.
[Shared-pad native verification](../../docs/evidence/hand-contact-fit.md#shared-pad-weights)

## Author an opening track for a moving handoff

Add an `opening` object to a fitted grip recipe. Supply one
`[proximal, distal]` degree pair per digit in recipe order, inside the
declared limits. The example opens one digit to 0° on both hinges over
12 ticks at 60 Hz.

```json
{
  "opening": {
    "ticks": 12,
    "joint_degrees": [[0, 0]]
  }
}
```

The tool cooks the static grip and opening clip in one authoring
request. Time zero of the opening clip is the same fitted closed pose.
The final key holds the supplied open pose. The result keeps the
static `layer` and adds `opening.layer`, `opening.clip`, the cooked
`opening.seconds`, and `opening.item_grip`. The last field gives the
wrist grip frame expressed in the item frame, the inverse of the
normalized prop mount. Use the returned cooked duration when seeking.

An existing [Reach Pickup](../reach-pickup/README.md) or
[Carry Props](../carry-props/README.md) game can use the opening layer
and assign `FingerLayer`, `OpenClip` and `OpenTime` from its slot, clip
and duration. Use `opening.item_grip` for the item-side `Grip*` fields.
Those examples retain their own timing and probe policies.

For a direct agent-authored handoff, keep the opening clip paused and
drive its time explicitly along with the arm. Set the dedicated layer
weight to one when using it to own finger pose.

1. Author the two-bone arm and its world-space target. For a prescribed
   kinematic prop path, compose the upcoming item transform with
   `opening.item_grip` to get the wrist target for that tick. Convert the
   target orientation to the rig's logical frame. Submit the kinematic
   motion, IK and finger time in the same guarded step. An arbitrary
   physical object's next transform is unavailable to this recipe.
2. Approach with fingers open, then seek toward the fitted closed pose.
   Use [committed frame and pad checks](../../docs/ITEM_ATTACHMENTS.md#require-contact-at-sampled-points)
   before requesting a guarded same-tick `keep_world` attachment.
   On interruption or contact refusal, retain the previous item owner
   and lower the arm's reach weight before a fresh attempt.
3. Keep the track at time zero while carrying and rotating the held item.
   For a physical release, derive velocities from adjacent committed
   poses at the release-body anchor and use
   [release to world physics](../../docs/ITEM_ATTACHMENTS.md#release-to-world-physics).
   Keep the grasp closed through the transfer tick. Drive the opening on
   subsequent ticks after the release succeeds.

The [native moving-goal check](../../docs/evidence/hand-contact-fit.md#moving-goal-handoff)
uses a prescribed prop path, an interrupted approach, a 21° held wrist
rotation, and a momentum-preserving release.

## Pick up a placed prop with an authored clip

Use [authored_pickup.py](authored_pickup.py) when you already know the reach
and carry animation and can place the prop where it meets the socket.
This Python example drives Poima's native authoring service for rehearsal
and verification. A shipped game can issue the same operations through its
gameplay integration. The [compiled Pickup Station](../authored-pickup/README.md)
uses the same guarded transfers with ordinary Use and Cancel input.

1. Author a full-size rigid item as an independent entity under a rest anchor.
   Put a contact marker in the arm clip where the receiving socket and
   the calibrated handle frame coincide. Supply a later key for the lift.
   Sample the real rig at the contact marker before placing the prop.
   Keep drawable scale constant across the interaction.
2. Configure the fitted opening layer on the rig and seek it from open to
   closed during the reach. Pause both clip clocks and advance one fixed tick
   per pose. An interruption before pickup seeks back toward idle with the
   fingers open. Leave the item under the rest anchor.
3. At contact, transfer with guarded `keep_world` to the animated socket.
   Supply frame tolerances and sampled pad guards. A refusal preserves item
   ownership. Bring the hand back out of the reach before retrying. On
   success, keep the grip closed and advance into the lift.
4. Carry or lower while the item belongs to the socket. At the authored
   rest pose, run a second guarded `keep_world` transfer to the rest anchor
   and then open the fingers. A refusal leaves the item held. This path returns
   a placed rigid entity to its anchor. For a simulated object, use the
   [pickup and release operations](../../docs/ITEM_ATTACHMENTS.md#pick-up-a-released-item).

The recipe contains `rig`, `socket`, `item` and `rest` entity IDs, the base
`clip` index, and `opening` with its layer `slot`, `clip` index and cooked
duration in `seconds`. Copy the `pickup_contact` and `place_contact` objects
from the same [native contact guard format](../../docs/ITEM_ATTACHMENTS.md#require-grip-alignment).
Include the pad probes in `pickup_contact.surface`. Use `place_contact.anchor_offset`
if the item is supposed to rest at an offset from the support. Each
`sequence` entry is either
`{"command":"seek","action_tick":12,"open_amount":0}`,
`{"command":"pick"}`, or `{"command":"place"}`. The action tick is the
clip time in sixtieths of a second. Each seek advances simulation by one tick.
Each transfer uses the current tick and updates the structure revision.
`open_amount` seeks along the fitted clip, with zero closed and one open.

Install the checkout's [Python client](../../docs/PYTHON_CLIENT.md), then
point the example at an authored world and recipe:

```sh
python examples/hand-grip/authored_pickup.py --binary <poima> \
  --world <world.json> --recipe <recipe.json> --trace build/authored-pickup-wire
```

The CLI starts a fresh session and stops on the first refusal. The
`Pickup` driver also works with an existing session. For a checkpoint,
use [native save and restore](../../docs/ITEM_ATTACHMENTS.md#observe-and-restore)
to retain the animation pose and binding. Resume with the remaining action
schedule, beginning after the last acknowledged event. An interactive game
must persist its next action separately if a pose can occur in multiple
phases, such as both raising and lowering.

Run the original mesh and arm fixture to generate a complete recipe and prove
the transaction boundaries in the stock runtime:

```sh
python tests/authored_socket_pickup.py --binary <poima> --output build/authored-pickup-proof
```

The fixture checks early refusal, pre-contact interruption, full-size carry and
return to the rest anchor. It compares full native saves after cold restore
from both an interrupted reach and a held pose, then runs the public recipe
CLI on the same project. Add `--windows-interop` if running the test through
WSL with a Windows executable. The Windows save archive requires an ordinary
Windows directory. This is headless contact and ownership evidence. Inspect the
player view separately for the reach silhouette and clearance.
[Character motion review](../../docs/playbooks/character-motion.md#first-person)

## Measure a named imported hand pose

Use `measure_pose.py` on a cooked imported model before choosing joints or
rest-local axes for a first-person grip. Declare each wrist and its
proximal-to-distal digit chains by exact node name or model node index. Use a
different reference clip for each side when the imported asset supplies
separate left and right hand takes. An explicit index can disambiguate
duplicate names.

```json
{
  "asset": "<cooked model hash>",
  "hands": {
    "left": {
      "wrist": "Wrist.L",
      "digits": {"index": ["Index1.L", "Index2.L", "Index3.L"]},
      "reference": {"clip": "Idle Left", "time": 0},
      "comparison": {"time": 0}
    },
    "right": {
      "wrist": "Wrist.R",
      "digits": {"index": ["Index1.R", "Index2.R", "Index3.R"]},
      "reference": {"clip": "Idle Right", "time": 0}
    }
  }
}
```

```text
python examples/hand-grip/measure_pose.py --binary <poima> --world <world.json> --profile <profile.json> --require-complete
```

A sample without a clip reads the imported rest pose at time zero. For each
resolved joint, the report gives its native local translation, XYZW rotation
and scale, its position in the wrist's affine coordinates, and the span in
world metres from the preceding resolved entry. With a comparison sample, it
also gives local angular change and wrist-coordinate displacement. These are
joint landmarks. Use surface measurements for deformed finger pads.

A wrist must resolve uniquely, and left and right wrist branches must be
disjoint. The report identifies absent, ambiguous, outside-wrist, repeated,
and out-of-order nodes and preserves resolved measurements in a partial
report. A span never bridges an unresolved entry. `--require-complete` emits
the partial report and exits with code 2, so an agent can stop before using it
as input to grip authoring. Use `--windows-interop` when running a native
Windows binary from WSL.

For a native round-trip check, supply your own licensed bilateral model and
the same profile with the `asset` field omitted:

```text
python tests/imported_hand_reference.py --binary <poima> --source <hand-model.glb> --profile <profile.json> --output <fresh-results>
```

The check imports and samples the model, stages separate static rotation
clips from the measured references, and reads the instantiated joint
positions at runtime. It also checks a missing joint and a joint belonging to
the opposite wrist. A rotation clip preserves the chosen local rotations.
Reproducing an animated reference with keyed finger translations or scales
also requires those channels on the destination pose.

## Author selected joints from a reviewed hand pose

Pass a complete `measure_pose.py` report to `author_measured_pose.py`.
Choose one wrist side and the named digit segments you intend to change.
The command checks the supplied cooked asset hash and resamples the named
reference and comparison on that asset. A missing joint, wrong wrist,
incomplete review, or changed report stops before any clip is written.

```json
{
  "asset": "<same cooked model hash as the review>",
  "side": "left",
  "name": "Open-hand adjustment",
  "joints": [
    {"digit": "index", "segment": 2, "sample": "comparison"},
    {"digit": "thumb", "segment": 1, "sample": "reference",
     "adjustment": {"axis": [0, 0, 1], "degrees": 18}}
  ]
}
```

```text
python examples/hand-grip/author_measured_pose.py --binary <poima> --world <world.json> --review <review.json> --recipe <recipe.json>
```

Segments are one-based in the reviewed proximal-to-distal chain. Each one
takes its local rotation from the selected sample. An optional unit-axis
adjustment applies a signed rotation in that joint's reviewed local axes.
The native cooker appends a zero-time rotation clip to a derived model,
retains the existing clips, and emits only the selected joints as tracks.
The returned asset and clip can be sampled or instantiated through the
ordinary native animation APIs. Unselected joints use their original rest
pose when sampling this standalone clip. Original authored clip transforms
remain available on their existing indices.

To layer the pose over existing playback, also supply
`"compatible_clips": [<base clip index>]` in the recipe. This uses the
existing static-grip compatibility checks and returns a separate masked
override layer at weight zero. The recipe rejects a compatible clip that
keys translation or scale on any selected joint. Use
`--windows-interop` when running a Windows binary from WSL.

## Probe a fingertip against a planar handle

`probe_fingertip.py` selects a candidate pad from a cooked skinned mesh. Give
it a wrist, a distal joint below that wrist, and a reference pose with the
pad's outward direction. It keeps faces whose three vertices each meet the
declared distal influence threshold and whose winding falls within 60 degrees
of that direction. It starts at the retained face with the farthest centroid
along the parent-to-distal axis and follows shared cooked edges within
`tip_depth` of that centroid. Split index seams can limit the patch. Review
the returned face ordinals before using a patch for grip authoring.

Write a JSON profile with the cooked asset identity and the selected node and
primitive. Use exact joint names or cooked joint indices. In both the
`reference` and `pose` objects, give a time in seconds and optionally a clip
name or index. Use `{"time": 0}` for model rest.

```json
{
  "asset": "<replace with the cooked SHA-256>",
  "mesh": {"node": 52, "primitive": 0},
  "wrist": "hand.L",
  "distal": "index3.L",
  "reference": {"time": 0},
  "pose": {"time": 0},
  "facing": [0, -1, 0],
  "minimum_weight": 0.65,
  "tip_depth": 0.008,
  "handle": {
    "center": [-0.117, -0.2003, -0.563],
    "normal": [0, 1, 0],
    "tangent": [1, 0, 0],
    "half_extents": [0.012, 0.012],
    "tolerance": 0.00025
  }
}
```

```sh
python3 examples/hand-grip/probe_fingertip.py --binary /path/to/poima \
  --world /path/to/world.json --profile fingertip.json
```

The handle is a finite rectangular face in the sampled model coordinate
system. Its first half extent follows the tangent and its second follows the
cross product of the outward normal and tangent. Distances are in metres.
The selection stays fixed across sampled poses. Each face reports nine
deterministic barycentric samples, including vertices, edge midpoints and the
centroid. Samples whose perpendicular projections miss the face report
`outside_face`. Samples on the face apply the declared tolerance to the
signed gap. `overlap` means a sampled point fell behind the outward plane.
The counts cover this selected patch and give no whole-hand or closed-mesh
penetration verdict.

For a committed comparison, pass these triangle ordinals and barycentric
coordinates to [`runtime.surface.measure`](../../docs/SURFACE_MEASUREMENTS.md)
at the matching tick with the live drawable and handle IDs. The repeatable
native fixture checks positive, zero and negative signed gaps and compares
the same indexed points against actual committed skinning.

```sh
python3 tests/hand_fingertip_patch.py --binary /path/to/poima \
  --output /path/to/new-check-directory
```

Add `--windows-interop` when invoking a Windows binary from WSL.

## Review wrist and finger limits against neutral

Use `review_limits.py` to inspect the committed pose of an existing
`AnimationRig` at tick zero of a fresh native session. Set the rig's authored
clip, time, and any layers to the pose you want to inspect. The tool checks
the cooked asset identity and resolves the selected wrist and each joint by
exact name or cooked index. Choose the wrist itself and its digit joints.
For the opposite hand, repeat with its wrist and calibration.

Select a neutral source pose on that cooked asset. Use `{"time": 0}` for
model rest or `{"clip": "Neutral", "time": 0}` for a named clip. The neutral
and committed rotations are compared in each joint's own parent space.
Declare a hinge or a swing/twist cone per joint in radians. Supply
`limit_frame` as a normalized XYZW quaternion when the joint's calibrated
hinge axis differs from local X. The engine checks the limits and computes
the rotation fit. See [committed joint angles](../../docs/JOINT_POSE_CHECKS.md)
for the frame convention, numeric bounds, and indeterminate chart behavior.

```json
{
  "rig": "00000000000000000000000000000001",
  "asset": "<replace with the cooked SHA-256>",
  "wrist": "hand.L",
  "neutral": {"time": 0},
  "joints": [
    {
      "joint": "hand.L",
      "limits": {"kind": "swing_twist", "swing_y": 0.4, "swing_z": 0.3, "twist_min": -0.3, "twist_max": 0.3}
    },
    {
      "joint": "index3.L",
      "limits": {"kind": "hinge", "minimum": -0.1, "maximum": 0.6}
    }
  ]
}
```

```sh
python3 examples/hand-grip/review_limits.py --binary /path/to/poima \
  --world /path/to/world.json --profile limits.json --require-within
```

Start with rig- and action-specific calibration. An off-axis hinge flag
identifies unwanted sideways bending, while twist and swing clamps identify
excursions beyond the corresponding range. Each flagged joint includes
the suggested local rotation and shortest correction. The tool also gives
degree summaries and retains the native radians and fit details. Inspection
leaves the authored pose unchanged. Use the fingertip patch check for
sampled surface contact, and examine motion and the viewmodel separately.
With `--require-within`, exit code 2 indicates an out-of-limit or
indeterminate result. The JSON report is still available. Add
`--windows-interop` when invoking Windows from WSL.

To verify the command with a licensed imported rig, the fixture cooks one
admitted pose and one deliberately broken pose from the rig's rest locals.
It checks a mix of twist and off-axis finger swing, wrist cone overflow, an
untouched neighbor, and an invalid outside-wrist selector. It saves the
authored controls, reports, and native request/response records.

```sh
python3 tests/imported_hand_limits.py --binary /path/to/poima \
  --source /path/to/licensed-hand.glb --output /path/to/new-review \
  --wrist hand.L --finger index3.L --neighbor index2.L --outside-wrist index3.R
```

### Review moving grips

Set the authored rig to a playing clip or layered pose and add `--ticks 60`
to review startup and every committed fixed step through tick 60. Use up to
240 steps. The command starts a fresh native session and advances it without
player input. Leaving off the option, or passing zero, gives the single-pose
report. For a paused rig, fixed steps can keep the pose constant.

The sequence report includes the native result at every tick, the first
joint outside its limit, and each joint's largest rotation from neutral
and largest suggested correction. Ties keep the first observed tick and
the submitted joint order. Counts cover joint observations across all
sampled ticks. Indeterminate observations retain their native reason and
are included in the exit-code check. The first violation names an
out-of-limit joint when one was observed. With `--require-within`, a fault
between passing endpoints still returns exit code 2.

Add `--motion-clip "Clip name"` to the imported qualification example above
to step an existing animated source clip. The same fixture also prepares
a separate control with a short out-of-limit fingertip excursion between
two accepted poses and checks that the neighboring joint stays unchanged.
The report samples discrete commits. Use normal-speed playback and
viewmodel framing to review the visible motion.

Add `--summary-only` for a compact report with the same limit verdict, first
violation, and per-joint peaks. It also gives the sampled tick range and the
number of ticks in each verdict. The `counts` field still counts individual
joint observations. The command reads every fixed step and keeps only the
running totals and peaks. Omit the flag to retain the per-tick rows for
diagnosis. Both modes use the same `--require-within` exit status.

```sh
python3 examples/hand-grip/review_limits.py --binary /path/to/poima \
  --world /path/to/world.json --profile limits.json --ticks 240 \
  --summary-only --require-within
```
