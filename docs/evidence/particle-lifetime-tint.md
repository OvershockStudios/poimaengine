# Particle lifetime tint qualification

Windows 0.0.638 ran the particle sprite fixture headlessly and in a
relocated export on the deferred Vulkan path of an NVIDIA RTX 4070
Laptop GPU. The engine source was `df0d049f3e3d2851aba1f96e7309da1d0c452f41`.
The fixture used `6269e32484d21c711b6816881642976be0db070c`, whose
test-only change places one tinted sprite in local simulation space
and keeps the other in world space. The installed executable SHA-256
was `6d12be3938a245b62815734352127d6d3184d0dcf4fc6dba541586a127102c9b`.

A native leaf test exercised the production sampler with a nonwhite
birth color. It checked birth, interpolation, transparent and last-live
values, and refused a channel above one. The Windows authoring fixture
refused malformed knots and ribbon tint without changing the authored
world. Removing the tint capability from the runtime descriptor
refused a tint-dependent export before producing a package.

## Observed color and recovery

These exact linear HDR center pixels came from the relocated game,
which had one cooked atlas and ran with its source project moved away.
The gray backdrop was [0.25, 0.25, 0.25]. At each sampled point the
raw and resolved HDR values agreed with the expected texture, tint
and alpha composition. The displayed BMP channels were within one
8-bit value of their expected colors.

| Particle age in ticks | World-space sprite | Local-space sprite |
| --- | --- | --- |
| 0 | [0.1875, 0.4375, 0.25] | [0.625, 0.125, 0.125] |
| 3 | [0.140625, 0.140625, 0.5234375] | [0.21875, 0.296875, 0.2734375] |
| 4 | [0.375, 0.375, 0.125] | [0.25, 0.25, 0.25] |
| 5 | [0.25, 0.25, 0.25] | [0.21875, 0.265625, 0.2734375] |
| 6 | [0.15625, 0.25, 0.296875] | [0.1875, 0.25, 0.28125] |

The local sprite reaches zero opacity at age 4. The world sprite
reaches zero size at age 5. The low scripted coverage over gray
subdues the local sprite's later blue-green change. The small atlas
cards also change texture frame, so the capture checks the combined
material path. Views of the effect at different exposures and a
rendered tint-only A/B are outside this fixture's coverage.

The untinted headless control on the same executable had exact
particle observations across ten original and six restored ages
after removing the two opted-in RGB results from the comparison.
The static sprite and opaque particle matched with their full
observation fields intact. In the relocated capture, the static
sprite remained red at its fixed probe and the opaque blue probe
remained blue at all captured live ages.

A fresh relocated owner restored the age-3 save. Six selected
observation states matched after remapping the session ID, and the
continuation save archive matched byte for byte. Three restored BMPs
and their probes matched the originals at ages 3, 4 and 6. A separate
headless case exercised a detached emitter with exact future state and
archive agreement.

The [Cooling embers recipe](../../examples/vfx/cooling-embers.json)
was also cooked and authored through the normal VFX client. Preview
kept the world bytes unchanged and replaying the committed request
returned its original receipt. A pressed input emitted five embers
and two haze puffs. Their evaluated RGB agreed with linear age
interpolation at ticks 1, 13 and 25. All seven particles had expired
by tick 49. This recipe check ran headlessly.

## Reproduce

Run the matched tests with an installed Windows runtime. Add
`--windows-interop` when invoking the Windows PE through WSL.

```sh
python3 tests/sprite_lifetime_capture.py "$POIMA_EXE" \
  --headless --tint-gradient --output tint-headless
python3 tests/sprite_lifetime_capture.py "$POIMA_EXE" \
  --headless --output untinted-headless
python3 tests/sprite_lifetime_capture.py "$POIMA_EXE" \
  --runtime-root "$POIMA_RUNTIME_ROOT" --tint-gradient \
  --lighting-path deferred --gpu 1 --output tint-relocated
```

The GPU index above is the tested device index. Compare the two
headless continuations in each `evidence.json` by age. The enabled
fixture's first two live particles carry new
`presentation.linear_rgb` fields. The full observations agree after
omitting those fields from that receipt.
