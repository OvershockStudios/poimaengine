# Particle contact marks — native simulation evidence

The candidate is `21a31530b235c322b153a2f7af087e706047f585` on the
0.0.505 source line. It adds optional `ParticleEmitter.impact_mark` to the
existing swept contact. The source owns the trigger, the incoming particle
owns its contact identity, and the rigid receiver owns the placed mark in
its local frame. This candidate did not change the version. See
[particle authoring](../PARTICLES.md#place-a-timed-mark-from-the-same-impact).

## Ubuntu headless qualification

- The exact candidate installed an ELF with SHA-256
  `ea6a3061e3787d0fba7d1697e484c983ba965a911e55f99458afbbaa8e2210d0`.
  The build and installed executables match. The authentic descriptor
  SHA-256 is `0301ab2cc44feb389d98a71342dcc564547d966c7fddb124e4ad1f634e8c79aa`.
  It declares simulation, particle collisions, surface marks and particle
  impact marks with renderer and audio disabled.
- The seven adjacent CTests passed, including the new fixture, existing
  particle and surface mark tests, birth velocity, authoring identity,
  native world schema and project packaging. The native JUnit report
  SHA-256 is `52930e8262c7be3651833ea2d4df7c6fe9069b77f76328887f442221b25d0ff2`.
- The authored native fixture runs as `particle_impact_marks_contract`
  with simulation enabled. To include detached package checks on an
  installed renderer runtime, run
  `python3 tests/particle_impact_marks.py <poima> --output <evidence> --runtime-root <installed-runtime>`.
  For this Ubuntu headless package witness, an isolated copy of the
  descriptor declared renderer support to exercise packaging. Both package
  owners executed the same native ELF. The authentic headless descriptor
  refused standalone packaging. The missing impact-mark feature and
  impossible descriptors lacking either dependency all failed before
  publishing output. This exercise covers stdio simulation and packaging.
- Four stdio owners closed naturally with exit 0. The package ran after
  hiding the authoring project, retained its 33 immutable files, and
  continued from the same save in a fresh owner. Source and relocated
  saves at tick 2 had identical SHA-256
  `21b23c121bd52042e8b4d4259773c25f4c5657e4c4b0c21e01e05007658407b8`.
  Source, warm restore, relocated and fresh restore matched the fixture's
  inspected particle and mark continuation through tick 9. Cold restore
  cleared transient hit receipts and retained the existing mark and
  deadline.

## Authored observations

- The first ember swept into the top of a kinematic box on tick 2.
  The same hit retired particle `1`, produced an age-zero burst particle
  at the hit point, and allocated mark `1` at receiver-local
  `[0, 0.5, 0]`. The guarded retry returned the existing receipt. Moving
  the box preserved the local anchor. The mark expired before placement
  on tick 8. An explicit ray hitting the wrong receiver failed after
  particle contact staging, restoring the prior committed tick,
  particle state and marks before the valid retry.
- Twenty simultaneous contacts and one higher-priority caller command
  produced three placed, twelve capacity-skipped and five command-budget
  skipped contact outcomes. The first particle held mark `2` and the
  caller held permanent mark `1`. The next tick recycled exactly three
  older timed marks while preserving `1`. An incompatible collider-only
  receiver skipped all twenty contact marks while still offering twenty
  independent burst requests.
- The named `soil` style resolved the original cooked terrain contact on
  triangle `3` to a local mark with upward normal. Another source's
  named null override suppressed its soil mark. Unconfigured emitters
  omitted the new observation throughout. A bounded first receipt and
  five outcome counters tracked each opted-in source's last committed
  step. The existing mark capacity and save representation serve both
  explicit and contact-driven placements.

## Evidence identities

The Ubuntu owner directory is
`~/.cache/poima-dev-builds/particle-impact-mark.qGd75AgC`.
The final fixture evidence is
`final-witness/particle-contact-h2vyc6v0/evidence.json`,
SHA-256 `b99cd23be5c152d50c16b3f9681f03d6e906d7e6fe0324d7ce1b116b734f9601`.
The separate refusal evidence is `refusal-witness/packaging-evidence.json`,
SHA-256 `d8a6e7d60d521e6840cf0007e58c64a9f4bbe160fc9ac3dd1ee458aeacfff822`.

Initial and corrective run directories remain under the same owner
directory. The first native fixture exposed an integer ID in the new
receipt where existing mark inspection uses decimal string IDs. The
candidate now uses the existing wire representation. Two subsequent
development probes exposed fixture observation paging mistakes before
the documented 64-row page covered the dense cohort. The final detached
fixture completed successfully. Its outer refusal wrapper initially read
stderr for a CLI JSON diagnostic written to stdout. The separate refusal
witness read that structured response and matched the expected errors.

The tests above cover the direct caller-ray rollback after the contact
stage. They do not exercise a later managed callback failure or
qualify Vulkan output, performance or presentation.
