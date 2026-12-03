# Compiler-free focused Use goal

The [authored Use goal](../GAME_UI.md#reveal-a-goal-label-when-the-player-uses-a-prop)
was qualified on the combined Windows x64 native candidate, Poima 0.0.638,
source `df0d049f3e3d2851aba1f96e7309da1d0c452f41`, Clang 23.1.2. The installed
runtime CLI SHA-256 was `6d12be3938a245b62815734352127d6d3184d0dcf4fc6dba541586a127102c9b`.
The native UI test executable SHA-256 was
`a252574e6d77b101f2591680ed21822cf123bbbb5963539fde5c7e0138f04b1a`.

A scripted client opened a starter scene through `poima world`, added a switch
collider and a hidden label, and ran through the normal simulation service.
The label bound the switch's entity ID with 0.8 m reach. A second visible label
sorted first in the scene. The client selected the goal by its stable ID and
received exactly one row with its authored text and Use metadata.

| Scene and input | Tick | Goal visible | UI revision |
| --- | ---: | --- | ---: |
| Clear, settled outside reach | 40 | False | 0 |
| Clear, one out-of-range Use edge at start of a 32-tick approach | 72 | False | 0 |
| Clear, Use while facing away | 73 | False | 0 |
| Clear, face the switch without Use | 74 | False | 0 |
| Clear, fresh focused Use edge | 75 | True | 1 |
| Clear, repeated focused Use | 76 | True | 1 |
| Screen in front of the switch, Use after the approach | 73 | False | 0 |

The authoring wire rejected a missing target, a non-collider target, and a
label that combined both goal types. The authored bytes were unchanged on
each refusal. The public `runtime_ui_contract.py` suite passed all five
scenarios, including an atomic switch-and-label edit and guarded target
retirement.

The native UI unit passed the same-range screen and clear controls, camera
offset versus body-axis controls, batched input edges, exact saved UI
visibility before and after completion, and a full snapshot comparison
after an injected later-tick failure rolled back the first Use reveal.
Fresh Use could reveal a manually hidden completed label again. Existing
zone goals and legacy save cases passed in the same suite.

An earlier Linux UI model unit passed round-trip, range-boundary, wrong-ID
and invalid authored value cases. The older Linux CLI with zone goals and
stable UI IDs rejected the new field as unknown. Its native ray checks
separately verified that the unblocked fixture hit the switch at 0.3000 m
and the blocked fixture hit the screen first at 0.2799 m.

Re-run `poima-runtime-ui-test` and
`python tests/runtime_ui_contract.py PATH_TO_POIMA --windows-interop` from
WSL with the matching native runtime. The focused tests used semantic
input, native headless simulation, and scene data without a gameplay
assembly. Physical controls, rendered pixels and a relocated export were
outside this focused test.
