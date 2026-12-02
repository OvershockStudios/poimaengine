# Committed room return timing

<!-- SPDX-License-Identifier: Apache-2.0 -->

The headless [room return fixture](../../tests/audio_room_returns.py)
emits one short impulse in a sending room. It renders an always-closed
control and 16 independent replays that partially open the door at
successive committed ticks. Each replay compares its first differing PCM
frame against the closed control. Ticks 6 through 21 span all possible
phase offsets between the 800-frame simulation tick and 512-frame DSP
block. Every opened replay also checks late energy.

The retained Ubuntu 0.0.500 control leaked the room return 32 to 480
frames before the event for the 15 unaligned phases. The aligned phase
started at the boundary. The corrected native build started at the
committed sample in all 16 phases. Late energy in the corrected open
replays ranged from 8.29 × 10⁻⁶ to 5.41 × 10⁻⁵, above the same 10⁻⁷
fixture threshold. The always-closed, frozen wet, frozen dry and
disabled-return WAVs matched byte for byte between the builds.

The existing doorway fixture confirmed route closure, reopening and
restoration of the open route from its saved committed pose. Delay and
tail buffers remain presentation state. Native audio save, bus meter
and core audio contract tests passed on the same candidate. The two
fixture owners and the headless test process exited normally. This
covers offline PCM at the room return boundary.

| Result | SHA-256 |
| --- | --- |
| Ubuntu control executable | `f3bb93c1b236f6f5926e9e370a8a46c2ae00bc3be8757277f9e818ac9d74f55c` |
| Corrected Ubuntu executable | `afd571357db022d02d3e4ef12a1adb086e99c1e3ee5c13369b535fc027c87613` |
| Control phase sweep | `1acbfd2ad4603046a8a9dde4eedf20f81a25445575d4c83b314ceede5bb81f3e` |
| Corrected phase sweep | `c65454ef580ccf133d0d7da48b4049a5fa01790cb77e5747b7fba1bf2ec09f67` |
| PCM comparison | `e75527543ed9ee02bed987a7504a1d7647ea468f56d55a72e711e0293f8ace21` |

The first fixture attempt used a door motion above the existing 100 m/s
limit and was refused before opening. The measured fixture uses a partial
opening that stays within that limit. The control refusal and the original
eight-phase PCM check are retained.

## Emitter crossing the room face

The same native fixture moves a looping emitter across the sending room's
face while the listener and open door stay fixed. A matched dry replay
uses the same moving source and turns off its room send. The first sample
that differs from the dry replay should arrive at frame 7,106, after the
committed motion plus the known 743-frame first room arrival and 763-frame
aperture delay. The old build differed at 6,626. The corrected build
matched through frame 7,105 and differed at 7,106. The aperture route and
its delay stayed constant. Audible room-return energy remained above the
fixture threshold.

The old and corrected replay receipts are
`c772ada72c8ec6efcebcd96cc998054ef57fe0433f38fbfd7b27f46fab0c3f8c` and
`a7e16c166a8e17f4ac358826405936a255f071738507403e6f0457a3d2620a78`.
