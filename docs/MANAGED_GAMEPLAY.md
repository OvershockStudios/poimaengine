# C# gameplay in the native runtime

Poima can load handwritten C# into its native EnTT/Jolt runtime, inspect and edit typed gameplay fields, and replace game code while retaining compatible state. The example uses the same native collider queries and kinematic motion as the CLI: press **E** while looking at the sliding door to open it. Agents can submit the same `use` action through headless steps or Vulkan replay.

The integrated gameplay SDK supplies one `Game<TState>` module per runtime, with input, entity observation, raycasts, kinematic movement, sound events, animation control, opt-in [character movement](CHARACTER_INPUT.md), [static NPC navigation](NAVIGATION.md) and [hierarchical instance resolution](RUNTIME_INSTANCES.md) and [native player preferences](COMPILED_PLAYER_SETTINGS.md). C++20 remains the engine language. CoreCLR supplies JIT compilation and garbage collection during development. A bounded [Native AOT distribution route](NATIVE_GAMEPLAY.md) compiles the same game source for Linux and Windows. [Custom components](CUSTOM_COMPONENTS.md) provide native-owned per-entity data with generated C# accessors, including supported [bounded collections](COMPONENT_COLLECTIONS.md). Production deployment qualification and the complete SDK remain unfinished.

Opt-in [camera pose controls](CAMERA_POSES.md) separate committed base aim from
world-camera and foreground effects. The optional [FPS feedback package](../packages/fps/README.md)
provides procedural springs, sway, bob, shake and authored/seeded/hybrid recoil.

Opt-in [persistent field metadata](GAMEPLAY_PERSISTENCE.md) assigns stable IDs and literal defaults to global state without changing normal initialization or the current exact-save restore rules.

Opt-in [callback allocation and GC metrics](MANAGED_CALLBACK_METRICS.md) help
investigate C# callback costs without forcing collection or changing saved state.

## Committed water sampling

Implement `IWaterSampleGame` to call `context.SampleWater(point)` in
`Tick`. The required feature is `water_sample_v1` at service epoch 7,
616 bytes. Other modules keep their individually negotiated service prefixes.

Use world coordinates in metres, finite on each axis and within ±1,000,000.
A runtime allows 64 native point reads per gameplay tick. The sample describes
water committed at the start of the tick. An exchange staged earlier in
the same tick can change reservoir contents the game may exchange again, while
a water point read continues to see the original water surface. The next tick
sees committed changes.

`RegionActive` indicates a bound water region. `Column` is present where the
point's XZ coordinates lie in a finite grid, its authored offshore extension
or a placed reservoir, in that order. It contains the kind, floor and surface
heights, depth and surface normal. Flat columns use an up normal.
`IsSubmerged` requires Y at or above the floor and strictly below the surface.
`SubmersionMeters` is the vertical surface clearance when submerged and zero
elsewhere. The nullable current in metres per second is available only for
submerged finite-grid points with a configured current model. A measured zero
current is distinct from an unavailable sample.

[Filling Habitat](../examples/filling-habitat/README.md) exercises the read in
a changing basin and checks the same-tick reservoir rule and cold continuation.

## Build

From the repository root, obtain the optional workspace-local Linux .NET SDK if it is absent:

```sh
python3 scripts/bootstrap_tools.py --only dotnet
.cache/toolchains/dotnet-10.0.404/dotnet build managed/Poima.ManagedBridge/Poima.ManagedBridge.csproj -c Release
.cache/toolchains/dotnet-10.0.404/dotnet build examples/managed/DoorGame/Poima.DoorGame.csproj -c Release
cmake --preset runtime-headless -DPOIMA_ENABLE_MANAGED_GAMEPLAY=ON \
  -DPOIMA_ENABLE_GAME_UI=ON \
  -DPOIMA_DOTNET_HOST_HEADERS="$PWD/.cache/toolchains/dotnet-10.0.404/packs/Microsoft.NETCore.App.Host.linux-x64/10.0.15/runtimes/linux-x64/native"
cmake --build --preset runtime-headless
ctest --preset runtime-headless
```

