# Visibility and render diagnostics

Poima 0.0.12 adds conservative CPU frustum culling for the camera and each shadow view, submitted-draw counters, and optional CPU/GPU timing. These are exposed through native capture/play operations so an agent can relate an image to the work that produced it. They do not establish a production frame-rate target.

The later [native profiler](PROFILER.md) retains scoped CPU events and separate GPU duration observations for shared agent/editor inspection. The aggregate report below remains supported.

## Request controls

`world.describe` exposes these optional parameters on `world.capture`, `runtime.capture`, `asset.animation.capture`, `runtime.play` and `player.start`. Schema revision 117 adds `draw_instancing`:

| Parameter | Default | Meaning |
| --- | --- | --- |
| `draw_instancing` | true | Combine immediately adjacent compatible geometry draws. False retains one command per visible object/view instance. See [ordered instancing](DRAW_INSTANCING.md). |
| `culling` | true | Reject bounds outside each view and trim eligible shadow index ranges. `false` submits full geometry for each eligible drawable and view. |
| `clustered_lighting` | true | Conservatively assign finite lights to view-space cells. False evaluates the complete light table as a reference. |
| `frames_in_flight` | 2 | Integer from 1 to 2. Two bounds queued submissions; one provides a serialized reference. |
| `scene_debug_view` | `color` | Select `depth`, `shading_normal`, `motion` or `motion_validity` with `samples: 1`; see [scene products](SCENE_PRODUCTS.md) for encoding and qualification. |
| `scene_product_probes` | `[]` | Up to 64 ordered `{x,y}` pixel requests for raw depth, shading normal, motion and validity; requires a capture path and `samples: 1`. |
| `reconstruction` | `none` | Optional FSR NativeAA or fixed-ratio upscaling; requires an enabled build, `samples: 1` and the color view. See the [reconstruction contract and qualification boundary](RECONSTRUCTION.md). |
| `profile` | false | Collect aggregate render-report CPU intervals and, when supported, graphics-queue GPU timestamps. False disables these report timings; a performance capture or active profiler can independently request GPU queries. Draw counters and the player's bounded [CPU hitch diagnostics](LIVE_PLAYER.md#slow-poll-diagnostics) remain available. |

```json
{"jsonrpc":"2.0","id":1,"method":"world.capture","params":{"revision":1,"camera":"00000000000000000000000000000001","path":"build/profile.bmp","culling":true,"profile":true}}
```

These controls are observation/player options, not persistent world components. Existing revision/session/tick guards and capture destination rules still apply. Wrong types and values outside the declared bounds fail with `-32602`. Play retry receipts retain the original diagnostics; an identical retry does not rerun the player or resample timings.

