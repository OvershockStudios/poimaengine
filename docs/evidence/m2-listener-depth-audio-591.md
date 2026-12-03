# Listener-depth ambience qualification

The native behavior candidate for the 0.0.591 listener-depth feature used a
Linux x86_64 0.0.585 source base (`c34536be`) and discovery schema 280. Its
binary SHA-256 was
`ebc28f68b556bd8652b393d4bc171ff6ca6fe86c718776a49960fc491ba5364e`.
The Linux build used Clang 21.1.8 with Release `-O1 -DNDEBUG`, CMake 4.3.4,
Ninja 1.13.2, Steam Audio 4.8.1 and Python 3.14.7. Simulation and audio were
enabled. The 0.0.591 integration advances discovery to revision 281. The
binary recorded here predates that revision bump.

Run the [two-tone fixture](../../tests/audio_listener_depth_gain.py) from the
repository root with an audio-enabled simulation build:

```sh
ctest --test-dir build -R '^audio_listener_depth_gain_contract$' --output-on-failure
python3 tests/audio_listener_depth_gain.py build/poima --output /tmp/listener-depth-check
```

The second command retains the stereo WAVs, RPC receipts and archives.
The fixture generates its own tones. It plays a reference bed and a
depth-gated source once each, moves the listener into and out of a committed
water column, and compares the 48 kHz stereo mix to independent gain
interpolation applied to the recorded native stems. The region filter is
omitted so the comparison isolates the source envelope.

| Check | Native result |
| --- | --- |
| Maximum absolute error over both channels | `5.34148240222132e-9` |
| Exact dry frames against the bed control, zero-based ranges | `[0, 4800)` and `[13600, 17600)` |
| Voice lifetime | Two voice starts across the crossing. Both clip cursors read frame 1,600 at the tick-8 save. |
| Mid-fade checkpoint | Approximately 0.23 m submersion, target gain 0.521423. The fresh process recovered the same observations and voice phases. |
| Stereo continuation | Fresh attachments from the saved tick in the original and restored processes produced identical WAV bytes. SHA-256 `798d433c5e3b0deef53111e0bd76bc1295e1f0d57c2ef1fd3f97576eb9345762`. |
| Final save | The two complete archives matched SHA-256 `3b43380078d7282900fade2f59b73e39ace53d4207d4402a34f13108e6e04b53`. |

The generic audio, rain gain, room-listener fade and water-listener filter
CTest cases also passed on the same binary. Each continuation initializes
a fresh audio presentation envelope from the saved depth. The checks cover
headless stereo PCM and saved voice phases. Playback devices and continuity
of an uninterrupted presentation stream across a process restart are outside
this fixture.
