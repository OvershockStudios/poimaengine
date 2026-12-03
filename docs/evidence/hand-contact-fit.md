# Offline fitting for four articulated hand contacts

The [headless experiment](../../tests/hand_contact_fit.py) generates one
original source hand, two target hand proportions and four independent
contact faces on a neutral handle. Each digit is a two-hinge chain with
a triangular skinned pad. The handle faces and calibrated pad normals
are planar. Native reference retargeting imports the original finger
orientations while retaining the target node positions and scales.

The fitted variant starts from those grip angles. It fixes the terminal
pad pitch to oppose the authored face and selects the proximal angle from
a fixed 0.25° grid within the two hinge bounds. The fit uses a single
centre sample per digit, a finite face interval and a 0.4 mm gap target.
It cooks the result as a rotation-only masked pose on the same rig.
Poima uses the same moving wrist clip, attachment and close, interrupted
open, regrip and final open sequence in both cases. The first-person
camera, wrist and prop transforms match at all 44 ticks of each take.

## Held contact observations

Native Windows Poima 0.0.523 measures two held-out barycentric points per
pad. Neither point participates in fitting. Each cohort has 120 held
observations. A match requires a gap of at most 3 mm, signed penetration
of at most 1 mm, and a normal within 25° of opposing the selected face.

| Geometry | Matching samples, transfer → fit | Peak gap, transfer → fit | Worst normal mismatch, transfer → fit |
| --- | ---: | ---: | ---: |
| Original proportions and handle | 120 → 120 | 0.400 → 0.400 mm | <0.001° in both |
| Longer finger segments | 0 → 120 | 11.547 → 0.486 mm | <0.001° in both |
| Shifted handle faces, two tilted 28° | 0 → 120 | 12.128 → 0.425 mm | 28.0° → <0.001° |

The original geometry's complete observed joint and pad trajectories match
between the controls. The shifted-face variant removes 7.600 mm of peak
sampled penetration. All fitted pads stay on the outward side of their
selected face from open through final release. Its largest hinge step is
9.594° per fixed tick and its largest change in signed step is 11.726° per
tick squared, compared with 6.500° and 7.944° for the orientation-only
control. The fitted result stays within the experiment's declared motion
bounds while using more of them on this variant.

## Failure and recovery controls

- The fitter rejects an out-of-reach plane, a plane whose finite face lies
  off to the side, and an inconsistent outward normal before cooking.
- Using a coincident reverse-wound triangle preserves the measured gap
  but fails the native attachment's normal alignment guard. Complete
  save bytes match before and after each rejection.
- The fitted grip passes the oriented attachment guard on the intended
  faces. Two complete cold-save comparisons per cohort verify immediate
  interrupted restore and continuation. Repeated author requests also
  cook the same asset identity.

The run retained 924 literal request/reply pairs and nine complete
save pairs across six naturally closed native processes. It used the
existing stock runtime executable and performed no rendering.

| Artifact | SHA-256 |
| --- | --- |
| Native Windows executable | `7e7ecec9569c01bc18dd9f7225880be893f665293192be8a6c953235d08e373c` |
| Fixture driver | `a239019bcea89235338b25a109f4099733235bdc10e3fe02d01f2a795b343446` |
| Complete run report | `8a4e88c6b4198dcc42f2dd0f1b682be0365d4697b5e05a9d7330e9b99939d151` |
| Independent wire and save audit | `3742c1e338c584c0c6f44dde86dad802d012c2bff58a7a9b1450a8f5c86d85f1` |

```sh
python3 tests/hand_contact_fit.py --binary /path/to/poima \
  --output /path/to/fresh-results
```

Use `--windows-interop` when invoking the Windows runtime from WSL.
The fixture measures explicitly posed and sampled surfaces. A connected
skin, curved handle contact, joint coupling, live tracking, collision
forces and player-visible motion need separate qualification.
