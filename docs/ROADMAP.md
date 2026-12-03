# Road to Poima 1.0

Poima is a native 3D engine and an agent-native game-creation framework for
people who may never have made a game. The framework asks the questions an
experienced developer would ask, turns the answers into a brief, breaks the
work into assignments, and verifies that the pieces work together. The
creator describes the game, plays each build, and directs the next change.
The engine gives agents the project operations and playtest observations
that also power the desktop editor.

The first product is a local Windows creator workspace. Public distribution
uses a precompiled launcher and versioned engine packages. Its first release
gate is a small single-player game made from a blank project and finished as
a standalone build. Advanced rendering, reactive worlds, deterministic simulation,
browser deployment, multiplayer and current-generation consoles remain part
of the engine's delivery roadmap.

This roadmap segments that work by dependencies and observable results. It
does not assign dates or equate development version numbers with completion.
The [implementation status](IMPLEMENTATION_STATUS.md) records what works now;
the [Alpha 1 checklist](ALPHA_ROADMAP.md) defines the first release gates.

## Version and release stages

| Version | Meaning | Entry condition |
| --- | --- | --- |
| `0.x.x` | Pre-alpha development checkpoints | Individually implemented, reviewed and qualified changes; supported boundaries can still be incomplete. |
| `1.0.0-alpha.N` | Usable engine candidates while planned features are being built | Alpha 1's game workflow passes its gates; later candidates integrate coherent additions and preserve earlier supported workflows. |
| `1.0.0-beta.N` | Feature-complete candidates for the agreed 1.0 scope | The scope manifest is complete, required platforms and systems have end-to-end evidence, and contracts and migration policies are ready for stabilization. |
| `1.0.0-rc.N` | Candidates for the final release | Beta hardening passes; only release-blocking fixes remain. |
| `1.0.0` | Supported release | The exact release artifacts pass the correctness, performance, compatibility, installation and documentation gates. |

Prerelease numbers count candidates. A work segment below can take several
alpha candidates, and one candidate can close work from several segments.
Alpha becomes beta when the feature-complete gate passes, regardless of its
candidate number.

## Scope ownership

The full target below remains the planning baseline. Alpha 1's smaller workload
does not remove requirements from that destination. Single-player PC work comes
first; multiplayer and console integration follow it. Console implementation
needs licensed SDKs and approved development hardware.

The 1.0 acceptance targets are the supported Windows creator workflow and a
complete Windows single-player FPS that exercises the engine under a demanding
workload. Linux headless authoring and the engine systems below remain in
scope. Browser deployment
is targeted for 1.1.0, before Linux graphics, multiplayer and consoles. Their
portability boundaries and feasibility work begin earlier; their implementation
and platform qualification do not block 1.0.

Before beta, a versioned 1.0 support manifest must name every included feature,
platform, hardware tier and compatibility guarantee, with its acceptance
evidence. Any narrower release scope needs an explicit decision and a visible
later milestone for the deferred requirements. A missing SDK or an unfinished
system cannot be silently counted as complete.

Use UE5 as the production comparison baseline across engine capabilities
and workflows. Pin the builds and compare repeatable workloads on matching
hardware, content, camera or input traces, output resolution, and quality
settings. Qualify subsystem correctness independently of comparative
rendering, playtest, and performance results.

Situational systems may be installed as project packages rather than included
in every engine/player. Their discovery, authoring, runtime/save integration
and qualification remain required when enabled. The
[FPS capability matrix](FPS_1_0.md) assigns engine and package responsibilities.
Core jobs, state ownership and resource/lifecycle services remain shared
foundations. Optional hosted
services and community adoption are not release gates.

## Product milestones

