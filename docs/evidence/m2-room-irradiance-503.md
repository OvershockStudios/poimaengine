# Static room irradiance on Windows Vulkan

The 0.0.503 candidate baked one diffuse bounce from a static colored panel
and a point light into two adjacent rooms. A partition contained a doorway.
The room fixture used the production material shaders and read scene-linear
HDR at a flat receiver, a receiver rotated 55 degrees, and a receiver across
the partition. The donor was outside the main camera's view. A separate
camera faced away from the donor with the flat receiver still in view.

The qualified native source was
`3b08019ed24b5eec90350d23bb2292e0058cf87d`, tree
`24166161e0e288b06ba2c1eb685530570fcd3354`, schema 269.
The Windows CLI SHA-256 was
`148a8a50371158805a579e1aa5444dc22ccf819add176ba39e0530d8bf22ccad`.
The cross-build finished naturally and restored its 0.0.501 source anchor.
Its shader manifest SHA-256 was
`9dc7ea50f52051bbd9e00669163b585917a018c89ed8e9778a3c519e11808f7f`.
This matched the earlier 0.0.500 prototype Windows shader manifest exactly.

## Native scene checks

| Scene-linear channel delta | AMD forward | NVIDIA deferred |
| --- | ---: | ---: |
| Sealed room, flat receiver, red | 0.124794 | 0.124680 |
| Sealed room, 55-degree receiver, red | 0.041054 | 0.041092 |
| Sealed room, flat receiver, half strength, red | 0.062416 | 0.062363 |
| Sealed room, rebaked blue donor, flat receiver, blue | 0.132607 | 0.132492 |
| Sealed neighbor, red | 0 | 0 |
| Reopened doorway, neighboring receiver, red | 0.008064 | 0.008057 |
| Camera facing away, flat receiver, red | 0.124794 | 0.124680 |

At 321×241, the sealed red bake changed 2,213 of 77,361 displayed RGB
pixels on each adapter. The sealed-neighbor probe matched its omitted
control exactly on both adapters. Reopening and rebaking changed the neighboring response. The
half-strength profile followed the same material and directional response.
The dark donor and zero-strength profiles matched the omitted captures.
The omitted BMP and all three selected scene products were exact against
the retained 0.0.502 runtime on both adapters. Depth and shading normals
were unchanged within the matched comparisons.

On AMD forward, a 57-file export was relocated and opened from a separate
working directory with the source path hidden. Its BMP and all selected
products matched the authored open-doorway capture exactly. The game
owner exited normally and the export inventory remained byte-identical.
The BMP SHA-256 was
`e1cac4d20196822d84e5fc216f4b58cd6d377da088ae65a617ccf0240343eddd`.
A separate same-version runtime descriptor with
`features.irradiance_volumes` omitted refused export before publishing
any bundle.

Raw Windows evidence SHA-256 values were
`e08ea7d3318319c6d7edc447742745fab4b3cf66544931f2b6b8484bf6d78119`
for AMD forward and
`33d62f7f7723d97ec8a43d52675c37083c0cf880d3570233a91f6e16ebc65f7c`
for NVIDIA deferred. Both device fixture owners closed normally.

## Bake and resource checks

The headless fixture rejected a dynamic box, a kinematic point light and
overlapping room bounds. A mesh-only dielectric donor matched the
equivalent explicit material. An independent uniform-emission case
evaluated all 36 axis/channel coefficients for two probe positions against
π times the radiance. Its largest absolute difference was
4.45×10⁻¹⁶. The earlier Ubuntu 0.0.500 prototype passed the
same native room authoring workflow plus the schema and project
contracts.

The compiled uniform layout moved no existing frame fields. The room
count is at byte 2064 and the four-entry array starts at byte 2080 with
stride 128. The final 2592-byte buffer fits the Vulkan minimum uniform
buffer range. Each active pixel tests at most four room bounds and reads
three directional RGB coefficients from at most one room. This feature
adds no render pass or texture. The fixture measures correctness, with
representative interiors and GPU scaling still open.

The [room fixture](../../tests/room_irradiance_capture.py) authors the
same scene on a local runtime. See the [authoring guide](../DIFFUSE_BOUNCE.md#bake-a-room-for-off-camera-diffuse-illumination)
for probes, bounds, export and rebaking.
