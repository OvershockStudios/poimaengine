# Compiler-free goal message course

<!-- SPDX-License-Identifier: Apache-2.0 -->

A native stdio MCP client checked the Creator guide's
[finish message recipe](../CREATOR_GAMEPLAY.md#show-a-finish-message-when-the-player-reaches-the-pad)
in a fresh project with no compiled gameplay module. A retained Linux
0.0.592 owner advertised UI labels without the goal field. The test read
the focused mutation schema and left that starter unchanged.

The positive trial used a Linux 0.0.572 donor relinked with the native
goal-message implementation. MCP discovery advertised the goal field on
labels. The client previewed the course and goal edits without writing
them, committed both with revision guards, and saved the combined suite
through `poima_checks`. The world and project manifest were unchanged
during simulation. The starter C# files stayed byte-identical throughout.

| Fresh gameplay session | Tick | Player Z | Finish label effective visibility |
| --- | ---: | ---: | --- |
| Walk into the barrier | 78 | 0.46794 m | Hidden |
| Jump and reach the pad | 114 | −2.92922 m | Visible, “Course complete!” |

All eleven guide observations passed, including the finish label's exact
ID in both sessions and the finish pad's collider in the arrival session.
The suite SHA-256 was
`c987dfc1db341aa0c8a564981c38e133e2018216b9eee2d3544185a29ffa78ac`.
The positive native CLI SHA-256 was
`5049a757c397ca7d8c178152e4cf49c12eabfdb7b17bcaf3378f751a3271c95f`.
The authoring profile used the donor's generated native runtime descriptor,
matched to the CLI's reported engine version, OS and architecture. Its
SHA-256 was
`3e8bca91bf1b846bc18d0d380cc78ad3f00adc6eed80e54c0b1a8d074b19c435`.
Using the same descriptor with a different-version host was rejected before
creating a project.

This trial covered logical UI and semantic inputs in an authored world.
The Linux donor had no game UI distribution support for exporting this
scene. Standalone verification, save restoration, and visual presentation
were outside this check. The regression supports a matching
game-UI-enabled distribution with `--runtime` and compares all eleven
standalone observations with the authored-world run.
