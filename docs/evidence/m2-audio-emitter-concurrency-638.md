# Windows 0.0.638 emitter concurrency qualification

The installed Windows x86-64 runtime used source `df0d049f`, Clang 23.1.2,
and simulation and audio support. The executable SHA-256 was
`6d12be3938a245b62815734352127d6d3184d0dcf4fc6dba541586a127102c9b`.
The world driver used the test source at `1ace4453`
(SHA-256 `14c0aa58559ad9515ae25fc5dd0298b82e14ba4dc3eae2f9561eb1426988404c`).
Both native runs closed successfully.

## World, audio and checkpoints

Run the [original-signal fixture](../../tests/audio_emitter_concurrency.py)
from the repository root. For a test-enabled native build, use CTest. From
WSL, point directly to the installed Windows executable and let the driver
translate the world, capture and save paths.

```sh
ctest --test-dir build -R '^audio_emitter_concurrency_contract$' --output-on-failure

python3 tests/audio_emitter_concurrency.py build/runtime-windows/bin/poima.exe \
  --windows-interop --output build/audio-concurrency-638
```

| Check | Installed runtime result |
| --- | --- |
| Held loop with a rejected repeat at the opposite level | Each quiet and loud result matched its own 15,200-frame control byte for byte. Native sample peaks were 0.03945 and 0.23468. The unconfigured cue still played. A later request took the freed slot while the suppressed logical loop remained active. |
| Bus ducking | The suppressed loop stayed logically active after the admitted trigger stopped. Ducking released to unity and the 18,400-frame WAV matched the control exactly. |
| Wet remote room return | Quiet admitted impulse plus loud suppressed repeat matched the 36,000-frame wet control exactly. The late wet signal differed from the dry control by a peak of 0.00005740. |
| Rollback | A batch that attempted a play and then stopped an unknown handle failed with `-32040`. The tick, voice observations and allocator stayed unchanged. |
| Fresh save continuation | A new process restored the same voice IDs, clip cursors and admission decisions. Both continuations matched across 8,000 stereo frames and the complete 5,442-byte final save. Save SHA-256 `aeb1c4ab2cc0d8a49e5fa720d3f4c8a7680dc6a54d57354f3787007553db17fa`. |

## Export and relocated playback

1. Create a starter project with `poima project create "Authored source"`.
   Import an original mono tone with `asset.audio.import`. Add a looping
   `AudioEmitter` in front of the entry camera with
   `max_presented_voices: 1`. Record the camera and emitter IDs. Check that
   `poima project inspect` reports `needs_audio_emitter_concurrency: true`.
2. Run the build against a separate copy of the matching installed runtime
   with only `features.audio_emitter_concurrency` removed from
   `runtime.json`. Keep `features.audio: true`. Use a fresh output path.
   Expect the explicit concurrency error and no bundle at that path.

   ```powershell
   poima project build "Authored source\project.poimaproject" `
     --runtime "Runtime without concurrency" --output "Rejected export"
   poima project build "Authored source\project.poimaproject" `
     --runtime "Matching runtime" --output "Published game"
   ```

3. Move the successful bundle to a new directory. Temporarily rename the
   authored project and open the relocated `game.json` with its bundled
   executable using `poima game stdio` from an unrelated working directory.
   In two fresh sessions, record 12 ticks at the entry camera using
   `runtime.audio.replay`. Play the emitter once at event gain 0.4 in the
   control. In the comparison, play it at gains 0.4 and 2 in the same tick,
   in that order. Query `runtime.audio.voices` at tick 12. Restore the
   authored project name when finished.

The relocated comparison reported two logical voices, one DSP start, and
one suppression. Its 9,600-frame stereo WAV matched the one-voice control
byte for byte (SHA-256
`8d11f1d3fa7ecec133bb9605ed4559c9e673f62c9564c9f6545e56cf1d3f4773`).
The checks cover offline 48 kHz stereo PCM and saved logical voice state.
They do not measure device output or listening quality.
