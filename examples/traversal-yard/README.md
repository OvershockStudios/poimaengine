# Traversal Yard

A first-person C# sample built from native character locomotion, crouch, named
actions, camera lenses and durable saves. Climb three steps, crouch under the
lintel, ride the lift, collect three beacons and return to the starting gate.
A separate imported courier demonstrates code-driven Idle/Run playback while
the player explores. The courier owns its own capsule and has no player camera.

The Windows **0.0.127** contract completed the course on CoreCLR and Native AOT
using public semantic inputs through the compiled game. Each backend passed
five check groups with two native owners and nine selected version-9 snapshots:
**702 RPCs** on CoreCLR and **708 RPCs** on Native AOT. Four complete snapshot
pairs matched on both backends; Native AOT also preserved exact state after a
denied module replacement. CoreCLR compatible reload changed only the gameplay
revision and its snapshot digest. Continuation compares two cold-restored owners.

![Traversal Yard course and checkpoint HUD](../../docs/evidence/m2-traversal-yard.png)

*Captured after collecting the three beacons, using the independent overview
camera. The playable camera is first-person.*

The Native AOT run produced three **960×540**, **4× MSAA** captures on
**AMD Radeon(TM) Graphics**: starting and returned first-person views, and the
collected-course overview. They use the authored procedural sky, a
shadow-enabled directional Sun and fractional nine-tap PCF. These are scripted
gameplay and readback checks, without a measured AA or shadow-quality claim. Physical input feel,
game-scale performance and a completed Alpha are separate acceptance work.

## Content and compilation

Use Python 3.9+, a .NET 10 SDK, and a matching engine with simulation, navigation
and game UI. Windows graphical play also needs Vulkan. CoreCLR development needs
the matching managed bridge and hostfxr. Native AOT uses the native gameplay
backend instead; see [managed gameplay](../../docs/MANAGED_GAMEPLAY.md) and
[native gameplay](../../docs/NATIVE_GAMEPLAY.md).

