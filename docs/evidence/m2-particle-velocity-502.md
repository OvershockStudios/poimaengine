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
