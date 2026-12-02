# Creator recovery across worker rounds

The [earlier-round controls](../PROJECT_RECOVERY.md#check-selected-scenes-in-the-creator)
keep verified combined games accessible after starting a new worker round.
In the [earlier Windows baseline](m2-creator-round-338.json), starting another
round removed the combined Play action although the earlier files survived.

## Source-backed Windows check

This test used a privately staged 0.0.505 Windows installation with only the
Creator assembly replaced by candidate `afadbd89`. The scripted Codex
peer requested ordinary native draft edits and played no model turns.
Creator built and verified a passing combination, then built a later
combination that failed. The earlier passing build stayed available.

After starting round B and restarting Creator, **Play combined game**
remained unavailable for the empty active round. **Earlier combined games**
listed round A's verified build. With the earlier merged working project
moved aside, **Open earlier project as copy** opened revision 2 under a
new project identity. The archived checkpoint remained available for
recovery. Its world matched the earlier verified source, while the active
pointer, both round records, and original authored files kept their exact
hashes. A separate headless native check passed both groups against the
earlier bundle while the working source was hidden.

Three setup attempts stopped before the Creator workflow began. Two
exposed a Windows PowerShell 5.1 fixture parsing failure, first with the
original encoding and then after adding a UTF-8 BOM. The fixture's diagnostic
expression needed a syntax correction. The next attempt hit the authoring
pack's single-link requirement. Independent byte-identical copies of the
overlay's authoring files restored the required link counts before the
passing run.

## Rendered playback from the retained bundle

A separate isolated Windows desktop reopened round B and selected
**Play earlier verified game** for round A. The run reused the same bundle,
checkpoint, and reports with the earlier merged working project hidden.
The verified player presented five frames from revision 2 and then closed
normally. The inactive desktop left the player unfocused and paused at
tick 0. The headless check above covers advancing the game and passing its
checks. Creator and player both exited 0, with the selected round and
verified artifacts unchanged.

| Artifact | SHA-256 |
| --- | --- |
| Windows 0.0.505 native CLI | `2619ff3cf63e31aa6bc965eeba464dfd272a5ced34bbc6da265b509cb394ce23` |
| Candidate Creator assembly | `d1af86d8928b82a3115a5f2ec1ada9d94c68f2ff8a59a18d5739696a66365757` |
| Earlier passing bundle | `359234d6a5db4cdb4c59b5081c87871b1ee3b4c6e51bd7bfaeb726babd48123f` |
| Later failed bundle | `a18adf65baf7ee2b7ee8bb9fdd5492be05ec6c64281016ad6dffb477c994f0bf` |
| Restored source checkpoint | `25be09134f5afd818a7eed4314f283d9cb04f07354f8ef58f038553af40274a6` |
| Copy and restart test report | `8565836cf39e71ca4a73531a976297e70bbef24b95b5dce8736bed28952c93d5` |
| Historical playback report | `d71a777a58a09a0e8f8d8d3b444a9a09573091f9a81787c406a7f013cd8b6b59` |
