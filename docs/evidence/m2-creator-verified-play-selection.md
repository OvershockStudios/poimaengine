# Creator verified-play selection on Linux

The Windows Creator entry point requires Windows. This trial opened the
production **Playtest results** window on Linux X11 under WSLg using
Avalonia 12.1.3 and .NET SDK 10.0.404. The test used the production exact
selection check. It supplied the history and stood in for the player
launcher. The test raised the controls’ ordinary routed click events.

The failed revision 2 results offered **Play verified revision 1**.
Only the unchanged manifest path, bundle hash, and revision reached the
launcher stand-in. A missing retained entry, changed hash, changed
manifest path, and changed revision with the same path and hash each
refused selection. The test replaced the current history value after
the dialog opened and before activating Play. **Restore revision 1 as
copy** and **Done** retained separate outcomes. The dialog omitted the
Play action when no verified build was selectable.

Run the focused test on a desktop with X11 or XWayland:

```sh
dotnet run --project tests/creator_verified_play_results -c Release
```

The managed Editor also built for Linux as a compile check. The trial
covered the modal controls and selection guard. End-to-end Windows
Creator playback and recovery after a failed revision remain separate
checks.

## Windows Creator follow-up

The Windows trial reopened a retained project with failed results for
revision 2 and a verified revision 1. It used the 0.0.548 native engine and
desktop bridge with managed Creator overlays. The baseline dialog named
revision 1 and offered restoration. Playing it required dismissing the
dialog and selecting **Play verified build** in the workspace.

The managed candidate built from `b0843921` added **Play verified revision
1** to the failed results. Moving the kept checkpoint away while the
dialog was open caused the action to refuse playback and direct the
creator to the current history. With the checkpoint restored, the same
action launched bundle
`e0371107f6159f180cf1780c30b5c8dfaf80dd795d7d87d9360d32b7ad845561`.
The first launch closed before presentation. In the follow-up, the
harness waited for the native observation to report a presented frame,
then closed the window. The player reported 26 presented frames through
tick 14 for the exact revision and bundle. Both the player and Creator
exited zero.

The existing **Restore revision 1 as copy** action also produced a
distinct editable project whose revision and world hash matched the
kept checkpoint. The failed project's manifest, world and suite files
remained byte-identical. The Windows trial covered an existing failed
revision and a withdrawn retained checkpoint. The Linux test above
covered replacements at the same path with the same hash and a
different revision.