Supply the unchanged Kenney **Animated Characters Protagonists 1.1** files used
by [Locomotion Yard](../locomotion-yard/README.md#prerequisites-and-original-content):
`Model/characterMedium.fbx`, `Animations/idle.fbx`, `Animations/run.fbx` and
`License.txt`. The launcher checks their existing SHA-256 profile, performs no
downloads, retains the CC0 attribution, and reuses the inspected reference-pose
rotation retargeting policy. The original Locomotion Yard remains unchanged.

From the repository root:

```text
dotnet build examples/traversal-yard/Poima.TraversalYardGame.csproj -c Release -m:1 --artifacts-path build/traversal-yard/dotnet-artifacts -o build/traversal-yard/managed
dotnet run --project managed/Poima.NativeGame.Generator -c Release -- --components build/traversal-yard/managed/Poima.TraversalYardGame.dll build/traversal-yard/game.poima-components.json
```

The module is `Poima.Examples.TraversalYardGame`, with identity
`poima.examples.traversal-yard`. It mirrors the two existing component schemas:
`LocomotionVisualConfig` (`bbbbbbbbbbbbbbbbbbbbbbbbbbbbbb75`) and
`LocomotionRoute` (`bbbbbbbbbbbbbbbbbbbbbbbbbbbbbb76`). Their field IDs, typed
defaults and fixed-capacity route buffer remain the same. Import the generated
manifest from this assembly; copying a manifest from another module does not
prove the new compiled artifact's schema identity.

The module requires services epoch **7**, the **336-byte** prefix, and
`baseline_v7`, `component_collections_v1`, `animation_inertial_v1`,
`character_input_v1`, `navigation_query_v1`, `input_actions_v1`,
`camera_lens_v1` and `character_stance_v1`. Load negotiation checks these features
before construction. No new gameplay ABI is introduced by this sample.

## Play

With Windows-native Python, use a fresh output directory:

```powershell
python examples/traversal-yard/run.py `
  --binary build/windows-runtime/bin/poima.exe `
  --source-directory build/locomotion-source `
  --manifest build/traversal-yard/game.poima-components.json `
  --assembly build/traversal-yard/managed/Poima.TraversalYardGame.dll `
  --hostfxr "C:/Program Files/dotnet/host/fxr/10.0.12/hostfxr.dll" `
  --bridge managed/Poima.ManagedBridge/bin/Release/net10.0/Poima.ManagedBridge.dll `
  --output build/traversal-yard/play-01
```

Replace hostfxr with your installed matching runtime and retain the bridge's SDK
and runtime configuration files. From WSL, add `--windows-interop` and supply
WSL-accessible paths. `--gpu` selects a discovered device. For a published native
artifact, replace `--assembly`, `--hostfxr` and `--bridge` with `--descriptor`,
and use that publication's component manifest.

| Control | Result |
| --- | --- |
| WASD / mouse | Move and look through the native player controller. |
| Space | Jump. |
| Hold C | Request crouch. Releasing C requests standing; a low ceiling delays expansion. |
| Hold right mouse button (`mouse.3`, SDL numbering) | Aim: ease the world camera from its authored FOV to 45 degrees. |
| E | Pick up a nearby beacon; near the lift, request its next trip. |
| Tab | Release the pointer for the HUD. |
| Lift | Request a trip from either end, including when the platform is out of reach. |
| Pause / Resume | Pause or resume native playback and compiled decisions. |
| Save / Load / Status | Request or inspect the durable `traversal-yard` checkpoint. |

The launcher owns the actual physical bindings. There is no separate named lift
binding that duplicates E. A busy lift ignores a new trip request. It completes
its current **90-tick** native kinematic motion before another can start.

Player **100** starts at `(-8, .1, 6)` facing +X; camera **101** is its child.
The staircase leads to a low lintel. Beacon **210** requires the player to be
actually crouched and grounded on the **0.6 m** landing, inside the lintel's
`x(-3.2,-2.2), z(5,9)` footprint, when E is pressed within **1.25 m**. Beacon **211** requires
grounded feet above **1.2 m** inside the raised lift, rather than proximity from
the floor. Beacon **212** is beyond the lift. Once all three are collected and
the lift has been activated, return within **1.25 m** of gate **213** to finish.
The immutable beacon markers stay in the world; the HUD records collection.

The launcher selects 4× MSAA and the existing fractional nine-tap PCF shadow
filter. Direct captures use the same recipe. The exported `game run` CLI retains
its default point-sampled PCF filter; those recipes have separate scope. The sky
is an artistic background; constant ambient fill is separate. Neither provides
GI or environment reflections.

Only native physics moves the player and lift. C# does not teleport the player,
rewrite authored transforms during play, or replace the runtime to complete the
course. Stance commands persist requested intent, while the getter reports the
committed effective capsule and blocked standing state.

## Fixed-Tick state and saves

Aim transitions take **12 fixed ticks** using
[`CameraFovTransition`](../../docs/CAMERA_LENSES.md). Start, target, elapsed ticks
and current FOV are primitive saved game fields. Reversing aim retargets from the
committed lens; this preserves FOV position, without promising velocity
continuity. Rendering and inspection do not advance that gameplay transition.
The sample changes only the world lens, retaining its clip planes.

Checkpoint requests use native save tickets. The HUD distinguishes accepted
requests from completed saves or loads; Status can poll a pending result while
paused. The external save store preserves the full native world, player stance,
lift motion, beacon progress, aim phase, courier route and animation clocks.
Loading reconciles the destination save epoch and the actual completion receipt.
Compatible CoreCLR reload retains primitive game state; Native AOT replacement
requires a new process.

Courier **300** and rig **400** reuse the original courier navigation and
inertial-animation policy. Run rate is derived from consecutive committed
horizontal positions, not desired input velocity. Idle continues while stopped;
rate-only corrections wait for an active transition to finish. This is neither
automatic body crouch animation nor stride fitting, foot locking or root-motion
locomotion. Navigation serves the courier's original flat route around the
cover. The player traverses the new course through character input; the sample
does not promise navigation across the moving lift or dynamic navigation baking.

## Verification and export

Use the separate [traversal contract](../../tests/traversal_yard_contract.py)
with supplied compiled artifacts and original sources to exercise actual caller
input, course progress, native save receipts and fresh-process continuation.
Its `--prepared-world` mode consumes an existing cooked world instead of
`--source-directory`, runs the same course and save checks, and performs no FBX
inspection or import. The launcher also accepts `--prepared-world` to copy and
reopen that cooked world under a fresh owned path.

Follow [project export](../../docs/PROJECTS.md#install-a-runtime-and-export) for
Native AOT publication and relocated runtime bundles. Keep mutable saves outside
the immutable bundle and retain the Kenney attribution in the cooked closure.
The Windows Native AOT export passed after relocation outside the checkout,
with its original owned authoring paths absent and a restricted executable
search path. The exported player presented 1,401 frames over 1,400 replay ticks
on the RTX 4070 Laptop GPU. A separate cooked-world run completed the course
through semantic inputs: 525 RPCs, nine selected durable snapshots and five
exact complete-state pairs. It exercised the real Save/Load UI and cold-owner
continuation. The 62-file bundle stayed unchanged, retaining cooked content,
native gameplay, the runtime, dependency notices and Kenney credits.

Reproduce with a matching installed, stripped runtime and published artifact:

```powershell
python tests/traversal_yard_bundle.py `
  --binary build/runtime-windows/bin/poima.exe `
  --runtime build/runtime-windows `
  --artifact build/traversal-yard/native/native-gameplay.json `
  --source-directory build/locomotion-source `
  --output build/traversal-yard/export-check-01 `
  --ticks 1400 --capture --gpu 0 --timeout 900
```

Select your discovered GPU and use a new output directory. The fixture performs
no compilation or downloads. It retains its authoring copy and relocated bundle,
including on failure. Four 960×540 NVIDIA readbacks cover the player replay and
the three cooked-course checkpoints; all use 4× MSAA, with the separately
documented PCF recipes. [Qualification results](../../docs/evidence/m2-traversal-yard.json).

Scripted gameplay, image readbacks and relocation are separate scopes. They do
not qualify physical input, controller comfort, frame rate, general characters
or a complete FPS.

## Optional low tread for the imported courier

Build the same project with `-p:PoimaCourierStep=true`, use a separate output
directory, and generate its component manifest from that assembly. This
opt-in build declares the additional `LocomotionRunEntry` schema
(`bbbbbbbbbbbbbbbbbbbbbbbbbbbbbb77`). Continue to use the standard build
for existing cooked worlds with the original two schemas.

Supply the [pinned original KayKit Knight and license](../../docs/CHARACTER_LIBRARY.md#original-source)
as `--source-directory` and add `--courier-step phase-aligned`. The courier
uses a separate lane with a 100 mm high, 420 mm deep collision tread. Its
existing capsule and navigation own the crossing. The same idle and run
playback rules apply, with an authored entry time for the first outbound
run. The entry uses native collision to confirm the named tread and checks
the courier is leaving the marked start in the expected direction. A run
that starts elsewhere begins at the ordinary clip time. The authored
`LocomotionRunEntry` links the support and cooked clip and supplies the
entry time and radius. The marker transform supplies the entry location
and heading. This sample uses one entry marker in the world.

Use `--courier-step source` to author the same lane with the original
zero-time run entry. Both modes leave the route, movement inputs, playback
rate, first-person course and original skinned model intact. Take changes
still use the existing inertial transition.

For a different tread, pass `--courier-step-profile` with a JSON file. For
example, `{"height_m": 0.09, "depth_m": 0.4, "run_start_seconds": 0.612}`
authors a 90 mm high, 400 mm deep tread without recompiling the game.
That profile reduced the worst sampled penetration from 109.8 mm to 11.8 mm
in the same Windows CoreCLR run. The authoring command checks the entry against the inspected cooked run
duration. Choose the time against matched source and calibrated runs for
that geometry. Compare signed gaps to the same collision tread for the same
vertices, the maximum marker step from sample to sample, and horizontal
travel whenever a marker stays within 10 mm of that support. Keep failed or
worse timing trials alongside the selected candidate.

For a same-path playback check, use the same binary, assembly, manifest,
hostfxr, bridge and Knight paths as above:

```text
python tests/traversal_yard_courier_step.py --binary <poima> --source-directory <Knight-inputs> --manifest <manifest> --assembly <game-dll> --hostfxr <hostfxr> --bridge <bridge> --output <fresh-results>
```

The test compares exact committed actor matrices and playback rates, plus
fixed native skinned heel and toe vertices paired with downward collision
rays. In the Windows 0.0.548 replay, the worst sampled tread penetration
fell from 109.3 mm to 7.0 mm. The phase-aligned trace still has a brief
near-surface scuff. The replay records each near-support segment's actual
horizontal travel so a skim is visible in the measurements. The same
`--courier-step-profile` option measures alternative geometry and phase
using the existing runtime and DLL. `--gpu 0` adds paired side frames at the
original 60 Hz fixed-tick cadence. The diagnostic side view reduces HUD
density and hides the rigid carried equipment so both skinned legs are
visible. Use `--windows-interop` from WSL.

### Review between fixed ticks

Replay both phase settings with `traversal_yard_courier_step.py`. Add
`--holdout` to start 150 mm farther from the tread with the capsule speed
12% lower. This control keeps the same authored phase and obstacle, and
compares exact actor matrices and playback rates within each pair.

```text
python tests/traversal_yard_swept_sole.py <results>/phase-aligned --source <Knight.glb> --subdivisions 32
```

The sweep tool applies the original rig skin and interpolates the committed
actor motion during the settled run. It checks the reconstructed observed
markers against native whole-tick measurements. It then clips 126 fixed
heel, sole and toe vertex trajectories to the tread's top footprint and
measures signed separation in its tangent frame. Optional `--offset`
scans candidate changes to playback time before a fresh native replay.
These are reconstructed vertex paths. They do not sweep the entire boot
volume, and the runtime observations stay at the original fixed tick rate.

On the 100 mm reference tread, the same forefoot marker moves 183 mm
horizontally between ticks 127 and 128. The corresponding heel is still
419 mm and 380 mm above the tread at those ticks, consistent with a
swing-phase skim. Another toe vertex drops 29.2 mm below the top before
passing the far edge between ticks 128 and 129. The nearby sole geometry
and support rays give better context than the toe's two near-surface
samples alone.

A prospective 0.580 s entry reduced the worst reconstructed depth on the
reference course from 29.2 mm to 20.6 mm, but increased penetrating
whole-tick samples from two to five. In the slower holdout, its worst
reconstructed depth changed from 35.5 mm to 34.4 mm. The 0.610 s reference
entry remains the default. Both phases still need swing clearance work
before treating their sampled contact as a reliable foothold.

### Fit a sampled swing-clearance correction

The optional replay fixture first measures a stock phase-aligned run through
its authored tread. Pass that run's `phase-aligned` directory to
`tests/traversal_yard_swing_clearance.py --control`, with the same binary,
assembly, manifest, hostfxr, bridge and Knight inputs as the courier test.
Pass the same `--courier-step-profile` or `--holdout` flags if applicable,
and select a fresh `--output` directory.

The authoring experiment detects swept hazards while a boot's heel is
well above the tread. It searches a bounded vertical lift along the
original swing path, retaining the original ankle orientation and
using the original knee position as the bend pole. The heel must stay
elevated across the pulse. The other foot remains sourced from the
original clip, and overlapping proposed pulses are declined. The
replay uses guarded native IK commands for the sampled trajectory and
disables the manual slot after the pulse. The planner records unsupported
and unreachable cases. It requires a retained take of the pinned Knight
with a fixed heading and this axis-aligned tread.

Windows CoreCLR replays kept the same actor path and clip clock for each
paired comparison. On the 100 mm reference tread, all six native sole
witnesses cleared the tread after a 35 mm swing lift. The same planner,
with its limits held constant, selected 40 mm for the slower departure
holdout and 35 mm on the 110 mm tread. The worst of the six fixed-tick
samples changed from −7.0 to +7.2 mm, −34.0 to +6.0 mm and −27.6 to +4.9 mm
respectively. The reconstructed affected boot also cleared the tread
between ticks. Its opposite boot can still skim the tread at sub-tick
resolution. The largest planned joint step near the pulse rose by
approximately 6–8°. These bounded authoring replays use sampled
kinematics and leave the live game and authored phase defaults unchanged.

### Enable live swing clearance

Build the Traversal Yard project in a separate output directory with
`-p:PoimaSwingClearance=true` and generate its manifest from that assembly.
Supply the pinned original Knight and use `--courier-step swing-clearance`.
The **Dispatch** button sends the courier on its native route while the
player can continue the first-person course. The existing **Save** button
can save an active swing. `--courier-step swing-control` uses the same
input and phase-aligned route without the swing correction. The standard
and phase-only builds retain their original schema layouts.

The opt-in profile names the tread, the calf chain, and calibrated
ankle-local heel and toe probes. The native C# callback reads committed
poses and stages commands before the upcoming physics and animation step.
An unrendered guide rig supplies an estimate of the incoming source pose
from its advanced clip clock. When the clock is close enough and the heel
is elevated, the rule checks the projected toe against live downward
collision rays. It limits lift and its per-tick rise and decay, checks
the leg's reach, keeps the guide's ankle orientation, and releases the
manual IK slot after the threat passes. There is no stored schedule of
correction ticks. The guide, IK command and filter history are saved.

```text
python tests/traversal_yard_live_swing.py --binary <poima> --source-directory <Knight-inputs> --manifest <manifest> --assembly <game-dll> --hostfxr <hostfxr> --bridge <bridge> --output <fresh-results> --save-root <ordinary-native-storage>
```

The Windows fixture drives both lanes with the same native Dispatch and
player inputs. It invokes the playable Save action while the lift is
active and verifies the stored payload before loading it in a fresh
process. The recorded comparisons cover the actor and player transforms,
ground state, fitted and guide clocks, IK targets and actual skinned
markers. The projected toe segment uses straight segments between native
marker observations. The fixture does not measure the entire swept boot
volume or native sub-tick contact. An enabled courier adds one guide rig
and up to three collision rays per eligible tick.

On Windows 0.0.548, the 100 mm tread's worst of six native markers changed
from −7.0 to +7.2 mm. A separate 110 mm run, dispatched 11 ticks later,
changed from −27.6 to +4.9 mm with the same compiled rules. Both Save
actions committed mid-swing and their fresh-process continuations matched
all 16 selected observations through IK release. These are headless
measurements of the calibrated Knight lane.
