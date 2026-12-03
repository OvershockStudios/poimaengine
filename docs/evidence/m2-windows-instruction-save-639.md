# Windows 0.0.639 instruction transition and completed save

The [compiler-free course](../CREATOR_GAMEPLAY.md#retire-the-active-instruction-on-completion)
passed strict discovery, native authoring, and relocated standalone replay
on Windows x64. The native source pin was
`f906a2725e8bb62f22008c12235c29cd88cff9ac`. The installed runtime CLI SHA-256
was `6a0dbf5285461de39757b69430b2686e2b0667c8970e60d821b0ebfb6ef3fd2b`.
The exact native UI unit executable SHA-256 was
`83d8c51914cd877c1144c2636f9ae98284084ac9b1371f1b76dab5683f1e1c48`.
The preceding source pin stopped at a Win32 header macro collision before
producing an install. The corrected source completed build and install.

The native UI unit passed, and all five public runtime UI contract cases
passed. The course test used `--require-instruction-transition` and
`--verify-completed-save` together. Discovery advertised `goal.hide_label`.
Guarded authoring rejected a stale revision, a missing instruction label,
and removal of a label still referenced by a goal. All 13 authored
observations matched the corresponding standalone checks. Four checks
covered walking into the barrier and nine covered jumping to the finish.
The standalone verifier ran the relocated bundle with the authoring
directory temporarily unavailable. The bundle did not contain a gameplay
assembly. Its `game.json` SHA-256 was
`98f300c2d3464ee79c4d0b078c36cae33c5dbc01e73674187e72d4c3d8bc3f99`, and the
detached suite SHA-256 was
`c6b44988916ae5db6d8dfbd2bf61bd43c98ef3eb74e644871b6836f2bbc46c63`.

The separate cold restore used the relocated bundle's executable. One
process saved the completed course at tick 114. A new process started
at tick zero and successfully loaded generation one. Both processes
exited normally.

| Stable label ID | Authored text | New game, tick 0 | Restored, tick 114 |
| --- | --- | --- | --- |
| `00000000000000000000000000000001` | Jump the barrier | Visible | Hidden |
| `0000000000000000000000000000006a` | Course complete! | Hidden | Visible |

Before loading, independently stale authored and UI revisions returned
`-32009` and left the observed fresh state intact. The successful restore
matched the saved selected UI, controller and camera observations at UI
revision one. After advancing to tick 115, a new request with the old
session guard returned `-32009`. Changing the destination under the
original successful request ID returned `-32010`. An exact retry returned
the retained successful receipt with `replayed: true`. It left the live
session at tick 115 and preserved the original save payload bytes
(SHA-256 `86549d500268f92de06322342f2fd8efc5a8ff7ac30799f9bc32dbcca19ea583`).

These checks cover native headless authoring, simulation, and save restore.
See the existing [Windows capture evidence](m2-windows-goal-course-637.md)
for the separately qualified presentation scenario.

## Final Windows binary UI check

The final 0.0.639 source pin `1fe648fd12f433b8e88b2d7beba9769239a20fdc` passed
the exact native UI unit and all five public native headless UI tests.
The installed CLI SHA-256 was
`c38cd801ee0775cdbc98f458890c7d1d540d73884d7c3238bcedabe56c45dd20` and the
native UI unit SHA-256 was
`8a642262b6b0ae7256b432480dab50ff2768c93c4a19b204ef59e5426e73aba3`.
Both processes exited normally. The full course relocation and completed
save results above remain from `f906a272`.
