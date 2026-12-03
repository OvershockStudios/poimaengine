# Named continuous spray toggle qualification

The [particle emission switch](../PARTICLES.md#switch-a-continuous-spray-during-play)
was tested with the Windows x64 0.0.546 integration candidate `4169ba71`.
The candidate combines the released 0.0.546 base with the particle toggle
implementation in `9178b7b0`.

The fixture authored two kinematic spray nozzles with a rate of 31 particles
per second. An input profile bound G to `toggle-spray`. The evaluator
observed press, hold and release for that binding. The game verification
and camera checks supplied semantic action records directly.

Holding the action on tick 1 produced no particles. Pressing it on tick 2
enabled both sources and produced the first two particles on tick 3. A
second press paused births at tick 5 with a saved rate phase of 33/60. The
test translated and rotated both nozzles by a quarter turn while paused.
The red particles followed the moving nozzle. The green particles kept
moving along their original world trajectory. A third press on tick 11
resumed births using the saved phase. The newly detached green particle
used the rotated launch direction.

The authored project and its relocated 51-file export passed the same
trajectory and save checks. The bundle passed five independent
`game verify` assertions with the source path unavailable. Fresh hosts
loaded the paused tick-5 archive and reproduced the full tick-13 archive.
Another fresh host for each route loaded tick 13 with emission still on
and wrote the same archive bytes. The authored and bundled archive pairs
also matched each other. All six hosts closed normally. The previously
published particle movement and birth-velocity contracts passed on the
same executable.

A separate authored-session Vulkan capture on AMD Radeon Graphics produced
five 640 × 360 single-sample images with zero NVRHI errors. The held frame
had no red or green mask. Paused motion left 110 red and 110 green pixels
at their projected locations on tick 10. The resumed frame contained 210
red and 220 green pixels and was byte-identical after cold replay. The
projected-footprint check rejected a swapped mask, a missing mask, and a
12-pixel shift on each axis. The rendering evidence covers held-camera
readbacks from the authored scene. The relocated save and game verifier
run was headless.

| Artifact | SHA-256 |
| --- | --- |
| Windows CLI | `2e767d9c1e340e352574aca68b1df16b1d68f1e20747da357894626fa0fc163a` |
| Runtime descriptor | `645a1275267cd9a57fc52da3b018a147f89ee5dd6b4f9621eda76b75021a6bc9` |
| Relocated game manifest | `c6c831bed1dfc787029892246497530278f8089b2190647996e8bbf5a096f1ab` |
| Qualification fixture | `90a51667ddbb4256539f850b5014d3fbec47a01d34360e8c186e51bb78c1b310` |
| Qualification report | `4821c29c13bacbbc5a12ddedab7e660412f0aa4199521f0846e54a0ed018eece` |
| Paused archive | `606bd85b6dcba6f35d5545219499c854580c70e68b6d98b4c17fac7a8117c69e` |
| Terminal archive and fresh replays | `4dbeb10775588404b8f5a47d9481086d80304cf5ba83fc33a05b8e01c0a8089c` |
| Warm and cold resumed BMP | `c13b7e8be25df460ff5c336e24e439f04e9c6ae5bb858062b94401a1ee08642f` |
