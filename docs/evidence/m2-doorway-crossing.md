# Doorway Crossing native replay

The [Doorway Crossing verifier](../../examples/doorway-crossing/README.md#replay)
authored and baked the courtyard from an empty project on retained Windows
Poima 0.0.523. The CoreCLR bridge used the 0.0.529 managed SDK, the game used the
same SDK with .NET 10.0.404, and the host used hostfxr 10.0.15. The verifier
completed 19,540 native requests in two processes that exited zero.

| Schedule | Both waiting by tick | Mara granted | Ivo granted | Both at destination |
|---|---:|---:|---:|---:|
| 08:00, switch stalls | 58 | 59 | 195 | 385 |
| 08:08, return | 552 | 553 | 688 | 879 |

Mara won the first grant by stable entity ID. In both encounters Ivo's
horizontal position held exactly at the bay until his grant. The handoff
occurred one tick after Mara reached the clear point. Her X position there
was +2.40635 m outbound and −2.40322 m returning. The UI showed the crossing
and waiting statuses at the first grant and Ivo's crossing at each handoff.

The original run checked clearance on 860 observed ticks. At most one
villager overlapped the doorway slab per observation and that villager always
held the grant. Both villagers crossed both ways. Minimum horizontal distance
between their centers was 1.45179 m against a 0.6 m combined capsule radius.
Minimum center distance to a doorway jamb was 0.300327 m against a 0.3 m
capsule radius. These are geometric checks at committed native poses.

At tick 71 the verifier saved with Mara crossing and Ivo still waiting.
The archive used the contact-preserving profile and matched its native slot
SHA-256. Same-process and fresh-process restores each reproduced all 790
selected observations exactly, from the checkpoint through the return
schedule. Comparisons include the complete selected gameplay fields, both
route components, three world matrices, and the native logical UI.

Physical input, interactive presentation, Native AOT, a visitor blocking the
opening, and multi-passage or population-scale navigation remain separate.

| Artifact | SHA-256 |
|---|---|
| Native executable | `7e7ecec9569c01bc18dd9f7225880be893f665293192be8a6c953235d08e373c` |
| Windows hostfxr | `2c14e9b4a540d98971b60cbaffcdde4f22328bd24bf75b68aa9e6bee13c2ca25` |
| Managed bridge | `a8ca21ab3caf6a5d3c31d2416410c3fefaaecb5013f026a0b2a411209aa7019d` |
| Doorway Crossing assembly | `985ee074dcea9d6b42c6483bd8d1374165fe29ce3e33acdf41db04c4d8fc131b` |
| Component manifest | `804946ef2d5e99c3a761e7ef852ac49921ac99a721242911f09618f5c31919a2` |
| Replay runner | `f7444d7b1d5a46effbeb3c503c5314bf3ae64d16e3ee7f920d04e06ad2d05b3e` |
| Saved checkpoint | `78db9df146341cc98494eb447421ce4ebc9742bc6913f8a303cd22d4ca4fbc8b` |