For the Windows player, configure and build `windows-runtime` with the same `-D` options after completing the [Windows toolchain setup](BUILD.md). The pinned host headers contain both Windows and Linux definitions. Use headers matching the selected SDK. Each verification record identifies the SDK and runtime used for its measurements. The basic `headless`, `runtime-headless` and Windows presets leave managed gameplay and game UI off by default. The [Linux game profile](BUILD.md#headless-game-systems-on-linux) enables both with simulation, navigation and audio. The authoring-only `headless` build needs no .NET installation. Enable the UI option for samples that author native panels or controls, including Collection Room and Patrol Room.

An [installed format-v2 authoring pack](AUTHORING_TOOLS.md#compile-and-reload-with-coreclr)
provides the binary SDK, component analyzer and matching CoreCLR bridge without
engine-project references. Its .NET SDK/runtime remain explicit prerequisites.

Keep the bridge's output directory together, including `Poima.Gameplay.dll`, its dependency metadata and `Poima.ManagedBridge.runtimeconfig.json`. The game assembly is portable IL; the native executable must load a CoreCLR installation for its own operating system. Example hostfxr paths:

| Native engine | Explicit hostfxr path |
| --- | --- |
| Linux x64 | `.cache/toolchains/dotnet-10.0.404/host/fxr/10.0.15/libhostfxr.so` |
| Windows x64 | `C:/Program Files/dotnet/host/fxr/10.0.14/hostfxr.dll` |

No runtime is installed or redistributed by the engine build. Hostfxr and the stable bridge remain loaded for the process lifetime. Changing their selected paths requires restarting the engine process; only game assemblies are replaced during gameplay reload.

## Use the editor

The [C# Gameplay window](EDITOR_GAMEPLAY.md) configures a compiled development assembly for Play, exposes typed live values, and reloads compatible builds while paused. The desktop package includes its development runtime and stable bridge. Source compilation remains an external IDE or `dotnet build` step.

## Write gameplay

The [complete sliding-door sample](../examples/managed/DoorGame/DoorGame.cs) references only `Poima.Gameplay` and ordinary .NET types. It does not require C++, unsafe code, renderer internals or JSON inside its update. Its structure is:

```csharp
using Poima;

public struct CounterState
{
    public EntityId Player;
    public int Uses;
}

[GameModule("my-game.counter")]
public sealed class CounterGame : Game<CounterState>
{
    public override void Initialize(ref CounterState state)
    {
        state.Player = new EntityId(0, 100);
    }

    public override void Tick(ref CounterState state, GameContext context)
    {
        if (context.Pressed(state.Player, GameAction.Use)) ++state.Uses;
    }
}
```

`TState` has sequential unmanaged layout and 1–128 public mutable fields, totaling at most 65,536 bytes. Supported fields are `int`, `long`, `float`, `double` and `EntityId`. Floating values must remain finite. The protocol represents `long` as a decimal string to preserve all 64 bits and `EntityId` as 32 hexadecimal digits. Booleans, strings, arbitrary nested structs and collections are not yet supported state fields; the door uses an integer for its open/closed state. Game classes cannot have instance fields. Put authoritative mutable data in `TState` so the runtime can migrate, inspect and roll it back.

`GameContext` is borrowed for the current call. It exposes:

| API | Behavior |
| --- | --- |
| `Tick`, `DeltaTime` | Current tick before its physics update, and a fixed 1/60 second interval. |
| `Inputs`, `Pressed(entity, action)` | Current controller inputs; `Jump` and `Use` are press edges. |
| `Get(entity)` | Live world transform, velocity, body motion kind and remaining motion ticks. |
| `Raycast(origin, direction, distance, ignore)` | Closest collider hit, or null; see the [native ray contract](PHYSICS_INTERACTIONS.md). |
| `PlaySound(emitter, gain)` / `StopSound(voice)` | Create/stop a native voice in the gameplay transaction. [Event contract](AUDIO_EVENTS.md) · [Verify logical sound feedback](GAME_VERIFICATION.md#check-logical-sound-feedback) |
| `BurstParticles(emitter, count)` | Stage a [particle burst](PARTICLES.md#trigger-a-burst-from-gameplay) at the emitter's final pose in the tick. Requires `IParticleBurstGame`. |
| `PlaceSurfaceMark(receiver, origin, direction, distance, style, source)` | Stage a [persistent material mark](SURFACE_MARKS.md#place-marks-from-gameplay) using a world ray or the completed frame of a source entity. Requires `ISurfaceMarkGame`. |
| `PlaceDirectionalSurfaceMark(receiver, origin, direction, distance, style, travelDirection, source)` | Align the first axis of a [surface mark](SURFACE_MARKS.md#place-marks-from-gameplay) to the projected direction of travel. Requires `IDirectionalSurfaceMarkGame`. |
| `PlaceTexturedSurfaceMark(profile, receiver, origin, direction, distance, style, travelDirection, source)` | Apply a [frozen stamp mask](SURFACE_MARKS.md#author-a-mask-profile) to a directional surface mark. Requires `ITexturedSurfaceMarkGame`. |
| `PlaceTimedSurfaceMark(receiver, origin, direction, distance, style, travelDirection, lifetimeTicks, overflow, source, profile)` | Place a [temporary surface mark](SURFACE_MARKS.md#expire-and-recycle-marks) with optional recycling. Requires `ITimedSurfaceMarkGame`. |
| `AdvanceSurfaceWetness(firstQuantum, rainNanometers)` | Stage up to 64 seconds of rain and drying on authored [wettable surfaces](SURFACE_WETNESS.md). Requires `ISurfaceWetnessGame`. |
| `MoveKinematic(entity, position, rotation, ticks)` | Queue a validated native kinematic target for this tick. |
| `GetTwoBoneIk(entity, slot)` | Tick-only current controls and phase-dependent pose diagnostics; requires independent `ITwoBoneIkGame`. |
| `SetTwoBoneIk(entity, slot, target, pole, enabled, space, weight)` | Stage complete persistent controls for a configured chain slot; requires `ITwoBoneIkGame`. |
| `GetAnimation(entity)` | Copy native playback and active transition state; null for an existing non-rig entity. |
| `SetAnimation(entity, clip, time, speed, loop, playing, blendTicks)` | Queue complete native playback state and an optional fixed-tick crossfade for this tick. |
| `SetAnimation(entity, clip, transitionMode, time, speed, loop, playing, blendTicks)` | Opt-in versioned command selecting `Crossfade` or `Inertial`; requires `IInertialAnimationGame`. |
| `GetAnimationExtended(entity)` | Opt-in copied playback state with nullable active mode/progress; requires `IInertialAnimationGame`. |
| `GetAnimationLayer(entity, slot)` | Copy one configured slot, including playback, immutable mode/mask count and weight ramp; requires `IMaskedAnimationGame`. |
| `SetAnimationLayer(entity, slot, clip, weight, ...)` | Queue complete playback and target weight for a configured slot; requires `IMaskedAnimationGame`. |
| `SetAnimationSpeed(entity, speed)` | Stage a phase-preserving base-clock rate change; requires `IAnimationRateGame`. |
| `SetAnimationLayerSpeed(entity, slot, speed)` | Stage a rate change for a configured layer without changing its weight ramp; requires `IAnimationRateGame`. |
| `FindNavigationPath(agent, goal, corners, extents, maxPolygons, maxNodes)` | Copy a bounded route from the live character foot position; Tick-only and requires `INavigationGame`. |
| `ResolveNode(instanceRoot, templateNode)` | Resolve a `TemplateNodeId` to a live or noncanceled reserved member ID; requires `IHierarchicalInstancesGame`. Resolution does not publish a reserved entity or enable committed reads. |
| `GetPlayerPreferences()` | Read committed configuration and cached native observations; Tick/Control, requires `IPlayerPreferencesGame`. An unattached player reports unavailable. |
| `TryStagePlayerPreferences(patch)` | Prepare one guarded patch for the whole native step or Control boundary; publication follows successful validation, not the callback. |
| `GetPlayerPreferenceResult(ticket)` | Query staged or retained accepted configuration without reapplying it; hardware application and presentation remain separate observations. |

Controller look is applied before C# runs, so a use action in the same tick sees the new camera direction. Gameplay then runs before physics advances. Queued motions are validated together before application, with at most 128 per tick. Duplicate targets, invalid bodies and exceeding native speed/duration limits fail the batch. Explicit caller motion and gameplay may not target the same body on the first tick of a batch. Movement is held for a step/replay segment; look, jump and use apply only on its first tick. Read-only entity queries during gameplay see the current state, not the eventual result of queued motion.

Use the optional [focused interaction package](../packages/interaction/README.md)
when a camera ray should select one of the game's usable colliders. The
package reports a hit on a different collider separately from an empty ray.
Combine a valid target
with the same tick's Use edge before staging gameplay effects.

Use the optional [dialogue package](../packages/dialogue/README.md) to route
authored lines and choices. Keep its node ID, revision and last transition
tick in saved game state. Stage the matching subtitles, animation and sound
in the same callback when a transition succeeds.

This is trusted local project code. Do not retain borrowed pointers, start background gameplay work or store authoritative state in statics/external objects. Native-state rollback cannot undo file writes, subscriptions, static variables or other external side effects. Managed exceptions become structured engine errors; this is not a sandbox for arbitrary assemblies.

## Control animation from C#

Version 0.0.34 exposes the same native playback and crossfade contract used by agents and the Inspector. `GetAnimation(entity)` returns copied playback state with an optional active transition. An existing entity without an animation rig returns null; an unknown entity is an error. `SetAnimation` takes the rig wrapper identity, a nullable clip index, time in seconds, speed, loop/playing flags and `blendTicks`. Null selects the authored rest pose; zero blend duration switches immediately. Defaults are time 0, speed 1, looping and playing enabled, and no fade. An explicit negative clip index is invalid; use null for rest. Time, speed and duration use the same bounds as native commands.

```csharp
// Issue on a state change or input edge, rather than restarting every tick.
if (context.Pressed(state.Player, GameAction.Use))
    context.SetAnimation(state.Rig, clip: 1, blendTicks: 12);
```

The [animation sample](../examples/managed/AnimationGame/AnimationGame.cs) shows this inside a complete module. Durations use the engine's 60 Hz simulation clock: 12 ticks is 0.2 seconds. Clip speed changes playback time, not blend duration. Crossfade interruption freezes the current blended local pose as the new source. This preserves pose continuity without guaranteeing continuous velocity or foot contact; see [native animation](RUNTIME_ANIMATION.md) for the complete limits.

Version 0.0.56 adds an opt-in overload for native inertial transitions. Declare `IInertialAnimationGame` on the game class, then pass `AnimationTransitionMode` as the third argument. The original seven-parameter overload remains unchanged: numeric-time calls, including third-argument `0` and `default`, continue to select the legacy crossfade command. The enum overload requires the marker even when selecting `Crossfade`.

```csharp
using Poima;

public struct MyState { public EntityId Player, Rig; }

[GameModule("my-game.inertial-animation")]
public sealed class MyGame : Game<MyState>, IInertialAnimationGame
{
    public override void Initialize(ref MyState state)
    {
        state.Player = new EntityId(0, 100);
        state.Rig = new EntityId(0, 1000);
    }

    public override void Tick(ref MyState state, GameContext context)
    {
        if (context.Pressed(state.Player, GameAction.Use))
            context.SetAnimation(state.Rig, 1,
                AnimationTransitionMode.Inertial, blendTicks: 18);
    }
}
```

Replace the example IDs with a controller and rig wrapper in your world, and select a valid clip index before running. Inertial transitions estimate outgoing motion from distinct committed samples and decay one finite-time correction toward the destination; they do not guarantee foot locking, matched phases or zero overshoot.

`GetAnimationExtended(entity)` returns nullable `AnimationStateExtended`. Its `State` is the same legacy playback/transition projection returned by `GetAnimation`; `Mode` and `Progress` are null when no transition is active. For an active transition, `Progress` is elapsed ticks divided by duration, rather than a clip's contribution to the pose. An existing non-rig entity returns null; an unknown entity is an error. These reads retain the committed-state timing described below.

Calls made during `Tick` queue commands. Repeated queries in that callback observe the current native state, not queued writes. Commands apply after the callback and before the physics update, then animation advances with the simulation tick. Explicit caller commands from `runtime.step` have already applied before gameplay runs. If caller and gameplay target the same base clock or the same configured layer on that first tick, the entire batch fails instead of choosing a winner. Duplicate gameplay targets also fail. Base and distinct layer slots on the same rig can coexist. Caller and gameplay together may submit at most 64 complete-animation and rate writes on the first tick; subsequent ticks allow at most 64 combined gameplay writes each.

Invalid commands, failed curve samples and managed exceptions restore animation clocks, interrupted-pose buffers, inertial corrections/output history, local poses, physics, sounds and native-owned gameplay fields to the start of the batch. This covers a failure several ticks into one step request. It cannot undo external side effects made by managed code. Compatible CoreCLR code reload leaves the native animation clocks, history and in-progress transitions intact.

The native service compatibility baseline remains epoch 7 (176 bytes), including the [gameplay save](GAMEPLAY_SAVES.md), [component](CUSTOM_COMPONENTS.md), [lifecycle](GAMEPLAY_LIFECYCLE.md) and [UI control](GAME_UI.md) extensions. Inertial-only marked games additionally require `animation_inertial_v1` and a 192-byte service prefix with separate versioned animation callbacks. Masked games require both animation features and the 208-byte prefix described below. Unmarked games retain the exact 176-byte view; existing callback structures and signatures do not grow. The bridge and SDK remain a matched pair.

With a matched SDK/bridge, load-time negotiation checks the marker before game construction and `Initialize`. An unavailable extension rejects the marked game; arbitrary assembly/module initialization and native-library loader side effects remain outside that guarantee. Callback entry revalidates the required prefix before reading the extension. Requirements stay outside the game-state schema and save fingerprint. Supported required profiles are 176 baseline, 192 named inertial, 208 named masked layers plus inertial, 216 named character input, 224 named navigation, 232 named hierarchical instances, 256 named player preferences, 264 named input actions, 272 named hit regions, 288 named two-bone IK, 304 named root motion, 320 named camera lenses, 336 named character stance, 352 named IK end orientation plus IK, 368 named grounding control plus orientation and IK, and 376 named animation rate plus inertial; combined games declare every required feature. A later compatible host may advertise additional available services while preserving these prefixes. See the [artifact contract](NATIVE_GAMEPLAY.md#artifact-contents) and historical [0.0.56 qualification](evidence/m2-managed-inertial.json). Animation graphs and general full-body locomotion remain unfinished. Bounded planar controller root motion has its own [frozen binding and content policy](ROOT_MOTION.md). Two-bone IK is a bounded post-animation chain solver described [separately](TWO_BONE_IK.md). Explicit [import-time rotation retargeting](ANIMATION_RETARGETING.md) is separate from runtime playback.

## Change playback speed from C#

Declare `IAnimationRateGame`, which inherits `IInertialAnimationGame`, to use
`context.SetAnimationSpeed(rig, speed)` or
`context.SetAnimationLayerSpeed(rig, slot, speed)` during `Tick`. Speed must be
finite within `0..8`; a layer must be a configured slot in `1..4`. These writes
preserve the current phase, outgoing source, inertial corrections and original
fade deadline. They do not seek, resume stopped playback or restart layer
weight ramps. Use the existing complete setters for those changes.

The named `animation_rate_v1` extension requires epoch 7 and a 376-byte service
prefix, including its inherited `animation_inertial_v1` requirement. It appends
one setter after the unchanged 368-byte prefix. Rate-only layer writes do not
require the masked-layer marker; existing layer getters and complete layer
setters still require `IMaskedAnimationGame`. Cached getters see committed
state, and rate writes share complete-animation quotas, conflicts and rollback.
A same-speed command remains an admitted write but does not reanchor its clock.

See [animation rates](ANIMATION_RATES.md) for the service layout, zero-rate and
root-motion behavior, and conditional nested animation-state version 9. This
API contract does not extend any recorded shipping or platform qualification.

## Control masked layers from C#

Version 0.0.58 adds `IMaskedAnimationGame`, which inherits `IInertialAnimationGame`. The marker requests `animation_layers_v1` together with `animation_inertial_v1` and a 208-byte services prefix before construction. Inertial-only games retain 192 bytes; unmarked games retain 176. The original getters and both `SetAnimation` overloads continue to select the base clock.

```csharp
using Poima;

public struct CharacterState { public EntityId Player, Rig; }

[GameModule("my-game.masked-animation")]
public sealed class CharacterGame : Game<CharacterState>, IMaskedAnimationGame
{
    public override void Initialize(ref CharacterState state)
    {
        state.Player = new EntityId(0, 100);
        state.Rig = new EntityId(0, 1000);
    }

    public override void Tick(ref CharacterState state, GameContext context)
    {
        AnimationLayerState? layer = context.GetAnimationLayer(state.Rig, 1);
        if (layer.HasValue && context.Pressed(state.Player, GameAction.Use))
            context.SetAnimationLayer(state.Rig, 1, clip: 2, weight: 0.8,
                transitionMode: AnimationTransitionMode.Inertial,
                blendTicks: 12, weightBlendTicks: 18);
    }
}
```

Replace the IDs with your controller and rig wrapper, author `AnimationRig.layers` slot 1, and select a valid clip index. Slots are 1–4. A valid slot missing from an existing entity, including an existing non-rig entity, returns null. Dead/unknown entities and invalid slots fail; setters also reject an unconfigured slot.

`AnimationLayerState` exposes `Slot`, immutable `Mode` and `MaskNodes`, `Playback.State`, nullable active clip `Playback.Mode`/`Progress`, effective `Weight` and `TargetWeight`, and optional `WeightTransition` with `StartTick`, `DurationTicks`, `ElapsedTicks`, `Source` and `Target`. The getter validates the known native reply before exposing these values. It does not return full masks, references or pose history.

`SetAnimationLayer(entity, slot, clip, weight, transitionMode, time, speed, loop, playing, blendTicks, weightBlendTicks)` stages a complete playback and target-weight replacement during Tick. Defaults are crossfade mode, time 0, speed 1, loop/playing true and both durations zero. Null clip selects rest. Weight is finite 0–1; both durations are 0–3,600 ticks. Frozen masks, layer mode and additive references remain authored data. Writes share the committed-read timing, 64-command budget, target conflicts and whole-batch rollback described above. A weight ramp preserves its effective value on interruption, without guaranteeing continuous weight velocity.

Compatible CoreCLR reload retains native layer clocks, unweighted history and weight ramps; a failed reload retains the previous usable module. Requirements do not alter the state fingerprint, and durable restores still bind the actual saved gameplay artifact and authored content. Native AOT libraries remain process-pinned. Arbitrary mixed old bridge/new SDK cohorts are unsupported: an old bridge recognizing only the inherited inertial marker does not establish a layer pre-construction guard.

The [0.0.58 compiled-layer record](evidence/m2-managed-animation-layers.json) separates actual CoreCLR and Native AOT runtime checks from independent mock ABI transfer/guard checks. Each runtime route passes eight groups on Windows and Linux, including fresh complete-payload restore and immediate compiled re-interruption. These fixtures add no GUI, GPU, physical-input, production-deployment or animation-throughput qualification.

`tests/runtime_gameplay_layers.py` reproduces the compiled-layer fixture with `--binary`, `--dotnet`, `--hostfxr`, `--bridge` and a new `--output`. It also requires a separately preserved pre-layer `--legacy-binary` and matched `--legacy-bridge` closure for rejection checks. Use `--windows-interop` when launching the Windows engine from WSL. The runner builds its fixture modules; retain historical artifacts before rebuilding the SDK/bridge.

## Plan NPC routes from C#

Version 0.0.64 adds the independent `INavigationGame` marker and `navigation_query_v1` with a 224-byte services prefix. It does not inherit movement or animation markers. Declare `ICharacterInputGame` separately when the NPC also calls `SetCharacterInput`. Named requirements authorize callbacks; merely receiving a larger allocation does not grant intervening features. Earlier 176/192/208/216-byte views and signatures remain unchanged.

`FindNavigationPath(EntityId agent, Vector3d goal, Span<NavigationPoint> corners, Vector3d? extents = null, uint maxPolygons = 256, uint maxNodes = 4096)` reads the live native capsule foot position during Tick. It sees committed prephysics state, checks baked capsule clearance, and returns copied float corners with asset/status/projection metadata. Only `Complete` grants a complete route. Capacity is 2–256; compiled polygon/node limits are 1–256 and 32–4,096. Eight native attempts, including native failures, are allowed per Tick. Errors preserve the destination span. Typed Initialize and Control APIs expose no navigation query.

Use an explicitly [bound static mesh](NAVIGATION.md#bind-a-world). Binding/freeze freshly verifies package identity and source topology; runtime queries perform no baking or package I/O. The matched loader rejects a missing backend/binding before game construction, excluding arbitrary assembly/module initialization. The [compiled follower fixture](../tests/managed_navigation_gameplay/NavigationGame.cs) implements both markers, persists ten XYZ corners and a cursor in a generated 512-byte component, and steers through normal native input. Its [replay harness](../tests/navigation_runtime_contract.py) checks saved/fresh continuation, immediate replan, rollback and compatible CoreCLR reload without route patches or teleports.

The [0.0.64 runtime-navigation record](evidence/m2-runtime-navigation.json) reports separate CoreCLR and actual Native AOT runs: each passes ten checks over 1,009 RPCs and five clean owners on Linux, and nine checks over 998 RPCs and four clean owners on Windows. The extra Linux check uses a navigation-disabled simulation build. Earlier [static navigation evidence](evidence/m2-navigation.json) is a different scope. The callback adds no save format, navigation editor, crowd avoidance, dynamic obstacles or general AI graph.

## Load, inspect and edit

Discover the current operations and schema revision through `world.describe`. `managed_gameplay` and `gameplay_reload` indicate this optional integration; broad `hot_reload` remains false because content/shader/general component reload is incomplete.

First author [interaction-room.jsonl](../examples/interaction-room.jsonl) into a fresh world using the [world service](WORLD_SERVICE.md). Continue sending these requests to that same engine process. This Windows example uses absolute paths; relative paths resolve against the world document's parent directory, not the shell working directory:

```jsonl
{"jsonrpc":"2.0","id":2,"method":"runtime.start","params":{"session_id":"00000000000000000000000000000384","revision":1}}
{"jsonrpc":"2.0","id":3,"method":"runtime.gameplay.load","params":{"session_id":"00000000000000000000000000000384","request_id":"000000000000000000000000000007d0","expected_tick":0,"expected_revision":0,"hostfxr":"C:/Program Files/dotnet/host/fxr/10.0.15/hostfxr.dll","bridge":"D:/poimaengine/managed/Poima.ManagedBridge/bin/Release/net10.0/Poima.ManagedBridge.dll","assembly":"D:/poimaengine/examples/managed/DoorGame/bin/Release/net10.0/Poima.DoorGame.dll","type":"Poima.Examples.DoorGame","values":{"UseDistance":10}}}
{"jsonrpc":"2.0","id":4,"method":"runtime.step","params":{"session_id":"00000000000000000000000000000384","request_id":"000000000000000000000000000007d1","expected_tick":0,"ticks":120}}
{"jsonrpc":"2.0","id":5,"method":"runtime.step","params":{"session_id":"00000000000000000000000000000384","request_id":"000000000000000000000000000007d2","expected_tick":120,"ticks":120,"inputs":[{"entity":"00000000000000000000000000000064","use":true}]}}
{"jsonrpc":"2.0","id":6,"method":"runtime.gameplay.inspect","params":{"session_id":"00000000000000000000000000000384","tick":240,"fields":["Open","Activations"]}}
```

The final inspection reports `Open: 1`, `Activations: 1` and gameplay revision 1. The fixture's longer interaction distance lets the stationary player reach the door. For normal play, the sample default is three meters; approach the door first. `runtime.play` uses the loaded game automatically, supports `use: true` in replay segments and binds interactive use to E. Physical keyboard/mouse interaction still needs a foreground human qualification session.

| Operation | Contract |
| --- | --- |
| `runtime.gameplay.inspect` | Requires `session_id`; optional `tick` guard. Returns session, tick, gameplay revision, structure revision and module, or null before load. Compact default includes identity, loaded assembly SHA-256 and values. `include_schema: true` includes field types/layout, assembly/type and migration report. Optional unique `fields` selects at most 128 values. |
| `runtime.gameplay.load` | Requires session, request ID, expected tick, expected gameplay revision, hostfxr, bridge, assembly and fully qualified type. Optional `values` applies a field patch after initialization/migration. Returns complete metadata and increments gameplay revision. |
| `runtime.gameplay.edit` | Same session/request/tick/revision guards, with a required `values` object. Atomically updates validated fields and increments gameplay revision. |
| `runtime.gameplay.collect` | Requires the current session and gameplay support in the build. Accepts `session_id` only, with no tick guard or retry receipt. Invokes initialized hosts; the CoreCLR diagnostic requests collection and prunes dead weak entries. [Collection, bounds and qualification](MANAGED_MEMORY.md#explicit-collection-diagnostic). |
| `runtime.gameplay.memory` | Read a [passive CoreCLR memory/context snapshot](MANAGED_MEMORY.md) through the loaded module. Reports process-global estimates and historical GC data without forcing collection; older bridges and Native AOT report unavailable data. |

Gameplay revision is separate from authored-world revision and tick. It changes on successful load/edit, not each game update. Load/edit share the runtime's 32 retry receipts with step/play: an identical request ID and payload returns its previous result without rerunning the operation; a different payload conflicts. Guards reject stale ticks/revisions. After any runtime structural edit, load/edit also require `expected_structure_revision` from the gameplay observation; retain it with the edit or reload draft. The field is optional before the first structural edit, but a supplied value is always checked. An identical retained retry recovers its original result before comparing current revisions. Unknown fields, unsupported types and invalid values are errors, with no partial field edits. Important error codes are `-32003` for an unavailable build feature, `-32009` for a guard conflict, `-32010` for reused request identity, `-32060` for gameplay load/edit/collection failure and `-32040` for a failed headless simulation batch.

Tick and revision guards use integer JSON tokens. A floating token such as
`0.0` is rejected with `-32602`, including when retrying a retained request that
originally supplied `0`. Type validation precedes receipt lookup; valid integer
retries still recover the original result without applying the mutation again
or comparing its historical guards against the current tick/revision.

## Replace game code

Global `EntityId` fields must be unset (all zero) or refer to an existing runtime entity. The engine checks them before activating a module, after paused field edits, after each gameplay callback against the candidate component state, and during save restoration. Invalid references reject activation/edit/restore or roll back the entire explicit simulation batch. This applies to both CoreCLR and Native AOT gameplay.

Build the game project again while retaining the engine process, then call `runtime.gameplay.load` with a new request ID and current tick/gameplay revision. The engine loads assembly bytes into a new collectible context and computes their actual SHA-256. The main assembly has no persistent file lock. Rebuild/load happens explicitly; file watching is not implemented.

Initialization runs into fresh native-owned staging state. Matching field names and exact field kinds are copied from the old state; added fields keep initialization defaults and removed fields are listed in the migration report. A retained field changing type, a changed module identity, missing/broken assembly or failed initializer rejects replacement. Successful publication retires the old context. A failed compile never replaces the running assembly; a failed load/migration/edit leaves its state and physics intact. This is compatible-field migration, not arbitrary user-defined migration or hot replacement of the engine itself.

Each `runtime.step` checkpoints game state together with physics, controller angles and active kinematic targets. If any tick fails, that entire batch rolls back. Continuous play/replay advances using individual ticks, so a later failure retains earlier completed ticks under its existing partial-progress contract. Authoring documents are never modified by gameplay updates. Runtime state currently disappears on ordinary stop/restart. The experimental [C++ runtime snapshot API](RUNTIME.md#portable-runtime-snapshot-foundation) can stage complete typed gameplay state against the exact same module and content, skipping `Initialize` during restore. The [save-slot service](RUNTIME.md#durable-save-slots) persists these snapshots and restores them through guarded world-service operations. [Typed gameplay save/load requests](GAMEPLAY_SAVES.md) run after successful batches; authored gameplay components remain future work.

Collectible assembly unload is cooperative. External event handlers, threads or retained objects can keep a retired context alive. Normal test reloads collect completely; a deliberately retained event handler is detected as `retired_alive: 1`. The engine reports this condition rather than claiming it can force arbitrary code to unload. There are guards of 32 simultaneously active modules in the bridge, 1,024 recorded retired contexts before collection, and a 64 MiB main-assembly file limit. Only one module is attached to a runtime.

For a complete paused development workflow, follow the
[Relay Yard iteration guide](RELAY_YARD_ITERATION.md). Its 0.0.98 record uses the
0.0.97 Windows engine and matched 0.0.88 managed tooling: 20 actual source edits
preserved complete supported state and proved the changed behavior on the first
updated Tick. Functional checks passed; end-to-end p95 was 7.598753 seconds,
missing the three-second target. The interval includes compile/reload and the
required state/checkpoint proof, rather than compilation alone.

That guide specifies the Windows SDK, bridge, generator, hostfxr, component
manifest and licensed character/audio inputs. Compilation is explicit through
`development.compile`, while the game is paused. Candidate construction and
initialization still run before migration. Authored changes remain frozen until
explicit stop/start, and ordinary checkpoint restoration selects the exact
original managed image. This does not qualify automatic scene apply, arbitrary
external side effects or Native AOT reload.

## Verification and limits

Run the actual compiler/reload/rollback fixture on Linux:

```sh
python3 scripts/verify_gameplay.py \
  --binary build/runtime-headless/poima \
  --dotnet .cache/toolchains/dotnet-10.0.404/dotnet \
  --hostfxr .cache/toolchains/dotnet-10.0.404/host/fxr/10.0.15/libhostfxr.so \
  --bridge managed/Poima.ManagedBridge/bin/Release/net10.0/Poima.ManagedBridge.dll \
  --output build/gameplay-contract-linux --reloads 100
```

For Windows, select `build/windows-runtime/poima.exe`, the installed Windows `dotnet.exe` and `hostfxr.dll`, a separate output directory and `--windows-interop`. `tests/gameplay_capture.py` additionally accepts `--game examples/managed/DoorGame/bin/Release/net10.0/Poima.DoorGame.dll`, `--gpu 0` or `1`, and `--output build/gameplay-capture` to check a continuous 480-tick Vulkan replay against independent headless simulation and captures.

The [initial gameplay evidence](evidence/m2-managed-gameplay.json) includes 100 successful reloads on each OS, real compile/load/initialization failures, compatible-field migration, finite numeric/lossless integer edits, retry/guard behavior, same-tick look/use ordering, complete batch rollback and an intentional retained-context probe. Both laptop GPUs pass scripted door interaction, native-state/C#-field equality and exact final-image parity against an independent headless run. The build also passes 12 authoring-only and 15 runtime CTest suites and the applicable Windows CLI/native tests.

For the animation extension, run `scripts/verify_gameplay_animation.py` with the same binary, dotnet, hostfxr, bridge and output options. It compiles real C# modules and checks native/managed state agreement, staged commands, conflict and bound rejection, interrupted fades, compatible reload and whole-batch rollback. The standalone `tests/managed_service_abi` executable checks service-table compatibility through the actual managed bridge. The [0.0.34 evidence](evidence/m2-managed-animation.json) records 12 integration groups and 13 ABI checks per OS, along with the existing 100-reload gameplay and Vulkan replay regressions. These checks are separate from production character, GC and frame-time qualification.

| C#-triggered closed door | C#-triggered open door |
| --- | --- |
| ![Closed door](evidence/m2-csharp-door-closed.png) | ![Open door](evidence/m2-csharp-door-open.png) |

These are small integration fixtures. They do not qualify full-game frame times, large SDK builds, allocation-free gameplay, arbitrary cross-platform deterministic C#, production AOT/console deployment or the whole engine. Generated component bindings, template-based root-prop spawning/removal and complete [hierarchical instances](RUNTIME_INSTANCES.md) are implemented. Arbitrary component membership changes, general events/jobs, removal of originally authored entities, animation graphs, complete audio/environmental controls, general VFX/UI tooling and automatic source watching remain unfinished. The [shared live player](LIVE_PLAYER.md) permits guarded observation and supported paused runtime edits; its owner and mutation restrictions apply while attached. The [independent AOT lab](MANAGED_SHIPPING_LAB.md) does not make this CoreCLR integration shipping-ready.

Sound callbacks are retained in the service-table prefix. Animation, save, component, lifecycle and UI control callbacks extend the table to ABI version 7 (176 bytes); the outer call remains version 1 (80 bytes). Changing the service compatibility epoch requires coordinated artifacts; compatible tail additions do not change existing callback layouts or meanings. Native voices survive compatible game reloads; failed tick batches roll back their handles and state.

## Native compiled game distribution

The same bounded `Game<TState>` source can be compiled into a native shared library through the [Native AOT artifact route](NATIVE_GAMEPLAY.md). That route statically binds its game/state types, uses the same native services and rollback state, and packages through project/game manifest v2. Native library replacement requires restarting the player process; compatible collectible reload remains a CoreCLR development feature. Native AOT still includes runtime services such as garbage collection.

## Create and remove runtime instances

The [C# lifecycle API](GAMEPLAY_LIFECYCLE.md) supplies typed template handles, immediate ID reservation, same-Tick component initialization, frozen root-default inspection and whole spawned-instance removal. These callbacks remain in the services-7 baseline (176 bytes); moving from earlier epochs requires a coordinated rebuild. Frozen recipes can contain a standalone root or a complete connected hierarchy, including validated imported animation and native controller bindings. Reads retain committed membership; all births, writes, removals and save intentions participate in outer-batch rollback.

Declare `IHierarchicalInstancesGame` to add `hierarchical_instances_v1` and its
232-byte prefix. This marker is independent of character input, navigation and
animation extensions; declare each feature your game calls. `TemplateNodeId`
selects a nonzero canonical node within a recipe and is distinct from `EntityId`.
It is not a supported persisted gameplay-state field kind.

`GameContext.ResolveNode(EntityId instanceRoot, TemplateNodeId node)` resolves
committed members or a noncanceled reservation made during the current Tick.
`ControlContext.ResolveNode` resolves committed members only, without advancing
simulation. Unknown roots/nodes and canceled reservations throw. The marker is
checked before reading the native `InstanceNode` callback at offset 224.

Resolution does not change read visibility: `Get`, `IsAlive`, component queries,
component reads and animation reads still use committed membership. Tick may
stage component initialization, animation commands and separately declared
character input for valid reserved members. Removing a root removes its whole
instance; repair surviving scalar/array and gameplay-state references in that
Tick. Same-Tick cancellation discards all member initializers and commands.

Follow [runtime instances](RUNTIME_INSTANCES.md) for a runnable authoring task,
full imported-rig prerequisites, receipt/revision recovery, reference remapping
and exact version-6 saves. Existing schema-upgrade transforms do not support
hierarchy recipes or these snapshots. Compatible CoreCLR reload retains the
frozen catalog and live handles; it does not adopt edited recipes.

## Read named gameplay input

`IInputActionsGame` opts into independent `input_actions_v1` and a 264-byte services prefix. `GameContext.GetInputAction(EntityId, string)` reads immutable Held, Pressed, Released and Present values during Tick only, with at most 1,024 reads per tick. Omitted input is absent and neutral; a quick tap can set both edges. This marker does not grant other extensions. [Bindings, replay, compatibility and example](INPUT_ACTIONS.md).

## Query character hit regions

`IHitRegionsGame` opts into independent `hit_regions_v1` and a 272-byte epoch-7
services prefix. `GameContext.HitTest` reads the closest world collider or
enabled frozen sphere, box or capsule during Tick, with up to 1,024 admitted
queries per tick. Region results distinguish the damage owner, attachment
entity and region name; ordinary geometry remains an occluder. Existing
`Raycast` is unchanged. [Authoring, C# example and exact query semantics](HIT_REGIONS.md).


## Control two-bone IK from C#

`ITwoBoneIkGame` independently requests `animation_ik_v1` and the 288-byte
services-7 prefix before construction. It grants no inertial-animation, masked
layer, input, hit-region or other extension rights; declare each marker your
game uses. Existing unmarked games retain their 176-byte view.

`GameContext.GetTwoBoneIk(entity, slot)` returns an immutable nullable `IkState`
with the frozen root/middle/end model indices, current controls and joined
endpoint/error/clamp/pole-fallback diagnostics. Ordinary rigs use their cached
solve; linked opt-in physical rigs use the prepared callback pose while
Animated and the captured historical diagnostic while Passive, as described
below. The getter itself does not solve or advance animation. An existing non-rig or absent configured slot returns null;
an unknown live entity rejects. `SetTwoBoneIk` accepts complete persistent
controls, either through the arguments below or an immutable `IkCommand`.
Both APIs are Tick-only: at most 1,024 admitted reads and 64 admitted writes per
Tick. Slots are 1–8, targets and poles are finite points within ±1,000,000 units
in the selected space, and weight is finite in 0–1. Defaults are enabled,
`IkSpace.World`, and weight 1.

```csharp
// The game class declares ITwoBoneIkGame. The authored AnimationRig has slot 1.
var committed = context.GetTwoBoneIk(state.Rig, 1);
context.SetTwoBoneIk(state.Rig, 1, new Vector3d(1, 1, 0),
    new Vector3d(0, 0, 1), space: IkSpace.Rig, weight: 1);
// A second read still sees committed controls until native batch publication.
```

World-space points remain fixed as the wrapper moves; rig-space points follow
its transform. Writes publish after successful native validation, after base
and layer animation, and remain invisible to reads in the same callback.
Animation and IK may target the same rig, but duplicate IK slots and a caller
and game targeting the same slot reject the whole batch. A reserved instance
birth can accept a configured setter; getters expose only committed entities.
Failures roll back the native batch, including gameplay state and save intents.
[Authoring, solve restrictions and exact saved controls](TWO_BONE_IK.md) describe
the supported chain geometry; this API does not add automatic grounding,
full-body solving, joint limits or root motion. The [0.0.118 qualification](evidence/m2-two-bone-ik.json)
records actual CoreCLR and Native AOT consumers, including complete rollback
and fresh saved continuation; compatible reload is checked only with CoreCLR.


### Independently orient the final IK joint

Declare `ITwoBoneIkOrientationGame`, which inherits `ITwoBoneIkGame`. It requests
`animation_ik_end_orientation_v1` together with `animation_ik_v1` through the
352-byte epoch-7 prefix. It grants no unrelated intermediate extension rights.
`GetTwoBoneIkOrientation` reads the same point state and optional rig-frame
orientation diagnostics. `SetTwoBoneIkOrientation` stages one complete
`IkOrientedCommand`, including all positional controls and its nullable goal.

```csharp
// The game class declares ITwoBoneIkOrientationGame.
context.SetTwoBoneIkOrientation(new IkOrientedCommand(
    state.Rig, 1, new(1, 1, 0), new(0, 0, 1),
    true, IkSpace.Rig, 1,
    new IkEndOrientationGoal(new Quaterniond(0, 0, 0, 1), 1)));
```

The goal is a final rig-space XYZW quaternion with an independent 0–1 weight;
position weight zero can still apply orientation. Null or zero clears the goal.
The existing `SetTwoBoneIk` remains a complete point-only replacement and also
clears a previously oriented slot. Both paths share the existing read/write
budgets, pending-birth checks, conflict rules and whole-batch rollback.
The new setter has a distinct name so old target-typed `new(...)` calls remain
unambiguous. Existing command/state constructors and prefix layouts are unchanged.
See [end-joint control and persistence](TWO_BONE_IK.md#align-the-end-joint) for
normalization, scale restrictions, cached diagnostics and nested version-6 saves.

## Control planar root motion from C#

`IRootMotionGame` independently requests `animation_root_motion_v1` and the
304-byte services-7 prefix before construction. It does not grant IK, hit-region,
input, layers or other extension rights; declare each marker your game calls.
The baseline call layout and all earlier services prefixes remain unchanged.

The authored rig freezes its source model node, Extract/Character policy,
actor and yaw ownership. Tick can stage only its persistent enable control:

```csharp
// The game class declares IRootMotionGame; state.Rig is a configured live rig.
RootMotionState? previous = context.GetRootMotion(state.Rig);
context.SetRootMotion(state.Rig, enabled: true);
// Issue playback replacement on state changes, not every Tick.
context.SetAnimation(state.Rig, clip: 1, time: 0, speed: 1,
    loop: true, playing: true);
```

`GetRootMotion` returns the last committed interval, with rig/actor identity,
frozen node/mode/yaw, enabled control, tick bounds, local displacement/yaw,
world request, actual Character displacement/applied yaw and XZ translation
error. An existing unconfigured entity returns null; a missing entity rejects.
The getter does not sample or consume motion. A staged enable setter remains
invisible to subsequent reads in that callback. Both calls are Tick-only, with
at most 1,024 admitted reads and 64 writes; caller/game writes share the
64-command limit and may not target the same rig. A configured pending
instance accepts a setter before membership publishes; reads remain
committed-only, and canceled births discard their commands.

Enabled Character policy owns horizontal motion through normal physics.
Nonzero movement input conflicts; yaw-enabled drivers also reject horizontal
look. Pitch, jump and named actions remain available. Disabled drivers permit
ordinary input and emit neutral movement diagnostics; pose compensation still
produces an in-place clip. Extract never moves physics and reports a projected
request with neutral applied movement/error. Base-animation and enable writes
can target the same rig. Failure rolls back the entire native batch, including
physics, gameplay and save intents.

[Root motion](ROOT_MOTION.md) defines the positive-uniform source/mount metric,
layer-source exclusion, loop-unwrapped base intervals, transition velocity
policy and 100 m/s/20 rad/s bounds. Configured state uses nested animation-v5
saves; compatible reload does not change frozen bindings or authorize a new
save identity. This extension does not add vertical climbing, automatic foot
placement, stride warping or a complete animation graph. Qualification remains
separate from this API contract.

## Control character stance

Declare `ICharacterStanceGame` for Tick-only `GetCharacterStance(entity)` and
`SetCharacterStance(entity, crouch)`. Reads see committed state; setters stage
persistent desired posture. The independent `character_stance_v1` prefix is
336 bytes, with 256 reads and 32 combined caller/gameplay writes per Tick.
[Authoring, blocked-standing retry, pending births and saved stance](CHARACTER_STANCE.md)
define the surrounding physical and ownership contract.

## Control world and first-person lenses

Declare `ICameraLensGame` for committed `GetCameraLens` reads and staged
`SetCameraLens` writes in Tick. World and optional first-person lenses are
independent; player FOV preferences compose with gameplay zoom. Complete
lens state participates in rollback and saves. See [the lens API, limits and
examples](CAMERA_LENSES.md).


## Control automatic foot placement from C#

Declare `IGroundingControlGame` for requested per-foot enable/weight controls.
It inherits the orientation and IK markers and negotiates
`animation_grounding_control_v1` with a 368-byte epoch-7 services prefix.
`GetGroundingControl` reads requested policy; `SetGroundingControl` stages a
complete replacement. Neither probes physics. Automatic slot ownership remains
frozen while disabled, and calibration stays part of the authored content.
See [control placement from gameplay](GROUND_CONTACTS.md#control-placement-from-gameplay)
for timing, budgets, save versions, conflicts and recovery.


## Transfer procedural posing to physics

Declare `IPhysicalRigGame` together with the IK marker your game uses, such as
`ITwoBoneIkOrientationGame`. Their combined requirements use the existing
424-byte epoch-7 services prefix. Author the linked rig with
[`procedural_pose: "animated_only"`](PHYSICAL_RIGS.md#manual-ik-ownership), a root
virtual controller and physical mappings for every chain joint. Put cameras on
separate child entities.

During an animated Tick, `Get` bone transforms, `GetTwoBoneIk` and
`GetTwoBoneIkOrientation` observe one joined pose under the prepared caller aim.
Setters remain staged: reading again in that callback does not expose the new
controls. The basic setter clears a retained orientation goal; the oriented
setter supplies the complete nullable rig-space goal.

After at least one completed native locomotion tick, the game can choose to
transfer ownership. Activation in the rig's birth tick rejects:

```csharp
if (context.GetPhysicalRig(state.Rig)?.Mode == PhysicalRigMode.Animated)
    context.ActivatePhysicalRig(state.Rig);
```

Do not also write that rig's IK, animation or grounding controls in the activation
Tick; the complete batch would reject. Takeover uses the previous committed
corrected pose and momentum. The same callback's prepared aim is observable but
can be superseded by activation.

In Passive mode, physical parts and bone transforms show the current solved
body. IK getters retain the last animated diagnostic; its endpoint is historical.
Check `GetPhysicalRig(...).Mode` before using it as a current-world measurement.
The core's `runtime.procedural_pose` query reports the original diagnostic tick.
An unrelated animated rig keeps solving normally.

The [complete C# fixture](../tests/managed_procedural_handoff_gameplay/README.md)
exercises actual point/oriented setters, callback observation, rejection and
recovery, and full saved continuation across three engine processes. Its
[Windows/Linux record](evidence/m2-procedural-physical-handoff-windows.json)
qualifies CoreCLR with all 80 verification fields retained. Those extra fields
and assertions are test instrumentation. New-feature Native AOT, rendered
humanoid quality and root-motion transfer remain separate.

The distinct [grounded handoff policy](GROUNDED_PHYSICAL_HANDOFF.md#compiled-c-controls-and-fresh-process-saves)
also composes automatic contacts and planted-foot anchors with this ownership
boundary. Its [compiled fixture](../tests/managed_grounded_handoff_gameplay/README.md)
checks 116 typed fields and complete save continuation across three processes
on Windows and Linux CoreCLR. Requested grounding controls remain separate
from native contact/plant diagnostics. Do not stage grounding or IK writes for
a rig in its activation Tick, and clear or repair surviving live game-owned
entity bindings when despawning their entities; historical native witnesses
retain their own lifetime.

## Physical joint drives

Declare `IPhysicalRigDriveGame` to add joint orientation targets and strength
controls. `GetPhysicalRigDrive` reads committed controls and frozen gains;
`SetPhysicalRigDrive` stages a write against an opted-in authored joint. Use
explicit takeover first, or stage activation before the drive in the same Tick.
Drive-aware `GetPhysicalRig` also reports `PhysicalRigMode.Driven`.

The extension appends three callbacks after the unchanged 424-byte physical
prefix and requires `physical_rig_drive_v1`, `physical_rig_v1` and 448 bytes
within epoch 7. Older physical consumers retain their bounded view; their
summary callback rejects a Driven rig instead of reporting an incorrect mode.
See [joint drives](PHYSICAL_DRIVES.md) for target frames, units, limits, sleep,
ordered commands and complete saves. The
[compiled fixture](../tests/managed_physical_drive_gameplay/README.md) and
[native protocol check](../tests/physical_drive_gameplay.py) exercise the actual
callback path separately from mock ABI guards.

## Animation targets for physical joints

Declare `IPhysicalRigAnimationGame` and author `PhysicalRig.animation_drive` to
drive physical joints from independent clip/layer playback. The marker includes
physical and drive access. It does not grant ordinary animation, IK or
root-motion control of the physically owned skeleton.

```csharp
context.ActivatePhysicalRig(rig); // Once, when transferring animation ownership.
context.SetPhysicalRigAnimation(rig, clip: 0, blendTicks: 12);
context.SetPhysicalRigDriveSource(rig, "elbow",
    PhysicalRigDriveSource.Animation, strength: 0.5);
```

The target player supports base/layer replacement, playback-rate changes and
manual/animation source selection per joint. `GetPhysicalRigAnimation`,
`GetPhysicalRigAnimationLayer` and `GetPhysicalRigDriveSource` read the committed
boundary; writes remain staged until the enclosing tick succeeds. The six
callbacks require the appended 496-byte prefix and `physical_rig_animation_v1`
alongside its inherited features.

See [physical animation](PHYSICAL_ANIMATION.md) for all method names, source
semantics, fitting, command limits and complete persistence. The
[compiled workflow](../tests/physical_animation_gameplay.py) tests real CoreCLR
execution, rollback and fresh-process saves. The separate
[playable imported-character check](../tests/physical_character_animation.py)
exercises base playback, rate and source controls in Windows NativeAOT as well
as Windows/Linux CoreCLR, with all 104 fields and complete saved target state.
Target-layer NativeAOT coverage remains a separate scope.

## Return from physical simulation

Declare `IPhysicalRecoveryGame` and author a
[recovery profile](PHYSICAL_RECOVERY.md) on a rig linked to a character controller.
The marker grants recovery and physical-rig access; drive and target-animation
permissions remain separate.

```csharp
var recovery = context.GetPhysicalRecovery(rig);
if (recovery is { Physical: true, Status: PhysicalRecoveryStatus.Ready })
    context.RequestPhysicalRecovery(rig);
```

Use these operations in `Game.Tick`. Readback is the committed assessment, even
after staging a request. Inspect `LastAttemptResult`, `ReturnedTick` and
`Generation` on a subsequent tick to distinguish a completed return from a
refusal. Support or clearance can change after the earlier assessment.

The appended 512-byte epoch-7 prefix requires `physical_recovery_v1` and
`physical_rig_v1`. Recovery is exclusive with other physical and animation
writes to that rig in the same tick. It preserves the first returned pose and
then blends into animation; it does not balance or stand up a fallen character.
The [compiled fixture](../tests/managed_physical_recovery_gameplay/README.md)
exercises actual requests, rejection, movement and complete save continuation.

## Item attachments

Implement `IItemAttachmentGame` to read committed bindings and stage rigid
item handoffs in `Tick`. `TransferItem`, `SnapItem` and `ResetItemAttachment`
commit after native movement. The appended `item_attachment_v1` capability
requires the 528-byte epoch-7 prefix and has no other optional dependencies.
[Timing, limits and save behavior](ITEM_ATTACHMENTS.md#transfer-during-compiled-gameplay)

`IItemAttachmentContactGame` adds the guarded `TransferItem` overload. It
keeps the 528-byte prefix and negotiates the named contact command separately.
[Grip calibration and rejection diagnostics](ITEM_ATTACHMENTS.md#require-grip-alignment)
