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

Physical input, interactive presentation, Native AOT, and multi-passage or
population-scale navigation remain separate.

| Artifact | SHA-256 |
|---|---|
| Native executable | `7e7ecec9569c01bc18dd9f7225880be893f665293192be8a6c953235d08e373c` |
| Windows hostfxr | `2c14e9b4a540d98971b60cbaffcdde4f22328bd24bf75b68aa9e6bee13c2ca25` |
| Managed bridge | `a8ca21ab3caf6a5d3c31d2416410c3fefaaecb5013f026a0b2a411209aa7019d` |
| Doorway Crossing assembly | `985ee074dcea9d6b42c6483bd8d1374165fe29ce3e33acdf41db04c4d8fc131b` |
| Component manifest | `804946ef2d5e99c3a761e7ef852ac49921ac99a721242911f09618f5c31919a2` |
| Replay runner | `f7444d7b1d5a46effbeb3c503c5314bf3ae64d16e3ee7f920d04e06ad2d05b3e` |
| Saved checkpoint | `78db9df146341cc98494eb447421ce4ebc9742bc6913f8a303cd22d4ca4fbc8b` |

## Visitor obstruction and recovery

The optional `--blocked` replay drives the visitor's native controller
through the same authored world. While Mara held the first grant, the
visitor moved 0.67 m alongside the wall from ticks 59 to 69. Mara moved
0.22 m toward the doorway during those ticks and her caption still reported
crossing.

The visitor approached the active route and Mara's caption switched to
waiting for the doorway to clear at tick 96. At the tick-119 checkpoint the
visitor stood at X = −0.00250 m and Z = 0.06844 m. A native horizontal ray
through the opening hit the visitor capsule there. Both restores retained the
occupancy, grant and route. The replay then moved the visitor away and the
same ray missed. Mara started moving again and reported crossing at tick
145, using the same route. Ivo waited in his bay until taking the grant at
tick 244. Both reached their destinations, and the return encounter handed
off again at tick 688.

The blocked replay checks horizontal geometric clearance at the committed
poses. The shortest NPC-to-visitor center distance was 0.79252 m versus a
0.6 m combined radius. A visitor occupying the doorway cross-section never
shared it with a villager. Each restore must exactly match the complete
selected observations, including both route components, the three actor
matrices, game fields and native logical UI.

The clear replay reproduced the original and restored observations from the
earlier 19,540-request run exactly. The obstruction rule lives in the example
and uses committed visitor and route positions. The arbiter and the gameplay
state schema are unchanged. This covers the authored standing capsule and
flat courtyard. Physical input, interactive presentation, arbitrary moving
obstacles and larger crowds remain separate.

The blocked replay completed 19,739 native requests in two clean processes.
Both restores reproduced 782 selected observations each. At tick 119 the
original, same-process and fresh-process rays hit the same visitor collider
1.2054121792316437 m along the ray. All three rays missed at tick 169 after
the visitor moved away.

| Blocked replay artifact | SHA-256 |
|---|---|
| Doorway Crossing assembly | `1b8741a060350e5f374c6cb4fb99bcdf9496226881997329b7002c2a2fffd075` |
| Replay runner | `9c4b1234ae9a15e345a58dff3d6a16e15db2ec10965ac527f55e0fed415ac0e0` |
| Saved checkpoint | `7cce43da512385dd9acbb854db5f77457551a93323847640097f101245f8acc4` |
