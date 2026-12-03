# Sound events, temporal recording and player output

Poima 0.0.16 adds native logical voices, C# play/stop calls, persistent direct/HRTF filters, temporal WAV recording and optional SDL3 player output. [Acoustic assets and materials](AUDIO.md) remain the authoring surface. This is the first integrated event/output path, not the complete environmental audio system or a production performance qualification.

## Logical voice ownership

An enabled `AudioEmitter` is an available source, not an automatically playing source. `runtime.step` accepts `sounds`, as do `runtime.play` replay segments and `runtime.audio.replay` segments:

```json
"sounds": [
  {"op":"play", "emitter":"00000000000000000000000000000065", "gain":0.5},
  {"op":"stop", "voice":1}
]
```

Commands run in array order on the segment/batch's first tick, before C# gameplay. Gain defaults to 1 and must be finite in [0,4]; it multiplies the authored emitter gain. Each play starts a separate voice, including repeated plays on one emitter. Stops are idempotent while the record exists; unknown or expired handles fail. Playing and immediately stopping at the same tick emits nothing. The authored `loop` flag controls repetition.

C# uses `long voice = context.PlaySound(emitter, gain)` and `context.StopSound(voice)`
inside `Tick`; these calls are unavailable in `Initialize` and UI `Control`.
Store handles in native-owned game state when they must survive reload. At most
64 caller commands per batch and 64 C# commands per tick are accepted; at most
64 voices may emit at once. Handles are monotonic within a runtime session and
never reused after an ordinary stop. A failed batch restores voice state
**and handle allocation**, alongside C# fields and physics. No device or DSP
observes the failed intermediate state. Sound callbacks belong to the current
epoch-7 baseline services prefix; use the matching
[gameplay compatibility profile](ALPHA_GAMEPLAY_PROFILE.md), SDK and bridge.

`runtime.step` reports `sound_events: {first_voice, next_voice}`, the half-open handle range created by that successful batch, including C# calls. Retry receipts return the same result without creating more voices. These are logical handles; playback is a separate consumer of committed simulation.

`runtime.audio.voices {session_id,tick,after?,limit?}` lists retained records in handle order. The default limit is 64, maximum 256; `after` is an exclusive handle cursor. The response includes `next_voice`, `emitting`, `retained`, `has_more`, source/asset, gains, loop mode, start tick, stop/end sample and current emitting clip frame. Stop/end sample positions are decimal strings to retain integer precision even at very large runtime ticks; an unbounded loop has a null end. `clip_frame` describes emission time, not the delayed sample at the listener. The oldest finished records are evicted when the 256-record history fills. DSP may still be playing a delayed arrival or filter tail after emission ends.

