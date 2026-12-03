# Local diffuse bounce

Visible lit and emissive surfaces can carry color into nearby diffuse surfaces
in the Vulkan deferred renderer. For example, sunlight on a red wall can tint
the floor near that wall while the rest of the room retains its sky fill.

## Author the bounce

Merge `screen_diffuse_bounce` into the existing `LightingEnvironment` value.
Submit the full component with a revision-guarded `world.transact`.

```json
{
  "ambient": [0.04, 0.05, 0.07],
  "exposure": 1,
  "screen_diffuse_bounce": {
    "radius_m": 1.5,
    "thickness_m": 0.08,
    "strength": 0.7
  }
}
```

| Required field | Meaning |
| --- | --- |
| `radius_m` | Maximum ray distance in world metres, in [0.2, 4]. |
| `thickness_m` | Approximate surface thickness along camera depth, in [0.005, 0.25] metres and at most the radius. |
| `strength` | Linear gain in [0, 1]. Zero keeps the authored profile and produces identity output. |

## Choose a resolution

Set the optional `resolution` field inside `screen_diffuse_bounce` to
`"half"` to reduce the number of ray origins. The renderer gathers incident
light at one anchor per 2×2 block, then reconstructs full-resolution light
from up to four nearby anchors. Depth, geometric normals and the receiver
plane constrain interpolation across surfaces. The final resolve applies
each receiver's own diffuse color. An isolated receiver can fall back to
its direct and sky lighting when no compatible anchor contributes.

