# Beacon pulse

The [recipe](beacon-pulse.json) starts with a warm flash on the moving
beacon, sheds a group of green flares, and leaves a drifting blue mist.
The flash stays attached. The two other layers move in world space after
their birth. The mist begins with zero opacity and becomes visible as the
flash expires.

Follow the [layered effects authoring guide](../../packages/vfx/README.md) to
place this effect in another project. Bind `pulse-beacon` in a named input
profile to play it interactively.

The [native fixture](../../tests/layered_vfx_author.py) builds a minimal
project from the recipe. It cooks a deterministic procedural soft disc,
places the effect on a kinematic cart, and publishes a spawnable template.
Use a new evidence path:

```sh
python3 tests/layered_vfx_author.py "$poima" --output "$evidence"
```

From WSL, add `--windows-interop` and select a Windows-visible evidence path.
For Windows Vulkan proof, add `--gpu 0 --gpu-lock "$shared_gpu_lock"`.
The fixture checks six ticks from held input through the final expiration,
the positions and presentation of each cohort, a template spawn, and exact
archive continuation in a fresh process. The optional capture checks the
colored layers at their projected positions and compares the resumed image.

See the [native qualification evidence](../../docs/evidence/m2-layered-vfx-author.md)
for the captured layer counts and warm/cold comparisons.

## Spillway landing spray

The [flow recipe](spillway-spray.json) adds a short layer of water breakup
and a softer layer of mist below the sheet. Both layers spawn in the
landing source's local frame and continue moving in world space after
birth. Each uses its own rate, velocity range, and size and opacity curves.

Use the [same preview and apply workflow](../../packages/vfx/README.md#bind-spray-layers-to-water-flow)
with `--port` and the existing landing source as `--parent`. Bind a cooked
soft-disc image. In a held view, compare the landing while flowing, after
the gate is sealed and the mist expires, and after reopening.

See the [flow and matched-camera qualification](../../docs/evidence/m2-spillway-layer-recipe.md)
for the observed gate stages and the spray refinement.
