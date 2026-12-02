# Oriented pickup camera review

The [portable review fixture](../../tests/item_pickup_orientation_visual.py)
observes the blue skinned pad and orange handle face from a close player
reference, both sides and above. It keeps the skinned mesh and released
item in the same world pass for all four cameras. The production
[compiled fixture](m2-compiled-oriented-pickup.md) has its own viewmodel
membership. An initial camera pass exposed an unrelated large control panel
in the review scene. The matched takes below both remove that panel.

The original pure hinge arc moves the pad through the handle plane. At tick
82, the side views show the pad disappearing along the edge of the face.
The top view shows the pad and face covering the same lateral span. The
committed sample is just 0.0067 mm behind the target plane at that tick.
The original wrist pivot has zero translation across the take.

The revised review clip lifts the hinge off the plane and translates the
wrist 24 mm around the face's lateral edge. It curls while clear of the
edge and then returns from the approach side. The top frame at tick 82
shows the pad beside the target, with **4.000 mm** separation along the
handle's lateral axis. Both side views show the pad's motion. The top edge
of the moving pad reaches the frame border during the detour. A conservative
projection of all four pad corners against the handle's full lateral span
and plane gives **1.493 mm** minimum separation across all 121 sampled curl
poses. The wrist's peak translation is 0.899 mm per tick and peak rotation
is 0.443° per tick. The larger pad distance during the detour is expected.

Both sequences use the same semantic phases and limits. The attempt from
behind the face is rejected at tick 22. The retry at tick 143 succeeds and
retires the dynamic release body. The synthetic endpoint retains roughly
5 mm of separation at the chosen contact sample.

## Captures and provenance

- Both takes used Windows 0.0.512 on the NVIDIA RTX 4070 Laptop GPU with
  executable SHA-256
  `2996bb81311df34a909afa7696c1a3430292ab51e498a3f8fa047b0aec008c40`.
  Each owner exited naturally with 84 captures and 123 sampled poses.
  Original and revised report SHA-256 digests are
  `2fb701badee0aa04db386a9a71adc00b45fc4c909c45cb4ded05fff5279194b3`
  and `ec0a24678835e17cf24560f3c2c1fd071302c26ec685fad1e2f92c81f13e1c43`.
- The midpoint still sheet shows left, right and top views in each row,
  original above revised. Its SHA-256 is
  `42ba71ca417ccd724412c862bda23eb3790165055cad777251054a8770c465ed`.
  The right-side comparison encodes 61 captured frames per take at 30 fps.
  The original is on the left. Its SHA-256 is
  `c98aec6e9bf2d418f33c3fb24ce063a91e18cb3fc28e77ac6538b1dba5c8154f`.
- The revised clip also passed headlessly with the retained compiled
  Native AOT gameplay module. Its report SHA-256 is
  `67d23cb2132de768647def962bae9b57c48a8b6fd575fa604aef6d79670de2ac`.
  The [distance-only and oriented sampled attachment fixture](../../tests/item_attachment_surface.py)
  passed 74 native calls with its original motion.

The Windows captures qualify a direct-service geometry rehearsal. The
compiled action was checked separately in headless simulation. Native
compiled rendering, physical inputs, playback perception and fit with
full-character artwork remain open. The projection checks the authored pad
and face at committed sample ticks.

## Reproduce

For a simulation and Vulkan runtime, run the default edge route and then
repeat with `--through-face` in a second output directory. Use
`--windows-interop` when launching Windows Poima from WSL.

```sh
python3 tests/item_pickup_orientation_visual.py --binary "$POIMA" \
  --output build/pickup-edge-review --gpu 1 --motion
```

Add `--descriptor` with the compiled fixture's Native AOT descriptor, or
supply the CoreCLR `--hostfxr`, `--bridge` and `--assembly` paths from the
[compiled fixture instructions](../../tests/fixtures/item_pickup_orientation_gameplay/README.md).
Omit `--gpu` and `--motion` for a headless check. The reports retain the
source model and scene hashes, camera receipts, sampled poses and surface
observations.
