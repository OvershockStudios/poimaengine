# Immutable geometry upload attribution

The Windows Vulkan and simulation qualification build uses Poima 0.0.523
source `140785d7437b58c2158655569977681a887fc923` and Clang 23.1.2. The
executable SHA-256 is
`15cd55a8814a4185418472b0b8619fcc0b6d66f0508bfe99e3b9b7c5d26ddcbe`.
The build excludes the desktop editor, optional gameplay hosts, audio,
navigation, game UI and FSR3.

## Native captures

The 320 × 180 fixture captures three phases with one presented frame
per phase and one sample per pixel. A new renderer starts each arm. Each arm
then retains its renderer through LOD reveal and the warm return to the
original pose. Reconstruction and GPU visibility are disabled. AMD Radeon
Graphics uses forward lighting and the NVIDIA GeForce RTX 4070 Laptop GPU
uses deferred lighting.

Both adapters copied 696 bytes of geometry and four bytes of image data on
the renderer-cold frame. The two draws of the same camera primitive shared
one 408-byte copy, including 96 vertex-color bytes. The off-screen caster
contributed one 288-byte shadow copy. The LOD reveal copied 156 bytes at
tier 1, and the warm return issued zero immutable geometry copies. Every
named copy matched the cooked primitive's byte counts and joined to the
expected completed submission. Both adapters produced byte-identical
on/off images at each phase. On each adapter, cold and warm images matched
and the LOD image differed. All event pages had zero dropped records.

| Adapter and phase | CPU upload wait off/on (ms) | GPU frame duration off/on (ms) |
| --- | ---: | ---: |
| AMD cold | 0.2023 / 0.2103 | 0.442640 / 0.490000 |
| AMD LOD | 0.2980 / 0.1703 | 0.208160 / 0.181120 |
| AMD warm | 0 / 0 | 0.216040 / 0.218400 |
| NVIDIA cold | 0.1427 / 0.1122 | 0.087360 / 0.083072 |
| NVIDIA LOD | 0.2245 / 0.2870 | 0.074528 / 0.075744 |
| NVIDIA warm | 0 / 0 | 0.080800 / 0.080544 |

The CPU wait covers the upload batch, including image copies. GPU timestamp
durations cover the submitted render work after the separate upload batch.
These single-frame observations establish the upload sequence and image
parity. An overhead estimate needs repeated runs.

## Compatibility and storage

On Windows, all 15 existing asset tests passed, including legacy model
packages and corrupt-payload handling. The profiler protocol passed 135
calls, including a matching 60-tick simulation with recording on and off.
The native recorder and service unit tests passed on Linux.

The Linux x64 layout checks kept the event at 208 bytes, increased the
recorder from 72 to 88 bytes and increased the mesh from 336 to 360 bytes.
The decoded primitives also share a cooked ID allocation per package. The
4,096-event Windows captures reported 851,968 bytes of recorder storage
with attribution off and 958,464 bytes with it on. The difference covers
the 1,024 detail rows. The renderer uses already verified package IDs.

## Reproduction

Use a Windows Vulkan and simulation build and Vulkan SDK 1.4.363.0.
Run from WSL with the SDK's Windows `Bin` directory and a fresh output path
on a Windows volume. Set the binary path, SDK path and output directory for
the local checkout. Capture one adapter at a time.

```bash
binary=/mnt/d/poima-build/poima.exe
sdk_bin=/mnt/d/VulkanSDK/1.4.363.0/Bin
output=/mnt/d/poima-geometry-upload
mkdir -p "$output"
export VK_LAYER_PATH=$(wslpath -w "$sdk_bin")
export VK_INSTANCE_LAYERS=VK_LAYER_KHRONOS_validation
export VK_KHRONOS_VALIDATION_VALIDATE_SYNC=true
export VK_KHRONOS_VALIDATION_REPORT_FLAGS=error,warn,info
export VK_KHRONOS_VALIDATION_DEBUG_ACTION=VK_DBG_LAYER_ACTION_LOG_MSG
export VK_LOADER_DEBUG=error,warn,layer
export WSLENV="${WSLENV:+$WSLENV:}VK_LAYER_PATH/w:VK_INSTANCE_LAYERS/w:VK_KHRONOS_VALIDATION_VALIDATE_SYNC/w:VK_KHRONOS_VALIDATION_REPORT_FLAGS/w:VK_KHRONOS_VALIDATION_DEBUG_ACTION/w:VK_KHRONOS_VALIDATION_LOG_FILENAME/w:VK_LOADER_DEBUG/w"

for gpu in 0 1; do
    lighting=forward
    if [[ "$gpu" == 1 ]]; then lighting=deferred; fi
    validation="$output/gpu-$gpu-validation.log"
    export VK_KHRONOS_VALIDATION_LOG_FILENAME=$(wslpath -w "$validation")
    python3 tests/geometry_upload_attribution.py "$binary" --windows-interop \
        --output "$output" --gpu "$gpu" --lighting-path "$lighting" \
        --validation-log "$validation" || exit "$?"
done
```

The first validation attempt wrote the layer's initialization message to
JSON-RPC stdout. Routing validation messages to a file still produced one
SDK destination announcement per renderer. The successful runs used a
fixture-local adapter for exactly that line and retained the raw stdout.
The loader recorded layer insertion for both renderers, all captures
reported zero NVRHI errors, and the final routed logs showed
synchronization validation active with no findings. The SDK reopened the
routed file on renderer recreation, so the clean scans of those original
files cover the attributed arm. The reproduction fixture preserves the
routed log after each arm and checks both copies.

## Exact 0.0.528 checkpoint

The scoped Windows Vulkan and simulation build from source
`c5ab5e019ac8b1370ee02430177530f827474341` used Clang 23.1.2. Its executable
SHA-256 is `6a4e5d235af14781dba47de37105a5eff0082198f60d382140bdf58a27abef81`.

AMD forward and NVIDIA deferred each copied 696 B cold, 156 B on LOD reveal
and 0 B warm. All 12 BMPs and selected draw counts matched the earlier
candidate. Both settings on both adapters reported zero dropped profiler
records and preserved separate, clean synchronization validation logs.

The same executable passed all 32 project tests, including the Creator
export hint for the explicit bundled runtime path, and all 135 profiler
protocol calls. In six separate displacement captures per adapter, the
disconnected overload kept 20,480 patches and rejected 163,840. The
connected overload kept zero and rejected 184,320. Each overload matched
its corresponding control image and sampled scene products.

Run these regressions from the 0.0.528 source checkout with its scoped
runtime installed, before enabling the Vulkan layer environment above.
Use the same binary for the geometry reproduction above. From the
0.0.528 checkout, save the validation-log harness with
`git show 37f584b3:tests/geometry_upload_attribution.py > "$output/geometry_upload_attribution.py"`
and run that copy with `PYTHONPATH="$PWD/tests"`.

```bash
runtime=/mnt/d/poima-528-runtime
binary="$runtime/bin/poima.exe"
output=/mnt/d/poima-528-checks
mkdir -p "$output"
python3 tests/project_contract.py "$binary" --windows-interop \
    --runtime "$runtime" --evidence "$output/project-contract.json"
python3 tests/profiler_contract.py "$binary" --windows-interop \
    --output "$output/profiler"
for gpu in 0 1; do
    lighting=forward
    if [[ "$gpu" == 1 ]]; then lighting=deferred; fi
    python3 tests/material_displacement_budget_capture.py "$binary" \
        --windows-interop --runtime-root "$runtime" --output "$output/displacement" \
        --gpu "$gpu" --lighting-path "$lighting" || exit "$?"
done
```
