# Water Carry Native AOT qualification

## Linux

The [game publisher](../NATIVE_GAMEPLAY.md#publish) in the Water Carry candidate used .NET 10.0.404 and Native AOT 10.0.15 to produce Linux x64 shared libraries for the game and its fault fixture. The descriptors report 0.0.544, the candidate’s build version. Reproduction from main requires the reservoir publisher fix in 0.0.546 or later. Both advertise the
600-byte service extent and `water_reservoir_exchange_v1`. Water Carry also
requires `item_attachment_v1`. The published games export
`poima_gameplay_entry`.

The publisher whitelist initially rejected the generated 600-byte profile.
The added publishing regression checks the independent named requirement,
its combination with existing services, and wrong or unnamed extents. All
22 publisher requirements tests passed after the fix.

The Linux native owner used the previously qualified 0.0.533 Water Carry
candidate with its exact simulation, water storage and dependency archives.
For this focused witness, the two source files that consume the compile-time
gameplay switches, `core.cpp` and `gameplay.cpp`, were recompiled from that
cohort with Native AOT enabled and the CoreCLR host disabled, then relinked
with the cohort's archived objects. This path exercised the source-world
launcher directly.

The [sample verifier](../../examples/water-carry/README.md#native-aot)
completed 324 native RPCs across three owners that exited zero. Native
load and fresh-process restore identified the Native AOT backend and
reported dynamic code support and compilation as false. The replay observed
a 4 L vessel in the dry cell and 2 L left in the vessel when the trough
filled. It also repeated the exact mid-carry checkpoint and continuation
after restart, and ran the separately published fault image for late-batch
rollback and first-tick save/restore.

A fresh CoreCLR replay through the same launcher completed 267 calls in two
owners. An independent comparison matched all eleven common observation
objects exactly, including reservoir rows, water ledger, vessel and
player transforms, bindings, managed fields and logical UI. This comparison
covered the selected observations.

| Linux artifact | SHA-256 |
| --- | --- |
| Native AOT-only host | `398f7998760854c876af079013daea91210e8f6b5787036b39ba47b0e1d470b3` |
| Game descriptor | `df9ea32c7d0c5592c62674050c013732813827b064ac65c9875e3fe427f02fd6` |
| Game shared library | `0cd2d47edda10c297d0636398bf05a07de6ab839e3a67e26f8949e73bf1c1e0f` |
| Fault descriptor | `9585b7bd018053cd48087d0c139a1870c7a631ef4b7f9cfcc61ab0b2897dc5b5` |
| Fault shared library | `b7e7951963a3c5fe5db440fcbd025087791092273a09148090042d4bdbc165fd` |
| Replay runner | `085fb3e7622d3c8d548f6461b4d3fdf464e09afc0eb87280834067de158b35e4` |

## Windows

The launcher and GPU verifier ran on the 0.0.546 Windows x64 qualification
build at `4169ba71`, which combines the 0.0.546 source and the named particle
toggle change. The LLVM-MinGW build enabled simulation, Vulkan, game UI and
Native AOT. The compact CMake runtime install occupied about 65 MiB. The
normal publisher built the Windows game using the same source line with .NET
10.0.404 and the Visual Studio 2022 linker. The seven-file artifact declares
the 600-byte service extent and both the attachment and reservoir features.

The run completed 291 native calls with three natural zero exits. The runtime
loaded the Windows Native AOT image and reported dynamic code support and
compilation as false. The headless portion verified the full 12 L inventory,
unheld and stale-holder refusals, and the 6 L capacity cap keeping 2 L in the
vessel. It matched the selected checkpoint and continuation observations in
the same process and after reopening the save in a fresh native process.

Two scripted Windows player windows presented 321 and 2 frames on the NVIDIA
GeForce RTX 4070 Laptop GPU. The visible replay stopped at tick 320 with a
held 4 L vessel next to the empty trough, then poured on tick 321. The HUD
reported the new contents and the carried vessel remained in view. The
renderer reported one active placed reservoir before the pour and two
afterward. The first-person camera moved by 6.8 µm between captures. At pixel
(480, 349), projected into the same trough from the committed camera, 42 of
49 pixels in the 7 × 7 patch changed by at least eight values in one 8-bit
channel. Both 960 × 540 readbacks reported zero NVRHI errors. These results
cover scripted presentation on the recorded Windows development host.

| Windows artifact | SHA-256 |
| --- | --- |
| Native executable | `2e767d9c1e340e352574aca68b1df16b1d68f1e20747da357894626fa0fc163a` |
| Runtime descriptor | `645a1275267cd9a57fc52da3b018a147f89ee5dd6b4f9621eda76b75021a6bc9` |
| Game descriptor | `307ad1b3a2ffc4bce92263220598ac6a5e1bab3ca6c311a63633bff3ce51d925` |
| Game DLL | `958b01cffdef3b5da89b8179d3b4b1b18035939f005482b8f957a955ba0e7c13` |
| Replay runner | `54797ac255f274975ed71ec5bfe1810cc02cff90faff3bf1a762d5cc10d0f3a7` |
| Empty trough BMP | `bff13ba0846e8c254d9c51134d760e59d25b94f3ff811b18fa610e040fc299e8` |
| Filled trough BMP | `6bff7720b525b047928b456ee84fd64819e951efeaef8124addcded993ea3fe7` |
