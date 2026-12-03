# Native profiler

Poima can record bounded native CPU work, renderer GPU durations and selected resource counters. The editor and command service inspect the same session-owned capture. Profiling is opt-in and independent of authored documents, game state, saves and rollback.

## Editor

Open **Window → Profiler** and press **Record** (16,384 events). Run the workload, then press **Stop** to load the capture. Recording does not start Play or otherwise change simulation. Closing this tool does not stop a capture owned by the shared session.

The selectable CPU timeline shows individual scoped operations. Filter by source to distinguish editor polling, Scene, Game and standalone player work. Select a span to inspect its parent, runtime session, tick, elapsed time and failure flag. Use the duration summary to sort aggregate, mean, p95 or maximum cost. Timeline display is paged; the native capture and export retain all recorded events.

CPU scopes measure elapsed wall time, including waits and scheduling delays; they are not sampled on-CPU utilization. Scopes are inclusive: a parent includes its children, so summing rows double-counts nested work. The editor records native polling and viewport work, not total Avalonia layout/rendering, managed UI allocations or operating-system scheduling. A simulation tick is not a presented frame.

GPU rows report timestamp-derived durations collected when the submitted frame completes. Completion may be observed by polling or after a required wait; collecting a GPU sample does not imply that the CPU blocked. GPU durations are **not aligned to the CPU timeline**. Resource counters show last/min/max/mean values rather than sums. Texture payload and skin-buffer bytes are partial tracked resources, not total GPU residency or VRAM usage.

