# Measure native game performance

[Task playbooks](../PLAYBOOKS.md)

For native frame intervals and memory samples, see [measure native frame cadence](frame-cadence.md).

## Start with a complete example

| Result | Guide | Prerequisites | Completion check |
| --- | --- | --- | --- |
| Measure a combined native game workload | [Performance Yard](../../examples/performance-yard/README.md) | Windows Vulkan player, licensed audio-enabled Relay world, matching Native AOT module, native Python and a free desktop window | Retain focused raw rows, actual 60 Hz simulation progress, weighted geometry/light work, route laps and process samples. Report timing misses separately; a short run does not close the reliability gate. |
| Check cumulative native play and checkpoint replacement | [Performance Yard reliability](../PERFORMANCE_YARD_RELIABILITY.md) | Prepared autonomous world/manifest, matching Windows Native AOT artifact, native Python, Vulkan/audio and an available interactive desktop; bounded process-tree owner | Verify 40 replacements, at least 1,800 cumulative unpaused seconds, complete state/retry equality and fresh-process continuation. Preserve failed attempts; bounded diagnostic reads and short timing windows do not close the full Alpha gate. |
| Align process-memory samples with test operations | [Process-memory timelines](../MEMORY_TIMELINE.md) | Native Windows Python for counters; the full reliability prerequisites for integrated recording | Opt in to exact query brackets and bounded phase marks. Keep crossing queries unassigned and inspect recording errors; the isolated self-process probe does not qualify game-memory growth. |

## Continue an existing project

| Task | Guide and prerequisites | Check the result |
| --- | --- | --- |
| Investigate native execution cost | [Profiler](../PROFILER.md#command-service) and [native jobs](../JOBS.md#profiling); matching build and reproducible workload | Run the workload between recording start/stop, inspect the sealed capture and export it. Account for waits, overlapping intervals and dropped records. |
