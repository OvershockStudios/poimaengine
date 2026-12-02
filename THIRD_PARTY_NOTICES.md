# Third-party notices

## Poima wordmark

The [README wordmark](docs/branding/poima-wordmark.svg) uses outlined lettering
from Playball, the typeface used on [poimaengine.com](https://poimaengine.com/).
Copyright 2011 The Playball Project Authors. The
[Playball font](https://github.com/google/fonts/tree/main/ofl/playball) is
under the [SIL Open Font License 1.1](docs/branding/Playball-OFL.txt).
Poima ships the wordmark artwork and does not bundle the font.

## Rigged Figure documentation images

- [Rigged Figure](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/edc7c9e67c639d230715049ee31f9a96a6babbbe/Models/RiggedFigure), copyright © 2017 Cesium, is licensed under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). Its [source license notice](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/edc7c9e67c639d230715049ee31f9a96a6babbbe/Models/RiggedFigure/LICENSE.md) identifies the model and associated files.
- [The documentation image](docs/evidence/rigged-figure-import.png) is a Poima Vulkan rendering of the unmodified source at 0.625 seconds, converted to PNG. It retains the source attribution and license; this image is not covered by the engine source's Apache-2.0 notice.
- [The Character Yard image](docs/evidence/character-yard.png) renders the same unmodified source, attached, placed and animated by Poima, with a lossless BMP-to-PNG conversion. It retains the Cesium attribution and CC BY 4.0 license rather than the engine source's Apache-2.0 notice. The sample's source/license record also supplies exported character credits.
- The network-free verification runner requires a separately supplied original GLB and embeds no character artwork. Its independently baked reference meshes derive from that licensed source and carry attribution in their metadata and evidence.

## Kenney character documentation images

- [Animated Characters Protagonists](https://kenney.nl/assets/animated-characters-protagonists), by Kenney, is offered under [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/). The tested 1.1 archive includes the creator's `License.txt`; exact original source and license fingerprints are recorded in [retargeting evidence](docs/evidence/m2-animation-rotation-retarget.json).
- [The retargeted character image](docs/evidence/retargeted-character.png) renders the original untextured base body with the original separate Run take, converted by Poima's explicit orientation/reference policy, then losslessly converted from BMP to PNG. It contains no generated artwork. The verifier requires separately supplied original files and does not download or embed the character library. The [Locomotion Yard capture](docs/evidence/locomotion-yard.png) renders the same original body and Run take in the compiled game, with Poima-authored primitive cover and UI; it is also losslessly converted from a Vulkan BMP readback.

## KayKit Knight documentation images

- [KayKit Adventurers 1.0](https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0/tree/672074b73ba276876a19e8816ecdc5241817ab47), by Kay Lousberg, provides the Knight model under CC0-1.0. The original model and notice identities are retained in the [source manifest](examples/physical-character-yard/source-manifest.json).
- The [movement](docs/evidence/character-controller-moving.png), [takeover](docs/evidence/character-controller-takeover.png) and [later physical pose](docs/evidence/character-controller-late.png) images render the unchanged model, original materials and animation library in Poima, with a procedural primitive floor. They are lossless RGB conversions of native Vulkan BMP captures.
- The example requires separately supplied original artwork and its notice. Poima's source license does not replace the model's CC0-1.0 terms.

## Desktop editor

The Poima wordmark uses Playball. The font's [Open Font License](docs/branding/Playball-OFL.txt)
is bundled with the Windows launcher, editor and native Vulkan runtime.

The Windows installer and project picker use the
[startup landscape by Abigail Ducote](https://unsplash.com/photos/E79BIjgHXTg)
under the [Unsplash License](https://unsplash.com/license). See the
[landscape notice](desktop/Branding/Landscape-NOTICE.md).

`desktop/Poima.Editor/packages.lock.json` pins the Avalonia 12.1.3 and Dock 12.1.0.6 dependency graph. The Windows desktop package uses a self-contained .NET runtime, Skia/HarfBuzz and Inter 4.1. The older ImGui frontend retains Source Sans 3. These dependencies support Poima’s first-class desktop editor. They are restored by the desktop build; native headless configurations do not require them. `scripts/build_desktop.py` collects resolved package licenses, runtime/apphost notices and the font license into the desktop payload. Packages that provide only an SPDX expression are supplemented by unchanged upstream license texts pinned to their package source commits in `third_party/desktop_notices/provenance.json`. The package manifest records payload and notice hashes; this inventory is not console or clean-machine distribution qualification.

The desktop transcript renderer uses [Markdig 1.6.0](https://www.nuget.org/packages/Markdig/1.6.0) under [BSD-2-Clause](third_party/desktop_notices/Markdig/license.txt).

Original Poima source is licensed under Apache-2.0; see [LICENSE](LICENSE).

## LodePNG (native observation images)

- LodePNG version `20200306`, copyright Lode Vandevenne, under the zlib license retained in `third_party/lodepng/LICENSE.txt`.
- Unmodified source is taken from [RmlUi's pinned dependency copy](https://github.com/mikke89/RmlUi/tree/ba95ffe8bfb6370efb2cdcca927eaad4710c5413/Tests/Dependencies/lodepng). File hashes and provenance are recorded in `third_party/lodepng/PROVENANCE.json`.
- Poima compiles the encoder for bounded native capture-to-PNG conversion. Decoder, disk I/O and ancillary-chunk support are disabled through compile definitions. Poima validates BMP capture input separately. The notice is installed with the engine.

## RmlUi and FreeType (opt-in native game UI)

- RmlUi release `6.3`, commit `ba95ffe8bfb6370efb2cdcca927eaad4710c5413`; [upstream source](https://github.com/mikke89/RmlUi/tree/ba95ffe8bfb6370efb2cdcca927eaad4710c5413).
- RmlUi archive SHA-256: `1541ef5577115e9368f8ed389b29f0925ef6572f326a33d378ea16c3cfa2cde8`.
- FreeType release `2.14.3`; [official release archive](https://download.savannah.gnu.org/releases/freetype/freetype-2.14.3.tar.xz), SHA-256 `36bc4f1cc413335368ee656c42afca65c5a3987e8768cc28cf11ba775e785a5f`.
- RmlUi and its included containers use MIT licenses. Poima selects the FreeType License (FTL); its additional BDF/PCF/hash, bundled zlib, and HarfBuzz-derived notices are retained in `third_party/game_ui` with source paths and hashes in `PROVENANCE.json`.
- Portions of this software are copyright © 1996–2026 The FreeType Project (https://freetype.org). All rights reserved.
- `POIMA_ENABLE_GAME_UI` is off by default. The enabled build statically links RmlUi Core and FreeType. Lua, sample applications, upstream render backends, the debugger, SVG/Lottie plugins, and external font-shaping/compression dependencies are not linked. FreeType retains its bundled zlib inflater. The dependency layer does not imply complex-script shaping, accessibility, or console qualification.
- The existing unmodified Inter 4.1 regular font is reused under SIL OFL 1.1; its pinned source and hashes are in `third_party/inter/README.md`. Enabled installs include `share/poima/fonts/Inter-Regular.ttf`, its OFL notice, and the game-UI dependency notices. Upstream sample fonts and development headers/libraries are not installed.

## JSON for Modern C++ (bundled)

- Publisher: Niels Lohmann and contributors; [source](https://github.com/nlohmann/json/releases/tag/v3.12.0).
- Release: `v3.12.0`, single header `third_party/nlohmann/json.hpp`.
- Header SHA-256: `aaf127c04cb31c406e5b04a63f1ae89369fccde6d8fa7cdda1ed4f32dfc5de63`.
- License: MIT; original `third_party/nlohmann/LICENSE.MIT` is retained and installed.
- Use: authored-world JSON documents, schema descriptions and JSON-RPC transport. No runtime dependency download.

## Vulkan-Headers (optional inspection/render build)

- Publisher: The Khronos Group Inc. and individual contributors.
- Source: https://github.com/KhronosGroup/Vulkan-Headers
- Release reference: `v1.4.352`.
- Pinned commit: `015e25c3c91b70eb1a754d36fb14c4ba6ad9b0b9`.
- Archive SHA-256: `666700236101d288dea8bb080c6f8039467cb1d29ea1e1aae6f93a819f4f9029`.
- License: Apache-2.0 OR MIT for the included Vulkan headers, as specified in their SPDX notices. The archive also contains files under the individual licenses identified by its `LICENSE.md`; no dependency helper scripts are used at runtime.
- Integration: C declarations for device inspection and C++ bindings for the rendering experiment. The system supplies its own loader/driver. No driver or SDK binary is redistributed by this bootstrap.

## NVRHI (optional render build)

- Publisher: NVIDIA Corporation; [source](https://github.com/NVIDIA-RTX/NVRHI).
- Commit: `d0c8e30d5f8d58c3b838b06aa1d8d0a912bea076`.
- Archive SHA-256: `2f62a5115ff8a11384b0d10c336b97aad73a78175addc11ca94c385eff94a452`.
- License: MIT; original `LICENSE.txt` is installed.
- Statically linked Vulkan backend and NVRHI validation layer. DirectX, NVAPI, RTXMU and Aftermath integrations are disabled.
- Poima generates an adapted state-tracking source at configure time to submit image and buffer barriers together. The generated source retains the upstream license header.

## SPIRV-Tools and SPIRV-Headers (optional render build)

- Publisher: The Khronos Group. [SPIRV-Tools v2026.4](https://github.com/KhronosGroup/SPIRV-Tools/tree/v2026.4) and [pinned SPIRV-Headers](https://github.com/KhronosGroup/SPIRV-Headers/tree/496543121ce6419f23d6fa5d7194ba66c36212d2).
- Poima statically links the Apache-2.0 validator to check project-authored shaders for Vulkan 1.3. The pinned headers include grammar data under the upstream terms.
- Original notices are installed in `share/poima/licenses/SPIRV-Tools` and `share/poima/licenses/SPIRV-Headers`.

## SDL3 (optional render build)

- Publisher: Sam Lantinga and contributors; [source](https://github.com/libsdl-org/SDL).
- Release: `3.4.16`.
- Archive SHA-256: `7322236cd12090c3eb40b9728be4d49c76f66ad17d04369584d4ecad5cf77c68`.
- License: zlib; original `LICENSE.txt` is installed. Bundled yuv2rgb uses BSD-3-Clause; its original notice is installed in `share/poima/licenses/SDL3/yuv2rgb`. Poima selects HIDAPI's BSD-style license and installs the unchanged terms, upstream alternatives overview and selection note in `share/poima/licenses/SDL3/HIDAPI`.
- Statically linked window/events, gamepad input, Vulkan surface creation and BMP output. SDL's own renderer/GPU APIs are disabled. SDL audio backends may be compiled; Poima's engine mixer and acoustic processing are separate.

## Jolt Physics (optional runtime)

- Publisher: Jorrit Rouwe and contributors; [source](https://github.com/jrouwe/JoltPhysics/tree/v5.4.0).
- Release: `5.4.0`; pinned commit `036ea7b1d717b3e713ac9d8cbd47118fb9cd5d60`.
- Archive SHA-256: `4427d6ce190e049b186bb88dbfb8692c2373a7fc042c984b5f15396194aac958`.
- License: MIT; original `LICENSE` is installed. Upstream sample applications/assets are not shipped.
- Use: native collision, rigid bodies, capsules and internal state checkpoints. Double positions, deterministic build option, SSE2 baseline, static library, no LTO/debug renderer/object-stream serialization. The build supplies the standard `<type_traits>` header for LLVM-MinGW compatibility without changing upstream source.
- Poima applies a hash-guarded [character ownership extension](cmake/jolt_character_ids.cmake) to the pinned source: an additional constructor accepts an explicit body ID, and destruction skips an invalid ID after failed allocation. The original constructor remains available. These changes are identified separately from upstream; its copyright and MIT license are retained.

## EnTT (optional runtime)

- Publisher: Michele Caini and contributors; [source](https://github.com/skypjack/entt/tree/v3.16.0).
- Release: `3.16.0`; pinned commit `b4e58bdd364ad72246c123a0c28538eab3252672`.
- Archive SHA-256: `3e996cf255b09527faf995c7c36e3daf92cefa0fb37540a4b9c359af557e19cd`.
- License: MIT; original `LICENSE` is installed.
- Use: private native runtime entity/component storage. Engine identity, schema, scheduling, transactions and presentation snapshots remain Poima responsibilities.

## Recast Navigation (optional static navigation)

- Source: [Recast Navigation v1.6.0](https://github.com/recastnavigation/recastnavigation/tree/6dc1667f580357e8a2154c28b7867bea7e8ad3a7).
- Pinned commit: `6dc1667f580357e8a2154c28b7867bea7e8ad3a7`.
- Archive SHA-256: `f565cc91b85df95a656cfc672e41c02e8aa44ba2363905aa8277ce20ea87491d`.
- License: zlib; upstream `License.txt` is installed in `share/poima/licenses/RecastNavigation` when enabled.
- Use: Recast builds static walkable surfaces; Detour reconstructs checked meshes and queries paths. Demo, crowd and tile-cache modules are excluded. Poima supplies bounded allocation tracking, authored geometry extraction, package validation and agent-facing commands.

## Workspace build tools

The optional `experiments/managed_gameplay` launcher also includes `hostfxr.h` and `coreclr_delegates.h` from a caller-supplied .NET SDK. Those files carry the .NET Foundation MIT notice; the tested headers come from the Windows host pack 10.0.8. The lab loads an existing CoreCLR runtime and does not redistribute a .NET SDK/runtime or install this launcher in the engine package. Runtime packaging will require pinning its distribution and preserving its full license/dependency notices. The initial measured SDK/runtime are 10.0.204/10.0.11; this is recorded development evidence, not a shipping dependency approval.

These tools are fetched only by the explicit bootstrap script, not by the headless preset. See `scripts/bootstrap_tools.py` for exact official download URLs and checksums. Compiler binaries are not included in the engine installation.

The optional Linux C# shipping experiment uses SDK **10.0.404** and runtime **10.0.15**. `python3 scripts/bootstrap_tools.py --only dotnet` downloads the official Linux x64 SDK into the workspace, verified with publisher SHA-512 `577d0eb17fec33d029104c5c63a1ab0accc3e28776274abef2218dbac5af18d2109b5406d26b31d76f5c245215e3ba0926a94c20246c672c41847c9e1eb1dc50`. Its root `LICENSE.txt` is the .NET Foundation MIT license; `ThirdPartyNotices.txt` retains the additional notices. The shipping verifier copies both alongside the Native AOT experiment, which includes runtime code. NuGet resolves the compiler/runtime packs from nuget.org into a workspace-local cache; the verifier records the resolved asset-manifest hashes. This does not qualify console redistribution or replace a production dependency/license inventory. The bootstrap still defaults to the graphics tools; the SDK is opt-in.

| Tool | Pinned release and archive SHA-256 | Use and notices |
| --- | --- | --- |
| LLVM-MinGW, Linux x64 host/UCRT | `20260922`; `bb7bb7654b33d5aa8712acb837c963b2e0c56352560c76105270a3268c665c21` | Cross-compiles native Windows executables. The distribution's `LICENSE.TXT` and MinGW `COPYING*` texts are installed with builds using the supplied toolchain because compiler runtime code is linked statically. |
| Microsoft DirectX Shader Compiler, Linux x64 host | `v1.8.2505.1`, asset `linux_dxc_2025_07_14.x86_64.tar.gz`; `f2213da1fc99dc8778c8823078e16ba97c7f80f86a1d4520ab1adf4b462bc48c` | Compiles Poima HLSL into embedded SPIR-V during the build. The downloaded distribution retains `LICENSE-MS.txt` and `LICENSE-LLVM.txt`; DXC is not linked into or redistributed with the engine executable. |

CMake verifies downloaded source archive hashes and installs dependency licenses beside the executable. Explicit `FETCHCONTENT_SOURCE_DIR_*` overrides use the supplied local source directories instead; callers are responsible for their provenance. The headless preset uses the bundled JSON header and fetches no third-party sources. Other planned engine libraries are not integrated yet.

The optional main-engine integration (`POIMA_ENABLE_MANAGED_GAMEPLAY`) now uses caller-supplied `hostfxr.h` and `coreclr_delegates.h` as well. Both native builds were compiled with Linux SDK 10.0.401 host-pack headers 10.0.12, including their MIT source notices. Runtime tests load existing Windows CoreCLR 10.0.11 and Linux CoreCLR 10.0.12; the managed bridge/sample have no additional NuGet package dependencies. This integration still does not bundle a runtime. The [build guide](docs/MANAGED_GAMEPLAY.md) identifies the explicit paths and current development-only qualification.

## cgltf 1.15

- Source: https://github.com/jkuhlmann/cgltf/tree/v1.15
- Commit: `360db1a95480fe102ae9c69b27c5d101167ff5ba`.
- License: MIT; retained in `third_party/cgltf/LICENSE` and installed in `share/poima/licenses/cgltf/LICENSE`.
- The unmodified header is bundled for native static glTF import. Exact file hashes are recorded in `third_party/cgltf/PROVENANCE.json`.

## ufbx 0.23.1

- Source: [ufbx](https://github.com/ufbx/ufbx/tree/26a482ae66871d7de36eb722aa060bce95bce274), commit `26a482ae66871d7de36eb722aa060bce95bce274`.
- Poima selects the MIT license, copyright (c) 2020 Samuli Raivio. The complete unmodified upstream license, including its alternative, is retained in `third_party/ufbx/LICENSE` and installed in `share/poima/licenses/ufbx`.
- Unmodified C source/header hashes are recorded in `third_party/ufbx/PROVENANCE.json`. The separately compiled parser is used by the native FBX cooker; imported games consume Poima packages rather than interpreting FBX at runtime.
- OBJ, subdivision, tessellation, geometry-cache support and the upstream stdio backend are disabled. Poima reads bounded local inputs itself. This parser license does not grant rights to imported models, textures or animation files.

## stb_image 2.30

- Source: https://github.com/nothings/stb/tree/2c980bb59875b0d32144a71867fbdebb2f77cd20
- Selected license: MIT (the upstream distribution also offers the Unlicense alternative). The unmodified header and full upstream license are retained in `third_party/stb`; `LICENSE` is installed into `share/poima/licenses/stb`.
- Native PNG/JPEG decoding only, memory input, no stdio, no SIMD-specific decoder path. Poima supplies bounded allocation callbacks and image limits. Exact hashes are in `third_party/stb/PROVENANCE.json`.

## bc7enc

- Source: https://github.com/richgel999/bc7enc_rdo/tree/b9438627eef73a1157e84201b6fa6eb2ffd6d9f0
- Selected license: MIT. Poima adds bounded opaque mode 2 search for small mips to the scalar BC7 encoder. Pinned upstream and local file hashes are recorded in `third_party/bc7enc/PROVENANCE.json`. The license is installed in `share/poima/licenses/bc7enc`.

## MikkTSpace

- Source: https://github.com/mmikk/MikkTSpace/tree/3e895b49d05ea07e4c2133156cfa94369e19e409
- Copyright (C) 2011 by Morten S. Mikkelsen; zlib-style permissive terms are preserved in both source headers. The full header containing the notice is installed in `share/poima/licenses/mikktspace/mikktspace.h`.
- The unmodified C/header pair generates tangent frames during native import. Exact hashes are recorded in `third_party/mikktspace/PROVENANCE.json`. Poima's callback/reindexing integration is separate original code.

## Steam Audio (optional acoustic observation backend)

- Official SDK release: [4.8.1](https://github.com/ValveSoftware/steam-audio/releases/tag/v4.8.1), published 2026-02-11.
- Archive: `steamaudio_4.8.1.zip`, SHA-256 `4a0aa5ec1176f38f0b0993a37c2259d9e86f27e22d5e24f83ec4c3cb9a1d5449`, supplied by the release API and verified by the optional bootstrap.
- Valve source/header license: Apache-2.0, retained in `third_party/steam_audio/LICENSE.md`; original notices remain in SDK headers. The distributed binaries include additional dependencies covered by their bundled `THIRDPARTY.md`, including Intel IPP terms. This is not an assertion that all binary dependencies use Apache-2.0.
- `POIMA_ENABLE_AUDIO` links the selected native Windows/Linux x64 library. Installation includes that library plus the full license and third-party notices under `share/poima/licenses/SteamAudio`. Other SDK platforms/tools are not included in the engine installation.
- Use: native CPU direct-path propagation and HRTF output for authored/runtime audio snapshots, with event mixing and optional native-player device output. Reflections/pathing and console qualification remain unfinished.

## Dear ImGui (legacy editor build)

- Source: [Dear ImGui v1.91.9b-docking](https://github.com/ocornut/imgui/releases/tag/v1.91.9b-docking), pinned commit `52fe0a05a7b1aa180a202bb24f0f2a049a9c1b7d`.
- Archive SHA-256: `84196b24c66cd3be22cb0b313ef70941481238ec33e595401b07976baeb7c3db`.
- License: MIT; upstream `LICENSE.txt` is installed in `share/poima/licenses/DearImGui`. Core/widgets/drawing/tables and the upstream SDL3 input backend are unmodified. Poima supplies its own NVRHI rendering integration.
- Fetched only with `POIMA_BUILD_EDITOR=ON`. This pinned static-font API baseline is an explicit integration choice, not a claim to use the newest upstream release. It does not provide the shipped-game UI/accessibility framework.

## Source Sans 3 (legacy editor build)

- Source: [Adobe Source Sans 3 release 3.052R](https://github.com/adobe-fonts/source-sans/releases/tag/3.052R), commit `ed1808970eb3c7301c9a523bee26473ba0bb62fa`.
- License: SIL Open Font License 1.1; unmodified Regular and Semibold TTF files and the complete license are retained under `third_party/source_sans`. Provenance and hashes are in that directory's README. The license is installed in `share/poima/licenses/SourceSans3`.
- These fonts are embedded in ImGui-enabled builds and rasterized through Dear ImGui's font atlas. The Avalonia desktop editor uses the separately inventoried Inter fonts above.

The 0.0.35 native gameplay publisher (`scripts/publish_native_gameplay.py`) compiles the selected C# game with Native AOT and includes runtime code in its native shared library. It resolves the exact regular and NativeAOT runtime package versions from the generated project's restore metadata and copies each package's `LICENSE.TXT` and `THIRD-PARTY-NOTICES.TXT` into the artifact inventory, alongside the engine notices. The recorded Linux and Windows artifacts use .NET 10.0.12 with SDK 10.0.401. The build-time generator and generated entry have no additional NuGet dependencies. This route is separate from distributing development IL/hostfxr, and does not establish console or clean-machine deployment qualification. [Native gameplay build and lifetime contract](docs/NATIVE_GAMEPLAY.md).

## Optional FSR3 Vulkan upscaler

`POIMA_ENABLE_FSR3_UPSCALER` is off by default. Enabled Windows builds use the MIT-licensed FidelityFX-SDK v1.1.4 source, pinned to commit `c6efa6bf7f2027b3ec94f28578bb5965eabb9e55`, implementing the FSR3.1.4 upscaler. The dependency is prepared explicitly with `scripts/prepare_fsr3.py`; CMake does not download the SDK or sample media. Enabled installs include the upstream SDK license in `share/poima/licenses/FidelityFX-SDK/LICENSE.txt`.

The engine adapter and build compatibility header are Apache-2.0. The pinned SDK checkout remains unmodified. The compiled Vulkan backend is a generated copy with an explicit scratch-layout correction: its 32-byte-aligned effect-context array receives alignment padding and the scratch allocation reserves that padding. `scripts/patch_fsr3_backend.py` verifies the original source hash and records original, patched and patch-script hashes beside the generated source. The adapter uses 32-byte-aligned scratch storage. Shader preparation also generates a patched include-tree copy: the GLSL luma-history storage image declaration uses `rgba16f` to match the SDK’s allocated RGBA16_FLOAT images. The shader-cache manifest binds this correction and the preparation script by hash. This target excludes SDK frame generation, optical flow and replacement swapchains; its required frame-generation callback reports an error. Shader preparation uses the upstream development compiler tools, which are not shipped as part of the player. This integration does not cover the newer FSR ML SDK license or NVIDIA SDK redistribution terms.

## SDR tone mapping

The AgX shader adapts the linear Rec.709 SDR approximation from
[three.js r180](https://github.com/mrdoob/three.js/blob/r180/src/renderers/shaders/ShaderChunk/tonemapping_pars_fragment.glsl.js).
The adaptation uses HLSL and Poima's shared exposure, grading and sRGB
encoding path. AgX originates with Troy Sobotka. The PBR Neutral operator
implements the [Khronos specification](https://github.com/KhronosGroup/ToneMapping/tree/main/PBR_Neutral).

The MIT License

Copyright © 2010-2025 three.js authors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.

## OpenColorIO ACES 2 SDR

The shader and lookup data in `shaders/aces2_sdr.hlsli` and
`src/aces2_sdr_lookup.hpp` derive from OpenColorIO 2.5.2
(commit `c52966a6677723d5bd2dbef0ccec3fed9cbc3790`) and its built-in
`cg-config-v4.0.0_aces-v2.0_ocio-v2.5` config. Poima packs the nearest
lookups into a constant buffer and applies display encoding in its output pass.
[OpenColorIO license](https://github.com/AcademySoftwareFoundation/OpenColorIO/blob/v2.5.2/LICENSE)

Copyright Contributors to the OpenColorIO Project.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are
met:

* Redistributions of source code must retain the above copyright
  notice, this list of conditions and the following disclaimer.
* Redistributions in binary form must reproduce the above copyright
  notice, this list of conditions and the following disclaimer in the
  documentation and/or other materials provided with the distribution.
* Neither the name of the copyright holder nor the names of its
  contributors may be used to endorse or promote products derived from
  this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
"AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
