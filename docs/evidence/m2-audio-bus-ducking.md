<!-- SPDX-License-Identifier: Apache-2.0 -->

# Authored audio bus ducking

The Linux x86-64 audio- and simulation-enabled candidate built from
`065f045e551a645c4b297072e466413f1e3457d0` over checkpoint 0.0.514.
The native executable SHA-256 was
`b3f085e52523f0b00cd9ab19001a6b46ea1e802345b59b28be03fc2d92912c71`.
The build and replay owners exited normally.

The fixture used three independent solo replays to predict the mixed WAV.
Two muted dialogue triggers targeted the ambience bus while independent audible
dialogue and UI stems continued at their original gains. The maximum absolute
difference across 32,000 float samples was `5.3241e-8`, within the
`1e-5` fixture bound. An active replay reported both trigger voice IDs
`[4, 5]` and applied and target multipliers of `0.25`. At the end of the
full replay both multipliers were `1` and the active trigger list was empty.

| Sample frame | Reconstructed ambience multiplier |
| --- | ---: |
| 2079, first attack ends | 0.50000009 |
| 3439, overlapping second attack ends | 0.24999994 |
| 4800, second trigger releases | 0.25013019 |
| 10559, return to unity | 1.0 |

The stock opt-out WAV and 13 existing bus-meter WAV controls matched
byte for byte. The stock binary was built from the room-commit timing
candidate, before ducking was added. The existing `audio_save_native`
and `audio_contract` CTests passed. The new fixture also verified
refusal of self-ducking, missing target buses and unity attenuation.
These are headless offline PCM and authoring observations.

The first float-accumulator candidate missed the same `1e-5` bound.
Its maximum absolute PCM error was `2.47724e-5` at frame 10550,
where the expected gain was `0.998828125` and the float-accumulated gain
was `0.998930871`. An independent float-precision calculation reproduced
its PCM within `5.2067e-8`. The corrected build accumulates the envelope
in double precision and retains float PCM.

The replay evidence SHA-256 was
`9333be4dcf05373d383f67c684d3f7589084b15d8db26d3bf6b8bead3350299b`.
The gain checkpoint receipt SHA-256 was
`89bc359fdd256f658af298e07ed35c6131cdb67970741cb811d48c4ec0f39797`.

Reproduce the new native check using
`ctest --test-dir BUILD -R '^audio_bus_ducking_contract$' --output-on-failure`.
For a retained stock comparison, run `tests/audio_bus_ducking.py` on the
stock executable with `--control --output NEW_DIRECTORY`, then pass its
`evidence.json` to the candidate fixture via `--baseline`.
