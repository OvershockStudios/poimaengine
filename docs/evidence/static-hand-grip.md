# Static hand grip verification

<!-- SPDX-License-Identifier: Apache-2.0 -->

Windows and Ubuntu Poima 0.0.493 simulation executables each passed 126
native service requests through
[`tests/static_hand_grip.py`](../../tests/static_hand_grip.py).
Each run imported a segmented derivative of the original analytic ribbon,
authored a matching 15-node grip clip and override mask, and snapped a
lantern handle frame to the wrist at tick zero.

| Committed tick | Layer weight | Action |
|---:|---:|---|
| 0 | 0 | Neutral |
| 6 | 0.5 | Closing |
| 12 | 1 | Equipped |
| 16 | 0.75 | Opening |
| 19 | 0.875 | Reversing into a new grip |
| 22 | 1 | Regripped |
| 30 | 0 | Open |

At each tick the 15 local rotations agreed with the independently computed
hinge angles. Local finger positions and scales, and all local transforms on
the body, wrist, and an excluded wrist descendant, matched a control rig
playing the same base clip. The wrist moved 0.244 m and rotated 2.0° between
the first and last samples. The native comparison measured 0 m and 0° error
between the lantern's committed frame and the calibrated wrist offset at all
seven ticks.

Both platforms rejected a wrist track, a duplicate finger track and a base
clip with keyed translation on a selected finger before publishing a derived
package. Reordering the profile's joint rows returned the same cooked asset.
The standalone authoring command reproduced the asset and mask on Windows.
Cold restore at tick 19 produced a byte-identical complete archive on each
platform. Partitioning the resumed release into two steps produced the same
complete final archive as the original single step on that platform. The
native processes closed naturally.

The checks cover the segmented fixture and its lantern anchor. Finger-pad
contact, skin deformation and anatomy require a separate observation on a
representative hand.

## Cooked channel inspection

