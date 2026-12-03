# Locomotion Yard

A compiled C# courier follows a native navigation route around solid cover.
Its capsule owns movement; an attached imported character plays its original
Idle and Run animations. The sample includes redispatch, pause/resume,
durable checkpoints and a separate first-person observer.

Choose either the default Kenney body with separate FBX takes, or an intact
KayKit Knight GLB library. The Kenney profile uses the explicit
[rotation retargeting policy](../../docs/ANIMATION_RETARGETING.md); Knight plays
takes from its own rig. Both retain original geometry, hierarchy, skin weights
and inverse binds.
The historical [Character Yard](../character-yard/README.md) remains a separate
sample with its original arm-opening motion.

![Original Kenney character running around the cover in Locomotion Yard](../../docs/evidence/locomotion-yard.png)

*Actual Windows Vulkan readback of the compiled game. Original Kenney body and
Run take, CC0-1.0; Poima-authored primitive cover and HUD. Lossless BMP-to-PNG
conversion, not an editor screenshot.*

## Prerequisites and original content

Use the current sample and an engine with simulation, navigation and game UI.
The sample requires **0.0.201 or later**. Use Python 3.11+ and a .NET 10
SDK when compiling gameplay; a supplied compatible Native AOT artifact needs
neither the SDK nor CoreCLR at play time.
Windows interactive play also requires Vulkan rendering. CoreCLR development
requires `POIMA_ENABLE_MANAGED_GAMEPLAY=ON`, matching host headers and a built
managed bridge; follow [managed setup](../../docs/MANAGED_GAMEPLAY.md#build).
Native AOT requires `POIMA_ENABLE_NATIVE_GAMEPLAY=ON` and does not use hostfxr or
the bridge at play time. Linux headless verification is separate from Windows
graphical play.

The module uses services epoch **7**, a **376-byte** prefix, and the features
`baseline_v7`, `component_collections_v1`, `animation_inertial_v1`,
`character_input_v1`, `navigation_query_v1` and `animation_rate_v1`. Discover the actual build's
capabilities before loading it. A service epoch alone is insufficient: validate
the artifact's complete call/prefix/feature requirements and component schemas.

| Source profile | Original inputs | Playback |
| --- | --- | --- |
| `kenney-fbx` (default) | Kenney body, separate Run/Idle FBX files and `License.txt` | Two explicitly retargeted takes. |
| `kaykit-knight-original-glb-v1` | Original Knight GLB and `LICENSE.txt` | All 76 takes retained; selects original Idle and Running_A. |

### Default Kenney profile

Obtain Kenney's original [Animated Characters Protagonists 1.1](https://kenney.nl/assets/animated-characters-protagonists),
licensed [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/).
Extract it yourself into, for example, `build/locomotion-source`. Pass the folder
containing `Model`, `Animations` and `License.txt` as `--source-directory`.
The launcher performs no downloads and requires these unchanged files:

| Relative path | SHA-256 |
| --- | --- |
| `Model/characterMedium.fbx` | `18835fef534eede635b081ee7fe647d01a885550a591d2e6bf071010906167d8` |
| `Animations/run.fbx` | `e635461fc8dace85ec67a7f7941e949a7c3f108b51ae4d2da1557e6e01749df8` |
| `Animations/idle.fbx` | `c8a24e0294376ee5a195c56752a13310e1c0b5f8588a4db50e094120e3e4cc74` |
| `License.txt` | `68280323c6dca1f532c71fb248a6f344abed39a574278a2edfa27801aea3d0cd` |

Each profile rejects different source files. Other characters require their
own inspected references, clip selection and controller dimensions. These raw
file pins differ from the normalized parsed-model fingerprints used by
`asset.source.inspect` and the import policy.

The launcher inspects each original donor, samples its `Root|0.Targeting Pose`
at time zero, and selects the original Run or Idle take by name. It explicitly
retains local position deltas for `HipsCtrl` and `Hips`; other positions and
all scales use the target reference. It creates exportable CC0 provenance.
See [asset provenance](../../docs/ASSET_PROVENANCE.md) and
[source inspection](../../docs/ANIMATION_RETARGETING.md#inspect-the-original-sources).

### Original Knight library

Obtain the unchanged **KayKit Adventurers 1.0 Knight**, by **Kay Lousberg**, and
its original **CC0-1.0** notice using the pinned links and hashes in
[Character library intake](../../docs/CHARACTER_LIBRARY.md#original-source).
Place `Knight.glb` and `LICENSE.txt` in `build/knight-source`. The launcher performs
no download or source conversion. The newer KayKit packs are different inputs.

Select `--source-profile kaykit-knight-original-glb-v1` and use
`--source-directory build/knight-source`. The profile retains all 57 nodes,
41 skin joints, 15 meshes and 76 original takes. It configures **Idle (36)** and
**Running_A (48)** directly; `Run` is only the sample's configuration label.
No take is stripped, renamed or retargeted. The original embedded atlas and
rigid accessories remain intact, with exportable creator/license provenance.

### Optional inspected-source guards

Add `--guard-sources` with an engine using **schema revision 105** (0.0.176 or
later). Each base import and Kenney donor selection uses its inspected original
model fingerprint; Knight guards its intact library. Raw source/license pins
and Kenney's inner rotation-policy guards remain independent checks.

The flag defaults to off, preserving the existing import request fields. A
mismatch stops authoring and retains the native error and structured data;
there is no automatic reinspection, repair or import retry. Restore the intended
source or inspect and select new content deliberately. See the
[guard contract](../../docs/ANIMATION_ASSETS.md#bind-imports-to-inspected-original-models).
The flag changes neither gameplay backend nor player mode.

### Optional native dimensions

Add `--native-bounds` to either launcher with **schema revision 106** (0.0.178
or later). It defaults off. The Kenney profile replaces complete vertex-page
measurement with one native rest-pose bounds query, using the same height and
visual-offset arithmetic. Knight retains its declared capsule and attachment
policy, checks the whole model's minimum and height within `2e-5`, and retains
the complete result. When enabled, `authored.native_bounds` records the native
response; there is no fallback or automatic retry on failure.

The measurement includes rigid equipment and every stored vertex in the selected
scene. It does not infer anatomy or fit a collision shape. See
[posed model bounds](../../docs/ANIMATION_ASSETS.md#measure-a-posed-model) for
coordinates, clip/time rules, work limits and errors.

The helper's selected `snapshot()` observation follows the authored profile's
node IDs: 57 for Knight and 61 for the retained Kenney fixture. It removes
session fields and is not a complete native-checkpoint oracle.

## Compile and extract schemas

Run from the repository root after building the matching SDK and bridge:

```text
dotnet build examples/locomotion-yard/Poima.LocomotionYardGame.csproj -c Release -m:1 --artifacts-path build/locomotion-yard/dotnet-artifacts -o build/locomotion-yard/managed
dotnet run --project managed/Poima.NativeGame.Generator -c Release -- --components build/locomotion-yard/managed/Poima.LocomotionYardGame.dll build/locomotion-yard/game.poima-components.json
```

Schema extraction reads generated assembly metadata without executing gameplay.
`LocomotionVisualConfig` supplies the visual, inspected clip indices, transition
and idle timing, stations, nominal run speed and slowdown distance.
`LocomotionRoute` stores ten XYZ corners and a cursor in a 512-byte native
component. The launcher imports these generated schemas and authors their
values. [Custom component reference](../../docs/CUSTOM_COMPONENTS.md#import-and-author).

## Author, playtest and export without a window

Use `headless.py` with a published Native AOT artifact and its generated
component manifest. It performs the same native authoring operations as the
interactive launcher, adopts a complete copy of gameplay into an ordinary
project, and drives fixed simulation ticks without a renderer or CoreCLR.
It performs no downloads or compilation.

```powershell
python examples/locomotion-yard/headless.py `
  --binary build/windows-runtime/bin/poima.exe `
  --source-profile kaykit-knight-original-glb-v1 `
  --source-directory build/knight-source `
  --manifest build/locomotion-yard/native-win/game.poima-components.json `
  --descriptor build/locomotion-yard/native-win/native-gameplay.json `
  --guard-sources --stage export `
  --runtime build/locomotion-yard/runtime-windows `
  --output build/locomotion-yard/headless-01
```

Run with paths native to Python and the engine; this entrypoint has no WSL path
translation. Omit `--source-profile` to use the original Kenney inputs.
`--guard-sources` needs schema revision 105 or later and defaults to off.
The supplied descriptor must satisfy the actual engine's call, service-prefix,
feature and schema requirements; a matching version label alone is insufficient.

| Stage | Result |
| --- | --- |
| `author` | Import the selected sources, author the yard, inspect its project and adopt the compiled artifact with hash guards. |
| `verify` (default) | Also run Idle → moving Run → delivery → Idle, retain a moving-fade checkpoint, compare complete immediate warm/fresh-owner restores, and continue after relocating the project and its admitted sources. |
| `export` | Also export through `project build`, relocate the bundle, and complete the saved route through its own bundled read-only game service using an external save store. Requires `--runtime`. |

Every run needs a fresh output directory. `evidence.json` records outcomes,
original input identities, native CLI logs, process closure and checkpoint
receipts. `traces/` contains the SDK's original input, output and diagnostic
streams; `checkpoints/` retains complete native v7 save files. Later continuation
checks selected gameplay observations and retains complete files; it does not
claim complete cross-owner equality after callbacks update host-specific state.

The default whole-run budget is 600 seconds, with ten seconds reserved for
cleanup; `--timeout` accepts 60–1800 seconds. RPCs, continuation ticks, trace/log
sizes and total output have bounds. An unknown outcome stops the workflow without
retrying mutations. Failed runs retain their records: diagnose the original
failure and use a new output directory for a deliberate follow-up. The script
owns its direct children; it does not sandbox arbitrary native gameplay or
establish general descendant ownership.

This workflow opens no player or editor. It does not qualify rendered poses,
physical input, contact/IK or representative performance. Use the interactive
launcher below to inspect the same character and the dedicated verifiers for
their additional documented scopes.

## Launch on Windows

With Windows-native Python and a matching Windows CoreCLR installation:

```powershell
python examples/locomotion-yard/run.py `
  --binary build/windows-runtime/bin/poima.exe `
  --source-directory build/locomotion-source `
  --manifest build/locomotion-yard/game.poima-components.json `
  --assembly build/locomotion-yard/managed/Poima.LocomotionYardGame.dll `
  --hostfxr "C:/Program Files/dotnet/host/fxr/10.0.12/hostfxr.dll" `
  --bridge managed/Poima.ManagedBridge/bin/Release/net10.0/Poima.ManagedBridge.dll `
  --output build/locomotion-yard/play-01
```

For Knight with a supplied compatible Native AOT artifact and its generated
component manifest:

```powershell
python examples/locomotion-yard/run.py `
  --binary build/windows-runtime/bin/poima.exe `
  --source-profile kaykit-knight-original-glb-v1 `
  --source-directory build/knight-source `
  --manifest build/locomotion-yard/native-win/game.poima-components.json `
  --descriptor build/locomotion-yard/native-win/native-gameplay.json `
  --output build/locomotion-yard/knight-play-01
```

Keep the artifact's complete directory, including its notices. The same profile
flag can be added to the CoreCLR command above, replacing its source directory.
These are launch recipes; the recorded Knight workflow below is headless and
does not qualify interactive rendering or physical input.

Replace hostfxr with your installed, matching Windows runtime. Retain the whole
bridge output directory, including its SDK assembly and runtime configuration.
`--output` must be new; it receives the authored world, cooked assets, external
save store and `commands.json`.

From WSL, add `--windows-interop` and supply WSL-accessible paths, including the
Windows hostfxr under `/mnt/c/Program Files/dotnet/...`. Filesystem arguments are
translated for the Windows executable. Optional `--gpu 0` selects a discovered
device; indices depend on your machine. The launcher opens a Windows player,
not a Linux graphical window.

WASD and mouse control observer player **100** and camera **101**. Tab releases
the pointer for the UI. Courier actor **300** owns its own capsule and has no
player camera; imported visual **400** is its child. An elevated camera **102**
is available to the verification tool for route readbacks.

| Control | Result |
| --- | --- |
| Dispatch | Query a complete route to the opposite station. |
| Pause / Resume | Pause or resume native playback and compiled decisions. |
| Save / Load | Request the durable `locomotion-yard` checkpoint. |
| Status | Reconcile the actual save/load receipt, including while paused. |

The HUD distinguishes request acceptance from completion. While paused, use
Status to refresh a pending receipt. Checkpoints preserve route progress,
committed position history, playback rates, animation clocks and active fades.
Compatible CoreCLR reload retains this state; Native AOT replacement requires
restarting the process. General schema migration is outside this sample.

## Movement and playback policy

The native controller travels from `(-4,0)` to `(4,0)` around the cover. Its
maximum speed is **4 m/s**; the authored forward input of **0.75** gives
**3 m/s** on unobstructed straight segments. Input slows within **0.8 m** of a
route corner or destination, and stops while turning. Physics owns the resulting
movement. Both profiles retain source scale and use capsule radius **0.42**.
Kenney's standing height is approximately **3.7647** world units. Knight uses
**2.466579007** from all original rest geometry, including its helmet and
accessories; its visual Y offset is approximately **0.000026835**. The visual is
rotated **180°** around Y, mapping the declared source +Z facing to controller
−Z. Knight's rest foot-to-toe bones provide the source-facing witness. These
are explicit collision/attachment choices, not a contact or stride calibration.

Idle advances and loops while stationary; its initial lead time is **90 ticks**.
Run also loops. C# measures the previous committed horizontal displacement over
the fixed `1/60 s` tick and divides that speed by the explicitly authored
**3 m/s** nominal reference, clamping playback rate to `[0,8]`. Tick gaps invalidate
the measurement. This nominal reference is a gameplay choice, not a stride
calibration inferred from an in-place animation.

Clip or binding changes use a **12-tick** inertial transition. Rate-only changes
of at least `0.01` apply immediately through `SetAnimationSpeed`, including during
an active fade. They retain the current phase, outgoing source and original fade
end. The saved counters distinguish full clip transitions from speed-only
corrections. The legacy `DeferredRateUpdates` field remains in saved state and
keeps any historical value; new gameplay never increments it. A full replacement
is still needed to repair externally stopped or nonlooping playback, and waits
for an active fade to finish. Rate controls themselves do not resume playback. Kenney's original Run has
pose continuity at wrap (C0), but differing slopes (not C1). Knight retains its
original Running_A root height offset of approximately **0.05**; the capsule
owns travel. No loop repair, IK, foot locking, root-motion extraction or
ground-contact fitting occurs here.

The [0.0.202 rate integration](../../docs/evidence/m2-locomotion-rates.json)
checks the compiled courier through actual active-fade speed changes, original
source poses, route completion, reload and warm/cold saved progress. The retained
native engine is 0.0.201. CoreCLR and Native AOT execute the Kenney contract;
an original-Knight Native AOT project also passes warm/cold restoration and
relocated cooked reopening. The publisher's process-audit failure and a
mounted-drive adoption failure remain recorded separately. Rendered gait,
foot locking and a new Windows export need separate qualification.

On WSL, keep projects that use `project adopt-gameplay` on a native Linux
filesystem. The selected mounted Windows filesystem rejects the atomic
no-replacement move required by [project adoption](../../docs/PROJECT_GAMEPLAY_ADOPTION.md#retry-and-recovery).
The engine preserves its journal and staging rather than replacing existing
files or silently weakening publication.

### Hold the outgoing walk before blending to Idle

The fitted CC0 Knight `Walking_B` stop recipe is available as
[`knight_stop_writes`](knight_stop.py). Use it explicitly for a calibrated rig
with calibrated planted feet and separate playback and body movement controls.
The recipe uses native animation rate and crossfade commands. It needs one committed fixed tick
between the rate hold and the clip change because both commands write the same
clock. The Locomotion Yard courier keeps its existing Running_A/Idle policy.

Pass the committed `runtime.entity` animation state and your intended movement
decision for the upcoming tick. Merge the returned fields into one guarded
`runtime.step` with at most one write to the base clock.

```python
from knight_stop import knight_stop_writes

writes = knight_stop_writes(
    rig_id, rig_entity["animation"],
    moving=movement_requested, walk=73, idle=36, walk_rate=fitted_rate,
)
step = {**current_step_guard, **other_commands, **writes}
```

- On the first stationary tick, set the walk rate to zero. The clock keeps its
  phase and the planted-foot policy continues to process the committed pose.
- If the next tick is still stationary, crossfade to Idle. Its incoming clock
  advances while the outgoing walk stays at the held phase.
- If walking resumes before Idle starts, restore the positive rate on the
  held walk. That preserves its phase. If Idle is already active or blending,
  crossfade back to walk. This recipe starts the incoming walk at phase zero.
- When another action takes ownership, skip the recipe and issue that action's
  base command. Give the recipe the latest committed animation state when it
  regains ownership.

For a compiled C# game, use `IAnimationRateGame`, observe playback with
`GetAnimationExtended`, use `SetAnimationSpeed` for the rate hold or restore,
and use `SetAnimation` with crossfade for the clip change. Choose the positive
walk rate from your fitted pace. Apply this recipe when body movement has a
separate owner. A root-motion-driven stop needs coordinated body travel and
its own calibration.

The [native stop fixture](../../tests/knight_stop_contact_contract.py)
compares the recipe with an immediate 16-tick crossfade at 1× and 0.75× on the
original Knight. It also checks walk clock advancement after settled Idle, an
interrupted one-tick hold, and an interrupted Idle fade. On native Windows
0.0.523 the matched tests measured these fixed-tick steps on the swinging left
sole after body travel stopped.

| Walk rate | Tangential step at plant | Peak 3D step after stop |
| --- | --- | --- |
| 1× | 23.26 → 21.10 mm | 52.45 → 30.17 mm |
| 0.75× | 32.11 → 20.93 mm | 37.15 → 32.42 mm |

The supporting right sole stayed within 0.001 mm of the same anchor. The left
sole landed one tick later and its support-relative landing point moved by
179 mm at 1× and 110 mm at 0.75×. Its surface-normal step at 1× grew from 1.24
to 2.11 mm. Windows 0.0.523 also rendered 264 frames of the four takes from fixed side
and three-quarter cameras. Both policies matched through the stop tick.
In the side view the final boot positions differed by 32 and 19 pixels at
the two paces. The three-quarter view partially obscured the feet. Use the
recipe when that landing position suits the action. [Native results](../../docs/evidence/m2-knight-held-stop.json)

```sh
python tests/knight_stop_contact_contract.py /path/to/poima \
  --source /path/to/Knight.glb --license /path/to/LICENSE.txt \
  --output /path/to/fresh-results
```

From WSL with the Windows CLI, pass `--windows-interop` and use native-visible
paths for the binary, source, license and output. Results contain the original
wire logs and a report in millimetres. Use the pinned original inputs in the
[character library guide](../../docs/CHARACTER_LIBRARY.md#original-source).

### Keep more outgoing stride during the stop

For the same fitted Knight route, set `outgoing_rate_scale=.75` and
`blend_ticks=20` in `knight_stop_writes` if the zero-rate hold lands too
far back for the action. The first stationary tick reduces the walk clock
to 75% of its fitted pace. The following tick starts Idle and keeps that
reduced clock advancing on the outgoing side of the blend. If walking
resumes after that first stationary tick, the recipe restores the fitted pace
without restarting the clip. After Idle starts, it uses the existing
crossfade back to walk.

In the native Linux 0.0.599 replay, the partial-rate recipe held the left
landing within 2 mm of the immediate 16-tick crossfade at 1× and 20 mm
at 0.75×. It reduced the one-tick tangential replant and peak sole travel
at both paces. These are metre-based samples from the calibrated sole
point on one rolling terrain path.

| Walk rate | Tangential replant step | Peak 3D sole step after stop | Plant delay at 60 Hz |
| --- | ---: | ---: | ---: |
| 1× | 23.26 → 17.67 mm | 52.45 → 39.32 mm | 3 ticks, 50 ms |
| 0.75× | 32.11 → 20.60 mm | 37.15 → 30.06 mm | 4 ticks, 67 ms |

The blend completes five ticks (83 ms) later, counting the rate-change
tick. At 1× the normal step at contact increases from 1.24 to 1.52 mm.
The standing right sole stays within 0.001 mm of its anchored support.
Select the recipe per action after checking the delayed plant at normal
speed. Add `--partial-rate` to the same native stop fixture command to
reproduce the paired replay and interruption checks.

A matched Windows 0.0.523 AMD Vulkan replay rendered 33 pairs at each
pace from the original side camera at 60 ticks per second. The frames
matched pixel for pixel through the body stop. A still review found a
small visible leading-boot difference during the 1× settle and similar
end silhouettes at both paces. Armor and equipment partly obscure the
sole boundary. The selected stills do not establish whether the extra
plant time reads as lingering at normal speed.

### Fit a manual sole placement

Use [`fit_sole_contact.py`](fit_sole_contact.py) to choose a placement for one
manual [two-bone IK](../../docs/TWO_BONE_IK.md) slot. Give it an explicitly
sampled leg pose, calibrated boot markers, support triangles, and a finite
list of placements in preference order. It tests the ankle target against
the leg's reach, checks the predicted local joint rotations against the
configured swing and twist limits, and measures the heel, center and toe
against the supplied support. It returns one native `runtime.step.ik` entry
or a `no_solution` result with the rejected candidates and their readings.

```sh
python3 examples/locomotion-yard/fit_sole_contact.py sole-profile.json > plan.json
```

Supply input positions in metres in the same rigid rig frame. Use logical
XYZW joint rotations and angles in radians.

| Field | Input |
| --- | --- |
| `entity`, `slot` | Live rig ID and its configured manual IK slot |
| `root_parent_rotation`, `joints` | Sampled rig-frame parent rotation and three bones ordered root, middle and end |
| `joints[]` | Rig-frame `position` and `rotation`, authored parent-local `reference_rotation`, local `limit_frame`, and `limits` with `twist_min`, `twist_max`, `swing_y`, `swing_z` |
| `sole_up`, `markers` | Unit end-local sole normal and `heel`, `center`, and `toe` samples |
| Marker | `bindings` with sampled `joint` (`root`, `middle` or `end`), local `offset` and `weight`, a `clearance_m` interval, and `max_normal_angle_rad` or null |
| `supports` | 1–64 measured support triangles with upward winding |
| `candidates` | 1–256 placements, each with sole `center`, desired rig-frame end `rotation`, and knee `pole` point |

Keep the center rigidly bound to the end joint. For a skinned marker, keep
the original normalized weights and bind-space contributions. An animated
descendant such as a toe contributes in its nearest active chain bone's
frame using the sampled descendant pose. A later action that changes the toe's
local pose needs a fresh profile. The solver checks vertical clearance at the
three projected points against the highest supplied triangle at each point.
The orientation limit compares the end-local sole normal with the sampled
support normal. A marker outside the triangle coverage rejects the candidate.

Apply a returned entry only to the corresponding prepared pose, manual slot,
and support geometry. Recheck the committed skinned markers and joint angles
before using the placement in a take. The sampled checks cover the requested
pose. Swept volumes, body balance, and contact handoff need their own motion
observations. The tool searches the supplied candidates, so a `no_solution`
result describes that finite set. A different placement, pole, or authored
pelvis pose can change the feasible set.

The original CC0 Knight fixture retains the exact input profile, planner
output, and native requests and replies for feasible and rejected placements.

```sh
python3 tests/sole_contact_fit.py --binary /path/to/poima \
  --source /path/to/Knight.glb --license /path/to/LICENSE.txt \
  --output /path/to/fresh-results
```

Use the pinned [original inputs](../../docs/CHARACTER_LIBRARY.md#original-source).

#### Plan a short, guarded stride

[`plan_sole_stride.py`](plan_sole_stride.py) runs the placement fitter across a
short sequence. It selects a reachable landing on measured collision support,
raises the sole through a smooth swing, holds its world-space placement, and
returns it to the sampled free pose before disabling the manual slot. It
checks the heel, center and toe, local rotations of the three joints, the
boot's per-tick displacement, and the opposite stance during swing and return.

```sh
python3 examples/locomotion-yard/plan_sole_stride.py stride-profile.json > stride-plan.json
```

Include the starting frame followed by the consecutive frames for
`swing_ticks`, `hold_ticks` and `return_ticks`. Each frame carries `tick`, the
measured world `origin` and upright XYZW `orientation` of the rig, the rig-frame
knee `pole`, and the sampled sole fitter `fit` fields without `supports` or
`candidates`. Set `stance_supported` from the other foot's recorded support
decision for that frame. Use frame-specific marker clearance intervals to
allow lift in swing and require contact near landing. Supply fixed world-space
`supports` and ordered `landings`, each with `x`, `z`, `clearance_m`,
world end-joint `orientation` and `swing_height_m`. Set
`max_marker_step_m` and `max_rotation_step_rad` for the fixed tick rate.
An optional `hold_roll` object applies a roll during the last `ticks` of support.
Set `pivot` to `"toe"` or `"heel"` and `pitch_rad` within ±0.8 radians.
The pivot and center markers must follow the end joint. The roll pins that
pivot on the measured landing support and uses its surface normal to orient
the roll axis. On a flat patch with an upright sole, a positive pitch at the
toe raises the heel. Allow the free end to lift in that frame's marker
clearance interval. The planner still checks all marker and joint limits and
starts the return from the rolled pose.

A successful plan contains one complete native `ik` entry per commanded tick.
Replay the same actor inputs and prepared source poses with guarded
`runtime.step` calls. Match the support and playback state from the preview
before applying the plan. The last entry disables the manual slot, after the
return converges to the incoming sampled pose. A failure returns no commands
and keeps the first failed check for each landing.

The pinned Knight fixture runs the same kinematic body motion twice while
its original Idle pose plays under a procedural short stride. It traces the
moving foot through contact, a hold while the actor is still advancing, and
an eight-tick handback. It checks the opposite native plant, actual skinned
markers, joint limits and joint steps on every committed tick. It also tests
a reachable toe roll, a roll rejected by the heel clearance limit, a raised
edge and a missing stance during handback.

```sh
python3 tests/sole_stride_plan.py --binary /path/to/poima \
  --source /path/to/Knight.glb --license /path/to/LICENSE.txt \
  --output /path/to/fresh-results
```

Select `--gpu 0 --windows-interop` when running the Windows Vulkan CLI from
WSL to retain the matched side frames. These diagnostic views hide the rigid
swords and shields to show both legs. The fixture keeps its prepared profile
and command plan alongside the original native wire logs.

## Verify the Kenney profile headlessly

The existing `locomotion_yard_contract.py` and `locomotion_yard_bundle.py`
verifiers select the pinned Kenney sources. They do not accept the Knight source
folder as a generic replacement.

Use a matching Linux simulation build with navigation, game UI and CoreCLR
enabled. The authoring-only `headless` preset cannot execute this game.
Run with a new output directory:

```sh
python3 tests/locomotion_yard_contract.py \
  --binary build/runtime-headless/poima \
  --source-directory build/locomotion-source \
  --manifest build/locomotion-yard/game.poima-components.json \
  --assembly build/locomotion-yard/managed/Poima.LocomotionYardGame.dll \
  --hostfxr .cache/toolchains/dotnet-10.0.401/host/fxr/10.0.12/libhostfxr.so \
  --bridge managed/Poima.ManagedBridge/bin/Release/net10.0/Poima.ManagedBridge.dll \
  --output build/locomotion-yard/contract-linux-01 --timeout 1200
```

Use the corresponding installed hostfxr if your SDK differs. For Windows,
replace the binary and hostfxr with Windows paths; add `--windows-interop` from
WSL. Optional `--capture --gpu 0` requests Windows Vulkan readbacks.

The contract binds binary, compiled artifact, sample and original-source hashes.
It checks real capsule travel and cover clearance, original-source joint and
weighted-vertex expectations after fades, advancing Idle/Run clocks, immediate speed changes during fades, compatible reload or rejected AOT replacement, UI receipts,
and exact same-owner/fresh-owner save continuation. It removes only its own
exact source copies before fresh restoration. Caller originals remain read-only
for the source-pose oracle. The oracle uses native normalization of original
FBX, with separate quaternion-chain/FK/skin math; it is not a second FBX parser.

## Publish Native AOT and export

Follow [Native AOT prerequisites](../../docs/NATIVE_GAMEPLAY.md#publish) on the
matching operating system. Windows requires Windows-native Python, a .NET 10
SDK and its supported C++ linker toolchain:

```powershell
python scripts/publish_native_gameplay.py `
  --project examples/locomotion-yard/Poima.LocomotionYardGame.csproj `
  --type Poima.Examples.LocomotionYardGame `
  --rid win-x64 `
  --output build/locomotion-yard/native-win `
  --work build/locomotion-yard/native-win-work
```

Output and work destinations must be new. On Linux use `python3` and
`--rid linux-x64` with separate destinations; cross-OS AOT publication is not
supported. To run or verify an artifact, replace `--assembly`, `--bridge` and
`--hostfxr` with `--descriptor .../native-gameplay.json`, retaining `--manifest`
with the publication's `game.poima-components.json`.

For native-only Windows export, complete [Windows build setup](../../docs/BUILD.md#native-windows-executable-from-linux--wsl)
and install the matching runtime. From WSL:

```sh
cmake --preset windows-runtime \
  -DPOIMA_ENABLE_NATIVE_GAMEPLAY=ON -DPOIMA_ENABLE_MANAGED_GAMEPLAY=OFF \
  -DPOIMA_ENABLE_NAVIGATION=ON -DPOIMA_ENABLE_GAME_UI=ON
cmake --build --preset windows-runtime
cmake --install build/windows-runtime --strip --prefix build/locomotion-yard/runtime-windows
```

Build all configured install targets before installing and use a new prefix.
The exporter and installed runtime must have matching engine versions. A
gameplay artifact must satisfy the runtime's full call, service-prefix and
feature contract; its engine-version label alone does not establish
compatibility. Preserve the published descriptor rather than relabeling it.
An older runtime with an 8,192-channel reader cannot consume the Knight library.

The launcher's development directory is not an exported game. Follow
[project export](../../docs/PROJECTS.md#install-a-runtime-and-export) with a
version-2 project manifest referencing the native descriptor, authored world
and cooked closure. Keep mutable saves outside the immutable bundle with an
explicit `--save-root`.

The dedicated Kenney verifier exports and relocates a bundle, removes its owned source
project, and runs the source-independent player before reconstructing a
separate headless world for pose and checkpoint checks. Use Windows-native
Python, Windows paths, assertions enabled and a new output directory:

```powershell
python tests/locomotion_yard_bundle.py `
  --binary build/windows-runtime/poima.exe `
  --runtime build/locomotion-yard/runtime-windows `
  --artifact build/locomotion-yard/native-win/native-gameplay.json `
  --source-directory build/locomotion-source `
  --output build/locomotion-yard/bundle-check-01 `
  --ticks 1400 --capture --gpu 1 --timeout 1800
```

This verifier has no `--windows-interop` option and performs no downloads or
compilation. Its separate headless reconstruction intentionally uses the
preserved caller originals. Scripted playback/readbacks do not qualify physical
input, editor usability, clean-machine deployment, crowds or frame-rate
performance.

## Recorded Kenney profile

[0.0.75 qualification](../../docs/evidence/m2-locomotion-game.json) records
Windows/Linux CoreCLR and Native AOT, with an additional Windows GPU cohort:
25,338 RPCs, ten clean owned processes and nine Vulkan readbacks. The relocated
Windows player completes 1,400 ticks after removal of its owned source project;
a separate bundled-runtime contract checks another 5,064 RPCs.

The independent oracle compares all 61 node worlds and 1,029 weighted vertices
after transitions. Vertex deformation is calculated from actual runtime joints,
not read directly from GPU buffers. The first exported player report exposes
courier observations through compiled state and renderer counts; direct native
courier clocks and poses are checked in the separately reconstructed contract.
The original source files and compiled inputs remain unchanged. Retained failed
verifier attempts and their corrections are included in the evidence summary.

## Recorded Knight runtime profile

The separate 0.0.175 Windows headless workflow uses the unchanged 0.0.75
Native AOT game on native 0.0.174. Its full artifact requirements and native
canonical component schemas are checked independently of raw generated schema
JSON. It runs 945 retained requests across two native owners, follows the
controller's route around solid cover, and returns to advancing Idle.

Five settled observations compare all 57 node transforms and sixteen rigid/skin
deformation witnesses with original-accessor calculations. A sixth observation
retains an actual moving inertial fade; it is not compared with an unblended
destination pose. Deformation is calculated from actual runtime joints, rather
than measured from GPU vertex buffers.

Ten complete version-7 checkpoints retain all 45 typed gameplay globals, native
physics, animation histories, UI, components and cameras. Seven comparisons
cover exact rollback after unsupported Native AOT replacement, immediate warm
and cold restoration, and complete prospective status/continuation forecasts.
Post-restore epoch fields come from the actual host save epoch, with its restore
ledger checked against the load receipt. Those fields remain in comparisons.

The second owner reopens the relocated authored world and cooked store after
the original owned project and admitted source paths become unavailable. Caller
originals and a separately retained source copy remain intact.

A separate check copies that same authored project, uses public gameplay
adoption and export, then relocates the complete 65-file Windows bundle. Its
bundled executable runs `game serve` from an unrelated working directory with
a minimal PATH and external saves. Authoring commands reject; the saved fade
restores exactly and the compiled courier completes the same route. Six full
checkpoints and five whole-file comparisons retain every state field, including
explicitly forecast host-epoch changes. The test-owned export project path is
unavailable; the original consumer records and caller sources remain preserved.

[Recorded results](../../docs/evidence/m2-character-library-locomotion.json)
separate intake, warm/cold consumption and standalone service execution.
Rendering, physical input, foot contact/IK, broader exporters, clean-machine
installation and performance remain separate qualification scopes.

## Recorded public headless commands

Checkpoint 0.0.177 executes the public entrypoint on qualified native 0.0.176
with the unchanged 0.0.75 Native AOT artifact. Guarded Knight export retains
749 original request/reply pairs, seven complete v7 checkpoints and three
whole-byte immediate restores. Warm, cold and bundled-service continuations
finish delivery at tick 536 after loading the moving fade at tick 172.
The default, unguarded Kenney verification separately retains 607 pairs, five
complete checkpoints and two immediate restores.

Both commands close their owned game processes naturally. Original raw streams,
CLI logs, unchanged input inventories and full saves are independently reviewed.
These are public workflow checks, separate from the earlier source-pose oracle,
rendering, physical input and performance qualification.
[Results, failures and scope](../../docs/evidence/m2-headless-character-workflow.json).

### Audition the Knight's planted footsteps

Add `--knight-footsteps` to a launch that selects
`--source-profile kaykit-knight-original-glb-v1`. The prototype uses the
original Knight and two CC0 concrete takes already packaged with Relay Yard.
The yard floor has a concrete collision surface, and each calibrated sole
plays one take on a fresh native plant. Route gain follows effective
grounding weight. The switch enables player audio output and requires an
audio-enabled build. [Planted-foot authoring and offline verification](../../docs/FOOT_PLANTING.md#play-audio-from-a-plant-acquisition)
