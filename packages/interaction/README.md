# Focused interaction

Install `poima.interaction` through the guarded source package interface,
or copy `FocusedUse.cs` from `authoring-sources/interaction` into
`gameplay-src/interaction` in a Windows Creator project. The starter's
SDK-style project compiles the file with the rest of the gameplay sources.
If your project lists compile inputs explicitly, add the source file.

In the engine checkout you can also reference `Poima.Interaction.csproj`.
Set `PoimaGameplayAssembly` to the matching SDK assembly when building it
outside the engine source tree.

Call `FocusedUse.Probe` during gameplay Tick with the actor, the native
camera entity, a span of up to 64 eligible collider IDs and the reach in
metres (0.001–10,000). Use the actual collider entity as the target. The probe
casts one ray from the current camera position along its forward axis, ignoring
the actor. `Miss` means the ray hit nothing. `Blocked` retains the first
hit outside the target catalog. `Target` retains a hit on an eligible entity.
An empty catalog can still report the first blocker.

```csharp
using Poima.Interaction;

// Inside Tick, with the actor, camera and warning bell IDs from authored state.
var focus = FocusedUse.Probe(context, actor, camera, [bell], 2.5);
if (focus.IsTarget && context.Pressed(actor, GameAction.Use))
{
    // Change the objective and play the bell cue.
}
```

Use the same result to show the prompt and accept the input edge. Gameplay
owns availability, input, feedback and durable state. Test an in-range
hit, an intervening blocker and an out-of-range attempt with the actual
camera and collision shapes. The
[Trail Signal example](../../examples/signal-feedback/README.md) connects an
accepted Use to a saved objective, two particle bursts and a short chime.

## Build a pickup and handoff

Give the pickup prop and receiving counter distinct collider entity IDs. Place
their visible surfaces within reach of the standing first-person camera. Use a
kinematic root with a box collider for the parcel if you want to move the same
physical prop at pickup and handoff. Child meshes can follow it. Keep the
counter static. Choose an out-of-route parking position for the prop while it is
in inventory and a final pose at the counter. For a box that sits upright, add
its vertical half-extent to the counter's top height to get the final center.

In the game state, use an integer `Stage` initialized to 0. Stage 1 means the
actor carries the parcel and stage 2 means the route is complete. Keep optional
pickup and delivery counts as separate fields so a verification check can detect
duplicate actions. The engine saves these registered fields and the native
kinematic body together. An inventory label can show the carry state without
placing the prop in the first-person view.

In `Tick`, supply the actor, camera, parcel and counter IDs and the two positions
from your authored route. Reuse the same focus for your prompt and Use edge.

```csharp
var focus = FocusedUse.Probe(context, actor, camera, [parcel, counter], 2.0);
if (context.Pressed(actor, GameAction.Use) && focus.IsTarget && focus.Hit is RayHit hit)
{
    if (state.Stage == 0 && hit.Entity == parcel)
    {
        context.MoveKinematic(parcel, parkedPosition, Quaternion.Identity, parkTicks);
        state.Stage = 1;
    }
    else if (state.Stage == 1 && hit.Entity == counter)
    {
        context.MoveKinematic(parcel, deliveredPosition, Quaternion.Identity, handoffTicks);
        state.Stage = 2;
    }
}
```

Use `System.Numerics.Quaternion` for the rotation and the SDK's `Vector3d` for
the positions. Choose positive durations in ticks within the published
[kinematic speed limit](../../docs/PHYSICS_INTERACTIONS.md#move-inspect-and-replay).
Update the prompt according to stage and focus. At the counter during stage 0,
explain that the parcel must be collected first. After the handoff, show
completion and leave stage 2 stable on later Use presses.

For an aim mark, make a full-viewport panel with `width` and `height` at
100 percent, `direction: column`, `align: center`, `justify: center` and
`hit_test: pass_through`. Place a small fixed-size flow label inside it with
centered text and zero padding. Center the label box so its mark does not
inherit a half-label offset from the viewport center. Confirm the label bounds
with `world.ui.layout` and check the rendered view at the playback dimensions.
Show the objective and an actionable prompt during play. Give movement and
checkpoint controls a brief introduction and an accessible help action.
[Native UI authoring](../../docs/GAME_UI.md#authored-layout-and-styling)

### Save and verify the carried parcel

Request a checkpoint on the successful transition into stage 1 when
`context.Saves.Enabled` is true. Track the returned save ticket and inspect its
terminal result before showing a saved confirmation. Provide a Continue action
that requests the same slot. A successful load replaces the native session.
Release old inputs and resume the standalone player with a click or Start.
[Checkpoint operations](../../docs/GAMEPLAY_SAVES.md#loading-and-continued-play) ·
[Named input actions](../../docs/INPUT_ACTIONS.md)

Run the following cases with ordinary semantic movement and Use inputs in the
exported game.

- Aim at the parcel beyond reach. Then aim from within reach with a solid
  screen between the camera and the parcel. Check that the ray hits the screen
  and Use leaves the pickup count at zero.
- Aim at the counter before collecting the parcel. Check that the feedback asks
  for the parcel and the stage and delivery count stay at zero.
- Pick up once, check the carry label, walk to the counter and hand off once.
  Repeat Use at both stops. Check counts, completion and the final parcel pose.
- With a save root configured, exit the player after the carrying checkpoint
  succeeds. Start a fresh packaged process and activate Continue. Compare the
  restored stage, player pose and parcel pose against the checkpoint, then
  complete the same handoff. Retain the exact module, bundle and suite
  identities with the results.
- Replay the pickup, arrival while carrying and completed handoff in the
  Windows player. Check that the counter stays visible while carrying and that
  the parcel rests on it after delivery.

Publish the module using the matched gameplay SDK and Native AOT toolchain,
then attach the artifact and export. The portable player runs the compiled
artifact with its packaged native runtime. The suite can verify pickup and
handoff outside the editor. Use a separate save-enabled process check for
checkpoint continuation because `game verify` disables saves.
[Publish and attach](../../docs/CREATOR_GAMEPLAY.md#publish-and-attach) ·
[Exported game verification](../../docs/GAME_VERIFICATION.md)
