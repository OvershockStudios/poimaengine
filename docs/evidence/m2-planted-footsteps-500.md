# Planted footstep audio in Poima 0.0.500

The native qualification used source checkpoint
`fb111dd3e8aec9d7dc6fca5c381da0caee9e0d05`. It exercised the committed
foot-plant cache, logical audio voices and offline PCM. The C++ runtime and
the existing NativeAOT game used the same gameplay services ABI.

## Licensed sources and authored paths

| Input | SHA-256 |
|---|---|
| Original KayKit Knight GLB | `60428e3abc09ba83e595d256e3af8c5c976b46cdae599f0802fc82b4a3445168` |
| Original KayKit CC0 notice | `ae322141814056dda0deea7540d74c41d87aee1da319977cd1bd84ee5a923629` |
| Kenney concrete take A, checked-in 48 kHz WAV | `528818942d3913cc2d03d13b5c045edacccacb0dcba971e06d42a0eea8302e49` |
| Kenney concrete take B, checked-in 48 kHz WAV | `43c74b15aae8d545ae696c626b05533aef0323fdb41d49de4786ec12ac013800` |

The source intake validates the original Oggs and their CC0 notice against
the tracked conversion manifest. Both WAVs are imported through native
audio cooking. The yard binds their emitters to the original Knight sole
nodes. The PCM test uses concrete and concrete pavers with independent
authored route histories and adds a third collision label with no route.
[Original Knight source](../CHARACTER_LIBRARY.md#original-source) ·
[Kenney audio and conversion manifest](../../examples/relay-yard/audio/manifest.json) ·
[Playable yard profile](../../examples/locomotion-yard/README.md#audition-the-knights-planted-footsteps)

A new plant can start one voice. The runtime inspects const committed
contact records, classifies the physical support, and counts active voices
only when a route is eligible to play. A rig can author up to two grounding
slots within the existing 64-foot world limit. Each foot can name eight
surface routes and an optional fallback, with at most eight distinct takes
per route. A full 64-voice pool records a suppressed acquisition and leaves
its take history alone. Effective grounding weight contributes to gain
according to the authored route. This weight describes the solver blend.
Physical sole load and audio device latency require separate measurements.
[Authoring and verification command](../FOOT_PLANTING.md#play-audio-from-a-plant-acquisition)

## Windows native and offline PCM

The audio-enabled Windows executable SHA-256 was
`3089ca15cb0b338b9a9a3cdee5a2d9bcb1dd45564c12480d4e41196cdd5364fc`.
The native fixture `93f33a4c071fbd8ec4729173f3183fa857c1f32b470e0b6cb672edcfe0bb9122`
passed nine groups and retained 63 checkpoint samples. Its default test
covers the 64-voice limit, decimal-gain restoration, rejected rewrites of
support evidence and rollback after the second tick of a batch failed.

The licensed fixture completed 129 JSON-RPC request/reply pairs and 13 WAV
captures across original and restored owners. Both owners exited normally.
Held plants on translating support, airborne intervals and acquisitions
on the unmapped pad produced zero PCM. Each audible acquisition created
two voices, one per foot. Paused readbacks and retries preserved voice IDs
and existing recording bytes. Recontact changed both selected takes, then
the pavers used their own saved selection histories. Warm and cold WAVs
matched byte for byte on each corresponding route. The complete terminal
save matched as well.

| Windows observation | SHA-256 |
|---|---|
| Recontact WAV | `0ab5e762c121f28d069c4251473f57d25ed7b4d368fd48604c5cca39e53810e1` |
| Pavers WAV | `e19088e12decffebd4fc0618032c3385ca7481640b49a57a372d087708d3123b` |
| Terminal save | `5dbbd32844de1ad28f8dfe94b8ad8121ee7926d9c56c90d4b5d63b1331642bed` |
| Raw fixture evidence | `37f0165072b57d005801fbcad8126d081cd839d7f53970686f112b2aa2bfb777` |
| Companion owner-exit evidence | `4a1d943221fe00e4e883f622385497fc9ee74e3cfeaa605652b5d7c987934576` |

### Relocated Windows export

A fresh creator project used the same original Knight and licensed takes.
The standard `project build --runtime` command produced a 65-file bundle
using the unmodified Windows runtime descriptor. The fixture moved the
bundle, hid the original project and verified the bundled executable's
identity. The bundle contained no original Knight GLB, and the bundled
`game inspect` reported `needs_planted_footsteps: true`.

The authoring owner and the two bundled `game stdio` owners closed with
exit code zero after 190 request/reply pairs and 20 offline captures. The
authored and bundled initial acquisition records, first WAV and contact
checkpoint matched exactly. The authored, bundled warm and bundled cold
continuations matched both the recontact and pavers WAVs listed above,
the acquisition records and the complete terminal save. The cold owner
loaded the contact checkpoint through the bundle's external save root.

| Relocated export evidence | SHA-256 |
|---|---|
| Installed Windows runtime descriptor | `b5e6db270cd0a12189a8e85e63564b1f085efd3150d3211fcf1705867a839fa5` |
| First WAV | `ec2393b56faad9b7d8e3905b58e700cb469856445d0490837032deb80ee67479` |
| Contact checkpoint | `ce70e3b20489ff25f22c1e6d08c71e7b68e9b6e28da8b0dd03bd209e34e111fa` |
| Terminal save | `caf7f24c8f29b56ea377f2efca9c0cfa5fd5ffca1c2495a35d3a5f40d558a321` |
| Raw report with bundle inventory | `bc414eab424aee7d9ad7fbea54c5a59dffa9d1326317dd4d212e3c81ca327fde` |

## Ubuntu native and offline PCM

The headless audio-enabled Linux executable used Clang 21.1.8 and had
SHA-256 `f3bb93c1b236f6f5926e9e370a8a46c2ae00bc3be8757277f9e818ac9d74f55c`.
Five focused suites passed, covering native planting, the acoustic scene
cache, world discovery, contact-shadow compatibility and asset references.
The default native test uses self-contained numeric samples for its
bounded PCM regression. The separate licensed fixture below uses the two
original concrete recordings.

| Licensed test window | Acquisition tick | Voices started | Peak PCM | First frame above 0.000001 |
|---|---:|---:|---:|---:|
| First concrete contact | 1 | 2 | 0.05440 | 1,177 |
| Held on translating support | Existing plant | 0 | 0 | — |
| Airborne | — | 0 | 0 | — |
| Concrete recontact with changed takes | 39 | 2 | 0.04916 | 1,177 |
| Concrete pavers with a separate route | 53 | 2 | 0.20006 | 1,174 |
| Unmapped support | 76 | 0 | 0 | — |

Each window in the table contains 9,600 stereo frames at 48 kHz. Both
historical contact locations remained fixed in the receipt while the moving
support transported the live soles. Newly acquired points matched the
independently reconstructed rigid support frame within 0.000002 m. Each
guarded retry preserved the existing file and logical voices. The warm and
cold branches produced identical observed foot histories, PCM and complete
89,048-byte terminal saves.

| Ubuntu observation | SHA-256 |
|---|---|
| First contact WAV | `0ee281c0c7bfdaa34e6d03bb4f8d91dee346fdf4930248bd5770902ab558e640` |
| Recontact WAV | `373c7ec2f6752f496b5c44b3674c9397f69e261f013297854a1c03b0bf44cbc7` |
| Pavers WAV | `1a22bec6ddb38d0ec35e0606be3fbe9ee956f04154b94b18f794eac842c11fb6` |
| Terminal save | `a42679d471313d9c4cc1370014ada2127c65224e42ff3d235efb55e9f5a8cead` |
| Raw licensed fixture evidence | `0aae9a7472df5763f0558a02be9b41c35d7059b4f4ff006217e1d071c3936230` |

### Cross-platform sample comparison

Decoding the Windows and Ubuntu float32 WAVs yielded 9,600 stereo frames per
window. At an absolute sample threshold of 0.000001, both platforms had their
first audible contact sample at frame 1,177 for concrete and frame 1,174 for
pavers (zero-based). The maximum absolute sample difference was 2.24e−8 for
both concrete windows and 1.05e−7 for pavers. Held, airborne, and unmapped
windows were exactly silent on both platforms. These comparisons measure
offline mixer output before device playback.

### Existing Locomotion Yard game

The opt-in yard used the retained 0.0.202 NativeAOT gameplay module
`d4a30c95d369ddb7e567f0d952166aee4df8d6738dfff9e950a31a920a90273e`.
After dispatch, the original game moved the courier from
`[-4, 0, 0]` to approximately `[1.57625, 0, 2.65820]` using its existing
pathfinding and locomotion. The 260-tick replay produced 208,000 stereo PCM
frames with a peak of 0.07778. The first two contact voices were retained
from standing initialization. Subsequent footsteps started at ticks 110,
134, 161, 226 and 302 during the measured route. Both licensed takes were
used. The exact request retry returned its existing receipt and the owner
exited normally after 32 calls.

The WAV SHA-256 was
`812a1ec6fb42889afc2e1963915059092f85bb58462504cbb747cf958d700555`.
The raw yard report SHA-256 was
`e42d1c148a53d9cebe56ddf5ed15a0b729d38bf75191c8524899b1fbde24eb6a`.
The intervals reflect the original clip, route and contact calibration.
This measurement covers offline sound and the existing game path.

## Simulation with audio disabled

The installed Ubuntu simulation build ran three focused suites with audio
disabled and had no Steam Audio library dependency. Its headless descriptor
correctly refused a playable export because the renderer was absent.

A separate packaging fixture advertised a renderer to exercise the audio
admission checks. A silent project exported, relocated and advanced two
native ticks without starting a voice. A project with planted footsteps
was refused when audio was disabled and again when audio was declared but
the footstep capability was missing. Both refusals left the destination
absent. This fixture exercised packaging and simulation without rendering.
The executable SHA-256 was
`f00f8934fcf5d51718783937cfe2aec94d4eebd26b20ef4cd48873c0b321c9b1`.
The qualification receipt SHA-256 was
`384022d2bf4b97e2585b6639c71bc2af2ed0e0998570cef956b02429e2b1b83b`.

## Retained fixture failures

An earlier Ubuntu development run reached a guarded save-root refusal before
capture because the test had not created its directory. The next run exposed
a fixture error when it compared a first acquisition against a later held
probe with exact floating-point equality. The final fixture creates the
ordinary save root and checks each contact against its support-local anchor
and the rigid support frame. Both original failures and their wire records
remain in the qualification archive.
