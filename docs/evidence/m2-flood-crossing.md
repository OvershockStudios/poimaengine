# Flood Crossing native replay

The [Filling Habitat crossing](../../examples/filling-habitat/README.md#flood-crossing)
ran with the retained Poima 0.0.592 Linux water-sample candidate and CoreCLR
10.0.15. The courier used native controller movement on a cooked terrain
collider. The same fork and destination were used in both runs.

| Observation | Dry control | Rising water |
|---|---:|---:|
| Initial depth | 0.012 m | 0.012 m |
| Maximum committed ford depth at the decision, tick 55 | 0.012 m | 0.26404 m |
| Selected route | Ford | Raised bank |
| First sampled arrival | Tick 170 | Tick 260 |
| Maximum observed foot-height difference from terrain | 0.0044 m | 0.0305 m |

In the rising case the capsule stayed at least 0.37293 m horizontally clear
of the water footprint. The verifier checked the courier's native pose after
every tick. It compared the decision depth to the native point observations
from before the decision tick. The checkpoint was made on the bank at tick
175, and a fresh process reproduced 14 selected observations through tick
300, including route state, courier matrix and velocity. All three native
processes closed normally across 1,636 requests.

The example supplies an interactive visitor and visible courier geometry.
The route policy covers this authored fork and its finite rising-water event.

| Artifact | SHA-256 |
|---|---|
| Native executable | `911c359bd4079553cc870bcbf35500f370addce71b2ed3ea48f6c21789c1aea4` |
| Managed assembly | `97c5f4e7e8531648b435689be0a230a12a5a7afc2083d4a513db33a69016ccd0` |

## Windows player replay

The exact Windows 0.0.597 runtime from source `64af9447` loaded the original
Filling Habitat assembly through CoreCLR 10.0.15. The bridge and assembly
were the same files used by the Linux replay. Each of two native processes
authored the original crossing, advanced headlessly to the fork and read
the courier and the two ford cells at tick 55. The fork pose matched across
both runs. The dry ford measured 0.012 m and the rising ford measured
0.26404 m. The next gameplay tick picked the routes shown above.

For each scenario the verifier stepped to tick 139 and submitted
`runtime.play` in replay mode with a single neutral input tick, the original
visitor camera and gamepad disabled. Both reports ended at tick 140,
recorded two native Vulkan presentations on the NVIDIA GeForce RTX 4070
Laptop GPU and returned zero NVRHI errors. Submitted and presented scene
receipts matched. One 768×432 frame was read back from each run. The native
processes closed normally after 44 requests total.

The visitor camera matched across the two captures. In the dry image the
courier is on the low path toward the landing. In the rising image the
courier is farther back on the raised bank, between the trail posts. The
courier's route difference is clear in the matched view. The water has low
visual contrast against the undecorated terrain. The two frames show the
result of the route choice. The same run's committed observations establish
the water depth and gameplay decision.

The initial probe used `player.start` from a standalone world process.
That owner rejected the command before graphics work because the method
requires a pumped shared headless owner. The synchronous replay route
completed with the claimed two readbacks. This check covers native replay
and frame presentation. Physical input and normal-speed observation across
the full encounter require separate checks.

| Artifact | SHA-256 |
|---|---|
| Windows executable | `9d9c9b6bac3e75e16c9e32e3b22cf58844a1ee1af6a1e2416072138afee5d7f6` |
| Managed bridge | `6508dbe9d6a7569f4b1333bddd84ef4918760a51273ee8add0204c955d2fff37` |
| Dry frame | `70434f1180b81aff3761482144f2266731981b88c826779f0dd197965f4d3353` |
| Rising-water frame | `92295bfd8c1039323492f17796b648729f202bbfda34ebab77d601d477eddeaa` |

## Bounded route probes and hysteresis

The updated fixture samples the full authored ford and checks the bank
before committing to a detour. The retained Linux water-capable runtime
ran four variants across 3,547 RPCs and six normal process exits.

| Variant | Two edge readings at the fork | Maximum path depth at the fork | Route |
|---|---:|---:|---|
| Dry control | 0.012 m, 0.012 m | 0.012 m | Ford |
| Rising reservoir | 0.264 m, 0.247 m | 0.264 m | Bank |
| Deep interior patch | 0.012 m, 0.012 m | 0.230 m | Bank |
| Receding interior patch | 0.012 m, 0.012 m | 0.090 m | Bank |

The example spent 16 reads on the ford and 31 more on the bank when
required. In the receding case, the depth crossed above the closing
threshold before the decision. At tick 49 the ford remained blocked in
the hysteresis band and no route had been chosen. A fresh process restored
that latch, chose the same route at tick 55 and matched 27 selected
observations through tick 300. The rising case also reproduced its earlier
mid-detour checkpoint and 14 selected observations. The independent
Filling Habitat committed-water replay still passed with the updated
managed assembly.

The managed fixture checks interior spacing, boundary depths, malformed
inputs, untouched output on exhausted budgets and refusal of incomplete
navigation results. Native qualification of Flood Crossing uses authored
polylines and native controller movement. Use the complete-path overload
with a bound navigation runtime to assess Detour corners.
[Helper contract and managed command](../../packages/ai/WATER_CROSSING.md)

The updated managed assembly SHA-256 is
`6a92acdf28c773f294fb99e8c4d172cc6f0bb835e20327804310c09bc596f46d`.
The Windows frames above used the earlier assembly.