Use [gameplay verification](GAME_VERIFICATION.md#check-logical-sound-feedback)
to check the logical voice after an input-driven event. A passing check can
identify the emitter and clip at a committed tick. Listening and mix checks
use separate presentation paths.

### Removing emitters and saving

Removing a runtime instance retires every logical voice belonging to its removed
emitters, including finished records. Surviving voices keep their handles and
cursors; `next_voice` keeps the allocator's high-water mark. Retained IDs can have
gaps, omit the latest allocated handle, or be empty with `next_voice > 1`.
Saving and restoring those states preserves the allocator without resurrecting
removed emitters. IDs must still be positive, strictly increasing and below the
allocator; existing chronology, trusted clip bindings and capacity checks apply.
The `poima.sound-state` format remains version 1. Older engine builds that enforce
contiguous retained IDs cannot load these valid retirement states.

Do not attach a pickup cue to the prop that gameplay immediately despawns: its
logical voice is retired with the prop. Use a surviving dedicated emitter when
the cue should continue. Retired or evicted handles are unknown to `StopSound`;
do not retain them as an indefinite stop capability.

To verify this lifecycle, import a clip, author a hierarchical emitter recipe,
spawn instances, play them and remove one at an observed tick/structure revision.
Inspect `runtime.audio.voices`, then use guarded `save.write`. Reopen the world and
cooked assets in a fresh owner and load the exact slot; compare retained voices,
sample cursors and `next_voice`. Spawn/play again and check allocation continues
above every retired handle. The [executable task](../tests/sound_retirement_contract.py)
also checks whole-history retirement, failed-batch rollback and relocated
source-independent saves. [Recorded qualification](evidence/m2-sound-retirement.json).

These are logical simulation/save guarantees. Device queues and acoustic filters
are reconstructed after restoration; they do not promise seamless waveforms or
prove audibility. See the player output section below for those boundaries.

## Headless temporal recording

Unlike `runtime.audio.capture`, which observes one frozen pose and restarts enabled clips, `runtime.audio.replay` advances the simulation and records explicit live voices:

```json
{
  "session_id":"00000000000000000000000000000384",
  "request_id":"000000000000000000000000000003e8",
  "expected_tick":0,
  "listener":"00000000000000000000000000000064",
  "path":"build/temporal.wav",
  "sequence":[
    {"ticks":30,"sounds":[{"op":"play","emitter":"00000000000000000000000000000065"}]},
    {"ticks":60,"motions":[{"entity":"00000000000000000000000000000002","position":[3,1.5,-3],"rotation":[0,0,0,1],"duration_ticks":60}]},
    {"ticks":30,"sounds":[{"op":"stop","voice":1}]}
  ]
}
```

Requires a runtime and the optional Steam Audio build. Segments accept `ticks`, `inputs`, `motions` and `sounds`; no character controller is mandatory. The same native input semantics apply: movement is held, look/jump/use occur on the first tick. There are 1–256 segments, each 1–600 ticks, totaling at most 3,600 ticks (60 seconds). Every successful tick contributes exactly 800 frames to the final stereo 48 kHz float WAV, including silent intervals. Output is not normalized or limited; peak and over-range samples expose excessive gain.

The operation validates structural input and destination before starting, then commits one tick at a time. A gameplay/DSP/output failure returns `success:false`, the actual final `tick`, detail and stream diagnostics. Earlier successful ticks remain committed; a failing simulation tick rolls back. Failed recordings have no successful capture metadata; file-write failure can leave an incomplete artifact. Retry the same request ID to retrieve its receipt without running more ticks; use a new request ID and the actual current tick to continue. Receipts share the session's bounded 32-entry cache with other runtime mutations. Do not interpret a failure as a whole-sequence rollback.

Successful output includes the WAV SHA-256 and format/frame metadata. `stream` reports generated frames, processed 512-frame blocks, voices started, acoustic path updates, peak, over-range samples and synchronous DSP/path-update time. Each new recording attaches to active voices at their current emission offset; it does not restart clips. A new stream has fresh filter history, so attaching mid-playback has a brief filter warm-up. Delayed arrivals from retained recent voices can still be heard. Recordings do not preserve DSP state across separate requests.

## Native player device output

Set `audio:true` on `runtime.play` for interactive or replay output. It defaults to false. The camera is the listener; events may come from replay `sounds` or C# gameplay. `audio_device_playback` in `capabilities` indicates that the adapter was built, not that a device is present. `sound_events` and `audio_stream_capture` report the separate logical and recording capabilities.

Set `early_reflections:true` alongside audio in the player request or in the
[project launch settings](EARLY_REFLECTIONS.md#enable-reflections-in-a-game).
The player uses the same committed reflection solver as timed replay.

The first PC adapter uses SDL3's already-integrated platform layer. On Windows the build enables WASAPI while leaving PC rendering Vulkan-only. SDL receives copied 48 kHz stereo float PCM; its device thread never calls Poima gameplay, geometry construction or Steam Audio DSP. The current mixer/propagation work is synchronous on the player thread, so expensive acoustic scenes can still stall frames and starve output. Worker scheduling and production latency/resource gates remain outstanding. Source streaming is not implemented by this adapter.

Output prebuffers 2,048 frames, uses bounded backpressure above 4,800 queued input frames, and errors if the queue does not drain within 500 ms. The largest ordinary submission is 1,024 frames. Interactive focus/capture loss pauses the device with simulation; resume continues the stream. Replay is paced by graphics and audio backpressure. Finishing trims the final DSP block to committed time, flushes and drains the stream with a two-second bound. The capture duration can truncate remaining tails; stopping the viewport does not advance the game to finish them.

The player response's `audio` object reports driver, enabled state, submitted frames, maximum queued input frames, observed empty queues, backpressure time, stream-drained state, voice starts, peak, over-range samples and DSP time. An observed empty input queue is **not** a measured hardware underrun; queue length is **not** end-to-end output latency. Draining SDL's stream is not evidence that the final sample reached the speakers. Physical-device loopback, subjective listening, focus/device-loss stress and latency qualification remain separate gates.

## Editor device output

The desktop editor has a separate [bounded DSP worker and Audio window](EDITOR_AUDIO.md), with guarded enable/mute/volume controls, epoch invalidation and asynchronous shutdown. It follows automatic committed Play ticks and keeps SDL submissions on the owner thread. The synchronous standalone player adapter described above is unchanged.

## DSP and platform boundaries

Logical events and cooked audio assets do not depend on Steam Audio types. Each presentation stream owns a persistent native context/HRTF and each voice retains direct and binaural filter state. At most 256 delayed/active/tail DSP voices may coexist; exceeding that presentation budget fails explicitly. The optional [emitter repeat limit](#limit-overlapping-plays-of-one-emitter) controls admission for one authored cue.

## Limit overlapping plays of one emitter

Set `AudioEmitter.max_presented_voices` to an integer in 1–8 on a frequently
repeated ambient cue. For example, set a looping machine cue to
`"max_presented_voices": 1` to keep an existing loop audible when a second
play arrives. The oldest admitted plays keep their slots until they stop or
finish emitting. A new play outside the bound is silent in the direct,
reflected, portal and room-send paths for its entire lifetime. It retains
its logical handle and clip clock, and its `StopSound` operation still
works. Later plays can take a freed slot. Muting, occlusion, and event gain
do not change admission. Commands in the same tick use logical play order.

This limit applies per emitter. Leave it off of cues that must bypass repeat
limiting. It takes effect in persistent presentation, including player
audio and offline replay. A one-pose acoustic capture follows its existing
clip-probe behavior. A suppressed presentation does not trigger bus
ducking. The 64 emitting-logical-voice cap and 256 active/delayed/tail DSP
cap still apply. Stop redundant logical loops the same way you stop other
unneeded voices.

Look for `audio_emitter_concurrency` in runtime capabilities. For configured
emitters, `runtime.audio.voices` reports `presentation_admission` as
`admitted` or `emitter_limit`. A nonzero
`stream.voices_suppressed_by_emitter_limit` in an offline replay counts
unique suppressed records observed during that stream, including suppressed
voices still emitting when the stream attaches. Saves persist the decision
on configured voices. Unconfigured emitters keep the legacy voice row and
legacy saves for those emitters still load. A fresh stream attaches to
admitted voices at their saved phase.

Run `ctest --test-dir build -R audio_emitter_concurrency_contract` with
simulation and audio enabled. The fixture compares native stereo WAVs with
the rejected handles removed from the schedule, including a wet remote
room return, and checks fresh checkpoint continuation.
[Windows 0.0.638 qualification and export reproduction](evidence/m2-audio-emitter-concurrency-638.md)

## DSP timing and propagation

Complete 512-frame blocks are generated only through committed time, leaving at most 511 frames pending. Finalization renders/trims a partial block. Source onset/stop uses sample time, so a clip shorter than a simulation tick is retained and rendered. Distance delay is latched when a stream first attaches to a voice; moving endpoints update attenuation and direction, but not travel time or Doppler. The latest committed snapshot supplies each block's path parameters; this is not sample-accurate moving geometry.

Unchanged source/listener/geometry snapshots reuse acoustic path reports. Changed snapshots currently rebuild the reference acoustic scene synchronously. The optional native [early reflection model](EARLY_REFLECTIONS.md) adds a separately timed binaural bounce. Persistent instanced scene updates, coherent worker results, late reverberation, diffraction, general path transitions, device changes, speaker mixes, ducking, compressed streaming, virtual voices, captions, environmental transitions and proximity voice remain open.

Valve's public supported-platform list does not include Xbox or PlayStation. The current Steam Audio backend is a PC integration. Its source availability permits investigating a port, but dependency/platform qualification requires licensed SDK access; a replacement acoustics backend may be needed. Poima's game/authoring API should remain stable across that change. No console audio implementation or compatibility is claimed. [Valve platform documentation](https://valvesoftware.github.io/steam-audio/doc/capi/getting-started.html), [Steam Audio source](https://github.com/ValveSoftware/steam-audio).

## Route emitters through named buses

Use an `audio.buses.set` operation inside `world.transact` to replace the
world's named gains. Add a `bus` field to each `AudioEmitter` that should
follow a shared gain. The transaction can update both the catalog and the
emitters. Its final candidate must resolve every named route, including routes
on disabled emitters and hierarchical template members.

```json
{"op":"audio.buses.set","buses":{"ambience":0.5,"effects":0.75}}
```

The catalog accepts 1–16 names matching `[a-z][a-z0-9_]{0,31}`, each with a
linear gain from 0 to 1. A zero gain excludes its group's samples from the
mix while voices keep their cursors. Omitting `AudioEmitter.bus` selects unity gain. To clear the catalog,
send `"buses":null` after removing all named references, or remove the
references in the same transaction. `world.inspect` shows the authored
catalog. Existing revisions, preview, undo and redo cover these edits.

Bus gain scales the emitter gain in frozen captures and scales the emitter
and event gains in the continuous mixer used by replay, player and editor.
It covers the direct path and optional early reflection. For routed sources,
`world.audio.inspect` and `runtime.audio.inspect` show `bus`, `bus_gain` and
`effective_gain`. `runtime.audio.voices` includes the event gain in that
effective value. These fields report mix levels before distance, occlusion and
device output. The separate player `audio.master_gain` preference controls
the audio sink.

Routing and gains belong to the frozen authored world. Restart the runtime
to preview a different authored mix. Restoring a save restores its frozen
mix and reconstructs routes for retained voices from that definition. The
logical voice save format stays at version 1. This first slice offers direct
gain routes. Nested buses, live bus controls and per-bus effects remain
future work.

### Meter a replay

Add `"meter_buses":true` to `runtime.audio.replay` to diagnose a moving mix
using the same recording and voice schedule. The response adds
`stream.meters` with the number of measured stereo `frames` and three views.

- `buses` maps every name in the frozen catalog to a meter reading.
- `unassigned` measures the sum of voices without an authored route.
- `master` measures the final float PCM written to the replay WAV.

Each reading reports linear sample `peak`, `rms` across both channels, and
`over_range_samples` counting individual channel samples whose magnitude
exceeds 1. The elapsed window includes silence, muted buses and unused
buses. The count reflects rendered frames, including the trimmed final
block, and can be shorter than the requested window if the replay stops.
Check the master to see whether coincident sounds overload the mix, then
read the bus and unassigned rows to find the contributing groups.

The bus and unassigned readings sum the spatialized, post-gain direct,
early reflection and portal paths in each group before the shared room
reverb, remote room returns and listener water filtering. Master includes
all those shared stages. Shared effects change the relationship between bus
levels and master level, and the difference between the meter values does
not isolate their contribution. The replay has no limiter and the float
WAV preserves out-of-range samples. The master meter reads these samples
before player or editor output gain and device conversion.

Metering is off by default and does not change recording audio or logical
voice state. It uses one stereo DSP block of scratch for each of the at
most 16 named buses and the unassigned group. The existing 3,600-tick
replay bound applies. Results cover a replay window, with no stored history
or live player meter. A retry with the same request ID returns the original
readings without replaying the audio.

## Drive an emitter with water flow

Add `water_flow` to an `AudioEmitter` to scale a loop or one-shot with the
committed discharge through an authored [water storage port](SHALLOW_WATER.md#fill-and-drain-connected-reservoirs).
Place the emitter at the sound source, such as the bottom of a spillway.
For ambience, set `loop` and start the sound once through the existing
play command. If the gate closes, the loop becomes silent and keeps its
playback position. Reopening the gate fades in the continuing loop.

```json
{
  "port": "spill",
  "full_discharge_m3_s": 0.3,
  "direction": "forward"
}
```

The full-gain rate is 0.000001–1,000,000 m³/s. The default `forward` selects
positive discharge, `reverse` selects the magnitude of negative discharge,
and `both` selects the absolute discharge. The chosen rate divided by the
full-gain rate, capped at one, multiplies emitter, bus and event gain.
Missing port references fail dependency resolution, runtime start, and
export. An authoring session can reopen an unfinished binding and replace
the port or bind the water asset. The installed runtime needs
`features.audio_water_flow`.

`runtime.audio.inspect` reports the sampled signed discharge and target
multiplier under each bound source's `water_flow`. Frozen captures use
that multiplier throughout the recording. The logical voice list reports
its base and event gains and clip position. Authored observations start
at zero discharge. In the player, editor and `runtime.audio.replay`, a
linear ramp follows each committed tick over 800 output frames, including
when a DSP block crosses a tick boundary. The ramp scales the spatialized
direct path and optional early reflection at the mix stage. The existing
propagation delay still applies to the clip. The flow envelope itself
follows the mix timeline. Save restoration recovers the committed
discharge and logical clip position, and a newly attached mix starts at
the saved target.

The [native flow-audio fixture](../tests/audio_water_flow_capture.py) compares
recorded PCM with a matching unbound source, closes and reopens the gate,
and verifies the restored loop in a fresh relocated game.

## Verification

`tests/audio_contract.py` extends the frozen acoustic suite with logical budgets/history, receipt replay, invalid commands, short one-shot onset/silence, loop phase, gain, midgame attachment, live moving geometry, partial-progress errors, C# creation/stop rollback and reload. Build the fixture with `.cache/toolchains/dotnet-10.0.401/dotnet build tests/fixtures/audio_game -c Release`, then supply `--sound-game tests/fixtures/audio_game/bin/Release/net10.0/Poima.AudioProbe.dll` plus the hostfxr/bridge paths to run it. The test injects a failure after sound and door movement and verifies joint rollback.

The bus fixture generates three distinct signals. It calculates the expected
frozen and continuous mixes from independent solo captures, checks that
muting the two buses preserves the unrouted capture, and compares voices,
capture and save bytes after a fresh restore.

`tests/audio_player.py` opens the real native player/device, plays a moving source, stops it, retries the completed request and compares mixer statistics with an independent headless replay. It rejects dummy/disk drivers. `--fail-device` selects an intentionally nonexistent SDL driver and checks failure receipts/tick preservation followed by successful headless recording; run that variant through native Windows Python when testing Windows, so its child inherits the intended environment directly. This verifies device submission and stream drain, not a recording from physical speakers. Build/test evidence and limitations are recorded with the implementation checkpoint.

SDL references: [device stream](https://wiki.libsdl.org/SDL3/SDL_OpenAudioDeviceStream), [copied PCM submission](https://wiki.libsdl.org/SDL3/SDL_PutAudioStreamData), [queued input bytes](https://wiki.libsdl.org/SDL3/SDL_GetAudioStreamQueued).

Run the complete [headless door timeline](../examples/audio-events-room.jsonl) from the repository root with a fresh world and unused WAV destination:

```sh
./build/runtime-headless/poima world build/audio-events.world.json < examples/audio-events-room.jsonl
```

It creates a looping diagnostic source, opens the acoustic door, stops the voice, and writes `build/audio-events.wav` (2.5 seconds). The final voice query shows the stopped logical state. The sound is an original test tone, not a demonstration of sound design.

[Checkpoint evidence](evidence/m2-audio-events.json) records 17 passing audio cases on Linux and 17 on native Windows, 13 headless/16 runtime CTest checks, and the actual Windows WASAPI run. That device run submitted 96,000 frames, peaked at 5,824 queued input frames, and observed no empty input queue at submission checks. These observations do not prove zero hardware underruns. The deliberately unavailable device case preserves tick zero and a retry receipt, then records headless audio successfully.

Listen to the [recorded diagnostic timeline](evidence/m2-audio-events.wav): the tone becomes less muffled as the door opens, then stops. No subjective realism rating is inferred from its automated checks.

## Dialogue ducking

An authored `AudioEmitter` can lower one named audio bus while a voice from
that emitter is playing. For example, route a spoken clip to `dialogue` and
give its emitter this optional member:

```json
"ducking": {"target_bus": "ambience", "gain": 0.35}
```

Declare both named buses using `audio.buses.set`. The target must exist and
differ from the emitter's own route. Gain is a linear multiplier from zero
up to, but excluding, one. Leave the member off for ordinary routing.
Check `audio_bus_ducking` in capability discovery and the target runtime
descriptor before exporting an authored rule.

An admitted voice triggers at its committed start and lasts until the clip
or playback command ends it. A looping trigger stays active until stopped.
Muting, occlusion, and zero event gain do not change that trigger. Overlapping
rules use the lowest target gain. Gain slews by one full-scale unit per 20 ms
when falling and per 160 ms when rising, so a partial change takes
proportionally less time.

Offline replay and streamed playback share the envelope. Per-bus meters
include the multiplier on the routed signal. Existing room reverberation
decays from its earlier inputs. `runtime.audio.voices` describes the
authored rule for each trigger. `runtime.audio.replay` reports the latest
committed output sample's applied multiplier, target multiplier, and
active trigger voice IDs under `stream.ducking`, keyed by target bus.
A fresh stream, including one after loading a save, starts at unity and
recomputes the envelope from restored admitted voices. Frozen source
captures do not run a playback envelope.

Run `ctest --test-dir BUILD -R '^audio_bus_ducking_contract$' --output-on-failure`
on a simulation- and audio-enabled build. The fixture compares native
replay against independently recorded ambience, dialogue, and UI stems.

## Mix continuous ambience with rain

Add `AudioEmitter.rain_gain` to an authored looping emitter. Give each layer
its own spatial source and play each loop once. This rain bed stays silent
during dry samples and reaches full gain at 12,000 nanometres per game
second, equivalent to 43.2 mm/hour.

```json
"rain_gain": {"full_rain_nm": 12000, "dry_gain": 0, "wet_gain": 1}
```

For a complementary dry ambience layer, use `dry_gain: 1` and a lower
`wet_gain` on its emitter. The response interpolates linearly from dry to wet
gain, then holds at wet gain above the full rain depth. Both gains are in
[0,1] and default to 0 and 1 respectively. Full rain depth is an integer
from 1 to 1,000,000. Rain gain uses one profile per emitter. Use a separate
source for water-flow or foliage-wind gain.

The target comes from the latest depth in a committed
[wetness dose](SURFACE_WETNESS.md). One accepted batch supplies that depth
for a 60-tick window, like the existing finite precipitation window.
Refresh the dose while a weather cue continues. An explicit zero dose or
window expiry returns the target to dry gain. The mixer ramps each change
over a committed tick of 800 output frames and keeps the same voice phase
through its dry, wet and muted periods. The envelope reaches the direct
signal, reflections, portal routes and sending-room excitation. The
emitter, event and bus gains still apply.

Use `runtime.wetness.step`, the gameplay wetness service, or a
`wetness_dose` on a `runtime.audio.replay` segment to supply rain. The latter
applies the dose on the segment's first tick and retains the other replay
commit and retry rules. For example, after starting the loop:

```json
{"ticks":60,"wetness_dose":{"first_quantum":0,"rain_nm":[6000]}}
```

`runtime.audio.inspect` reports the current `rain_gain` target, and authored
captures use dry gain. A save retains the weather sample, its committed tick,
and the active voice cursor. A fresh stream reconstructs its filter history.
Check `audio_rain_gain` in runtime capabilities and use
`tests/audio_rain_gain.py` with an audio-enabled simulation build to compare
the weather mix against independent native stems.

## Crossfade ambience through a room opening

Use the same authored `AudioRoom` ID for two looping `AudioEmitter` cues.
Set the room's `listener_fade_m` above zero and give one cue the
`outside` side and the other the `inside` side. For example:

```json
{"listener_room_gain":{"room":"00000000000000000000000000000040","side":"inside"}}
```

The listener at or beyond the room face hears the outside cue at its
authored level. Within the room's local fade width, each sample uses the
square root of complementary powers. The inside cue reaches its authored
level after that width. Balance the two full levels in a dry audition.
Spatial attenuation and the correlation of the recordings still affect the
measured mix level. Set the room's `wet_gain` separately to choose reverb.
The gain pair follows the named room when reverb priority selects another
overlapping room.

Start both logical voices once. They retain their clip cursors during
silence, pause, re-entry and saves. A fresh stream starts from the restored
room target and the saved logical phases. The source gain also applies to
early reflections and portal paths. A shared room's existing reverb can
decay from previous excitation.

This profile is for authored world emitters with no other gain modulation
or ducking. Inspect `listener_room_gain` in `runtime.audio.inspect` for the
room, side, local distance from the nearest face, power and target gain.
Check `audio_listener_room_gain` for compatible runtimes. Run
`ctest --test-dir build -R audio_listener_room_gain_contract` on an
audio-enabled simulation build to compare the stereo crossing against
its two independent stems.

## Fade in a submerged ambience layer

Bind an authored water region, then add `listener_depth_gain` to a looping
`AudioEmitter`. For example:

```json
{"listener_depth_gain":{"onset_depth_m":0.05,"full_depth_m":0.40}}
```

Use metres below the committed water surface. The cue is silent through
`onset_depth_m` and rises smoothly to its authored gain at `full_depth_m`.
The full depth must exceed onset and lie in 0.01–10 m. Start the voice once,
even in air, so its clip phase advances through entry, submersion and return.
The source mixer interpolates consecutive committed gain targets across
each audio tick. A missing or dry water column gives zero gain.

Use an appropriately attributed loop and keep its authored gain low enough
to sit under the main mix. This profile cannot share an emitter with rain,
water-flow or foliage gain, or trigger bus ducking. It can coexist with the
region's [listener low-pass](SHALLOW_WATER.md#author-the-waterline-sound-transition).
The region effect processes the combined spatial mix. The depth envelope
mutes the cue's direct, early-reflection and portal paths at zero. An
authored room can still decay from energy it received before resurfacing.

Inspect `listener_depth_gain` on each source in `runtime.audio.inspect`.
It reports the observed submersion, the two authored depths and the target.
Save during the transition and compare fresh attached replays from the same
tick. The saved simulation recovers the depth and logical voice phase.
Each playback attachment initializes its presentation envelope at the
current target. Find compatible runtimes through `audio_listener_depth_gain`.

Run `ctest --test-dir build -R audio_listener_depth_gain_contract` on an
audio-enabled simulation build. The fixture compares the native stereo
mix to an independently weighted pair of recorded stems, checks exact
dry lead and tail, and compares fresh attachments after a mid-fade save.
[Native stereo and save evidence](evidence/m2-listener-depth-audio-591.md)

## Drive a continuous rustle from local wind

An authored world `AudioEmitter` can use a stable group of one to four
existing wind-bearing `StaticMesh` entities. Add this optional member to a
looping emitter and start its sound once:

```json
"foliage_rustle": {
  "stems": ["00000000000000000000000000000020"],
  "onset_speed_m_s": 0.2,
  "full_speed_m_s": 0.3,
  "floor_gain": 0.25
}
```

Each distinct stem uses the distance between its wind-only tip positions
one committed tick apart, times 60. Both positions use the current committed
stem transform, so moving the stem itself does not count as wind. The RMS
speed across the specified stems blends linearly from the floor at onset to
unity at full speed. Onset must be nonnegative, full speed must exceed onset
and be at most 120 m/s, and the optional floor must be in [0,1] and defaults
to zero. If a runtime stem is absent it contributes zero and its reported
speed is null. The engine keeps the same denominator and does not select a
substitute. Touch motion does not drive the rustle.

The multiplier ramps between committed targets over each 800-frame audio
tick, leaving the source transform, original bus and voice cursor in place.
A pause or a read-only observation advances neither wind nor playback.
`runtime.audio.inspect` reports the selected stems, speeds, response and
effective gain. Runtime frozen captures use the current target, while
authored-world frozen captures have no committed wind clock. An emitter
cannot use water-flow and foliage-rustle gain together. Check
`audio_foliage_rustle` in capability discovery and the runtime descriptor.
