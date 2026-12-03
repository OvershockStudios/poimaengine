# Night Market native routine

The [Night Market verifier](../../examples/routine-yard/market/README.md)
ran on the retained combined Linux navigation and gameplay host. CoreCLR
10.0.15 ran the compiled vendor and the reusable Detour route follower.

| Committed tick | Local clock or event | Native observation |
|---|---|---|
| 106 | 23:59:45, checkpoint | At the stall with the shutter fully raised to Y = 2.55 m |
| 120 | 23:59:59 | Same stall destination and one total route plan |
| 121 | 00:00:00 | Same stall destination, plan count and open shutter pose |
| 241 | 00:02:00 | Home selected, second route planned and the shutter began lowering |
| 330 | First sampled home arrival | Vendor within 4.7 cm of home and shutter back at Y = 0.90 m |

A fresh native process restored tick 106 and matched all 28 selected
observations through tick 350. The comparison includes clock, activity,
stable destination ID, native vendor and shutter matrices, vendor velocity,
copied route coordinates, cursor and component revision. Both native
processes closed normally over 343 requests.

Managed checks exercise transitions and window resolution across three
days, with an interruption on each sampled minute, wraparound, gap fallback,
overlap rejection and invalid inputs. This fixture qualified headless
simulation and saved continuation. Rendered presentation was outside the
test.

| Artifact | SHA-256 |
|---|---|
| Retained Linux executable | `e3baffa2c6f282d89a2c5aa4f29a886a89e35c88c43bbf27a6110969d624a68e` |
| Market module | `5bcec51b3c7fc0c6c4061e90be1b0cc95fd5540ef53ca843f8b9176e6d4fbe23` |
