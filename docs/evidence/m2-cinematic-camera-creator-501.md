# Installed cinematic camera package on Windows 0.0.501

<!-- SPDX-License-Identifier: Apache-2.0 -->

The Windows x86-64 executable built from candidate `55dafb27` matches the
production inputs of integrated revision `7ad30fc3`. The 17-file format-v2
authoring pack used .NET SDK 10.0.404 and the Windows CoreCLR host 10.0.15.

A native `project create --gameplay` generated an ordinary creator project.
A guarded world edit added a dedicated camera using the initial transform
from the [Tidebreak fixture](../../tests/fixtures/cinematic_camera/README.md).
The check used the starter project and the fixture camera, with no Tidebreak
scene assets.

The configured project owner discovered `poima.cinematic_camera` and
installed its 3,863 bytes into `gameplay-src/CinematicCameraPath.cs` at
authored revision 2. It retained the original native request and receipt.
The installed file matched the catalog hash, and the manifest, starter C#
project and authored scene were preserved. A later identical CLI install
returned `changed: false`. The existing registry fixture passed all 28
install, conflict and concurrency scenarios for the two packages.

The normal `gameplay-src/Game.csproj` compiled the installed camera package
and the exact `TidebreakCamera.cs` consumer against the matching authoring
pack without warnings or errors. The runtime loaded the resulting assembly
with CoreCLR. In 833 native gameplay and observation request/reply pairs,
the [fixture](../../tests/cinematic_camera_path.py) checked 269 consecutive
committed camera matrices against independent path math.

| Observation | Result |
|---|---:|
| Largest matrix component error | 1.77636 × 10⁻¹⁵ |
| Largest forward vector error | 3.15243 × 10⁻¹⁶ |
| Largest world rotation change in one tick | 0.0736807° |
| Exact out-of-order seeks | 126, 49, 0, 268, 5000 → 268 |

Each seek matched the previously sampled full matrix and local offset.
The authored world and camera lens were unchanged by gameplay. Both
direct project owners closed normally. The check covered compiled
playback, native camera pose and seek behavior without a graphics device.
It did not qualify NativeAOT shipping, physical controls or presentation cadence.

The build reused the shared Windows cross checkout after the public 0.0.500
seal, restored it to `0052bac2`, and preserved the 0.0.500 executable,
runtime descriptor and Phonon library bytes and modification times. The
compiled shader inventory matched 0.0.500 exactly.

| Artifact | SHA-256 |
|---|---|
| Windows executable | `784c5e4a428b18255b8216e0142b39fe430a573ef7ce9725e7bfbadb5446bd72` |
| Installed authoring pack manifest | `71fe4d2e16982035b4dd1a84517e6619523eea249a8f0660e852d45b2a128171` |
| Installed camera source | `ca79c4d059a0bbbe492bab6baac9252bc33ca4e8cb720ad67d3817b22f1972c3` |
| Gameplay SDK | `03ad70a10d22c92572c26db02d20523de69a592af73ad048aee986bb710effca` |
| CoreCLR bridge | `d0578e072b5a9cb9e63600485a9a3b4af5ede351a23cbaa2716710eadca0e113` |
| Compiled game assembly | `f01be5b9165c200705983b0d50498a0135d8d21466fd7739e768ad76a8bd4305` |
| Authored world | `c57d4dd7009c45df41bbad3c3faf790fdd8ae027a2b49409217a9a041b90b51a` |
| Registry report | `7483b72f7dc6df9efbf89b5c8d981e16b5f6b9d3abfebea5e5944a982d80f569` |
| Playback report | `ce58bf885e9345a6b4d096d93751e234b2137612ddbbfdbf4b4a5ee1c947b387` |
| Playback requests | `28f7c7bc241d9ad238ed9235edb4e3c1a03e0bf40fc2c2d4bcaddc52427432fb` |
| Playback responses | `846172194eade92b4b8516a49a533a7343bc9d5969e6b8e1620e0ea9ceb1d1a9` |
