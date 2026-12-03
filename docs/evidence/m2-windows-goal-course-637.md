# Windows goal course export and Vulkan replay

<!-- SPDX-License-Identifier: Apache-2.0 -->

A fresh Creator course authored through stdio MCP passed all 11 approved
checks on the Windows x64 0.0.637 build from
`ba8adb3de579d8c8d5aa77e83a3b3a0d07285bde`. The original export verifier ran
with the authored project at its original path. For a separate recipient
trial, the same bundle moved to a directory with spaces on the same NTFS
volume. The authored project directory was temporarily renamed and the
suite was supplied from a separate location. The relocated bundle's own
`game verify` executable returned the same eleven observations and report
as the original export. Both original paths were restored. The bundle
manifest and executable hashes matched throughout.

The relocated bundled executable ran both approved input sequences with
`game run --replay`. Each replay started fresh. Both used 960 × 540, one
sample and the NVIDIA GeForce RTX 4070 Laptop GPU through Vulkan. The
final readback observed the same tick without advancing simulation. Both
player processes closed normally with zero reported NVRHI errors.

| Replay | Approved semantic input sequence | Final tick | Frames presented | HUD in the final capture |
| --- | --- | ---: | ---: | --- |
| Blocked | Idle 40 ticks, forward 38 | 78 | 79 | “Jump the barrier” |
| Arrival | Idle 40, forward 13, forward with Jump on its first tick for 8, forward 53 | 114 | 115 | “Jump the barrier” and “Course complete!” |

The earlier HUD stayed at the same screen position in both images. In
the arrival image the finish message is fully legible on a separate line.
In the upper-left 240 × 100 region, pixels with all RGB channels at least
200 measured an identical HUD band from (30, 21) to (198, 41) in both
captures. The arrival added a separate band from (30, 59) to (209, 78).
These rectangles bound the selected bright glyph pixels.

![Blocked course at tick 78](m2-windows-goal-course-637-blocked.png)

![Course completion at tick 114](m2-windows-goal-course-637-arrival.png)

| Artifact | SHA-256 |
| --- | --- |
| Bundled Windows executable | `6305278f65718c8fdab02eb955fb5f4fa01947b3932b4dcafa428880188e13a1` |
| Game manifest | `42c27d456c9e00707e049635b511a08d20dcdfe819b2f7ef64b04570d6f1530b` |
| Saved verification suite | `7e8cf27b36a7b728dc50fb33732c7f5269ddae6e6ddf6176b0a91525a21bc711` |
| Blocked replay JSON | `f891b952dbd789e0278efff2221a46cd6c6ca692ee90676f52e2bea29ad83263` |
| Arrival replay JSON | `7eed38895f86494e17745c89b214920d4afecd8b76bba79d735973cde1166aff` |
| Blocked native BMP | `f5e28b1d23f3c1653e428f1fbed70f2c04198b1c707f1c6f435a4b1578b4a047` |
| Arrival native BMP | `bdd07d4bc18896f0d1fa0dc522bcf8e3be2dc92053d0166d9828778c497b5e61` |

The captures cover the authored goal label under fixed semantic replay.
Physical controller input, save restoration and broader device
qualification were outside this trial. [Creator recipe](../CREATOR_GAMEPLAY.md#show-a-finish-message-when-the-player-reaches-the-pad)
