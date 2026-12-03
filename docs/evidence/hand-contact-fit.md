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

## Imported planar grip command

The [standalone authoring command](../../examples/hand-grip/README.md#fit-an-imported-planar-grip)
was exercised through two separate world and recipe inputs. Each used
native-imported GLB geometry and published a stock masked clip. One
receiving rig changes the length of its proximal segments. The other
uses independently shifted and tilted prop faces, plus a translated and
11°-rotated prop mount. Neither caller supplies precomputed joint angles
or sampled contact positions. The command reads them from cooked
topology, skin bindings and rest geometry.

| CLI input | Largest fitted native holdout gap |
| --- | ---: |
| Longer digits | 0.48632 mm |
| Tilted and offset prop | 0.42541 mm |

All 16 held-out playback samples pass the distance and facing limits.
The largest observed signed gap difference from the tool's prediction
is below 0.000003 mm. Repeating each CLI call returns the same asset and
complete result. Every input has four verified refusals covering a pad
on the wrong distal node, opposite winding in one patch, unreachable
mount and disconnected chain. Failed recipes make no authoring request
and leave the cooked package inventory unchanged. All calls preserve
authored world bytes.

Windows Poima 0.0.523 handled 318 standalone native CLI request/reply
pairs across 12 invocations and 16 direct calls for import and playback.
The proof uses original procedural imported assets and retains the exact
requests, replies, JSON recipes and output. It establishes the authored
planar contract. Anatomical hands, live fitting and renderer quality
remain separate qualification scopes.

```sh
python3 tests/hand_grip_planar_cli.py --binary /path/to/poima \
  --output /path/to/fresh-results
```

| CLI proof artifact | SHA-256 |
| --- | --- |
| Tool source | `93e00de98274b2da77bf480868eb93475baae59bbd55eaf2188c8a95d883fe81` |
| Complete comparison | `9e9bdc492366a7386f94f2b8a465b4fafed88253806901abde8dbd917701e66b` |
| Independent wire audit | `2c2370a5b3d2e552151a49a133cef84667286a3b4168f7ca5ccaabd492d64056` |

## Shared pad weights

The [opt-in shared-pad recipe](../../examples/hand-grip/README.md#fit-pads-with-shared-hinge-weights)
was exercised on an original imported four-digit fixture. Each pad uses
different nonzero weights at its vertices across the proximal and distal
hinges. Neutral planar prop faces are calibrated from an independent
native-skinned witness pose whose angles fall between the search-grid
steps. The fitted CLI only receives the cooked assets, selected faces,
rig calibration and limits.

| Committed held-pose measure | Uncorrected donor angles | Shared-weight fit |
| --- | ---: | ---: |
| Independent checks within contact limits | 4 of 8 | 8 of 8 |
| Largest independent gap | 7.972 mm | 0.416 mm |
| Largest gap across the fitter's check points | 9.262 mm | 0.418 mm |
| Largest error from opposed pad normals | 23.892° | 0.501° |

The eight independent barycentric points are different from the fitter's
centre and two qualification points per pad. The fitted pose's signed
gap and normal predictions also agree with native skinning at the
qualification points. Camera, wrist and prop transforms are identical
across the five closing samples. The fitter's checks stay within the
1 mm sampled penetration bound throughout that take.

Windows Poima 0.0.523 handled 170 paired requests across seven
standalone CLI invocations and 43 direct native requests for import,
reference calibration and playback. Two successful CLI calls returned
identical results. Five refusal cases publish no asset and leave the
world bytes intact. They exercise default distal-only admission, a
third-joint influence, mismatched bind transforms, an unsupported
mode and an unreachable mount. Both earlier distal-only caller
cohorts were rerun and their accepted output and refusal diagnostics
matched the retained records byte for byte.

```sh
python3 tests/hand_grip_shared_pad_cli.py --binary /path/to/poima \
  --output /path/to/fresh-results
```

| Artifact | SHA-256 |
| --- | --- |
| Shared-pad fixture | `2d42a32b11af271e1d52347f434956601d65b1628f613dd86b26a15602f16821` |
| Authoring command | `1b83f7a5fabc0e64e9c1e77f147545f98915a16e68717985bf807041ac25a810` |
| Native comparison | `b4d09dddf3a9c0d5d8a9e63b860f4858d4b7d69a071a6179d31498f7b8b607b5` |
| CLI wire audit | `b67d573388063aa2bd6386f21b75345e81efa8c4809874c4a9ea25480fee93db` |

## Moving-goal handoff

The [animated handoff check](../../tests/animated_grip_handoff.py)
adds a two-bone arm to the original shared-weight pad fixture. The
standalone planar authoring command cooks a calibrated closed pose and
12-tick opening track in one request. A preflight with opening angles
outside their hinge interval refuses before clip publication. An agent
can reuse the returned action layer, item grip frame and duration with
the same native IK and item operations.

The stationary player camera observes 43 fixed ticks. The prop
translates and rotates on a prescribed kinematic mount while the arm
approaches. A guarded pickup at tick 4 fails before the interrupted
reach recedes. The second reach closes at tick 20, attaches the prop
without repositioning it, and rotates the held wrist by 21° through
tick 30. The same-tick release keeps the prop at its committed matrix
and hands it to a dynamic proxy. Fingers open over the next 12 ticks.

| Windows Poima 0.0.523 measurement | Value |
| --- | ---: |
| Peak held pad gap, eight selected skin probes | 0.419 mm |
| Peak camera-relative wrist step | 18.47 mm and 6.24° |
| Maximum prop matrix-component change at attachment | 1.12 × 10⁻¹⁶ |
| Maximum prop matrix-component change at release | 1.12 × 10⁻¹⁶ |
| Released proxy angular velocity about Z | 2.199 rad/s |

The player camera matrices are identical throughout. The released
proxy inherits the measured linear and angular velocities. A new
process resumes from the interrupted reach with identical sampled
motion. Four complete archive comparisons verify rejection
preservation, cold restore, release and final state. The comparison
covers 284 direct native RPC pairs and 62 CLI request/reply pairs.
The earlier distal-only and shared-weight static command checks also
pass.

```sh
python3 tests/animated_grip_handoff.py --binary /path/to/poima \
  --output /path/to/fresh-results
```

The procedural fixture verifies committed motion, skin samples and
attachment ownership. The optional `--gpu` path requests player-camera
frames and same-tick images at both handoff boundaries. Rendered
appearance, anatomical motion and an unpredicted physical prop remain
separate qualification scopes.

| Motion proof artifact | SHA-256 |
| --- | --- |
| Native Windows executable | `7e7ecec9569c01bc18dd9f7225880be893f665293192be8a6c953235d08e373c` |
| Complete CPU comparison | `58a2d46b9ff661474abbdb0dd1aa458ac2dfe15bef2067c42792f9491542139c` |
| Independent wire and save audit | `3ea47ac57294cea131607fa2fa2c6629c79af57a434d80245a1b0e809d20e646` |

## Pickup and return using an authored socket

The stock Windows 0.0.523 run used the distributable procedural rig and handle
to verify the [authored socket pickup](../../examples/hand-grip/README.md#pick-up-a-placed-prop-with-an-authored-clip).
The phase seeks drove an authored shoulder clip and the fitted finger track.
The item stayed at full scale. An early guard refusal preserved the full save.
The scripted interruption returned the hand to the open idle before retry.

| Native observation | Result |
| --- | --- |
| Pickup tick and new structure revision | 22 and 1 |
| Return tick and new structure revision | 46 and 2 |
| Maximum world-matrix component change at either transfer | 0 |
| Vertical lift from the authored rest | 13.50 mm |
| Maximum held distance for the eight selected pad probes | 0.419 mm |

The proof checked 1,222 direct request/reply pairs and five full save archive
comparisons, including continuation from independent interrupted and held
restores. A separate 243-pair CLI replay matched all 60 event identities,
item matrices and committed tick and structure guards. These runs did not
render a frame.

## Standalone authored Pickup Station

The exported [Pickup Station](../../examples/authored-pickup/README.md)
runs the action in Windows Native AOT gameplay on the stock 0.0.523
runtime. The configured E, Q, F5, and F9 control positions were evaluated
through the native input profile. The exported-game service supplied
semantic Use, Cancel, Save and Load to the compiled game.

| Committed result | Observation |
| --- | --- |
| Use after a canceled reach | Pickup at tick 21 and structure revision 1 |
| Use after a canceled lower | Placed at tick 52 and structure revision 2 |
| End of interaction | Ready at tick 65, one pickup, one placement, two cancels |
| Item pose and scale | Matches the authored rest at both transfer boundaries, unit scale throughout |
| Save and recovery | Reach, pickup outcome and placement outcome each restored in a fresh process and continued byte for byte |
| Compiled save and load | F5 saved the in-progress state and F9 restored the same state |
| Export integrity | All 68 bundled files retained their hashes |

The eight sampled pad probes ran through recoverable keep-world transfers.
A zero-distance limit produced a surface miss and empty-handed return.
Separate authoring-session controls verified dormant zero initialization and
diagnosed missing rest and invalid clip timing when Use was pressed.
The check retained 1,273 native request/reply pairs. It did not create
render captures or exercise physical keys in a player window.

### Soften the station's authored wrist reversals

The original linear clip reverses the wrist from +1.750° to −2.083°
per tick at pickup and reverses the signs on put-down. Baking two-tick
ramps with the same 12-tick spans reduced that join to 1.150°/tick,
but made both exercised cancels more abrupt. The fixture exposes that
control with `--arm-timing eased-original-duration`. The station uses two
15-tick spans with the same marker poses. This adds 50 ms per span at
60 Hz, or 100 ms from initiating the reach to completing the lift.

| Windows 0.0.523 standalone, committed wrist observation | Linear | Same-duration ramps | Longer ramps |
| --- | ---: | ---: | ---: |
| Angular velocity change at pickup or place (degrees/tick) | 3.833 | 1.150 | 0.885 |
| Angular velocity change when canceling the reach (degrees/tick) | 3.500 | 4.200 | 3.231 |
| Angular velocity change when canceling the lower (degrees/tick) | 4.167 | 5.000 | 3.846 |
| Peak angular travel (degrees/tick) | 2.083 | 2.500 | 1.923 |
| Peak wrist translation (mm/tick) | 7.672 | 9.206 | 7.082 |

All three runs use the same compiled module. The longer ramps preserve
the pickup and place marker matrices and pass the complete Use, Cancel,
F5/F9, cold-restore, and immutable bundle checks. The comparison represents
committed motion on the procedural one-axis arm.

### Solid display pads for the pickup station

The Windows 0.0.523 Native AOT replay compared the original face display
and four 18 mm amber pads with the same 15+15 tick arm configuration.
All 77 committed observations matched, including pickup at tick 24 and
placement at tick 61. Cold restore at the reach, pickup, and placement
boundaries and in-game F5/F9 passed with the solid pads. The verifier
projected the rendered boxes' outward faces along the eight native patch
normals at pickup, hold, and placement. Each of the 24 offsets measured
−0.500 mm relative to the original sampled surface. These are display
transforms and sparse surface probes.

The AMD Vulkan replay captured 20 pairs at 480×270 with matching
committed camera matrices. Both output variants kept all 28,400 pixels
in the 20-pixel viewport border exactly equal per frame. A maximum
channel delta threshold of 12 identified 666 changed pixels at pickup
and place within a 66×39 px rectangle, and 622 during hold within a
70×18 px rectangle. On those changed pixels, median distance from the
border background increased from 0 to 56.6 luma code values at transfer
and from 0 to 58.7 at hold. This measures matched image differences.
In the selected player-view stills, the amber pads are distinguishable
from the blue hand in both held and placed poses.
The hand and handle still overlap at the release tick. Separation becomes
visible later in the return, so these stills alone cannot identify when
the ownership transfer happened.
