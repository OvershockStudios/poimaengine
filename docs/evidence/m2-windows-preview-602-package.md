# Windows x64 package production at 0.0.602

The internal package was assembled from source revision
`a2068caf176766751a5c5837d174a2468f50e838` and its qualified Windows x64
Release runtime. The native configuration included Vulkan, FSR3, simulation,
audio, navigation, native editor, game UI, CoreCLR and Native AOT. The
compiler was Clang 23.1.2 from the LLVM MinGW toolchain. The managed
producer used .NET SDK 10.0.404 and existing offline restore packages.

Use the producer documented in the Windows launcher guide with
`--prebuilt-runtime` and `--runtime-hashes`. Set the full commit SHA as
`SourceRevisionId` for both the WSL and Windows .NET processes when building
from a Git export. Use separate work and output directories on the same
filesystem and supply the pinned embedded Windows Python archive.

The official producer and the independent readback audit both completed
with exit code zero. The audit recomputed the engine inventory from the
archive, checked the prebuilt native hashes in the desktop and bundled
sample, checked the launcher executable against its ZIP, and read the
Windows file/product versions of the editor, launcher, managed bridge
and gameplay SDK. All five product versions include the full source
revision. The sample was compiled with Windows Native AOT, exported with
the pinned runtime, and inspected by the pinned Windows CLI.

| Output | Bytes | SHA-256 |
| --- | ---: | --- |
| Engine ZIP | 166272606 | `e114377b723f27639ee857f574ecffd94f906270e7aaf12b2a5bd47a626cbf91` |
| Engine inventory | 100922 | `eac407a7ac494aa080982ada982d17313fe143cb3e7c0537105096f4f153b659` |
| Launcher ZIP | 46201255 | `fa51873ad28080d56490518201b83c087e21cf08f45f98478c8d76254f7d7b64` |

The engine inventory covers 565 entries and 429336492 uncompressed bytes.
Producer wall time was 160.52 seconds on the qualification machine. Fixture
world identity can change between fresh package runs, so these archive
digests identify this specific production run. Package production,
recipient installation, and behavior after installed launch have separate
qualification receipts. This was an internal package.
