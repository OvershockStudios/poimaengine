# C# callback allocation and GC observations

CoreCLR gameplay can opt into cached diagnostics for `Initialize`, `Tick` and
`Control`. Each loaded module owns three fixed counter buckets. The ordinary
load path leaves measurement disabled; NativeAOT has no matching observer.
These observations complement the [native profiler](PROFILER.md) and
[process-memory timeline](MEMORY_TIMELINE.md). The separate
[managed memory query](MANAGED_MEMORY.md) observes process-global heap estimates
and weak context counts; callback allocation traffic is not retained heap size.

## Enable and read

Discover the current schemas with `world.describe`. Add `"profile_callbacks":
true` to an otherwise normal guarded `runtime.gameplay.load` request. Keep the
matching managed bridge output together with its SDK and dependency metadata.
The bridge must explicitly negotiate version 1; the native host rejects an opt-in load using an older bridge before calling the candidate game's `Initialize`. The existing
module and authoritative game state remain selected on failure. Loading code
can have arbitrary type-constructor or external effects outside that guarantee.

The process pins its CoreCLR host and bridge. If an older bridge is already
loaded, select the matching bridge when starting a new engine process; changing
the bridge path in that same process is not a recovery route. Game-assembly
reload remains available within the selected bridge.

```json
{"jsonrpc":"2.0","id":1,"method":"runtime.gameplay.metrics","params":{"session_id":"0123456789abcdef0123456789abcdef"}}
```

An optional integer `tick` rejects a stale tick with the normal runtime conflict.
A successful read returns `session_id`, `tick`, gameplay `revision`,
`structure_revision` and `module`. With no gameplay loaded, `module` is null.
The read is allowed during advancing background play, which can progress
independently between observations. The read itself never advances a simulation tick, performs a process-memory query or forces collection.

A module reports its format (`poima.gameplay-callback-metrics.v1`), version,
backend, game identity, assembly SHA-256, `supported`, `enabled`,
`unavailable_reason` and `data`:

| Module configuration | `supported` | `enabled` | `unavailable_reason` | `data` |
| --- | --- | --- | --- | --- |
| Negotiated CoreCLR observer | `true` | `true` | null | Cached counters |
| Default/explicit-false CoreCLR load | null | `false` | `not_requested` | null |
| NativeAOT | `false` | `false` | `native_aot_not_supported` | null |

Default-off does not probe bridge support and does not invent zero-valued
measurements. Omission and explicit false both disable measurement; their
caller-supplied request shapes remain distinct for retry identity. Do not reuse
one request ID with a changed flag. This method and the opt-in flag are outside
the frozen authoring-core and runtime-game-session v1 contracts. The gameplay
C ABI and save format are unchanged; the added C++ configuration field does not
establish binary compatibility for separately compiled C++ consumers.

## Interpret the counters

Enabled `data` has format `poima.managed-callback-metrics.v1`, version 1,
`module_handle`, `owner_thread_id`, `saturated`, `last_issue` and `initialize`,
`tick`, `control` buckets. Every bucket contains:

| Counter | Meaning |
| --- | --- |
| `calls`, `returned`, `threw` | Actual managed callback attempts and return outcomes. Argument/service validation failures before the callback are excluded. |
| `samples`, `invalid_samples` | Valid measurement brackets and rejected brackets. |
| `allocated_bytes`, `max_allocated_bytes` | Cumulative and largest valid current-thread allocation deltas. |
| `gen0_collections`, `gen1_collections`, `gen2_collections` | CLR collection-count deltas observed during valid brackets. |

Counter values and the module handle are canonical unsigned decimal strings,
preserving the full uint64 range for JSON clients. The owner thread ID is an
integer. Counters saturate instead of wrapping; inspect `saturated` and
`last_issue` before deriving rates. A thread mismatch, negative counter or
counter regression invalidates the bracket without changing the game's callback
result. Unsaturated counts satisfy `returned + threw = calls` and
`samples + invalid_samples = calls`.

Allocations are those counted by `GC.GetAllocatedBytesForCurrentThread` between
the actual callback's entry and exit, including synchronous work it calls.
They exclude other threads, bridge query serialization and work outside those
brackets. GC counts are runtime-wide observations during those intervals;
another CLR thread may trigger them. They do not establish which callback
caused collection. These are neither live heap sizes nor process/VRAM totals.
A read may allocate and normal CLR collection may occur; it never invokes
`GC.Collect` or waits for finalizers. The separate `runtime.gameplay.collect`
operation does force collection and is unsuitable for passive sampling.

## Lifetime, rollback and cost

Counters are diagnostic attempts outside authoritative state. A callback may
return successfully and still fail native validation or command commitment;
`returned` does not mean committed. Throwing callbacks and rolled-back batches
remain counted. Full save comparisons exclude nothing: diagnostics are not
serialized into gameplay state or checkpoint payloads in the first place.

Successful reload or restoration creates a fresh module and counter lifetime.
A failed candidate does not reset the retained module's counters. The opt-in
flag is control configuration, not a saved setting. An in-memory trusted load
configuration may reenable fresh counters on restoration; an external cold
trusted configuration defaults off unless its supported load workflow explicitly
opts in. Keep the session/host identity with the process-local module handle. Do not
join counters across hosts, module handles or assembly changes.

Measurement uses fixed numeric buckets and value-type brackets; no per-callback
JSON records or diagnostic delegates are created. Cached reads serialize a new
bounded response outside measured callbacks. Profiling adds work and may affect timing. Measure overhead with matched
workloads before treating it as negligible.

