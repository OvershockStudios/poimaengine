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
