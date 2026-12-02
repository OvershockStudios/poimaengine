# Particle impact marks on Windows 0.0.507

The [paired render fixture](../../tests/particle_impact_mark_capture.py) moves
an emitter into position on its birth tick. On tick 2 the particle hits a
steel receiver and the native contact receipt identifies the placed mark.
The receiver then translates 1.37 m and rolls 90°. The mark preserves its
receiver-local anchor and rotates with the surface. It expires on tick 10.
The unmarked control uses the same emitter, motions, camera and lighting.

| Tick | Both Windows adapters |
| --- | --- |
| 2, impact | 292 pixels differ by at least 24 RGB levels. The difference footprint spans 29 × 11 pixels. |
| 7, after translation and roll | 288 pixels differ by at least 24 RGB levels. The footprint spans 11 × 29 pixels. |
| 10, expired | Every pixel in the 480 × 320 frame equals its unmarked control. |

At both live stages the difference centroid is within 0.15 pixels of the
projected contact point. Simulated birth, movement and collision observations
match between the two conditions at every tick, apart from the opted-in mark
field. Each adapter returned six captures with two presented frames per
capture and zero NVRHI errors. Both native owners closed with exit 0.

The upper rows show the enabled mark. The lower rows show the unmarked
control. From left to right the columns show impact, the carried mark and
expiry. Each panel is a 232 × 112 crop of the original frame at native scale.
The RGB bytes in every panel were compared with its original BMP crop.

**AMD Radeon Graphics**

![Impact mark follows a translated and rotated receiver on AMD, then vanishes on expiry](particle-impact-mark-amd-507.png)

**NVIDIA GeForce RTX 4070 Laptop GPU**

![Impact mark follows a translated and rotated receiver on NVIDIA, then vanishes on expiry](particle-impact-mark-nvidia-507.png)

To rerun from WSL with an installed Windows runtime and the fixture checkout:

```bash
python3 tests/particle_impact_mark_capture.py <poima.exe> --windows-interop --output <evidence> --gpu 0
python3 tests/particle_impact_mark_capture.py <poima.exe> --windows-interop --output <evidence> --gpu 1
```

The Windows x86-64 executable was built from
`5d0eb9c59b2ca2be89e230706b564c5984b5f9c3`. Its SHA-256 was
`881a528f4f9d923f6029dbeeee6c79cf308ed20dff95f82ab277d1478007b387`.
The AMD evidence JSON SHA-256 was
`ec29978db26a5e59c74b2aae07fd5175965241434d3280a12ea6ec7b7dc31495`.
The NVIDIA evidence JSON SHA-256 was
`70006529f866e85580c73b50c49c4bd657bc6e94934b28b16dfcc07be8be3937`.
The [headless qualification](m2-particle-impact-marks-507.md) covers
saved-state and packaged continuation separately.
