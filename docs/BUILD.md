# Build and use Poima

Poima is an early game engine designed for humans and agents. Its desktop editor, CLI and external-agent interface share native world editing, asset import, simulation and project packaging services. Animation, materials, physics and audio each have a bounded implemented subset. These features are not a production-complete engine; consult [implementation status](IMPLEMENTATION_STATUS.md) for current behavior and limitations.

For the graphical authoring workspace, follow the [desktop editor build](DESKTOP_EDITOR.md#build-and-launch). The dependency-free headless build below is the smallest core-development loop. Build configurations also cover the [fixed-step runtime](RUNTIME.md), [Vulkan scene renderer](SCENE_CAPTURE.md), [C# gameplay host](MANAGED_GAMEPLAY.md) and [audio backend](AUDIO.md). [Native module](NATIVE_MODULE_LAB.md) and [C# gameplay](MANAGED_GAMEPLAY_LAB.md) experiments retain their separate measurements; they are not shipping performance guarantees.

## Requirements

Run commands from your repository checkout. Build outputs go under `build/`; optional downloaded tools go under `.cache/`. No particular checkout path or developer account is required. Historical evidence describes the machine and filesystem used for each measurement, not a general build-time promise.

Use [retired build storage maintenance](BUILD_STORAGE.md) to report and explicitly plan removal of compiler intermediates from retired CMake roots. Stop all consumers first; current presets and explicitly protected paths remain excluded.

- CMake 3.24+, Ninja and a C++20 compiler and C99 support for MikkTSpace.
- Python 3.10+ for the black-box tests, using only the standard library and repository fixtures. Disable tests with `-DPOIMA_BUILD_TESTS=OFF` if unavailable. Optional bootstrap and packaging scripts have their own requirements below; the native engine does not invoke Python.
- The `dev` preset fetches a hash-verified, commit-pinned Vulkan-Headers archive on first configuration. No Vulkan SDK installation or loader is needed to compile. A system loader/driver is needed only when requesting graphics inspection.
- The `headless` preset disables graphics inspection, does not fetch dependencies and does not require a graphics library, display or GPU. The JSON parser, cgltf static-model importer and stb_image PNG/JPEG decoder are bundled under MIT.

The presets use two build workers to limit memory pressure. Dependencies and their notices are recorded in [third-party notices](../THIRD_PARTY_NOTICES.md). The independent `poima-module-lab` experiment is built by default and can be disabled with `POIMA_BUILD_MODULE_LAB=OFF`; its [commands, tests and limits](NATIVE_MODULE_LAB.md) are separate from the main CLI. Linux CTest includes its bounded correctness fixture. The lab is not installed as a production engine tool.

## Linux / WSL

From the repository root:

```sh
cmake --preset headless
cmake --build --preset headless
ctest --preset headless
./build/headless/poima capabilities
./build/headless/poima doctor
```

This route requires no display, graphics driver, .NET SDK, optional middleware or downloaded engine dependencies. Configure with `-DPOIMA_BUILD_TESTS=OFF` for a C/C++/CMake/Ninja-only build. Use `dev` instead of `headless` to add Vulkan device inspection, then run `./build/dev/poima doctor --graphics`; that preset downloads the pinned Vulkan headers.

The [Linux headless authoring workflow](../.github/workflows/linux-headless.yml)
builds the native CLI and runs five authoring suites on pull requests and pushes
to `main`. Simulation-enabled builds, Windows graphics drivers, editors, and
binary distribution have separate qualification.

### Headless game systems on Linux

Use `linux-game` when a game needs physics, compiled C# gameplay, navigation,
logical game UI and audio together. It adds those systems to `runtime-headless`
without a window or graphics backend. It is separate from the dependency-free
`headless` profile and uses a separate build directory.

```sh
python3 scripts/bootstrap_tools.py --only dotnet
python3 scripts/bootstrap_tools.py --only audio
cmake --preset linux-game
cmake --build --preset linux-game
ctest --preset linux-game
./build/linux-game/poima capabilities
```

The profile uses the pinned Linux .NET SDK's host headers. Set
`-DPOIMA_DOTNET_HOST_HEADERS=/path/to/native` at configuration if the SDK is
installed elsewhere. Gameplay loading separately needs the chosen `libhostfxr.so`
and complete managed bridge/game assemblies; enabling the build option does not
load a game. See [managed gameplay](MANAGED_GAMEPLAY.md). Steam Audio and the
pinned physics, navigation and UI dependencies are required. The first configure
can fetch the source dependencies; subsequent offline configuration needs their
verified caches. Ordinary CLI authoring and simulation need neither a display
nor a graphics driver. Audio device playback and UI rendering require their
separate platform integrations; logical state and offline audio processing do
not prove presented or audible output.

The normal profile inherits `RelWithDebInfo` and two build workers. A development
qualification can explicitly select Debug and reduced debug information; report
those flags with its results rather than using it as optimized performance
evidence. Building selected targets and running focused checks also does not
stand in for the complete CTest preset.

The [0.0.193 qualification](evidence/m2-linux-game-profile.json) records the
assertion-enabled build, fifteen native fixtures, a fresh-project physics check
and the full retained CoreCLR game's warm/cold/relocated save continuation.
Its original failed attempts and exact scope remain part of that record.

### Optional LLVM linker

`linux-game-lld` selects LLD through CMake's standard `CMAKE_LINKER_TYPE`.
It requires CMake 3.29 or newer and an ELF-capable `ld.lld` on `PATH`.
The checked route uses native Linux GNU C/C++ and Ninja. It keeps the compiler,
compile flags and normal static archives, with one linker thread per
executable, shared library or module and two build workers.

```sh
cmake --preset linux-game-lld
cmake --build --preset linux-game-lld
ctest --preset linux-game-lld
```

This preset shares `build/linux-game` with `linux-game`, avoiding a second
dependency and object cache. A linker change relinks affected outputs; it does
not require a clean build. Each configure with these presets reasserts
`RelWithDebInfo`. For an existing Debug cache, repeat your explicit
`-DCMAKE_BUILD_TYPE=Debug` and any compile-flag overrides on each configure,
including when restoring the system linker, to preserve its compile recipes.

Linker selection and flags remain in the cache. Rerunning `linux-game` alone
does not undo them. For a cache whose previous linker flags were empty, restore
the system defaults with:

```sh
cmake --preset linux-game \
  -U CMAKE_LINKER_TYPE \
  -U CMAKE_EXE_LINKER_FLAGS \
  -U CMAKE_SHARED_LINKER_FLAGS \
  -U CMAKE_MODULE_LINKER_FLAGS
```

If the cache had custom linker flags, restore those saved values instead.
Keep `ld.lld` available during subsequent builds, or restore the system-linker
configuration before removing that tool. LLD is a build-time dependency.

The [0.0.195 qualification](evidence/m2-linux-lld-build.json) uses GNU 16 and
LLD 23.1.2 with explicit Debug `-O0 -g0` flags. Selected native fixtures and
the retained compiled C# game's complete save/continuation checks pass against
the recovered artifacts. The original tool-probe and receipt-verifier failures
remain separate. This does not qualify the complete CTest preset or establish
a matched build-speed comparison.

## Incremental version builds

Compiled version and platform strings live in `src/core.cpp`. Other native
consumers use the non-generated `BuildMetadata` declaration, so changing only
the version header rebuilds one translation unit rather than seven. Source
edits still rebuild their dependents, and consumers still relink. Compiler
optimization, debug information and warnings retain the normal build settings.
Generated editor font headers also retain their timestamp when their contents
are unchanged, avoiding an unrelated editor-style compilation during configure.

The [0.0.59 evidence](evidence/m2-build-metadata.json) records dependency probes
and native metadata checks. These probes count scheduled compilations; they do
not establish a general build-time speedup. The Windows probe uses a temporary, byte-identical
Ninja manifest to bypass configure-only glob checks during its dry run.

CTest runs `build_metadata_contract`. To retain an independent metadata check:

```sh
python3 tests/build_metadata_contract.py \
  --binary build/runtime-headless/poima --expected-version 0.0.59 \
  --output build/metadata-check
```

Use a new output directory. Add `--windows-interop` when launching a Windows
binary from WSL. The test checks CLI, MCP and profiler versions; project exports
still require the runtime descriptor's exact engine version and gameplay load
still requires its matching native target.

## World service and schema compilation

Base API discovery lives in `src/world_schema.cpp`. The schema receives
the world's serialized sky defaults and numeric limits, and returns fresh JSON
for owner and scope filtering. `src/world_discovery.cpp` validates discovery
selectors, identifies stable contracts, and projects selected results.
`src/world_schema_asset.cpp` contributes asset, animation, material and
model import discovery. `src/world_schema_ui.cpp` contributes authored
and logical runtime UI schemas, including UI layout and style. These
translation units compile separately from base discovery. An edit confined
to the UI schema implementation does not recompile `src/world_schema.cpp`.
[Matched Linux measurements](evidence/m2-ui-schema-split.md)
`src/world_document.cpp` validates authored
documents and decodes typed components for scene and runtime construction.
`src/world_runtime_json.cpp` decodes runtime command payloads and serializes
animation and motion observations. `src/world_presentation_json.cpp`
serializes lighting, capture and player presentation reports.
`src/world_model_assets.cpp` owns model source inspection, model import and
animation cooking. `src/world_post_effect_assets.cpp` verifies and publishes
compiled post-effect artifacts. `src/world_runtime_definition.cpp` resolves
authored entities, rig and template definitions, and mesh and material bindings.
`src/world_authored_scene.cpp` assembles editable snapshots and the authored
geometry used by captures. It tracks presentation incarnations and generations.
The world session checks revisions and publishes the staged presentation
identity with the authored document.
`src/world_content.cpp` validates frozen runtime and package dependencies,
collects the selected provenance and credits, and computes the frozen content
identity. `src/world_region_assets.cpp` verifies cooked navigation and water
packages and their authored bindings.
`src/world_asset_commands.cpp` resolves read-only reference pages, entity
materials and cooked animation observations. The world service selects the
document and checks authored revisions before calling these queries.
`src/world_transaction_operations.cpp` applies ordered edits and asset instances
to a staged document. The world session validates the staged result, records
receipts and history, and publishes the transaction.
`src/world_preferences_commands.cpp` resolves profile paths and handles profile
storage, input evaluation and launch preferences. The session owns the gamepad
host and controls write admission. `src/world_spatial_queries.cpp` decodes and
reports collision, stance and camera queries after the session checks the
runtime, tick and any required structure revision.
`src/world_capture.cpp` validates capture options and output destinations and
builds animated asset previews. `src/world.cpp` owns world state, revisioned
publication, capture revision guards, dispatch and session filtering.

Each source compiles separately with the same optimization, debug information
and warning settings. Changes to a private shared header may rebuild its
consumers. Test scoped discovery with `world_schema_native`, which covers writable
and read-only worlds through standalone, shared CLI and shared editor scopes.

On Vulkan builds, `src/player_window.cpp` owns the SDL player loop, input,
preferences and presentation receipts. It prepares a borrowed scene snapshot
through the private `PlayerRenderer` interface. `src/render_smoke.cpp` owns
the GPU context, frame scheduling, submission and retirement. `src/render_vulkan_instance.cpp`
owns the shared Vulkan instance and its loader dispatch. `src/render_vulkan_frame.cpp`
owns swapchain image synchronization, presentation, and per-slot Vulkan query
pools and timing collection. `src/render_vulkan_barriers.cpp` observes
pipeline-barrier commands during [profiler captures](PROFILER.md#vulkan-barriers).
The context controls when to retire this work and
publishes the frame receipts. `src/render_scene_assets.cpp` owns imported
mesh and texture uploads, bounds, material bindings and cache retention.
The context coordinates eviction with shadow and skinning resources.
`src/render_light_clusters.cpp` owns cluster resource allocation, dispatch
and statistics. Frame slots retain their readbacks. `src/render_sky.cpp`
owns procedural sky constants, shaders and draw recording. The context supplies
the framebuffer and detaches the pipeline when its attachments change.
Render passes with their
own resources, such as `src/render_screen_reflections.cpp` and
`src/render_height_fog.cpp`, use the context's device and command list.
`src/render_ambient_occlusion.cpp` owns the GTAO and bilateral filter GPU
resources and commands. The context orders both stages and supplies the frame
constants, depth and deferred material textures.
`src/render_deferred_lighting.cpp` selects the deferred shader variant,
verifies bindings against the schedule, and records the compute dispatch.
The context allocates the shared targets and orders the pass.
`src/render_shadows.cpp` owns the depth array, masked and opaque bindings,
and shadow draws. The context chooses casters and batches and checks their
resource identity against the frame schedule.
`src/render_skinning.cpp` owns the compute pipeline, mesh influences,
per-instance deformation buffers, palette uploads and dispatch. The context
selects each frame's output and readback buffers, advances history on
submission, and retires completed frames.
`src/render_viewmodel.cpp` stages viewmodel GPU resources and records the
fullscreen resolve and composition draws. `src/render_hdr_effects.cpp` owns
project post-effect and bloom GPU resources and draw commands. The context
selects the input image, checks frame budgets and retires earlier frames
before replacing live resources. `src/render_ui.cpp` owns the native game UI,
hosted overlay and ImGui resource staging and compositing.
`src/render_spatial_aa.cpp` owns the display-color intermediate, sampler and
FXAA draw. The render schedule orders the filter between scene output and UI.
`src/render_scene_output.cpp` owns the fullscreen tone-mapping pipeline, grade
constants, shader bindings and draw. The context chooses its HDR source and
output framebuffer, validates schedule identities and retires live resources.
`src/render_temporal_inputs.cpp` prepares the Vulkan motion and reactivity
inputs and the optional world composition mask. The context retires affected
frames when replacing input resources and dispatches the SDK after that pass.
`src/render_sprite_targets.cpp` owns the HDR copy and opacity target used by
textured sprites with FSR. Sprite drawing writes both targets before temporal
input preparation.
`src/render_environment_ibl.cpp` owns the procedural sky lighting bake
and its texture bindings. `src/render_schedule.cpp` constructs and validates
the frame schedule. The native player-window fixture checks
the presentation boundary separately from offscreen captures.

The [0.0.67 evidence](evidence/m2-world-schema-extraction.json) records unchanged
compile flags, separate command timings and synthetic dirty-source scheduling
on Linux and the Windows cross-build. Timings are single regular-build
observations. They do not establish a controlled percentage improvement or a
clean-build speedup.

For an independent before/after discovery comparison, retain each engine's
`poima` and `poima-world-schema-test` executables before replacing build outputs:

```sh
python3 tests/world_schema_extraction_contract.py \
  --binary build/runtime-headless/poima \
  --legacy-binary path/to/preserved/poima \
  --scoped-probe build/runtime-headless/poima-world-schema-test \
  --legacy-scoped-probe path/to/preserved/poima-world-schema-test \
  --output build/schema-parity-check
```

Use a new output directory and matching feature configurations. Add
`--windows-interop` when invoking Windows binaries from WSL. This is an exact
parity gate for a refactor; intentional API additions change the transcript.

## Local Linux thin archives

Native Linux development builds can opt into a thin `poima_core` archive:

```sh
cmake --preset headless -DPOIMA_USE_THIN_ARCHIVES=ON
cmake --build --preset headless
```

The option defaults to `OFF`. It requires a native Linux GNU/Clang toolchain
whose archiver advertises `--thin`; Windows and cross builds reject it. It adds
one flag to the core static archive only. Dependencies, optimization, debug
information and warnings retain their existing settings.

Thin archives reference their build-tree object files instead of copying those
bytes into the archive. Retain those objects; a thin archive cannot be moved or
distributed on its own. The core archive is a build artifact, not an installed
game payload. To return to a normal archive, configure the same build with
`-DPOIMA_USE_THIN_ARCHIVES=OFF` and rebuild.

Two counterbalanced comparisons on the development laptop used the same 57
compiled 0.0.64 core objects on a Windows-mounted drive under WSL. Archive
creation plus indexing measured:

| Run order | Normal archive | Thin archive |
| --- | ---: | ---: |
| Normal, then thin | 62.6 s | 5.5 s |
| Thin, then normal | 66.0 s | 5.6 s |

Host linking remained similar at 21.9–24.5 seconds. Each arm's host and two
native test executables matched the qualified originals byte-for-byte,
including debug information; native and protocol checks passed. These are
archive-stage observations on one machine/filesystem, not cold-cache, general
compilation, iteration-time or game-performance guarantees. Actual 0.0.65
CMake option/platform checks are recorded with the [build evidence](evidence/m2-thin-archives.json).

## Optional fixed-step runtime

Use `runtime-headless` to build the EnTT/Jolt simulation without graphics, or `windows-runtime` for simulation plus the native Windows Vulkan preview. These presets enable `POIMA_ENABLE_SIMULATION` and fetch pinned Jolt/EnTT sources on first configuration. They keep two build workers and workspace-local caches. The original `headless` and `windows-render` presets retain simulation-disabled defaults. [Runtime commands, components and limits](RUNTIME.md). The Windows runtime also includes the [continuous player and replay operation](PLAYER.md). To enable C# in either runtime preset, explicitly configure `POIMA_ENABLE_MANAGED_GAMEPLAY=ON` and `POIMA_DOTNET_HOST_HEADERS`, build the managed bridge/game projects, and select an existing platform-matching hostfxr at load time. Follow the [complete managed build instructions](MANAGED_GAMEPLAY.md#build); managed gameplay is off by default.

## Native compiled C# gameplay

Simulation builds enable `POIMA_ENABLE_NATIVE_GAMEPLAY` by default on first configuration. This loader uses native shared libraries and requires no hostfxr headers or installed .NET runtime at play time. CoreCLR development support remains a separate option. `POIMA_ENABLE_NATIVE_GAMEPLAY=OFF` disables the native loader; read-only artifact inspection remains available to the dependency-free authoring build.

Publishing a C# native library requires a matching-host .NET 10 SDK and native linker tools. It is a separate step from building the C++ engine. Follow [native gameplay publication and packaging](NATIVE_GAMEPLAY.md) for commands, platform prerequisites, process lifetime and current limits.

## Optional native audio

Run `python3 scripts/bootstrap_tools.py --only audio`, then configure either runtime preset with `-DPOIMA_ENABLE_AUDIO=ON`. This pins Steam Audio 4.8.1. The [audio guide](AUDIO.md) covers SDK/library installation, authoring and the sample. WAV import and audio component editing also work in the ordinary dependency-free headless build; propagation/capture requires the optional backend. Device playback remains unfinished.

## Native Windows executable from Linux / WSL

This tested route uses workspace-local LLVM-MinGW and DXC host tools. It cross-compiles an x64 Windows executable which runs on Windows and uses Windows GPU drivers. It is not a Windows-hosted build or a WSL Vulkan renderer.

```sh
python3 scripts/bootstrap_tools.py
cmake --preset windows-render
cmake --build --preset windows-render
./build/windows-render/poima.exe doctor --require-hardware
python3 tests/render_capture.py build/windows-render/poima.exe --windows-interop --gpu 0 --output build/render-evidence
```

The bootstrap script requires Linux x64 and Python with tarfile's `data` extraction filter (Python 3.12+ recommended). It downloads verified official archives into `.cache`, without modifying system packages or PATH. CMake fetches pinned Vulkan-Headers, NVRHI, SDL3, SPIRV-Headers and SPIRV-Tools sources. An accessible Windows desktop and WSL executable interoperability are required for the final two commands. Use Windows directly if interop is unavailable. The capture test converts its Linux output path to a Windows path automatically.

The default 120-frame smoke test opens a window and prefers a discrete GPU. `--gpu` selects the Vulkan enumeration index; inspect `doctor --graphics` first. `--capture` saves the final rendered image to an explicit BMP path; its parent must exist, and an existing file is overwritten. The shader is embedded in the executable, so there is no runtime source/shader working-directory dependency. For direct invocation on Windows:

```powershell
.\poima.exe render-smoke --frames 120 --gpu 0 --capture frame.bmp
```

This smoke test is deliberately serialized and uses FIFO presentation. It does not qualify game frame times or device-loss recovery. Use the [scene capture](SCENE_CAPTURE.md) and [player](PLAYER.md) workflows for authored geometry and simulation. Software Vulkan devices require `--allow-software`. NVRHI validation is enabled; this is not a claim that Khronos Vulkan validation layers were enabled.

## Windows-hosted compilation

An x64 Visual Studio Developer PowerShell with the C++ workload, CMake, Ninja and test Python is the intended native Windows-host route. Start with the `headless` configure/build/test preset commands above, then:

```powershell
.\build\headless\poima.exe capabilities
.\build\headless\poima.exe doctor
```

The native Windows executable is tested through the cross-build route above. Compilation hosted on Windows with MSVC remains unverified. To build graphics with that toolchain, use `dev` with `-DPOIMA_BUILD_RENDER_SMOKE=ON` and supply a Windows-host DXC executable through `POIMA_DXC`; the Linux bootstrap script does not provide that tool. The `windows-render` and `windows-runtime` presets specifically select the Linux-host cross toolchain, so they are not native Windows-host presets.

## Implemented commands

| Command | Result |
| --- | --- |
| `poima help` / `poima --help` / no arguments | Discover commands, arguments and exit codes. |
| `poima version` / `poima --version` | Version, compiler, compiler version and compilation target. |
| `poima capabilities` | Implemented command list and feature flags. Does not load a graphics driver. |
| `poima schema <command>` | JSON Schema for the named operation's request properties. These describe operation arguments, not a JSON-input transport. |
| `poima doctor` | Native host inspection. Does not load a graphics driver. |
| `poima doctor --graphics` | Also enumerate Vulkan devices and queue/API properties. |
| `poima doctor --require-hardware` | Also enumerate devices; require a discrete/integrated Vulkan 1.3+ device with a graphics queue. |
| `poima world <path>` | Persistent JSON-RPC authoring session; see [world service](WORLD_SERVICE.md). Parent directory must exist. |
| `poima serve <path> --endpoint <name>` | Shared headless world host; see [local sessions](SHARED_SESSIONS.md). |
| `poima connect <name> [--timeout-ms N]` | NDJSON client for a headless host or live editor. |
| `poima editor <path> [--endpoint <name>] [options]` | Legacy ImGui editor when built; the current desktop opens through `launch-editor.cmd`. |
| `poima project ...` / `poima game ...` | Portable project validation/export and native game launch; see [projects and game bundles](PROJECTS.md). |
| `poima render-smoke [options]` | Optional bounded Vulkan presentation/capture test. Discover limits and defaults with `schema render-smoke`. |

Every one-shot invocation emits one compact JSON document to stdout, including invalid requests. The version-1 response contains `protocol_version`, `request_id`, `command`, `status`, `result` and `diagnostics`. `request_id` is null for these one-shot commands. The `world` command instead accepts newline-delimited JSON-RPC 2.0 requests and returns one response per request; notifications have no response. Startup failures use the one-shot error envelope and exit 4. Driver logs and unexpected internal-failure details go to stderr.

Exit codes: 0 means the request completed; 2 means invalid arguments; 3 means a required capability is unavailable (including an unbuilt render test); 4 means an execution/internal failure. Ordinary graphics inspection may return 0 with `unavailable` or `not_built`: read the nested status. Use `--require-hardware` when a hardware precondition should fail the command.

Enumeration does not create a logical device, render an image, test presentation, verify NVRHI requirements or qualify frame times. CPU Vulkan devices such as llvmpipe are explicitly labeled as software and cannot satisfy the hardware requirement. Virtual/unknown device types are conservatively excluded from that requirement.

Host memory is the physical memory reported to the current OS/VM, not a process or container budget. A zero CPU/memory value means the OS query did not supply it. WSL results describe WSL; they do not infer the Windows GPU path.

## Testing and local installation

The [desktop editor](DESKTOP_EDITOR.md) is built with `python3 scripts/build_desktop.py` and opened through `launch-editor.cmd`. It uses C#/Avalonia for controls and independent native Vulkan Scene and Game viewports, sharing one world and simulation. The older [ImGui editor](EDITOR.md) can be built with `-DPOIMA_BUILD_EDITOR=ON` and opened through `launch-imgui-editor.cmd`. Desktop dependencies are restored by the desktop packaging workflow; neither GUI is included in dependency-free headless builds. For an ImGui-enabled executable, add a fourth feature flag to the CLI test: `python tests/cli_contract.py build/windows-runtime/poima.exe 1 1 1`. GUI/GPU integration tests are separate from CTest.

The contract suite runs the compiled executable from an unrelated directory, checks discovery/schemas, malformed requests and JSON escaping, and forces a missing Vulkan manifest through child-process-only environment overrides. It verifies that graphics failure does not break headless discovery. CTest never opens a rendering window. The Windows cross preset disables CTest: run the contract suite with Windows Python so temporary paths and driver environment overrides use Windows semantics:

```powershell
python tests/cli_contract.py build/windows-render/poima.exe 1 1
python tests/world_contract.py build/windows-render/poima.exe
python tests/scene_capture.py build/windows-render/poima.exe --gpu 0 --output build/scene-evidence
python tests/render_failures.py build/windows-render/poima.exe
python tests/render_capture.py build/windows-render/poima.exe --gpu 0 --output build/render-evidence
```

`render_capture.py` explicitly opens a window, checks 12 presentations and GPU readback, parses the BMP with the standard library, verifies colored triangle coverage, and writes JSON evidence. `render_failures.py` checks unavailable GPU selection, missing driver and failed capture output. These are integration correctness tests, not performance benchmarks.

To create a local installation with notices:

```sh
cmake --install build/dev --prefix build/install
./build/install/bin/poima version
```

Substitute `build/windows-render` and a separate install prefix for the Windows executable; this includes NVRHI, SDL and compiler runtime notices. The build defaults do not install into system directories or modify agent configuration. Fetched sources remain under each build's `_deps`; after initial downloads, ordinary rebuilds do not need network access. Workspace tools remain under `.cache/toolchains`.

Static glTF and bounded FBX import are compiled into all current builds. No additional download is required; cgltf and ufbx are vendored with their MIT notices. Vulkan builds add indexed geometry and PBR material factors. See [asset workflow and qualification](ASSETS.md) and the [FBX profile and separate animation clips](FBX_IMPORT.md).

## Textured model example and verification

See [ASSETS.md](ASSETS.md) for the supported glTF profile and `examples/textured-grid.jsonl`. Headless CTest includes native mip filtering and importer/package checks. With the Windows runtime built, run from WSL:

```sh
python3 tests/texture_capture.py build/windows-runtime/poima.exe --windows-interop --gpu 0 --output build/texture-evidence
```

The test records scalar/GPU comparisons and a 120-tick continuous textured replay. Change the GPU index to test another available adapter. Its files are written under a fresh run directory; Python remains test-only.

Normal mapping and image override verification uses `tests/material_capture.py` with the same arguments as `texture_capture.py`. [Material authoring contract](MATERIAL_AUTHORING.md).