| Milestone | What the creator can do | Proof |
| --- | --- | --- |
| Pre-alpha, local creator workspace | Create or reopen one project, connect a supported agent, and agree on a brief through chat. Open a native preview from the workspace. | Fresh Windows install, project creation, provider connection or recovery, completed brief, first playable build and clean close/reopen through the GUI. |
| Pre-alpha, verified iteration | Play the latest verified build, request a change, see whether it passed, and return to an earlier working version. An unsettled change leaves the last verified build playable. | A successful requested change, an independent playtest that catches a bad change, and recovery checked across a restart. Build identity covers gameplay, scene, assets and dependencies. |
| Alpha 1, first game from start to finish | Make, play, revise and export a small 3D game through the workspace without writing code, opening a terminal or learning the full editor. | A first-time creator completes the flow on a fresh Windows setup. The independently verified game runs from a different location. The separate [engine and delivery gates](ALPHA_ROADMAP.md) also pass. |
| Later alphas, wider creative range | Make richer games using the same workflow. Inspect visuals and test results, use focused direct controls, or open the advanced editor on the same project. | Representative games demonstrate each added capability through authoring, play, save and export. Both agent and manual workflows preserve the same authored project. |
| Beta through 1.0, supported Windows product | Rely on versioned projects, understandable recovery, strong game quality and reliable delivery. | Supported creator workflows and the demanding FPS both pass the published quality, upgrade, performance and delivery gates. |

The next implementation priority is one complete local creator loop on the
existing engine. Start with project creation, a supported agent connection,
the brief and a single playable result. Add core capabilities when the loop
exposes a missing contract, then qualify whole-project candidate recovery and
export. Keep closing performance, physical-input and reliability gates in
parallel as the work permits. Installable desktop workflows establish the
product before optional hosting.

