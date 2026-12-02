# Optional animation source package

<!-- SPDX-License-Identifier: Apache-2.0 -->

`Poima.Animation.GripWeightMotion` computes an interruptible normalized
weight for a static pose layer. Use it to close or open a calibrated grip
while native playback moves the arm and body. The helper is deterministic
for a given motion plan and elapsed fixed tick, and has no dependency on the
native engine or the gameplay SDK. The game's callback owns layer commands
and save state.

## Add to a creator project

Copy this directory from the Poima source checkout into your trusted game
source tree. The normal creator scaffold puts its project at
`gameplay-src/Game.csproj`. With the copied package at
`packages/animation/` beside `gameplay-src/`, add this to the game project
file:

```xml
<ItemGroup>
  <ProjectReference Include="../packages/animation/Poima.Animation.csproj" />
</ItemGroup>
```

Use the game's usual .NET 10 and Poima gameplay SDK configuration, including
the [installed authoring pack](../../docs/AUTHORING_TOOLS.md) where applicable.
The source package is available from the repository. The installed authoring
pack does not supply it, so keep the referenced directory with the project
when moving or archiving its sources. The creator's guarded
[gameplay source editor](../../docs/CREATOR_GAMEPLAY.md#write-compiled-c-gameplay)
writes C# files under `gameplay-src/`. Adding a project reference is an
ordinary trusted project-file edit outside that editor. If you can only
edit C# sources, you can include the contents of `GripWeightMotion.cs`
directly as a source file in `gameplay-src/` instead. Use one of these
consumption paths per game.

For CoreCLR, keep `Poima.Animation.dll` and the game dependency manifest
alongside the game DLL in its build output. The NativeAOT publisher builds
the game project with its project references. Export consumes the resulting
[adopted gameplay artifact](../../docs/PROJECT_GAMEPLAY_ADOPTION.md) and its
declared runtime payloads. Source files are needed for rebuilding the game
and are not part of that gameplay artifact. The
[Windows NativeAOT check](../../docs/evidence/interruptible-hand-grip.md#windows-nativeaot-export)
ran the actual relocated bundle and resumed a saved reversal without the
original source tree.

## Control a static grip

Configure a dedicated override layer with a paused, zero-duration grip clip.
Use the [static grip example](../../examples/hand-grip/README.md) to stage the clip
and mask, and use its game module as a reference for integrating the helper.
A game using `GameContext.SetAnimationLayer` declares `IMaskedAnimationGame`.
While the game owns the weight, keep other commands off the same slot and send
the same frozen clip controls on each update. The helper does not modify clip
time, other layer slots, attachments, or IK.

On a new target, sample the outgoing plan at its current elapsed tick and
use the returned weight and velocity to construct the next
`GripWeightMotion`. Commit its next weight on the next fixed tick. The helper
ramps to a cruise speed before slowing to an exact endpoint with zero
velocity. It may briefly continue in the previous direction when the target
reverses. The shorter entry ramp near a bound keeps the weight in `[0, 1]`.
Use a duration from 1 to 3,600 ticks.

Store the plan's source weight, source velocity, target, duration and
elapsed tick as primitive game state fields. Reconstruct the plan after
restoring. The helper has no hidden state, so the same committed plan and
elapsed tick produce the same next weight with the same implementation.
See the [CoreCLR qualification](../../docs/evidence/interruptible-hand-grip.md)
for save replay, layer ownership and motion timing.
