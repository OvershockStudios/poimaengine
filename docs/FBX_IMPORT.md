# FBX models and separate animation clips

`asset.import` accepts `.fbx` sources through the bundled, pinned MIT-licensed
ufbx parser. Import, inspection and animation sampling work through the same
headless service as glTF. Cooked models use the existing content-addressed
packages and editable hierarchy/rig instances; no source application is needed
at runtime.

## Import a character

Open `poima world build/character.world.json`, then send:

```json
{"jsonrpc":"2.0","id":1,"method":"asset.import","params":{"source":"../characters/character.fbx"}}
```

Paths are absolute or relative to the world document. The result reports the
asset hash, cooked bytes, geometry/hierarchy/skin/animation counts and import
diagnostics. Import does not change the authored revision. Use
[`asset.inspect` and `asset.instantiate`](ASSETS.md) to inspect and create an
editable instance, then the [runtime animation API](RUNTIME_ANIMATION.md) for
playback.

### Import geometry with neutral materials

Add `"fbx_geometry_only": true` to `asset.import` when you want to assign
materials yourself. It keeps the FBX hierarchy, mesh slots, UVs, skins, and
animation takes within the existing import profile. The engine gives each
primitive a neutral matte material and leaves its source textures unbound.
It does not look up either relative or absolute texture paths from the FBX.
Import your images separately and [assign them to the
material](MATERIAL_AUTHORING.md#override-texture-slots).

Use the same option on `asset.source.inspect` if you want its model
fingerprint to guard the geometry-only import. The option defaults to
`false` and applies to the FBX base source. Animation donors retain the
standard dependency and material checks. The desktop File menu exposes
**Import FBX geometry…**.

## Import static meshes with spare UV sets

A static FBX with no skin deformers or animation bindings can include up
to 16 UV sets. An empty exporter take keeps its existing hold clip. Poima uses the primary coordinate stream selected by ufbx
and cooks the same single UV stream the renderer already consumes.
Use `asset.source.inspect` to see the selected set name or unnamed
default, its source index and the number of extra sets omitted.
The report labels up to 32 distinct meshes. The importer identity
ends in `/static-primary-uv-1` when this rule applies. The same
selection diagnostics remain available in the cooked asset.

For material import, each texture connection on a used material
must be a direct file texture with an omitted or empty UV set name or a
unique exact match to the primary name. A named alternate, unknown
or ambiguous binding is rejected. Connections to layered,
procedural or fallback textures are rejected when their UV binding
cannot be verified. Use `fbx_profile_diagnostics: true` to locate
the source node and material slot for a rejected binding.

Geometry-only import explicitly leaves source material connections
unbound. It retains the primary coordinates so you can assign
materials that use those coordinates in Poima.

[ufbx mesh reference](https://ufbx.github.io/reference#struct-ufbx_mesh).

## Compose separate clips

Add up to 32 animation sources to the base import:

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "asset.import",
  "params": {
    "source": "../characters/character.fbx",
    "animations": [
      {"source": "../characters/idle.fbx", "clip": 0, "name": "Idle"},
      {"source": "../characters/walk.fbx", "clip": 0, "name": "Walk"}
    ]
  }
}
```

A string path imports all takes from that source. An object can select a
zero-based `clip` and rename the selected take. A name override without `clip`
requires a single-take source. Base and appended clip names must be distinct;
explicit names handle exports whose takes all have the same default name.

Composition matches unambiguous node-name paths and normalized local rest
frames, including required joint ancestors. Equivalent meter/centimeter and
axis exports are normalized before comparison. Different bone bases,
proportions, hierarchy or missing joints require retargeting and reject; this
operation does not perform retargeting. Diagnostics report node mappings and
take selections. Geometryless animation donors are supported in this operation;
standalone animation-only packages are not yet supported.

Donor geometry and materials are validated even though only their matched
animation channels are appended. Unavailable donor textures can therefore
prevent import. The base and donor data remain immutable, and a rejected import
does not publish a partial model or change authored state.

Different bone axes at the same reference joint locations can use the explicit
[reference-frame conversion](ANIMATION_FRAME_TRANSFER.md). Its opt-in policy
requires chosen original reference poses, matching named ancestry and exactly
uniform mapped scales. It preserves target geometry and inverse binds; it
does not adapt different body proportions or solve contacts. Omit that policy
to retain the exact-skeleton behavior described above.

For differing proportions or reference stances, [explicit rotation
retargeting](ANIMATION_RETARGETING.md) uses chosen reference poses, inspected
original-model fingerprints and declared target-position/scale policies.
It preserves target geometry and binds but does not solve contacts or infer
anatomical bone correspondence. Differently named nodes can use a complete
[explicit node map](ANIMATION_RETARGETING.md#map-differently-named-nodes) with
bijective direct-parent/root correspondence; missing or extra helper segments
still reject. Inspect original takes and nodes through `asset.source.inspect`
before selecting an animation-only donor.

## Roughness and metallic textures

Starting with 0.0.161, supported metallic/roughness shader models can supply
separate scalar roughness and metalness maps. These are **linear, opaque
grayscale** PNG/JPEG images: every decoded base pixel must have equal red,
green and blue values and alpha 255. The maps must use the supported single
UV set, have no texture transform or shader graph, and share dimensions and
wrap modes when both are present.

Import packs roughness into green and metalness into blue of the existing
linear material texture. Red and alpha are 255. A missing map contributes
255 in its channel; material factors remain separate multipliers. Connected
maps with no specified factor use 1. Explicit connected factors must be scalar,
finite and within `[0,1]`. Untextured defaults remain roughness 1 and metalness
0. The importer generates the existing linear mip chain after packing; it does
not resize maps, choose a channel from a colored image or invert glossiness.

Inspect the result through `asset.inspect`, section `primitives`, including
its scalar material factors and texture slot 1. Repair a colored/transparent
source by supplying the intended opaque grayscale scalar data. Match image
extents, wrap modes and UV binding in the source material rather than expecting
automatic resampling. Missing external files use the structured
[dependency error](#repair-an-external-texture-dependency).

Transient input images and cached packed outputs share the existing 256-image
and 64 MiB decoded-image budgets. Only referenced images enter the cooked
model; packing does not serialize unused scalar inputs. Reusing a packed pair
shares its image, and a scalar input also used by another retained map remains
available. Existing image dimension/pixel limits, the 32 MiB cooked-image
aggregate and 64 MiB model-package limit still apply. These limits describe
decoded/cooked data, rather than total process memory.

This profile follows the parser's normalized roughness/metalness properties.
It does not support arbitrary source shader graphs or promise visual parity
with a particular content application.

Run the scalar-map checks after building with tests enabled:

```sh
ctest --test-dir build/headless -R '^fbx_scalar_' --output-on-failure
```

The native checks cover exact packed channels and mips, factors, shared images,
animated geometry and image-budget boundaries in ASCII and binary FBX. The
protocol checks retain rejected requests, verify unchanged authoring and
packages, repair missing dependencies, and reopen cooked content in a fresh
process with the original source path absent.

The [0.0.161 results](evidence/m2-fbx-scalar-maps.json) record Windows native
and Linux headless qualification, plus byte-identical cooked output for the
previously accepted original fixtures. Application-specific exporter coverage
and visual rendering remain separate checks.

## Locate an unsupported material

Starting with 0.0.170, pass `"fbx_profile_diagnostics": true` to `asset.import` or
`asset.source.inspect` to receive source witnesses for selected existing FBX
material rejections. Omission and `false` keep the previous error shape. The
flag is a strict Boolean, checked before source I/O; it does not expand the
accepted material profile or change successful model results.

The error remains `-32050` with its original message. Selected failures add
`error.data` with this closed versioned shape:

```json
{
  "type": "fbx_material_profile",
  "version": 1,
  "reason": "transparency",
  "feature": "opacity_or_transparency",
  "node": 1,
  "node_name": "Mesh",
  "material_slot": 0,
  "material_name": "Glass",
  "observed_count": null,
  "limit": null,
  "source_role": "base",
  "donor_index": null
}
```

`node` is the normalized original source-node index, rather than a world entity
ID. `material_slot` belongs to that node's material list, including when several
nodes share geometry. Display names are repaired to valid UTF-8 and bounded to
256 bytes; use the indices for identity. No resolved source path or raw shader
graph is returned. `source_role` is `base`, `inspection` or `animation_donor`;
only the latter has a non-null, zero-based `donor_index` into the original
`animations` request array. Donor materials are validated even when their
geometry is not retained.

| Reason | Repair direction |
| --- | --- |
| `transparency` | Supply an opaque material without connected opacity/transparency maps. |
| `advanced_feature` | Disable the named unsupported feature, including its texture connection. |
| `unlit` | Use a supported lit material. |
| `shader_model` | Convert to a supported normalized shader model. |
| `texture_slot` | Remove or explicitly convert the named unsupported texture response. |
| `uv_binding` | Bind the texture to the supported single UV set and matching name. |
| `normal_response` | Remove the custom normal response, or use a scalar response of exactly one. |

`feature` names a fixed importer property, such as `fbx.bump` or
`pbr.transmission_factor`. Counts and limits are nullable integers. For
`normal_response`, `observed_count` is the number of components, not the scalar
value: count one/limit one can still reject when that scalar is not one. For a
UV-name mismatch, unknown counts remain null. Repair the identified source
material and retry; rejection does not publish a partial model or change the
authored world, history or existing packages.

Focused method discovery exposes the shape under
`x-error-data.fbx_material_profile`. Check both type and version. This opt-in
extension is outside the frozen authoring-core contract. Other material checks,
including scalar ranges, texture-graph internals and skin/rig failures, can
retain generic errors. Existing texture-dependency data is unaffected by the
switch. Importing glTF/GLB does not gain FBX diagnostics.

Run the registered Linux headless check after building `poima` with tests
enabled:

```sh
ctest --test-dir build/headless -R '^fbx_material_profile_contract$' --output-on-failure
```

Each invocation retains a fresh UUID output directory under
`build/fbx-material-profile`. The fixture has a 180-second internal deadline,
a 210-second CTest bound, at most 1,200 calls per CLI owner and a 128 MiB
retained-output bound. To also compare a retained previous native CLI, run:

```sh
python tests/fbx_material_profile.py --binary CURRENT_CLI --legacy-binary PREVIOUS_CLI --output NEW_OUTPUT
```

`NEW_OUTPUT` must not exist. Windows native execution requires an externally
owned Windows Job; an unowned invocation rejects before starting the CLI.
The optional comparison uses two serial native owners and checks complete
successful result values, exact raw error-member bytes and all complete cooked
package bytes. It does not compare raw successful-response serialization.

The [0.0.170 results](evidence/m2-fbx-material-profile.json) separate Windows
native qualification, Linux diagnostic/legacy parity and the failed broader
Linux discovery regression gate. Original fixtures cover all seven reason
families, shared geometry/local slots, donor attribution, zero UV sets and a
UTF-8 name boundary. They do not qualify arbitrary exporters or every material
failure branch.

## Repair an external texture dependency

Starting with 0.0.155, `asset.import` and `asset.source.inspect` identify a
contained external FBX texture that could not be read. The error remains
`-32050`; its `data` has `type: "fbx_texture_dependency"` and `version: 1`:

```json
{
  "type": "fbx_texture_dependency",
  "version": 1,
  "reason": "unavailable",
  "relative_path": "textures/cloth_base.png",
  "file_bytes": null,
  "byte_limit": 33554432,
  "source_role": "base",
  "donor_index": null
}
```

`relative_path` is the original texture reference with backslashes converted
to slashes. The input reference is limited to 4,096 bytes; JSON output repairs
invalid UTF-8. Resolve it relative to the FBX file,
including when that file is an animation donor. It never supplies the resolved
source directory or an absolute OS path. The existing canonical containment
check runs before this diagnostic; unsafe references retain their rejection.

| Reason | Meaning |
| --- | --- |
| `unavailable` | File-size metadata could not be read, for example because the dependency is missing or inaccessible. `file_bytes` is null. |
| `empty` | The dependency has zero bytes. |
| `byte_budget` | The known file size exceeds the reported effective limit. |
| `read_failed` | File-size metadata was available, but opening or completely reading the file failed. |

Sizes and limits are integer bytes. The limit is the smaller of 32 MiB per
external image and the remaining existing 128 MiB source/dependency budget
for that FBX.
The decoded-image budgets and supported PNG/JPEG formats are unchanged.
`source_role` is `base`, `animation_donor`, or `inspection`; only
`animation_donor` has a non-null, zero-based `donor_index` into the request's
`animations` array. The same data schema appears under
`x-error-data.fbx_texture_dependency` in focused discovery for each method.

Restore the intended image at the listed relative path, or correct the FBX
reference and submit the import again. An oversized image needs to fit the
reported budget as well as the existing decode/material profile. Retrying the
same unavailable dependency does not repair it. No basename search, absolute
path fallback, skipped donor materials, or partial model publication occurs.
Rejection preserves the authored document, owner history and cooked packages.

Other errors, including unsafe paths, embedded images, unsupported material
features and decoding failures, can have no structured dependency data. Check
the data type/version before using these fields; the Python client's
`RpcError.data` and MCP error result preserve them.

## Inspect a composition failure

An incompatible skeleton still returns `-32050`. In 0.0.72, that rejection also
supplies `error.data` with `type: "animation_composition"`, `version: 1` and
`policy: "exact-skeleton-v1"`. Retrieve the record schema through focused
`world.describe` discovery for `asset.import`, under
`x-error-data.animation_composition`. Other import errors can have no data.

`donor_index` identifies the first incompatible entry in your `animations`
array. The report compares **normalized local rest transforms**, not inferred
bind poses or the first animated frame. It checks required skin joints and
their ancestors, plus every selected animation target and its ancestors.
Unreferenced nonskeletal nodes do not become required merely by existing.

| Issue kind | Meaning |
| --- | --- |
| `missing_joint_or_ancestor` | A required base skeleton path is absent from the donor. The base node is identified; donor identity/name are null. |
| `missing_animation_target` | A selected donor target or ancestor has no matching base path. The donor node is identified; base identity/name are null. |
| `rest_frame` | The named paths match, but at least one local translation, rotation or scale comparison fails. Both source-local node IDs and names are reported. |

Existing-node records state whether the node belongs to the required skeleton,
the animated ancestry, or both. A missing donor node cannot be classified by
donor animation membership. Node IDs are indices in the respective imported
models; they are not instantiated entity IDs. Names are display information,
with invalid UTF-8 repaired for the response. Identity matching uses the original
unambiguous hierarchy paths, which are not included in the compact response.

Frame issues report component mismatch flags and these measurements:

- Maximum absolute local translation difference, in the normalized local metre
  coordinates **before parent transforms**; this is not world displacement.
- Maximum absolute local scale difference.
- Raw absolute quaternion dot used by admission, and the separately normalized
  orientation difference in degrees. Equivalent `q` and `-q` rotations agree.

The unchanged admission limits are translation at most `1e-5`, scale at most
`1e-6`, and raw absolute quaternion dot at least `1 - 1e-10`. The normalized
angle is diagnostic; it is not a replacement acceptance threshold.

`required_base_nodes`, `checked_source_nodes` and `matched_nodes` count the
required base closure, unique examined donor nodes, and donor nodes passing
both path and frame checks. `issue_count` includes all failures for that donor,
including absent required base nodes. `issues` retains at most 64 records in
deterministic order; `truncated` explicitly identifies omitted details. The
report does not compare later donor files after the first failed composition.

The [MCP interface](MCP.md) preserves the full native error in its text and
structured tool result with `isError: true`. The [Python client](PYTHON_CLIENT.md)
preserves this payload in `RpcError.data`:

```python
try:
    result = client.call("asset.import", {
        "source": character_path,
        "animations": [{"source": walk_path, "clip": 0, "name": "Walk"}],
    })
except RpcError as error:
    report = error.data
    if (error.code == -32050 and isinstance(report, dict)
            and report.get("type") == "animation_composition"
            and report.get("version") == 1):
        print(report["donor_index"], report["issue_count"], report["truncated"])
        for issue in report["issues"]:
            print(issue["kind"], issue["base_node"], issue["donor_node"])
    else:
        raise
```

Supply an open client and your actual source paths, and import `RpcError` from
`poima_client`. Inspect the source rig/export settings or choose compatible
clips before submitting a new import. The rejected operation leaves world
state and model publication unchanged; retrying the same incompatible files
does not correct their frames. [Reference-frame transfer](ANIMATION_FRAME_TRANSFER.md)
and [rotation retargeting](ANIMATION_RETARGETING.md) require explicit policies;
automatic anatomical mapping and contact-aware retargeting remain separate work.

## Supported import profile

- ASCII and binary FBX; triangulated static or linear/rigid-skinned geometry.
- Right-handed Y-up coordinates with geometry and local translations in meters.
  Geometry/inheritance helper nodes preserve supported transforms; shear,
  mirrored and zero scale reject.
- At most four positive joint influences per vertex and 256 joints per skin.
  Additional influences and dual-quaternion skinning reject rather than being
  silently truncated or converted.
- Opaque metallic/roughness materials from the supported shader models and
  PNG/JPEG textures embedded in the FBX or contained below its source directory.
  Lambert/Phong materials receive an explicit matte-conversion diagnostic.
- One cooked UV set; generated normals when absent, normalized normals and generated
  tangents. FBX UVs convert to the image convention before tangent generation.
  On a nondegenerate triangle with exactly collapsed UVs and no normal map,
  an invalid generated tangent receives a deterministic orthogonal frame and
  an explicit repaired-corner count. Valid generated frames and geometry remain
  intact. This frame supplies no normal-map fidelity: repair the source UVs
  before adding a normal map. Mapped invalid frames still reject.
- TRS animation takes baked to linear channels with 60 Hz nonlinear resampling
  and retained dense source keys. Take starts normalize to zero. Discontinuous
  and non-transform animation properties reject.

The normal-map convention defaults to `opengl`. Set `fbx_normal_map` to
`directx` for maps with the opposite green-channel convention. This option is
for an FBX base source and applies to FBX donors in the same import; glTF keeps
its own convention. The chosen profile is part of cooked identity.

Transparent/advanced materials, layered/procedural textures, texture transforms,
multiple UV sets outside the static profile above, multiple vertex-color layers, morph/cache
deformation, subdivision, NURBS and constraints are outside this profile. Cameras and lights retain hierarchy
nodes with a diagnostic but do not become engine camera/light components.
Absolute or escaping texture references reject; automatic basename search or
external path remapping is not provided.

The default import accepts an exactly white RGBA layer as an appearance
identity and omits it with a diagnostic. For rigid primitives, pass
`"vertex_colors": "preserve"` to retain one layer of finite [0, 1] RGBA
values as authored data. The cooked stream preserves per-corner assignments
and is visible in primitive inspection. It does not supply material tint,
alpha masking, or a wind weight. Invalid attribute indices abort loading; selected parser
warnings for repaired/truncated arrays and duplicate object IDs also reject.

Selected top-level inputs total at most 128 MiB. Each parser separately bounds
its allocations and dependency reads; combined retained imported models are
bounded to 128 MiB before composition. Cooked packages retain the 64 MiB model
limit. These are input/data limits, not a total process-memory guarantee.

## Qualification boundaries

The original analytic fixtures cover both encodings, metric/axis conversion,
geometry transforms, skin bind cancellation, multiple takes, normal-map/UV
orientation, separate clips, cooked reopening and unsupported-input rejection.
Specific real-asset checks are separate evidence. Neither the parser's format
coverage nor a synthetic fixture establishes compatibility with every DCC
exporter or a general character retargeting workflow.

[Checkpoint evidence](evidence/m2-fbx-import.json) records the native Windows/Linux
checks and original-fixture Windows Vulkan captures with their source hashes.

The [0.0.155 dependency checks](evidence/m2-fbx-texture-dependencies.json)
verify missing, empty and oversized external textures, nested and Unicode
paths, donor indexing, unchanged authoring/publication on rejection, and repair
followed by source-independent cooked reopening. All nine FBX protocol tests
pass on Linux. Seven execute on Windows; invalid-byte POSIX filenames and the
whole linked-store/staging test are unexecuted there because of platform and
symlink-privilege limits. `read_failed` is source-reviewed, without a
deterministic short-read/open-race test. These checks do not qualify new
rendering or general exporter compatibility.

## Check and recover

Inspect the returned diagnostics, then page the `nodes`, `skins`, `primitives`
and `animations` sections of `asset.inspect`. Confirm the expected hierarchy,
joint counts, take names, durations and material maps before instantiation.
Use `asset.animation.sample` to inspect representative poses; a Vulkan build can
also request an isolated pose capture. Check rest, intermediate and end poses,
especially feet, hands, bind frames and normal-map orientation.

Import failures return `-32050` with a bounded diagnostic. Correct the source or
unsupported feature and retry; import does not edit the world. An existing model
staging entry is rejected without truncation. Remove only a verified abandoned
regular staging file; do not follow or overwrite links. Successful imports can
be retried to recover the same cooked identity.

Instantiating is a separate revision-guarded edit. On a stale revision, inspect
the current world and reconcile the proposed edit before submitting a new
transaction. If the result of a sent edit is unknown, retain its original
receipt and payload and follow [client recovery](PYTHON_CLIENT.md#failure-and-deliberate-recovery).
An import diagnostic or pose preview does not establish that a gameplay
controller, collision body or retargeted rig has been created.

## Reproduce the original fixtures

After a [headless build](BUILD.md), run the registered import tests:

```sh
ctest --test-dir build/headless \
  -R '^(fbx_|animation_composition_diagnostics_native$)' --output-on-failure
```

The fixtures are original analytic geometry and takes, generated locally in
both ASCII and binary encodings. The checks cover independent pose/material
expectations, composition, rejected inputs and owner recovery. They do not
download character art.

Run the structured-error protocol checks through the Python client with Python
3.10+, choosing a new output directory:

```sh
python3 tests/animation_composition_diagnostics.py \
  --binary build/headless/poima --output build/composition-diagnostics-example
```

Without an optional external source directory, five tests run and one original
character-source check is skipped. The locally generated fixtures verify known
translation, rotation and scale differences, missing nodes, error discovery,
Unicode names and same/fresh-owner recovery. Success ends with `OK (skipped=1)`
and records `passed: true` in the output's `evidence.json`. The native test also
checks threshold boundaries, deterministic truncation and unchanged successful
cooked output. Neither command downloads assets or performs retargeting.
The [0.0.72 evidence](evidence/m2-animation-composition-diagnostics.json) records
the qualified configurations and additional original-source checks.

For the Windows Vulkan path from WSL, use a fresh output directory:

```sh
python3 tests/fbx_capture.py build/windows-runtime/poima.exe \
  --windows-interop --gpu 0 --output build/fbx-capture-example
```

This compares GPU skinning, CPU deformation and separately authored expected
geometry after source deletion, then advances an instantiated rig by 30 ticks.
It records still captures and native state; it does not execute C# gameplay or
qualify frame-rate performance.
