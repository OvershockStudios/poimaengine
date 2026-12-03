# Volumetric clouds

Set `LightingEnvironment.atmosphere.clouds` to render a cloud layer above the
world. It uses the [atmospheric sky](ATMOSPHERE_SKY.md), including the linked
directional sun. Update the whole `LightingEnvironment` component in one
guarded transaction to keep its sky and atmosphere settings together.

```json
{
  "base_height_m": 2000,
  "thickness_m": 1600,
  "coverage": 0.55,
  "extinction_per_km": 3.5,
  "wind_m_per_s": [8, 2],
  "shadow_strength": 0.8
}
```

| Field | Effect |
| --- | --- |
| `base_height_m` | Cloud base from 250 to 12,000 metres above `sea_level_m`. |
| `thickness_m` | Layer depth from 100 to 6,000 metres. |
| `coverage` | Fractional control from 0 to 1 over which parts of the density field become visible. |
| `extinction_per_km` | Optical density multiplier from 0 to 32 per kilometre. |
| `wind_m_per_s` | Horizontal cloud motion along world X and Z, from −100 to 100 metres per second on each axis. |
| `shadow_strength` | Optional strength from 0 to 1 for attenuation of direct sunlight on opaque surfaces. Zero clears the effect. |
| `depth_composition` | Optional Boolean for clouds in front of opaque surfaces in supported 1× color views. Omission and false use the sky-only composition. |

Omit the profile to use the atmospheric sky by itself. Coverage or extinction
of zero also clears the layer. When the atmospheric sky is inactive, clouds
fall back with it. The shadow and depth options can be omitted from a profile.

## Motion and light

