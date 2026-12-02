# Windows acceptance for connected water and air transport

The checked candidate applied this shader correction to the 0.0.507 native Windows tree. It separately linked an experimental, opt-in primary-ray readback. Normal checks ran with that diagnostic disabled. The 0.0.512 source includes the transport correction and analytic fixture. The exact 0.0.512 Windows runtime later passed the AMD forward checks below. Disconnected wet spans and a dedicated bent-ray oracle remain open.

## Reproduce

Use the installed Windows native Vulkan runtime and Python. Add `--windows-interop` when running the Python harness from WSL. Set the GPU index for the selected hardware.

```sh
python tests/water_air_transport_capture.py PATH_TO_POIMA --output VALIDATION_DIR --gpu 1 --lighting-path deferred
```

Run the same fixture against the retained 0.0.507 runtime with `--baseline` to check the prior equations. Without `--gpu`, the fixture exercises native terrain and water authoring, starts the world and confirms that the two camera origins are in their expected media. The GPU test retains raw and resolved HDR samples, depth and complete native wire output.

## Matched NVIDIA deferred checks

The fixture cooks a fitted, inclined bed and sets three opaque targets along a rotated underwater camera's field of view. The oracle clips each view ray to the inclined bed and water plane independently, evaluates height fog in the dry segments and solves straight transmission and Fresnel reflection. It uses depth and raw HDR read back from the native render.

| Observation | Samples | Candidate maximum scene-linear RGB error |
| --- | ---: | ---: |
| Above water with fitted water enabled | 19 surface entries and 18 dry | 0.000391 |
| Below water with fitted water enabled | 2 fully wet, 1 transmissive exit and 3 total internal reflections | 0.000337 |
| Water unbound | 41 dry | 0.000391 |

The prior runtime matched its own equation within 0.000391, with errors against the corrected expectations up to 0.034786 for fully wet rays and 0.059417 for total internal reflection. The candidate kept the entire water-unbound BMP byte-identical. Its SHA-256 is `103f624a1d531fd9a6bced40ed8f14541b5ed4107b24ce0ce43284c00a4345a6`.

A separate unchanged coastal dive was held at tick 386 with 960×540 deferred rendering, with and without FSR3 Native. Camera, fish samples and water state matched. Raw HDR and depth matched exactly at eight paired probes. At a grazing opaque sightline, corrected RGB decreased by approximately [0.0109, 0.0118, 0.0162]. A second primary sightline had 5.488 m of water in 5.565 m from camera to opaque depth. Its native-resolution RGB decreased by [0.0032, 0.0035, 0.0055]. Four sampled sightlines were fully wet at opaque depth. Except for final binary16 rounding, the paired color at those probes matched. The primary-path diagnostic agreed with the separate camera and opaque geometry observations where their endpoint corresponded. It reports the original view segment and first water interface. It cannot identify the reflected or bent branch selected in the final color.

At the grazing angle, the corrected scene still has a broad blue upper band. The current below-surface reflection sources the authored water scattering color. A total-internal-reflection sample has no transmitted opaque color. The air correction does not add a scene reflection source below the surface.

Two-frame GPU means for the world-media pass were 0.909→0.972 ms with FSR3 Native and 0.910→0.969 ms without reconstruction. These are held-frame observations. They provide no sustained frame-pacing or cross-device performance qualification.

An earlier synthetic setup had an upward camera with no opaque samples. It stopped on the missing coverage assertion. The completed witness includes the three authored opaque targets. Every completed image used hardware rendering, reported two presented frames and had zero NVRHI errors.

## Artifact identity

- Windows comparison source: `5d0eb9c59b2ca2be89e230706b564c5984b5f9c3`.
- Windows comparison PE SHA-256: `881a528f4f9d923f6029dbeeee6c79cf308ed20dff95f82ab277d1478007b387`.
- Combined qualification tree: `8c7a9690693d7dd160c358a379841e22936430b6`.
- Combined qualification PE SHA-256: `2d50ea743bd06049d72fc2b6d55dfcc4b5b0e373a1de8344e21bda3d13a9df46`.
- The shader inventory changed the two water/height-fog compositor permutations and added the test-only readback shader. The standalone fog and temporal and non-temporal water particle shader hashes matched the comparison build.

## Exact 0.0.512 AMD forward check

The stock control used 0.0.510 at `01d8522ccabfe6cb882102663404d083df6f5743`.
The corrected runtime came from `882a306e5cb00d30565b07ea3e82d1fdf55bf456`
with the production shader set. The 125 active shader modules matched the
embedded cache identity `66dc24bcaffa92158380bfd9761176e522b4141c53a378e9243addb2d04a4d5e`.
Compared with stock, the active modules changed only in the two water/height-fog
compositor permutations. The active set omitted the experimental readback.

Run the fixture above with `--gpu 0 --lighting-path forward`. The AMD Radeon
Graphics run again measured 19 entries, 18 dry samples with water bound,
2 fully wet rays, 1 transmissive exit, 3 total internal reflections and 41 dry
samples with water unbound. Maximum scene-linear RGB error against the
corrected analytic oracle was 0.000391. The stock and corrected water-unbound
BMPs were byte-identical at SHA-256
`6bf6730b0a87da341a99df9df40ada6d0aef9646a362d2bae4dfa5999923b58c`.

The same coastal dive held at tick 386 used forward rendering without
reconstruction on both builds. Camera, fish and water observations matched
across the three held ticks. All eight captured raw HDR and depth probes
matched exactly. One grazing sample changed by [-0.0109, -0.0117, -0.0162].
Two-frame world-media pass means were 7.016 ms for stock and 7.237 ms for the
corrected build. Each accepted capture presented two hardware frames with
zero NVRHI errors. An initial probe request incorrectly retained deferred-only
GTAO in the forward path. A second used an invalid mode name. The matched
captures used the supported `none` mode and identical inputs.

| Retained identity | SHA-256 |
| --- | --- |
| Stock 0.0.510 Windows PE | `e0ab34076839ceb5a46f798214f0b38212e7ba3ea75ccc0811ae65fb0ecf3619` |
| Exact 0.0.512 Windows PE | `2996bb81311df34a909afa7696c1a3430292ab51e498a3f8fa047b0aec008c40` |
| Stock AMD synthetic receipt | `2d4fe510e4f9d3fe26371f4b39118dadbdee011c8996d0139f74f5719aa2094d` |
| Exact 0.0.512 AMD synthetic receipt | `d88b209ec88bee37582dfddf12585b4dec041e8e6010cc217b74cd91159bd18e` |

This adds AMD forward coverage for the connected-span shader path. The NVIDIA
deferred check above used the earlier qualification build.
