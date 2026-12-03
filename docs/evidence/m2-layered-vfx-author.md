# Layered VFX authoring qualification

The [Beacon pulse](../../examples/vfx/README.md) ran through the public
[recipe authoring entry point](../../packages/vfx/README.md) on native
Linux and Windows 0.0.546. The author command inspected the cooked image,
previewed the placed effect without changing the world bytes, and
committed its reviewed batch. The original request replayed at the same
revision. A missing cooked digest, an invalid opacity envelope, and a
stale apply were refused. The same recipe also compiled into a spawn
template. An observed press with both copies active produced 12 particles
from six emitters.

The runtime witness held the action, pressed it once, and moved the cart.
It checked all six birth velocities against their authored ranges, then
compared live positions to independent fixed-tick integration. The flash
followed the cart while the flares and mist moved in world space. Curve
values, visibility, and expiry were checked at the selected ticks. A
fresh owner loaded the mixed-layer tick-18 save, reproduced the tick-30
particle observation, and wrote a byte-identical archive.

The Windows candidate `4169ba71` also captured seven authored frames on
AMD Radeon Graphics at 640 × 360 with one sample. The verifier checked
that each visible particle center had the correct nearby color and
that the mask remained within the projected layer region. The held and
expired frames matched exactly, and the tick-30 warm and cold frames
matched exactly. All three gameplay hosts closed normally. The capture
covered a held camera and a semantic action sequence.

| Tick | Attached flash pixels | Detached flare pixels | Mist pixels |
| --- | ---: | ---: | ---: |
| 1, action held | 0 | 0 | 0 |
| 2, burst | 160 | 62 | 0 |
| 8, cart moved | 989 | 158 | 0 |
| 18, mist visible | 0 | 158 | 623 |
| 30, mist only | 0 | 0 | 937 |
| 46, expired | 0 | 0 | 0 |

| Artifact | SHA-256 |
| --- | --- |
| Linux CLI | `ee803fd1fcfafde8fe0ba669c4fcd9da95d308d850be74449b537d160a1da429` |
| Windows CLI | `2e767d9c1e340e352574aca68b1df16b1d68f1e20747da357894626fa0fc163a` |
| Recipe | `c009355979d2a54c99d42bcdf9c8d19b71468ee88aa98f21e754e6baa83121a7` |
| Author command | `005ebc728aeb47baf97534b42d88eb5d1ee47bd6beab8bdc0aa9ea978a29ec1b` |
| Linux headless report | `35def74706250a388226efa0940a976bb7c9b2b5468cc331264638a373714e79` |
| Windows headless report | `f6587575cb2f7524f239e08d539209ac2ea277bfa63f7a7ec5d7d02da845ff68` |
| Windows capture report | `cbf6e4c5c7fcb5b12072172b7f70bca3f61ed950285beccbe9b4dad22efec5c7` |
| Warm and cold tick-30 BMP | `6d7d480fe803a4d8fbd50f0397670f695c8cdd5b2463c79d9864397f2ad27267` |
| Warm and cold tick-30 archive | `5430f64c95e5851ebaf7612c44332418fa1778058c626d393c6cc2d3968d3e82` |