An 8×8 resolve group loads and decodes its 5×5 neighborhood of half-resolution
anchors once into shared memory. Receivers reuse that neighborhood while
keeping the same depth and normal weights. Partial edge groups participate in
the same synchronization and clamp their anchors to the image bounds.
[HLSL group synchronization](https://learn.microsoft.com/en-us/windows/win32/direct3dhlsl/groupmemorybarrierwithgroupsync)

Explicit `"full"` uses the original per-pixel gather. Omission defaults
to full. Explicit half requires `features.screen_diffuse_bounce_half_resolution`
as well as `features.screen_diffuse_bounce` in an export runtime.

Use single-sample deferred color. Set `startup_render.lighting_path` to
`deferred` for standalone playback. The renderer reports the fallback reason
on forward, diagnostic, hidden and world-depth foreground views.
An explicit profile is frozen with the runtime scene and requires a Vulkan
export runtime with `features.screen_diffuse_bounce`.

## Light transport and bounds

Deferred shading records outgoing direct diffuse radiance and emission in a
separate image. Local and directional lights share the scene's shadow,
contact, cloud and caustic visibility paths. Sky, authored ambient fill,
specular highlights and ambient occlusion stay outside the donor image.

Each eligible gather point tests 12 fixed cosine-weighted directions with
up to 12 depth intervals each. Projection interpolates reciprocal depth through
the visible segment. The first sampled surface within the depth slab can
contribute if it faces the receiver. Rays that miss contribute zero.
The gather averages the donated radiance and applies the receiver's base
color, diffuse fraction and strength. The result fades near the authored
radius and viewport edges. [Perspective-correct screen-space traversal](https://jcgt.org/published/0003/04/04/)

The pass uses the current frame's opaque depth and geometry. Camera
visibility limits the available donors, and the fixed sampling budget can
miss thin or distant surfaces. Off-camera continuity needs world-space
lighting data. Diffuse bounce composes before screen reflections, atmospheric
effects, sprites and reconstruction. The existing sky and ambient terms
remain available across the frame.

The two full-size RGBA16F textures use 16 bytes per render pixel. The full
route has a 128 MiB combined payload cap per context. Half adds an RGBA16F
texture with each dimension rounded up after dividing by two and a combined
160 MiB cap. The renderer also checks its reconstruction budget when that
route is active. Texture-driver overhead is separate.

## Inspect and verify

Use `world.lighting` and `runtime.lighting` to inspect the profile. Capture
diagnostics expose its reason, allocation, configured ray budget and GPU
timing samples when profiling is enabled. The half-resolution diagnostics
include the actual gather extent and bytes, with GPU timings for gather
and resolve and their combined interval. In a capture without other
composition or reconstruction, compare `raw_hdr` with `resolved_hdr` at a
receiver. Both are scene-linear. The former samples the scene image
before the bounce and the latter samples the composed result.

Run `tests/screen_diffuse_bounce_capture.py` against a Windows Vulkan
executable. Use `--reference` with the retained 0.0.456 binary, `--direct`
to exercise a directly lit donor, `--reflections` for matte composition,
`--fsr` for Native AA and `--runtime` for relocated standalone playback.
Use `--half` on a build with half-resolution support to test the
reconstruction, including adjacent foreground and sky edges.

## Bake a room for off-camera diffuse illumination

Opt in with `LightingEnvironment.irradiance_volumes`. Each entry assigns one
baked directional sample to a room, in world-space metres. The six
`irradiance` RGB triples use the order +X, −X, +Y, −Y, +Z, −Z. A surface
evaluates the three face colors selected by its world-space shading normal,
weighted by the squared normal components. The contribution uses its
diffuse reflectance and ambient occlusion. It adds no specular light and
does not join the screen-space donor image. [Directional irradiance reference](https://advances.realtimerendering.com/s2006/Chapter7-Shading_in_Valve%27s_Source_Engine.pdf)

Set `minimum_m` and `maximum_m` around each room. The lower edges are
inclusive and the upper edges are exclusive. Use at most four rooms with
disjoint interiors. Each axis needs at least 0.01 m of extent, within
±100,000 m. RGB values are finite and within [0, 64]. Set `strength` in
[0, 1]. A zero strength leaves the rendered result unchanged. Set
`fade_m` to zero for a hard room boundary or to an inward fade bounded by
32 m and half the shortest extent. No coefficient from a room is sampled
outside its bounds.

The [headless room baker](../examples/room-irradiance/bake.py) reads one
committed world revision. Choose the IDs of the static root boxes or meshes and
local lights that participate, and specify a free-space probe inside the
room. It accepts up to 128 static root geometry entities and 16 static root point or spot lights.
Each axis traces 96 cosine-distributed rays up to 100 m and uses
one-bounce outgoing diffuse radiance and emission from the nearest hit.
It also tests donor-to-light visibility against the selected boxes.
It returns a guarded world transaction and replaces an existing room with
identical bounds. Re-bake after changing the light,
material, doorway or geometry. The bake evaluates a single static bounce from selected opaque geometry
and local sources.

Select point lights with `--point ID` and spot lights with `--spot ID`.
Both use candela intensity, inverse-square attenuation, and the authored
range with the same fourth-power falloff as direct lighting. A spot aims
along its transformed local −Z axis. Its two half-angles define the
cone. The normalized cosine transition from the inner cone to the outer
boundary is squared. Donor-to-light occlusion uses the
selected boxes. Use `tests/room_irradiance_capture.py --spot-lights`
for the on-axis integral, penumbra, and fully dark controls.

Select imported geometry with `--mesh ENTITY_ID`. The entity must bind a
visible `StaticMesh` primitive in the committed scene's cooked asset store.
You can mix `--box` and `--mesh` selections in one bake. Mesh positions use
the entity's authored world transform. The bake uses material factors from
the bound primitive, with `PbrMaterial` taking precedence when present.
Probe rays follow color-pass sidedness. A back-facing, single-sided
triangle is skipped, so a farther donor can contribute through that side
of the plane. A facing triangle or a double-sided material can stop the
probe ray from reaching that donor. Use a double-sided material or
correctly wound opposing faces for a thin divider that must keep both
rooms separate. Selected opaque triangles block donor-to-light rays
from either side, matching [direct shadow sidedness](SHADOWS.md).
Use `--mesh-geometry` on the room witness to check the projected-area
integral, a donor behind both orientations of a wall, shadow rays,
cutout rejection, and the cooked asset hash.

Textured mesh donors use the cooked UV0 at the ray hit. The baker resolves
base-color, emissive and metallic-roughness maps from the primitive and its
`PbrTextures` overrides, including null clears. Base color and emissive
texels decode from sRGB before filtering. The metallic factor multiplies
the linear blue channel. The bake uses the authored nearest or bilinear
magnification filter at mip zero, with repeat, mirrored repeat and clamp
addressing. Camera-dependent mip selection is outside this offline model.
Use `--textured-meshes` on the room witness to compare embedded and
overridden maps against a projected-area integral.

Use `--mesh-occluder ENTITY_ID` for a fully opaque imported mesh that should
block both probe and donor-to-light rays without contributing radiance.
This is useful for textured architecture whose materials are out of scope
for the donor bake. Selecting a mesh as a donor already lets it block light
under the probe and shadow sidedness rules above. Select each entity once.

The mesh reader accepts static cooked formats v3, v5 and v6, with up to
32,768 selected triangles and 128 MiB of unique cooked inputs per bake.
Donor maps require RGBA8. The bake uses geometric normals and diffuse
reflectance. Vertex colors, normal maps, occlusion maps, specular,
wetness and surface layers do not contribute to the bake. Choose opaque
primitives without diffuse transmission, LODs or displacement. Imported
blocker-only materials can carry wetness or surface layers since the
bake uses their fixed triangle geometry. Place zones in the room's free
air. Automatic placement checks clearance from imported triangle surfaces
and solid boxes.

Textured `--box` donors use the same map inputs and static filtering as
meshes, with the procedural box's per-face UV0 chart. For any selected
textured box with `SurfaceWetness`, give an explicit normalized film with
`--box-wetness ENTITY_ID FRACTION`. Use zero for the dry state, or divide
the committed `film_nm_q16` from `runtime.wetness.inspect` by
`capacity_nm × 65,536` at the intended bake tick. The baker applies the
native diffuse base scale `1 - fraction × darkening` before sampling the
base map. `--report-probes` records the selected film fractions. Film does
not scale emission. Re-bake for a materially different
wetness snapshot. This approximates static diffuse response and omits
wet specular reflection and runtime updates. Use `--wet-boxes` on the room
witness to verify the UV chart and dry-to-wet diffuse scaling.

Pass `--samples-per-axis 768` to increase sampling for small donors or
narrow openings. The optional count accepts integers from 96 to 3072,
for 576 to 18,432 initial rays per probe across the six faces. Higher
counts increase offline CPU work. Compare the baked coefficients across
counts before relying on a weak signal through an opening. Keep the chosen
count with the bake command for reproducibility. The guarded transaction
stores the resulting irradiance coefficients in the existing room format.

Forward and deferred Vulkan color share the lookup in the existing surface
shader. The design adds 528 bytes to scene frame uniforms and no per-pixel
textures, ray queries or dispatches. Use room bounds to keep each sealed
area separate and bake each side of a doorway in its intended state. A
single sample covers its entire room, so place separate disjoint volumes
where the authored indirect level must vary significantly.

Use `world.lighting` and `runtime.lighting` to inspect the coefficients.

### Follow the committed sun through a room

A room in the authored world environment can add a `solar` object with a stable 32-digit lowercase hex ID and
two to eight `keys` in increasing `minute_of_day` order. Each key contains
six `irradiance_per_lux` RGB triples, in the same axis order as the static
coefficients. A project must link an enabled directional sun from its sky
and commit the solar lighting sample through the existing gameplay API.

The engine interpolates adjacent transfers on the committed 24-hour clock,
including the interval across midnight. It multiplies them by the linked
sun's resolved lux and linear RGB, adds the static room coefficients, and
caps the result at 64 per channel. Without a committed sample the room uses
its static coefficients. The existing solar save state supplies the clock
after restore. Inspect the current arrays and stable IDs with
`runtime.lighting`. This profile uses the existing room uniform upload.
Exports require `features.solar_irradiance`.

To bake a solar track with the headless room baker, supply one
`--solar-id ROOM_ID` per room in placement order and repeat
`--solar-key MINUTE SUN_X SUN_Y SUN_Z` with the unit direction toward the
sun at that minute. The baker checks the enabled sky and its linked
directional light before tracing. The selected opaque bake geometry can receive or
occlude the unit sun. The transfer excludes point lights, spot lights,
and emission. The regular bake still supplies those static contributions.
Rebake if the room geometry, materials or sun path changes. Add keys
around observed occlusion changes and check other times independently.
Use the same time and sun direction convention as the
[gameplay solar clock](WEATHER_CYCLE.md#drive-the-sun-and-sky). For
example, append `--solar-id 6e4cf960df0d41dea4632f9b25e8fd55
--solar-key 0 0 -1 0 --solar-key 720 0 1 0` to an existing one-room bake
when that clock puts the sun directly below at midnight and overhead at
noon. The emitted transaction uses the normal world authoring path.

Run `tests/solar_room_irradiance.py` with the same compiled module and
arguments as `tests/solar_lighting_contract.py` to check resolved lighting,
off-camera geometry and save continuation. Use the GPU option to read
receiver pixels on a Windows Vulkan build.

The two-room fixture selects eight keys from 15-minute training samples
and checks independent traces at 07:00, 11:00 and 17:00. Maximum RGB
vector error per axis is measured in linear irradiance per lux. The
third column uses five keys selected from ten training times. The last
column holds the noon transfer constant.

| Check time | Five fixed keys | Five adaptive keys | Eight adaptive keys | Static noon |
| --- | ---: | ---: | ---: | ---: |
| 07:00 | 0.00454 | 0.00105 | 0.00042 | 0.04860 |
| 11:00 | 0.01081 | 0.01078 | 0.00288 | 0.00085 |
| 17:00 | 0.00059 | 0.00059 | 0.00078 | 0.04860 |

These offline values are for the exposed room with an off-camera
donor. The shielded room and below-horizon unit-sun controls returned
zero. The 11:00 result still varies from the higher-density reference
around the aperture transition. Each room and sun path needs its own
reference checks before authoring keys.

For a substantially different seasonal sun path, bake against that
path. In the same fixture at latitude 30° and declination −20°, the
worst sampled error was 0.009858 with the original track and 0.002225
with a track baked for the new path. Near dawn or dusk interpolation
can leave a nonzero transfer below the horizon. Have the gameplay
clock commit a zero sun gain at night to remove that contribution
while retaining the static room terms.

Export requires `features.irradiance_volumes` when the profile is present,
including zero strength. Run [the room witness](../tests/room_irradiance_capture.py)
against a renderer build with `--gpu` and `--lighting-path forward` or
`deferred`. It authors the room, rebakes red, blue, and dark donors and
compares the sealed wall against its open doorway. Without `--gpu` it
checks native authoring and deterministic bakes, including a narrow emissive
donor against an independent irradiance integral and a fully blocked control.
With `--runtime`, the witness also opens the relocated game with its source path
hidden and compares the frame to the authored capture.

### Place probes in several authored zones

In an authoring-enabled Windows install, run `poima-room-bake.cmd` with the
same bake arguments. The installed `lighting/README.md` has a complete
two-zone sample. Run `tests/installed_room_irradiance.ps1 -Engine <directory>
-Output <new-directory>` from a source checkout to check an installed
command against the sample and native revision guard.
[Windows walkthrough](WINDOWS_ROOM_IRRADIANCE.md)

Use a repeatable `--zone X_MIN Y_MIN Z_MIN X_MAX Y_MAX Z_MAX` in place of
`--probe`, `--minimum` and `--maximum`. Give the doorway side and the
shaded alcove separate bounds. Use the same selected static `--box` and
optional `--point` or `--spot` inputs across those zones so the bake can see occluders
and lights outside each zone. The baker emits one revision-guarded
`world.transact` request for all zones on standard output. An existing
volume with matching bounds is replaced and other volumes are retained.
Use the current committed world when preparing a replacement.

```bash
python examples/room-irradiance/bake.py world.json --environment "$environment" \
  --box "$donor_panel" --box "$door_jamb" --box "$alcove_wall" --point "$light" \
  --zone -4 0 -7 -0.1 3 -0.7 --zone 0.1 0 -7 4 3 -0.7 \
  --samples-per-axis 768 --report-probes > room-bake.json
```

Each zone tests 125 candidate points on an interior lattice. The baker
chooses the free point closest to the center. It pads the selected boxes by
up to 2 cm during placement, including rotated boxes. A stable coordinate
order breaks ties. If every candidate is blocked, the command stops before
emitting a transaction. Adjust the zone or use a manually chosen probe in
a tight space. `--report-probes` writes the source revision, sample count,
bounds and chosen points as separate JSON on standard error. Keep that
report alongside the generated transaction when the bake needs review.

Choose bounds that correspond to meaningful differences in indirect light
and select geometry for the intended doorway state. Automatic placement uses
that geometry for clearance and bakes one sample per zone. The four-volume
limit, output format and runtime lookup are shared with manual placement.
If the source revision advances before applying the request, inspect the
new scene and regenerate the bake.

Run `tests/room_irradiance_capture.py` with `--auto-zones` to exercise
automatic placement around a blocked zone center, a shaded alcove,
the revision guard, and rebaking a single zone while retaining its
neighbor. Add `--gpu` for native comparisons of omitted, room-wide,
and separate-zone lighting at unchanged exposure.

The stock Windows 0.0.528 deferred comparison held the camera, exposure,
depth and shading normals fixed. With the near jamb masking the alcove,
the automatic bake kept its red HDR sample at 0.00899. The room-wide control
raised it to 0.10852. Both bakes measured 0.10852 at the lit flat receiver.
Rebaking the lit zone reproduced its bitmap and probe values exactly.

### Compare a bake in the Courtyard

The comparison adds a hooded warm practical to the covered arcade in the
[Courtyard](../examples/courtyard.jsonl). It keeps the original geometry and
palette, and pins daylight, exposure, and two cameras. One stone wall patch
sees the practical and the adjacent patch sits behind a column. Run the
[comparison](../examples/room-irradiance/compare_courtyard.py) with a Windows
Vulkan build and an empty output folder.

```powershell
python examples/room-irradiance/compare_courtyard.py poima.exe courtyard-bake --gpu 1
```

Select the appropriate adapter index. Omit `--gpu` for the authoring and
bake-only phase. From WSL add `--windows-interop` and use a Windows-accessible
output folder.

On stock 0.0.528, the two fixed 960×540 deferred views gave these red HDR
deltas relative to the omitted profile. The independent reference integrates
the visible emitting faces at each wall patch and applies the stone's diffuse
reflectance. Probe depth and normal matched across profiles.

| Treatment | Lit patch | Masked patch |
| --- | ---: | ---: |
| Independent reference | 0.00547 | 0 |
| Room-wide, 96 rays per axis | 0.00959 | 0.00959 |
| Room-wide, 768 rays per axis | 0.00520 | 0.00520 |
| Localized, 768 rays per axis | 0.00520 | 0 |

The higher count reduced the error at the lit patch. The smaller volume and
its inward fade kept the sampled shadow patch at its baseline. Its boundary
is authored for this view of the static scene. A new doorway state or a
different receiver layout can require a new bake or volume placement.

The [native comparison sheet](evidence/m2-courtyard-room-irradiance-528.png)
shows inside and opening views. From left to right each row shows the omitted
profile, room-wide 96, room-wide 768 and localized 768. The fixed-exposure
localized capture lifts the lit patch from `[34, 41, 52]` to `[42, 45, 53]`
in displayed 8-bit RGB. The masked patch retains `[34, 41, 52]`.
