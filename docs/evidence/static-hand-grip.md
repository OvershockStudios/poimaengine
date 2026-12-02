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

| Input or executable | SHA-256 |
|---|---|
| Segmented input GLB | `0f3cfe07753f287c6711ba89ab5a0bcc3c60d0c2f593217aaef4f46ff5ef3cd7` |
| Cooked model with base takes | `92e8f23bc18da569c1b8929b36982bea2b73a2c5612385a88bad9323cd843aa6` |
| Cooked model with grip | `38ec3733aa802e27de9b17546f74d4b801077e7ad2f4843e55eca4ec3a06d0d5` |
| Windows executable | `933036f98024bce83fa876efdb154ecd5af98c9698e7cae0a3ed3422a27d018d` |
| Ubuntu executable | `69d46635bb022efa4c17a2f45d24aaba813b98628c02f31965cbde1273711aeb` |
