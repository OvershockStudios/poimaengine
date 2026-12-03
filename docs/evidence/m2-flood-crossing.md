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
Verification used the headless profile. Interactive rendered observation
requires a renderer-enabled host with the water sample service. The route
policy covers this authored fork and its finite rising-water event.

| Artifact | SHA-256 |
|---|---|
| Native executable | `911c359bd4079553cc870bcbf35500f370addce71b2ed3ea48f6c21789c1aea4` |
| Managed assembly | `97c5f4e7e8531648b435689be0a230a12a5a7afc2083d4a513db33a69016ccd0` |
