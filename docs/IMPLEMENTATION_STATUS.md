# Implementation status

Updated 2026-12-03 for **0.0.639**. Capability discovery reports what is available in each build. The desktop editor and CLI are first-class interfaces over shared native authoring, a Vulkan renderer with forward and optional deferred opaque paths, a configurable physics runtime and a continuous native player. Headless builds run without the editor or its managed runtime. The gameplay SDK and broader production qualification remain incomplete.

## Current limits

A [Windows Vulkan coastal scene](evidence/water-foam-bathymetry-639.md) used a local terrain-height patch to control shoreline foam. In matched 960×540 frames the patch removed most of a bright double stripe at the near shore. All 53 sampled opaque scene points matched, and the water still had an angular edge. The corrected standalone game opened with its source unavailable and reported the same water plan. The comparison covered one camera pose on an RTX 4070 Laptop GPU.

A [relocated Windows course](evidence/m2-windows-instruction-save-639.md) passed all 13 checks. Completing the jump hid the instruction and revealed the finish label in the same UI revision. A fresh process restored both labels at tick 114. Retrying the load after one more tick preserved tick 115 and the saved bytes.

The [Windows Trail Signal export](evidence/m2-windows-639-logical-audio.md) passed 34 checks through tick 119 with its authored project unavailable. The verification suite identified the chime’s emitter and clip, observed the voice ending, and confirmed that another Use left the voice allocator unchanged. These checks observed logical voice state. The earlier [audio capture](../examples/signal-feedback/README.md#build-and-exercise) exercised the sound samples.

On Windows 0.0.638, a [focused Use objective](evidence/m2-compiler-free-use-goal.md) completed when the player aimed at a reachable switch and pressed Use. A nearer collider blocked it. A relocated Night Watch game passed eight checks covering approach, obstruction, completion and a separate ember action. Its [saved input profile](PROJECTS.md) mapped Use to F or gamepad West. The input checks used synthetic events.

[Emitter concurrency](evidence/m2-audio-emitter-concurrency-638.md) kept repeated sounds from playing over an admitted cue. A relocated game's 9,600-frame stereo capture matched the single-cue control exactly. The [particle tint fixture](evidence/particle-lifetime-tint.md) measured color changes in local and world simulation space on the Windows deferred Vulkan path. Three restored frames matched their originals pixel for pixel.

The [Trail Signal C# example](../examples/signal-feedback/README.md) connects these kinds of feedback through gameplay. On the retained Windows 0.0.602 runtime, one successful interaction changed the objective, emitted twelve embers and six sparks, and played one chime. The out-of-range and obstructed attempts produced silent captures. A fresh session restored the completed objective and did not play a second chime on repeat Use.

The [Night Market replay](evidence/m2-night-market-routine.md) exercised a compiled vendor routine across midnight on a Linux headless development host. A second process restored the open stall and matched 28 selected observations through closing and the walk home.

A [starter course trial](evidence/m2-compiler-free-starter-course.md) used the precompiled Windows authoring profile to add a barrier and finish pad, export the revised game, and verify the jump and landing. It used a scripted MCP client and the installed 0.0.602 native host. On a later Linux headless candidate, a [goal label](evidence/m2-compiler-free-goal-course.md) stayed hidden behind the barrier and appeared on arrival. A [separate native test](evidence/m2-source-free-goal-message.md) checked saved visibility and full rollback after a failed step. The [Windows 0.0.637 goal course trial](evidence/m2-windows-goal-course-637.md) passed all eleven checks on the original export, then repeated them with the bundle relocated and the original authored path hidden. Matched hardware Vulkan replays showed the finish message after arrival and left it hidden at the barrier, with the other HUD label legible in both captures. Separate tests on the same executable passed ten Windows UI authoring cases and seven generic Vulkan UI captures.

A [moving particle emitter](PARTICLES.md#slow-spray-and-mist-after-birth) exercised positive, explicit-zero and omitted drag on a Linux headless development build. Local and world trajectories matched the expected damped motion, and a fresh process reproduced the continuation save byte for byte. Eleven selected legacy responses matched the retained host. Windows rendering of these trajectories remains to be checked.

The [imported hand limit check](../examples/hand-grip/README.md#review-wrist-and-finger-limits-against-neutral) measured a static pose on a retained Linux headless runtime. A known-good wrist and finger passed. In the deliberately broken pose it identified a wrist swing violation and a fingertip with both off-axis swing and excess twist. The sequence check also stepped an imported clip. In a separate control on the same rig, both endpoints passed while the fingertip first exceeded its limit at tick 4. Rendered grip quality remains a separate review.

After a failed playtest, the [Windows Creator recovery trial](evidence/m2-creator-verified-play-selection.md#windows-creator-follow-up) launched the selected verified revision, presented 26 frames, and restored that revision into a separate editable project. Withdrawing the selected checkpoint prevented launch. This used the 0.0.548 native engine and bridge with the updated managed Creator. The Linux modal trial separately checked same-path replacements.

In the [Flood Crossing navigation trial](evidence/m2-flood-crossing.md), compiled C# gameplay checked Detour paths against live water depth and guided a courier around a flooded ford. A combined Linux development host ran the navigation trial. The Windows water qualification below covers a separate workload.

Two clients exercised VFX recipe revision against a shared Linux headless host. The second client observed the new layer size, received a conflict for its older draft and remained connected after an exact retry. This run used the native service directly. Desktop interaction remains to be checked.

C# gameplay can query committed water at a world position during a tick. The Linux [Filling Habitat trial](evidence/m2-gameplay-water-sample.md) tracked a rising basin and reproduced eleven sampled states after loading a checkpoint in a fresh process. The installed Windows 0.0.597 host ran the Native AOT module. All 18 sampled gameplay states and marker transforms matched the Linux CoreCLR run, and the Windows host reproduced the continuation after a fresh-process restore.

An opt-in listener-depth gain on audio emitters follows the committed water depth. In the Linux headless audio trial, dry spans matched the surface mix byte for byte and a fresh attachment after restoring mid-transition reproduced the continuation WAV and final save. The listener-depth fixture also passed on the Linux water-sampling host at discovery revision 282. [Emitter setup and qualification command](AUDIO_EVENTS.md#fade-in-a-submerged-ambience-layer)

Through a configured MCP connection, an agent listed and installed the optional C# AI and weather sources without a shell. The installer published each package directory atomically, recognized identical existing sources and rejected conflicting files. The native project-tool trial used a Linux 0.0.572 host with the updated catalog and package code. The [initial package comparison](evidence/m2-source-package-authoring-parity.json) covered the 13 sources then available. The [Cart Crossing comparison](evidence/m2-cart-crossing.md) covered its additional AI helper and verified rejection of the older package digest on a fresh project. See the [creator gameplay guide](CREATOR_GAMEPLAY.md#use-the-optional-ai-and-weather-sources).

An opt-in [live swing-clearance rule](../examples/traversal-yard/README.md#enable-live-swing-clearance) in Traversal Yard raised the lowest sampled swinging-foot marker from 6.98 mm inside a 100 mm tread to 7.21 mm above it. On a 110 mm tread with a later dispatch, the lowest marker moved from 27.62 mm inside to 4.86 mm above it. Each run saved during the lift and matched 16 selected observations in a fresh Windows 0.0.548 CoreCLR process. The trials cover the authored courier and supports; visible motion still needs a normal-speed review.

Windows Creator opened connection settings and offered installation after an empty Codex executable field or a missing Claude Code or Antigravity executable. The approved brief, scene and project manifest kept their original bytes. The setup trial ended before installing or signing in.

A starter project compiled with the optional AI and weather C# sources extracted from a Windows authoring package fixture and the matching 0.0.578 SDK. Its generated service requirements named both navigation queries and committed weather wind at a 608-byte prefix. This trial covers compilation and feature discovery.

The [textured room-bake trial](evidence/m2-room-textured-mesh-bake.json) sampled an imported panel with its original material and with replacement maps. All three color channels agreed with an independent irradiance integral within 1% in both cases. An opaque blocker removed the measured contribution, and the extracted Windows bake command reproduced the replacement-map result before applying it at revision 6. This is an offline bake using UV0 at mip zero.

In the [schema 280 Linux headless trial](evidence/m2-foliage-weather-wind-headless.json),
world-space particles and a rotated, nonuniformly scaled plant responded to the
same committed weather sample. Reversing the gust reversed the plant’s bend.
Direct control and compiled CoreCLR weather each reproduced their own final
save after a fresh-process restore. Six focused CTests passed. The separate
[installed Windows 0.0.602 Vulkan run](evidence/m2-foliage-weather-wind-vulkan-602.json)
presented five held-camera frames. Gust reversal moved the foliage shadow,
brought an offscreen blade into view and produced motion vectors from the
previous accepted pose. All five bitmaps matched the earlier 0.0.578 run.

In [Underwater School](evidence/m2-underwater-school.md), five swimmers made four coordinated turns at solid walls in a surveyed basin. A mid-turn checkpoint reproduced 27 sampled observations through tick 720 in a fresh process. The habitat uses fixed water bounds. [Optional imported swimmers](../examples/underwater-school/README.md#optional-animated-swimmers) follow the same steered bodies. On Windows Vulkan, a skinned GLB with an in-place swim clip rendered at the same three camera poses as the diagnostic markers. The steering observations matched across 42 sampled ticks.

In [Cart Crossing](evidence/m2-cart-crossing.md), three pedestrians yielded while a cart occupied their crossing. All three resumed their original routes and reached their destinations. Restoring mid-crossing reproduced 21 sampled observations in both the running process and a fresh process. The test uses a single translating cart on one walking level.

In [Village Lanes](evidence/m2-village-lanes.md), independently chosen pair corrections let two actors approach within 0.60001 m. Joint steering kept all three moving pedestrians at least 0.79244 m apart through the same doorways. All reached their original destinations. A Windows 0.0.523 CoreCLR run matched 22 selected snapshots after each of the two restores.

A [sampled stair correction](../examples/traversal-yard/README.md#fit-a-sampled-swing-clearance-correction) preserved the courier's actor path and animation clock across three Windows replays. The swinging boot cleared the sampled step in both holdouts. The opposite boot still intersected the tread between some ticks, and the largest planned joint step increased by approximately 6–8 degrees. The experiment requires a recorded trajectory.

An imported test panel baked with red irradiance 0.12742 against a projected-area reference of 0.12589. An intervening mesh reduced the measured contribution to zero. The Windows room-bake command extracted from a lighting-package fixture reproduced the panel result and applied the volume through the retained 0.0.528 native host at revision 10.

In the Windows Creator recovery trial, a manual export kept the passing recovered project automatically. After relocating the ZIP and hiding the authoring workspace, the bundled 0.0.548 verifier passed the three starter groups. All 58 inventory hashes matched.

The Windows room-bake command accepted a static spotlight in a two-zone test over the 0.0.528 native authoring host. The lit zone reached 0.74724 red irradiance, while the excluded neighbor and a turned-away spotlight control both gave zero. The command committed the resulting room volume at revision 5. This is an offline bake with box geometry.

In a Windows Creator test over the retained 0.0.548 native runtime, revision 2 failed its movement check. Restoring revision 1 from the results created an editable copy with a new project ID and the verified world bytes. Revision 2 kept its edits. Changing the retained checkpoint while the dialog was open caused recovery to refuse the stale selection.

In [Avoidance Plaza](evidence/m2-avoidance-plaza.md), two pedestrians passed head-on, crossed paths or walked around a stopped pedestrian. The closest recorded center separation was 0.790 m for a combined capsule radius of 0.600 m. The Windows 0.0.523 CoreCLR test also compared 339 selected observations per restore. The example covers one pair on open ground.

In a separate Windows x64 Native AOT publication trial, weather gameplay produced a DLL requiring a 608-byte service prefix. An older 0.0.523 host refused it and continued simulating. The [0.0.575 Windows headless host](evidence/m2-windows-aot-weather-execution.json) loaded the same DLL and ran six gameplay ticks. A competing wind update preserved the complete save on rejection. A fresh process restored tick 3 and reproduced the tick-6 save byte for byte. In the release packager trial with retained 0.0.548 binaries, direct ZIP input avoided a second 136.5 MiB copy of the native files and reproduced the original ZIP bytes.

A selectively relinked Windows 0.0.560 renderer removed a fog stripe on a fully reflected underwater surface. In a 7,600-pixel crop, the number of pixels differing from the air-disabled control by at least five display levels fell from 863 to zero. A separate fixture reproduced the error before the fix and exercised two camera positions.

On a [retained NVIDIA underwater view](evidence/m2-water-tir-refined-crossing.json), refining the reflected ray's first depth crossing recovered sloped seabed detail. With reflection enabled, 40,801 upper-band pixels changed by at least five display levels relative to the disabled view, up from 3,220. Hidden receivers and a dry gap kept their fallback in controlled scenes. The comparison covers a single camera hold on a selectively built Windows 0.0.560 runtime.

The Windows [room-bake command](WINDOWS_ROOM_IRRADIANCE.md) prepared two zones using bundled Python and applied them through the native world service. The Windows authoring overlay trial used system-only PATH, retained a neighboring zone during manual rebaking, and rejected a stale revision.

The [deferred shadow fix](SHADOWS.md) cleared 319 of 320 false-shadow pixels in a distant ridge crop on NVIDIA. Both deferred attachment layouts passed Vulkan validation on AMD. A separate [room bake](DIFFUSE_BOUNCE.md) kept the shaded receiver’s red HDR channel at its original value while adding indirect light in the neighboring zone. These Windows checks used a retained 0.0.528 renderer and a selective relink for the shadow fix.

On the combined schema 279 Linux headless build, direct wind input and a compiled C# weather schedule reproduced the same final save bytes after fresh-process replay within each trial. Committing wind during animated foot release preserved the sampled cue audio across restores. This Linux trial covers simulation and offline mixing.

On a Windows project stored on a WSL share, C# preview reported unsupported source monitoring after the Windows watcher returned error 1. The same source built on local NTFS, and a real edit reverted during compilation still invalidated that build. A separate Windows Creator test resolved the exact shell item for a saved ZIP with a comma and an accented character in its name. The test intercepted the final Explorer display call.

Native project creation now writes three starter movement checks alongside the scene. A Linux candidate created the suite through the CLI. The installed Windows 0.0.548 verifier passed the exact native-generated suite. In a separate Creator trial, a managed test overlay supplied equivalent checks to that runtime. The exported ZIP ran from a separate folder with no SDK on PATH. Its bundled launcher presented 16 Vulkan frames on the RTX 4070 Laptop GPU and moved the player 1.07 m forward, matching the native headless replay. Removing forward and jump input caused those two checks to fail while the floor check still passed.

A [water-flow authoring regression](evidence/project-water-flow-repair.md) covers reopening a project or worker draft with an unresolved particle or sound outlet, attaching the outlet and reopening again. The Linux candidate also refused to start or export the incomplete world.

The [installed Windows 0.0.548 runtime](evidence/m2-windows-preview-548-package.md) created a starter with no gameplay module attached. A manual scene edit survived a fresh open at revision 2, and the player moved 1.07 m forward in 16 headless ticks. A separate Avalonia fixture exercised both Home creation routes. For authored C# games, the source-distribution publisher built Collection Room as a Windows x64 Native AOT library from a WSL ext4 checkout containing Linux build outputs. All seven published inventory entries matched their recorded hashes and the existing Linux intermediates retained their contents.

In a [Windows Creator recovery trial](WINDOWS_PREVIEW.md#build-c-gameplay), the original project held a failed C# edit while a separate player loaded the kept assembly and presented three frames. Stop closed that player normally. Reopening Creator and altering the kept DLL made playback fail before a player window opened. The source, scene and project manifest retained their hashes throughout. The trial paired updated managed components with the 0.0.520 native runtime. Five separate child-process tests cover missing readiness, early exit, explicit cancellation and successful presentation.

[Current-driven foliage](evidence/m2-foliage-water-current-560.json) followed opposing native water flows and stayed still above the surface. In three matched NVIDIA views, the median projected tip displacement among 24 aquatic plants was 36–42 pixels between strong current response and zero response. The pumped scene also exposed seams in the upper water surface in both settings.

[Doorway Crossing](evidence/m2-doorway-crossing.md) drove two NPC capsules through a narrow doorway in both directions. After saving while one NPC yielded, same-process and fresh-process restores reproduced all 790 selected snapshots. A separate visitor-blocked run reproduced 782 selected snapshots on each restore. The approaching NPC kept its turn and resumed when the visitor cleared the passage. These runs use two scheduled participants and authored waiting and clearance points.

The Windows installer activated a 540-file authoring package assembled over the retained 0.0.520 native runtime. With only Windows system directories on PATH, the installed [Spillway command](WINDOWS_VFX.md#add-spillway-spray-to-a-water-port) cooked the texture, previewed the bound outlet with identical world bytes, advanced the project from revision 19 to 20 on apply, and replayed the original receipt on retry.

A [layered spillway recipe](evidence/m2-spillway-layer-recipe.md) responded to closing and reopening a real water outlet. Same-camera Windows Vulkan captures showed both spray layers clearing completely after drainage. The comparison covers three held views of the gate cycle.

In [Village Crossing](evidence/m2-village-crossing.md), two NPCs resumed an interrupted greeting from a save on the Windows headless runtime. The contact-preserving checkpoint reproduced the selected game fields, routes, transforms and captions at all 23 observation points in both same-process and fresh-process restores. The default logical checkpoint restored the initial pose exactly but diverged in one vertical coordinate on the next tick.

A Windows Creator session driven by a scripted local agent peer hid Play, Keep and Export after a C# edit and subsequent compiler error. Recover remained available. Reverting the source to the tested bytes restored those actions without another build.

A recovered Windows starter accepted a second C# revision, passed its own headless playtest, and exported the later assembly. In a separate receiving folder, with the authored project and Creator hidden, two fresh native processes loaded that assembly and reached the same Use count and player position at tick 16. The relocated Play.cmd also presented 16 frames at 960 × 540 on the RTX 4070 Laptop GPU and reproduced the change from 73 to 77 uses. The trial used updated managed Creator tools over the 0.0.520 native runtime and a runtime-only .NET installation for the recipient. [Development build workflow](WINDOWS_PREVIEW.md#build-c-gameplay)

An installed-layout [Windows VFX trial](WINDOWS_VFX.md) used the production installer and a repackaged 0.0.520 runtime. With only system directories on PATH, it cooked the sample texture, previewed without changing the world, applied once, replayed the receipt and rejected a stale revision. A fresh native session observed six particles after one press.

Opt-in [cloud depth composition](VOLUMETRIC_CLOUDS.md#reproduce-cloud-overlap-with-an-opaque-ridge) clips the cloud integral at opaque geometry. In an isolated Windows 0.0.528-based RTX build, three views showed the distant ridge taking on cloud radiance, and foreground patches in front of the layer matched the control exactly. Water, aerial perspective, reconstruction and multisampling currently use the sky-only fallback. The public comparison includes a below-layer optical approximation that exceeded its provisional CPU tolerance. [Images and measurements](evidence/m2-cloud-opaque-depth-prototype-528.json)

In an unoptimized Linux build, two workers reduced median snow preparation time for a two-tile stamp from 19.22 ms to 9.96 ms. The candidate reproduced identical collision observations and save archives with zero, one and two workers. In a separate optimized Linux headless trial, median preparation fell from 1.453 ms to 0.812 ms. These timings cover the two-tile workload. [Workload and results](JOBS.md#snow-seam-timing)

Windows Home enters Creator directly when SDK detection returns no installation. A Windows UI trial with that detection result supplied by a fixture selected the precompiled profile. A second trial with normal tool detection selected the installed development toolchain. Both closed normally using updated managed components over the 0.0.520 native runtime. [Home workflow](WINDOWS_LAUNCHER.md)

In a Windows Creator recovery trial, a follow-up edit failed compilation and the workspace process was forcibly ended. After restart, Creator restored the previously kept starter to a separate editable project while preserving the failed edit in the original. The recovered project played the kept assembly and reported the expected Use count of 37. A separate cold launch opened ready for Play and closed normally. This used updated managed Creator tools over the 0.0.520 native runtime. [Recovery workflow](WINDOWS_PREVIEW.md#build-c-gameplay)

[Layered particle recipes](../packages/vfx/README.md) bind cooked textures and can be previewed and applied as placed effects or spawn templates. The Beacon pulse qualification checked motion, timing and expiry on Linux and Windows. On AMD Vulkan a freshly loaded game reproduced the active mist frame exactly. [Captured stages and qualification](evidence/m2-layered-vfx-author.md)

The [Windows starter command](AGENT_CLIENTS.md#build-and-playtest-starter-c-from-a-windows-shell) runs the Creator C# edit, build and headless playtest workflow from a project shell. An installed-layout trial used the 0.0.520 native runtime with updated managed tools. After a failed build and source restoration, two fresh processes loaded the previously prepared assembly. The idle run registered zero Use inputs and the moving run registered two across 16 ticks.

Continuous [ambience emitters](AUDIO_EVENTS.md#mix-continuous-ambience-with-rain) can change gain with the committed rain dose while retaining their playback position. In the Saltgate offline mix, three spatialized layers followed the moving listener through a storm and dry interval. A fresh process reproduced 406,400 continuation frames byte for byte.

The [moving-goal grip test](evidence/hand-contact-fit.md#moving-goal-handoff) exercised an authored opening track, an interrupted reach, pickup, wrist rotation and release on a moving prop. Four native save comparisons matched after restart. The largest sampled pad gap during the held wrist turn was 0.419 mm. This headless fixture measures contact and transfer continuity.

A [continuous particle spray](PARTICLES.md#switch-a-continuous-spray-during-play) can pause and resume on named input while existing particles age in their authored local or world space. The Windows moving-nozzle trial reproduced paused and resumed saves through a relocated game. Its resumed AMD Vulkan frame matched after restart. [Qualification](evidence/m2-particle-emission-toggle.md)

Creator offers the opt-in starter preview alongside installed Native AOT tools. On a Windows development machine, normal startup preserved the Native AOT profile and its separate permissions while the scripted Codex peer built and playtested the starter. [Windows workflow](WINDOWS_PREVIEW.md#build-c-gameplay)

Windows Creator can export a tested starter C# preview as a [portable development build](WINDOWS_PREVIEW.md#build-c-gameplay). A scripted Creator test used updated managed assemblies over the 0.0.520 native package. With the authored project and Creator package hidden, the relocated folder launched twice using an x64 .NET 10.0.15 runtime. Each run loaded the selected assembly, presented 16 Vulkan frames, reached the expected Use count and exited normally. Standalone Native AOT export is available separately.

An authored [audio room edge fade](AUDIO.md#give-a-room-a-reverberant-tail) blends the listener’s reverb toward a lower-priority room or dry air. On a moving archway crossing, a 1 m fade reduced the isolated reverb RMS from 0.000390 to 0.000106 at the measured threshold. A separate active-voice restore reproduced 49,600 audio frames. The measurements used offline native output.

The [sole placement fitter](../examples/locomotion-yard/README.md#fit-a-manual-sole-placement) checks heel, center and toe contacts together with reach and joint limits before issuing a manual IK plan. Native Linux and Windows checks agreed on two supported poses and rejected a boot straddling a 120 mm step. The [short stride planner](../examples/locomotion-yard/README.md#plan-a-short-guarded-stride) drove the same fixture through a 110 mm step on flat ground, held the landing as the actor advanced, and returned the boot to its original animation. Native Linux and Windows checks measured 7.68 mm minimum marker clearance. Visual quality and adaptive locomotion on arbitrary terrain remain open.

Compiled gameplay can now transfer finite water between named reservoirs. The [Water Carry qualification](evidence/m2-water-carry.md) exercised pickup, filling, walking over dry ground, capacity-limited pouring, and fresh-process continuation on Linux CoreCLR. The [Linux Native AOT run](evidence/m2-water-carry-native-aot.md) reproduced the same eleven gameplay observations and exercised rollback and fresh-process continuation. A [Windows Native AOT player run](evidence/m2-water-carry-native-aot.md#windows) presented the vessel and the receiving trough, then reproduced the saved trip in a fresh process. The moving vessel carries a volume in the native ledger. Its interior surface and slosh remain open.

Windows Creator can run a prepared C# preview in a separate headless session. A scripted Codex peer tested the same build with two input sequences. At tick 16 the moving player had advanced 0.93 m and incremented the starter’s Use counter twice; the idle control retained its horizontal position and initial count. Neither run started live playback. The test used the SDK-only fixture configuration with the 0.0.520 native Windows package. [Creator workflow](WINDOWS_PREVIEW.md#build-c-gameplay)

The [planar grip tool](../examples/hand-grip/README.md#fit-an-imported-planar-grip) now reads imported pad and handle geometry and authors a masked clip. Two native playback checks measured peak held-out gaps of 0.486 and 0.425 mm. Its recipe requires calibrated two-hinge digits and planar handle faces. With the optional shared-weight recipe, all eight held-out pad checks passed on an imported four-digit fixture with skin weights distributed across both hinges.

In a headless stock Windows experiment, fitting four articulated pads to planar handle faces reduced the peak held-out gap from over 11 mm to below 0.5 mm on each of two changed geometries. Camera, wrist and prop motion matched the controls. Connected hand skin, curved handles and player-visible motion remain unqualified. [Grip experiment and reproduction](evidence/hand-contact-fit.md)

A scripted Codex app-server peer exercised the SDK-only starter C# tool in Windows Creator. It prepared an edited build from chat. Play refused a superseded build before presentation even though the world revision stayed constant, then loaded the rebuilt assembly and the runtime reported the replacement value. The trial used a simulated SDK-only tool selection on a Windows host with both toolchains installed. Authenticated provider and clean-machine qualification remain open. [Creator setup and scope](WINDOWS_PREVIEW.md#build-c-gameplay)

Offline room irradiance baking accepts 96–3,072 samples per face. In a headless narrow-emitter fixture, increasing the count from 96 to 768 reduced absolute red irradiance error from 0.01554 to 0.00082 against an independent reference. A fully blocked control received zero. A separate stock Windows Vulkan comparison in the Courtyard verified that a localized volume preserved the lit patch and removed spill at a column-masked patch in two views. [Room lighting](DIFFUSE_BOUNCE.md)

Windows Creator’s **Build C# and play** preview accepts the x64 .NET 10 SDK. With updated Creator assemblies over the 0.0.520 native package, an edited starter presented a game frame and the runtime reported its new value at tick 18. An invalid edit produced the compiler diagnostic and ordinary Play reopened the saved game. A separate test edited the source after compilation while the project revision stayed constant. Creator rejected the stale build before its first frame and ran the replacement code on retry. Standalone C# publication still requires the Native AOT toolchain. [Windows workflow](WINDOWS_PREVIEW.md#build-c-gameplay)

A focused Linux Release build reduced the compiled size of the native gameplay dispatch object from 47,297,456 to 855,448 bytes. Native Tick and Control tests passed across 1,024 service combinations and with the retained 0.0.39 Native AOT game. Timings cover compilation of this engine source file only. [Gameplay ABI checks](NATIVE_GAMEPLAY.md)

The optional WAV import crossfade reduced the largest stereo sample step at three repeat boundaries from 0.548 to 0.00206 in a native Linux fixture. Playback matched an independently constructed reference and resumed at the same samples after loading a save in a fresh process. [Import settings and test](AUDIO.md)

[Routine Yard](../examples/routine-yard/README.md) uses authored daily hours
and a temporary reassignment to route a keeper among four stations. Windows
CoreCLR replay restores the clock, interruption and in-progress route in the
same and a fresh process. Four NVIDIA Vulkan readbacks place the keeper at
the expected station. The sample covers one active NPC. [Replay evidence](evidence/m2-routine-yard.md)

The opt-in geometry trace on the exact 0.0.528 Windows source checkpoint recorded 696 bytes of cold geometry copies, 156 bytes on an LOD reveal and zero bytes on warm reuse in a small fixture on AMD forward and NVIDIA deferred. All 12 captures matched the earlier 0.0.523 candidate images, with zero dropped profiler records and clean synchronization validation in both settings. Representative scene overhead still needs measurement. [Profiler](PROFILER.md) · [Qualification](evidence/m2-geometry-upload-attribution.md#exact-00528-checkpoint)

An uneven-rock placement fixture on Windows 0.0.523 raised one embedded rock by 6.5 cm and preserved an intentional clearance. The planner declined two placements with missing or conflicting support. A separate dense-mesh review sampled 32 of 625 near-base footprints per placement, detected a 0.35 m central gap and reported missing support at a terrain edge. These checks cover sampled contacts. [Uneven-rock workflow](GROUND_PLACEMENTS.md)

Flat-base terrain contact planning uses a selected rigid primitive and explicit support colliders. A Windows native fixture verified two corrections on a slope and preserved a third prop’s intentional 0.20 m clearance. [Ground placement workflow and mesh limits](GROUND_PLACEMENTS.md)

The joint twist reviewer observed a complete turn over three 120° steps in a native fixture. With only the endpoints, it reported that the same observations could represent −360°, 0° or +360° under the fixture's stated travel bound. Applying a bound requires independent knowledge of how the joint moves between observations. [Joint pose checks](JOINT_POSE_CHECKS.md)

A Windows Creator trial exported revision 1 from Build History while revision 2 remained current. All 58 ZIP members matched the selected build. Cancelling the picker or changing the selected bundle before export produced no archive. This used updated Creator assemblies with the 0.0.520 native installation. [Project recovery](PROJECT_RECOVERY.md)

On AMD and NVIDIA, five moving-camera views of two terrain tiles and a split rigid mesh kept identical foreground pixels when a separate group requested 40,960 excess patches. Overlapping surfaces still fall back together if the group is too expensive. Against dense reference geometry, the split mesh's silhouette error reached 5 pixels at the 95th percentile. [Displacement captures and bounds](evidence/m2-connected-displacement-budget.md)

Creator reference arrows passed a Windows pointer and preview test at 125% display scaling. Applying the arrow preserved the full image, and undo restored the original bytes. Codex and ACP attachment checks exercised retry payloads separately. [Creator reference images](DESKTOP_EDITOR.md)

The private 0.0.520 Windows portable package passed a 519-file installation check, first Play on NVIDIA, asset selection, compiler-free verification and standalone save continuation on the existing development workstation. Fresh-machine installation is a separate Alpha gate. [Windows package checks](evidence/m2-windows-creator-package-520.md)

Foliage-driven audio gain passed a native Linux offline stereo check. An independent calculation matched 192,000 sample values to within 2.6 × 10⁻⁷. Device playback and listening quality remain unqualified. [Rustle controls](AUDIO_EVENTS.md#drive-a-continuous-rustle-from-local-wind)

The grip reviewer distinguishes separation, penetration, partial contact and invalid surface normals across selected samples. An original mesh fixture exercised the classifications in two Windows native sessions. Whole-hand visual fit still needs footage. [Grip review](SURFACE_MEASUREMENTS.md#classify-a-sampled-contact-patch)

On a coastal scene with four directional shadow cascades, grouping opaque instances reduced 1,729–1,733 shadow submissions to 295. The matched Windows RTX 4070 Laptop GPU runs averaged 2.13 ms and 1.37 ms for the two variants’ median CPU command-recording times. Shadow GPU time was essentially unchanged. [Image comparisons and profiling conditions](evidence/m2-shadow-instance-groups.md)

Asset catalog name searches use the same native query in the world service and the Windows Creator. Native Windows and Linux tests covered imports, pagination and lookup while the project was open. Searching a large Windows library can take seconds, especially on the first read. [Catalog selection and limits](ASSETS.md#browse-cooked-assets)

The Windows Creator can verify and retain games using its precompiled runtime. Installed-preview tests on a development PC masked the compiler tools, exported the starter, and ran it after moving its source away. Reopening with the tools available restored C# authoring and preserved the checks. [Windows first-run evidence](evidence/m2-windows-precompiled-creator.md)

Underwater reflections can sample visible opaque geometry at the local water surface. Windows qualification on NVIDIA covered two camera poses, both water compositors, and occluded and offscreen receivers. Reflections can change abruptly as a receiver becomes visible or leaves the screen. [Reflection bounds and timings](SHALLOW_WATER.md#reflect-visible-underwater-geometry-at-a-total-internal-reflection-exit)

Developer Windows Vulkan builds can inspect the water traversed at up to 64 capture pixels. On the 0.0.512 qualification build, 70 sampled rays matched an independent geometry calculation on NVIDIA hardware. The default build omits the diagnostic. [Capture results and reproduction](evidence/gpu-primary-water-ray-prototype.md)

Audio emitters can lower a named bus during logical playback. Native Linux replay measured the attack, overlap and release against independently rendered stems. Windows device playback remains unqualified for this feature. [Audio ducking measurements](evidence/m2-audio-bus-ducking.md)

Compiled C# can test grip direction on pickup. A Linux headless fixture exercised refusal, retry and save restoration in CoreCLR and Native AOT. A pickup built with the previous SDK also passed on the new host. [Compiled pickup evidence](evidence/m2-compiled-oriented-pickup.md)

The Windows Creator packager and source checkout include a [failed-check replay tool](GAME_VERIFICATION.md#reduce-a-failed-check-for-replay). An offline Windows test installed a preview assembled with 0.0.505 binaries and ran the tool with its embedded Python after moving the source project away. It uses the bundled native verifier to reproduce one failed expectation, tries removing semantic inputs, and retains the original suite and report.

Single-sample water optics separate dry air from a continuous wet span along the view ray. Windows tests covered AMD forward on the integrated 0.0.512 build and NVIDIA deferred on the qualification build. Both checked transport through a sloped shoreline and preserved the image with water unbound. [Water and air acceptance](evidence/m2-connected-water-air-transport.md)

A native offline audio test exercised all 16 ways the simulation tick can fall within a mix block. The room return first differed from the closed-door recording at the committed sample in each case. [Doorway timing](evidence/m2-audio-room-committed-boundary.md)

The [Vulkan pipeline cache](RENDER_DIAGNOSTICS.md#opt-in-vulkan-pipeline-cache) is opt-in. Windows tests on AMD and NVIDIA confirmed driver cache reuse with identical captures. Timings vary by device and by the state of the driver’s own cache.

Direct attachment requests can enforce the separation and relative orientation of sampled grip surfaces. A headless test distinguished two poses at the same distance on opposite sides of a handle and replayed the accepted handoff. [Grip contact results](evidence/m2-oriented-grip-contact.md)

Creator Home lists recent projects alongside those in its project folder.
A scoped Windows test opened an external project directly in Creator from
empty preferences. Home selected the same project and path after restart.
[Desktop guide](DESKTOP_EDITOR.md#build-and-launch) · [Windows recents checks](evidence/m2-creator-recent-projects.md)

World-space emitters can leave [timed impact marks](PARTICLES.md#place-a-timed-mark-from-the-same-impact). The headless test inspected receiver-local placement, expiry and save continuation. On the AMD and NVIDIA laptop GPUs, a rendered test mark turned with its receiver through 90 degrees. After expiry, the image matched the unmarked control on each device.

A fresh Windows Creator project can start with a read-only Codex or Claude
Code interview. Approval opens a new Claude Code authoring chat and waits
for the creator to send the build request. A creator can also approve a
written brief before connecting Codex, Claude Code, or Antigravity. The
first explicit authoring message includes the approved brief. Build history can open verified combined games from earlier
worker rounds. A [Windows recovery check](evidence/m2-creator-earlier-combined.md)
reopened an earlier game with its working source hidden. The inactive player
presented five paused frames, and a separate headless run passed both gameplay
checks. Scripted
virtual-window checks exercised the provider handoffs, and pinned Windows
adapters opened sessions without a model turn.
[Interview guide](GAME_BRIEF.md) · [Qualification](evidence/m2-creator-provider-parity-506.json)

The [grip review tool](SURFACE_MEASUREMENTS.md) can track individual authored
finger and palm samples. Its gap and sliding measurements cover the selected
points through a motion sequence. Whole-hand intersection and visible
contact still need separate review.

The optional cinematic [fly-through mode](../packages/camera/README.md)
carries motion through intermediate poses. The fixed-tick Windows check
covered uneven waypoint spacing, held poses, reversals and seeks.
[Camera motion measurements](evidence/m2-cinematic-camera-fly-through.md)

The engine selects an accelerated SHA-256 implementation on supported x86-64
CPUs. A controlled Ubuntu export of a Windows game produced 57 byte-identical
payloads and the same manifest with both implementations.
[Export measurements and test configuration](evidence/m2-sha256-export.md)

Version 0.0.503 adds [baked directional room irradiance](DIFFUSE_BOUNCE.md#bake-a-room-for-off-camera-diffuse-illumination).
AMD forward and NVIDIA deferred reproduced the old output when the profile
was omitted. Both preserved the off-camera donor's diffuse response,
matched the baked normal dependence, and kept the sealed neighboring
receiver unchanged. An opened doorway admitted a separate baked
contribution. The relocated Windows export reproduced the authored frame
and probes with the source path hidden.
[Room irradiance qualification](evidence/m2-room-irradiance-503.md)

Version 0.0.502 adds a [birth velocity contribution for moving emitters](PARTICLES.md#carry-motion-into-detached-spray).
The native Ubuntu candidate checked analytic speeds, attachment transfer,
detached draining, cold continuation and the export capability gate.
The installed Windows 0.0.502 build repeated native checks and matched the
motion and cold archives in its relocated standalone bundle with the
authoring project hidden.
[Moving spray qualification](evidence/m2-particle-velocity-502.md)

Version 0.0.501 adds an optional C# camera path package. Gameplay can move
a dedicated camera between authored poses and seek to any tick. Each segment
eases to a stop at its destination. In a Windows headless Tidebreak run,
269 consecutive camera poses matched an independent reference within
1.8 × 10⁻¹⁵ per matrix component. This measures camera motion in simulation.
[Author a camera path](../packages/camera/README.md) · [Tidebreak measurements](evidence/m2-cinematic-camera.json) · [Windows creator project qualification](evidence/m2-cinematic-camera-creator-501.md)

Version 0.0.500 lets a character’s planted foot trigger one sound from the
surface it touches. Agents can inspect the acquisition tick, support,
surface, selected take and voice. On Windows, holding the foot on a moving
platform produced no additional step. A fresh process reproduced the same
recorded stereo after loading the save. These checks used the offline mixer.
[Author and inspect planted footsteps](FOOT_PLANTING.md#play-audio-from-a-plant-acquisition) · [Windows and Ubuntu recordings](evidence/m2-planted-footsteps-500.md)

Version 0.0.499 fits opt-in rock, log and other broad scatter variants to
triangulated terrain using authored contact points. The world planner
reports signed gap extrema and skips unsuitable footprints before spacing.
On Linux, native collider rays verified contacts across a cooked tile seam.
The legacy fixture matched the same 12 plan replies byte-for-byte, and
source-hidden export preserved the fitted transforms. A relocated Windows
standalone repeated all 16 signed collision measurements exactly.
[Terrain footprint qualification](evidence/m2-terrain-footprint-499.md)

Version 0.0.498 lets an agent discover and install the animation helper from
the running engine into a creator project's gameplay source. On Windows,
two simultaneous installs published one copy. An identical retry after
a scene revision left the file intact. Installing over a creator's edit
returned a conflict, and opening the earlier checkpoint recovered the
original helper while preserving the edited project.
[Install built-in gameplay source](CREATOR_GAMEPLAY.md#install-built-in-gameplay-source)

Version 0.0.497 adds a compiled C# controller for interrupting a static
grasp or release. On a 15-joint segmented rig, carrying velocity across
a reversal halved the largest change between successive angular steps.
With the same eight-tick opening, peak rotation rose from 7.0° to 9.33°
per tick. Extending the opening by two ticks restored the 7.0° peak.
[Grip motion and save checks](evidence/interruptible-hand-grip.md)

A standalone Windows NativeAOT build also resumed the interrupted grip
after relocation, with the original project and publisher output unavailable.
Two processes produced identical checkpoint and continuation saves.
[Standalone export check](evidence/interruptible-hand-grip.md#windows-nativeaot-export)

The creator guide also shows how to diagnose a failed Use action. A short
ray tests the game's declared reach, a longer ray identifies the first
collider along the aim direction, and a separate assertion checks what
the game actually did. [Interaction verification](GAME_VERIFICATION.md#diagnose-a-failed-use-check)

Version 0.0.496 adds [paged cooked animation channel metadata](ANIMATION_ASSETS.md#read-cooked-channel-membership).
The source-free native contract passed on Ubuntu and Windows. The larger
Ubuntu check matched all 246 channel rows from two resolved takes against
the detailed API. On the same Ubuntu executable, the hand-grip
recipe staged the same cooked output in 8 RPCs and 4.346 seconds, compared
with 251 RPCs and 131.551 seconds using the previous recipe.
[Cooked channel qualification](evidence/m2-cooked-animation-channels-496.md)

Version 0.0.495 adds [clear-atmosphere water reflection](SHALLOW_WATER.md#reflect-the-changing-clear-sky)
at above-water optical interfaces. Ubuntu headless verified strict opt-in
authoring and dependency discovery. A calm offshore fixture on Windows
AMD forward and NVIDIA deferred matched sharp reflection to mirrored sky
rays, measured the response to sun azimuth and roughness, and isolated
bulk water scattering. Both routes preserved the bitmap when the option
was omitted or false.
[Water atmosphere reflection qualification](evidence/m2-water-atmosphere-reflection-495.json)

Version 0.0.494 adds [world-space ribbon trails](PARTICLES.md#draw-a-moving-beacons-ribbon)
to scene particle emitters. Ribbons sample the entity's committed pose,
preserve world points across attachment changes, and drain after despawn.
The native contract exposes bounded history and allows textured width and
opacity curves through the single-sample Vulkan sprite pass. Ubuntu headless
verified strip breaks, attachment reset and drain, byte-exact cold saves, and
billboard-only compatibility with 0.0.493. On Windows, AMD forward and NVIDIA
deferred reproduced the authored and cold-restored beacon captures after
relocating the exported game. Both paths verified simultaneous billboards
and ribbons, opaque occlusion and near-plane clipping.
[Ribbon qualification](evidence/m2-particle-ribbons-494.json)

Version 0.0.493 adds `needs_bc7_material_images` to exported-game inspection
when the verified cooked content requires BC7. The prior vertex-color field
is independent, and legacy RGBA-only content omits the BC7 field. The
Windows headless check verified both cases with bundled executables,
including a mixed export relocated with its authoring project hidden.
[Project and game inspection](PROJECTS.md#publication-and-immutability)
[Windows and Linux inspection evidence](evidence/m2-game-bc7-inspection-493.md)

Version 0.0.492 adds [rigid vertex colors](ASSETS.md#preserve-rigid-vertex-colors)
to the opt-in import and cooked model workflow. glTF colors multiply linear
base color and masked opacity. FBX colors retain their authored data role.
Opaque BC7 base color can be combined with glTF tint. Masked material bindings
still require an uncompressed base texture. Ubuntu headless validated the
cooked color streams and mixed package dependency closure. A relocated
mixed packaging fixture reproduced a cold save byte for byte. On Windows,
AMD forward and NVIDIA deferred rendered glTF tint and masked camera and
shadow coverage from relocated exports with the original project moved
aside. Separate mixed BC7 and glTF tint captures on both adapters saved
9,996 logical texture upload bytes and reproduced the original RGBA8
bitmap after restoring the texture binding.
[Rigid vertex color qualification](evidence/m2-rigid-vertex-colors-492.json)

Version 0.0.491 adds [compressed opaque base color](MATERIAL_AUTHORING.md#opt-in-to-compressed-opaque-base-color).
The Windows build cooked a standalone 4096×4096 image with 22,369,648
block bytes across 13 mips and reopened its source-free relocated export
with the encoder notice in the runtime inventory. Invalid binding edits left
the saved world intact. On AMD forward and NVIDIA deferred, the 67×39
fixture used 9,996 fewer logical upload bytes and met the fixed display
color threshold at all three projected sizes after refining the small mips.
Linux headless reproduced the cooked asset hash and passed six native and
service checks. [BC7 qualification](evidence/m2-bc7-opaque-textures-491.json)

Version 0.0.490 reuses a [prepared acoustic scene](AUDIO.md) in timed
streams while geometry is stable. The integrated Windows build replayed
32,140 static triangles with byte-exact stock WAV output across 422,400
frames. Stream DSP fell from 21.79 s to 28.17 ms over 529 path updates.
A fresh continuation from the stock save matched its WAV and terminal
save payload. Ubuntu passed 11 focused tests and matched 13 WAVs against
each of 0.0.474 and 0.0.489. The audio checks ran offline.

[Ordinary profiler captures](PROFILER.md#world-media-timing) report the
aerial table and media composite GPU intervals alongside the combined
interval. The integrated Windows build checked the partition on AMD
forward and NVIDIA deferred across frozen 4K observations. On each
adapter, the combined image matched across instrumentation settings and
in a fresh relocated export with the source hidden.
[Integrated qualification](evidence/m2-audio-media-490.json)

Creator adds [attachment region selection](DESKTOP_EDITOR.md) and shows
the selected verified build and revision during recovery. Separate staged
Windows editor runs verified rectangular crop transport to a local recording
peer and confirmed project creation from Home, workspace readiness and
recovery identity. [Image region evidence](evidence/m2-creator-image-region.json) ·
[Recovery evidence](evidence/m2-windows-creator-recovery-build-identity.md)

Version 0.0.489 integrates [connected fitted water surfaces](SHALLOW_WATER.md#connect-fitted-water-surfaces)
and [transported foam styling](SHALLOW_WATER.md#style-transported-foam).
Fitted surface queries, listener submersion, and optical rendering use
the same reconstructed top. Buoyant forces, committed flow, and water
save state use the existing hydraulic path. The final Ubuntu build passed
ten focused tests, including native SceneObject defaults. Authored v27 and
v28 assets round-tripped through the runtime. The wet-edge fixture preserved
closed gates, stage drops and dry cells, and a fresh load reproduced the
complete saved archive. Legacy authoring plans matched 0.0.488. The relocated
Windows bundle inspected its v28 asset with the authoring sources hidden.
Export refused the 0.0.488 runtime descriptor and separately refused each
missing optics feature on a matching descriptor. Native Vulkan captures
on AMD forward and NVIDIA deferred matched the independent open-edge
optics prediction and preserved closed and drop probes. Omitted-profile
images matched 0.0.488, and zero-coverage foam styling matched its plain
controls. These checks use authored fixtures and selected captures.
[Qualification](evidence/m2-continuous-water-489.json)

Version 0.0.488 adds [spotlight receivers for small particle sprites](PARTICLES.md#light-a-small-spray-or-dust-sprite).
Each opted-in sprite samples its bound spot and existing shadow depth at the
committed card center. The qualified .488 runtime matched an independent
HDR prediction under a moving occluder on AMD forward and NVIDIA deferred
with FSR Native AA. A public native snapshot kept exact preview fallback
pixels and independently bound two colors while sharing one batch with an
unlit sprite. Omitted and zero gain shared image bytes. Fresh and relocated
checkpoints reproduced the selected image on both adapters. The actual .487
runtime refused the new bundle at its version boundary. Removing the feature
flag from a matching .488 descriptor independently exercised the package
feature check. Ubuntu passed four focused suites and the headless witness.
The earlier .486 candidate measured static 2,048-card workloads.
[Final qualification](evidence/m2-particle-spotlights-488.json) ·
[Synthetic cost](evidence/m2-particle-spotlights-candidate.json)

Version 0.0.487 adds [primary UV selection for static FBX](FBX_IMPORT.md#import-static-meshes-with-spare-uv-sets).
The importer retains the selected UV stream and reports which other sets it
omitted. Used materials must resolve their direct texture bindings to the
primary set. On Ubuntu, eight focused tests pass. Two single-UV encodings
reproduce their 0.0.486 source inspection and cooked package bytes. The new
ASCII and binary fixtures qualify primary UV sampling, retained exporter
hold clips, and alternate, missing, ambiguous and layered texture refusals.
Windows native and CLI checks also pass both encodings, with eight typed
alternate-UV refusals and exact single-UV inspection and cooked bytes.
Two relocated Windows exports reproduce all 77,361 pixels of the textured
control and primary-UV candidate on AMD Vulkan with the source projects
unavailable.
[Qualification results](evidence/m2-fbx-static-primary-uv-487.json)

Version 0.0.486 adds [CoreCLR Tick allocation samples](MANAGED_CALLBACK_METRICS.md#view-per-tick-callback-allocations)
to the native profiler when callback profiling and capture are both active.
On Ubuntu and Windows, the four host and bridge pairings verify success,
managed exceptions, native rejection and complete saved-state equality
after rollback. On each platform the matching host and bridge report
four samples totaling 17,288 current-thread bytes, equal to the existing
aggregate delta. Older hosts and bridges retain aggregate observations.
The timeline measures the actual callback attempt. Retained heap, other
threads, allocation stacks and NativeAOT execution are outside this
qualification.
[Qualification results](evidence/m2-managed-tick-allocation-486.json)

Version 0.0.485 adds [opt-in replay meters](AUDIO_EVENTS.md#meter-a-replay)
for named buses, unassigned voices, and the final master. The
`runtime.audio.replay` call reports peak, RMS, and over-range channel
samples over the rendered stereo frames. Seven Linux audio tests pass,
including a WAV oracle for cancellation, overload, room returns, and
partial replay. The Linux candidate matches 13 stock WAVs from each of
0.0.474 and 0.0.484. The Windows replay fixture also matches all 13 stock
0.0.484 WAVs. On both platforms, the overload case reports 8,656
over-range samples and the partial replay meters 3,584 frames.
Same-request retries return the original meter values.
[Qualification results](evidence/m2-audio-bus-meters-485.json)

Version 0.0.484 adds [transported shoreline foam](SHALLOW_WATER.md#carry-foam-with-shallow-flow)
to terrain-fitted local water. A tracer follows accepted shallow-water
transfers and records generation, drainage, decay and discard. The Linux
headless fixture checks live cell observations, preserves complete save
bytes across uninterrupted and restored continuation, and verifies atomic
rollback after a late tick failure. AMD forward and NVIDIA deferred match
243 optical probe locations per adapter within 0.0017 linear HDR per
channel. The closed wet trail matches the omitted-foam image byte for byte.
The opened trail shows transported coverage. The relocated save reproduces
the decoded water snapshot, selected probes, and images. The fitted
interface fix also corrects the original missed probe at a triangle
diagonal. Its stock comparison changes only pixels on fitted diagonals in
this fixture. In a larger coastal scene, high coverage appeared as a broad
pale band with visible polygon edges along the bank. The optical treatment
needs more work for close shoreline shots.
[Qualification results](evidence/m2-water-foam-transport-484.json)

Version 0.0.483 shows [shoreline foam](SHALLOW_WATER.md#add-shoreline-foam)
from below the local terrain-backed water surface. The Windows AMD forward and
NVIDIA deferred fixture compares 63 surface locations, including 12 occluded
rays, against an independent HDR calculation. It checks attenuation under
increased extinction and the saved phase after relocation. Above-water,
deep-water, dry, and disabled-foam control captures match the retained
0.0.480 executable. The change applies to the local surface and leaves
offshore water, reservoirs, and falling sheets outside this foam profile.
[Qualification results](evidence/m2-shore-foam-underside-483.json)

Version 0.0.482 adds a [repository tool to ground existing props](GROUND_PLACEMENTS.md).
It proposes bounded world-Y corrections for static leaf entities from
selected native support contacts. Apply rechecks the reviewed plan and
remeasures the committed placement in a fresh runtime. Restore requires
the matching native receipt and authored revision. The Windows 0.0.480
and Linux 0.0.474 fixtures verify three corrections, fresh-process replay,
stale edit and tamper refusal, and compensation after one prop's move
changes another prop's measured contacts. The measurements cover selected
points and colliders.
[Qualification results](evidence/m2-ground-placements-482.json)

Version 0.0.481 adds a [continuous terrain traversal fixture](FRAME_PERFORMANCE.md#continuous-terrain-traversal)
and records one outbound and return run per adapter on the stock 0.0.480
Windows executable. The focused 960 × 540 player uses FIFO on a nominal
144 Hz display with AC power. Over the two moving legs, AMD forward records
outbound/return p95 application present-return intervals of 7.80/7.71 ms.
NVIDIA deferred records 9.24/9.33 ms. The longest measured intervals in the
passing runs are 14.29 ms on AMD and 13.50 ms on NVIDIA. An earlier retained
NVIDIA outbound attempt reached 58.66 ms and stopped before the return when
the verifier encountered graphics serial skips. The measurements cover a
single scripted route and leave scanout and production pacing open.
[Qualification results](evidence/m2-terrain-foliage-player-pacing-481.json)

Version 0.0.480 sizes new [immutable geometry pages](RENDER_DIAGNOSTICS.md#immutable-geometry-pages)
from retained mesh demand. The small mixed fixture reserves 3,072 bytes
versus 1,572,864 in 0.0.479 and tests growth and retirement of a second page.
The terrain and foliage fixture reserves 3,140,096 bytes, a 5,632-byte
reduction with the same four buffers and upload payload. Both Windows
adapters match all 44 focused and 68 repeated traversal image pairs.
Timing comparisons leave a general preparation gain and continuous frame
pacing unqualified.
[Qualification results](evidence/m2-sized-geometry-pages-480.json)

Version 0.0.479 adds [immutable geometry pages](RENDER_DIAGNOSTICS.md#immutable-geometry-pages)
for eligible Vulkan meshes. In the retained terrain and foliage workload,
98 uploaded meshes use four buffers instead of 196. Requested buffer
capacity rises from 1,496,352 to 3,145,728 bytes and upload payload stays
equal. Two run orders per adapter match all 68 paired images and draw
counts. For outbound views, median paired preparation times fall by
11.8–14.0 ms on AMD forward and 2.3–2.5 ms on NVIDIA deferred. The fixture
samples 17 views per take and leaves continuous frame pacing and physical
memory use open. The focused fixture also checks live replacement,
foreground, masked shadows, and page retirement.
[Qualification results](evidence/m2-immutable-geometry-pages-479.json)

Version 0.0.478 adds a [repository placement audit tool](PLACEMENT_AUDIT.md).
It checks selected prop-local points against named collision supports at a
fixed simulation tick using the public `runtime.surface.raycast` API.
The Windows 0.0.477 CLI fixture verifies 26 rays in each of two modes, a
fresh headless runtime and a shared host. It covers clearance, embedding,
spans, an intervening collider, and contact with a sloped cooked terrain
tile. The measurements apply to the selected points and collider surfaces.
[Qualification results](evidence/m2-placement-audit-478.json)

Version 0.0.477 adds [scene preparation profiling](PROFILER.md#measure-scene-preparation).
In seven outbound terrain and foliage reveals per adapter, geometry buffer
allocation accounts for a median of 85% of the recorded preparation scope on
AMD forward and 43% on NVIDIA deferred. Median allocation time is 14.21 ms
and 2.45 ms, respectively. Both adapters match all 17 sampled 0.0.475 images,
draw counts, and upload counters. These single-take comparisons attribute
sampled costs and leave continuous gameplay performance open.
[Measured results](evidence/m2-renderer-preparation-attribution-477.json)

Version 0.0.476 adds a [terrain and foliage traversal benchmark](RENDER_DIAGNOSTICS.md#terrain-and-foliage-traversal-benchmark)
that compares the retained 0.0.474 and 0.0.475 Windows Vulkan executables.
Each adapter matches 17 paired images, camera observations, and draw counts.
On both adapters, 0.0.475 uploads 379,780 bytes at the first view versus
1,311,556 bytes in 0.0.474. The seven outbound samples after that view upload
1,116,576 bytes versus 203,136 bytes. Warm and return samples record zero
asset upload bytes in both versions. The benchmark samples selected views
and leaves continuous gameplay performance open.
[Measured results](evidence/m2-terrain-foliage-traversal-476.json)

Version 0.0.475 defers [rigid world asset uploads](RENDER_DIAGNOSTICS.md#rigid-world-asset-uploads)
until camera or shadow selection needs them. AMD forward and NVIDIA deferred
match seven 0.0.474 captures each and preserve selected draw counts. In the
four-card fixture, the first direct view uploads 820 bytes, down from 1,204.
Turning the camera uploads 300 bytes for the newly visible card, and returning
to the original view reuses the cache. The indirect path prepares its GPU
visibility candidates before dispatch and retains the 1,204-byte cold upload.
[Qualification results](evidence/m2-rigid-visibility-residency-475.json)

Version 0.0.474 cooks [normal-map mip variance](MATERIAL_AUTHORING.md#reduce-shimmer-from-fine-normal-map-detail)
from standalone and embedded linear images. AMD forward and NVIDIA deferred
match sampled GGX radiance against the independent mip and lighting references.
The highlight pixel's brightness span falls by about 96% across three
subpixel offsets in the controlled texture fixture. Both adapters check
triplanar base and layer normals, FSR Native AA and relocated exports.
[Qualification results](evidence/m2-normal-variance-474.json)

Version 0.0.473 adds optional [geometric specular antialiasing](MATERIAL_AUTHORING.md#reduce-shimmer-on-curved-glossy-surfaces).
AMD forward and NVIDIA deferred match an independent GGX reference on the
authored normal field. At the measured highlight pixel, brightness swings
fall by about 85% across four subpixel camera offsets. Flat-normal controls,
depth and shading normals match exactly. Both adapters cover FSR Native AA
and relocated standalone export. [Qualification results](evidence/m2-geometric-specular-aa-473.json)

Version 0.0.472 shares texture bindings across independently authored materials.
In a 1,024-plant fixture, AMD forward and NVIDIA deferred reduce camera draw
commands from 1,025 to 5 and masked shadow commands from 3,072 to 9. Each adapter
matches its prior capture byte for byte with the same visible objects and
submitted triangles. [Qualification results](evidence/m2-material-sharing-472.json)

Version 0.0.471 cooks [coverage-adjusted cutout mipmaps](MATERIAL_ALPHA.md#preserve-cutout-coverage-at-a-distance)
from standalone and embedded images. Windows Vulkan checks on AMD and NVIDIA
reproduce the original near image and match the cooked coverage per pixel at
two nearest-mip distances. In the trilinear comparison, the adjusted card
covers about 9% of the measured pixels and the ordinary card covers zero.
Both adapters reproduce the distant shadow in a relocated game.
[Qualification results](evidence/m2-cutout-mips-471.json)

Version 0.0.470 adds [diffuse transmission](FOLIAGE_SCATTER.md#light-leaves-from-behind)
for double-sided dielectric materials. The forward and deferred fixtures
check color under front, back and sky lighting, depth at leaf cutouts, and
shadow occlusion on a backlit leaf. Live material edits and a relocated
standalone build reproduce the authored captures. The NVIDIA deferred
regression also checks diffuse bounce and matte reflections on
conventional materials.
[Qualification results](evidence/m2-diffuse-transmission-470.json)

Version 0.0.469 adds [three-axis projection](MATERIAL_AUTHORING.md#texture-steep-slopes-and-cliffs)
to opaque PBR surface layers. A projected base material can use meshes
without UVs or tangents. Native forward and deferred captures check color,
normal and depth across six ramps including one selected lower detail tier.
Live texture edits and a relocated standalone export preserve the projection.
[Qualification results](evidence/m2-triplanar-surface-469.json)

Version 0.0.468 adds an authored [PBR surface layer](MATERIAL_AUTHORING.md#blend-a-surface-layer)
with separate world-space tiling, a UV0 paint mask and slope coverage. The
Vulkan fixture checks color, normals and lighting across four displaced tiles
using mixed detail levels. A live base-texture edit preserves the layer and a
relocated build reproduces its capture. The fixture uses dry ground.
[Qualification results](evidence/m2-terrain-surface-layer-468.json)

Version 0.0.467 cooks [terrain detail levels](TERRAIN.md#cook-terrain-detail-levels)
with a full shared perimeter and tile-local distance anchors. The Vulkan
fixture uses two full tiles and one partial tile. A camera move selects
different neighboring tiers in the camera and shadow passes. Depth probes
check the displaced seams and a collider ray checks the original terrain
through the swap. Each relocated game reproduces the authored captures.
[Qualification results](evidence/m2-terrain-lods-467.json)

Version 0.0.466 extends [shadow reuse](SHADOWS.md#reuse-unchanged-shadow-views)
to rigid height-displaced geometry and mutable snow. Windows Vulkan fixtures
compare rendered images and selected scene probes against 0.0.465. A stamp or
camera move refreshes the displaced spotlight while reusing the independent
spotlight. Warm off-screen snow needs no geometry upload when its shadow layer
matches. The two-light fixture also checks profiler counts by submission.
[Qualification results](evidence/m2-displaced-shadow-reuse-466.json)

Version 0.0.465 supports matching [height profiles on snow tiles](TERRAIN.md#add-material-height-to-snow).
AMD forward and NVIDIA deferred runs compare seam depth and motion after a
stamp with an independent lattice calculation. A separate receiver responds to
the displaced shadow while the physical ray and capsule continue to use the
compaction lattice. The relocated build restores the same images after loading
a save in a fresh process. The fixture uses two 32-cell tiles.
[Qualification results](evidence/m2-snow-material-displacement-465.json)

Version 0.0.464 adds [material height displacement](MATERIAL_DISPLACEMENT.md)
for rigid indexed meshes. The Vulkan tessellation stages use the same
screen-space rates and height evaluation for camera and shadow draws.
The fixture checks displaced depth, an edge with split vertex UVs, motion
under a camera move, cast shadows and standalone export. The current
implementation uses repeatable local-axis projection and a bounded patch
budget. [Qualification results](evidence/m2-material-displacement-464.json)

Version 0.0.463 adds [per-view shadow depth reuse](SHADOWS.md#reuse-unchanged-shadow-views).
Windows Vulkan fixtures match full rendered images and selected HDR and depth
probes against 0.0.462 on AMD and NVIDIA. Moving a caster redraws its
affected spotlight layer. Idle frames reuse both layers, and renderer
replacement and save restore start with fresh depth. Native profiler
counters match retired draws by submission. Both GPUs passed instancing,
shadow culling and soft-shadow regressions. Ubuntu passed eight focused suites.
[Qualification evidence](evidence/m2-shadow-reuse-463.json)

Version 0.0.462 adds the [ACES 2 SDR 100-nit display transform](HDR_COMPOSITION.md#choose-a-tone-mapper).
Windows Vulkan checks on AMD and NVIDIA covered all eight combinations of
bloom, grading and automatic exposure. Both adapters verified FSR Native
AA, exact HUD pixels and relocated standalone playback. The default color
capture matched its retained reference byte for byte. Ubuntu passed five
focused suites. [Qualification evidence](evidence/m2-aces2-sdr-462.json)

Version 0.0.461 [shares nearby samples during half-resolution diffuse resolve](DIFFUSE_BOUNCE.md#choose-a-resolution).
Matched Vulkan fixtures preserved exact displayed pixels and HDR probes
on AMD and NVIDIA, and both adapters completed a relocated export. At
720p, the two fixed-scene runs per variant reduced
NVIDIA median resolve time from 0.069–0.073 ms to 0.055–0.058 ms. AMD
went from 0.667–0.697 ms to 0.477–0.482 ms. All 32 matched Saltgate
motion frames stayed exact, with almost unchanged median total bounce
time. The compiled full-resolution and half-gather shaders matched their
prior bytes. Ubuntu passed five focused suites.
[Results and scope](evidence/m2-tiled-diffuse-resolve-461.json)

Version 0.0.460 adds [opt-in GPU timing for each scheduled pass](PROFILER.md#measure-each-render-pass).
On AMD and NVIDIA, 48 detailed frames matched their CPU schedule and
submission identities. The native fixtures exercised 22 distinct pass types
and kept exact pixels and replay state with detailed profiling enabled.
NVIDIA included FSR Native AA. Both adapters also passed the paused-player
correlation check, and Ubuntu passed nine focused suites.
[Results and scope](evidence/m2-gpu-pass-profiling-460.json)

Version 0.0.459 [correlates render events by accepted submission](PROFILER.md#correlate-a-frame).
Across AMD and NVIDIA, 30 paused-player frames joined their CPU scopes,
GPU durations and performance rows with exact agreement on total GPU
nanoseconds. The 44 capture and replay frames also matched their trace
and retirement identities. Pixel and replay-state controls passed on both
adapters. Ubuntu passed eight focused suites. Cross-clock calibration and
broader subsystem coverage remain open.
[Results and scope](evidence/m2-render-submission-459.json)

Version 0.0.458 adds [half-resolution diffuse bounce](DIFFUSE_BOUNCE.md#choose-a-resolution).
AMD and NVIDIA each verified red transfer beside a protected foreground
surface and matched 14 unchanged control probes. Both verified matte
reflections. NVIDIA also verified FSR Native AA and a relocated half-resolution
export. On the 720p Saltgate camera path, the profiler attributed time to
both gather and resolve. The timing experiments showed substantial variation
between runs. Full resolution remains the default.
[Results and scope](evidence/m2-half-diffuse-bounce-458.json)

Version 0.0.457 [adds local diffuse bounce](DIFFUSE_BOUNCE.md) from lit and
emissive geometry in Vulkan deferred color. AMD and NVIDIA each reproduced
red transfer at nine receiver probes and 14 exact control probes. The
low-sample gather returned 29–74% of the independent projected solid-angle
reference at those receivers. Both adapters passed matte SSR composition.
NVIDIA also passed FSR Native AA and a relocated export. At 960×540, six
Saltgate samples put the bounce pass at 0.89 ms mean on the RTX 4070 Laptop
GPU. That timing covers matched stills. Motion stability, off-camera light
and larger frame budgets remain open.
[Results and scope](evidence/m2-screen-diffuse-bounce-457.json)

Version 0.0.456 [adds screen-space contact shadows](SHADOWS.md#ground-small-casters-with-screen-space-shadows)
for one directional light in deferred color. AMD and NVIDIA each matched
nine covered receivers and twelve unchanged control probes. The retained
0.0.455 control and the omitted profile produced identical images on both
adapters. The NVIDIA run verified FSR Native AA and the relocated standalone
replay, and rejected a runtime descriptor missing the feature. Two matched
Saltgate stills show localized changes around the entrance and column base.
Camera-visible opaque depth bounds the added shadows. Moving-image stability
and game-scale cost remain open.
[Results and scope](evidence/m2-screen-contact-shadows-456.json)

Version 0.0.455 [adds two optional SDR tone mappers](HDR_COMPOSITION.md#choose-a-tone-mapper)
to the shared Vulkan output pass. AMD forward and NVIDIA deferred fixture
captures agree with the CPU color reference within one sRGB code value.
Both match the omitted 0.0.454 transform exactly when Reinhard is selected.
The NVIDIA run also verified AgX after FSR Native AA, unchanged native game
UI samples, and a relocated standalone export. These tests cover color
transform correctness on the two adapters. HDR displays, grading LUTs and
representative performance remain separate.
[Results and scope](evidence/m2-tone-mapping-455.json)

Version 0.0.454 [renders underwater sun shafts](SHALLOW_WATER.md#let-sunlight-shaft-through-water).
On AMD forward and NVIDIA deferred, clear offshore probes agreed with an
independent flat-water integral within 0.000106 HDR. The blocked and dry
probes matched their controls exactly. Both relocated exports restored the
same shadowed view from a save, and NVIDIA also exercised FSR Native AA.
The cove pilot compared nine native frames along the same camera track with
identical water and wildlife observations. It showed a subtle lift in the
water column. Submerged light occlusion, fine volumetric caustics and
representative performance remain open.
[Results and scope](evidence/m2-water-sun-shafts-454.json)

Version 0.0.453 [reopens projects with a missing pinned
engine](WINDOWS_LAUNCHER.md#reopen-a-project). The launcher can look up the
exact release tag or read a local ZIP and its companion inventory. It
records the archive checksum on project open when the install has that
identity. Windows installer tests restored older packages while preserving
the active and rollback versions. The interactive Windows test removed the
remembered install from a portable profile, restored it from its ZIP and
reopened the same project. The release lookup used a controlled HTTP feed.
[Results and scope](evidence/m2-launcher-project-recovery-453.json)

Version 0.0.452 [carries a room's late tail through doorways](AUDIO.md#hear-a-room-through-its-doorway).
A single-sample impulse played while the door was sealed. Opening it
revealed the tail, closing it silenced the return, and reopening it
revealed the remaining decay. The same replay with the send disabled
stayed silent. Relocated AMD and NVIDIA Windows exports matched all
97,600 frames through SDL disk output and recovered the open path from a
save. Ubuntu passed six focused suites and preserved the 0.0.451 corridor
recording. Recirculating room feedback, physical listening and
representative cost remain open.
[Results and scope](evidence/m2-audio-room-returns-452.json)

Version 0.0.451 [connects up to four doorways](AUDIO.md#connect-several-doorways)
in one acoustic route. Closing any panel in the switchback corridor blocked
the route. Partly closing the second panel reduced its visible samples from
nine to six. AMD and NVIDIA Windows exports matched all 89,600 replay frames
at SDL disk output and restored the four crossings from a save. Ubuntu
passed six focused suites and reproduced the 0.0.450 single-door path and
recording. Diffuse room coupling, physical listening and representative
cost remain open.
[Results and scope](evidence/m2-audio-portal-chains-451.json)

Version 0.0.450 adds [doorway acoustics](AUDIO.md#route-sound-through-a-doorway).
A panel uncovered six of nine samples when partly open and all nine when
fully open. The direct ray stayed blocked. Audio arrived from the doorway
and returned to silence after the panel closed while the same voice kept
playing. Relocated Windows builds on AMD and NVIDIA matched all 35,200
frames through SDL disk output and restored the open route from a save.
Ubuntu passed six focused suites and the portal fixture. Portal transport
covers one sampled opening. Multi-room transport, physical listening and
representative cost remain open.
[Results and scope](evidence/m2-audio-portals-450.json)

Version 0.0.449 adds [authored room reverb](AUDIO.md#give-a-room-a-reverberant-tail)
to capture and playback. The measured decay estimates were 0.35 and 1.24
seconds. A room tail remained after the listener left its bounds. Warm
and relocated saves restored the selected room and reproduced its capture.
AMD and NVIDIA Windows players matched all 67,200 replay frames through
SDL disk output. Ubuntu passed six focused suites and the room fixture.
The tail is a diffuse approximation. Geometry-driven room coupling,
physical listening and game-scale cost remain open.
[Results and scope](evidence/m2-audio-room-reverb-449.json)

Version 0.0.448 lets projects [enable early reflections in exported games](EARLY_REFLECTIONS.md#enable-reflections-in-a-game).
Relocated Windows players on AMD and NVIDIA reproduced all 9,600 frames of
the direct and reflected headless mixes through SDL's disk output. The
reflected run changed acoustic paths twice during one continuing voice.
Export rejected a runtime that lacked the required capability. Windows and
Ubuntu passed the project configuration checks. Physical listening and
scene-scale performance remain open.
[Results and scope](evidence/m2-player-early-reflections-448.json)

Version 0.0.447 adds [early reflection handoffs](EARLY_REFLECTIONS.md#playback-and-recovery).
A continuing voice can gain its first bounce and crossfade to a new face as
geometry moves. The native replay moved two reflecting panels on Windows
and Ubuntu. Both settled signals exactly matched the corresponding fixed
path and reflected toward opposite ears. A relocated Windows game repeated
the recording byte for byte. This qualifies timed PCM capture. Audible
device playback and room reverberation remain open.
[Results and scope](evidence/m2-audio-reflection-handoffs-447.json)

Version 0.0.446 adds [impact foam](SHALLOW_WATER.md#leave-foam-in-the-receiving-pool).
A falling sheet builds coverage in the receiving pool. The patch spreads
and fades on the committed clock, including after the gate closes and the
spray expires. AMD forward and NVIDIA deferred each matched the independent
HDR calculation at 14 affected probes and reproduced the closed, reopened
and expired states after saving and relocating the game. Ubuntu passed
eleven focused suites and the headless fixture. Foam stays within the
receiving cell or reservoir. Multisample rendering uses the surface mesh
fallback. Performance at scene scale remains open.
[Results and scope](evidence/m2-water-impact-foam-446.json)

Version 0.0.445 adds [sheet aeration](SHALLOW_WATER.md#aerate-a-falling-water-sheet).
AMD forward and NVIDIA deferred matched independent HDR calculations at
six affected probes each, preserved twenty dry probes and reproduced the
aerated frames after restoring relocated saves. Explicit zero matched the
clear sheet. The Saltgate scene exercised directional shadowing with FSR
Native AA and matching water, spray and audio observations. Ubuntu passed
ten focused suites and the headless fixture. Aeration uses an optical
approximation within the falling sheet. Physical bubbles, accumulated
foam, and representative scene-scale cost remain open.
[Results and scope](evidence/m2-water-sheet-aeration-445.json)

Version 0.0.444 lets [water flow drive spatial audio](AUDIO_EVENTS.md#drive-an-emitter-with-water-flow).
A native loop follows the same committed discharge as the falling sheet and
spray. A 6,400-frame recording follows an independent gain calculation,
including exact silence while the gate is shut and a fade back into the same
loop. A save restores the discharge and clip position, giving byte-identical
continuation in a fresh relocated Windows game. Ubuntu passed nine focused
suites and the same headless fixture. The envelope follows the mix timeline.
[Results and scope](evidence/m2-audio-water-flow-444.json)

Version 0.0.443 renders [falling water sheets](SHALLOW_WATER.md#render-a-falling-water-sheet)
from committed weir discharge. The sheet changes thickness with flow and
meets the receiving water level. A same-tick control with fixed basin and
spray conditions isolated the sheet. AMD forward and NVIDIA deferred each
matched seven affected HDR probes against an independent optical calculation
and preserved 20 dry probes. Warm and relocated saves reproduced the frames
on each GPU. AMD also verified the 4× MSAA mesh fallback. Ubuntu passed
eleven focused suites and the headless fixture. In-flight liquid physics,
two-interface refraction and performance at scene scale remain open.
[Results and scope](evidence/m2-water-sheets-443.json)

Version 0.0.442 adds [flow-driven particles](PARTICLES.md#drive-spray-from-committed-water-flow).
A native sprayer uses water moved through a named port. The fixture queues
eight droplets, seals the weir, observes the droplets expire without new
births, and resumes with the retained phase. It also checks a rate cap,
negative-direction supply and rejection of a forged save volume or phase.
AMD forward and NVIDIA deferred match spray, dry and reopened frames from
relocated saves. Ubuntu passed ten focused suites and the headless fixture.
Continuous water sheets and scene-scale spray costs remain open.
[Results and scope](evidence/m2-water-particles-442.json)

Version 0.0.441 adds [reservoir overflow weirs](SHALLOW_WATER.md#spill-over-a-reservoir-crest).
The native fixture fills a cistern above its crest, then moves 135.85 litres
into terrain water over 120 ticks while holding the total at 2.33 m³.
Headless tests check the crest, reduced flow under high tailwater and blocked
reverse flow. AMD forward and NVIDIA deferred reproduce the full and drained
waterlines from relocated saves. Ubuntu passed ten focused suites and the
headless fixture. Falling streams, spray and portable vessels remain separate
work. [Results and scope](evidence/m2-water-overflow-441.json)

Version 0.0.440 lets [placed reservoirs](SHALLOW_WATER.md#place-a-reservoir-in-the-world)
render water at the saved level inside a fixed footprint. Releasing 120
litres lowers the tank from 0.85 to 0.73 m and exposes a submerged listener
to air. Box clipping, surface sweeps and the waterline use the same stage.
AMD forward and NVIDIA deferred matched an independent optical calculation
at 720 sampled pixels across 24 captures and restored exact images in
relocated games. AMD also exercised the 4× MSAA surface mesh. Ubuntu passed
eleven focused suites and the headless fixture. Moving containers, overflow
and scene-scale costs remain open. [Results and scope](evidence/m2-water-reservoirs-440.json)

Version 0.0.439 adds [connected reservoirs and gates](SHALLOW_WATER.md#fill-and-drain-connected-reservoirs).
A fixed-area reservoir releases 120 litres into terrain water. The terrain
and a bypass then fill a sump with 25 litres each, and the closed system
holds 1.2 m³ throughout. AMD forward and NVIDIA deferred captures reproduced
both waterlines from saves in relocated games. Ubuntu passed ten focused
suites and the native fixture, including a test where a source reverses
flow through the same port. Tank surface meshes, mobile containers and
scene-scale performance remain open. [Results and scope](evidence/m2-water-storage-439.json)

Version 0.0.438 adds [water displacement by buoyant boxes](SHALLOW_WATER.md#let-props-push-water-into-adjacent-cells).
Clipped occupied volume raises the local stage and can drive conserved flow
through an open gate. The native fixture moves 20 litres into the receiving
cell, reverses the flow after removing the body, and preserves the total
1 m³ throughout. AMD and NVIDIA reproduce the raised waterline after
restoring a save in a relocated game. Ubuntu passes ten focused suites and
the headless fixture. This is a bounded depth-averaged approximation.
Separate connected reservoirs, breaking water and scene-scale costs remain
open. [Results and scope](evidence/m2-water-displacement-438.json)

Version 0.0.437 adds [surface wakes from buoyant props](SHALLOW_WATER.md#leave-wakes-behind-floating-props).
The damped wave field respects wet faces and gate connectivity. Water
queries, buoyancy and Vulkan optics use the same displaced surface.
Forward AMD and deferred NVIDIA both captured a crest that submerged a
camera above the undisplaced stage. Same-tick controls matched the opaque
inputs and measured the wake's effect on the resolved image. The relocated
game reproduced the wake and captured frames after restoring a save.
Ubuntu passed ten focused suites and the native wake fixture. Breaking
waves, body displacement of stored water and scene-scale performance
remain open. [Results and scope](evidence/m2-water-wakes-437.json)

Version 0.0.436 adds [local water currents](SHALLOW_WATER.md#carry-floating-objects-with-a-current).
Committed face transfers drive horizontal, depth-averaged velocity and drag
on buoyant boxes. A two-channel fixture matches an independent transfer
ledger, moves initially stationary floats in opposite directions and
observes both sluices closing. Forward AMD and deferred NVIDIA reproduce
their respective images after reopening a save in a relocated game.
Ubuntu passes ten focused suites and the headless fixture. Water momentum,
wave wakes, body feedback into water volume and scene-scale costs remain
open. [Results and scope](evidence/m2-water-currents-436.json)

Version 0.0.435 adds [buoyancy and drag for dynamic boxes](SHALLOW_WATER.md#float-a-dynamic-box).
The shared water geometry determines submerged volume and the point where
lift acts. Analytic checks cover rotated bodies, dry cells, fitted beds and
the offshore seam. The Windows fixture verifies flotation, sinking and
shoreline torque. Both GPU paths match their respective images after save
restoration in relocated exports. Ubuntu passes the headless motion fixture,
nine CTest suites and the rigid-body checkpoint contract. The force law
uses still water. Current-driven drag, wakes, two-way volume displacement
and game-scale performance remain open.
[Results and scope](evidence/m2-water-buoyancy-435.json)

Version 0.0.434 adds [swept water entry](SHALLOW_WATER.md#trace-entry-into-water)
and [water-specific particle contacts](PARTICLES.md#splash-on-the-water-surface).
The native query shares the committed stages, fitted swell and offshore
plane. Forward AMD and deferred NVIDIA captured a rain splash after moving
cover, with identical per-device images after reopening the save in a
relocated game. Ubuntu passed the headless fixture and nine focused suites.
Splash particles are visual effects. Wave impulses from particle contacts
and representative scene costs remain open.
[Results and scope](evidence/m2-particle-water-contact-434.json)

Version 0.0.433 adds [collision surface names](PHYSICS_INTERACTIONS.md#name-a-collision-surface)
and [named particle impact routes](PARTICLES.md#vary-a-burst-by-surface).
The dedicated surface ray observes tagged and untagged hits. Legacy ray and
untagged particle behavior match their previous contracts. AMD and NVIDIA
captures verify different effects on a tagged box and terrain mesh, plus
fallback and suppression. The relocated Windows game reproduces the effects
after opening a save in a new process. Ubuntu passes the headless fixture and
six regression suites. Tags cover a whole collision shape. Material layers and
liquid-surface hits remain open. [Results and scope](evidence/m2-collision-surfaces-433.json)

Version 0.0.432 adds [contact-triggered particle bursts](PARTICLES.md#spawn-a-burst-at-contact).
A second emitter can style a splash or scatter effect and launch it along
the contact's outward normal on the collision tick. Checks cover tilted and
back-facing geometry, template-local routing, capacity drops, and captured
sprites across Windows save restoration and a relocated export. Ubuntu
checks exercise the same fixed-tick behavior without rendering. Material
selection, particle bounce and representative performance remain open.
[Results and scope](evidence/m2-particle-impact-432.json)

Version 0.0.431 adds [swept particle surface contacts](PARTICLES.md#stop-particles-at-surfaces).
Opted-in rain, sparks and debris can expire against static or kinematic
colliders. The source reports one sampled impact and bounded sweep counts
per tick, and saves retain the cumulative contact count. The fixture checks
cooked terrain, moving cover, Vulkan images and save continuation in a
fresh process after relocation. Bounce responses, splash spawning and
representative runtime costs remain open.
[Results and scope](evidence/m2-particle-collision-431.json)

Version 0.0.430 lets a named camera [track a subject's focus point](DEPTH_OF_FIELD.md#keep-a-moving-subject-in-focus).
The camera measures view-space depth from committed transforms. A point outside
its clip or focus range uses the environment's authored distance. Windows Vulkan
checks matched authored and runtime views and kept the newly focused surface
sharp after a guarded move, including a retained renderer and FSR Native AA.
The relocated game restored the exact focus image from a save in a fresh
process. Ubuntu also checked focus observations, template-local references and
save restoration. The feature follows the tracked point directly. Authored
focus curves, automatic subject selection and transparent-water composition remain open.
[Results and scope](evidence/m2-camera-focus-430.json)

Version 0.0.429 adds [authored depth of field](DEPTH_OF_FIELD.md) to the
single-sample Vulkan world view. Forward rendering on AMD and deferred on NVIDIA
matched a separate HDR reference for the near and far planes, preserved the focus
plane and the separately rendered viewmodel, and preserved the original output
at zero radius. Checks also covered diagnostic and four-sample fallback, FSR
composition on NVIDIA, and an immutable relocated Windows export. Ubuntu passed
ten focused native suites and an authoring fixture. The profile has a fixed
focus distance and a bounded filter. Camera-driven focus changes, transparent
water composition and representative performance remain open.
[Results and scope](evidence/m2-depth-of-field-429.json)

Version 0.0.428 lets [runtime captures retain the Vulkan renderer](SCENE_CAPTURE.md#capture-successive-runtime-ticks).
Eight non-temporal frames matched isolated captures on AMD forward and eight
on NVIDIA deferred. The checks exercised stale guards, occupied paths, save
replacement, explicit release and an immutable relocated export. FSR Native
AA kept its history across a 390-image orbital take. In that take the span
between the first and last completed files was 42 seconds using the retained
renderer and 277 seconds using separate renderers. This is capture workflow
time on one laptop. The ordinary capture regression and 14 Ubuntu suites
passed. [Results](evidence/m2-retained-capture-428.json)

Version 0.0.427 adds a [planet-centered sky](ATMOSPHERE_SKY.md#planet-centered-sky).
Windows Vulkan captures at 400 and 2,000 km passed 108 display probes against
an independent scattering reference with a maximum difference of one sRGB
code. The checks covered AMD forward at one and four samples and NVIDIA
deferred at one sample. Moving the world origin or rotating the radial frame
preserved the checked captures on each path. A relocated NVIDIA export
reproduced the same orbital frame. The sea-level fixture passed and its
omitted-profile image matched the retained 0.0.426 runtime. Ubuntu passed
14 suites and the orbital authoring and save fixture. The orbital sky draws
behind opaque surfaces. [Results](evidence/m2-orbital-atmosphere-427.json)

Version 0.0.426 lets [scattered water light follow the sky](SHALLOW_WATER.md#let-scattered-water-light-follow-the-sky).
AMD forward and NVIDIA deferred passed 1,296 HDR probes across fitted,
offshore and underwater views with maximum channel error of 0.000479.
Eight NVIDIA sprite blends passed at dusk with FSR also exercised.
A relocated Native AOT game restored the same dusk capture from its save.
Ubuntu passed 14 suites and the solar scattering authoring fixture.
The stock coastal comparison reproduced six fixed-scattering frames exactly
and darkened the night water when the profile was enabled. The daytime frame
matched exactly at full sky gain. [Results](evidence/m2-water-solar-scattering-426.json)

Version 0.0.425 adds [seasonal climate profiles](WEATHER_CYCLE.md#author-a-seasonal-climate)
to the optional `Poima.Weather` gameplay package. A local profile supplies
air and wet-bulb temperatures across the solar year. The package conserves each
complete second's scheduled water depth when separating rain from snow water
equivalent. The compiled contract passed on Linux and Windows CoreCLR and
as a Linux Native AOT executable. The game owns the resulting snowpack and
gameplay response. [Results](evidence/m2-seasonal-climate-425.json)

Version 0.0.424 adds [rough sky reflections](SHALLOW_WATER.md#soften-water-reflections).
AMD forward and NVIDIA deferred matched 584 HDR probes with maximum linear
channel error of 0.000478. Eight optical sprite blends passed on NVIDIA
with FSR also exercised. A relocated build restored the same capture from
a save. Nineteen retained water and sprite images matched byte for byte.
Ubuntu passed 14 suites and the rough reflection authoring fixture. The
stock lookout comparison shows lower contrast in the distant bands. This
path uses prefiltered sky IBL. Direct sun glints and offshore displacement
remain open. [Results](evidence/m2-water-rough-reflection-424.json)

Version 0.0.423 adds [seeded swell variation](SHALLOW_WATER.md#vary-the-swell-across-a-coast).
AMD forward and NVIDIA deferred passed 584 HDR comparisons, including
views across offshore spatial patches, with maximum channel error 0.000488.
The relocated Windows save restored the same capture and point readings.
Nine retained v11–12 images and three audio buffers matched exactly.
Ubuntu passed 14 suites and the varied swell workflow. Open sea displacement
and distant reflection roughness remain open.
[Results](evidence/m2-water-swell-variation-423.json)

Version 0.0.422 filters [shared coastal wave slopes](SHALLOW_WATER.md#continue-the-water-offshore)
on both sides of the offshore join. The renderer uses the visible surface
depth for fog from air. AMD forward and NVIDIA deferred passed 456 HDR
probes, with maximum channel error of 0.000486. The relocated Windows
save restored an exact capture. On a stock coast, the median display-color
step across the join fell from 4.57 to 1.07 RGB levels in the same two
views. The fixed offshore plane and repeating wave trains remain visible
in wide shots. [Results](evidence/m2-water-offshore-filter-422.json)

Version 0.0.421 adds an [offshore continuation](SHALLOW_WATER.md#continue-the-water-offshore)
to one terrain-fitted boundary. AMD forward and NVIDIA deferred passed 384 HDR
probes with Vulkan synchronization validation, including 68 sightlines through
both water regions. The local grid retained its volume. Point and listener
depth agreed across the seam, and a relocated Windows save reproduced the
offshore capture. Ubuntu passed 14 suites and the offshore headless fixture.
The offshore surface has a fixed stage. Swell moves the fitted cells.
Breaking waves and transfers across the grid boundary remain open.
[Results](evidence/m2-water-offshore-421.json)

Version 0.0.420 adds [surface swell](SHALLOW_WATER.md#displace-the-water-surface)
to terrain-fitted water. AMD forward and NVIDIA deferred passed 384 HDR
probes against independently clipped water volumes, including 12 crossings
whose direction differed from a horizontal surface test. A crest submerged
a fixed listener by 22.6 cm while the grid volume stayed exact. A relocated
Windows save reproduced the captured image and stereo PCM. Forty-one older
images and four audio captures stayed byte-exact. Ubuntu passed 14 suites
and the new headless swell workflow. The cove study used swell, refraction,
caustics, foam, sprites and FSR Native AA together. These are local regions
with piecewise planar surfaces. Open-ocean coverage and breaking waves
remain separate work.
[Results](evidence/m2-water-surface-swell-420.json)

Version 0.0.419 applies [water optics to translucent sprites](PARTICLES.md#see-particles-through-water).
AMD forward and NVIDIA deferred passed 16 HDR blend comparisons with
opaque reference cards at matching depths. Opaque blockers and total
internal reflection kept their exact background colors. NVIDIA's FSR
Native AA path matched the direct probes within 0.00025 in linear HDR.
A relocated save reproduced both camera images exactly. Thirteen dry
sprite and water-only regressions matched, and Ubuntu passed 14 suites.
The cove study combined 156 submerged particles with refraction of opaque
geometry, shoreline foam, aerial perspective and FSR. Sprite positions
use a straight projection through the surface.
[Results](evidence/m2-water-sprites-419.json)

Version 0.0.418 adds [terrain-fitted shorelines](SHALLOW_WATER.md#fit-the-shoreline-to-the-terrain).
AMD forward and NVIDIA deferred passed 256 HDR comparisons against a
continuous ramp with a gated margin. Opening the gate extended the water
and changed listener submersion by 4.5 cm. The higher sill blocked the
second margin, and the simulated volume stayed constant. A fresh
relocated save reproduced the rendered image and stereo waveform exactly.
Forty-one earlier water images matched, and 14 Ubuntu suites passed.
The fixed cove views show the fitted shore alongside refraction, caustics,
foam, aerial perspective and FSR Native AA. The bed between the sampled
corners and centres is an approximation of the authored terrain.
[Results](evidence/m2-water-terrain-fit-418.json)

Version 0.0.417 adds [shoreline foam](SHALLOW_WATER.md#add-shoreline-foam)
lit by the linked sun and occluded by geometry. AMD forward and NVIDIA
deferred passed 252 HDR probes across two committed phases. A caster
above the water removed the sun's contribution at an isolated sample.
An exported NVIDIA build reproduced the later capture after a relocated
save load. The zero-opacity and submerged controls matched exactly on
both adapters. Twenty-four earlier water images also matched exactly,
and Ubuntu passed 14 suites. A 1,024-column coastal study combined the
new effect with refraction, caustics, aerial perspective and FSR Native
AA. Some shallow shoreline crossings still show the grid's cell edges.
[Results](evidence/m2-water-shore-foam-417.json)

Version 0.0.416 adds [wave-driven caustics](SHALLOW_WATER.md#focus-sunlight-underwater)
to the linked sun in forward and deferred Vulkan lighting. The renderer
matched 140 independent color comparisons across both GPUs and two wave
phases. Blocking the light at the calculated water entry removed the
pattern while preserving ordinary light on the receiver. NVIDIA captured
caustics through refraction with FSR Native AA and reproduced the image
from a relocated saved game. Sixteen older water images matched exactly.
Ubuntu passed 14 suites. Volumetric underwater shafts remain open.
[Results](evidence/m2-water-caustics-416.json)

Version 0.0.415 adds [water refraction](SHALLOW_WATER.md#refract-the-view-across-the-surface).
AMD forward and NVIDIA deferred passed 56 comparisons against independent
Snell rays and 24 total-internal-reflection checks. A foreground marker
blocked the shifted sample and the shader fell back to the original sightline.
NVIDIA passed FSR Native AA, wave-driven changes between committed ticks,
runtime admission, and a relocated capture. Eleven version 6 water and
control images matched 0.0.414 exactly. Ubuntu passed 14 suites. In the
12-frame 1080p fixture, the shared media pass averaged 0.71 ms on the RTX
4070 Laptop GPU and 6.17 ms on the AMD integrated GPU with refraction
enabled. Game-scale timing remains open.
[Results](evidence/m2-water-refraction-415.json)

Version 0.0.414 adds [transparent water optics](SHALLOW_WATER.md#author-transparent-water)
for local terrain-bound regions. A rising water level submerged a fixed
camera. AMD forward and NVIDIA deferred captures matched 140 independent
RGB sightline comparisons, including exact raw HDR and opaque depth parity.
Fresh save loads and a relocated Windows capture reproduced the submerged
image. NVIDIA also exercised FSR Native AA and a scene with water wave
layers, sky IBL and aerial perspective. The MSAA path retained the opaque
surface. Ubuntu passed 14 suites.
[Results](evidence/m2-water-optics-414.json)

Version 0.0.413 adds [waterline audio](SHALLOW_WATER.md#author-the-waterline-sound-transition)
and guarded point sampling of committed water columns. The native fixture
raised water around a listener, moved the listener to a dry cell and compared
the stereo WAV to an independent filter calculation. Windows and Ubuntu
agreed within 0.000000008 sample amplitude. A fresh-process save restored the
same depth and blend target. A relocated Windows bundle reproduced the
submerged capture with the source project moved aside. Ubuntu passed 13
suites. This checkpoint qualifies captured PCM. Acoustic propagation
through water remains open.
[Results](evidence/m2-water-listener-413.json)

Version 0.0.412 adds opt-in [GPU camera visibility](GPU_VISIBILITY.md) for
rigid indexed world meshes. In the 512-plant fixture, a mixed view kept
257 visible objects and issued five camera draw calls instead of 257.
AMD and NVIDIA passed 16 byte-identical CPU/GPU image comparisons across
forward 4× MSAA, deferred color, and FSR Native AA. The relocated export
matched the direct capture and the observed player and camera state at
tick eight. The NVIDIA default-path profiler trace and eight images
matched 0.0.411. Ubuntu passed 14 suites.
[Results](evidence/m2-gpu-visibility-412.json)

Version 0.0.411 batches [image and buffer transitions](PROFILER.md#vulkan-barriers)
within each Vulkan resource-state commit. All 44 traced AMD and NVIDIA
frames issued two fewer barrier calls than 0.0.410, with identical
memory, image and buffer barrier counts and 16 byte-identical images.
Twenty-four GPU skinning captures and 31 retained cloud-shadow captures
passed, including FSR Native AA and a relocated Native AOT replay.
The Ubuntu cross-built runtime ran on both Windows GPUs. Ubuntu also
passed 13 headless and native suites. [Results](evidence/m2-nvrhi-barrier-batching-411.json)

Version 0.0.410 adds [Vulkan barrier counters](PROFILER.md#vulkan-barriers)
to retired profiler traces. AMD and NVIDIA matched the pass and frame totals
across 44 traced frames. Tracing preserved exact pixels and replay state.
The Windows runtime and desktop bridge cross-built on a separate Ubuntu host,
and the transferred runtime passed both laptop GPU checks. Deferred cloud
shadows and FSR Native AA passed 31 captures, including 22 byte-identical
images from the 0.0.409 comparison. The relocated Native AOT replay passed.
Ubuntu also passed 13 native and headless suites.
[Results](evidence/m2-vulkan-barriers-410.json)

Version 0.0.409 adds [cloud shadows](VOLUMETRIC_CLOUDS.md#shadows-on-world-geometry)
that attenuate direct sunlight. AMD and NVIDIA passed 76 Vulkan captures across
forward and deferred color, 4× MSAA and FSR Native AA. A relocated Native AOT
game matched an independently displaced wind control and reproduced its final
image after a cold load and replay. The four-frame replay baked the map twice.
The Intel Arc compute witness passed synchronization validation and 2,496
reference comparisons. Ubuntu passed 15 suites and the headless fixture.
[Results](evidence/m2-cloud-shadows-409.json)

Version 0.0.408 adds [volumetric clouds](VOLUMETRIC_CLOUDS.md) lit by the
atmospheric sun and moved by saved world time. AMD and NVIDIA passed 90 Vulkan
captures across forward and deferred rendering, 4× MSAA, and FSR Native AA.
The relocated Native AOT game matched an independent wind displacement
control and reproduced its cloud images after cold save restoration and
continuous replay. Warm cloud view integration took 0.04–0.10 ms in the
320 × 180 fixture, excluding the first noise bake. Ubuntu passed 15 suites
and the headless cloud fixture. [Results](evidence/m2-volumetric-clouds-408.json)

Version 0.0.407 renders [aerial perspective](ATMOSPHERE_SKY.md#aerial-perspective)
on opaque surfaces using the sky's atmosphere and committed sun. AMD and NVIDIA
passed 29 captures across forward and deferred color and the 4× MSAA fallback.
Selected HDR values were within 0.00034 per channel of an independent optical
reference. The sky band and captures with haze omitted matched byte for byte.
A relocated Native AOT game replay matched its final capture after five ticks.
Ubuntu passed 15 suites and the headless authoring fixture. The FSR combination
is covered by render-schedule checks. [Results](evidence/m2-aerial-perspective-407.json)

Version 0.0.406 adds an opt-in [atmospheric sky](ATMOSPHERE_SKY.md) that
renders daylight, sunset and twilight using the authored or gameplay-driven
sun. AMD and NVIDIA passed 88 Vulkan captures across forward 1× and 4× MSAA
and deferred 1×. Selected sky pixels were within one sRGB step of an
independent reference. A relocated Native AOT replay updated the sky view
four times and computed its density table once. Ubuntu passed 15 suites
and the exact save-restoration fixture. An independent Intel Arc compute
readback passed repeatability and physical-boundary checks. A grazing probe
at 2 km missed its stricter radiance and display-error limits.
[Results](evidence/m2-atmosphere-sky-406.json)

Version 0.0.405 adds [gameplay-driven solar lighting](WEATHER_CYCLE.md#drive-the-sun-and-sky).
The same clock can drive rain and the visible sun, sky and ambient light.
The fixture checks rollback, exact saves and fresh-process continuation with
CoreCLR and Native AOT. Relocated Windows builds verified the sky in forward
and deferred Vulkan on AMD and NVIDIA. One continuous NVIDIA replay reused
a single sky-lighting bake through the transition and a swapchain resize.
Both GPUs preserved local screen-space reflection response at night.
Another 150 reference captures matched 0.0.404 byte for byte. Ubuntu passed
17 suites.
[Results](evidence/m2-solar-lighting-405.json)

Version 0.0.404 trims [shadow index ranges](SHADOWS.md#shadow-geometry-culling)
for large rigid meshes. A native fixture submitted 1,024 of 4,096 shadow
triangles in the same draw and matched the full image in forward and deferred
rendering on AMD and NVIDIA. Another 162 captures matched 0.0.403. Portable
bounds and batch checks passed on Windows and Ubuntu. Ubuntu passed 16 suites.
[Results](evidence/m2-shadow-index-culling-404.json)

Version 0.0.403 builds [ordered shadow batches](DRAW_INSTANCING.md#eligibility-and-ownership)
directly from each caster's view mask. The [profiler](PROFILER.md#shadow-views)
reports the clear, layer GPU timings, submitted work and light indices on
retirement. AMD and NVIDIA observed 176 layer samples across 44 frames and
checked exact images and state with tracing on and off. Another 162 captures
matched 0.0.402. Portable planner checks passed on Windows and Ubuntu. Ubuntu
passed 15 headless suites.
[Results](evidence/m2-shadow-view-profiling-403.json)

Version 0.0.402 batches [imported mesh and texture uploads](FRAME_PERFORMANCE.md#imported-asset-uploads)
before frame recording. AMD and NVIDIA reproduced 114 reference captures
across editor asset replacement, forward MSAA and deferred FSR Quality.
Another 48 native captures exercised skinned geometry, normal maps and
shadow-only draws in both lighting paths. Ubuntu passed 13 headless suites.
[Results](evidence/m2-scene-asset-uploads-402.json)

Version 0.0.401 compiles [scene asset caching, clustered lighting and the
procedural sky](BUILD.md#world-service-and-schema-compilation) in separate
modules. AMD and NVIDIA matched 182 captures against 0.0.400 across editor
mesh and texture replacement, deferred light assignment, forward 1× and 4×
MSAA, and deferred FSR Quality. Separate native fixtures exercised environment
lighting, viewmodel composition and presentation during resize with one and
two frame slots. Ubuntu passed 16 headless suites.
[Results](evidence/m2-source-ownership-401.json)

Version 0.0.400 adds [authored automatic exposure](HDR_COMPOSITION.md#adapt-exposure-between-dark-and-bright-areas).
The GPU meters world radiance, adapts within authored bounds, and reports its
measured state in captures. AMD and NVIDIA passed 148 Vulkan captures across
eight configurations, including 1× and 4× MSAA, FSR Native AA and Quality,
and two outstanding submissions. Disabled output shader binaries and manual
capture pairs matched byte for byte. Ubuntu passed 18 suites.
[Results](evidence/m2-auto-exposure-400.json)

Version 0.0.399 shows initially wet [terrain-bound regions](SHALLOW_WATER.md#author-a-terrain-bound-region)
in authored views and captures. Four Windows Vulkan captures matched independent
wet and dry footprint and depth checks on AMD and NVIDIA. The Windows desktop
bridge picked the terrain through the water. Native session tests covered
snapshot reuse, preview, undo, and redo. Ubuntu passed 19 suites.
[Results](evidence/m2-authored-water-399.json)

Version 0.0.398 exports [project graphics defaults](PROJECTS.md#set-the-exported-games-graphics-defaults).
The Creator and CLI update graphics and splash settings in one guarded write.
Eight Windows Vulkan launches on AMD and NVIDIA covered the relocated launcher,
explicit overrides, and automatic one-sample rendering for textured sprites.
The launcher without graphics flags matched explicit deferred lighting and
FSR Quality settings pixel for pixel. Every replay matched its headless save.
Windows Creator automation verified both invalid combinations, persistence,
and cancellation. Ubuntu passed 14 suites, and Windows passed 25 project checks.
[Results](evidence/m2-project-startup-render-398.json)

Version 0.0.397 compiles [authored scene assembly, Vulkan presentation and GPU
timing, and deferred lighting](BUILD.md#world-service-and-schema-compilation)
in separate modules. Ubuntu passed 21 native and contract suites. The Windows
fixtures matched 112 capture files against 0.0.396 across AMD and NVIDIA,
including one- and two-slot presentation with resize and deferred rendering
with FSR. Six relocated replays matched their respective headless saves.
[Results](evidence/m2-source-ownership-397.json)

Version 0.0.396 renders [textured world sprites with FSR](RECONSTRUCTION.md#textured-world-sprites).
The renderer sends depth-tested sprite coverage as reactivity and keeps the
fog and reflection composition mask separate. Ubuntu passed 15 suites. AMD
and NVIDIA passed 116 hosted captures and 56 authored or relocated captures.
Six relocated replays reproduced headless save bytes with live particles.
Four legacy forward sprite captures matched 0.0.395 exactly.
[Results](evidence/m2-temporal-sprites-396.json)

Version 0.0.395 adds [standalone FSR selection and world composition](RECONSTRUCTION.md#world-lighting-composition).
FSR consumes height fog and deferred screen reflections with an explicit
composition mask. Discovery revision 203 describes the combination. Ubuntu
passed 13 suites. AMD and NVIDIA verified the SDK mask through 64 hosted
captures and the authored effects through 36 captures. Six relocated Windows
replays matched their headless Native AOT save bytes. Textured particle sprites
still use the path with reconstruction disabled. [Results](evidence/m2-composed-reconstruction-395.json)

Version 0.0.394 compiles [profile handling, spatial queries, and Vulkan scene
output](BUILD.md#world-service-and-schema-compilation) in separate units.
Ubuntu passed 25 suites. Ubuntu and Windows each matched 116 accepted and
rejected RPC replies against 0.0.393, including stored profiles after reopening.
AMD and NVIDIA matched 93 Vulkan images and 228 probe rows across grading,
bloom, FSR, FXAA and hosted resize tests. All 56 shader binaries matched.
[Results](evidence/m2-source-ownership-394.json)

Version 0.0.393 adds [optional FXAA](DEFERRED_RENDERING.md#single-sample-antialiasing)
for single-sample color. The display filter runs after tone mapping and
before UI composition. Ubuntu passed 12 suites. Sixteen relocated Windows
launches across AMD and NVIDIA compared forward, deferred and FXAA, with
identical save bytes within each fixture. FXAA blended diagonal edge pixels
while reproducing the authored HUD and nine pre-filter probes exactly on each
adapter. The NVIDIA hosted test reproduced fresh captures after resize and
submission with one and two frame slots. [Results](evidence/m2-post-aa-393.json)

Version 0.0.392 exposes [standalone lighting selection](DEFERRED_RENDERING.md#select-the-path)
through `game run`. Deferred launch supplies one world sample, including when
the preference profile requests four. Seven Ubuntu suites and seven CLI
admission cases passed. On AMD and NVIDIA, five relocated Windows replay
launches per adapter reproduced the headless Native AOT save byte for byte.
The forward captures matched and the three deferred selections reproduced
the same reflected pixels. [Results](evidence/m2-standalone-lighting-392.json)

Version 0.0.391 compiles [transaction staging and Vulkan skinning](BUILD.md#world-service-and-schema-compilation)
separately. Ubuntu passed 19 focused suites. Before and after builds on Ubuntu
and Windows matched 21 transaction replies and the primary and previous
world files across a fresh process. Windows matched 24 Vulkan images in
forward 4× MSAA on AMD and deferred on NVIDIA. The NVIDIA hosted fixture
also passed 80 motion captures with one and two frame slots.
[Results](evidence/m2-source-ownership-391.json)

Version 0.0.390 adds [directional wave layers](SHALLOW_WATER.md#author-directional-wave-layers)
for simulated water. Up to four waves contribute to the shading normal and
use the same committed tick as the hydraulic state. Ubuntu and relocated
Windows games reproduced exact checkpoint continuation. AMD and NVIDIA
verified forward and deferred captures against independent normal samples.
World geometry and collision follow the hydraulic surface.
[Results](evidence/m2-water-wave-layers-390.json)

Version 0.0.389 compiles [asset discovery](BUILD.md#world-service-and-schema-compilation)
separately. Ubuntu reproduced the complete 1,734-case native discovery
transcript and passed nine focused suites. Windows matched all 29 discovery
replies and reproduced the cooked rotation and translation fixtures.
[Results](evidence/m2-asset-schema-389.json)

Version 0.0.388 lets `asset.animation.author` add [joint-local translation
keys](ANIMATION_ASSETS.md#author-local-translation) alongside a joint's
rotation keys. It appends new takes to a derived model and returns the
content hash and clip indices. Direct pose sampling and native playback
use the composed local transform. Ubuntu and Windows produced the same
derived package and reproduced the native ground contact and save continuation.
Both Windows adapters reproduced the restored Vulkan capture exactly.
[Results](evidence/m2-authored-translation-388.json)

Version 0.0.387 adds [yaw steering](../packages/ai/README.md#yaw-steering) to
the optional C# AI package. The fixture checks the commanded speed and
acceleration independently of the resulting native rotation. Ubuntu and
Windows CoreCLR and Windows Native AOT reproduced late-tick rollback and
40 selected fresh-process continuation ticks with byte-identical saves.
[Results](evidence/m2-yaw-steering-387.json)

Version 0.0.386 compiles [asset inspection and Vulkan shadow
resources](BUILD.md#world-service-and-schema-compilation) in separate units.
The world session owns revision checks. The Vulkan context owns frame
scheduling, submission and retirement. Fifteen Ubuntu suites passed. Windows
matched 49 accepted and rejected asset request and reply pairs and 196 Vulkan
shadow captures across AMD and NVIDIA, with identical forward and deferred
results against the reference on each device. Hosted tests passed 100
additional captures with masked apertures, moving casters and in-context
shadow array replacement.
[Results](evidence/m2-source-ownership-386.json)

Version 0.0.385 adds [melee contact](MELEE_CONTACT.md) to the optional C# FPS
package. Compiled fixtures against 0.0.384 verified first contact, cover,
misses, overlap, rollback and exact save continuation on Ubuntu CoreCLR,
Windows CoreCLR and Windows Native AOT. The helper covers piecewise-linear
blade motion against the native query scene. [Results](evidence/m2-melee-contact-385.json)

Version 0.0.384 compiles [frozen world packaging, regional asset checks and
GTAO](BUILD.md#world-service-and-schema-compilation) in separate units.
Twenty-two Ubuntu simulation suites and nine authoring-only suites passed.
Windows reproduced 23 frozen
content files, all 55 shader binaries, and 48 Vulkan images with 2,468
sampled rows exactly. Hosted resize and rendering with GTAO and FSR 3 passed
eight mode and frame-slot combinations on both AMD and NVIDIA.
[Results](evidence/m2-source-ownership-384.json)

Version 0.0.383 adds opt-in [contact-preserving checkpoints](RUNTIME.md#contact-preserving-checkpoints)
for rigid bodies and rigid-body characters. The same-build Ubuntu and Windows
slope tests reproduced 46 consecutive tick observations and byte-identical
warm and cold saves with the profile enabled. Both refused corrupted checkpoints
without changing the live session. Windows also resumed a retained 0.0.382
logical save and checked the profile through draft composition and standalone export.
[Results](evidence/m2-physics-checkpoint-383.json)

Version 0.0.382 adds the optional [branching dialogue package](../packages/dialogue/README.md)
for compiled C# gameplay. It evaluates authored node and choice IDs with
tick delays, revision guards, and scalar state suitable for native saves.
The native fixture checks both branches, callback rollback, restored subtitles
and save continuation on Ubuntu CoreCLR, Windows CoreCLR and Windows Native AOT.
[Results](evidence/m2-dialogue-382.json)

Version 0.0.381 compiles [runtime scene construction, capture handling, screen
UI, sky lighting and render scheduling](BUILD.md#world-service-and-schema-compilation)
in separate units. Twenty Ubuntu suites passed. On AMD and NVIDIA, 85 Windows
Vulkan captures matched the 0.0.380 baseline byte-for-byte across environment
lighting, game UI, skinned asset previews and hosted overlays. The legacy
editor's push-constant repair passed 75 scripted actions on each adapter.
The Windows player comparison exercised cooperative presentation and replay.
[Results](evidence/m2-source-ownership-381.json)

Version 0.0.380 adds the optional [focused interaction package](../packages/interaction/README.md).
Compiled C# gameplay can check the current camera ray against a bounded target
set while excluding the player collider. Windows CoreCLR and Native AOT and
Ubuntu CoreCLR exercised blockers, reach, same-tick camera look and Use,
failed tick rollback and save continuation in fresh processes.
[Results](evidence/m2-focused-use-380.json)

Version 0.0.379 runs [compactable snow and shallow water](TERRAIN.md#compact-snow-on-cooked-tiles)
in one world on separate terrain entities. Touching footprints are supported.
Positive XZ overlap is rejected before publishing the edit. Linux and Windows
checked authoring, history and cold saves. Windows also checked runtime
feature guards and relocated export. On AMD and NVIDIA, 24 Vulkan captures
and 192 probes checked
rising water, snow depth and shadow changes with forward and deferred
lighting. Cold restoration reproduced the captured pixels and saved state.
[Results](evidence/m2-snow-water-379.json)

Version 0.0.378 separates [model assets and renderer resources](BUILD.md#world-service-and-schema-compilation)
into their own compilation units. The split moved model intake, animation
cooking, post-effect asset storage, first-person GPU resources, bloom and
project post-effect passes. On AMD and NVIDIA, 86 viewmodel captures and
their selected renderer observations matched 0.0.377 exactly. Another 32
post-processing images and 128 probes matched. Fifteen Linux simulation
suites, seven Linux authoring suites and the native Windows model import and
compiled post-effect contracts passed.
[Results](evidence/m2-source-ownership-378.json)

Version 0.0.377 adds authored [height fog](HEIGHT_FOG.md) with ambient light
and up to two shadowed spotlights. Fifty-six relocated Windows captures and
292 depth and color probes checked forward and deferred rendering on AMD and
NVIDIA. Diagnostic, reconstruction and forward 4× MSAA fallback images match
the corresponding runs with fog omitted. Four additional captures checked
reflection transmittance at seven probe sites per adapter. Thirty-two retained
images and 128 probes matched 0.0.376 exactly. A focused Linux contract checked
authoring, frozen state and local spotlight reference remapping. Exports rejected
runtime descriptors with a missing or disabled fog feature flag.
[Results](evidence/m2-height-fog-377.json)

Version 0.0.376 adds [foliage motion](FOLIAGE_SCATTER.md#bend-foliage-with-wind-and-character-proximity)
from a world-space wind wave and an authored character controller. The
runtime reports the same bend sampled by the forward and deferred vertex
paths. Forty relocated Windows captures checked anchored roots, moving
silhouettes and shadows, and exact cold save and image continuation on AMD
and NVIDIA. Twenty-four separate captures checked signed motion on both
axes and valid zero motion when a bent pose repeats. Thirty-two control
images and 128 probes matched 0.0.375. Seventeen Linux simulation suites,
the focused foliage contract and six authoring-only suites passed. The
authoring run verified the corrected MCP profile-tool fixture on a large
debug build. [Results](evidence/m2-foliage-motion-376.json)

Version 0.0.375 puts world discovery, presentation-report serialization and
shared Vulkan instance ownership in their own [compilation units](BUILD.md#world-service-and-schema-compilation).
Fifteen Linux headless suites passed, including scoped discovery, authoring
conformance and player-service contracts. Thirty-two retained Windows images
and 128 product probes matched 0.0.374 exactly on the tested forward and
deferred paths. Interleaved Vulkan contexts passed resize, teardown and
recreation on AMD and NVIDIA. Final images with one and two frame slots
matched newly created contexts byte for byte on each adapter.

[Authored screen-space reflections](DEFERRED_RENDERING.md#screen-space-reflections)
use a separate scene-linear image on single-sample deferred Vulkan. Two
validated Windows adapters passed 22 relocated captures with 154 product
samples. Warm and cool reflection samples matched an independent ray
and radiance calculation. Zero strength, short-distance misses and
forward, diagnostic and FSR Native AA fallbacks matched their controls
exactly. [Results](evidence/m2-source-ownership-reflections-375.json)

Version 0.0.374 adds [authored water ripples](SHALLOW_WATER.md#author-surface-ripples)
with direction, slope, wavelength and period. The water tick determines the
shading phase. Windows Vulkan checked 95 relocated captures and 460 sampled
pixels across AMD and NVIDIA, forward and deferred lighting, and FSR Native AA
on NVIDIA. Each route verified exact cold continuation and byte-identical
legacy and zero-slope images. The water solver and terrain collision matched
across profiles. Thirty-two ordinary scene captures matched 0.0.373 byte for
byte. Fourteen selected Linux suites passed. [Results](evidence/m2-water-ripples-374.json)

Version 0.0.373 moves [runtime command decoding](BUILD.md#world-service-and-schema-compilation)
and [Vulkan capture readback](SCENE_CAPTURE.md) into separate compilation
units. Nine native Linux suites passed. Windows Vulkan captures matched
0.0.372 byte for byte across 86 BMPs and returned identical values for 256
scene product probes. A separate AMD run presented 96 frames with FSR
history probes. [Results](evidence/m2-source-ownership-373.json)

Version 0.0.372 adds an [authored RGB grade](PROJECT_POST_EFFECTS.md#grade-exposed-scene-color)
between exposure and tone mapping. Windows Vulkan qualification produced 86
images across AMD and NVIDIA, including forward, deferred, 4× MSAA, FSR
Native AA and Quality, HUD, diagnostics, and two relocated standalone runs.
The controlled grade images matched an independent reference within one
8-bit RGB step. Omitted and zero-strength grades matched the retained
0.0.371 captures byte for byte. The headless authoring suite refused 18
malformed grades without changing the authored world. [Results](evidence/m2-output-grade-372.json)

Version 0.0.371 moves [authored document validation and the SDL player loop](BUILD.md#world-service-and-schema-compilation)
into separate compilation units. Twelve reference image pairs from a native
Windows replay match 0.0.370 pixel for pixel across both tested adapters and
lighting paths. Cooperative presentation checks passed on both adapters. The
foreground fixture could not acquire an interactive tick in either run.

[Rigid-mesh LOD](MESH_LOD.md) selects authored detail tiers for camera and
shadow draws. Windows Vulkan checks cover selection, collision and relocated
exports on both adapters and both lighting paths. Authored
[navigation obstacles](NAVIGATION.md) can change a route when a static or
kinematic blocker occupies the baked mesh. A fresh native owner reproduces the
saved door poses and route choices. [Audio buses](AUDIO_EVENTS.md#route-emitters-through-named-buses)
group fixed gains for captures and continuous playback. Exact PCM checks cover
zero-gain routes and fresh-process save continuation.

The [weather clock](SURFACE_WETNESS.md) drives [rain emitters](PARTICLES.md)
and [water catchments](SHALLOW_WATER.md) alongside surface wetness. A single
late failure preserves the complete save across all three consumers. Windows
checks cover relocated content and separately exercised compiled weather
consumers. The [planted-foot profile](FOOT_PLANTING.md) can retain its anchor
through more of the early rise before the original lift threshold. Its native
fixture checks fixed limb lengths, one contact query per held tick, and exact
cold-save continuation.

The [Inspector](DESKTOP_EDITOR.md) gains Back, Forward and ancestor selection.
The creator can [keep an already tested build](PROJECT_RECOVERY.md) after
reopening the project. The matching Windows CLI qualifies guarded retention
and recovery with the exact verified bundle. The default Linux SDK is now .NET
10.0.404. Twenty-five selected Linux suites, the desktop selection model and
the locked Windows desktop package build passed. [Results](evidence/m2-parallel-engine-371.json)

Version 0.0.370 adds [shelter-aware surface wetness](SURFACE_WETNESS.md). An
exposed plate takes on rain while a sheltered plate stays dry. A wet prop
keeps its film when it moves indoors and dries on subsequent game-clock steps.
The CLI and compiled gameplay share a saved clock and film. Linux CoreCLR,
Linux Native AOT and a relocated Windows Native AOT game match all ten
selected observations and reproduce saves within each run. Forty-eight
relocated Windows Vulkan captures check tint, roughness and collision in both
lighting paths across AMD and NVIDIA. Eight continuous FSR sequences check
local material changes without resetting the established view history. Each
authored receiver uses one exposure point and one film value across its draw.
[Results](evidence/m2-surface-wetness-370.json)

Version 0.0.369 adds [asymmetric boot impressions](TERRAIN.md#shape-the-sole)
with a wider toe and the heading captured at plant acquisition. Four Linux
pose orientations passed an independent terrain and collision comparison.
An imported walk at 1× on a fitted kinematic path left three impressions
through a quarter turn and stop. Fresh restoration reproduced all 94
remaining ticks and the final save. The late lift fade reached 96 mm of
sole-to-target separation on this path. Thirty-six relocated Vulkan captures
verify shape, depth, normals and save continuation in controlled poses on AMD
and NVIDIA with forward and deferred rendering. The retained circular save
from 0.0.368 still restores and reaches its original final bytes.
[Results](evidence/m2-snow-sole-shape-369.json)

Version 0.0.368 supports [automatic snow impressions from a planted foot lift](TERRAIN.md#leave-depressions-with-planted-feet).
An eligible footprint can proceed while an older one would disturb another
held foot. The overlap fixture verifies zero mesh rebuilds during the
blocked ticks. Saves preserve held contacts and ready footprints, including
ready footprints from a removed rig. Twenty-eight relocated Windows Vulkan
captures cover both terrain and the imported actor on AMD and NVIDIA in
forward and deferred rendering. Fresh processes reproduce their saves and
matching captures. The geometry in this fixture uses circular impressions
on two cooked tiles. [Results](evidence/m2-snow-foot-release-368.json)

Version 0.0.367 supports [physical snow compaction](TERRAIN.md#compact-snow-on-cooked-tiles)
across two neighboring cooked terrain tiles. Guarded stamps update the render
mesh and Jolt collision together, preserve held foot contacts, and restore
the same depression from a save. Twenty captures from relocated Windows
games verify depth and normals. Sixteen separate captures confirm that
compaction changes real shadows across the seam. Forward and deferred Vulkan
passed on AMD and NVIDIA, with 56 additional FSR Native AA and Quality frames
checking motion from the last accepted geometry and zero added device-idle
waits. In an isolated Windows CPU probe, geometry and collision rebuilds
measured p95 of 0.84 ms for one tile and 2.07 ms for two tiles.
[Results](evidence/m2-snow-compaction-367.json)

Version 0.0.366 adds [shading relief](SURFACE_MARKS.md#give-a-print-shading-relief)
to footprints and explicit surface marks. Grazing lights reveal the relief
on a moving masked pad and an analytic cooked slope. The 32 relocated Windows
captures repeat across fresh processes on AMD and NVIDIA in forward and
deferred Vulkan. Sixteen zero-relief controls match 0.0.365. Another 96 frames
verify relief-only changes in FSR Native AA and Quality. At 256 marks, paired
median opaque GPU time increased by 0.007–0.187 ms in a synthetic, single-slot
1080p workload. The relief changes the material normal and the samples
preserve collision, depth and geometric motion. [Results](evidence/m2-surface-mark-relief-366.json)

Version 0.0.365 lets [authored ground receive footprints](SURFACE_MARKS.md#place-footprints-from-planted-feet)
from the solved contact of an imported character. Controlled Knight poses
left two prints on a moving support and two on cooked sloped terrain. Plain
ground and out-of-tolerance soles left no marks. Fresh processes replayed
the plant and expiry sequence to identical save bytes. Relocated Windows
builds reproduced 16 captures before and after expiry on AMD and NVIDIA,
using forward and deferred Vulkan at one sample with reconstruction disabled.
The prints affect color and roughness. [Results](evidence/m2-planted-footprints-365.json)

Version 0.0.364 gives [temporary surface marks](SURFACE_MARKS.md#expire-and-recycle-marks)
fixed-tick deadlines and an optional overflow policy that protects permanent
marks. Linux CoreCLR and Native AOT each processed 600 temporary placements
on cooked terrain over 900 ticks. Of those marks, 510 were recycled and 90
expired. The permanent mark survived and fresh processes reproduced the
final save bytes. Relocated Windows builds produced 24 matching warm and
cold captures across AMD and NVIDIA in forward and deferred Vulkan, using
one sample with reconstruction disabled. [Results](evidence/m2-timed-surface-marks-364.json)

Version 0.0.363 feeds [receiver-local surface mark changes into FSR history](RECONSTRUCTION.md#coordinates-history-and-composition)
for one accepted submission while preserving geometric motion. A continuous
fixture passed 96 frames and 40 mark changes on AMD and NVIDIA in forward
and deferred Vulkan with Native AA and Quality. It verifies the receiver's
signal on mark birth, edit, and removal, and checks stable marks, neighboring
geometry, and sky. All 16 single-sample textured control captures match 0.0.362.
[Results](evidence/m2-surface-mark-reactivity-363.json)

Version 0.0.362 adds [textured surface mark profiles](SURFACE_MARKS.md#author-a-mask-profile)
for runtime requests and C# gameplay. The standalone fixture packages two
cooked masks for three profiles and checks asymmetric coverage and filtering
after receiver rotation. Sixteen captures on AMD and NVIDIA match the independent
display calculation at all 224 sampled pixels. Fresh processes reproduce the
frames and save bytes. Sixteen analytic control captures match 0.0.361.
Linux CoreCLR and Native AOT preserve the original mask through profile
reassignment and reject a mismatched saved digest. The Vulkan fixture uses
one sample with reconstruction disabled in forward and deferred rendering.
[Results](evidence/m2-textured-surface-marks-362.json)

Version 0.0.361 lets [runtime callers and C# gameplay align surface marks](SURFACE_MARKS.md)
to travel along the contact plane. Linux CoreCLR and Native AOT preserve
the saved mark frame through a receiver turn and removal of the source.
The new runtime continued a retained 0.0.360 save to identical final bytes.
Relocated Windows games reproduced the original captures and saves in fresh
processes on AMD and NVIDIA, using forward and deferred Vulkan at one sample
with reconstruction disabled. The fixture checks both sides of the ellipse
boundary against an independent lighting calculation.
[Results](evidence/m2-directional-surface-marks-361.json)

Version 0.0.360 lets [C# gameplay place surface marks](SURFACE_MARKS.md#place-marks-from-gameplay)
using world rays or the final pose of a moved or newly spawned source.
The Linux fixture accepts 15 caller placements plus one gameplay placement.
A seventeenth placement rolls back the batch, preserving the previous
save bytes and particle state. CoreCLR and Native AOT match through fresh
save continuation. Relocated Windows Native AOT games reproduce checkpoint
and final captures and save bytes on AMD and NVIDIA. The graphics fixture
uses rigid opaque receivers and single-sample forward Vulkan.
[Results](evidence/m2-compiled-surface-marks-360.json)

Version 0.0.359 supports [persistent surface marks](SURFACE_MARKS.md) through
guarded runtime steps. A mark follows its rigid opaque receiver and changes
its base color and roughness before lighting. The Linux fixture verifies
placement on cooked terrain, retirement after despawn, and byte-identical
save continuation. Relocated Windows fixtures check ordered overlap,
roughness response, edge falloff, and a nearby unmarked object in forward
and deferred Vulkan on AMD and NVIDIA. Fresh processes reproduce captured
frames and save bytes on each route. The graphics fixture uses one sample
with reconstruction disabled.
[Results](evidence/m2-persistent-surface-marks-359.json)

Version 0.0.358 lets [C# gameplay trigger scene particles](PARTICLES.md#trigger-a-burst-from-gameplay).
The compiled fixture emits sparks from a press after its final translation
and rotation, and from a template emitter moved on its first tick. CoreCLR
and Native AOT pass the same Linux scenario. Seven rejected batches preserve
the previous save bytes, including a batch that fails after its first tick.
Replaying a successful request leaves the particle counts unchanged. Two
relocated Windows Native AOT games reproduce their checkpoint and final
captures and saves across fresh processes on AMD and NVIDIA. The scene
covers bounded rigid emitters and single-sample Vulkan.
[Results](evidence/m2-gameplay-particle-bursts-358.json)

Version 0.0.357 adds [size and opacity curves and sprite sheets](PARTICLES.md#animate-size-opacity-and-the-sprite-sheet).
Particle observations show the sampled size, opacity, frame, and texel rectangle
at a completed tick. The Windows fixture checked 400 pixel positions in 40
standalone captures across forward and deferred rendering on AMD integrated
graphics and an RTX 4070 Laptop GPU. Fresh processes reproduced the frames
and continued saves byte for byte. The headless fixture verified that particles
from a removed template emitter keep animating through save restoration and
expiry. The sprite pass requires one world sample with reconstruction disabled.
[Results](evidence/m2-sprite-lifetimes-357.json)

Version 0.0.356 adds [textured particle sprites](PARTICLES.md#add-a-translucent-sprite)
with per-emitter opacity and soft depth fade. A relocated Windows fixture
checked ten analytic HDR samples in forward and deferred rendering on AMD
integrated graphics and an RTX 4070 Laptop GPU. The samples cover depth
order, equal-depth particle IDs, hard occlusion, soft fade and filtering
across a transparent texel. A fresh process reproduced the live image and
the complete continued save. The sprite pass currently requires one world
sample with reconstruction disabled. The fixture measures image and state
correctness in a small scene.
[Results](evidence/m2-textured-particle-sprites-356.json)

Version 0.0.355 streams [changing water geometry](SHALLOW_WATER.md) through
the Vulkan buffers shared with scene particles. A relocated game replay
opened a sluice and spawned a spark on the same input edge. It verified
water depth and particle position and continued both from a fresh process
with byte-identical saves. Each GPU kept its closed-gate device idle-wait
count through the open-gate replay. Compared with the 0.0.353 captures, only
the 342 pixels covered by the new spark changed in the open-gate frame.
The fixture checks small-scene rendering and retirement behavior.
[Results](evidence/m2-shared-water-particle-stream-355.json)

Version 0.0.354 adds [scene particles](PARTICLES.md) with independently
authored spawn and simulation spaces, seeded ranges, named bursts and
tick-guarded observations. The fixture verified moving emitters, same-tick
attachments, capacity rollback and detached particles that keep moving
after source removal. Fresh processes reproduced the original final and
drained saves byte for byte. Relocated Windows builds passed five
independent gameplay assertions and cold save continuation with the source
project absent. Captures on AMD integrated graphics and an RTX 4070 Laptop
GPU verified the predicted centers at birth and after seven ticks. The
changing opaque billboards used frame-owned buffers with the same device
idle-wait counts as the empty particle frame on each GPU. General VFX
graphs, translucent effects and game-scale frame costs remain further work.
[Results](evidence/m2-scene-particles-354.json)

Version 0.0.353 adds a [terrain-bound water region](SHALLOW_WATER.md) with
metered sources, drains, sills and gates controlled by named inputs. The
eight-cell fixture checked mass conservation, stale terrain refusal and
rollback when a second tick exceeded the depth limit. A relocated standalone
game verified the downstream probe dry at tick 3 and about 0.201 m deep at
tick 14. Both Windows GPUs captured the corresponding cell surface. A fresh
standalone process loaded a tick-4 checkpoint and produced a byte-identical
tick-16 save. The cell-based opaque surface provides a simple view of the
simulation. Large water, buoyancy and optical effects remain further work.
[Results](evidence/m2-terrain-water-353.json)

Version 0.0.352 adds [terrain-aware foliage placement](FOLIAGE_SCATTER.md)
through the world service and MCP. Plans report reasons for skipped cells and
return paged, pinned placements for ordinary scene transactions. The native
fixture checked 17 placements across two slopes, contact against Jolt and exact
model dependency closure. Windows standalone replay on AMD and NVIDIA rendered
all 17 marker instances and matched their projected centers with the original
source project absent. The fixture exercises static meshes and a small scene.
Wind and vegetation-scale rendering remain further work. The
[terrain navigation fixture](NAVIGATION.md#verify-a-terrain-route-after-editing-a-slope)
checked Recast routes and Jolt ray hits across two tiles. Changing the slope
invalidated the bound route package. Rebaking restored the route, and bundle
inspection verified the relocated export with the replacement package.
[Results](evidence/m2-foliage-authoring-352.json)

Version 0.0.351 adds [terrain authoring](TERRAIN.md) through the world service
and MCP. A reviewed heightfield cooks to immutable model tiles shared by static
render meshes and Jolt mesh colliders. A two-tile fixture hit both interiors and
the seam at the expected heights. Fresh-process save continuation reproduced
the complete warm save payload and all three terrain ray hits. Windows Vulkan
captures on AMD and NVIDIA matched the projected surface, including depth
witnesses near the seam. Both devices replayed the relocated standalone bundle
with the original project unavailable. Terrain streaming, automatic LOD and
deformation are separate work.
[Results](evidence/m2-terrain-authoring-351.json)

Version 0.0.350 imports a pinned [project post effect](PROJECT_POST_EFFECTS.md)
as a world asset and includes that artifact in standalone exports. The native
renderer validates its SPIR-V before creating the shader module. The effect
reads resolved scene-linear radiance before bloom and exposure. Windows Vulkan
captures on AMD integrated graphics and an RTX 4070 Laptop GPU matched the
sample's analytic vignette and bloom reference within one sRGB code value at
1× and 4× MSAA. Removing the effect restored the exact baseline BMPs. HUD
witnesses remained unchanged, and both GPUs rendered a one-tick replay from
relocated exports with the original project paths unavailable. Separate bloom
captures checked visible halos and exposure. FSR and viewmodel ordering have
schedule tests. GPU image qualification covers the forward fixture.
[Results](evidence/m2-project-post-effect-350.json)

Version 0.0.349 adds native [terrain tiles](TERRAIN.md), [foliage scattering](FOLIAGE_SCATTER.md),
[CPU particles](PARTICLES.md), and a [localized water grid](SHALLOW_WATER.md).
These APIs cover terrain seams and sampling, stable CPU placements, fixed-tick
emission, and bounded water flow and snapshots. Terrain authoring and rendering
were integrated in 0.0.351, followed by static foliage placement in 0.0.352,
local water regions in 0.0.353 and authored scene particles in 0.0.354.

The [weather package](WEATHER_CYCLE.md) adds solar and seasonal state, storms,
lightning, and rainfall queries. Games own its clock and the visible effects.
A compiled [behavior tree](../packages/ai/BEHAVIOR_TREE.md) followed native
line-of-sight changes and reproduced the full save after loading in a fresh
process. The [FPS traversal package](FPS_TRAVERSAL.md) tested mantle and vault
on a kinematic actor through Native AOT. It matched 19 ticks after a fresh load
and stopped when a moving collider interrupted the path.

Linux fixtures cover [early acoustic reflections](EARLY_REFLECTIONS.md),
[passive joint damping](PHYSICAL_RIGS.md), [keyboard chords](INPUT_ACTIONS.md),
[game UI focus](GAME_UI.md), and [draft change inspection](PROJECT_RECOVERY.md).
The live Windows creator still assigns scene-only worker tasks. At 0.0.349,
[HDR bloom](BLOOM.md) passed shader, render-schedule, and Windows-target syntax
checks. The [project post-effect compiler](PROJECT_POST_EFFECTS.md) produced
identical pinned vignette artifacts after relocation on Linux and rejected stale
source. The subsequent 0.0.350 checkpoint covers native capture and export.
[Results](evidence/m2-parallel-engine-349.json)

Version 0.0.348 adds [guarded C# source edits in worker drafts](MCP.md#edit-compiled-gameplay-in-a-draft).
On Linux, a scripted test used one worker to change two C# files and a
separate worker to author the collider that the new gameplay uses. The test
selected both contributions by hash and published the integrated C# to Native AOT.
Fresh native owners loaded the relocated candidates with the original
project paths unavailable. The combined candidate passed three gameplay
groups, including two Use presses that awarded three credits each. The
code-only control passed one group. The headless Linux runtime was rejected
for standalone export by the existing renderer requirement. Desktop worker
assignment still uses the scene scope.
[Results](evidence/m2-draft-gameplay-source-348.json)

Version 0.0.347 opens Codex creator chats and specialist reviews without a
local shell by default. The creator can opt in to shell access for an
individual chat. Scene delegation requires a shell-free connection. Linux
protocol tests covered scope rejection, reconnect and solo opt-in. The
pinned Codex client used a local scripted model and a retained Linux native
host to commit a lead edit and inspect it in a scoped review. Both threads
rejected direct shell and file patch requests. The review also rejected a
native scene write. The Windows desktop cross-build passed. Windows
interactive behavior for this change remains to be verified.
[Results](evidence/m2-creator-shell-default-347.json)

Version 0.0.346 [queues scene work above five active tasks](AGENT_CLIENTS.md#delegate-scene-work-from-codex)
per creator workspace. The packaged test checked exact assignment retry,
cancelling before a provider launches, promotion after releasing a slot,
manual work sharing the same limit, and cancellation on workspace close.
Reopening after forced termination kept the queued task as interrupted
without starting it.
In the signed-in Windows test, GPT-6.2 Sol assigned ten independent edits.
The first sample showed five active native draft owners and five queued
tasks. All ten finished. The lead fixed the missing group. The creator
approved the repaired build, then played it after reopening. The relocated
game passed all eleven checks with the original project unavailable and all
54 bundle files unchanged. The Windows sandbox log recorded no setup
activity during this scene fixture.
[Results](evidence/m2-windows-worker-queue-346.json)

Version 0.0.345 [releases completed scene worker connections](AGENT_CLIENTS.md#delegate-scene-work-from-codex).
In the signed-in Windows test, all ten worker processes had exited before
the lead started combined verification. The sampled lead and worker
processes used about 403 MiB of private memory during overlap and 85 MiB
after worker retirement. The sample excludes the editor and shared project
service. The lead sent the failed check back to the same draft through a
fresh connection and reached six passing groups. The approved game played
after reopening and reproduced its verification report after relocation.
Scripted tests checked that follow-ups receive the previous report.
One crash-recovery attempt lacked its expected clean worker exit record.
The unchanged package passed on retry.
[Results](evidence/m2-windows-worker-retirement-345.json)

Version 0.0.344 adds [shell-disabled Codex connections](AGENT_CLIENTS.md#delegate-scene-work-from-codex)
for the main creator chat. A signed-in Codex client confirmed the execution
scope on a new thread and after a provider restart that restored its history.
In the Windows package, a GPT-6.2 Sol lead assigned five concurrent workers
to independent scene drafts. The first combination passed five of six
raycast check groups. The lead used the failed check to send a guarded fix to
the original worker, and the second combination passed all six groups. The
creator approved it and played it after reopening. The relocated export
reproduced the exact verification report with the original project
unavailable and all 54 bundle files unchanged. The Windows sandbox log
recorded no setup activity in this run. This covers a five-worker scene
fixture with a supplied suite. A signed-in ten-worker run and broader
workloads remain open.
[Results](evidence/m2-windows-lead-no-shell-344.json)

Version 0.0.343 lets the [lead inspect a worker draft directly](AGENT_CLIENTS.md#delegate-scene-work-from-codex).
The packaged Windows creator rejected a worker with an unconfirmed execution
scope before sending the task. The scripted lead read the draft's unchanged
hash and used it for a guarded retry in the same draft. The earlier receipts
and original project kept their contents. The approved Vulkan build also
passed three checks after relocation with the source project unavailable.
Separately, ten pinned Windows Codex processes reached a local scripted
model endpoint concurrently, rejected shell and direct patch requests, and
completed their scoped scene edits. The isolated profile selected the
elevated sandbox mode, with no setup activity recorded. Signed-in Windows
team qualification remains open.
[Results](evidence/m2-windows-worker-scope-recovery-343.json)

Version 0.0.342 [opens Codex scene workers without a shell environment](AGENT_CLIENTS.md#delegate-scene-work-from-codex).
Poima checks the returned scope before sending an assignment. On Linux, ten
concurrent Codex 0.171.0 app servers used a scripted model endpoint and real
Poima draft tools. Each rejected a shell call, committed and read back its
own scene edit, and retired. All original project files kept their hashes.
Live Windows qualification for the new scope remains open. The earlier
ten-worker Windows run was stopped after shell commands triggered
administrator prompts during Codex sandbox setup.
[Results](evidence/m2-codex-draft-scope-342.json)

Version 0.0.341 [verifies and plays deeply nested builds in the Windows creator](PROJECT_RECOVERY.md#inspect-the-verified-player)
through temporary copies validated against the original bundle. The
packaged test verified and approved a combination whose original executable
path was 264 characters. A retained 0.0.340 bundle also presented frames
and closed cleanly through its original runtime. The test injected an exit
into an owned player and observed its PID, exact exit code and last native
frame through the creator endpoint. Both child exits removed their temporary
copies. The earlier startup crash's underlying cause remains undetermined.
[Results](evidence/m2-windows-child-launch-341.json)

Version 0.0.340 lets the [lead Codex agent revise a worker's draft](AGENT_CLIENTS.md#delegate-scene-work-from-codex)
using its current scene hash. Follow-ups keep their own receipts and leave
the original assignment intact. The packaged Windows test rejected a stale
request before the worker turn, then replayed the completed follow-up after
reopening. In a live two-worker run, Codex read a failed playtest,
asked the existing lantern worker to add the missing brace, and used the
new scene hash to pass all three checks. The creator approved the result and
the native player presented it. The relocated bundle passed all three checks
with the source project unavailable. The separate prior-workflow regression
passed in a shorter scratch path. Its earlier attempts retain a Windows
player crash of undetermined cause and a Windows process-start failure for a
264-character verifier executable path.
[Results](evidence/m2-creator-repair-340.json)

Version 0.0.339 lets the [lead Codex agent verify selected worker scenes](AGENT_CLIENTS.md#delegate-scene-work-from-codex).
Poima builds the pinned combination separately and runs the saved playtest
suite. The creator can review a passing proposal after reopening and must
approve it before playing it from the workspace. The Windows fixture covered
exact retries, a failed check with an earlier passing proposal, and rejection
of a changed report. A live run with Codex 0.171.0 and GPT-6.2 Sol delegated
two scene edits and verified both in the combined build. The creator then
approved it and the native player presented frames.
[Results](evidence/m2-creator-verification-339.json)

Version 0.0.338 [restores the active worker round on reopen](PROJECT_RECOVERY.md#check-selected-scenes-in-the-creator).
Scripted Windows creator tests recovered completed reports, replayed the same
assignment without starting duplicate workers, and played the original passing
build after reopening a round with a later failed check. A separate deliberate
termination recorded the pending turn as interrupted on reopen and excluded a
draft edited after its report. Starting a new round preserved the previous
round's files. Worker processes start on an explicit task.
[Results](evidence/m2-creator-round-338.json)

Version 0.0.337 formats [agent replies and worker reports](AGENT_CLIENTS.md#connect-a-project)
with headings, emphasis, lists, code, tables and quotes. The Windows transcript
checks cover a fragmented worker reply, literal HTML and unchanged source text.
The context menu can copy that source.
[Results](evidence/m2-creator-markdown-337.json)

Version 0.0.336 lets the main creator conversation
[assign and inspect scene workers](AGENT_CLIENTS.md#delegate-scene-work-from-codex).
One live Windows run with Codex CLI 0.171.0 and GPT-6.2 Sol assigned two
independent edits and collected both worker reports. The selected scenes
passed the saved checks from a relocated build and opened as an editable copy.
The original project stayed unchanged. The creator still chooses the scenes
to combine, and worker conversations and assignment IDs are scoped to the
open workspace. Codex CLI 0.152.1 assigned work but failed to discover the
scoped draft tools in its workers.
[Results](evidence/m2-creator-lead-336.json)

Version 0.0.335 lets the Windows creator
[check selected worker scenes together](PROJECT_RECOVERY.md#check-selected-scenes-in-the-creator).
Packaged Windows automation with scripted Codex peers combined two drafts,
passed both saved checks, and retained that build through a later failed
selection. The passing standalone player presented Vulkan frames, and the
creator opened a separate editable copy. The original project retained its own
results and playable build after reopening. Lead-managed task assignment and
live-provider qualification of this combined workflow remain open.
[Results](evidence/m2-creator-combined-335.json)

Version 0.0.334 [integrates reviewed worker scenes by hash](PROJECT_RECOVERY.md#create-worker-drafts-and-stage-an-integration).
The CLI compares each scene with its checkpoint, carries over cooked
dependencies, and reports conflicting edits before publication. Linux and
Windows produced the same world from two retained Codex drafts. The
relocated Windows build passed both original gameplay checks. The Windows
creator also handed off and merged two drafts from scripted workers.
The lead still selects the drafts and opens the verified candidate.
[Results](evidence/m2-pinned-draft-merge-334.json)

Version 0.0.333 adds a [startup splash for exported games](PROJECTS.md#change-the-startup-splash).
The creator's **Project settings** icon and CLI can turn it off. Two
relocated Windows exports exercised default startup and opt-out at 125%
display scaling. Closing during the splash ended at tick zero. Both exports
produced identical pixels after the same 22-tick replay. The installed
creator saved the opt-out and preserved it when a subsequent edit was
cancelled. [Results](evidence/m2-game-splash-333.json)

Version 0.0.332 uses the website's landscape and wine gradient in the
[Windows launcher and project picker](WINDOWS_LAUNCHER.md). Both windows
load the embedded artwork locally. Inspecting the exact packaged windows
confirmed the background, and an empty portable profile installed all
501 files, created a project and presented a Vulkan game frame.
[Results](evidence/m2-launcher-branding-332.json)

Version 0.0.331 simplifies the [Windows launcher](WINDOWS_LAUNCHER.md).
**Install Poima** and **Open Poima** are the primary actions. Options, folder
selection and update checks use icons with tooltips and accessible names.
An empty portable install on the development laptop verified all 499 engine
files, created a project and presented a hardware Vulkan frame before stopping.
A separate check closed the launcher cleanly during a pending release lookup.
The installed Collection Room's Native AOT module passed headless play and
save continuation in a fresh native process. Installation from a public tag,
clean Windows setup and first-time human use still need qualification.
[Results](evidence/m2-launcher-first-run-331.json)

Version 0.0.330 refreshes the Windows creator workspace. The conversation
has a compact connection bar, expandable settings and a persistent
composer. Main chat and worker tabs use wine accents with an understated
selection line. The preview has an idle state and shows **Stop** during
play. Windows automation checked actual Vulkan Play, question cards,
specialist review and editable worker drafts. Owned window captures were
inspected at the default window size. First-time creator and clean Windows
launcher qualification remain open.
[Results](evidence/m2-creator-appearance-330.json)

Version 0.0.329 adds [editable worker tabs](WINDOWS_PREVIEW.md#assign-scene-work-to-a-draft)
to the Codex creator workspace. Each worker opens a separate
[draft-scoped MCP owner](MCP.md#edit-a-worker-draft) and can author scene edits
and cook local assets. The Windows test used two scripted Codex peers with real
native drafts. It checked concurrent work, live project integrity, unsent
handoff and natural shutdown. Separately, two live Codex sessions on Linux
authored distinct scene edits, and a supervised native integration joined
the verified changes in a candidate. Both placements passed headless
verification in a relocated Windows export. The creator still assigns the tasks
and decides when to hand the reports to the lead. Automatic delegation and
publication of an integrated candidate from the workspace remain open.
[Results](evidence/m2-creator-build-workers-329.json)

Version 0.0.328 adds native [worker drafts and staged integration](PROJECT_RECOVERY.md#create-worker-drafts-and-stage-an-integration).
Linux and Windows CLI tests made two independently editable drafts from a
single source checkpoint, then applied reviewed file selections and a guarded
scene transaction to a separate candidate. The tests checked unchanged
source and draft inputs and rejected missing assets, stale revisions and
conflicting file selections. The exported Windows candidate passed two
headless gameplay checks after relocation with the source folders unavailable.
The lead supplies the selections and transaction.
Automatic assignment, provider-run authoring and creator activation of a
verified integrated candidate remain open.
[Results](evidence/m2-project-drafts-328.json)

Version 0.0.327 opens two [specialist chats beside the main conversation](WINDOWS_PREVIEW.md#ask-specialists-to-review-the-scene).
Windows automation checked overlapping reviews, follow-ups, draft handoff,
stale revision refusal, and closing the creator with a review still running.
A live Codex trial on Linux checked both review streams and follow-ups through
the same managed adapter. This checkpoint covers supervised read-only reviews.
Parallel build assignments and coordination by the lead remain open.
[Results](evidence/m2-creator-specialists-327.json)

Version 0.0.326 adds [revision-pinned specialist review connections](MCP.md#review-a-shared-revision).
Two live Codex workers inspected one workshop revision and proposed changes
to crate placement and point-light intensity. A supervised lead checked the
findings, previewed the combined edit and applied one guarded transaction.
The Windows desktop owner accepted review reads and rejected edit requests.
Creator-side assignment, cancellation and specialist chat remain open.
[Results](evidence/m2-revision-review-326.json)

Version 0.0.325 exposes [bundled guides through a read-only MCP tool](MCP.md#tools-and-workflow).
With its approval policy set to `never`, Codex read two exact sections and
denied a valid world edit in the same session. The Windows desktop owner
returned the same guide text and digest through both the dedicated tool
and the general dispatcher. [Results](evidence/m2-reference-permissions-325.json)

Version 0.0.324 lets an agent [read a bundled guide by heading](CREATOR_GAMEPLAY.md).
A replay without cached line numbers retrieved four sections in four calls
instead of eight. The returned Markdown and guide hashes match.
A Codex CLI probe retrieved two sections after approval for the shared
dispatcher. [Results](evidence/m2-guide-sections-324.json)

Version 0.0.323 preserves the [creator's draft while enabling gameplay builds](WINDOWS_PREVIEW.md#build-c-gameplay).
In the packaged Windows test, a failed compiler check leaves the draft
available. A successful retry carries the text and attached image into the
reopened workspace. Codex reconnects with fresh approvals. The new profile
compiles a Native AOT starter that responds to native input.
[Results](evidence/m2-creator-build-reopen-323.json)

Version 0.0.322 groups up to 12 [focused schema lookups](WORLD_SERVICE.md#select-multiple-schemas)
in one native or MCP request. In a replay of seven lookups from the Windows
creator trial, grouping returned the same schemas and cut MCP response bytes
by 34% from the Windows desktop owner and 32% from a standalone Linux owner.
Model token use and complete creator-task timings still require a paired trial.
[Results](evidence/m2-discovery-selection-322.json)

The [joined Windows creator trial](evidence/m2-creator-joined-windows-321.json)
uses the 0.0.321 launcher and its exact installed engine. An automated creator
chooses answers in Codex chat and approves a brief. Codex makes and revises
Low Tide Pump House from a blank project. The unchanged suite catches a
deliberately broken valve. The creator restores the earlier passing project
after restart and saves a playable ZIP. Independent tests finish the relocated
puzzle and continue a partial save in a fresh process. The trial uses existing
Microsoft tools and Codex credentials on the development laptop.

Version 0.0.321 installs the [official Antigravity CLI](AGENT_CLIENTS.md#antigravity-in-poima)
from the Windows creator and offers Google and Gemini Enterprise sign-in.
The packaged test matches the installed CLI to Google's checksum, opens
and cancels sign-in, and finds the installation again after a restart. The
same package opens a conversation after simulated browser authorization and
preserves the draft. Live Google browser authorization and qualification on
clean Windows remain open.
[Results](evidence/m2-creator-antigravity-install-321.json)

Version 0.0.320 installs the [official Claude ACP adapter](AGENT_CLIENTS.md#claude-code-in-poima)
from the Windows x64 creator. The packaged test cancels setup, retries from
an unused install folder, matches both published executables and reaches the
Claude Code sign-in action. Reopening finds the installed adapter and
preserves the project. Authenticated Claude chat through this setup and
qualification on clean Windows remain open.
[Results](evidence/m2-creator-claude-install-320.json)

Version 0.0.319 adds [verified player observation](PROJECT_RECOVERY.md#inspect-the-verified-player)
to the Windows creator endpoint. Codex inspected the original player's
identity and presented frames before editing and after retaining the newer
build. The endpoint kept the same identity through natural closure. A
retained 0.0.318 export also played and returned its final frame count.
[Results](evidence/m2-verified-player-observation-319.json)

Version 0.0.318 lets the Windows creator [play the verified game while the
agent works](PROJECT_RECOVERY.md). A scripted chat question remained available
while a separate native client submitted and retained a newer passing build.
The creator displayed its checks while the first Vulkan player kept running.
[Results](evidence/m2-verified-play-chat-318.json)

A [live Codex run](evidence/m2-live-verified-iteration-318.json) on the same
package changed one jump setting and retained the passing candidate through
Poima MCP. The original player advanced 2,695 ticks before closing. A separate
replay measured the reduced jump and confirmed it again on the relocated ZIP.
The project endpoint's `player.inspect` currently covers the working preview.
The separate verified player produces its own receipt when it closes.

Version 0.0.317 adds a [paged catalog of cooked assets](ASSETS.md#browse-cooked-assets)
to the shared world service. The Windows creator uses it to find imports on
reopen. New imports keep their first display name and earlier imports appear
by ID. The packaged test reopened the creator, selected the original model
by name, and verified its ID in the chat draft. The editable checkpoint kept
the name, and the relocated game loaded the same cooked model.
[Results](evidence/m2-creator-asset-library-317.json)

Version 0.0.316 imports [local assets from the Windows creator](WINDOWS_PREVIEW.md#import-assets).
The packaged test cooks GLB, PNG in both color spaces, and WAV through the
native file picker workflow. The draft carries cooked IDs, and the installed
Codex client reads the selected model's triangle count after approval. A
shared authoring client places the same model, and the relocated export
loads its exact bytes. [Results](evidence/m2-windows-creator-assets-316.json)

Version 0.0.315 opens the [Windows desktop controls](WINDOWS_PREVIEW.md) with
software rendering if Vulkan UI initialization fails. With the drivers masked
for the test process, the packaged creator opens setup, stops a failed preview
with a visible diagnostic, accepts a guarded edit, and reopens the project.
With a working driver the same package presents Vulkan frames and plays a
relocated export. [Results](evidence/m2-windows-graphics-start-315.json)

Version 0.0.314 shows [individual Poima tool approvals](AGENT_CLIENTS.md#connect-a-project)
in Codex chat. The packaged Windows run declined one guarded edit without
changing the project, then approved a separate call and observed one
committed world revision. The card showed the exact arguments in both cases.
[Results](evidence/m2-windows-poima-tool-approval-314.json)

Version 0.0.313 checks [Windows build tools](WINDOWS_PREVIEW.md#build-c-gameplay)
before creating a project. The packaged test creates a project with its own
build profile after a successful Native AOT starter test. A separate run with
an unreadable SDK fixture reports the probe failure, preserves the draft on
**Back**, and creates a project without a build profile on explicit choice.
The Microsoft installation flow on clean Windows remains open.
[Results](evidence/m2-windows-create-setup-313.json)

Version 0.0.312 adds [build history](PROJECT_RECOVERY.md) to the Windows creator.
An automated packaged run reviewed a failed playtest after reopening the
project and restored the older of two passing versions as a new project.
The latest verified build and working project remained available. The native
history command paged through validated entries, rejected a changed selection,
and recovered a retained 0.0.311 snapshot. [Results](evidence/m2-creator-build-history-312.json)

Version 0.0.311 fixes [verified Windows exports from deep project histories](PROJECTS.md#publication-and-immutability).
The native check exports the previously failing checkpoint, verifies its
gameplay, and reads it back as the latest passing build. The source and
bundled input profile retain their original bytes. The packaged creator
passes playtest recovery, standalone export, and shared ZIP playback from
the deep fixture on the development laptop. [Results](evidence/m2-windows-deep-export-311.json)

Version 0.0.310 lets the Windows creator [test its gameplay build tools](WINDOWS_PREVIEW.md#build-c-gameplay).
It compiles a temporary starter to Native AOT, loads the verified artifact,
and checks that Use changes its input counter from zero to one. The packaged
test starts with an empty .NET package directory, cancels an active second
build, retries successfully and creates a regular project afterward. Native
AOT publication now stages its notices under the compiler work directory
to avoid extending deep Windows output paths. The test used installed
Microsoft tools. Preview, recovery, and relocated export and ZIP playback
passed on a shorter project path. A separate export from a deeply nested
history checkpoint failed while validating its input profile.
[Results](evidence/m2-windows-first-build-310.json)

Version 0.0.309 builds the [Windows release set](WINDOWS_LAUNCHER.md#prepare-release-assets)
from one configured checkout, including Collection Room compiled from source.
The launcher installed all 499 engine files into a blank portable profile
and opened a new project. The relocated sample collected all three cells in
a Vulkan replay and passed save continuation in a fresh native process.
Reassembling the same payloads yielded byte-identical assets. Public tagged
installation and the first-time creator trial on clean Windows remain open.
[Results](evidence/m2-windows-release-set-309.json)

The 0.0.308 [Windows launcher](WINDOWS_LAUNCHER.md) installs an engine ZIP
and its matching inventory from disk. An automated run installed all 499
files of the 0.0.307 engine into a blank portable profile, opened the
installed creator and made a project there. The installed creator passed
Codex connection, scripted question cards, restart, recovery and relocated
game ZIP checks on the development laptop.
[Results](evidence/m2-launcher-local-install-308.json)

Version 0.0.307 adds [Save game ZIP](PROJECT_RECOVERY.md#share-a-playable-zip)
and the native `project share` command. An automated Windows run saved the
earlier passing build after a failed revision, extracted it and launched it
with the original project and history paths unavailable. The archived
Rainlight Greenhouse ZIP repeated the original suite and continued a partially
solved save in a new process. [Results](evidence/m2-creator-share-307.json)

Version 0.0.306 shows [named playtest results](PROJECT_RECOVERY.md) in the
Windows creator. An automated Windows run inspected a passing result and a
failed change, reopened the project, then played and recovered the earlier
verified build. Native history also recovered the passing 0.0.301 Rainlight
Greenhouse build alongside its archived failed attempt. The Windows smoke
checks include the relocated standalone export.
[Results](evidence/m2-creator-check-results-306.json)

Version 0.0.305 lets the Windows creator [continue a saved Codex chat](AGENT_CLIENTS.md#connect-a-project).
The live Windows check reopened the same conversation, displayed recent
messages and verified Codex’s recall of an earlier brief. It also started a
separate chat, isolated a copied project and rejected a saved pointer to the
original project from the copy. [Results](evidence/m2-creator-conversations-305.json)

Version 0.0.304 lets the Windows x64 creator [install Codex](AGENT_CLIENTS.md#connect-a-project).
The packaged check cancelled a download, retried from an empty install folder,
verified the official release, reached browser sign-in and reused the installed
client. The same executable connected and reconnected using an existing signed-in
account. Fresh browser authorization and clean Windows qualification remain open.
[Results](evidence/m2-creator-codex-install-304.json)

Version 0.0.303 offers [browser sign-in for an installed Codex client](AGENT_CLIENTS.md#connect-a-project).
The packaged Windows creator detected a signed-out real client in isolated
storage, offered the sign-in page and cancelled without creating credentials.
A scripted app-server separately verified matching completion, stale-event
handling, account recheck and opening the conversation. Browser authorization
with a first-time creator remains open. [Results](evidence/m2-creator-codex-sign-in-303.json)

Version 0.0.302 adds [image references](GAME_BRIEF.md#agree-on-the-brief) to
the creator chat. Codex and Antigravity each described two selected images,
including a JPEG sent with its stored orientation applied. The Windows check
also exercised rejecting an unreadable image and removing a draft attachment.
The ACP contract fixture checks the image payload and capability handling.
[Results](evidence/m2-creator-images-302.json)

Version 0.0.301 serves four [build-matched authoring guides](CREATOR_GAMEPLAY.md)
through the native `world.reference` operation. Codex used that route in the
Windows creator to build Rainlight Greenhouse from a fresh project. The
first verified play opened after 2 minutes and 16 seconds in the scripted
creator run. The revised build passed 14 assertions. A deliberate regression
failed seven of the same checks, and the creator kept the passing build
playable and recovered its source after restart. The relocated game repeated
the report, continued a partial save in a fresh process and completed the
Vulkan replay. The test used installed tools and a scripted creator on the
development laptop. [Results](evidence/m2-creator-references-301.json)

Version 0.0.300 displays [Codex question cards](GAME_BRIEF.md) in the creator.
An installed Codex client asked a question and read back the answer selected
in Windows UI Automation. A scripted peer separately checked the exact
option and custom text, rejected a request for another conversation and
verified that the project stayed unchanged. A broader fresh-game attempt
agreed on a brief, then stalled when the agent could not read its packaged
gameplay reference. [Results](evidence/m2-creator-questions-300.json)

Version 0.0.299 adds [Windows gameplay setup](WINDOWS_PREVIEW.md#build-c-gameplay).
The launcher and creator can check the installed .NET, MSVC and Windows SDK
tools and open Microsoft setup when needed. On the development laptop, the
packaged setup recognized the installed tools. A fresh project then built
C# to Native AOT, displayed it in Vulkan and passed five checks in a
relocated standalone export. Fixture cases cover missing components and
the installer routes. Actual tool installation on a clean Windows machine
remains open. [Results](evidence/m2-windows-creator-setup-299.json)

Version 0.0.298 adds a standalone [Windows launcher](WINDOWS_LAUNCHER.md).
The installer uses Preview and Stable release tags and verifies the archive
and its inventory before activating an engine. A controlled feed on Windows
installed and ran the original 0.0.296 and 0.0.297 native engines. A repeated
tag requested no assets, a cancelled transfer and damaged files preserved
the active version, and rollback survived the automatic update check.
Public release installation, clean-machine toolchain setup and the full
first-time creator journey remain open. [Results](evidence/m2-windows-launcher-298.json)

Version 0.0.297 adds [recoverable agent builds](PROJECT_RECOVERY.md). A native
job captures the current project and suite, exports the captured files and
checks the resulting game. Retention validates the passing report, editable
snapshot and bundle before publishing the history entry. The Windows creator
refreshes its verified build after a chat turn. In the Windows preview, Codex
created and retained a passing Signal Shelter candidate from the existing
project and suite. A slower movement setting then failed three of four
checks. The creator still played the earlier bundle after restart and
recovered its editable source and native gameplay. The relocated bundle
reproduced the passing report, passed 11 independent checks and resumed
a save in a fresh process. [Results](evidence/m2-creator-candidates-297.json)

Version 0.0.296 adds [agent-triggered verification](GAME_VERIFICATION.md#run-and-inspect).
A configured development host can run the native checks from its own exported
game, with the bundle and suite hashes pinned. The job returns a pass or fail
verdict, a compact list of failed checks, and the full report identity.
From the Windows creator chat, Codex exported and checked Signal Shelter
twice. All four assertions passed before a movement edit, and three failed
after it. The earlier report stayed unchanged. The relocated passing build
reproduced the report, passed 11 independent assertions, resumed a save in a
fresh process and completed a Vulkan replay.
[Results](evidence/m2-creator-verification-jobs-296.json)

Version 0.0.295 lets agents [author a project's gameplay checks](GAME_VERIFICATION.md#write-a-suite)
through MCP. The project service checks the open project's identity, the
prior file hash and the same suite grammar used by the standalone verifier.
Codex has a separate creator control for permission to write the suite.
In the packaged Windows creator, Codex authored four checks for Signal
Shelter. All four passed on export, and three failed after a movement
regression. The earlier passing bundle remained available. The relocated
game reproduced the report, passed 11 independent checks, resumed a save
in a fresh process and completed a Vulkan replay.
[Results](evidence/m2-creator-authored-checks-295.json)

Version 0.0.294 adds [Play verified build](PROJECT_RECOVERY.md) in the Windows
creator. It checks the selected checkpoint and opens its bundled player with
build-specific playtest saves. Recovery can validate a supported earlier
checkpoint against the engine version in its original verification report.
The creator also offers a separate Codex approval for gameplay builds.
In the packaged creator, Codex changed Signal Shelter through chat and
published its native gameplay. The new build passed 11 assertions. After a
movement regression, the same passing build played before and after a
restart. Recovery matched the passing world, C# source and native gameplay.
The relocated build repeated the checks, resumed from a save in a fresh
process and completed a Vulkan replay. [Results](evidence/m2-creator-verified-play-294.json)

Version 0.0.293 adds [guarded C# source editing](CREATOR_GAMEPLAY.md#write-compiled-c-gameplay)
through the open project's native service. The configured project owner can
read and replace bounded source files under `gameplay-src/`. MCP puts source
writes behind a separate approval from scene edits and native builds.
Codex used the live project endpoint to author Signal Shelter's scene and C#.
After a targeted compiler repair prompt, it published and attached the game.
The creator exported the puzzle. The relocated build reproduced ten gameplay
checks, restored progress in a fresh process and completed a Vulkan replay.
[Results](evidence/m2-creator-guarded-source-293.json)

Version 0.0.292 uses Windows temporary storage for Native AOT intermediates.
The automatic creator profile published a project at the same location where
0.0.291 hit a linker error. Codex authored two scene stations through Windows
MCP. A separate scripted client published the starter C# and the creator
exported the scene. Eleven standalone checks covered the stations and the
starter input rule, followed by a Vulkan replay.
[Results](evidence/m2-creator-deep-build-292.json)

Version 0.0.291 creates [editable C# starter source](CREATOR_GAMEPLAY.md#write-compiled-c-gameplay)
with new projects in the packaged Windows creator. The CLI offers the same
starter through `project create --gameplay`. A scripted MCP client compiled
and adopted the generated source. The creator presented and exported it,
and the standalone game passed five input assertions after relocation. The
chat also distinguishes an empty agent turn from a reply, exercised with a
scripted ACP peer. [Results](evidence/m2-creator-starter-291.json)

Version 0.0.290 includes a [local gameplay guide](CREATOR_GAMEPLAY.md) and
lets C# source import the SDK through `PoimaAuthoringRoot`. The moved creator
preview compiled the retained Observatory, and its relocated game passed
16 gameplay and save groups plus the Vulkan replay. A separate Antigravity
interview in 0.0.289 completed two rounds of choices and presented an
approval-ready brief and playtest criteria with the project untouched.
[Results](evidence/m2-creator-portable-sdk-290.json)

Version 0.0.289 packages the [C# authoring SDK and publisher](WINDOWS_PREVIEW.md#build-c-gameplay)
with the Windows creator. The launcher discovers installed Microsoft tools and
creates a project-scoped profile. A scripted MCP client publishes and adopts
the Observatory gameplay, and its relocated export passes 16 gameplay and
save groups and a Vulkan replay. A separate Antigravity turn on a fresh project
receives the profile context and reads the native world. The Windows machine
already had the .NET SDK, MSVC and a Windows SDK installed.
[Results](evidence/m2-creator-toolchain-289.json)

Version 0.0.288 adds [recovery of verified projects](PROJECT_RECOVERY.md). The
Windows creator exports and checks a captured project, then finds the last
passing build after a restart. The Observatory recovered as an editable copy
with identical C# source, raw and cooked assets, world, input profile and Native
AOT gameplay. The copy opened in Vulkan and accepted a separate edit. The
relocated archive passed 16 gameplay and save groups and its rendered replay.
[Results](evidence/m2-creator-recovery-288.json)

Version 0.0.287 adds [bundled gameplay verification](GAME_VERIFICATION.md).
The native verifier runs semantic input and observation groups against an
exported game and records the exact bundle and suite hashes. Windows creator
export shows the result and keeps a previous passing export available in the
current session. The Observatory exercise passes two groups, then detects a
committed change that breaks the door. The earlier build still verifies and
plays after relocation. [Results](evidence/m2-creator-verify-287.json)

Version 0.0.286 lets the Windows desktop owner use an operator-configured
[development profile](DESKTOP_EDITOR.md#publish-compiled-gameplay-from-chat).
A scripted MCP client publishes and attaches native gameplay through the
creator endpoint. The creator previews and exports the attached game. Its
relocated build passes 16 gameplay groups, including fresh-process save
continuation. A separate desktop run closes during an observed publisher and
retires it. Toolchain setup and build verification still require an operator.
[Results](evidence/m2-creator-build-286.json)

Version 0.0.285 adds [standalone Windows export from the creator workspace](DESKTOP_EDITOR.md#creator-workspace)
in the portable preview. Windows UI Automation creates a project, previews it,
applies a shared-owner edit and exports the saved revision. The bundled launcher
plays 12 ticks after the build is moved and the original project path is unavailable.
The same preview also runs the bundled Native AOT Collection Room sample.
[Results](evidence/m2-creator-export-285.json)

A separate 0.0.285 trial used Claude Code in the creator to agree on a brief
and author a first-person observatory puzzle from a blank project. The scene,
HUD and C# files survived a lost chat connection. The harness compiled and
attached gameplay with an external toolchain, then previewed and exported the
game in the creator. Independent tests solved the relocated build, restored
mid-puzzle progress in a fresh process and solved it again. The creator still
needs integrated compilation, build verification and recovery controls.
[Results](evidence/m2-creator-observatory-285.json)

Version 0.0.284 adds [Claude Code](AGENT_CLIENTS.md#claude-code-in-poima) to the
Windows agent picker. Claude Code and Antigravity read the same native world
through one creator workspace and preserve its files. Codex reconnects in the
same run. A separate Codex game-brief attempt reached its provider and received
a workspace routing 401. An extracted portable ZIP opens its launcher and
bundled Collection Room on the development laptop. [Results](evidence/m2-claude-workspace-284.json)

Version 0.0.283 adds [Antigravity to desktop chat](AGENT_CLIENTS.md#antigravity-in-poima).
The Windows creator test connects the installed Antigravity CLI 1.5.13,
approves one read-only tool call, and compares the returned world ID and
revision against the project on disk. The same run exercises Codex reconnect,
Vulkan preview, close and reopen. [Results](evidence/m2-antigravity-283.json)

Version 0.0.282 adds the [Windows creator workspace](DESKTOP_EDITOR.md#creator-workspace).
The launcher creates and reopens local projects, and the workspace puts Codex
chat beside an on-demand Game view. Windows UI Automation exercises creation,
Vulkan presentation, Stop, reopening the same project and closing during play.
The installed Codex client connects and reconnects before a first prompt.
The direct full-editor route also opens the project and presents Scene frames.
Gameplay verification and recovery through the workspace remain Alpha gates.
[Results](evidence/m2-creator-workspace-282.json)

Version 0.0.281 [reduces deferred color playback storage](DEFERRED_RENDERING.md#storage-and-execution).
At 1920×1080 it uses 49.4 MiB less logical texture payload when playback has no
scene-product probe or reconstruction requests. Debug views, probes and FSR
continue to use the full layout. Both adapters match all 60 paired capture
images and pass compact playback with Vulkan synchronization validation.
The timed background workload records total GPU p95 of 21.75 ms on integrated
AMD and 6.76 ms on RTX 4070 Laptop. [Results](evidence/m2-deferred-color-281.json)

Version 0.0.280 evaluates [AO horizons in camera space](AMBIENT_OCCLUSION.md#camera-space-horizon-sampling--00280).
Sixty paired captures on AMD and NVIDIA pass the existing visual budgets.
In repeated fixed-camera runs on both GPUs, mean horizon-pass timings fall
for each Performance Yard view. Moving background GPU p95 remains within
the observed range of the reference runs. [Results](evidence/m2-ao-view-space-280.json)

Version 0.0.279 shares reconstructed samples in the [Vulkan ambient
occlusion filter](AMBIENT_OCCLUSION.md#shared-spatial-filter--00279).
The candidate matches 54 reference bitmaps byte-for-byte and preserves all
sampled visibility values. On the retained 1080p Performance Yard workload,
filter p95 falls from 1.624 to 1.274 ms on AMD integrated graphics and from
0.651 to 0.347 ms on RTX 4070 Laptop. Those timings come from background
play. [Results](evidence/m2-ao-filter-tiles-279.json)

The [0.0.278 Performance Yard background run](../examples/performance-yard/README.md#measure-in-the-background)
records hardware Vulkan timings without taking desktop focus. Both GPUs run the
retained compiled game for 60 measured seconds and complete three laps at
about 60 simulation ticks/s. At 1080p with medium GTAO, total GPU p95 is
6.91 ms on RTX 4070 Laptop and 24.91 ms on the AMD integrated GPU. The new
background option retains raw present-return intervals and GPU timings for
automated diagnosis. The current foreground attempts ended on focus changes
before the timed window. [Results](evidence/m2-performance-yard-background-278.json)

Version 0.0.278 opens an entry world by manifest from
[`mcp --project`](MCP.md#launch), the headless CLI and the Python client.
On Windows and Linux, MCP checks cover nested worlds, existing manifests,
writer exclusion and shared-host detachment. A relocated Collection Room
project opened by manifest on Windows, loaded its Native AOT module, and
completed its objective again after reopening a checkpoint in a fresh
MCP process. [Headless results](evidence/m2-project-host-startup.json)

Version 0.0.277 creates [`.poimaproject` manifests](PROJECTS.md#create-and-inspect).
The Windows preview opened a renamed `.poimaproject` and a legacy
`project.json` by path. Both resolved the same nested world and presented
14 Vulkan Scene frames. The packaged CLI read the world over MCP.
Collection Room was exported from the new manifest and collected all three
cells in a standalone replay after the source moved.
[Linux and Windows results](evidence/m2-project-file-extension.json)

Version 0.0.276 adds a [Windows preview](WINDOWS_PREVIEW.md) with a project
launcher and a standalone sample. A fresh extraction launched Collection
Room and completed its native replay after the export's source project was
moved. The packaged CLI answered an MCP read and the packaged editor
rendered a directly opened world. The launcher file-picker flow still
needs a complete interaction check. The [asset handoff](ASSETS.md#use-a-unity-asset-store-library)
was exercised with licensed FBX, texture and WAV source files from a blank
Unity project. [Results](evidence/m2-windows-preview.json)

Version 0.0.275 adds [hand clearance during blocked pickup fallback](ITEM_ATTACHMENTS.md#check-the-hand-when-a-late-obstruction-blocks-the-arm).
The imported replay keeps all four sampled fingertips clear during the
blocked recovery and picks up the prop on the same tick. The more retracted
fallback increases the blocked-tick elbow step in this take.
[Linux, Windows and Vulkan results](evidence/m2-pickup-hand-fallback.json)

Version 0.0.274 adds [scene-anchored viewmodels](VIEWMODELS.md#anchor-a-viewmodel-to-the-scene).
A first-person rig can follow the player's body while the camera pitches
independently. The selected camera still owns foreground visibility, lens
and depth policy. In the imported replay, four sampled fingertips stayed
clear during an 11° idle re-aim that previously produced up to 40 mm of
overlap. The later active reach still produces some overlap and completes
the pickup on the same tick. [Results](evidence/m2-scene-anchored-viewmodels.json)

The [Carry Props arcing approach](../examples/carry-props/README.md#adapt-the-interaction)
adds an authored gameplay curve that lifts the wrist target while the hand
opens. Four sampled fingertips stayed clear during the imported retry.
The initial late-block pose still produces overlap.
[Results](evidence/m2-arcing-pickup-approach.json)

Version 0.0.273 adds [committed pose clearance](POSE_CLEARANCE.md). Agents can
check up to sixteen joint or local-offset capsules in one guarded read. The
query reports starting and committed overlaps independently and can check a
conservative linear sweep between clear poses against the current colliders.
The imported reach replay found finger contact with the prop's support during
recovery even though the steered forearm cleared the late obstruction.
[Results](evidence/m2-pose-clearance.json)

The [staged Carry Props recovery](../examples/carry-props/README.md#adapt-the-interaction)
holds the wrist while positional IK begins to fade. The imported take clears
the sampled pads six ticks sooner during the blocked return. The initial
blocked-pose overlap and clipping during the later approach still occur.
[Results](evidence/m2-staged-pickup-recovery.json)

Version 0.0.272 adds [contact-guided pickup fallback](ITEM_ATTACHMENTS.md#steer-a-blocked-reach-away-from-contact).
In the matched imported rig, the elbow step fell from 55 mm to 14 mm
while the wrist held its rotation. The measured wrist translation changed
from 24 mm to 25 mm. [Results](evidence/m2-pickup-pose-steering.json)

Version 0.0.271 adds [blended arm fallback](ITEM_ATTACHMENTS.md#keep-wrist-orientation-during-fallback).
The matched imported-rig case retains wrist orientation at the blocked
tick, then eases it back over subsequent ticks. The measured elbow step
still exceeds 55 mm in that take. [Results](evidence/m2-pickup-pose-blend.json)

Version 0.0.270 adds [same-tick arm fallback for guarded pickups](ITEM_ATTACHMENTS.md#choose-a-fallback-arm-pose-on-the-blocked-tick).
The Carry Props fixture uses committed joint transforms and native capsule
checks to verify which fallback reached the blocked tick, then resumes from
an exact save and retries the pickup. [Results](evidence/m2-pickup-pose-fallback.json)

The [reach review tool](PLAYBOOKS.md#review-a-blocked-reach) now pairs
per-tick joint motion with pickup outcomes. An imported rig exercised the
same fallback and a successful retry on both hosts. It cleared the measured
arm capsules while producing a same-tick 74° wrist step, which remains a
motion-quality defect. [Results](evidence/m2-imported-pickup-motion.json)

Version 0.0.269 adds [per-control tint for cooked UI artwork](GAME_UI.md#use-cooked-images).
The same asset can serve different palettes and opacities in contained, stretched
and nine-slice layouts. The typed style is available through authoring and
runtime inspection. [Results](evidence/m2-ui-art-tint.json)

Version 0.0.268 adds [final-tick arm clearance for pickups](ITEM_ATTACHMENTS.md#recheck-the-arm-after-movement).
An obstacle can enter the arm's path after the preview and still block the
transfer. The released body stays live and the refusal can be read from a
checkpoint. The Carry Props verifier reproduces the earlier transfer and
checks the new refusal, restoration and successful retry on the same route.
[Results](evidence/m2-final-pickup-clearance.json)

Version 0.0.267 adds a [two-bone clearance probe](TWO_BONE_IK.md#probe-a-reach-for-obstacles)
to the world service and compiled gameplay. It solves the proposed pose
at the current animation sample and sweeps the upper and lower segments
against physics. In the Carry Props test the eye ray still selects the
item when a separate obstacle blocks the arm. Compiled gameplay aborts
the reach and can retry after the obstacle moves.
[Results](evidence/m2-ik-clearance.json)

Version 0.0.266 adds the compiled [Carry Props example](../examples/carry-props/README.md).
It animates release and recovery, presents live interaction prompts, and
lets players reclaim the same prop after a drop. The Windows Native AOT
bundle repeats the loop after relocation and restores from a blocked drop
through its own game service. A Vulkan replay matches the headless run's
final gameplay values. [Results](evidence/m2-carry-props.json)

Version 0.0.265 adds [released-item aim](ITEM_ATTACHMENTS.md#aim-at-a-released-item)
to the world service and compiled gameplay. It distinguishes a released
item's physics proxy from a closer obstruction. The aimed reach example
checks visibility during the approach and uses the existing contact guards
at pickup. [Results](evidence/m2-item-aim.json)

Version 0.0.264 adds a compiled [reach and pickup example](../examples/reach-pickup/README.md)
with input cancellation, oriented wrist motion and fingertip contact retries.
The analytic verifier and a private imported-rig take exercise canceled
reaches, native misses while moving into range, physics body retirement and
fresh-host continuation. [Results](evidence/m2-reach-pickup.json)

Version 0.0.263 adds a [per-tick review of first-person grips](PLAYBOOKS.md#review-a-grip-through-an-interrupted-action).
The analyzer checks that pose and surface measurements came from the same
native observation boundary and reports camera-relative hand motion and grip
drift. A private imported-rig test reduced the worst sampled fingertip gap
from 5.95 mm to 2.31 mm during movement and an interrupted action.
[Results](evidence/m2-first-person-grip-motion.json)

Version 0.0.262 supports [shared world depth for first-person viewmodels](VIEWMODELS.md#share-depth-with-the-world).
Close props and walls can occlude the hands using the world's projection and
clip planes. Camera ownership and the clearance constraint still govern which
viewmodels reach the pass. Forward and deferred Windows Vulkan captures
matched the ordinary world reference before and after an opaque prop moved to
world physics. [Results](evidence/m2-viewmodel-world-depth.json)

Version 0.0.261 lets a [first-person camera match the world FOV](VIEWMODELS.md#configure-a-camera-and-drawables).
The foreground follows the effective world projection through preferences and
zoom and keeps its own clip planes and depth. Lens reads and saves retain the
configured values. Windows Vulkan checks found identical foreground and world
silhouette coverage at two FOVs for an off-axis quad. Linux checks cover
preference interpolation and save restore. Pose offsets and clearance still
apply. [Results](evidence/m2-viewmodel-matched-fov.json)

Version 0.0.260 supports [sampled pickup](ITEM_ATTACHMENTS.md#pick-up-a-released-item)
through the native service and C#. A valid grip keeps the prop's pose and
retires the release collider in one transaction. A missed grip can keep
gameplay running with the prop in the world. [Native and compiled checks](evidence/m2-item-attachment-pickup.json)
cover retirements, collision queries, save continuation and Windows Vulkan
visibility before and after pickup. A relocated Windows bundle runs the
same Native AOT drop and pickup and restores the completed checkpoint.

Version 0.0.259 connects [held-item release to C# gameplay](ITEM_ATTACHMENTS.md#release-from-c-gameplay).
A blocked box reports the obstruction and leaves the item with its current
holder. A successful release uses the pose reached on the input tick. A
save requested on either tick includes the committed result.
[CoreCLR and Native AOT checks](evidence/m2-compiled-item-release.json)
cover input routing, rollback, fresh-process continuation and Windows
Vulkan captures.

Version 0.0.258 adds [held-item release](ITEM_ATTACHMENTS.md#release-to-world-physics)
to the native service. An accepted release retains the item pose, spawns a
dynamic box with caller-supplied velocity, and moves the item to world drawing.
[Native checks](evidence/m2-item-attachment-release.json) cover rejection and
retry, flight, exact cold continuation through live floor contact, and
Windows Vulkan foreground and world observations.

Version 0.0.257 supports [recoverable grip attempts](ITEM_ATTACHMENTS.md#continue-gameplay-after-a-missed-grip).
An opted-in contact miss leaves the item with its current holder while the
simulation continues. C#, the agent service and restored checkpoints can
read the outcome for the committed tick. [Native checks](evidence/m2-attachment-recovery.json)
cover continued motion, mixed strict and recoverable actions, invalid-command
rollback, and warm and cold continuation.

Version 0.0.256 exposes [sampled grips to compiled gameplay](ITEM_ATTACHMENTS.md#transfer-during-compiled-gameplay).
Tick callbacks stage fingertip probes with the receiving socket limits. The
engine checks the final animated geometry, and a late miss rolls back all
transfers and queued saves in the step batch. [Compiled checks](evidence/m2-compiled-attachment-surface.json)
cover late rejection, corrected transfer, same-tick save and exact cold
continuation.

Version 0.0.255 adds [sampled surface guards](ITEM_ATTACHMENTS.md#require-contact-at-sampled-points)
to immediate item handoffs. A checked transfer can require finger pads or
other selected mesh points to reach the item within explicit distances.
The engine reads the proposed skin and rigid transforms before publishing
the transfer. [Native checks](evidence/m2-item-attachment-surface.json)
cover aligned frames with a missed grip, candidate-batch motion, and exact
checkpoint preservation on rejection.

Version 0.0.254 adds [nine-slice game UI artwork](GAME_UI.md#use-cooked-images).
Game authors specify source-pixel insets to keep frame corners and borders
in proportion as controls resize. Authored labels and buttons wrap at word
boundaries when each word fits. [Native checks](evidence/m2-ui-nine-slice.json)
cover malformed metadata, cooked image bounds, narrow and wide layouts, and
Vulkan pixel comparisons at 1× and 2× UI density on both laptop GPUs.

Version 0.0.253 can [extract a rigid prop](ANIMATION_ASSETS.md#extract-a-rigid-item-from-a-skin)
from a skinned model when each selected vertex is fully weighted to one joint.
The extracted item preserves its material and textures and can move independently
of the original skin. The [native checks](evidence/m2-rigid-mesh-extraction.json)
cover two material primitives, bind-space geometry, live attachment and a
relocated Windows game using only the extracted asset.

Version 0.0.252 adds [grip alignment limits](ITEM_ATTACHMENTS.md#require-grip-alignment)
to live immediate and compiled keep-world handoffs. A miss supplies position
and angle diagnostics and preserves the batch state. The
[contact checks](evidence/m2-item-attachment-contact.json) include a moving
receiver, checkpoint equality and an imported original character rig.

Version 0.0.251 lets compiled gameplay [transfer rigid items](ITEM_ATTACHMENTS.md#transfer-during-compiled-gameplay)
after the final animation and physics updates in a tick. The receiver takes
ownership at the existing item pose, or applies a specified socket offset.
The [compiled checks](evidence/m2-compiled-item-attachments.json) include a
save requested during the handoff, exact restore and continuation, and full
step-batch rollback after a later tick fails.

Version 0.0.250 preserves [ordinary kinematic sleep timing](GAMEPLAY_SAVES.md)
by saving the native timing and movement samples. The
[cold replay checks](evidence/m2-kinematic-sleep.json) compare complete saves
across the idle-to-sleep transition, including the attachment fixture that
previously diverged. Legacy saves without the tracker remain readable.

Version 0.0.249 adds [rigid item transfers](ITEM_ATTACHMENTS.md). Agents can
keep an item in place while switching anchors, snap it into a socket, or
restore its authored hierarchy. The [native checks](evidence/m2-item-attachments.json)
cover full save continuation between animated anchors, kinematic following,
and guarded render continuity. Physical release remains separate work.

Version 0.0.248 adds [committed joint angle checks](JOINT_POSE_CHECKS.md).
Agents can evaluate a rig node's final local rotation against a supplied
hinge or swing/twist range. Each row reports the fit or explains why it is
indeterminate. The [native fixture](evidence/m2-joint-pose-checks.json) detects
an over-limit additive blend and a joint changed by IK, with byte-identical
saves around diagnostics. Limits require rig-specific calibration. The query
leaves animation and gameplay untouched.

Version 0.0.247 adds [committed surface measurements](SURFACE_MEASUREMENTS.md).
Agents can look up cooked triangles and measure from a posed vertex or triangle
point to the nearest point on a selected rigid or skinned surface. Reads are
guarded by session and tick and use geometry before camera-specific offsets.
The [Linux, Windows and MCP checks](evidence/m2-surface-measurement.json) cover
weighted skinning, reversed and collapsed faces, query bounds and exact save
equality around reads. These are point samples. Whole-hand intersection and
automatic contact correction remain separate work.

Version 0.0.246 adds [authored joint rotation clips](ANIMATION_ASSETS.md#author-joint-rotation-clips).
Static poses, hinge keys and multi-axis quaternion keys append to a new cooked
model. Existing playback layers blend the keys over a base take and preserve
them through cold saves. [Qualification](evidence/m2-authored-rotation-clips.json)
covers Linux, Windows, native MCP and relocated Windows export. Hinge bounds
validate authored offsets. Anatomical limits across the final mixed pose and
skinned hand-to-item contact need their own checks.

Version 0.0.245 adds [animation-driven grip attachments](TWO_BONE_IK.md#follow-a-moving-item).
A two-bone slot follows a calibrated wrist position, elbow pole and wrist
orientation on the same rig's moving item. The [native checks](evidence/m2-ik-attachment.json)
cover live offset changes, reach clamping, exact cold continuation and eight
Windows Vulkan captures of the original Knight rig. The grip controls address
the wrist frame. Skinned hand contact, finger articulation and first-person
motion quality remain separate work.

Version 0.0.244 adds [guarded pose-frame comparisons](POSE_FRAME_COMPARISON.md).
Agents can measure hand-to-item position and rotation at one committed tick.
The [Linux and Windows checks](evidence/m2-pose-frame-comparison.json) use
analytical fixtures and the original animated Knight. The imported poses
include one sheared basis, which retains the measured positional error and
returns an unavailable angular error. This tool observes committed transforms.
Skinned surface contact and presentation interpolation need their own checks.

Version 0.0.243 binds [cooked artwork to game UI](GAME_UI.md#use-cooked-images).
Panel, label and button styles can contain or stretch a standalone sRGB image.
[Qualification](evidence/m2-ui-images.json) covers native layout, color and
alpha in Vulkan, older save restoration, runtime freezing and a relocated
Windows export. This path uses the base texture level and the existing
control layout. Font import and reusable themes remain separate work.

Version 0.0.242 includes an editable [first-game interview guide](GAME_BRIEF.md)
in new projects. A fresh Codex CLI session follows the guide over three turns,
including an image reference and a delegated camera choice. The
[project brief checks](evidence/m2-project-brief.json) track the unchanged project
files and separate provider behavior from scaffold and export verification.

Version 0.0.241 adds [same-frame HUD layout to opted-in player captures](PLAYER_UI_OBSERVATION.md).
Control bounds and clipping reference the exact presented frame and retain their
identity on a capture retry. The [Windows Vulkan and Linux service checks](evidence/m2-player-capture-ui.json)
cover legacy requests, scenes without HUDs, and two HUD revisions rendered at
the same simulation tick. This reports control geometry and presentation state.
Text ink, physical input and monitor timing require separate observations.

Version 0.0.240 adds [landmark-based phase matching](ANIMATION_PHASE_SYNC.md)
when replacing a looping base clip, masked layer clip or physical animation
target. It uses the committed outgoing clock and saves the resolved destination
time through the existing transition format. The
[Windows and Linux qualification](evidence/m2-animation-phase-sync.json)
compares 48 selected toe poses per platform against the original Knight glTF
curves. Eight Windows Vulkan captures show the same four blend takes. The
Windows frozen v1 request comparison passes. Continuous phase matching,
gait-dependent physical support and a compiled C# marker command remain
separate work.

Version 0.0.239 adds a [read-only joint-limit query](PHYSICAL_POSE_DIAGNOSTICS.md)
for an authored physical rig. Agents can select a cooked rest pose or a clip
time and see the requested orientation, any native fit and the correction for
each joint. The [Linux headless qualification](evidence/m2-physical-pose-diagnostics.json)
includes all 84 joint observations across six original Knight poses. The
diagnostic covers source poses. Live obstruction, support and recovery still
require simulation.

Version 0.0.238 lets a supported upright character return from physical
simulation to animation and controller movement. The first returned tick retains
the complete pose. The engine checks both feet and capsule clearance again
before transferring ownership. Gameplay can inspect a refusal through the CLI
or C#. [Recovery guide](PHYSICAL_RECOVERY.md).

The 26 selected native tests pass on both Windows and Linux. The C# fixture on
each platform passed 566 calls and 19 complete state comparisons, including
rollback, fresh-process continuation, walking and jumping. The existing Windows
NativeAOT character game also passed its original 741-call workflow on the new
engine. The imported Knight stayed in physics throughout a separate 60-tick
experiment. Its standing capsule intersected the floor during the low-speed
upright window. Imported recovery, balance and fallen-character get-up remain
open. [Qualification record](evidence/m2-physical-recovery.json).

Version 0.0.237 qualifies [target velocity on the imported character](PHYSICAL_TARGET_VELOCITY.md#imported-character-workflow).
The existing 104-field/656-byte NativeAOT game runs on native runtime 0.0.236
with a freshly authored enabled profile. Its complete workflow passes 838 RPCs,
28 verifier archives and fifteen whole-state pairs across two naturally closed
engine processes. An additional initial game checkpoint is also verified.
Five focused interval records compare requested targets against the original
GLB curves and calibration; fitted starts are independently checked where the
original pose satisfies the joint limits. This does not independently recreate
the fitting algorithm.

The [qualification record](evidence/m2-character-target-velocity.json) retains
the original failed wrapper: its file-list check omitted a provenance record.
A separate file-only audit validates that record through its content address
in the already pinned world and original authoring receipt. The native game
passed without a rerun; the wrapper's failure is unchanged.

Eight inspected NVIDIA Vulkan captures compare the same compiled game with
velocity tracking off/on at four fixed ticks. All sixteen verifier saves form
eight complete capture-purity pairs. Joint-target RMS error is lower in the
enabled branch at the two active checkpoints, and the limb poses visibly
differ. Both characters fall. These paused observations do not qualify smooth
continuous motion, balance, recovery, physical input or performance; no new
NativeAOT publication or export is claimed.

Version 0.0.236 adds opt-in [physical animation velocity tracking](PHYSICAL_TARGET_VELOCITY.md).
Joint drives can follow the motion between fitted animation targets as well as
their orientations. Both interval endpoints use the accepted playback commands,
so restarting or replacing a clip does not create velocity from an unrelated
previous pose. Transitions, layers, rate changes and limit fitting participate
in the sampled trajectory. Existing orientation-only behavior remains the default.

Complete interval state participates in rollback, inspection and physical save
extension 7, including dormant templates. CLI schema 130 exposes the motion;
the C# services interface remains epoch 7 with the same 496-byte prefix.
The [qualification record](evidence/m2-physical-target-velocity.json) covers
21 selected native tests on each platform, with a focused Linux rerun after
a test-only compiler portability fix. The physical-animation test checks 4,173
assertions and 153 complete archive pairs per platform. Separate legacy and
velocity CLI workflows pass 119 and 147 RPCs respectively on both hosts,
including 21 and 24 complete save pairs across three engine processes each.

The unchanged 0.0.235 Windows NativeAOT game also passes 741 RPCs, 25 verifier
archives and fourteen whole-state pairs on the new runtime, retaining all
104 fields/656 bytes. Its additional initial game checkpoint is also verified.
That compatibility run uses the orientation-only profile. This checkpoint has
no new imported-character velocity-mode, GPU or performance qualification.
The isolated moving-hinge math check reduces tracking error and lag under its
fixed inputs; it does not establish whole-body stability, balance or recovery.

Version 0.0.235 connects live animation targets to the playable
[Physical Character Yard](../examples/physical-character-yard/README.md).
Original Idle/Running_A clips can drive its fourteen joints, alongside the
existing Relaxed/Guard poses, individual strengths, localized hits and release.
Speed edits preserve the clip clock; restart and crossfade/inertial controls
are explicit. Menu requests wait for a playing tick, and the UI distinguishes
requested values from the previous committed observation.

The [qualification record](evidence/m2-character-animation-controls.json)
retains all 104 fields/656 bytes and complete physical/target histories.
Windows/Linux CoreCLR and Windows NativeAOT each pass 741 RPC calls, 25 complete
saves and fourteen whole-state pairs across two naturally closed engine
processes. New NativeAOT publication and actual 496-byte base-target callback
execution are separately verified. This sample adds no target-layer NativeAOT
coverage or save migration from its earlier 87-field image.

The 63-file Windows game exports through the public commands and passes the
same complete workflow after relocation: 747 RPCs, 25 saves and fourteen pairs
across two fresh `game stdio` processes. Its owned export-project path was
unavailable; other development files remained. Five inspected Vulkan UI frames
retain ten saves and five capture-purity pairs. Labels and controls are legible
in those 1280×720 views; four label rectangles extend beyond the viewport at
scale 1.25. These observations do not qualify every layout, physical input,
continuous motion, clean-machine deployment or representative performance.
The checks use native runtime 0.0.234; balance and recovery remain further work.

Version 0.0.234 adds independent [animation targets for physical characters](PHYSICAL_ANIMATION.md).
Original clips, layers, transitions and playback rates can continuously supply
joint-drive orientations while native physics owns the visible skeleton.
Each joint can follow animation or hold a manual target. Explicit `strict` or
`fit` policies preserve authored limits; complete target histories, sources and
samples participate in rollback and physical save extension 6. The CLI and C#
interface exposes the controls and committed diagnostics (schema 129,
services epoch 7 with an appended 496-byte prefix).

The [qualification record](evidence/m2-physical-animation-targets.json) separates
native math/authoring, actual runtime state, managed interface checks and compiled
gameplay. Windows and Linux CoreCLR each pass 378 literal RPCs, 24 complete saves
and twelve whole-state pairs across three naturally closed engine processes,
retaining all 54 fields/352 bytes. Windows also passes the selected 31 native
tests. The independent target-player fixture checks complete histories in
memory; the physical runtime fixture retains 248 files and 103 full archive
pairs per platform. Earlier failed test and verifier attempts remain recorded.

The unchanged imported Knight follows original Idle/Running clips through all
fourteen configured drives in the Linux workflow, with complete warm/cold
continuation. The existing 87-field NativeAOT character game also passes on the
new Windows host without rebuilding its 448-byte consumer. That record covers
retained-consumer compatibility; 0.0.235 separately qualifies the new native
base-target consumer. Active balance, protective stepping, recovery and
representative motion/performance qualification remain separate work.

Forty-two inspected Windows Vulkan frames compare identical target curves with
zero and positive drive strengths. The run retains 87 complete saves and 44
whole-state pairs; the captured limbs and body postures differ, but both
characters fall. These are paused 60 Hz simulation samples displayed at 10 fps,
not a continuous-motion or performance benchmark. A
[paired recording](PHYSICAL_ANIMATION.md#observed-imported-character-motion)
shows this bounded result.

Version 0.0.233 adds playable [character pose controls](../examples/physical-character-yard/README.md#joint-pose-controls).
The unchanged imported Knight can enter Relaxed or Guard poses through fourteen
joint drives, adjust individual strengths, receive localized camera-hit impulses
while driven, and release the active torques. Paused UI requests apply on the
next playing tick; requested and observed controls are shown separately.

The [qualification record](evidence/m2-character-drives.json) uses the existing
0.0.232 native runtime with matching managed tools. Windows/Linux CoreCLR and
Windows NativeAOT each pass 611 literal RPC calls, 31 complete saves and sixteen
whole byte/typed-state comparisons across three naturally closed engine
processes. All 87 gameplay fields/560 bytes remain present. Native publication
and execution pass separately; publication records controlled cleanup of one
owned MSVC telemetry helper after the publisher exited successfully.

Forty-three Windows Vulkan captures retain 89 complete saves and 45 whole-state
pairs. The HUD and both sampled sequences were visually inspected. Powered
joints retain more of the target posture, but both characters fall. The
comparison samples 60 Hz simulation at 10 fps; it does not measure real-time
smoothness or performance. This follow-up adds no balance, live animation-target
streaming, recovery, relocated-export or physical-device input qualification.

Version 0.0.232 adds opt-in [physical joint drives](PHYSICAL_DRIVES.md).
CLI and C# gameplay can set bounded joint-relative orientation targets and
strengths after physical takeover. Capped internal torques work alongside
contacts, joint limits and passive response; disabling all drives retains
physics ownership. Complete saves and rollback include drive controls.
The gameplay interface appends three callbacks to its existing prefix
(epoch 7, 448 bytes); world schema is 128.

The [qualification record](evidence/m2-physical-joint-drives.json) separates
native math, authoring, physics, managed wire contracts and actual CoreCLR
execution. On each platform the new native runtime fixture passes 18,245
checks and 85 complete archive pairs. Windows and Linux CoreCLR each pass
338 RPC calls, 26 complete saves and thirteen full byte/typed-state comparisons
across three naturally closed engine processes, retaining all 42 gameplay
fields. Same-image reload preserves values with explicit revision/checksum
changes; it is not a changed-code iteration benchmark. Earlier failed build,
fixture and verification attempts retain their separate verdicts.

The unchanged 0.0.231 NativeAOT character game also passes on the new Windows
host: 277 RPC calls, ten complete saves and six whole-state pairs retain all
61 fields across three naturally closed engine processes. This checks the
older 424-byte consumer on the appended 448-byte interface; it does not
qualify new drive controls through NativeAOT.

That checkpoint did not yet stream animation targets, balance a character,
generate protective steps or recover to animation. Its evidence adds no
rendered motion-quality or representative performance qualification.

Version 0.0.231 adds a playable [Physical Character Yard](../examples/physical-character-yard/README.md#play-the-sample).
Compiled C# connects independent first-person movement, original Idle/Running_A
animation, stopped-foot grounding, camera hit regions, localized impulses and
passive physical takeover. Menu, Save/Load and Retry retain explicit state.

The [qualification record](evidence/m2-playable-physical-character.json) uses
the existing 0.0.230 native runtime. Windows and Linux CoreCLR each pass 722
literal RPC calls, 25 complete saves and thirteen complete byte/typed-state
comparisons across three naturally closed engine processes. A Windows player
run adds five inspected Vulkan captures at 1280×720 with 4× MSAA and four short
elapsed-play intervals. The public launcher also passes its native menu and
checkpoint controls. These observations do not qualify physical-device input,
motion quality or representative performance.

Windows NativeAOT publication and actual native gameplay pass separately.
The published module is adopted and exported through the public CLI; the
relocated bundle's own executable and gameplay pass complete warm/cold
animated and passive continuation while the owned export-source path is
unavailable. Publication required controlled cleanup of one owned MSVC
telemetry helper after the compiler exited successfully; that forced cleanup
and four earlier failed attempts remain explicit in the record. A separate
three-tick standalone replay presents four Vulkan frames and an inspected
welcome capture from the relocated native bundle. The sample
does not provide active balance, get-up recovery or a new fresh-agent run.

Version 0.0.230 fixes the [grounded save compatibility gap](GAMEPLAY_SAVES.md#grounded-save-compatibility).
Restoration validates recomputed procedural diagnostics within narrowly defined
numerical bounds and retains the original poses, diagnostics and history.
Saved controls, native physics, support identities and ownership checks stay
exact. Failed simulation and structural edits also retain the complete original
presentation transforms after rollback. Save formats, schema 127 and gameplay
epoch 7 with its 424-byte services prefix are unchanged.

The [qualification record](evidence/m2-grounded-save-portability.json) passes
53 selected Linux CTests and fourteen Windows native executables. On each
platform the grounded fixture passes 8,534 checks, including 56 new malformed
terminal cases and three explicitly synthetic rounding/rollback controls;
the unchanged manual-IK fixture passes 3,861 checks. One existing optional
nested Linux source-asset case was skipped. Original 0.0.229 saves restore in
both directions between Windows and Linux: each run retains 260 literal RPCs,
ninety complete output saves and 74 complete byte/typed-state comparisons across
six naturally closed engine processes. Continuation comparisons run within the
destination platform; future cross-platform bit identity is not qualified.
The original failures remain recorded, including the rollback defect found by
the first complete-state follow-up. These bounded character fixtures do not
qualify arbitrary saves, motion quality or representative performance.

Ten Windows Vulkan captures also preserve the complete original Windows saves,
pass 448 independent depth samples and reproduce five complete images after
fresh-process load. All five stills were visually inspected. A separate
Linux-origin render preflight failed before capture at exact physical-diagnostic
equality: 86 recomputed float leaves differ, while all original node/frame joins
pass. The save-portability tests separately preserve that original archive
exactly. This diagnostic comparison remains failed; the passing rendered cohort
qualifies restoration within Windows, not cross-platform diagnostic bit identity.

Version 0.0.229 [qualifies an original grounded character](evidence/m2-character-grounded-handoff.json).
The unchanged CC0 Knight combines two planted feet, a small resolved controller
movement and transfer of its corrected pose into fifteen physical bodies.
Separate Linux and Windows runs each pass 1,355 RPC calls, nineteen complete
observations, sixteen saves and eleven complete archive pairs across three
naturally closed processes. Independent checks cover the original geometry,
all 57 nodes, contact anchors and thirty corrected momentum-history rows.

Ten Windows Vulkan captures on the RTX 4070 Laptop GPU match independent source
geometry at 448 depth samples and reject 128 stale-palette samples. Five complete
images match after fresh-process reload. Twenty complete saves bracket capture;
ten before/after and ten source-to-before comparisons have no excluded state.
The five poses were visually inspected. These are 640×480 single-sample stills,
not normal-speed motion, gait, active balance or performance qualification.
The measured runtime is 0.0.228; schema 127 and the gameplay ABI remain unchanged.

At that checkpoint, a Linux-produced grounded save was rejected by Windows's
exact generated-IK replay validation. Independently observed orientation
components differ by 1–4 floating-point ULP. That failure remains recorded,
alongside the later cooked-vertex-count verifier failure; the 0.0.230 reader fix
and separate cross-platform qualification are described above.

Version 0.0.228 [qualifies grounded handoff on Windows and CoreCLR](evidence/m2-grounded-physical-handoff-windows.json).
The Windows CPU cohort passes 52 native executables, four owned inertial-save
lifecycle commands and three CLI protocols. The new C++ callback fixture passes
ten groups and 7,895 checks, retaining 324 complete files and 119 complete
roundtrip pairs. Five older Python protocols with source-relative scratch paths
remain excluded from this Windows cohort; the selected Linux record stays
separate.

A new [compiled C# fixture](../tests/managed_grounded_handoff_gameplay/README.md)
passes on both Windows and Linux CoreCLR with all 116 typed fields/920 bytes,
2,079 RPC calls, 46 complete saves and 27 complete byte/typed-state pairs per
platform across three sequential engine processes. Actual moving-support
contacts, planted anchors, staged requests, prepared point/oriented reads,
callback failure rollback, support retirement and native body-generation reuse
are joined to retained native diagnostics. Live game-owned support bindings are
cleared on despawn while native historical contact identities remain intact.
The original four failed fixture runs remain failed. This checkpoint preserves
schema 127, gameplay epoch 7 and the 424-byte optional services prefix; the
production runtime behavior is unchanged from 0.0.227. Imported-character
composition, new-feature Native AOT, rendering and representative performance
remain separate qualification work.

Version 0.0.227 adds opt-in [grounded physical handoff](GROUNDED_PHYSICAL_HANDOFF.md).
Automatic contacts and planted-foot corrections feed the completed pose and
momentum transferred to physics. Captured decisions, prior controls, requested
multipliers and actual native ray/support observations retain their original
tick; physical characters do not probe or retarget old anchors when a platform
moves or retires. Physical extension 4 also retains an animated capture for
immediate takeover after cold loading. Other animated rigs keep grounding.

The [Linux headless record](evidence/m2-grounded-physical-handoff.json) covers
ten native feature groups and 7,895 checks with an actual compiled C++ gameplay
callback, within a passing selected 50-test cohort. Its 324 complete archive
files include twelve negative inputs and 119 whole warm/cold pairs.
Complete saves cover moving supports, both support-retirement timings,
mixed manual/grounded slots, rollback, nonidentity births and seven noncontact
scenarios. Coherent foreign-body-ID and raw-normal negative tests first exposed
acceptance bugs, then passed the same frozen assertions after the fixes;
the original failed records remain failed. The new combined policy's Native AOT,
rendered imported-character quality and representative performance qualification
remain separate follow-ups.

Version 0.0.226 [qualifies procedural handoff on Windows](evidence/m2-procedural-physical-handoff-windows.json)
and adds a compiled C# consumer on Windows and Linux. The Windows run passes
51 native executables, four owned inertial-save lifecycle commands and three
CLI protocols. Its actual C++ callback suite passes twelve groups and retains
192 complete snapshot files with 93 complete roundtrip pairs. Five older Python
protocols with source-relative scratch paths are excluded from this Windows
cohort; the earlier Linux 49-test result remains separate.

Each CoreCLR run passes 855 literal requests across three fresh, naturally
closed CLI processes, retaining all 80 gameplay fields, thirty complete archives
and seventeen whole-save comparisons. The callbacks exercise joined planned aim,
point/oriented IK, delayed writes, activation, history, failure rollback and
future continuation. Windows DLL import/export checks and static runtime linking
are recorded separately from actual callback execution. These are analytic
headless fixtures; new-feature Native AOT, rendered humanoid motion/contact
quality, physical input and representative performance remain open.

Version 0.0.225 adds opt-in [manual-IK ownership](PHYSICAL_RIGS.md#manual-ik-ownership)
for linked physical rigs. Animated chains solve normally; takeover consumes the
last committed corrected pose and momentum. Callback node and IK observations
share a pure candidate under prepared actor input. Passive source clocks/scales
continue while diagnostics retain their original animated tick. Physical
extension 3 joins the complete historical terminal to current clock continuation
and the frozen motor frame. Separate child cameras remain supported; camera
sidecar writers on the driver, wrapper or model nodes reject with this policy.

[Linux qualification](evidence/m2-procedural-physical-handoff.json) passes twelve
native feature groups, including an actual compiled C++ gameplay callback, and
a 49-test animation/physics regression cohort. The existing original-character
workflow also passes with 1,376 literal RPCs, eighteen complete archives and
eleven complete warm/cold pairs across three naturally closed owners. Earlier
failed startup, donor-record and spawned-frame checks retain their original
verdicts; exact equality and numerical bounds were not relaxed. The Windows and
CoreCLR follow-up is recorded above. Native AOT and rendered-character
qualification, root-motion coordination, active balance and
recovery remain open.

Version 0.0.224 integrates the original Knight's virtual movement, capsule
stance, imported crossfades and full-body physical takeover in one shared world.
The [example workflow](CHARACTER_CONTROLLER_HANDOFF.md) preserves all 57 source
nodes and 76 takes. Each Windows/Linux run passes 1,376 requests, 18 complete
archives and eleven whole-state comparisons across three naturally closed
processes. Actor-composed source FK, source scales, committed momentum and
held-input suppression are checked independently of the animation sampler.

The separate [Vulkan record](evidence/m2-character-controller-handoff.json)
captures all original meshes/materials at six poses and repeats restored
takeover/future poses. Ten captures pass 608 ordered device-depth samples,
including 32 stale-palette witnesses per changed-pose capture. Twenty-one whole
archive comparisons verify cold/warm restoration and capture purity; four BMP
pairs match completely. The first capture run remains failed after its storage
monitor attempted to open an exclusively locked live file. Its successor uses
metadata for size accounting with the same bounds and explicit content hashes.
These are selected single-sample still-image checks, not production motion,
contact fitting, active balance, recovery, physical input or performance proof.

Version 0.0.223 fixes mutable RPC history in the physical-workflow recorder and
requires complete literal request/reply joins before accepting the handoff
fixture. [Windows qualification](evidence/m2-controller-handoff-windows.json)
executes the retained 0.0.222 native image: all 35 selected native tests return
success, followed by separately recovered CLI and compiled CoreCLR workflows.
Independent review reopens 25 whole saves and 12 complete byte/JSON pairs across
584 managed-workflow requests. A fresh Linux handoff run also verifies its
complete streams and saves. The original Windows campaign remains failed at its
audit step: request 15's retained parameters had been changed by a later caller
edit. Its literal files, replies and saves remain intact. This also corrects
the earlier Linux handoff report's request-history claim; historical evidence
is preserved. Rendered humanoid quality, physical input and new-feature AOT
remain separate qualification.

Version 0.0.222 adds opt-in one-way virtual-controller to physical-rig ownership.
Valid held controls are superseded at takeover, the capsule keeps its ID outside
broadphase, and the actor/camera follow solved physics with captured heading.
Joined callback actor/camera/HitRegion observations preserve prepared caller aim
without mutating native pose history before the decision. A separate inspection
operation labels ownership and historical support; physical extension 2 retains
complete off-world proxy, motor, support and follow witnesses through cold saves
and rollback. [Contract and Linux evidence](PHYSICAL_RIGS.md#controller-handoff)
cover the supported graph and phase boundaries. Root motion/IK coordination,
recovery, production humanoid quality, new-feature Native AOT and rendered
qualification remain separate. Windows CPU evidence is recorded above.

The [0.0.222 evidence](evidence/m2-controller-handoff.json) records 36 passing
Linux native/contract suites and a separate five-case motion suite. Actual CLI
workflows retain 1,927 requests across ten naturally closed processes, including
the new 52-field compiled CoreCLR consumer. Independent review reopens 44 whole
save files and rejoins 21 complete byte/JSON pairs. Five additional cold restores
and forty future-save pairs are native-test assertions, separately scoped from
those reopened files. Earlier failed authoring, proxy-math and stair-precondition
attempts retain their original verdicts.


Version 0.0.221 separates native character-input calculation from its existing
motor commit boundary and shares absolute solved-wrapper calculation between
physical publication paths. A pure fixed-heading actor-follow planner preserves
local scales and reconstructs the absolute solved wrapper without moving it
twice. [Linux qualification](evidence/m2-character-input-planning.json) passes
nineteen selected native suites, including 4,522 follow-math checks. The real
0.0.220/current comparison passes 893 requests, twenty complete observation
pairs and four complete byte/JSON save pairs across both controller backends,
optional stance and a moving support. Four CLI processes close naturally;
fresh old/current owners restore the original old-image save and continue
identically. That checkpoint did not enable a runtime controller link; the
0.0.222 integration above adds that ownership boundary; the separate Windows
record above qualifies its selected native and CoreCLR paths.


Version 0.0.220 adds an explicit `skeletal_bounded_scale` physical frame for
small source-scale changes during animation composition. Every original node
retains its actual composed scale within the authored positive relative bound;
metric physics proxies and the earlier strict policies remain unchanged.
[The frame contract](PHYSICAL_RIGS.md#bounded-source-scale-composition) defines
initialization, passive sampling and rejection. Additive layers and inertial
corrections are checked after composition, and an out-of-bound tick rejects the
complete batch. Cold saves additionally require exact reconstructed scale
witnesses for every affected `RigNode`. The C# services prefix is unchanged;
native C++ configuration consumers must rebuild.

[Linux qualification](evidence/m2-bounded-skeletal-scales.json) composes 42 passing
controls from the original failed cohort with the separately passing corrected
Runtime suite and descriptor check. The original two failed test attempts remain
failed: their scale oracle assumed ideal double-precision keys rather than the
fixture's actual float32 keys and key times. No tolerances or state comparisons
were relaxed. Thirty-six cases independently validate the actual emitted schema.

The original Knight then passes a 1,292-request shared-world workflow: Idle to
Run to Death_B crossfades, passive takeover during the second fade, 21 complete
node observations, fifteen archives and eight complete warm/cold archive pairs
across three sequential engine owners. Independent source sampling reproduces
all 3,591 observed scale axes exactly; saved scale witnesses also match every
node. The declared source-arithmetic guard remains four ULPs. A separate unchanged
two-part Native AOT consumer passes its 450-request, 33-field workflow on the
same Linux host. This does not qualify imported-character Native AOT, Windows
execution or rendering by inference from those Linux runs.

Separate [Windows qualification](evidence/m2-bounded-skeletal-scales-windows.json)
passes 35 sequential commands: all 29 selected native suites plus publisher,
CLI, current CoreCLR, retained-game and two original-character workflows.
The shared-world sequence independently passes 1,292 requests, fifteen archives
and eight complete archive pairs. The current two-part CoreCLR consumer retains
all 33 typed fields; the earlier perception consumer retains all 55. All 51 Job
processes close without forced cleanup. The selected compiler cohort contains
31 PE images and core; thirteen other cache images keep their older identities.
These checks remain separate from rendered qualification, full-body compiled
gameplay, active control and representative performance.

Version 0.0.219 adds an opt-in `skeletal_fixed_scale` physical frame for imported
skeletons with initialized positive nonuniform local scales. It preserves those
exact scales and original affine origins, uses logical quaternion-chain axes for
rigid proxies, and recovers solved translations through full parent-affine
transforms. The omitted/default frame retains the earlier uniform-scale behavior.
Later local-scale changes reject; this does not admit arbitrary scale animation,
controllers, root motion or IK on physical owners.

[Linux qualification](evidence/m2-skeletal-physical-rigs.json) passes 40 selected
CTest checks in one cohort and the original licensed
[Physical Character Yard](../examples/physical-character-yard/README.md) workflow.
Separate Idle and Running_A worlds preserve the complete 76-take Knight library,
compare all 57 nodes with original source FK after six playing ticks, transfer
15 bodies to native physics, apply an offset hit and verify fall, settling and
wake on stairs or a slope. The 758-request workflow retains eighteen complete
archives and eight whole-byte pairs across warm/cold restore and future
continuation, with four naturally closed CLI owners. Independent saved-pose
history checks cover COM and angular finite-difference velocities; the first
solver tick checks aggregate linear momentum with gravity and drag. A failed
verifier attempt omitted detailed parts in its query; its original verdict
remains failed.

The same Linux host also passes the retained 0.0.218 Native AOT consumer's
450-request, 33-field workflow and five complete-archive pairs. That consumer
uses the earlier two-part uniform-scale fixture, not the imported humanoid.
[Windows qualification](evidence/m2-skeletal-physical-rigs-windows.json) separately
passes 31 sequential checks: 26 compiled native tests, one three-test publisher
check, CLI, CoreCLR, retained-game and full-body workflows. The original humanoid
again passes 758 requests, eighteen archives and eight complete archive pairs.
The current CoreCLR consumer and retained earlier consumer keep their original
compiled bytes. The selected Windows compiler cohort contains 28 PE images and
core; thirteen other cache images retain their earlier identities.

Separate [Windows Vulkan qualification](evidence/m2-skeletal-physical-rigs-rendering.json)
passes eleven captures. Eight diagnostic frames isolate the original weighted
right-arm mesh, retaining the complete skeleton and physics, and compare its
source-derived skin/projection against actual pixels. Fifteen complete archive
pairs and four whole-BMP pairs cover capture immutability, warm/cold restoration
and future continuation. Three separately authored original-material views keep
all fifteen original meshes; visual review shows the character falling onto the
steps and settling. Still images do not establish motion/contact quality. The
first full-mesh diagnostic remains failed after its stale-palette visibility
control found no exposed witnesses; the isolated-arm test does not regrade it.
Active balance, controller transfer, full-body C#/Native AOT and representative
performance remain unqualified. The sample's remaining proxy overlaps and
T-pose neutral bias are explicit tuning limits, not evidence of production
humanoid quality.

Version 0.0.218 adds opt-in [physical rigs](PHYSICAL_RIGS.md): calibrated primitive
proxies, explicit mass and inertia, joint limits, soft response and neutral-posture
forces. Animation can transfer its final committed pose and momentum to passive
physics; localized impulses and solved-bone publication share the native runtime.
CLI inspection and an optional 424-byte C# extension expose the same state.
Earlier service prefixes and absent-feature save layouts remain supported.

The omitted/default frame requires a rigid uniform-scale rig. Both frames keep
physical ownership separate from character controllers, root motion, IK and
descendant ordinary colliders. They supply passive takeover; active balance,
recovery and coordinated controller transfer remain additional work. General
save upgrades reject physical snapshots. Variable-scale animation, active
reactions and dedicated editor tools remain required work toward the production
character workflow.

[Qualification](evidence/m2-physical-rigs.json) covers native momentum, final skin
palettes, complete cold-save continuation and lifecycle rollback. Linux composes
23 selected native suites from retained cohorts; Windows passes all 23 selected
native tests. Both platforms pass the 76-request CLI workflow and a real CoreCLR
consumer with 450 requests, all 33 typed fields, 75 native boundary comparisons,
eleven complete archives and five whole-byte pairs across two naturally closed
owners. An unchanged earlier bridge/game also passes its independent workflow;
104 recorded managed ABI check descriptions use synthetic callbacks.

Six Windows Vulkan captures qualify physical skin publication on a two-part
analytic ribbon, with independent skin/projection occupancy checks, nine complete
archive pairs and three whole-BMP pairs across warm/cold restore and continuation.
All captured submissions retire with zero renderer validation errors. Visual
review confirms the simple ribbon's bend and deformation; this does not establish
production humanoid motion, active control or representative
performance. Original failed Linux cohorts, managed-wire attempts, the Windows
live-census monitor and the pre-GPU emissive-recipe rejection retain their failed
verdicts.

A separate [Linux Native AOT run](evidence/m2-physical-rigs-native-aot.json)
passes the same 450-request, 33-field gameplay workflow, eleven complete archives
and five whole-byte pairs. The loaded native export reports dynamic code support
and compilation disabled. Its original publisher exited zero, but the publication
supervisor rejected an adopted zero-exit descendant; that attempt remains failed.
The finished artifact was independently admitted and executed under a naturally
closed owner. Windows AOT, standalone export and clean-machine delivery for this
physical gameplay workflow remain separate checks.

Version 0.0.217 adds opt-in [procedural-sky environment lighting](ENVIRONMENT_IBL.md)
with diffuse convolution, roughness-prefiltered reflections and a split-sum BRDF
lookup. Its 581,600-byte full texel profile is cached by gradient, reused across
gain/exposure/camera changes and released on disable. Resource preparation is
synchronous; local reflections, geometry-aware GI and continuous asynchronous
sky updates remain open. Dedicated Inspector controls remain additional work.

[Qualification](evidence/m2-environment-ibl.json) covers 162 Vulkan captures across
forward 1×/4× and deferred 1× on both laptop GPUs, 102 independent radiance oracles
and 54 whole-image controls. Linux and Windows each pass six authoring/persistence
methods with 229 recorded requests and thirteen Client world owners. Complete
serial/two-worker bake equality and retained native/lighting checks also pass.
A separate read-only review compares all 64 retained images and complete capture
records with their original 0.0.211 results. Its original monitor remains failed
after indexing an optional field; both native producers passed. The first IBL
capture attempt also remains failed after an invalid copied foreground identity;
only that fixture identity was changed for the successful runs. These are small
correctness fixtures. Concurrent Unity development prevents a controlled
performance claim from their timing observations.

The optional [Poima.Ai package](../packages/ai/README.md) adds bounded cone/yaw/pitch
sight, native closest-hit occlusion and explicit last-seen memory. The compiled
[Perception Yard](../examples/perception-yard/README.md) passes the stronger
independent verifier on Linux headless and Windows CoreCLR: each run has 176
requests, all 55 typed fields, 42 observations, nine complete checkpoints and
five whole-archive byte pairs across rollback, warm/cold restore and continuation.
All four memory timestamps are predicted from native tick receipts and analytic
visibility. Eight synthetic managed groups separately pass 392 checks; they are
not native evidence. The original output-directory setup failure and earlier
narrower verifier result remain preserved. Hearing, cover/squad behavior, sample
Native AOT, rendered/physical interaction and production scale remain open.
[Evidence](evidence/m2-npc-perception.json) distinguishes those scopes.

Version 0.0.216 adds opt-in [directional contact-hardening shadows](SHADOWS.md#directional-contact-hardening).
Authored emitter size controls bounded spatial filtering; existing filter defaults
remain unchanged. Point and spot lights use the fractional reference path.
The filter uses sixteen blocker reads and up to sixty-four comparison reads per
evaluated cascade, a 2–16 texel filter radius and an 18-texel directional guard.
Its resolution floor, search/radius caps and local-light fallback are explicit.

[Qualification](evidence/m2-contact-shadows.json) covers 300 analytic/control
captures across forward 1×/4× and deferred 1× on both laptop GPUs, plus strict
authoring, frozen-lighting and complete-save checks on Windows and Linux.
Sixty-four instancing images match their older reference bytes. Four matched
old/current fractional-filter cohorts pass 32 legacy image comparisons and
twelve explicit-default comparisons. Two original Knight saved-pose captures
preserve four complete archives and two whole-byte pairs.
The retained compiled projectile game also passes 90 RPCs, all 47 typed fields,
seven complete archives and four whole-byte pairs across warm and fresh owners.
Its existing LatestPatch configuration admits the newly installed .NET 10.0.13;
the new qualification pins those dependencies separately from the old cohort.

Separate fixed-scene cost cohorts meet the selected budgets: nearest-rank p95
of eight signed paired block-p95 shading differences is 0.22016 ms at NVIDIA
1080p and 0.54328 ms at AMD 720p. These are small-fixture measurements, not game
frame-time or general character-motion guarantees. A failed legacy-check monitor
run remains failed; its replacement corrects a live filesystem-scan race and
passes the same rendering assertions. Shadow caching, GI and broader production
rendering remain open.

Version 0.0.215 records a [fresh imported-character workflow](evidence/m2-agent-character-fresh.json).
One Codex CLI session authors new compiled C# gameplay from generic docs/SDK
sources and an unchanged licensed Knight library, using the installed 0.0.214
Windows runtime and matching compiled authoring pack. Its original owned turn
publishes, adopts and exports without a supplied game implementation. Four
failed script lifetimes and a rejected selector remain recorded; recovery occurs
within that original turn.

Independent native verification passes 4,151 RPCs and 1,345 causal ticks across
warm source, fresh source and relocated bundled-host execution. Four immediate
117,845-byte checkpoint probes match complete bytes and typed state without
exclusions. Six settled observations compare all 57 nodes against the original
animation curves. The intact library retains all 76 takes. The exported game
finishes with its original workspace, source-input and export paths unavailable;
its owning Windows Job closes empty and unforced before exact restoration of
the complete 688-file workspace/export inventory.

Separate installed-tool checks qualify a newly published Native AOT consumer
with 895 RPCs, 18 complete archives and eight whole-byte pairs, plus an 83-RPC
exported-game transport check. Ordinary tool-owned Windows cache directories
are prepared before publication; earlier junction/inspection-sidecar failures
retain their original verdicts. The fresh result closes the selected handoff
requirement for this library. It does not establish general Mixamo/exporter
compatibility, physical input, clean-machine delivery, production performance
or whole Alpha completion. The runtime/artifact identities in the evidence
remain 0.0.214; the source checkpoint is 0.0.215.

A separate nonfocusable background run captures the unchanged exported game
at its Ready menu and after Begin plus thirteen zero-input ticks. Both NVIDIA
1280×720 MSAA4 readbacks have presented frames and zero NVRHI errors; the
35-RPC owner closes naturally with its three-process Job empty and unforced.
All 942 original case files remain unchanged. The first visual setup stopped
before launching the worker/game because of a trampoline argument error; its
failed record remains. These are renderer readbacks with a display, not
offscreen rendering, physical-input checks or production graphics evidence.

Version 0.0.214 adds optional Boolean `read_only` to
[`input.inspect`](INPUT_PROFILES.md), preserving profile summaries and validation
without a writer-lock sidecar for immutable or quiescent files. Ordinary
inspection retains cooperative locking; an explicit `false` cannot downgrade
a packaged read-only host. The option does not synchronize with writers or
establish atomic concurrent reads.

[Mutation discovery](WORLD_SERVICE.md) recognizes valid `dependentRequired`
constraints, restoring compact Camera, Transform and AnimationRig selection
while preserving complete selected branches and transaction envelopes.
Malformed declarations and existing reference, dialect, discriminator and
conditional guards remain conservative. The same native Transform request falls
from 86,522 to 2,922 wire bytes; this measures response size, not agent token
usage or iteration latency.

Linux passes 54 Python methods and four native suites. Windows passes three
native suites and 19 of 20 input-profile methods; the symbolic-link setup skips
with WinError 1314, while hard-link checks and all four new inspection methods
pass. Accepted owners close naturally and the Windows Job is empty and
unforced. The original three failed regression cohorts remain failed; the final
production fix preserves the original strict narrowing assertions. The preceding
fresh character workflow remains unqualified after an empty inspection-lock
sidecar changed its file membership. [Evidence](evidence/m2-inspection-controls.json)
keeps these scopes separate; this checkpoint does not close fresh character
intake or the broader Alpha gates.

Version 0.0.213 adds optional native [planted-foot locking](FOOT_PLANTING.md).
Calibrated soles retain support-local anchors as a character or static/kinematic
support moves. Fresh surface validation, explicit release/rearming and cached
diagnostics avoid silent retargeting or repeated failed-stance reacquisition.
Sampling jobs join before physical support reads and contact probes.

Six new native groups pass on Linux and Windows, including translated/yawed/
tilted supports, authored shape scale, partial weights, complete cold saves and
later-Tick whole-batch rollback. Eleven retained Linux suites and nine Windows
native executables pass. Each platform's unchanged original Knight workflow
passes 127 literal RPCs, nine geometric observations, seven complete archives
and four whole-byte pairs across two naturally closed owners. All 76 original
takes remain intact; the selected contact pose is Idle, not every take.

The retained compiled projectile consumer passes 90 RPCs and all 47 typed fields
on each platform. A separate Linux check preserves an original 0.0.198 v7 save
and its continued state with the original compiled consumer/bridge/SDK. Two
1280×720 MSAA4 NVIDIA captures preserve four complete before/after archives and
two byte-identical pairs. Accepted Windows Jobs close empty and unforced.

Opted-in sessions use nested animation-state v10; nonplanting encodings and
earlier inspection shapes remain intact. C# services remain 400 bytes; native
C++ layouts require rebuilding. The initial Linux fixture enum compile failure
remains recorded. [Evidence](evidence/m2-foot-planting.json) does not qualify
gait detection, whole-shoe collision, pelvis/full-body balance, dynamic supports,
inertial forced release, production crowds, new AOT/export, fresh-agent character
intake or broader Alpha closure.

Version 0.0.212 adds optional [finite-speed projectiles](PROJECTILES.md):
constant-acceleration sphere flight, bounded curved-path sweeps, explicit
impact/lifetime state and saved continuation over the existing native capsule
service. [Projectile Range](../examples/projectile-range/README.md) exercises a
1,200 m/s thin-wall hit, a sphere graze missed by its centre ray, initial overlap,
gravity and a partial final lifetime step. Its bounded kinematic marker trails
the authoritative saved trajectory.

The package and compiled sample build; eight pure groups pass 444 checks,
including a warmed zero-allocation provider loop. Linux and Windows CoreCLR
each pass 90 literal RPCs, all 47 typed fields, twelve observations, seven
complete native checkpoints and four whole-byte pairs. Second-Tick failure
rolls back the full batch; same/fresh-process saved flight continues identically.
Windows also passes two 1280×720 MSAA4 Vulkan captures with four complete archives
and two byte-identical capture pairs. Accepted native owners close naturally;
Windows Jobs are empty and unforced.

These checks reuse qualified native 0.0.211 hosts and the matched 400-byte SDK;
no native ABI or save-format change is needed. The original sample panel-text
validation failure remains recorded, followed by the narrowly corrected source.
[Evidence](evidence/m2-projectiles.json) does not qualify exact parabolic time of
impact, moving-target relative CCD, penetration, ricochet, projectile pooling or
production-scale performance. This consumer's AOT/export, physical interaction,
fresh-agent authoring and wider Alpha gates remain separate.

Version 0.0.211 adds [ordered draw instancing](DRAW_INSTANCING.md) for compatible
adjacent camera, shadow-view and first-person foreground geometry. Objects retain
independent transforms and scalar materials. Strict `draw_instancing` controls
select batching or direct reference submission; completed diagnostics keep
instance counts and separately expose actual geometry command counts.

Linux and Windows pass six portable planner groups with 1,969,893 checks. Eleven
selected Linux suites pass across the initial and corrected-schema records,
including 1,365 discovery responses across six session scopes. The retained
compiled weapon workflow passes 204 RPCs, all 33 typed fields, eight whole
checkpoints and four byte-identical pairs. Windows passes seven native executables.

AMD and NVIDIA each pass 32 new captures and sixteen exact whole-RGB/available
probe pairs. A controlled 1,024-object case keeps all instances while reducing
camera commands from 1,024 to one; separate shadow and 4× foreground batching
also execute. Retained alpha, reconstruction and motion fixtures pass another
450 captures, for 514 total. Accepted Jobs close empty and unforced.

Original test-camera, linker-configuration and unsupported empty-index fixture
failures remain recorded. Corrected test-only binaries have separate build and
preimage witnesses; the successful native engine/core/shader build is unchanged.
[Evidence](evidence/m2-render-instancing.json) does not establish GPU-resident
updates, indirect/occlusion/LOD rendering or a frame-time improvement. Native C++
consumers require rebuilding; C# services, gameplay saves and cooked formats are
unchanged. Broader scene scale, installed delivery and Alpha gates remain open.

Version 0.0.210 adds optional [weapon actions](WEAPON_ACTIONS.md): semi-auto,
automatic and burst fire, separate magazine/chamber/reserve accounting, and
interruptible reload/equip phases. The [compiled range](../examples/weapon-actions/README.md)
drives native hits and separate aim/visual recoil only from accepted shots.
The package, sample and eight pure groups compile and pass, including 137,286
checks of timing, conservation, validation and complete caller-state replay.

Linux and Windows CoreCLR workflows each pass 204 original RPCs, 25 state
observations, eight complete checkpoints and four whole-byte equality pairs,
preserving all 33 typed gameplay fields. They cover actual target hits,
interrupted transfers, empty fire, burst cancellation, queued paused controls,
a second-tick fault with full batch rollback and fresh-process mid-reload
continuation. These runs use the qualified 0.0.209 native engines and matched
400-byte SDK/bridge; no native API or gameplay ABI changes are needed.
Accepted owners close unforced. The first Linux attempt remains failed after
an unsorted input-action request; the corrected test changes only request order.
[Evidence](evidence/m2-weapon-actions.json) separates pure helper checks from
native execution. Attachments, multiple-weapon inventory, weapon clips,
Native AOT shipping and physical interaction remain separate work.

A separate NVIDIA Vulkan check restores the ready and mid-reload saves, renders
two 1280×720 MSAA4 observations with native HUD/controls, and retains four full
archives and two exact capture-before/after byte pairs. No gameplay ticks or
camera/source edits occur. The first capture owner remains failed after trying
to hash a live exclusive lock; the successor keeps strict closed inventories
and uses metadata for active size bounds. These images qualify controlled
presentation, not physical input or production artwork.

Version 0.0.209 adds [alpha-masked materials](MATERIAL_ALPHA.md) through glTF/GLB
intake, cooked models, authored inspection and guarded live adoption. Nondefault
alpha settings use model version 5; default opaque encoding remains unchanged.
Linux passes thirteen selected native suites plus two fixture setup records.
The codec fixture passes six groups, 280 checks and 68 retained rejections on
both platforms. The alpha protocol passes 197 RPCs, fifteen complete archives
and six byte-identical pairs on Linux and Windows. The retained compiled FPS
game also passes its 237-RPC Linux workflow with all 59 typed fields and five
complete byte pairs.

Windows passes six native executables. AMD and NVIDIA each pass forward 1×/4×
and deferred 1× cutout probes, including foreground coverage, depth, normals,
weighted motion and matching shadow holes: ninety new captures in total.
Unchanged opaque reconstruction and motion fixtures pass another 360 captures.
Separate imported-world checks on each GPU pass 67 RPCs, nine actual captures,
eighteen complete archives and ten whole-byte pairs. Authored, live-adopted and
source-removed cold captures match exactly, with independently checked visible
holes. Accepted Jobs close unforced with no remaining processes.

Inspector alpha controls compile; displayed interaction remains separate.
Masking is hard clipping, including at MSAA4. Coverage-preserving mips,
alpha-to-coverage, blended transparency, dense foliage and masked reconstruction
quality remain open. Texture holes do not alter physics geometry. Original
compiler, fixture and monitoring failures remain recorded separately from the
accepted runs. [Results and reproduction](evidence/m2-material-alpha.json).

Version 0.0.208 adds read-only [capsule overlap/sweep queries](CAPSULE_QUERIES.md)
and optional authored [foreground clearance](VIEWMODEL_CLEARANCE.md). The runtime
constrains the configured envelope against current physics after effect
interpolation, without changing aim, logical transforms or saved offsets.
Blocked anchors/final contacts explicitly suppress foreground draws; exhausted
query budgets report unknown rather than clear. The C# extension negotiates
independently through an appended 400-byte host services table, retaining older
views. Linux passes fifteen selected suites and 102 managed wire checks. The
new capsule-only CoreCLR consumer passes 72 RPCs, eight complete saved archives
and four byte-identical pairs across all 22 typed fields on both Linux and
Windows. The unchanged FPS consumer also passes its 237-RPC Linux workflow,
retaining all 59 fields and five complete byte pairs.
Windows passes seven selected native executables. A separate AMD Vulkan run
passes 85 RPCs, four 640×360 MSAA4 captures and three complete byte comparisons
across all 59 fields. It checks fractional recoil presentation, frontal and
volume-edge retraction, a centre-ray miss that the capsule catches, and explicit
blocked-anchor suppression. Host, connector and enclosing Jobs close naturally.
The first Linux protocol run remains failed: its intentional fault was scheduled
one callback too late; the corrected fixture preserves the full rollback oracle.
The proxy must contain the supported weapon poses; arbitrary mesh fitting,
smooth outward release, weapon IK and representative performance remain open.
[Results and scope](evidence/m2-viewmodel-clearance.json).

Version 0.0.207 adds opt-in [camera effect presentation](PLAYER_POSE_PRESENTATION.md).
Local camera/foreground offsets interpolate between consecutive fixed ticks;
native look, movement, animation and aim queries remain committed. Owned
geometry, skin palettes and attached lights use the presented camera transform,
and frozen captures retain the same pose/lens metadata and renderer matrices.
Linux passes twelve selected suites, including six pose-history and seven
presentation-provider groups, plus the unchanged compiled FPS workflow with
237 RPCs, all 59 typed fields and five complete byte-identical saved-state pairs.
Windows passes eight selected native executables and a separate Vulkan
window/capture fixture with a synthetic owner. The compiled FPS sample also
passes fifty RPCs, four 640×360 MSAA4 captures and two complete saved-state
byte comparisons while paused. Two running captures independently join
fractional pose/FOV interpolation to actual camera and foreground matrices;
the host and connector close naturally. This controlled spring-relaxation
check does not exercise physical input or firing. An initial native check exposed
an animation-ownership guard that inspected an unpopulated registry component;
the fix validates the authoritative model-node metadata and preserves the
required write rejection. This option smooths only effect offsets and adds up
to one fixed tick of presentation lag. It does not interpolate the whole game
or establish a latency/performance result. [Results and scope](evidence/m2-player-pose-presentation.json).

Version 0.0.206 adds [camera/weapon pose controls](CAMERA_POSES.md) and an
optional [procedural FPS feedback package](../packages/fps/README.md).
The [range sample](../examples/fps-feedback) exercises authored, seeded-random
and hybrid recoil, with gameplay aim separated from visual weapon motion and
camera shake. The Linux and Windows CoreCLR workflows each pass 237 original RPCs, ten complete
saved archives and five byte-identical restore/continuation or rollback pairs,
retaining all 59 typed gameplay fields. Six selected native suites, the compiled
ABI harness and six managed math groups (746 assertions) also pass. Windows
also passes five selected native executables. Its CPU workflow closes naturally
with nine Job processes, zero active and zero terminated.
Separate Windows Vulkan checks present six 640×360 MSAA4 frames: foreground-only
motion retains all 217,840 compared background pixels exactly, while world-camera
motion moves the world marker. All three captures retain byte-identical complete
before/after archives. The corrected public sample prepare/configure recipe also
passes native authoring. [Results and exact scope](evidence/m2-fps-feedback.json).
The original complete-state run exposed a sample save-status label that depended
on a previous process's ticket history; the corrected sample checks the current
restore epoch, with the full-state comparison unchanged. This adapted sample
is separate from fresh-agent qualification. Broader weapon IK, smooth clearance
release and animation work remain open.

The 0.0.205 [fresh character-workflow audit](evidence/m2-agent-character-owned-workflow.json)
uses the 0.0.204 native runtime, Python client and managed authoring tools.
Its original agent session and 37 owned tool lifetimes close naturally, including
five failed scripts. Independent checks join 497 raw RPC pairs, publication,
guarded adoption and two complete 62-file export copies. The unchanged file-only
gate rejects a required pad centre: its authored world-space Y is 0.006 m rather
than 0 m.
The candidate remains unchanged and failed; no independent gameplay campaign
or Alpha closure follows. The task permits optional capture, and the agent
renders two GPU frames. This does not match the evaluator's intended CPU-only
resource profile. Updated
[iteration guidance](AGENT_ITERATION.md#check-the-brief-against-the-authored-scene)
explains guarded readback of exact scene requirements before handoff.

Version 0.0.204 adds [dedicated exported-game sessions](GAME_SERVICE.md#dedicated-agent-session)
through `game stdio` and Python `open_game`/`open_game_command`. One process
verifies the immutable bundle and owns its runtime and optional compiled gameplay;
EOF or `session.close` ends that lifetime. The Windows C# UI fixture passes
83 SDK RPCs and nine CLI checks, with three normally closed SDK owners, eight
complete saved archives and five byte-and-type-equal pairs across fourteen
payload members. These include restored state and two-tick continuation in a
fresh process. The selected retained Native AOT image has thirteen saved globals;
this workflow invokes no compiler. Linux headless checks pass eight suites
containing 136 tests, fourteen frozen-contract artifact tests and three metadata
checks. Initial fixture metadata and request-shape failures remain recorded;
their corrections preserve the strict file guards and complete state comparisons.
The dedicated owner reports read-only mode without a shared-session scope or a
qualified stable runtime-session profile. Presentation, broader physics
continuation, fresh agent intake and the wider Alpha gates remain separate.
[Results and exact scope](evidence/m2-game-stdio.json).

Version 0.0.203 corrects the Linux [project adoption](PROJECT_GAMEPLAY_ADOPTION.md)
filesystem diagnostic. The failing protected move's `errno` is captured before
message formatting, with atomic no-replacement and error code `-32091` retained.
The preserved 0.0.201 CLI fails the new diagnostic check; the corrected CLI
reports the probe's actual `Invalid argument` while retaining original inputs
and request-owned recovery state. Separate native-filesystem checks pass
54 CLI invocations, 32 RPCs and sixteen normally closed world owners, covering
adoption, exact/historical/source-absent retries, stale/type/schema guards,
corruption and linked paths. Five authoring-core and three metadata checks pass.
The original recorder's absent-source failure remains failed; a recording-only
successor preserves the unchanged functional oracle. These are headless
publication checks; the compiled artifact is inspected and copied, never loaded.
[Results and exact scope](evidence/m2-adoption-diagnostics.json).

Version 0.0.202 integrates phase-preserving speed controls into
[Locomotion Yard](../examples/locomotion-yard/README.md#movement-and-playback-policy).
The compiled courier follows its real navigation route and changes animation
speed during active inertial fades, without replacing their source or deadline.
The existing 45 gameplay fields remain, including the legacy deferral counter.
The Linux CoreCLR workflow passes 5,072 decoded API records, two normally closed
native owners, nine settled original-source pose/skin comparisons and ten
active-fade speed updates. Two complete saved operands retain all fourteen
payload members; their original clock control, anchor and entire transition
match lexically. Existing warm/cold selected-observation continuation, compatible
reload and compiled UI save/load checks also pass. A separately validated
Native AOT module passes the Kenney contract and an original-Knight project
workflow, including guarded adoption, cooked-project relocation and two complete
immediate save-restore pairs. The latter uses a native Linux filesystem:
mounted-drive adoption rejects its required atomic no-replacement operation.
That failed run and the original publisher process-audit failure remain failed;
the existing artifact was recovered without recompilation. These checks use the
qualified 0.0.201 native engine and do not add Windows, rendered-gait, standalone
export or overall Alpha evidence. [Results and scope](evidence/m2-locomotion-rates.json).

Version 0.0.201 adds [phase-preserving animation rate controls](ANIMATION_RATES.md)
for base and configured layer clocks. CLI and staged C# writes retain active
fade deadlines, source poses, inertial corrections and layer weight ramps.
Conditional nested animation-state v9 retains rate segments and complete output
history; older save shapes and service prefixes remain supported. Twenty-one
retained native cases and seven rate groups pass, with 766 checks and 92 whole
archive pairs, including seven complete Runtime pairs. The negotiated 376-byte
extension passes 98 managed ABI groups. A real C# consumer drives the original
Knight from achieved movement, retaining its position history among all 26
gameplay fields. Its two-process CLI cohort passes 218 RPCs, 31 complete
checkpoints and 15 whole-file pairs, including active-fade cold continuation.
Twelve small standard rigs supply the remaining clocks for the 64-write limit
check without exceeding existing world budgets. A separate unchanged older game
also passes warm, cold and relocated cooked-content continuation under its
original deadlines. Earlier fixture, SDK-bound and observation failures remain
recorded separately. These are Linux headless control/state checks; rendered
gait, foot locking, fresh agent character intake and wider Alpha gates remain
open. [Results and exact scope](evidence/m2-animation-rates.json).

Version 0.0.200 adds automatic [runtime hierarchy reuse](RUNTIME_HIERARCHY.md).
Exact local-transform keys and parent propagation preserve the existing matrix
calculations; failed evaluations publish neither the candidate matrix nor its
key. The cache is derived, absent from saves and public contracts. Selected
Linux CPU qualification passes twenty retained native cases, seven new hierarchy
groups, five authoring checks and three metadata checks. The new fixture retains
43 complete equal save pairs and twenty independent affine observations across
physics, animation/IK, root motion, cameras, structural changes and rollback.
A six-owner comparison on the same 2,397-entity compiled game preserves all
fourteen payload members through twelve prospective complete state forecasts.
Across two profiled pairs, mean hierarchy time falls 23.6% and inclusive native
batch time falls 13.0%, including the new counters. These are laptop headless
Debug wall times, not FPS or general performance guarantees. A separate retained
CoreCLR game also passes warm, cold and relocated continuation: 162 RPCs,
302 ticks, five whole-save pairs and two complete forecasts, with the original
85-second pre-RPC admission rule unchanged. The original 0.0.197 failed run
retains its verdict and unisolated cause. No new Windows, GPU, AOT or overall
Alpha qualification is supplied by this checkpoint.
[Results and measured workload boundaries](evidence/m2-runtime-hierarchy.json).

Version 0.0.199 adds live enable/weight controls for
[automatic foot contacts](GROUND_CONTACTS.md#control-placement-from-gameplay).
Caller and compiled C# controls retain frozen calibration and ownership, stage
atomically with gameplay, and share complete rollback and saves. The negotiated
368-byte C# extension preserves the older service prefixes. Identity controls
retain the exact nested v7 save shape; nonidentity controls select v8. Selected
Linux CPU checks pass nineteen retained CTest cases, five new native groups and
96 managed ABI groups. Original Knight JSON and CoreCLR workflows exercise real
jump/airborne/landing behavior, retaining 47 complete checkpoints and 28 whole-file
pairs. A separate retained manual consumer checks all 76 takes, and original
0.0.198 v7 archives reopen and continue with exact whole-file equality. The
original unsettled-prop future comparison remains failed; a distinct, fixed
settled-prop cohort passes without changing the physics implementation or
dropping state fields. The earlier supervisor failure and publisher timeout remain failed,
with bounded recovery recorded separately. These are headless CoreCLR checks,
not new AOT, Windows, GPU, rendered-gait or overall Alpha qualification. The
earlier full-game deadline failure remains open.
[Results and boundaries](evidence/m2-grounding-controls.json).

Version 0.0.198 adds optional [automatic foot contacts](GROUND_CONTACTS.md).
Joined animation preparation precedes bounded owner-thread queries of current
post-physics supports, followed by atomic IK publication. Calibrated sole frames
retain source scale, both corrections fade with swing height, and cached decisions
survive complete rollback and query-free save reconstruction. Eighteen existing
native fixtures and six grounding groups pass, including nonuniform end scale.
Original Knight JSON and CoreCLR cases each verify seventeen Idle/Running_A poses;
a separate retained CoreCLR consumer verifies 86 manual poses across all 76 takes.
The three cases retain 34 complete checkpoints, nineteen whole-file pairs and six
normally closed native processes. These are Linux headless geometry/state checks;
foot locking, pelvis balance, rendered gait quality, new Windows/GPU execution and
overall Alpha remain open. The earlier full-game deadline failure remains failed.
[Results and boundaries](evidence/m2-ground-contacts.json).

Version 0.0.197 adds an explicit [near-uniform IK scale profile](IK_METRIC_PROFILES.md)
for small imported scale differences. It preserves source data and rejects
incoming or solved poses outside fixed frame and endpoint bounds. CLI and
CoreCLR consumers each pass 86 finite poses across all 76 original Knight takes,
with all 57 nodes observed and complete rollback, warm saves and cold continuation.
Original scales and translations remain exact. Eighteen selected native cases
are qualified through seventeen unchanged passes and a corrected fifteen-group
IK case; the original test-pole failure remains failed. The separate full-game
regression reaches warm/cold checks but hits its 85-second harness deadline
during relocated restoration. That attempt does not qualify complete relocated
continuation. Automatic contacts, new Windows/GPU execution and overall Alpha
completion remain outside this checkpoint's evidence.
[Results and boundaries](evidence/m2-ik-metric-profile.json).

Version 0.0.196 adds an independent [end-joint orientation goal](TWO_BONE_IK.md)
after two-bone positional IK, allowing games to specify a sole or grip frame.
Point-only controls, default query shapes and legacy animation saves retain
their existing behavior. Selected Linux headless checks pass sixteen native
fixtures, thirteen IK groups and 94 managed ABI checks. Actual CoreCLR and
Native AOT consumers verify shared budgets, transactional rollback, complete
save restoration and fresh-process continuation. The unchanged compiled
Performance Yard game also passes warm, cold and relocated cooked reopening
with five whole-save comparisons and two complete state forecasts.
Original build, fixture-expectation and publisher-ownership failures remain
failed; separate artifact recovery and successful consumer runs are recorded.
This checkpoint does not qualify automatic contacts, foot locking, new Windows
or GPU execution, or overall Alpha completion.
[Results and boundaries](evidence/m2-two-bone-ik-orientation.json).

Version 0.0.195 adds an [opt-in Linux LLD preset](BUILD.md#optional-llvm-linker)
with one linker thread and two build workers. It preserves the compiler,
all 599 compile-command records and normal static-archive recipes. The selected
Debug `-O0 -g0` build completes one metadata compilation, one core archive and
sixteen executable links. Separately preserved artifacts pass fifteen native
fixtures, five authoring-core tests, three metadata checks and the fresh-project
physics test. The unchanged compiled C# game also passes warm save/load, cold
continuation and relocated cooked reopening across three fresh owners, with
eleven complete checkpoint references, five whole-file comparisons and two
complete typed-and-lexical forecasts. Original tool-probe and receipt-verifier
failures remain failed; recovery seals the completed files without rebuilding.
These are selected CPU checks, not the full CTest preset, a matched linker
speed comparison or broader Alpha qualification.
[Results and recovery scope](evidence/m2-linux-lld-build.json).

Version 0.0.194 measures [full-game callback allocation traffic](MANAGED_CALLBACK_METRICS.md#full-game-allocation-traffic)
with two fresh Linux owners of the unchanged Performance Yard game and the
qualified 0.0.193 native engine. Profiling is explicitly off and on; each owner
advances 120 warmup ticks and five 120-tick windows at one-tick cadence.
The measured 600 callbacks allocate 163,568 bytes, about 273 bytes per tick,
with no invalid samples, exceptions or collections during those windows.
All six complete typed-and-lexical state forecasts agree, twelve complete
saves and 3,046 raw RPC pairs are retained, and both owners exit normally.
These are allocation-traffic observations, not retained-memory measurements or
an explanation of earlier rendered memory growth. No benchmark gameplay or
runtime behavior changes in this checkpoint.
[Results and boundaries](evidence/m2-callback-allocation-workload.json).

The new [Linux game profile](BUILD.md#headless-game-systems-on-linux) combines
simulation, CoreCLR/native gameplay support, navigation, logical UI and audio
without graphics or an editor. Its assertion-enabled Debug `-O0 -g0` build
passes fifteen native fixtures, five authoring-core tests, three metadata checks
and a fresh-project physics test. The latter retains thirteen original RPCs,
checks stale-step rejection and exact retries, advances 120 ticks and preserves
the three authored project files. These are selected CPU checks rather than the
complete CTest preset or optimized performance measurements.

The first simulation fixture exposed a silent Jolt debug breakpoint during
deliberate contact-capacity exhaustion. Version 0.0.193 allows only the exact,
thread-scoped update-error summary to reach the existing returned-error and
complete batch-rollback path. Four real capacity failures now return through
that path; unrelated assertions retain their breakpoint and diagnostic output.
The separate policy fixture checks nesting, unwinding, path matching and
thread isolation without executing a hardware breakpoint. The original failed
fixture and initial build-timeout records remain unchanged.
[Physics error policy](RUNTIME.md#physics-errors-in-debug-builds).

A separate full Performance Yard run uses 2,394 authored entities, 2,397 live
entities and twenty-four animated rigs with the original compiled C# game.
Its three Linux native owners complete 162 RPCs and 302 requested ticks,
including compiled-control Save/Load, cold continuation and relocated cooked
reopening. Eleven complete checkpoint references supply five whole-file equality
pairs and two complete typed-and-lexical continuation forecasts. All three
owners exit successfully, the staged source directory is restored, and no
forced cleanup occurs. The first two workflow attempts remain failed: a verifier
log-directory collision, followed by an OS access-denied rename. The final run
uses separate log/content namespaces and a bounded rename retry; its actual
rename succeeds on the first call. Only the owned staged content was made
unavailable; the original checkout remained accessible. These retained-IL CPU
checks do not qualify a fresh agent workflow, graphics or the whole Alpha gate.
[Results, bounds and original failures](evidence/m2-linux-game-profile.json).

Version 0.0.191 skips redundant [batch-entry animation preparation](RUNTIME_ANIMATION_PREPARATION.md)
when all three caller animation, IK and root-motion command lists are empty.
Per-tick sampling, explicit caller commands, gameplay commands, structural
changes and recovery keep their existing evaluation boundaries. Seven Windows
native executables, five core tests and three metadata checks pass. The
root-motion executable includes eleven native groups. Linux's simulation-disabled
build passes seven portable root-motion groups, core and metadata checks; it
does not execute the new simulation-only integration group.

A matched six-owner Windows Performance Yard comparison retains 6,048 RPC pairs,
eighteen captures, twenty-four complete checkpoints and twelve complete
prospective state forecasts. Animation sampling halves from 2,160 to 1,080
passes per version's 1,080 measured ticks. Mean inclusive native batch time falls
from 2.400 to 1.880 ms, while the inner `runtime.tick` mean rises from 0.941 to
1.466 ms. The external guarded helper loop falls from 11.931 to 11.293 ms per
tick. Complete state forecasts agree and all owners close naturally. These
short CPU observations are neither rendered FPS nor a causal decomposition;
memory-growth causes, interaction and broader Alpha qualification remain open.
[Results and scope](evidence/m2-animation-preparation.json).

Desktop packaging now selects native binaries and dependencies from a fresh
`cmake --install --strip` tree before managed restore or publication. It rejects
missing or mismatched installed payloads instead of guessing flat build paths.
Eleven portable model tests pass on each host. An actual 49-file install verifies
stripped executable/DLL equivalence to the qualified native build, dependencies
and notices. The staged Windows CLI passes core and metadata checks; the staged
unattached desktop bridge creates, responds and closes with zero presented
frames. Its thirteen-process Job closes empty without forced termination.

The first install command succeeded but its verifier rejected CMake's literal
`/./runtime.json` manifest spelling. That failed record is preserved separately
from the fresh successful run with the corrected expected literal. These checks
do not qualify managed GUI publication, physical interaction or a clean-machine
installation. [Results and scope](evidence/m2-desktop-native-install.json).

Version 0.0.190 extends [passive managed-memory reporting](MANAGED_MEMORY.md#retirement-observation-bounds)
to the reachable retired-context range. Load admission stays at 32 active modules
and 1,024 retired entries. Releases of already admitted modules can leave 1,055
retired entries, or 1,054 while an observer is still live. Both the matching bridge
and native parser accept the expanded diagnostic range; older consumers can still
reject it. The gameplay ABI, save formats and collection policy are unchanged.

Actual compiled Windows and Linux lifetime fixtures each compare the retained
bridge with the corrected bridge, using 1,055 real accepted contexts per run.
The retained bridge refuses observations above 1,024; the corrected bridge
reports 1,054 without changing the complete twelve-byte gameplay state, then
successfully executes Tick. Controlled strong roots establish the test condition;
they do not demonstrate a game leak. Explicit collection occurs only in separate
teardown after the decisive probes.

Both native builds pass 349 parser cases, two complete replays of their actual
managed 1,054-context observations, five core tests and three metadata checks.
A separate Windows hosted regression retains 206 RPC pairs, fourteen complete
checkpoint references and six whole-state equality pairs across current CoreCLR,
older-bridge and Native AOT cases. All original owners close naturally without
forced cleanup. These focused checks do not close representative performance,
memory-growth causes, interaction or the broader Alpha gates.
[Results and scope](evidence/m2-managed-retirement-bounds.json).

Version 0.0.189 reuses the exact [authored asset-reference set](ASSETS.md#authoring-cache-and-fresh-verification)
between committed edits. Model/image eviction and cooked-byte accounting still
run on every nonempty prune, including after failed candidate validation. Fresh
content freezing continues to verify original package bytes independently.

Native Windows and Linux headless regressions pass 548 cache-fixture checks per
platform, retaining 82 literal RPC pairs, four complete rejected-operation file
pairs and two fresh-freeze pairs each. Windows passes nine qualification phases;
Linux passes six, with the older runtime source-staleness test explicitly skipped
under Simulation OFF. The new authoring-cache test actually runs in both builds.
The first Windows fixture failed on an overlong archive path; its unchanged
failed record remains separate from the corrected test-only rebuild and fresh run.

A separate six-owner Performance Yard comparison retains 6,048 RPC pairs,
eighteen captures, twenty-four complete v7 checkpoints and twelve whole-state
epoch forecasts. Mean native `runtime.inspect` time falls from 2.353 to 0.027 ms;
the external guarded helper loop falls from 16.756 to 11.911 ms per tick.
These are warm CPU service-command observations, not rendered FPS or pure
simulation timings. Complete forecasts agree; all six native owners exit
successfully and their enclosing Job closes empty without forced termination.
Remaining runtime, memory-growth, interaction and Alpha gates remain open.
[Results and scope](evidence/m2-asset-reference-cache.json).

Version 0.0.188 caches the exact [authored-source staleness comparison](RUNTIME_SOURCE_STATE.md)
until either committed document changes. Runtime start, save activation, live
material/texture adoption and authored persistence invalidate it; revision equality
alone never decides content equality. Other live summary fields remain fresh.

Windows native qualification passes 1,939 focused checks and nine complete
saved-byte pairs, including different frozen content at the same authored revision.
Session, material, texture, save, schema, core and metadata checks also pass.
The Linux headless build passes its authoring/core/metadata checks; its
simulation-disabled runtime test is explicitly skipped.

A separate full Performance Yard comparison uses six fresh owners at identical
one-tick cadence. It retains 6,048 RPC pairs, eighteen profiler captures,
twenty-four complete v7 checkpoints and twelve whole-state epoch forecasts.
Mean native inspection falls from 5.329 to 2.188 ms; external helper time per tick
falls from 19.315 to 16.058 ms. Native step mean rises slightly, so this is no
general simulation-speed or FPS claim. All processes close naturally and the
full forecasts agree. Remaining observation costs, rendered performance,
memory-growth causes and the broader Alpha gate stay open.
[Results and scope](evidence/m2-runtime-inspection.json).

Version 0.0.187 records a [matched CPU stepping investigation](RUNTIME_BATCHING.md)
using the sealed 0.0.186 Windows engine, qualified 0.0.185 bridge and original
Performance Yard gameplay. Six fresh owners alternate one-tick and sixty-tick
batches, retaining 4,788 RPC pairs, thirty profiler captures, thirty-six complete
checkpoint references and eighteen prospective full-state forecasts. All owners
close naturally; all forecasts match with their declared host-epoch differences.

Mean inclusive native batch time per committed tick is 2.470 ms for one-tick
calls and 0.826 ms for sixty-tick calls. The measured checkpoint-region difference
is about 9.4% of that difference; extra animation/hierarchy work and different
RPC observation frequencies also matter. These overlapping timings are not a
causal decomposition. The next source-supported target is repeated authored
state comparison in runtime inspection. No runtime optimization is implemented
in this checkpoint. These short CPU measurements do not qualify FPS, memory-growth
causes or the broader Alpha reliability gate. [Results](evidence/m2-runtime-batching.json).

Version 0.0.186 hardens [audio publication](AUDIO.md#publication-and-recovery)
with exclusive staging and regular-store checks. Occupied staging entries remain
untouched, including hard-linked targets; invalid existing packages are rejected.
[UI validation diagnostics](GAME_UI.md#authoring-validation-diagnostics) now identify
bounded element/property locations while preserving strict inputs, existing
messages and atomic rejection.

Native Windows and Linux headless builds pass the UI model and authoring checks,
five core conformance tests per platform and CLI/MCP/profiler metadata checks.
The audio suites select 26 tests each; platform, feature and explicit CoreCLR
skips are recorded rather than counted as passes. Windows junctions and Linux
symbolic links have native publication coverage. Separate old/new Windows UI
traces retain 35 RPC pairs each, full rejected-state preservation and correction
using an unused rejected request ID. The retained old-engine audio regression and a later
test-runner census failure remain failed records. These are bounded authoring
checks, separate from graphics, physical interaction and Alpha qualification.
[Results and limits](evidence/m2-authoring-diagnostics.json).

Version 0.0.185 fixes [managed load-capacity recovery](MANAGED_MEMORY.md#load-capacity-recovery).
At the tracking limit, a load can remove retired weak entries already reclaimed
by GC. It requests no collection; passive observations and existing active/live
capacity guards remain unchanged.

Separate compiled Windows and Linux processes build 1,024 real retirements and
reproduce the old dead-entry refusal, then verify recovery, initialization and
the active-module limit in the corrected bridge. Each platform passes 14,609
legacy checks, 15,024 candidate checks and the existing 1,881 passive-memory checks.
A separate native Windows host with the new bridge preserves complete state
across two reloads, two warm restores and one collection diagnostic: 112 RPC
pairs, nine checkpoint references, three whole-state pairs and two forecasts.
The first build-supervisor failure remains recorded. This does not qualify
1,024 native reloads, arbitrary unloadability, rendered memory growth or Alpha.
[Results](evidence/m2-managed-reload-capacity.json).

Version 0.0.184 qualifies a separate [explicit-collection diagnostic](MANAGED_MEMORY.md#explicit-collection-diagnostic)
with the sealed 0.0.182 engine and full Performance Yard gameplay. Following two
compatible reloads and two warm restores, all four retired contexts are observed
alive before one collection request and absent afterward, with the active module
retained. Complete saved bytes remain identical around the intervention.

The naturally closed 6.978-second worker retains 112 original RPC pairs, nine
complete v7 checkpoint references, three whole-state pairs and two full reload
forecasts. Independent review preserves all fifty globals, four component schemas,
fourteen snapshot members and the full authored/spawned world. Its two-process Job
closes empty without forced termination. This demonstrates selected context
reclamation; it does not qualify automatic GC timing, arbitrary game unloading,
rendered memory growth, performance or the wider Alpha gate.
[Results](evidence/m2-context-unloading.json).

Version 0.0.183 integrates [passive memory observations into the full Performance
Yard](MANAGED_MEMORY.md#full-workload-investigation), using the sealed 0.0.182
engine and original compiled gameplay. The CPU-only worker completes six body
reloads, twelve warm restores and an unchanged advancing tail in 306.202 seconds.
Independent file review checks 1,144 original RPC pairs, forty full v7 checkpoint
references, fourteen complete pairs, six reload forecasts, 34 CLR snapshots and
304 OS queries. Both game owners and their three-process Job close naturally.

Eighteen retired contexts remain observed alive without any generation-1/2
collection. The final managed-memory estimate is about 6.4 MB; the six fixed tail
windows show a 1,441,792-byte first-to-last median private-commit increase.
This does not identify a leak or explain the earlier rendered cohort. Two earlier
file-audit attempts remain failed; their corrected successor checks the unchanged
native case. Rendered performance, collection-assisted unloadability, matched
observer cost and the wider Alpha reliability gate remain open.
[Results](evidence/m2-managed-memory-workload.json).

Version 0.0.182 adds [passive managed memory observations](MANAGED_MEMORY.md).
The native `runtime.gameplay.memory` query joins the current module identity and
runtime revisions to process-global CLR estimates and weak context counts.
It neither requests collection nor prunes retired entries. Latest-GC history
and runtime memory limits keep their raw meanings; neither is an exact live
object census or a per-game memory total. Older bridges and Native AOT return
explicitly unavailable data.

Compiled bridge checks pass 1,881 assertions on each platform, and the exact
native wire parser passes 344 cases on Windows and Linux. A separate Windows
engine cohort retains 206 original RPC pairs from three naturally closed
owners, fourteen complete checkpoints and six byte-identical save pairs.
It checks compatible reload, rejected initialization, Tick rollback, malformed
reads and unavailable observers. Current/older-bridge fixtures use complete
1,158-byte v1 saves; the retained Native AOT pair uses complete 1,634,041-byte
v7 saves. These bounded checks do not qualify representative memory growth,
observer overhead, rendered performance or the Alpha reliability gate.
The first helper test and first Windows aggregate remain failed; their
separately passing successors preserve the original records.
[Results and scope](evidence/m2-managed-memory.json).

Version 0.0.181 publishes [Knight: Two Signals](evidence/fixtures/agent-character-intake/README.md),
an assisted portable source fixture with unchanged agent-authored C# and the
original 76-take CC0 Knight library. The original fresh attempt remains failed:
both marker centres missed the fixed Y=0 placement requirement by 5 mm.
A separate guarded transaction corrects those two values; its independently
verified gameplay is an assisted result, not a fresh-workflow success.

A new installed authoring pack builds the portable source, adopts its Native AOT
module and exports a matching standalone Windows game. The seven-phase build
closes naturally in 35.953 seconds. A separate native campaign and file-only
audit verify 4,151 original RPC pairs, 1,345 causally joined ticks, four complete
115,816-byte v9 checkpoint pairs and six original-curve observations covering
all 57 nodes. Source, cold-owner and relocated read-only game-service runs
complete the route; the complete 84-file candidate inventory is restored.
The pack records 0.0.181; the newly compiled module and reused native runtime
target 0.0.180, with actual descriptor, service-prefix and feature checks.

Pack compilation and native publication disable SDK workload-update advertising
in their child environments. Focused tests preserve the caller's environment,
command arguments and failure propagation. An earlier source build and a
separate process diagnostic remain failed after forced cleanup; the successful
build uses an isolated copy of the official linker dependencies. These results
do not qualify rendered appearance, physical controls, clean-machine setup or
the outstanding fresh character-intake gate. [Results, failures and scope](evidence/m2-agent-character-intake.json).

Version 0.0.180 gives Windows build children a bounded opportunity to finish
before forced cleanup: up to one second after leader exit, within the original
request deadline, with output draining, cancellation and compiler-server health
checks still active. An observed empty Job receives no termination request.
Opt-in process inspection adds raw `final_group_accounting`, including jobs
with an empty cleanup-request array. Default inspection and the separate
persistent compiler-server lifetime retain their existing contracts.

Four focused production-library checks pass on each of Windows and Linux:
ordinary jobs, capture-destructor reentry, development service and compact
polling. Windows checks include naturally completing children after zero and
nonzero leader exits, lingering-child cleanup, and timeout/cancellation after
leader exit. The first Windows run remains failed because a new test assumed an
exact Job-member count; an independent observation showed two members with no
termination request. The corrected test preserves the actual exit, output,
empty-Job and cleanup requirements. These checks do not qualify SDK publication,
a fresh agent game, rendering or the wider Alpha workflow.
[Contract](DEVELOPMENT_JOBS.md) and [checks and limits](evidence/m2-development-retirement.json).

Version 0.0.179 adds explicit [profile-aware Python launch factories](PYTHON_CLIENT.md#open-with-development-profiles-or-an-owned-command-prefix), including literal owned-wrapper command prefixes. Invalid profile/prefix arguments reject before transport creation; omitted profiles retain the original command. Native world/serve diagnostics distinguish an unsupported flag from a missing path. RPC errors and unknown outcomes retain their existing meaning; there is no automatic repair or retry.

Both Windows and Linux pass eight native argument rejections, two profile-aware client startups and six original RPC pairs. Ten factory tests pass separately on each platform; all four selected Linux CTests pass. The original fresh character workflow remains incomplete: one unsupported `--profiles` flag caused CLI exit 2 and SDK `OutcomeUnknown` before intake, publication or export. Its natural process closure does not qualify gameplay, and the subsequent startup fixtures are separate checks. [Results and limits](evidence/m2-profile-startup.json).

Version 0.0.178 adds [posed model bounds](ANIMATION_ASSETS.md#measure-a-posed-model):
one read-only query measures the selected scene's stored vertices at a rest or
clip pose, including rigid accessories and repeated bindings. It uses the
existing CPU reference deformation, with complete work preflight capped at
10,000 primitive instances and one million vertex instances. The result is one
pose's model-space extrema; it is neither a conservative animation bound nor
a fitted collision shape. This evolving API leaves the frozen authoring/session
contracts, native gameplay ABI and cooked model format unchanged.

Both public [Locomotion Yard launchers](../examples/locomotion-yard/README.md#optional-native-dimensions)
accept explicit `--native-bounds`, defaulting off. Kenney uses one measurement
instead of all vertex pages; Knight checks its declared dimensions and keeps
its collision/attachment policy. Native Windows qualification passes eighteen
CPU stages. The new protocol retains 709 original request/reply pairs, including
whole vertex-page comparisons for both unchanged character models. Guarded
public Knight and Kenney verification passes with 587 and 591 pairs, respectively;
each retains five complete checkpoints and two whole immediate restores using
the unchanged 0.0.75 Native AOT gameplay. Later continuation checks selected
observations, not complete cross-owner equality after callbacks.

The separate Linux headless cohort passes all eighteen CTests; its protocol
retains 385 native request/reply pairs, complete read/rejection preservation
checks and source-absent cold reopening. Both platform owners close naturally.
These are CPU query and bounded gameplay checks, not new rendering, contact/IK,
physical input, export or representative-performance qualification. The original
failed Linux 0.0.176 aggregate and its separately passing focused follow-up keep
their original verdicts. [Evidence and reproduction](evidence/m2-posed-model-bounds.json).

Version 0.0.177 adds a public [headless Locomotion Yard workflow](../examples/locomotion-yard/README.md#author-playtest-and-export-without-a-window):
author a project, adopt compiled gameplay, verify moving-fade checkpoints and
continue in a relocated standalone export. The Python client can retain original
stdin/stdout/stderr bytes through opt-in bounded traces. Capture failure remains
explicit, including during shutdown; default tracing is off.

Actual public Windows commands pass for guarded Knight export and default,
unguarded Kenney verification: 749 and 607 request/reply pairs, respectively.
Seven Knight and five Kenney complete v7 checkpoints retain all 45 typed globals;
three and two immediate restore comparisons retain every byte. Both fresh
owners finish their routes. Knight's 65-file relocated bundle runs its own
read-only service and completes the saved game. Later continuation checks
selected gameplay observations and retains complete saves; it does not claim
complete cross-owner equality after callbacks.

These runs use the unchanged 0.0.75 Native AOT artifact and qualified native
0.0.176, with actual artifact/schema/feature checks. A link-only Desktop supplement
produces the matching 49-file installed runtime without recompiling the core.
All owned game processes close naturally; no renderer, physical input, CoreCLR,
clean-machine, representative performance or broader Alpha gate is qualified here.

Fifteen new in-memory transport tests pass on Windows and Linux. The existing
49-test client suite passes on both, including actual native calls. Its first
Windows run remains failed because an isolated fixture bypassed initialization
and lacked the new disabled trace field; the fixture now initializes it without
changing assertions. A first Linux invocation used the wrong executable path
and remains a separate failed launch check. Knight's public command and Job
passed, while its outer metadata wrapper failed on a final path-indexing typo.
An independent file-only reader verifies the omitted caller-source check and
all raw workflow records; that wrapper is not regraded or the game rerun.
[Evidence and reproduction](evidence/m2-headless-character-workflow.json).

Version 0.0.176 adds optional original-model fingerprint guards to base and
animation-donor imports. Malformed values reject before importer I/O; stale
parsed models return structured role/index/hash diagnostics without publishing
partial content. Matching or omitted guards preserve cooked bytes. Existing
rotation-retarget guards remain independent. [Import and recovery](ANIMATION_ASSETS.md#bind-imports-to-inspected-original-models).

All 24 original Windows CPU stages pass. Separate checks verify 596 original
request/reply pairs, 41 complete rejection-preservation comparisons and seven
whole legacy/guarded package families against the retained 0.0.174 native build.
A 41-request compiled Knight run uses the public guarded authoring helpers,
retains all 76 takes and verifies movement and complete authored-state
preservation. This is not execution of the launcher's interactive main or new
save, export or rendering qualification.

The original Linux cohort remains failed at 35 of 36 CTests after the new
fixture exhausted its deadline on a mounted filesystem. A revised fixture keeps
every full census and assertion, defaults native POSIX output to its temporary
directory and reserves cleanup time inside the same deadline. The separately
run configured guard CTest passes with 582 native request/reply pairs; its
original output and complete copy remain retained. Native artifacts are reused
unchanged, with the sole noncompiled fixture-source change identified explicitly.
The revised fixture separately passes the Windows guard cohort with 596 native
request/reply pairs and the retained legacy baseline. The original Linux failure
is not regraded. [Evidence and reproduction](evidence/m2-model-source-guards.json).

The explicit Knight profile in [Locomotion Yard](../examples/locomotion-yard/README.md)
integrates the complete original library with compiled C# movement, navigation
and inertial Idle/Running_A transitions. Native Windows checks compare all
57 runtime node transforms with original curves at five settled observations,
retain an active fade, and verify ten complete checkpoints through warm and
relocated cold continuation. A separate export of that same world runs through
its bundled read-only game service and completes the route from the saved fade,
with six further checkpoints and five whole-file comparisons. Host-epoch and
callback changes are forecast explicitly; no saved fields are excluded.

These checks use the unchanged 0.0.75 Native AOT game on native 0.0.174, with
full artifact, service-prefix, feature and schema checks. They qualify this
bounded headless composition, not rendered appearance, contact/IK, a clean
machine or general binary compatibility.
[Results and scope](evidence/m2-character-library-locomotion.json).

Version 0.0.174 extends glTF import with the existing narrow collapsed-UV tangent
fallback and supports 16,384 animation channels across a model's takes. Invalid
generated frames can use an orthogonal tangent only on exactly UV-collapsed,
nondegenerate triangles without a normal map. Valid frames and original geometry
remain intact; diagnostics identify repaired corners. Independent key, joint,
metadata and package limits and the cooked v4 layout remain unchanged. Older
readers still reject content above their channel limit.
[Supported profile and workflow](CHARACTER_LIBRARY.md).

The unchanged KayKit Knight imports with all 76 takes, 8,712 channels, 90,748
keys and 6,952 triangles. Separate Windows checks compare original curves,
geometry, skin attributes and six numerical poses, then relocate the world and
cooked store and verify fresh-owner continuation and receipt replay with the
admitted source path unavailable. One previously accepted ribbon asset retains
identical complete results and cooked bytes on the old and new builds. These
are CPU intake observations, not rendered-character or gameplay qualification.

The original Windows campaign remains failed at 23 of 24 stages: its final
checker expected a generic count field where `asset.inspect` returns
section-specific counts. Corrected character checks run separately; the failed
campaign is not regraded. All 33 selected Linux headless CTests pass. Original
source/artifact identities and natural process closure are independently
reviewed. Broader exporters, anatomical retargeting, contact solving, graphics
and Alpha qualification remain separate.
[Results and retained outcomes](evidence/m2-character-library-intake.json).

Version 0.0.173 adds bounded retries for Windows authored-world primary and
backup publication. The policy permits at most six rename calls in total,
including the first, for selected access/sharing/lock failures, with at most
62 ms of requested waits and a cooperative 100 ms eligibility window. Complete original primary and prepared
bytes are checked before each retry; conflicts preserve external changes.
Public errors, schema revision 104, gameplay C ABI and commit ordering remain
unchanged. Generic shared storage callers and POSIX behavior retain their prior
semantics. [Policy, diagnostics and recovery](WORLD_STORAGE_DIAGNOSTICS.md).

All twenty selected Windows CPU stages pass, including the unchanged world
regression. Six controlled service-level cases verify persistent refusal,
release after an actual failed call and exact-byte conflicts through twelve
native owners, 116 original request/reply pairs and 58 whole four-file forecasts.
Warm/cold receipt replay and complete native/history/primary observations pass.
A separate fixed cohort passes twenty fresh runs of the unchanged original
130-commit method; post-EOF decoded stderr records 24 recovered renames, fifteen
primary and nine backup replacements. These are different observation scopes,
not a latency comparison. Controlled and recorded failed-call codes are 5;
codes 32/33 have policy-classifier coverage.

All 23 selected Linux headless CTests pass with source and artifact fences intact.
The recorded outer Windows Job and Linux process groups close without forced
cleanup. Earlier 0.0.172 write failures retain their failed verdicts. The first
Linux admission preparer also remains a separate file-only failure: its
successor corrected an exact audit-key lookup before any cache reconfiguration.
These results do not establish the external cause of the earlier denial,
universal filesystem reliability, power-loss durability, nonblocking diagnostics
or the broader Alpha gates. [Results and retained scopes](evidence/m2-world-storage-retries.json).

Version 0.0.172 adds internal Windows world-storage diagnostics: failed native
operation, commit stage and immediately captured error code on stderr. Public
JSON-RPC errors, exception messages, schema revision 104 and publication
ordering remain unchanged. There is no automatic storage retry.
[Storage and recovery](WORLD_STORAGE_DIAGNOSTICS.md).

The native Windows build completes and eighteen of nineteen CPU stages pass.
The original receipt-eviction regression still fails. A separate run retaining
stderr after its unchanged rapid-write loop captures `MoveFileExW`,
`previous_publish` and Windows error 5. Its native process closes with code zero;
the original test remains failed. This identifies access denial at backup
publication, not the responsible process or filesystem condition.

The new Windows protocol fixture separately passes 243 request/reply pairs
across four native owners. It verifies actual blocked primary and backup
replacement, complete primary/native/history/receipt preservation on rejection,
expected sidecars, identical-request recovery, receipt replay and cold reopen.
Its 131 additional current-build commits pass under a different observation
pattern; they do not qualify a fix for the rapid-write failure. All 23 selected
Linux headless CTests pass, including the earlier world/MCP discovery checks
and the new native storage fixture. The recorded outer Jobs and process groups close without forced
cleanup. These runs do not qualify actual short-write/flush/close failures,
power-loss durability, Windows failure causation or the broader Alpha gates.
[Results and retained failures](evidence/m2-world-storage-diagnostics.json).

Version 0.0.171 restores focused mutation discovery when component values
contain standard `if`/`then`/`else` schemas. A request for `Transform` keeps its
original branch and complete transaction envelope; `AnimationRig` can also be
selected without discarding its conditional fields. References, unfamiliar
schema semantics and ambiguous branch-level conditions still use conservative
handling. Reserved runtime-contract metadata stays present in focused views.
[Behavior](WORLD_SERVICE.md#focused-discovery-development).

The corrected Linux cohort passes all sixteen selected CTests. Its earlier
15/16 result is retained: the remaining native fixture expected the old full
union, and the follow-up changes only that exact expected projection. All six
other sealed binaries/archives, including the engine, remain byte-identical.
Windows passes the native discovery/schema/MCP checks, seven separately run
MCP/authoring-contract checks and the corrected shared-session native fixture
linked to the same compiled core.

On each platform, four actual CLI/MCP owners complete 252 request/reply pairs.
Fourteen comparisons return smaller original replies while preserving the
complete selected schemas; two separately verify newly available AnimationRig
selection against the old build's exact rejection. These are response-byte
measurements, not token-cost or iteration-time measurements.
[Results and retained failures](evidence/m2-conditional-discovery.json).

The original Windows regression remains failed at 13/14 world tests after a
snapshot-publication error during receipt eviction. A retained diagnostic also
reproduces publication failure in the previous build; its current-build
130-commit sequence passes. Storage code is unchanged and the underlying
Windows error code was not captured, so this is an open reliability issue,
not a qualified fix. The recorded outer Jobs and process groups close without
forced cleanup.

Version 0.0.170 adds opt-in [FBX material rejection witnesses](FBX_IMPORT.md#locate-an-unsupported-material)
to `asset.import` and `asset.source.inspect`. Selected existing failures identify
the original source node, its local material slot, rejected feature and original
animation-donor index. Display names are bounded UTF-8. Omitted/false requests
retain previous errors; successful conversion and the accepted profile stay the
same. The new option is outside the frozen authoring-core contract.

At 0.0.170, Windows passed eight native executions and three protocol regressions,
with two original fixture producers. Independent review verified 1,469
material-protocol request/reply pairs, 54 exact witnesses, 112 old-native
comparisons and seven complete cooked-file byte pairs. Linux built and passed
19 of 21 CTests, including the diagnostic check. That original gate **failed**
on `world_contract` and `mcp_contract` discovery assertions, before its planned
legacy parity phase. Nested animation conditionals triggered conservative
fallback where those assertions expected pruning; another expectation omitted
reserved runtime-contract metadata. The 0.0.171 follow-up is recorded above;
the original failure remains unchanged. A separate sealed-binary Linux run
passed all 24 diagnostic cases, 112 legacy comparisons and seven complete
cooked-file pairs without rebuilding or changing that gate. Both native owners
closed with code zero. [Recorded scopes and outcomes](evidence/m2-fbx-material-profile.json).

The 0.0.169 [mixed Performance Yard workflow](PERFORMANCE_YARD_MIXED_RELIABILITY.md)
passes twelve warm save/load cycles, six compatible C# body replacements,
sixteen scalar/encoded-PNG live adoptions and fresh-process continuation in the
full 2,394-entity scene. It uses the sealed native 0.0.167 implementation and
retains all fifty gameplay globals, four component schemas and fourteen v7
snapshot payload members. Independent original-file review joins 3,927 native
calls, 76 complete snapshots, 31 byte-exact/type-exact whole-file pairs and
22 complete prospective edit forecasts. All native hosts and connecting clients
close with code zero; the external Job ends empty without forced cleanup.

Twelve fixed primary intervals establish at least 1,801.192437 seconds, with
1,872.608762 total unpaused observation-event seconds including discarded play
and cold continuation. Every conservative cadence interval fits 58–62 ticks/s;
this is not rendered FPS. Six separately declared semantic Ticks verify changed
bodies. The same-operation short rehearsal remains a separate result without
thirty-minute credit. [Original results](evidence/m2-mixed-coreclr-reliability.json).

The integrated recorder retains 2,018 real OS queries, 431 phase marks and all
sixty fixed thirty-second analysis windows. Private commit rises early and later
window medians level out; changing module/content lineage prevents a causal
allocation conclusion. Matched observer overhead, unexplained continuing memory
growth, foreground frame budgets, physical interaction, clean installation and
the wider Alpha gate remain open. The earlier
[short CoreCLR integration](PERFORMANCE_YARD_CORECLR.md), original startup and
verifier failures retain their separate scopes and verdicts.

Version 0.0.167 adds opt-in [CoreCLR callback metrics](MANAGED_CALLBACK_METRICS.md):
fixed per-module Initialize/Tick/Control counters, current-thread allocated bytes
and runtime-wide GC deltas observed during callbacks. Default loads do not
measure; NativeAOT reports unsupported. Reads never force collection, and
attempts remain diagnostic when native state rolls back. Successful reload or
restore starts a fresh counter lifetime; counters and the enable flag are not
saved gameplay state. The gameplay C ABI, binary SDK and save codec are unchanged;
the public C++ configuration layout extends and does not establish binary
compatibility. These extensions are outside the frozen contracts.

The new bridge passes 171 compiled helper checks against the retained binary
SDK. Six Windows native suites and five Linux headless CTests pass. A real
Windows CoreCLR fixture passes default/off/opt-in, allocating and throwing
callbacks, returned-but-rejected writes, compatible reload, old-bridge rejection
and retained NativeAOT reads. Independent file review joins 357 original calls,
twenty complete checkpoints and eight exact whole-file state pairs. The first
collector's final newline census failure remains failed. Full-scene prerequisites
also retain an import failure, a pre-play census/cleanup failure and a distinct
raw-versus-canonical metadata assertion failure. These focused fixtures alone do
not qualify full-scene CoreCLR play. Recording overhead, sustained memory growth
and the wider Alpha gates remain open. The desktop profiler does not yet display
these managed aggregates.
[Results and boundaries](evidence/m2-managed-callback-metrics.json).

Version 0.0.166 adds explicit background native play for unattended agents:
real elapsed-time simulation, a nonfocusable window, owner-controlled pause and
no physical input routed to gameplay. Presentation has its own nominal 60 Hz
opportunity gate; minimized simulation continues without claiming presentation
readiness. Optional audio and lens interpolation are admitted separately from
physical controls. Existing interactive/replay defaults remain available.
Thirteen Windows CPU executions pass. A native background-window check passes
161 calls, compiled Tick/Control, complete paused-save preservation, same-window
Load replacement, guarded BMP capture/retry and actual minimized progression.
Its 52 raw performance rows contain 40 successful presents and zero eligible
foreground cadence samples; this is not a performance budget qualification.
[Workflow and limits](LIVE_PLAYER.md#background-play-for-agents).

The full Performance Yard also passes two warm save/load cycles and fresh-process
continuation through the new clock: 2,394 authored entities, 24 animated rigs,
768 props, 32 dynamic bodies, 64 lights, fifteen cooked assets and retained
NativeAOT gameplay at 1080p with deferred lighting and medium GTAO. Its authored
overview camera uses 50° FOV; settings are not matched to the earlier focused
performance cohort. Five play intervals total 19.132 seconds, with nine complete
checkpoints and seven exact whole-file comparisons. Twenty-nine actual process
memory queries join sixty-nine phase marks across two process identities.
This validates recording integration, not recording overhead, steady memory,
VRAM peaks or the thirty-minute mixed-reliability gate. Thirteen Linux CPU
CTest entries pass with original deadlines, and separate file audits verify
the Windows and Linux records. Earlier source-preparation and reader-limit
failures remain recorded; no native workflow verdict was regraded.
[Results and scope](evidence/m2-background-player.json).

Version 0.0.165 lets agents inspect original skin-joint membership and animation
channel metadata before cooking, with paged fingerprint guards and unchanged
legacy responses. Explicit retarget maps can use that topology without first
importing the sources. Optional development-job process observations retain raw
leader exits and cleanup requests; default status, legacy exit projection and
retry receipts stay unchanged. Both extensions are outside the frozen contracts.
Eight Windows native executions, four new topology groups and the legacy
retarget checks pass. Three actual .NET compiler jobs verify success, structured
CS1525 failure and repair through the Python helpers. All 289 selected old/new
source response pairs and four complete cooked packages match exactly.
All twelve Linux CTests pass under their original limits, but the enclosing
run remains failed: retained intentional FBX size-rejection fixtures exceed
the collector's declared output bounds. A separate file audit verifies the
tests, identities and that failure without changing its verdict. The optional
external-character case is skipped on both systems. New rendering, physical
interaction, performance and broader Alpha gates remain separate.
[Source topology](ANIMATION_RETARGETING.md#inspect-the-original-sources),
[process facts](DEVELOPMENT_JOBS.md#process-and-cleanup-observations),
[results and scope](evidence/m2-source-topology-process-inspection.json).

Version 0.0.164 adds an optional installed CoreCLR authoring pack: matching
bridge/SDK, prebuilt component analyzer and binding generator, with the existing
NativeAOT publisher. The default thirteen-payload v1 pack remains available;
v2 admits seventeen payloads and verifies all three SDK copies. Actual Windows
installed compilation, structured CS1525 diagnostics, repair, compatible reload,
compiled component/Control rollback and complete warm/fresh-process save
continuation pass 697 calls and seventeen complete version-7 checkpoints while
the engine checkout pathname is unavailable. Its external supervisor observes
seventeen processes and closes empty without forcing cleanup; the same checkout
directory is restored. Independent file checks
join the original requests, native replies, saved bytes, compiler images and
whole-document comparisons. A separate full NativeAOT route using v2 passes
865 calls, eighteen checkpoints and relocated readonly consumption, with all
thirty-two processes observed by external supervisors that close empty without
forcing cleanup; this run excludes the test-created
source project during bundle consumption, not the engine checkout. Six Windows native suites and eleven Linux headless
CTest entries pass; portable pack checks pass on both systems, with one Windows
symlink case skipped. No runtime API/schema or native ABI changes are introduced.
Clean-machine installation, new timing/rendering and the broader Alpha gates
remain separate. [Installed workflow](AUTHORING_TOOLS.md),
[results and scope](evidence/m2-installed-coreclr-authoring.json).

Version 0.0.163 fixes deferred remote selection in the desktop editor. Authored and live-component drafts retain their original targets, fields and guards until resolution; Apply, Reload and completed edit-back reconcile the latest remote choice, including clear or deleted targets. Read failures retain drafts, expose Reload recovery and block Scene manipulation; automatic field-callback errors cannot unwind the GUI or recursively retry. All 34 production-linked model scenarios and 302 assertions pass on Linux and native Windows using the same managed image. Existing component/save regressions pass, and the complete Windows-targeted editor compiles. Four checks using the actual compiled EditorModel, ComponentEditorModel and NativeHost over the installed 0.0.162 native bridge pass 53 assertions, including complete authored-document/history preservation and original-target Apply receipts. No window, rendering, focus or input is used; displayed interaction and docking remain separate Alpha work. [Editor behavior](DESKTOP_EDITOR.md#current-authoring-controls), [results and scope](evidence/m2-editor-selection-reconciliation.json).

Version 0.0.162 adds a relocatable [NativeAOT authoring pack](AUTHORING_TOOLS.md): binary C# SDK, prebuilt component analyzer and native binding generator, Entry source and publisher. Native profiles pin its manifest and complete inventory, reject changed queued packs and revalidate after publication; omitted packs preserve the checkout workflow and historical fingerprints. Actual Windows publication, adoption, native callbacks, full saves and relocated export pass 894 calls and eighteen complete checkpoints while the engine checkout pathname is unavailable. All 32 processes close naturally; the same checkout directory is restored with the selected input fences unchanged. Portable checks pass on Windows/Linux; native policy coverage combines six original Windows suites, a successor fixture and six original Linux tests plus the corrected fixture under the unchanged 60-second limit. The initial Linux timeout, missing C# fixture callback and auditor banner assumption remain separate failures. The fixture-only rebuild leaves all production binaries exact. CoreCLR pack distribution, clean-machine installation, rendering and broader Alpha qualification remain separate. [Results and scope](evidence/m2-installed-authoring-tools.json).

Version 0.0.161 imports separate opaque grayscale FBX roughness and metalness maps into the existing linear material texture, preserving independent scalar factors. Seven Windows native executions and eighteen protocol tests pass; a fresh Linux headless build passes fourteen CTest entries, including all nine legacy FBX protocol methods and three new scalar-map groups. Exact packed pixels/mips, image reuse, analytic animation, atomic rejection, same-source repair and source-independent cooked reopening are checked. Comparing native 0.0.158 with 0.0.161 preserves all 26 accepted cases across 12 byte-identical packages and all 58 complete decoded errors. The optional original-character retarget case is skipped on Linux and exercised on Windows; two legacy filesystem methods remain unexecuted on Windows. General exporter compatibility, new rendering and broader Alpha gates remain separate. [Supported profile](FBX_IMPORT.md#roughness-and-metallic-textures), [results and scope](evidence/m2-fbx-scalar-maps.json).

Version 0.0.160 adds opt-in [process-memory query timing and phase association](MEMORY_TIMELINE.md) to the reliability tooling. Exact integer-clock intervals, observed process identities, conservative boundary handling, retained partial failures and bounded reports have portable contract checks. An actual native Windows self-process probe passes seven OS counter queries: five are assigned and two deliberately cross phase boundaries. The integrated soak recording, its representative overhead and the cause of retained game-memory growth still need native game qualification. Normal sampler reports and soak checks retain their default path. No engine or GPU workload is run for this tooling checkpoint. [Checks and scope](evidence/m2-memory-timeline.json).

Version 0.0.159 qualifies twenty encoded PNG texture edits on the full Performance Yard at **0.854 s mean and 0.909 s p95**, meeting the selected one-second target on Windows/NVIDIA. Each interval includes actual PNG read/decode, mip cooking, cached-package validation, authoring, live adoption, matching presentation observation and a fresh verified capture. Expected authoring-byte preparation is separate; preparation through verification reaches **1.426 s p95**. The cohort uses native 0.0.158 and the retained 0.0.94 Native AOT game. All 21 captures match the four actual reference states exactly. Complete version-7 saves retain all 14 payload keys, both cameras and all 50 gameplay values except the two legitimate adopted-content identity fields; original scalar materials and omitted inherited maps remain exact. A separate missing-package attempt preserves the entire previous snapshot and succeeds on retry after exact restoration. Independent audits join every raw request, save, capture, mask and input identity, and separately verify original PNG pixels against cooked base mips. This is one paused 1080p workload; cold-start latency, other devices, advancing-game edits, foreground/physical interaction and broader Alpha gates remain open. [Measurement boundaries](LIVE_TEXTURES.md#representative-encoded-texture-iteration), [samples and receipts](evidence/m2-live-texture-iteration.json).

Version 0.0.158 reserves a bounded full-frame allocation for exclusive BMP serialization, retaining SDL's encoding, exclusive creation and file flush. Seven Windows native executions and three cooperative Vulkan window groups pass. A fresh native 0.0.158 Performance Yard cohort changes all 24 character materials twenty times at **0.574 s mean and 0.660 s p95**, meeting the selected one-second scalar-edit target. The full workload retains 2,394 authored entities, 768 props, 64 lights, 32 dynamic bodies, medium GTAO and the retained 0.0.94 Native AOT game. Twenty-one 1080p captures match the earlier native reference bytes exactly; complete version-7 save payloads retain both cameras and all 50 gameplay values, apart from the two legitimate material-baseline identity fields. Expected authoring bytes prepare outside each timed interval and have separate timing records. The earlier 2.304 s p95 cohort remains a missed budget; both the engine allocation and verifier changed, so this is not an isolated causal end-to-end comparison. Encoded texture timing, other devices, foreground interaction and the broader Alpha gates remain open. [Measurement boundaries](LIVE_MATERIALS.md#representative-scalar-iteration), [samples and receipts](evidence/m2-live-material-iteration.json).

Version 0.0.157 records a fresh paused Windows CoreCLR Relay Yard cohort using the qualified native 0.0.156 engine and retained 0.0.88 managed tooling. Twenty real source edits and 25 compiler jobs pass at **1.959 s mean and 2.206 s p95**, meeting the selected three-second warm edit-to-first-verified-Tick budget. Every reload preserves complete typed version-7 native state, both cameras and all 50 gameplay values; changed three/four-metre behavior is verified on the first updated tick. A separate six-edit pilot qualifies paging and real stale guards. Independent audits join compiler requests/images, all journal records, saves and captures; the measured Job's 78 processes close naturally. This independent cohort does not establish a causal comparison with historical 0.0.108, cold builds, new SDK/Native AOT support or the broader Alpha gates. [Workflow and measurement boundaries](RELAY_YARD_ITERATION.md), [samples and receipts](evidence/m2-relay-yard-iteration-156.json).

Version 0.0.156 lets incoming shared-CLI requests interrupt voluntary idle-player waits, while preserving owner maintenance, capture invalidation and paced presentation. Seven Windows native executions, three actual SDL/Vulkan cooperative-window groups and eight Linux headless CTest entries pass. One matched paused 640×480 UI fixture on the RTX 4070 Laptop GPU reduces median world/player/gameplay inspection latency from 15–16 ms to 0.20–0.68 ms across 128 requests per method. Complete saved payloads remain unchanged around observation and restore exactly on same-window Load. Read-phase frame counts differ; the separate quiet sample uses more host CPU, so no idle-power or representative rendering improvement is claimed. The first driver attempt remains failed and excluded. The three-second 20-edit target and broader Alpha gates remain open. [Scheduling and reproduction](LIVE_PLAYER.md#shared-idle-scheduling), [measurements and scope](evidence/m2-cooperative-player-poll.json).

Version 0.0.155 identifies contained external FBX texture-read failures through versioned import and source-inspection errors: relative dependency, reason, known size, effective byte limit and donor index. Seven Windows native executions, seven selected Windows FBX tests and all eight retarget tests pass. A fresh Linux headless build passes eleven CTest entries, including all nine FBX protocol tests; its optional original-character retarget case is skipped and is exercised separately on Windows. Each platform verifies 36 typed dependency errors, unchanged same-owner authoring/history and packages on rejection, same-request repair, and cooked-model reopening after source removal. Two filesystem methods remain explicitly unexecuted on Windows. The short-read/open-failure branch is source-reviewed only. Existing path, image and material admission remains unchanged; no new rendering, performance or Alpha qualification is implied. [Repair guide](FBX_IMPORT.md#repair-an-external-texture-dependency), [results and scope](evidence/m2-fbx-texture-dependencies.json).

Version 0.0.154 adds opt-in GPU-memory observation recording to the existing Performance Yard reliability harness. It consumes already-returned player reports, keeps bounded owner/device/cache and terminal observations, and reports telemetry errors/omissions separately from functional gameplay. The workload, focus, timing and save predicates are unchanged. Portable collector/integration checks and offline retained 0.0.152 report ingestion cover the new recording path; no new representative performance, foreground acquisition, lifetime/peak VRAM or Alpha qualification is implied. Recording overhead and a genuine representative run remain open. [Guide](PERFORMANCE_YARD_RELIABILITY.md#optional-gpu-memory-recording), [checks and scope](evidence/m2-gpu-memory-observations.json).

Version 0.0.153 qualifies one fresh Codex management workflow, Beacon Foundry, using the supplied SDK 0.0.150 and native 0.0.149 cohort. The original run completes two publications and two exports with natural process closure. Independent source and actual relocated readonly campaigns earn separate V1 saves, verify complete restoration and an explicit V2 global-field upgrade, then complete warm and cold newly spawned work. Together with three paused Vulkan captures and UI/pixel review, 6,476 independent RPCs pass their declared checks. Queue, progress, allocator, strong-reference and all-global callback forecasts retain their stated scope. All three selected Alpha game families and both agent clients now have bounded evidence; broader Alpha gates remain open. Earlier failed management workflows remain failed. Public-source rebuild, physical input, representative performance and clean-machine installation are separate; capture/UI frame IDs differ and only unchanged committed state is joined. [Original source](evidence/fixtures/agent-beacon-foundry/README.md), [results and limits](evidence/m2-agent-beacon-foundry.json).

Version 0.0.152 adds experimental GPU heap allocation estimates and dynamic budgets to player/capture diagnostics, CLI smoke reports and desktop viewport reports. Four paused native players on the laptop’s AMD and NVIDIA devices each produce five usable cached samples; four pairs of saved payloads preserve complete state byte-for-byte across observations, stopping and separate capture. Device identity, cadence, sample immutability, native receipts, raw checksums and frozen terminal reports are checked. Four World captures, two CLI smoke renders, seven Windows native suites and five Linux headless tests pass. The Linux rendering-disabled CLI reports unknown data. A failed graphics-ownership request in the first verifier attempt remains retained. Actual unsupported-device behavior, embedded editor sampling, residency/peak memory and representative performance remain separate. [Guide](GPU_MEMORY.md), [results and scope](evidence/m2-gpu-memory.json).

Version 0.0.151 gives newly exported Windows launchers a per-user save directory keyed by the verified project ID. Explicit roots take precedence; direct and service launches retain explicit storage setup. Actual generated launchers save, restore and reopen after relocation using the retained Native AOT SaveProbe. A separate readonly owner verifies complete checkpoint restoration before callbacks and the subsequent 24-global forecast. Six Windows native suites, the focused 50-command/20-call CLI regression and seven Linux headless tests pass. The Python wheel passes isolated imports on both operating systems. Invalid default paths and an actual NTFS junction are rejected. The original profile-cache assertion and source-drift qualification failures remain retained. Save-image compatibility, automatic game-level loading, physical input, performance and the broader Alpha gates remain separate. [Storage setup and reproduction](GAMEPLAY_SAVES.md#configure-storage), [evidence](evidence/m2-default-launcher-saves.json).

Version 0.0.150 exposes read-only `Get<T>`, `TryGet<T>`, `Query<T>` and `IsAlive` on C# `ControlContext`, using the existing native component services. Compiled controls can inspect committed queues and inventory before accepting an action, without advancing simulation. A fresh Windows Native AOT fixture checks all five scalar and bounded-array kinds, complete queries, local-copy isolation, same-tick edits, immediate full-queue refusal and failed-callback rollback. This is an SDK addition over the qualified native 0.0.149 backend, with no services ABI change. The original management workflow remains failed after a separately confirmed deferred-refusal bug in its game code; Alpha management breadth remains open. [API](CUSTOM_COMPONENTS.md#reads-in-compiled-controls), [fixture](../tests/control_component_reads_gameplay/README.md), [evidence and limits](evidence/m2-control-component-reads.json).

Version 0.0.149 releases [runtime game-session v1](RUNTIME_GAME_SESSION_V1.md): 19 selected runtime/state/spatial/UI/save methods in three Windows x86_64 contexts, with explicit backend/target availability and frozen request/result artifacts. The packaged Python validator is independent of the existing prospective 21-method surface. All 174 portable tests pass on each of Linux and Windows; six native Windows suites and three actual schema99 discovery scopes pass. The unchanged scalar and collection consumers pass 742 and 1,299 calls against the new source and legitimately exported executables, retaining their original compiled images and cold-save checks. A separate native146 fixture passes 873 calls covering defaults/paging, compiled eligibility, literal consent, acknowledged recovery and durable cross-owner retry. Earlier retained games supply additional result/behavior evidence. Failed preflights and stale test assumptions are retained. Bootstrap, arbitrary upgrades, SDK/ABI, other native targets, physical input and broader Alpha/performance qualification remain separate. [Evidence and exact scope](evidence/m2-runtime-game-session-v1.json).

Version 0.0.148 records a fresh Claude-authored puzzle/adventure workflow using native 0.0.146 and SDK/reference checkpoint 0.0.147. Pump House reaches publication, adoption and Windows export in one original session: one publication, two exports, 26 script attempts including six failures, and 33 naturally closed native invocations. Independent source and actual relocated bundled services pass 3,880 native calls, including 3,825 selected candidate-validated successes. Eight comparisons preserve the complete version-7 native snapshot/document and selected entity/UI/registry/schema/value state before restored callbacks. Four subsequent checks predict all 25 gameplay globals from actual native owner metadata and camera rays. Real controller input verifies pickups, rejected prerequisites, moving collision bodies, bridge traversal and completion; cold Welcome Load and New Game preserve the old checkpoint. The original case is unavailable during exported execution and restored byte-for-byte afterward. Three independent 1280×720 Vulkan captures join logical UI at the same boundary; text is readable with mid-word wrapping and close framing. The interrupted first provider trial and failed pre-native verifier admission remain recorded. The default launcher needs an explicit external save root, portable source-record rebuild and interactive input remain unqualified, and the wider Alpha/runtime-contract/performance gates stay open. [Source record](evidence/fixtures/agent-pumphouse/README.md), [evidence](evidence/m2-agent-pumphouse.json).

Version 0.0.147 adds explicit recovery-consent checks to the opt-in result validator and a retained-game recovery/upgrade consumer. Thirty-four portable response tests pass on Linux and Windows. Using unchanged native 0.0.146 executables and genuine retained 0.0.85/0.0.86 Native AOT images, four naturally closed owners pass 694 calls, including 675 selected candidate-validated successes and seven expected errors. A legitimately written but test-owned corrupted generation 3 selects the original verified generation 2 at tick 567. An explicit plan preserves all 49 globals and defaults one new field; full native payload comparison before target callbacks permits only the approved gameplay change. Six denied loads preserve complete selected observations, save routing/queues and files. Historical retries preserve the live state with the plan absent. Actual controller/camera-ray Use collects the next cell and retires exactly one entity; a new healthy save restores fully and exactly in a fresh actual bundled executable. After callbacks, three owner-observation globals are checked against each owner's native epoch/restore generation; every other selected/native payload field remains exact. Legacy snapshot 5 reconstructs current snapshot 7 only through the checked frozen camera records and singleton instance maps. The failed camera-selection export and five failed verifier attempts remain recorded. No native code is changed or recompiled here; broader upgrades, rendering, performance, physical input and stable runtime/Alpha qualification remain separate. [Workflow](../examples/relay-yard/UPGRADING.md#focused-recovery-and-exported-game-consumer), [evidence](evidence/m2-retained-save-recovery-upgrade.json).

Version 0.0.146 fixes a stale save-generation request that could remain resolving and block gameplay after durable receipts rolled over. A first-invocation rejection explicitly observed before publication now completes as failed; uncertain publication still resolves its retained identity. The original native 0.0.142 diagnostic reproduces the defect at generation 33 with receipts 2–33. New Windows native 0.0.146 source and exported executables pass 2,355 calls, including 2,330 selected candidate-validated successes and twelve expected query errors. Missing loads and stale writes preserve stored files and the callback's specified committed changes; repeated queries/retries and same-owner/cold restoration compare complete selected observations. The unchanged scalar and collection consumers also pass against the new executables. Seven Windows native suites and seven Linux CTest selections pass; Linux simulation is disabled. The background Windows World suite uses a separately published current-SDK Native AOT SaveProbe, while the source/export consumer retains the earlier ComponentGame image and its 0.0.142 descriptor. This does not qualify arbitrary unknown outcomes, corrupted-slot recovery, upgrades, full internal state, renderer/editor interaction or a broader stable API/ABI. [Reproduce](COMPONENT_GAME_WORKFLOW.md#save-failure-and-recovery), [evidence and retained attempts](evidence/m2-save-publication-rejection.json).

Version 0.0.145 adds an all-five-kind compiled collection consumer and a selected collection preparation profile. The fresh Native AOT module uses generated capacity-two int32/int64/float32/float64/entity buffers plus one scalar in a 256-byte native component. Source and actual bundled native 0.0.142 services pass 1,299 calls, with 1,260 selected candidate-validated successes, eighteen expected errors and ten complete selected source/export state pairs. Full, shortened, empty and refilled arrays preserve their wire types and order; historical edits return retained outcomes without reapplying state. Four compiled failures and fourteen invalid/stale edits preserve complete selected observations, save routing/queues and external save files. Two same-owner restores plus cold restoration and continuation pass exact selected comparisons. The original scalar consumer also passes all 742 calls after the preparation extension. Publication, preparation and both consumers close naturally; the failed pre-compiler path-selection attempt remains recorded. This qualifies capacity-two readonly collection consumption, not generated Clear/RemoveAt/full-buffer operation coverage, hidden wire padding, arbitrary capacities, migration, complete internal snapshots or a stable runtime/Alpha release. [Workflow](COMPONENT_GAME_WORKFLOW.md#bounded-collection-profile), [results](evidence/m2-collection-workflow.json).

Version 0.0.144 qualifies a fresh current-SDK Native AOT ComponentGame through source authoring and its actual exported readonly executable, using the retained native 0.0.142 runtime. The public preparation script creates the project, imports Health/Interaction schemas, authors their instances, adopts compiled gameplay and exports without changing its inputs. Three native owners make 742 calls; 715 selected successful results pass the opt-in candidate validator, and twelve expected native errors are retained. Three pre-ticket source/export pairs, two same-owner save/load pairs and one cold readonly restore pair preserve complete selected typed observations. Four duplicate-write/later-tick exception checks preserve those observations, save routing/queues and external save files. Random ticket globals remain present; the cold owner's expired-ticket transition is checked explicitly. Fresh publication, preparation and gameplay Jobs close naturally. This covers scalar readonly components and completed/expired tickets; readonly arrays, resolving/failed tickets, full internal snapshots, broader error/ABI stability and Alpha release gates remain separate. [Reproduce](COMPONENT_GAME_WORKFLOW.md), [evidence](evidence/m2-compiled-component-workflow.json).

Version 0.0.143 adds opt-in Python successful-result checks for the 21 selected runtime/component/UI/save methods. Thirty-one new consumer tests and the unchanged nineteen authoring-response and seventeen observation tests pass on Linux and Windows. Independent offline validation checks 65,293 selected successful replies: 65,132 from sixteen retained native 0.0.134/0.0.141 traces and 161 from four focused native 0.0.142 captures. The focused capture joins 185 original request/reply records across source standalone/shared and readonly game scopes, including nineteen expected errors, stopped and active save restoration, typed component pagination, exact selectors and historical retries. All seven observed Windows Job processes close naturally. Rejected-read/selector checks preserve authored bytes and the selected runtime/gameplay/registry/UI/save-configuration observations; this is not a complete physics/component-instance/storage equality claim. Canonical component schemas and preserved embedded gameplay declarations are distinct, including valid optional metadata and declaration order. Nonempty readonly components, queued/resolving/failed tickets, recovered/upgraded saves and broader error/behavior/ABI compatibility remain separate gates; no broader stable API or Alpha qualification is released. [Result contract](WORKFLOW_RESPONSE_CONTRACT.md), [evidence and scope](evidence/m2-workflow-response-contract.json).

Version 0.0.142 adds a prospective 21-method runtime/component/UI/save request projection and comparison tool, with complete schema nodes, exact non-schema context and fail-closed reference scope. Thirty-six portable tests pass on Linux and Windows. The native gameplay path now validates integer tick/revision tokens before receipt lookup: retained Native AOT and current-SDK CoreCLR checks reject float-equal historical guards while valid typed retries preserve their results. The final CoreCLR component contract passes 463 RPCs and ten groups, including 100 collectible reloads, rollback, durable saves and fresh-process continuation. Six Windows native suites pass; the final fixture reseal preserves all tested compiled artifacts byte-for-byte. A genuine matched runtime/export passes whole typed-world freeze checks, and all three Windows discovery scopes pass without starting a player. The initial missing-architecture test environment and mismatched-export discovery attempts remain recorded failures. No Linux-native 0.0.142, broader stable gameplay/response/ABI contract, renderer, performance or Alpha qualification is claimed. [Request contract](WORKFLOW_API_COMPATIBILITY.md), [results and limits](evidence/m2-workflow-request-compatibility.json).

Version 0.0.141 adds optional authored shadow-filter selection, explicit capture/player overrides and new-project fractional-filter defaults. Legacy omitted fields retain point filtering. Rendering resolves the authored choice at each scene extraction, while runtime environments remain frozen. Six Windows native suites, ten lighting tests and thirteen project/export tests pass. Linux passes four non-renderer suites plus authoring, lighting and project contracts, with four documented simulation/runtime skips. Twenty-five NVIDIA and ten AMD controlled character captures pass, with ten exact-pixel comparisons; actual inspection shows smoother edges and improved contact in these fixed views. The forward shading delta is 0.005584 ms in this small fixture; deferred measurements remain noisy and inconclusive. The retained compiled game passes thirteen source and thirteen exported-game groups with full checkpoint continuation; the module is unchanged. Seven separate NVIDIA native-presentation captures pass across three paused player generations and one same-HWND hosted viewport: inherited and explicit filters, frozen runtime images after authoring edits, and exact authored restoration by explicit transactions. Avalonia, physical input, broader shadow quality/cost, caching, GI and RTAO remain separate work. [Contract](SHADOWS.md#filter-selection), [evidence](evidence/m2-shadow-environment-preset.json).

Version 0.0.140 adds read-only Python `cleanup_error` diagnostics to `WorldClient` and `JsonRpcProcess`. An active body exception propagates unchanged while callers retain access to the latest close `TransportError`; successful closes do not erase that history. All 49 client contract tests pass on each of Linux and Windows with native 0.0.134, including thirteen cleanup tests; the Windows Job closes naturally with no forced cleanup or source drift. [API and recipe](PYTHON_CLIENT.md), [evidence and limits](evidence/m2-python-cleanup-diagnostics.json).

Version 0.0.139 records a second bounded fresh Switchback workflow: its original supervisor passes with 36 native invocations and 31 naturally closed script attempts, including nine retained failed attempts. Independent source and relocated readonly game checks pass thirteen groups with complete checkpoint continuation; separate native Vulkan observations pass with declared original paths unavailable. This uses native 0.0.134, Python client/reference source 0.0.138 and the retained managed SDK 0.0.127. Earlier failed workflow verdicts remain unchanged; broader Alpha, physical-input and representative-performance gates remain open. [Evidence and limits](evidence/m2-agent-switchback-fresh-repeat.json).

Version 0.0.138 adds explicit Python `shutdown_host()` with native empty parameters and an [owned-host cleanup recipe](PYTHON_CLIENT.md#explicitly-close-a-host-you-own). Nineteen client/lifecycle tests pass on each of Linux and Windows using native 0.0.134. Attached-client close still detaches, and shutdown acknowledgement does not imply observed process exit. [Evidence and scope](evidence/m2-python-host-shutdown.json).

Version 0.0.137 preserves [another independently authored Switchback game](evidence/fixtures/agent-switchback-repeat/README.md). Its source and relocated readonly service each pass thirteen groups, nine complete checkpoints and five typed-exact save comparisons; separate Ready/Idle/Run Vulkan observations pass with the original project paths unavailable. Both source trees restore byte-for-byte. The original agent workflow remains failed after forced script cleanup and missing historical owner proof. The repeated-workflow Alpha gate stays open. [Results, native version and limits](evidence/m2-agent-switchback-repeat.json).

Version 0.0.136 adds [retired build storage maintenance](BUILD_STORAGE.md): explicit root selection, read-only reports, reviewed plans and guarded removal of proven compiler objects/PCH. Qualification passes 24 temporary-filesystem tests on Linux and 21 on Windows; three Windows symlink tests are skipped for unavailable creation privileges and pass on Linux. Retirement with no live writers or consumers is required; the helper does not detect or contain processes. [Evidence and limits](evidence/m2-build-storage.json).

Version 0.0.135 qualifies rebuilding the published fresh Switchback C# and project without changes, using copied current SDK/publisher sources and the native 0.0.134 runtime. The new Native AOT module passes all thirteen independent groups and 21,990 RPCs through four naturally closed owners, nine complete version-9 checkpoints and five typed-exact state comparisons. Preserve the failed environment diagnostic and rejected non-clean SDK preflight separately. Qualification profiles now retain the host processor architecture; actual isolated `.NET --info` succeeds. This closes the portable-source rebuild gap, while repeated fresh workflows, export/rendering of this new module and the remaining Alpha gates stay open. [Evidence](evidence/m2-agent-switchback-fresh-rebuild.json).

Version 0.0.134 adds [cached player readiness and pause conditions](LIVE_PLAYER.md#readiness-and-pause-conditions), including nullable platform observations, terminal retention and coherent historical command receipts. It updates the stale first-poll report detail without changing playback or focus policy. Five Windows native suites and three Linux non-rendering suites pass; both platforms pass two authoring-core identity tests and report the compiled 0.0.134 version. The AMD compiled UI/save-load workflow passes 353 RPCs; NVIDIA replay passes 32 genuinely advancing observations while its cached input-focus gate and interactive activity remain false. Interactive observations remain paused; physical input, real focus/minimize transitions and observation cost at scale remain unqualified. [Evidence](evidence/m2-player-readiness.json).

Version 0.0.133 improves [Python terminal-error diagnostics](PYTHON_CLIENT.md#failure-and-deliberate-recovery). `RpcError` retains the correlated method, RPC ID and original bounded request context while preserving native errors and existing exception formatting. It performs no automatic retry, schema lookup or parameter rewriting. All 32 client tests pass against native 0.0.132 on Windows and Linux, including real peer/native error context and deliberate recovery; the SDK wheel passes exact-content and isolated native checks. [Evidence](evidence/m2-python-rpc-diagnostics.json).

Version 0.0.132 adds [displayed game UI inspection](PLAYER_UI_OBSERVATION.md): immutable native bounds, clipping, computed font size and sampled hittability tagged with the actual presented frame. Exact player/session/generation guards remain required; optional Tick/UI guards allow live reads without a prior-read race. Native Windows UI/discovery/MCP checks and Linux non-rendering discovery/MCP/version checks pass. The actual AMD player passes 351 RPCs through compiled controls, UI edits and save/load; NVIDIA replay passes 32 genuinely advancing UI observations with compiled Tick-driven text. Focused interactive observation, physical input, atomic image/layout joins and observation cost at scale remain separate gaps. [Evidence](evidence/m2-player-ui-observation.json).

Version 0.0.131 adds a [fresh agent-authored Switchback implementation](evidence/fixtures/agent-switchback-fresh/README.md). Its original supervisor passes with eighteen repaired script attempts in one provider session. Independent native gameplay passes thirteen groups and 21,990 RPCs through four naturally closed owners, including nine full version-9 checkpoints and five typed-exact state pairs. The exported service passes the same groups and Ready/Idle/Run Vulkan observations while the original project is unavailable. Earlier workflow, presentation-assertion and renderer-plan failures remain recorded; the candidate gameplay source is unchanged. This qualifies one bounded fresh workflow using the retained 0.0.128 engine, not a native 0.0.131 build. The portable source rebuild is qualified separately in 0.0.135; the repeated fresh-workflow Alpha gate remains open. [Results](evidence/m2-agent-switchback-fresh.json).

Version 0.0.130 publishes the original [Switchback Range](evidence/fixtures/agent-switchback/README.md)
C# game, licensed cooked content and an independent native verifier. The portable
fixture rebuilds its SDK and Native AOT game, adopts the artifact and exports a
verified Windows bundle using the retained 0.0.128 engine with corrected runtime
notices. Thirteen gameplay groups pass across four naturally closed owners,
including nine full version-9 checkpoints and five typed-exact state pairs.
Both original fresh-agent workflow verdicts remain failed; the corrected receipt
audit and independent game qualification are separate results. The repeated
fresh-workflow Alpha gate remains open. [Results](evidence/m2-agent-switchback.json).

The actual relocated `game serve` route passes the same thirteen groups through
four fresh host/client pairs with an unchanged bundle after owned build-source
paths are removed. Ready/Idle/Run Vulkan captures show real GPU skinning and
4× world/foreground MSAA. The full checkout remains installed; clean-machine,
physical-input, audio-listening and performance gates remain open.

Version 0.0.129 completes the identified SDL runtime-notice packaging gap.
Installed rendering runtimes include the original yuv2rgb BSD notice, the
selected HIDAPI BSD terms and an explicit selection note. Configuration checks
the pinned upstream notice bytes. Actual CMake installation and native Windows
export/inspection verify the added payloads; the Windows export check uses the
retained 0.0.128 runtime. [Recorded scope](evidence/m2-sdl-runtime-notices.json).

Version 0.0.128 adds [guarded project gameplay adoption](PROJECT_GAMEPLAY_ADOPTION.md).
The CLI and profile-scoped agent service verify and copy a published Native AOT
artifact, then update the manifest using exact project/artifact hashes and a
durable request receipt. Historical retries preserve later project edits and
can outlive the original artifact. Prepared recovery requires the recorded
manifest, world and input boundaries; torn request-owned staging is retained
before reconstruction. Adoption neither executes gameplay nor changes the
world or existing saves. MCP keeps it behind separate build consent. Schema
revision 95 exposes the project operations without changing the gameplay ABI.

Four selected Windows native suites and thirteen project regressions pass.
Five adoption groups cover 41 RPCs and seven native owners, including six
independently authored prepared/torn-file boundaries. Three supplemental
recovery cases pass eight RPCs. The retained Traversal Yard Native AOT artifact
runs on the new engine, completes its objective and verifies nine version-9
snapshots with five complete state pairs across two native owners and 519 RPCs.
One existing SDK error projection is recorded explicitly: absent optional
error data becomes null, with unchanged native code/message. The 62-file,
98,938,204-byte relocated export passes inspection with unchanged contents.

Windows adoption supports long staging paths. Directory publication now retries
selected Windows errors while preserving ownership, complete content checks and
no replacement. Controlled starter-project tests verify transient sharing
recovery, a held-handle ten-attempt failure and rejection of mutated staging.
Their observed error is Windows sharing violation 32; other admitted errors
were not independently induced. Completed native/adoption/game/recovery results
are revalidated from a closed earlier owner; its three export retry timing
misses remain excluded. A separate successful owner executes the publication
cases. Both qualification Jobs close naturally with no active or terminated descendants.
[Results](evidence/m2-project-gameplay-adoption.json).

These are bounded Windows handoff and continuation checks. Synthetic recovery
states do not qualify power-loss recovery, and relocated inspection does not
add rendered playback, physical-input or clean-machine coverage. Fresh agent
workflows, broader compatibility and Alpha acceptance remain open.

Version 0.0.127 adds [Traversal Yard](../examples/traversal-yard), a complete
small first-person C# course combining native steps, crouch clearance, a moving
lift, three beacon objectives, camera zoom, an imported animated courier and
durable checkpoints. CoreCLR and Native AOT each pass five groups through public
semantic inputs, with 702 and 708 RPCs respectively, two native owners and nine
selected version-9 snapshots. Four complete snapshot pairs match on each
backend; Native AOT also preserves exact state after denied module replacement.
CoreCLR compatible reload preserves state apart from the gameplay revision and
its digest. Continuation compares independently cold-restored owners.

Three AMD Vulkan captures use the authored sky, directional shadows, 4× MSAA
and fractional nine-tap PCF at 960×540. These checks qualify the sample's
scripted course and rendered checkpoints, rather than physical-input comfort,
AA/AAA visual quality or game-scale performance. The existing locomotion and
query profiles remain unchanged; there is no new gameplay ABI.

The installed runtime declaration now reports the current 336-byte epoch-7
services prefix and its available gameplay features. A configuration-only
correction leaves compiled native and managed artifacts unchanged. Fifteen
descriptor regressions reject stale declarations and check enabled-feature
membership against the native contract. Shipping symbol removal preserves
loadable section bytes and loader semantics, including retained crash IDs.

The relocated Windows Native AOT bundle passes six commands and 564 RPCs
across authoring and cooked-world checks. With original owned source paths
absent, it presents 1,401 frames over 1,400 replay ticks on NVIDIA, then completes
the course through semantic inputs in a separate cooked-world run. Nine saves
and five complete snapshot pairs verify UI Save/Load and cold continuation.
Four 960×540, 4× MSAA captures have no reported NVRHI errors. The 62-file,
98,568,923-byte closure remains unchanged and meets existing export limits.
All owned processes exit naturally. These are scripted single-machine checks;
physical devices, clean-machine installation and Alpha acceptance remain open.
[Results](evidence/m2-traversal-yard.json).

Version 0.0.126 adds optional [native character locomotion](CHARACTER_LOCOMOTION.md)
for steps, walkable slopes, floor following and supported kinematic platforms.
The frozen profile selects a Jolt CharacterVirtual motor with a separately owned
query capsule; omission retains the physical-character backend. Reported
post-tick velocity measures actual foot displacement, while integration intent
remains separate. Obstruction-safe stance and planar root-motion ownership
continue through the existing controls, without a new C# service extension.
Schema revision 94 exposes the configured profile and cached ground vectors.
Strict version-9 snapshots preserve motor pose and both velocities, install
saved stance shapes first and reconstruct support after all body poses.

Twenty-six native CPU suites pass, including nine locomotion groups. Three
four-group protocols pass 191 RPCs across six clean native processes. The
locomotion protocol checks authored steps, slope/height rejection, a separate
third-tread ray, platform transport, retries, frozen edits, complete rejection
rollback and exact 20-tick continuation between cold-restored owners. Compiled
CoreCLR and Native AOT consumers pass nine groups and 246 RPCs across four clean
processes, with complete state rollback, actual proxy queries, staged stance,
durable save intent and cold continuation. CoreCLR also qualifies compatible
reload. Ninety-two SDK ABI checks and sixteen publishing tests pass.
[Evidence](evidence/m2-character-locomotion.json).

These are synthetic geometry and compiled-control checks. They do not qualify
physical-input feel, animated foot placement, arbitrary crowded/dynamic support,
swimming, new rendering behavior or production performance. A rounded capsule
can remain supported by a steep tread-edge contact during descent; this does
not make that contact walkable. Portable continuation compares independently
cold-restored owners and does not preserve Jolt's internal warm contact caches.
This checkpoint does not establish Alpha readiness.

Version 0.0.125 adds [optional character stance](CHARACTER_STANCE.md).
Configured controllers shrink at their foot origin, use their authored crouched
speed and eye drop, and test native collision shapes before standing. A blocked
stand retains crouched posture and retries without another command. The profile
stays frozen through live authoring; camera-free actors use the same clearance
policy. Schema revision 93 adds guarded inspection and atomic stance commands.
The independent `character_stance_v1` extension appends a 336-byte epoch-7
services prefix; earlier declared profiles retain their bounded views.

Twenty-five native CPU suites pass, including seven stance groups and four
protocol groups with 62 native RPCs and two clean processes. Compiled SDK tests
pass 92 ABI checks and 16 publishing tests. Actual CoreCLR and Native AOT
consumers pass 523 RPCs across six clean processes, with exact quotas, staged
reads, pending births, complete rollback and cold save continuation. CoreCLR
also qualifies compatible reload. Forty AMD/NVIDIA forward/deferred Vulkan
captures match twenty independent authored-camera references pixel for pixel;
the eye drop visibly changes the synthetic course. Version-8 snapshots restore
the saved capsule before body state and preserve complete posture intent.
[Evidence](evidence/m2-character-stance.json).

These checks cover scripted crouch/stand, fixed-tick physics and standalone
320x240 rendering. Stairs, slope handling, moving platforms, swimming, physical
input and animated body crouching remain separate qualification work. Durable
continuation compares independently cold-restored owners; it does not serialize
Jolt's warm contact caches. This checkpoint does not establish Alpha readiness.

Version 0.0.124 adds opt-in `lens_interpolation` for interactive native players.
World and first-person FOV interpolate in logarithmic perspective scale between
the final two consecutive committed ticks; gameplay easing and saved lenses
remain authoritative. Camera pose, input and simulation are not interpolated.
This presentation policy adds up to one fixed tick of FOV lag. Ownership,
clipping, preference and discontinuity boundaries reset the pair. Default-off
output retains its existing metadata shape, and replay rejects interpolation.
Schema revision 92 also exposes `player.capture_current`: the native owner
atomically selects and returns a captured tick and full committed camera lenses,
then renders the exact immutable snapshot. The existing exact-tick capture API
retains its required tick guard. Both operations preserve identity, control,
session and applicable material/structure/UI guards and their original retries.
Twenty-four Windows native CPU suites pass, including six interpolation groups,
capture lifetime/ownership and strict discovery/admission checks. Four live
Native AOT cohorts exercise AMD/NVIDIA forward/deferred rendering at 320x240;
48 player/reference images form 24 exact reference pairs, including eight
unpaused fractional zoom/release captures. Each cohort checks seven rejected
current-capture guards without output or runtime changes. The unchanged,
qualified 0.0.123 gameplay artifact is consumed without a new SDK compilation;
the epoch-7 services prefix remains unchanged. Earlier failed observation
recipes are retained and excluded from these results. Physical ADS input,
camera-pose interpolation, continuous reconstruction history and game-scale
performance remain separate qualification.
[Contract](PLAYER_LENS_PRESENTATION.md),
[results](evidence/m2-player-lens-presentation.json).

Version 0.0.123 adds `CameraFovTransition.Evaluate` for authoritative fixed-tick
ADS easing. The stateless C# helper interpolates logarithmic perspective
magnification with smoothstep; endpoints and zero-duration snaps remain exact.
Caller-owned primitive phase fields survive saves and compatible reload.
Interrupted transitions start from the current committed lens, preserving
position continuity, with no velocity-continuity claim. The existing
`camera_lens_v1` marker, epoch-7 services prefix and schema revision 91 are
unchanged. Guarded lens getters are now available while the interactive player
runs; direct runtime mutation still requires pausing.
Twenty-two Windows native suites, 88 compiled SDK/ABI checks and 15 publisher
tests pass. CoreCLR and Native AOT consumers pass 176 and 165 native calls,
including independent curve samples, complete later-tick rollback, inert
mid-transition inspection and exact cold-restored continuation. CoreCLR also
preserves mid-transition phase through compatible reload. Actual interactive
windows on AMD and NVIDIA exercise running getters and blocked direct mutations;
32 forward/deferred captures match 16 independently authored reference pairs
exactly. The running transitions use scripted compiled gameplay; image captures
are paused checkpoints. Physical ADS input, rendering between ticks,
velocity-continuous reversals, continuous FSR history and game-scale performance
remain separate qualification.
[Contract](CAMERA_LENSES.md#fixed-tick-ads-easing),
[results](evidence/m2-camera-zoom.json).

Version 0.0.122 adds fixed-tick world and first-person lens controls for
ADS and zoom through schema revision 91 and the independent C#
`camera_lens_v1` extension. Complete FOV/clipping channels persist through
rollback, camera births, compatible CoreCLR reload and fresh saves. Camera
presence on each entity and first-person lens presence remain frozen; configured
instance births and retirements can change live camera membership. The 320-byte epoch-7
prefix preserves earlier profiles and their permissions; reads are bounded
at 256 per callback and writes at 64 unique combined targets per tick.
Player FOV preferences remain the neutral baseline, composed with gameplay
zoom by perspective magnification; first-person projection stays independent.
Camera-bearing snapshots use version 7, while camera-free worlds retain their
previous formats. Earlier Camera snapshots restore authored lenses.
Twenty-two Windows native suites, four API groups with 62 lossless calls,
83 compiled ABI checks and 15 publisher tests pass. Actual CoreCLR and Native
AOT consumers pass 216 and 205 native calls respectively, including complete
batch rollback and fresh-process reconstructed-state continuation. Sixteen
320x240 captures on AMD/NVIDIA forward/deferred paths match the independent
authored target lenses exactly, including eight live/reference pairs and four
world/foreground independence pairs. Renderer receipts identify the effective
world and foreground lenses. All accepted Windows Jobs close naturally.
Retained test-fixture corrections preserve strict version-7 validation and
genuine older-format coverage; failed attempts are excluded from qualification.
These checks do not qualify continuous-window ADS, presentation interpolation,
temporal reconstruction, a weapon framework or game-scale performance.
[Contract](CAMERA_LENSES.md), [results](evidence/m2-camera-lenses.json).

Version 0.0.121 adds independent foreground MSAA at one, two, four or eight
samples. An explicit shader averages HDR color and coverage before foreground
composition, sharing the ordinary tone map while keeping world products
separate. Schema revision 90 exposes the option through capture/player routes;
native player/editor CLI launches accept `--viewmodel-samples`. Default one
sample aliases resolved color and omits the new pass. Exact image-format/sample
support and existing resident/staging budgets reject unsupported requests.
Nineteen Windows native suites, four API groups with 48 lossless calls and a
render-graph matrix of 349 valid variants/632 rejected mutations pass.
Ten accepted hardware cohorts record 54 actual 320x240 synthetic captures on
AMD and NVIDIA. Four-sample foreground works with forward, deferred and FSR
Quality world rendering: each case has 465 partial edge pixels across all three
quarter-coverage classes, within one display RGB level of the independent
linear-HDR reference. Raw world radiance stays analytic; complete world products
match across foreground/empty/reference cases. Twenty-four default full BMPs
and their world probes match retained 0.0.120 results exactly. Malformed counts
reject without changing runtime state, and empty foregrounds preserve pixels.
All accepted Windows Jobs close naturally with unchanged admitted inputs.
A retained initial NVIDIA FSR fixture run rejected an overly strict assumption
that reconstructed radiance must equal authored raw radiance: its output differs
by one half-float step. The fixture successor records that value separately;
raw-radiance, edge tolerances and exact world-product equality remain enforced.
Hardware image qualification covers foreground counts one and four; two/eight
have graph-contract coverage and require device checks when requested. These bounded captures do not
establish game-scale performance, temporal AA or physical input latency.
[Contract](VIEWMODELS.md), [results](evidence/m2-viewmodel-msaa.json).

Version 0.0.120 adds a separate frozen Camera viewmodel lens and explicit
CameraDraw bindings. Named Game cameras render bound opaque arms/weapons with
independent FOV and self-depth; camera-hidden bodies retain world shadows.
The output-resolution foreground uses its own cluster grid and composites in
linear HDR after world resolve/reconstruction, before the shared tone map.
World depth, normals, motion and reconstruction inputs remain world-only.
Exact scene receipts include selected lens, drawable IDs and incarnations.
Nineteen Windows native suites, nine camera-draw groups and four API groups
with 48 lossless calls pass, including graph rejection, invisible binding caps,
instance remapping and complete fresh save restoration. Twenty GPU cohorts
record 130 actual 320x240 synthetic captures on AMD/NVIDIA forward/deferred paths,
checking independent projection, weighted animation, other-camera omission,
world-product isolation, unchanged default output and foreground light-grid
parity/overflow. Explicit lighting recipes include world MSAA4 and FSR Quality.
Two paused NVIDIA player windows check scalar/texture adoption, retained retries
and world-FOV preferences against authored references and six complete durable
checkpoints each. All accepted Windows Jobs close naturally with unchanged
admitted inputs. Foreground stays opaque and single-sample, without temporal
AA or reconstruction; it receives available world-atlas shadows but casts
neither world shadows nor foreground self-shadows. Lens/membership changes,
physical weapon clearance, gameplay ADS and game-scale performance remain
separate work. Logical foreground resident-plus-staging payload is capped at
384 MiB, with existing aggregate renderer budgets also enforced. This is not
measured Vulkan heap use or allocation-failure qualification.
[Contract](VIEWMODELS.md), [results](evidence/m2-first-person-viewmodels.json).

Version 0.0.119 adds opt-in planar root motion from frozen original model
nodes, with Extract diagnostics or collision-resolved Character locomotion.
Loop-unwrapped intervals and transition velocity history advance once per
physics tick; composed poses remove planar motion before IK and skinning.
Mounted rigs account for pivot, yaw and uniform scale. Character movement
ownership, staged enable controls, instance remapping and complete batch
rollback share the native owner. Root worlds use nested animation-state v5;
IK-only and older worlds retain their previous formats. Independent
`animation_root_motion_v1` appends the 304-byte epoch-7 services prefix.
Sixteen Windows native suites, ten root-motion groups, three API groups with
89 calls, 80 compiled ABI checks and 14 publisher tests pass. Actual CoreCLR
and Native AOT consumers record 156 and 147 lossless calls, with 23 and 21
complete durable checkpoints, full rejection rollback, save intents and
three grounded ticks matching independently reconstructed saves. CoreCLR
also preserves the complete checkpoint across compatible reload. Four GPU
pairs on AMD/NVIDIA and forward/deferred paths match independent geometry
exactly in full BMP pixels and HDR/depth/normal probes. A retained earlier
run found a roughly 3.3e-8-metre Character Y difference between uninterrupted
warm-contact physics and a fresh restore: typed saves omit Jolt solver/contact
caches. Immediate restore is exact; bit-exact future warm-contact simulation
is outside this contract. Accepted Windows Jobs close naturally with unchanged
admitted inputs. Vertical climbing, stride warping, automatic contact/foot
planning, desktop root controls and game-scale performance remain separate
work. These checks do not qualify an unpaused player-service route or close
Alpha. [Contract](ROOT_MOTION.md), [results](evidence/m2-root-motion.json).

Version 0.0.118 adds explicit native two-bone IK after base animation and
masked layers, with world/rig targets, pole points, weights, reach clamping and
cached committed observations. Frozen original-index chains remap through
hierarchical instances; commands, skinning and attached hit regions share the
corrected pose and complete rollback. IK worlds save nested animation-state
version 4, while worlds without IK preserve earlier serialization. Independent
`animation_ik_v1` appends a 288-byte epoch-7 services prefix without changing
older prefixes. Fifteen Windows native suites, nine IK groups, three API groups
with 88 recorded calls, 79 compiled ABI checks and 13 publisher tests pass.
Actual CoreCLR and Native AOT consumers record 118 and 109 lossless calls,
checking read/write limits, staged controls, complete failure rollback, save
intents and exact fresh-process continuation; CoreCLR also checks compatible
reload. Eight synthetic GPU captures across AMD and NVIDIA adapters and both
forward/deferred paths match independently calculated static geometry exactly
in full BMP pixels and HDR/depth/normal probes. All accepted Windows Jobs close
naturally with unchanged admitted inputs. Automatic grounding, full-body IK,
joint limits, root motion, desktop IK controls and game-scale performance remain
separate work. These checks do not qualify an unpaused player-service route or
close Alpha. [Contract](TWO_BONE_IK.md), [results](evidence/m2-two-bone-ik.json).

Version 0.0.117 implements immutable query-only HitRegion spheres, boxes and
capsules on existing entities, including imported rig nodes and hierarchical
instances. Composite hit tests use current native poses and geometry, exact
affine shape intersections and deterministic tie rules. Enabled region owners
suppress only their own physics proxy in this query; existing raycasts and
collision response retain their behavior. The independent `hit_regions_v1`
gameplay extension uses a 272-byte services prefix in epoch 7 and permits up to
1,024 admitted read-only calls per Tick. Twelve Windows native suites, seven
hit-region groups, four API groups and 78 compiled ABI checks pass. Actual
CoreCLR and Native AOT consumers check committed/staged bone poses, quota and
complete failure rollback, save intents and exact fresh-process continuation;
CoreCLR also preserves the complete checkpoint across compatible reload.
The API fixture records 56 interpreted calls; compiled consumers record 197
lossless calls across four clean native owners. All accepted Windows Jobs close
naturally with unchanged admitted inputs. [Results](evidence/m2-hit-regions.json).
This does not provide automatic anatomical regions, damage rules, IK, network
lag compensation or a production weapon framework. [Contract and example](HIT_REGIONS.md).

Version 0.0.116 adds an optional explicit node map to
`reference-rotation-v1` for differently named imported character and animation
nodes. The 1–1,024 pairs use guarded original-model indices, cover target skin
and selected donor-channel ancestry, and preserve bijective direct-parent/root
correspondence. Omission retains named matching. Explicit output uses target
topology while preserving target geometry, defaults and inverse binds; selected
position deltas still use donor IDs. Five Windows native CPU suites, eleven
retarget groups and all eight protocol tests pass, including the original
licensed character case with no skips. The protocol records 1,017 calls and
ten clean owners; schema-85 discovery exposes the exact bounds. The accepted
Windows Job closes naturally with unchanged source and asset inputs.
This does not infer anatomy, collapse
helper bones, solve contacts or extract controller root motion. Broader
character intake and Alpha qualification remain open.
[Contract](ANIMATION_RETARGETING.md#map-differently-named-nodes),
[results](evidence/m2-animation-node-map.json).

Version 0.0.115 adds opt-in named digital actions for independent fire, aim,
reload and game-specific controls. Explicit v3 profiles hold up to 32 named
bindings; omission preserves v1/v2 bytes and defaults. Marked C# games read
Held, Pressed, Released and Present during Tick. Held state repeats through a
batch; edges arrive on its first tick, including both edges of a quick tap.
The independent `input_actions_v1` extension appends a 264-byte services prefix
in epoch 7 while preserving legacy input and older negotiated prefixes.
Ten Windows native CPU groups, 77 compiled ABI checks, 11 publisher tests and
both input-profile/gamepad protocol groups pass; the profile suite skips one
Windows symlink case requiring privileges. Actual CoreCLR and published Native
AOT gameplay pass 149 and 140 recorded RPCs respectively: raycast hits, ammo,
aiming state, reload, independent entity input, rejected records and callbacks,
complete later-tick rollback, exact save restoration and fresh continuation.
CoreCLR additionally passes compatible reload. Two hardware Vulkan replays on
one AMD GPU match the full headless checkpoint across forward/deferred paths.
All accepted owners close naturally; earlier harness and compiler-lifetime
failures remain excluded. Desktop forwarding is source-reviewed, without a new
physical-input/editor qualification. Contexts, chords, analog named values,
rebinding UI, weapon assets and input-latency qualification remain separate
work. This slice does not close the Alpha gate. [Contract](INPUT_ACTIONS.md),
[results](evidence/m2-input-actions.json).

Version 0.0.114 adds guarded live texture adoption on existing authored PBR
primitives, static meshes and skinned meshes. Five maps, sampler settings and
normal/occlusion strengths share the scalar material epoch; omitted maps inherit
the original model, explicit null disables them, and removal restores inheritance.
Only selected texture intent and precisely associated dependency/provenance
changes are admitted. Nine Windows native checks and schema-83 discovery pass.
On one AMD GPU, 72 standalone forward/deferred captures verify 28 adoptions,
paired authored/live pixels, HDR probes and independent channel controls. Two
continuous players add 34 captures and 24 replacement cycles, preserving their
runtime owners through paused and running edits. A retained CoreCLR game adopts
a newly imported texture at tick 140 with its full saved gameplay payload intact
except the authored/content baseline, completes at tick 777, and exact-restores
in a fresh process before five callbacks. Its 4,181 settled native rows remain
retained. Disabled-backend Linux syntax checks pass. The corrected initial
fixture-lock failure remains separate from successful qualification. Import,
closure validation and upload are synchronous; these checks do not qualify
iteration latency, peak VRAM, physical scanout, general live scene changes or
Alpha completion. [Contract](LIVE_TEXTURES.md),
[results](evidence/m2-live-textures.json).

Version 0.0.113 adds explicit guarded scalar material adoption on existing
authored drawables with `PbrMaterial`. Base color, emission, metallic and roughness
change together with the frozen save baseline; the runtime session, simulation
state, gameplay image and asset owners remain intact. Schema revision 82 exposes
separate accepted material epochs and exact observed/submitted/presented snapshot
receipts. Eight Windows native checks and actual discovery pass. On one AMD GPU,
42 forward/deferred captures cover primitive, static and weighted bind-pose meshes;
ten further captures verify paused and running adoption in the same player window.
All authored/live comparisons match exactly. Four native window graphics groups
and Linux syntax checks of both disabled backends also pass. A retained CoreCLR
game adopts at tick 140 without changing its complete saved payload except the
frozen authored/content identity, completes at tick 777, and restores exactly in
a fresh process before five further callbacks. Its 4,180 settled native RPC rows
are retained losslessly. Corrected harness failures remain separate from passed
qualification. These checks establish functional behavior, not material latency,
texture/general scene adoption, physical scanout or Alpha completion.
[Material contract](LIVE_MATERIALS.md), [results](evidence/m2-live-materials.json).

Version 0.0.112 adds explicit version-3 save plans for entirely new custom
component types. Each type is bound to its exact target schema and listed
original authored entities that remain live in the checkpoint; new instances
receive declared defaults. Existing types, globals, native state and allocator
history stay preserved. Eight Windows native checks pass, including legacy-v1
restore and actual schema-81 discovery. A retained CoreCLR Relay Yard checkpoint
at tick 140 restores with its original image, upgrades to a separately compiled
target, verifies defaults before Tick, completes the remaining game at tick 777,
and exact-restores in a fresh process before five further callbacks. The 4,292
recorded native request/result/error rows also cover rejected edges, stale guards
and receipt retries. Source saves, compiled images and assets remain unchanged.
This qualifies the recorded Windows CoreCLR addition workflow; Native AOT
additions and automatic gameplay/editor upgrade selection remain unqualified.
[Results](evidence/m2-defaulted-component-additions.json),
[plan contract](SAVE_UPGRADES.md#add-a-defaulted-component-type),
[retained-game recipe](../tests/fixtures/relay_component_addition/README.md).

Version 0.0.111 adds independent `cast_shadows` and `receive_shadows` controls
for primitive, static and GPU-skinned drawables. Optional Boolean fields default
to true without rewriting old components; runtime definitions freeze the values.
Four native suites pass, including invalid-edit atomicity, authored undo/redo,
frozen templates and save restoration. Schema revision 80 exposes the controls.
Across forward/deferred paths and both shadow filters on one GPU, 108 candidate
captures pass; 32 images match the prior default captures exactly, and 12 explicit
true controls match omission. Visible/off-camera animated casters, disabled
casting with culling off, and independent receiving are covered. These fixtures
use AO disabled and do not qualify frame times, GI, caching or physical penumbras.
[Qualification](evidence/m2-renderer-shadow-controls.json),
[contract and usage](SHADOWS.md#per-drawable-controls),
[eligible draw counters](RENDER_DIAGNOSTICS.md#response).

Version 0.0.110 fixes a normal-bias point-shadow seam: cube-face selection and
projection now use the same receiver position. Both filters pass mirrored
deferred probes, with all 54 crossed-face measurements per filter staying
shadowed. The 24 baseline control bitmaps remain byte-identical. The expanded
public forward regression passes 49 captures, including cascades, all six point
faces, spotlights and moving/hidden/indexed casters. The Windows build and eight
selected native/SDK/Python groups pass. This fixes visibility correctness;
physical soft shadows, cross-face filtering, caching, GI and RTAO remain separate.
[Qualification](evidence/m2-point-shadow-face.json), [shadow behavior](SHADOWS.md).

Version 0.0.109 adds a bounded Python [evidence journal](EVIDENCE_JOURNAL.md)
with exact reconstruction; persistence success stays separate from experiment
success. An independent native 0.0.108 cohort with retained 0.0.88 managed tooling
passes 20 full-state C# edits and 25 build jobs using compact polling, batched
reads, an owned compiler, prepared restore and journal checkpoints. Mean is
**2.854906 seconds**; p95 is **3.003971 seconds**, missing the unchanged
three-second target. A fresh six-edit guard pilot is separate. Earlier full and
compact rewrite observations use different fixture bytes; the rejected journal
attempt is excluded. No matched comparison, causal improvement or Alpha closure
is qualified. [Results](evidence/m2-iteration-journal.json),
[all twenty samples](evidence/iteration-journal-native.json.gz).

The fresh 0.0.109 Windows build passes seven native/SDK cases, five discovery
requests and 25 pure journal regressions. Linux passes the journal, build-job and
runtime-observation suites (54 tests). These separate checks qualify persistence
and selected development contracts, without adding iteration timing samples.
[Qualification](evidence/m2-evidence-journal.json).

Version 0.0.108 adds Python `development_status` and `wait_for_development`.
The latter uses compact reads by default, passes each RPC the remaining finite
budget and returns native terminal outcomes. Local expiry retains detached last
status without cancelling work; native errors and interruptions propagate.
Twelve offline contract tests pass in checkout and installed-wheel form on both
Linux and Windows. Six real Windows SDK builds check success, syntax failure and
repair through both package origins, including complete diagnostics, exact
full/compact terminal projections, receipt replay and unchanged authoring state.
These client checks use the retained native 0.0.107 executable and schema 79;
they do not qualify a new native build, gameplay or iteration latency.
[Client recipe](AGENT_BUILD_JOBS.md),
[Windows qualification](evidence/m2-python-development-jobs.json).

Version 0.0.107 adds optional `development.inspect.include_output` in schema
revision 79. Omitted/true preserve the full response; false keeps authoritative
state, elapsed, errors, verified results, byte/truncation counters and compiler
ownership/use/retirement metadata while omitting raw client and compiler tails.
Native summary polling constructs that projection without copying the omitted
strings. Seven Windows cases pass, including real owned-SDK success, syntax
failure and repair with exact full-to-compact comparison. Five native discovery
requests verify the schema, strict flag typing, unknown-job rejection and
unchanged job catalog. No compact-polling latency improvement follows from these
correctness checks. [Qualification](evidence/m2-compact-development-poll.json).

A separate full-state 0.0.106 comparison passes twenty actual compatible edits,
25 build jobs and complete supported checkpoint/first-Tick checks per cohort.
Original reads with isolated compilation reach p95 6.972 seconds; owned
compilation reaches 7.732 seconds despite a better mean and native worker time.
With the same owned compiler and qualified batched rig reads, p95 reaches
3.759 seconds. All remain above the three-second target. Fresh parity matches
61 native entity envelopes across 91 snapshots and independently joins twelve
real stale-boundary/removed-member rejections; the batched arm retains 74 complete
two-page observations. All owned warm builds have correlated Received/Completed/Csc
proof and clean outer process trees. Fixed sequential order and distinct output
caches limit causal interpretation. These paused CoreCLR results do not qualify
Native AOT reload, physical input or the broader Alpha gate.
[Comparison](evidence/m2-iteration-comparison.json),
[all numeric samples](evidence/m2-iteration-comparison.numeric.json.gz).

Version 0.0.106 increases structured diagnostic parser capacity to 128 KiB per
stream and 64 KiB per line. Ordinary verbose MSBuild invocation/response lines
can now fit without an incomplete report. Genuine clipping, oversized input,
malformed diagnostic-looking lines and result overflow remain explicit.
Parser regressions pass on Windows and Linux; three Windows native groups and
fresh owned-compiler success, real syntax failure and repair pass. Each SDK
check encounters a 23,802-byte command line and returns complete diagnostics;
failed compilation preserves the previous DLL. The outer process group closes
empty without forced cleanup. [Evidence](evidence/m2-diagnostics-budget.json).

An earlier 0.0.105 full-game isolated run passes twenty warm edits and 25 compile
jobs, with p95 6.913 seconds, missing the three-second target. Its owned-compiler
arm stops before gameplay: compilation succeeds, but the old parser's 16 KiB
line limit makes diagnostics incomplete. The failed receipt remains retained.
The parser checks above resolve that capacity mismatch. The later 0.0.106
comparison is recorded above; the earlier failed receipt remains separate.

Version 0.0.105 adds opt-in `development.compile.compiler_server` for Windows
x64 .NET SDK 10.0.401. The native worker owns a private compiler between ordinary
MSBuild jobs, with bounded lifetime, diagnostics and retirement. Isolated builds
remain the default. Status separates process reuse from correlated original
process/Csc proof; incomplete evidence stays unproven.
[Contract](DEVELOPMENT_JOBS.md#optional-owned-windows-compiler).

Ten real SDK jobs pass, including changed-source reuse, syntax failure,
unresponsive-generator cancellation/timeout, fresh recovery and missing-tool
rejection. Six successful builds emit distinct DLLs; failed attempts retain the
prior artifacts. Five Windows native contract groups and separate queued/late
cancellation and host-destruction checks pass. Every outer process group ends
empty without forced cleanup; cancelling an unresponsive compiler deliberately
forces its inner owned group. Healthy destruction proves original-process death
and unchanged artifacts without a natural-exit receipt. A further idle-expiry
check observes original-process death at 60.07 seconds and proves fresh compiler
use and a distinct DLL afterward; it does not attribute the idle exit or prove
an exact lifetime. Earlier failed cleanup and idle-admission attempts remain
recorded. These checks qualify compiler correctness and
lifecycle, not gameplay reload, rendering or the three-second iteration budget.
[Evidence](evidence/m2-owned-compiler.json).

Version 0.0.104 adds an explicit `development.compile.restore` boolean, defaulting
to `true`. Setting it to `false` skips implicit dependency restore while keeping
the native worker, diagnostics and retry guards. The caller owns restore
invalidation; Poima does not automatically validate a prepared dependency cache.
[Build policy](DEVELOPMENT_JOBS.md#dependency-restore-during-c-iteration).

Native service contracts pass on Windows and Linux. The World discovery check
passes 1,183 responses across six owner scopes. Five real Windows .NET builds
verify cold failure without fallback, ordinary restore, changed source without
restore, syntax failure retaining the prior DLL, and a successful repair.
Windows process trees exit cleanly. This check covers compilation and artifact
identity, without qualifying gameplay reload or a faster iteration budget.
[Evidence](evidence/m2-compile-restore.json).

Version 0.0.103 exposes `--save-write-mode synchronous|background` on standalone
game launches and headless game serving. CLI discovery includes the mode and
required external root. Player polling performs owner maintenance at paused,
active and terminal boundaries; it does not advance gameplay or wait for storage.
Blocking playback reports its final pending save observation without turning
window close into a storage fence. Synchronous writing remains the default.
[Launch and completion contract](GAMEPLAY_SAVES.md#configure-storage).

Four Windows native checks pass: disabled-backend owner polling, renderer-linked
deferred stop/terminal polling before device initialization, schema discovery,
and compiled CoreCLR background saves with a fresh World owner in the same
process. The disabled backend also passes three Linux correctness groups.
A newly exported primitive game bundle passes 27 native CLI commands and 20
service calls for discovery, admission, defaults and headless mode forwarding.
Every Windows check exits with no remaining descendants or forced cleanup.
Rendered launch forwarding, durable completion in a paused native window,
fresh-process restoration and save hitch budgets remain separate checks.
[Evidence](evidence/m2-standalone-save-mode.json).

Version 0.0.102 adds opt-in background gameplay save writes through
`save.configure.write_mode`. The owner captures one immutable checkpoint after
the accepted batch; background jobs inspect storage, select the generation,
write it and resolve uncertain receipts. Later ordinary ticks and non-saving
controls retain the original save boundary. New save/load requests remain busy,
and pending writes preserve replacement, reconfiguration and external-edit
guards. Results and worker traces publish on the owner, including idle owners.
Synchronous writing remains the default; zero-worker configurations reject
background mode. Capture still runs on the owner and its hitch budget remains
unmeasured. Eight Windows native checks cover writer faults/cancellation and
compiled CoreCLR dispatch, continued ticks, rollback, guards, retries and a
fresh-owner restore in the same process. The separate retained Native AOT UI
check uses a manually dispatched queue. No player window or save-performance
measurement is included. That original checkpoint did not include the standalone
mode flag or blocking-player idle hook; those are added by 0.0.103.
[Contract](GAMEPLAY_SAVES.md#commit-and-rollback) and
[evidence](evidence/m2-background-gameplay-saves.json).

Version 0.0.101 adds bounded Python SDK query pagination for registered runtime
components. The first read supplies omitted guards; every continuation pins all
five runtime revisions/control guards and verifies the same authored-source
boundary, membership, cursor and selected projections. Native values remain
authoritative, and incomplete traversals never become completed snapshots.
Core-result validation also rejects boolean/float read guards that Python could
otherwise equate to integers, retaining request context without retrying.

Forty-six pure test groups pass on Linux and Windows. The built wheel passes ten
wrapper groups on Windows. Checkout and wheel each pass four genuine native
scenario groups using the retained 0.0.99 Windows engine: 65 entities across
three pages, complete parity with individual state/component reads, empty query,
page-budget rejection and a real same-tick component conflict. Each run makes
146 native requests and closes normally. Native Linux runtime-query coverage,
field-value schema validation and whole-traversal time budgets remain separate.
This is SDK/protocol qualification, not renderer, game-performance or Alpha
qualification. [Guide](PYTHON_CLIENT.md#traverse-registered-runtime-components),
[evidence](evidence/m2-python-runtime-observation.json).

Version 0.0.100 fixes development-job capture cleanup under the worker mutex.
Forgetting a completed job can now destroy verifier captures that query or
cancel jobs on the same live worker. Submission keeps capture construction and
failed-admission destruction outside the lock. Two real children and a gated
verifier establish the last-owner boundary; the focused regression and original
worker suite pass on Linux and Windows. The old Linux implementation reaches
that gate and deadlocks, retained as a timed-out negative reproduction. The
first Windows standalone build failed before test entry because it lacked
runtime DLLs; the corrected static build passes with an empty owning process
tree. These are standalone worker checks, not new renderer or game-iteration
measurements. Allocation-failure injection and reentry during worker destruction
are not qualified. [Contract](DEVELOPMENT_JOBS.md),
[evidence](evidence/m2-development-capture-cleanup.json).

Version 0.0.99 adds opt-in `pcf3_fractional` shadow filtering, with the existing
`pcf3_point` default preserved. On the RTX 4070 Laptop, each mode passes 33
controlled deferred captures of a licensed skinned character. All 33 reference
images match the retained 0.0.98 engine exactly; all 12 shadow-disabled images
match between modes. Twenty-five committed pose variants match, and verified
floor samples establish actual direct-light occlusion. Visual inspection shows
smoother cast edges and self-shadow bands in this fixture. Two paused native
player windows verify mode forwarding, frozen poses, capture retries and normal
shutdown. All owners exit with empty process trees and no render validation errors.
[Filter contract, comparison images and reproduction](SHADOWS.md#controlled-character-comparison).

The 0.0.99 build passes 14 selected native/metadata contracts and six
live-preference groups. The initial lighting test incorrectly requested a
shared-player command from a standalone owner; the corrected test preserves
filter admission and atomic rejection checks, with shared-player behavior
qualified separately. [Build and checks](evidence/m2-checkpoint-0.0.99.json).
Fractional-filter GPU cost, moving-scene stability, forward-path visual coverage
and point/spot edge cases remain open. Physical penumbras, caching, per-object
cast/receive controls, GI and RTAO are not implemented by this change.

Checkpoint 0.0.98 records two separate real-game checks using the retained
0.0.97 Windows engine. Performance Yard's 0.0.94 Native AOT image passes 40
checkpoint replacements, 1,801.047 cumulative unpaused seconds and another
60 seconds of fresh-process continuation. All 161 complete checkpoint
observations match, including 40 immediate Save and 40 Load retries; current
preferences stay separate from saved gameplay. Forty-one bounded diagnostic
reads retain healthy clock/audio observations with no discarded simulation
time. Four native owners exit normally, with no render validation errors and
drained audio. This is cumulative play across planned pauses and restores,
not an uninterrupted interval or a code-reload check.
[Reliability evidence and raw observations](evidence/m2-performance-yard-reliability.json).

Twelve short frame windows on the RTX 4070 Laptop meet their timing budgets;
the highest present-return p95 is 13.3114 ms. Those windows do not cover every
frame of the longer session. Working set and private commit remain below the
4 GB screens, but private commit's late-minus-early median increases by
23,474,176 bytes. Sampled process memory is not VRAM or proof of no leaks, and
growth still requires review. The earlier 0.0.96 clock failure remains retained
without an established cause. An initial 0.0.97 rehearsal also failed before
play because foreground activation was denied; neither attempt is erased by
the later pass.

A separate paused Relay Yard CoreCLR cohort uses the matched 0.0.88 SDK/bridge.
Twenty genuine warm source edits pass compatible reload, preservation of all
50 gameplay fields and supported native saved domains, and a first semantic
Tick proving the changed 3 m/4 m interaction range. Twenty-five real compiler
jobs include 24 successes and one intentional syntax failure; failure/repair,
stale and incompatible reloads, immediate reload retry and collectible-module
cleanup pass. Same-context native captures remain exact across compatible
reload and a separately authored scene edit. The scene edit stays outside the
running game until explicit stop/start; an old save restores with its exact
original image, without implicit conversion.

Edit-to-first-verified-tick p95 is **7.598753 seconds**, missing the **3-second**
target. The interval includes source write, compilation and polling, retained
artifact/proof work, full state/checkpoint inspection, reload and verified Tick;
it is not bare compiler time. Functional success is separate from this timing
miss. Neither cohort qualifies Native AOT hot reload, general live scene apply,
physical controls/listening, arbitrary project upgrades or the whole Alpha gate.
The publication checkpoint is 0.0.98; the measured engine remains 0.0.97.
[Iteration evidence and raw observations](evidence/m2-relay-yard-iteration.json).

The version-only 0.0.98 Windows rebuild passes 13 selected native/metadata
contracts and six live-preference groups, with unchanged inputs and empty owned
process trees. This separate check does not transfer the longer 0.0.97 game
measurements to the rebuilt binary. [Build and check record](evidence/m2-checkpoint-0.0.98.json).

Version 0.0.97 adds bounded native slow-poll observations through
`player.diagnostics.inspect`. The owner retains up to 128 events with current
and preceding poll timings, clock acceptance/discard, retained swapchain dimensions,
resize work and separate audio device durations. Inspection reads owned CPU
values and remains available after the native window closes. The interactive
clock's eight-tick cap, gameplay services and save formats are unchanged;
discovery revision 73 adds the inspection method. [Contract](LIVE_PLAYER.md#slow-poll-diagnostics).

Thirteen selected Windows native CTests, twelve simulation-disabled headless
authoring CTests and six native preference groups pass against frozen inputs.
The Windows player-service cohort passes 148 requests. A separate two-cycle
Performance Yard diagnostic rehearsal passes 1,406 requests, including 160
diagnostic reads, nine complete checkpoint/restoration observations and a fresh
native-process continuation. Programmatic paused resizing settles at both
960×540 and 1920×1080 without advancing the tick. Resize observations are
retained; both lifetimes retain audio timings, with zero discarded simulation
time and no unrequested GPU profiling. These short checks do not close the longer reliability gate or
measure diagnostic overhead in a paired comparison.
[Qualification and compressed native observations](evidence/m2-player-diagnostics.json).

The first longer Performance Yard attempt used the retained 0.0.96 native
engine and 0.0.94 Native AOT game. It failed after 23 Save/Load cycles and
1,035.611 cumulative unpaused seconds, with all 92 checkpoint observations
matching. Cycle 24 caught 0.759537 seconds of discarded native clock time.
The first failure inspection also reports a viewport change from 1920×1080 to
1920×1051; neither the stall nor that change has an established cause. Seven
earlier short frame windows passed their timing budgets. Native owners exited
cleanly with no render validation errors and drained audio. That attempt did
not reach the 1,800-second requirement or fresh-process continuation.
[Failed attempt, reproduction and limits](PERFORMANCE_YARD_RELIABILITY.md).

Version 0.0.96 avoids rebuilding mesh objects and animation skin palettes when
projecting native player reports. A camera/lens/lighting-only query shares
camera validation with full snapshots; rendering, cached report boundaries,
JSON schemas, gameplay services and save formats stay unchanged. Native tests
cover moving camera-attached lights, independent lenses, owned values and fresh
checkpoint continuation.

The unchanged Performance Yard workload shows mean host gaps of 3.440 → 3.000 ms
on NVIDIA and 3.952 → 2.997 ms on AMD. NVIDIA present-return p95 is essentially
unchanged (12.746 → 12.773 ms); AMD improves from 21.877 to 18.281 ms but still
misses 16.7 ms. AMD candidate p99 is 19.172 ms. GPU durations also vary without
renderer changes, so the entire cadence difference is not isolated to camera
extraction. Runs are sequential one-minute pairs on one laptop, without thermal
control or randomized repeats. [Comparison and reproduction](CAMERA_OBSERVATION.md),
[raw measurements](evidence/m2-camera-observation.json).

Nine selected Windows native CTests, nine simulation-disabled headless authoring
CTests and two Linux simulation CTests pass, along with six native preference
unit groups, 14 Windows world and nine runtime contract checks. Actual Windows
player-service, live-settings and 40 repeated checkpoint-restoration cohorts
pass. The restore cohort uses a small physics/UI fixture without compiled
gameplay; it is separate from the Native AOT performance workload. A regression
supervisor first stopped before launching an engine due to an incorrect client
package path; that failed setup is retained alongside the corrected run.

Version 0.0.95 reduces GTAO work without lowering resolution, slice/step counts,
radius, filtering or quality settings. Front-facing slices use a direct form
of the existing integral; rear-facing and tiny projections retain its general
form. Neighbor samples omit unused normal reads under the renderer-owned
G-buffer producer contract. Center normal validation remains complete. No
engine API, discovery schema, gameplay services or save format changes.

Paired reference/candidate captures pass on both GPUs: 25 images per binary and
device, with all seven AO-disabled images exact, enabled images differing by at
most one channel level, and raw/filtered visibility probes by at most
0.00048828125. These are bounded equivalence checks, not general physical AO
accuracy. Fresh Performance Yard comparisons use the same 1080p medium-GTAO
workload, 30-second warm-up and 60-second measurement:

| Device | Mean AO, reference → candidate | Mean total GPU, reference → candidate | Present-return p95, reference → candidate |
| --- | --- | --- | --- |
| RTX 4070 Laptop | 1.079 → 0.902 ms | 2.747 → 2.692 ms | 12.478 → 12.695 ms |
| AMD integrated | 10.777 → 4.001 ms | 19.584 → 13.416 ms | 27.067 → 18.625 ms |

AMD candidate p99 is 19.486 ms: it meets the 25 ms p99 budget but still misses
the 16.7 ms p95 budget. NVIDIA candidate p99 is 13.721 ms; lower AO cost does
not establish a NVIDIA cadence improvement. Earlier integral-only and guarded
neighbor-decode attempts remain recorded; neither established a meaningful AMD
gain. Results are short measurements on one laptop, not a soak, scanout FPS,
VRAM residency or production-scene guarantee.

Seven Windows and nine headless authoring CTests pass, along with 14 Windows world
and nine runtime checks. The original per-device AO fixtures also pass: 12 basic,
21 API, 100 reconstruction and 50 UI captures. The first API attempt stopped
before image capture at a stale schema-52 assertion; only that discovery
expectation was updated to 72. No visual tolerance was relaxed.
[Optimization, reproduction and raw observations](evidence/m2-ao-optimization.json),
[AO guide](AMBIENT_OCCLUSION.md#bounded-optimization-checkpoint--0095).

Version 0.0.94 adds [Performance Yard](../examples/performance-yard/README.md),
an API-authored combined workload retaining compiled Relay gameplay, licensed
character/audio, navigation and UI, with 24 weighted animated rigs, 768 simple
props, 32 dynamic boxes and 64 lights/eight shadow views. An opt-in compiled
controller follows native navigation on the actual interactive clock; no replay
or per-tick RPC supplies movement. Its new module/content identity is separate
from retained Relay save cohorts. No engine API, schema or services change.

Native Windows Native AOT publication and both focused GPU runs pass functional
checks with 30 seconds of warm-up and 60 seconds of measurement at 1920×1080,
deferred lighting, medium GTAO and no reconstruction/frame generation.
Both sustain approximately 60 simulation ticks/s, travel 163 m and complete three
circuits. RTX 4070 Laptop present-return cadence is p95 12.444 ms/p99 13.348 ms;
AMD integrated graphics is p95 27.409 ms/p99 29.196 ms and misses both timing
budgets. Sampled peak working sets are 404,819,968 and 469,823,488 bytes,
respectively; these are process observations, not VRAM. All GPU tickets retire,
native owners exit normally and NVRHI errors remain zero. Seven selected
headless and six Windows tests pass against frozen native inputs.

These are short, modest-geometry measurements on one laptop. Spectators play
Idle, can overlap the camera at circuit corners, and do not provide crowd AI;
dynamic boxes can settle. Skinning includes shadow-only work. Initial power and
owning-monitor observations are AC and a 144 Hz OS mode, not continuous power,
scanout or VRR qualification. The short cohort does not qualify a 30-minute
soak; the later cumulative-play check is recorded above. Production FPS
complexity, physical input/audibility, GPU residency and clean-machine delivery
remain open.
[Recorded results and compressed raw rows](evidence/m2-performance-yard.json).

Version 0.0.93 adds an independent `performance.*` capture for native player
polls: bounded preallocated rows, guarded identities/retries, immutable pages,
CPU wall stages, actual present-return cadence and delayed GPU execution/query
outcomes. Stop closes admission, drains submissions and freezes; unresolved
execution and invalid samples remain explicit. Existing `profiler.*` stop and
retirement semantics are unchanged. Discovery schema is 72; authoring-core v1,
gameplay services epoch 7 and native artifact format 2 are unchanged.

Actual Windows integrity probes pass on NVIDIA RTX 4070 Laptop and AMD integrated
GPUs, each with one/two frame slots, screenshot/resize interventions, overflow,
paused tick stability and independent row/counter reconstruction. Each collects
40 samples from the original engine process handle, keeping working set and
private commit distinct. Native owners close normally with no NVRHI errors.
The probes use a small paused fixture, so their timings do not establish
interactive game FPS, representative performance, a 30-minute soak, GPU residency
or click-to-photon latency. Seven headless and six Windows selected tests pass,
plus six authoring compatibility checks. [Capture guide](FRAME_PERFORMANCE.md),
[qualification and raw observations](evidence/m2-frame-performance.json).

Version 0.0.92 publishes DEPOT RUN's retained agent-authored source, licensed
cooked content and independent gameplay/save/bundle verifier. The measured
engine is 0.0.91. A Linux Codex provider uses the native Windows MCP host and
separate build consent to author 99 entities, compile C# and submit genuine
Native AOT publication and verified 60-file Windows export.

The first fresh attempt is incomplete: a capture and subsequent publication
return unknown transport outcomes while the owner stops answering. The owner
is forcibly closed; missing owner output directories and the outage's cause
remain unexplained. A maintainer restarts the same engine and restores owner
directories. A separate agent recovery session completes publication/export
without changing game source or scene. This is a recovered workflow, not a
one-shot autonomy claim. Native Windows provider file operations fail an earlier
preflight; Linux provider file access passes without widening policy.

Independent managed/native gates each pass 14,623 requests, covering ordered
native-controller interaction, negative cases, all 14 scalar fields, exact
same/fresh-process saves, terminal audio state and compiled Begin resuming an
initially paused player. Relocated source-free bundle checks pass 14,607 requests
with development-tool variables removed and system-only PATH. The public
fixture/verifier repeat both native scopes successfully. An earlier verifier
launch used an unpumped stdio owner; its failure remains separate from the
corrected shared-owner pass. No engine runtime, authoring schema or gameplay
ABI change is introduced by this checkpoint.

Physical input, audible device output, clean-machine launch, visible imported
skinning at the initial camera, game-scale performance and general agent success
rates remain unqualified. Menu is checked while externally paused because live
external UI mutation is prohibited; Begin alone is proven to resume. Repeated
fresh workflows and representative performance still block broader alpha
qualification. [Fixture and reproduction](evidence/fixtures/agent-depot/README.md),
[recorded attempts](evidence/m2-agent-depot.json).

Version 0.0.91 exposes native publication and game export through named,
owner-configured development profiles. Standalone, shared and MCP world hosts
load the same policy before accepting jobs. Clients cannot supply tool paths,
environment changes or shell commands to the new operations. Exact retries
include the operation and profile fingerprint; accepted output locations remain
reserved across failure, cancellation and forgotten status.

Worker verification checks complete native artifact or bundle inventories after
successful child cleanup. A zero exit alone cannot report success; verification
errors fail the job, and cancelled jobs expose no successful result. Inspection
returns compact verified hashes, file/byte counts and target information.
Verification uses bounded filesystem reads but is not interruptible by the child
deadline or cancellation. Successful receipts identify completion bytes, not a
lease against later output edits.

MCP requires the separate `poima_build` tool for all compile, publish and export
submissions; `poima_call` rejects them before backend execution. Provider build
consent is separate from world editing. Direct native RPC remains a trusted
interface, and other world operations can execute selected trusted gameplay.
This is not a process sandbox or universal code-execution boundary.

Matching-host publication checks pass 222 MCP requests on Windows and 544 on
Linux, with actual Native AOT artifacts, compiled Tick/Control callbacks,
independent inventory checks, compiler-error feedback, exact retries and observed
queued cancellation. Windows also passes native game export and inspection;
Linux qualification is publication-only with a headless installed runtime.
Standalone/shared profile startup passes on both platforms. Seven Windows native
contracts, three native-Windows Python protocol suites and eleven regressions
in each Linux runtime/authoring build pass. Three privileged Windows symlink
fixture cases are skipped; actual Windows junction configuration/output guards
pass separately. The relocated source-free primitive game-service regression
passes 48 RPC requests, six MCP requests and one notification without compiled
gameplay; it does not extend compiled-game relocation or rendering evidence.

The initial native fixture build failure and incorrectly launched Windows
protocol regressions remain recorded separately from corrected passes. Frozen
native inputs match all three terminal builds. Authoring-core v1 remains stable;
schema revision is 71, services epoch 7 and native artifact format 2 are unchanged.
Tools and live projects are trusted, tool pins do not cover whole SDK/resource
closures, and publication still needs source-checkout authoring resources.
A fresh external-agent build-through-export gate and representative performance
qualification remain ahead. [Contract and reproduction](DEVELOPMENT_PROFILES.md),
[evidence](evidence/m2-development-profiles.json).

Version 0.0.90 adds complete per-job environment replacement to the native
development worker. Omission preserves inheritance; an explicitly empty list
produces an empty child environment. Unicode, names, platform-specific duplicate
rules and byte/count limits validate before queue acceptance. Parent environment
and existing cancellation, deadline and process-group cleanup behavior remain
unchanged. Native gameplay publication disables persistent compiler/MSBuild
servers and node reuse for supervised builds.

Windows and Linux real-child contracts pass inherited, replaced and empty
environments, exact bounds, malformed input and descendant cleanup. Matching-host
toolchain checks probe the exact replacement, omit deliberately invalid owner
startup hooks, publish actual Native AOT games through both SDK reference forms,
execute compiled Tick/Control callbacks and verify complete immutable artifacts.
The missing-copy fixture must fail normally with exit 1; timeout, cancellation
or launch failure cannot pass it. Windows qualification required explicit machine
configuration/platform variables and job-owned profile/cache directories; initial
failed attempts are retained in the evidence.

The authoring compile RPC retains its original shape and inherited environment;
real SDK success/failure tests reject injected environment parameters before
creating work and retain unchanged world revisions. Authoring-core v1, schema
revision 70, services epoch 7 and native artifact format 2 are unchanged. This is
trusted worker/toolchain qualification, not an autonomous publish/export API,
source snapshot, process sandbox or clean-machine installation claim. Native
owner checks monitor selected sentinels; the Python driver separately compares
its full environment. Emergency Linux driver cleanup remains best-effort and
unqualified; normal worker cancellation is tested independently.
[Contract and reproduction](DEVELOPMENT_JOBS.md#per-job-environments),
[evidence](evidence/m2-development-environment.json).

Version 0.0.89 fixes Native AOT publication for games consuming the distributed
`Poima.Gameplay.dll` through a binary SDK reference. Generated entry/binding
code explicitly references the SDK copied by the selected game build; projects
that disable copying receive an actionable rejection before native generation.
The game project remains a project reference, preserving its source/dependencies.
This changes build tooling, not authoring-core v1, services epoch 7 or artifacts.

Matching-host Windows and Linux regressions publish the same unchanged compiled
UI fixture through DLL and project references, execute real native Tick/Control
callbacks, verify exact SDK/artifact hashes and reject a noncopying SDK reference.
These checks cover matched SDK/tooling cohorts, not arbitrary SDK version mixes,
clean-machine toolchain installation or complete autonomous build workflows.
See the [publishing contract](NATIVE_GAMEPLAY.md#publish),
[regression runner](../tests/native_gameplay_sdk_reference.py) and
[recorded evidence](evidence/m2-native-sdk-reference.json).

Version 0.0.88 integrates licensed audio into Relay Yard. Five original Kenney
CC0 clips are preserved with licenses, hashes and a reproducible offline
conversion recipe; native import supplies mono 48 kHz cooked audio. Eight
permanent emitters carry pickup, denied interaction, courier arrival, completion
and alternating footsteps. The pickup voice survives collectible removal.
Per-character scalar cadence uses committed displacement, a short flat-floor
support ray and bounded phase; it is not animation-driven foot contact or a
general terrain/material gait model.

Windows and Linux genuine Native AOT playthroughs each verify 5,962 native
operations, including negative interaction, all cue events, exact voice/cadence
checkpoint restoration, inert retries and completion. A newly authored silent
profile also completes with the full three-schema module manifest. The 50 global
state fields, their persistent IDs and services epoch 7/256-byte prefix are
unchanged. The audio scene is a separate content cohort; retained two-schema
0.0.86 worlds and artifacts are not silently converted.

Real controller inputs independently reproduce two footsteps and a pickup
through offline capture and continuous WASAPI playback on both laptop GPUs.
Each Windows run uses five native owners and 1,066 operations. A saved active
pickup resumes at its exact logical cursor in fresh owners; 20 neutral ticks
finish it without another allocation. Device submissions of 72,800 and 16,000
stereo frames match fresh offline mixer peaks/voice starts, drain cleanly and
report zero timeline resets and over-range samples. This qualifies submission
and mixer continuity, not listening, hardware loopback or an uninterrupted DSP
waveform across restore. Linux headless coverage uses three owners/743 operations.

Source-free Windows exports carry all five cooked audio assets, provenance,
credits and redistribution notices. Both GPU runs remove the owned source copy,
relocate the immutable bundle, restore exact voice/cadence/native game state in a
fresh service and finish the objective. Selected protocol, audio, save and build
metadata regressions pass across the three native build configurations.
[Evidence](evidence/m2-relay-yard-audio.json) and
[licensed-audio playbook](../examples/relay-yard/README.md#optional-licensed-audio).
Physical input, listening, representative performance, fresh-project agent
workflows and clean-machine delivery remain separate Alpha gates.

Version 0.0.87 fixes saves after removing played runtime emitters. Emitter
retirement legitimately leaves holes, removes the newest handle or empties
logical voice history while preserving its allocator. Restore now accepts those
states while retaining positive ordered ID bounds, trusted clip bindings,
chronology, capacity limits and atomic load validation. Sound-state format 1,
authoring-core v1, schema revision 70 and services epoch 7 are unchanged.

Windows and Linux reproduce the previous build's isolated save rejection, then
pass real hierarchical spawn/play/despawn, relocated fresh-owner restoration,
failed sound-batch rollback and allocation after complete retirement. Each
corrected run checks three scenarios through nine clean native owners and 93
operations. Native tests additionally cover retirement after history pruning
and malformed ID/allocator rejection. Both Windows GPUs submit and drain actual
WASAPI output with matching offline mixer statistics; this is diagnostic content
and device submission, not listening or physical loopback qualification.
The retained real-game upgrade also passes on the corrected host without
changing its compiled artifacts or content. [Evidence](evidence/m2-sound-retirement.json)
and [lifetime/save task](AUDIO_EVENTS.md#removing-emitters-and-saving).

That checkpoint closes a sound/save lifecycle defect; its diagnostic audio
checks do not establish whole Alpha, general acoustic realism, representative
performance or audibility. Licensed game integration follows in 0.0.88.

Version 0.0.86 gives Relay Yard persistent global field IDs and a meaningful
checkpoint version. All 49 old fields keep their kinds; the new field defaults
to 2, the actual sequential layout grows from 328 to 336 bytes, and the artifact
adds `gameplay_persistence_v1` without changing its 256-byte services prefix.
The [gameplay/content/save profile](ALPHA_GAMEPLAY_PROFILE.md) separates released
stable authoring, negotiated gameplay features, bounded content intake and exact
or explicitly upgraded checkpoints. It does not freeze every SDK API or format.

The [retained-game playbook](../examples/relay-yard/UPGRADING.md) consumes actual
0.0.85 Native AOT artifacts and version-5 root-prop checkpoints, not regenerated
source saves. Windows and Linux checks exact-restore the old game, reject
changed-image and invalid-plan loads without mutation, then preserve every old
global value and all native state through one explicit hash-bound upgrade.
Immediate observations verify the new default, target schema/image and every
reported edge identity before target callbacks. Real remaining pickups, native
courier/animation travel and terminal Use complete the objective. A deliberately
written new target slot exact-reopens in a fresh process and runs real callbacks.
Native restoration bypasses `Initialize` by the reviewed dispatch path; state
preservation is not a dynamic constructor/static-initializer trace.

Both laptop GPUs compare source/target captures at the exact saved tick and
authored overview camera. Native pixels and draw counts match, with eight draws,
1,688 triangles, one skinned instance and 1,029 weighted vertices submitted.
The checkpoint menu overlaps part of that overview; this is native output
preservation, not an independent source-pose or unobscured-character oracle.
Each Windows capture cohort passes 4,218 operations; Linux headless passes 4,198.
The updated source-free exported-game continuation also passes on both GPUs,
with 4,580 operations and seven native captures per run.
[Evidence](evidence/m2-relay-yard-upgrade.json) retains the initial verifier's
incorrect version-6 assumption as a failed attempt; actual root-prop snapshots
require version 5. The save format/admission policy was not loosened. Protocol 1,
authoring-core v1, schema revision 70 and services epoch 7 are unchanged.

This qualifies a real global-only Native AOT update, not arbitrary component or
geometry updates, upgrade chains, automatic compiled-menu migration, CoreCLR
Relay Yard upgrade, physical input, audibility, representative performance,
clean-machine delivery or whole Alpha. Ordinary menu loads remain exact and
host-selected upgrades do not silently overwrite source checkpoints.

Version 0.0.85 adds [Relay Yard](../examples/relay-yard/README.md), a complete
small compiled first-person integration game. Three real camera-ray pickups
unlock an imported Idle/Run courier's native route around cover; an in-range
terminal Use after arrival completes the objective. Compiled menus provide
checkpoints, visible save errors and current native preferences. The sample
reuses the exact original licensed FBX intake and reviewed locomotion component
layouts. It adds no engine API or schema surface.

Actual Native AOT publication is qualified on Windows and Linux. Both semantic
playthroughs pass four groups and 5,492 native operations each: welcome gating,
missing-save and negative-use outcomes, premature terminal rejection, repeated
compiled saves, guarded retries, exact partial restoration, native courier
collision/animation and completion. The partial save contains one collected
cell and a stationary courier; this checkpoint does not establish active-motion
save coverage. [Evidence](evidence/m2-relay-yard.json) preserves earlier failed
attempts and their recovery rather than relabelling them as passes.

Windows exported-game qualification runs on both laptop GPUs. Each removes the
owned source copy, relocates the immutable bundle outside the checkout and
launches from an unrelated directory with a system-only path. One native
process collects a cell and saves; a distinct native process uses Welcome Load,
restores the exact partial snapshot under its independent current player
configuration, and completes the remaining game. Seven native frame captures
per GPU observe welcome, menus, restore, Run and final Idle. Public player
identities/configuration are observed; hidden preference epochs are not claimed.
These checks do not establish physical input, audibility, representative
performance, clean-machine deployment or full Alpha readiness. Protocol 1,
authoring-core v1, schema revision 70 and services epoch 7 remain unchanged.

Version 0.0.84 removes the native player's artificial exit after 32 interactive
checkpoint replacements. Restores retain the same window and current preference
owner while clearing old input, pausing the restored game and revalidating its
controller/camera. The replacement counter saturates at `UINT32_MAX`; recording
a session change remains independent of that diagnostic count. Recorded replay
still stops when its Runtime is replaced. World/session/module resource budgets
remain separate; this is not an unlimited-lifetime guarantee.

The [checkpoint-cycle verifier](LIVE_PLAYER.md#edits-replay-and-replacement)
uses actual controller movement and look before every load, exact restored
controller/camera state, fresh sessions, guarded retries and current live
preferences. Its captures compare the same native context around restore 32.
Forty restores pass on each of the NVIDIA and AMD laptop GPUs, with 21 selected
native regressions across Windows, Linux and the authoring-only build. The
retained exported C# menu checks also pass on both GPUs.
Recorded player/audio replay checks pass on both GPUs with a freshly published
Native AOT save fixture; replay still stops on Runtime replacement.
[Recorded evidence](evidence/m2-player-checkpoint-cycles.json) retains the
reproduced 0.0.83 exit and separates corrected runs from that negative result.
The fixture does not establish physical input, audible output, memory-growth
behavior, representative performance or whole-game/Alpha qualification. Protocol
1, authoring-core v1, schema revision 70 and services epoch 7 are unchanged.

Version 0.0.83 adds the [exported game service](GAME_SERVICE.md): `game serve`
verifies the complete bundle, opens its read-only world, starts the declared
Runtime and loads its optional native gameplay at tick zero. It acquires the
local endpoint before initialization and reuses the existing owner-thread host
loop. Clients discover the current runtime, step it, activate guarded compiled
menus, adjust preferences, service external checkpoints and capture a live
player through the same native API. No editor, new action-driver language,
automatic player window or initial simulation tick is introduced.

The no-window Windows contract exercises source deletion, relocation, native
controller movement, client detach/reconnect, exact receipts, external save/load,
MCP initialization/tools, rejected authoring and malformed bundle/endpoint
recovery. The compiled service runs the retained genuine 0.0.81 Native AOT
settings consumer on both laptop GPUs. Each performs 10 menu actions and three
Vulkan captures, verifies one actual Runtime replacement and retains the same
preference owner/ticket while current application/presentation reach revision 6.
The two client connections observe the same authoritative game. These are
semantic UI operations; physical pointer hit testing remains a separate check.

Three native configurations pass 21 selected regression executions. The initial
Windows launcher failure is retained separately from the corrected remaining
checks; suites that had already passed were not repeated.

Protocol 1, authoring-core v1, schema revision 70 and gameplay services epoch 7
are unchanged. `game inspect` adds the optional bundle-root-relative input-profile
path; resolve it before explicit `player.start` parameters. Current bundle export
still requires simulation and rendering. Linux headless builds compile this
service and retain their authoring/simulation regressions; native Linux game
bundles/rendering are not newly qualified. Tiny fixtures do not establish full
Alpha, clean-machine installation, audible output, broad failure recovery or
representative performance. See [recorded evidence](evidence/m2-game-service.json).

Version 0.0.82 qualifies the [exported settings/checkpoint workflow](EXPORTED_PLAYER_SETTINGS.md)
using the retained genuine 0.0.81 Windows Native AOT consumer. The source project
is removed before launching the relocated immutable bundle from an unrelated
working directory with a system-only PATH. Native window input opens the modal,
stages preferences, saves and restores the actual player Runtime. The restored
compiled callback queries its original acceptance ticket while the same current
player retains later FOV/UI/gain configuration and successful presentation.

The verifier observes initial/modal/restored visible UI pixels and checks exact
compiled-state, durable-save, ownership, revision, native backend and final Vulkan
menu pixels. Both the RTX 4070 Laptop and AMD integrated GPU pass five check
groups, with 10 menu actions per run; three native configurations pass 15
selected regression executions. It retains seven failed debug-symbol export
and input/verifier attempts;
stripped installation keeps the shipping executable within the exporter's
256 MiB per-file budget. The development binary retains its symbols. Protocol 1,
authoring-core v1, schema revision 70 and gameplay services epoch 7 are unchanged.

This is one small exported settings fixture, not complete-game or whole Alpha
qualification. Physical devices, audible output, representative performance,
clean-machine installation and fresh-process menu/save continuation remain
separate work. Input spacing is explicit and does not itself establish redraw;
changed OS header pixels supplement the exact final semantic assertions. See
[recorded evidence](evidence/m2-exported-player-settings.json).

Version 0.0.81 adds [compiled player settings and a native menu fixture](COMPILED_PLAYER_SETTINGS.md).
C# Tick/Control callbacks read committed configuration and cached observations,
stage a guarded typed patch and query its process-local acceptance ticket. They
use the same native preference owner as the external live API. At most one patch
is prepared for an entire native step or Control boundary; failed callbacks,
entity validation and later batch failure consume no preference revision or
ticket. Successful publication precedes queued save/load replacement.

The independent `player_preferences_v1` extension uses a named 256-byte service
view with callbacks at 232/240/248, preserving epoch 7 and every earlier prefix.
A larger table grants no undeclared intermediate feature. Host negotiation is
separate from attached-owner availability. Replay permits observations and
rejects mutations; stop detaches availability, while a fresh player gets a new
owner. CoreCLR compatible reload retains that owner; Native AOT keeps its
existing process-lifetime replacement restriction. Schema revision is 70;
protocol 1 and authoring-core v1 are unchanged.

The rendered menu opens a native modal, requests pause, tunes FOV/mouse/UI/gain,
resets sparse intent, refreshes status and closes with resume. Current graphics
remain frozen while presets report next-launch intent. Preferences do not enter
authored documents or gameplay saves; saving diagnostic owner/ticket words does
not restore the authority or ledger. Profile persistence remains explicit.

Windows CoreCLR and genuine Native AOT pass attached checks on both laptop GPUs,
including independent FOV/UI image calculations, accepted-versus-staged reads,
exact retry, external stale guards, rollback of earlier completed physics,
same-window save replacement and fresh-owner/process continuation. Linux
headless callbacks pass with both backends. The unchanged original 0.0.78
Windows consumers also pass under Native AOT/CoreCLR. Managed guard-page ABI
probes pass on Windows/Linux, and the guide's C# example compiles without warnings.

These checks do not qualify physical input, audible sound, injected Jolt or
device failures, same-event-batch ordering, production performance or a new
source-free exported settings menu. The native menu capture was inspected;
logical Control activation is separate from physical mouse/controller testing.
See [recorded evidence](evidence/m2-compiled-player-settings.json).

Version 0.0.80 adds a shared native [live player-preference owner](PLAYER_SETTINGS.md).
`player.settings.inspect` and guarded `player.settings.transact` support preview,
set/reset, revision conflicts and process-local retry receipts. FOV, pointer
sensitivity/inversion, absolute UI scale and master output gain apply to the
current interactive player. Inspection distinguishes accepted configuration,
native application and successful presentation. Queued semantic look and held
input survive pointer tuning; scaled UI invalidates old gestures/hit regions
until redraw. Graphics samples/frame slots remain explicit next-player intent.

Stored profiles now admit nine keys, including output gain. Profile persistence
is independent of live edits: changing a file does not alter a running window,
and gameplay save/load does not replace its preferences. Historical launch-report
outcomes remain compatible; the live channel supplies separate revision and
next-player observations. Protocol 1, authoring-core v1 and gameplay services
epoch 7 remain unchanged; discovery schema revision is 69. No gameplay SDK or
compiled settings-menu extension is added in this checkpoint.

Three native configurations pass 67 selected regression checks; both new CTest
registrations also pass on all three. Live fixtures on both laptop GPUs pass
268 recorded RPCs with six clean owners and 18 readbacks. Independent perspective
and UI-bound calculations check actual FOV/scale changes. Preview/rejection,
reset, profile relaunch, same-window restore and semantic replay are checked;
a deferred player's invalid combined graphics/UI patch preserves state and pixels.
Actual SDL streams verify numeric gain, including mute and timeline replacement.
Both live fixtures observe an accepted change while genuinely unpaused; this is
not physical input or audible-output qualification.

Preserved shared-player tests pass 277 RPCs with eight clean owners. Stored/launch
fixtures pass 224 RPCs with 138 clean owners, independent projection/reference
images and zero-frame failure outcomes. Separately compiled original hierarchical
games pass 206 RPCs with four clean owners under Windows Native AOT and CoreCLR.
Each births two imported characters, submits 2,058 weighted vertices, continues
native movement/animation and restores exact version-6 state and same-tick output
with current preferences intact. Original worlds, cooked content and artifacts
remain unchanged. Draw submission and same-owner output equality do not provide
an independent raw-FBX/visibility pixel oracle.

The documented native Python task also executes with the checked-out client,
producing independently checked before/after images without advancing simulation
or authored revision. All these are bounded fixtures, not a full game, performance
benchmark or GUI qualification. Post-acceptance device-failure recovery is
source-reviewed, without forced device-failure injection. Retained failures cover
test include/setup/guard errors, initial SDL surface settling and the corrected
legacy launch-outcome regression. [Evidence](evidence/m2-live-player-settings.json).

Version 0.0.79 extends [explicit save upgrades](SAVE_UPGRADES.md) to complete
hierarchy recipes, version-6 runtime snapshots and bounded collection fields.
Stable field IDs preserve saved values across renames and layout changes;
retired fields and added scalar/empty-array defaults require a complete approval
plan. Plan version 2 can explicitly change retained array capacity, preserving
length/order and rejecting overflow rather than truncating. Plan version 1 and
the scalar-only helper retain their strict existing contracts.

The mapper visits authored, template root/child and live-instance fields.
Ordinary source validation checks every saved field and entity reference before
retirement; approved transformation and normal target restoration finish before
publication. Native physics, animation, sound, UI, complete local-to-live maps,
structure revisions and allocator history remain unchanged. Exact loads remain
the default; upgrade plans are host-selected, identity-bound one-edge approvals.
Schema revision is 68; authoring-core v1, protocol 1 and gameplay service epoch 7
are unchanged. No gameplay SDK or service layout change is required.

Three native configurations pass 71 selected regression checks. Refined
snapshot tests also check growth, fitting shrink and runtime-only overflow with
valid source/target native reconstruction on Windows/Linux simulation builds;
the authoring-only build checks mapping without simulation. Four separately
compiled retained-save cohorts pass 1,040 RPCs with 28 clean owners under
Windows/Linux CoreCLR and Native AOT. They verify legacy-global ID binding,
renamed/reordered component fields, changed defaults, entity-array growth,
compiled callbacks, same/fresh-owner continuation, whole-root retirement/rebirth,
retry recovery and rejection isolation. A real compiled capacity-one target
rejects authored-recipe overflow; the native fixture separately covers saved
runtime overflow. The original source slots, artifacts and cooked assets remain
unchanged. An earlier scalar compiled consumer still passes 49 RPCs.

Optional readbacks on both laptop GPUs match source/target output at the same
tick, but their retained origin camera draws zero character geometry. They
qualify capture/context/output preservation, not character visual preservation.
Exact saved transforms, instance maps, animation and unchanged cooked geometry
provide separate state checks. Retained verifier failures document raw-native
JSON checksum handling and a corrected publisher-wrapper feature expectation;
no engine checksum or compatibility check was weakened. These are bounded
correctness fixtures, not automatic migrations, game-scale performance,
physical-input, GUI or an exported upgraded-game qualification.
[Evidence](evidence/m2-hierarchical-save-upgrades.json) and
[compiled fixture instructions](../tests/fixtures/instance_save_evolution/README.md).

Version 0.0.78 adds [hierarchical runtime instances](RUNTIME_INSTANCES.md).
Frozen recipes contain complete local entity graphs; each spawn allocates fresh
IDs and remaps local native references and registered custom entity/array fields.
Characters, cameras, imported rigs/skins, lights and audio join atomic membership
publication. Whole-root removal requires surviving reference repairs. Failed
batches restore membership, physics, animation, sound, typed gameplay and ID
allocation; successful canceled births consume their reservations. Version 6
checkpoints retain complete instance maps and allocator history. Exact restoration
and the explicit schema upgrades described above preserve that graph state.

The independent `hierarchical_instances_v1` extension uses a 232-byte service
prefix at epoch 7. C# `TemplateNodeId` and `ResolveNode` distinguish local recipe
identities from live handles. Tick can resolve reserved members and stage supported
commands; ordinary reads still see committed membership. Control resolves only
committed members. Older 176–224-byte profiles remain supported. Schema revision
is 67; authoring-core v1 and protocol 1 remain unchanged.

Three native builds pass 56 selected regression checks, including complete
membership, animation rebind, rollback, references, saves, nested asset closure
and simulation-disabled authoring. Both managed ABI cohorts pass 75 checks each.
Four real compiled original-FBX instance cohorts pass 8,944 RPCs with eight clean
owners under Windows/Linux CoreCLR and Native AOT. Independent quaternion-chain,
joint-transform and weighted-geometry calculations check two physically moving
actors with different playback rates; save continuation, cancellation, failure,
reference repair, deletion and reload policy are also checked. Original source
sampling uses the native FBX importer; this is not an independent FBX decoder.

Generated player controller/camera admission passes on both laptop GPUs. A
relocated Windows Native AOT game runs after removing its owned source project,
spawns two complete characters from its compiled first Tick and submits 2,058
weighted vertices. Its readbacks match exactly with a separate
source-free runtime using the same compiled artifact. This comparison is separate
from the original-source pose oracle. Retained 176-byte Windows UI/save and
224-byte Linux locomotion artifacts still pass on the new host. Initial fixture,
build-path and missing UI-guard failures are retained with their corrections.
These are bounded correctness and scripted graphics checks, not crowd,
physical-input, GUI, clean-machine or game-scale performance qualification.
[Evidence](evidence/m2-runtime-instances.json). The [fixture instructions](../tests/managed_instance_gameplay/README.md)
provide reproducible compiled and exported checks; desktop prefab/variant authoring
and arbitrary child or authored-entity deletion remain separate work.

Version 0.0.77 adds a [frame-driven shared native player](LIVE_PLAYER.md).
`player.start` acknowledges a deferred graphics lifetime; `player.inspect`
reports readiness separately. Two independent clients can inspect, pause,
perform guarded edits or steps on an interactive runtime, and request fresh
captures through the same graphics context. Capture does not advance simulation.
Generation, identity and control guards protect owner changes; 32 bounded retry
receipts retain original command outcomes. Replay supports observation,
pause/resume and cancellation without accepting intervening runtime edits.
Save load resolves the replacement runtime through the stable owner adapter,
clears stale input/UI/audio state and pauses interactive presentation.
Stopping presentation retains the runtime and terminal report. Mutation APIs
require a shared headless host; standalone and desktop discovery omit them.

The owner finishes its accepted request batch before one player frame, without
recursive request dispatch inside simulation. The existing blocking player uses
the same native frame driver. GPU initialization, readback, audio, imports and
storage can still stall serialized requests; this is not a nonblocking or hard
latency contract. On-demand captures reserve swapchain transfer capability and
allocate readback staging lazily; ordinary player frames skip that copy.
Schema revision is 66; authoring-core v1, protocol 1 and gameplay service epoch 7
remain unchanged.

Three native builds pass 47 selected authoring, input, shared-session, discovery,
MCP, lifecycle and metadata regression checks. Two shared-player and two retained
Windows Native AOT UI cohorts pass 558 RPCs with 14 clean owners. Twenty-two
Windows Vulkan readbacks across AMD and NVIDIA cover the new lifecycle fixtures
and runnable observation recipe, including changed pixels after actual stepping
or compiled UI edits and exact saved/restored images. The separate native fixture
checks deferred cancellation, replay tick consumption, replacement and device
failure recovery. Existing blocking replay, targeted window-message, audio,
settings and runtime-replacement checks pass, as does the preserved 0.0.75 Linux
Native AOT locomotion game with 5,064 RPCs. Initial capture preparation and mock
camera failures are retained with their corrections. These are small scripted
fixtures, not physical-input, response-time or game-scale performance claims.
[Evidence](evidence/m2-live-player.json).

The [documentation coverage inventory](DOCUMENTATION_COVERAGE.md) maps supported
mechanisms to manual/reference entries, task recipes and checks. It explicitly
records missing human workflows, generated native/C# reference, searchable
versioned documentation and evaluated agent skills. Current documentation is
not a complete developer manual.

Version 0.0.76 adds [portable player settings](PLAYER_SETTINGS.md): eight
sparse, typed overrides for vertical FOV, pointer sensitivity/inversion, absolute
UI scale, MSAA and outstanding graphics submissions. Profiles have independent
revisions, preview/reset, persisted retry receipts and guarded file replacement.
They store intent outside authored worlds, input bindings and saved gameplay.
Player launch resolves inherited/profile/session/explicit-option precedence,
applies the existing native owners and reports effective values, sources and
presentation outcomes. Inherited FOV follows the final native camera; explicit
FOV does not mutate camera data. Semantic replay validates pointer preferences
without reinterpreting recorded controls. Packaged games load external profiles
without writer sidecars; live settings and a C# settings/menu API remain separate
work. Schema revision is 65; authoring-core v1, protocol 1 and gameplay service
epoch 7 remain unchanged.

Three native builds pass 33 selected input, world-session, discovery, authoring,
MCP and metadata regression checks. Four retained settings cohorts pass 28
protocol groups, 394 RPCs and 246 clean owners; the repeatable CTest protocol
gate passes in all three builds. Eight Windows Vulkan readbacks across AMD and
NVIDIA verify independent camera projection, exact authored-reference pixels,
absolute UI pixel bounds and actual sample/submission limits. A relocated
source-free Windows game consumes external preferences, honors explicit CLI
choices and rejects stale revisions and duplicate override keys without changing
its bundle or profile sidecars. The existing 0.0.75 Linux Native AOT locomotion
game passes 5,064 RPCs against the new runtime. These fixtures do not qualify
physical input, live menus, clean-machine installation or game-scale performance.
[Evidence](evidence/m2-player-settings.json).

Version 0.0.75 adds [Locomotion Yard](../examples/locomotion-yard/README.md),
a compiled character game using an untouched original CC0 FBX body and separate
Idle/Run takes. Explicit rotation retargeting preserves original target geometry,
rest data and inverse binds, with declared HipsCtrl/Hips position deltas.
The native capsule owns travel and navigation; a child visual wrapper aligns
forward axes and standing height without rescaling the source body. Both clips
advance and loop. Run speed follows horizontal displacement from the previous
committed tick, divided by an authored 3 m/s playback reference. Physical corner
slowdown exercises real rate changes. Rate-only corrections preserve the observed
clock and wait for active inertial fades to complete, because the existing
playback command replaces the full animation state.

Windows/Linux CoreCLR and Native AOT pass the original-source joint/weighted
geometry oracle, cumulative playback/wrap checks, native physical detour,
compiled controls and exact midfade same/fresh-owner checkpoint continuation.
CoreCLR compatible reload preserves live state; Native AOT replacement retains
its documented rejection policy. Windows captures observe idle, run and delivered
idle on both laptop GPUs. A relocated Windows Native AOT player starts at tick
zero after its owned authoring project is removed; a separate bundled-runtime
contract then verifies native courier poses, clocks and saves. The first player
report exposes courier observations through compiled state and renderer counts,
not direct courier joint/clock output. [Evidence](evidence/m2-locomotion-game.json).

The 3.76 m imported standing height is retained, with a 0.42 m capsule radius.
The 3 m/s rate reference is sample configuration, not automatic stride fitting.
The original Run closes its pose but is not velocity-continuous at the seam;
foot locking, IK, contact correction, loop repair, root-controller extraction,
motion matching and a broad character-exporter profile remain unfinished.
The original source decoder is the native importer; the rotation/FK/skin oracle
is separate math, and weighted vertices are calculated from actual runtime
joints rather than read directly from GPU buffers. These small fixtures do not
qualify physical input, editor usability, clean-machine installation or game-scale
performance. Authoring-core v1, protocol 1, schema revision 64 and gameplay
service epoch 7 remain unchanged. The new task playbook documents the verified
profile without changing the historical Character Yard example.

Version 0.0.74 adds [explicit rotation retargeting](ANIMATION_RETARGETING.md)
for matching named ancestry with differing proportions, reference stances and
positive nonuniform scales. Original reference quaternion chains define the
orientation transfer; target-reference local positions/scales stay fixed unless
selected source-local position deltas are explicitly requested. Target geometry,
rest defaults and inverse binds remain unchanged. Read-only `asset.source.inspect`
exposes original nodes, takes, reference poses and normalized-model fingerprints,
including geometryless donors. Required fingerprint guards reject changed
original models before filtering or retargeting. Focused discovery reports
schema revision 64; authoring-core v1, protocol 1 and native gameplay services
epoch 7 remain unchanged.

Each of three native builds passes eight independent retargeting groups and
six API tests, including original Kenney Idle, Run and Jump files. The combined
2,379 RPCs and 21 clean owners check quaternion chains, target FK and original
weighted geometry, strict policies, unpublished inspection, failure atomicity
and source-independent cooked persistence. Windows Vulkan checks pass 22
readbacks across AMD and NVIDIA using the original 1,029-vertex weighted body,
separate Run/Idle takes and 15 ordinary runtime ticks. The Run pose and runtime
match the independent normalized-source reference exactly on AMD; NVIDIA differs
at one pixel above channel error two, with maximum channel error 17.
One AMD Idle GPU/CPU pixel has channel error 13. These are bounded readback
comparisons, not universal rendering tolerances. Existing exact composition,
frame conversion, discovery, authoring and MCP checks pass, as does the preserved
0.0.71 Linux Native AOT character game. Automatic bone-name mapping, contact/IK,
stride and loop repair and root-motion extraction remain unfinished. The
compiled FBX locomotion game is qualified separately in 0.0.75. The source oracle uses original native-normalized
observations with independent retarget/FK/skin math, not an independent FBX
parser. [Evidence](evidence/m2-animation-rotation-retarget.json).

Version 0.0.73 adds opt-in [reference-pose bone-frame conversion](ANIMATION_FRAME_TRANSFER.md)
for separate clips with matching named ancestry, coincident reference joint
origins and exactly uniform mapped scales. Choose original rest or sampled
reference poses and an optional rigid component alignment. The converter
re-expresses translation/rotation curves and cubic tangents, synthesizes missing
constant properties where needed, and preserves target geometry, hierarchy,
rest transforms and inverse binds. Default exact-skeleton composition stays
unchanged. Focused discovery reports schema revision 63; authoring-core v1,
protocol 1 and native gameplay services epoch 7 remain unchanged.

Each of the three builds passes eight independent native conversion groups
and five API tests. The combined 570 RPCs and 18 clean owners compare known
joint matrices and original skin weights, check original reference selections
before take filtering, reject unsupported conversions without publication and
reopen cooked motion without source files. Windows Vulkan checks pass 16
readbacks across AMD and NVIDIA: GPU/CPU preview, independently calculated
geometry/normals and 30-tick runtime playback agree exactly in this analytic
triangle fixture. Existing exact-composition diagnostics, ASCII/binary FBX,
focused discovery, stable authoring and MCP contracts pass. The existing 0.0.71
Linux Native AOT Character Yard artifact also passes against the new runtime.
Different proportions, contact/stance retargeting and a representative locomotion
library remain unfinished; these checks do not establish game-scale performance
or physical input. [Evidence](evidence/m2-animation-frame-transfer.json).

Version 0.0.72 gives exact-skeleton animation-composition failures structured
`error.data`: the first incompatible donor, source-local node identities,
missing-node roles, component mismatch flags and local TRS measurements. The
report keeps complete counts and at most 64 issue records. Focused discovery
publishes its strict schema at revision 62, and the Python client preserves
the native payload. The [recovery guide](FBX_IMPORT.md#inspect-a-composition-failure)
explains the existing thresholds, normalized local-rest comparison and safe
next steps. It does not infer bind poses or retarget clips.

Linux runtime, native Windows runtime and simulation-disabled authoring each
pass eight native diagnostic check groups and six protocol tests. The combined
306 RPCs and 21 clean owners cover original analytic TRS inputs, missing nodes,
bounded records, same-owner recovery and fresh-owner persisted state. Failed
imports preserve authored state, history and the populated asset store.
Successful cooked composition remains unchanged. Existing ASCII/binary FBX,
scoped discovery and stable authoring-contract checks also pass. Preserved
0.0.71 Linux Native AOT Character Yard gameplay passes against the new runtime.
Eight real stdio MCP tests on each OS verify complete text/structured error
payloads, atomic rejection and same-owner recovery alongside existing contracts.
This checkpoint does not add locomotion clips or qualify retargeting, new GUI
controls or graphics performance. [Evidence](evidence/m2-animation-composition-diagnostics.json).

Version 0.0.71 adds [Character Yard](../examples/character-yard/README.md), a
compiled C# game using the original imported figure. Its camera-free capsule
plans around solid cover with native navigation; the attached rig retains all
22 source nodes and 19 joints. An explicit wrapper aligns the model's forward
axis with the controller. Movement advances the single source take, while
Gesture replays it once in place. The source motion opens the arms; it is not
a locomotion clip. Pause/resume, dispatch and save/load use real compiled
callbacks and native results. The sample authors a compact wine-styled footer.

Five matching-version cohorts pass on Linux CoreCLR/Native AOT and Windows
CoreCLR/Native AOT, with both laptop GPUs used for the native Windows captures:
7,772 RPCs, 40 check groups, ten clean owners and eight Vulkan readbacks.
Each cohort observes 21 stable source poses, with maximum joint-matrix error
1.065e-8 against an independent GLB calculation. Per-tick physics checks verify
detour, speed and arrival. Immediate checkpoints, grouped/unequally partitioned
ticks and fresh-owner continuation retain complete compared native, typed,
gameplay and UI state. Continued comparisons exclude only two named host
save-epoch identity fields in addition to session IDs. Compatible unchanged-DLL
reload passes; Native AOT replacement rejects without altering state.

Native UI layout checks establish all seven buttons' bounds and hittability at
960×640 and 512×288 in presenter-enabled Windows builds. Linux headless builds
exercise logical controls without claiming presentation. These are virtual
layout and scripted command checks, not physical mouse/controller qualification.

A separately published Windows Native AOT artifact runs from a relocated
61-file exported bundle after its owned source project is removed. The player
starts with empty gameplay values and completes delivery over 1,400 ticks on
the NVIDIA GPU, with no reported NVRHI errors or runtime replacements. Its
source-free run precedes a separate 1,552-RPC pose/save contract using the bundled
runtime and newly authored content. The six bundle-verifier commands and three
owned native processes exit cleanly; bundle bytes and source attribution remain
intact. The host has .NET installed, so environment isolation and relocation do
not establish clean-machine distribution. This small flat yard does not qualify
locomotion libraries, retargeting, general save migrations or game-scale
performance. [Source, hashes and scope](evidence/m2-character-game.json).

Version 0.0.70 accepts bounded matrix-authored glTF nodes by decomposing them
into the existing positive-scale TRS profile. It preserves hierarchy and inverse
bind frames, reports converted nodes and rejects unsupported transforms or
matrix/TRS animation conflicts. The [transform policy](ASSETS.md#matrix-authored-transforms)
includes exact affine constraints and explicit numerical tolerances.

The [imported-character playbook](IMPORTED_CHARACTER.md) qualifies an unchanged,
licensed 19-joint human figure with independent source calculations, authored
rest frames, four native frozen-playback seeks and fresh-owner cooked closure.
Linux runtime, Windows runtime and simulation-disabled Linux pass 694 RPCs with
eight clean owner exits. Both laptop GPUs pass 24 Vulkan captures; the largest
GPU/reference error is one edge pixel. Native tests include unequal scales,
180-degree rotations, nested static/skinned frames, source-independent decode
and numerical-boundary admission. Existing asset, animation, FBX and stable
authoring-contract regressions pass separately. [Evidence](evidence/m2-gltf-matrix-intake.json).

This is bounded character intake and observation. Compiled character gameplay,
save/export continuation, locomotion clips, retargeting and broader exporter
compatibility are not established by this checkpoint.

Version 0.0.69 integrates a shared [native job executor](JOBS.md) into animation
sampling and procedural material baking. Each creating owner lazily obtains a
bounded pool, with two workers by default and an explicit 0–8 worker policy.
Frame/background admission is separate, and one worker is reserved for frame
work when at least two exist. Registry writes, Jolt physics, C# callbacks,
material file publication and renderer recording remain on their owners.

Animation workers sample independent rigs into private candidate histories and
poses. Owner assembly preserves stable ordering; failure or cancellation cannot
commit a partial sample. Material callbacks own frozen inputs and CPU outputs;
owner cancellation can veto an already-completed result before publication.
Terminal groups fence capture cleanup before releasing admission capacity.
Named worker intervals preserve source/session/tick/parent and actual OS thread
IDs in profiler inspection and trace export. Late records cannot enter a new
recording.

Five integrated native consumer suites pass on Windows and Linux, including
15 scheduler groups and exact serial/0/1/2/4/8-worker animation comparisons.
Linux ASan/UBSan and TSan pass scheduler and worker-profiler checks. Both OSes
pass the existing compiled layer fixtures under CoreCLR and preserved Native
AOT: 2,028 RPCs, 32 check groups and 16 clean owner exits in total. The NVIDIA
GPU passes 36 original-fixture Vulkan captures against 18 exact independent pose
references, with zero reported NVRHI errors. The simulation-disabled build also
runs the installed-client guarded-editing playbook and the manual's C++ DAG
example. These are bounded correctness checks, not production game-scale or
physical-input qualification. [Jobs evidence](evidence/m2-native-jobs.json).

The [task playbook index](PLAYBOOKS.md) names current prerequisites, completion
checks and recovery guides. Agent skills remain a later compact entry point to
qualified workflows; comprehensive manual/reference coverage is a release
requirement rather than a claim of present completeness.

Version 0.0.68 adds bounded [FBX model import](FBX_IMPORT.md), including static
and linear-skinned geometry, metric/axis normalization and transform takes.
Separate animation sources can select and rename clips through exact normalized
hierarchy/rest-frame matching. This is not retargeting; mismatched ancestors or
bone bases reject. The profile rejects unsupported deformation/materials and
invalid attribute indices, reports narrowly permitted collapsed-UV tangent
repairs, and preserves the default glTF cooked identities.

Windows and Linux each pass 36 original fixtures in both ASCII and binary
encodings, 27 asset/animation/authoring-core regression tests, and 1,067 scoped
schema responses. FBX protocol checks pass seven Linux tests over 194 RPCs and
six Windows tests over 183 RPCs; the POSIX invalid-byte filename test is skipped
on Windows. All 17 recorded FBX owners exit cleanly. Staging recovery preserves
pre-existing files/links, and filesystem errors remain bounded UTF-8 diagnostics.
Six Windows Vulkan captures on the AMD integrated GPU match CPU and independent
geometry references, including 30 runtime ticks after source removal and a fresh
owner. General exporter compatibility, retargeting, compiled FBX-character
gameplay and game-scale import/render performance remain unqualified.
[Recorded evidence](evidence/m2-fbx-import.json).

Version 0.0.67 separates base API schemas from the world owner. Both runtime-enabled
Linux and renderer/UI-enabled Windows builds preserve all 1,067 scoped discovery
responses byte for byte, including read-only and shared-editor filtering. Fresh
standalone/shared CLI sessions preserve complete replies, state, history and
world bytes, then shut down and reopen cleanly. Nine selected Linux CTest cases
and seven Windows native/contract commands pass. Compilation graph probes
isolate each source to its own unit without changing compiler flags. Recorded
command timings are observations, not a controlled speedup benchmark.
[Build details](BUILD.md#world-service-and-schema-compilation),
[evidence](evidence/m2-world-schema-extraction.json).

The 0.0.66 Windows desktop passes 232 scripted editor actions and four restart
checks, plus 97 independent dual-view actions and three restart checks. Both
Scene and Game render on the RTX 4070 Laptop GPU with zero reported NVRHI
errors. The README now shows an inspected OS capture of this editor. These are
semantic-input checks; physical-device testing and wine branding remain pending.
[Desktop evidence](evidence/m2-desktop-current.json).

Version 0.0.66 adds immutable [asset source/license records](ASSET_PROVENANCE.md)
and guarded world selections. Frozen runtime/save sources retain their selected
records; component upgrades preserve those selections. Exports carry checked
records and deterministic credits, reject notice tampering and require a
runtime advertising provenance support. Explicit unused mappings retain their
records without adding unused cooked assets. Unmapped legacy bundles retain
their earlier shape.

Actual Windows and Linux checks each pass seven authoring/save groups over
238 RPCs with 12 clean owners, six export groups over 53 RPCs with six clean
owners, and five native programs. Linux additionally passes ten selected
regressions; Windows passes the stable authoring-core and identity suites.
Records are caller declarations, not verified permission or importer-captured
source traces. The export fixtures deliberately use non-executable runtimes;
this does not qualify player deployment, online acquisition or graphics
performance. [Recorded evidence](evidence/m2-asset-provenance.json).

Version 0.0.65 records qualification of the original compiled navigation fixture
in an exported, relocated Windows Native AOT game using the 0.0.64 runtime.
The player loads gameplay at tick zero and
completes 1,400 Vulkan replay ticks: one complete six-corner plan, NPC arrival,
zero NVRHI errors and no runtime replacement. The owned source is removed and
the bundle's exact runtime, artifact and navigation inventories remain unchanged.
The original fixture has no visible meshes; this qualifies the hardware player
lifecycle and compiled planning/arrival, rather than a visible-NPC demonstration.

Separate fresh worlds use the same bundled runtime and artifact for eight checks
over 987 RPCs, including native pose detours, query quotas, rollback, saves,
fresh-owner continuation and replan. All native commands and owners exit cleanly.
The recorded runtime and Native AOT artifact are both from 0.0.64. This does not
qualify clean-machine deployment, physical input, crowds,
performance, GUI authoring or in-player save UX. [Shipping evidence](evidence/m2-navigation-shipping.json),
[reproduction](../tests/managed_navigation_gameplay/README.md#exported-windows-player).

A default-off [Linux development option](BUILD.md#local-linux-thin-archives)
changes only the core static archive's representation. It retains compiler
optimization/debug settings and dependency archives. The speed measurements
cover archive creation/indexing on one filesystem, not compilation, general
iteration latency or game performance. Automatic online acquisition and importer-captured source traces remain
planned; [owned-file imports](ASSETS.md) are available for the documented formats.

Version 0.0.64 binds static navigation into compiled NPC gameplay. A guarded
`navigation.set` transaction associates the world with a checked `.pnav` asset.
Binding, runtime freeze, export and saved-source restore validate the relevant
static geometry and package bytes. Unbound worlds retain their earlier content
shape; binding changes participate in preview, retry, history and undo/redo.

C# `INavigationGame` enables live-character route queries during Tick. The
independent named extension appends a callback to the 224-byte services-7 view,
preserving the existing 176/192/208/216-byte profiles. Queries use an immutable
mesh and bounded scratch, with eight native attempts per Tick and explicit
incomplete-route statuses. Games own their route/cursor in existing components
and steer through ordinary character input; navigation does not teleport actors.

CoreCLR and actual published Native AOT each pass ten compiled follower checks
over 1,009 RPCs with five clean owner exits on Linux, and nine checks over 998
RPCs with four clean exits on Windows. The fixture physically detours
around cover, reaches its goal, enforces query limits, rolls back a late failed
batch, and resumes a persisted route in a fresh owner. CoreCLR checks compatible
reload; Native AOT checks replacement rejection. Six project tests verify content
and license closure using metadata-only runtime/artifact fixtures, separately
from real compiled gameplay execution on both operating systems. [Navigation contract](NAVIGATION.md),
[compiled fixture](../tests/managed_navigation_gameplay/README.md),
[evidence](evidence/m2-runtime-navigation.json).

Navigation remains a static ground-planning foundation. Dynamic obstacles,
crowds, traversal, streaming and editor navigation tools are unfinished; these
fixtures do not establish game-scale performance or clean-machine deployment.

Version 0.0.63 adds optional static navigation through pinned Recast/Detour.
Revision-guarded native baking, inspection and path queries use authored static
box and indexed mesh colliders, including physical holes. Profiles control
capsule clearance, slope, climb and voxel resolution. Routes distinguish complete,
partial, unreachable, output-budget and node-budget results, with explicit
endpoint projections. Content-addressed packages contain checked neutral arrays;
loaded meshes are immutable and source fingerprints reject stale topology.

Windows and Linux each pass native navigation checks and six protocol groups
over 70 RPCs, with eight clean native-owner exits per platform. A disabled build
passes availability checks while intentionally skipping five enabled-only groups.
Selected regressions cover eleven Linux groups, ten authoring-only groups and
ten Windows execution groups; the existing CoreCLR patrol sample also passes
its four gameplay checks. Native regressions reproduce and fix partial mesh
initialization cleanup, malformed-path diagnostics and the reserved neighbor-bit
polygon boundary. Discovery revision 57 retains protocol 1, authoring-core v1,
existing gameplay service profiles and save formats.

The 0.0.63 checkpoint covers authored ground-navigation infrastructure; runtime
binding and compiled queries were added in 0.0.64. Patrol Room still uses its
authored route and direct steering. Moving obstacles, avoidance,
crowds, traversal links and streaming remain separate work. Endpoint projection
uses a bounded linear scan; bake/query memory admission limits are not a game-scale
CPU or latency guarantee. [Navigation API](NAVIGATION.md),
[evidence](evidence/m2-navigation.json).

Version 0.0.62 adds a compiled CPU recipe baker for tileable brick and plaster.
Versioned recipes produce correlated base-color, tangent-normal and packed
metallic/roughness images with existing mip cooking. Bounded jobs support
inspection, cancellation and forgetting; generation leaves authored revisions
and history unchanged. Applying the suggested material uses the ordinary guarded
transaction API. Runtime bundles retain image dependencies, while recipe
manifests remain authoring data.

Windows and Linux runtime builds pass six detailed protocol groups each, covering
channel encoding, job retention, reopening, guarded application, undo, references,
export closure and shared/read-only sessions. Native checks cover independent
flat-channel and slope oracles, periodic surfaces, odd mips, failed publication,
UTF-8 diagnostics and worker cleanup. AMD and NVIDIA each pass seven rendered
captures and eight fixture assertions, including a flat normal control, generated
normal products, repeated pixels, two viewing distances and a curved tangent
fixture, with zero reported NVRHI errors.

This is a small built-in material generator, not a general graph or an
artist-replacement benchmark. UVs and tangent frames must be authored; normal
mips are not variance-aware. Recipe inspection validates descriptor/package
coherence rather than authenticating derivation. Same-profile regeneration
checks actual generated output; universal cross-compiler byte identity and
power-loss durability are not claimed. Discovery advances to revision 56;
protocol 1, authoring-core v1, gameplay service profiles and save formats are
unchanged. [Material workflow](PROCEDURAL_MATERIALS.md),
[evidence](evidence/m2-procedural-materials.json).

Version 0.0.61 adds camera-free CharacterControllers and compiled per-tick
movement, look and jump through `ICharacterInputGame` and `SetCharacterInput`.
Commands stage before physics, do not appear as caller inputs and do not change
same-tick reads. Caller input owns its target for the whole requested batch;
conflicts and later failures restore the batch's complete observed state.
Interactive player selection still requires a camera-bound controller.

Windows and Linux each pass six actual CoreCLR checks over 237 RPCs and five
published Native AOT checks over 213 RPCs. They cover wall contact, neutral
ticks, jump, invalid commands, second-tick rollback and durable fresh-process
continuation; CoreCLR also covers compatible and failed reload. Each OS passes
65 SDK/bridge ABI guard groups using protected allocations and mock callbacks.
These guard tests do not qualify arbitrary malformed Runtime callback storage.

The independent named 216-byte services-7 profile retains the original
176/192/208-byte profiles. Preserved 176-byte Native AOT Tick/Control fixtures
and original 208-byte layer artifacts execute on both OSes. Actual 0.0.60 versus
0.0.61 player input and save comparisons pass 108 RPCs per OS. Discovery advances
to revision 55 for nullable camera bindings; protocol 1, selected authoring-core
v1 and save formats remain unchanged. Navigation, acceleration and production
locomotion remain separate work. Native AOT libraries remain process-pinned.
[Character API](CHARACTER_INPUT.md), [evidence](evidence/m2-character-input.json).

The accompanying Patrol Room sample passes four native-input groups over
1,483 RPCs on each OS, with two clean owned exits per cohort. Checks exercise
actual capsule patrol, physics-ray occlusion, noise investigation, visual chase,
earned extraction, capture, compatible reload and exact fresh-process save
continuation. AMD and NVIDIA Vulkan cohorts each pass four rendered readbacks
over 1,531 RPCs, with zero reported NVRHI errors. These are primitive-room
gameplay checks, not general navigation, physical-device or performance evidence.
[Sample](../examples/managed/PatrolGame), [evidence](evidence/m2-patrol-game.json).

Version 0.0.60 adds `world.asset.references`: typed model/image/audio bindings
by authored entity or template, with inverse asset lookup and revision-pinned
pages. Queries can inspect missing or corrupt package references without loading
assets. They read the current authored document while gameplay retains its frozen
content, and support shared and read-only sessions.

Windows and Linux runtime builds, plus an authoring-only Linux build, each pass
eight protocol groups with clean owned exits. Selected native/MCP/core checks
and stable authoring request, response and identity gates pass. Discovery moves
to revision 54; protocol 1 and selected authoring-core v1 are unchanged. The new
query is outside that stable contract. Effective material graphs, live spawned
references, source-file tracking and editor reference panels remain separate work.
[Reference API](ASSET_REFERENCES.md), [evidence](evidence/m2-asset-references.json).

Version 0.0.59 isolates generated build metadata in one native translation unit.
Version-only dependency probes schedule one compile instead of seven; ordinary
source changes and relinking retain their costs. Compiler optimization, warnings
and debug settings are unchanged. Native metadata checks verify typed CLI data
against actual ELF/PE targets and match MCP initialization and exported profiler
trace versions on Windows, Linux and an authoring-only Linux build.

Selected native/protocol checks pass after a stale profiler schema pin is
corrected. Preserved Native AOT layer fixtures pass eight groups over 501 RPCs
with four clean exits on each OS. Stable discovery/identity and response gates
pass. Protocol 1, discovery revision 53, authoring-core v1, gameplay service
profiles and save formats remain unchanged. The dependency probes are scheduled
compile counts, not general elapsed-time or game-performance measurements.
[Build workflow](BUILD.md#incremental-version-builds),
[evidence](evidence/m2-build-metadata.json).

The 0.0.58 checkpoint exposes masked animation layers to compiled C# gameplay.
`IMaskedAnimationGame` opts into the named `animation_layers_v1` extension;
`GetAnimationLayer` reads committed state and `SetAnimationLayer` stages complete
clip/weight commands. Override/additive definitions, masks and reference poses
remain frozen at runtime start. Commands share the existing 64-command tick
budget with base animation and participate in whole-batch rollback.

Windows and Linux each pass eight real CoreCLR checks over 513 RPCs and eight
published Native AOT checks over 501 RPCs, with four clean owned exits per
cohort. Checks cover analytic layered motion, conflict/budget rejection, active
transition save/restore, immediate compiled re-interruption and complete-payload
rollback. CoreCLR additionally covers compatible/failed reload. Native AOT
libraries remain process-pinned. Both platforms pass 59 SDK/bridge ABI guard
groups; these use mock native callbacks and do not qualify malformed raw Runtime
callback storage.

The original 176-byte and inertial 192-byte services-7 tables remain intact;
layer access uses a separate 208-byte named extension and dedicated versioned
command/state records. Existing 192-byte Native AOT animation artifacts pass
435 RPCs per OS; an unchanged 176-byte Windows inventory artifact passes 151
RPCs. Actual 0.0.57-versus-0.0.58 unlayered comparisons pass 1,036 RPCs per OS.
Twenty-two selected Linux groups and sixteen Windows groups pass. Authoring-only
checks and all three stable discovery/identity gates pass. Protocol 1, discovery
revision 53, authoring-core v1 and animation save formats remain unchanged.

Requirement validation precedes game construction in supported matched
bridge/SDK cohorts. Arbitrarily mixing an older bridge with a newer SDK is not
supported and is outside that guarantee. Desktop layer widgets, IK, root motion,
retargeting and game-scale performance remain unfinished. This checkpoint adds
no installed desktop, GPU, physical-input, console or browser qualification.
[Managed layer API](MANAGED_GAMEPLAY.md#control-masked-layers-from-c),
[evidence](evidence/m2-managed-animation-layers.json).

The 0.0.57 checkpoint adds up to four frozen masked animation layers per rig,
with ordered override/additive composition, independent playback and motion
history, clip transitions and linear weight ramps. Native commands and joined
observations expose the layers; rollback and nested animation-state v3 saves
retain their clocks, transitions, weights and exact mask/reference identity.
Unlayered v1/v2 saves retain their previous bytes and behavior.

Windows and Linux each pass eight layer protocol checks over 146 RPCs and nine
clean owned exits. An actual 0.0.56-versus-0.0.57 comparison passes 1,036 RPCs on
each OS, including byte-identical unlayered saves and fresh-process continuation
with immediate re-interruption. The unchanged compiled C# fixtures pass ten
CoreCLR checks (486 RPCs) and seven Native AOT checks (435 RPCs) per platform;
these fixtures remain base-only and do not qualify C# layer access.

Both laptop GPUs pass 36 exact reference pairs across 72 captures at 640×480
with 1×/4× MSAA and zero reported NVRHI errors. Sixteen selected Windows checks
and seven authoring-only Linux groups pass. The initial Linux cohort passed 17
of 19 groups; two legacy discovery-shape failures were fixed, and all six affected
groups passed their final rerun. A fresh final layer and legacy comparison also
pass. This is not a fresh simultaneous rerun of all nineteen groups.

Discovery advances to revision 53. Protocol 1, selected authoring-core v1 and the
176/192-byte gameplay services-7 tables remain unchanged. Bounds of four slots,
128 rigs and 20,000 aggregate full-model layer nodes are admission limits, not
measured throughput. Maximum configurations and the 64 MiB outer-save ceiling
are not jointly qualified. At that checkpoint, compiled C# layer controls,
desktop layer widgets, IK, root motion and retargeting remained unfinished.
That checkpoint added no physical-input or game-scale performance qualification.
[Layer contract](RUNTIME_ANIMATION.md#masked-animation-layers),
[evidence](evidence/m2-animation-layers.json).

The 0.0.56 checkpoint adds opt-in C# inertial animation through
`IInertialAnimationGame`, typed mode selection and extended committed-state
queries. A named 192-byte services-7 extension preserves the original 176-byte
baseline and seven-parameter animation setter. Numeric-time calls, including
`0` and `default`, still compile against the old overload. Negotiated requirements
remain outside the state schema and its save fingerprint. Unsupported declared
requirements reject before game construction, `Initialize` and `Tick`; arbitrary
assembly/module initialization and native loader side effects are outside that
guarantee.

Windows and Linux each pass 54 SDK/bridge ABI guard groups, ten real CoreCLR
checks over 486 RPCs with six clean owned exits, and seven actual Native AOT
checks over 435 RPCs with four clean owned exits. These cover analytic motion,
staged writes, limits/conflicts, whole-batch rollback and fresh durable restore
with immediate compiled re-interruption. CoreCLR additionally checks compatible
and failed reload, preserved older compiled gameplay and old-host rejection.
Native AOT checks descriptor omission and retains process-pinned libraries;
compatible native reload is not supplied. An unchanged 0.0.52 Windows inventory
artifact also passes its 151-RPC contract on the new runtime.

Eighteen selected Linux native groups and four authoring-only groups pass. Stable
authoring discovery/identity gates pass for Windows/Linux runtime and Linux
authoring-only builds; selected response baselines remain compatible. Protocol 1, discovery revision 52 and authoring-core
v1 remain unchanged. Mock ABI fixtures do not qualify malformed raw Runtime
callbacks. There is no new GPU, installed desktop, physical-input, clean-machine
or production performance qualification. Desktop animation controls still select
crossfades; layers, IK, root motion and retargeting remain unfinished.
[Managed example](MANAGED_GAMEPLAY.md#control-animation-from-c),
[native artifact contract](NATIVE_GAMEPLAY.md#artifact-contents),
[evidence](evidence/m2-managed-inertial.json).

The 0.0.55 checkpoint adds opt-in native inertial animation transitions. Recent
output motion and analytic incoming clip derivatives initialize bounded,
finite-time translation, quaternion and positive-scale corrections. Same-tick
samples retain distinct-tick history; checkpoints and nested animation-state v2
preserve it through rollback, restoration and immediate re-interruption.
Crossfade-only saves retain version-1 bytes, and an actual 0.0.54 interrupted
crossfade save continues unchanged on the new Windows host.

Native/math, save and protocol checks pass on Windows and Linux. The Linux
regression cohort passed nineteen groups initially; a stale discovery-revision
assertion was updated and passed its focused rerun. Seven authoring-only groups
also pass. Across both laptop GPUs, 96 captures produce 24 exact inertial reference
pairs and 24 legacy crossfade pairs at 640×480 with 1×/4× MSAA and zero reported
NVRHI errors. Existing compiled C# crossfade/reload/rollback checks pass in twelve
checks per platform. Discovery advances to revision 52; authoring-core v1 and the
176-byte gameplay services ABI 7 remained unchanged. At that checkpoint C# and
desktop controls selected crossfades; inertial access used C++ or the world protocol.
Measured secant continuity does not guarantee smooth clip discontinuities, foot
contacts, phase matching or zero overshoot. No game-scale performance, new
installed desktop or physical-input qualification is claimed.
[Animation contract](RUNTIME_ANIMATION.md#inertial-transitions),
[evidence](evidence/m2-animation-inertial.json).

The 0.0.54 checkpoint adds `runtime.observe`: a bounded, exact-tick read joining
selected live entity state and native custom-component fields in one serialized
owner dispatch. Metadata is returned once per selected type; optional revisions
reject stale observations and guard query continuations. Nine protocol tests pass
on both Linux and Windows, alongside shared/read-only scope checks and an actual
authoring-only build. Discovery advances to revision 51; the selected stable
authoring-core v1 contract, gameplay ABI and save formats remain unchanged.

One provider-free replay comparison uses the same compiled Workshop Relay game
and final Windows host for both read paths. Native RPCs decrease from 2,549 to
1,292 (49.3%); compact reserialized request/result JSON bodies decrease by 11.7%
and 16.9%, respectively. Thirteen game checks, thirteen route events and six
complete checked snapshots match, with only opaque runtime session IDs
normalized. Each mode closes both owned native processes cleanly. This measures
request count and defined JSON-body size, not provider tokens, latency or game
performance. Byte-budget overflow, stale nonzero compiled gameplay/control pins and
physical input remain unqualified.
[Observation protocol and reproduction](RUNTIME_OBSERVATION.md),
[evidence](evidence/m2-runtime-observation.json).

The 0.0.53 checkpoint retains a third external-agent game exercise: Codex authors,
compiles and playtests Workshop Relay with generated capacity-three int32
inventory, six native spawned parts, ordered recipes, deferred Drop, typed styled
UI and compiled Pause/Resume/Save/Load controls. Independent original-binary
verification passes 2,550 requests; a fresh Windows public-source rebuild passes
2,549 requests on the final 0.0.53 host. Both restore a nonempty `[A,B]` checkpoint,
complete reflected state, remaining native identities/poses and logical modal UI
through compiled Load and a fresh process, then finish the second delivery.
Two inspected NVIDIA readbacks show the wine-styled checkpoint menu and completed
HUD. This is one bounded exercise with primitive geometry, not general autonomy,
physical controls or performance qualification. The generated game's fixed Drop
position lacks wall/overlap validation, and its Save label acknowledges acceptance
before storage completion; independent tests check actual durable completion.
True interaction occlusion, nonzero pending-intent saves and Linux/Native AOT
replay of this game remain unqualified.
[Retained source and replay](evidence/fixtures/agent-workshop/README.md),
[evidence](evidence/m2-agent-workshop.json).

The 0.0.52 checkpoint qualifies the existing generated capacity-four entity/int32
component buffers on Windows Native AOT. Publication uses the real fixture and
extracts the same component manifest as the CoreCLR build. Its unchanged 151-RPC
contract passes compiled mutation, capacity rejection, byte-exact rollback and two
fresh-process save continuations. Exported games run seven ticks after relocation
outside the checkout on AMD and NVIDIA, with zero reported NVRHI errors and an
unchanged 56-file bundle. Separate save checks also pass through each bundled
runtime; these use their own fixture world and do not demonstrate in-player save
UX. Native PE payload checks and disabled dynamic-code flags are recorded; the
host has .NET installed, so clean-machine deployment remains unqualified. No
runtime implementation, gameplay ABI or catalog change is introduced. [Native collection evidence](evidence/m2-component-collections-native-windows.json).

The 0.0.51 checkpoint separately qualifies these buffers on Windows CoreCLR with
matching SDK/generator/bridge builds, compiled writes and two fresh-process save
continuations. Global-state collections, arbitrary managed arrays and capacity
migration remain unqualified. [Collection contract](COMPONENT_COLLECTIONS.md),
[CoreCLR evidence](evidence/m2-component-collections-windows.json).

The 0.0.50 checkpoint adds bounded typed runtime UI layout/style authoring and
`world.ui.layout` for virtual-viewport geometry inspection without a window or GPU.
Explicit layouts support anchored HUDs and responsive flex menus; optional colors,
font/border settings and state colors override the compatibility fallback.
Frozen metadata participates in save content identity; absent metadata stays absent.
Presentation input follows visual order and rejects confirmation through an
occluding panel. Theme inheritance, images, widgets, animation, accessibility and
visual UI authoring remain unfinished. These UI interfaces are outside the selected
stable authoring contract. [UI contract](GAME_UI.md#authored-layout-and-styling).
Fifteen selected Linux headless and ten native-layout groups, seventeen Windows
check commands and both GPU capture suites pass. Seven old/new default UI
capture pairs on AMD are pixel-identical to 0.0.49; eighteen styled captures
verify three extents at density 1 on AMD and NVIDIA. Existing compiled Windows
CoreCLR/Native AOT control fixtures also pass. This is native readback and
synthetic-input evidence, without physical-device qualification. [Evidence](evidence/m2-authored-ui.json).

The 0.0.49 checkpoint releases a selected **authoring-core v1** boundary: nine world/entity methods, entity create/rename/reparent/delete and Transform edits. Native discovery identifies the contract and mode across full/focused views. Canonical request and response artifacts retain the earlier candidate schemas; their paths and hashes are pinned separately. A dedicated output-compatibility gate proves recognized producer-to-consumer restrictions, while native conformance covers RPC IDs/errors, retained retries after edits/restart, true hierarchical shear, query boundaries and failed undo/redo storage. Read-only scopes reject even valid mutations and retained receipts before replay. This does not freeze runtime/rendering/gameplay/save APIs or world formats, or establish alpha readiness. Windows/Linux service and installed-client qualification are recorded in [release evidence](evidence/m2-authoring-core-v1.json). GUI/GPU qualification is outside this checkpoint. [Contract](AUTHORING_API_COMPATIBILITY.md).

The 0.0.48 discovery view selects a mutation operation and optional component type, keeping the full transaction envelope and applicable session metadata. Native tests compare every advertised operation and component selection with full discovery, reject malformed/unavailable selectors without editing state/history/files, preserve mixed transactions, and enforce read-only restrictions in standalone and both shared scopes. MCP exposes these selectors; the updated Python client validates selection echoes, writable metadata and envelope shape. The candidate baseline stays unchanged. A conservative closed-object extension proof qualifies additive discovery requests, and reference-bearing schemas retain their full operation unions to preserve indexed targets. Windows wire measurements show a Transform mutation response of 1,318 bytes versus 27,779 for the complete method, and MCP 2,910 versus 60,276. Counts exclude line delimiters and do not measure provider tokens or development speed. Rebuilt Windows/Linux hosts and installed Python wheels have bounded qualification; broader API stability, fresh provider turns and GUI/GPU presentation are outside this checkpoint. [Discovery contract](WORLD_SERVICE.md#focused-discovery-development), [client](PYTHON_CLIENT.md), [evidence](evidence/m2-scoped-mutation-discovery.json).

The 0.0.47 headless owner waits for local transport progress after dispatch instead of repeatedly sleeping. Windows servers use persistent overlapped operations; Linux servers use eligible socket readiness. Native regressions cover fragmented frames, synchronous completion, budget continuation, deferred pipelined requests, all eight occupied client slots, slow-reader fairness and pending-operation destruction/reuse. Windows shared-host, SDK, MCP and ten native desktop ABI checks pass; seven selected Linux contract groups and both candidate request gates pass. Four matched Windows trial pairs reduce shared query median from 16.03 ms to 0.159 ms (p95 16.59 ms to 0.256 ms). Single five-second idle intervals record Windows host CPU time 0.046875 s before and zero delta after, and Linux 0.07 s before and 0.01 s after. Zero accounting deltas do not prove zero CPU work or energy use. The unchanged compiled defense game passes 3,208 calls in 2.28 s, preserving all seven tick and gameplay-value summaries and exact checkpoint restoration and clean exits from six owned processes. This is bounded same-machine evidence, not game FPS, GUI responsiveness, battery life or general agent success. Windows cancellation/reaping can exceed wait deadlines; the headless owner retains a 100 ms maintenance ceiling. Desktop dispatch cadence is unchanged. [Transport and probes](SHARED_SESSIONS.md#transport-and-limits), [checkpoint evidence](evidence/m2-host-readiness.json).

The 0.0.46 Windows client waits on overlapped pipe completion instead of sleeping and retrying during exchanges. One absolute deadline covers partial reads and writes; failure cancels and reaps pending I/O before releasing buffers and closes the connection without replay. Kernel cancellation cleanup can exceed that deadline. Native Windows tests identify pending read/write timeouts directly and cover disconnects, fragmented responses and fresh endpoint recovery; shared-host, Python SDK, MCP and ten native desktop ABI checks also pass. Four matched Windows trial pairs measure shared read median 31.4 ms before versus 15.9 ms after, with an old-build repeat at 32.2 ms. The unchanged compiled defense game passes 3,208 shared-transport calls and reproduces every previously recorded checkpoint and win/loss outcome; all six owned processes exit cleanly. These are one-machine authoring reads, not game FPS or GUI responsiveness. Seven selected Linux transport/client/core-contract test groups and the Windows/Linux candidate request gates pass. Server polling, startup retries, Linux socket waits and editor dispatch cadence are unchanged. [Transport contract](SHARED_SESSIONS.md#transport-and-limits), [checkpoint evidence](evidence/m2-client-completion-waits.json).

The 0.0.45 checkpoint attempts bounded reply delivery immediately after an owner dispatch, retaining partial writes for later polls. Native transport checks pass on Windows and Linux, including immediate small/empty frames, slow-reader progress and pipelined ordering. A new regression rejects the old queued-only backend. Four alternating paired Windows authoring trials measure shared query median 47.6 ms before versus 31.8 ms after; this is one-machine read latency, not game FPS or GUI responsiveness. SDK, shared-host and MCP checks pass; the native desktop ABI passes ten checks without GPU attachment. Client retry sleeps and editor dispatch cadence remain unchanged. [Transport contract and benchmark](SHARED_SESSIONS.md#transport-and-limits).

The 0.0.44 checkpoint adds a second external-agent game exercise: Claude Code creates, compiles and headlessly playtests a three-wave defense game through native MCP authoring. Independent native controller inputs check cover occlusion, two-hit drones, finite ammunition, cooldown, reload, victory, unattended loss and complete checkpoint continuation in a separate process. The [public fixture](evidence/fixtures/agent-defense/README.md) retains the generated C# source unchanged and provides a Python replay runner. This is Windows CoreCLR headless qualification with primitive geometry and prescribed kinematic lanes; graphical presentation, physical input, navigation, Native AOT and Linux execution of this fixture remain unqualified. [Exercise and replay evidence](evidence/m2-agent-defense.json).

The 0.0.43 checkpoint adds an installable [Python automation client](PYTHON_CLIENT.md), with explicit owned-process/endpoint transport, guarded mutation helpers and revision-pinned pagination. A separate candidate response manifest validates the nine core authoring methods without rejecting legacy retained receipts or equating a replay revision with current state. Native standalone/shared-session behavior, synthetic transport failures and independent malformed-response checks pass on Windows and Linux. Local installed-wheel checks qualify packaging; this does not qualify GUI/GPU/provider integration or freeze broader runtime/gameplay/save contracts. [Evidence](evidence/m2-python-client.json).

The 0.0.42 checkpoint adds a [candidate authoring-core API gate](AUTHORING_API_COMPATIBILITY.md). Its nine selected methods and Transform preserve the schema46 request baseline on rebuilt schema47 Windows and Linux hosts. Eleven compatibility tests and nine scope-projection tests pass, including overlapping exclusive branches and unresolved references. Native checks cover identity defaults, isolated previews, guarded revisions and retry behavior. This is preparation for a stable authoring contract, not a released guarantee for the full engine. [Evidence](evidence/m2-authoring-api-compatibility.json).

The retained [agent-built escape game](evidence/fixtures/agent-escape/README.md#rendered-checkpoints) now has three inspected Windows hardware Vulkan readbacks: locked exit, completed escape and restored checkpoint. Controller input and compiled save callbacks pass, with zero reported NVRHI errors and unchanged capture state. The slideshow is recorded agent authoring followed by fresh rendered replay, not live authoring or a real-time video. Primitive geometry and mid-word HUD wrapping remain visible limits. [Evidence](evidence/m2-agent-game-rendered.json).

[Structured compiler feedback](DEVELOPMENT_JOBS.md#structured-compiler-feedback-development), introduced in 0.0.41 with discovery schema47, now passes real SDK success/failure checks through rebuilt native world hosts on both platforms. Twelve focused Linux test groups pass; Windows world/history/UI checks and native read-only/shared-scope checks pass. All six development methods are hidden and rejected in read-only worlds before parameter validation, without modifying bundle files. Newly exported player qualification is not implied. [Host evidence](evidence/m2-development-host.json); [earlier standalone evidence](evidence/m2-development-diagnostics.json). Earlier changelog entries retain their original contents and qualification scope.

The [0.0.40 changelog](../CHANGELOG.md) collects development since the earlier 0.0.39 editor package. That source checkpoint and its editor project metadata identified 0.0.40. The full Linux rebuild passes after header dependency cleanup; 71 of 73 Linux test groups pass, including gameplay packaging. At that checkpoint, `local_session_native` and `shared_session_contract` could not bind sockets under the restricted environment. Both subsequently pass after filesystem/process restrictions were lifted; this is a focused rerun, not a new full-suite result. After rebuilding all optional baseline objects and confirming a clean Ninja dry run, renderer-header dependencies fall from 77 to 17 across the same Linux objects (60 removed). This measures dependency fanout; no compile-time speedup is claimed. [Dependency evidence](evidence/m2-build-dependencies.json). The Windows engine/desktop-bridge rebuild and optional graphics fixtures compile successfully. Its renderer-header dependency count falls from 85 to 31 objects (54 removed), with a real Ninja no-op build confirming freshness. Experimental [ambient occlusion](AMBIENT_OCCLUSION.md) has passing Linux API/schedule contracts and bounded hardware capture, reconstruction lifecycle and UI checks on both laptop GPUs under Vulkan synchronization validation. The default forward renderer matches 16 saved reference captures per device exactly; general quality and performance remain unqualified. [AO evidence](evidence/m2-ambient-occlusion.json). Earlier evidence below retains its original checkpoint scope and does not constitute a complete 0.0.40 release qualification.

The subsequent [focused discovery](WORLD_SERVICE.md#focused-discovery-development) change passes Linux protocol and native authoring/read-only scope tests. Clients can list names or request one schema/contract section; full discovery remains the default. Its Windows engine, desktop bridge and native test fixture rebuild also passes; Windows execution remains unqualified. [Evidence](evidence/m2-focused-discovery.json).

A fresh external Codex-authored escape-room exercise now passes compiled C# gameplay and independent headless replay: locked exit, three raycast pickups, pause/resume, checkpoint restoration and a second completion. The portable source fixture separately passes Windows CoreCLR replay and durable checkpoint continuation in a fresh native process, using its rebuilt DLL and cached compatible engine. This is one game with logical UI; rendering, physical input, Linux/Native AOT fixture replay and performance remain unqualified. [Original exercise](evidence/m2-agent-game.json), [public replay and source](evidence/m2-agent-game-replay.json).

The development [native compile-worker foundation](DEVELOPMENT_JOBS.md) passes standalone process contracts on Linux and Windows, plus standalone adapter retry/diagnostic contracts on both operating systems and real Linux SDK builds. World-service source integration is staged; full host and packaged read-only execution remain pending. [Initial worker evidence](evidence/m2-development-jobs.json), [current adapter and diagnostic evidence](evidence/m2-development-diagnostics.json).

The [native MCP interface](MCP.md) passes Linux protocol, real stdio authoring/persistence and CLI/world regression checks. Real stdio authoring and shared headless endpoint tests now also pass on Windows and Linux, including cross-client receipts and safe detachment. Bounded real Codex/Claude CLI authoring exercises now pass, with independent trace and persisted-state verification. [Agent-client evidence](evidence/m2-agent-authoring.json). A candidate Windows desktop Agent window now passes one Codex chat turn that creates exactly one guarded entity through the editor-owned endpoint, with missing-executable recovery and unchanged existing entities. Physical input, approval-card interaction, interrupt completion, Claude chat and broad game creation remain unqualified. [Workspace evidence](evidence/m2-agent-workspace.json). [Initial evidence](evidence/m2-native-mcp.json), [cross-platform endpoint evidence](evidence/m2-mcp-shared.json). Opt-in PNG image content now passes Linux codec/MCP tests and archived SDL capture conversion; fresh Windows GPU images now reach both agent CLIs, which pass a simple undisclosed-color identification exercise. This does not establish general visual reasoning. [Observation evidence](evidence/m2-agent-observation.json). [Image evidence](evidence/m2-mcp-images.json).

Optional [single-sample deferred rendering](DEFERRED_RENDERING.md) passes bounded analytic lighting, shadows, clustered-light fallback, sky, skinning, motion, reconstruction and UI checks on both laptop GPUs under strict Vulkan validation. The default forward path retains exact saved-reference image comparisons. Deferred adds 32 bytes of material storage per render pixel; expanded products remain allocated. These checks establish integration correctness, not a performance gain, GI or game-scale readiness. [Evidence](evidence/m2-deferred-rendering.json).

Optional [FSR 3.1.4 reconstruction](RECONSTRUCTION.md) is implemented for the Windows Vulkan renderer, disabled by default. Native AA and three fixed upscaling ratios pass bounded HDR, reset/resize, independent-view, capture API and UI-composition checks on both laptop GPUs under strict Vulkan validation. Existing rendering with reconstruction disabled retains exact reference comparisons. The separate SDK-disabled renderer builds and rejects unavailable FSR requests. Static edge improvement coexists with persistent near-edge color residue in moving scenes; temporal quality and performance are not qualified. Frame generation, DLSS and live-player timing qualification remain unfinished. [Evidence and limitations](evidence/m2-reconstruction.json).

Single-sample development rendering provides [depth, world-space shading normals and backward UV motion](SCENE_PRODUCTS.md), with explicit surface/correspondence validity and up to 64 raw pixel probes per capture. Per-view history follows accepted submissions, including camera/object movement and prior skinned positions; source replacement, cuts and changed renderable lifetimes invalidate correspondence. Strict Vulkan synchronization validation passes on both laptop GPUs: each passes 80 native captures, including interleaved views, plus four agent-service captures. Nine Linux contract groups, 221 valid schedule configurations and 328 rejection checks pass. This establishes bounded geometric correspondence, not occlusion rejection, temporal antialiasing, upscaling or game-scale performance. Multisample products and full floating-point image export remain unfinished. [Evidence](evidence/m2-scene-motion.json).

Reconstruction timing now separates live players/editor views from frozen capture and input replay. The clock commits dispatch timestamps only after accepted submission, clamps live intervals and restarts on history reset. Synthetic clock tests pass on Linux and Windows; live-player image quality and pacing remain unqualified. [Timing checks](evidence/m2-temporal-clock.json).

The earlier [depth/normal checkpoint](evidence/m2-scene-products.json) records 26 analytic display captures per GPU, exact single-sample color comparison and continuous resize/recreation checks. Its quantized BMP checks are separate from the new raw pixel probes.

The development renderer now executes a [typed pass schedule](RENDER_SCHEDULE.md) that validates actual resource identities, initialization, usage and frame-slot ownership before recording. Portable checks cover 204 valid variants and 250 rejection checks. On both laptop GPUs, the triangle and 16 scene captures match the preceding renderer exactly under Vulkan synchronization validation; ten renderer, eight UI/player/hosted-view and four legacy editor layout groups pass. This retains the existing rendering order and does not add GI or automatic pass parallelism. [Evidence](evidence/m2-render-schedule.json).

The development renderer now uses bounded one- or two-frame submission with per-frame completion, query and readback ownership. Strict Vulkan and synchronization validation pass on both laptop GPUs: 16 captures per GPU preserve exact reference parity, all 49 changing-frame results per mode retain submission attribution, and warmed draw phases add no device-wide idle waits. Ten renderer regression groups, eight UI/player/hosted-view groups and eight Linux headless contract suites pass. GPU scratch remains ordered, uploads can still stall, and presentation cleanup differs by device; this is correctness qualification, not a performance gain. [Contract](RENDER_DIAGNOSTICS.md#submission-and-presentation-lifetime), [evidence](evidence/m2-frame-retirement.json).

The development [scene HDR composition path](HDR_COMPOSITION.md) now passes a full Windows build, 174 scene captures and eight UI/player/native-viewport integration groups across both laptop GPUs. Floating-point scene color resolves MSAA before one exposure/output transform; UI remains independent of exposure. This is bounded correctness evidence, not performance qualification. HDR monitor output, GI and post-processing effects remain unfinished. [Evidence](evidence/m2-hdr-composition.json).

[Explicit save upgrades](SAVE_UPGRADES.md) connect stable-ID mapping, authored-content validation and snapshot transformation to guarded external `save.load`. The earlier scalar checkpoint qualified Linux CoreCLR continuation, component changes, rejection isolation and recovery; its [integration record](evidence/m2-save-upgrade-integration.json) retains that scope. Hierarchical and collection evolution has separate 0.0.79 qualification above. Automatic gameplay/editor upgrade selection remains unfinished; ordinary restores remain exact. The earlier cross-platform [primitive evidence](evidence/m2-save-upgrade-primitives.json) covers mapping/plan guards only.

The latest development [C# lifecycle checkpoint](GAMEPLAY_LIFECYCLE.md) passes five compiled integration groups under both CoreCLR and Native AOT on Linux and Windows. Agent-service tests cover guarded births, durable restoration and continued gameplay; the CoreCLR path also verifies compatible reload with spawned entities. This is root-prop support, not general entity/component lifecycle. [Qualification evidence](evidence/m2-managed-lifecycle.json).

[Custom components](CUSTOM_COMPONENTS.md) provide native-owned per-entity data with stable IDs and generated C# accessors. Spawned root props can carry template-defined components during Play; development [bounded collections](COMPONENT_COLLECTIONS.md) now pass Linux native and real CoreCLR gameplay/save tests. Windows CoreCLR and Native AOT capacity-four entity/int32 buffers are now qualified separately. Arbitrary component addition/removal on existing entities and general schema/save migrations remain unfinished. Services ABI 7 now has a bounded compatibility contract; upgrading from earlier epochs still requires matching rebuilt artifacts.

The development [standalone template catalog](RUNTIME.md#standalone-template-catalog-development) adds transactional root-prop recipes without requiring live prototype objects. Runtime catalog inspection uses a frozen authored revision, and template-only models/textures participate in content dependencies. A guarded world-service transaction can create and remove spawned root props at paused boundaries, with session-scoped retry receipts. Version 3 snapshots preserve those spawned objects and generated-ID history. Native hosts can schedule guarded structural edits within an atomic multi-tick batch. The [C# lifecycle API](GAMEPLAY_LIFECYCLE.md) reserves IDs, initializes registered components, starts kinematic movement and removes spawned props within Tick. It uses the services ABI 7 baseline (176 bytes); earlier service epochs require coordinated rebuilding. RPC tick scheduling, arbitrary authored-entity removal, desktop template authoring and a dedicated generated-prop hierarchy/Inspector remain unfinished. [Service and desktop lifecycle evidence](evidence/m2-runtime-lifecycle-service.json). Tick-guarded RPC mutations also require the observed structure revision after membership changes; editor component, gameplay and animation drafts retain it. Linux and Windows pass the focused guards and save regressions, and Windows passes five native desktop checks. This checkpoint does not qualify the full GUI or activate a new desktop package. [Structure-guard evidence](evidence/m2-runtime-structure-guards.json).

[Keyboard/mouse profiles](INPUT_PROFILES.md), [gamepad profiles](GAMEPADS.md), configurable bindings, device discovery and hosted editor assignment are implemented. Physical gamepad qualification remains outstanding. General settings remain unfinished. The experimental [save-slot service](RUNTIME.md#durable-save-slots) adds durable generations, explicit recovery and guarded runtime replacement to the native snapshot foundation. The [editor Save/Load window](EDITOR_SAVES.md) now uses that service. [Typed gameplay requests](GAMEPLAY_SAVES.md) use a post-batch native owner. General migrations, autosave policy and asynchronous snapshot capture remain unfinished. Opt-in background gameplay writes have their own [qualification](GAMEPLAY_SAVES.md#background-write-implementation). Authored document recovery and internal runtime rollback are separate contracts.

Cinematic authoring, comprehensive post-processing and a general package manager are not implemented. Bounded [FBX import and exact-skeleton clip composition](FBX_IMPORT.md), reference-frame conversion and [explicit rotation retargeting](ANIMATION_RETARGETING.md) are supported; general Mixamo/exporter compatibility and automatic anatomical/contact retargeting remain unqualified. Supported asset formats and limits are documented in [Assets](ASSETS.md) and [Animation assets](ANIMATION_ASSETS.md).

The [native profiler](PROFILER.md) now provides bounded shared captures, an editor CPU timeline, subsystem summaries, native job-worker intervals, separate GPU duration samples and trace export. [Optional CoreCLR callback aggregates](MANAGED_CALLBACK_METRICS.md) provide current-thread allocation and runtime-wide GC observations separately from native captures. General worker-stack sampling, arbitrary managed allocation/call-stack tracking, GPU residency, calibrated GPU-clock correlation and a sustained benchmark workflow remain unfinished. Experimental [GPU memory diagnostics](GPU_MEMORY.md) separately expose allocation estimates and budgets; they are not residency measurements. Existing [render diagnostics](RENDER_DIAGNOSTICS.md) also retain capture/player aggregates and draw counters. Scene transform handles are implemented; orientation/axis-view controls, camera frustums and light/component icons remain planned. The current Console is a log tab beside Project.

The desktop Inspector has [selection history and entity breadcrumbs](DESKTOP_EDITOR.md). Back/Forward and ancestor selection use the existing draft guards and shared selection. The linked managed selection fixture covers history branching, deleted targets and failed read recovery. Presented controls and physical input still need qualification.

Planned editor workflow improvements include configurable hierarchy/folder styling, component isolation/search/copy-paste, focused object/asset tabs, persistent favorites, fullscreen panels, configurable smooth navigation, hover highlighting and overlap selection, a live preferences inspector, context locking, and integrated Git/GitHub workflows. Existing striping, automatic icons, basic geometry picking and dock panels cover only the initial subset.

Runtime collision supports boxes, capsule controllers and explicit [static triangle meshes](MESH_COLLISION.md), preserving openings present in source geometry. Moving/deforming mesh colliders, distinct movement versus weapon-query shapes, finite-radius projectile sweeps and texture-cutout collision masks remain unfinished. Contacts use triangle front faces; rays hit both sides. Numeric/resource bounds and synthetic fixture results do not establish exact arithmetic or game-scale collision performance.

Animation supports bounded two-pose crossfades, opt-in native inertial transitions and ordered masked override/additive layers, including opt-in compiled C# controls. Legacy fade interruption freezes the current pose. Inertial mode adds decaying corrections that preserve estimated distinct-tick output motion; it does not guarantee smooth clip discontinuities or foot contacts. [Explicit two-bone IK](TWO_BONE_IK.md) and [planar root motion](ROOT_MOTION.md) share the committed pose, physics, checkpoint and rollback boundary. State machines and transition-history scrubbing, automatic grounding/full-body IK, vertical root locomotion and automatic anatomical/contact retargeting remain unfinished. Internal batch rollback is not retained simulation history or a time-travel debugger.

## Implemented

- **Persistent gameplay metadata (development):** opt-in C# global-state fields carry stable IDs and literal defaults through CoreCLR, Native AOT, inspection and exact snapshots. Native artifacts declare a metadata capability that export and bundle inspection enforce. Both platforms pass malformed-schema, managed parity, compiled default/initialization and exact-save continuation checks; preserved old binaries still run. This supplies identities for explicit upgrades, not automatic save migration. [Contract](GAMEPLAY_PERSISTENCE.md), [evidence](evidence/m2-gameplay-persistence-metadata.json).

- **Save source validation (development):** native hosts can validate complete source snapshots without loading their old gameplay executable. Exact restore shares that validation and still requires the trusted backend/image/type/schema match. Windows and Linux pass native data checks and compiled CoreCLR/Native AOT restore regressions, including initialization guards, 16 rejection cases and 40 restore iterations per backend. This prepares explicit save evolution; cross-version migration remains unfinished. [Contract](RUNTIME.md#portable-runtime-snapshot-foundation), [evidence](evidence/m2-save-source-validation.json).

- **Gameplay compatibility (development):** service epoch 7 preserves its 176-byte baseline when a host appends opaque fields. Native artifact v2 declares required call layout, service prefix and features instead of requiring an exact producing-engine version; known 0.0.39 v1 artifacts remain supported. Windows and Linux tests execute preserved old CoreCLR and Native AOT binaries, including an old game with the new bridge/SDK. Managed prefix-validation tests pass on Windows and Linux; 37 Windows package/protocol checks and compiled UI control regressions pass. Saved schema/content/image checks remain exact, and future tail-dependent services require explicit negotiation. [Contract](NATIVE_GAMEPLAY.md), [evidence](evidence/m2-gameplay-compatibility.json).

- **Native UI input (development):** the player and Game viewport route pointer, keyboard and assigned-gamepad events through the displayed native layout into compiled controls. Interactive menus may omit a CharacterController; hosted input supports a camera-only binding. Stale visible UI consumes its own hits and held releases without executing callbacks or taking over clicks outside nonmodal controls. Focus, resize, reassignment and runtime replacement cancel gestures. Focused Linux document/presenter tests and Windows compiled desktop checks pass; physical devices and full Avalonia interaction remain unqualified. [Input contract](GAME_UI.md#player-and-game-view-input), [evidence](evidence/m2-ui-input.json).

- **Collection Room sample (development):** a small C# game combines actual capsule movement, camera raycasts, template-spawned collectibles, removal, native HUD controls and durable checkpoints. Windows CoreCLR and Native AOT checks collect all three items, restore the player and remaining objects, and continue in a fresh process. Both laptop GPUs produce initial/completed Vulkan readbacks. An exported bundle completes the scripted room from an unrelated working directory with zero reported Vulkan errors and unchanged bundle inventory. This is primitive sample geometry, not a performance benchmark; physical input, Linux sample execution and cross-version save migration remain unqualified. [Source and reproduction instructions](../examples/collection-game), [evidence](evidence/m2-collection-room.json).

- **Compiled UI controls and native presentation (development):** guarded button activation invokes C# `Control` at an unchanged physics tick, stages UI/gameplay changes and save intentions atomically and retains retry receipts across Load replacement. Successful controls advance gameplay and control revisions, protecting older Inspector/save drafts. This checkpoint introduced the services ABI 7 baseline; older service epochs require matching rebuilt artifacts. Snapshot v5 preserves the control sequence and reads older v4 UI saves with sequence zero. Native default layout feeds named-camera rendering; desktop owners apply Pause/Resume intents once. This checkpoint preceded live input routing; general layout authoring and deployment qualification remain unfinished. [Contract](GAME_UI.md), [bounded qualification](evidence/m2-ui-control-presentation.json).

- **Authoritative UI state (development):** native panel/label/button definitions now support world transactions, history, frozen runtime inspection and atomic text/visibility/enabled/modal edits at an unchanged simulation tick. Snapshot v4 preserves this state alongside spawned props and custom components; UI-free saves retain versions 1–3. Linux passes ten selected runtime suites and five authoring-only suites. Windows passes three native suites and 27 protocol test cases; the linked C# Save model verifies same-tick UI freshness and retained retry guards. At this checkpoint logical state and RmlUi presentation were separate, without automatic binding, action execution or C# UI callbacks. Live input routing was not part of that checkpoint. [Contract](GAME_UI.md#authoritative-controls), [evidence](evidence/m2-native-ui-state.json).

- **Native game UI presentation foundation:** optional pinned RmlUi/FreeType layout produces owned geometry and glyph atlases for the common Vulkan composition pass. Registered labels/buttons support inspection, literal text updates, visibility/enabled state, focus and returned semantic actions. Native checks pass on Windows/Linux; both laptop GPUs pass numeric captures at 1×/4× MSAA and the text HUD capture. The separate logical UI service supports authored definitions, same-tick guarded state edits and portable saves. That checkpoint did not include automatic presentation binding, C# callbacks, paused action execution or live player/desktop input routing. The first backend rejects unsupported effects and requires sRGB composition. [Contract and bounds](GAME_UI.md), [evidence](evidence/m2-native-game-ui.json).

- **0.0.39 editor audio:** opt-in Game-camera sound output uses committed snapshots, bounded worker DSP, owner-thread SDL submission, guarded Audio controls and asynchronous shutdown. All 51 runtime and 42 authoring-only Linux suites pass; Windows passes native audio/lifetime, playback/input and packaged C# checks. Audio controls pass 67 actions on each laptop GPU, with 232 general editor actions plus four restart checks. First device initialization remains synchronous: one Windows poll took 666 ms on the shared test machine. Physical listening and end-to-end latency remain unqualified. [Usage](EDITOR_AUDIO.md), [evidence](evidence/m2-editor-audio.json).

- **0.0.38 editor gamepads:** hosted SDL input now shares native profiles and fixed-tick evaluation with the player, without dispatching the editor’s Windows message loop. Stable evaluator ownership and staged device acquisition preserve existing controls on failed changes. Game Input settings expose explicit defaults/profile choice, assignment and neutral-gate status; Start releases capture only. All 49 runtime and 40 authoring-only Linux suites pass. Windows passes 18 SDL groups, seven direct bridge groups/66 RPCs, and existing keyboard/mouse and playback regressions. The final package passes 55 focused actions on each laptop GPU, 232 general actions plus four restart checks, and exact-package C# ABI/integration checks with 100 reloads. Virtual devices, hidden HWND capture-timeout tests and synthetic GUI controls do not qualify physical controller behavior. [Usage](GAMEPADS.md#desktop-editor), [evidence](evidence/m2-editor-gamepads.json) and [attached settings render](evidence/m2-editor-gamepads.png).

- **0.0.37 custom C# components:** native-owned scalar data now has stable type/field IDs, generated C# accessors, guarded authoring and paused live Inspector editing. Compatible reload retains data; staged writes and sparse journals join rollback, and snapshots preserve fixed membership. Native AOT artifacts bind verified component metadata. All 49 runtime and 40 authoring-only Linux suites pass. CoreCLR and Native AOT pass 1,170 RPCs across both OSes, including 100 compatible reloads per CoreCLR run and actual gameplay save/load. The final editor passes 133 focused actions on each laptop GPU, 232 general actions plus four restart actions, and 129 Save/Load actions. A relocated 40-file Windows game bundle runs compiled component updates and saves with its source project unavailable. That checkpoint covered scalar types, fixed membership and exact-schema saves. Subsequent lifecycle work adds template-based root props; arbitrary component membership changes and general migrations remain unfinished. [Usage](CUSTOM_COMPONENTS.md) and [evidence](evidence/m2-custom-components.json).

- **Per-tick editor playback:** automatic Play now uses guarded native one-tick commits without per-tick JSON requests or public retry receipts. A later failed tick preserves earlier successful ticks and saves; explicit multi-tick agent requests remain atomic. Input commits without allocation after success, and a bounded exact frame trace preserves mouse backlog and one-shot edges for replay. All 46 Linux runtime and 38 authoring-only suites pass, including typed/RPC state parity and real physics rollback. Windows passes native units, real C# save/load/failure checks and playback/input tests on both laptop GPUs. The final package passes 232 editor actions, four restart actions and 43 Profiler actions. That checkpoint preceded the later hosted editor gamepad and audio integrations. [Playback contract](DESKTOP_EDITOR.md) and [evidence](evidence/m2-editor-tick-boundary.json).

- **Shared native profiler:** bounded opt-in captures record native CPU phases, failed/rolled-back work and session/tick context. The editor timeline, source filters, summaries and trace export use the same guarded service as agents. GPU durations remain separate observations; counters distinguish tracked bytes from counts. All 45 runtime and 37 authoring-only Linux suites pass. Real CoreCLR/Native AOT save/load and rollback traces pass on both OSes. Both laptop GPUs preserve exact profiled/unprofiled pixels and replay state. The final editor passes 43 profiler actions and the full 232-action regression plus four restart actions; its attached-content image is readable. Short paired native timing trials retain overhead distributions and equal logical state without a game-performance claim. [Contract](PROFILER.md), [evidence](evidence/m2-native-profiler.json) and [tool image](evidence/m2-profiler-window.png).

- **Typed gameplay saves and safe player replacement:** C# callbacks queue save/load requests; the native owner services them after a committed simulation batch. Failed batches roll back requests without writes. Loads create fresh sessions/epochs, preserve retry outcomes and reset player input, timing and audio without retaining the old runtime. Standalone games accept an external `--save-root`. That checkpoint introduced services ABI 4; current builds use ABI 7 and require matching rebuilt hosts and game artifacts. Real CoreCLR and Native AOT requests pass six groups/85 RPCs per OS, with a separate CoreCLR-disabled Linux run. All 42 runtime and 34 authoring-only Linux suites pass; 100 compatible C# reloads still pass. The final editor package passes 232 actions plus four restart actions and 129 Save/Load actions. Both laptop GPUs pass native replacement fixtures; a relocated compiled game saves through the final runtime. Storage remains synchronous and snapshots require exact supported content/schema. [Contract](GAMEPLAY_SAVES.md) and [evidence](evidence/m2-gameplay-save-requests.json) distinguish final-package checks from earlier player binaries and synthetic input from physical qualification.

- **Editor Save/Load window:** folder configuration and named checkpoints use the existing native service. Observed guards remain fixed until explicit inspection, failed operations retain their request IDs, and recovery choices are bound to the inspected slot. Loading restores real typed C# state without changing the authored scene; unapplied Inspector/gameplay drafts block replacement. Save drafts and pending operations prevent accidental close. The packaged editor passes 129 Save/Load actions across three fresh processes on each Windows GPU, including state continuation, corruption recovery and close guards. The unchanged full editor regression also passes 232 actions plus four restart actions. Six attached-window content renders were inspected; these are not OS screenshots or physical-input qualification. [Workflow](EDITOR_SAVES.md) and [evidence](evidence/m2-editor-saves.json).

- **Durable save-slot service:** explicit external storage roots, generation guards and 32 persisted write receipts support retryable saves and fresh-process loads. The service binds the frozen authored definition and complete referenced asset inventory, stages a candidate runtime, then activates it under a fresh session ID without changing current authoring. Two retained payloads, explicit prior-generation recovery and preservation of a failed generation cover bounded corruption handling. The editor service requires paused save mutations and clears old input/session state on replacement. Seven service groups pass on each OS, including fresh-process retry and recovery; CoreCLR and Native AOT each pass four integration groups per OS. Windows desktop service qualification passes four groups/47 RPCs. Storage tests cover nine exception and nine process-exit boundaries per run on both OSes; all 40 Linux runtime and 33 authoring-only regression suites pass. General migrations, asynchronous scheduling and power-loss qualification remain unfinished. [Contract](RUNTIME.md#durable-save-slots) and [evidence](evidence/m2-save-slots.json).

- **Native runtime snapshot foundation:** an experimental C++ API exports bounded versioned logical state and stages a separate restored runtime. It preserves body velocities/sleep, controller view state with reconstructed support, in-progress kinematic motion, interrupted animation fades, logical sounds and exact-schema typed C# values. Trusted content/module bindings reject incompatible data; restore skips gameplay `Initialize`. Three new native suites pass on Linux and Windows. The 4,012-byte fixture restores in fresh processes and across both OS directions with exact canonical bytes. CoreCLR and Native AOT each pass 16 rejection cases and 40 restore/release cycles on each OS. The full Linux regressions pass 36 runtime and 30 authoring-only suites, with the subsequently added checked-in version-1 fixture test also passing. This foundation milestone did not include storage or service activation; the save-slot service extends it. General migrations and asynchronous capture remain unfinished. [Contract](RUNTIME.md#portable-runtime-snapshot-foundation) and [evidence](evidence/m2-runtime-snapshot.json).

- **0.0.36 editor C# iteration:** session-local launch profiles load a prebuilt `Game<TState>` before the first Play tick. The C# Gameplay window exposes typed live fields and paused compatible assembly reloads through the same guarded native operations as agents. Configuration generations, runtime/tick/gameplay revisions and bounded retry receipts prevent stale replacement; invalid drafts remain available. Failed startup stops the fresh runtime without authored writes, and failed reload preserves the existing module. Windows native qualification passes eight groups/193 RPCs; the final self-contained editor passes 192 focused actions, including 100 compatible reloads with zero retired contexts left alive, and the full 232-action editor regression. All 33 Linux runtime and 28 authoring-only suites pass. Three inspected Avalonia visual-content images show readable controls; Windows was locked, so they are explicitly not desktop screenshots. Compilation remains external and profiles are not persisted. The 0.0.37 custom component checkpoint extends this initial gameplay SDK. [Workflow](EDITOR_GAMEPLAY.md) and [evidence](evidence/m2-editor-gameplay.json).

- **0.0.35 native compiled C# gameplay:** a build-time generator binds the existing `Game<TState>` source into a Native AOT shared library. The engine verifies its inventory, target and generated schema, then uses the existing state/service/rollback contracts. Project/game manifest v2 packages the native artifact; v1 remains unchanged. Ten real-module groups and 12 exact CoreCLR/native comparison checkpoints pass on each OS. A separate Linux build with CoreCLR disabled passes the native suite. A relocated Windows bundle reproduces a 480-tick replay's gameplay state and exact pixels with all 38 files unchanged. CoreCLR regression passes 100 reloads per OS. All 33 Linux runtime and 28 authoring-only CTest suites pass. The final packaged editor passes 232 actions with an inspected screenshot. One earlier GUI run lost input capture while other Windows tests were active; an unchanged isolated rerun passed, and the cause remains an inference. Native library replacement requires a process restart. Clean-machine deployment, Linux graphics and consoles remain unqualified. [Contract](NATIVE_GAMEPLAY.md) and [evidence](evidence/m2-native-gameplay.json).

- **0.0.34 unlocked visual follow-up:** the AnimationRig editor fixture passed 101 semantic actions on NVIDIA, with an inspected full-window screenshot at 125% scale. Controls were readable in the captured layout. This closes the previously unavailable capture for that fixture; physical input and general DPI/accessibility coverage remain unqualified. [Visual evidence](evidence/m2-managed-animation-visual.json) and [screenshot](evidence/m2-managed-animation-visual.png).

- **0.0.34 C# animation API:** typed `GetAnimation` and `SetAnimation` expose the native playback/transition authority to handwritten gameplay. Commands stage until the callback returns; caller/gameplay conflicts and duplicate targets reject the whole batch. Native animation state survives compatible code reload, while failed ticks restore it together with gameplay fields, sounds and physics. That checkpoint introduced ABI v3; current builds require services ABI 7 with the save/component/lifecycle extensions and a matching rebuilt managed bridge. Twelve integration groups and 13 independent ABI checks passed on each of Linux and Windows, including the checked-in sample, interrupted-fade reload and rollback of animation/physics/sound/gameplay state. The existing gameplay suite passed 100 reloads per OS; both Windows GPUs passed a 480-tick C# door replay with exact reference-image agreement. All 32 Linux runtime CTest suites and three selected authoring-only compatibility checks passed. The final packaged editor passed 101 scripted actions on NVIDIA; its full-window screenshot remained unavailable under the locked Windows session. [C# contract](MANAGED_GAMEPLAY.md#control-animation-from-c) and [recorded evidence](evidence/m2-managed-animation.json).

- **0.0.33 animation crossfades:** optional `blend_ticks` blends advancing outgoing and destination clips over 0–3600 fixed ticks, including transitions to and from the authored rest pose. Missing channels use the authored baseline; rotation interpolation follows the shortest quaternion arc. Interruptions retain one immutable local-pose buffer rather than a recursive blend tree. Active transition clocks/weights are inspectable, completion removes the transition, and invalid source/target poses roll back the batch with physics and gameplay state. The typed AnimationRig Inspector exposes named authored clips and guarded live controls that advance a paused runtime by one tick. Native tests and seven protocol groups passed on Linux and Windows; 48 captures across two Windows GPUs produced 24 exact-pixel comparisons against independently authored reference poses. The final packaged desktop passed 101 semantic actions per GPU. A locked Windows desktop prevented a fresh full-window screenshot, so those semantic tests do not establish visual UI qualification. No crowd-throughput or full character-system claim is made. [Animation contract](RUNTIME_ANIMATION.md) and [recorded evidence](evidence/m2-animation-blending.json).

- **0.0.32 static mesh collision:** explicit `MeshCollider` references an imported, unweighted model primitive independently of its rendered mesh. Indexed triangle acceleration preserves geometric gaps, and raycasts report original triangle ordinals. Static hierarchies and positive nonuniform scale are supported; incompatible bodies, animation-owned transforms, shear and invalid geometry reject. The Inspector attaches/removes collision in one guarded undoable edit and exposes typed primitive/material fields while retaining invalid or conflicted drafts. Windows native mesh tests, nine public-protocol groups and runtime/animation regressions (7/11 groups) passed; both laptop GPUs passed 76 semantic GUI actions with doorway ray queries and Scene/Game captures. These tests use synthetic fixtures. Collision-only bundle export and all 11 project/export regression groups also passed with a fresh runtime installation. [Collision contract](MESH_COLLISION.md) and [recorded evidence](evidence/m2-mesh-collision.json).

- **0.0.31 independent Scene and Game panels:** two native HWND/renderers share one authoring session and fixed-tick simulation. Cameras, capture targets, renderer errors and detach/reattach lifetimes remain pane-specific; drawing never advances the clock. Modified Tall is the default workspace, with a vertically split Scene/Game variant. Version 2 layout preferences retain all six panels and migrate existing version 1 arrangements. Native tests pass three headless groups and seven groups for each GPU at 1×/4× MSAA; isolated sky/player regression passes 88 captures. Layout storage passes 28 cases on each OS. The final desktop passes 97 scripted actions and a three-action fresh-process restart on each GPU. [Desktop guide](DESKTOP_EDITOR.md) and [independent-viewport evidence](evidence/m2-desktop-dual-view.json).

- [Editor Game input](DESKTOP_EDITOR.md): keyboard/mouse bindings control runtime characters from Game view through the same evaluator as the player. Native atomic event batches have session-scoped retry receipts, focus/lifecycle clearing, frozen profiles and inspectable tick delivery. The 0.0.29 checkpoint passed 227 GUI actions on each laptop GPU plus native replay/state checks. Physical raw mouse acquisition, cursor restoration and input feel remain unqualified by these synthetic tests. [Game-input evidence](evidence/m2-desktop-game-input.json).

- [C#/Avalonia desktop editor](DESKTOP_EDITOR.md) over a native C ABI and the shared world service: Vulkan GUI composition, directly hosted native Vulkan Scene and Game panels, floating docks, typed Transform/Camera/mesh/material/light/environment inspectors, folder browser, hierarchy stripes and component icons. This is the new human-editor prototype, not a production-complete editor. Scene fly/orbit/pan/frame controls, CPU geometry picking, guarded transform gizmos and saved dock layouts are implemented. Native real-time Play/Pause/Resume/Step and independent Scene/Game cameras share agent-accessible commands. Game view connects keyboard/mouse gameplay through native bindings, atomic retryable event batches and explicit focus; assigned gamepads and opt-in [audio output](EDITOR_AUDIO.md) share the owner lifecycle. Physical input and multi-display qualification remain distinct from HWND message tests. Headless engine builds retain no GUI dependency. [Desktop foundation evidence](evidence/m2-desktop-editor.json) and [navigation/layout evidence](evidence/m2-desktop-navigation.json), [gizmo evidence](evidence/m2-desktop-gizmos.json) and [playback evidence](evidence/m2-desktop-playback.json).

- [Shared local authoring sessions](SHARED_SESSIONS.md): `serve`/`connect`, Windows same-user named pipes and Linux Unix sockets, multiple clients over one writer/revision/history, and live native-editor attachment. Inspector drafts retain their original revision across external edits; stale Apply is rejected. Fresh viewport captures report authored/runtime revision and tick separately. This is local authoring transport, not multiplayer or a finished MCP integration.

- Shared native `WorldSession` API, immutable external-camera snapshots and bounded session-local undo/redo, with revision guards, durable retry receipts and identity-preserving restoration. The retained desktop editor and earlier [ImGui frontend](EDITOR.md) use these same operations. Package management, production accessibility and large-project responsiveness remain unfinished.

- Native keyboard/mouse and gamepad profiles with alternate bindings, sensitivity/inversion, radial stick deadzones/response, trigger hysteresis, atomic profile edits, persistent retry receipts and isolated event evaluation. SDL gamepad discovery, single-player device assignment and attachment/focus/disconnect handling feed the same evaluator as headless traces; semantic replay remains independent of bindings. Action contexts, chords, analog named values, in-game rebinding UI, haptics and general settings menus remain unfinished. [Input profile contract](INPUT_PROFILES.md), [gamepad contract](GAMEPADS.md).

- glTF and bounded FBX skin/curve packages, paginated key/joint/pose inspection and CPU reference deformation with isolated Vulkan pose capture. A [compute skinning pass](GPU_SKINNING.md) feeds the shared material and shadow renderer. Editable rig/node bindings connect compiled curve sampling to fixed-tick runtime playback, independent instance clocks, atomic commands, bounded crossfades, pose/physics rollback and immutable live palettes. Native masked layers add independent clocks, transitions and persistent weights, with opt-in compiled C# layer controls. Explicit import-time retargeting, native two-bone IK and planar root motion have their own bounded contracts; automatic anatomical/contact retargeting and general full-body locomotion remain unfinished. [Runtime animation contract](RUNTIME_ANIMATION.md), [animation asset contract](ANIMATION_ASSETS.md), [FBX profile](FBX_IMPORT.md).

- Native mono WAV import and content-addressed audio packages, editable acoustic materials/emitters, and optional Steam Audio direct-path/HRTF capture from authored or live poses. Linux/Windows tests measure actual PCM, dynamic-door obstruction, delayed arrival, directional cues and mixing; the C# use action changes the observed acoustic path. Native logical voices, rollback-safe C# play/stop, persistent direct/HRTF streams, temporal replay recording and optional SDL3 player output and a separate bounded [editor DSP worker](EDITOR_AUDIO.md) are now implemented; reflections, production scheduling and the full environmental system remain unfinished. [Event/output contract](AUDIO_EVENTS.md). [Native audio contract and evidence](AUDIO.md).

- Optional C# gameplay integrated with the native runtime: one `Game<TState>`, typed native-owned fields, compact agent inspection/editing, same-tick use/raycast/kinematic interaction, compatible-field reload and joint gameplay/physics batch rollback. Linux and Windows pass 100 reloads plus real failure and retained-context checks; both laptop GPUs pass the scripted door replay. Full component/event APIs and production deployment qualification remain unfinished. [C# API and evidence](MANAGED_GAMEPLAY.md).

- Native collider raycasts with stable entity hits and ignore filters, timed kinematic targets that persist across input batches, live progress inspection and replay. Door collision, child poses, dynamic-body pushing and real failure rollback are checked; The optional C# module now uses this surface for scripted use-button behavior. [Physics interactions and evidence](PHYSICS_INTERACTIONS.md).

- Conservative object frustum culling for the camera and each shadow view, draw counters and optional CPU/64-bit GPU timestamps on capture/play. Exact pixel comparisons retain offscreen casters and moving runtime shadows on both laptop GPUs. Timings describe these small fixtures, not qualified game performance. [Visibility and render diagnostics](RENDER_DIAGNOSTICS.md).

- Optional cascaded directional, six-face point and spot shadow maps, bounded resolution/storage, receiver-plane filtering and moving runtime casters. Rendering selects the default nine-tap reference or opt-in fractional comparison filter; the latter has bounded directional-character checks on one GPU. GPU occlusion and continuous shadowed replay are checked against independent observations. Per-drawable casting and PBR receiving are independently selectable, with default-true omission. Caching, physical penumbras, ray-traced/virtual shadows and performance qualification remain outstanding. [Shadow contract and evidence](SHADOWS.md).

- Default procedural sky in new projects: editable linear colors, horizon falloff and directional Sun disk, shared by captures, player and desktop. Inspector settings use the native schema and guarded transactions; existing worlds retain their background. The background is artistic, without atmospheric scattering, clouds or day/night simulation. Optional [sky IBL](ENVIRONMENT_IBL.md) is enabled separately. [Sky contract](LIGHTING.md#procedural-sky) and [0.0.30 evidence](evidence/m2-procedural-sky.json): 44 captures and 59 GUI actions per laptop GPU.

- Authored directional/point/spot lights, ambient fill and exposure, resolved headless inspection, and frozen runtime settings with moving hierarchical light poses. The development renderer supports 1,024 enabled lights with conservative clustered assignment and complete all-light fallback on overflow. Seventeen clustered/reference capture pairs match exactly on each laptop GPU; HDR, lighting, profiler, player and native viewport regressions pass. Eight affected Linux headless contract suites also pass. GI and representative game-scale performance remain unfinished. [Clustered-light evidence](evidence/m2-clustered-lighting.json). [Lighting contract and evidence](LIGHTING.md).

- Static glTF/GLB import and content-addressed cooked models, editable hierarchy instances, StaticMesh/PbrMaterial components, indexed geometry and a direct-light GGX path with PNG/JPEG base-color, metallic/roughness, emissive and occlusion textures, cooked mip chains and glTF samplers. Normal maps use authored or MikkTSpace-generated tangents. Independent image imports, PbrTextures overrides and effective material inspection are available; broader glTF features remain excluded explicitly. [Asset contract](ASSETS.md), [material authoring and evidence](MATERIAL_AUTHORING.md), [texture evidence](evidence/m2-textures.json) and [captured material example](evidence/m2-textured-grid.png).

- Continuous native player: fixed-step human input, deterministic visual replay, a persistent Vulkan context, resize/minimize handling, retry receipts and final-state capture. Actual Windows replay/lifecycle checks pass; the automated desktop could not grant foreground input, so physical controls remain unqualified. [Player contract](PLAYER.md).

- Optional EnTT/Jolt fixed-step runtime: frozen authored revisions, stable identities, static/dynamic/kinematic box collision, static triangle mesh collision, capsule locomotion/jumping/look, guarded input batches, live inspection/capture and internal failure rollback. [Runtime contract](RUNTIME.md).

- Initial M2 observation path: Vulkan depth-tested box rendering from an immutable authored snapshot, camera/hierarchy evaluation, preview or authored lighting, 1×/4× MSAA and revision-tagged BMP capture. Actual image checks pass on NVIDIA and AMD. [Scene capture](SCENE_CAPTURE.md).

- Persistent authored-world service: stable entity IDs, hierarchy queries, Transform/Camera/MeshRenderer inspection/editing, previewable atomic transactions, revision guards, persisted retry receipts and prior-snapshot recovery. [Protocol and limitations](WORLD_SERVICE.md).

- C++20 core library and native CLI, with bounded CMake/Ninja build presets.
- Machine-readable command discovery, request schemas, version information and errors.
- Native host inspection, plus optional Vulkan loader/device enumeration using pinned headers.
- A separate headless build with no downloaded dependencies or graphics requirement.
- Black-box CLI contract tests and local installation with license notices.
- Optional SDL3/NVRHI Vulkan window, bounded presentation, explicit GPU selection and final-frame BMP readback.
- DXC compilation of embedded HLSL vertex/pixel shaders to SPIR-V; no runtime shader-file dependency.
- Pinned workspace-local Linux-host LLVM-MinGW toolchain producing a native Windows executable.
- Isolated native-module lab: host-owned state, a versioned C ABI, staged replacement/migration, canonical checkpointing and machine-readable interactive commands. This is an extension/iteration experiment; the production `hot_reload` capability remains false.
- Native Windows launcher hosting CoreCLR, with collectible C# game assemblies, native entity buffers, staged updates/migration, checkpoint parity and unload/allocation diagnostics. This remains a separate development experiment, not the production C# gameplay SDK.
- Linux x64 CoreCLR/Native AOT shipping experiment using the same C# game, with independently verified full-state equality, cross-runtime checkpoint resume/migration, error handling and runtime/native-allocation diagnostics.

See the [build instructions](BUILD.md). The 0.0.33 Linux configurations pass all 32 optional-runtime and 27 authoring-only CTest suites. [Animation evidence](evidence/m2-animation-blending.json) records this checkpoint. The earlier 0.0.32 Linux qualification has passing results for 26 authoring-only and 31 optional-runtime CTest suites. Initial runs exposed one stale discovery-schema assertion in each configuration; it was updated from revision 23 to 24 and the affected suite rerun successfully. [Collision evidence](evidence/m2-mesh-collision.json) records that checkpoint. Earlier Windows qualification covers the native shared-session test, ten history cases and seven applicable CLI cases; unbuilt-editor/renderer tests are skipped in that configuration. Earlier bootstrap evidence also covers the Linux Vulkan-inspection variant. Three explicit Windows renderer failure tests cover a missing driver, an unavailable selected GPU and an unwritable capture path. These are bounded checks, not the planned game workload or agent-task qualification suite.

## Findings

The inspected host exposes 16 logical CPUs and about 7.4 GiB of RAM to WSL. Its Vulkan loader enumerates llvmpipe (a CPU software device), not the laptop's discrete GPU. Enumeration success therefore does not qualify hardware rendering. The strict hardware check exits with the documented unavailable result.

The cross-compiled Windows x64 executable runs on Windows through WSL interoperability, using Windows Vulkan drivers. Both the RTX 4070 Laptop GPU and AMD Radeon integrated GPU presented 12 frames and produced a verified 960×540 BMP. The automated image check observes approximately 24.7% triangle coverage and all three vertex colors. The NVIDIA image was also visually inspected. No NVRHI errors were reported. This is one laptop with two GPU vendors, not broad hardware qualification.

The bootstrap used a serialized FIFO loop and NVRHI validation. Later development adds bounded submission/retirement and qualification with the Khronos validation layer, including synchronization validation; see the current [render diagnostics](RENDER_DIAGNOSTICS.md). Resize and minimize/restore are supported. Device-loss recovery, representative game performance and broad hardware qualification remain unfinished. The bootstrap triangle and box captures do not establish those properties. A Windows-hosted MSVC engine build also remains unverified.

The [Windows rendering evidence](evidence/m0-windows-render.json) records binary/source hashes, GPU reports, capture checks and test output; [the captured frame](evidence/m0-windows-triangle.png) is available for inspection. The [earlier WSL evidence](evidence/m0-wsl-bootstrap.json) remains a historical record of the 0.0.1 bootstrap.

The [native-module lab](NATIVE_MODULE_LAB.md) preserves 1,000 entities across behavior changes and 100 reloads on Linux and native Windows. It verifies rejected ABI/migration replacements, failed compilation while old code keeps running, rollback of a partially written update, canonical checkpoint round trips, corruption rejection and a 32→40-byte entity layout migration. The [baseline evidence](evidence/m0-native-module.json) records 40 actual source-edit timings per platform and resident-memory samples. These are small C++ fixture results, not C# results or full-game iteration qualification; jobs, callbacks and GPU/audio resource retirement remain untested.

The [managed gameplay lab](MANAGED_GAMEPLAY_LAB.md) tests C# development inside a native C++ Windows host using SDK 10.0.204 and CoreCLR 10.0.11. Its 40 real source edits reached the first verified logical update at p95 **1.876 seconds**, including build, reload and protocol/interop overhead; diagnostic GC was measured separately. All 100 repeated reloads collected their retired contexts. An intentionally retained game object was detected, then successfully released. Native buffers reached zero bytes on shutdown. Checkpoint bytes match the C++ Windows/Linux fixture. [Recorded C# evidence](evidence/m0-managed-gameplay.json)

These results describe one small 1,000-entity development fixture, not a game performance target or a complete C# SDK. The measured hot loop allocated zero managed bytes, but staging/snapshots/JSON transport allocate outside that interval. The separate [Linux shipping experiment](MANAGED_SHIPPING_LAB.md) now passes full-state CoreCLR/Native AOT equality, save/resume and schema migration, malformed-input rejection and twenty process restarts per runtime. The native executable reports no JIT support. [Shipping evidence](evidence/m0-managed-shipping.json)

The integrated 0.0.35 native gameplay route qualifies bounded Linux/Windows fixtures and a relocated Windows Vulkan replay. Complex jobs, general event lifetimes, clean-machine production deployment and console C# support remain unqualified. Native AOT game libraries remain process-lived; see the [native gameplay contract](NATIVE_GAMEPLAY.md).

## Qualification boundaries

| Area | Current support and limits |
| --- | --- |
| Build/resource inventory | Linux and cross-compiled Windows executables tested. Workspace tools pinned. Representative whole-engine build/reload/resource measurements and Windows-hosted engine compilation are not qualified. |
| Vulkan rendering | Presentation and readback passed on NVIDIA/AMD Windows GPUs. Full API validation, device-loss recovery and representative game workloads are not qualified. |
| Gameplay-language iteration | C++ and C# CoreCLR Windows/Linux reload fixtures tested; Linux CoreCLR/Native AOT lab parity passes. C# runtime integration also passes on both OSes. Bounded Native AOT modules are tested on Windows and Linux; production workloads, clean-machine distribution and console C# deployment remain unqualified. |
| Shader compilation | Pinned DXC compiles embedded HLSL to SPIR-V. Representative shader workloads and incremental compilation performance are not qualified. |
| Upscaling/frame generation | Optional experimental FSR 3.1.4 Native AA and fixed-ratio reconstruction; quality/performance qualification remains open. No DLSS or frame generation. |
| Acoustics | Native direct-path/HRTF and dynamic-door fixtures pass, including C# use. Optional player output exists; reflections/pathing and production resource/listening qualification are incomplete. |

The initial world suite contains nine cases, with one Windows-interop skip: abrupt Windows process termination remains unqualified by that WSL harness. See [initial world evidence](evidence/m1-world-service.json) and [expanded scene evidence](evidence/m2-scene-capture.json). The authored document is a bounded JSON model. The separate EnTT/Jolt runtime provides fixed ticks and live render snapshots; custom scalar components and exact-schema persistent simulation saves are supported, while general migrations and broader content/shader reload remain unfinished. [Native project creation/export](PROJECTS.md) is implemented; bounded Native AOT gameplay deployment is supported, while general incremental packaging remains unfinished. Integrated C# supports compatible-field reload. Game UI and production audio scheduling remain incomplete.
