# Reopen a completed Windows goal course

<!-- SPDX-License-Identifier: Apache-2.0 -->

The retained [Windows 0.0.637 goal course](m2-windows-goal-course-637.md)
was opened twice through native `game stdio`. Its original authored source
directory was unavailable throughout both processes and restored afterward.
The relocated directory shared 58 bundle files by same-volume hard link.
The engine rejects aliases for an input profile, so the relocated bundle
used an independent byte-identical copy of its 1,520-byte profile.
Every bundle file matched the original hash after the check.

The first process ran the approved jump-and-arrival input sequence and
saved at tick 114 to a new external slot. The original payload was 7,435
bytes and committed as generation 1 with the course at authored revision 3.
The first process closed before a fresh process opened the same bundle
and external save root.

| Observation | Fresh process before load | Completed save after load |
| --- | --- | --- |
| Tick | 0 | 114 |
| UI revision | 0 | 1 |
| “Jump the barrier” | Visible | Visible |
| “Course complete!” | Hidden | Visible |
| Controller position | (0, 1, 2) m | (0, 0.11069, −2.92922) m |
| Controller ground state | In air | On ground |

A load with authored revision 4 was rejected with `-32009`. The fresh
session and its selected observations stayed unchanged. The guarded load
at revision 3 created a new session from generation 1. The two stable-ID
UI rows, controller and camera world matrices, velocities, ground states
and look angles matched the original tick-114 observations exactly. The
saved payload remained unchanged and both owners exited normally.

| Artifact | SHA-256 |
| --- | --- |
| Windows executable | `6305278f65718c8fdab02eb955fb5f4fa01947b3932b4dcafa428880188e13a1` |
| Game manifest | `42c27d456c9e00707e049635b511a08d20dcdfe819b2f7ef64b04570d6f1530b` |
| Approved input and verification suite | `7e8cf27b36a7b728dc50fb33732c7f5269ddae6e6ddf6176b0a91525a21bc711` |
| Completed generation-1 save payload | `6359f6963f0a75329f9afe0ef55f134fab3f0bbd0433ad3d6e554b92b0660c7d` |

The check covers headless restoration of selected committed observations
on a zone goal without a compiled gameplay module. Reproduce it with
`tests/creator_goal_course.py --runtime <runtime-root> --verify-completed-save`
alongside its binary and fresh output arguments.