The three capture operations also accept `capture_frames` (1–128, default 2). They repeatedly render a frozen snapshot without advancing simulation. `runtime.play` does not accept this option. Sparse probes now include raw and resolved scene-linear HDR; when reconstruction is enabled, their requested coordinates address the compact render input. See [probe mapping](RECONSTRUCTION.md#numeric-observations-and-diagnostics).

## Visibility decisions

Bounds are derived from all stored mesh vertex positions, or the unit box for built-in geometry. Local bounds are cached per immutable mesh for the renderer lifetime. Their transformed world-space axis-aligned bounds account for rotation, nonuniform scale and shear. Bounds are widened for float rounding, and plane tests include a conservative error margin. Touching or numerically uncertain bounds are retained.

The six planes use the actual float-rounded GPU view-projection matrix and Vulkan's `[0,w]` clip-depth convention. The camera and each directional cascade, point face or spotlight test their own frustum. Camera rejection therefore does not remove a potentially visible shadow caster. Light/caster movement and viewport resize rebuild the relevant decisions.

The camera tests conservative object bounds. Each shadow view tests the same
bounds and can trim a contiguous index range from an eligible rigid mesh.
Ordered instancing combines adjacent compatible draws after these decisions.
Renderables resolve geometry and materials before culling. Hidden components
are excluded when building the snapshot. A drawable with `cast_shadows:false`
remains eligible for the camera. `receive_shadows` controls light sampling on
the drawable's surface. [Ordered instancing](DRAW_INSTANCING.md) ·
[Shadow geometry culling](SHADOWS.md#shadow-geometry-culling) ·
[Per-drawable controls](SHADOWS.md#per-drawable-controls)

## Response

Successful capture and all returned player reports include `render_diagnostics`:

- `memory_budget`: optional per-process heap allocation estimates, dynamic budgets, device identity and sample age. See [GPU memory diagnostics](GPU_MEMORY.md) for availability and interpretation.
- `culling`, `draw_instancing`, `profile_requested`: selected options.
- `completed_submissions`: command submissions whose graphics completion and diagnostic readbacks have retired. An out-of-date presentation may still have completed GPU work, so this is distinct from presented frames.
- `frame_execution`: configured limit, submitted/outstanding/peak counts, slot/drain/device-idle wait counts and the presentation retirement policy.
- Native `frame_execution.renderer_id` identifies the context.
  `last_completed_submission_id` stays null until the first retirement.
  Together they identify `last_draws` and can be matched to an overlapping
  [profiler capture](PROFILER.md#correlate-a-frame).
- `last_draws`: counts for the last completed submission, not lifetime totals.
- `light_assignment`: selected path, grid and buffer bounds, and actual GPU candidate counts when available. Unsampled candidate statistics are null.
- `cpu`: timing summaries for scene preparation, command recording, the render call and blocking completion waits.
- `gpu`: timestamp availability, valid bits, nanoseconds per tick, dropped samples, interpretation detail, and pass summaries.

`last_draws` fields:

| Field | Meaning |
| --- | --- |
| `objects` | Renderable snapshot objects. |
| `camera_draws`, `camera_culled` | Submitted camera object instances and rejected object bounds; their sum equals `objects`. |
| `camera_batches` | Actual camera geometry draw commands in the completed submission. |
| `shadow_batches` | Actual shadow geometry draw commands summed across shadow views. |
| `camera_triangles` | Triangles submitted to the camera. Back-face/depth rejection can reduce rasterized work further. |
| `mesh_lod` | Selected tier counts and the first 64 LOD-enabled entity decisions in draw order. Present when the submission has an authored [rigid mesh LOD chain](MESH_LOD.md). |
| `shadow_views` | Active depth views for this camera/light configuration. |
| `shadow_candidates` | Eligible visible cast-enabled drawable/view pairs before shadow-frustum rejection: cast-enabled snapshot objects × active `shadow_views`. Equals `objects * shadow_views` when all snapshot objects cast. |
| `shadow_draws`, `shadow_culled` | Submitted and frustum-rejected eligible object/view pairs; their sum equals `shadow_candidates`. Cast-disabled drawables are neither submitted nor counted as rejects. |
| `shadow_triangles` | Actual triangle instances submitted across active shadow views after index-range culling. |

Draw counters describe scene objects; the optional fullscreen sky triangle is excluded. Its GPU work is included in `opaque`.

Each timing summary contains `samples`, `min_ms`, `mean_ms`, `max_ms` and `last_ms`. An unsampled timing has zero samples and null values, not a fabricated zero duration. Summaries are bounded aggregates; the response does not emit a per-frame trace.

## Timing boundaries and limitations

CPU measurements use the native monotonic clock:

- `prepare`: building draw data, bounds/visibility and any initial or newly required geometry/texture upload waits. Captures prepare once; a player prepares at initialization, during play and for final capture.
- `record`: command recording and closing, excluding submission/presentation/wait and preceding scene preparation.
- `render_call`: slot reuse, acquire, recording, submit/present and any required completion wait. It excludes simulation, snapshot extraction before `update_scene`, event handling and image file encoding. It is not an end-to-end game frame time.

- `completion_wait`: actual blocking waits for an occupied slot or an explicit graphics drain. Already completed submissions add no wait sample.

GPU measurements use 64-bit Vulkan timestamps on the same graphics queue. Availability is checked using the device period and selected queue's valid bits. Durations use the valid-bit mask; a CPU interval long enough to make wrap ambiguity possible is discarded. Each slot owns its query/readback storage. Readback occurs after that submission completes; ordinary retirement polls, while slot reuse and explicit drains may wait. Unsupported queues report unavailable timing while rendering and CPU profiling remain usable. `samples_dropped` reports unavailable/ambiguous completed samples rather than reusing prior values.

GPU intervals:

| Summary | Approximate included work |
| --- | --- |
| `skinning` | Frame-uniform upload and skinning dispatch. |
| `light_assignment` | Light-table upload, candidate assignment and the GPU copy of counts for diagnostics. CPU mapping/scanning is outside this interval. |
| `shadows` | Shadow clears/draws and transition to sampling. |
| `opaque` | Main target/depth clears, optional procedural sky, and opaque draws. |
| `post` | Translucent sprites, linear MSAA resolve, scene output mapping, UI/overlays, optional image readback copy, and transition for presentation. Capture frames include a copy that ordinary player frames lack. |
| `total` | The complete timestamp span, excluding swapchain acquire, presentation completion, CPU simulation and file writing. |

The start stamp uses top-of-pipe and later boundaries use bottom-of-pipe. These are approximate intervals on an overlapping GPU pipeline, not isolated shader costs. Timestamps themselves add synchronization/measurement overhead. Neither totals nor their reciprocals establish playable FPS. A two-frame capture includes cold/warm effects and the final readback; use controlled longer workloads for performance comparisons. The CPU can retain two submissions, but a cross-submission dependency still orders shared GPU scratch. This does not establish concurrent GPU frame execution or production frame pacing.

Optional reconstruction adds two timestamps for temporal input preparation and SDK dispatch. Its `diagnostics.reconstruction.gpu` duration is contained within `gpu.post`; do not add both together. The default rendering path retains its existing timestamp layout.

### Attribute the world media pass

With `profile: true`, `render_diagnostics.gpu.world_media_composite` measures
the scheduled final HDR composite for local water, atmospheric aerial
perspective and height fog. `gpu.aerial_table` measures the preceding
aerial-perspective table dispatch when that pass executes. They partition
the existing media span on submissions that execute both. The
`water_optics.world_media_gpu` and `height_fog.gpu` fields continue to
report that complete span. The media span is already part of `gpu.post`.

The final media dispatch runs the selected water, foam and fog branches
together. Its timestamp does not measure any of those branches in isolation.
Water-aware particles execute in the separate `particle_sprites` pass.
Use [detailed schedule profiling](PROFILER.md#measure-each-render-pass)
for that pass and for output, bloom and other post passes.

When the media composite executes alone, it reuses the existing timestamp
pair. The split uses one extra per-slot query only when both passes execute
and diagnostics or profiler capture requests timing. An unavailable or
out-of-order split can omit both detailed durations and increment
`gpu.world_media_samples_dropped` while retaining the valid coarse span.
The new duration fields appear only after a valid sample with
`profile: true`. A valid zero-length interval is reported as zero.
Ordinary trace-only captures record the split counters without adding
the duration fields to the CLI result.
[Windows Vulkan qualification](evidence/m2-world-media-profiler-candidate.json)

The frame aggregate keeps one `shadows` interval. An active profiler capture
can show the clear and each atlas layer separately. [Shadow view profiling](PROFILER.md#shadow-views)

The pinned NVRHI timer implementation reads 32-bit results. Poima uses its supported native-command-buffer access for these 64-bit query operations without changing NVRHI source or graphics binding state.

## Opt-in GPU water rays

Build the Vulkan renderer with `-DPOIMA_BUILD_RENDER_SMOKE=ON` and
`-DPOIMA_WATER_RAY_PROBE=ON`. The water-ray build option defaults to off.
A capable build lists the diagnostic in the `capture_diagnostics` section
of `world.describe`. Set `POIMA_WATER_RAY_PROBES=1` in the native CLI
process environment before opening the world. Keep the variable unset for
ordinary captures. When launching the Windows CLI from WSL, include
`POIMA_WATER_RAY_PROBES` without flags in `WSLENV`.

Call `runtime.capture` with 1–64 existing `scene_product_probes`, one sample
and reconstruction disabled. Leave `profile` false and stop any active
profiler trace. The renderer gathers one result per pixel on the capture
submission. Without the process opt-in or pixel requests, it adds no
dispatch, probe resource allocation or readback.

Read `render_diagnostics.scene_products.water_rays` in request order. Each
row carries `x`, `y`, and a scope of `gpu_primary_visibility_segment`.
For an active row, `direction` is a unit world-space ray. The `endpoint`
is `opaque` or `sky_limit`, `limit_m` is its distance, and `water_m` is
the cumulative distance in water over that segment. `first_interface` names
the first selected optical crossing, with `enter` or `exit`, the interface
kind (`grid`, `offshore`, `reservoir` or `sheet`), `distance_m` and
`water_before_m`. A null interface can accompany a positive water distance,
for example when the segment stays submerged or intersects a lateral
boundary that does not furnish an optical surface. When the water composite
is inactive, the row sets `active` false and the ray fields are null.

The probe reuses the composite's GPU water traversal, depth and frame
constants for the primary segment. Bent transmission, refraction acceptance,
and complete boundary sequences are outside this observation. [Native control evidence](evidence/gpu-primary-water-ray-prototype.md)

## Rigid world asset uploads

Vulkan preparation determines camera and shadow demand before acquiring
GPU geometry for rigid world meshes with nonempty immutable indexed geometry.
A camera draw needs geometry and material bindings. A shadow-only draw needs
geometry, and an alpha-cutout caster also needs its material bindings. A
selected shadow layer counts as demand even when its depth may be reused.
GPU visibility candidates also count as camera demand because their visibility
is resolved after preparation.

The deferred path applies to ordinary world meshes, including rigid foliage.
Skinned meshes, streamed geometry, displacement, camera-relative and
foreground draws, and fallback geometry retain their existing preparation
paths. This changes when render resources are acquired. Scene loading,
asset validation, and cache lifetime keep their existing semantics.

To inspect cold uploads, start [a native profiler capture](PROFILER.md)
before the renderer's first preparation. In the exported trace, sum
`renderer.asset_upload_batches`, `renderer.asset_upload_payload_bytes`,
`renderer.asset_upload_meshes`, and `renderer.asset_upload_textures` across
completed upload batches in each controlled interval. A cache hit or an
interval with no completed batch emits no upload counter. Use a fresh renderer
for each cold comparison and keep it alive across a reveal and a warm repeat
to distinguish delayed uploads from cache reuse. The `renderer.asset_upload`
CPU scope includes the batch recording, submission wait, and cleanup.
The counters describe the whole imported-asset batch, including resources
shared across draws.

### Immutable geometry pages

The Vulkan renderer shares buffer pairs across eligible unweighted indexed
meshes. A snapshot enables page allocation when it refers to at least eight
distinct meshes that fit, counting authored LOD alternatives and foreground
meshes. New uploads still follow camera and shadow demand. Each pair can
hold up to 1 MiB of vertices and 512 KiB of indices, with at most 16 pairs
and 24 MiB of logical capacity held by the geometry cache. A small snapshot,
an oversized or weighted mesh, or exhausted page capacity uses dedicated
buffers for new uploads. Cached buffers keep their original layout.

Starting with 0.0.480, a new pair is sized from the current mesh and the
eligible retained meshes still missing from the geometry cache. The
estimate includes potential LODs. When one buffer would exceed its maximum,
the renderer scales the demand for the other buffer in proportion. Each
role still fits its largest eligible mesh. The renderer adds 25% headroom
up to 64 KiB per buffer, rounds up to 256 bytes, and applies the maxima.
Above 4,096 retained mesh identities the renderer uses the full pair sizes
from 0.0.479. Page sizes stay fixed after creation. Repeated small additions
can fill the 16 page slots sooner and send later meshes to dedicated buffers.

Uploads append to unused spans. Removing one mesh releases its slice from
the cache's live-byte count. Its old span remains written until the entire
pair retires. The cache drops an empty page and Vulkan work can retain its
buffers until submitted uses complete. Buffer capacity counts exclude
dedicated geometry, command-list retention, and driver allocation overhead.
Dynamic streamed draws keep their separate frame-local limits of 128 draws,
including at most two mutable draws, 4 MiB of vertices, and 1 MiB of indices.
Native code that includes the
installed render schedule headers must rebuild for the new
`DrawInputs` layout.

With the native profiler active, `renderer.asset_geometry_pages` and
`renderer.asset_geometry_page_reserved_bytes` report current cache-owned
page pairs and their requested capacity. The `renderer.asset_geometry_page_written_bytes`
counter tracks append positions and `renderer.asset_geometry_page_live_bytes` counts
slices still in the cache. `renderer.asset_geometry_pages_retired` is emitted
when an empty pair leaves the cache. Compare these counters with successful
buffer creations and imported upload payload to distinguish fewer buffer
creations from smaller allocations or less data copied.
[Preparation profiling](PROFILER.md#measure-scene-preparation)

The [focused fixture](../tests/geometry_pages_capture.py) compares
direct and indirect camera output, masked shadows, foreground, replacement
and last-owner retirement with a retained renderer. Run each adapter first
on 0.0.477 and then on 0.0.479, passing the baseline `evidence.json` printed
by the first invocation to the second. For example, with Windows paths
supplied from WSL:

```sh
python3 tests/geometry_pages_capture.py "$BASELINE" --output "$BASELINE_OUTPUT" --windows-interop --gpu 0 --lighting-path forward
python3 tests/geometry_pages_capture.py "$CANDIDATE" --output "$CANDIDATE_OUTPUT" --windows-interop --gpu 0 --lighting-path forward --baseline "$BASELINE_REPORT"
```

Use the Khronos validation layer for the fixture. The
[traversal workload](#terrain-and-foliage-traversal-benchmark) and its
[analysis script](../tests/terrain_foliage_traversal_costs.py) compare
the per-take counts, requested capacity, and preparation timings.
Pass completed take directories from the same adapter and lighting
path in run order, using the unchanged workload manifest.

```sh
python3 tests/terrain_foliage_traversal_costs.py "$OUTPUT/workload.json" "$TAKE_1" "$TAKE_2" "$TAKE_3" "$TAKE_4"
```

[0.0.479 measured results](evidence/m2-immutable-geometry-pages-479.json)

The [page sizing fixture](../tests/geometry_page_sizing_capture.py) extends
the same comparison with an overflow page, last-owner retirement, and
reattachment on a retained renderer. Run it first against 0.0.479 without
baseline flags to obtain `GROWTH_REPORT`. For each adapter, pass this report
and the original 0.0.479 report from `geometry_pages_capture.py` above.

```sh
python3 tests/geometry_page_sizing_capture.py "$BASELINE" --output "$GROWTH_OUTPUT" --windows-interop --gpu 0 --lighting-path forward
python3 tests/geometry_page_sizing_capture.py "$CANDIDATE" --output "$CANDIDATE_OUTPUT" --windows-interop --gpu 0 --lighting-path forward --baseline "$BASELINE_REPORT" --growth-baseline "$GROWTH_REPORT"
```

[0.0.480 measured results](evidence/m2-sized-geometry-pages-480.json)

## Submission and presentation lifetime

Completed counters and readbacks belong to their original submission. A hosted viewport report polls completion; a capture or final standalone/player report drains pending graphics work. Submitted work is not necessarily presented or scanned out.

Acquire semaphores, completion tracking, timestamps and diagnostic readbacks belong to bounded frame slots. Present-finished semaphores belong to swapchain images. Where supported and enabled, maintenance1 present fences guard presentation teardown. Other devices use bounded idle compatibility cleanup during resize/shutdown; the reported policy explicitly does not claim formal presentation-completion proof. No retired swapchain generations accumulate.

Normal warmed frames avoid device-wide idle waits. Existing geometry, texture and font uploads can still wait, as can lifecycle cleanup. `device_idle_waits` includes those calls; two slots alone do not eliminate streaming stalls or guarantee higher frame rates.

[Scene particles](PARTICLES.md) and [local water](SHALLOW_WATER.md) upload
visible quad geometry in `render.pass.stream_geometry` on the graphics
command list. Changing water retains its immutable palette binding. Each
completed frame slot can reuse its vertex and index buffers. The per-frame
limits are 4 MiB of vertices and 1 MiB of indices. Starting with 0.0.355,
`last_draws.streamed_draws`, `last_draws.streamed_vertex_bytes` and
`last_draws.streamed_index_bytes` report the submitted geometry payload on
the most recent completed frame. The byte counts exclude buffer capacity and
material textures. The profiler reports
`renderer.streamed_geometry_draws` and `renderer.streamed_geometry_upload_bytes`
for the upload. The water replay checks both effects in one frame and compares
the idle-wait counts with those of the closed gate.

Textured scene particles use a frame-slot instance upload before the
`render.pass.particle_sprites` HDR pass. `last_draws.sprite_instances` reports
the submitted sprites. `last_draws.sprite_batches` counts consecutive runs
sharing one texture in the global depth order. The instance packet includes
the selected sprite-sheet texel bounds and uses a 64-byte stride, with a
maximum of 4,096 instances per frame.

## Evidence and reproduction

The [frame-retirement evidence](evidence/m2-frame-retirement.json) records one/two-slot parity, stable-resource idle counts, changing-frame attribution and strict Vulkan validation on both laptop GPUs. Reproduce the native owned-window fixture after building `poima-frame-execution-test`:

```sh
python3 tests/frame_execution_capture.py build/windows-runtime/poima-frame-execution-test.exe --windows-interop --output build/frame-execution --gpu 0
```

This command does not install or enable the Khronos layer automatically. Qualification enabled it explicitly, including synchronization validation. The fixture checks 49 changing submissions per mode through original-frame profiler attribution, alongside resize, hide/show, recreation and readback parity. Its short interleaved-view timing distributions are observations, not a sustained game benchmark.

```sh
python3 tests/culling_capture.py build/windows-runtime/poima.exe --windows-interop --output build/culling-capture --gpu 0
python3 tests/culling_capture.py build/windows-runtime/poima.exe --windows-interop --output build/culling-capture --gpu 1
python3 tests/player_contract.py build/windows-runtime/poima.exe --windows-interop --authored-lights --shadows --profile --output build/culling-player --gpu 0
```

The correctness fixture has 245 renderables, including 240 distant boxes, an offscreen shadow caster, a near-plane intersection, a sheared hierarchy and an imported receiver. Culled/unculled and profiled/unprofiled images must agree exactly. A moving runtime caster must also preserve parity. Draw-counter identities and actual GPU timing availability are checked. The player test compares a culled 371-tick replay against an unculled independent headless replay/capture. Native tests check all clip planes, boundary/enclosing cases, perspective depth and 10,000 affine transforms against float-rounded corners.

See [recorded evidence](evidence/m2-render-diagnostics.json). Draw reductions in this constructed offscreen fixture are not a representative shipped-game speedup. Representative game workloads and broader hardware tiers remain unqualified.

The [typed pass schedule](RENDER_SCHEDULE.md) validates the resources used by these operations before recording and exposes per-pass CPU scopes through the profiler. Its [qualification evidence](evidence/m2-render-schedule.json) compares the executable schedule against the preceding renderer on both laptop GPUs.

### Terrain and foliage traversal benchmark

The [traversal script](../tests/terrain_foliage_traversal.py) authors a
640 × 384 m heightfield with 60 tiles and three detail tiers, scatters
1,057 rigid plants, and checks terrain collision and camera poses through
the world service. Capture mode runs the same route from a fresh session
and retains the Vulkan renderer across all 17 samples. The camera moves
64 m in 48 fixed ticks between distinct positions over an 896 m round
trip. Each stop requests one 960 × 540 capture, including a warm repeat
at each end and a return to the starting position.

The 0.0.476 benchmark uses the archived 0.0.474 and 0.0.475 Windows
executables, with SHA-256 prefixes `ad95e7540fc7` and `60809533804f`.
Use the same authored output for all four captures below. Set `BASELINE`
and `CANDIDATE` to the matching Windows executables with their runtime
files, and `OUTPUT` to a new directory on a Windows drive. These commands
are for WSL. When running Python on Windows, omit `--windows-interop`.

```sh
python3 tests/terrain_foliage_traversal.py author "$CANDIDATE" "$OUTPUT" --windows-interop
for binary in "$BASELINE" "$CANDIDATE"; do
  python3 tests/terrain_foliage_traversal.py capture "$binary" "$OUTPUT" --windows-interop --gpu 0 --lighting-path forward
  python3 tests/terrain_foliage_traversal.py capture "$binary" "$OUTPUT" --windows-interop --gpu 1 --lighting-path deferred
done
```

For the validated comparison, enable `VK_LAYER_KHRONOS_validation` and
`VK_LOADER_DEBUG=layer` in the Windows process environment before capture.
Each capture prints its output directory. Pass the baseline and candidate
directories for each adapter to the [comparison script](../tests/terrain_foliage_traversal_compare.py).

```sh
python3 tests/terrain_foliage_traversal_compare.py "$OUTPUT/workload.json" \
  --pair "$AMD_BASELINE_RUN" "$AMD_CANDIDATE_RUN" \
  --pair "$NVIDIA_BASELINE_RUN" "$NVIDIA_CANDIDATE_RUN"
```

The script retains per-sample capture reports, wire traffic, and upload
counters. Compare images, camera poses, and draw counters for each sampled
position before interpreting timing. On this route, 0.0.475 shifts work
from the first view to later reveals. On each adapter, cold upload payload
drops from 1,311,556 to 379,780 bytes, and the seven subsequent outbound
samples upload 53,904–193,920 bytes each. In those seven samples, CPU
preparation takes 7.9–19.8 ms on AMD forward and 2.4–5.1 ms on NVIDIA
deferred. Baseline ranges are 4.4–10.5 ms and 2.5–4.3 ms. The 0.0.475 upload
scope itself takes 0.42–1.49 ms across those samples. Both versions report
zero imported uploads across the warm repeats and the return. The whole
route uploads 1,496,356 bytes in 0.0.475 and 1,514,692 bytes in 0.0.474.
The capture call also includes readback and image output. These samples
leave continuous frame pacing, memory residency, and shipped-game
performance unqualified.
[Measured results and executable identities](evidence/m2-terrain-foliage-traversal-476.json)

## Opt-in Vulkan pipeline cache

`capabilities` reports `vulkan_pipeline_cache` for builds with the Vulkan
renderer. Set `POIMA_VULKAN_PIPELINE_CACHE_DIRECTORY` to an existing absolute
directory you control before launching the owner. Use an application cache
directory outside a project, save directory or export. With the variable
unset, the renderer uses NVRHI’s in-memory cache without filesystem access.

The renderer borrows the cache from the owning NVRHI device. It reads at most
16 MiB of driver data plus a small Poima header before any renderer pipeline is
created. The file key includes the Poima version, a checksum of the built-in
SPIR-V modules, Vulkan API and driver versions, the vendor and device IDs, and
the pipeline cache UUID. Vulkan validates and indexes its opaque pipeline
records, including their shader modules and layouts. The renderer creates
pipelines on demand.

An opted-in `render-smoke` or `runtime.capture` reports
`vulkan_pipeline_cache.seed_status`, `key`,
`seed_bytes` and `startup_ns`. The startup time covers the cache read, validation
and insertion. `merged` records successful Vulkan cache import. A pipeline
may still compile on its first use. Missing, corrupt, oversized, incompatible
or driver-rejected data falls back to an in-memory cache. An invalid or
unavailable directory leaves caching in memory.

On healthy shutdown after a completed render submission, a nonblocking lock
serializes writers sharing one key. A writer merges compatible data already
published by another owner. It flushes and atomically replaces the cache from a
fresh staging directory beside it, with the latest valid file retained on write failure.
An unchanged file is left alone. Close may read another file and write a
replacement, with the same payload bound. The empty lock file can remain
between sessions. Clear cache files while renderers using the directory are
closed. Older key files can accumulate and are safe to remove.

Evaluate startup with fresh owners for an absent application cache, a valid
cache from a naturally closed owner, and a disabled application cache control.
Keep the scene, shaders, driver and adapter fixed. Record the driver cache
conditions separately. Measure individual Vulkan `vkCreate*Pipelines` API
calls, cache startup I/O and time to first presented frame. Capture image
checks and Vulkan validation apply independently of the timing comparison.

For a controlled run, set `POIMA_VULKAN_PIPELINE_TRACE=1`. The NVRHI Vulkan
compute and graphics calls emit a line to stderr with pipeline kind, native
API wall nanoseconds, Vulkan result, feedback flags, and driver duration when
feedback is valid. The application cache-hit flag comes directly from Vulkan.
A missing flag alone cannot establish driver-cache state.

The [Windows qualification record](evidence/vulkan-pipeline-cache-windows.md)
covers the 0.0.505 candidate on AMD and NVIDIA, including capture parity,
cache recovery, and the scope of the startup measurements.

### Compare primary optical entry with opaque depth offline

Use `tools/water_optical_depth_audit.py` to review paired native probes
from one successful capture. Save the original `runtime.capture`
parameters as `capture_request` and its native result as `capture_reply`
in a JSON packet. Add a `provenance` object with the original BMP's
`frame_sha256` and the capture owner's executable hash, authored world
hash and cooked asset IDs when available. The checker verifies the BMP
hash and carries the other identities through as supplied metadata.
Optionally set `witness_pixels` to an array of `[x, y]` pixels to select
a subset or check whether those pixels were sampled.

```sh
python tools/water_optical_depth_audit.py capture-packet.json \
  --frame original.bmp --output optical-depth.json
```

The checker validates the request and receipt for one single-sample,
unreconstructed runtime capture. It unprojects opaque depth at the exact
pixel center with the returned perspective lens and camera transform,
then checks the native primary ray direction and opaque limit. Distances
are metres along the sightline. A negative `entry_minus_opaque_m` puts the
first selected enter interface before the opaque endpoint. Reported
near-equality includes a conservative float-depth tolerance. A sky ray
has no opaque comparison. Exits, wet segments without an optical
interface, inactive water and unavailable pixels are recorded separately.

The primary diagnostic is limited to the segment the renderer actually
traversed. A missing interface gives no distance to water behind the
opaque endpoint. These records do not identify opaque entities or
explain a color, reflection, refraction or shading artifact. A pixel
missing from the original capture needs a new instrumented capture;
adjacent depth probes and collider hits cannot substitute for it.
