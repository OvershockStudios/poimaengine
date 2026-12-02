# Task playbooks

Choose a task, check its prerequisites, then follow the linked guide from the
repository root. Discover the current build's capabilities and focused schemas
before making changes. A checked-in example does not enable features missing
from your executable.

For a small context budget, select one task, request capability discovery and
then retrieve only its relevant method, mutation and component schemas. Read
the linked subsystem invariants before changing state; load deeper reference
when a prerequisite, error or observation calls for it. Follow the
[focused discovery guide](WORLD_SERVICE.md) rather than repeatedly sending the
complete command catalogue to an agent.

Compatibility has several separate parts: the engine build version, the
[authoring-core contract](AUTHORING_API_COMPATIBILITY.md), the required gameplay
service prefix/features and cooked asset formats. A matching authoring contract
does not establish that a gameplay artifact or renderer is compatible. Use
the guide's recorded evidence and the actual installed capabilities together.

## Choose a discipline

Use [quality observation](QUALITY_OBSERVATION.md) to choose expected behavior,
record correlated evidence, and identify a useful impossibility check.

| Task | Start with | Check in the game |
| --- | --- | --- |
| Plan a game from a description | [Game brief interview](GAME_BRIEF.md) | Compare the first build with the creator’s agreed player experience and decisions. |
| Character animation | [Character motion](#review-character-motion), then the relevant clip, IK, or physics guide | Static pose, contact, action timing, and the intended camera at normal speed. |
| Audio and mixing | [Audio capture and playback](AUDIO.md) and [runtime sound events](AUDIO_EVENTS.md) | Listen to isolated cues and the full mix. Check repetition, spatial transitions, and the actual playback device for a device issue. |
| Hear a source through a doorway or corridor | [Doorway acoustics](AUDIO.md#route-sound-through-a-doorway) | Inspect each crossing and compare the stereo return as the same panels close, open and restore from a save. |
| Give an interior its own tail | [Room reverb](AUDIO.md#give-a-room-a-reverberant-tail) | Inspect the room at each doorway, then compare the return after a short sound with the dry mix. Check the tail across an exit. |
| Hear a reverberant room from outside | [Room returns through doors](AUDIO.md#hear-a-room-through-its-doorway) | Play a short impulse before opening the door. Compare the remaining tail with a capture that has the room send disabled. |
| Camera and staging | [Authored lenses](CAMERA_LENSES.md), [camera motion](CAMERA_POSES.md), and [subject focus](DEPTH_OF_FIELD.md#keep-a-moving-subject-in-focus) | Match framing, focus and input timing. Check that camera effects leave player aim and control intact. |
| Interactions | [Input actions](INPUT_ACTIONS.md) and [physics queries](PHYSICS_INTERACTIONS.md) | Confirm the same input both changes the intended object and gives legible feedback. Check overlap, interruption, and save continuation where required. |
| Melee contact | [Blade sweeps](MELEE_CONTACT.md) and [pose comparisons](POSE_FRAME_COMPARISON.md) | Inspect the moving blade at the active ticks. Test a clear miss, a solid blocker and save continuation after first contact. |
| Game UI | [Native UI authoring](GAME_UI.md) and [presented UI inspection](PLAYER_UI_OBSERVATION.md) | Check the creator's licensed artwork for a cohesive set of frames and icons. Verify the rendered layout, contrast, focus, clipping and navigation at the target resolutions and input modes. |
| Effects and lighting | [Render diagnostics](RENDER_DIAGNOSTICS.md), then the supported effect or light guide | Capture the effect with its trigger visible. Check repeated execution, depth, readability and the cost at the relevant quality tier. |
| Reduce shimmer on detailed materials | [Normal-map filtering](MATERIAL_AUTHORING.md#reduce-shimmer-from-fine-normal-map-detail) | Compare matched camera positions with the original and cooked normal maps. Verify the effective binding, stable normals and relocated export. |
| Emit attached or detached particles | [Scene particles](PARTICLES.md) | Compare source pose and live trajectories at committed ticks. Check named bursts, expiry and fresh save continuation, then capture the visible effect in the exported game. |
| Leave a mark on a surface | [Persistent surface marks](SURFACE_MARKS.md) | Guard the intended first ray hit, inspect its receiver-local frame, and compare the marked surface after motion and save restoration. |
| Leave footprints with an imported character | [Planted footprints](SURFACE_MARKS.md#place-footprints-from-planted-feet) | Compare new prints with solved contact and heading, then move the support and reopen a save. |
| Compact snow under a boot | [Shaped snow soles](TERRAIN.md#shape-the-sole) | Compare the planted heading, released print, terrain depth, and collision through save restoration. |
| Wet a scene during rain | [Surface wetness](SURFACE_WETNESS.md) | Check exposed and sheltered materials, then move a wet prop under cover and restore during drying. |
| Show rain around shelter | [Rain particles](PARTICLES.md#place-a-roof-aware-rain-source) | Follow accepted weather doses, inspect moving cover, and resume falling particles from a save. |
| Stop drops, sparks or debris at a surface | [Particle surface contacts](PARTICLES.md#stop-particles-at-surfaces) | Compare a claimed contact with the surface and the next rendered frame. Move the cover and continue from a save. |
| Splash where rain hits water | [Water contacts](PARTICLES.md#splash-on-the-water-surface) | Match the impact to the committed water crossing. Verify cover and a rendered splash after save restoration. |
| Float an authored prop | [Water buoyancy](SHALLOW_WATER.md#float-a-dynamic-box) | Compare mass, displaced volume and lift, then verify float height, shoreline torque and save continuation. |
| Carry a prop through a current | [Water currents](SHALLOW_WATER.md#carry-floating-objects-with-a-current) | Compare signed face discharge with the prop's observed drift. Close a gate, check the water ledger, and reopen a save. |
| Leave a wake behind a float | [Water wakes](SHALLOW_WATER.md#leave-wakes-behind-floating-props) | Match the crest in the rendered surface, water segment query and restored save. Check propagation on both sides of a gate. |
| Push water out of a compartment with a prop | [Body displacement](SHALLOW_WATER.md#let-props-push-water-into-adjacent-cells) | Check the occupied cell, gate discharge, receiving waterline and liquid-volume ledger. Remove the prop and replay from a save. |
| Fill or drain a basin through gated reservoirs | [Connected reservoirs](SHALLOW_WATER.md#fill-and-drain-connected-reservoirs) | Compare tank stages, signed discharges, terrain waterline and combined volume across a saved replay. |
| Put liquid inside a tank | [Placed reservoirs](SHALLOW_WATER.md#place-a-reservoir-in-the-world) | Probe the tank waterline, listener and buoyancy together, then compare phases in a saved Vulkan replay. |
| Spill water from a cistern into a lower basin | [Overflow weirs](SHALLOW_WATER.md#spill-over-a-reservoir-crest) | Observe discharge above the crest, the rising receiver, and the combined ledger after restoring a save. |
| Create spray that follows a sluice or overflow | [Flow-driven particles](PARTICLES.md#drive-spray-from-committed-water-flow) | Compare committed port volume, queued births, live droplets and the saved fractional phase. |
| Render a continuous spillway or tank overflow | [Falling water sheets](SHALLOW_WATER.md#render-a-falling-water-sheet) | Compare a same-tick control, the port discharge, the visible depth and the restored sheet. |
| Show entrained bubbles within a falling sheet | [Sheet aeration](SHALLOW_WATER.md#aerate-a-falling-water-sheet) | Compare clear and aerated captures at the same tick, with unchanged opaque depth, spray and water volume. |
| Leave a foam patch where a spillway lands | [Impact foam](SHALLOW_WATER.md#leave-foam-in-the-receiving-pool) | Observe the center and fringe while the water is flowing, after closure and after decay. Restore a closed-gate save. |
| Make a spillway, sluice or pipe sound follow its flow | [Water-driven audio](AUDIO_EVENTS.md#drive-an-emitter-with-water-flow) | Compare signed port discharge, the gain target and a continuous recording across gate closure and restoration. |
| Change a reflection while a sound is playing | [Early reflections](EARLY_REFLECTIONS.md#playback-and-recovery) | Compare the selected face and recorded stereo on both sides of the handoff. Check that the source still has one voice. |
| Make rain splash or sparks scatter on contact | [Contact bursts](PARTICLES.md#spawn-a-burst-at-contact) and [surface routing](PARTICLES.md#vary-a-burst-by-surface) | Inspect the hit, selected emitter and sprite motion. Reopen a save and compare the continuation. |
| Shape a local water surface | [Water regions and ripples](SHALLOW_WATER.md#author-surface-ripples) | Verify water levels and terrain collision, then compare the visible normals at the same tick after restoring a save. |
| Light water with underwater sun shafts | [Sun shafts](SHALLOW_WATER.md#let-sunlight-shaft-through-water) | Compare clear and shadowed views at the same tick, and check that dry pixels and opaque depth stay exact. |
| Compare highlight roll-off and scene contrast | [Tone mapping](HDR_COMPOSITION.md#choose-a-tone-mapper) | Capture the same tick and exposure in each mode. Compare displayed color with matching upstream HDR probes. |
| Ground small sunlit detail | [Screen-space contact shadows](SHADOWS.md#ground-small-casters-with-screen-space-shadows) | Capture one camera pose with and without the effect. Inspect directly lit contacts and compare unrelated light and depth samples. |
| Carry color from lit geometry into a room | [Local diffuse bounce](DIFFUSE_BOUNCE.md) | Compare raw and composed HDR at a receiver, with the donor lit and dark. Check the camera path and GPU time in the target scene. |

## Start with a complete example

| Result | Guide | Prerequisites | Completion check |
| --- | --- | --- | --- |
| Play and export a physical-character yard | [Playable Physical Character Yard](../examples/physical-character-yard/README.md#play-the-sample) | Sample 0.0.235 with qualified native 0.0.234, original pinned CC0 Knight GLB/license, matching 496-byte SDK and selected CoreCLR or Windows NativeAOT backend. Interactive play requires Windows Vulkan. | Independent player movement, localized hits, physical takeover, authored/live target poses, rate and transition controls, individual strengths and release. Complete 104-field save continuation and relocated native export are qualified separately from physical input and motion quality. |
| Follow fitted animation motion with physical joints | [Target velocity guide and checks](PHYSICAL_TARGET_VELOCITY.md) | 0.0.236 simulation build, calibrated drive/animation profiles and explicit `velocity_tracking: true`; existing 496-byte C# controls apply. | Inspect both fitted interval endpoints and target velocity; verify complete rollback and warm/cold saves. Native/CLI checks cover enabled and legacy profiles; the imported Windows NativeAOT workflow adds complete state and matched captured observations. Continuous motion quality, balance and recovery remain separate. |
| Control joint poses through native physics | [Physical joint drives](PHYSICAL_DRIVES.md), [compiled fixture](../tests/managed_physical_drive_gameplay/README.md) | 0.0.232 simulation build, calibrated opted-in joints, explicit physical takeover; compiled controls require `physical_rig_drive_v1` and 448-byte services. | Set joint-frame orientation and strength, inspect actual response, disable without restoring animation ownership, and preserve complete controls through rollback and warm/fresh-process saves. Balance, get-up and imported-character motion quality remain separate. |
| Transfer an animated rig into passive physics | [Physical rigs](PHYSICAL_RIGS.md) | Engine 0.0.218/schema 122 for the default uniform frame; 0.0.219/schema 123 for `skeletal_fixed_scale`. Requires simulation, complete rig-node mapping and a calibrated profile. C# controls require explicit `physical_rig_v1` opt-in and the 424-byte prefix. | Compare committed poses/momentum, apply localized impulses, inspect solved bones and retain complete rollback and warm/cold continuation. Active balance, recovery and coordinated controller ownership are separate work. |
| Transfer an original imported humanoid from animation to physics | [Physical Character Yard](../examples/physical-character-yard/README.md) | 0.0.219+ simulation build with the fixed-scale frame, Python, original pinned CC0 Knight GLB/license and an external process-tree owner. Linux headless qualified. | Preserve all 76 takes, compare all 57 source poses after six playing ticks, verify native fall/hit/settle/wake and eight complete warm/cold archive pairs. Rendered motion/contact quality, controller transfer and full-body Native AOT remain separate. |
| Blend original character clips through passive takeover | [Compose original clips](../examples/physical-character-yard/README.md#composing-original-clips) | 0.0.220+ simulation build with the explicit bounded-scale frame, Python, original pinned CC0 Knight GLB/license and an external process-tree owner. Linux and Windows headless qualified. | Preserve actual source scales in a shared Idle/Run/Death_B world, transfer the committed blended pose, and verify fifteen archives and eight complete warm/cold comparisons. Controllers, active control, rendered quality and full-body Native AOT remain separate. |
| Add sky illumination and roughness-dependent reflections | [Environment IBL](ENVIRONMENT_IBL.md) | Engine 0.0.217/schema 121, enabled procedural sky; appearance needs Windows Vulkan and floating-point linear sampling. | Inspect optional authored presence, capture diffuse/specular response and inspect cached generation/release diagnostics. Local geometry GI and continuous animated updates remain separate. |
| Add ground haze and lit beams | [Height fog](HEIGHT_FOG.md) | Windows Vulkan color at one sample. Choose up to two authored spotlights. | Capture near and far surfaces at one camera pose. Compare raw and resolved HDR and check that nearby occluders shadow the beam. |
| Give an NPC sight and last-seen memory | [Perception Yard](../examples/perception-yard/README.md), [optional package](../packages/ai/README.md) | Engine 0.0.217 with simulation, managed gameplay, game UI, matched SDK/bridge and .NET 10/C# 14. Linux headless and Windows CoreCLR qualified. | Run real native occlusion cases, inspect explicit scalar memory and independently verify complete rollback, warm/cold saves and continuation. No renderer is required. |
| Verify compiled scalar components through a source project and exported game | [Compiled-component workflow](COMPONENT_GAME_WORKFLOW.md) | Matching Windows native simulation/gameplay host and installed runtime, native Python, trusted Native AOT ComponentGame; .NET SDK/native linker for fresh publication; supervising Windows Job | Actual bundled executable, typed component pagination and observations, Tick save/load, cold restoration and rejected-callback rollback pass. Scalar fixtures and selected observations do not establish a complete internal snapshot or stable runtime release. |
| Measure a combined native game workload | [Performance Yard](../examples/performance-yard/README.md) | Windows Vulkan player, licensed audio-enabled Relay world, matching Native AOT module, native Python and a free desktop window | Retain focused raw rows, actual 60 Hz simulation progress, weighted geometry/light work, route laps and process samples. Report timing misses separately; a short run does not close the reliability gate. |
| Check cumulative native play and checkpoint replacement | [Performance Yard reliability](PERFORMANCE_YARD_RELIABILITY.md) | Prepared autonomous world/manifest, matching Windows Native AOT artifact, native Python, Vulkan/audio and an available interactive desktop; bounded process-tree owner | Verify 40 replacements, at least 1,800 cumulative unpaused seconds, complete state/retry equality and fresh-process continuation. Preserve failed attempts; bounded diagnostic reads and short timing windows do not close the full Alpha gate. |
| Align process-memory samples with test operations | [Process-memory timelines](MEMORY_TIMELINE.md) | Native Windows Python for counters; the full reliability prerequisites for integrated recording | Opt in to exact query brackets and bounded phase marks. Keep crossing queries unassigned and inspect recording errors; the isolated self-process probe does not qualify game-memory growth. |
| Edit compiled game code while retaining the match | [Relay Yard iteration](RELAY_YARD_ITERATION.md) | Matching Windows CoreCLR engine/SDK/bridge/generator, hostfxr, .NET SDK, component manifest, licensed character/audio inputs and a free Vulkan window | Prove changed behavior on the first updated Tick and exact state preservation through 20 real edits. The recorded functional pass has a 7.598753 s p95 timing miss against 3 s. Authored edits require explicit restart; saves use the exact old image, with no Native AOT reload claim. |
| Verify an agent-authored delivery game and native bundle | [DEPOT RUN](evidence/fixtures/agent-depot/README.md) | Windows simulation/gameplay/UI engine, matching Native AOT artifact, Python; .NET/native linker for publication; Vulkan/accessible desktop for optional paused-Begin | Independent ordered/negative controller checks, complete same/fresh-process restoration, immutable native inventory and optional bundled-runtime/paused-Begin proof. Original failed attempt and explicit recovery remain separate. |
| Publish and export through engine jobs | [Development profile task](DEVELOPMENT_PROFILES.md) | Matching native host, .NET/native linker, Python publisher, configured project/output roots and installed runtime; separate build-tool consent | Poll a verified artifact/result, preserve exact retries, independently validate native callbacks and bundle closure; failures/cancellation return no success result. Linux headless publication and Windows bundle export have separate scope. |
| Publish generated C# gameplay with installed authoring tools | [Installed authoring pack](AUTHORING_TOOLS.md) | Python 3.10+, installed .NET 10 SDK/native linker, complete inventoried pack and external game source; a matching native runtime for adoption/export | Validate the pack, bind its binary SDK/analyzer, publish with the manifest guard and inspect the complete native artifact. The recorded Windows workflow passes native callbacks, full save continuation and relocated export while the original checkout path is unavailable; an optional v2 pack also supports installed CoreCLR development; clean-machine setup remains separate. |
| Compile, diagnose and reload an installed C# game | [CoreCLR authoring](AUTHORING_TOOLS.md#compile-and-reload-with-coreclr) | Matching Windows runtime with simulation, managed gameplay and game UI for the reproducer, v2 pack, Python 3.11+, installed .NET 10 SDK/hostfxr and trusted game source; no native linker for this route | Inspect actual compile diagnostics, repair source, reload with fresh native guards, verify changed Tick behavior and complete warm/fresh-process save continuation. [Reproducer](../tests/coreclr_authoring_workflow.py). |
| Create and safely reconcile a small hierarchy | [Guarded scene edit](../examples/guarded-authoring/README.md) | Native authoring executable, Python 3.9+, installed Python client, new world path; no GPU or .NET required | Script prints `passed: true` after preview, conflict rejection, deliberate reconciliation, receipt replay and fresh-owner persistence. |
| Play a first-person collection game and continue a checkpoint | [Collection Room](../examples/collection-game/README.md) | Simulation, game UI and the matching compiled C# gameplay backend; .NET 10 SDK to build gameplay; Python for the launcher. CoreCLR also needs the matching bridge and hostfxr. Interactive play needs Windows Vulkan. | `--verify` checks collection through native input/raycast and continuation in a fresh process. Optional captures need a renderer and chosen GPU. |
| Run a guard's patrol, investigation and pursuit | [Patrol Room](../examples/managed/PatrolGame/README.md) | Simulation, managed gameplay, game UI, matching CoreCLR bridge/hostfxr, .NET 10 SDK and Python. Interactive play needs Windows Vulkan. | The documented headless verifier checks decision outcomes, wall occlusion, compatible reload and fresh-process checkpoint continuation. |
| Import a licensed weighted character and inspect its poses | [Imported character](IMPORTED_CHARACTER.md) | Native executable, Python 3.9+, pinned original GLB and a new output directory; runtime poses need simulation, optional images need Windows Vulkan | Compare source-derived transforms and geometry, inspect the converted root and retained skin, and verify source-independent fresh-owner content. |
| Control an imported character and export its compiled game | [Character Yard](../examples/character-yard/README.md) | Matching 0.0.71 engine/SDK, pinned original GLB, Python and .NET 10 SDK; simulation, navigation and the selected compiled gameplay backend. Windows graphics need Vulkan and game UI; export needs a matching installed runtime and Windows Native AOT artifact. | Independent source-pose and native route checks, reload/rejection policy, same/fresh-owner checkpoints; relocated exported player runs before a separate bundled-runtime contract. |
| Build and export controller-driven idle/run locomotion from original FBX clips | [Locomotion Yard](../examples/locomotion-yard/README.md) | Matching 0.0.75 engine/SDK, pinned original CC0 FBX body and separate takes, Python and .NET 10 SDK; simulation, navigation and the selected compiled gameplay backend. Windows captures need Vulkan and game UI; export needs a matching installed runtime and Windows Native AOT artifact. | Independent original-source pose/skin and cumulative playback checks, native physical detour, compatible reload and exact midfade save continuation; relocated source-free player runs before separate bundled-runtime qualification. |
| Use an intact multi-take GLB character in compiled locomotion | [Knight profile](../examples/locomotion-yard/README.md#original-knight-library) | Native 0.0.174+ reader, original CC0 Knight GLB/license, generated component manifest and compatible compiled game; simulation, navigation and game UI. | Original Idle/Running_A selection with every take retained, controller-driven detour, full moving-fade warm/cold saves and a separate relocated Windows read-only game-service export. Rendered appearance and contact/IK are separate. |
| Publish and export an agent-authored character route game | [Knight: Two Signals](evidence/fixtures/agent-character-intake/README.md) | Windows Python, .NET 10 SDK, qualified x64 linker dependencies, complete installed authoring pack and matching native runtime. | Newly compile the unchanged C#, adopt with exact hashes and inspect the exported player. Separate recorded native checks cover route, full save restoration and relocated continuation; the original fresh attempt remains failed and the world correction is assisted. |
| Author, playtest and export an imported-character game without a window | [Headless Locomotion Yard](../examples/locomotion-yard/README.md#author-playtest-and-export-without-a-window) | Native Python 3.11+, licensed Kenney or Knight sources, compatible published Native AOT artifact and component manifest; simulation, navigation and game UI. Export additionally needs a matching installed runtime; source guards need schema 105+. | Public author/verify/export stages; original RPC traces, project-owned gameplay, complete immediate moving-fade restores, fresh-owner delivery and relocated bundled service. No compiler, renderer or CoreCLR is used by the workflow. |
| Author a grip, release or joint pose | [Joint rotation clips](ANIMATION_ASSETS.md#author-joint-rotation-clips) | Native 0.0.246 / schema 138, a cooked model hash and calibrated joint axes or quaternions. | Append clips, layer a masked pose over the base motion, and verify joint orientation and save continuation. Review skin contact in the player view. |
| Drop a held prop and verify its motion | [Release to world physics](ITEM_ATTACHMENTS.md#release-to-world-physics) | Native 0.0.258, simulation, a live item attachment and a dynamic box template. Windows Vulkan for captures. | Inspect the item pose and explicit launch velocities, confirm world visibility, and compare cold and uninterrupted motion through floor contact. Reclaim the visual and retire the proxy. |
| Wire a drop input into compiled gameplay | [Compiled held-item release](../tests/fixtures/item_attachment_release_gameplay/README.md) | Native 0.0.259, simulation, compiled gameplay and `item_attachment_release_v1`. | Read a blocked-release result, retry from the saved tick, and check the final animated pose, world physics and same-tick save after the drop action. |
| Pick up a dropped prop | [Sampled pickup](ITEM_ATTACHMENTS.md#pick-up-a-released-item) | Native 0.0.260, simulation, released item with an active dynamic proxy, and cooked hand and prop samples. C# uses `item_attachment_pickup_v1`. | Verify the grip at the final pose, check the body's retirement with a ray query, and reload the previous miss and successful pickup in separate processes. |
| Measure imported dimensions at a chosen pose | [Posed model bounds](ANIMATION_ASSETS.md#measure-a-posed-model) | Native 0.0.178 / schema 106, a cooked model hash, and an open world client; no renderer required. | Read whole-model rest or clip-pose extrema without vertex pagination; selected roots, shared geometry and rigid equipment count. Choose collision geometry explicitly. |
| Add procedural recoil, bob, sway and shake | [FPS Feedback Range](../examples/fps-feedback/README.md) | Engine 0.0.208 or newer with `camera_pose_v1`, matching gameplay SDK, simulation, managed gameplay and game UI; .NET 10 SDK, Python and platform hostfxr. Interactive playback also needs Windows Vulkan. | Separate logical aim from camera/weapon effects, cycle authored/seeded/hybrid modes, and inspect complete same/fresh-process save continuation. Independently toggle [effect](PLAYER_POSE_PRESENTATION.md) and [FOV](PLAYER_LENS_PRESENTATION.md) interpolation; configure the sample’s [foreground clearance](VIEWMODEL_CLEARANCE.md) capsule. New-consumer Native AOT/export remain separate. |
| Play a compiled first-person traversal course and continue its checkpoint | [Traversal Yard](../examples/traversal-yard/README.md) | Matching 0.0.127 engine/SDK and component manifest, pinned CC0 body/Idle/Run sources or a prepared cooked world, Python; simulation, navigation, game UI and the selected compiled backend. Optional images need Windows Vulkan. Export needs an installed stripped runtime and Native AOT artifact. | Complete the steps, crouch passage, physical lift, three beacons and return using semantic inputs; verify full version-9 saves across cold owners and real UI controls. CoreCLR/Native AOT gameplay, AMD captures and relocated Windows Native AOT playback/course/save checks passed. |
| Inspect, control and capture an exported game through agents | [Native game service](GAME_SERVICE.md) | Verified matching runtime bundle, native service executable and local client; rendering needs Windows Vulkan, compiled menus need the published native artifact | Auto-loaded source-free runtime, guarded menus/retries/reconnect, observed player settings, checkpoint replacement, immutable bundle and clean shutdown. |
| Verify settings and checkpoints in a relocated Windows game | [Exported player settings](EXPORTED_PLAYER_SETTINGS.md) | Matching engine/installed runtime, genuine published settings Native AOT fixture, native Windows Python, accessible desktop and Vulkan; new output directory | Native-window UI routing, final live settings, save replacement, source-free launch and immutable bundle inventory. |
| Author a blockout and capture its appearance | [Courtyard scene](SCENE_CAPTURE.md#try-the-example) | Native authoring executable and new world path; capture additionally needs a Windows Vulkan renderer, display and supported hardware | Inspect the transaction result and capture metadata, then view the saved image. Linux authoring-only builds can create the scene but cannot capture it. |

The game examples use deliberately small fixtures. Scripted input and renderer
readbacks do not establish physical mouse/controller behavior or game-scale
performance. Collection Room's development directory is not an exported game
bundle; its guide links to the separate native-gameplay and project export
contracts. Character Yard includes a tested Windows export verifier that removes
only its owned source project before running the relocated game. Its single
stationary source take does not supply a locomotion library. Locomotion Yard
extends the compiled workflow to separate original idle/run clips, explicit
retargeting and controller-derived playback rates; it does not supply foot
locking, IK or automatic stride fitting.

## Continue an existing project

These guides provide operations to compose into your own workflow. Supply the
project, entity IDs, revisions and assets they require; they do not build a
complete game for you.

Use the [coverage inventory](DOCUMENTATION_COVERAGE.md) to see which manual,
reference, task and human workflow pieces exist for a supported mechanism and
which still need documentation. A task index is not a completeness claim.

| Task | Guide and prerequisites | Check the result |
| --- | --- | --- |
| Import and inspect an original multi-take character library | [Character library intake](CHARACTER_LIBRARY.md); 0.0.174+ native engine, pinned original CC0 Knight GLB/license, native Windows Python 3.11+ and an owned process supervisor | Compare complete source/cooked curves, geometry and skin data; verify independent rigid/skinned poses, rejection preservation and relocated cold reopening with the admitted source path absent. |
| Iterate with bounded reads, guarded edits and compiled gameplay | [Agent iteration](AGENT_ITERATION.md); connected client, existing project, known live IDs and task-specific capabilities/toolchain | Keep observation guards, distinguish rejected and uncertain operations, verify real behavior and presentation, and close only owned lifetimes. |
| Edit a session already open in an editor or headless host | [Shared sessions](SHARED_SESSIONS.md) and [Python connection/recovery](PYTHON_CLIENT.md#share-an-editor-or-headless-host); running host, endpoint name and matching native bridge executable | Read the current revision, submit guarded edits and inspect their result. Detaching a client leaves the owner running. |
| Compose separate character clips and diagnose a rejected skeleton | [Separate clips](FBX_IMPORT.md#compose-separate-clips) and [structured recovery](FBX_IMPORT.md#inspect-a-composition-failure); native authoring build, actual base/donor files and an open world client | Inspect the cooked clip list on success. On rejection, inspect the first donor's bounded node/frame report and confirm world revision, history and published assets remain unchanged; correct source compatibility before retrying. This does not retarget clips. |
| Convert different bone axes at an explicit common reference pose | [Reference-frame conversion](ANIMATION_FRAME_TRANSFER.md); supporting native build, a skinned base, matching named ancestry, coincident reference joint origins and exactly uniform mapped scales | Inspect original reference selectors and parsed-model fingerprints, sample target joint/skin motion, then observe a render. Reject changed proportions or stance; root motion stays in the visual rig. The guide includes source-independent contract and optional Vulkan checks. |
| Inspect original takes and retarget their orientations onto a target body | [Explicit rotation retargeting](ANIMATION_RETARGETING.md); supporting native build, original base/donor sources, matching named ancestry and chosen reference poses | Guard every selection with inspected original-model fingerprints, declare target positions/scales and any selected translation deltas, then compare sampled and rendered motion. Import preserves target geometry/binds; controller speed, loop quality and foot contacts require separate authoring. |
| Keep calibrated feet anchored on a moving support | [Planted-foot locking](FOOT_PLANTING.md); native 0.0.213/schema 118, simulation, calibrated automatic IK slots and static/kinematic supports. The original-character verifier additionally needs the pinned Knight GLB/license and Python. | Inspect cached anchors and actual sole residuals, release/rearm explicitly, compare complete warm/cold saves and continued support motion. Gait annotation, pelvis balance and dynamic supports remain separate. |
| Bake and apply a procedural material | [Procedural materials](PROCEDURAL_MATERIALS.md#generate-inspect-and-apply) and [original recipes](../examples/materials/README.md); writable world, supported recipe and target geometry with suitable UVs/tangents | Poll the actual terminal job result, apply returned bindings through a guarded transaction and inspect the effective material. Observe a render when checking appearance. |
| Cook terrain for a scene | [Terrain authoring](TERRAIN.md#author-terrain-in-a-world) | Check the heightfield digest, attach the same tile to rendering and collision, and verify the seam in a capture and a raycast. |
| Leave a persistent depression in snow | [Cooked snow tiles](TERRAIN.md#compact-snow-on-cooked-tiles) and [planted feet](TERRAIN.md#leave-depressions-with-planted-feet) | Guard a scripted hit or inspect the held and ready phases of a foot release. Compare heights and collision across the seam, then continue from a fresh save load. |
| Place foliage or stones on a terrain patch | [Foliage planning](FOLIAGE_SCATTER.md#place-foliage-in-a-world) | Review exclusions and ground contact, commit the placements at the reviewed revision, and verify the selected meshes in a relocated export. |
| Check whether a rock, slab or bridge rests on its intended surface | [Placement audit](PLACEMENT_AUDIT.md) | Sample several local points against the intended colliders, then check the same placement in the player view. |
| Bend foliage in wind or near a character | [Foliage motion](FOLIAGE_SCATTER.md#bend-foliage-with-wind-and-character-proximity) | Set the mesh-local anchor and check the bend, shadow and reported tip at the same runtime tick. |
| Drive the sun and sky from gameplay time | [Solar lighting](WEATHER_CYCLE.md#drive-the-sun-and-sky) | Share the weather clock, inspect the committed light and sky, and verify play and save continuation. |
| Render atmospheric daylight, twilight and distance haze | [Atmospheric sky](ATMOSPHERE_SKY.md) | Inspect the authored profile and compare captures across sun angles, altitude and surface distances. |
| Set up moving cloud cover | [Volumetric clouds](VOLUMETRIC_CLOUDS.md) | Tune cloud height, coverage and wind, then compare two captures at specific committed world times. |
| Flood a terrain basin through a sluice | [Terrain-bound water](SHALLOW_WATER.md#author-a-terrain-bound-region) | Compare dry and opened cells, check the volume, then repeat the release from a fresh save load and verify the relocated game. |
| Add inspectable weapon actions | [Weapon actions](WEAPON_ACTIONS.md) and [range sample](../examples/weapon-actions/README.md); supporting C# gameplay host/SDK, fixed-tick input and saved primitive fields | Drive hit/recoil effects only from accepted Shot events; verify cadence, interrupted reload accounting and complete cold save continuation. |
| Configure directional contact hardening | [Directional shadows](SHADOWS.md#directional-contact-hardening); native 0.0.216/schema 120, a shadowed directional light and Vulkan capture/player support | Clone complete Light/Environment components, select `pcss_directional` and optionally set the emitter diameter. Inspect effective diagnostics and a capture; compare frame cost and respect the resolution floor, bounded radius and local-light fallback. |
| Cut out a textured surface | [Alpha-masked materials](MATERIAL_ALPHA.md) and [material bindings](MATERIAL_AUTHORING.md); 0.0.209 or newer, a PBR drawable and suitable UVs for texture alpha | Inspect mode, opacity and cutoff; verify background visibility and matching shadow holes. Use geometric openings for collision. Live adoption additionally needs the running material guards. |
| Find authored users of an asset | [Asset references](ASSET_REFERENCES.md#query); current world and asset or owner identity | Follow every page at the observed revision. This reports authored bindings; use dependency validation separately to establish that resources resolve. |
| Save after removing played sound emitters | [Emitter lifetime/save task](AUDIO_EVENTS.md#removing-emitters-and-saving); simulation build, imported mono 48 kHz WAV and hierarchical emitter recipe. Device playback is separate. | Compare surviving voices, sample cursors and allocator after fresh-owner restore; removing every emitter must not recycle handles. The task links an executable relocation/rollback check. |
| Investigate native execution cost | [Profiler](PROFILER.md#command-service) and [native jobs](JOBS.md#profiling); matching build and reproducible workload | Run the workload between recording start/stop, inspect the sealed capture and export it. Account for waits, overlapping intervals and dropped records. |
| Observe, pause, edit and capture a live native game | [Live player](LIVE_PLAYER.md); Windows native shared headless host, simulation, Vulkan rendering, authored Camera and new capture outputs. Replay additionally needs a CharacterController. | Separate launch acknowledgement from readiness, inspect identity/tick, make guarded paused edits, capture without advancing simulation and retain the terminal report on stop. |
| Author a reusable hierarchy and resolve its live members | [Runtime instances](RUNTIME_INSTANCES.md); supporting simulation build, frozen recipe graph and focused schemas; compiled resolution additionally requires a matching SDK/bridge or Native AOT artifact declaring hierarchical_instances_v1 | Inspect the committed local-to-live map, verify independent copies and guarded receipt replay, repair incoming references before removing the whole root, and observe saved/restored state. Source oracle links do not establish qualification on a different build. |
| Upgrade a retained hierarchical game checkpoint | [Save-upgrade task](SAVE_UPGRADES.md#task-upgrade-a-retained-hierarchical-game) and [compiled fixture instructions](../tests/fixtures/instance_save_evolution/README.md); supporting engine, exact retained source world/cooked closure/slot, separate real source/target gameplay artifacts and target manifest. Native AOT images require separate processes. | Verify the source before retirement, approve every capacity change, preserve root/member maps and ordered arrays, inspect new defaults and immediate native state, then check actual compiled callbacks and same/fresh-owner continuation. A denied edge must leave current state and original storage unchanged; loading alone does not write an upgraded slot. |
| Build and continue a small compiled first-person game | [Relay Yard](../examples/relay-yard/README.md); matching native gameplay artifact and component manifest, original licensed FBX files and simulation/navigation/import support. Graphical export additionally needs a stripped Windows runtime and Vulkan. | Drive actual controller pickups, native courier navigation and animation, compiled menus and guarded checkpoints. Export, remove owned source and load partial progress in a fresh game service before completing the objective. Retain failed attempts and distinguish semantic input/readbacks from physical-device qualification. |
| Add licensed cues and verify active-sound checkpoint continuity | [Relay Yard audio](../examples/relay-yard/README.md#optional-licensed-audio); matching Native AOT game, complete component manifest, licensed FBX sources and included sound set. Device checks need Windows Vulkan and an output device; Linux uses `--offline-only`. | Real movement/raycast/Use generates cues; exact fresh restore preserves voice cursor and cadence. Compare continuous device output against a fresh offline replay, then check natural completion without duplicate allocation. Export includes cooked audio and credits; paused stepping does not qualify continuous playback. |
| Evolve and complete a retained compiled game | [Relay Yard upgrade](../examples/relay-yard/UPGRADING.md) and [gameplay/content boundary](ALPHA_GAMEPLAY_PROFILE.md); actual retained source world, cooked closure, checkpoint and artifact, plus a separately compiled persistent target. | Exact-restore the source first, explicitly authorize a hash-bound edge, inspect every preserved field/native state before callbacks, complete the remaining game, then deliberately save and exact-reopen the target in a fresh process. Rejected loads and retries must leave committed state and original storage unchanged. |
| Configure portable player preferences and launch a game | [Player settings](PLAYER_SETTINGS.md); supporting native build, writable profile parent directory, authored camera and optional existing input profile. Visible checks need Windows Vulkan; export needs a matching runtime. | Preview and commit a guarded sparse patch, inspect its receipt, launch with the observed settings revision and check effective values, sources and presentation outcomes. Preferences and authored/save state remain separate. |
| Adjust and observe live player preferences | [Live-settings task](PLAYER_SETTINGS.md#task-adjust-and-observe-a-live-player); matching 0.0.80 Windows simulation/rendering build, installed Python client, active shared-headless interactive player and new capture outputs. Visible UI needs authored logical controls; actual output gain needs enabled audio. | Preview without publication, commit with separate control/configuration guards, wait for the exact presented revision and capture without advancing simulation. Recover an exact receipt and inspect frozen graphics versus next-launch intent. Persist a profile separately; compiled settings menus and physical input/audio behavior are separate checks. |
| Build and verify a compiled native settings menu | [Compiled settings task](COMPILED_PLAYER_SETTINGS.md#task-author-and-use-the-compiled-menu); matching 0.0.81 SDK/bridge or Native AOT artifact, simulation and native UI. Attached menu checks additionally need Windows Vulkan and `--capture`. | Verify unavailable headless callbacks, staged/accepted tickets, rollback and same/fresh-owner saves. Inspect the rendered menu and independent FOV/UI readbacks; distinguish current graphics from next-launch intent. |
| Package a project with a native runtime | [Projects and export](PROJECTS.md#install-a-runtime-and-export); valid project manifest, cooked dependencies, installed feature-compatible runtime and exact matching engine version | Inspect the exported bundle and use the documented launch/verification workflow. Compiled gameplay requires the matching native artifact; saves use external mutable storage. |

## Compose and recover

Read the [authoring-core contract](AUTHORING_API_COMPATIBILITY.md) and
[deliberate recovery rules](PYTHON_CLIENT.md#failure-and-deliberate-recovery)
before handling stale edits or unknown outcomes. Retain the original request
and receipt when recovering an interrupted mutation. A successful command
acknowledgement is not always completion of a background operation.

Longer workflows should compose these guides and verify both semantic state
and the relevant image, sound or gameplay outcome. Future terrain, FPS and
other capability plans are in the [roadmap](ROADMAP.md); they are not runnable
instructions. Codex and Claude skills will serve as compact entry points to
qualified workflows under the [documentation standard](DOCUMENTATION.md).

## Review character motion

Use separate first-person and third-person checks when both perspectives matter.
For a movement-quality pass, choose a licensed motion capture take or filmed
performance with comparable intent, speed and load. Review the in-game take at
normal speed for weight, anticipation, contact, follow-through and recovery.
Then use slow playback and joint or contact readouts to locate defects. Compare
both an isolated action and the transitions into and out of it.

### First person

In first person, verify the static rest and equipped poses before adding motion.
Check the arm roots, wrist and palm transforms, hand-to-prop grip and viewmodel
clearance from the player camera and from front, side and top. Then replay the
action at normal speed, including interruption, recovery and camera motion.
For a multi-step grip, record which hand or socket owns the item and where each
hand should touch it at each phase. Transfer a rigid item at the agreed contact
tick and verify that it follows the new anchor. [Item attachments](ITEM_ATTACHMENTS.md)
Use [frame comparisons](POSE_FRAME_COMPARISON.md)
to compare requested and achieved wrist, palm
and finger positions in item space. Then sample the visible finger pad against
the chosen handle triangles at the same tick. Keep the sampled surface point
fixed when comparing a grip before and after adjustment. [Surface measurements](SURFACE_MEASUREMENTS.md)
Use those samples as [handoff contact limits](ITEM_ATTACHMENTS.md#require-contact-at-sampled-points)
when changing which hand holds the item.
Check the fingers for clipping and the elbow
for flips as the hand lets go, reaches and regrips. Check the final mixed joint
rotations against the equipped pose and calibrated hinge or swing/twist limits.
[Committed joint angles](JOINT_POSE_CHECKS.md)
Use a complete reload and a
bow draw and release as separate checks when qualifying these capabilities.
For a visible first-person body, inspect look-down views during standing,
crouching, stepping and turning. Check leg placement against actual ground and
keep the local camera clear of the head and overlapping foreground meshes.
Use [camera poses](CAMERA_POSES.md) and [viewmodel clearance](VIEWMODEL_CLEARANCE.md)
to inspect their separate engine controls.

#### Review a grip through an interrupted action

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
[Measured example](evidence/m2-first-person-grip-motion.json)

Use the [reach and pickup example](../examples/reach-pickup/README.md) to
drive the same contact check from game input. Its compiled gameplay combines
a timed reach, oriented IK, a finger layer and recoverable native pickup.

#### Review a blocked reach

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
Use [pose clearance](POSE_CLEARANCE.md) with calibrated shoulder, forearm,
palm or finger segments to distinguish endpoint overlap from a conservative
obstruction between clear poses. Record one batch of clearance observations
per tick and submit the committed points from the prior reply with the same
segment definitions. Add `--clearance` to the command above to include each
blocking segment and obstacle, its contact phase, and penetration in
millimetres. The review rejects missing samples, changed segment definitions or
a previous pose that differs from the preceding reply. Use one uninterrupted
structure revision per clearance review.
[Measured imported rig](evidence/m2-imported-pickup-motion.json)

### Third person

For third person, select a visible weight shift or contact to verify. Keep the
same camera, clips and player inputs across takes. Compare the pose and movement
through a start, turn, stop or action. For a gait change, use [phase matching](ANIMATION_PHASE_SYNC.md)
and check the supporting foot, body travel and follow-through across the whole
blend. Use [grounding observations](FOOT_PLANTING.md) for planted contacts and
[physical pose diagnostics](PHYSICAL_POSE_DIAGNOSTICS.md) for joint-angle limits.


## Measure native frame cadence

1. Start a shared native player and wait for `player.inspect.ready`.
2. Use [frame performance capture](FRAME_PERFORMANCE.md) to start a guarded,
   preallocated recording. Warm up the workload before evaluating steady data.
3. Preserve raw intervals and flags; avoid captures/imports/save operations during
   the steady interval. Record any intervention rather than hiding its delay.
4. Stop to drain pending GPU work, freeze, and read immutable frame pages. Inspect
   dropped/failed/pending counts before comparing percentiles.
5. Sample the actual native process with the Windows memory tool. Keep working set
   and private commit distinct; this does not measure GPU residency. Use
   [GPU memory diagnostics](GPU_MEMORY.md) for separate heap allocation estimates
   and budgets, keeping device identity and sample age.
6. Retain workload, hardware, build/settings identity and raw evidence. The small
   [qualification probe](../tests/player_performance.py) checks telemetry integrity;
   it does not establish a game-scale performance result.

## Change a running material

1. Discover `runtime.material.apply` and inspect the authored material. Preserve its texture bindings and `double_sided` value.
2. Author only the selected scalar changes, then inspect the live tick, structure/material revisions and frozen content identity.
3. Apply with all guards and reuse the same request only for an exact retry. An interactive pause provides a stable tick; running ticks may conflict.
4. Inspect accepted values and compare full snapshot identities in capture or player submission/presentation receipts.
5. Save with the material guard. Restore to verify the adopted document, remembering that the session-local material epoch resets.

See [live material editing](LIVE_MATERIALS.md) for the request, errors and boundaries. Texture replacement and general scene adoption use separate workflows.