On the same Ubuntu host, a second fixture added 15 analytic finger nodes
under the right wrist of the [pinned CC0 Knight](../CHARACTER_LIBRARY.md#original-source).
Its cooked package was 8,467,348 bytes with 72 nodes and 76 takes. The recipe
checked `Idle` and `Walking_A`, each with 123 channels. These stage times
exclude source import and native process launch.

| Ubuntu stage | Native requests | Fresh output | Repeated stage |
|---|---:|---:|---:|
| 0.0.493, per-channel reads | 251 | 130.919 s | 132.728 s |
| 0.0.496, discovered cooked metadata pages | 8 | 4.346 s | 4.792 s |

The earlier stage spent 127.651 s on 246 native channel reads in the fresh
run. The paged stage made two node page reads, four channel page reads, one
discovery call and one author call. Both returned the same cooked grip
package on the first and repeated stage. The optional recipe still uses
the individual channel reads on builds without the metadata page.

The 0.0.496 Ubuntu executable also replayed the first-person fixture through
75 native requests and both exact archive comparisons, with the same
calibrated joint and attachment readings.

## Windows Vulkan snapshots

The NVIDIA GeForce RTX 4070 Laptop GPU produced 13 native 640×360 snapshots
on the same Windows executable. The run passed 142 native service requests,
including the capture requests and current discovery fallback. Both complete
save pairs still matched. The player-position, front, side and top views show
the neutral and equipped poses. The player-position views also show all five
intermediate or returning phases in the table. Segment closure is easiest
to see from the side and top, and the neutral side frame crops part of the
fingertips. These snapshots sample seven committed ticks of a single action.
The box markers visualize articulation and do not establish surface contact.

## Fixed-rate motion replay

A second Windows Vulkan run captured both the player and oblique cameras at
each committed tick from 0 through 30 on the same NVIDIA adapter. It passed
277 native requests and both exact archive comparisons. All 62 source
captures are 480×270. The paired 960×270 encode uses one image per tick at 60
fps, and all 31 frames decode. This establishes the action's fixed-time
sequence from the two cameras. Live present intervals were not measured.

At all 31 ticks the attachment frame still had 0 m and 0° error. Every finger
changed angle in the expected direction during each phase, including the
interruption. The largest local rotation step was 7.0° in one tick during
the final opening. When the regrip stopped and opening began, the maximum
change between consecutive rotation steps was 9.33° per tick. The authored
linear weight ramps reverse without a pose discontinuity, with an abrupt
angular speed change. The oblique frames expose finger curling more clearly
than the player view. Natural hand performance would require a
representative skinned rig and separately calibrated contacts.

| Input or executable | SHA-256 |
|---|---|
| Segmented input GLB | `0f3cfe07753f287c6711ba89ab5a0bcc3c60d0c2f593217aaef4f46ff5ef3cd7` |
| Cooked model with base takes | `92e8f23bc18da569c1b8929b36982bea2b73a2c5612385a88bad9323cd843aa6` |
| Cooked model with grip | `38ec3733aa802e27de9b17546f74d4b801077e7ad2f4843e55eca4ec3a06d0d5` |
| Windows executable | `933036f98024bce83fa876efdb154ecd5af98c9698e7cae0a3ed3422a27d018d` |
| Ubuntu executable | `69d46635bb022efa4c17a2f45d24aaba813b98628c02f31965cbde1273711aeb` |
| Larger benchmark base cooked model | `5ed749ff3a81000c1c144b68a3d2fb85fa435d0be949ef42eee7e1a527700976` |
| Larger benchmark cooked grip | `da93a5ae3e38abbb73f4f0262cabd16e4ff8845a640a810058ab670631b5e5e0` |
| Ubuntu executable with cooked channel pages | `66e01753586c96aee61cfec507ca80dbd5b37b117edfd3a5eac065fc6a2d83b9` |

## Forearm ownership and the player silhouette

The original forearm marker inherited the wrist's animated flex. Mounting it
on the body node puts its distal face at the unchanged wrist origin and
keeps the proximal endpoint on the intended arm line. The palm, fingers and
lantern remain on the wrist. The source rig, base clip, action sequence,
and cameras are the same on both sides of the comparison.

| Player-relative measurement | Wrist-owned | Body-owned |
| --- | ---: | ---: |
| Neutral proximal endpoint error | 60.04 mm | <0.001 mm |
| Equipped proximal endpoint error | 34.49 mm | <0.001 mm |
| Neutral forearm axis error | 15.0° | <0.001° |
| Equipped forearm axis error | 8.6° | <0.001° |

The native comparison covered every tick from 0 through 30. The camera,
arm driver, wrist, palm, all 15 finger transforms and lantern matched
exactly between the two takes. The distal endpoint stayed on the wrist
origin and the calibrated attachment measurements stayed at 0 m and 0°.

Windows Poima 0.0.523 passed 228 headless requests across two owners.
The [fixture](../../tests/static_grip_forearm.py) separately ran 366 requests
and verified 136 AMD Radeon Graphics hardware captures. Matched player and
oblique views cover every tick. Front, side and top views cover neutral and
equipped poses. The player and front views show the wrist flex without the
old rotation of the entire forearm marker. The side view still crops part
of the neutral fingertips. The segmented boxes show the hinge and attachment
geometry. Anatomical skin deformation and physical grip contact remain
separate observations. The existing corrected fixture also passed 75 native
calls and two complete cold save comparisons.

| Artifact | SHA-256 |
| --- | --- |
| Windows executable | `7e7ecec9569c01bc18dd9f7225880be893f665293192be8a6c953235d08e373c` |
| Headless report | `0e1e3b4bd1c39adbd39090a92dd333362f58f84b89004e141976a73f7ee526f0` |
| Rendered report | `ce8d69dca9eab2d6cb85d7a5bd2966430e0d24ab36ebeaa967c32f320be1b167` |
| Native capture audit | `7c27e2278d6e2c062cd87b7345b6116deb26b55e4de9cacc874c9027df2d57c7` |
| Matched 60 fps replay | `c43a1db6204794177d20400060686ddc68006a86dcdc441631f6d51714f115cb` |
