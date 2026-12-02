# Windows Creator recovery and build identity

Windows x64 UI Automation ran as an ordinary user on the development machine
with a disposable project. The staged engine used the verified 0.0.485 native
CLI, desktop bridge, and sample runtime. The managed Editor assembly was the
only package file with changed bytes. It was rebuilt with the recovery changes over 0.0.486
source at `f1b92589`. The baseline engine ZIP SHA-256 was
`90cebcd4901b6ab16b09916f95d50e9795f24c9b8e5f21be6bbe044ecf168c0a`.
The rebuilt assembly SHA-256 was
`db1337fafcc83ac2dc023a46cd5d5a93bbe64e8437290ab54f3453e4c5988421`.

- After Creator reopened, revision 3 showed a failed verdict and **Play
  verified build** identified the retained revision 2 bundle (`3439f2add7ba`).
  The identity remained visible when Creator rejected a modified playtest
  report. The selected standalone player presented eight frames, reached
  tick 5, and exited normally after its window closed.
- Restoring the retained build displayed revision 2. Restoring the earlier
  passing build through **Build history** displayed revision 1 and produced a
  copy with a separate project identity and the selected checkpoint's world
  bytes. The editable source and latest retained bundle kept their identities.
- Keeping a previously passing revision 3 candidate replaced the restore
  notice with the passing verdict. A new failure at revision 4 replaced a
  later restore notice while the recovered copy stayed available. Exporting
  revision 4 without a check suite preserved the verified revision 3 bundle
  (`a800f46fbe1b`). Reopening showed the failed revision 4 verdict alongside
  that same verified build ID.

An initial Home attempt timed out after project creation. Direct launch exposed
the staging problem when the native authoring pack rejected hardlinked files.
With byte-identical regular files in that pack, UI Automation reached recovery.
That attempt launched the verified build and closed it before presentation.
It later timed out while reading the closed history dialog. The harness
force-closed the owners in both timed-out attempts. The corrected test resumed from the same saved project and history, waited for native
presentation, and finished with all owned windows closed and exit code 0.

A separate run with the same staged package used **Create project** from Home.
Home closed and the same process opened a distinct Creator window for a blank
revision 1 project. **Play project** was available. Creator exited normally
after the test closed its window. This run stopped at workspace readiness.

The staged version pairing and existing Windows installation define the scope
of these runs. Qualification with an unassisted first-time creator on clean
Windows remains open.
