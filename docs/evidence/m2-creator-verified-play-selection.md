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
