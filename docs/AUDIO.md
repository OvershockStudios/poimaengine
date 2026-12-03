# Native acoustic authoring and capture

Poima 0.0.15 adds native WAV import, editable `AudioEmitter` and `AcousticMaterial` components, and Steam Audio 4.8.1 observations of authored or live worlds. Agents can inspect direct paths and save actual stereo HRTF-processed output. A moving physics door changes its acoustic obstruction even when the source and listener remain stationary. The existing C# door game is included in that regression test.

The snapshot methods on this page render **frozen audio snapshots offline**.
[Sound events and player output](AUDIO_EVENTS.md) provide logical gameplay voices,
C# play/stop calls and optional native device playback. The native
[early reflection model](EARLY_REFLECTIONS.md) provides a single optional
bounce. Authored rooms provide [diffuse late reverb](#give-a-room-a-reverberant-tail)
and apertures [route sound through doors](#route-sound-through-a-doorway).
General edge diffraction, compressed streaming, a full mixer and captions
remain open.

## Build

The ordinary headless build supports audio component authoring and clip import without an SDK, device or network download. For propagation and HRTF capture, enable the optional native backend:

```sh
python3 scripts/bootstrap_tools.py --only audio
cmake --preset runtime-headless -DPOIMA_ENABLE_AUDIO=ON
cmake --build --preset runtime-headless
ctest --preset runtime-headless
```

Use `windows-runtime` instead for the native Windows build. The SDK is pinned to 4.8.1 with the release's SHA-256 and extracted under `.cache/sdk/steam-audio-4.8.1`. `POIMA_STEAM_AUDIO_ROOT` selects that SDK directory. CMake verifies its header version. The Windows build copies `phonon.dll` beside `poima.exe`; the Linux build links its `libphonon.so`. Installation includes the selected library and Steam Audio/third-party notices. The Linux installation uses a relative runtime library path. No graphics device or .NET installation is needed for native audio capture; C# testing additionally needs the [managed integration](MANAGED_GAMEPLAY.md).

Capabilities distinguish `audio_authoring`, `wav_import`, frozen `audio_capture`, logical `sound_events`, `audio_stream_capture` and optional `audio_device_playback`. Poima 0.0.16 adds [sound events, temporal recording and player output](AUDIO_EVENTS.md); the snapshot methods on this page retain their original behavior. The optional backend uses Steam Audio's CPU scene implementation with an SSE2 ceiling. Console implementations remain unqualified.

An audio-enabled simulation can blend the spatial mix through an authored low-pass and gain as the listener enters water. The captured mix and player share that presentation path. Inspect the listener's committed depth and the blend target before judging the audible transition. [Waterline sound transition](SHALLOW_WATER.md#author-the-waterline-sound-transition)

## Import and author

`asset.audio.import {"source":"path/to/clip.wav"}` imports mono, 48,000 Hz little-endian WAV containing PCM16 or IEEE float32. Source paths resolve against the world document's directory. Other rates/channels/compression currently return an explicit error; automatic resampling, stereo beds and compressed streaming will be separate import modes. Sources are bounded to 32 MiB, with clips of 1–2,880,000 frames (60 seconds). Samples must be finite and in [-1,1].

Import writes a canonical `poima.audio.v1` package beside the world's existing asset store, identified by its SHA-256. Reimporting equivalent samples gives the same identity. `asset.audio.inspect {"asset":"<64 lowercase hex digits>"}` returns format, package bytes, frames, duration, channel count and sample rate. Loading verifies the package hash; the original WAV can be removed after import. The version-one binary contains the eight-byte `PAUDIO1\0` signature, a little-endian uint32 frame count and mono IEEE float32 samples at 48 kHz. Signed zero is canonicalized on import.

### Prepare a looping ambience clip

A recording that ends at a different sample value from where it begins can
click each time it repeats. Import it with an overlap using
`asset.audio.import {"source":"wind.wav","loop_crossfade_frames":480}`.
At 48 kHz, 480 frames span 10 ms. The importer blends the tail into the
head with a smoothstep weight and uses the first sample of the tail at the
start of the cooked clip. Repetition then joins the adjacent samples at
the start of the original tail. Choose the overlap by listening to the result,
especially if the recording contains recognizable transients or rhythms.

Use an integer from 2 through half the source frames. A clip of N frames
with F overlap frames has an N−F frame playback period at 48 kHz. In the
example the repeat period shortens by 10 ms. Set `AudioEmitter.loop` to true
and play the ambience once. The overlap is baked
into an ordinary audio asset, so playing it as a one-shot plays the same
baked samples once. Import the original without the option if you also need
the full recording as a one-shot.

`asset.audio.inspect` reports the cooked frame count and duration. Capture at
least two repeat boundaries via `runtime.audio.replay` and check the isolated
cue as well as its place in the mix. The asset hash identifies the cooked
samples. To switch an existing emitter to the baked recording, update its
asset reference and start a new play session. Saves with an active sound
require the original frozen world and cooked asset.

### Publication and recovery

Audio publication requires a regular asset-store directory. Symbolic links and
Windows reparse points, including directory junctions, are rejected. Existing
packages are checked through the same regular-file and content-hash path used
by inspection; an invalid package is reported rather than replaced.

When the final package is absent, import creates `<hash>.pending` exclusively,
flushes and closes its owned staging file, then publishes it as `<hash>.paudio`.
An occupied staging entry is an error (`-32050`), including an ordinary file,
directory, hard link or symbolic link. Import does not truncate that entry or
its target. A valid existing final package remains idempotent even if an
unrelated staging entry is present. Failure during final publication attempts
to remove only the newly created staging file.

For recovery, inspect the reported store and staging path. Remove an entry only
after establishing that it belongs to an abandoned operation, or restore the
intended ordinary store directory, then retry the import. A rejected publication
does not commit authored edits or consume undo history. These checks do not
establish protection against an external process replacing ancestor directories
during the operation, or universal power-loss durability.

The focused native checks are available through
`tests/audio_contract.py ENGINE --publication-only --evidence NEW_REPORT.json`.
Use `--scratch-root NEW_DIRECTORY` under an existing parent to retain fixtures
inside an owned test case. Native-OS link support is reported explicitly; a
skipped symbolic-link case does not qualify that platform behavior.
[Qualification](evidence/m2-authoring-diagnostics.json).

Both new components use existing `component.set`, `component.remove`, preview transactions, hierarchy queries and `entity.get`. `world.describe` schema revision **14** supplies their full parameter schemas.

```json
{
  "AudioEmitter": {
    "asset": "<imported clip SHA-256>",
    "gain": 1.0,
    "loop": true,
    "enabled": true
  },
  "AcousticMaterial": {
    "absorption": [0.1, 0.2, 0.3],
    "scattering": 0.5,
    "transmission": [0.5, 0.15, 0.03],
    "enabled": true
  }
}
```

An emitter is an omnidirectional point at its entity's world position. Object scale does not change its loudness or radius. Gain is [0,4], and `loop`/`enabled` are Booleans. At most 64 emitters may be enabled. Each observation starts every enabled clip at sample zero; `loop` repeats it through the capture duration. Disabled emitters are omitted. Shared clips load once into a bounded cache, with at most 64 MiB of audio packages per snapshot/runtime definition.

Acoustic coefficients are [0,1]. Absorption and transmission contain three low/mid/high bands; scattering is scalar. This direct-path implementation uses transmission. Absorption and scattering are authored and reported for future reflection simulation, but currently do not produce reflections.

Only geometry with an enabled `AcousticMaterial` participates. If a `BoxCollider` is present, its scaled half extents define the acoustic box. Otherwise a `StaticMesh` supplies its actual triangles, or a `MeshRenderer` supplies its unit box. Visual visibility does not disable acoustic geometry. Authored audio observations load only required acoustic meshes and audio clips; unrelated visual assets and texture overrides are not loaded. Removing/disabling the material opens its acoustic path. Source placement should avoid embedding the source within its own acoustic blocker; emitter-specific geometry exclusion is not yet implemented.

Geometry and source positions must fit the initial ±10 km coordinate envelope, and source-listener distance is limited to 10 km. The listener may be any entity with a rigid, unscaled world transform, typically the player's camera. The observation budget is 131,072 acoustic triangles and 393,216 vertices. These are initial implementation guards, not a qualified large-world envelope.

## Observe and capture

| Method | Required parameters | Optional parameters |
| --- | --- | --- |
| `world.audio.inspect` | `revision`, `listener` | None |
| `world.audio.capture` | `revision`, `listener`, `path` | `frames` (default 48,000) |
| `runtime.audio.inspect` | `session_id`, `tick`, `listener` | None |
| `runtime.audio.capture` | `session_id`, `tick`, `listener`, `path` | `frames` (default 48,000) |

Inspection returns the exact listener pose, each emitter's sampled position, clip/gain/loop settings, listener-relative direction, direct visibility, distance attenuation, three-band air absorption/transmission and propagation delay. Visibility is 1 for an unobstructed direct ray and 0 for an obstructed ray. The report includes the actual acoustic geometry, authored revision, runtime session/tick when applicable, backend identity and preparation/simulation/DSP timings. Timings are diagnostic wall-clock costs of this synchronous fixture, not an audio-callback performance claim.

Capture additionally returns the WAV path, SHA-256, peak, RMS and number of samples outside [-1,1]. Output is unclipped stereo IEEE float32 at 48 kHz, bounded to 1–480,000 frames (10 seconds), with the requested exact frame count. There is no automatic normalization or limiter to conceal excessive mix gain. It combines inverse-distance attenuation with a one-meter minimum distance, default air absorption, single-ray occlusion, frequency-dependent transmission across at most eight surfaces and the default HRTF with bilinear interpolation. Per-source delay uses the rounded sample count for distance / 343 m/s; output before that arrival is exactly silent. The finite capture window may truncate a delayed signal or filter tail.

Paths must be new files in existing directories. Relative output paths resolve from the process working directory, matching image captures. Existing files, world-service reserved files and paths within the immutable asset store are rejected. These observations create artifacts but do not advance physics, change game fields or mutate authored data. Captures have no retry receipts; use a fresh path after an uncertain response, or inspect the existing artifact.

At runtime, clips and acoustic component settings are frozen with the starting authored revision. Current transforms come from the live native runtime, including moving doors and their descendants. Each frozen audio observation builds fresh geometry from that exact state. Later authored edits affect authored observations and the next runtime, not the current runtime's settings. A timed stream can reuse its prepared Steam Audio scene while acoustic geometry, transforms, materials and the secondary-path preparation budget match. It still evaluates the current listener and source poses. An acoustic geometry change prepares a replacement scene synchronously. This cache belongs to the stream and is absent from saved game state.

Typical errors are `-32003` for a backend not built, `-32009` for stale revision/tick, `-32004` for a missing listener, `-32050` for asset import/inspection errors, `-32070` for acoustic preparation/render failures and `-32602` for invalid parameters or unsafe output destinations.

## Review stems across a moving listener transition

`runtime.audio.replay` with `meter_buses: true` reports whole-capture master
and bus levels. To compare individual cues across an approach, threshold and
settled room, keep the full mix and record each stem from a fresh replay of the
same checkpoint and route. Reuse the starting tick, listener, emitter settings
and playback timing. Keep any controls that affect the stem, including the room
gain and the motions of the listener and nearby doors.

Run [review_audio_stems.py](../scripts/review_audio_stems.py) with Python 3.11 or
later. The input manifest has a `mix` entry and a `stems` object keyed by cue
name. Each entry contains `wav` and `receipt`, where `receipt` is the original
successful `runtime.audio.replay` JSON-RPC result object. WAV paths can be
relative to the manifest. The `windows` object maps labels to half-open absolute
tick spans, for example `{"approach":[192,222],"entry":[222,261],"hall":[261,338]}`.

```sh
python3 scripts/review_audio_stems.py review-input.json > review-report.json
```

The report records the WAV hashes, aligned listener and timeline, and the
left, right and pooled stereo sample peak, RMS, dBFS RMS and over-range sample
count for each window. Digital silence has null dBFS. The residual measures
the mix minus the sum of the supplied stems, sample by sample. For a dry,
additive mix, a small residual can check that the isolated takes account for
the recorded mix. Shared reverb, bus ducking or dependencies on other voices
can change the effect of isolation. Use those residuals to investigate the
capture setup and interactions. The tool verifies byte and timeline identity
against the supplied receipts. Cue labels and replay reproducibility are the
author's responsibility.

The helper accepts native 48 kHz stereo float32 replay WAVs with up to eight
stems and 32 windows totaling at most 3,600 ticks. It reads PCM in blocks. Its
sample-level measurements are separate from perceived loudness, true peak and
device playback.

## Reproduce the sliding-door capture

The original [diagnostic probe](../examples/assets/acoustic-probe.wav) contains a quiet three-frequency tone, not borrowed game audio. [audio-room.jsonl](../examples/audio-room.jsonl) imports it, creates a source and listener, captures the closed door, moves the solid door for 120 physics ticks, then captures the open path:

```sh
./build/runtime-headless/poima world build/audio-room.world.json < examples/audio-room.jsonl
```

Run from the repository root with a fresh world and unused `build/audio-door-closed.wav` / `build/audio-door-open.wav` paths. Its import source is relative to the world file in `build/`. For Windows from PowerShell in `D:\poimaengine`:

```powershell
Get-Content examples/audio-room.jsonl | .\build\windows-runtime\poima.exe world build/audio-room.world.json
```

The request file is platform-independent. It does not open a graphics window or audio device. Listen to the generated files using an ordinary audio player; headphones are needed to assess the binaural output. No automated listening or subjective realism claim is made by the numeric tests.

## Give a room a reverberant tail

Use `component.set` in a guarded `world.transact` to add `AudioRoom` to an
entity with a Transform. For a stone hall, a starting profile is:

```json
{
  "half_extents": [5, 2.5, 9],
  "decay_seconds": 1.4,
  "high_frequency_decay_seconds": 0.65,
  "wet_gain": 0.3,
  "priority": 0
}
```

The box follows the entity's full transform, including parents. Place its
center and extents to cover where the listener should hear the tail. Room
selection uses the listener's committed position. Priority breaks overlaps
first, then the lower stable entity ID. The box faces count as inside. A
scene can have up to 64 rooms. Half extents are 0.05–4096 local metres.
The decay controls target the time for the feedback to fall by 60 dB at
DC and Nyquist. Both are 0.1–8 seconds and high-frequency decay can be
shorter than or equal to the main decay. Wet gain is 0–1. Priority is an
optional integer from 0–255 and defaults to 0.

`world.audio.inspect` and `runtime.audio.inspect` return `listener_room` when
the listener is inside a volume. The 48 kHz float capture includes the tail.
`runtime.audio.replay` reports the initial and final selection and the number
of room transitions. The same volume works in the native player when project
audio is enabled. Use `poima project configure` with a manifest hash and patch
`{"audio":true}`. Export requires the runtime's `audio_room_reverb` feature.

One eight-delay stereo network adds diffuse energy to the current spatial
mix before underwater filtering. Its first arrival follows the excitation
by at least 743 frames, about 15.5 ms. Its feedback and send use a 50 ms
time constant when the listener changes rooms. Leaving a room reduces the
send and lets the existing tail decay. `wet_gain: 0` mutes new sends. The
tail is presentation state. A new stream or save load starts with fresh
delay history and the room selected at the restored pose. A room can also
[send its tail through doors](#hear-a-room-through-its-doorway).

### Blend listener reverb at an opening

Set `listener_fade_m` on an `AudioRoom` when a path crosses the volume
near an opening. The fade width is measured in the room’s local space
from the nearest face, so it follows the room’s authored transform. Use
a width between zero and the smallest half extent. A 1 m fade is at
half strength 0.5 m inside the box and at full strength 1 m inside.

Within the fade, the winning room blends into any lower-priority rooms
under the same listener position, or into dry air if there are none.
Higher priority and equal-priority entity ID rules still identify the
selected room. Wet gain and both decay settings use a smoothstep curve.
The mixer continues to slew toward those targets on its existing 50 ms
time constant. Omit the width or set it to zero for the hard authored
box selection. Portal sends and direct acoustic paths use their
existing source membership.

Audio inspection and replay include `listener_room.listener_mix` for
a selected fade-enabled room. It reports the effective wet gain and
decay targets alongside the selected room’s authored settings. In a
replay, inspect `listener_room.initial` and `listener_room.final` for
those targets. Verify a slow walk across the opening with a continuous
cue. Compare to the same replay with wet gain at zero so the difference
isolates the room. Save and load recover the listener position and its
targets. A fresh stream reconstructs the tail from subsequent sound.

Check `audio_room_listener_fade` in capability discovery before
exporting content that declares the field. The native fixture is
`tests/audio_room_listener_fade.py`. It takes an audio-enabled CLI and
an existing `--output` directory.

The delay-dependent attenuation and orthogonal feedback follow published
FDN designs. The engine uses fixed delays and one shelf per line. The
papers evaluate FDNs with more flexible calibration, including fitted room
impulse responses and frequency-dependent attenuation.
[Modal decomposition](https://arxiv.org/abs/1901.08865)
[Room impulse fitting](https://arxiv.org/abs/2404.00082)
[Attenuation filter design](https://arxiv.org/abs/2511.20380)

`tests/audio_room_reverb.py` measures impulse decay and tests movement in and
out of a volume through a committed replay. Give it an existing output
directory and the matching `poima` binary. To check a relocated Windows game
through the SDL disk output, add `--runtime INSTALLED_RUNTIME --gpu 0`.
Use `--windows-interop` with Windows-accessible paths when running from WSL.

## Route sound through a doorway

Put an `AudioPortal` on a Transform centered on the opening. Its local XY
plane spans the doorway, with local Z pointing through it. Set
`{"half_extents":[0.45,1.05],"gain":0.9}` through `component.set` in a
guarded `world.transact`. Width and height are positive half extents in
local metres from 0.05–32, and optional `gain` is a pressure multiplier
from 0–1 with default 1. The aperture follows its full world transform.
Attach the aperture to the frame of a swinging or sliding door. Give the
moving panel a collider and `AcousticMaterial` so its committed pose can
cover the opening. Use acoustic geometry for the surrounding walls.

With the direct ray blocked and the source and listener on opposite sides
of the plane, the solver tests nine aperture samples against the same
acoustic triangles used for direct sound. Each sample needs clear legs to
both endpoints. Triangles covering the opening block a sample even when
they meet the plane itself. The shortest clear sample supplies the arrival
direction and two-leg propagation delay. Relative clear area scales the
pressure by its square root. Longer detours roll off higher frequencies
more than low frequencies. Direct transmission and early reflections
remain separate paths. The wet room mix receives the portal signal before
underwater filtering.

`world.audio.inspect` and `runtime.audio.inspect` report `portal_path` on
each source when the scene contains a portal. The path is null when no
candidate passes visibility. The selected result includes the aperture
point, visible sample count, three band gains, local direction and arrival
sample. A snapshot checks at most four eligible nearest apertures per
occluded source and 512 aperture samples total. A world may contain 32
portals, and a route must be shorter than 100 m. Above 8,192 acoustic
triangles, direct propagation continues and portal paths are skipped.
`audio_portals.budget_exceeded` reports either budget limit.

The native player mixes a selected portal into the original voice at its
delayed cursor and fades path handoffs over one 512-frame block. The arrival
delay updates when the selected sample changes or its delay drifts by more
than 32 frames. Replay and player reports count new or replacement branches
as `portal_handoffs`. Configure `{"audio":true}` in the project
manifest through `poima project configure`. Export checks the installed
runtime's `audio_portals` capability.

`tests/audio_portal.py` uses an off-axis doorway and verifies the delay,
stereo direction, remaining aperture area and the original voice across
closing and reopening. Give it an existing output directory. For native
Windows replay and export, also supply `--runtime INSTALLED_RUNTIME --gpu 0`.
From WSL, use Windows-accessible output paths and add `--windows-interop`.

### Connect several doorways

Place an `AudioPortal` at each frame. When there is no clear one-aperture
route, the solver searches paths through up to four distinct apertures.
Every leg needs visibility. Each crossing checks that the path enters
and exits on opposite sides of the plane. Walls and door panels can block
any leg. Connections follow acoustic geometry, so these paths use the
same authored components as a single doorway.

`portal_path.apertures` lists the crossings from source to listener.
Each entry reports its selected sample, world point and visible sample
count. The top-level aperture fields describe the last crossing, which
sets the binaural direction. The length and arrival delay cover every
leg. The three-band detour filter uses the total extra distance. Aperture
gains and square roots of the visible fractions multiply along the route.
Area is measured at each opening with the adjacent selected samples held
fixed. Dynamic changes share the same voice and audio handoff as a single
portal. A save restores the geometry from which the route is recalculated.

The chain search ranks up to eight candidate apertures per source by
the sum of the center distances to the source and listener. It uses the
shortest admissible sampled route it finds within 2,048 new segment checks and
256 route expansions across the
snapshot. It caches the visibility of tested legs during the query.
The 100 m route limit and 8,192-triangle limit still apply. A capped
search reports `audio_portals.budget_exceeded` and keeps the direct path.
Game-scale performance remains open.

The product of serial open-area fractions follows prior portal
occlusion research. Published propagation models also explore larger
room graphs and diffuse energy transport. [Dynamic portal occlusion](https://arxiv.org/abs/2107.11548)
[Floorplan-centric multi-room simulation](https://arxiv.org/abs/2610.22936)

`tests/audio_portal_chain.py` uses the same command line as the single-door
fixture. It closes each of four doors in an authored switchback corridor,
checks the saved route and compares the full replay against the output of a
relocated Windows game.

### Hear a room through its doorway

Set `portal_send` on the source's `AudioRoom` to a value in [0,1]. It
defaults to zero. A scene can have up to eight sending rooms. Place the
volume center where the room can reach its apertures. Membership uses
emitter position and the same priority and entity-ID tie break as the
listener volume. One room network receives the sum of the clips emitted
inside that volume, including bus, event and water-flow gains. Its
`wet_gain` and decay settings control how it rings.

The room's late tail can reach a listener outside the sending volume through
a visible aperture route from the room center. The same limits apply as for
direct portal sound. The return follows route delay, open-area pressure and
frequency losses. Its stereo blend favors the side of the last opening.
Door motion fades the return over 512 frames. The fade begins at the
committed sample boundary for the changed route, including when a render
block spans two simulation ticks. Source room membership also changes at
that boundary. The room keeps decaying while sealed, so opening a door
can reveal a tail after the original sound ends. Check
`audio_room_return_committed_samples_v1` in capability discovery for this timing.
The listener's own volume continues to supply local reverb. A save load
recalculates the route and starts fresh presentation buffers.

Inspect `sending_room` on the source and `room_returns` on the audio
observation. Each return reports its selected `portal_path` or null when
sealed or heard from within the sending room. The replay and native
player report `room_return_route_changes` when a route opens or closes.
Look for `audio_room_portal_returns` in capability discovery. The same
project audio setting and room and portal export capabilities apply.
[Committed room return timing](evidence/m2-audio-room-committed-boundary.md)

This model uses independent room decays and a one-way listener return.
Recirculation between rooms and acoustics derived from measured room
impulse responses are separate work. Recent feedback delay network
research models richer multi-slope decay in coupled volumes.
[Grouped feedback delay networks](https://arxiv.org/abs/2508.06686)

`tests/audio_room_returns.py` uses the portal fixture command line.
It emits an impulse behind a sealed door. Only the room tail is present
when the door opens. A matched capture with `portal_send: 0` isolates the
return, and a relocated save checks the doorway route.

## Verification and remaining work

`tests/audio_contract.py` runs against the actual engine. It verifies source-independent packages and corrupt-file rejection; invalid formats; atomic authoring/preview; stationary source/listener with changing door obstruction; independent frequency-domain filtering measurements; gain preservation; repeatability; multi-emitter mix linearity; disabled and imported hidden geometry; scaled source placement; live physics poses and frozen authoring; stale guards; distance delay; different elevation HRTFs; lateral cues and listener rotation; and capture path protection.

For the C# interaction case, provide `--hostfxr`, `--bridge` and `--game` paths as in the [managed guide](MANAGED_GAMEPLAY.md). The game actually receives `use`, moves the native door, and changes the observed path without either audio endpoint moving. This fixture verifies acoustic reaction to C# gameplay. Separate [event tests](AUDIO_EVENTS.md) now exercise C# play/stop commands.

[Recorded evidence](evidence/m2-native-audio.json) preserves checks and capture hashes for Linux and native Windows. The door clips and measured frequency attenuation are linked from that record. Elevation-filter differences prove different DSP output, not reliable human above/below localization. Windows/Linux output may differ at floating-point roundoff level; no cross-platform bit-exact audio guarantee is made.

Listen to the actual C#-triggered [closed-door capture](evidence/m2-audio-door-closed.wav) and [open-door capture](evidence/m2-audio-door-open.wav). These contain the test signal, not a sound-design demonstration. In the separate Windows stationary-door fixture, measured closed/open amplitude ratios were:

| Probe frequency | Closed/open amplitude |
| --- | --- |
| 200 Hz | 0.310 |
| 1,000 Hz | 0.118 |
| 6,000 Hz | 0.052 |

The high-frequency component is attenuated more strongly. Those measurements come from captured PCM after startup, independently of the backend's reported path coefficients.

The continuous event/mixer, C# event bindings and optional device adapter are described in [Audio events](AUDIO_EVENTS.md). The optional native [early reflection model](EARLY_REFLECTIONS.md) adds one specular bounce from an acoustic proxy box to frozen observations and timed streams. Worker publication, incremental acoustic updates, late reverb and around-corner propagation remain open. Source streaming, buses/ducking, device changes, priority/virtualization, environmental transitions, proximity voice, captions and console backends also remain open, along with production listening and resource qualification.
