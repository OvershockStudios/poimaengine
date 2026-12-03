# Author gameplay, cameras and UI

[Task playbooks](../PLAYBOOKS.md)

For a rendered grip or blocked reach, see [character motion review](character-motion.md).

## Choose a discipline

| Task | Start with | Check in the game |
| --- | --- | --- |
| Plan a game from a description | [Game brief interview](../GAME_BRIEF.md) | Compare the first build with the creator’s agreed player experience and decisions. |
| Camera and staging | [Authored lenses](../CAMERA_LENSES.md), [camera motion](../CAMERA_POSES.md), and [subject focus](../DEPTH_OF_FIELD.md#keep-a-moving-subject-in-focus) | Match framing, focus and input timing. Check that camera effects leave player aim and control intact. |
| Interactions | [Choose an interaction from the brief](#choose-an-interaction-from-the-brief) | Exercise the player's real input and observe the expected world change or feedback. |
| Check the first interaction at spawn | [Spawn affordance check](../../examples/spawn-affordance/README.md) | Check the initial camera, first collider hit and Use range. Then drive the real input and confirm the rendered prompt. |
| Melee contact | [Blade sweeps](../MELEE_CONTACT.md) and [pose comparisons](../POSE_FRAME_COMPARISON.md) | Inspect the moving blade at the active ticks. Test a clear miss, a solid blocker and save continuation after first contact. |
| Game UI | [Native UI authoring](../GAME_UI.md) and [presented UI inspection](../PLAYER_UI_OBSERVATION.md) | Check the creator's licensed artwork for a cohesive set of frames and icons. Verify the rendered layout, contrast, focus, clipping and navigation at the target resolutions and input modes. |

## Choose an interaction from the brief

- Use [Last Glass](../../examples/last-glass/README.md#verification) when
  walking into a place or pushing a real object is the interaction. Native
  physics moves the loose cover and a location goal reveals the success
  label. Hold forward at the jammed shutter to verify that it stays blocked,
  then take the alternate route and check cover movement, a clear ray, and
  arrival at the apron.
- Use a [native `use_goal` label](../GAME_UI.md#reveal-a-goal-label-when-the-player-uses-a-prop)
  when aiming at a prop and pressing Use only needs to reveal a completion
  message. Confirm the label schema on the installed host advertises
  `use_goal`, available in 0.0.638. Verify that approach alone, Use just
  out of reach, looking away, and a nearer collider all leave the label
  hidden. Approaching into reach and pressing Use on the first collider
  hit should reveal it at the committed tick.
- Use [Trail Signal](../../examples/signal-feedback/README.md#build-and-exercise)
  when a focused Use press needs gameplay state and coordinated cues.
  This compiled C# example compares an out-of-reach press and an occluded
  press with an accepted press. Check the objective change, actual
  particle births, and a chime with nonzero captured audio. Repeat Use
  after the cues drain and after a cold restore to check that completion
  does not fire twice.

## Direct a camera through timed compositions

Use the optional [cinematic camera source](../../packages/camera/README.md)
for an agent-authored shot on a dedicated camera. Author the keys in metres
relative to its fixed authored pose and use the game callback to drive the
path clock. The segment eases to rest at each key. Compare committed world
poses and forward vectors at the joins, then seek back to selected ticks and
check the same compositions before rendering the shot.

## Start with a complete example

Collection Room's development directory is not an exported game
bundle; its guide links to the separate native-gameplay and project export
contracts.

| Result | Guide | Prerequisites | Completion check |
| --- | --- | --- | --- |
| Give an NPC a repeating schedule | [Routine Yard](../../examples/routine-yard/README.md), [daily routine API](../../packages/ai/README.md#daily-routines) | Simulation, baked navigation, game UI and the matching .NET 10 gameplay SDK and CoreCLR bridge. | Verify physical arrival at authored destinations, temporary reassignment across midnight and exact selected observations after same and fresh-process saves. Optional Vulkan readbacks check the rendered keeper position. |
| Let two scheduled NPCs stop to greet each other | [Village Crossing](../../examples/village-crossing/README.md#replay-the-encounter) | Simulation, navigation, game UI and CoreCLR. Use contact-preserving checkpoints for exact continuation during a turn. | Save as the pair turn to face each other. Change the clock during the greeting, then verify that each actor resumes the destination for its own schedule after a fresh-process restore. |
| Steer pedestrians around each other on an open plaza | [Avoidance Plaza](../../examples/avoidance-plaza/README.md) | Baked navigation, capsule physics and CoreCLR. | Compare the head-on, crossing and stationary cases with solo and near-miss controls. Measure center separation, arrival at each original destination and continuation after restoring mid-pass. |
| Coordinate three walkers through a village lane | [Village Lanes](../../examples/village-lanes/README.md) | Shared baked floor, capsule physics, static axis-aligned walls and CoreCLR. | Compare pairwise and joint commands using the same actors. Check wall and peer clearance, preserved goals and fresh-process continuation. |
| Let pedestrians yield to a moving cart | [Cart Crossing](../../examples/cart-crossing/README.md) | Baked navigation, capsule physics, kinematic cart and CoreCLR. | Save during the crossing and verify each walker resumes the original route after loading. |
| Have two NPCs yield at a narrow doorway | [Doorway Crossing](../../examples/doorway-crossing/README.md) | Simulation, navigation, game UI and CoreCLR. | Approach from both ends at once. Save while one actor waits, reload, and verify clearance and eventual passage for both actors on the outbound and return trips. |
| Give an NPC sight and last-seen memory | [Perception Yard](../../examples/perception-yard/README.md), [optional package](../../packages/ai/README.md) | Engine 0.0.217 with simulation, managed gameplay, game UI, matched SDK/bridge and .NET 10/C# 14. Linux headless and Windows CoreCLR qualified. | Run real native occlusion cases, inspect explicit scalar memory and independently verify complete rollback, warm/cold saves and continuation. No renderer is required. |
| Play a first-person collection game and continue a checkpoint | [Collection Room](../../examples/collection-game/README.md) | Simulation, game UI and the matching compiled C# gameplay backend; .NET 10 SDK to build gameplay; Python for the launcher. CoreCLR also needs the matching bridge and hostfxr. Interactive play needs Windows Vulkan. | `--verify` checks collection through native input/raycast and continuation in a fresh process. Optional captures need a renderer and chosen GPU. |
| Run a guard's patrol, investigation and pursuit | [Patrol Room](../../examples/managed/PatrolGame/README.md) | Simulation, managed gameplay, game UI, matching CoreCLR bridge/hostfxr, .NET 10 SDK and Python. Interactive play needs Windows Vulkan. | The documented headless verifier checks decision outcomes, wall occlusion, compatible reload and fresh-process checkpoint continuation. |
| Drop a held prop and verify its motion | [Release to world physics](../ITEM_ATTACHMENTS.md#release-to-world-physics) | Native 0.0.258, simulation, a live item attachment and a dynamic box template. Windows Vulkan for captures. | Inspect the item pose and explicit launch velocities, confirm world visibility, and compare cold and uninterrupted motion through floor contact. Reclaim the visual and retire the proxy. |
| Wire a drop input into compiled gameplay | [Compiled held-item release](../../tests/fixtures/item_attachment_release_gameplay/README.md) | Native 0.0.259, simulation, compiled gameplay and `item_attachment_release_v1`. | Read a blocked-release result, retry from the saved tick, and check the final animated pose, world physics and same-tick save after the drop action. |
| Pick up a dropped prop | [Sampled pickup](../ITEM_ATTACHMENTS.md#pick-up-a-released-item) | Native 0.0.260, simulation, released item with an active dynamic proxy, and cooked hand and prop samples. C# uses `item_attachment_pickup_v1`. | Verify the grip at the final pose, check the body's retirement with a ray query, and reload the previous miss and successful pickup in separate processes. |
| Add procedural recoil, bob, sway and shake | [FPS Feedback Range](../../examples/fps-feedback/README.md) | Engine 0.0.208 or newer with `camera_pose_v1`, matching gameplay SDK, simulation, managed gameplay and game UI; .NET 10 SDK, Python and platform hostfxr. Interactive playback also needs Windows Vulkan. | Separate logical aim from camera/weapon effects, cycle authored/seeded/hybrid modes, and inspect complete same/fresh-process save continuation. Independently toggle [effect](../PLAYER_POSE_PRESENTATION.md) and [FOV](../PLAYER_LENS_PRESENTATION.md) interpolation; configure the sample’s [foreground clearance](../VIEWMODEL_CLEARANCE.md) capsule. New-consumer Native AOT/export remain separate. |
| Play a compiled first-person traversal course and continue its checkpoint | [Traversal Yard](../../examples/traversal-yard/README.md) | Matching 0.0.127 engine/SDK and component manifest, pinned CC0 body/Idle/Run sources or a prepared cooked world, Python; simulation, navigation, game UI and the selected compiled backend. Optional images need Windows Vulkan. Export needs an installed stripped runtime and Native AOT artifact. | Complete the steps, crouch passage, physical lift, three beacons and return using semantic inputs; verify full version-9 saves across cold owners and real UI controls. CoreCLR/Native AOT gameplay, AMD captures and relocated Windows Native AOT playback/course/save checks passed. |
| Verify settings and checkpoints in a relocated Windows game | [Exported player settings](../EXPORTED_PLAYER_SETTINGS.md) | Matching engine/installed runtime, genuine published settings Native AOT fixture, native Windows Python, accessible desktop and Vulkan; new output directory | Native-window UI routing, final live settings, save replacement, source-free launch and immutable bundle inventory. |

## Continue an existing project

| Task | Guide and prerequisites | Check the result |
| --- | --- | --- |
| Add inspectable weapon actions | [Weapon actions](../WEAPON_ACTIONS.md) and [range sample](../../examples/weapon-actions/README.md); supporting C# gameplay host/SDK, fixed-tick input and saved primitive fields | Drive hit/recoil effects only from accepted Shot events; verify cadence, interrupted reload accounting and complete cold save continuation. |
| Author a reusable hierarchy and resolve its live members | [Runtime instances](../RUNTIME_INSTANCES.md); supporting simulation build, frozen recipe graph and focused schemas; compiled resolution additionally requires a matching SDK/bridge or Native AOT artifact declaring hierarchical_instances_v1 | Inspect the committed local-to-live map, verify independent copies and guarded receipt replay, repair incoming references before removing the whole root, and observe saved/restored state. Source oracle links do not establish qualification on a different build. |
| Upgrade a retained hierarchical game checkpoint | [Save-upgrade task](../SAVE_UPGRADES.md#task-upgrade-a-retained-hierarchical-game) and [compiled fixture instructions](../../tests/fixtures/instance_save_evolution/README.md); supporting engine, exact retained source world/cooked closure/slot, separate real source/target gameplay artifacts and target manifest. Native AOT images require separate processes. | Verify the source before retirement, approve every capacity change, preserve root/member maps and ordered arrays, inspect new defaults and immediate native state, then check actual compiled callbacks and same/fresh-owner continuation. A denied edge must leave current state and original storage unchanged; loading alone does not write an upgraded slot. |
| Build and continue a small compiled first-person game | [Relay Yard](../../examples/relay-yard/README.md); matching native gameplay artifact and component manifest, original licensed FBX files and simulation/navigation/import support. Graphical export additionally needs a stripped Windows runtime and Vulkan. | Drive actual controller pickups, native courier navigation and animation, compiled menus and guarded checkpoints. Export, remove owned source and load partial progress in a fresh game service before completing the objective. Retain failed attempts and distinguish semantic input/readbacks from physical-device qualification. |
| Evolve and complete a retained compiled game | [Relay Yard upgrade](../../examples/relay-yard/UPGRADING.md) and [gameplay/content boundary](../ALPHA_GAMEPLAY_PROFILE.md); actual retained source world, cooked closure, checkpoint and artifact, plus a separately compiled persistent target. | Exact-restore the source first, explicitly authorize a hash-bound edge, inspect every preserved field/native state before callbacks, complete the remaining game, then deliberately save and exact-reopen the target in a fresh process. Rejected loads and retries must leave committed state and original storage unchanged. |
| Configure portable player preferences and launch a game | [Player settings](../PLAYER_SETTINGS.md); supporting native build, writable profile parent directory, authored camera and optional existing input profile. Visible checks need Windows Vulkan; export needs a matching runtime. | Preview and commit a guarded sparse patch, inspect its receipt, launch with the observed settings revision and check effective values, sources and presentation outcomes. Preferences and authored/save state remain separate. |
| Adjust and observe live player preferences | [Live-settings task](../PLAYER_SETTINGS.md#task-adjust-and-observe-a-live-player); matching 0.0.80 Windows simulation/rendering build, installed Python client, active shared-headless interactive player and new capture outputs. Visible UI needs authored logical controls; actual output gain needs enabled audio. | Preview without publication, commit with separate control/configuration guards, wait for the exact presented revision and capture without advancing simulation. Recover an exact receipt and inspect frozen graphics versus next-launch intent. Persist a profile separately; compiled settings menus and physical input/audio behavior are separate checks. |
| Build and verify a compiled native settings menu | [Compiled settings task](../COMPILED_PLAYER_SETTINGS.md#task-author-and-use-the-compiled-menu); matching 0.0.81 SDK/bridge or Native AOT artifact, simulation and native UI. Attached menu checks additionally need Windows Vulkan and `--capture`. | Verify unavailable headless callbacks, staged/accepted tickets, rollback and same/fresh-owner saves. Inspect the rendered menu and independent FOV/UI readbacks; distinguish current graphics from next-launch intent. |
