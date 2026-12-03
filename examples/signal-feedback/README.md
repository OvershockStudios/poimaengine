# Trail Signal

Aim at the trail signal and press Use within two metres. A solid screen can
block the camera ray. One accepted press updates the objective, bursts two
authored particle emitters and plays one short chime. Saving and restoring the
completed objective preserves the latch. Another Use produces no new feedback.

## Adapt the example

- Set the native gameplay artifact’s initial values `Actor`, `Camera`, and
  `Signal` to the controller, its camera, and the exact signal collider ID.
  Set `Embers` and `Sparks` to authored `ParticleEmitter` entity IDs. Set
  `emitting: false` and omit the input-driven `burst` on both sources so
  gameplay owns their activation. Give them headroom for 12 and 6 births.
- Add a native label at `000000000000000000000000000003b6`, or update
  `Objective` in [SignalGame.cs](SignalGame.cs) to your label’s ID. Leave
  `Completed` initialized to zero. The callback updates the label and the
  completion latch on the accepted press.
- Optionally supply a surviving enabled, non-looping `AudioEmitter` as
  `Chime`. Omit the value to run without sound. The exercise generates a
  deterministic 200 ms mono 48 kHz PCM16 chime and imports it with
  `asset.audio.import`. Use a sound you have permission to ship in your own
  game. Enable audio in the project for playback.
- Keep focus, feedback commands, and the latch inside the same `Tick`. A failed
  tick rolls back the queued effects and state. Saving the completed latch
  means a load does not need to reissue the cues. Any particles and voice
  already active in the save continue at their restored age and cursor.

The focus test uses [FocusedUse](../../packages/interaction/README.md). The
module declares `IParticleBurstGame` for `particle_burst_v1`. The
[burst contract](../../docs/PARTICLES.md#trigger-a-burst-from-gameplay) describes
the native bounds and final-pose emission. The
[sound event contract](../../docs/AUDIO_EVENTS.md#logical-voice-ownership)
describes voice allocation and save behavior.

## Build and exercise

Authors need a matched Poima SDK, .NET 10, Python, and the platform's
Native AOT linker toolchain. For a checkout build, use the publisher below.
An installed [authoring tools pack](../../docs/AUTHORING_TOOLS.md) can publish
the same source with its SDK props and the included FocusedUse source present.
The native host must advertise `particle_burst_v1`, WAV import, sound events
and headless stream capture for the full exercise. Its renderer and an audio
device are unnecessary for these checks.

With `$dotnet` and `$engine` pointing to the installed tools, run from the
checkout root with new output directories.

```sh
python scripts/publish_native_gameplay.py \
  --project examples/signal-feedback/SignalFeedback.csproj \
  --type Poima.Examples.SignalFeedback.SignalGame \
  --dotnet "$dotnet" --output build/signal-feedback-native

python examples/signal-feedback/verify.py "$engine" \
  build/signal-feedback-native/native-gameplay.json build/signal-feedback-check
```

For WSL driving a Windows executable, publish with Windows Python and .NET.
Pass `--windows-interop` to the exercise and put its output on a Windows
drive. The exercise creates its own starter world and save root. It tests a
long ray that reaches the signal when Use is out of range, a short ray
blocked by the screen, a valid aimed Use, a second Use, and a fresh process
restoring the completed save before repeating Use again. Review
`result.json`, native traces and the rendered WAV files in the output.
One accepted Use must produce 18 actual births and one logical voice with
nonzero captured audio. Both blocked uses and the repeat recordings after
the first cue has drained must be silent. The cold restore compares the
selected objective, particle and voice observations before further input.
These checks cover native simulation and offline audio. Visual presentation
and device playback are separate checks.

To ship your own route, [adopt the artifact](../../docs/PROJECT_GAMEPLAY_ADOPTION.md)
with the authored IDs as initial values and export for the matching platform.
Authors compile the module once. The Native AOT player does not need the
authoring toolchain.
