# Village Crossing native replay

[Village Crossing](../../examples/village-crossing/README.md#replay-the-encounter)
ran from an empty project on the retained Windows 0.0.523 executable with
hostfxr 10.0.15 and the 0.0.529 managed SDK. Windows .NET SDK 10.0.404 built
the bridge, manifest generator and compiled gameplay. The headless verifier
completed 180 native service requests in two processes that exited zero.

Mara and Ivo started on opposite sides of the green and walked independent
native routes. By tick 109 they had stopped about 2.39 m apart and the UI
displayed their authored exchange. The verifier advanced the clock to
08:10 while the conversation remained active. At tick 124 both villagers
faced toward the other with horizontal direction dot products greater than
0.99. Their routes and cursors had held while Mara's scheduled destination
changed from the orchard to the well. The save held 132 ticks of the
greeting and the durable payload matched the native slot's SHA-256.

| Tick | Observation |
|---|---|
| 454 | Mara reached the well on her second route. Ivo reached the workshop on his original route. The pair had separated and the greeting could rearm. |
| 540 | Native visitor input approached Ivo to about 1.21 m. The UI displayed Ivo's visitor line and only Ivo registered the visitor. |
| 580 | The visitor walked away. Ivo's proximity state cleared and the route plan count stayed at one. |
| 1230 | Ivo's separate 08:20 schedule brought him to the storehouse on his second route. Mara remained at the well. |

Same-process and fresh-process restores reproduced the checkpoint and all four
later observations exactly, including the complete selected game fields,
both route components, all three observed world matrices and the native
logical UI. An earlier strict continuation check saved at tick 82 while
Ivo was still turning and found a later 9.934 × 10⁻¹¹ m vertical difference
in Ivo's native transform. The final run saves later in the same greeting after both villagers have
finished turning. Arbitrary-tick
bitwise physics continuation, interactive presentation, physical input,
Native AOT and larger populations require separate qualification.

| Artifact | SHA-256 |
|---|---|
| Windows native executable | `7e7ecec9569c01bc18dd9f7225880be893f665293192be8a6c953235d08e373c` |
| Windows hostfxr | `2c14e9b4a540d98971b60cbaffcdde4f22328bd24bf75b68aa9e6bee13c2ca25` |
| Managed bridge | `a8ca21ab3caf6a5d3c31d2416410c3fefaaecb5013f026a0b2a411209aa7019d` |
| Village Crossing game assembly | `c748978f3422cbcb4ff0f2bf7f29fcc114ab59a284761a64ebede37b70bb9f8d` |
| Generated component manifest | `2441b35d83a43821c822a941d97d0e0d5b6da1f34f600bdff18538915a190c7a` |
| Replay runner | `5abdad8c054ceec2599946c8a23c7cecf825c45da6e26c08121d1bd9115397dc` |
| Saved checkpoint | `6f7161adfa8963fbf3f44c75c32f9912631b6eabf0b3403ad48d4dc7b7830377` |
