# Particle birth velocity qualification

The [moving spray contract](../PARTICLES.md#carry-motion-into-detached-spray)
adds motion from a rigid emitter’s committed world origin to new particles.
The particle keeps that velocity after it leaves the emitter, subject to
its usual acceleration. The source and particle observations report the
authored range, inheritance contribution, and resulting particle velocity.

## Headless qualification before the checkpoint

The earlier integration candidate `5e97149c` passed four native Ubuntu
contract tests. The analytic project moved its emitter at 6 m/s and checked
inheritance factors of 0, 0.5, and 1. It reversed the source to confirm that
earlier births kept their original velocity, then reset and removed an
emitter to check detached draining. A CoreCLR gameplay snap changed a source’s
holder within a tick and imparted zero velocity on the transfer. The new
holder’s motion contributed on the following tick. A fresh process matched
the uninterrupted observations and final save bytes.

The native particle test checked the inclusive 4 m displacement bound and
zero contribution beyond it. A separate comparison with the earlier 0.0.500
binary matched 32 complete particle inspection or error replies and six
particle save extension payloads when the feature was omitted.

The headless export guard refused packages whose runtime descriptor lacked
particle velocity inheritance, including when the only opted-in emitter
was in a template. A world that omitted the field reached ordinary runtime
payload validation with an older descriptor.

## Exact Windows 0.0.502

The installed Windows x64 candidate from `aa0224ef` passed native
authoring, export refusal, and a CoreCLR gameplay attachment transfer.
The same installed executable exported a 58-file bundle. After relocation
and hiding the authoring project, its bundled game service matched the
analytic forward and reverse velocities. It preserved the first cohort's
velocity when the emitter reversed. A fresh game process reproduced the
checkpoint observation and terminal archive bytes. The installed and
bundled runtime descriptors matched exactly, and both source and bundle
inventories stayed byte-identical across verification.

All six native hosts exited normally after 90 direct RPCs. The check ran
headlessly and includes no rendered or presented-frame observations.

| Artifact | SHA-256 |
| --- | --- |
| Windows CLI | `124163f0198707e9320b15f5736a24249442ac1d4bb6bbb89749e9eae25cbcaa` |
| Installed and bundled runtime descriptor | `2dc2cede7f8a73b0e86062a22634324987115731401e87b56f3b3c1f08369243` |
| Relocated game manifest | `1ef449fbaaee6ddf610db283918eb582568d20c01a8e13d913aec2694ecba857` |
| Standalone checkpoint archive | `709f60d25c1fd38be00a193e8c1c8f89c2864e71ec7aa709f553f07096da01c7` |
| Standalone final and cold-replayed archives | `facb089185421cf1cb9fa41dc0b57b9c50e5635faebc8069b4164233d2d717ef` |
| Qualification report | `c8a790dde260444deb7ce340dbe25662b74bdfcf966ce4fc46d663d69743bfc1` |

## Installed runtime reproduction

Run the authoring and standalone checks with the same installed 0.0.502
executable. The optional standalone branch exports the authored project,
moves the export, hides the authoring project, and exercises the bundled
game service. It checks both motion directions, exact cold continuation,
and stable source and bundle inventories.

```sh
python3 tests/particle_birth_velocity.py /path/to/runtime/bin/poima.exe \
    --runtime-root /path/to/runtime --output /path/to/new-evidence
```

From WSL, add `--windows-interop` and use a Windows-visible output directory.
The standalone test uses the native headless service. A separate rendered
qualification can compare the detached particle positions from a fixed
camera during motion, reversal, and a transfer. It needs its own GPU
adapter, capture and frame evidence.

## Held-camera authored rendering

A separate Windows 0.0.502 authoring-session capture used the same moving
spray fixture with three sources arranged side by side and colored red,
green, and blue for factors 0, 0.5, and 1 respectively. The held camera
remained at `[0, 5.35, 8]`. The source moved at 6 m/s, reversed after tick
10, and the native renderer captured ticks 8, 10, 12, 18, and 20. The
screen-space streaks are arrangements of individual sprites born on
successive ticks, not motion blur or a display of each particle's velocity.
After reversal, new births form a second cohort while the earlier cohort
continues. At these five ticks, each observed position matched an independent
birth-and-displacement calculation within 0.0001 m. Color-mask horizontal
pixel centroids differed from analytic projections by 0.08–3.22 pixels;
overlapping sprites affect the pixel-weighted centroid. These are captured
frames from the authored project, not a standalone export, presented-frame
or normal-speed playback qualification.

The run used the CLI and descriptor hashes above, and produced an authored
`world.json` SHA-256 of
`5a093dc6f7388dd42a961b1f869e04b6bc2b09d5785a43599ca8e8bd9e078186`.
The original run's private capture harness SHA-256 was
`bd800094f7c5c1f1a3626461d10330477652981e60584c6e4e3dac0309dd2be6`;
the fixture script SHA-256 was
`ed8cc27a3e87200e9f529f9af27e4bc436ae5ffbd0e5625359bda7349de68e2b`.
The original report SHA-256 was
`208b132c0915ae11509bc90cabe6510d7e93ecba3a615ff50bb5bfb16b0b97b8`.
The five native BMP SHA-256 hashes, in tick order, were:

```text
008  516a38b322ff0451eab41fb5f9ce184bcaab0b8f2f6f0b1c6ec5a12cdb8a1121
010  229a9821bef0a86588e7a6386a75c8810be7e56878723a468ad33515fbc25731
012  1e0257da1a160aed4e952d3d4049858aa360b9874e841fa071b7e315de9aa6c3
018  a45fffdf6e66d58d6fba917dce4f2df91f4496acfd79ecbfb0a3a5ba242fe8a7
020  aec7544fbde2c03258788ca43e53eb16911706432b496c02abe60a9ba228bb9c
```

The native owner closed normally. To reproduce the separate authored capture,
using a Windows-visible new output directory and a Vulkan adapter index:

```sh
python3 tests/particle_birth_velocity_capture.py /path/to/runtime/bin/poima.exe \
    --output /path/to/new-render-evidence --gpu 0 --windows-interop
```

The reproduction script adapts the original harness to accept paths and an
adapter index; output hashes can differ across runs and hardware. It retains
the native requests, responses, images, analytic positions,
projected centroids, and measured color-mask centroids. The earlier standalone
qualification above remains a separate headless result.

### Reproduction checks

The published verifier now requires a complete set of particle ages for
each color at every capture tick and checks the observed world position
and velocity against the ballistic fixture to within 0.0001 m and
0.0001 m/s per axis. It also checks the full held camera transform.
For each color, the measured two-dimensional pixel centroid must be
within 5 pixels of the projected centroid. Every projected particle center
must be within 1 pixel of its color mask on both axes, and every pixel in
the mask must be within the projected half-width of a sprite plus 1 pixel
of a projected center on both axes. The centroid tolerance allows for
overlapping sprites to change the pixel weighting.

The verification replay on the same 0.0.502 Windows executable and AMD
Radeon Graphics adapter reproduced all five BMP hashes above. The native
session exited normally with no NVRHI errors. Across the 15 masks the
maximum centroid error was 2.96 pixels, the maximum center coverage error
was 0.50 pixels, and the maximum mask distance from a projected center was
3.60 pixels on either axis. The final particle velocity assertions also
passed against the saved responses from that run. The capture report
SHA-256 was
`1d0bb7d5916e68462cb69837ee7c146f939340f49d359dcb60ed4f3116d099b0`.

The pixel verifier rejected 20 altered copies of the captured frames.
For each tick it rejected a red/blue channel swap, removal of green, an
8-pixel horizontal translation, and an 8-pixel vertical translation.
