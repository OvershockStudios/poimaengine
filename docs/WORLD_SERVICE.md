# Persistent authored-world service

`poima world <path>` opens a native, headless editing session. The parent directory must already exist. Input and output use UTF-8, one JSON-RPC 2.0 object per line. Flush each request; responses are flushed immediately. EOF or `session.close` ends the session. This service owns persistent authored entities, hierarchy and built-in components. It can evaluate world transforms and capture an authored scene through the optional Vulkan preview; the optional [runtime](RUNTIME.md) adds physics and controller stepping without rewriting authored state. See [scene capture](SCENE_CAPTURE.md).

People using Poima’s desktop editor or CLI and external agents use the same authoritative operations. The editor is a first-class part of Poima; this shared implementation keeps human and automated edits consistent. `WorldSession` in `poima/world.hpp` exposes an in-process client with owned authored/runtime snapshots and an external inspection camera; the CLI adapts this service to stdin/stdout. Clients serialize access within a session. `serve` and editor `--endpoint` now expose [shared local sessions](SHARED_SESSIONS.md) through `connect`. A development [native MCP interface](MCP.md) exposes these same operations through stdio. Discovery is available through `poima schema world`, then `world.describe` inside a session.

The [Python automation client](PYTHON_CLIENT.md) provides bounded stdio/endpoint
transport, revision-guarded helpers, pinned query pagination and candidate core
response checks. Generic calls retain access to the discovered native API.

