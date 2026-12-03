# Changelog

Version numbers identify source checkpoints. Feature qualification and packaged editor availability are recorded separately in [Implementation status](docs/IMPLEMENTATION_STATUS.md). During prototype development, APIs and file formats can change between checkpoints.

## 0.0.640

- [Room lighting](docs/DIFFUSE_BOUNCE.md) can follow the sun through the day using baked directional samples. Rooms without a solar track retain their authored lighting.
- Default [HUD labels and buttons](docs/GAME_UI.md) wrap whole words and split a word when it exceeds the available width.
- Failed [playtest checks](docs/GAME_VERIFICATION.md) can show the expected value or range alongside the observed result in the report and Creator.

## 0.0.639

- [Shoreline foam](docs/SHALLOW_WATER.md) can use a bounded cooked bed patch for local water depth. Foam leaves an emerged portion of that bed clear.
- The [shoreline audit](docs/SHALLOW_WATER.md) can compare fitted depths and opt-in visual foam segments with collision hits on cooked terrain.
- A [native goal label](docs/GAME_UI.md) can hide its earlier instruction when the objective completes.
- [Exported game checks](docs/GAME_VERIFICATION.md#check-logical-sound-feedback) can verify logical voice state at committed ticks. Discovery lists the allowed observation methods.
- [Placement review](docs/PLACEMENT_AUDIT.md) can compare cooked prop bearings with captured opaque depth while guarding against mixed scene and runtime revisions.

## 0.0.638

- A [goal label](docs/GAME_UI.md) can reveal an objective when the player aims at its collider within reach and presses Use. A nearer collider blocks the interaction.
- [Project configuration](docs/PROJECTS.md) accepts a saved input profile through the CLI or a configured agent connection. Clearing the selection restores the default bindings on the next launch.
- An [audio emitter](docs/AUDIO_EVENTS.md) can limit how many of its sounds play over one another. Excess repeats keep their gameplay handles, and admitted sounds can finish.
- [Particle sprites](docs/PARTICLES.md) can change tint over their lifetime. The [cooling embers example](examples/vfx/README.md) uses this to fade from hot highlights to a red glow.

## 0.0.637

- Agents can [inspect a live HUD control by its stable ID](docs/GAME_UI.md#authoritative-controls). Checks for an objective label or interaction prompt keep targeting the same control when other HUD elements are added.

## 0.0.636

- Agents can install `poima.interaction` in a gameplay project and retrieve the [pickup and handoff recipe](packages/interaction/README.md#build-a-pickup-and-handoff) through `poima_reference`. The Windows authoring package carries both the C# source and guide.

## 0.0.635

- Agents can request the [authoring schema for just a panel, label, or button](docs/CREATOR_GAMEPLAY.md). Each choice preserves its field constraints and transaction guards and fits in a grouped discovery response.

## 0.0.634

- Creators can [show a finish message on arrival](docs/CREATOR_GAMEPLAY.md#show-a-finish-message-when-the-player-reaches-the-pad) by placing a world-space goal box on a hidden UI label. The engine reveals it when a player reaches the box and saves its visibility.

## 0.0.633

- Agents can [compare opaque terrain depth with collision](docs/PLACEMENT_AUDIT.md#compare-actual-rendered-depth-with-collision) to measure how far a displaced surface sits above or below its collider.

## 0.0.632

- The Windows authoring package includes the [daily destinations recipe](packages/ai/DAILY_DESTINATIONS.md) alongside the AI sources, so the guide can be opened locally from the package README.

## 0.0.631

- The optional [AI package](packages/ai/DAILY_DESTINATIONS.md) can assign daily activity windows to destination entities. In the [Night Market example](examples/routine-yard/market/README.md), a vendor walks to a stall, keeps it open across midnight, and closes it before heading home.

## 0.0.630

- The [Knight stop recipe](examples/locomotion-yard/README.md#keep-more-outgoing-stride-during-the-stop) can preserve part of the outgoing stride during a walk-to-idle blend. The guide compares landing position, sole travel and contact timing at two walking speeds.

## 0.0.629

- The [Creator gameplay guide](docs/CREATOR_GAMEPLAY.md#add-a-jump-and-finish-course-without-a-compiler) includes a precompiled starter recipe for a jump barrier, finish gate and landing pad, with checks an agent can run on the exported game.

## 0.0.628

- Billboard emitters can [apply linear drag to spray, smoke and mist](docs/PARTICLES.md#slow-spray-and-mist-after-birth). The setting damps live particles in local or world space and survives a save and restart.

## 0.0.627

- The optional AI package lists the [navigation follower guide](packages/ai/NAVIGATION_FOLLOWER.md) under the agent reference ID `ai-navigation-follower`. The Windows package includes the guide alongside the gameplay source.

## 0.0.626

- The optional [navigation follower](packages/ai/NAVIGATION_FOLLOWER.md) lets C# gameplay keep its place along a Detour route. Flood Navigation uses it to redirect a moving courier and resume the new route from a saved game.

## 0.0.625

- [Audio stem review](docs/AUDIO.md#review-stems-across-a-moving-listener-transition) measures individual cues in selected replay windows. It reports left and right levels separately and measures how closely the stems reconstruct the full mix.

## 0.0.624

- Agents can request a compact hand-motion report with `--summary-only`. It checks every selected tick and returns the first violation, joint peaks and counts. [Hand motion review](examples/hand-grip/README.md#review-wrist-and-finger-limits-against-neutral)

## 0.0.623

- The [hand limit reviewer](examples/hand-grip/README.md#review-wrist-and-finger-limits-against-neutral) can step a playing rig and identify the first offending joint and tick, including violations between two acceptable poses.

## 0.0.622

- The Windows authoring package includes [the hand joint reviewer](docs/WINDOWS_HAND_AUTHORING.md). Use `poima-hand.cmd review` to run a profile against an authored world.

## 0.0.621

- Agents can [check an imported wrist and individual finger joints against a neutral pose](examples/hand-grip/README.md#review-wrist-and-finger-limits-against-neutral). The report identifies which authored rotation limits the pose exceeds and gives the angular correction for each joint.

## 0.0.620

- The Flood Crossing courier follows the dry navigation route to its original destination even when the authored ford has extra waypoints. [Native route checks](docs/evidence/m2-flood-crossing.md)

## 0.0.619

- After a failed playtest, Creator offers to play the earlier verified revision directly from the results. It rechecks the selected revision, manifest and build hash before launch. [Recovery workflow](docs/WINDOWS_PREVIEW.md)

## 0.0.618

- The [Flood Crossing example](examples/filling-habitat/README.md) now guides a courier along navigation paths, samples water depth between corners, and takes a dry detour when the ford floods.

## 0.0.617

- Agents can preview and apply [layered VFX recipes](packages/vfx/README.md) in an open authoring session. Other clients can keep editing, and stale changes receive a revision conflict.

## 0.0.616

- Agents can [revise an existing layered particle effect](packages/vfx/README.md#revise-a-placed-effect) in one guarded edit. The layers keep their existing scene IDs and placement.

## 0.0.615

- A Python replay can [profile selected camera captures](docs/PROFILER.md#profile-a-camera-take) while preserving the authored camera and tick. It can save per-pass GPU traces and retain a partial trace when a capture fails.

## 0.0.614

- [Fingertip probes](examples/hand-grip/README.md#probe-a-fingertip-against-a-planar-handle) select a connected patch from imported skin weights and measure where its samples touch or cross a finite handle face. Windows authoring packages expose the probe through `poima-hand.cmd probe`.

## 0.0.613

- The optional AI package now lists [water-crossing guidance](packages/ai/WATER_CROSSING.md) under the MCP reference ID `ai-water-crossing`. Windows authoring packages include the same guide beside the C# helper.

## 0.0.612

- [Hand pose authoring](docs/WINDOWS_HAND_AUTHORING.md) can turn a measured pose into a new clip and adjust selected finger joints in their local axes. The authoring command rechecks the review against the target model before cooking.

## 0.0.611

- Windows Creator packaging includes [poima-hand.cmd](docs/WINDOWS_HAND_AUTHORING.md) for measuring imported fingers, staging a grip and fitting contact pads with bundled Python.

## 0.0.610

- [Flood Crossing](packages/ai/WATER_CROSSING.md) samples water along a route so a courier can detect deep water between shallow banks. Separate closing and reopening depths keep a route choice stable as water recedes.

## 0.0.609

- After brief approval, the Windows Creator shows which gameplay work is available with the installed tools and where to enable C# builds. Opening and closing setup preserves the brief and pending request. [Windows trial](docs/evidence/m2-creator-approved-brief-build-tools.md)

## 0.0.608

- Agents can [measure an imported hand pose](examples/hand-grip/README.md#measure-a-named-imported-hand-pose) relative to each wrist, compare two poses and identify missing or misassigned finger joints before authoring a grip.

## 0.0.607

- Agents can [install built-in gameplay sources](docs/evidence/m2-windows-602-precompiled-source-mcp.md) into an open project through MCP before setting up a C# compiler. The installer verifies the package digest, project digest and world revision before writing.

## 0.0.606

- The [Pickup Station](examples/authored-pickup/README.md) handle has four solid amber pads so its position is visible during approach and carry. The verifier checks that each pad follows its authored contact surface.

## 0.0.605

- [Room ambience](docs/AUDIO_EVENTS.md) can crossfade between indoor and outdoor loops as the listener crosses a room boundary. Both loops keep their place through the transition.

## 0.0.604

- [Spillway spray diagnostics](docs/WINDOWS_VFX.md) show how much water passed a port and how many particles each layer emitted, capped or dropped on the sampled tick.

## 0.0.603

- [Pickup Station](examples/authored-pickup/README.md#tune-the-authored-contact-timing) eases the wrist into pickup and placement. The original timing is available for comparison, and the verifier reads the timing from each exported game.

## 0.0.602

- When the Preview channel has no downloadable engine, the [Windows launcher](docs/WINDOWS_LAUNCHER.md) offers the waitlist and reveals the option to install a supplied ZIP. An offline service and an empty Stable channel each have their own message.

## 0.0.601

- In [Flood Crossing](docs/evidence/m2-flood-crossing.md), a courier samples the ford before crossing. When rising water covers the low route, it takes the raised bank and resumes the detour after a save.

## 0.0.600

- [Pickup Station](examples/authored-pickup/README.md) can replay a retained Windows export with a selected engine and check that its contents stay intact. [Filling Habitat](examples/filling-habitat/README.md) also accepts a Native AOT descriptor for testing compiled water reads.

## 0.0.599

- The [GPU comparison report](docs/PROFILER.md#compare-moving-capture-arms) pairs timings at matching camera poses and ticks, separates warmup and dropped samples, and flags unusually slow repeats.

## 0.0.598

- If the Windows preview cannot start Vulkan, Creator can run the saved gameplay checks and show their results. [First-play recovery](docs/evidence/m2-creator-first-play-headless.md)

## 0.0.597

- [Capsule sweeps](docs/CAPSULE_QUERIES.md) skip farther contacts once they find a closer surface. Fish steering now clears the original dense cove boulder while preserving the source triangle of the nearest hit.

## 0.0.596

- The [Pickup Station](examples/authored-pickup/README.md) shows how compiled C# gameplay can pick up and place a prop, cancel a reach, and resume the interaction from a saved game.

## 0.0.595

- Creator can show the configuration for connecting a standalone Codex, Claude Code or Antigravity client to the open project. [Windows connection checks](docs/evidence/m2-creator-standalone-agent.md)

## 0.0.594

- C# gameplay can sample the committed water surface, floor, submersion and available current at a world position during a fixed tick. [Filling Habitat](examples/filling-habitat/README.md) follows a rising basin and checks when a reservoir transfer becomes visible to gameplay.

## 0.0.593

- Shadow maps can reuse depth from skinned characters when their joint poses and the other shadow inputs stay fixed. A change to the pose refreshes the affected maps. [Shadow cache qualification](docs/SHADOWS.md#skinned-shadow-cache-qualification)

## 0.0.592

- [Underwater School](examples/underwater-school/README.md#optional-animated-swimmers) accepts an imported skinned fish with a swim clip. Each fish follows its steered body and keeps its animation phase across checkpoint restores.

## 0.0.591

- Audio emitters can fade in as the listener goes underwater. Author the onset and full-volume depths to introduce a submerged ambience while its loop continues playing. [Audio events](docs/AUDIO_EVENTS.md)

## 0.0.590

- The optional AI package provides school steering for two to eight swimmers. In [Underwater School](examples/underwater-school/README.md), five swimmers turn together at basin walls and maintain separation through a saved turn.

## 0.0.589

- The [authored pickup example](examples/hand-grip/README.md#pick-up-a-placed-prop-with-an-authored-clip) transfers a placed prop to an animated hand at contact and returns it to its rest anchor. The example includes a cancelled reach and checkpoint recovery.

## 0.0.588

- The offline room-lighting baker samples textures on opaque boxes. Use `--box-wetness` to bake diffuse bounce at a specific surface film, such as rain-darkened paving outside a doorway.

## 0.0.587

- Windows Creator remembers the provider and executable from your last successful connection. Reopen a project and select **Connect** to use them again.

## 0.0.586

- In a reopened Creator project, **Use approved brief** prepares the saved game brief for the selected agent. You can review the request before sending it.

## 0.0.585

- The optional AI package lets pedestrians yield to a moving obstacle at an authored crossing. In [Cart Crossing](examples/cart-crossing/README.md), three pedestrians wait through a cart’s stop and continue to their original destinations when it clears.

## 0.0.584

- The source package catalog links the AI and weather packages to their agent-readable API guides. An agent can follow the guide IDs directly from the package listing.

## 0.0.583

- Agents can read individual sections of the AI, behavior tree, weather and navigation guides through `poima_reference`. Each guide exposes a heading index and paginated text.

## 0.0.582

- Agents can install `poima.ai` and `poima.weather` directly into a project through the existing source-package tool. A repeated install recognizes identical files, and a conflicting install preserves the project’s edits.

## 0.0.581

- [Traversal Yard](examples/traversal-yard/README.md#enable-live-swing-clearance) can adjust the courier’s swinging foot during play using collision rays and a guide pose. Saving mid-step preserves the active correction.

## 0.0.580

- Creator opens connection settings and offers setup when the selected Codex, Claude Code or Antigravity executable is missing.
- The Windows authoring package includes optional [AI and weather gameplay sources](docs/CREATOR_GAMEPLAY.md#use-the-optional-ai-and-weather-sources) and offline navigation and weather guides.

## 0.0.579

- The [room irradiance baker](docs/WINDOWS_ROOM_IRRADIANCE.md) samples color, emission and metallic textures on static opaque meshes. Use `--mesh-occluder` for walls that should block bake rays without contributing light.

## 0.0.578

- Authored foliage can [respond to the same committed wind](docs/FOLIAGE_SCATTER.md#bend-with-committed-weather-wind) as world-space particles. Set the response and maximum bend per mesh, then inspect the wind vector and tip displacement at a simulation tick.

## 0.0.577

- The optional AI package can choose compatible velocities for two to four pedestrians sharing a walking surface with axis-aligned wall boundaries. [Village Lanes](examples/village-lanes/README.md) demonstrates three actors passing through doorways.
- [Traversal Yard](examples/traversal-yard/README.md#fit-a-sampled-swing-clearance-correction) includes an offline authoring experiment that fits a bounded ankle lift where the swinging boot intersects a stair tread.

## 0.0.576

- Static opaque, untextured imported meshes can reflect or block light in the [room irradiance baker](docs/WINDOWS_ROOM_IRRADIANCE.md). Select an entity with `--mesh`.
- The [GPU pass ranking tool](docs/PROFILER.md) ranks non-overlapping GPU work from a completed capture and reports how many submissions contained each pass.

## 0.0.575

- The [room irradiance baker](docs/WINDOWS_ROOM_IRRADIANCE.md) accepts static spotlights. Their direction, inner and outer cone angles, intensity and range determine how much light reaches nearby surfaces.

## 0.0.574

- Creator can [restore an earlier verified revision as a new project](docs/WINDOWS_PREVIEW.md) directly from failed playtest results.
- [Avoidance Plaza](examples/avoidance-plaza/README.md) demonstrates two pedestrians steering around one another on a shared open floor.
- Underwater views preserve a fully reflected surface when the original sightline would cross air and enter water again.
- The Windows Native AOT publisher accepts gameplay that requires committed weather wind. Windows release packaging reads pinned native files directly into the ZIP to reduce temporary disk usage.

## 0.0.573

- [Underwater reflections](docs/SHALLOW_WATER.md) follow sloped seabeds more reliably when viewed from below the surface, using the existing screen-space tracing budget.
- The Windows Creator package includes [room irradiance baking](docs/WINDOWS_ROOM_IRRADIANCE.md), bundled Python, and a two-zone example for offline use.

## 0.0.572

- Deferred lighting preserves shadow precision on distant ridges. The [room irradiance baker](docs/DIFFUSE_BOUNCE.md) can place probes inside up to four authored zones and bake them in one edit.
- [Particle emitters](docs/PARTICLES.md) can respond to committed environmental wind. [Footstep audio](docs/FOOT_PLANTING.md) can play a surface-specific cue when an animated foot lifts from its support.
- [Village Crossing](examples/village-crossing/README.md) remembers completed greetings across saves. [Traversal Yard](examples/traversal-yard/README.md) supports an authored run entry for an imported courier crossing a low step.
- New project instructions link agents to starter verification through the installed Windows tools.

## 0.0.571

- After saving a verified game, **Show ZIP in Explorer** selects the archive. Creator explains when a previously saved ZIP has moved.
- C# preview now explains when Windows cannot monitor the project's source folder or loses change notifications during a build.

## 0.0.570

- New starter projects include editable gameplay checks for landing, forward movement and jumping. Both the CLI and Windows Home use the same native project template.
- Agents can reopen a project or worker draft to finish connecting water-driven spray and audio to an outlet. Playback and export check that each outlet exists.

## 0.0.569

- In [Doorway Crossing](examples/doorway-crossing/README.md), an NPC stops for a visitor blocking its route, keeps its turn through the passage, and resumes when the path clears.
- On [Home](docs/WINDOWS_PREVIEW.md), you can choose **Edit scenes in the full editor** before creating a project. Creator remains the default.
- Windows Native AOT publishing from a source distribution uses separate build intermediates so a previous Linux gameplay build can coexist in the same checkout.

## 0.0.568

- Creator can [play a kept C# build](docs/WINDOWS_PREVIEW.md#build-c-gameplay) in its own window while a newer edit is broken. Closing the player returns to the original project with that edit intact.
- The WSL Windows release builder can launch its pinned Python sample publisher from an ext4 working folder.

## 0.0.567

- [Aquatic foliage](docs/FOLIAGE_SCATTER.md) bends with local water velocity. Each plant can sample the current at an authored height and limit its tip displacement.
- In [Doorway Crossing](examples/doorway-crossing/README.md), two scheduled NPCs take turns through a single-lane passage and remember whose turn it is across a save.
- The stride planner can roll a held foot around its heel or toe before returning to the source animation. A [camera framing tool](docs/playbooks/character-motion.md#review-player-camera-framing-from-sampled-vertices) reports which sampled hand or prop vertices leave the player’s view during an action.

## 0.0.566

- Windows authoring packages include [Spillway spray](docs/WINDOWS_VFX.md#add-spillway-spray-to-a-water-port). The installed command prepares the sample texture and checks the chosen water port before applying either layer.

## 0.0.565

- Agents can [attach layered spray to a water outlet](examples/vfx/README.md#spillway-landing-spray). The authoring tool checks that the outlet exists. Droplets and mist follow its discharge and clear as their lifetimes expire.

## 0.0.564

- The [Village Crossing example](examples/village-crossing/README.md) lets two NPCs interrupt their daily routes for a greeting and resume according to their current schedules.
- Creator hides the tested C# preview actions when it observes a source edit. Restoring the exact tested source makes those actions available again.

## 0.0.563

- Creator shows which C# preview it built and whether that preview passed its playtest after editing a recovered project.

## 0.0.562

- Creators can [approve their own game brief](docs/GAME_BRIEF.md) before connecting Codex, Claude Code or Antigravity. Approval saves the brief for the first build request.
- Authoring-enabled Windows packages include the [VFX recipe tool and Beacon pulse sample](docs/WINDOWS_VFX.md). Agents can preview and apply a layered effect with the bundled Python interpreter.

## 0.0.561

- A cloud layer can [obscure opaque terrain](docs/VOLUMETRIC_CLOUDS.md#reproduce-cloud-overlap-with-an-opaque-ridge) when it sits between the camera and the ground. Authors can opt into depth composition for single-sample views.

## 0.0.560

- Snow deformation can use two workers when a stamp crosses a tile seam. Collision and visible geometry commit together after both tiles finish. [Timing and replay checks](docs/JOBS.md#snow-seam-timing)

## 0.0.559

- Windows Home opens a starter project directly when the .NET SDK is missing. Gameplay tool setup is available from Home or the project when the creator needs it.

## 0.0.558

- Creator can [keep a tested starter C# preview](docs/WINDOWS_PREVIEW.md#build-c-gameplay) and reopen it as an editable copy, including the gameplay assembly that passed the playtest.

## 0.0.557

- A [layered VFX recipe](packages/vfx/README.md) can place or spawn several emitters together. Its flash can follow a moving source while sparks and mist continue through the world.

## 0.0.556

- Agents with Windows shell access can [edit, build and playtest starter C# gameplay](docs/AGENT_CLIENTS.md#build-and-playtest-starter-c-from-a-windows-shell) from the project directory. A failed compile preserves the last prepared assembly.

## 0.0.555

- Sound designers can set dry and wet gain on a [continuous ambience emitter](docs/AUDIO_EVENTS.md#mix-continuous-ambience-with-rain). Rain changes the mix without retriggering the loop.

## 0.0.554

- The [grip authoring recipe](examples/hand-grip/README.md#author-an-opening-track-for-a-moving-handoff) can bake a timed opening clip alongside a fitted closed grip. A moving-prop example exercises the approach, interruption, attachment and release.

## 0.0.553

- A named input can [pause and resume continuous spray](docs/PARTICLES.md#switch-a-continuous-spray-during-play). Live particles continue moving, and loading a save restores the emitter’s fractional progress toward its next birth.

## 0.0.552

- Creators with the full Windows C++ toolchain can opt into starter C# playtesting while retaining their Native AOT publishing workflow.
- The [Water Carry verifier](examples/water-carry/README.md#native-aot) can drive the Windows Vulkan player and check the visible trough before and after a pour.

## 0.0.551

- Windows Creator can [export a tested C# starter](docs/WINDOWS_PREVIEW.md#build-c-gameplay) for someone else to play. The recipient runs `Play.cmd` with the x64 .NET 10 runtime and a compatible Vulkan driver. Creator checks that the saved game, source and input bindings still match the tested preview before exporting.

## 0.0.550

- The [stride authoring tool](examples/locomotion-yard/README.md#plan-a-short-guarded-stride) plans swing, landing, and release over a sequence of sampled poses. It checks joint motion and support from the opposite foot before returning commands for native playback.

## 0.0.549

- Room authors can set a [listener fade distance](docs/AUDIO.md#give-a-room-a-reverberant-tail) so reverb changes gradually as a player crosses a doorway. Overlapping rooms blend in priority order.

## 0.0.548

- Animation authors can [check a proposed foot placement](examples/locomotion-yard/README.md#fit-a-manual-sole-placement) against the support surface and the leg’s range of motion. When none of the proposed placements fits, the tool reports why each failed.
- A regression check now compares the native service catalog, runtime discovery and Native AOT publisher across 44 named gameplay contracts.

## 0.0.547

- The [grip fitter](examples/hand-grip/README.md#fit-pads-with-shared-hinge-weights) can fit fingertip pads whose vertices move with both finger hinges.
- The [Water Carry launcher](examples/water-carry/README.md) accepts a published native game. Linux Native AOT qualification covers filling, pouring, save continuation and failed-tick recovery.

## 0.0.546

- The Native AOT publisher accepts games that declare the reservoir exchange service. The Windows Creator [regression scenario](docs/DESKTOP_EDITOR.md) also exercises headless and visible playback of the same edited game.

## 0.0.545

- Compiled gameplay can transfer water between finite reservoirs. In [Water Carry](examples/water-carry/README.md), a player fills a vessel, saves during the trip and pours into a trough that accepts only the volume it can hold.

## 0.0.544

- Agents can [fit a grip clip](examples/hand-grip/README.md#fit-an-imported-planar-grip) to an imported handle by selecting contact faces and specifying finger joint limits. The command returns fitted angles and predicted gaps for review.

## 0.0.543

- The renderer now plans direct shadow batches once per caster roster. [Shadow planning measurements](docs/DRAW_INSTANCING.md#shadow-planning-cost)

## 0.0.542

- Codex can playtest a prepared C# starter in Windows Creator, send movement and Use inputs, and compare observed positions and gameplay values while the creator continues working. [C# preview workflow](docs/WINDOWS_PREVIEW.md#build-c-gameplay)

## 0.0.541

- The [hand contact experiment](docs/evidence/hand-contact-fit.md) shows how to refit a four-digit grip when finger lengths or planar handle faces change. It measures fingertip gaps and penetration on points held out of the fit, including after an interrupted grip.

## 0.0.540

- In a Windows Creator workspace with the .NET SDK, creators can let Codex edit the starter C# file and prepare a preview from chat. Play checks the source and project against the build receipt. Competing writes preserve the winning edit, and interrupted writes can recover the original file. [C# preview workflow](docs/WINDOWS_PREVIEW.md#build-c-gameplay)

## 0.0.539

- The [Courtyard lighting example](docs/DIFFUSE_BOUNCE.md#compare-a-bake-in-the-courtyard) shows how to tune offline sampling and localize indirect light in a covered walkway. Two fixed cameras reveal what happens to the lit wall and the shadow behind the neighboring column.

## 0.0.538

- Creator detects external changes to the starter gameplay source during a manual C# build. A stale build stops before Play, and a fresh build picks up the saved edit. [C# previews](docs/WINDOWS_PREVIEW.md#build-c-gameplay)
- The [hillside rock sample](examples/terrain-contact-yard/README.md) shows how to measure and correct a floating prop, with matched before-and-after captures and a seated reference rock.

## 0.0.537

- The offline room lighting baker accepts a sampling budget per face. Increasing it can resolve a narrow source of indirect light that the default bake undersamples. [Bake room irradiance](docs/DIFFUSE_BOUNCE.md)

## 0.0.536

- Windows Creator can build and play edits to a starter game with the x64 .NET 10 SDK. Compiler errors appear in the workspace, and the saved project remains playable after a failed build. [Preview C# gameplay](docs/WINDOWS_PREVIEW.md#build-c-gameplay)

## 0.0.535

- Native gameplay service dispatch now compiles each shared prefix once. On the Linux development laptop, GCC 16.2 compiled the affected engine translation unit in 22 seconds, down from 18 minutes 16 seconds at the same Release settings. [Native gameplay checks](docs/NATIVE_GAMEPLAY.md)

## 0.0.534

- Agents can inspect how a dense rock sits on terrain. The review distributes up to 32 probes across the base and reports the largest gap in coverage alongside the measured ground contacts. [Terrain contact review](docs/GROUND_PLACEMENTS.md)

## 0.0.533

- WAV imports can crossfade the end of an ambience recording into its beginning to smooth the repeat. Authors choose the overlap in frames and can reuse the cooked clip through existing playback and save paths. [Audio import](docs/AUDIO.md)

## 0.0.532

- Agents can fit uneven rocks to sloped terrain using contact points sampled from a cooked mesh. Each proposed height adjustment can be reviewed and applied separately. [Ground placement](docs/GROUND_PLACEMENTS.md)

## 0.0.531

- NPCs can follow a repeating daily schedule with temporary assignments. In Routine Yard the keeper walks home at closing time, responds to a call to the gate, and resumes the activity due when released. Saving and reopening the game preserves an interrupted routine. [Routine Yard](examples/routine-yard/README.md)

## 0.0.530

- The first-person lantern example anchors the forearm to the arm driver. Flexing the wrist now moves the hand without pulling the opposite end of the forearm out of place. [Grip rig and placement checks](examples/hand-grip/README.md)

## 0.0.529

- The locomotion yard includes an optional walk-to-idle recipe for the Knight. It holds the outgoing walk clock for one tick and supports resuming movement mid-transition. The example includes measured foot trajectories and landing offsets at two walk speeds. [Locomotion yard](examples/locomotion-yard/README.md)

## 0.0.528

- The profiler can identify the cooked model, primitive and level of detail responsible for an immutable geometry upload. It reports copied bytes by buffer and records the wait once for the batch. [Geometry upload profiling](docs/PROFILER.md)
- When an export points at the Windows Creator installation folder, the CLI shows the bundled runtime directory to pass on the next attempt. [Windows export instructions](docs/PROJECTS.md#install-a-runtime-and-export)

## 0.0.527

- Agents can derive terrain contact points from a rigid prop’s flat base, including meshes with an offset origin. The grounding tool reports how far to raise or lower each selected prop and preserves intentional clearance within the supplied tolerance. [Terrain contact planning](docs/GROUND_PLACEMENTS.md)

## 0.0.526

- Agents can review joint rotation across simulation ticks. The report flags large turns, recognizes angle wraparound, and shows when sparse samples leave multiple possible turns. [Joint pose checks](docs/JOINT_POSE_CHECKS.md)

## 0.0.525

- Build History can save any retained, verified game as a ZIP. Selecting an earlier build leaves the current project and latest verified build in place. [Build recovery and sharing](docs/PROJECT_RECOVERY.md)

## 0.0.524

- Terrain and rigid meshes keep their surface relief when a separate group of geometry exceeds the tessellation budget. The renderer keeps touching surfaces together and uses the same decision for their shadows. [Displacement budget and limits](docs/MATERIAL_DISPLACEMENT.md)

## 0.0.523

- Creators can draw an arrow on a reference image, preview what the agent will receive, and restore the original attachment. [Creator reference images](docs/DESKTOP_EDITOR.md)
- Windows asset name searches read each label through one checked file handle. A sparse search across 4,096 entries took 719 ms in the matched warm test, down from 1,387 ms. [Test conditions and results](docs/evidence/m2-asset-catalog-fresh-ntfs.md)

## 0.0.522

- A looping audio emitter can follow wind motion from one to four nearby plants. Agents can inspect each plant’s speed and the gain applied to the existing voice. [Foliage rustle](docs/AUDIO_EVENTS.md#drive-a-continuous-rustle-from-local-wind)
- Grip review can group surface samples by finger or palm region and report contact, gaps and penetration through a movement. [Contact patches](docs/SURFACE_MEASUREMENTS.md#classify-a-sampled-contact-patch)

## 0.0.521

- The Vulkan renderer groups repeated opaque shadow casters that share geometry and visibility. The profiler reports shadow commands and extra instance-upload bytes. [Shadow measurements](docs/evidence/m2-shadow-instance-groups.md)

## 0.0.520

- Creators and agents can search imported assets by display name and select a matching asset for the chat draft. Search results use the same cooked IDs as placement and verification. [Catalog search](docs/ASSETS.md#browse-cooked-assets)
- Windows Creator identifies a missing system Vulkan loader when opening a project and offers graphics driver recovery instructions.

## 0.0.519

- Windows Creator projects opened without gameplay build tools can write playtest checks, verify standalone builds and keep passing versions for Play. Reopening with the tools installed enables compiled C# gameplay for the same project. [Windows Creator workflow](docs/WINDOWS_PREVIEW.md)

## 0.0.518

- Viewed from underwater, the surface can reflect submerged objects visible to the camera. Water profiles can enable this on individual regions. [Underwater reflections](docs/SHALLOW_WATER.md#reflect-visible-underwater-geometry-at-a-total-internal-reflection-exit)

## 0.0.517

- Developer Vulkan builds can report where a camera ray enters or leaves water and how far it travels underwater at selected pixels. [Water ray capture](docs/RENDER_DIAGNOSTICS.md#opt-in-gpu-water-rays)

## 0.0.516

- Audio emitters can turn down a named bus during playback. Overlapping dialogue can lower ambience together, and agents can inspect the active voices and applied gain. [Dialogue ducking](docs/AUDIO_EVENTS.md#dialogue-ducking)

## 0.0.515

- The Windows Creator preview packager includes the replay reducer and its Python interpreter, so agents can investigate a failed game check from an installed workspace. [Installed replay workflow](docs/GAME_VERIFICATION.md#reduce-a-failed-check-for-replay)

## 0.0.514

- C# gameplay can require a hand to approach an item from the correct side before picking it up and inspect why an attempt failed. [Pickup behavior and compatibility](docs/evidence/m2-compiled-oriented-pickup.md)

## 0.0.513

- Diagnose a failed game check by replaying the exact build and removing inputs that have no effect on the observed failure. [Replay reduction](docs/GAME_VERIFICATION.md#reduce-a-failed-check-for-replay)

## 0.0.512

- Water views with one continuous wet span apply air fog only to dry segments. Underwater surfaces retain their authored extinction and scattering. [Water optics](docs/SHALLOW_WATER.md#separate-air-and-water-along-the-view-ray)

## 0.0.511

- Opening a doorway now changes the audible room reverberation at the committed simulation tick, even when an audio block spans the transition. [Audio timing](docs/evidence/m2-audio-room-committed-boundary.md)

## 0.0.510

- The Vulkan renderer can reuse a device-specific pipeline cache between runs. An optional trace records the time spent creating each graphics or compute pipeline and the cache feedback reported by the driver. [Renderer diagnostics](docs/RENDER_DIAGNOSTICS.md#opt-in-vulkan-pipeline-cache)

## 0.0.509

- A pickup or handoff can now require a finger pad to approach the intended side of a handle. Direct attachment requests can also check the angle between the two surfaces. [Contact controls](docs/ITEM_ATTACHMENTS.md#require-contact-at-sampled-points)

## 0.0.508

- Creator Home remembers recently opened projects outside the default folder and shows the selected project’s path before you open it. [Desktop guide](docs/DESKTOP_EDITOR.md#build-and-launch)

## 0.0.507

- Particle collisions can leave timed marks that follow the surface they hit. An emitter can choose a mark by surface material and trigger a burst from the same impact. [Particle effects](docs/PARTICLES.md#place-a-timed-mark-from-the-same-impact)

## 0.0.506

- Use a read-only Claude interview to refine the game brief. Approval opens a
  new authoring conversation with the agreed text. [Game brief](docs/GAME_BRIEF.md)
- Reopen a verified combined game from an earlier round of worker agents.
  [Project workers](docs/PROJECT_RECOVERY.md)

## 0.0.505

- Start a fresh Creator project with a read-only Codex interview, approve
  the brief or choose direct authoring. Revisit an approved brief and check
  which version a build included. [Creator interviews](docs/GAME_BRIEF.md)
- Review and resend reference images after an interrupted agent connection.
- Measure finger and palm contact gaps and sliding across a grip animation.
  [Surface measurements](docs/SURFACE_MEASUREMENTS.md)

## 0.0.504

- Keep a cinematic camera moving through intermediate poses with the optional
  fly-through mode. [Camera paths](packages/camera/README.md)
- Speed up asset and export hashing with CPU-selected SHA-256 acceleration and
  a portable fallback. [Export measurements](docs/evidence/m2-sha256-export.md)

## 0.0.503

- Bake one-bounce diffuse irradiance from opaque boxes and point lights.
  Keep off-camera illumination in authored rooms and shade receivers from
  the baked directional response. [Bake room irradiance](docs/DIFFUSE_BOUNCE.md#bake-a-room-for-off-camera-diffuse-illumination)

## 0.0.502

- Let newly detached spray and other world-space particles inherit a fraction
  of their emitter's motion. Inspect the launch velocity and its inherited
  contribution. [Author moving spray](docs/PARTICLES.md#carry-motion-into-detached-spray)

## 0.0.501

- Install the optional cinematic camera package into a creator project. Author
  a shot with timed local poses, preview any tick, and replay it from the same
  camera anchor. [Cinematic camera paths](packages/camera/README.md)

## 0.0.500

- Play a surface-specific sound when a character plants a foot. Agents can
  inspect the support, take, and gain for each footfall and trace a silent
  contact to its cause. [Author footstep audio](docs/FOOT_PLANTING.md#play-audio-from-a-plant-acquisition)

## 0.0.499

- Fit opt-in rock, log and other broad scatter footprints to triangulated
  terrain. Inspect signed contact gaps and skip unsuitable cells.
  [Fit broad props to terrain](docs/FOLIAGE_SCATTER.md#fit-broad-props-to-terrain)

## 0.0.498

- Discover and install the optional Poima Animation C# source from the
  installed engine. A guarded retry preserves project edits.
  [Install built-in gameplay source](docs/CREATOR_GAMEPLAY.md#install-built-in-gameplay-source)

## 0.0.497

- Carry grip velocity through an interrupted grasp or release in compiled
  C# gameplay. [Author an interruptible grip](examples/hand-grip/README.md)
- Diagnose a failed interaction by checking the first collider hit, the
  game's reach and its expected state change. [Verify gameplay](docs/GAME_VERIFICATION.md)

## 0.0.496

- Inspect up to 64 cooked animation channels per request. The hand-grip
  recipe uses these pages to identify finger tracks before authoring a pose.
  [Read cooked channel membership](docs/ANIMATION_ASSETS.md#read-cooked-channel-membership)

## 0.0.495

- Add opt-in clear-atmosphere reflections on optical water. Use the current
  sky radiance in reflected directions with Fresnel and roughness filtering.
  [Reflect the changing clear sky](docs/SHALLOW_WATER.md#reflect-the-changing-clear-sky)

## 0.0.494

- Author fixed-tick, world-space ribbon trails on moving scene entities and
  attachments. Preserve strip breaks and detached histories through saves.
  Present textured, tapered strips through the Vulkan sprite pass.
  [Author a moving beacon trail](docs/PARTICLES.md#draw-a-moving-beacons-ribbon)

## 0.0.493

- Report when a verified exported game requires BC7 material images. The
  optional field matches the cooked-content requirement reported by project
  inspection. [Inspect an exported game](docs/PROJECTS.md#publication-and-immutability)

## 0.0.492

- Preserve opt-in rigid glTF and FBX vertex colors through cooking and
  source-free export. Apply glTF colors to base color and masked camera and
  shadow coverage. Retain FBX colors as authored data.
  [Preserve rigid vertex colors](docs/ASSETS.md#preserve-rigid-vertex-colors)

## 0.0.491

- Cook opaque PNG and JPEG base-color textures as opt-in standalone BC7 sRGB
  images up to 4096×4096. Validate material bindings before committing and
  preserve the cooked mip payload through source-free export.
  [Compressed opaque base color](docs/MATERIAL_AUTHORING.md#opt-in-to-compressed-opaque-base-color)

## 0.0.490

- Reuse prepared acoustic geometry in timed audio streams while evaluating
  each committed listener and emitter pose. Rebuild the scene when acoustic
  geometry changes. [Native audio](docs/AUDIO.md)
- Report aerial table and final media composite GPU intervals separately in
  ordinary profiler captures. [World media timing](docs/PROFILER.md#world-media-timing)
- Select, preview, and clear a rectangular region from an attached Creator
  image before sending it. [Creator attachments](docs/DESKTOP_EDITOR.md)
- Show the selected retained build and revision during Creator recovery and
  let new playtest results replace the restore notice.
  [Windows recovery evidence](docs/evidence/m2-windows-creator-recovery-build-identity.md)

## 0.0.489

- Reconstruct an opt-in continuous fitted surface across connected wet cells.
  Retain closed gates, raised sills, stage drops and terrain-clipped dry banks.
  [Connect fitted water surfaces](docs/SHALLOW_WATER.md#connect-fitted-water-surfaces)
- Style transported foam with spatial patches and a depth fade while retaining
  its committed coverage and water lighting.
  [Style transported foam](docs/SHALLOW_WATER.md#style-transported-foam)
- Initialize default native scene objects with an identity transform and zero
  preview albedo.

## 0.0.488

- Add opt-in spotlight illumination and shadows for small particle sprites.
  Templates remap local light references when they spawn. Detached particles
  return to their authored tint.
  [Particle spotlight authoring](docs/PARTICLES.md#light-a-small-spray-or-dust-sprite)

## 0.0.487

- Import static FBX meshes with spare UV sets when the material bindings use
  the primary set. Report the selected set and reject material bindings that
  require an alternate or unverifiable set.
  [Static FBX UV selection](docs/FBX_IMPORT.md#import-static-meshes-with-spare-uv-sets)

## 0.0.486

- Record each profiled CoreCLR Tick's current-thread allocation delta in the
  native profiler timeline, with matching aggregate bytes and the attempted
  tick's owner and scope.
  [Callback allocation timeline](docs/MANAGED_CALLBACK_METRICS.md#view-per-tick-callback-allocations)

## 0.0.485

- Add optional bus and master peak, RMS and over-range measurements to native
  audio replay. The recorder measures the existing stereo mix and keeps its
  output and voice schedule intact.
  [Replay meters](docs/AUDIO_EVENTS.md#meter-a-replay)

## 0.0.484

- Generate a passive foam tracer in shallow uphill flow and carry it with
  committed water transfers. Save the tracer and render it on the local
  water surface from above and below.
  [Foam transport](docs/SHALLOW_WATER.md#carry-foam-with-shallow-flow)

## 0.0.483

- Show authored shoreline foam when looking up through local water, with
  the same surface coverage and attenuation through the intervening water.
  [Shoreline foam](docs/SHALLOW_WATER.md#add-shoreline-foam)

## 0.0.482

- Propose bounded vertical corrections for existing static props from
  selected support contacts. Apply and remeasure reviewed corrections
  through the native world service, with receipt-guarded restore.
  [Ground existing props](docs/GROUND_PLACEMENTS.md)

## 0.0.481

- Add a native player fixture that records continuous terrain traversal
  cadence, CPU phases, and GPU timings while the player window has focus.
  [Continuous traversal](docs/FRAME_PERFORMANCE.md#continuous-terrain-traversal)

## 0.0.480

- Size new Vulkan geometry pages from retained mesh demand, with bounded
  headroom and the existing per-buffer limits.
  [Immutable geometry pages](docs/RENDER_DIAGNOSTICS.md#immutable-geometry-pages)

## 0.0.479

- Pack eligible immutable Vulkan mesh data into shared vertex and index
  buffers to reduce buffer creation when new meshes become visible.
  [Immutable geometry pages](docs/RENDER_DIAGNOSTICS.md#immutable-geometry-pages)

## 0.0.478

- Add a repository placement audit tool that measures prop clearance and
  embedding at selected points against named collision supports.
  [Placement audit](docs/PLACEMENT_AUDIT.md)

## 0.0.477

- Attribute Vulkan scene preparation time to geometry buffer allocation,
  shadow index hierarchy construction, asset retention, and upload waits.
  [Preparation profiling](docs/PROFILER.md#measure-scene-preparation)

## 0.0.476

- Add a reproducible terrain and foliage traversal benchmark. Paired Windows
  Vulkan captures measure how 0.0.475 shifts initial rigid asset uploads to
  the first views that need them.
  [Traversal benchmark](docs/RENDER_DIAGNOSTICS.md#terrain-and-foliage-traversal-benchmark)

## 0.0.475

- Defer Vulkan uploads of eligible rigid world meshes until camera or shadow
  selection needs them. Opaque shadow-only draws can upload geometry without
  preparing material textures.
  [Rigid world asset uploads](docs/RENDER_DIAGNOSTICS.md#rigid-world-asset-uploads)

## 0.0.474

- Cook normal-map mips that carry sub-texel normal variation into the
  specular response for UV-mapped and triplanar materials.
  [Normal-map filtering](docs/MATERIAL_AUTHORING.md#reduce-shimmer-from-fine-normal-map-detail)

## 0.0.473

- Add scene-controlled geometric specular antialiasing for glossy PBR
  materials in forward and deferred rendering.
  [Material filtering](docs/MATERIAL_AUTHORING.md#reduce-shimmer-on-curved-glossy-surfaces)

## 0.0.472

- Share GPU material bindings across independently authored objects with identical
  textures and samplers. Batch cutout shadows by their base color bindings.
  [Ordered draw instancing](docs/DRAW_INSTANCING.md#eligibility-and-ownership)

## 0.0.471

- Cook coverage-adjusted mipmaps for thin foliage and other alpha cutouts.
  [Cutout mip cooking](docs/MATERIAL_ALPHA.md#preserve-cutout-coverage-at-a-distance)

## 0.0.470

- Light thin PBR materials such as foliage from behind with shadow-aware
  diffuse transmission. [Foliage lighting](docs/FOLIAGE_SCATTER.md#light-leaves-from-behind)

## 0.0.469

- Project PBR surface layers from three world axes for cliffs and steep
  terrain. [Material projection](docs/MATERIAL_AUTHORING.md#texture-steep-slopes-and-cliffs)

## 0.0.468

- Blend an additional world-space PBR layer across terrain using slope and
  painted coverage. [Material layers](docs/MATERIAL_AUTHORING.md#blend-a-surface-layer)

## 0.0.467

- Cook lower-detail terrain interiors with matching edges across tiers.
  Distance anchors let each tile select its geometry for camera and shadows.
  [Terrain detail levels](docs/TERRAIN.md#cook-terrain-detail-levels)

## 0.0.466

- Reuse unchanged shadow layers for height-displaced meshes and snow. Skip
  uploading off-screen snow when its shadow depth is already available.
  [Shadow reuse](docs/SHADOWS.md#reuse-unchanged-shadow-views)

## 0.0.465

- Add material height displacement to paired snow tiles, including compacted
  geometry in camera, shadow and motion passes.
  [Snow terrain](docs/TERRAIN.md#add-material-height-to-snow)

## 0.0.464

- Add adaptive Vulkan tessellation for rigid meshes with authored height
  textures, using shared geometry for color, depth and shadows.
  [Material displacement](docs/MATERIAL_DISPLACEMENT.md)

## 0.0.463

- Reuse shadow depth per light view when the projection and casters match
  the previous accepted frame. [Shadow-map reuse](docs/SHADOWS.md#reuse-unchanged-shadow-views)

## 0.0.462

- Add the ACES 2 SDR 100-nit tone mapper alongside Reinhard, AgX and
  PBR Neutral. [Choose a tone mapper](docs/HDR_COMPOSITION.md#choose-a-tone-mapper)

## 0.0.461

- Reuse half-resolution diffuse-bounce samples across each 8×8 resolve group.
  [Diffuse bounce](docs/DIFFUSE_BOUNCE.md#choose-a-resolution)

## 0.0.460

- Add opt-in GPU timings for each executed Vulkan render-schedule pass.
  Inspect them by accepted submission through the [native profiler](docs/PROFILER.md#measure-each-render-pass).

## 0.0.459

- Join native render CPU scopes, delayed GPU samples and frame-performance
  rows by the accepted renderer submission. [Correlate a frame](docs/PROFILER.md#correlate-a-frame)

## 0.0.458

- Add half-resolution diffuse bounce with depth-aware reconstruction.
  The gather uses one sample site per 2×2 block and reconstructs against
  the full-resolution surface. [Set bounce resolution](docs/DIFFUSE_BOUNCE.md#choose-a-resolution)

## 0.0.457

- Add optional local diffuse bounce in the Vulkan deferred renderer.
  Visible lit and emissive surfaces can add color to nearby receivers.
  [Author the bounce](docs/DIFFUSE_BOUNCE.md#author-the-bounce)

## 0.0.456

- Add optional screen-space contact shadows for an authored directional light.
  The deferred renderer traces short rays through opaque scene depth to resolve
  contacts around small casters. [Author contact shadows](docs/SHADOWS.md#ground-small-casters-with-screen-space-shadows)

## 0.0.455

- Choose an AgX SDR approximation or Khronos PBR Neutral for a world's
  Vulkan output. Existing projects keep the Reinhard default.
  [Choose a tone mapper](docs/HDR_COMPOSITION.md#choose-a-tone-mapper)

## 0.0.454

- Render underwater sun shafts through terrain-bound and offshore water.
  Sunlight scatters along submerged sightlines and darkens beneath surface
  shadows. [Author underwater shafts](docs/SHALLOW_WATER.md#let-sunlight-shaft-through-water)

## 0.0.453

- Reopen a project whose remembered engine is missing by installing its
  exact version from a release or local ZIP. The default engine selection
  stays in place. [Reopen a project](docs/WINDOWS_LAUNCHER.md#reopen-a-project)

## 0.0.452

- Carry a room's late reverb through open doorways. A room keeps its own
  decay behind a closed door, so a later opening can reveal the remaining
  tail. [Room returns through doorways](docs/AUDIO.md#hear-a-room-through-its-doorway)

## 0.0.451

- Route sound through successive doors in a corridor. Inspect the ordered
  crossings, and restore the route from a saved door configuration.
  [Connected doorways](docs/AUDIO.md#connect-several-doorways)

## 0.0.450

- Route sound through a doorway while a wall still blocks the direct line.
  The aperture follows committed door geometry, and the player fades changes
  without restarting the voice. [Doorway acoustics](docs/AUDIO.md#route-sound-through-a-doorway)

## 0.0.449

- Give rooms an authored late reverb tail that follows the committed listener.
  Inspect the selected room and compare its output through headless capture
  and the exported player. [Room reverb](docs/AUDIO.md#give-a-room-a-reverberant-tail)

## 0.0.448

- Enable moving early reflections in a game's player through guarded project
  settings. Export keeps the setting and checks the runtime capability.
  [Player setup](docs/EARLY_REFLECTIONS.md#enable-reflections-in-a-game)

## 0.0.447

- Let an active sound acquire or change its early reflection as the scene
  moves. The new arrival follows the original clip timeline.
  [Early reflections](docs/EARLY_REFLECTIONS.md#playback-and-recovery)

## 0.0.446

- Let a falling sheet build surface foam in its receiving pool. The foam
  spreads and fades with the committed simulation and survives save loads.
  [Impact foam](docs/SHALLOW_WATER.md#leave-foam-in-the-receiving-pool)

## 0.0.445

- Add optional aeration to falling water. A lit bubble layer builds down the
  sheet and moves with the committed flow.
  [Sheet aeration](docs/SHALLOW_WATER.md#aerate-a-falling-water-sheet)

## 0.0.444

- Let an audio emitter follow committed discharge through a water storage
  port. Spatial loops fade with the flow and retain their playback position.
  [Water-driven audio](docs/AUDIO_EVENTS.md#drive-an-emitter-with-water-flow)

## 0.0.443

- Render a falling sheet from a reservoir overflow. Its landing height,
  thickness and ripples follow the committed water state.
  [Falling water sheets](docs/SHALLOW_WATER.md#render-a-falling-water-sheet)

## 0.0.442

- Drive particle emission from a water storage port. The emitter keeps its
  fractional volume through save, closure and reopening.
  [Flow-driven particles](docs/PARTICLES.md#drive-spray-from-committed-water-flow)

## 0.0.441

- Add one-way reservoir overflow weirs. The crest controls when a tank
  starts spilling and high water downstream reduces the flow.
  [Overflow weirs](docs/SHALLOW_WATER.md#spill-over-a-reservoir-crest)

## 0.0.440

- Give reservoirs a world-space footprint. Their water level now drives
  rendering, water queries, listener submersion and buoyant-box geometry.
  [Placed reservoirs](docs/SHALLOW_WATER.md#place-a-reservoir-in-the-world)

## 0.0.439

- Connect finite reservoirs and terrain water through bidirectional gates.
  Inspect reservoir levels, signed flow and the combined water ledger, then
  continue from a saved checkpoint.
  [Connected reservoirs](docs/SHALLOW_WATER.md#fill-and-drain-connected-reservoirs)

## 0.0.438

- Let immersed bodies raise the water stage and transfer liquid through
  open gates. Inspect and save the occupation field alongside the water ledger.
  [Body displacement](docs/SHALLOW_WATER.md#let-props-push-water-into-adjacent-cells)

## 0.0.437

- Simulate wakes as buoyant props move through water. Inspect their crests
  in the shared surface and restore the wave field with a saved game.
  [Surface wakes](docs/SHALLOW_WATER.md#leave-wakes-behind-floating-props)

## 0.0.436

- Use local water transfers to drive currents and carry buoyant props.
  Inspect signed discharge and restore the current with a game save.
  [Water currents](docs/SHALLOW_WATER.md#carry-floating-objects-with-a-current)

## 0.0.435

- Give dynamic boxes buoyancy and fluid drag. Inspect how much water each
  body displaces and where the upward force acts.
  [Floating props](docs/SHALLOW_WATER.md#float-a-dynamic-box)

## 0.0.434

- Let world particles hit the simulated water surface and spawn water-specific
  effects. Inspect those surface crossings at the committed tick.
  [Water contacts](docs/PARTICLES.md#splash-on-the-water-surface)

## 0.0.433

- Name collision surfaces on boxes and meshes. Contact bursts can choose an
  effect per surface, use a fallback, or suppress a burst.
  [Surface names and impact effects](docs/PARTICLES.md#vary-a-burst-by-surface)

## 0.0.432

- Spawn a second emitter's particles at a surface contact. Choose world axes
  or orient its local spawn axes to the hit normal.
  [Contact bursts](docs/PARTICLES.md#spawn-a-burst-at-contact)

## 0.0.431

- Retire opted-in world particles on swept contacts with static or kinematic
  collision. Inspect contacts and preserve cumulative counts in saves.
  [Particle surface contacts](docs/PARTICLES.md#stop-particles-at-surfaces)

## 0.0.430

- Track a depth-of-field point on a moving subject from a named camera. Inspect
  the focus distance at a committed tick and in a Vulkan capture.
  [Focus tracking](docs/DEPTH_OF_FIELD.md#keep-a-moving-subject-in-focus)

## 0.0.429

- Author depth of field in the lighting environment with a focus distance
  and render-pixel blur bounds. Keep the separately rendered foreground and
  UI outside the focus filter. [Guide and checks](docs/DEPTH_OF_FIELD.md)

## 0.0.428

- Keep one Vulkan renderer across guarded runtime captures so an agent can
  record successive simulation ticks while retaining temporal history.

## 0.0.427

- Author a planet-centered atmosphere so the sky follows radial up and shows
  its curved scattering layer from orbit.

## 0.0.426

- Let water's scattered light respond to the gameplay-driven sky brightness,
  including underwater views, the offshore band and optical particles.

## 0.0.425

- Sample local seasonal temperatures on the solar calendar. Split scheduled
  precipitation into liquid rain and snow water equivalent with exact
  conservation of each completed game second.

## 0.0.424

- Author rough sky reflections for water. Wave detail below the pixel
  footprint broadens the reflection on surfaces and optical particles.

## 0.0.423

- Author seeded variation in swell height and crest spacing. Fitted
  water and offshore shading sample the same world-space wave field.

## 0.0.422

- Shade coastal and offshore swell with shared, screen-filtered wave slopes.
- Apply fog and aerial perspective at the first visible water surface on
  either side of the join.

## 0.0.421

- Continue terrain-fitted water offshore from a chosen edge. The offshore
  surface shares the coast's optical and listener-depth queries, while the
  local grid retains its existing volume and flow accounting.

## 0.0.420

- Author moving surface swell on terrain-fitted water. Rendering, point
  queries and underwater audio follow the committed wave height.
- Carry the tilted surface through refraction, caustics, shoreline foam and
  translucent particles. Export and restore the same wave phase.

## 0.0.419

- Apply water absorption, in-scattering, reflections and shoreline foam to translucent particle sprites at each card's depth.

## 0.0.418

- Fit local water margins to the terrain for rendering, point queries and listener submersion. The fit follows committed gates and sills.

## 0.0.417

- Add optional shoreline foam that moves on committed water, fades toward deeper beds, and responds to the linked sun and geometry shadows.

## 0.0.416

- Focus directional sunlight into moving underwater caustics with committed wave phases and shadows at the light's water entry.

## 0.0.415

- Refract opaque scene color through the water surface with depth and medium checks, including wave normals and absorption along the bent ray.

## 0.0.414

- Render transparent water with depth-dependent RGB attenuation, in-scattering and angle-dependent surface reflections from committed water columns.

## 0.0.413

- Sample committed water columns at world positions and optionally blend the spatial mix as the listener enters or leaves water.

## 0.0.412

- Add opt-in GPU frustum visibility and indexed indirect draws for rigid world meshes, with retired-frame visibility counts.

## 0.0.411

- Batch Vulkan image and buffer transitions that belong to the same NVRHI resource-state commit.

## 0.0.410

- Count recorded Vulkan barrier commands by render pass and report buffer, image, and memory barrier totals in the profiler.

## 0.0.409

- Cast opt-in cloud shadows on world surfaces using a cached map for the linked sun. Saved wind moves the shadow pattern across the world.

## 0.0.408

- Render an opt-in cloud layer with internal shadows, atmospheric sunlight, and wind driven by saved world time.

## 0.0.407

- Render opt-in atmospheric distance haze on opaque surfaces using the same sun and air model as the sky. Compose authored height fog over the haze.

## 0.0.406

- Render an opt-in atmospheric sky with cached optical-density and sky-view tables, including altitude, twilight and sun-disk attenuation.

## 0.0.405

- Drive the sun, sky and ambient lighting from compiled gameplay time through a replayable, saved solar sample.

## 0.0.404

- Trim conservatively clipped index ranges from large rigid shadow casters using cached triangle block bounds.

## 0.0.403

- Build ordered shadow batches from caster visibility masks in one pass.
- Expose shadow clear and per-view GPU durations and submitted work in the profiler.

## 0.0.402

- Batch imported mesh and texture uploads on the Vulkan graphics queue and expose per-batch profiling counters.

## 0.0.401

- Compile scene asset caching, clustered lighting, and procedural sky rendering in separate modules.

## 0.0.400

- Add authored GPU automatic exposure with bounded stops, asymmetric adaptation rates, and capture readback.

## 0.0.399

- Show initially wet terrain regions in authored views and captures while keeping their terrain selectable.

## 0.0.398

- Save export graphics defaults in project settings and apply them when a packaged game launches.
- Select one world sample automatically for standalone games with textured particle sprites.

## 0.0.397

- Compile authored scene assembly, Vulkan presentation and GPU timing, and deferred lighting in separate modules.

## 0.0.396

- Blend textured world particles into FSR with depth-tested alpha reactivity, including scenes with fog and screen reflections.

## 0.0.395

- Select FSR reconstruction in standalone games and reconstruct the world with height fog and deferred screen reflections active.

## 0.0.394

- Compile world preference commands, spatial queries and the Vulkan scene output pass in separate source modules.

## 0.0.393

- Enable optional FXAA for single-sample forward and deferred color rendering, including standalone play and capture.

## 0.0.392

- Select forward or deferred lighting when launching a standalone game or replay.

## 0.0.391

- Compile staged world edits and Vulkan skinning in their own source modules.

## 0.0.390

- Author up to four directional shading waves for a simulated water region, with independent periods and committed-tick phases.

## 0.0.389

- Compile asset, animation, material and model import discovery in a separate module.

## 0.0.388

- Author joint-local translation alongside rotations in immutable cooked animation clips.

## 0.0.387

- Add acceleration-limited yaw steering for compiled C# gameplay with explicit saveable velocity.

## 0.0.386

- Compile read-only asset inspection and Vulkan shadow resources and draw recording in separate modules.

## 0.0.385

- Add a bounded melee blade sweep to the optional FPS package with first contact against native collision.

## 0.0.384

- Compile frozen world packaging, regional asset validation and the GTAO pass separately from their service and renderer contexts.

## 0.0.383

- Add an opt-in world save profile for rigid-body contact caches, sleep timers and solver state.

## 0.0.382

- Add an optional C# dialogue package with authored branches, tick delays, revision guards and saveable progress.

## 0.0.381

- Compile authored runtime scene construction and capture handling separately from the world service.
- Compile screen UI composition, sky environment lighting and frame-schedule validation separately from the Vulkan frame context.
- Match the legacy editor's Vulkan push-constant declarations to its shader and draw payload.

## 0.0.380

- Add the optional `Poima.Interaction` package for camera-directed Use interactions with native range and first-collider checks.

## 0.0.379

- Support compactable snow and a baked shallow-water grid in separate areas of one world, with guarded authoring, save restoration, and standalone export.
- Report the combined terrain requirement through world, project, game and runtime discovery.

## 0.0.378

- Split model source inspection, model import and animation cooking, and compiled post-effect asset storage into separate native compilation units.
- Split first-person GPU resources, bloom and project post-effect GPU resources from the Vulkan frame context.
- Document the source ownership boundaries in the [build guide](docs/BUILD.md).

## 0.0.377

- Author height fog with distance limits, scene-linear haze color and scattering from up to two shadowed spotlights. Capture diagnostics report the selected path and sparse HDR probes expose the composed world color.

## 0.0.376

- Let rigid foliage bend in a travelling wind wave and move away from a nearby character. Capture, shadows and motion vectors use the same foliage pose, and the world service reports the live tip offset.
- Use small profile-tool fixtures for MCP source-control tests so debug CLI size does not determine whether the authoring suite runs.

## 0.0.375

- Compile world discovery, presentation reports and shared Vulkan instance ownership in separate translation units.
- Author screen-space reflections for single-sample deferred Vulkan rendering and inspect raw and reflected HDR in capture probes.

## 0.0.374

- Author directional ripples on terrain-bound water. Replay and save restoration recover the same water shading phase from the simulation tick.

## 0.0.373

- Compile runtime command decoding and Vulkan capture readback in their own translation units.

## 0.0.372

- Grade exposed scene color with an optional RGB curve. World inspection reports the selection, and standalone export checks that its Vulkan runtime supports the grade.

## 0.0.371

- Compile authored world validation and the SDL player loop in their own translation units. Native world publication and Vulkan resource ownership retain their existing interfaces.
- Select authored rigid-mesh detail tiers for camera and shadow draws and export every referenced tier. Let static and kinematic obstacles affect routes on a cooked navigation mesh.
- Route sounds through named gain buses. Feed authored precipitation emitters and terrain water catchments from the guarded weather clock alongside surface wetness.
- Let planted feet hold through a configurable part of the early rise before blending toward the lifted pose.
- Revisit Inspector selections with Back and Forward, and select ancestors from the breadcrumb. Keep a tested candidate after reopening the creator workspace.
- Pin the Linux-hosted .NET SDK to 10.0.404 for gameplay and desktop packaging.

## 0.0.370

- Accumulate and dry saved surface wetness from rain and measured shelter. CLI and compiled gameplay submit fixed game-clock doses to the same material state.

## 0.0.369

- Add an optional asymmetric sole for physical snow impressions. Each pending impression retains its planted heading through save and load.

## 0.0.368

- Queue physical snow impressions when a planted sole lifts. Pending impressions survive save and load, and compaction waits for other planted feet to clear the affected samples.

## 0.0.367

- Compact snow across two cooked terrain tiles with a guarded ray stamp. The changed vertices drive rendering and collision, and saves restore the resulting depression.

## 0.0.366

- Give footprints and ray-placed surface marks optional shading relief. A cooked sole mask can form a shallow depression that catches grazing light and keeps its depth setting through save and load.

## 0.0.365

- Author `FootprintSurface` on a rigid support to stamp timed prints from newly planted feet. Each print follows the solved foot heading and stays with the support through motion and saves.

## 0.0.364

- Expire temporary footprints and impact marks at a fixed tick, with optional recycling that protects permanent marks. Save continuation preserves deadlines and lifecycle counts.

## 0.0.363

- Signal FSR when a receiver's surface marks change so the new appearance can replace old history while its motion vectors stay valid.

## 0.0.362

- Author persistent surface mark profiles from cooked image masks. Runtime requests and C# gameplay can stamp textured footprints and scuffs that stay with the receiver through saves and standalone export.

## 0.0.361

- Align persistent surface marks with a direction of travel supplied by runtime requests or C# gameplay. The saved mark keeps its orientation in receiver space.

## 0.0.360

- Place persistent surface marks from C# gameplay using world rays or a source entity's completed pose. Gameplay and caller placements share ordering, limits, and rollback.

## 0.0.359

- Deposit persistent surface marks with fixed-tick ray commands. Marks follow their receiver, change its color and roughness, and survive saves.

## 0.0.358

- Trigger particle bursts from C# gameplay, including on emitters spawned during the same tick. Bursts use the completed pose and roll back with the simulation.

## 0.0.357

- Animate textured sprites with size and opacity curves and tick-driven sprite sheets. Particle observations report the current appearance and sheet frame.

## 0.0.356

- Author textured, translucent scene particles with per-emitter opacity and depth fade. The Vulkan sprite pass blends overlapping effects in camera depth order.

## 0.0.355

- Stream changing water geometry through the same frame-owned Vulkan buffers as scene particles. Completed draw reports show streamed draw and byte counts.

## 0.0.354

- Author fixed-tick particle emitters on scene and template entities. Inspect seeded bursts, observe attached and detached particles, save live effects, and stream camera-facing geometry during play.

## 0.0.353

- Cook a terrain-bound local water region, control its gates through named inputs, and observe flow, depth and volume at committed ticks. Water participates in runtime rollback, saves and standalone rendering.

## 0.0.352

- Plan terrain-aware foliage and rock placement through the world service and MCP. Review stable placement keys, exclusions, mesh variants and paged results before applying normal scene edits.

## 0.0.351

- Inspect and cook authored heightfield recipes through the world service and MCP. Use the generated model tiles for rendering, static collision and standalone export.

## 0.0.350

- Author one project-owned HDR post effect by content hash and preserve its compiled artifact in project exports. Validate the shader before creating its Vulkan module and render it ahead of bloom and scene exposure.

## 0.0.349

- Add reusable native terrain tiles, terrain-aware foliage placement, a deterministic particle simulator, and localized water flow with controllable gates and volume accounting.
- Add scene-authored HDR bloom and optional acoustic box-face reflections for audio observations and replay.
- Add offline compilation and source pinning for a project-owned HDR color effect.
- Add limit-approach damping for passive ragdolls, named keyboard chords, and visible controller and keyboard focus in game UI.
- Add optional solar and weather scheduling, deterministic NPC behavior trees, and collision-checked mantle and vault motion in the FPS package.
- Add a guarded changed-file inventory for worker drafts and typed gameplay source scopes in the Codex worker adapter.

## 0.0.348

- Let draft agents read and make hash-guarded C# source edits through an opt-in MCP connection. Integrate selected source files alongside scene changes for a lead-owned build.

## 0.0.347

- Open Codex creator chats and specialist reviews without shell access by default. Allow local shell access for individual creator chats and require it to be off for scene delegation.

## 0.0.346

- Queue scene worker tasks above the five active slots in each creator workspace. Show queued tasks in the worker tabs and assignment results.

## 0.0.345

- Retire each scene worker's connection after its turn and use the retained draft and report for follow-ups.

## 0.0.344

- Let the Windows creator connect its main Codex chat with shell access disabled, including when reconnecting to an existing conversation.

## 0.0.343

- Let the lead agent inspect the current revision and hash of a scene worker's draft, including after a failed or stopped turn.

## 0.0.342

- Run Codex scene workers through scoped Poima tools without attaching a shell environment. Reject worker connections that fail to confirm this restriction.

## 0.0.341

- Verify and play deeply nested Windows bundles through a temporary copy checked against the original inventory.
- Report the selected verified player's process ID and native exit details to the creator and agents.

## 0.0.340

- Let the lead Codex agent send a guarded follow-up to an existing scene worker and verify its revised draft.

## 0.0.339

- Let the lead Codex agent verify a combination of worker scenes and submit a passing build for creator approval.

## 0.0.338

- Restore worker drafts, assignment receipts and verified combined builds when reopening the creator.

## 0.0.337

- Render Markdown in agent replies and worker reports. Preserve the source text for copying.

## 0.0.336

- Let Codex assign parallel scene work from the main creator chat and collect reports from the same worker tabs.

## 0.0.335

- Select finished worker scenes in the creator and play the combined Windows build after it passes the project's checks.

## 0.0.334

- Combine reviewed worker scenes and their cooked dependencies in a separate project candidate. Report conflicts at the affected scene fields.

## 0.0.333

- Show the Poima wordmark when an exported game opens. Turn it off in Project settings or through the CLI.

## 0.0.332

- Give the Windows launcher and project picker the website's landscape and wine gradient.

## 0.0.331

- Lead with Install Poima and Open Poima in the Windows launcher. Keep local packages, release channels and install location under Installation options.
- Let Windows release maintainers stage a full build on another drive without changing the active desktop build.

## 0.0.330

- Refresh the creator workspace with a wine palette, compact connection controls, clearer conversation layout and an idle preview state.

## 0.0.329

- Give Codex workers separate editable scene drafts beside the main creator chat. Send tasks, follow up and bring completed reports back to the lead.

## 0.0.328

- Create independently editable worker drafts from a verified source checkpoint. Combine selected files and a guarded scene edit in a separate project candidate.

## 0.0.327

- Run two scoped Codex reviews beside the main chat in the creator workspace. Follow up, stop either review, and bring completed findings into the main chat draft.

## 0.0.326

- Connect specialist agents to a shared world with read-only tools pinned to their assigned authored revision. An intervening edit requires a fresh review.

## 0.0.325

- Give creator agents a dedicated read-only MCP tool for bundled guides. Guide retrieval needs no permission to edit a world or run a build.

## 0.0.324

- Read a single bundled gameplay guide section by its heading. Creator agents start with the section for their current task.

## 0.0.323

- Keep the creator's unsent prompt, reference images, and agent selection when enabling gameplay builds in an open project.

## 0.0.322

- Select several exact method, component, section, or scoped transaction schemas in one bounded discovery request.

## 0.0.321

- Install the official Antigravity CLI and start Google or Gemini Enterprise browser sign-in from the Windows creator.

## 0.0.320

- Install the official Claude ACP adapter from the Windows creator and launch Claude Code sign-in before opening chat.

## 0.0.319

- Inspect the creator's separate verified player's build, playback state, ticks, and presented frames through the project endpoint.

## 0.0.318

- Play a verified game in its own window while the creator stays available for chat and new playtest results.

## 0.0.317

- Browse cooked project assets across sessions and keep names for new creator imports.

## 0.0.316

- Import models, textures, and WAV audio from the Windows creator and add the cooked asset IDs to a chat draft.

## 0.0.315

- Open Windows desktop controls with software rendering when Vulkan UI startup fails.
- Wait for the first presented Game frame before resuming a creator preview, and stop a failed graphics startup with a driver diagnostic.

## 0.0.314

- Review and approve individual Poima tool requests from Codex in chat.

## 0.0.313

- Check Windows gameplay tools before starting a new creator project. Set up missing tools, return to the project form, or continue without them.

## 0.0.312

- Browse previous playtests and restore a chosen passing version from build history.

## 0.0.311

- Read staged worlds and their input profiles when Windows exports a game from a deep project history path.

## 0.0.310

- Test Windows gameplay setup by compiling the starter and checking an input in the native engine.
- Stage Native AOT artifacts in compiler scratch space so deep Windows output paths can keep their license notices.

## 0.0.309

- Build the Windows engine, launcher and playable sample into one release set.

## 0.0.308

- Install a local Windows engine ZIP from the launcher and keep portable launcher settings and projects beside it.

## 0.0.307

- Save a standalone game ZIP directly from the creator's last verified build.

## 0.0.306

- Review named gameplay checks in the Windows creator, including failed attempts after reopening a project.

## 0.0.305

- Continue a project's Codex conversation after reopening the Windows creator.

## 0.0.304

- Install the official Codex client from the Windows creator and continue into sign-in.

## 0.0.303

- Start Codex browser sign-in from the creator and resume connecting after it completes.

## 0.0.302

- Attach PNG and JPEG references to the creator's chat when the connected agent supports images.

## 0.0.301

- Read the engine's gameplay, UI and verification guides through the shared Poima API.

## 0.0.300

- Answer Codex's game-brief questions directly in the creator, with choices and custom answers.

## 0.0.299

- Check the Windows C# build prerequisites and start Microsoft setup directly from the creator.

## 0.0.298

- Install tagged Windows builds through a standalone launcher with package verification, channel updates, remembered project versions and rollback.

## 0.0.297

- Capture, export and verify an agent build in one job, then keep a passing candidate for play and editable recovery in the creator.

## 0.0.296

- Run an exported game's checks from chat through an owned native job with a compact result and a full report.

## 0.0.295

- Author the game's verification suite through the guarded project service with separate MCP and creator approval.

## 0.0.294

- Play the verified export from the creator workspace in its own window with saves scoped to that build.
- Reopen verified checkpoints from earlier engine versions when their captured source and bundle formats are supported.
- Allow gameplay builds in Codex creator sessions with a separate per-connection control.

## 0.0.293

- Read and write C# gameplay source through the open project's native service, with content guards and separate MCP source-write approval.

## 0.0.292

- Use Windows temporary storage for Native AOT compiler intermediates so a deeply nested creator project does not lengthen linker output paths.

## 0.0.291

- Start projects in the packaged Windows creator with editable, portable C# gameplay source. The CLI can opt in with `project create --gameplay`.
- Show when an agent ends a chat turn without replying.

## 0.0.290

- Resolve the gameplay SDK from the selected authoring pack during publication so source projects can move between preview installations.
- Include a gameplay, build, and verification guide in the Windows creator package.

## 0.0.289

- Include the authoring SDK and publisher in the Windows creator preview and configure gameplay builds from installed Microsoft tools.

## 0.0.288

- Keep verified creator exports and their editable source checkpoints across restarts.
- Recover a verified project as an independent editable copy.

## 0.0.287

- Run declarative gameplay checks against a standalone game and record the exact tested bundle and suite.
- Show check results after creator export and keep the earlier passing export available when the next one fails.

## 0.0.286

- Let the Windows creator and full editor publish and attach native gameplay through an owner-selected development profile.
- Keep the desktop responsive while its owned build jobs retire on close.

## 0.0.285

- Export the saved project as a standalone Windows build from the creator workspace in the portable preview.

## 0.0.284

- Add Claude Code to the desktop agent picker through the Claude ACP adapter.

## 0.0.283

- Connect the installed Antigravity CLI to Poima's desktop chat over ACP.
- Route Antigravity's project tools to the same native world as the Game preview.

## 0.0.282

- Add a Windows creator workspace with Codex chat and native game preview in the same project session.
- Create projects in a default folder and reopen them directly from the launcher.

## 0.0.281

- Use narrower deferred render targets and skip motion outputs during ordinary color gameplay without temporal reconstruction.
- Enable Vulkan fragment demotion for scene and shadow shaders with alpha cutouts.

## 0.0.280

- Reconstruct and evaluate ambient occlusion horizons in camera space.

## 0.0.279

- Share depth, normal and visibility samples across neighboring pixels in the Vulkan ambient occlusion filter.

## 0.0.278

- Open a project's entry world by passing its manifest to `mcp --project`, `world --project`, or `serve --project`.
- Open a project manifest with the Python client's `project` argument.

## 0.0.277

- Create projects with a `.poimaproject` manifest. Open it directly by passing its path to the editor.
- Support the new manifest extension in project inspection, gameplay adoption, and export, including through development profiles. Existing `project.json` files continue to open.

## 0.0.276

- Import FBX geometry with neutral materials and assign locally selected textures.
- Import local models, color and data images, and WAV clips from the editor.
- Open or create a project from the desktop launcher.
- Package a portable Windows preview with a standalone Collection Room sample.

## 0.0.275

- Check posed grip samples for physical overlap when selecting a fallback after a blocked pickup.

## 0.0.274

- Bind a first-person drawable to a camera while keeping its transform in an independent scene hierarchy.

## 0.0.273

- Inspect committed arm, finger and equipment capsules, including obstructions between clear poses.

## 0.0.272

- Steer a blocked pickup away from the measured contact and select the clear fallback that moves the arm least.

## 0.0.271

- Search intermediate arm poses on blocked pickups and ease wrist rotation independently during recovery.

## 0.0.270

- Let guarded pickups publish a clear fallback arm pose on the tick a late obstacle blocks the reach.

## 0.0.269

- Tint cooked UI artwork per control, including opacity, so one sprite can serve multiple palettes.

## 0.0.268

- Check the arm against final physics before transferring a guarded pickup, and retain the obstruction in saves made on that tick.

## 0.0.267

- Probe a proposed two-bone reach for physical obstructions and stop blocked reaches in the Carry Props example.

## 0.0.266

- Add a compiled first-person sample that repeatedly picks up and drops a prop, with an animated grip, blocked-release recovery and live interaction prompts.

## 0.0.265

- Let gameplay and agents identify released items through the nearest physical hit, with obstruction-aware reach and pickup.

## 0.0.264

- Add a compiled first-person reach example that supports cancellation and retries a pickup as a resting prop comes into reach.

## 0.0.263

- Add a first-person grip review tool that joins committed motion and fingertip measurements across a take.

## 0.0.262

- Let physically framed first-person hands and held props share world depth during pickups and releases.

## 0.0.261

- Let first-person cameras share the effective world FOV with the viewmodel pass for screen-space alignment at item handoffs.

## 0.0.260

- Pick up released items with sampled grip contact and retire their world collision bodies in the same transaction.

## 0.0.259

- Let compiled gameplay release held props, recover from blocked releases, and save the result on the same tick.

## 0.0.258

- Release held props to world physics with explicit velocity, collision clearance and saved ownership.

## 0.0.257

- Let gameplay recover from a missed grip and observe the outcome after the tick commits.

## 0.0.256

- Let compiled gameplay require sampled finger contact in a checked item handoff.

## 0.0.255

- Require sampled finger-to-item contact for a checked handoff when the grip specifies surface probes.

## 0.0.254

- Preserve the corners and borders of game UI artwork when controls resize.
- Keep words together in authored UI text when each word fits on its own line.

## 0.0.253

- Extract independently attachable rigid props from single-joint skinned geometry.

## 0.0.252

- Guard rigid handoffs with calibrated item and receiving socket alignment.

## 0.0.251

- Let compiled gameplay stage rigid item transfers as part of a simulation tick.

## 0.0.250

- Preserve ordinary kinematic bodies' sleep trackers through a cold save load.

## 0.0.249

- Transfer rigid items between moving anchors at a guarded simulation boundary,
  with keep-world or snapped placement and saved attachment state.

## 0.0.248

- Check committed joint angles against calibrated hinge and swing/twist
  limits after animation, layers and procedural pose updates.

## 0.0.247

- Measure the gap from a vertex or surface point to committed rigid or skinned
  mesh triangles. Inspect cooked topology and replay grip checks without a GPU.

## 0.0.246

- Author joint-local rotation clips directly on cooked models. Grip and
  release clips can key individual joints with explicit hinge angle limits.

## 0.0.245

- Bind a hand IK slot to an animated item attachment on the same rig. Gameplay
  can change the grip offset, elbow target and wrist orientation at runtime.

## 0.0.244

- Compare committed hand, item and attachment frames at a guarded runtime
  tick. Get positional and angular errors against optional tolerances for
  multiple grips in one read.

## 0.0.243

- Bind cooked images to native game UI panels, labels and buttons. The same
  asset IDs appear in authored dependency queries and travel with game exports
  and frozen save content.

## 0.0.242

- Start newly created projects with an editable game-brief guide for coding
  agents. The guide asks for short rounds of questions about the creator's
  idea and references before authoring begins.

## 0.0.241

- Return the presented HUD layout with opted-in player captures so agents can
  relate rendered pixels to the control geometry of the same frame. Retained
  capture retries return the original frame and layout after later edits.

## 0.0.240

- Match the destination phase of looping animations at clip changes using
  paired landmarks such as left and right foot contacts. Base clocks, masked
  layers and physical animation targets share the same policy.
- Add discipline playbooks and describe the observation and validation channels
  required to diagnose player-facing problems.

## 0.0.239

- Inspect authored physical joint limits at a chosen imported pose through the
  native CLI. Report the calibrated target, its fitted rotation and correction
  angle, or the reason the fit could not be resolved.
- Verify the headless query on Linux with a calibrated fixture and six poses of
  the original Knight, preserving the authored world and cooked assets.

## 0.0.238

- Add opt-in return from physical simulation to animation and movement for
  upright characters with stable foot support and a clear standing capsule.
- Expose eligibility and refusal reasons through the CLI and compiled C#.
  Preserve pose history across the return, rollback and saved games.
- Verify recovery on Windows and Linux, including a fresh process resuming
  mid-transition, and run the existing Windows NativeAOT character game on
  the extended runtime.

## 0.0.237

- Exercise fitted target velocity on the original imported character through
  compiled NativeAOT gameplay, with independent animation-curve checks.
- Verify complete gameplay and motion state through restart, zero strength,
  release, rollback and warm/fresh-process saves.
- Add a matched Vulkan comparison with velocity tracking off and on, retaining
  complete capture-purity checks and original character content.
- Document the observed tracking differences and the remaining balance and
  motion-quality limits.

## 0.0.236

- Add opt-in animation target velocity to physical joint drives, including
  fitted clip, layer and transition motion in the existing capped controller.
- Preserve complete interval state through rollback and saves; expose target
  motion through native inspection without changing the C# services interface.
- Keep orientation-only behavior as the default and reject ambiguous rotation
  intervals without silently clamping their speed.
- Verify native and CLI workflows on Windows and Linux, plus the unchanged
  compiled character game on the new Windows runtime.

## 0.0.235

- Add live Idle/Running targets, playback speed, explicit restart and transition
  controls to the playable physical-character sample.
- Preserve individual joint strengths, manual pose holds, localized hits and
  release; show requested controls separately from committed observations.
- Verify all 104 gameplay fields and complete target histories in Windows/Linux
  CoreCLR and new Windows NativeAOT gameplay.
- Export and relocate the native game, then verify complete gameplay and saves
  through two fresh standalone processes.
- Document the controls and add an inspected Vulkan screenshot, backed by five
  captured UI states and complete capture-purity checks.

## 0.0.234

- Add independent clip/layer animation targets for physical joint drives, with
  per-joint manual or animation sources and explicit joint-limit fitting.
- Expose playback, transitions, rates and committed target diagnostics through
  the CLI and an appended C# gameplay interface.
- Preserve complete target histories, sources and samples through rollback,
  saves and fresh-process continuation.
- Verify Windows/Linux CoreCLR controls, retained compiled consumers and an
  inspected Vulkan comparison using original imported character clips.

## 0.0.233

- Add playable Relaxed/Guard pose holds, individual joint strengths and release
  controls to the imported-character yard.
- Preserve localized hits during driven motion and distinguish requested
  settings from committed native observations in the game UI.
- Verify all 87 gameplay fields through rollback and complete warm/cold saves
  on Windows/Linux CoreCLR and Windows NativeAOT.
- Add an inspected Vulkan HUD capture and a sampled comparison of powered and
  zero-strength physical responses.

## 0.0.232

- Add opt-in physical joint orientation drives with bounded internal torques,
  explicit targets and strength controls alongside passive joint response.
- Expose ordered CLI and C# controls, committed reads and live drive diagnostics
  through an appended gameplay-services interface.
- Preserve complete drive state through rollback, save/load and cold continuation,
  including disabled controls and dormant template definitions.
- Verify native physics and compiled C# workflows on Windows and Linux, with
  independent math, managed interface and complete saved-state checks.

## 0.0.231

- Add a playable first-person character yard with original imported animation,
  grounded stops, named hit regions and localized ragdoll impulses.
- Connect menu, save/load and retry controls through compiled C# gameplay and
  a shared-service player launcher.
- Qualify complete character checkpoints on Windows and Linux CoreCLR, plus
  Windows NativeAOT gameplay and relocated standalone export.
- Add rendered player checks, a current sample capture and reproducible launch
  and export instructions.

## 0.0.230

- Preserve original grounded character poses, diagnostics and animation history
  when loading saves across native platforms.
- Separate exact saved-state and ownership checks from bounded validation of
  recomputed procedural diagnostics, with precise mismatch errors.
- Add numerical-boundary and malformed-terminal regression checks.

## 0.0.229

- Exercise original imported characters through automatic grounded feet,
  corrected-pose physical takeover and complete warm/cold save continuation.
- Verify Windows Vulkan poses against independent original-geometry depth
  references, including cooked vertex splits and fresh-process image equality.
- Document the observed Linux-to-Windows grounded-save compatibility limit
  while preserving successful within-platform continuation on both systems.

## 0.0.228

- Qualify grounded/planted-foot physical takeover on Windows with actual native
  callbacks and the surrounding animation, physics and save regressions.
- Add a compiled C# consumer on Windows and Linux, retaining all 116 typed
  fields through staged controls, callback rollback and three-process saves.
- Check both support-retirement timings and native body-generation reuse while
  keeping transferred contact and planting history unchanged.
- Document requested grounding controls, historical diagnostics and explicit
  live entity-binding lifetimes without changing the gameplay services ABI.

## 0.0.227

- Coordinate automatic grounding and planted-foot poses with linked physical
  takeover through a separate opt-in ownership policy.
- Retain complete final-decision inputs, native query results and support
  identities, with bounded replay and distinct live/historical validation.
- Preserve current grounded captures for immediate takeover after cold loading;
  keep transferred contact history when supports move or retire.

## 0.0.226

- Qualify linked manual-IK takeover on Windows with native callbacks, complete
  state restoration and surrounding animation/physics regressions.
- Add a real C# point/oriented-IK consumer covering 80 typed fields, staged
  writes, failure recovery and three-process saved continuation on both hosts.
- Link the Windows test DLL with the existing portable static-runtime policy;
  inspect its actual imports/export before executing callbacks.
- Document the C# ownership workflow and preserve distinct platform, compiler,
  process and archive evidence scopes.

## 0.0.225

- Coordinate opt-in manual IK with linked controller-to-physics takeover,
  transferring the last committed corrected pose and momentum.
- Join prepared callback node poses and IK diagnostics without changing live
  animation or physics history.
- Preserve historical procedural diagnostics, clock continuation and captured
  motor frames through exact saves, rollback and template lifecycle.
- Qualify Linux native callback/ownership workflows and the existing imported
  character path; retain failed cases and their causes separately.

## 0.0.224

- Add an original-character example combining virtual movement, crouch, imported
  animation crossfades and one-way full-body physical takeover.
- Verify all source nodes, actor-composed momentum and complete warm/cold saves
  on Windows and Linux with the unchanged licensed animation library.
- Qualify original-material Vulkan depth observations and exact restored images;
  keep the first storage-monitor failure separate from the recovered run.

## 0.0.223

- Retain RPC request/reply history from literal wire JSON so later caller edits
  cannot change an earlier recorded request or response.
- Rejoin complete handoff request/reply files before accepting the workflow.
- Qualify controller handoff on Windows with native and compiled C# workflows;
  preserve the original failed transcript audit and recovered runs separately.

## 0.0.222

- Add opt-in controller-to-physical-rig takeover with committed pose/momentum,
  retained capsule IDs, control suppression and fixed-heading actor follow.
- Preserve joined same-tick caller aim through read-only callback previews while
  activation and compiled input remain staged at their command boundary.
- Expose ownership inspection and preserve off-world capsule, cached support and
  follow state through complete physical snapshots, rollback and template life.
- Qualify native ownership and compiled CoreCLR aim/save workflows while keeping
  the earlier failed attempts and their causes separate.

## 0.0.221

- Separate native character-input planning from motor publication, preserving
  existing look/jump edges, stance movement and contact invalidation behavior.
- Add checked fixed-heading actor-follow candidates and share absolute solved
  wrapper calculation between existing physical skeleton publication paths.
- Compare both controller backends against the prior engine with complete
  observations, byte-identical saves and fresh-process old-save continuation.

## 0.0.220

- Add an explicit bounded-scale physical skeleton frame that retains actual
  composed source scales through animation blending and passive publication.
- Keep strict fixed-scale behavior and metric physics proxies unchanged; reject
  samples outside the authored envelope instead of clamping or repairing them.
- Require exact reconstructed scale witnesses when loading bounded-scale rigs,
  preserving the existing complete-state rollback and save ownership boundary.

## 0.0.219

- Add an opt-in physical skeleton frame that preserves initialized nonuniform
  bone scales, original affine origins and logical skeletal rotations.
- Recover solved bone translations through complete parent-affine transforms,
  retaining unmapped nodes and rejecting later scale changes atomically.
- Add independent affine-pose, strict-authoring and native lifecycle checks for
  playback, takeover, full saves, template births and rejected scale changes.

## 0.0.218

- Add calibrated native physical rigs with explicit masses, inertias, joint
  limits, soft-limit response and neutral-posture forces.
- Transfer committed animation poses and momentum into passive simulation,
  apply localized impulses and publish solved bones through existing skinning.
- Preserve body-ID history, rig membership, joint warm starts, contact caches
  and physics ownership through rollback and complete cold snapshots.
- Expose committed inspection and ordered commands through the CLI and an
  optional 424-byte C# services extension, preserving older service prefixes.

## 0.0.217

- Add opt-in procedural-sky diffuse/specular environment lighting, shared by
  forward, deferred and first-person materials with bounded cached resources.
- Add an optional compiled NPC sight and last-seen-memory package, with a
  Perception Yard sample using native occlusion queries and saved scalar state.
- Qualify both laptop GPUs, complete retained image comparisons and Linux/Windows
  CoreCLR gameplay/save continuation; preserve original failed test attempts.

## 0.0.216

- Add opt-in directional contact-hardening shadows with authored emitter size,
  bounded filtering and inspectable limits through the shared native APIs.
- Qualify forward, MSAA and deferred paths on both laptop GPUs, preserving older
  filter images, local-light fallbacks and complete saved-character state.
- Record alternating paired GPU shading measurements with explicit fixture
  budgets and retain the failed qualification-monitor run separately.

## 0.0.215

- Qualify a fresh agent-authored imported-character game through installed
  authoring tools, compiled C# publication and standalone Windows export.
- Record independent full-pose, checkpoint and relocated continuation checks,
  preserving failed attempts and their separate recovery histories.
- Prepare ordinary tool-owned Windows cache directories before native
  publication in the installed-authoring consumer.

## 0.0.214

- Add optional read-only input-profile inspection for quiescent or immutable
  files, preserving validation and results without creating a lock sidecar.
- Recognize valid `dependentRequired` constraints in mutation discovery,
  restoring compact Camera and Transform selection while retaining complete
  selected schemas and conservative malformed-schema and reference guards.

## 0.0.213

- Add optional native planted-foot locking with support-relative anchors for
  static and kinematic surfaces, explicit release and rearming policies.
- Persist anchors and expose cached planting diagnostics while retaining the
  earlier grounding, animation-clock and gameplay service contracts.

## 0.0.212

- Add optional finite-speed sphere projectiles with constant acceleration, bounded
  curvature sweeps, explicit impact/lifetime state and native collision queries.
- Add a compiled Projectile Range with thin-wall, grazing, overlap and gravity
  cases, complete batch rollback and saved-flight continuation checks.

## 0.0.211

- Combine compatible adjacent objects into native instanced commands for camera,
  shadow and first-person foreground rendering, preserving per-object data.
- Add a direct-reference rendering option and separate completed geometry command
  counters from existing object/view-instance counts.

## 0.0.210

- Add optional explicit-state weapon actions with semi-auto, automatic and burst
  fire, magazine/chamber accounting and interruptible reload/equip phases.
- Add a compiled Weapon Actions range connecting accepted shots to independent
  aim and visual recoil, hit queries and inspectable saved action state.

## 0.0.209

- Add alpha-masked PBR materials across standard glTF intake, cooked models,
  authored inspection, guarded live edits and persistent runtime baselines.
- Match cutout coverage in forward/deferred color, depth, normals, motion,
  first-person foreground and shadow rendering; retain the opaque shadow path.
- Add Inspector controls for alpha mode, opacity and cutoff.

## 0.0.208

- Add read-only capsule overlap/sweep queries through the CLI and independently
  negotiated C# services, with contact details, mesh openings and bounded work.
- Add optional authored foreground clearance, evaluated after pose interpolation
  against current physics; retract the configured envelope or explicitly suppress
  unresolved foreground draws without changing aim or saved gameplay.
- Configure the FPS Feedback sample with its own conservative weapon envelope.

## 0.0.207

- Add opt-in interpolation for world-camera and foreground effect offsets while
  native look, movement, aiming and saved gameplay remain committed.
- Keep camera-attached geometry, skinning and lighting aligned through owned
  presentation snapshots; expose exact camera/foreground matrices in receipts.
- Freeze pose interpolation with player captures and reset it across ownership,
  pause, external-edit and presentation cuts; enable it in FPS Feedback Range.

## 0.0.206

- Add independent world-camera and foreground pose controls, unaffected base-aim
  readback, atomic CLI/C# commands and persistent camera offsets.
- Add optional FPS feedback helpers and a range sample with authored, seeded-random
  and hybrid recoil, separate aiming/visual motion, sway, travel-driven bob and shake.

## 0.0.205

- Document guarded scene-value readback before agent handoff, with a fresh
  character-workflow audit that separates owned cleanup and artifact provenance
  from failed scene-placement acceptance.

## 0.0.204

- Add dedicated `game stdio` sessions and Python game factories so one process
  owns exported-game testing and closes on EOF or `session.close`.

## 0.0.203

- Report the actual filesystem error when protected gameplay artifact
  publication fails, preserving atomic no-replacement semantics.

## 0.0.202

- Use phase-preserving animation rates in Locomotion Yard during active fades,
  retaining its compiled route, playback history and checkpoint workflow.

## 0.0.201

- Add phase-preserving animation speed changes for base and layer playback,
  with staged C# controls, transition continuity and complete saved state.

## 0.0.200

- Cache unchanged runtime hierarchy transforms with exact invalidation and
  profiler reuse counts; preserve matrix, rollback and save behavior.

## 0.0.199

- Add live gameplay enable/weight controls for automatic foot contacts, with a negotiated C# extension, complete rollback and compatible default save shapes.

## 0.0.198

- Add opt-in native foot contacts on post-physics surfaces, with calibrated sole frames, swing fading, cached diagnostics and transactional persistence.

## 0.0.197

- Add an opt-in near-uniform scale profile for IK, preserving imported transforms and rejecting out-of-budget affine solves with cached diagnostics.

## 0.0.196

- Add independent rig-space end-joint orientation to two-bone IK, with persistent controls, cached diagnostics and a separately negotiated C# extension.

## 0.0.195

- Add an opt-in Linux LLD build preset with one linker thread, retaining the existing compiler, normal archives and system-linker preset.

## 0.0.194

- Measure callback allocation traffic in the complete headless C# game with profiling off/on, preserving full saved-state forecasts and original traces. [Results](docs/evidence/m2-callback-allocation-workload.json).

## 0.0.193

- Preserve recoverable physics-capacity errors and batch rollback in assertion-enabled builds while keeping unexpected physics assertions diagnostic and fatal.

## 0.0.192

- Add a Linux headless game profile combining simulation, C# gameplay, navigation, logical game UI and audio without a window or graphics backend.

## 0.0.191

- Skip batch-entry animation preparation when callers supply no animation, IK or root-motion commands; retain per-tick sampling and state recovery. [Matched measurements](docs/RUNTIME_ANIMATION_PREPARATION.md).
- Stage desktop native binaries and dependencies from the fresh CMake install tree, rejecting incomplete or mismatched native payloads before managed publication. [Install and staging checks](docs/evidence/m2-desktop-native-install.json).

## 0.0.190

- Extend passive managed-memory observations to the reachable retired-context range while preserving module admission, collection policy, strict wire validation and saved state. [Bounds and compatibility](docs/MANAGED_MEMORY.md#retirement-observation-bounds).

## 0.0.189

- Reuse the authored model/image reference set between committed edits while still evicting unreferenced assets on every prune. Preserve rejected-edit recovery, undo/redo and fresh package verification. [Cache contract](docs/ASSETS.md#authoring-cache-and-fresh-verification).

## 0.0.188

- Reuse unchanged authored-source comparisons across runtime inspection, observation and material/texture reads. Invalidate on every relevant committed document replacement, including same-revision save restores; preserve live summary fields and complete saved state. [Contract and checks](docs/RUNTIME_SOURCE_STATE.md).
- Compare the retained and updated native engines at identical one-tick cadence in Performance Yard. Mean native inspection falls from 5.329 to 2.188 ms in this bounded CPU workload; keep simulation and rendered-performance claims separate. [Results](docs/evidence/m2-runtime-inspection.json).

## 0.0.187

- Compare one-tick and sixty-tick CPU stepping in the full Performance Yard with unchanged gameplay, complete state forecasts and independently checked profiler captures. Separate RPC, checkpoint and animation/hierarchy costs before selecting runtime optimizations. [Findings and measurement boundaries](docs/RUNTIME_BATCHING.md).

## 0.0.186

- Publish imported audio through exclusive staging, preserving occupied staging files and rejecting linked asset stores. Document [publication and recovery](docs/AUDIO.md#publication-and-recovery).
- Add bounded element and property diagnostics to invalid UI authoring requests, preserving strict validation, existing error messages and atomic transactions. [Diagnostic format](docs/GAME_UI.md#authoring-validation-diagnostics).

## 0.0.185

- Recover managed load capacity when retired contexts are already dead, without forcing collection or pruning passive observations. Verify the real 1,024-context boundary against the retained bridge on Windows and Linux, then preserve complete game state with the corrected bridge in the native host. [Contract and checks](docs/MANAGED_MEMORY.md#load-capacity-recovery).

## 0.0.184

- Verify collection-assisted reclamation of retired gameplay contexts in the full Performance Yard, with complete state preserved across reloads, warm restores and the diagnostic intervention. Document the collection request, pruning and retry boundaries. [Results](docs/MANAGED_MEMORY.md#explicit-collection-diagnostic).

## 0.0.183

- Exercise passive CLR memory observations in the complete Performance Yard through six compatible reloads, twelve warm restores and unchanged advancing simulation. Verify complete saves and process closure; distinguish deferred context reclamation from leak evidence. [Findings and limits](docs/MANAGED_MEMORY.md#full-workload-investigation).

## 0.0.182

- Add a passive CoreCLR memory and collectible-context query for reliability investigations. Distinguish current estimates, latest-GC history and weak context observations; preserve saved state and report unavailable observers explicitly. [Contract](docs/MANAGED_MEMORY.md) and [checks](docs/evidence/m2-managed-memory.json).

## 0.0.181

- Publish [Knight: Two Signals](docs/evidence/fixtures/agent-character-intake/README.md), an assisted agent-authored C# game with the complete original CC0 character library, portable source and a publish/adopt/export recipe. Verify a newly compiled module, full native checkpoints and relocated game-service continuation while retaining the failed original fresh attempt. [Results and limits](docs/evidence/m2-agent-character-intake.json).
- Suppress .NET SDK workload-update advertising in pack-build and native-publisher child environments. Preserve caller settings, arguments and original failure propagation; verify the subprocess boundaries on Windows and Linux. [Authoring tools](docs/AUTHORING_TOOLS.md).

## 0.0.180

- Let Windows build children finish within a bounded retirement window before requesting forced cleanup. Preserve cancellation, deadlines, output draining and the separate compiler-server lifetime. [Development jobs](docs/DEVELOPMENT_JOBS.md).
- Expose raw final Windows Job counters through opt-in process inspection, including completed jobs with no termination request. [Checks and limits](docs/evidence/m2-development-retirement.json).

## 0.0.179

- Add explicit development-profile paths and literal command-prefix launches to the Python client, with prelaunch argument validation and unchanged retry/error behavior. [Client guide](docs/PYTHON_CLIENT.md#open-with-development-profiles-or-an-owned-command-prefix).
- Distinguish unsupported world/serve options from missing profile paths. Verify Windows/Linux startup and SDK regressions while retaining the incomplete fresh-agent attempt separately. [Results and scope](docs/evidence/m2-profile-startup.json).

## 0.0.178

- Add read-only posed model bounds with explicit selected-scene and instance-work limits, avoiding vertex-page transfer for whole-model measurements. [Contract and checks](docs/ANIMATION_ASSETS.md#measure-a-posed-model).
- Add opt-in native dimension measurement to both Locomotion Yard launchers while retaining explicit controller and attachment policies. [Workflow](examples/locomotion-yard/README.md#optional-native-dimensions).

## 0.0.177

- Add public headless author, verify and export stages for Locomotion Yard, with project-owned Native AOT gameplay, complete immediate checkpoint restoration, fresh-owner continuation and a relocated bundled game service. [Workflow](examples/locomotion-yard/README.md#author-playtest-and-export-without-a-window).
- Add opt-in bounded raw RPC traces to the Python client, preserving original pipe bytes and failing explicitly on capture errors. Verify the new transport cases and both public character profiles. [Results and scope](docs/evidence/m2-headless-character-workflow.json).

## 0.0.176

- Guard base and animation-donor imports with optional inspected-model fingerprints, returning structured stale-source diagnostics before publication while preserving legacy requests and cooked bytes. [Contract and recovery](docs/ANIMATION_ASSETS.md#bind-imports-to-inspected-original-models).
- Add opt-in source guards to Locomotion Yard, preserve structured errors and inspect the authored profile's actual nodes. Verify native imports and compiled character consumption; retain the Linux fixture deadline failure separately from its focused follow-up. [Results and scope](docs/evidence/m2-model-source-guards.json).

## 0.0.175

- Add an explicit original KayKit Knight profile to Locomotion Yard, retaining its complete 76-take GLB library and creator/license provenance. Preserve the default Kenney FBX workflow and use the same compiled courier gameplay. [Source profiles](examples/locomotion-yard/README.md).
- Verify controller-driven animation, complete moving-fade saves, warm/cold continuation and a relocated standalone Windows game-service export, with explicit host-epoch forecasts and independent file review. [Results and scope](docs/evidence/m2-character-library-locomotion.json).

## 0.0.174

- Extend glTF import with the existing narrow collapsed-UV tangent fallback for geometry without normal maps, preserving valid frames and reporting repaired corners. [Asset profile](docs/ASSETS.md).
- Support 16,384 animation channels across a model's takes while retaining the independent key, joint and package limits. Add exact-boundary, malformed-package and retargeting-budget checks. [Animation profile](docs/ANIMATION_ASSETS.md).

## 0.0.173

- Add bounded Windows authored-world publication retries with exact primary/prepared-byte guards. Preserve public errors, once-only commit ordering and shared storage callers; expose actual retry facts on stderr. [Policy and recovery](docs/WORLD_STORAGE_DIAGNOSTICS.md).
- Pass six controlled service-level retry/conflict cases and twenty fresh runs of the original rapid-write test, including 24 recovered renames. Retain earlier failed checkpoints as separate evidence. [Results and scope](docs/evidence/m2-world-storage-retries.json).

## 0.0.172

- Add Windows world-storage stderr diagnostics with the failed native operation, publication stage and immediately captured error code. Preserve existing JSON-RPC errors, exception messages and commit ordering. [Storage and recovery](docs/WORLD_STORAGE_DIAGNOSTICS.md).
- Verify controlled primary/backup publication failures, unchanged state on rejection, identical-request recovery, receipt replay and cold reopening. Capture a failure in the original write-stress workload at backup publication with Windows error 5; keep the failed regression and the separate successful protocol cohort distinct. [Results and scope](docs/evidence/m2-world-storage-diagnostics.json).

## 0.0.171

- Restore focused mutation schemas through standard nested conditionals, preserving complete selected branches, transaction guards and reserved runtime-contract metadata. Keep conservative handling for references, unfamiliar schemas and branch-level ambiguity. [Discovery guide](docs/WORLD_SERVICE.md#focused-discovery-development).
- Qualify native Windows/Linux discovery and CLI/MCP comparisons: fourteen smaller replies and two restored AnimationRig selections per platform. Pass the corrected sixteen-test Linux cohort with unchanged engine bytes; preserve earlier failed runs and the separate open Windows snapshot-publication issue. [Results and scope](docs/evidence/m2-conditional-discovery.json).

## 0.0.170

- Add opt-in FBX material errors with original source-node/local-slot witnesses, feature labels, bounded names and animation-donor attribution. Preserve existing acceptance, omitted/false errors and successful cooked content. [Guide](docs/FBX_IMPORT.md#locate-an-unsupported-material).
- Qualify Windows native checks and separate Linux diagnostic/old-binary parity, including all seven reason families and seven complete cooked-file byte pairs per comparison. Retain the broader Linux gate's 19/21 result and two discovery assertion failures for a separate follow-up. [Results](docs/evidence/m2-fbx-material-profile.json).

## 0.0.169

- Qualify the full 2,394-entity CoreCLR workflow through twelve save/load cycles, six compatible code reloads, sixteen live scalar/PNG adoptions and fresh-process continuation. Verify over 31 minutes of unpaused play, 76 complete snapshots, 31 exact whole-file/state pairs and 22 complete edit forecasts. [Workflow](docs/PERFORMANCE_YARD_MIXED_RELIABILITY.md).
- Independently join 3,927 original native calls, clean owned process closure and 2,018 OS memory queries and sixty fixed analysis windows. Preserve the separate rehearsal and earlier failures; memory-growth causes, matched recording overhead and the wider Alpha gates remain open. [Results](docs/evidence/m2-mixed-coreclr-reliability.json).

## 0.0.168

- Qualify CoreCLR compilation, failed-build recovery, compatible reload and complete warm/cold saves in the full 2,394-entity Performance Yard. Verify 391 native calls, eight complete checkpoints and five exact saved-file/state pairs. [Workflow](docs/PERFORMANCE_YARD_CORECLR.md).
- Integrate callback counters and a 41-query process-memory timeline through five fixed play intervals. Bound cadence with original request/response envelopes and preserve earlier startup, observer and verifier failures. The longer reliability and Alpha gates remain open. [Results](docs/evidence/m2-coreclr-performance-yard.json).

## 0.0.167

- Add opt-in CoreCLR callback allocation and GC observations with fixed counters, strict bridge negotiation and read-only inspection. Keep diagnostic attempts outside authoritative state, saves and rollback; preserve default loads and the gameplay C ABI. [Guide](docs/MANAGED_CALLBACK_METRICS.md).
- Pass 171 managed helper checks, six Windows native suites and five Linux headless CTests. Independently verify 357 native calls, twenty complete checkpoints and eight exact state pairs, including callback failures, reload and older backends. Preserve failed collectors and full-scene prerequisites without qualifying the wider reliability gate. [Results and scope](docs/evidence/m2-managed-callback-metrics.json).

## 0.0.166

- Add background elapsed-time native play for agents, with a nonfocusable window, no hardware input routed to gameplay, explicit pause/replacement fences and continued simulation while minimized. Preserve existing interactive/replay defaults and foreground measurement eligibility. [Workflow](docs/LIVE_PLAYER.md#background-play-for-agents).
- Pass thirteen Windows CPU executions, 161 background protocol calls and thirteen Linux CPU tests. Verify guarded renderer capture, compiled controls, full save restoration and a separate full Performance Yard run with fresh-process continuation, seven exact saved-file pairs and 29 actual memory queries. Preserve earlier source-preparation and reader failures. [Results and limits](docs/evidence/m2-background-player.json).

## 0.0.165

- Inspect original skin joints, inverse binds and animation-channel metadata through paged source inspection before cooking. Preserve original fingerprints, legacy response shapes and cooked package bytes. [Retarget workflow](docs/ANIMATION_RETARGETING.md#inspect-the-original-sources).
- Add opt-in development-job process observations and Python helper support: retain raw Windows/POSIX termination and cleanup requests while preserving default status, exit projection and retry behavior. [Process semantics](docs/DEVELOPMENT_JOBS.md#process-and-cleanup-observations).
- Pass eight Windows native executions, four new topology groups, legacy retarget checks and three real C# compiler cases. Match 289 complete legacy response pairs and four cooked packages against 0.0.164. All twelve Linux CTests pass; retain the enclosing collector failure caused by oversized negative-test output and separately audit the records. [Results and limits](docs/evidence/m2-source-topology-process-inspection.json).

## 0.0.164

- Add optional CoreCLR resources to the installed authoring pack, with one exact SDK shared by the bridge, game reference and native binding generator. Preserve default v1 packs, native profile fingerprints, guarded publication and complete-inventory validation. [Installed authoring](docs/AUTHORING_TOOLS.md).
- Qualify actual installed compilation, structured-error recovery, compatible reload and full warm/cold saves with the engine checkout pathname unavailable: 697 native calls, seventeen checkpoints and seventeen naturally closed processes. A separate v2 NativeAOT publish/adopt/export/relocated-game route passes 865 calls and eighteen checkpoints. Pass six Windows native suites, eleven Linux headless tests and portable pack checks on both systems; preserve failed preflights and the reader correction. [Results and scope](docs/evidence/m2-installed-coreclr-authoring.json).

## 0.0.163

- Reconcile deferred remote selection after Inspector or live-component drafts resolve. Preserve original-target Apply guards and failed drafts, keep accepted local selections through stale polls, safely clear deleted targets, and block Scene manipulation when selection reads fail. Automatic errors retain a visible Reload recovery path without recursive retries.
- Pass 34 production-linked model scenarios and 302 assertions on Linux and Windows, compile the full Windows editor, and pass four actual managed-editor/native-bridge cases with full authored-state and history checks. Displayed and physical interaction remain separate. [Behavior](docs/DESKTOP_EDITOR.md#current-authoring-controls), [results and scope](docs/evidence/m2-editor-selection-reconciliation.json).

## 0.0.162

- Package the binary C# SDK, component analyzer, binding generator and NativeAOT publisher as relocatable [authoring tools](docs/AUTHORING_TOOLS.md). Native build profiles pin and revalidate the complete pack while preserving existing checkout workflows and retries.
- Qualify an external component game through actual compilation, native callbacks, full save continuation and relocated export with the original checkout path unavailable: 894 calls, eighteen checkpoints and 32 naturally closed processes. Pass Windows/Linux policy checks; preserve earlier failed attempts and unchanged production binaries through the fixture correction. [Results and limits](docs/evidence/m2-installed-authoring-tools.json).

## 0.0.161

- Import supported separate FBX roughness and metalness maps into linear packed channels with independent scalar factors, shared-image reuse and bounded transient/packed image storage. [Supported profile](docs/FBX_IMPORT.md#roughness-and-metallic-textures).
- Pass seven Windows native executions, eighteen Windows protocol tests and fourteen Linux headless CTest entries. Verify exact packed data, rejection without partial edits, repaired imports and cooked reopening with sources absent; preserve 26 older accepted cases across 12 byte-identical packages and all 58 decoded errors. [Results and scope](docs/evidence/m2-fbx-scalar-maps.json).

## 0.0.160

- Add opt-in process-memory query intervals and bounded reliability-harness phase recording in one shared integer clock. Preserve default sampling and native checks; retain partial errors and leave boundary-crossing queries unassigned. [Recording guide](docs/MEMORY_TIMELINE.md).
- Verify typed clocks, identities, limits, legacy behavior and failure handling with portable checks; pass seven actual Windows self-process queries with five assigned intervals and two deliberately crossed boundaries. Game-memory growth and integrated recording overhead remain separate qualification work. [Results](docs/evidence/m2-memory-timeline.json).

## 0.0.159

- Qualify twenty live PNG texture edits at **0.909 s p95**, including native decoding, mip cooking, adoption and fresh rendered verification on the full Performance Yard. Report verifier preparation separately; the preparation-through-verification p95 is 1.426 s.
- Preserve complete game state, original scalar materials and inherited maps through every adoption. Verify missing-package failure, exact state preservation and successful retry after restoration. [Results and scope](docs/evidence/m2-live-texture-iteration.json).

## 0.0.158

- Reserve a bounded full-frame buffer for exclusive BMP captures, avoiding SDL's repeated small reallocations while preserving the serializer, exclusive creation and durable writes.
- Qualify twenty live scalar-material edits in the full Performance Yard at **0.660 s p95**, with exact rendered references and complete saved-state preservation. Pass seven Windows native executions and three cooperative Vulkan window groups. Keep the earlier missed timing budget and report verifier preparation separately. Texture timing and broader Alpha gates remain open. [Results and scope](docs/evidence/m2-live-material-iteration.json).

## 0.0.157

- Qualify twenty real compatible C# edits through the first changed gameplay tick at **2.206 s p95**, meeting the selected three-second warm-iteration target. Preserve all 50 gameplay values and complete current native save state through every reload.
- Retain a separate six-edit guard pilot, actual compiler/image joins, capture checks and natural process closure. The measured native engine is 0.0.156 with retained 0.0.88 managed tooling; broader Alpha gates remain open. [Results and scope](docs/evidence/m2-relay-yard-iteration-156.json).

## 0.0.156

- Let shared CLI requests interrupt voluntary idle-player waits while retaining paced background presentation, owner maintenance and capture invalidation. Keep standalone and desktop polling on their existing paths.
- Pass seven Windows native executions, three real cooperative-window groups and eight Linux headless tests. Compare matched paused shared-host requests with exact saved-state checks; report higher quiet CPU separately. [Results and limits](docs/evidence/m2-cooperative-player-poll.json).

## 0.0.155

- Identify contained external FBX texture-read failures through structured import and source-inspection diagnostics: relative dependency, failure reason, actual size when available, effective byte limit and animation-donor index. Preserve existing path confinement, image budgets and decoding rules. [FBX diagnostics](docs/FBX_IMPORT.md#repair-an-external-texture-dependency).
- Cover missing, empty and oversized dependencies, unchanged authoring/publication on rejection, repair with the original fixture PNG and source-independent cooked-model reopen. Keep unsupported materials, unsafe paths and decode failures under their existing admission rules.

## 0.0.154

- Add opt-in GPU-memory recording to the Performance Yard reliability harness using existing player reports, without extra native requests or changes to gameplay, focus, frame-time and save checks. [Recording guide](docs/PERFORMANCE_YARD_RELIABILITY.md#optional-gpu-memory-recording).
- Retain bounded per-owner/device observations, cache consistency checks, unavailable states, session transitions and terminal reports. Keep diagnostic errors and omissions separate from gameplay results; sampled heap estimates do not qualify peak or resident VRAM. [Checks and scope](docs/evidence/m2-gpu-memory-observations.json).

## 0.0.153

- Qualify a fresh Codex-authored management game through native publication and Windows export, a capacity-four FIFO of real work-unit entities, and retained V1→V2 save upgrades. Publish the original [Beacon Foundry source and world](docs/evidence/fixtures/agent-beacon-foundry/README.md); preserve the earlier failed workflows.
- Independently check complete checkpoint restoration, queue/progress and allocator continuation, warm and cold new-unit completion in source and relocated exports, plus three readable Vulkan captures. The selected three-family agent matrix now has bounded evidence; the broader Alpha gates remain open. [Results and limits](docs/evidence/m2-agent-beacon-foundry.json).

## 0.0.152

- Expose optional Vulkan heap allocation estimates, dynamic budgets, device identity and sample age through native player/capture diagnostics, CLI smoke reports and desktop viewport reports. [GPU memory diagnostics](docs/GPU_MEMORY.md).
- Cache queries on the renderer owner thread with a minimum sampling interval; distinguish unavailable data from measured zero and retain stopped observations. Keep GPU memory telemetry separate from saved state, allocation policy and residency measurements.

## 0.0.151

- Give the generated Windows launcher a native per-user save location keyed by the project identity, with explicit storage overrides and forwarded launch arguments. Keep direct/service launches explicit. [Game saves](docs/GAMEPLAY_SAVES.md).
- Validate the default location before creating its directories and preserve immutable game bundles across play and relocation. Save-image compatibility and explicit upgrade rules remain unchanged.

## 0.0.150

- Expose typed, read-only component and liveness queries through C# `ControlContext`, reusing existing native services. Keep component and lifecycle writes in Tick. [Control reads](docs/CUSTOM_COMPONENTS.md#reads-in-compiled-controls).
- Add a compiled fixture for scalar/array reads, exclusive query pages, same-tick edits, immediate queue refusal, historical receipts and callback rollback. Retain the failed management-game requirement separately. [Results and scope](docs/evidence/m2-control-component-reads.json).

## 0.0.149

- Release [runtime game-session v1](docs/RUNTIME_GAME_SESSION_V1.md), a selected 19-method boundary for runtime state, typed components, spatial queries, compiled logical controls and external saves. Add truthful discovery qualification, frozen request/result manifests, compatibility gates and opt-in packaged Python validation. Keep the existing authoring and prospective workflow contracts separate.
- Qualify unchanged scalar/collection consumers against new source and exported runtimes, three actual discovery contexts, six Windows native suites and 174 portable tests on each OS. Add focused paging, eligibility, recovery-consent and cross-owner retry checks; preserve failed attempts and the supported limits. [Results](docs/evidence/m2-runtime-game-session-v1.json).

## 0.0.148

- Record a fresh Claude-authored repair adventure through native publication, adoption and Windows export; preserve the interrupted earlier trial and all repair attempts. [Original source and task](docs/evidence/fixtures/agent-pumphouse/README.md).
- Independently verify real inventory/mechanism interactions, complete checkpoint restoration before callbacks, cold Welcome Load and New Game retaining saves through source and relocated bundled executables. Join three Vulkan captures to logical UI and retain documented limits. [Evidence](docs/evidence/m2-agent-pumphouse.json).

## 0.0.147

- Require explicit Boolean recovery consent when joining a recovered `save.load` result to its original request in the opt-in Python validator. Preserve response-only checks and historical receipt semantics. [Result contract](docs/WORKFLOW_RESPONSE_CONTRACT.md#request-dependent-results).
- Qualify one genuine retained-game recovery and global-state upgrade through source and actual exported executables, including denied loads, absent-plan retries, an actual pickup and cold continuation. Keep original failed attempts and distinguish exact restoration from checked owner-lifecycle updates after callbacks. [Workflow and evidence](examples/relay-yard/UPGRADING.md#focused-recovery-and-exported-game-consumer).

## 0.0.146

- Finish explicitly rejected stale-generation saves as failed even after durable receipt history rolls over, allowing gameplay to continue. Keep receipt resolution for uncertain publication. [Save behavior](docs/GAMEPLAY_SAVES.md#commit-and-rollback).
- Add compiled missing-load/stale-write checks through the source and actual exported game, including repeated queries, historical retries and subsequent save/restore continuation. Qualify the native repair on Windows and Linux, retain the original defect reproduction and failed preflight. [Results](docs/evidence/m2-save-publication-rejection.json).
- Define Alpha 1 acceptance across three compact game families and both agent clients, with a separate fixed performance workload. [Alpha criteria](docs/ALPHA_ROADMAP.md#qualification-target).

## 0.0.145

- Add the compiled collection fixture and an explicit collection preparation profile, preserving the original scalar workflow. Exercise all five supported capacity-two array element kinds through the actual exported executable. [Workflow](docs/COMPONENT_GAME_WORKFLOW.md#bounded-collection-profile).
- Qualify length changes, typed edits, historical retries, rejected writes, compiled rollback and same-owner/cold restoration over 1,299 native calls. Re-run the original 742-call scalar consumer and preserve the failed pre-compiler publisher attempt. [Evidence and limits](docs/evidence/m2-collection-workflow.json).

## 0.0.144

- Add a reproducible compiled-component workflow: publish the original C# fixture, prepare its typed source project, adopt gameplay and export, then launch the actual bundled executable. [Guide](docs/COMPONENT_GAME_WORKFLOW.md).
- Qualify nonempty scalar components, Tick-driven save/load, cold restoration and four failed-callback rollback checks across source and readonly game services. Validate 715 selected successful results from 742 native calls; preserve failed preparation and evaluation attempts. [Results and limits](docs/evidence/m2-compiled-component-workflow.json).

## 0.0.143

- Add opt-in Python result validation for 21 runtime/component/UI/save methods, with strict wire types, dynamic schema context, compact selectors, exclusive pagination and historical retry/replacement boundaries. Preserve the distinction between canonical runtime schemas and original embedded gameplay declarations. [Contract](docs/WORKFLOW_RESPONSE_CONTRACT.md).
- Qualify the candidate against 65,293 selected recorded successes and 31 new portable consumer tests on Linux and Windows. Four focused native captures cover missing result families, nineteen expected errors and active/stopped save restoration, with natural Windows Job closure. Broader stable API and unobserved variant gates remain open. [Results](docs/evidence/m2-workflow-response-contract.json).

## 0.0.142

- Add a prospective compatibility checker for 21 runtime/component/UI/save request schemas in three discovery scopes. Preserve complete selected schemas, exact metadata and explicit reference context; reject malformed projections cleanly. This does not release a broader stable API. [Contract and scope](docs/WORKFLOW_API_COMPATIBILITY.md).
- Validate integer gameplay tick/revision guards before retry lookup, rejecting float-equal malformed retries while preserving valid historical results. Verify retained Native AOT gameplay and freshly compiled CoreCLR components, including rollback, saves and 100 reloads. [Qualification](docs/evidence/m2-workflow-request-compatibility.json).
- Correct the skinning guide's stale animation, motion-history and frame-execution limits, linking the existing qualified profiles.

## 0.0.141

- Add optional authored shadow-filter selection with per-capture/player overrides and effective diagnostics. Existing worlds retain point filtering when the field is absent; new project starters explicitly use fractional filtering, 1024-pixel maps and lower Sun bias.
- Compare 25 NVIDIA and 10 AMD character captures across forward/deferred paths, with ten exact-pixel comparisons including two retained-engine baselines. Visual inspection finds smoother edges and closer contact in this controlled scene. Forward timing stays within the fixture ceiling; deferred timing remains inconclusive.
- Verify the retained compiled Switchback game with the authored preset through thirteen gameplay groups in its source project and exported readonly service, including complete save comparisons. Preserve two failed evaluation-wrapper attempts. [Results and scope](docs/evidence/m2-shadow-environment-preset.json).
- Verify seven NVIDIA native-presentation captures across three paused player generations and one same-HWND hosted viewport, including filter inheritance/overrides, frozen runtime images and exact authored restoration through explicit transactions.

## 0.0.140

- Retain Python client and process-transport close failures in a read-only `cleanup_error` property so callers can inspect cleanup diagnostics without replacing an active body exception. Successful later closes preserve the last observed failure; process closure remains a separate observation.
- Add thirteen cleanup tests to the existing client contract suite and update the [owned-host cleanup recipe](docs/PYTHON_CLIENT.md#explicitly-close-a-host-you-own) to keep completion data outside exceptions. All 49 client tests pass on Linux and Windows with native 0.0.134; the Windows Job closes naturally without forced cleanup. [Results and limits](docs/evidence/m2-python-cleanup-diagnostics.json).

## 0.0.139

- Record a second fresh agent-authored Switchback workflow, preserving nine naturally closed failed script attempts and every previous workflow verdict. Independently verify thirteen gameplay groups, full checkpoint continuation and a relocated readonly game service.
- Verify separate Ready/Idle/Run Vulkan observations with declared original source paths unavailable. Distinguish native 0.0.134, Python client/source references 0.0.138 and this evidence checkpoint; retain bounded scope and remaining Alpha limits. [Results](docs/evidence/m2-agent-switchback-fresh-repeat.json).

## 0.0.138

- Add explicit Python `shutdown_host()` for authorized shared headless hosts, using the native empty-parameter request. Client close still detaches; host acknowledgement and process exit remain separate observations.
- Verify nineteen client/lifecycle tests on Linux and Windows, including rejected shutdown parameters, standalone scope rejection, usable clients after errors and natural shared-host exit. Add an [owned-host cleanup recipe](docs/PYTHON_CLIENT.md#explicitly-close-a-host-you-own). [Results](docs/evidence/m2-python-host-shutdown.json).

## 0.0.137

- Preserve [another independently authored Switchback implementation](docs/evidence/fixtures/agent-switchback-repeat/README.md) and verify thirteen gameplay groups against its source project and actual relocated readonly game service, with complete save continuation and cold owners. The original fresh workflow remains failed; the repeated-workflow Alpha gate stays open.
- Qualify Ready/Idle/Run Vulkan captures while the original provider case and evaluator project paths are unavailable, then restore both trees byte-for-byte. Preserve the failed relocation-gate attempt and distinguish the native 0.0.134 runtime from source checkpoint identities. [Evidence and limits](docs/evidence/m2-agent-switchback-repeat.json).

## 0.0.136

- Add [retired build storage maintenance](docs/BUILD_STORAGE.md) with report-first inspection, exact reviewed plans and guarded removal of generated compiler objects/PCH. Preserve sources, assets, reports and binaries; require explicit retirement and no live consumers.
- Verify 24 Linux and 21 Windows temporary-filesystem tests, with three Windows symlink-privilege skips covered on Linux. Register the bounded `retired_build_storage` CTest for Python 3.11+. [Results and limits](docs/evidence/m2-build-storage.json).

## 0.0.135

- Rebuild the published fresh Switchback C# and project unchanged with the current SDK and Native AOT publisher. Verify the new module through thirteen independent gameplay groups, 21,990 native RPCs and complete save continuation using native 0.0.134. [Results](docs/evidence/m2-agent-switchback-fresh-rebuild.json).
- Retain the host processor architecture in isolated qualification profiles so `.NET --info` can initialize correctly. Preserve the failed diagnostic and rejected non-clean SDK preflight alongside successful compiler, profile and gameplay receipts.

## 0.0.134

- Explain native-player readiness and pause conditions through cached state, nullable focus/drawable observations and retained terminal snapshots. Read without polling, device queries or playback changes. [Contract](docs/LIVE_PLAYER.md#readiness-and-pause-conditions).
- Keep initialization and control acknowledgements coherent with their readiness snapshots. Retried control commands preserve their original state, including after the player stops; update the stale first-poll status detail after initialization/presentation.
- Verify five Windows native suites, three Linux non-rendering suites and authoring-core identity on both platforms. Qualify the actual compiled UI/save-load workflow and 32 advancing replay observations. [Results](docs/evidence/m2-player-readiness.json).

## 0.0.133

- Retain method, correlation and detached request context on Python `RpcError`, preserving native code/message/data and existing exception formatting. Keep recovery explicit without automatic retries, discovery or parameter rewriting.
- Verify 32 client tests on both Windows and Linux, including actual process/native error recovery. Build the 0.0.133 SDK wheel with exact qualified modules/resources and check isolated native use. [Diagnostics contract and results](docs/evidence/m2-python-rpc-diagnostics.json).

## 0.0.132

- Add [live displayed UI inspection](docs/PLAYER_UI_OBSERVATION.md) with native pixel bounds, ancestor clipping, computed font size and sampled hittability. Keep immutable last-presented frame tags distinct from current runtime state, with exact ownership and optional optimistic Tick/UI guards.
- Share retained UI control storage across the document and presenter. Verify native DPI/clipped targets, immutable old frames and storage lifetime, plus discovery/MCP checks on Windows and non-rendering Linux.
- Qualify actual AMD compiled UI controls/save-load and NVIDIA unattended replay observation: 32 unpaused reads advance with native C# UI updates, reject stale guards and close cleanly. [Results and limits](docs/evidence/m2-player-ui-observation.json).

## 0.0.131

- Add a [fresh agent-authored Switchback implementation](docs/evidence/fixtures/agent-switchback-fresh/README.md) with original C# bytes, selected CC0 content and portable build/adopt/export instructions. Its original supervisor passes after recorded repairs in one provider session; retain the earlier failed workflow verdicts.
- Pass thirteen independent gameplay groups and 21,990 native RPCs with nine complete version-9 checkpoints and five typed-exact state comparisons. Check the actual exported game service with the original project unavailable using the retained Windows 0.0.128 engine. [Evidence](docs/evidence/m2-agent-switchback-fresh.json).
- Support separate pickup/hit cue metadata and actual native save-status UI in the verifier. Qualify source-unavailable Ready/Idle/Run Vulkan observations with native clip/time/body/GPU checks, preserving failed presentation/observer/plan attempts and strict complete snapshot comparisons.

## 0.0.130

- Publish [Switchback Range](docs/evidence/fixtures/agent-switchback/README.md), an agent-authored first-person game combining crouch clearance, camera-based shots, a weighted animated target, independent world/viewmodel ADS, reloads, compiled menus and checkpoints. Preserve the original C# source, licensed cooked assets and portable build/adopt/export instructions.
- Add an [independent native verifier](tests/agent_switchback_oracle.py). Rebuild the public fixture and pass thirteen gameplay groups, complete save restoration and cold-owner continuation using the retained Windows 0.0.128 engine. Preserve failed fresh-agent workflow verdicts separately from the corrected receipt audit and independent game checks. [Results](docs/evidence/m2-agent-switchback.json).
- Run all thirteen groups against the relocated bundle through its actual read-only game service after removing owned build-source paths; verify Vulkan skinning/captures and retain the failed authoring-route relocation check. Add fifteen portable evidence/content regressions.

## 0.0.129

- Include SDL’s bundled yuv2rgb BSD notice and the selected HIDAPI BSD terms in installed runtimes and exported games. Retain the original upstream notice bytes and reject missing or changed pinned notices during configuration.
- Verify actual CMake installation and Windows native game export/inspection with the additional notices. [Results](docs/evidence/m2-sdl-runtime-notices.json).

## 0.0.128

- Add [native project gameplay adoption](docs/PROJECT_GAMEPLAY_ADOPTION.md): verify and copy compiled artifacts, update manifests with exact hash guards, and retain durable receipts for restart recovery and safe historical retries.
- Expose profile-scoped project inspection and adoption through the world service and separate MCP build consent. Preserve the existing gameplay ABI and keep running-module activation separate.
- Support long Windows adoption paths and bounded directory-publication retries with ownership/content checks and no replacement. Verify compiled game/save continuation, relocated export inspection and actual sharing-denial recovery. [Results](docs/evidence/m2-project-gameplay-adoption.json).

## 0.0.127

- Add [Traversal Yard](examples/traversal-yard): a first-person C# game combining steps, crouch clearance, a moving lift, three beacon objectives, camera zoom, an imported animated courier and checkpoints.
- Complete the course through semantic inputs on CoreCLR and Native AOT, preserve full save continuation and compatible development reload, and verify a relocated Windows export with rendered playback and cooked-world Save/Load. [Results](docs/evidence/m2-traversal-yard.json).
- Correct installed runtime declarations to the current 336-byte services prefix and available gameplay features; reject stale metadata with fifteen file-only regressions. Document building the desktop bridge and stripping shipping symbols without changing executable code or loaded data.

## 0.0.126

- Add opt-in native character locomotion for steps, walkable slopes, floor following and supported kinematic platforms. Preserve the existing controller backend when the profile is omitted. [Contract](docs/CHARACTER_LOCOMOTION.md).
- Report resolved movement independently of integration intent; retain obstruction-safe stance, planar root-motion controls, query-body ownership and complete batch rollback.
- Preserve logical motor pose and both velocity states in strict version-9 snapshots, with shape-first restoration and cold continuation checks. Use existing C# character services without a new ABI extension.

## 0.0.125

- Add opt-in crouch/stand with foot-preserving capsule changes, physical clearance before standing, persistent blocked-stand retries and controlled camera height. [Contract](docs/CHARACTER_STANCE.md).
- Expose guarded stance reads and staged C# controls through schema revision 93 and the append-only 336-byte epoch-7 services prefix. Preserve actual posture and capsule shape through version-8 saves and complete batch rollback.
- Pass 25 native suites, 92 compiled ABI checks, CoreCLR/Native AOT gameplay and 40 AMD/NVIDIA captures with 20 pixel-identical authored-camera comparisons. [Results](docs/evidence/m2-character-stance.json).

## 0.0.124

- Add opt-in native FOV presentation between committed ticks, with independent world/viewmodel lenses, precise reset boundaries and exact frozen rendering receipts. [Contract](docs/PLAYER_LENS_PRESENTATION.md).
- Add atomic `player.capture_current` for unpaused observation, preserving ownership/revision guards, immutable results and retries; retain required exact-tick `player.capture`.
- Pass 24 native CPU suites and qualify 48 AMD/NVIDIA forward/deferred images with 24 exact reference pairs, including eight unpaused fractional captures. [Results](docs/evidence/m2-player-lens-presentation.json).

## 0.0.123

- Add stateless C# `CameraFovTransition` for saved, fixed-tick ADS easing, exact endpoints and position-continuous interrupted transitions. [Contract](docs/CAMERA_LENSES.md#fixed-tick-ads-easing).
- Allow guarded camera-lens reads while the interactive player runs; retain pause requirements for direct runtime mutation.
- Pass 22 native suites and 88 compiled SDK/ABI checks; qualify rollback, mid-transition reload, fresh saved continuation and 32 exact AMD/NVIDIA interactive/reference captures. [Results](docs/evidence/m2-camera-zoom.json).

## 0.0.122

- Add persistent world/viewmodel lens controls for gameplay zoom, with atomic tick staging, rollback and camera-instance lifecycle handling. [Contract](docs/CAMERA_LENSES.md).
- Expose guarded agent reads and independent C# `camera_lens_v1` through schema revision 91 and the append-only 320-byte epoch-7 services prefix.
- Compose player FOV preferences with gameplay magnification; identify effective lenses in renderer receipts and preserve them through version-7 camera snapshots and explicit save upgrades.
- Pass 22 Windows native suites, 83 compiled ABI checks, CoreCLR/Native AOT gameplay and 16 exact AMD/NVIDIA reference captures. [Results](docs/evidence/m2-camera-lenses.json).

## 0.0.121

- Add independent foreground MSAA with explicit arithmetic HDR/coverage resolve before tone mapping, preserving default one-sample output.
- Expose strict `viewmodel_samples` capture/player options and native CLI controls through schema revision 90; validate device support, resource ownership and budgets. [Contract](docs/VIEWMODELS.md).
- Pass nineteen Windows native suites, four API groups, 349 valid render graphs and 632 rejected mutations.
- Qualify 54 AMD/NVIDIA captures across forward, deferred and FSR Quality, including quarter-coverage edges, empty foregrounds and 24 byte-identical previous-version images. [Results](docs/evidence/m2-viewmodel-msaa.json).

## 0.0.120

- Add optional Camera viewmodel lenses and explicit CameraDraw bindings for first-person arms/weapons and camera-hidden bodies, with atomic graph validation and instance remapping.
- Render foreground with separate FOV, self-depth and clustered lighting; composite after world resolve/reconstruction in linear HDR before tone mapping. Preserve world-only products and body shadows.
- Retain frozen lens, membership and resource identities across animation, saves and live material/texture edits; include exact camera-draw descriptors in rendering receipts. [Contract](docs/VIEWMODELS.md).
- Pass nineteen Windows native suites, four API groups and 130 GPU captures covering both adapters, forward/deferred, explicit world MSAA/FSR recipes and paused live-player adoption. [Results](docs/evidence/m2-first-person-viewmodels.json).

## 0.0.119

- Add frozen planar root-motion bindings with Extract diagnostics or Character locomotion through native collision, gravity and jump handling.
- Unwrap loop intervals, blend transition velocities and strip composed planar movement before IK; preserve mounted pivots, instance remapping and complete rollback.
- Expose committed observations and staged C# enable controls through independent `animation_root_motion_v1`, appending the 304-byte epoch-7 services prefix. Root-configured worlds use nested animation-state v5. [Contract](docs/ROOT_MOTION.md).
- Pass sixteen Windows native suites, ten root-motion groups, three API groups, 80 compiled ABI checks, actual CoreCLR/Native AOT consumers and four exact GPU reference comparisons. Record the durable contact-cache limitation separately from accepted reconstructed-state continuation. [Results](docs/evidence/m2-root-motion.json).

## 0.0.118

- Add frozen native two-bone IK chains with world/rig targets, pole controls, weights and deterministic reach handling after base animation and masked layers.
- Expose committed IK observations and staged C# controls through independent `animation_ik_v1`, preserving earlier epoch-7 services prefixes; extend the required prefix to 288 bytes. [Contract](docs/TWO_BONE_IK.md).
- Preserve instance remapping, corrected skin/HitRegion poses, complete rollback and fresh durable continuation with nested animation-state version 4 only for IK worlds.
- Pass fifteen Windows native suites, nine IK groups, three API groups, 79 compiled ABI checks, actual CoreCLR/Native AOT consumers and four exact GPU reference comparisons on AMD and NVIDIA. [Results](docs/evidence/m2-two-bone-ik.json).

## 0.0.117

- Add frozen query-only HitRegion spheres, boxes and capsules with self/ancestor owners and explicit names, including remapped hierarchical instances.
- Add composite committed-pose hit tests with exact affine intersections, physics occlusion, independent owner-proxy filtering and deterministic ties; preserve existing raycasts and collision response.
- Negotiate independent `hit_regions_v1` for C# Tick queries through a 272-byte epoch-7 services prefix, preserving earlier ABI prefixes. [Contract](docs/HIT_REGIONS.md).
- Pass twelve Windows native suites, seven hit-region groups, four API groups, 78 compiled ABI checks and actual CoreCLR/Native AOT animated-query, rollback and fresh-save continuation. [Results](docs/evidence/m2-hit-regions.json).

## 0.0.116

- Add optional explicit `node_map` correspondence to `reference-rotation-v1` for differently named imported character and animation nodes.
- Require 1–1,024 bijective original-index pairs covering skin and selected-channel ancestry with exact direct-parent/root correspondence; preserve omitted-map behavior and original-model fingerprint guards.
- Preserve target geometry, defaults and inverse binds through target-shaped conversion; selected position deltas continue to use donor IDs. [Contract](docs/ANIMATION_RETARGETING.md#map-differently-named-nodes).

- Pass five Windows native suites, eleven retarget groups and eight import tests with no skips, including original licensed character regressions. [Results](docs/evidence/m2-animation-node-map.json).

## 0.0.115

- Add optional named digital actions to v3 input profiles, scripted input and replay, preserving legacy bindings and defaults.
- Deliver held state and first-tick press/release edges to marked C# gameplay; preserve quick taps, neutral absence and complete batch rollback.
- Negotiate independent `input_actions_v1` through the SDK, bridge, generator and native publisher with a 264-byte services prefix, preserving epoch 7 and earlier prefixes.
- Pass ten Windows native CPU groups, 77 compiled ABI checks, actual CoreCLR/Native AOT hitscan and save continuation, and forward/deferred player replay matching the full headless checkpoint. [Results](docs/evidence/m2-input-actions.json).

## 0.0.114

- Add guarded live adoption of all five PBR texture maps, samplers and normal/occlusion strengths on existing authored drawables, preserving gameplay and original geometry/rig owners.
- Preserve imported-map inheritance, explicit null clears and component removal; admit only selected texture dependencies and precisely associated provenance changes.
- Share scalar material epochs, exact retry receipts, save baselines and renderer acknowledgements through schema revision 83.
- Pass nine Windows native checks, 106 forward/deferred hardware captures, continuous-player replacements and retained C# game completion with exact fresh restore. [Results](docs/evidence/m2-live-textures.json).

## 0.0.113

- Add explicit guarded adoption of authored PBR scalar changes on selected existing drawables, preserving the running owner, supported live state and immutable asset owners.
- Separate native acceptance from exact renderer observation/submission/presentation receipts; bind captures and saves to the material epoch through schema revision 82.
- Preserve durable adopted baselines and exact retries; reject unrelated authoring, pending saves and stale guards.
- Pass eight Windows native checks, 52 scalar-material captures across both render paths, same-window paused/running edits and retained C# game continuation through fresh restore. [Results](docs/evidence/m2-live-materials.json).

## 0.0.112

- Add explicit version-3 save-upgrade plans for new custom component types, defaulted only on approved original authored entities still live in the checkpoint.
- Bind new types to exact target fingerprints; preserve existing state and reject unlisted types, unsupported membership changes and nondefault target values. Expose separate addition reports through schema revision 81.
- Pass eight native checks and a retained Windows CoreCLR game upgrade: verify defaults before callbacks, finish the objective, save and restore in a fresh process. Retain 4,292 lossless native request/result/error rows. [Results](docs/evidence/m2-defaulted-component-additions.json).

## 0.0.111

- Add independent cast/receive shadow controls to primitive, static and skinned drawables, preserving default behavior and frozen runtime values.
- Exclude cast-disabled objects from shadow candidates while retaining camera visibility; expose strict optional Boolean fields through schema revision 80.
- Pass four native suites and 108 GPU captures across both render paths and filters; preserve 32 prior default images and 12 explicit-default controls exactly. [Results](docs/evidence/m2-renderer-shadow-controls.json).

## 0.0.110

- Use the normal-biased receiver position consistently when selecting point-light shadow-map faces, preventing light leaks at cube-face boundaries.
- Verify both filters through 64 before/after captures, preserving 24 control bitmaps exactly; pass 49 forward shadow-regression captures and retain a public mirrored-seam test. [Results](docs/evidence/m2-point-shadow-face.json).

## 0.0.109

- Add a bounded Python evidence journal that appends settled records and reconstructs the complete evidence once, with strict typed equality and finite storage limits. [Usage](docs/EVIDENCE_JOURNAL.md).
- Retain pending replies, errors, duplicate records and failed-run metadata; keep persistence success separate from the recorded experiment's outcome.
- Pass 25 journal regressions on Linux and Windows; verify the fresh Windows build, native development contracts and real SDK success, failure and repair. [Checks](docs/evidence/m2-evidence-journal.json).
- Record one fresh native 0.0.108 Relay Yard cohort with 20 real compatible edits, 25 build jobs and complete state/first-Tick checks. End-to-end p95 is 3.004 seconds, still above the three-second target; this is not a matched performance comparison. [Qualification](docs/evidence/m2-iteration-journal.json).

## 0.0.108

- Add Python client helpers for inspecting and waiting for accepted build jobs, with compact progress reads and finite polling budgets.
- Preserve native terminal outcomes and compiler metadata; retain detached timeout context without implicit cancellation, retries or reconnection.
- Check strict lifecycle, deadline and error contracts on Linux and Windows. Verify checkout and installed-wheel clients through six real Windows SDK success, syntax-failure and repair builds against native 0.0.107. [Qualification](docs/evidence/m2-python-development-jobs.json).

## 0.0.107

- Add compact single-job inspection with strict optional `include_output`, preserving full responses by default and keeping errors, verified results and compiler ownership metadata.
- Avoid copying raw diagnostic tails during native summary polling; keep worker lifecycle, cancellation and retry behavior intact.
- Verify seven Windows contract/SDK cases and focused discovery guards, including exact full-to-compact projections. [Qualification](docs/evidence/m2-compact-development-poll.json).
- Record complete 0.0.106 iteration comparisons: batched observation reaches p95 3.759 seconds while preserving the checked state; the three-second target remains open. [Results](docs/evidence/m2-iteration-comparison.json).

## 0.0.106

- Handle ordinary verbose compiler invocation and response-file lines in structured diagnostics, with finite 128 KiB stream and 64 KiB line limits.
- Preserve explicit incomplete reports for truncated, malformed or over-limit input; check boundaries and errors following verbose output.
- Verify Windows/Linux parser regressions and fresh owned-compiler success, syntax failure and repair. [Qualification](docs/evidence/m2-diagnostics-budget.json).

## 0.0.105

- Add explicit owned Windows compiler sessions to C# build jobs, preserving isolated defaults and ordinary MSBuild project/generator behavior.
- Report process reuse separately from correlated owned-compiler/Csc evidence, with bounded diagnostics and worker-owned lifetime.
- Complete compiler retirement before publishing cancellation, timeout or failed verification; preserve retry identity and already-written artifacts.
- Recover a naturally expired compiler cache before launching the next build, after verifying cleanup and unchanged tools.
- Verify ten real SDK jobs, queued and late cancellation, healthy shutdown and five native contract groups. [Compiler contract and evidence](docs/DEVELOPMENT_JOBS.md#optional-owned-windows-compiler).

## 0.0.104

- Add an explicit dependency-restore option to C# compile jobs, preserving ordinary builds by default and allowing prepared projects to select `--no-restore`.
- Guard the option's type and retry identity, and expose it through schema revision 77.
- Verify native contracts and five real Windows SDK builds, including genuine missing-restore and syntax failures. [Build policy and qualification](docs/DEVELOPMENT_JOBS.md#dependency-restore-during-c-iteration).

## 0.0.103

- Add `--save-write-mode synchronous|background` to native game launch and serving, with strict admission and matching CLI discovery.
- Pump background save completion during player polling, including paused polls, without advancing gameplay or waiting for storage.
- Report any pending gameplay save at the final blocking-play boundary; retain synchronous defaults and original retry outcomes.

## 0.0.102

- Add opt-in background gameplay save writes, capturing one immutable checkpoint and publishing storage results on the owning engine thread.
- Continue fixed ticks and ordinary UI callbacks while the write is pending; retain the original save boundary, Busy admission, mutation guards and receipt recovery.
- Keep synchronous writes as the default and reject background mode in zero-worker reference configurations.

## 0.0.101

- Add Python SDK pagination for registered runtime components, preserving all runtime guards, source boundaries, native membership and selected fields across pages.
- Reject boolean and floating-point read guards in otherwise successful core replies, preserving request context and transport usability.
- Check the SDK on Linux and Windows and verify checkout/wheel queries against 65 real native components, including stale-read rejection without retry. [SDK contract and qualification](docs/PYTHON_CLIENT.md#traverse-registered-runtime-components).

## 0.0.100

- Fix development-job cleanup deadlocks by releasing verifier captures outside the worker mutex. Keep capture construction and failed-admission cleanup outside the mutex too.
- Add a bounded regression using real children and a gated verifier, checking reentrant inspection, cancellation and suppression of successful results.

## 0.0.99

- Add opt-in fractional shadow filtering with observable mode selection across captures and native play. Preserve the default filter, map allocation and receiver bias.
- Compare 33 captures per mode with actual skinned runtime poses: all reference images match the previous engine, and shadow-disabled images remain exact between filters. [Comparison and reproduction](docs/SHADOWS.md#controlled-character-comparison).
- Verify both modes through real paused player windows, including pose preservation, capture retries and clean shutdown.
- Pass selected native contracts and record the remaining GPU-cost, moving-scene and broader light-type qualification limits. GI, RTAO, caching and physical soft shadows remain separate work.

## 0.0.98

- Record 1,801 cumulative seconds of native-clock Performance Yard play through 40 exact save/load cycles and a separate fresh-process continuation. Preserve the earlier failed attempt and its unknown cause.
- Add bounded paused and terminal diagnostics to the reliability verifier, with raw frame/memory evidence and exact retry checks. [Results and reproduction](docs/PERFORMANCE_YARD_RELIABILITY.md).
- Qualify 20 real compatible C# edits, complete state preservation, rejected-code recovery, explicit scene restart and original-image save restoration. End-to-end p95 is 7.60 seconds, exceeding the three-second target. [Results and reproduction](docs/RELAY_YARD_ITERATION.md).
- Record exact tested-engine and tooling lineage separately from the source checkpoint; the full Alpha qualification remains open.

## 0.0.97

- Retain a bounded native slow-poll history with current and preceding CPU stages, clock observations, viewport resize work and separate audio device timings.
- Add guarded, read-only `player.diagnostics.inspect` with terminal observations retained after the native window closes. Preserve interactive clock policy, GPU timestamp admission and gameplay/save formats.
- Add the compiled Performance Yard reliability harness with complete checkpoint comparisons, immediate retries, current preferences and fresh-process continuation checks.
- Record the first longer attempt as failed: 23 exact restore cycles precede a clock stall in cycle 24. Preserve raw timing/memory observations and the unknown viewport-change cause. [Reproduction and scope](docs/PERFORMANCE_YARD_RELIABILITY.md).
- Clarify planned character-shadow quality, cache invalidation, per-instance controls, GI and optional RTAO.

## 0.0.96

- Read current native camera and lighting values without rebuilding geometry or animation skin palettes for every player report. Preserve cached report boundaries, rendering and the JSON contract.
- Share camera validation with full scene snapshots and test moving lights, independent lenses, owned observations, checkpoint continuation and invalid cameras.
- Compare the unchanged interactive Performance Yard workload on both laptop GPUs, retaining raw frame/memory observations and timing-budget results. [Results](docs/evidence/m2-camera-observation.json), [reproduction](docs/CAMERA_OBSERVATION.md).
- Recheck native runtime, authoring, shared-player, live-preference and repeated checkpoint behavior.

## 0.0.95

- Reduce GTAO work with a direct front-facing integral and removal of unused neighbor normal reads under the renderer-owned G-buffer producer contract. Preserve resolution, quality settings, sample counts and filtering.
- Add paired reference/candidate captures with fixed image/probe budgets, pinned geometry/content and exact AO-disabled image checks on both laptop GPUs.
- Measure lower AMD AO and total GPU cost in the unchanged Performance Yard workload. Preserve the remaining p95 budget miss, NVIDIA cadence results and earlier candidates without meaningful AMD gains. [Results](docs/evidence/m2-ao-optimization.json).
- Recheck native contracts and the original AO integration, reconstruction and UI fixtures without relaxing their visual assertions. [Guide and reproduction](docs/AMBIENT_OCCLUSION.md).

## 0.0.94

- Add Performance Yard: an API-authored workload retaining Relay Yard's compiled gameplay, imported character, navigation, UI and licensed audio, with additional rigs, geometry, lights and physics bodies.
- Add an opt-in compiled navigation circuit with saved counters for committed movement, path plans and complete laps; run on the normal native clock without per-tick RPC or replay.
- Add a Windows workload benchmark that records raw frame/GPU/memory data, actual focus, owning-monitor mode and power source. Keep functional integrity and timing budgets separate. [Workload and reproduction](examples/performance-yard/README.md).
- Qualify genuine Windows Native AOT gameplay and one-minute combined workload measurements on NVIDIA and AMD. Preserve the AMD timing misses, raw observations and short-run limits. [Evidence](docs/evidence/m2-performance-yard.json).

## 0.0.93

- Add guarded native frame captures with immutable paging, raw present-return cadence, overlapping CPU wall stages and per-submission GPU outcomes.
- Drain actual GPU work before freezing; retain explicit overflow, failed samples and capture/save/resize/pause interventions without changing existing profiler behavior.
- Add a Windows process-memory sampler with pinned process identity, separate resident working-set/private-commit counters and bounded partial results.
- Qualify one/two-slot rendering, resize, captures, overflow and memory observations on NVIDIA and AMD GPUs. Representative gameplay performance remains a separate gate. [Guide](docs/FRAME_PERFORMANCE.md), [evidence](docs/evidence/m2-frame-performance.json).

## 0.0.92

- Publish DEPOT RUN: retained agent-authored C#, native scene/UI, licensed cooked character/audio and portable exercise rules.
- Add an independent verifier for ordered controller gameplay, complete same/fresh-process checkpoints, native artifact/bundle inventories and compiled Begin resumption.
- Qualify Windows Native AOT gameplay and relocated source-free export using the measured 0.0.91 engine; repeat against the public fixture/verifier.
- Preserve the incomplete first attempt, explicit owner recovery and verifier failures alongside successful checks. [Reproduction](docs/evidence/fixtures/agent-depot/README.md), [evidence](docs/evidence/m2-agent-depot.json).

## 0.0.91

- Add owner-configured native C# publication and game export jobs, with fixed tools, complete child environments, guarded relative paths and retry receipts.
- Verify artifacts and bundle inventories on the worker before reporting success; return compact hashes and target information without blocking world queries.
- Require the separate MCP `poima_build` tool for compile, publish and export submissions. World editing permission does not authorize build jobs. [Contract](docs/DEVELOPMENT_PROFILES.md).
- Qualify genuine Native AOT publication and compiled callbacks on Windows and Linux, Windows game export, standalone/shared profile startup and native contract regressions. Preserve failed attempts and platform limits. [Evidence](docs/evidence/m2-development-profiles.json).

## 0.0.90

- Native development jobs can receive a complete per-job environment, including an explicitly empty one, without changing the host environment. Validate Unicode, duplicate names and size bounds before accepting work. [Contract](docs/DEVELOPMENT_JOBS.md#per-job-environments).
- Native gameplay publishing disables persistent compiler and MSBuild servers for supervised publication.
- Qualify real matching-host SDK builds, Native AOT publication and compiled callbacks through the worker with selected linker/cache variables. [Evidence](docs/evidence/m2-development-environment.json).

## 0.0.89

- Fix Native AOT publication for games referencing the distributed gameplay SDK DLL: generated bindings use the SDK copied by the selected game build.
- Reject SDK references that disable copying with an actionable error before native generation or artifact publication.
- Add matching-host regression checks for DLL and project references, genuine native Tick/Control execution and missing-copy rejection. Document the [publishing contract](docs/NATIVE_GAMEPLAY.md#publish). [Evidence](docs/evidence/m2-native-sdk-reference.json).

## 0.0.88

- Add licensed Relay Yard pickup, denial, arrival, completion and displacement-driven footstep cues, using permanent emitters and saved scalar cadence components.
- Preserve original Kenney CC0 sounds, licenses and hashes; add pinned offline conversion and validated native import/provenance/export closure.
- Verify genuine Native AOT playthroughs, active-cue fresh-process saves and continuous offline/WASAPI mixer parity on both laptop GPUs; verify source-free exported continuation with exact audio state.
- Keep existing global persistence IDs and native gameplay services unchanged; document the separate audio scene/save cohort and [runnable checks](examples/relay-yard/README.md#optional-licensed-audio). [Evidence](docs/evidence/m2-relay-yard-audio.json).

## 0.0.87

- Fix saves after removing played runtime sound emitters: preserve surviving voices and the monotonic allocator through gaps or completely retired history.
- Verify real spawn/play/despawn, relocated fresh-process restoration, rejected sound-batch rollback and continued handle allocation on Windows and Linux; retain the previous-build failure reproduction.
- Recheck native audio output on both laptop GPUs and retained Relay Yard save upgrades. Document [emitter lifetime and saves](docs/AUDIO_EVENTS.md#removing-emitters-and-saving). [Evidence](docs/evidence/m2-sound-retirement.json).

## 0.0.86

- Add persistent IDs to Relay Yard's 49 existing state fields and an explicitly defaulted checkpoint version, preserving its native services prefix.
- Verify actual retained 0.0.85 checkpoints against separately compiled targets on Windows and Linux: exact-source restoration, denied updates, explicit hash-bound upgrade, complete native-state preservation, real game completion and fresh-process target saves.
- Compare exact same-tick source/target Vulkan pixels with positive imported weighted geometry on both laptop GPUs; re-qualify the updated source-free exported game on both GPUs.
- Document the [gameplay/content/save boundary](docs/ALPHA_GAMEPLAY_PROFILE.md) and [retained-game update workflow](examples/relay-yard/UPGRADING.md), with explicit compatibility limits and preserved failed attempts. [Evidence](docs/evidence/m2-relay-yard-upgrade.json).

## 0.0.85

- Add Relay Yard: a complete small C# game with native first-person pickups, imported Idle/Run courier navigation, compiled menus, current preferences and checkpoints.
- Add genuine Native AOT playthrough checks for Windows and Linux, including negative interaction, repeated saves, exact partial restoration, stale guards and objective completion.
- Qualify source-free Windows export and fresh-process continuation on both laptop GPUs, with native frame observations, retained failed attempts and a documented [playbook](examples/relay-yard/README.md). [Evidence](docs/evidence/m2-relay-yard.json).

## 0.0.84

- Keep the interactive native player alive beyond 32 checkpoint restores while preserving input release, paused continuation, current preferences and restored-controller validation.
- Share replacement diagnostics across initialized and deferred windows; saturate the count without limiting the player lifetime. Recorded replay still stops at Runtime replacement.
- Add a real 40-restore graphical verifier with movement, exact controller/camera restoration, stale guards, receipt retries and same-context captures. Retain the reproduced 0.0.83 failure separately from the corrected runs. [Evidence](docs/evidence/m2-player-checkpoint-cycles.json).

## 0.0.83

- Add `game serve` for verified immutable bundles, automatically starting the declared native Runtime and optional Native AOT gameplay before serving the existing agent API.
- Reuse the owner-thread local host loop for CLI and MCP clients; preserve guarded operations, reconnect/retry behavior, player presentation and external checkpoints.
- Keep whole-bundle read-only protection and acquire endpoint ownership before bundle/runtime initialization; malformed startup releases ownership cleanly.
- Expose the bundled input-profile path through `game inspect` and add simulation-aware service capability discovery without changing authoring-core v1 or the gameplay ABI.
- Verify source-free native menu/settings/save replacement and captures on both laptop GPUs, plus a separate no-window service/MCP contract. Publish the [service task](docs/GAME_SERVICE.md) and [recorded evidence](docs/evidence/m2-game-service.json).

## 0.0.82

- Qualify compiled settings, native menu input and checkpoint restore inside a genuinely exported Windows Native AOT game, using the retained 0.0.81 gameplay artifact.
- Verify removed owned source, relocation, system-only launch environment, unchanged runtime/artifact/bundle inventories and external durable save storage.
- Observe initial/modal/restored UI pixels before dependent input; retain strict compiled callback, acceptance-ticket, preference application and final Vulkan image checks. Keep physical-input and game-scale qualification separate.
- Document stripped runtime installation and the exporter's per-file budget; retain the failed debug-symbol export and input-verifier attempts in the qualification record.
- Publish the [exported-player playbook](docs/EXPORTED_PLAYER_SETTINGS.md) and [recorded evidence](docs/evidence/m2-exported-player-settings.json), and connect them to the documentation task index and coverage inventory.

## 0.0.81

- Add independently negotiated [compiled player preferences](docs/COMPILED_PLAYER_SETTINGS.md) to C# Tick/Control: typed snapshots, guarded staging and bounded acceptance tickets over the existing native owner.
- Publish one patch only after the whole native step or Control boundary succeeds. Roll back failed batches without consuming preference revisions/tickets, and flush accepted intent before queued save/load replacement.
- Preserve services epoch 7 and all earlier prefixes; advertise the new named 256-byte extension in gameplay, discovery and installed-runtime metadata. Keep preferences outside world and gameplay-save authority.
- Add a rendered native settings-menu fixture for FOV, pointer tuning, UI scale, output gain, sparse reset and next-launch graphics. Qualify Windows CoreCLR/Native AOT on both GPUs, Linux headless callbacks and retained original compiled consumers. [Evidence](docs/evidence/m2-compiled-player-settings.json).
- Publish the API, menu playbook, recovery reference and inspected capture; compile the guide example against the matching SDK and connect the shared documentation index and coverage inventory.

## 0.0.80

- Add a shared native [live player-preference owner](docs/PLAYER_SETTINGS.md), guarded inspection/patches, preview/reset, independent revisions and retry recovery.
- Apply FOV, pointer sensitivity/inversion, UI scale and output gain without changing authored cameras, gameplay snapshots or stored profiles. Preserve held/queued input and invalidate scaled UI hit regions until redraw.
- Report accepted, applied and presented state separately; retain graphics samples/frame slots as explicit next-player intent and reject invalid combined renderer choices before publication.
- Preserve existing launch-report outcomes and compiled gameplay interfaces. Qualify both GPUs, real SDL numeric gain, retained Windows Native AOT/CoreCLR character games and same-window save continuation. [Evidence](docs/evidence/m2-live-player-settings.json).
- Publish and execute the live-settings playbook, update documentation coverage and register device-free native/protocol checks with CTest.

## 0.0.79

- Extend [explicit save upgrades](docs/SAVE_UPGRADES.md) to complete hierarchy recipes, version-6 checkpoints and bounded component collections while preserving native graph state and allocator history.
- Preserve fields by stable ID across renames and layout changes; require explicit retirement and added defaults. Add version-2 capacity approvals that retain array order and reject overflow. Keep version-1 plans and scalar-only mapping compatible.
- Validate the complete source before retiring fields, reconstruct the mapped target before publication, and preserve ordinary exact restores and guarded retry recovery.
- Qualify separately compiled Windows/Linux CoreCLR and Native AOT retained-save consumers, continued collection edits, hierarchy retirement/rebirth and rejection isolation. Preserve old scalar workflows and original artifacts. [Evidence](docs/evidence/m2-hierarchical-save-upgrades.json).
- Add a retained-game upgrade playbook with prerequisites, verification and recovery; reconcile related save, instance and collection reference pages.

## 0.0.78

- Add [complete runtime hierarchy instances](docs/RUNTIME_INSTANCES.md): frozen local graphs, fresh member IDs, local-reference remapping and atomic character, camera, rig/skin, lighting and audio membership.
- Preserve surviving simulation and animation state through births, cancellations and whole-instance removal. Repair incoming references before deletion; retain complete instance maps and allocator history in exact version-6 checkpoints.
- Add an independently negotiated 232-byte C# node-resolution extension while preserving older service profiles. Carry nested asset closure through dependency queries and export, and advertise the feature in installed runtime metadata.
- Qualify Windows/Linux CoreCLR and Native AOT with two original imported characters, independent pose/geometry checks, rollback and save continuation. Check generated player cameras and relocated compiled playback on both GPUs, preserving earlier compiled artifacts. [Evidence](docs/evidence/m2-runtime-instances.json).
- Publish the runnable recipe, compiled fixture instructions and recovery/compatibility reference. Hierarchical schema upgrades and desktop prefab authoring remain separate work.

## 0.0.77

- Add a [live shared native player](docs/LIVE_PLAYER.md): deferred launch, readiness inspection, guarded pause/resume/stop and fresh captures through the existing graphics context without advancing simulation.
- Share a frame-driven native lifecycle with blocking playback. Finish accepted client batches before each frame; guard runtime ownership and replay, retain retry outcomes, and reconcile save replacement without stale input or borrowed runtime pointers.
- Prepare player readback on demand, retain terminal reports and release graphics resources on completion. Qualify both laptop GPUs, compiled Native AOT UI/save callbacks, independent runtime/image continuation and preserved player/game contracts. [Evidence](docs/evidence/m2-live-player.json).
- Publish a runnable observation playbook and a [documentation coverage inventory](docs/DOCUMENTATION_COVERAGE.md) for the manual, API reference, task guides and compact agent skills.

## 0.0.76

- Add [portable native player settings](docs/PLAYER_SETTINGS.md) for FOV, pointer sensitivity/inversion, absolute UI scale, MSAA and outstanding graphics frames. Keep sparse preferences separate from authored worlds, input bindings and saves.
- Provide independent revisions, preview/reset, persistent retry receipts and guarded file replacement. Resolve preferences at player launch, report their effective values/sources, and preserve semantic replay input.
- Connect exported-game CLI profiles and overrides, retain explicit option precedence and read external preferences without bundle writes or lock sidecars. Reject stale profiles and duplicate override keys.
- Qualify three native builds, persisted contracts, eight Vulkan readbacks on both GPUs, source-free relocated game launch and the preserved compiled locomotion sample. Publish a tested settings playbook and add repeatable CTest coverage. [Evidence](docs/evidence/m2-player-settings.json).

## 0.0.75

- Add [Locomotion Yard](examples/locomotion-yard/README.md), a compiled character game using original separate FBX Idle/Run takes, explicit retargeting, native capsule navigation and controller-derived playback rates.
- Keep both loops advancing; preserve cumulative clocks through rate corrections and defer those corrections until active inertial transitions finish. Exercise physical corner slowdown and exact midfade checkpoint continuation.
- Qualify Windows/Linux CoreCLR and Native AOT, independent original-source joint/skin calculations, nine Windows Vulkan readbacks on both GPUs, and a relocated source-free 1,400-tick Windows player followed by separate bundled-runtime checks. Preserve selected authoring, MCP and retargeting contracts. [Evidence](docs/evidence/m2-locomotion-game.json).
- Publish the complete character-game task playbook and current licensed capture. Distinguish reusable engine mechanisms from game-specific decisions in the documentation standard; retain contact, stride, loop repair and broader character qualification as separate work.

## 0.0.74

- Add [guarded original-source inspection and explicit rotation retargeting](docs/ANIMATION_RETARGETING.md). Inspect animation-only donors before cooking; bind original reference/take/node selections to normalized-model fingerprints and reject changed sources.
- Transfer quaternion-chain orientations across differing proportions and reference stances while preserving target geometry, defaults and inverse binds. Declare fixed target positions/scales or selected source-local position deltas; preserve raw rotation curves, cubic tangents, sparse defaults and original durations.
- Qualify three native builds, independent analytic motion and original Kenney Idle/Run/Jump checks, 22 actual Windows Vulkan readbacks across both GPUs, and the preserved compiled character game. Retain exact composition, frame conversion and stable authoring/MCP contracts. [Evidence](docs/evidence/m2-animation-rotation-retarget.json).
- Publish the source-inspection/retargeting playbook, recovery rules and current licensed character capture. Document remaining contact, stride, root-controller, loop and compiled-locomotion work.

## 0.0.73

- Add explicit [reference-pose bone-frame conversion](docs/ANIMATION_FRAME_TRANSFER.md) for compatible named hierarchies with coincident joint origins and exactly uniform mapped scales. Retain target geometry and inverse binds; choose original reference takes independently of selected motion and declare component alignment when needed.
- Preserve interpolation, key times, raw quaternion norms and cubic tangents; add constant channels for transformed source defaults absent from selected clips. Keep default exact-skeleton composition and failed-import publication behavior unchanged.
- Qualify three native builds, independent joint/skin motion and recovery checks, 16 Windows Vulkan readbacks across both GPUs, and the existing compiled character game. Preserve authoring and MCP contracts. [Evidence](docs/evidence/m2-animation-frame-transfer.json).
- Link the conversion playbook, document its runnable checks and limits, clarify historical Character Yard version setup, and require human workflow instructions and a capability-based documentation coverage inventory.

## 0.0.72

- Return versioned, bounded node and local-frame reports when exact-skeleton clip composition rejects an incompatible donor. Include missing-node roles, translation/scale differences, rotation diagnostics and complete issue counts. Keep existing admission thresholds and compatible cooked output.
- Expose the report schema through focused `asset.import` discovery and verify full payload preservation through the Python client and MCP. Document deliberate recovery and add the workflow to the [task playbooks](docs/PLAYBOOKS.md).
- Qualify native Windows, Linux runtime and simulation-disabled authoring, including analytic numerical checks, bounded reports, unchanged failed-import state and same/fresh-owner recovery. Preserve existing FBX and authoring contracts and run the previous compiled Character Yard artifact against the new runtime. [Evidence](docs/evidence/m2-animation-composition-diagnostics.json).

## 0.0.71

- Add [Character Yard](examples/character-yard/README.md), a compiled imported-character game with native capsule routing, source animation, dispatch controls and durable checkpoints. Preserve the source rig and align its visual wrapper with the controller; the supplied arm-opening take is not locomotion.
- Author a compact wine-styled runtime HUD and check all seven controls at small and larger virtual viewports. Save/load labels follow native terminal results rather than request acknowledgements.
- Qualify independent source poses, per-tick physical detours, reload policy and exact same/fresh-owner checkpoint continuation across Windows/Linux CoreCLR and Native AOT. Run eight Vulkan observations across both laptop GPUs. [Evidence](docs/evidence/m2-character-game.json).
- Publish and export an actual Windows Native AOT game, then run its relocated player for 1,400 ticks after removing the owned source project. Verify the bundled runtime separately and retain character attribution, dependency notices and exact bundle inventory.
- Link the complete character workflow through the task playbooks and documentation, with build options, source licensing, expected results and recovery instructions.

## 0.0.70

- Decompose supported static glTF node matrices into editable local TRS while preserving hierarchy, skin joints and inverse binds. Reject unsupported transforms and matrix/TRS animation conflicts under explicit numerical bounds. [Transform policy](docs/ASSETS.md#matrix-authored-transforms).
- Add a tested imported-character playbook using an unchanged licensed human figure, independent source-pose calculations and source-independent cooked content. [Guide](docs/IMPORTED_CHARACTER.md).
- Qualify Linux, Windows and simulation-disabled authoring, including numerical-boundary native tests, existing asset/animation/FBX regressions and 24 Vulkan captures on both laptop GPUs. Keep character gameplay, locomotion and retargeting scope explicit. [Evidence](docs/evidence/m2-gltf-matrix-intake.json).

## 0.0.69

- Share a bounded native executor across animation sampling and procedural material baking, with dependency-aware frame/background lanes, reserved frame capacity, cooperative cancellation and a serial reference policy. [Native jobs](docs/JOBS.md).
- Sample independent rigs into private candidates, preserve serial pose/save results and commit only after complete success. Keep material publication on its owner and fence callback cleanup before terminal completion.
- Record actual worker CPU intervals, queue delays and submission attribution in the profiler; export physical thread lanes and reject late observations from retired recordings.
- Qualify native Windows/Linux consumers, existing CoreCLR and preserved Native AOT gameplay, sanitizer checks and exact NVIDIA Vulkan pose references. Retain workload timing summaries without claiming whole-game performance. [Evidence](docs/evidence/m2-native-jobs.json).
- Add a task playbook index with prerequisites and recovery checks, compile/run the manual's C++ example, and rerun guarded editing with a freshly installed Python client.

## 0.0.68

- Import bounded ASCII/binary FBX models and transform takes through pinned ufbx, with metric/axis normalization, static or linear-skinned geometry, opaque materials and contained PNG/JPEG textures. [Import profile](docs/FBX_IMPORT.md).
- Compose selected, renamed clips from separate sources using exact normalized hierarchy/rest-frame matching. Reject mismatches and unsupported deformation instead of silently retargeting or dropping influences.
- Preserve existing glTF cooked identities; protect model staging files from truncation and return bounded UTF-8 filesystem diagnostics with same-owner recovery.
- Qualify original fixtures and asset/animation/authoring regressions on Windows/Linux, plus source-independent Windows Vulkan skinning and 30-tick runtime reference captures. [Evidence](docs/evidence/m2-fbx-import.json).
- Define the manual, API reference, tested playbook and agent-skill documentation standard; add a runnable guarded-authoring playbook with conflict reconciliation, retained receipts and fresh-owner persistence.

## 0.0.67

- Separate world API schema construction from the stateful world service so source edits compile the relevant unit independently. Preserve existing compiler optimization, debug information and warnings.
- Make unsigned URL-byte validation explicit and retain Unicode source paths in asset records.
- Match 1,067 scoped discovery responses byte for byte on Windows/Linux, plus complete fresh CLI/shared-host comparisons and native contract regressions. [Evidence](docs/evidence/m2-world-schema-extraction.json).

## 0.0.66

- Refresh the desktop screenshot from the matched Windows editor. Full editor and independent dual-view regressions pass, including fresh-process layout restoration and scripted Game input. [Desktop evidence](docs/evidence/m2-desktop-current.json).
- Add immutable source, license and credit records for cooked assets, with guarded selections, preview, retries and undo/redo. Assets without records remain usable. [Workflow](docs/ASSET_PROVENANCE.md).
- Freeze selected records with runtime and saved content; retain original credits after authoring changes and preserve selections through component save upgrades.
- Export checked records and deterministic credits with exact inventory verification. Retain deliberate unused mappings without bundling unused cooked data, and reject runtimes lacking provenance support.
- Qualify native Windows/Linux authoring, bounds, read-only admission, corruption rejection, save continuation, export relocation and legacy bundle controls. [Evidence](docs/evidence/m2-asset-provenance.json).

## 0.0.65

- Record a relocated Windows Native AOT navigation game using the 0.0.64 runtime and artifact: the original compiled NPC plans around cover and arrives during a 1,400-tick Vulkan replay. Separate fresh worlds exercise the bundled runtime's route, rollback and save continuation. [Evidence](docs/evidence/m2-navigation-shipping.json).
- Add opt-in thin core archives for local Linux development and preserve unchanged generated font headers during configure. Compiler settings and dependency archives remain unchanged; normal archives remain the default. [Build option](docs/BUILD.md#local-linux-thin-archives).
- Document licensed asset discovery, user imports and attribution records. Automatic acquisition and provenance export remain planned. [Content workflow](docs/CONTENT_PRINCIPLES.md).

## 0.0.64

- Bind checked static navigation through guarded world transactions, with preview, retry, undo/redo and typed asset references. Runtime, export and saved-source closure retain the bound package. [Navigation workflow](docs/NAVIGATION.md).
- Query routes from live characters through compiled C# `INavigationGame`; steer independently through normal character input. Immutable meshes, explicit path statuses and bounded Tick queries preserve caller buffers on failure.
- Persist NPC routes and cursors in existing components. The compiled follower verifies physical detours, arrival, whole-batch rollback, compatible development reload and same/fresh-owner save continuation.
- Append the independently negotiated 224-byte navigation service while retaining earlier services-7 profiles and save formats. Runtime inventories advertise the actual navigation feature and its dependency license.
- Commit to no generative-AI art or music in Poima content, with AI-assisted code permitted. Licensed online asset acquisition and procedural wear/deformation are recorded directions. [Content principles](docs/CONTENT_PRINCIPLES.md).
- Windows/Linux CoreCLR and actual Native AOT follower checks pass separately, alongside native, authoring and package-contract regressions. [Recorded evidence](docs/evidence/m2-runtime-navigation.json).

## 0.0.63

- Bake static walkable space from authored box and indexed mesh collision geometry with optional Recast/Detour. Inspect clearances and query revision-guarded routes through native commands. [Navigation API](docs/NAVIGATION.md).
- Report complete, partial, unreachable and budget-limited paths with endpoint projections; reject stale topology and malformed packages. Immutable meshes retain independent query scratch.
- Bound native allocations and recover from every tested Detour allocation-failure stage. Filesystem failures return bounded UTF-8 diagnostics without terminating the owner.
- Isolate upstream backend dependencies from core compile commands and enforce static linkage even when ambient shared-library builds are enabled. Native Windows/Linux and disabled authoring checks pass. [Evidence](docs/evidence/m2-navigation.json).

## 0.0.62

- Generate tileable brick and plaster PBR materials from versioned native recipes: correlated color, tangent normals and roughness, cooked mips and reusable image assets. No downloaded art or generation service is required. [Workflow](docs/PROCEDURAL_MATERIALS.md).
- Inspect, cancel and forget bounded bake jobs without editing the world. Apply results through guarded transactions; shipping bundles contain their image dependencies while recipes remain authoring data.
- Validate stored descriptors and package hashes, reject corrupt outputs and preserve UTF-8 failure diagnostics. Same-profile regeneration checks generated output identity.
- Native Windows/Linux and authoring-only checks pass. Both laptop GPUs pass normal-map controls and repeated material captures with zero reported NVRHI errors. [Evidence](docs/evidence/m2-procedural-materials.json).

## 0.0.61

- Drive camera-free characters from compiled C# with `ICharacterInputGame` and `SetCharacterInput`. NPC movement uses native capsule physics, while interactive players retain their camera bindings. [Character controls](docs/CHARACTER_INPUT.md).
- Stage movement, look and jump per fixed tick, reject caller/NPC control conflicts and restore the whole batch after failed updates. Saves retain actual character and gameplay state rather than queued commands.
- Add the independent `character_input_v1` service extension while preserving older gameplay profiles. Windows and Linux CoreCLR, Native AOT, guarded ABI and preserved-artifact checks pass. [Evidence](docs/evidence/m2-character-input.json).
- Add [Patrol Room](examples/managed/PatrolGame), a compiled guard encounter with vision occlusion, investigation, pursuit, extraction and checkpoint continuation. Native-input checks pass on both OSes, with rendered checkpoints on both laptop GPUs. [Evidence](docs/evidence/m2-patrol-game.json).

## 0.0.60

- Find the authored entity, template and material-slot fields using a cooked asset, or list one owner's references. Typed model/image/audio edges exclude unrelated values and retain distinct repeated uses. [API](docs/ASSET_REFERENCES.md).
- Query references without loading packages, including when files are missing or corrupt. Revision-pinned pages reject stale continuations. Windows, Linux and authoring-only checks pass. [Evidence](docs/evidence/m2-asset-references.json).

## 0.0.59

- Isolate compiled version/platform metadata in one small source file. Version-only changes avoid recompiling the world service, project exporter, MCP adapter and profiler; optimization and debug settings are unchanged.
- Add a native integration check that compares CLI metadata, MCP initialization and exported profiler traces against the actual executable target. Windows, Linux and authoring-only checks pass. [Build details](docs/BUILD.md#incremental-version-builds), [evidence](docs/evidence/m2-build-metadata.json).
- Retain the selected authoring API, services-7 tables and save formats. Preserved Native AOT layer fixtures pass on Windows and Linux.

## 0.0.58 — Unreleased

This checkpoint exposes masked animation layers to compiled C# gameplay. The installed desktop package remains unchanged.

- Opt into `IMaskedAnimationGame`, read committed layer state and stage clip transitions with independent weight ramps through `GetAnimationLayer` / `SetAnimationLayer`. Frozen masks, override/additive modes and references retain the native layer contract. [C# API](docs/MANAGED_GAMEPLAY.md#control-masked-layers-from-c).
- A named 208-byte services-7 extension preserves the original 176-byte and inertial 192-byte tables. Dedicated versioned records, strict decoder guards and shared command budgets retain whole-batch rollback and exact saves. [Artifact contract](docs/NATIVE_GAMEPLAY.md#artifact-contents).
- Each OS passes 59 ABI guard groups, 513-RPC CoreCLR and published 501-RPC Native AOT layer cohorts. Preserved older gameplay artifacts and actual old/new unlayered save comparisons pass. [Evidence](docs/evidence/m2-managed-animation-layers.json).
- Selected native/authoring checks and stable API gates pass. Protocol 1, discovery revision 53 and authoring-core v1 remain unchanged. Desktop layer widgets, IK, root motion and game-scale animation qualification remain unfinished; native libraries still require process restart for replacement.

## 0.0.57 — Unreleased

This checkpoint adds persistent native masked animation layers. The installed desktop package remains unchanged.

- Author up to four ordered override/additive slots with sparse node masks and frozen reference poses. Each layer owns playback, crossfade/inertial history and independent weight ramps. Native commands and joined runtime observations expose the layers. [Contract](docs/RUNTIME_ANIMATION.md#masked-animation-layers).
- Rollback and nested animation-state v3 retain complete layered state and reject changed mask/reference identity. Unlayered v1/v2 bytes remain compatible; actual old/new executable checks pass on Windows and Linux.
- Each OS passes eight layer protocol checks, preserved CoreCLR/Native AOT animation cohorts and fresh save continuation. Both GPUs pass 36 exact reference pairs across 72 captures. The evidence distinguishes initial Linux discovery failures from successful affected reruns. [Evidence](docs/evidence/m2-animation-layers.json).
- Discovery advances to revision 53 while protocol 1, selected authoring-core v1 and the 176/192-byte services-7 tables remain unchanged. Compiled C# layer access, desktop layer widgets and game-scale animation performance remain unfinished.

## 0.0.56 — Unreleased

This checkpoint exposes native inertial animation to compiled C# games through explicit service negotiation. The installed desktop package remains unchanged.

- Declare `IInertialAnimationGame`, select `AnimationTransitionMode.Inertial` with the new overload and inspect nullable active mode/progress with `GetAnimationExtended`. Existing numeric-time calls and the original seven-parameter setter retain crossfade behavior. [C# example](docs/MANAGED_GAMEPLAY.md#control-animation-from-c).
- A named 192-byte services-7 extension preserves the 176-byte baseline callbacks. Host and artifact requirements are validated separately from saved state; unsupported declarations and descriptor omissions reject before game construction. [Artifact contract](docs/NATIVE_GAMEPLAY.md#artifact-contents).
- Both Windows and Linux pass 54 ABI guard groups, 486-RPC CoreCLR cohorts and actual published 435-RPC Native AOT cohorts, including rollback and fresh saves. An unchanged older Windows Native AOT inventory game passes 151 RPCs on the new runtime. [Evidence](docs/evidence/m2-managed-inertial.json).
- Eighteen selected Linux native groups, four authoring-only groups and stable authoring contract gates pass. Protocol 1, discovery revision 52 and authoring-core v1 remain unchanged. Desktop mode controls, layers, IK, retargeting and game-scale animation qualification remain unfinished; native libraries still require process restart for replacement.

## 0.0.55 — Unreleased

This checkpoint adds native inertial animation transitions with persistent motion history. The installed desktop package remains unchanged.

- Opt-in `transition_mode:"inertial"` preserves the exact starting pose and estimated recent output motion, then settles onto the destination over fixed ticks. Translation, quaternion and logarithmic positive-scale corrections use analytic incoming derivatives; interruptions retain one correction rather than a recursive blend tree. [Contract](docs/RUNTIME_ANIMATION.md#inertial-transitions).
- Immutable distinct-tick history and corrections participate in batch rollback and nested animation-state v2 saves. Fresh-process and whole-runtime restoration checks include immediate re-interruption. Crossfade-only version-1 save bytes are retained; an actual 0.0.54 saved interrupted fade restores and continues unchanged.
- Windows/Linux native and protocol checks pass, as do authoring-only checks and the existing compiled C# crossfade/reload/rollback suite. Both laptop GPUs pass 48 exact reference pairs across 96 inertial/legacy captures at 640×480 with 1×/4× MSAA and zero reported NVRHI errors. [Evidence](docs/evidence/m2-animation-inertial.json).
- Discovery advances to revision 52. Gameplay services ABI 7 and authoring-core v1 are unchanged. C# and desktop controls still select crossfades; the new mode currently uses C++ or the world protocol. Layers, IK, foot locking, phase matching and game-scale animation performance remain unfinished.

## 0.0.54 — Unreleased

This checkpoint adds coherent, bounded runtime observations for agent playtesting. The installed desktop package remains unchanged.

- `runtime.observe` joins selected live entity state and native custom-component values in one guarded owner dispatch. Field projection, shared schema metadata, sorted membership pages and revision pins reduce repeated reads without changing simulation. [Protocol](docs/RUNTIME_OBSERVATION.md).
- A reproducible Windows comparison runs the same compiled Workshop Relay game with both observation paths. It preserves thirteen game checks, thirteen route events and six complete checked snapshots, normalizing only runtime session IDs. Native RPCs fall from 2,549 to 1,292; returned JSON bodies are 16.9% smaller under the documented reserialization measure. [Evidence](docs/evidence/m2-runtime-observation.json).
- Nine native protocol tests pass on Windows and Linux. Shared/read-only scope checks, an actual authoring-only build and selected stable authoring-contract gates pass. Discovery advances to revision 51; gameplay ABI, save formats and authoring-core v1 remain unchanged. This provider-free comparison does not measure agent tokens, latency or game performance.

## 0.0.53 — Unreleased

This checkpoint adds a recorded agent-authored inventory and recipe game, with a provider-free public replay. The installed desktop package remains unchanged.

- Codex creates and playtests Workshop Relay through native MCP authoring: a generated three-slot int32 inventory, actual spawned pickups, recipes, deferred Drop, wine-styled HUD/menu and compiled controls. Independent tests observe resources directly, use genuine controller inputs and check full checkpoint restoration and fresh-process continuation. [Source and reproduction](docs/evidence/fixtures/agent-workshop/README.md).
- The retained source rebuilds on Windows with zero warnings or errors. Its replay passes 2,549 native requests on the final host; both owned native processes exit cleanly. The original exercise has separate verification and two inspected NVIDIA Vulkan checkpoints. [Evidence](docs/evidence/m2-agent-workshop.json).
- Public documentation records the generated game's fixed Drop-placement and premature save-label limitations. This is one bounded prototype exercise, with no claim of general agent success rate, physical input, production performance or new gameplay/API implementation.

## 0.0.52 — Unreleased

This checkpoint qualifies the existing generated component collections in Windows Native AOT games. The installed desktop package remains unchanged.

- The actual inventory fixture publishes with its generated component manifest and dependency notices. Compiled capacity-four entity/int32 buffers pass the unchanged 151-RPC mutation, rejection, rollback and fresh-process save contract.
- Exported native games run seven ticks after relocation outside the checkout on AMD and NVIDIA. Both retain all 56 bundle files, report disabled dynamic code and zero NVRHI errors, and contain no managed PE/bridge/CoreCLR payload. Separate save worlds also pass through each bundled runtime. [Evidence](docs/evidence/m2-component-collections-native-windows.json).
- A reusable bounded Windows bundle qualification runner records owned command exits and cleanup. This is fixture qualification, with no new gameplay implementation, ABI or catalog change; clean-machine deployment, other collection kinds, capacity migration and production performance remain unqualified.

## 0.0.51 — Unreleased

This checkpoint qualifies the existing bounded component collections on Windows CoreCLR with the actual compiled inventory fixture. The installed desktop package remains unchanged.

- Matching SDK, source generator and bridge build the fixture and extract its real component manifest. Compiled callbacks exercise ordered entity/int buffers, capacity rejection, published reads and actual template spawning.
- Reference/index/exception failures and a later-tick batch failure preserve complete saved payload bytes. Nonempty inventories restore and continue in two fresh processes, including atomic reference repair and second-generation saves. [Windows evidence](docs/evidence/m2-component-collections-windows.json).
- Documentation distinguishes bounded generated buffers from arbitrary managed arrays. Historical Linux qualification is retained separately; Native AOT collections, global-state collections, nested buffers and capacity migration remain unqualified. No gameplay ABI or API catalog change is introduced.

## 0.0.50 — Unreleased

This checkpoint gives agents typed control over native runtime HUD/menu layouts and styling. The installed desktop package remains unchanged.

- Optional frozen layout/style fields support responsive dp/percent dimensions, anchored placement, flex rows/columns, spacing, visual ordering, palettes, borders, font size and color states. Native validation rejects malformed metadata and unsupported rounded clipping. Older definitions retain absent fields and their default presentation. [UI contract](docs/GAME_UI.md#authored-layout-and-styling).
- `world.ui.layout` observes a revision-pinned virtual viewport with bounds, clipping and hit eligibility when the native UI backend is built. An explicit runtime-capture density matches layout measurements independently of monitor DPI, while omission retains the earlier behavior. Runtime inspection exposes frozen metadata; these UI interfaces remain development APIs outside authoring-core v1.
- Pass-through canvases let HUDs leave gameplay input free. Focus follows visual traversal; pointer and keyboard gestures cancel across action or occlusion changes while retaining release ownership. Confirmation cannot activate a fully occluded control.
- A centered menu/HUD fixture exercises transactions, history, retries, runtime freezing, save-content binding and rendered presentation. Theme assets, images, inventory/text widgets, UI animation, visual authoring and broad accessibility remain unfinished. Both laptop GPUs pass the styled capture suite; seven default-UI capture pairs on AMD are pixel-identical to 0.0.49. [Evidence](docs/evidence/m2-authored-ui.json).

## 0.0.49 — Unreleased

This checkpoint releases authoring-core v1 for a selected authored-world API. The broader engine remains a prototype, and the installed desktop package remains unchanged.

- Native session discovery advertises the contract identity, selected methods/Transform scope and mode-specific mutation availability across full and focused views. Catalog revisions remain independent; runtime, rendering, game saves, gameplay ABI and world formats are outside this guarantee. [Contract](docs/AUTHORING_API_COMPATIBILITY.md).
- Canonical v1 request/response artifacts and a hashed release manifest preserve the earlier candidate schemas and paths. The 0.0.49 Python wheel uses the canonical response resource while retaining the historical one.
- A separate conservative response gate checks that new producer outputs fit old consumer requirements. Recognized required fields, types, bounds and extras are directional; unsupported interacting context fails closed. This does not replace native behavioral qualification.
- Focused native conformance checks caller IDs/errors, old transaction/undo/redo receipts after later edits and restart, true hierarchical shear, keep-local reparenting, pinned query boundaries and storage rejection without consuming history or retry IDs. Windows/Linux request-scope, shared-host and client checks qualify this bounded release. [Evidence](docs/evidence/m2-authoring-core-v1.json).

## 0.0.48 — Unreleased

This checkpoint adds focused mutation discovery for external agents and automation. The installed desktop package remains unchanged.

- `world.describe` can select a transaction operation and optional component type while preserving revision/receipt guards, previews and operation bounds. Read-only/shared restrictions apply first; registered custom types and removal enums keep their original schemas. Full and existing focused views remain available. [Discovery contract](docs/WORLD_SERVICE.md#focused-discovery-development).
- MCP advertises the new selectors, and the 0.0.48 Python client adds `discover_mutation()` with contextual response checks. Native Windows/Linux tests cover advertised selections, observational errors, scope restrictions and unchanged mixed transactions. Installed-wheel checks qualify the updated package.
- Conservative projection retains complete unions when references or unfamiliar schema context prevent pruning. An indexed-reference regression rejects the old contract exporter. The unchanged candidate baseline passes a narrow closed-object union-extension proof; this does not release full-engine API stability.
- A Windows Transform selection produces 1,318 native response bytes versus 27,779 for the complete transaction method; its MCP response is 2,910 bytes versus 60,276. Counts include JSON-RPC envelopes and exclude line delimiters. Response bytes are not provider tokens or measured development speed. [Evidence and reproducible requests](docs/evidence/m2-scoped-mutation-discovery.json).

## 0.0.47 — Unreleased

This checkpoint replaces headless owner retry sleeps with transport readiness waits. The installed desktop package remains unchanged.

- Windows servers retain overlapped connect/read/write operations with private completion events; Linux servers wait on eligible socket readiness. Owner polling still bounds each client's I/O, dispatches requests serially and preserves deferred reply ordering. Pending Windows operations are canceled and reaped before buffer/slot reuse. [Transport contract](docs/SHARED_SESSIONS.md#transport-and-limits).
- Native regressions cover fragmented frames, synchronous completions, budget continuation, deferred pipelines, full client capacity, slow readers and endpoint reuse. Windows/Linux client and shared-host checks, candidate request gates and ten Windows desktop ABI checks pass. The unchanged compiled defense game reproduces all recorded outcomes across 3,208 calls with clean exits.
- Four matched Windows trial pairs reduce shared read-query median from 16.03 ms to 0.159 ms. Five-second idle CPU probes on Windows and Linux record smaller CPU-time deltas, with finite accounting granularity. These are authoring and idle-host measurements, not game FPS, GUI latency or power measurements. [Evidence and limits](docs/evidence/m2-host-readiness.json), [idle probe](tools/benchmark_shared_idle.py).

## 0.0.46 — Unreleased

This checkpoint replaces Windows client exchange retry sleeps with completion waits. The installed desktop package remains unchanged.

- Overlapped pipe reads and writes share one exchange deadline. Timeout or failure cancels and reaps pending operations before releasing buffers, closes the client and never replays work. Kernel cleanup can outlast the requested deadline; server polling and editor cadence are unchanged. [Transport contract](docs/SHARED_SESSIONS.md#transport-and-limits).
- Native Windows regressions cover stalled responses, write backpressure, disconnects, fragmented deadlines and endpoint recovery. Shared-host, SDK, MCP and native desktop ABI checks pass. The unchanged compiled defense game preserves every recorded checkpoint and win/loss outcome with clean process exits.
- Four matched Windows trial pairs reduce shared read-query median from 31.4 ms to 15.9 ms; an old-build repeat remains at 32.2 ms. This is same-machine authoring latency, not game FPS or GUI responsiveness. [Measurement and limits](docs/evidence/m2-client-completion-waits.json).

## 0.0.45 — Unreleased

This checkpoint removes an avoidable local reply wait and adds a reproducible authoring-latency probe. The installed desktop package remains unchanged.

- Native replies attempt immediate nonblocking delivery within a 256 KiB budget, retaining partial frames for later owner polls. No extra request polling, transport threads, busy spin, automatic retry or global timer change is introduced. [Transport contract](docs/SHARED_SESSIONS.md#transport-and-limits).
- Windows/Linux transport regressions cover immediate small/empty replies, slow readers, other-client progress and pipelined frame ordering. The new regression rejects the old queued-only backend. Shared-host, SDK, MCP and native desktop ABI checks pass; the compiled defense game also passes shared-host checkpoint continuation with clean process exits.
- Four matched Windows trial pairs per build reduce the shared read-query median from 47.6 ms to 31.8 ms on the development machine. Client sleeps and editor dispatch cadence remain unchanged; this is authoring latency evidence, not game FPS or GUI responsiveness. [Measurement and limits](docs/evidence/m2-immediate-replies.json), [probe](tools/benchmark_shared_session.py).

## 0.0.44 — Unreleased

This checkpoint adds a second independently checked agent-built game and a reproducible defense fixture. The installed desktop package remains unchanged.

- One fresh Claude Code session creates the scene, templates, logical UI and compiled C# for a three-wave defense game through guarded native MCP authoring. An independent trace audit reconstructs the retained source and authored world; no verifier game repairs or live gameplay patches are used. [Exercise evidence](docs/evidence/m2-agent-defense.json).
- A public Python replay checks real controller movement, cover rays, two-hit drones, finite ammunition, cooldown, reload, victory, unattended loss and exact checkpoint continuation in a separate native process. The unchanged generated source rebuilds and passes 3,222 native calls on Windows CoreCLR with clean exits. This is bounded headless evidence; rendered defense presentation and physical input remain unqualified. [Fixture and reproduction](docs/evidence/fixtures/agent-defense/README.md).

## 0.0.43 — Unreleased

This checkpoint adds an installable Python automation client and candidate core response checks. The installed desktop package remains unchanged.

- A standard-library client opens a native world or connects to a shared endpoint, with guarded mutation helpers, explicit retry receipts and revision-pinned query pagination. Generic calls retain access to discovered engine operations. [Client guide](docs/PYTHON_CLIENT.md).
- Bounded transport checks correlation, UTF-8/JSON envelopes and error responses. Timeouts distinguish unsent work from unknown outcomes; immutable recovery parameters survive interruption. There are no automatic retries or reconnects.
- A packaged candidate response manifest covers nine core authoring methods and discovery/read/transaction variants. Validation permits additive result fields and legacy retained receipts without inventing history metadata. The request gate remains separate; broader API stability is unfinished. [Candidate contract](docs/AUTHORING_API_COMPATIBILITY.md).
- Rebuilt Windows/Linux hosts pass native client authoring, shared-session conflict/detachment, durable retries and legacy receipt checks. Synthetic transport and independent malformed-response fixtures pass on both operating systems; installed-wheel checks qualify local distribution. [Evidence](docs/evidence/m2-python-client.json).

## 0.0.42 — Unreleased

This checkpoint adds repeatable visual evidence for an agent-authored game and a candidate authoring API compatibility gate. The installed desktop package remains unchanged.

- A fresh native Windows replay captures the recorded escape-room game's locked exit, completed escape and restored checkpoint through Vulkan. The retained agent source is unchanged. The three-checkpoint slideshow is rendered replay evidence, not a live agent session or a real-time gameplay recording. [Fixture](docs/evidence/fixtures/agent-escape/README.md).
- A conservative request-schema gate checks nine authored-world methods and `Transform`, with explicit scope projection and regression tests for overlapping exclusive branches. This prepares authoring-core v1; it does not yet promise stable responses, gameplay APIs or save formats. [Candidate contract](docs/AUTHORING_API_COMPATIBILITY.md).
- The rebuilt Windows world host qualifies development compile jobs and structured diagnostics with a real SDK success and intentional failure; authored-world, history and kind-specific UI checks pass. This extends the earlier standalone qualification without activating a new editor package.

## 0.0.41 — Unreleased

This source checkpoint adds compact compiler feedback for agent iteration. The installed desktop package remains unchanged; full world-host integration qualification remains pending.

- `development.diagnostics` returns bounded, deduplicated compiler codes, messages and source locations while retaining the job's actual state and exit status. Raw logs remain available through `development.inspect`; an empty diagnostic list never implies success. [Development jobs](docs/DEVELOPMENT_JOBS.md).
- Native discovery advances to schema revision 47 for the development operations and kind-specific UI schemas. Agents caching discovery can detect the change.

## 0.0.40 — Unreleased

This checkpoint collects development since 0.0.39. The installed desktop package remains at its earlier qualified checkpoint. This entry tracks the next source checkpoint, not an available release download.

### Gameplay and authoring

- Native-owned C# components, generated accessors, template-based root-prop spawning and removal, with guarded runtime edits and save continuation. CoreCLR and Native AOT lifecycle checks cover Linux and Windows; arbitrary component membership changes remain unfinished. [Gameplay lifecycle](docs/GAMEPLAY_LIFECYCLE.md).
- Bounded component collections, qualified with Linux native and CoreCLR gameplay/save checks. Windows and Native AOT collection qualification remains pending. [Collections](docs/COMPONENT_COLLECTIONS.md).
- Explicit scalar save upgrades using stable field identities and guarded restoration. Linux CoreCLR old-save/new-game continuation is qualified; Windows and Native AOT integration remain pending. [Save upgrades](docs/SAVE_UPGRADES.md).
- Native UI state, compiled C# callbacks, Vulkan presentation and player/editor input routing. Physical-device and full desktop interaction qualification remains separate. [Game UI](docs/GAME_UI.md).
- Collection Room, a small C# sample combining movement, collection, UI and durable checkpoints, with Windows CoreCLR/Native AOT continuation checks. [Sample](examples/collection-game).

### Rendering and inspection

- Shared HDR composition and clustered direct-light assignment with bounded overflow fallback. [HDR composition](docs/HDR_COMPOSITION.md).
- Bounded frame submission and a typed render-pass schedule that validates resource identity, initialization and ownership. [Render schedule](docs/RENDER_SCHEDULE.md).
- Depth, world-space shading normals, backward UV motion and raw pixel probes for rendered observations. [Scene products](docs/SCENE_PRODUCTS.md).
- Optional deferred opaque lighting with bounded correctness checks on both development-laptop GPUs. No general performance or GI claim. [Deferred rendering](docs/DEFERRED_RENDERING.md).
- Optional FSR 3.1.4 reconstruction for Windows Vulkan, disabled by default. Integration checks pass, but moving scenes retain near-edge color residue; temporal quality and performance remain unqualified. Frame generation and DLSS are unfinished. [Reconstruction](docs/RECONSTRUCTION.md).
- Experimental spatial GTAO, disabled by default. Linux API/scheduling and bounded capture, reconstruction lifecycle and UI checks pass on both laptop GPUs. General visual quality and performance remain unqualified. [Ambient occlusion](docs/AMBIENT_OCCLUSION.md).

### Development workflow

- UI discovery declares panel, label and button text/action constraints, matching existing native validation. A focused schema/atomic-rejection regression is added; rebuilt-host execution remains pending. [UI contract](docs/GAME_UI.md).

- Bounded asynchronous native compile workers with Linux/Windows real-process checks, session-local compile receipts and UTF-8-safe diagnostic tails. Linux adapter and real SDK compilation pass; full world-host/package integration remains pending. [Development jobs](docs/DEVELOPMENT_JOBS.md).

- One external Codex-authored escape-room exercise passes independent compiled gameplay and checkpoint replay. Its public source fixture separately passes Windows CoreCLR controller replay and checkpoint continuation in a fresh native process. Headless logical UI only; graphical and physical-input qualification remains separate. [Original exercise](docs/evidence/m2-agent-game.json), [reproducible replay](docs/evidence/fixtures/agent-escape).

- Scene-camera smoothing with a session-local toggle: eased wheel zoom and flight acceleration/deceleration, canceled on lost focus/capture or external camera changes. Linux/Windows motion contracts and the Windows desktop regression pass. [Camera controls](docs/DESKTOP_EDITOR.md#scene-navigation).

- Native stdio MCP interface with compact discovery and exact world-operation forwarding. Linux protocol tests pass; real authoring/persistence and shared headless endpoint tests pass on Linux and Windows. Bounded Codex and Claude Code CLI authoring exercises pass. A development Agent window separately passes one Windows Codex chat edit through the editor-owned endpoint; broad autonomous game creation and physical-input qualification remain pending. [Client setup](docs/AGENT_CLIENTS.md). [MCP interface](docs/MCP.md), [evidence](docs/evidence/m2-mcp-shared.json).

- Focused native discovery: list operation/component names or retrieve one schema or contract section. Linux protocol and native scope tests pass. Measured responses are 2,092 bytes for the catalog and 860 bytes for `entity.query`, versus 110,867 bytes for full discovery; these are response sizes, not model-token or latency measurements. Windows compilation passes; execution remains unqualified. [Discovery](docs/WORLD_SERVICE.md#focused-discovery-development), [evidence](docs/evidence/m2-focused-discovery.json).
- Removed an unnecessary dependency from scene data to renderer settings and diagnostics. The full Linux build and all optional baseline object rebuilds pass. Renderer-header dependencies fall from 77 to 17 across the same baseline objects (60 removed). The Windows build and graphics fixtures compile successfully; the same Windows comparison falls from 85 to 31 objects (54 removed). Wall-clock measurements and hardware qualification remain pending. [Dependency evidence](docs/evidence/m2-build-dependencies.json).
- Reworked the README around agent workflows, current capabilities, setup and documentation, with explicit creator/architect and implementation credits.

- Opt-in MCP PNG observations preserve capture receipts and distinguish image-conversion failures from unknown operation outcomes. Linux codec/protocol/regression tests and archived SDL capture conversion pass; fresh GPU-image delivery and simple color identification also pass with Codex and Claude Code. [Observation evidence](docs/evidence/m2-agent-observation.json). [Evidence](docs/evidence/m2-mcp-images.json).

## 0.0.39

The earlier editor-audio checkpoint added Game-camera audio output, guarded audio controls and bounded DSP work, alongside the existing profiler, gamepad assignment, C# components and durable save workflows. Detailed tests and limitations are preserved in the [implementation record](docs/IMPLEMENTATION_STATUS.md) and [editor audio evidence](docs/evidence/m2-editor-audio.json).
