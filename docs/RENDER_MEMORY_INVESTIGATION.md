# Rendered player memory growth

The [Alpha gate](ALPHA_ROADMAP.md#qualification-target) remains open. The
retained 0.0.97 Windows fixed-image Performance Yard owner contains evidence
of substantial early growth and smaller continuing drift in private commit.
The same measurement mixes play, save/load, pauses and observer work. The
recorded private commit alone does not identify which owner allocated memory.

## Reproduce the retained measurement

```sh
python tools/performance/memory_growth_windows.py \
  docs/evidence/performance-yard-reliability-native.json.gz --owner soak \
  --window-seconds 120 --tail-start-seconds 1200 --stop-seconds 2400 \
  --minimum-samples 100
```

Use the original sampler's elapsed seconds. The archived legacy query rows
carry no query brackets or shared phase clock. Twenty full windows each have
at least 100 observations. Private-commit medians grow from 527.125 MiB in
the first window to 559.277 MiB at 1,200–1,320 seconds and 567.660 MiB at
2,280–2,400 seconds. The late first-to-last median gain is 8,790,016 bytes.
The median of all late pairwise slopes is 333,824 bytes/minute. For working
set, the late first-to-last gain is 6,733,824 bytes and the median pairwise
slope is 202,752 bytes/minute.

The later [0.0.169 CoreCLR mixed cohort](PERFORMANCE_YARD_MIXED_RELIABILITY.md#memory-recording)
reports roughly stable 631–632 MiB medians in cycles 8–12 after early
growth. Its gameplay lineage and scheduled edits differ from the fixed-image
cohort. Neither experiment identifies why counters drift or shows that the
current renderer has the same behavior.

## 0.0.491 Windows headless control

One fresh standalone Windows owner advanced the autonomous Performance Yard
at authored revision 22 with the retained Native AOT image. After one
initialization tick and menu activation, 2,400 guarded requests committed
60 ticks each and the compiled controller completed 121 laps. The terminal
tick was 144,001. No batch was missed or replayed, and no save or replacement
was serviced. Authored world, cooked assets and gameplay image retained their
original hashes. The process exited with code 0 after stdin closed.

Windows reported private commit and working set on the same process handle
every two seconds. All 20 predeclared 120-second windows retained 60 eligible
queries against a floor of 50. The harness did not persist its phase snapshot.
The analysis uses the original query brackets, shared monotonic origin and
the uninterrupted 2,400-second advancement schedule. Separate GPU profiling
overlapped part of the warmup on the same machine.

| Process memory | 0–120 s median | 1,200–1,320 s median | 2,280–2,400 s median | Tail change | Median tail pairwise slope |
| --- | ---: | ---: | ---: | ---: | ---: |
| Private commit | 98,359,296 B | 106,590,208 B | 107,945,984 B | +1,355,776 B | +38,571 B/min |
| Working set | 73,181,184 B | 81,610,752 B | 82,948,096 B | +1,337,344 B | +34,475 B/min |

All 60 readings in the final window were constant for both counters. One
owner still shows a positive late-window slope. The run excludes Vulkan and
device audio and does not invoke acoustic mixing. Logical gameplay sound
events and fixed-tick simulation still run. Explicit 60-tick batches also
differ from the elapsed clock and submission cadence of a rendered player.
The cause of the headless change remains open.
[Window results and input pins](evidence/m2-render-memory-headless-491.json),
[original Windows sampler output](evidence/render-memory-headless-491-windows.json.gz).

## 0.0.491 Windows rendered comparison

Two additional fresh owners used the same sealed executable, world revision
and Native AOT image. Both used a drawable background player on the RTX
4070 Laptop GPU at 1920×1080, with deferred lighting, medium GTAO, native
resolution, two frame slots and audio disabled. They stayed owner-paused
through the measurement. The advancing owner received the same guarded
60-tick batches as the headless owner every second. The frozen owner stayed
at tick 1 and received zero batch requests. Read-only player inspections
recorded actual completed submissions and present returns every 30 seconds.

The advancing owner committed tick 144,001. All 2,400 ordered batch requests
and results match the headless control after removing fresh request and
session IDs. The selected initial and terminal route observations and
terminal runtime inspection also match. The frozen owner's initial and
terminal route and runtime observations match. Terminal submission counts
were 90,171 advancing and 114,443 frozen. Each owner retained one initial
swapchain rebuild, drained the renderer on guarded stop and closed its
client and host with exit code 0.

| Owner and counter | 0–120 s median | 1,200–1,320 s median | 2,280–2,400 s median | Tail change | Median tail pairwise slope |
| --- | ---: | ---: | ---: | ---: | ---: |
| Advancing private commit | 499,425,280 B | 508,149,760 B | 510,980,096 B | +2,830,336 B | +49,835 B/min |
| Advancing working set | 340,283,392 B | 349,736,960 B | 352,546,816 B | +2,809,856 B | +48,128 B/min |
| Frozen private commit | 492,224,512 B | 493,031,424 B | 493,031,424 B | 0 B | 0 B/min |
| Frozen working set | 335,495,168 B | 334,749,696 B | 334,749,696 B | 0 B | 0 B/min |

All 20 windows in both rendered runs meet the 50-query floor. The advancing
run had 1,197 eligible queries and the frozen run had 1,196. Every window had
59 or 60 eligible queries. The advancing owner's last window was constant for
both counters. The frozen owner had small within-window changes and flat late
medians. Both owners' device-local heap allocation estimates rose by 1,052,672
bytes between first and last checks. The non-device-local heap estimates
rose by 13,688,832 bytes advancing and by 11,853,824 bytes frozen.
[Results, closure, input pins and original sampler files](evidence/m2-render-memory-rendered-491.json).

The two advancing owners showed positive tail slopes in this cohort. The
frozen tick-1 owner continued to render with flat late medians. These
single-owner results cover explicit batched advancement, a fixed startup
tick and one adapter. The rendered conditions differ in simulation updates,
scene state and submission cadence. Equality covers the selected observations
and guarded receipts. The allocation cause, repeatability, elapsed-clock
player, checkpoint churn and representative Alpha workload remain open.

Recalculate either rendered owner's windows with the original sampler and
phase data:

```sh
for mode in advancing frozen; do
  python tools/performance/memory_growth_windows.py \
    "docs/evidence/render-memory-${mode}-491-windows.json.gz" \
    --phase-report "docs/evidence/render-memory-${mode}-491-phases.json.gz" \
    --owner "rendered-${mode}" --phase play \
    --window-seconds 120 --tail-start-seconds 1200 --stop-seconds 2400 \
    --minimum-samples 50
done
```

## Current-owner checks

On .490, render preparation computes the current mesh/material/image sets
from the scene and viewmodel, including authored candidates outside the
camera. Stale keys are pruned while their pointer owners are still valid.
An immutable geometry page holds its slices until each owner is gone;
the cache retires empty pages, caps the pool at 16 pages and can use
dedicated storage. A page can therefore retain written space after some
of its slices die. Context caches also keep reusable draw preparation
capacity and active targets. Submission resources are held until the
one- or two-slot retirement path accounts for their event queries and
collects NVRHI garbage. These inspected paths make cache high-water
behavior plausible while leaving native driver/allocator retention and
other owner paths as open hypotheses. The 0.0.97 result predates today's
geometry page implementation.

Use the standard [Performance Yard workflow](PERFORMANCE_YARD_RELIABILITY.md)
on a verified .490 Windows runtime. Retain actual process IDs and creation
FILETIMEs, committed ticks, completed submissions, adapter identity, window
extent, swapchain rebuilds, level/asset pins, and the exact save actions. Add
`--record-memory-timeline --record-gpu-memory`. Predeclare the same sampler
windows, warmup, tail boundary, durations, and sample floor before comparing
runs. Collecting these observations has its own cost. Use short ordinary
profiler intervals when correlating renderer cache size. Check
`renderer.asset_geometry_page_reserved_bytes`,
`renderer.asset_geometry_page_written_bytes` and
`renderer.asset_geometry_page_live_bytes` separately and keep heap
`allocated_estimate_bytes` keyed to device and heap. Reusable arena capacity or
driver-reported allocation can stay high when live references become stable.

```sh
python tools/performance/memory_growth_windows.py soak-memory.json \
  --phase-report evidence.json --owner soak --phase play \
  --window-seconds 120 --tail-start-seconds 1200 --stop-seconds 2400 \
  --minimum-samples 40
```

With a current version-2 sampler report, only queries wholly within one
phase and one window count. All original windows remain visible, including
empty ones. An under-sampled tail window makes the tail summary unavailable.
Run the same report for another phase only if the original observations
supply enough eligible queries. The slope is the median over all pairs of
late window medians at their original separation. Nearby windows are
correlated, so the slope is descriptive.

Start with repeated matched no-edit play tails and the standard checkpoint
cohort, each in a fresh rendered owner. Use the [guarded player controls](LIVE_PLAYER.md#lifecycle-and-guards)
for these runs. A paused but drawable player still prepares and presents, so a matched paused tail with a frozen tick and
advancing submissions tests the renderer path while gameplay stays
unchanged. Use a separate headless advancement control with the same
committed asset revision to look for drift without a Vulkan context.
Report these three scopes independently because render, audio, simulation
and focus work differ. If growth repeats in frozen renders but not in
headless play, sample the renderer counters during the growing windows.
Stable live asset counters and stable GPU heap estimates shift the
investigation to CPU allocations or driver host retention. Rising live
counts during fixed content make a resource-identity or retention mismatch
actionable. Rising use during script reload needs the separate managed
context observations. Repeat with a fresh owner at the same checkpoint
before describing a stable plateau or attributing continuing growth.
