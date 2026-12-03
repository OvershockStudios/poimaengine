# Pickup Station re-export on Windows 0.0.597

The Windows x64 runtime from source commit
`64af944724be8c377485192b8d71d5f79bc34c58` admitted the original Pickup
Station Native AOT module when `poima project build` re-exported its
original project with that runtime. No C# compilation was involved. The
project source revision and each file under `content/` and `gameplay/`
matched the 0.0.523 export byte for byte, including the authored input
profile, world, models, gameplay descriptor, DLL and license notices.

Windows 0.0.597 refused to run the original version-pinned 0.0.523
`game.json` directly with the diagnostic “Runtime engine version does not
match the expected engine version.” The original export completed the same
semantic replay with its own bundled 0.0.523 executable.

The linear fixture transferred the item at tick 21 and placed it at tick
52. The 0.0.597 run matched all 65 selected observations from 0.0.523.
Its verifier opened fresh processes and checked subsequent observations
and save payloads after restores during reach, grip and placement. It
also exercised the in-game save and load actions. The eased fixture
transferred the item at tick 24 and placed it at tick 61. Its replay
matched all 77 selected observations and passed the same cold restores.
The eased run used the timing-aware verifier at `6d955334`. The verifier
at `a2068caf` expects the linear fixture's earlier transfer at tick 21,
which fails for the eased fixture even though the trace shows the correct
transfer at tick 24. Both runs used headless semantic input.

Run the project export and verifier from WSL with these paths set to the
original Windows project, the installed 0.0.597 runtime, a new export path,
a new trace path and a new save directory on a local Windows volume.

```sh
"$POIMA_EXE" project build "$(wslpath -w "$PROJECT_MANIFEST")" \
  --runtime "$(wslpath -w "$RUNTIME")" \
  --output "$(wslpath -w "$EXPORT")"
python3 tests/authored_pickup_game.py --binary "$POIMA_EXE" \
  --verify-bundle "$EXPORT/game.json" --windows-interop \
  --output "$TRACE" --save-root "$WINDOWS_SAVES"
```

| Artifact | SHA-256 |
|---|---|
| Installed Windows 0.0.597 executable | `9d9c9b6bac3e75e16c9e32e3b22cf58844a1ee1af6a1e2416072138afee5d7f6` |
| Bundled Windows 0.0.523 executable | `7e7ecec9569c01bc18dd9f7225880be893f665293192be8a6c953235d08e373c` |
| Pickup Station Native AOT DLL | `133e286bb03823219b9a1fa6fa734e201694f0c9e59d64070ff68781013afe31` |
| Linear 0.0.523 game manifest | `52bd4ee9c71bafb35ffa67b06e35afdcaa592dba0cfe0e3649f6b876f5c75399` |
| Linear 0.0.597 game manifest | `130a6d92b696b5dd48bfb429dc5ee2bd649f3546fcc030109c6e8d67f05465c9` |
| Eased 0.0.523 game manifest | `b5325a9b522896f8dde0111fde03b4c610be7f025f30fd865100bd96a4237330` |
| Eased 0.0.597 game manifest | `985b6ca382304cbc355d1f46ba14f5c8d5e00257f1592d498496c3600b4efe5c` |

The Windows runtime requires an ordinary local save directory for this
check. As with Pickup Station, a Filling Habitat Native AOT rehearsal with
its save directory under WSL's UNC path reached the save operation but
failed directory admission. The run completed when the Windows save root
was on a local drive and its trace was copied back to tmpfs.
