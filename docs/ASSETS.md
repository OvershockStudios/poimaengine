# Static glTF assets and textured materials

Poima supports native glTF/GLB import, immutable cooked model packages, editable hierarchy instances and textured metallic/roughness rendering. Import and inspection work in headless builds. Windows Vulkan capture/player builds render the imported indexed geometry. [FBX models and separate animation clips](FBX_IMPORT.md) use the same inspection, instantiation and cooked-content workflow, with a separately documented import profile. Read-only [`asset.source.inspect`](ANIMATION_RETARGETING.md#inspect-the-original-sources) exposes original nodes, takes and guarded reference poses before cooking, including geometryless animation donors.

[Alpha-masked materials](MATERIAL_ALPHA.md) retain glTF/GLB base-color alpha,
opacity factors and cutoff through authoring, cooked reopening and rendering.
Nondefault alpha semantics use cooked model version 5; legacy opaque encodings
remain unchanged. Raster cutouts do not modify collision geometry.

Use [rigid mesh LODs](MESH_LOD.md) to author progressively smaller cooked primitives for distant static meshes.

## Bring assets from an existing library

Choose the source files you want to use and keep any referenced buffers and
textures with them. In the Windows creator, use **Import assets…** to cook
models, color or data textures, and WAV clips. **Add to chat draft** inserts
names and asset IDs into your next message. In the full editor, use **File**
to import, then use the Project browser to inspect or instantiate cooked
models. The Console reports image and audio asset IDs.
[Creator import](WINDOWS_PREVIEW.md#import-assets)
[Desktop controls](DESKTOP_EDITOR.md#current-authoring-controls)

### Browse cooked assets

Call `asset.catalog` to list models, images and audio available in the
world's store, including assets that are unused by the scene. An optional
`kind` selects `model`, `image` or `audio`. Pass `limit` from 1 to 64. The
default is 64. Use `name` to search recorded labels by substring. It accepts
1–128 UTF-8 bytes without path separators or control characters. ASCII
letters match regardless of case. Other characters match exactly.
To continue, supply `next_after` as `after` with the same kind and name.
A null cursor ends the list.

```json
{"jsonrpc":"2.0","id":1,"method":"asset.catalog","params":{"kind":"model","name":"valve","limit":16}}
```

The order is the cooked filename, including its extension. The command scans
directory entries. An unfiltered page reads labels only for its returned
entries. A name search may read label sidecars for all eligible filenames
after the cursor, even when the resulting page is empty. It skips assets
with missing or unusable labels. Equal labels remain separate assets, and
the filename cursor preserves their order. Neither query reads package
bytes. Use the
corresponding inspect command below to verify package bytes before placing or
assigning an asset. Refresh the first page to see imports that sort before
your current cursor. In Creator, **Search assets by name** applies the same
filter. Clear it to browse all assets, including entries without a label.
Creator reads pages in a background native process. You can change or clear
the search while a page loads. Creator cancels earlier reads and discards
their results before loading the new page.
See the [catalog search qualification](evidence/creator-catalog-search.md).

The read-only CLI command `poima asset-catalog <world.json>` accepts one
`asset.catalog` parameter object on standard input, up to 4,096 bytes, and
returns the same page in its `result` field. It can run while Creator owns the
world. Both entry points inspect the same live catalog beside the world, which
can change as new assets are imported.

The creator remembers the first display name for each new import using
`asset.label` with `asset`, `kind` and `label`. Labels are 1–1,024 UTF-8 bytes
without path separators or ASCII control characters. They live beside the
cooked package. Repeat calls return the existing name, and a missing or
unusable label appears as null in the catalog. Names travel with editable
project checkpoints. Scene revisions and cooked identities are independent
of labels. Runtime bundles select content by actual scene dependencies.

The native world service also accepts the following source files on Windows
and Linux. You can send these requests yourself or use them from a connected
agent. Relative paths are resolved from the world file's directory.

| Source | Import | Inspect |
| --- | --- | --- |
| glTF, GLB or supported FBX | `asset.import` | `asset.inspect` |
| PNG or JPEG | `asset.image.import` with `color_space` | `asset.image.inspect` |
| Supported WAV | `asset.audio.import` | `asset.audio.inspect` |

Use the returned identifier to instantiate a model, [assign an image to a
material](MATERIAL_AUTHORING.md), or [author an audio
emitter](AUDIO.md#import-and-author). Check the [FBX import
profile](FBX_IMPORT.md#supported-import-profile) for geometry, dependencies
and animation limits. Audio import expects mono 48 kHz PCM16 or float32 WAV
clips up to 60 seconds. Export an appropriately formatted copy if needed.

### Use a Unity Asset Store library

Unity CLI 1.0 or later can use the experimental Asset Library plug-in to
download supported individual assets into a local folder. Sign in, select
the Unity organization that owns the asset, and inspect its files and
license. Use `unity assetlibrary download` with a versioned asset ID.
Use the same Poima import steps below for compatible files in that folder.
For packages that Asset Library has yet to index, use Unity's Package Manager.
[Unity Asset Library setup](https://docs.unity.com/en-us/asset-store/asset-library/cli-install)
[Command reference](https://docs.unity.com/en-us/asset-store/asset-library/cli-commands)

1. Create a blank project in Unity Hub. In Unity's Package Manager, open
   **My Assets**, select an asset your project is licensed to use, then
   **Download** and **Import**. Confirm the package's own terms allow use
   in another engine. [Unity download instructions](https://support.unity.com/hc/en-us/articles/210112873-How-do-I-download-an-asset) · [Unity cross-engine licensing](https://support.unity.com/hc/en-us/articles/34387186019988-Can-I-use-assets-from-the-Asset-Store-with-other-engines)
2. Find the original FBX, glTF/GLB, image or WAV files under the staging
   project's `Assets` folder. Copy the files you want to a local art
   source folder for your Poima project. Keep any referenced files and their
   required relative paths. For example, copy the FBX of a crate and the
   texture atlas assigned to it in Unity.
3. Import the selected files in Poima using the table above. If an FBX has
   missing textures, absolute paths, or an unsupported material, choose
   **File → Import FBX geometry…** or pass `"fbx_geometry_only": true` to
   `asset.import`. Inspect and instantiate the cooked model. Assign the
   imported textures to the resulting material slots in Poima. Use sRGB for
   base color and linear for normal or numeric data maps.

The handoff reads standard source files from disk. Unity scenes, prefabs,
materials, scripts, and editor extensions require their original Unity
environment. Keep licensed source files and cooked copies private unless
your terms allow redistribution. Unity's terms also address use of Asset
Store content as AI model input. Use locally imported asset IDs and supported
metadata for agent placement, and check the terms before supplying assets to
a model. [Unity Asset Store Terms and EULA](https://unity.com/legal/as-terms)

## Import, inspect and instantiate

To render the original eight-sphere material example from the repository root in Windows PowerShell:

```powershell
Get-Content examples/material-grid.jsonl | .\build\windows-runtime\poima.exe world build/materials.world.json
```

For a textured version, substitute `examples/textured-grid.jsonl` and a fresh `build/textured.world.json` path; its capture is `build/textured-grid.bmp`. The bundled tiled surface is original generated sample art. `examples/assets/generate_textured_sphere.py` can regenerate the GLB offline, but is not an implemented native procedural-material framework.

This uses the bundled original GLB and writes `build/material-grid.bmp`. Use fresh world/capture paths when repeating the example. The top row uses roughness 0.18, the bottom 0.65; metallic increases from 0 to 1 across each row.

Open `poima world build/model.world.json`. Paths passed to `asset.import` are absolute, or relative to the world document's directory. For example:

```json
{"jsonrpc":"2.0","id":1,"method":"asset.import","params":{"source":"../examples/assets/material-sphere.glb"}}
```

The result returns `asset` (a 64-character SHA-256 identity), package bytes, node/primitive/image/vertex/triangle counts, selected scene roots and diagnostics. Import publishes a package into `build/model.world.json.assets/<asset>.pmodel`; it does not increment the scene revision. Repeating an identical import deduplicates the cooked output. It still parses/cooks the input; an incremental dependency/build cache remains future work.

To require the model inspected earlier, pass its original
`asset.source.inspect.model_sha256` as `expected_model_sha256` to `asset.import`
(schema revision 105 or later). This is a normalized parsed-model fingerprint,
not a raw-file hash. Changed models reject before package publication; matching
or omitted guards preserve cooked bytes. The same optional field applies to
animation donor objects. See [guarded import and recovery](ANIMATION_ASSETS.md#bind-imports-to-inspected-original-models)
for exact diagnostics and validation order.

Inspect metadata without dumping vertex arrays:

```json
{"jsonrpc":"2.0","id":2,"method":"asset.inspect","params":{"asset":"<returned hash>","section":"primitives","offset":0,"limit":16}}
```

`section` is `summary` (default), `nodes`, `primitives`, `images`, `skins`, or `animations`. Pages contain at most 64 items and return `next_offset` or null. Node pages expose source indices, names, parents, local TRS and primitive references; primitive pages expose counts, material factors, map-to-image references, glTF sampler enums and occlusion strength. Image pages expose color space, dimensions and bytes of each mip level. Raw geometry remains in the binary artifact.

Instantiate through an ordinary atomic transaction, replacing `<returned hash>` with the actual asset ID:

```json
{"jsonrpc":"2.0","id":3,"method":"world.transact","params":{"request_id":"00000000000000000000000000000001","base_revision":0,"ops":[{"op":"asset.instantiate","id":"00000000000000000000000000000064","asset":"<returned hash>","name":"Imported model","parent":null}]}}
```

The caller supplies the new outer root ID. The operation creates that root, the selected glTF scene's ordinary hierarchy nodes, and a child entity per mesh primitive. Each primitive has editable `StaticMesh` and `PbrMaterial` components. Node transforms, visibility, parenting, names and material factors use the existing core operations; there is no opaque second scene graph hidden inside a GUI. Preview, revision guards, transaction rollback, persisted retry receipts and retired-ID checks apply to the whole instantiation. It can be combined with other authoring operations.

Generated IDs are the first 32 lowercase hex digits of SHA-256 over UTF-8 `poima.instance.v1/<root-id>/node/<source-index>`. Primitive children append `/primitive/<slot>` to the node suffix. The source index and slot are zero-based. Collisions or retired IDs fail the transaction. Different outer roots produce distinct editable instances sharing the same geometry package. Source transforms remain local; the wrapper root starts at identity and can place the entire model.

Only the selected glTF scene is instantiated. If there is no default scene, all parentless nodes are used. The importer currently validates/cooks all meshes in the source file, including unused ones. Import does not synthesize collision bodies; add explicit collider components where appropriate. [Static mesh collision](MESH_COLLISION.md) uses an explicit unweighted primitive reference and preserves geometric openings. Automatic collider generation remains future work.

Animated models have a [reference import, inspection and pose-capture path](ANIMATION_ASSETS.md) and [explicit rig instantiation with fixed-tick playback](RUNTIME_ANIMATION.md), including crossfades, inertial transitions and masked layers. Retargeting, IK, root motion and broader character workflows remain unfinished.

## Authoring cache and fresh verification

The native world owner keeps decoded model and image caches for
authoring work. Ordinary dispatch removes unreferenced entries from both maps
and subtracts their cooked byte counts. Asset admission retains its existing
256 MiB cooked-source budget; this is not total decoded memory or GPU residency.

From 0.0.189, the owner reuses the reference set while its committed authored
document is unchanged. It invalidates the set after successful authored
publication, including undo and redo. A new owner starts without a set. The
visitor retains the existing conservative policy: any valid asset-hash string
value inside authored entities or templates counts. It does not scan object
keys, receipts, history or the running world's saved baseline. This policy is
separate from the typed [asset dependency query](ASSET_REFERENCES.md).

Eviction still runs on every prune call. A rejected candidate can insert a
model or image during validation without publishing authoring; the next prune
must remove that unreferenced entry. Reusing a reference set therefore does not
mean reusing a conclusion that cache contents have stayed unchanged. Cached
reference membership is bounded by the authored document; it does not add
decoded models or change asset admission.

Runtime freezing and package export still verify original packages with fresh
local caches. A warm authoring cache cannot authorize missing, corrupted or
linked package bytes. Referenced cached objects can remain usable for authoring
until eviction; that observation is not fresh package validation.

Build and run the focused regression in an existing configured build:

```sh
cmake --build build/headless --target poima-world-asset-cache-test -j 2
ctest --test-dir build/headless -R '^world_asset_cache_native$' --output-on-failure
```

Substitute your configured build directory. The test also runs with simulation
disabled. To retain its cooked packages, literal requests/responses and rejected
operation file captures, invoke the test executable with `--output` and a fresh
directory whose parent exists. It checks model/image lifetime, undo/redo,
template references, rejected candidate inserts and fresh content verification.

### Recorded CPU comparison

A matched 0.0.188/0.0.189 Windows Performance Yard cohort uses six fresh serial
owners, 2,394 authored entities, 24 animated characters and the same one-tick
command cadence. Each owner warms up for 120 ticks and records three 120-tick
windows. All fifty gameplay globals, four component schemas and fourteen v7
snapshot members remain included.

| Observation | 0.0.188 | 0.0.189 |
| --- | ---: | ---: |
| Native `runtime.inspect` mean, ms/call | 2.353 | 0.027 |
| Native `runtime.inspect` p95, ms/call | 5.018 | 0.042 |
| Native `runtime.step` mean, ms/call | 4.622 | 2.461 |
| Native `runtime.batch` mean, ms/tick | 2.450 | 2.377 |
| Native `runtime.tick` mean, ms/tick | 0.945 | 0.953 |
| External guarded helper loop, ms/tick | 16.756 | 11.911 |

The inspection and helper-loop means improve in all three pairs. Native request
regions include dispatch work; they start after incoming JSON parsing and end
before final response serialization and transport. Nested timings overlap.
The external helper includes Python, guard/step transport, validation and retained
writes. This does not establish rendered FPS or a pure simulation speedup; the
pooled inner tick mean rises slightly.

These are warm unchanged-authoring measurements, excluding first reference-set
construction and edit invalidation cost. The run retains 6,048 original RPC pairs,
eighteen captures, twenty-four complete checkpoints and twelve prospective
whole-state epoch forecasts. Every forecast agrees and all six owners close
naturally. Original cross-owner payload equality remains false: separate complete
expected operands forecast only the two host-epoch halves, preserving all actual
fields and bytes. Exact reproduction needs the retained world/game/bridge
closures and traces; it is not a clean-checkout benchmark. See the
[selected results and limits](evidence/m2-asset-reference-cache.json).

## Matrix-authored transforms

A glTF node may supply local TRS values or a column-major `matrix`. The importer
converts supported matrix-authored nodes into editable local TRS while preserving
the hierarchy, mesh bindings and inverse bind matrices. Matrix-authored skeleton
ancestors are supported; a node directly targeted by animation must use TRS.
The [glTF transform specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#transformations)
defines these source constraints.

The matrix must have an exact affine last row `[0, 0, 0, 1]`, finite values,
translation within ±1 billion meters, and positive column scales no greater than
1 billion. Normalized basis columns must be orthogonal within `1e-6`; their
determinant must be positive and within `3e-6` of one. Reconstructed basis
columns must agree within `1e-6` times their respective scale. These bounds
account for floating-point export error. Deviations within them are represented
by a nearby TRS transform; arbitrarily tiny shear cannot be distinguished from
numerical export error. General shear-preserving transforms remain unsupported.

Reflections, zero scale, shear beyond the stated tolerance, perspective, mixed matrix/TRS properties and
animated matrix nodes are rejected with import errors. A matrix representing a
proper 180-degree rotation is supported, including a diagonal matrix with two
negative axes. Import reports each converted node. This adds no affine/shear
authoring component or physics-shape support.

## Components

| Component | Required fields |
| --- | --- |
| `StaticMesh` | `asset`: immutable package hash; `primitive`: zero-based cooked primitive index; `visible`: boolean. |
| `PbrMaterial` | `base_color`: three linear RGB factors; `emissive`: three linear RGB factors; `metallic`, `roughness`: scalars; `double_sided`: boolean. All numeric material factors are in [0,1]. |

An entity cannot combine `StaticMesh` and the older `MeshRenderer`. `PbrMaterial` can override an imported primitive or shade the built-in box. Without an explicit override, imported geometry uses its cooked material. A legacy box without PbrMaterial retains the earlier Lambert/ambient preview appearance.

`world.describe` supplies the current build's command and component schemas. Import/asset-file errors use `-32050`; ordinary malformed component/transaction requests retain their existing codes. A reference can be authored before its package is available, but observation/runtime creation validates and resolves the package and primitive. Runtime creation freezes geometry and material values with the authored revision. Later authored edits do not alter that running state.

## Initial supported profile

- glTF 2.0 JSON and GLB, with embedded GLB buffers, base64 data buffers, or external buffers beneath the source directory.
- Static indexed or non-indexed triangle lists, POSITION, normals and optional first UV set; strided accessors are supported. cgltf decodes supported accessor representations before cooking. Missing normals generate flat triangle normals and a diagnostic. Authored tangents are validated/preserved; missing tangents are generated with MikkTSpace when UV0 is present.
- Positive-scale local TRS hierarchies and normalized rotations, mesh instances and multiple primitives/materials. Static matrix-authored nodes are accepted when they decompose into the supported TRS profile; see the transform policy above.
- Opaque core metallic/roughness base-color, metallic, roughness and emissive factors, with double-sided rendering.
- PNG (8-bit output, including palette/grayscale inputs) and JPEG texture images from GLB buffer views, base64 image data URIs or relative files beneath the source directory. Referenced primitives must supply TEXCOORD_0. Normal maps use linear tangent-space RGB with a validated/generated tangent frame.
- Base-color and emissive RGB sampled as sRGB; metallic/roughness channels B/G and occlusion channel R sampled as linear data. Factors multiply the samples. Occlusion strength interpolates between unoccluded and sampled values, and affects the ambient diffuse term only.
- Repeat, clamp and mirrored-repeat addressing, nearest/linear magnification, all six glTF minification modes. Missing samplers default to repeat and linear/trilinear filtering. Non-mip samplers restrict the texture view to level zero.
- Complete RGBA8 mip chains, area-box filtered during cooking. sRGB RGB channels are decoded before filtering and re-encoded afterward; alpha stays linear. Odd image edges are included. No vertical image flip: glTF UV (0,0) addresses the upper-left texel.

16-bit PNG, HDR images, KTX/Basis/WebP, texture transforms, morph targets, compression, required extensions, extended material models, alpha blending, additional UV sets, sparse indices, non-triangle-list modes, unsupported matrix forms and mirrored/zero TRS scales are rejected explicitly. Cameras/lights retain their transform nodes but are not converted to engine camera/light components; this produces a diagnostic. Sparse attribute unpacking is delegated to cgltf but has not yet received a dedicated Poima fixture. Do not infer general glTF conformance from the current fixture set.

### Preserve rigid vertex colors

Pass `"vertex_colors": "preserve"` to `asset.source.inspect` and
`asset.import` to preserve one rigid glTF `COLOR_0` stream. Poima accepts
linear RGB or RGBA float and normalized unsigned 8- or 16-bit channels in
[0, 1]. RGB supplies alpha 1. RGB multiplies the material base color and
base texture in linear space. With a masked material, alpha multiplies the
opacity factor and base texture alpha before the cutoff in the camera and
shadow passes. Opaque materials ignore vertex alpha.

A colored primitive cooks as part of an immutable `poima.model.v6` package,
with a linear RGBA entry for each final vertex. Per-corner differences survive
normal and tangent generation. Model inspection reports the stream role,
format and vertex count. Exports carry the cooked model and require the
`model_vertex_colors` runtime capability. The Vulkan renderer uploads 16
bytes per tinted vertex within a 128 MiB logical residency budget and reports
the retained payload as `renderer.asset_vertex_color_resident_bytes` in
the preparation profile. Weighted meshes and color sets beyond `COLOR_0`
remain outside this import profile. FBX preservation uses the separate
[authored-data convention](FBX_IMPORT.md#supported-import-profile).

This strict profile is intended to grow. Broader transforms/materials, compressed GPU formats and streaming remain required work. [Material authoring](MATERIAL_AUTHORING.md) adds independent image imports, texture-slot overrides, sampler/strength editing and effective inspection. Asset workflows target Poima’s own authoring model and standard interchange formats. Users must have appropriate rights to imported source assets.

When generating missing tangents, glTF import uses the same narrow collapsed-UV
fallback as FBX. An invalid generated frame can receive a deterministic
orthogonal tangent only when its triangle has exactly zero UV area, nonzero
finite geometric area, a valid normal and no normal map. A diagnostic identifies
the primitive and repaired-corner count. Source geometry, normals, UVs, skin
weights and valid generated frames remain intact. This does not recover UV
direction or normal-map fidelity: repair the source UVs before adding a normal
map. Invalid authored tangents, invalid normal-mapped frames and invalid frames
on noncollapsed UV triangles remain errors. Direct generic tangent generation
keeps its strict default; this is an explicit importer policy.

## Storage, limits and recovery

The model package is versioned: eight-byte ASCII `POIMAM03`, a little-endian uint32 metadata length, a little-endian uint32 binary length, UTF-8 JSON metadata, then packed geometry followed by RGBA8 mip chains. Each primitive stores interleaved little-endian float32 position/normal/UV/tangent XYZW (48 bytes per vertex), followed by uint32 triangle indices. Metadata contains counts, material factors, nodes, roots, diagnostics, five texture references/samplers, normal scale, UV availability, image color spaces/mip sizes, the geometry byte boundary and importer identity. Decoding checks the version, lengths, counts, finite values, normalized normals/quaternions, tangent frames, indices and acyclic hierarchy and mip lengths/dimensions, sampler enums and map color spaces before exposing the model. Existing `POIMAM01`/`POIMAM02` packages remain readable; new imports use version 3 and receive new content hashes even when the source is unchanged.

The filename hash covers the exact package bytes. Loads verify it before decoding. Imports stage and flush a package before atomic publication, and refuse to overwrite an existing corrupt package. A leftover `.pending` is not an asset. As with the world store, power-loss directory durability is not yet qualified. No automatic asset garbage collection is implemented. Keep the world's `.assets` directory with the world when moving/backing up a project; removing the original glTF source does not prevent loading an already-cooked model. Preserve sources separately for future reimport/upgrades.

Initial limits are 128 MiB cumulative source/external-file reads, a separate 128 MiB cgltf allocation budget, 10,000 source nodes/meshes/primitives, 50,000 accessors, one million cooked vertices, three million indices, 8 MiB cooked metadata and 64 MiB per package. Observation/runtime construction allows 256 MiB of referenced package bytes, loading each package once for that construction; independent image packages share that budget. The existing world cap remains 10,000 entities/16 MiB. These bound individual stages; they are not a hard total process-memory cap or a qualified production content budget. Decoding and geometry copies consume additional memory.

Texture limits are 32 MiB encoded bytes per image, 4096 per dimension, four million pixels per image, 256 cooked image/color-space variants, and 32 MiB combined cooked mip bytes per model. The decoder uses a separate 128 MiB allocation budget. One source image used for both color and data maps cooks into separate sRGB and linear mip chains; uses with the same source/color space share an image. GPU uploads have a separate initial 256 MiB texture-data cap per renderer context. GPU allocation overhead is additional; these limits are temporary and do not establish production scalability.

External buffers and image files must remain under the source directory; network resources are not fetched. Geometry and metadata stay separate from authored JSON. Sources are read only. The immutable store is reserved against capture-output writes.

## Initial PBR renderer

The Vulkan path uses indexed GPU vertex/index buffers and shares uploaded geometry, textures and binding sets across instances within a renderer context. Per-frame camera/view data uses a constant buffer; model/normal transforms and material factors fit in 128-byte draw push constants. The shader uses a GGX normal distribution, height-correlated Smith visibility, Schlick Fresnel and Lambert diffuse, followed by simple Reinhard display mapping and sRGB output. Roughness is clamped to 0.045 for finite highlights.

Lighting supports [authored directional/point/spot sources, ambient fill and exposure](LIGHTING.md), with the old fixed source retained for scenes without authored lighting. Optional [shadow maps](SHADOWS.md) now provide direct-light visibility. There is no sky/IBL, reflection probe, GI or HDR presentation. Metallic surfaces can therefore be dark outside the direct highlight. Draws are serial and individually submitted; this is geometry reuse, not hardware-instanced batching. The player still waits for GPU completion every frame. No scene performance target or next-generation visual-quality claim is established by this baseline.

## Verification

[Evidence](evidence/m2-static-assets.json) records native Linux/Windows import results, cooked IDs, failure cases and GPU observations. Tests cover GLB/external/base64 equivalence, source-independent reload, preview/retry/rollback, hierarchy/material edits, corruption rejection, flat-normal generation and SHA-256 known answers. The Vulkan test compares actual material pixels with an independent scalar reference, checks front/back faces, preserves a frozen runtime material during authored edits, and reopens the scene after deleting its import sources. A [material grid](evidence/m2-material-grid.png) shows the initial direct-light response; it is not a target for the finished engine's graphics.

Native Linux graphics, production-size content, arbitrary third-party glTF assets and the excluded profile features remain unqualified.


[Texture evidence](evidence/m2-textures.json) extends the original checks with native Linux/Windows source-form equivalence, JPEG decoding, mip/color-space validation, v1 package compatibility, rejection cases and native NVIDIA/AMD captures. `tests/texture_native.cpp` checks linear/sRGB filtering and odd-dimension edge contributions; `tests/texture_capture.py` compares material pixels to scalar expectations and checks UV orientation, sampling modes, mip use, source-independent reload, frozen runtime ownership and a 120-tick textured player replay. These tests use synthetic original fixtures rather than claiming arbitrary third-party content coverage.

[Normal mapping and per-object texture overrides](MATERIAL_AUTHORING.md) extend this contract, with separate [evidence](evidence/m2-material-authoring.json).
