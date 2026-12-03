# Flow-driven spray recipe qualification

The [spillway spray recipe](../../examples/vfx/README.md#spillway-landing-spray)
composes breakup droplets and softer mist under one rigid landing source.
Both layers spawn in source-local axes, then travel in world space. The
layers sample one committed water port and retain separate birth rates,
fractional phases, and sprite envelopes.

The author command previewed and applied the layers in an isolated copy
of a retained architectural spillway. The comparison used the original
sheet, spray source, flow-driven sound, and camera on the same Windows
0.0.444 executable. An authored gate switch controlled the real overflow
port in both copies. Across five selected ticks the complete water
observations, selected audio source, and original spray source matched
between control and variant. The original spray reported one capacity
drop after reopening in both copies. The new layers reported zero drops.

| Stage | Port flow (m³/s) | Live breakup | Live mist |
| --- | ---: | ---: | ---: |
| Open | 0.1120 | 86 | 114 |
| Just sealed | 0 | 83 | 112 |
| Drained | 0 | 0 | 0 |
| First resumed tick | 0.1658 | 5 | 3 |
| Reopened | 0.1443 | 114 | 144 |

Both fractional phases survived closure. On the first reopened tick the
observed transfer funded five breakup particles and three mist particles.
The mist hit its authored per-tick cap and retained the previous phase.
The native input evaluator also confirmed the review profile's press,
hold, release, and second press.

The first NVIDIA pass produced a broad, creamy mist band. The refined
recipe reduced mist size and opacity and softened the breakup opacity.
Inspection of the refined stills showed the stone contour through the
mist with small droplet highlights near the landing. The six initial
960 × 540 same-camera stills and the three refined stills used the RTX
4070 Laptop GPU, one sample, and no NVRHI errors. All three capture
owners closed normally.

At the 4-code RGB difference threshold, the refined recipe changed
8,774 pixels while open and 10,022 after reopening. Every changed pixel
at that threshold was inside the projected spray envelope. The drained
control and both variants produced the same BMP bytes. The renderer
reported one flowing sheet while open and reopened. These observations
cover held-camera stills.

The flow author now resolves the water asset through native dependency
inspection and checks its digest and authored port membership before a
preview or apply. The bound-port preview passed. Missing-port preview
and apply were refused with the exact world bytes preserved. Retrying the
original apply produced its native receipt. Offline plans declare their
unverified binding for staged authoring.

The retained scene had no rain catchment. A project with a
[precipitation catchment](../SHALLOW_WATER.md#collect-precipitation) can
feed a connected water system, and spray follows the resulting port
discharge. The particle layers use authored acceleration. Shared live
weather wind and birth velocity inheritance for flow-driven particles
remain unavailable.

| Artifact | SHA-256 |
| --- | --- |
| Windows CLI | `de7169310d4122456fab2727f5439fb968666049d83f596eeaf9cd96061b6697` |
| Refined recipe | `388b52a5ca1e20db8cdb06adf747c143c3d835860477b0b1a9c420abb9916514` |
| Author command | `803555425f34d19c297f9e05cc28f60572b89ce1dc9e2261110f81ece978d91a` |
| First capture report with controls | `52ef55898d276ef8a8d7803396451d71a074498497cefbec88560f58c931e44f` |
| Refined capture report | `617e80e2d70b979e9749114b619a45591e55e973a9f5ca5f8709c2100f094f14` |
| Drained BMP | `afa19ff2cd715a5d080eb9e8f11147e856a79e44063ae082d698874d566698b7` |