## View per-tick callback allocations

With both callback profiling and a native profiler capture active, the
matching CoreCLR host and bridge record
`runtime.gameplay.tick.managed_allocated_bytes` under each observed
`runtime.gameplay.tick` span. The value is the same current-thread allocation
delta used by the cumulative tick bucket. The counter inherits the native
attempt's session, tick and thread. Its timestamp marks the native observation
after the callback and does not measure where inside the callback memory was
allocated. Use the parent span's event ID to distinguish attempts that reuse
a tick after rollback.

Throwing callbacks can have valid allocation samples. A rejected bracket
emits `runtime.gameplay.tick.managed_allocation_invalid` in place of an
allocation value. Validation failures before the callback produce no sample.
Later native transaction rejection preserves the observed allocation and can
leave the callback span successful. The authoritative save and gameplay
receipts still establish whether the tick committed.

A bridge that supports only aggregate metrics keeps its original behavior.
A new bridge accepts the existing 80-byte call from an older host. The optional
versioned trace operation sends its fixed-size result separately from error
text, with no change to the gameplay service table or NativeAOT entry. The
timeline records only Tick. Other callbacks retain their aggregate buckets.
Disabled profiling, NativeAOT, an inactive recorder and a full recorder do
not synthesize allocation samples. The existing bounded profiler buffer also
limits trace storage. This adds no allocation stack view or other-thread
allocation attribution.

## Check the implementation

With an installed .NET 10 SDK, the standalone compiled helper checks can run
from the checkout:

```sh
dotnet run --project tests/managed_callback_metrics/ManagedCallbackMetrics.csproj --configuration Release
```

Those checks cover counter boundaries, invalid brackets, saturation, actual
held allocations and thrown attempts. They also check that the warmed helper
path allocates no owner-thread heap bytes. This does not measure game-workload
recording overhead or qualify native hosting.

Use the [hosted trace fixture](../tests/gameplay_callback_trace_capture.py)
with a selected engine, bridge, hostfxr, and compiled
[`ManagedCallbackTrace` assembly](../tests/managed_callback_trace/ManagedCallbackTrace.csproj).

```sh
python tests/gameplay_callback_trace_capture.py --engine "$POIMA" --bridge "$BRIDGE" --hostfxr "$HOSTFXR" --assembly "$TRACE_GAME" --output "$OUTPUT" --expect traced
```

On Windows, run the fixture inside a supervising Job. Use a fresh output
directory outside the selected artifact directories. Run each old-host or
old-bridge pairing with `--expect aggregate-only` to check fallback.
[Trace qualification](evidence/m2-managed-tick-allocation-486.json)

The native hosted test is
[gameplay_callback_metrics_contract.py](../tests/gameplay_callback_metrics_contract.py).
It requires an external Windows Job supervisor, compiled game/new-bridge
closures and the explicitly selected retained old bridge and NativeAOT world
with their original inventories. It is a retained-cohort test, not a default
clean-checkout CI command. Keep those input artifacts, original requests,
responses and complete saves when reproducing its results. Unsupported or
missing legacy inputs must fail admission rather than silently skip cases.

[Recorded results and limits](evidence/m2-managed-callback-metrics.json) separate
helper checks, actual native hosting, Linux disabled-runtime regression and the
separate full-workload qualification.

The [full Performance Yard CoreCLR check](PERFORMANCE_YARD_CORECLR.md) adds
actual 50-field/four-component reload, warm restoration with thirty zero-valued
fresh counters, default-off cold restoration and complete saved-state comparisons.
Its short background run qualifies integration; observer cost, retained heap and
sustained memory growth remain separate questions.

The later [mixed CoreCLR workflow](PERFORMANCE_YARD_MIXED_RELIABILITY.md) repeats
six compatible body reloads and twelve warm restores over more than thirty
minutes of real unpaused play. It verifies fresh counter lifetimes alongside
complete authoritative saves; cold trusted configuration defaults profiling off.
The record does not turn callback allocation counts into retained-heap size or
qualify observer overhead.

## Full-game allocation traffic

The [0.0.194 headless cohort](evidence/m2-callback-allocation-workload.json)
compares two fresh Linux owners of the unchanged Performance Yard game, with
profiling explicitly off and on. Each advances 120 warmup ticks followed by
five 120-tick windows, using one-tick requests. Metrics and ordinary CLR memory
queries occur between windows. The native engine is 0.0.193; the game uses its
retained compiled IL and qualified Linux bridge, without recompilation.

The measured 600 callbacks allocate 163,568 bytes: about 273 bytes per tick.
All samples are valid and return successfully; no collections occur in those
windows. Six complete prospective payload comparisons agree across the owners,
including the actual differences in their two host-epoch globals. Twelve full
saves and 3,046 raw RPC pairs are retained, and both owners exit normally.

These counters measure allocation traffic. They do not explain the earlier
rendered process-memory growth. Approximate process-wide allocation deltas also
include query serialization, JIT and work outside callbacks. Source inspection
identifies status formatting and string-valued UI reads as possible steady
traffic; this cohort does not provide allocation stacks or exact attribution.

For a game-specific check, opt into profiling at load, warm the game, then read
`runtime.gameplay.metrics` before and after a declared tick interval. Verify the
same session, module handle and owner thread, unsaturated counters and zero
invalid samples before subtracting cumulative `allocated_bytes` and `calls`.
Divide those deltas for bytes per attempted callback. Keep complete saves to
check state independently. Do not subtract lifetime maxima to invent a window
maximum, force collection during passive sampling, or compare counters across
a reload or restore.