Open an existing project's entry world using `poima world --project
<project-manifest>`. Relative entry paths resolve from the manifest directory.
The command validates the project before opening its writer. An unresolved
`ParticleEmitter.water_flow` or `AudioEmitter.water_flow` port can remain
during authoring. Project-mode world, shared, and MCP sessions can reopen
the project to repair the binding. Dependency inspection, runtime start,
project inspection, and export require the referenced storage ports.
[Project format](PROJECTS.md#create-and-inspect)

## Source inspection

`asset.source.inspect` reads original glTF/GLB/FBX nodes, skins and animation
takes without publishing cooked content. Guard paginated observations and
explicit reference poses with the returned original-model fingerprint. The
[retargeting playbook](ANIMATION_RETARGETING.md) explains animation-only donor
inspection, selecting original IDs/takes and importing guarded motion policies.

Schema revision **105** adds optional `expected_model_sha256` to `asset.import`
and its animation donor objects. Use each original file's inspected
`model_sha256`; a mismatch returns `-32050` with the `model_source_changed`
error-data schema advertised by `world.describe`. Matching guards preserve
cooked package bytes. [Import admission and recovery](ANIMATION_ASSETS.md#bind-imports-to-inspected-original-models)
defines the exact fields, validation order and deliberate recovery. This
addition does not change protocol version 1 or the authoring-core v1 contract.

## Asset references

`world.asset.references` lists explicit model, image, audio and navigation bindings by
entity/template/world, or finds the fields using a selected asset. Revision-pinned
pages support targeted repairs without loading packages. See the
[asset-reference contract](ASSET_REFERENCES.md) for typed paths and scope.

## Static navigation

Optional [Recast/Detour navigation](NAVIGATION.md) bakes walkable space from
static colliders. Bind a checked asset through the guarded `navigation.set`
transaction operation; `asset:null` clears it. Binding changes use
`changed_world_fields:["navigation"]`, separately from entity `changed_ids`.
The bound package participates in runtime, export and saved-source content
validation. Compiled C# games query the immutable mesh through `INavigationGame`
and control movement through the independent character-input API.

## Focused discovery (development)

Sessions advertise the selected [authoring-core v1 contract](AUTHORING_API_COMPATIBILITY.md)
in `authoring_contract` metadata across discovery views. This is independent of
the catalog revision and does not freeze other components or runtime APIs.


`world.describe` without parameters retains the full descriptor. Clients can request a smaller response when they only need an operation, built-in component or contract section:

```json
{"jsonrpc":"2.0","id":1,"method":"world.describe","params":{"view":"catalog"}}
{"jsonrpc":"2.0","id":2,"method":"world.describe","params":{"view":"method","name":"entity.query"}}
{"jsonrpc":"2.0","id":3,"method":"world.describe","params":{"view":"component","name":"Transform"}}
{"jsonrpc":"2.0","id":4,"method":"world.describe","params":{"view":"section","name":"invariants"}}
```

The catalog returns sorted `methods`, `components` and `sections` name arrays. A selected entry returns a one-entry object under the corresponding key; sections use `sections`. Partial responses include `partial: true`, their `view`, schema/build availability and applicable session metadata. `view: "full"` is equivalent to omitting parameters. `name` is required for `method`, `component` and `section`, and forbidden for `full` or `catalog`. Unknown or unavailable names and malformed selectors return `-32602`.

### Select multiple schemas

Use `world.describe.select` to prepare the schemas for one task. It reads one
description from the current owner. Named entries match their individual views
and share one copy of the contract metadata.

```json
{"jsonrpc":"2.0","id":5,"method":"world.describe.select","params":{"methods":["entity.query","development.publish"],"components":["Transform"],"sections":["transport"],"mutations":[{"operation":"entity.create"},{"operation":"component.set","type":"Transform"}]}}
```

Provide 1–12 entries total across the optional arrays. Omit arrays you do not
need. Names contain 1–128 UTF-8 bytes. Entries must be unique within each array.
The result has `view: "selection"`. Named schemas appear in their respective
maps. Each requested mutation appears in input order as `{ "selection": …,
"schema": … }`, with the exact guarded `world.transact` schema from its
individual mutation view. The existing transaction can combine those
operations in a single edit.

The native projection is capped at 24 KiB before desktop-only hints. A
malformed, unavailable, or oversized selection rejects the request with
`-32602`. For a large transaction, request the operations and component types
you need. Use an individual view if you need the complete schema. This
operation is outside authoring-core v1.

The mutation view selects a transaction operation, optionally a component type
or a UI element kind.

```json
{"jsonrpc":"2.0","id":5,"method":"world.describe","params":{"view":"mutation","operation":"entity.create"}}
{"jsonrpc":"2.0","id":6,"method":"world.describe","params":{"view":"mutation","operation":"component.set","type":"Transform"}}
{"jsonrpc":"2.0","id":7,"method":"world.describe.select","params":{"mutations":[{"operation":"ui.element.set","variant":"label"}]}}
```

For `ui.element.set`, `variant` selects the exact `panel`, `label` or
`button` schema inside `properties.element.oneOf`. The result retains the
complete selected kind, including its layout and style. Use one kind per
request when the grouped result would exceed 24 KiB. Omit `variant`
from the individual mutation view to read all three kinds.

Its response includes `selection` and `methods.world.transact`. The selected
schema keeps the transaction envelope, including `request_id`, `base_revision`,
`preview` and operation-count bounds. It narrows the operation union only where
other branches are provably disjoint. Enums, generic custom-component schemas,
unknown constraints or reference-bearing schemas can retain the entire union;
this view is an
authoring aid rather than a guarantee that every retained branch has one exact
operation/type constant. Mixed-operation atomic transactions remain supported.

Starting with 0.0.171, standard `if`, `then` and `else` schemas nested inside
component values participate in the recursive schema check. An unrelated
`AnimationRig.root_motion` conditional therefore does not prevent narrowing a
`component.set` request to its original `Transform` branch. The selected
conditional subtree and transaction envelope remain unchanged; discovery does
not evaluate or rewrite that conditional. Branch-level conditionals remain
conservative, as do nested references, unfamiliar dialects, unknown keywords
and malformed schema positions. A retained opaque branch cannot by itself
establish that a requested selector is supported.

Version 0.0.214 also recognizes well-formed `dependentRequired` constraints:
an object mapping property names to arrays of unique strings, including empty
maps and arrays. The selected Camera schema retains its complete viewmodel
dependency while unrelated branches can be narrowed. Discovery recognizes the
constraint without evaluating or rewriting it. Malformed declarations remain
opaque; reference, dialect, discriminator and conditional guards still apply.

`runtime_game_session_contract`, like `authoring_contract`, is reserved session
metadata in full and focused views. It is not listed as a selectable catalog
section. Its availability describes the contract profile, not whether a runtime
is currently ready for a particular call.

The 0.0.171 [Windows/Linux checks](evidence/m2-conditional-discovery.json)
exercise full/catalog/method/component/section views, eight mutation selectors,
five invalid selectors and complete per-owner state/history/file preservation.
`tests/conditional_discovery_protocol.py` compares separately built 0.0.170 and
0.0.171 binaries through both CLI and MCP; Windows execution requires an owned
Job such as `tests/switchback_ownership.py` provides. Its baseline rejection of
AnimationRig is a distinct support-restoration case, not a size comparison.
The existing `mutation-discovery-native`, `world_session_native`,
`world_contract` and `mcp_contract` CTests cover the current implementation
without requiring a previous binary. Historical failed runs remain separate.

Selectors contain 1–128 UTF-8 bytes. `operation` is required for `mutation`;
`type` is optional only for
`component.set` and `component.remove`. `variant` is optional only for
`ui.element.set`. A variant of another operation or an unknown kind returns
`-32602`. These selectors are forbidden in other views, and `name` is
forbidden in mutation discovery. Exact custom selections
require a registered `game:<type_id>`; use `component.schemas` for its fields.
Unknown operations, unavailable types and impossible selections reject without
editing the world. `Transform` can be set but cannot be removed.

Focused schemas are selected after read-only and shared-session restrictions. They cannot expose a schema hidden from that session's full descriptor. Built-in component discovery is separate from project-defined schemas, which use `component.schemas`. Read the `invariants` and relevant subsystem sections before editing: individual parameter schemas do not express every semantic constraint. Discovery does not advance simulation or mutate authored state. This reduces response size; it does not promise faster descriptor construction or implement an agent provider/MCP adapter.

The initial focused-discovery checkpoint qualified Linux protocol and in-process native tests for malformed selectors, exact projection, state preservation and all three session scopes. Its catalog measured 2,092 bytes and `entity.query` 860 bytes versus 110,867 bytes for full discovery, including the JSON-RPC envelope and newline. At that checkpoint, Windows compilation passed but execution was unqualified. [Historical evidence](evidence/m2-focused-discovery.json). The 0.0.48 mutation checkpoint now qualifies native Windows/Linux execution and records current wire counts separately. [Current evidence and request fixtures](evidence/m2-scoped-mutation-discovery.json).

Schema revision 93 adds [character stance](CHARACTER_STANCE.md): optional frozen
controller profiles, `character_stances` in `runtime.step`, and guarded
`runtime.character_stance` inspection. Desired standing persists while an
obstruction prevents capsule growth. This extension remains outside the stable
authoring-core v1 boundary.

Schema revision 21 added `runtime.status` and scope-aware shared-session discovery. Schema revision 20 added `world.history`, `world.undo` and `world.redo`. Undo/redo use `request_id` and `base_revision`, advance the revision, preserve known entity identities and store durable retry receipts. History is session-local, capped at 32 edits and 16 MiB of compact serialized entity snapshots. A new committed edit clears redo. Failed edits/previews preserve history. See the [history contract and native API](EDITOR.md#shared-service-and-history) for limits and restart behavior.

## Live native player

Schema revision 66 adds owner-pumped `player.start`, `player.inspect`,
`player.control` and `player.capture`. A shared headless host acknowledges
launch separately from graphics readiness and continues servicing clients
between native frames. Pause before external simulation edits; capture current
state through the same live context. See the [task playbook](LIVE_PLAYER.md) for
identity/revision guards, retries, replay restrictions and runtime replacement.

Schema revision 73 adds read-only `player.diagnostics.inspect`, guarded by the
retained `player_id` and `generation`. It returns up to 128 chronological slow
CPU polls with the preceding poll, native clock work and separate audio-operation
wall timings. It neither polls the player nor accesses a device. A terminal CPU
snapshot remains readable until another player replaces that owner. See
[diagnostic observations](LIVE_PLAYER.md#slow-poll-diagnostics) for units, loss
counters and limitations. This additive method is outside authoring-core v1.

## Player preference profiles

`settings.describe`, `settings.inspect` and `settings.transact` manage eight typed sparse player preferences with independent revisions and retry receipts. Schema revision 65 adds the profile and override fields to `runtime.play`. Inspect stored intent separately from resolved launch outcomes; see [the player-settings task and reference](PLAYER_SETTINGS.md) for commands, precedence, units and recovery. These settings do not mutate authored worlds, input-profile files or saved gameplay state.

## Example

Start `./build/headless/poima world build/example.world.json`, then send these lines. The example expects a new document:

```json
{"jsonrpc":"2.0","id":1,"method":"world.inspect"}
{"jsonrpc":"2.0","id":2,"method":"world.transact","params":{"request_id":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","base_revision":0,"ops":[{"op":"entity.create","id":"11111111111111111111111111111111","name":"Harbour"},{"op":"entity.create","id":"22222222222222222222222222222222","name":"Dock","parent":"11111111111111111111111111111111"}]}}
{"jsonrpc":"2.0","id":3,"method":"entity.query","params":{"revision":1,"parent":"11111111111111111111111111111111"}}
{"jsonrpc":"2.0","id":4,"method":"entity.get","params":{"id":"22222222222222222222222222222222","component":"Transform","revision":1}}
{"jsonrpc":"2.0","id":5,"method":"session.close"}
```

The successful transaction returns revision 1, `committed: true`, `replayed: false` and the changed IDs. Every committed transaction persists before reporting success. An unopened document is empty at revision 0; it gets its persistent world ID and file on the first commit. Opening and inspecting alone can create a lock sidecar but does not create the world document. Its provisional world ID can change on reopening before that first commit.

## Operations

| Method | Behavior |
| --- | --- |
| `world.describe` | Parameter schemas, Transform schema, limits and invariants. |
| `world.describe.select` | Exact schemas for up to 12 selections under a shared 24 KiB result budget. |
| `world.inspect` | World identity, revision, entity count, persistence and coordinate convention. |
| `entity.get` | One entity, or its selected built-in component; optional revision guard. |
| `entity.world_transform` | Evaluated column-major world matrix; optional revision guard. |
| `world.lighting` | Resolved enabled lights, ambient fill, exposure and fallback status; optional revision guard. |
| `world.capture` | Capture an exact authored revision using a selected Camera; optional graphics build. Single-sample [scene products](SCENE_PRODUCTS.md) include diagnostic views and bounded raw pixel probes. |
| `entity.query` | Compact, ID-sorted hierarchy pages. Omit `parent` for all entities, use null for roots or an ID for direct children. |
| `world.transact` | Validate a complete operation batch, preview it or persist it atomically. |
| `session.close` | Return a response and close; valid as a notification too. |

Transactions support `entity.create`, `entity.rename`, `entity.reparent`, `entity.delete`, `component.set` and `component.remove`. `world.describe` supplies their exact required fields. Unknown fields and component types are rejected. Create initializes a mandatory Transform with identity rotation/scale and zero position. Reparenting requires explicit `mode: "keep_local"`; preserving world pose is not implemented. Delete requires an explicit `recursive` boolean, and rejects nonrecursive deletion of a parent with children. Deleted IDs remain retired for public creation; known undo history can restore the original entity.

Entity IDs and transaction `request_id` values are caller-generated 32-character lowercase hexadecimal strings, such as a UUID without hyphens. Entity identity is scoped to its world. These transaction IDs differ from the JSON-RPC envelope's response-correlation `id`.

Transforms use a right-handed, Y-up coordinate convention in meters. Position/scale have three numbers, and rotation is a normalized XYZW quaternion (squared-norm tolerance 0.000001). Scale must be positive. All numbers must be finite and have absolute value at most one billion. Names contain 1–256 UTF-8 bytes. The final hierarchy must have existing parents and no cycles; a child may precede its parent creation in the same batch.

## Iteration, conflicts and retries

Read a revision, submit that revision as `base_revision`, and inspect only the entities needed for the next edit. Transactions return changed IDs rather than echoing the full scene. `preview: true` validates the proposed state and returns the proposed next revision with `committed: false`; it neither changes the current revision nor stores a receipt. Whole-document size is enforced during commit; a preview is not a storage-capacity guarantee.

The last 128 committed transactions retain their normalized parameters and original results in the document. Retrying an identical transaction after a lost response or process restart returns that original result with `replayed: true`. It does not repeat the edit or rewind current state. A reused ID with changed parameters fails. An evicted receipt cannot replay; its stale base revision still prevents applying the old edit again. This is a bounded retry window, independent of the session-local undo stack.

Queries can filter by built-in component type. They default to 64 results, up to 256. Continue using the returned `next_after` value as `after` and the same returned `revision`; null means no more results. Continuation requires a revision so an intervening edit produces a conflict instead of silently mixing snapshots. Entities are sorted by ID, not presentation order. Hierarchy queries return names, parents and component type names; get the selected component only when needed.

## Storage and recovery

The version-1 `poima.authored-world` JSON document contains entities, retired IDs and retry receipts. Importing [custom component schemas](CUSTOM_COMPONENTS.md) upgrades it to version 2 with a schema registry and retired type IDs; worlds without this operation retain version 1. The service owns four sidecar names: `.lock`, `.pending`, `.previous` and `.previous.pending`. Do not edit or repurpose them while a session runs.

A cooperative OS lock allows one writer session per document. An empty `.lock` file can remain after closing; file existence does not indicate ownership. Windows and Linux locking were tested separately, not simultaneous cross-OS access through WSL. Direct external editors do not participate in the lock. The service checks file bytes before committing and rejects detected external changes, but does not promise synchronization against concurrent uncooperative writers or aliasing through hard links.

Commit serializes and flushes a staged candidate, publishes the previous primary snapshot as `.previous`, then atomically replaces the primary. In-memory state changes only after publication. Storage failure before primary replacement preserves the current world. An interrupted session can leave staging files; startup ignores them. Power-loss directory durability and interruption at every filesystem instruction are not qualified.

A malformed primary is rejected without silently replacing it with a backup. To recover, close writers, preserve the bad file for diagnosis and explicitly restore `.previous` over the primary. The backup is one prior snapshot, not a history. Opening a valid document reconstructs its authored state and receipts.

Windows operation/stage diagnostics and identical-request recovery are described
in the [storage guide](WORLD_STORAGE_DIAGNOSTICS.md). Capture stderr separately
from protocol stdout; a storage error retains the existing JSON-RPC response.

## Limits and diagnostics

The initial service allows 10,000 live entities, 256 operations per transaction, a 16 MiB world document including receipts/retired IDs, 1 MiB request lines, and JSON nesting up to 64. Revisions are safe JSON integers through 2^53−1. Transactions copy and validate the document; large-world performance, long-lived deletion histories and streaming are not qualified. These limits bound an initial implementation, not final engine capacity.

Requests use JSON-RPC string/integer/null IDs. Notifications execute without responses, including errors; use requests for acknowledged mutations. JSON-RPC batch arrays are unsupported. Duplicate object keys are rejected. Method parameter schemas are provided. A separate [candidate response manifest](../tools/python/poima_client/core_responses.v1.candidate.json) covers nine authored-world methods; broader result contracts remain unfinished.

| Code | Meaning |
| --- | --- |
| `-32700` | Malformed JSON, duplicate keys, excessive nesting or oversized request line. |
| `-32600` | Invalid JSON-RPC envelope or unsupported batch. |
| `-32601` | Unknown method. |
| `-32602` | Invalid parameters, hierarchy, transform or other validation failure. |
| `-32003` | Scene renderer is not built. |
| `-32004` | Missing entity or component. |
| `-32009` | Stale revision or detected external file change. |
| `-32010` | Transaction ID reused with different parameters. |
| `-32020` | Scene rendering/capture failed. |
| `-32000` | Storage/internal operation failure; details on stderr. |

Per-request failures leave the session available. Startup failures use the CLI's one-shot error envelope and exit 4. Valid EOF/close exits 0. Authoring needs no renderer, graphics driver or Python runtime. The optional capture operation needs the graphics build and a native display.

## Verification and remaining work

`tests/world_contract.py` drives the compiled process using Python's standard library. Its cases cover identity defaults, isolated previews, guarded revisions, Unicode filenames/content, persistence, rollback, hierarchy pagination/deletion, retry eviction, malformed requests, write failures, writer exclusion and explicit backup restore. Abrupt termination and lock release are tested on Linux; the WSL harness skips that case for Windows. [Current core qualification](evidence/m2-authoring-api-compatibility.json), [initial service evidence](evidence/m1-world-service.json) and [expanded scene evidence](evidence/m2-scene-capture.json).

The optional EnTT/Jolt runtime provides simulation ECS storage, fixed ticks and live snapshots through additional runtime commands. Shared native sessions, undo/redo, custom component schemas, C# component bindings and root-prop templates are implemented foundations. Nested prefab variants and mature editor workflows remain unfinished. See the [implementation status](IMPLEMENTATION_STATUS.md) for current qualification; this service alone does not complete the engine roadmap.

The [continuous player](PLAYER.md) is exposed as `runtime.play` in schema revision 4. It currently blocks this connection while the window runs, retains live state on return, and shares runtime retry receipts with `runtime.step`. Shared desktop clients use `desktop.capture` with a Scene/Game target and `desktop.play.*`; the legacy ImGui frontend exposes `editor.capture` and its own editor controls. Standalone continuous-player attachment remains future work.

Schema revision 7 adds [static asset import, inspection and instantiation](ASSETS.md), plus `StaticMesh` and `PbrMaterial`. Keep the `<world>.assets` directory with the world document. Import writes cooked assets without changing the authored revision; instantiation uses normal transactions.

Image imports and effective material inspection are available through `asset.image.import`, `asset.image.inspect` and `entity.material`; per-object maps use `PbrTextures`. See the [material authoring contract](MATERIAL_AUTHORING.md) for inheritance, null overrides, resource-resolution errors and frozen runtime behavior. Schema revision 83 exposes [guarded live scalar adoption](LIVE_MATERIALS.md), [texture adoption](LIVE_TEXTURES.md) and separate renderer observation/submission/presentation receipts; these remain outside stable authoring-core v1.

Schema revision 8 adds [authored lighting](LIGHTING.md): `Light` and `LightingEnvironment`, plus `world.lighting` and `runtime.lighting`. Captures/player results include resolved lighting. A scene with any authored lighting suppresses the old preview fallback, including when its lights are disabled.

Schema revision 9 adds [shadow settings and budgets](SHADOWS.md) to Light and LightingEnvironment. Resolved lighting reports effective settings, view count and depth-texel storage.

Schema revision 10 adds `culling` and `profile` controls to world/runtime capture and runtime play, with [draw counters and CPU/GPU timing](RENDER_DIAGNOSTICS.md) in their results.

Schema revision 117 adds optional `draw_instancing` (default true) to capture/play
operations. Set false for direct submission; completed diagnostics retain object
instance counts and separately report actual camera/shadow geometry command counts.
See [ordered draw instancing](DRAW_INSTANCING.md).

Schema revision 11 adds `BoxCollider.motion: "kinematic"`, `motions` on runtime steps/replay segments, `runtime.raycast`, and live motion fields on `runtime.entity`. See [physics interactions](PHYSICS_INTERACTIONS.md).

Schema revision 12 adds `runtime.gameplay.load`, `.inspect`, `.edit` and `.collect`, plus a first-tick `use` input on steps and replay segments. The optional C# module has its own gameplay revision and shares runtime retry receipts; it does not add authored gameplay components or persistent game saves. See the [managed gameplay contract](MANAGED_GAMEPLAY.md).

Schema revision 13 adds `AudioEmitter`/`AcousticMaterial` components, `asset.audio.import`/`.inspect`, and authored/runtime `audio.inspect`/`audio.capture`. The optional Steam Audio backend renders frozen direct-path/HRTF WAV observations without advancing gameplay or opening a device. [Native audio contract](AUDIO.md).

Schema revision 14 adds native sound commands to `runtime.step` and player replay segments, `runtime.audio.voices`, `runtime.audio.replay`, and the optional `runtime.play` audio switch. See [sound-event contracts](AUDIO_EVENTS.md) for bounds, partial-progress behavior and receipt semantics. Frozen audio capture remains a separate observation.

Schema revision 26 adds `runtime.gameplay.load_native` for an inventoried Native AOT artifact, with existing runtime tick/revision guards and retry semantics. An optional expected descriptor hash binds loading to previously inspected metadata. [Native gameplay contract](NATIVE_GAMEPLAY.md).

Schema revision 27 adds `save.status`, `save.configure`, `save.inspect`, `save.write` and `save.load`. Saves use an explicit external root, persisted write receipts and guarded staged replacement without changing the authored document. See the [save-slot contract](RUNTIME.md#durable-save-slots) for examples, frozen content binding, recovery and current limits.

Schema revision 75 adds optional `save.configure.write_mode` and reports the
selected mode in `save.status`. The default is synchronous; background mode
dispatches immutable gameplay checkpoints through the native job executor.
See [gameplay saves](GAMEPLAY_SAVES.md#configure-storage) for continuation,
completion and pending-write guards. Protocol version 1 and authoring-core v1
are unchanged.

Schema revision 76 describes background-save completion during player polling
and the final `runtime.play.pending_gameplay_save` observation. Paused polls do
not advance gameplay or wait for storage; a pending report is not a durability
guarantee. Use the original save ticket to query its outcome. The CLI's
`schema game` separately advertises `save_write_mode` and its required save root.

## Logical UI definitions and state

Authored `ui.element.set/remove` transactions and `world.ui.get/list` use format 4
and participate in history and frozen content identity. Runtime
`runtime.ui.inspect/edit` has an independent revision without advancing physics.
UI-bearing saves use snapshot version 5 and retain control sequence; version 4
remains readable. External save/load operations require the observed UI and
control revisions when replacing an active UI-bearing runtime.

Schema revision 50 adds sparse typed layout/style metadata and the read-only
`world.ui.layout` virtual-viewport observation, available with the optional
native UI backend. These remain development APIs outside authoring-core v1.
See [Game UI](GAME_UI.md#authored-layout-and-styling) for payloads, bounds,
compatibility behavior and presentation limits.

## Development compilation (development)

Schema revision 47 adds discoverable `development.compile`, `development.jobs`,
`development.inspect`, `development.diagnostics`, `development.cancel` and
`development.forget`, plus kind-specific panel/label/button discovery variants.
Compile jobs use a bounded native background worker and session-local retry
receipts; structured compiler feedback omits raw logs and retains actual job
status. Packaged read-only scope hides and rejects these operations in source.
Standalone qualification is separate from execution through a rebuilt world
host; see [development jobs](DEVELOPMENT_JOBS.md) for payloads and limits.

## Reconstruction observations

Schema revision 46 adds optional `ambient_occlusion` to the same capture/play operations. It is a strict object: `mode` is `none` (default) or `gtao`, `quality` is `low`, `medium` (default), or `high`, and `radius` is a finite number in `[0.01,100]` world units (default `1`). Unknown keys and invalid types are rejected even with mode `none`. Enabled AO requires `lighting_path: "deferred"` and `samples: 1`; the `ambient_occlusion` scene debug view also requires enabled AO. Non-color views remain incompatible with reconstruction. Invalid requests preserve authored/runtime state and do not create capture output.

Render diagnostics report the effective `ambient_occlusion` object, logical `ambient_occlusion_buffer_bytes`, and separate `ambient_occlusion_gpu` / `ambient_occlusion_filter_gpu` timing summaries. Scene product probes add `raw_ambient_visibility` and filtered `ambient_visibility`; `1` means unoccluded. These fields describe the interface, not graphics-quality or performance qualification. See [Ambient occlusion](AMBIENT_OCCLUSION.md) for sampling, debug interpretation, memory costs and pending GPU checks.

Schema revision 45 adds `lighting_path` (`forward` by default, or `deferred`) to world/runtime/animation captures and runtime play. Deferred requests require explicit `samples: 1`; invalid options reject without changing authored or runtime state. Diagnostics identify the selected path, extra deferred-buffer bytes (excluding reused HDR and existing scene products), and deferred lighting GPU timing. See [deferred rendering](DEFERRED_RENDERING.md) for bounded GPU qualification, storage costs and remaining limitations.

Schema revision 44 added optional `reconstruction` modes to world/runtime/animation capture and runtime play. Capture operations also accept `capture_frames` to observe repeated rendering of a frozen snapshot. Numeric scene probes include raw and resolved HDR with explicit output coordinates. These additions do not change the authored file format or advance simulation during a capture. FSR requires explicit build preparation and remains opt-in while qualification proceeds; see [reconstruction](RECONSTRUCTION.md).

### Runtime camera lenses

`runtime.camera_lens` reads committed world/foreground lenses and the frozen
authored world baseline at an exact session/tick. `runtime.step.camera_lenses`
applies guarded, retryable complete channel changes. See [the camera-lens
contract](CAMERA_LENSES.md) for persistence, limits and player-FOV composition.
