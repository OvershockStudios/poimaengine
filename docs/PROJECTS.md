# Projects and native game bundles

Poima 0.0.24 adds a project manifest, a first-person starter, read-only project inspection, and export into a self-contained content directory with an installed native Poima runtime. The same compiled API serves the CLI. This is the first distribution path for the existing native simulation/player; a package manager and a finished production shipping pipeline remain future work. Version 0.0.35 adds [native compiled C# gameplay](NATIVE_GAMEPLAY.md) through project/game manifest v2.

[Checkpoint evidence](evidence/m2-projects-editor-docking.json) records 11 project/export checks on both Linux and Windows, 24 headless and 28 simulation checks, and relocated native replay on both laptop GPUs. The relocated replay reproduces source pixels and final state with unchanged bundle contents; platform and deployment limits below still apply.

## Create and inspect

The parent directory must already exist. Creation requires a new directory, including when the requested destination is an existing empty directory.

```sh
./build/headless/poima project create build/MyRoom --name "My Room"
./build/headless/poima project inspect build/MyRoom/project.poimaproject
```

The create command returns the manifest path in `result.manifest`. A
`.poimaproject` file contains the JSON project manifest. You can rename it
within its project directory and pass the new path explicitly. Existing
`project.json` files still support inspection, gameplay adoption, export, and
direct editor launch. Gameplay adoption receipts include the manifest filename,
so use the original filename to retry an earlier adoption request.

New projects contain an editable `AGENTS.md` and a `CLAUDE.md` that imports
it. They guide the installed coding agent through the
[game brief interview](GAME_BRIEF.md) before authoring a new game.
They can be changed or removed by the project owner. They are not required for
project inspection, editing, saves or export, and are not included in a shipped
game.

The starter contains `project.poimaproject`, `world.json`,
`settings/default.poima-input.json`, and a [starter playtest suite](GAME_VERIFICATION.md)
at `game.verify.json`. Its world has a solid floor, a capsule character, a child camera, and an Environment with a procedural sky and shadow-casting directional Sun. New starters explicitly use 1024-pixel shadow maps, fractional PCF filtering, and
Sun shadows with 80-metre coverage, depth bias 0.0001 and normal bias 0.005 metres.
These starter choices do not rewrite existing worlds: an omitted authored filter
still falls back to point PCF. See [shadow authoring and filter precedence](SHADOWS.md#filter-selection). The persisted v2 input profile supplies keyboard/mouse and gamepad defaults. Creation removes its own writer-lock sidecars before publication.

Add `--gameplay` after the project name to include editable C# starter
source. The packaged Windows launcher selects this when it includes the
authoring pack. The initial project opens and plays its scene immediately.
Publish and attach the source to enable its first gameplay rule.
[Creator gameplay guide](CREATOR_GAMEPLAY.md)

Project inspection validates the world and every referenced cooked asset without creating writer sidecars or repairing files. It reports the project identity, entry entities, authored revision, dependencies, audio requirement and optional input profile. Missing worlds are errors; inspection never creates a blank replacement.

A project manifest has this shape; actual generated identities differ:

```json
{
  "format": "poima.project",
  "version": 1,
  "project_id": "0123456789abcdef0123456789abcdef",
  "name": "My Room",
  "entry": {
    "world": "world.json",
    "controller": "00000000000000000000000000000002",
    "camera": "00000000000000000000000000000003"
  },
  "input_profile": "settings/default.poima-input.json",
  "audio": false
}
```

`input_profile` is optional; `audio` is optional and defaults to `false`. Unknown fields, duplicate JSON keys, unsupported versions and incorrect types are rejected. Version 1 has no gameplay field. Version 2 requires `gameplay: {"descriptor":"gameplay/native-gameplay.json","values":{}}`, where `values` is optional. The descriptor names an inventoried native compiled game artifact; development IL and hostfxr are not shipped by this route. See [native gameplay](NATIVE_GAMEPLAY.md) for schema, target and module lifetime rules.

### Find the built-in source package guides

The entries for `poima.ai`, `poima.weather` and `poima.interaction` in
`project.package.list` include optional `reference_guides`. Pass any listed ID to
`poima_reference` as `guide` to read that guide in the agent session. This
metadata is available from the CLI catalog too. In the AI package,
`ai-navigation-follower` explains how to persist and advance copied Detour
route corners with `NavigationFollower.cs`. The interaction package links
`focused-interaction` for camera-centred Use and handoff. The package digest
identifies the source inventory, and installation receipts retain that identity.
[Install built-in gameplay source](CREATOR_GAMEPLAY.md#install-built-in-gameplay-source) ·
[Windows 0.0.586 MCP qualification](evidence/m2-windows-586-source-package-mcp.md)

### Change the startup splash

Standalone interactive games show a brief Poima wordmark during startup.
The optional Boolean `startup_splash` defaults to `true` and exports with the
project. In the creator, open the **Project settings** icon and clear
**Show the Poima splash in exported games** before building again.
For CLI authoring, use the manifest SHA-256 from a fresh `project inspect`.

```sh
poima project splash MyRoom/project.poimaproject --enabled false --expected-manifest-sha256 SHA256
```

The command checks the manifest identity and writes only when the value
changes. A stale digest requires another inspection. Exports already built
keep their captured settings. `game inspect` reports the effective setting.
The window holds the wordmark for about 850 milliseconds after its first
presentation. Gameplay ticks, audio initialization and gameplay input begin
afterward. Escape and window close work during the splash. A display that
offers only a UNORM surface starts directly. Editor play,
verified preview, headless runs, replay and capture or frame-bounded commands
start directly. An interactive report counts splash presentations separately
from gameplay frames.

### Set the exported game's graphics defaults

Open **Project settings** in the creator and choose the exported game's lighting
path, post-process antialiasing, reconstruction, and world sample count.
Select **Default** to leave a field unset. Save applies graphics and splash
changes in one guarded write.
Build again to include these settings in the export. **Play verified build** uses the
selected build's settings, and the live editor preview keeps its own settings.

An agent can apply the same settings using the manifest digest from
`poima project inspect`.

```sh
poima project configure MyRoom/project.poimaproject \
  --expected-manifest-sha256 SHA256 \
  --patch '{"startup_render":{"lighting_path":"deferred","reconstruction":"fsr3_native"}}'
```

The patch changes only the top-level fields it supplies. The optional
`startup_splash` Boolean sets the wordmark. `startup_render` replaces the
previous graphics object. Set it to `null` to remove the object. An empty
object leaves all four graphics choices at their launch defaults.

| Graphics field | Accepted values |
| --- | --- |
| `lighting_path` | `forward`, `deferred` |
| `post_aa` | `none`, `fxaa` |
| `reconstruction` | `none`, `fsr3_native`, `fsr3_quality`, `fsr3_balanced`, `fsr3_performance` |
| `samples` | `1`, `4` |

Deferred lighting, FXAA, FSR, and textured particle sprites require one world
sample. FXAA and FSR are mutually exclusive. Export checks the authored scene
and package capabilities before publishing. FSR requires a runtime built with
FSR3 support. `project inspect` reports the authored choices and sprite
dependency, including when a later scene change needs a settings repair.
`game inspect` reports the choices stored in the verified bundle.

### Choose the project's default input profile

Create and validate the profile using [input profile tools](INPUT_PROFILES.md)
before selecting it. Use the current manifest digest reported by
`project inspect`.

```sh
poima project configure MyRoom/project.poimaproject \
  --expected-manifest-sha256 SHA256 \
  --patch '{"input_profile":"settings/parcel.poima-input.json"}'
```

The selector is relative to the project manifest, including when the entry
world is in a nested directory. The selected file must be a valid persisted
input profile inside the project. Set `input_profile` to `null` to remove the
selection and use the engine defaults. Either operation leaves profile files
in place. Repeating the same selection against the latest digest reports
`changed: false`. A stale digest requires a fresh inspection. Build again to
include the newly selected profile in a standalone game.

An MCP authoring client with a configured
[development profile](DEVELOPMENT_PROFILES.md) can discover `project.configure`
and call it through `poima_call`. Supply the profile name, the manifest path
relative to that profile's project root, the manifest digest from
`project.inspect`, and an input-profile patch.

```json
{"method":"project.configure","params":{"profile":"creator","project":"MyRoom/project.poimaproject","expected_project_sha256":"SHA256","patch":{"input_profile":"settings/parcel.poima-input.json"}}}
```

The manifest must refer to the entry world owned by the connection. To repair
a missing or unreadable selected profile when normal project opening fails,
open the entry world directly with the same development profile and submit
the current manifest digest. A successful change applies to the next launch.

Paths resolve relative to the manifest's directory, independently of the process working directory. Relative content paths use `/` separators and ASCII letters, digits, spaces, `_`, `-` and `.`. Absolute paths, backslashes, traversal components, Windows device names, trailing dots/spaces, symlinks and content-path junctions are rejected. Display names and the containing project directory can use UTF-8. Relative paths are bounded to 1,024 bytes and components to 128 bytes; project manifests are bounded to 64 KiB.

The entry IDs must identify a `CharacterController` and `Camera`. The controller must be an unscaled hierarchy root with only Y-axis rotation. Its configured camera must be the selected camera and a direct child. World validation also checks the existing component and reference rules.

Edit the source world using the [world service](WORLD_SERVICE.md), [shared sessions](SHARED_SESSIONS.md), or the existing native authoring API. Project inspection reads the committed source files; it does not publish unapplied Inspector drafts.

Pass the manifest directly to `poima mcp --project`, `poima world --project`,
or `poima serve --project ... --endpoint <name>` to author the entry world.
Use the editor's endpoint if it already owns that world. These commands open
an authoring session. Runtime and compiled gameplay start through the usual
explicit service operations. [Connect an agent](AGENT_CLIENTS.md#connect-a-project)

## Attach compiled gameplay

[Native gameplay adoption](PROJECT_GAMEPLAY_ADOPTION.md) verifies and copies a
published artifact into a new project-owned directory, then updates the manifest
with exact hash guards and a durable retry receipt. It preserves older artifacts
and later project edits. `project inspect` reports `manifest_sha256` and
`world_sha256` for these checks. Adoption is also available through configured
world-service profiles and the separately authorized MCP build tool.

## Install a runtime and export

Export takes an installed runtime tree. Its root contains `runtime.json`.

### Use the Windows Creator package

The Windows Creator preview includes an export-ready runtime in
`samples\Collection Room\runtime`. Use the CLI and runtime from the same
package. From PowerShell in the installed engine folder, export an existing
project into a new folder:

```powershell
.\poima.exe project build "D:\Projects\MyRoom\project.poimaproject" `
  --output "D:\Games\MyRoom" --runtime ".\samples\Collection Room\runtime"
.\poima.exe game inspect "D:\Games\MyRoom\game.json"
```

The output folder's parent must already exist. This route uses the project's
saved scene and any already attached compiled gameplay. It requires no C++
or C# build tools. To test player behavior, use the [game verification suite
guide](GAME_VERIFICATION.md#run-and-inspect) with the exported executable.

If you pass the Creator installation folder itself, the CLI points to the
sample runtime. Use that directory explicitly to retry. If the sample files
are missing or damaged, restore the matching preview package.

### Build and install a runtime from source

Build a renderer-and-simulation configuration and install it into a dedicated prefix. For the existing Windows cross-build route:

```sh
cmake --build build/windows-runtime --target poima poima_desktop
cmake --install build/windows-runtime --strip --prefix build/runtime-windows

./build/headless/poima project build build/MyRoom/project.poimaproject \
  --output build/MyRoom-game --runtime build/runtime-windows
./build/headless/poima game inspect build/MyRoom-game/game.json
```

The Windows preset enables the desktop bridge; build both targets before installing. If your configuration disables the bridge, build `poima` alone.

Use the configured toolchain to strip runtime debug symbols during shipping
installation. Keep the development build for debugging. Debug-symbol executables
can exceed the exporter's 256 MiB per-file budget; install into a new prefix and
verify the resulting player rather than expanding the budget to ship symbols.

The exporter accepts only `runtime.json`, `bin/`, `lib/` and `share/poima/` in its runtime root. The default install includes only runtime files, including when the desktop bridge is enabled. Its C ABI development header is opt-in: `cmake --install build/windows-runtime --component Development --prefix build/desktop-sdk`. Keep that SDK prefix separate from the runtime. Use a fresh runtime prefix if an older installation left development headers in it; CMake does not remove obsolete installed files.

The exporting headless executable and installed runtime must have the same exact engine version. The runtime descriptor, generated and installed by CMake, is `runtime.json`. The current services extent is 528 bytes. Read the generated feature list for the actual build, with navigation conditional on its configuration. Check it against the native contract with `python3 tests/runtime_descriptor_contract.py --runtime build/runtime-windows/runtime.json`. This example shows a 0.0.230 runtime with audio, managed gameplay, navigation and the desktop bridge disabled:

```json
{
  "format": "poima.runtime",
  "version": 1,
  "engine_version": "0.0.230",
  "gameplay_services_version": 7,
  "gameplay_call_version": 1,
  "gameplay_call_bytes": 80,
  "gameplay_services_bytes": 424,
  "gameplay_features": [
    "baseline_v7", "gameplay_persistence_v1", "component_collections_v1",
    "animation_inertial_v1", "animation_layers_v1", "character_input_v1",
    "hierarchical_instances_v1", "player_preferences_v1", "input_actions_v1",
    "hit_regions_v1", "animation_ik_v1", "animation_root_motion_v1",
    "camera_lens_v1", "character_stance_v1", "animation_ik_end_orientation_v1",
    "animation_grounding_control_v1", "animation_rate_v1", "camera_pose_v1",
    "capsule_cast_v1", "physical_rig_v1"
  ],
  "target_os": "Windows",
  "target_arch": "x86_64",
  "executable": "bin/poima.exe",
  "features": {
    "simulation": true,
    "renderer": true,
    "audio": false,
    "managed": false,
    "native_gameplay": true,
    "game_ui": true,
    "navigation": false,
    "editor": false
  }
}
```

Authored worlds with UI controls additionally require `features.game_ui: true`, produced by `POIMA_ENABLE_GAME_UI=ON`. Missing `game_ui` defaults to false for older metadata; both export and bundle verification enforce it. The default layout embeds its font and does not depend on the working directory.

Actual feature values come from that build. A Linux descriptor uses `target_os: "Linux"` and `bin/poima`. Both targets currently require `x86_64`. Simulation and renderer must be enabled; gameplay projects additionally require `native_gameplay: true` (an absent feature defaults to false); an audio-enabled runtime is required when the world dependency inspection or project audio flag requires it. On Linux, the runtime executable must retain owner-execute permission. Windows-to-Linux export is rejected because executable-mode preservation has not been qualified.

The installed tree includes the executable and dependency notices under `share/poima/`. Audio builds also install `bin/phonon.dll` on Windows or `lib/libphonon.so` on Linux. SDL, NVRHI, Jolt and the Windows compiler runtime are statically linked in the existing configuration. The graphics shaders are embedded; the bundle does not need shader sources or DXC. Windows still needs its supported OS/UCRT components and system Vulkan loader/driver. These system dependencies are not copied out of the development machine.

The current Steam Audio path uses CPU acoustics. `phonon.dll` has delayed imports for optional accelerated audio components; copying this CPU runtime does not qualify those optional GPU audio paths.

A resulting bundle is organized as follows:

```text
MyRoom-game/
  game.json
  launch.cmd                         # launch.sh for Linux
  content/
    world.json
    world.json.assets/               # present when dependencies exist
      <sha256>.pmodel
      <sha256>.pimage
      <sha256>.paudio
    default.poima-input.json         # when configured
  runtime/
    runtime.json
    bin/poima.exe                    # bin/poima for Linux
    bin/phonon.dll                   # optional; Linux uses lib/libphonon.so
    share/poima/...
```

The content closure includes all referenced assets, including invisible meshes and disabled emitters. `StaticMesh`, `SkinnedMesh` and `AnimationRig` reference cooked models. A material texture map references a cooked model when it selects an embedded image, otherwise a cooked image. Audio emitters reference cooked audio. Models already embed their geometry, material images, skins and animation curves; source glTF files and their original external textures are not copied. Unreferenced cooked assets, lock/staging files and previous-world backups are excluded. The bundled world removes authoring receipts and retired-ID bookkeeping; its original identity, revision and entities remain.

`game.json` records the project identity, entry IDs, engine target, audio/input settings, source world revision/hash, and a sorted inventory of payload paths, sizes, SHA-256 hashes and roles. Its source hash describes the original authored world bytes; the inventory separately hashes the sanitized bundled world. The manifest excludes its own hash. Bundle identity contains no export timestamp or absolute source path. Hashes detect changes relative to the manifest; they are not publisher signatures.

Budgets are 4,096 payload files, 256 MiB per file and 1 GiB total payload, alongside existing world/model/image/audio limits. The game manifest is limited to 4 MiB. Export validates and rechecks source content, copies into owned staging, verifies the staged bundle, and refuses destinations overlapping the source project or runtime tree.

## Publication and immutability

[Project recovery](PROJECT_RECOVERY.md) keeps a verified export paired with
the editable source checkpoint that made it. Leads can also
[stage changes from separate worker drafts](PROJECT_RECOVERY.md#create-worker-drafts-and-stage-an-integration)
from an editable source checkpoint.

Existing output directories are never replaced. Successful creation/export reports `publication`:

Windows retries directory publication only for errors 5, 32 and 33, at most ten
attempts within a 500 ms window after the first failed move. Each retry checks
that the destination remains absent and that the owned staging directory, its
identity and its complete contents remain unchanged. Permanent errors still
fail; retries change no permissions or file attributes. These errors alone do
not identify which process or policy caused the failure.
The deadline guards retry admission; it is not an operating-system I/O timeout.

The CLI also reports `publication_attempts` and `publication_wait_ms`. The latter
measures time spent in retry sleeps, excluding verification and copying. Linux
reports one attempt and zero retry wait. Failed Windows publication includes
the native error code, attempt count and path/attribute diagnostics.

- `atomic_directory`: the platform publishes the prepared directory with no-replace rename semantics.
- `manifest_last`: used on Linux filesystems such as WSL DrvFS that reject `renameat2(RENAME_NOREPLACE)`. Poima reserves a new destination with `mkdir`, creates payloads exclusively, writes the manifest last, and removes an incomplete marker only after completion.

The fallback exposes a directory while it is being populated; project/game readers reject it while `.poima-incomplete` exists. If publication fails or is interrupted, a partial **new** destination can remain. It is not reused automatically: inspect/remove it explicitly or retry into a different destination. No fallback uses an ordinary replacing rename to bypass an existing directory.

On Windows, file validation uses extended paths for staged worlds, input
profiles, and publication markers. Paths returned by project and game
commands retain their ordinary absolute spelling.

`game inspect` and `game run` verify the inventory and dependency closure. Missing, modified, extra or incorrectly classified files are errors. Put captures, reports, replay experiments and other added files outside the bundle. To change shipped content, edit the source project and build a fresh destination.

Like `project inspect`, `game inspect` reports `needs_bc7_material_images: true`
when the verified dependency closure contains BC7 material images. It omits the
field when no BC7 material images are required. The field describes the cooked
content in the bundle, even if the packaged runtime supports BC7 independently.
`needs_model_vertex_colors` remains a separate content requirement.

## Run or replay

On Windows, double-click the bundle's `launch.cmd`, or run its native executable directly:

```text
MyRoom-game\runtime\bin\poima.exe game run MyRoom-game\game.json
```

On Linux use `./MyRoom-game/launch.sh`. The convenience launchers locate their own bundle; direct CLI paths follow the ordinary process working directory. `game inspect` can inspect a foreign-target bundle, and a Linux host can export an installed Windows runtime without executing it. `game run` requires the executable's OS and architecture to match the bundle and requires its simulation/Vulkan player capabilities.

The player reads the bundled world and profile without writer sidecars. Runtime state stays in memory; running does not persist edits into the bundle. The existing player supports keyboard/mouse, the configured gamepad profile and window resizing. The Windows launcher enables [game saves](GAMEPLAY_SAVES.md) under `%LOCALAPPDATA%\Poima\Games\<project_id>\Saves` and forwards command-line arguments. Supply `--save-root` to select a different existing external directory. The project ID keeps the default location stable across exports and relocation; ordinary save-image compatibility rules still apply. Direct native launches and the Linux launcher require explicit storage setup. [Player preferences](PLAYER_SETTINGS.md) use external `.poima-settings.json` profiles.

| Option | Behavior |
| --- | --- |
| `--gpu N` | Vulkan device index, 0–4095; omit for automatic selection. |
| `--frames N` | Interactive frame limit, 1–36000; omit to run until the player closes. |
| `--replay PATH` | JSON array of semantic input segments; mutually exclusive with `--frames`. |
| `--capture PATH` | Final BMP at an external, previously absent path. |
| `--report PATH` | Native result JSON at an external, previously absent path. |
| `--save-root PATH` | Existing external save directory; overrides default storage. |
| `--default-save-root true\|false` | Windows `game run` opt-in for per-user, per-project storage; direct CLI default is false. The generated Windows launcher supplies true. |
| `--save-write-mode synchronous\|background` | Gameplay write mode; requires an explicit or enabled default save root. [Storage behavior](GAMEPLAY_SAVES.md#configure-storage). |
| `--width N`, `--height N` | Each 128–4096; defaults 960×540. |
| `--lighting-path forward\|deferred` | Overrides the bundle's lighting path. The fallback is `forward`. Deferred uses one world sample. [Deferred rendering](DEFERRED_RENDERING.md#select-the-path). |
| `--post-aa none\|fxaa` | Overrides the bundle's display-space antialiasing. The fallback is `none`. FXAA uses one world sample. [Single-sample antialiasing](DEFERRED_RENDERING.md#single-sample-antialiasing). |
| `--reconstruction MODE` | Overrides the bundle's FSR mode. Use `none` to disable an authored mode. [Reconstruction modes](RECONSTRUCTION.md). |
| `--samples N` | 1 or 4. An explicit flag wins and must satisfy the selected effects. Without it, single-sample requirements win, then the bundle's sample count, then external preferences. The fallback is 4. |
| `--frames-in-flight N` | 1 or 2; explicit graphics submission limit, overriding stored/session settings. |
| `--settings-profile PATH` | Existing portable player profile outside the bundle. |
| `--settings-revision N` | Require the exact profile revision; needs `--settings-profile`. |
| `--settings-overrides JSON` | Sparse validated launch-only settings object. [Keys, precedence and outcomes](PLAYER_SETTINGS.md). |

Capture/report parent directories must exist. Their destinations must differ, be outside the bundle and not overlap the replay input. Existing destinations are rejected. The report file contains the result object, including the player report, final runtime state and entry entity states; stdout contains the normal structured reply envelope.

A replay file can contain:

```json
[
  {"ticks": 120},
  {"ticks": 60, "move": [0, 1]},
  {"ticks": 1, "look": [20, 0], "jump": true}
]
```

Replay files are bounded to 1 MiB and 1–256 segments. Each segment uses the [player replay contract](PLAYER.md), including permitted motion and sound commands; total replay length is bounded. Replays use semantic input rather than physical keybindings. The project's `audio` flag controls player device output; there is no command-line audio override in this checkpoint.

## Native API and present limits

[`poima/project.hpp`](../include/poima/project.hpp) exposes `create_project`, `inspect_project`, `build_project`, `inspect_game` and `load_game`. The first four return structured `Reply` values; `load_game` verifies the bundle and returns a `GameDefinition` with resolved paths, or throws. [`poima/game_launch.hpp`](../include/poima/game_launch.hpp) exposes `run_game`. Discover CLI argument shapes using `poima schema project` and `poima schema game`.

Export and ordinary game inspection or launch require the exact engine version. [Verified project recovery](PROJECT_RECOVERY.md) checks earlier supported formats against the original report and uses the archived player. Export packages an existing native runtime. Version 2 includes already published native C# gameplay and validates its target, schema, initial values and inventory. [Native gameplay](NATIVE_GAMEPLAY.md) describes its process lifetime and qualification limits. [CoreCLR authoring](MANAGED_GAMEPLAY.md) covers reloadable development.

A relative Linux library layout does not establish broad Linux binary compatibility. CMake installation rewrites the audio runtime's build-tree search path to `$ORIGIN/../lib`; the raw build executable should not be distributed in its place. One inspected development build required GLIBC 2.38 and GLIBCXX 3.4.32. A supported distribution baseline and clean-machine Linux graphics launch remain qualification work.

Tests are supplied in `tests/project_contract.py` and `tests/game_bundle_capture.py`. They target source preservation, malformed manifests, dependency inventories, relocation, clean working-directory/environment launch, exact replay images and final state. The linked checkpoint evidence records their successful runs and remaining qualification limits.

Version 0.0.35 additionally uses `tests/project_gameplay_contract.py`, `scripts/verify_native_gameplay.py`, `scripts/verify_native_gameplay_parity.py` and `scripts/verify_native_game_bundle.py` to check actual compiled game modules, native/development correspondence, v2 inventories and relocated Vulkan game launch. [Native gameplay evidence](evidence/m2-native-gameplay.json).

## Agent sessions for exported games

For iterative testing, use [the native game service](GAME_SERVICE.md):

```text
poima game serve path/to/game.json --endpoint my-game --save-root path/to/external-saves
poima connect my-game
```

The verified bundle's Runtime and declared native gameplay load at tick zero.
No window opens until `player.start`; query `runtime.status` for its session.
Existing guarded runtime, UI, settings, save and capture operations serve this
actual game. Authoring/import/development mutations are unavailable, and
mutable outputs must remain outside the entire bundle.

`game inspect` also returns an optional bundle-root-relative `input_profile`.
Resolve it against the parent of `game.json` before passing an absolute path
to the player API. Entry IDs, audio, preferences and render choices remain
explicit client launch parameters.