Packaged games show a brief [Poima splash](PROJECTS.md#change-the-startup-splash)
on interactive startup by default. The creator can disable it in project
settings. Headless verification and replay keep their existing start tick
and timing.

For work that can run in parallel, a lead agent coordinates independent
project drafts. It reviews and combines their contributions in a candidate,
then verifies the candidate against the shared brief before offering it for
play. The target is one creator window with the lead conversation and direct
access to the worker conversations. Assignment, integration and verification
need to work together before qualifying a multi-agent creation run.

## Engine capability tracks

These tracks describe the systems required to support the product and the
broader engine. Shared dependencies determine their technical order. Each
new capability needs a playable use case and an observable result.

### 1. Qualify the first usable game workflow

Qualify three compact 3D games from fresh projects: combat, puzzle/adventure and
simulation/management. Both Codex and Claude complete qualifying workflows
across the three games, using compiled C# gameplay and supported content.
Exercise menus, input, settings, save/load, failure recovery and game completion,
then export and run from a different location. Humans must be able to inspect
and change the same projects. The [Alpha matrix](ALPHA_ROADMAP.md#qualification-target)
defines each family's required composition; one fixed representative game
remains the common performance workload.

Close native character intake and separate animation-clip composition, practical
UI/input/audio/lifecycle blockers, supported save evolution, clean installation
and blocking editor interaction. Preserve compact discovery, revision guards,
retry receipts, joined observations, compile diagnostics and replay throughout
the workflow. Record attempts and recovery as well as the final successful game.

**Exit:** the [Alpha 1 gates and workload budgets](ALPHA_ROADMAP.md) pass.
Current foundations include three recorded agent game exercises, compiled
gameplay, saves, navigation, animation transitions, a renderer and desktop
editor. Their combined alpha workflow still needs qualification.

### 2. Parallel runtime foundation

Make dependency-aware multithreaded jobs a core service with bounded workers,
owned inputs/results, cancellation, resource retirement and profiler visibility.
Integrate actual CPU work before claiming a parallel runtime; compare one and
multiple workers for correctness, throughput and frame pacing. Authoritative
edits and result commitment retain explicit ordering even when preparation is
parallel. Compiled gameplay uses the supported lifetime/data boundaries.

**Dependencies:** state/resource ownership, fixed-tick contracts and observation.
**Exit:** representative engine workloads use the shared scheduler, preserve
declared state/results across worker counts, retire safely on reload/shutdown
and show measured scaling without oversubscription. The shared
[native executor](JOBS.md) already runs animation sampling, procedural material
baking and optional background save writes. Representative scaling and broader
consumer integration remain part of this foundation, ahead of new large
graphics, AI and simulation systems.

### 3. Production character and content pipeline

Extend standard-format intake with bone mapping, retargeting diagnostics and
reusable animation assets. Complete code-first and hierarchical state-machine
playback, layers, IK, foot placement and explicit root-motion ownership.
Optional [planted-foot anchors](FOOT_PLANTING.md) now constrain a calibrated
sole relative to static/kinematic supports. Broader gait/contact detection,
pelvis balance and smooth forced release remain part of this segment.
Add motion-matched locomotion with inspectable pose/trajectory features,
transitions and animation-database cost. Integrate ragdolls, damage-directed
hit reactions and recovery with explicit animation/physics ownership.
The [original-character handoff](CHARACTER_CONTROLLER_HANDOFF.md) now connects
virtual movement and imported crossfades to passive full-body physics, complete
saves and selected rendered observations. Opt-in
[manual-IK ownership](PHYSICAL_RIGS.md#manual-ik-ownership) adds corrected-pose
transfer and historical diagnostics. Its [Windows/CoreCLR follow-up](evidence/m2-procedural-physical-handoff-windows.json)
checks complete managed/native state across fresh engine processes. Automatic
ground-contact and planted-foot ownership now have a separate
[grounded handoff](GROUNDED_PHYSICAL_HANDOFF.md) path with recorded decisions,
support frames and historical save validation. Active balance, recovery,
broader gait fitting and coordinated root motion remain part of this segment.
The [playable character yard](../examples/physical-character-yard/README.md#play-the-sample)
now composes original clips, independent player movement, camera-hit impulses,
passive takeover and complete checkpoints in CoreCLR and a relocated Windows
NativeAOT game. This is a bounded sample; active recovery and production motion
quality remain part of the character work.
Optional [joint drives](PHYSICAL_DRIVES.md) now provide capped orientation
targets through native physics and compiled gameplay, including complete saved
controls. Independent [live clip targets](PHYSICAL_ANIMATION.md) now add
base/layer playback, transitions and per-joint source selection with complete
histories and explicit limit fitting. Whole-body balance, protective reactions
and recovery remain part of this segment.
Optional [target velocity tracking](PHYSICAL_TARGET_VELOCITY.md) now supplies
fitted interval motion to the capped drives, with complete persistence, native/CLI
checks and an [imported-game comparison](PHYSICAL_TARGET_VELOCITY.md#imported-character-workflow).
Both captured characters fall; contact-aware whole-body control remains further work.
The [playable drive example](../examples/physical-character-yard/README.md#joint-pose-controls)
now exposes two authored poses, per-joint strengths, driven hit reactions and
release, with actual CoreCLR/NativeAOT and rendered observations. It retains
physics ownership and does not stand up or recover to animation.
The separate [guarded return](PHYSICAL_RECOVERY.md) API lets eligible upright
rigs resume their controller with a continuous initial pose and complete saved
transition. Imported-character calibration, support-derived controller placement,
balance and get-up still require further work; the existing playable sample
does not acquire those behaviors automatically.
Build on [obstruction-safe crouch/stand](CHARACTER_STANCE.md) and optional
[virtual locomotion](CHARACTER_LOCOMOTION.md) for slopes, steps and supported
platform movement. Harden broader traversal and add swimming;
extend navigation with dynamic obstacles, traversal links and avoidance.
Provide code/data-driven recoil, ADS camera transitions and weapon feedback.
[Weapon actions](WEAPON_ACTIONS.md) now supply optional magazine/chamber,
semi-auto/automatic/burst and interruptible reload/equip rules; inventory and
attachments remain additional game/package policies. [Finite-speed projectiles](PROJECTILES.md)
add constant-acceleration swept-sphere flight and explicit saved state; material
penetration, ricochet and moving-target relative CCD remain further work.
The optional [FPS feedback package](../packages/fps/README.md) supplies procedural
math with authored, seeded-random and hybrid recoil. [Camera pose controls](CAMERA_POSES.md)
separate aim readback, camera effects and foreground motion. Prefer procedural
motion for recoil, sway, aim offsets, contact adjustments and other responsive
animation. Combine it with imported clips when they better preserve authored
motion or offer a more efficient implementation; procedural motion and clip
playback must compose within the same animation workflow.
[First-person viewmodels](VIEWMODELS.md) provide a separate FOV and
foreground self-depth. [Gameplay camera controls](CAMERA_LENSES.md) support
fixed-tick ADS and zoom, with saved game-owned easing through
`CameraFovTransition`. Opt-in [lens presentation](PLAYER_LENS_PRESENTATION.md)
interpolates FOV between committed ticks. Independent [effect presentation](PLAYER_POSE_PRESENTATION.md)
interpolates camera/foreground offsets while native look and movement remain current.
An optional authored [clearance capsule](VIEWMODEL_CLEARANCE.md) constrains
foreground geometry after interpolation against current physics. Complete
broader weapon lowering/IK and smooth release, with animation and rendering
policies independent of the world camera.

Target the quality of well-directed motion capture for character movement.
Qualify first-person and third-person animation as separate player experiences.
First person needs authored rest and equipped hand transforms, stable grips,
readable action/camera motion and visible legs. The local camera should see the
legs follow the same stance, gait and contacts as the world body as the player
looks down, turns, steps or crouches. Keep the world body’s silhouette, shadows,
and interactions coherent while allowing separate framing of hands and equipment.
Support joint-local authoring and inspection through the wrists, palms, thumbs
and individual finger segments. Use arm and hand IK with explicit item contact
targets, joint limits and authored changes of grip for reloads, drawing and
releasing a bowstring, and other precise hand interactions.
Third-person checks additionally cover support transitions, pelvis and torso
weight shifts, joint motion, clothing and equipment follow-through at gameplay
distance. Use licensed capture or performance reference for comparable starts,
stops, turns and actions. Review the playable takes at normal speed and measure
contact, grip and timing where they expose defects. Apply the same quality bar
to imported clips, procedural motion and their combinations.

Add hierarchical spawning, prefab composition, variants and inspectable
override origins. Projects need pinned packages, dependency queries, incremental
imports/cooking, material instances and reproducible reuse between games.
Evaluate optimized storage paths such as DirectStorage behind portable I/O,
with measured streaming benefits and a functioning ordinary-file path.
Licensed-content connectors must preserve creator, source, license, attribution
and input/cooked hashes, with offline builds and ordinary user-owned imports.

**Dependencies:** stable identities, pose/physics ownership, schemas and content
closure. **Exit:** an imported animated character game and a second project
reuse the pipeline; unsupported rigs/materials fail with useful reports, and
retained games, packages and supported saves continue to work.

### 4. Scalable rendering and atmosphere

Develop one renderer with quality tiers: PBR/material layers, transparent
materials, scalable lights and shadows, GPU culling/instancing, LOD and content
streaming. Shadow quality includes stable character/contact shadows, per-instance
cast/receive controls and configurable soft filtering. Compare cacheable static
and dynamic casters with explicit invalidation through motion, animation and
runtime restoration. Caching must preserve the uncached visibility result.
Optional high-tier ray-traced ambient occlusion remains distinct from diffuse GI;
retain the non-RT ambient-occlusion path and avoid double-counting visibility.
Dense-scene research compares virtualized geometry with GPU-driven instancing
and LOD under actual content/frame/VRAM budgets. Select and qualify the measured
approach; a particular engine's geometry technique is not itself the requirement.
The first [material height displacement](MATERIAL_DISPLACEMENT.md) path
uses adaptive tessellation on rigid indexed meshes and the two-tile
mutable snow region. Cook rigid [terrain detail levels](TERRAIN.md#cook-terrain-detail-levels)
with matching tile boundaries. Extend qualification to representative terrain workloads.
The [surface layer](MATERIAL_AUTHORING.md#blend-a-surface-layer) adds world-space
PBR tiling with slope and painted coverage for opaque world meshes.
Use [three-axis projection](MATERIAL_AUTHORING.md#texture-steep-slopes-and-cliffs)
for steep slopes and cliffs. Test projected materials on representative camera
paths and keep draw and texture budgets visible.
[Diffuse transmission](FOLIAGE_SCATTER.md#light-leaves-from-behind) lights
thin, double-sided materials from behind while preserving cutout depth and
shadow occlusion.
[Cutout mip cooking](MATERIAL_ALPHA.md#preserve-cutout-coverage-at-a-distance)
keeps more of the original leaf coverage as the texture recedes.
[Geometric specular antialiasing](MATERIAL_AUTHORING.md#reduce-shimmer-on-curved-glossy-surfaces)
filters highlights before forward and deferred lighting.
[Normal-map variance cooking](MATERIAL_AUTHORING.md#reduce-shimmer-from-fine-normal-map-detail)
carries sub-texel normal variation into the material's specular response.
Qualify shared edges, culling bounds, silhouettes, shadow and motion parity,
LOD transitions, and predictable hardware fallbacks. Keep collision and
gameplay queries tied to the declared authored geometry.
Integrate dynamic indirect lighting and reflections, including a
reduced tier for hardware without ray tracing. The authored [depth-of-field
pass](DEPTH_OF_FIELD.md) focuses a single-sample world view before sprites,
reconstruction and foreground composition. Named cameras can follow an
authored point on a moving subject. Add further inspectable post effects,
robust temporal reconstruction and separately qualified DLSS, FSR and NVIDIA
frame generation; XeSS remains a bonus.

[Ordered draw instancing](DRAW_INSTANCING.md) supplies a CPU-planned foundation
for compatible adjacent geometry. [GPU camera visibility](GPU_VISIBILITY.md)
can cull rigid indexed meshes and supply indirect commands under that same
ordering contract. The scalable rendering track also covers GPU-resident scene
updates, occlusion, GPU LOD selection and representative frame-time qualification.

Build day/night lighting, atmospheric scattering, fog, clouds, wind and dense
environmental motion around shared world time. New research techniques need
controlled moving-scene quality/cost comparisons against the functioning
baseline. Novelty alone does not establish improved graphics or performance.

[Atmospheric sky](ATMOSPHERE_SKY.md) renders single-scattering daylight and
twilight from the same committed solar direction as the existing day/night
lighting. [Aerial perspective](ATMOSPHERE_SKY.md#aerial-perspective) applies
the same atmosphere to opaque geometry up to the authored ray distance.
[Volumetric clouds](VOLUMETRIC_CLOUDS.md) use committed sunlight and world time
with an authored wind. [Cloud shadows](VOLUMETRIC_CLOUDS.md#shadows-on-world-geometry)
attenuate the linked sun on opaque surfaces. Depth-aware cloud composition
and shadowing inside atmospheric scattering remain part of this track.

**Dependencies:** render scheduling, scene products, reliable motion/history,
material/content contracts and profiling. **Exit:** a representative atmospheric
scene runs within declared CPU/GPU/VRAM budgets across supported tiers, with
measured quality comparisons. Frame-generation-off rendering and latency remain
separate acceptance measurements.

### 5. Reactive detail, persistent effects and acoustics

Implement breakable props, doors and glass, plus persistent scorch, blood,
wetness, snow tracks, residue and bullet marks. Saved surface state must stream
and remain consistent through gameplay and restoration. Procedural authoring
adds geometry-aware wear, exposed substrates, erosion and controlled edge/dent
deformation, with explicit collision/navigation recooking when geometry changes.
Terrain tools add curated stamps, splines, modular meshes and constraint-aware
placement with repeatable recipes. Movement colliders and precise weapon
queries have separate policies, including real apertures and explicit coverage
masks where visible fence/cutout openings must remain shoot-through.
Representative terrain should include grounded stones and trees, with a bounded
set of movable props that leave credible contacts with soil and rock. Verify
surface-specific footprint behavior on snow and sand and its persistence across
streaming or saves. Test shadow/contact lighting, small wind and particle motion,
and effects from the normal player camera as well as close to the ground.

Provide compiled CPU/GPU VFX authoring through the editor and native service.
Choose attachment, spawn space, simulation space and render alignment per
emitter. Support effects that follow an entity or bone, detached particles
that keep moving in world space, and camera-relative presentation. Make
velocity inheritance, detachment and lifetime explicit.

Compose sprite, mesh and ribbon particles with decals, material changes,
geometry deformation, lights, volumes and camera effects. Give each stage
authored curves, event inputs, collision settings, quality tiers and fixed-seed
preview. Expose bounds, live counts, overdraw, per-effect cost and the
gameplay events that produced a visible result. Inspect how each effect behaves
when its source moves, changes detail level, streams out, or returns from a save.
Keep persistent surface changes in saved world state so they can outlive an emitter.

Extend native audio with buses,
ducking, snapshots, streaming music, voice management and propagation:
occlusion, reflections, diffraction, reverberation, direction/elevation,
distant delay and indoor/underwater transitions.

**Dependencies:** authoritative events and sparse saved state, precise queries,
geometry generations, materials and asynchronous audio ownership. **Exit:**
doors, windows and breakable objects change collision, light, sound and
navigation coherently; persistent marks survive saves; audio and VFX behavior
have semantic, visual/listening and performance evidence. Full building and
terrain destruction are outside the current destruction baseline.

### 6. Connected water, weather and seasons

Combine reactive oceans, lakes and rivers with shore/beach response, buoyancy,
wakes and underwater behavior. Support blocked/redirected flow, connected
reservoirs, room flooding and filling/draining containers. Assign one owner to
each transfer and bound active simulation regions so visual detail can scale
without losing accounted water quantities.

Local water has [depth-based optics, refraction, caustics and shoreline
foam](SHALLOW_WATER.md#author-transparent-water) on its committed grid.
[Placed reservoirs and overflow](SHALLOW_WATER.md#spill-over-a-reservoir-crest)
share a conserved ledger with that grid. The committed flow drives native
spray and [spatial audio](AUDIO_EVENTS.md#drive-an-emitter-with-water-flow);
[sheet aeration](SHALLOW_WATER.md#aerate-a-falling-water-sheet) adds optical
scattering within the fall. Compiled gameplay can [carry a finite water inventory](SHALLOW_WATER.md#carry-water-with-a-gameplay-item) with a held item. Moving liquid surfaces inside containers, breaking waves and
representative scene-scale verification remain in this track.
Optional [terrain fitting](SHALLOW_WATER.md#fit-the-shoreline-to-the-terrain)
aligns local shore contours, world-point queries and listener submersion.
Optional [surface swell](SHALLOW_WATER.md#displace-the-water-surface) moves
that shared surface and the wetted margin at each committed tick.
[Seeded swell variation](SHALLOW_WATER.md#vary-the-swell-across-a-coast)
changes crest shape and amplitude across local water and offshore shading.
An optional [offshore plane](SHALLOW_WATER.md#continue-the-water-offshore)
extends one fitted edge with shared water optics and listener depth.
[Rough sky reflections](SHALLOW_WATER.md#soften-water-reflections) retain
unresolved wave-slope energy in the filtered reflection.

[Seasonal climate profiles](WEATHER_CYCLE.md#author-a-seasonal-climate) sample
air and wet-bulb temperatures on the solar calendar and split scheduled
precipitation while conserving its water equivalent. Persistent snowpack,
meltwater and seasonal game rules remain part of this track.

Storms, lightning, precipitation, wind and seasons share world state with water,
audio and surfaces. Longer-term effects must reach crops, resources and travel;
accelerated time must preserve accumulated effects.
Qualify creek and river margins with biome-appropriate sediment, wetness,
vegetation, algae, ambient fauna and local variation. LOD and visibility changes
need stable visual representations while preserving actual nearby interactions.

**Dependencies:** time ownership, saved environment state, physics, rendering
and audio. **Exit:** a coastal/river scene plus independent conservation tests
verify overflow, redirected flow, containers, save/load and time acceleration.
Visible and queried water surfaces agree within declared tolerances.

### 7. Deterministic living worlds

Provide authored utility/HTN/behavior-tree/state-machine decisions, authored
dialogue, persistent identity, memory, relationships and rivalry. Extend daily
work, trade, resources and schedules with simulation levels for distant people.
Promotion into active simulation preserves possessions, commitments and history.
NPC behavior has no generative-model dependency.

Controllers, navigation, seasons and resource constraints must affect decisions
through inspectable native state. Keep reusable engine systems separate from a
particular game's era, location or narrative.

**Dependencies:** explicit time/random ownership, conserved transfers, durable
schemas and character/navigation systems. **Exit:** a living settlement passes
long-run replay, inventory/resource conservation, time acceleration, saves and
active/offscreen promotion checks under a declared population budget.

### 8. Extend creator, editor and player workflows

Finish agent access to hierarchy, components, animation, VFX, UI and world
systems, with focused queries, diagnostics, observations and low-volume results.
Give different agent clients one engine-owned workflow for a game brief,
guarded edits, playtests, evidence and build export. Track checkpoints,
interrupted jobs and verified results across provider sessions. Use the existing
[agent client boundary](AGENT_CLIENTS.md) for model access and conversation.
Support a lead agent that can assign five to ten workers different parts of
the game. Give build workers isolated drafts from an agreed project revision.
Let the lead review their artifacts, resolve overlaps, and verify a guarded
integration. Keep the lead and individual worker chats in the same creator
window so the creator can see tasks and direct any worker. Preserve the scope,
evidence, and cancellation state so the lead can reconcile a reopened session.
Start new creators with an adaptive [game brief interview](GAME_BRIEF.md).
Accept descriptions and visual references, ask short rounds of follow-up
questions, record delegated choices, and agree on the game before building it.
The desktop editor uses the same core operations. Close selection, camera,
docking, Inspector/Project/Hierarchy, context navigation/locking, console,
profiler, gizmo and Play-edit retention workflows. Keep the wine identity and
make chat the quickest entry into an ordinary project. A project launcher can
open a selected installed coding agent, its CLI, or the Poima editor from the
same project directory. Interactive prompts, approvals and account handling
remain with the provider or the explicitly configured adapter.

Ship a ready-to-run Windows launcher in GitHub Releases. Let creators
choose an install directory and a stable or preview build channel.
Resolve the selected channel to a published version tag and download its
matching engine package when that tag changes. Verify the package inventory
in a staging directory before activating it. Keep the last working version
available if installation fails, and let an existing project keep its chosen
engine version. Qualify first install, no-change checks, channel changes,
interrupted downloads and rollback on Windows without a source checkout.

Let developers register a different editor executable as a project preference.
An alternate editor may provide its own viewport, tools and layout. Run the same
authoring, revision guard and playback scenarios through another editor client
before calling the interface portable. Opening an editor should join the existing
authoritative project session when possible. Editor preferences belong to their
frontend. The engine retains ownership of the game and exported content.

Offer a read-only project view for people directing an agent from chat. Show the
latest game or scene view, relevant authored changes and completed test outcomes
with the observation tick or frame. Let people refer to a visible moment in
chat, with the shared project as context. The full editor remains available for
direct edits. The view should work across agent providers and editor choices.

Player UX includes HUDs, inventories, menus, diegetic screens, typed bindings,
controller focus, rebinding, haptics and portable graphics/audio/input settings.
Localization needs string-table round trips, shaping, fallback, RTL/IME and
accessibility. Creative packages add shot-intent cinematics, reusable feedback,
tweening and inspectable post-processing. Native Git/GitHub tools must preserve
ordinary source-control behavior and explicit account ownership.

**Dependencies:** shared schemas, lifetime/cancellation, saved preferences and
runtime/editor observation. **Exit:** both agents and a human perform the
required workflows; physical keyboard/mouse/controller, translated UI and
accessibility checks pass. These improvements start earlier and are qualified
together here.

### 9. Complete Windows single-player FPS workflow

Build and export a complete FPS with imported animated characters and weapons,
recoil/ADS, motion-matched movement, separate-FOV viewmodels, hit reactions and
ragdolls. Exercise combat encounters and navigation, progression, menus,
settings, save/checkpoints, death/retry and game completion. Demonstrate dense
geometry, atmosphere, sound and persistent world effects within the declared
hardware tier, rather than qualifying isolated systems alone.

**Dependencies:** the integrated 3D runtime, character/content, rendering,
audio/VFX/UI and agent workflows above. **Exit:** agents can author, playtest,
repair and export the game; humans can inspect and edit it; the relocated
Windows build runs without the development checkout. Repeated combat,
viewmodel near-wall movement, animation/physics transitions, save/load and
long-play checks pass with published frame-time and memory budgets.

## Planned after 1.0

These requirements remain in the full engine roadmap. Their absence does not
prevent the Windows single-player 1.0 release.

Browser deployment is the target for **1.1.0**, before the other three
tracks. Each minor release ships when its
acceptance criteria pass; the numbers do not assign dates. Shared rendering,
content, input and UI boundaries are designed for them before 1.0, without
adding their full implementation to 1.0.

| Track | Deliverable | Acceptance |
| --- | --- | --- |
| 1.1.0: browser | Compiled WebAssembly core/gameplay, WebGPU renderer and an evaluated WebGL2 reduced tier; browser input/audio, asynchronous content/storage and deployment. | Actual browser/version matrix, downloaded-size/memory/frame budgets and save lifecycle. Desktop C# compilation is not browser qualification. |
| Linux graphics | Qualify the Windows player through Proton and evaluate native Vulkan editor/player deployment. | Actual driver, input, audio, save and performance checks; Linux headless success does not qualify either graphical route. |
| Multiplayer | Self-hosted authority, replication/interest management, prediction/reconciliation, co-op followed by extraction-scale play, reconnect/late join and acoustic proximity voice. | 4–8-player co-op and a representative 24–32-player extraction workload with AI pass latency/loss, authority and match-persistence checks. |
| Consoles | Xbox Series X/S and PS5 native graphics, shader, audio, input, users, storage/save, lifecycle and packaging adapters. | Actual approved SDK/hardware execution and platform requirements; this track is gated by developer access. |

The browser release provides playable links from browser-qualified exports.
Browser authoring, remote builds and streaming previews can follow their own
feasibility checks. The local workflow supplies the project and verification
contracts for those services. A shared or remixed game needs a complete
dependency inventory and redistribution rights for its content.

Before 1.0, keep renderer/platform services behind native interfaces, separate
authoritative simulation from presentation, and define stable entity/event/time
ownership and serialization boundaries. Use bounded portability experiments to
identify incompatible dependencies and APIs early. These boundaries reduce
later rework; they do not claim that a platform port or multiplayer is complete.
Console graphics use the platform's native API. Each later destination gets its
own gameplay compilation, content, lifecycle and delivery qualification.
Browser graphics use supported browser interfaces; PC graphics remain Vulkan.

## Beta entry: feature completeness

Beta entry requires the explicit 1.0 support manifest and its complete evidence
matrix. Each included system must work in the declared end-to-end games, be
authorable through the shared engine, have meaningful diagnostics/observation,
and support its declared persistence and platform behavior.

Run first-time creator journeys on clean installations with the supported
agent adapters. Verify guided project setup, test-backed changes, inspection,
recovery, and standalone export using the shipped workspace.

Large missing systems remain alpha work. A required capability cannot be
counted complete merely because its package is optional to install. The supported contracts,
save/content evolution and migration policy must be reviewed before freezing
the beta boundary.

## Beta: hardening

- Run representative games and scenes on supported NVIDIA/AMD/Intel and older
  non-RT profiles. Measure pacing, CPU/GPU cost, RAM/VRAM, I/O, shader hitches,
  cooking and edit-to-play latency.
- Make profiler tracks discoverable through the desktop and engine service.
  Correlate accepted submissions with CPU scopes, jobs and waits, GPU passes,
  streaming, asset and shader work, memory lifetimes, audio and managed
  execution. Report track availability and dropped samples, and measure the
  profiler's overhead against the same untraced workload.
- Test retained projects/games/saves, supported upgrades, failed reloads,
  interruption, storage corruption, device loss and resource retirement.
- Perform sustained play/authoring soaks, security/resource-budget checks on
  untrusted assets and native real-time audio checks.
- Complete physical input, controller-only UI, localization, accessibility,
  documentation and clean installation/relocated-export qualification.

Logical determinism, physics numerics, GPU effects and pixel identity have
different guarantees. Each supported guarantee needs evidence at that scope.

## Release candidates and 1.0

Release candidates use exact source, binary, content and dependency inventories.
They undergo the full supported-platform regression, migration, installation,
offline rebuild and exported-game checks. Fixes repeat affected gates; unresolved
critical data loss, contract breakage or platform failures prevent release.

The final release publishes its feature/platform/hardware matrix, compatibility
policy, documentation and reproducible artifacts. Research continues afterward,
and any explicitly deferred requirements keep their named milestones.

## Rules across every segment

Give coding agents enough [correlated observation and validation](QUALITY_OBSERVATION.md)
to diagnose a reproducible failure from an authored request through runtime,
player presentation and export. Include bounded logs and relevant numeric,
visual and audio evidence. Where a subsystem owns an invariant or an authored
constraint, make violations inspectable and provide a way to reproduce them.

- Every capability includes documentation, shared authoring/discovery,
  diagnostics, appropriate compiled gameplay access and meaningful tests.
- Authoritative state has recovery, save/load and supported migration;
  visual/audio caches are reconstructed from that state.
- Independent references verify physics, animation, water and simulation.
  Moving captures, listening evidence and semantic checks remain distinct.
- Parallel implementation uses clear file ownership and independent review;
  builds and qualification fit the development machine's resource budget.
- Research prioritizes recent primary sources and preserves useful established
  methods. A technique is promoted only after correctness, licensing,
  integration and measured quality/cost evidence.

Detailed tasks emerge from implementation and real games. Scope, dependency
order, release criteria and unresolved risks remain visible as that detail grows.
