<!-- SPDX-License-Identifier: Apache-2.0 -->

# Foliage rustle authoring and cold restore in 0.0.522

The exact published Linux source was
`22460f634ef24b6a12454c557be84ce1bee5b598`. The audio- and simulation-enabled
headless executable SHA-256 was
`47e5f404a1d9fd07f69087cb7ed975cc1e54fc0d53253a6d946a40228cae5ab1`.
The foliage PCM, audio ducking, save and authoring CTests passed. The native
processes for the focused restore fixture closed normally.

The fixture used a fresh project, an imported synthetic clip, one authored
wind-bearing stem and one continuous voice routed to ambience. Both
`world.dependencies` and `project inspect` reported the foliage rustle
requirement. It wrote a save at tick 12 and loaded it in another process.
The restored tip speed was 0.450131893 m/s, the rustle multiplier was
0.400175869, the effective source gain was 0.224098489 and voice 1 resumed
at clip frame 10. At tick 29 the voice reached clip frame 47 and the rustle
multiplier reached unity.

The 13,600-frame stereo continuation and terminal archive matched the
warm process byte for byte. The continuation WAV SHA-256 was
`8f70ef9a2bb7fd0f803b476049c83872ff19f85f0065692c0de9828764ebeb62`.
The terminal archive SHA-256 was
`286affeb19cf783ae2624b768373b0b87ac7538e16fb154f5fd7f6dc4a786952`.
The aggregate receipt SHA-256 was
`2364893a25bc789cc0466d839fda83f3a997a7b6f18e1434f463c47fab2e6848`.
An earlier 0.0.514 audio-enabled Linux executable refused the same source
project with exit 4 and `Unknown field: foliage_rustle`.

The first preflight used double-precision tip displacement in the
reference. At tick 12 it predicted gain 0.400176938. The native float
draw record yielded 0.400175869, a difference of about 1.07e-6.
The final reference accounts for the committed draw record's precision
and retains the original 1e-6 bound.

Reproduce the authored route with
`python tests/audio_foliage_rustle_restore.py POIMA --output NEW_DIRECTORY`.
An optional `--previous-binary` checks the earlier source reader. The
headless test configuration omits the renderer required by the production
export gate. The fixture's detached export route requires a matching
renderer-enabled runtime supplied with `--runtime-root`.
