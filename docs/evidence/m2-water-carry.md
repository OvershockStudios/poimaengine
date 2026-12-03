# Water Carry native qualification

The [Water Carry sample](../../examples/water-carry/README.md) ran on the Linux
x64 0.0.533 candidate built with GNU 16.2.0 and simulation plus CoreCLR
gameplay. The C# module and bridge used .NET SDK 10.0.404 and hostfxr 10.0.15.
The native build used `-O0`; these checks measure behavior. The replay
recorded 323 native RPCs and three owners that exited zero.

| Observation | Native tick | Cistern | Vessel | Trough |
| --- | ---: | ---: | ---: | ---: |
| Fill | 111 | 8 L | 4 L | 0 L |
| Refused fill after attachment reset | 113 | 8 L | 4 L | 0 L |
| Carried checkpoint in the dry cell | 339 | 8 L | 4 L | 0 L |
| First pour | 446 | 8 L | 0 L | 4 L |
| Second fill | 706 | 4 L | 4 L | 4 L |
| Capped pour | 965 | 4 L | 2 L | 6 L |
| Refused pour into full trough | 966 | 4 L | 2 L | 6 L |

The visitor picked up and reattached the vessel through compiled Use input.
The native binding named the same socket at the checkpoint, with the vessel
5.795 m farther down the yard than at first fill. The player's committed
point fell inside cell `[0,0]` with zero measured depth and submersion. The
native regional ledger stayed within 10⁻¹² m³ of 12 L with zero external
supply or drain at each selected tick. The replay also exercised refusal
before pickup, with a full vessel and with an empty vessel.

Same-process and fresh-process restores reproduced the checkpoint and final
observations exactly across all three reservoir rows, the regional ledger,
the item binding, both world matrices, the game fields and logical UI. The
save contained the native water state. The gameplay fields held feedback and a
transfer count. These comparisons cover the selected observations.

A separate compiled module admitted an exchange on tick one and failed on
tick two. The rejected batch restored the previous observations exactly.
After retry, it saved on tick one, stepped again, loaded the tick-one slot
and reproduced both tick boundaries. Its saved receipt contained one
accepted operation. The unknown endpoint attempted in the same callback
left the donor and the saved receipt unchanged. A checksum-correct copy of
this archive with the gameplay state removed was rejected with `-32070`.
The same new game assembly on a world with the water binding cleared was
rejected at load with `-32060` and a missing reservoir-exchange requirement.

Seven CTests passed, covering the core hydraulic solver, regional round
trips, water scene, native world and rain commands, and gameplay compatibility.
The ordered-receipt tests rejected changed volume, changed authored starting
volume, swapped command order, a missing receipt and a nine-command receipt.
An independent native harness covered high-dynamic-range cancellation with
open and closed passive ports, four exact following ticks, and impossible
fractional deliveries made to appear feasible under an eight-command budget.
The descriptor validator passed all 83 file-only checks. A real 0.0.527
first-tick save with no gameplay exchange exact-loaded in the new candidate
and reproduced the entire archive byte for byte when saved again.

The first native acceptance run exposed the existing first-tick restore
check's dependency on passive port records. An intermediate net-delta receipt
then failed the independent high-dynamic-range check and misrepresented
which first-tick outcomes were possible under the exchange budget. The final
receipt replays ordered commands with the same clamping logic as simulation.
Interactive rendering, physical input, Native AOT execution of this game and
export need separate qualification.

| Artifact | SHA-256 |
| --- | --- |
| Native candidate | `b31f0d55c1531a47626a519625628ad7cc784c5c94063472ba445ebc43f9d673` |
| Linux hostfxr | `342ccc53ed77b71fb097f548098ea5b4190069099dfd8dfef31976d308edf32b` |
| Managed bridge | `f5caed814a467a386679377f6cbd3a0438d9ec616e66df592a6493697f7cc03e` |
| Water Carry C# assembly | `367d8d24e5a61c552b6cf5afef18affdac67870d91177afc8752c11b9bc584e4` |
| Rollback C# assembly | `be002ba2bbd5598da7eedec29bedbe7db5b05d99952d5254bbdaa7a62ad59a25` |
| Replay runner | `c3dabe720f61faa6c58d9216be6b0652b6fd47fb1603747f70d5eb84d8a86b5e` |
| Carried checkpoint | `f0c623aa580efa424820e389043017e27957eddfee64857fbdc23f71df5e1de3` |
| First-tick checkpoint | `d232996ef96136ee3c9eed5ea4e4a5accebe67e55f608f67e69dd43c9841bdcf` |
| Retained and rewritten no-exchange archive | `64648f7031689362e63324bc74209c055666cbaaf3a78374b0fadd47b0183341` |