Drive the scene with [gameplay solar lighting](WEATHER_CYCLE.md#drive-the-sun-and-sky)
to move the layer. The committed `world_milliseconds` sample controls motion
through the authored wind. Capturing the same saved world time and camera
reuses the same position in the cloud density field. Authored previews
without a solar sample show time zero. The committed sun supplies direction,
tint, and atmospheric light gain. The cloud profile controls its own coverage
and wind.

The renderer bakes a periodic density field once into a 64 × 64 × 64 RGBA8
texture array. The horizontal noise repeats every 64 km. Each active frame
integrates light and transmittance along
192 × 108 unjittered view rays through the layer. The ray march takes up to
24 view samples and three sunlight samples per contributing view sample.
Density fades between 36 and 48 km along the ray. The RGBA16F view stores
premultiplied cloud light and transmittance. The two textures use 1,214,464
logical bytes in total, including the retained density field.

By default, clouds appear in the sky draw and opaque geometry occludes them.
The layer's internal illumination includes self-shadowing.
Forward color supports 1× and 4× MSAA. Deferred color uses 1×. With FSR active,
background pixels receive a reactive signal to reduce accumulation of moving
cloud edges. Opaque-surface history keeps its regular behavior.

With `depth_composition` enabled in a supported 1× view, the renderer stores
24 cumulative light and transmittance samples per low-resolution cloud ray
and applies the volume up to the distance of the opaque surface. The
additional RGBA16F table uses 3,981,312 logical bytes. Opaque pixels before
the cloud layer retain their incoming color. The feature uses the shared
world-media output, which needs an additional eight bytes per render pixel
when no other pass has allocated it. The renderer uses sky-only composition
for active aerial perspective, height fog or optical water, image
reconstruction, diagnostic views and world-depth foregrounds.

## Shadows on world geometry

Set `shadow_strength` above zero to cast moving shadows from the linked sun.
Opaque surfaces that receive shadows look up how much sunlight reaches them.
The result attenuates the directional sun term before it combines with other
lighting. Ambient light, emissive materials and unrelated lights keep their
original gains. Shadow strength of 0.5 applies half of the computed loss.

The renderer marches the same cloud density along the sun direction into a
128 × 128 RGBA16F image. Each texel stores the remaining optical depth at four
heights spanning the layer. Shading projects each world position onto the
base of the layer, filters that map and interpolates its optical depths for
the receiver height. Receivers at or above the top receive full sunlight from
this effect. At low elevations the shadow fades to clear between sun direction
Y of 0.16 and 0.08.

The map uses 128 KiB and rebuilds when the linked sun direction or cloud
layer density parameters change. Wind and camera motion change the lookup
position in the 64 km tile. Strength changes scale attenuation at shading
time. [Cloud shadow maps in Unreal's renderer](https://dev.epicgames.com/documentation/en-us/unreal-engine/volumetric-cloud-component-in-unreal-engine)

## Inspect and verify

Use `world.describe` for field bounds. Inspect `world.lighting` or
`runtime.lighting` for the authored profile. On a retired frame,
`render_diagnostics.volumetric_clouds` reports `active`, `reason`,
`noise_bytes`, `view_bytes` and `world_milliseconds`. `profile: true`
reports available GPU timing for the cloud view integration.
`world.dependencies`, project inspection and game inspection report
`needs_volumetric_clouds`. Export with an installed Vulkan runtime that
advertises `features.volumetric_clouds`.

An authored `depth_composition` field requires
`features.cloud_depth_composition`. When the field is present,
`render_diagnostics.volumetric_clouds.depth_composition` reports activation,
the fallback reason, prefix bytes and any available GPU timing for the
opaque composition pass.

When `shadow_strength` is authored, `render_diagnostics.cloud_shadows`
reports activation, the selected light, the map generation and texture bytes.
A profiled capture also reports any completed map bake. Export requires
`features.cloud_shadows` for a scene that authors the strength field.

Run the [cloud fixture](../tests/volumetric_cloud_capture.py) to check authoring
and save restoration on a simulation build. Add `--gpu GPU_INDEX` for Windows
Vulkan captures. The script's `--help` lists options for deferred rendering,
MSAA, FSR and a relocated Native AOT replay.

The [cloud shadow fixture](../tests/cloud_shadow_capture.py) checks the
separate sun and fill contributions, the 64 km repeat, saved wind and map
reuse. Its `--fsr` option checks Native AA at one sample.

### Reproduce cloud overlap with an opaque ridge

Run the [crossing fixture](../tests/cloud_depth_capture.py) with a Windows
Vulkan build that supports `cloud_depth_composition`. Supply an adapter index
and an output directory. `--stock` optionally compares the legacy captures
against an exact older control build. From WSL, add `--windows-interop` and use
a Windows-accessible output path.

```powershell
python tests/cloud_depth_capture.py poima.exe --output cloud-depth --gpu 1
```

The fixture authors a still layer from 250 to 650 m and holds the camera
below, inside and above it. A near spire and far ridge give separate opaque
depth controls. Omit `--gpu` to validate the Boolean field and guarded
authoring without opening the renderer.

In the Windows RTX deferred 0.0.528 prototype, all eight legacy images matched
their stock counterparts. The near control retained exact display pixels
before the layer, and the ridge picked up cloud radiance wherever the ray
entered the layer before reaching the ridge. Aerial perspective retained the
sky-only fallback. The timings come from two submissions per fixed view at
768×432. [Compact native results](evidence/m2-cloud-opaque-depth-prototype-528.json)

The comparison sheet shows below, inside and above views from top to bottom.
Each row compares disabled clouds, sky-only clouds and depth composition.
[Native comparison](evidence/m2-cloud-opaque-depth-prototype-528.png)

The bounded ray-march design draws on published work on grouping clouds
into a height layer, using procedural 3D noise and sampling light within the
volume. Guerrilla's later voxel work shows the extra acceleration and data
needed for detailed cloud interiors. [Loboda et al. 2025](https://erk.fe.uni-lj.si/2025/papers/loboda%28real_time_volumetric%29.pdf)
[Guerrilla's Nubis³](https://www.guerrilla-games.com/read/nubis-cubed)
