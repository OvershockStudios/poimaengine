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