**Export** writes a new Chrome trace-event JSON file. Existing files are preserved. The native export can also be opened in viewers supporting that format, including [Perfetto](https://perfetto.dev/docs/getting-started/other-formats). CPU events export as complete spans; GPU durations export as counter observations. CPU lanes use actual OS thread IDs. Logical sources remain event metadata; [native job spans](JOBS.md#profiling) preserve their submission attribution and execution intervals.

## Command service

Discover schemas from the current build with `world.describe`. All commands work through a persistent `world`, shared headless host or editor session; capture is lost when its owning session closes.

```json
{"jsonrpc":"2.0","id":1,"method":"profiler.start","params":{"capture_id":"0123456789abcdef0123456789abcdef","expected_capture_id":null,"capacity":16384}}
{"jsonrpc":"2.0","id":2,"method":"profiler.status","params":{}}
{"jsonrpc":"2.0","id":3,"method":"profiler.stop","params":{"capture_id":"0123456789abcdef0123456789abcdef"}}
{"jsonrpc":"2.0","id":4,"method":"profiler.summary","params":{"capture_id":"0123456789abcdef0123456789abcdef"}}
{"jsonrpc":"2.0","id":5,"method":"profiler.events","params":{"capture_id":"0123456789abcdef0123456789abcdef","offset":0,"limit":256}}
{"jsonrpc":"2.0","id":6,"method":"profiler.export","params":{"capture_id":"0123456789abcdef0123456789abcdef"}}
```

Run the workload between start and stop. Profiler control and observation requests do not record themselves. Export returns an object containing `trace`; the CLI caller can save that JSON without giving the service a filesystem destination.

| Operation | Contract |
| --- | --- |
| `profiler.start` | New 32-character lowercase hexadecimal ID, observed `expected_capture_id` (null initially), capacity 64–65,536 with default 16,384, and optional `gpu_passes` and `geometry_uploads` Booleans with defaults false. Allocates before replacing a stopped capture. |
| `profiler.stop` | Requires current capture ID; repeat is harmless. Stops accepting records while existing scopes finish. |
| `profiler.status` | Current identity/state, recording flag, capacity, count, open scopes, loss indicator, elapsed ns and recorder-array bytes. Does not advance simulation. |
| `profiler.events` | Sealed capture only; offset 0–count, limit 1–1,024, default 256. Returns total and nullable next offset. |
| `profiler.summary` | Sealed capture only; groups by name, kind and source. Reports sample count, failed count, last/min/mean/max and nearest-rank p50/p95/p99. |
| `profiler.export` | Sealed capture only; complete trace-event document plus timing and scope metadata. Export allocates outside measured work. |

Starting again with the current ID and identical original parameters returns the current capture without resetting it. Changed parameters reject. Replacing a capture requires stopping it and supplying its observed ID. IDs cannot be reused during the owner's lifetime; the session supports up to 4,096 distinct captures. A stale read/stop cannot act on a replacement capture.

When the next event would exceed capacity, recording automatically stops. The retained prefix and already-open scopes remain valid. `dropped` includes the first rejected reservation; subsequent work uses the disabled path and is not counted individually. `full` therefore means a truncated workload, not a complete count of every missing event. Reading waits until recording is false and open scopes are zero. Captures never overwrite their oldest entries.

## Recorded data

Each event has a capture-local ID, parent ID, bounded name, kind (`cpu`, `gpu`, `counter`), source, optional runtime session and tick, relative `start_ns`, `duration_ns`, value, actual `thread` ID and failure/truncation flags. Native job events also expose group/task identity, lane and queue delay. Children inherit tick/session context unless explicitly changed. Source and session are recorded at entry; a parent spanning a load describes its original context. Later work uses the restored session, so rewound ticks remain distinguishable.

Delayed renderer GPU durations and completion counters retain the submitting frame's source, runtime session, tick and CPU submission timestamp. Collection under a later tick or another bound session does not change that attribution. These events have parent ID zero: their submitting CPU scope may already have ended. Their `start_ns` identifies CPU submission, not GPU execution start; GPU duration remains in `value`, with `duration_ns` zero. Records are appended when collected, so record order need not match submission timestamps.

### Correlate a frame

Record the native profiler and [frame performance](FRAME_PERFORMANCE.md)
on the same running player. Join `profiler.events` to `performance.frames`
using both fields of `render_submission`, for example
`{"renderer_id":2,"submission_id":73}`. The same pair appears in Chrome
trace event arguments. The renderer ID identifies one renderer lifetime in
the host process. The submission ID is the accepted graphics queue serial.
Pause, replay and resize can draw the same tick many times with distinct pairs.
Keep observations from different host processes separate.

The `render.frame` and `render.submit` CPU scopes carry the pair once the
queue accepts their work. Find recording and pass-level CPU scopes through
their event parentage. The frame scope can include CPU work that retires
older submissions. GPU durations and per-submission readbacks such as
barrier and shadow counters carry the pair from their original frame.
Compare `gpu.total.ns` to `gpu_ns.total` on a matched completed performance
row. Use the runtime tick and row sequence to order the matched observations.

Frames without accepted work omit the pair. Overlapping recording windows,
available device timestamps and successful retirement determine which pairs
have GPU samples in both captures. Diagnostic readback and a successful
present can follow the same accepted submission at different times.

Deferred observations are accepted only on the original owner thread while the same recording is still active. Stopping, restarting or destroying that recorder discards outstanding observations rather than attaching them to a later capture. Thus **Stop does not flush pending GPU samples**. Existing CPU scopes still finish normally. Deferred tickets allocate no storage during capture or emission; recording start allocates their lifetime identity along with the event array.

Owner CPU failure flags indicate exception unwinding. Native job flags mark non-success task outcomes, including cooperative cancellation. Neither is a complete semantic classification of every operation error. Work performed before a rolled-back batch remains in the diagnostic trace. It does not mean that simulation state committed. Scope parentage identifies the enclosing batch; there is no separate permanent gameplay event log.

Native instrumentation covers runtime batch validation/checkpointing, fixed ticks, C# calls and command application, physics, animation sampling, hierarchy synchronization, rollback, owner advancement, snapshot/save preparation, renderer preparation/acquire/record/submit/present/retirement/wait/readback, player presentation and native audio queue/DSP boundaries. Only paths actually executed produce samples. Native audio device output and the editor DSP worker have separate [output contracts](AUDIO_EVENTS.md) and [editor qualification](EDITOR_AUDIO.md).

An active [diffuse-bounce](DIFFUSE_BOUNCE.md) pass records
`gpu.screen_diffuse_bounce.ns`. At half resolution the capture also records
`gpu.screen_diffuse_gather.ns` and `gpu.screen_diffuse_resolve.ns`. These
partition the enclosing bounce interval. Use the two child measurements to
attribute the cost of tracing and reconstruction.

### Measure scene preparation

Start a native profiler capture before loading or revealing assets. On each
completed Vulkan `renderer.prepare` scope, the active recorder emits these
aggregates, including zero values when the work is absent.

| Counter | Measurement |
| --- | --- |
| `renderer.asset_geometry_allocate_buffers` | Successful imported mesh buffer creations on geometry cache misses. Each indexed mesh creates one vertex and one index buffer. |
| `renderer.asset_geometry_allocate_ns` | Elapsed CPU wall time around the paired buffer creation calls. |
| `renderer.asset_shadow_hierarchies` | New shadow index range cache entries, including entries that produce an empty hierarchy. |
| `renderer.asset_shadow_hierarchy_ns` | Elapsed CPU wall time inserting and constructing those entries. |
| `renderer.asset_upload_wait_ns` | Elapsed CPU wall time waiting for submitted imported asset upload batches. |

The `renderer.asset_retain` CPU scope measures retaining and pruning
scene resources, including cache hooks. Upload wait is already included in
the `renderer.asset_upload` CPU scope, which also covers recording,
submission and cleanup. Use the event parent ID to associate each aggregate
with its preparation scope. The measured blocks cover selected portions
of preparation. CPU scope durations include time spent waiting or descheduled.

To check the preparation events in the [terrain and foliage traversal](RENDER_DIAGNOSTICS.md#terrain-and-foliage-traversal-benchmark),
capture the same authored route once per executable on the same adapter and
pass the resulting take directories in run order. Use 0.0.477 for a take
with the new counters.

```sh
python3 tests/terrain_foliage_traversal_costs.py "$OUTPUT/workload.json" "$FIRST_RUN" "$SECOND_RUN"
```

The [analysis script](../tests/terrain_foliage_traversal_costs.py) checks
the paired BMPs, camera poses, draw counts, and imported upload counters,
then summarizes raw profiler events for the initial view, outbound reveals,
and warm or return views.

To observe a nonzero hierarchy build, use the
[shadow index fixture](../tests/shadow_index_culling_capture.py).

```sh
python3 tests/shadow_index_culling_capture.py "$CANDIDATE" --output "$SHADOW_OUTPUT" --windows-interop --gpu 0 --lighting-path forward --profile-hierarchy
```

Use a new directory for `SHADOW_OUTPUT`. Omit `--windows-interop` when
running Python on Windows.
[Measured results](evidence/m2-renderer-preparation-attribution-477.json)

### World media timing

Ordinary profiler capture records `gpu.world_media_composite.ns` for the
final scheduled HDR media dispatch. When aerial perspective runs before
it, `gpu.aerial_table.ns` reports the table dispatch from the same
submission. The existing `gpu.height_fog.ns` covers their combined
interval. A missing or invalid split reports
`gpu.world_media.samples_dropped` for that submission. These are
graphics-queue intervals, with no separate timing for the water or foam
branches inside the media shader. The two split counters sum to the
coarse interval on each valid submission, within integer nanosecond
rounding. [CLI timing fields](RENDER_DIAGNOSTICS.md#attribute-the-world-media-pass)

The native witness renders one frozen tick at 3840×2160 with water only,
aerial perspective only, both, and neither. It compares explicit profiling,
ordinary tracing, and disabled instrumentation and repeats the combined
capture from a save in a fresh relocated export with the source hidden.
Use an installed Vulkan runtime and a fresh output directory.

```sh
python tests/world_media_timing_capture.py "$POIMA" --runtime-root "$RUNTIME_ROOT" --output "$OUTPUT" --gpu 0 --lighting-path forward
```

Use `--windows-interop` when launching a Windows runtime from WSL Python.
[Integrated Windows Vulkan qualification](evidence/m2-audio-media-490.json) ·
[Candidate timing detail](evidence/m2-world-media-profiler-candidate.json)

### Measure each render pass

Set `gpu_passes: true` in `profiler.start`. On each accepted and retired
Vulkan submission, the profiler records `gpu.pass.<pass>.ns` in the
[executed schedule's](RENDER_SCHEDULE.md) order. Match each sample to the
corresponding `render.pass.<pass>` CPU scope through the
[submission pair](#correlate-a-frame). Scheduled passes with little or no
GPU work can measure zero. Optional passes appear only on the submissions
that execute them. Sealed capture status and trace metadata retain the
requested detail level.

Each duration is an approximate graphics-queue interval between successive
bottom-of-pipe timestamp writes. Adjacent intervals partition
`gpu.render_schedule.total.ns` within rounding to integer nanoseconds.
They include execution dependencies and any waits within those boundaries.
`gpu.pass.present.ns` measures the recorded transition to presentation
state. The CPU present call has its own scope. The existing coarse GPU
intervals overlap the detailed intervals. Use one set of intervals when
attributing cost. [Vulkan timestamp semantics](https://docs.vulkan.org/refpages/latest/refpages/source/vkCmdWriteTimestamp.html)

A requested frame on a queue without usable timestamp support reports
`gpu.render_schedule.unavailable`. A failed or inconsistent readback
reports `gpu.render_schedule.samples_dropped`. Both are keyed to the
accepted submission. Each active pass adds a timestamp and profiler record,
plus a schedule boundary at the start and one total record. Use a short
capture or larger capacity for detailed inspection, and use ordinary
profiling to estimate the cost of the detailed mode.

For a pass-cost ranking, export the sealed trace and run from the repository root.

```sh
python3 tools/performance/render_pass_costs.py path/to/poima-trace.json
```

The command also accepts a native client’s `stdout.ndjson` with the stop
response and all ordered `profiler.events` pages from one capture. It checks
that pass intervals sum to the schedule total on each accepted submission.
It reports renderers separately and gives each pass’s share and mean time
over all valid submissions, including zero contribution when the pass was
absent. The **Present** column shows how often a pass ran. Explicitly
unavailable or dropped timing samples are counted separately.

The table uses the schedule intervals alone. Coarse frame totals, individual
shadow views and overlapping media counters belong to separate views of the
same work. For example, the scheduled `height_fog` pass can execute water,
aerial perspective and fog together. The table labels it as the world media
composite and displays the separate aerial table dispatch only once.

In four retained 960 × 540 submissions from a moving coastal scene
(Windows Vulkan, RTX 4070, deferred single-sample 0.0.528), shadows took
1.20–1.32 ms or 30–32% of the schedule. The world media composite took
0.87–0.91 ms or 20–23%. These were profiled capture submissions at the
crossing and submerged holds. Use the shadow-view breakdown first when
investigating this scene, then check a longer matched flight before changing
shadow coverage or quality. The composite interval alone cannot identify the
most expensive water or fog branch.

### Profile a camera take

Normal `runtime.capture` receipts report draw counts and accepted frames.
Request `profile: true` to collect the coarse CPU and GPU timing fields.
From a Python replay in the repository, the helper can save a detailed
trace for selected captures in the same native session.

```python
from tools.performance.capture_gpu_profile import CaptureGpuProfile

profiler = CaptureGpuProfile(client)
receipt = profiler.capture(capture_parameters)
detail = profiler.capture(other_capture_parameters, trace_path="held-tick.json")
```

The helper preserves the camera, tick, output path, sample count, renderer
reuse and capture frame count supplied by the caller. It starts and stops a
detailed recorder around one capture call. Start with a profiler it owns in
that native session. Use a new trace destination in an existing directory
on a filesystem that supports hard links. The complete export is published
without replacing another writer’s file. It retains recorder status,
including dropped events. Start the trace
after stepping the simulation to avoid spending its event budget on the
preceding replay steps.

If a capture submits two frames at one tick, inspect their
`render_submission` pairs separately. The render-report timings combine
the samples in that call. Capture readback may occur only on the final
submission. The first submission of a fresh renderer can include
initialization and shadow-map work that a held repeat can reuse. Asset
preparation and separate GPU upload command lists can appear in CPU scopes
outside the scheduled GPU span.

A single native process can still create a fresh renderer for every
capture. In 0.0.602, a live session can keep one renderer by passing
`reuse_renderer: true` on successive `runtime.capture` calls. Keep the
render options identical, including `profile` and the probe list. The
tick, output path, frame count and revision guards can change without
invalidating the reuse key. Check `renderer_reused` and
`render_diagnostics.frame_execution.renderer_id` in the receipts. Use
`runtime.capture.release` before stopping the runtime when the take ends.

For a moving-workload comparison, warm the retained renderer first and
capture one submission per distinct camera and simulation tick. Qualify
this recipe separately from a fresh-renderer take. Retained history can
alter the output even at matching camera poses and ticks. Keep the same
capture frame count when comparing initialization costs, and compare the
color images before replacing an existing take. Report capture readback
separately from rendering passes. GPU timestamp durations and an encoded
video’s playback rate do not measure sustained game FPS.

In a bounded Windows 0.0.602 underwater replay on RTX 4070 Laptop GPU,
six matched 960 × 540 pictures kept two submissions per tick. The fresh
and retained modes both reproduced all six original BMP hashes. For the
five requests after the first, median capture-call wall time was
1,082 ms with a fresh renderer and 46 ms with one retained renderer.
The fresh and retained cohorts ran in sequence, with no encoder.

Three detailed captures per mode separated the first submission from the
held second submission. The world media composite took 2.02–2.23 ms and
was the largest interval on all twelve traced submissions. The final
submission also performed the capture readback at 0.15–0.28 ms. The
retained mode removes repeated startup and asset preparation. It still
renders the moving scene and runs the media composite.

### Compare moving-capture arms

Use saved native capture receipts to compare a stock, candidate, candidate,
stock sequence at matching moving camera poses and simulation ticks.

```sh
python3 tools/performance/render_comparison_costs.py original/report.json retry/report.json
```

Use `--json` for structured output. Each input remains a separate attempt.
The report accepts a section-to-arm map with `frames` arrays or the older
single-section `cases` layout. Use the arm names `0-stock`, `1-candidate`,
`2-candidate`, and `3-stock`. Each frame carries an explicit `warmup`
Boolean and the original `runtime.capture` result in `receipt`. Keep
the PE hash in the arm’s `binary` field and the BMP hash in each
frame’s `frame_sha256` field when they are available. The older
layout also supports `runtime` hashes and the per-frame `sha256` field.

The command finds native recorder status under
`<section>/<arm>/wire/stdout.ndjson` relative to the report, or
`<arm>/wire/stdout.ndjson` for the single-section layout. Retain the
wire log through `profiler.stop` to distinguish dropped recorder events
from missing graphics-queue samples. A cold recorder can fill before the
timed captures begin. The report shows such an arm even if it never wrote
a timing receipt. The per-stage sample count excludes warm-up captures,
unavailable GPU timestamps and stale cumulative timer values. The table
reports aggregate GPU intervals. The media composite remains inside
`post`. Use the detailed pass ranking above to attribute a subpass.

Pairing requires matching measured ticks, camera poses and capture
settings across all four arms. For each stage, it uses ticks with fresh
timestamps in all four arms and subtracts the average stock time from
the average candidate time. The report gives the median, range and median
absolute deviation. It flags a repeat for review when its total and at
least two broad GPU interval medians exceed twice those of the matching
same-binary repeat. The flag retains all observations and leaves the
cause open. Review the per-arm intervals before interpreting the paired
difference as an optimization result.

### Vulkan barriers

Start `profiler.start` before capturing or playing a scene. Each retired
profiled frame emits `renderer.barriers.calls` for the recorded pipeline
barrier commands and `renderer.barriers.memory_entries`, `.buffer_entries`
and `.image_entries` for the barrier structures carried by those commands.
One command can contain multiple structures. For a pass that recorded work,
`renderer.barriers.<pass>` counts its commands. For example,
`renderer.barriers.opaque` counts barriers recorded inside
`render.pass.opaque`. Passes with zero calls omit the counter.
`before_passes` includes the explicit dependency for shared frame scratch.
`after_passes`, when present, covers transitions during command-list close.

The counts come from Poima's native Vulkan pipeline-barrier calls and
NVRHI's Vulkan synchronization2 dispatch for the frame command buffer.
Asset upload lists, queue semaphores, and barriers internal to a vendor SDK
are outside this measurement. Match the submission stamp and session when
reconciling counts on older builds. Use `render_submission` when present.
Use GPU timings to assess cost because the number of
recorded barriers does not measure stalls.

The profiler observes the calls with a scoped dispatcher on the render
owner thread and restores the original dispatch entries when the list
closes or recording fails. A frame outside an active capture takes the
unobserved path. [Native check](../tests/profiler_capture.py) covers
attribution, frame totals and exact output with tracing on and off using
`--require-barriers`.

Poima submits the pending image and buffer transitions of each NVRHI
state commit in one synchronization2 command. Each barrier keeps its
original resource, stage and access masks, and image layout. To reproduce
the comparison, run the same native check with `--require-barriers` on
0.0.410 and 0.0.411 on the same adapter. Compare the ordered
`barrier_captures` rows in the two evidence files. The published fixture
records one fewer call in each of the shadow and opaque passes, with
identical barrier entry totals.
[Vulkan dependency info](https://docs.vulkan.org/refpages/latest/refpages/source/VkDependencyInfo.html) ·
[Checkpoint results](evidence/m2-nvrhi-barrier-batching-411.json)

### Shadow views

An active capture records `gpu.shadow_clear.ns` and `gpu.shadow_view.N.ns` for
each active atlas layer starting at `N = 0`. These are approximate GPU intervals
within `gpu.shadows.ns`. The clear and draw intervals can leave some attachment
transition time in the enclosing total. An unavailable or inconsistent view
readback emits `gpu.shadow_views.samples_dropped` with value 1 when the frame
recorded timestamps.

`renderer.shadow_view.N.draws`, `.batches` and `.triangles` report the retired
layer's submitted instances, actual draw commands and triangle instances.
`.reused` is 1 for an unchanged depth layer and 0 for a redrawn layer.
Reused layers have zero draw work. Their timestamp interval still includes
the boundary markers.
`.light_index` indexes the frame's effective light list. Match events by source,
session, tick and submission stamp before comparing layers. A layer can map to
a different light when active views change. View detail uses the same bounded
profiler capture as other events.

The [hierarchy counters](RUNTIME_HIERARCHY.md#inspect-reuse) report recomputed
and reused nodes for each completed traversal. Their sum is that pass's live
membership; multiple passes in one tick count the nodes again.

`render.retire` measures CPU polling, collection of completed frame results and related cleanup. It can occur without a wait. A nested `render.wait` appears only when an unfinished submission must complete before reusing a frame slot or draining outstanding work. These CPU scopes describe the current retirement operation; the delayed GPU events retain submission attribution separately. With render profiling requested, `render_diagnostics.cpu.completion_wait` summarizes the explicit completion-wait calls, excluding successful polls and the remaining retirement work. It is not a frame-time or presentation-latency measurement.

`renderer.submitted_submissions` and `renderer.outstanding_submissions` are recorded at submission, before presentation or report polling can retire work. They show logical queue depth at that point; they do not prove simultaneous GPU execution.

The [typed render schedule](RENDER_SCHEDULE.md) emits `render.pass.*` CPU scopes under `render.record` for the passes actually executed. These measure command recording, not GPU execution. Headless profiler regression checks verify required passes, nesting and fixed order on both laptop GPUs.

GPU pass observations distinguish skinning, light assignment, shadows, opaque rendering, post/output work and total queue duration. Light-assignment timing includes its upload and statistics-copy commands. Cluster counts and draw diagnostics describe the last retired submission, which may lag the latest submitted frame.

Scopes reserve complete-event slots before executing their bodies and fill durations on exit. The recorder allocates its fixed event array at start; recording does not allocate or throw. It uses the native monotonic clock and one owner thread. Nested bindings keep separate sessions isolated. Capture-array bytes exclude the recorder's lifetime identity, read/export buffers, GUI objects and engine allocations. Relative clock values saturate at the safe JSON integer limit after approximately 104 days, with `clock_saturated` set; such a capture no longer supplies accurate later timings.


### Attribute immutable geometry copies

Set `geometry_uploads: true` in `profiler.start` before a cold capture or
camera reveal. The recorder reserves up to 1,024 detailed rows for that
capture, bounded by the ordinary event capacity. Enable it independently
of `gpu_passes`. No cooked package reads or hashing occur in the renderer.

Each completed upload scope named `renderer.asset_upload` identifies a
batch. Its direct child `renderer.asset_upload_preparation_id` identifies
the owning `renderer.prepare` event. A named
`renderer.asset_geometry_upload_bytes` child carries a `geometry_upload`
object with cooked asset SHA-256, primitive ordinal, selected LOD (zero
for the base tier), and exact logical vertex, index and color copy bytes.
The demand reports `camera`, `shadow` or null if the path has not made
a visibility decision. Use `parent` in event pages and `parent_id` in
trace exports to join each row to its batch. Shared geometry emits one
row for its first cache miss; when the first draw needs both camera and
shadow data it reports camera demand.

For a complete batch, add the detailed rows' byte values,
`renderer.asset_geometry_unattributed_bytes` for copies without cooked
identity, and `renderer.asset_geometry_detail_overflow_bytes` for named
copies whose detail rows did not fit. Their sum is
`renderer.asset_geometry_copy_bytes`. The ordinary
`renderer.asset_upload_payload_bytes` also includes image copies.
If the ordinary event ring is full, capture status reports loss and a
batch's end counters may be absent. Warm hits do not emit copy rows.

The batch's `renderer.asset_upload_batch_wait_ns` covers the CPU wait for
all copies in that batch, including any textures. It does not belong to
an individual asset. A completed batch can precede a rejected drawable
submission. Only `renderer.asset_upload_preparation` carries the accepted
renderer/submission identity, using the preparation event ID as its value. The join keeps the preparation
clock and does not report acceptance latency. Missing acceptance leaves the batch observable without a submission join.
Copy counters measure the logical transfer payload. Geometry pages, driver
allocation and hardware residency have separate measures.

The Windows fixture reproduces cold camera and shadow copies, an LOD reveal,
and a warm return. [Capture results and reproduction](evidence/m2-geometry-upload-attribution.md)

## Native worker events

Worker callbacks never bind or write a Recorder. Submission captures a detached
recording generation and source/session/tick/parent. The shared executor records
bounded actual CPU intervals; collection on the owner routes each event to its
original active recording. Late work after stop, restart, destruction or capacity
closure is discarded. Collection under a different session does not relabel it.

`animation.sample.rig` measures one independent rig, including its ordered layers;
`runtime.animation.wait` measures the owner's wait/help operation. `material.bake`
measures compiled recipe baking and encoding, with publication measured on the
owner. Waiting and worker intervals can overlap; their sum is not frame time.
`jobs.status.trace_dropped` reports lifetime ring loss for the shared executor,
separately from a Recorder's first capacity overflow. Ring loss can span multiple
captures, so it is not assigned to the currently selected capture.

## Managed gameplay observations

Opt-in [C# callback metrics](MANAGED_CALLBACK_METRICS.md) report current-thread
allocated bytes and runtime-wide GC deltas around actual CoreCLR callbacks.
Cached reads are independent of native capture and authoritative state.
With a matching host and bridge, active captures can also carry one current-thread
allocation delta under each profiled Tick attempt. The counter uses the same
measurement as the aggregate bucket. A callback attempt can allocate even if the
transaction rolls back. Disabled and unsupported modules do not emit allocation
values. These observations do not measure retained memory or identify allocation
stacks.

## Limits

This is an instrumentation profiler, not a complete production profiler. It does not sample call stacks, track arbitrary managed/native allocations or managed call stacks, sample arbitrary worker stacks, report total process/VRAM usage, calibrate GPU clocks, or replace the planned sustained benchmark workflow. Starting a capture can allocate several MiB; stopping/loading/exporting a large capture has a separate tool cost. Instrumentation and GPU timestamps affect the measured workload.

The current renderer implementation bounds outstanding frame submissions with `frames_in_flight` (one or two, default two). The one-slot reference path drains after each frame; captures also drain before publishing readback. Resource uploads and lifecycle operations can still wait independently. Two slots do not guarantee overlapping work or improved performance. Render wait/present intervals, GPU queue work, simulation ticks and full application frame time measure different boundaries. No reciprocal of one interval is advertised as a playable FPS result.

## Qualification

The [native jobs milestone](evidence/m2-native-jobs.json) qualifies actual worker
intervals, source/recording isolation, bounded trace loss and physical CPU thread
export on Linux and Windows. Its animation workload keeps timing samples
separate from profiler observations. The installed-client playbook and manual's
C++ example are checked against the same engine source checkpoint.

The [frame-retirement milestone](evidence/m2-frame-retirement.json) adds native deferred-recorder tests and original-submission attribution checks for all 49 changing frames per mode on both laptop GPUs. The evidence below records the earlier full profiler/editor checkpoint.

Run [the native capture test](../tests/profiler_capture.py) with
`--require-submission --require-barriers` to check submission identity in
CPU scopes, GPU timing, render diagnostics and trace export while checking
exact pixels and replay state. Add `--require-gpu-passes` to verify the
per-pass timings, including deferred lighting, ambient occlusion, half-resolution
diffuse bounce, exposure, bloom and capture readbacks. On a build with FSR,
add `--reconstruct-rich` to cover reconstruction and its input pass.

[Recorded evidence](evidence/m2-native-profiler.json) binds source and binaries to 45 runtime/37 authoring-only Linux suites, native recorder/service tests, real CoreCLR/Native AOT rollback/save/load traces on both OSes, exact GPU image/replay comparisons, and the final packaged editor. The [tool image](evidence/m2-profiler-window.png) is attached-window content; Windows was locked, so it is not an OS screenshot.

A native 128-box fixture compares the same instrumented binary with recording off/on over ten alternating pairs of 120 one-tick batches. Every pair preserves identical serialized logical state. Median paired overhead was 1.77% under Linux WSL2 and 0.51% on native Windows; individual pairs ranged from −4.33% to 18.29% and −7.10% to 5.05%, respectively. Trials lasted approximately 17–18 ms and include ordinary background noise. These are short workload observations, not stable overhead guarantees, compiled-out comparisons or shipped-game performance. Raw distributions and measurement boundaries are retained in the evidence.
