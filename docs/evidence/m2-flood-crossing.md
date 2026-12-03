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

## Native navigation trial

The `--navigation` variant bakes the same authored collision geometry and
binds it to the game. Compiled gameplay evaluates the returned ford corners
and, when they are blocked by water, follows Detour corners toward each
bank waypoint. A separate case requests a destination across a gap and
traces whether a partial route reached the movement controller.

A Linux topology preflight used retained Poima 0.0.370 to query the authored
collision geometry. Detour returned two corners for the direct ford and
complete paths for all four bank legs. It projected the destination on the
detached landing and returned a two-corner partial route ending on the near
side of the gap. Sampling these returned corners on the retained Linux
water-capable 0.0.592 host, with the same interior-patch recipe, measured
0.130 m above the ford's navigation surface and zero along all sampled
bank legs.

The topology and water preflights used separate hosts. The subsequent
combined gameplay run used a private Linux relink from retained 0.0.572
objects. It replaced six engine translation units with the committed water
ABI patch applied, and linked the pinned Recast/Detour backend in place of
the navigation stub. The executable reported both features available.
This is a development relink, with no installed release descriptor.

Two native processes completed the combined trial with 984 requests.
At tick 55 both edge probes read 0.012 m. Detour returned a complete
two-corner path through the ford. Compiled gameplay took 17 samples on
that path, measured a maximum water depth of 0.130 m above the navigation
surface and rejected the route. It evaluated and accepted four complete
bank routes, using 34 additional reads over four queries. The courier
followed those corners with the native controller, kept at least
0.37293 m of capsule clearance from the water footprint and arrived by
the sampled tick 260.

On the disconnected landing, Detour produced a projected destination
and a two-corner partial path. Compiled gameplay issued zero water reads,
accepted zero movement corners and remained at its fork pose. The original
authored-route and Filling Habitat replays passed on the combined host.
The separate dynamic-navigation contract passed with 25 native requests
and two clean process exits.

The limited relink compiled 25 objects with one worker. The largest
compiler process recorded 1.18 GiB of RSS and no process swaps. The
original donor executable and archive hashes were unchanged.

| Artifact | SHA-256 |
|---|---|
| Combined Linux executable | `e3baffa2c6f282d89a2c5aa4f29a886a89e35c88c43bbf27a6110969d624a68e` |
| Managed assembly | `7c3c02bab50b4f359491f100bb44cf8efdb2d001547999c83257a1711b013c49` |

### Direct route and refusal review

The same combined Linux runtime ran the expanded verifier before and
after the managed change. The dry courier arrived by the sampled tick
170 with one plan and no backward step. The disconnected courier held
the same matrix for 45 consecutive ticks after its partial path was
refused. Its plan count stayed at one, and its accepted-corner and water
read counts stayed at zero. The flooded courier still arrived by tick
260 after four bank paths, with 0.37293 m of clearance.

The original authored ford had just the delivery waypoint. In a separate
temporary fixture, adding an authored ford waypoint at X = 0.30 m
made the old navigation game walk 3.33 cm back toward it in one tick
after nearly reaching the delivery. The updated navigation game keeps
the accepted primary query's original goal. It passed the same added
waypoint control with no backward step and the same dry arrival.

The updated unmodified managed assembly SHA-256 is
`5d5753b850e3d2031d1e28ce14e5b952154bc3ac3b6dfdc0c1db98851b735a5f`.

### Persisted native corners and interruption

The optional navigation project uses `NavigationFollower` to admit a bounded
copy of complete native corners and advance its saved cursor. The combined
Linux host ran the dry, interior-water, partial-path and live-retarget
scenarios plus a cold restore. The five native processes closed normally
after 3,007 requests.

At tick 63 the retarget case had a two-corner ford route and an active
target at the delivery landing. A guarded gameplay edit requested the bank
while the courier was still approaching the ford. The courier cleared
the old route, queried from its live controller pose and detoured around
a static crate. The checkpoint at tick 115 retained six Detour corners
for the current bank leg and a cursor of one. Compatible CoreCLR reload
at that tick preserved its fields, route component, pose and velocity.

A fresh process loaded the checkpoint and matched all 23 selected
observations through tick 330, including the copied coordinates, cursor,
component revision, controller matrix and velocity. The courier arrived
by sampled tick 280 within 6.1 cm of the delivery in the horizontal plane.
The direct, flooded and partial controls retained their previous outcomes.
The separate Filling Habitat and authored-route replays also passed.

The managed helper tests cover copied ownership, ordered advancement,
different intermediate and final tolerances, vertical arrival, malformed
saved values, insufficient storage and incomplete routes. The native
replay uses the retained combined Linux executable. The new navigation
assembly SHA-256 is
`4e8e5ad9fb734c1c0e0bbab8b609162b74243ccaddac28fd57953bb1764af930`.
