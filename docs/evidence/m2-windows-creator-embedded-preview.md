# Windows Creator embedded preview

An interactive Windows x64 test exercised **Play** and **Stop** through UI
Automation on a prepared machine. A disposable copy of a retained project
used its original Windows Native AOT gameplay. The native CLI, bridge and
runtime were from 0.0.485. The current Editor comparison used managed source
from 0.0.491 at `b06a854c` with those same native files. The rebuilt Editor
DLL SHA-256 was
`bc8920d74a71ba3234ec4f0341b236568936996992db57322623f2a677dd889a`.

| Fixture | First sampled presentation | Later presentation in the same session | Committed HUD UI revision |
| --- | --- | --- | --- |
| 0.0.485 Creator, reopened at project revision 3 | Tick 12, 6 frames at 2.70 s | Tick 75, 29 frames at 3.75 s | 12 to 75 |
| Rebuilt Creator, reopened at revision 3 | Tick 11, 6 frames at 1.56 s | Tick 75, 26 frames | 11 to 75 |
| Rebuilt Creator, edited and adopted gameplay while open | Tick 2, 3 frames at 6.51 s | Tick 74, 27 frames at 7.63 s | 2 to 74 |

Times start at the Play action. In the same-window test, a guarded native
world transaction renamed the camera and advanced the project to revision 4.
A guarded native CLI adoption attached the compiled gameplay while that
Creator owner stayed open. There was no provider turn during this test.
All three successful runs rendered on an RTX 4070 Laptop GPU with zero
reported renderer validation errors. Stop retired the runtime and view,
and Creator exited normally. The HUD evidence is the committed UI revision.
Rendered HUD legibility and physical input were outside the test scope.

The original live-provider rehearsal timed out while waiting for a presented
tick greater than zero. It did not retain the native view state or the
visible Creator status before forced cleanup, so its cause remains unknown.
A first same-window fixture attempt timed out before opening Creator and was
also force-closed. Its retry reused the generated development profile and
allowed a longer window wait.

The harness change in `1b13670f` records a first native presentation at any
tick, then requires a later presented tick and frame count in that same
session. It also records Creator status and native state when the preview
wait fails. Deterministic test inputs covered a first frame at tick zero,
a different session, and a stalled preview. Actual Windows runs observed
the later sampled ticks shown above.
