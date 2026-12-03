# Rigid character continuation after a logical checkpoint

The Windows Creator starter uses a rigid-body character controller. Linux
headless reproduced the replay difference through ordinary `poima world`
save slots. The test used the 0.0.572 native donor
`a34ffce54daaa686d1db7817611a3ce1cfea5e31` plus the goal-label patch. The CLI
SHA-256 was `5049a757c397ca7d8c178152e4cf49c12eabfdb7b17bcaf3378f751a3271c95f`.

For each world, start three independent sessions, wait 40 ticks on the starter
floor, then apply `move:[0,1]` for 16 single-tick steps. Leave one session live,
load once at tick 40 in the second, and save and load after each subsequent tick
in the third. Compare bytes of the save archives written at corresponding ticks.
Repeat with an authored goal label and with the existing
[contact-preserving checkpoint profile](../RUNTIME.md#contact-preserving-checkpoints).
The goal used inclusive bounds `[-1,-0.1,0.8]` to `[1,0.5,1.3]`.

| World | Immediate save after reloading tick 40 | Later full archives | Once-loaded vs repeated loads |
| --- | --- | --- | --- |
| Logical save | Exact | First difference at tick 41 | Exact through tick 56 |
| Logical save with goal label | Exact | Same first difference at tick 41 | Exact through tick 56 |
| Joined physics v1 | Exact | Exact through tick 56 | Exact through tick 56 |
| Joined physics v1 with goal label | Exact | Exact through tick 56 | Exact through tick 56 |

The first difference was the player's body and local Y at tick 41. The live
value was `-0.020003417211263974` m and the loaded value was
`-0.02000344924884012` m. Those two fields and the snapshot digest were the only
differences across the route. The Y difference decreased from about
`3.20e-8` m to `2.61e-9` m at tick 56. Forward movement ended at
`z=0.9342222213745117` m in every run. Both goal worlds revealed the same
literal label at UI revision one.

The logical restore preserves the saved double-precision pose, recomputes
character support after restoring the bodies, and rebuilds the broadphase.
It omits the solver's prior timestep and contact manifolds. The joined
profile restores that native state after support reconstruction. Its archives
contained active contact pairs, and it preserved the original trajectory under
both load schedules. This comparison identifies missing native continuation
state as the boundary, without distinguishing the contribution of each solver
field. The existing slope suite also passed, reproducing the logical replay
difference and verifying exact continuation with the joined profile.

Use the joined profile when a supported rigid-body world needs this level of
replay equality. Existing logical saves do not contain the state needed to
reconstruct the original solver history. The qualification leaves logical
restore behavior and both archive formats intact.
