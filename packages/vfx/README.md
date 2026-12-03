# Layered particle effects

Use [author.py](author.py) to build a reusable effect from named particle
layers. It compiles a recipe into ordinary Poima entities or a hierarchical
spawn template. Each layer keeps its own birth axes, simulation space,
seed, lifetime, and sprite envelopes. One named action can trigger all
layers on the same completed tick. A flow recipe instead supplies each
layer from the same committed water storage port.

## Author an effect

Start with the [Beacon pulse](../../examples/vfx/beacon-pulse.json) recipe.
Cook an image in the target project using
[`asset.image.import`](../../docs/ASSETS.md) and copy the returned
`asset` digest. For this example, use a soft white disc with a transparent
edge. An effect can bind a different image to each texture slot.

Choose a new lowercase UUID for the effect and a separate UUID for the
request. Read the project's current authored revision with `world.inspect`.
From the repository root:

```sh
python3 packages/vfx/author.py preview examples/vfx/beacon-pulse.json \
  --id 43ed96a223a24c4ea4392033b8df050b \
  --request-id 3f05cb57db8f4527abe04659af3c742c \
  --base-revision "$project_revision" --binary "$poima" --project "$project" \
  --position 0 1.5 -4 --texture "soft-disc=$cooked_image"
```

Use `--windows-interop` to run a Windows executable from WSL. Review the
operations and native preview receipt, then repeat with `apply`. Applying
uses a single guarded native transaction. A retry sends the same request
ID and arguments. If the authored revision has changed, inspect the world
and preview the operation again with the current revision and a fresh
request ID. Use `plan` to get the native operation batch without starting
an engine process. A shared-world client can submit those `ops` with the
same native `world.transact` revision and request guards.

Placed effects use the supplied ID as their root entity. Add `--parent
<entity-id>` to attach the effect beneath an existing moving object.
With a parent, the placement position and rotation are local to that
parent. The root and layers inherit the normal rigid-transform constraints.
Place additional copies using new effect IDs.

### Revise a placed effect

Edit the emitter values in the recipe, then run `preview` with `--revise`,
the **existing effect ID**, the current authored revision, a fresh request
ID, and the texture and port bindings for the revised recipe. Omit
`--parent`, `--position`, and `--rotation`. Apply with the same arguments
and `--revise`. Repeat an exact apply request to retrieve its original
native receipt. A fresh request against a stale revision is rejected.

```sh
python3 packages/vfx/author.py preview revised-beacon.json --revise \
  --id "$effect_id" --request-id "$request_id" --base-revision "$project_revision" \
  --binary "$poima" --project "$project" --texture "soft-disc=$cooked_image"
```

Revision replaces the recipe-owned `ParticleEmitter` components in one
native transaction. It keeps the effect root, entity names, parent
relationships, transforms (including authored layer offsets), and other
components. The receipt labels this scope as
`particle_emitter_components_only`. Use ordinary guarded world edits for
placement and names. Keep the same layer keys and burst or flow driver.
An added, removed, or reparented layer, a missing emitter, or an extra
emitter directly beneath the effect root requires a separate structural
edit. A new flow binding still has to resolve to an authored water port.

Use `--mode template` to store a single [hierarchical spawn template](../../docs/RUNTIME_INSTANCES.md).
The supplied ID identifies the template. The compiler derives a root node
and stable layer IDs from it. Applying a new recipe to the same template ID
revises the template. Spawn the template with the normal runtime or gameplay
API. Every active copy using a particular action responds to that action.
Use distinct action names for effects that should respond independently.

Bind the recipe's action in a [complete named input profile](../../docs/INPUT_ACTIONS.md)
for interactive play. For a verifier or replay, supply the corresponding
semantic action's pressed edge. Inspect source poses, live particle
positions and sprite presentation with `runtime.particles.inspect`.

## Attach to an open project

Use `--endpoint` with the [shared local session](../../docs/SHARED_SESSIONS.md)
name and pass `--world-id` from `world.inspect` for the intended project.
Use the same inspection's revision as `--base-revision`. The recipe author
checks the live world identity before it sends a transaction. Both
`preview` and `apply` work through the shared endpoint, including `--revise`.

```sh
python3 packages/vfx/author.py preview revised-beacon.json --revise \
  --endpoint "$endpoint" --world-id "$world_id" --base-revision "$project_revision" \
  --id "$effect_id" --request-id "$request_id" --binary "$poima" \
  --texture "soft-disc=$cooked_image"
```

Pass `--project` for a flow recipe so the CLI can verify the bound water
package's port table. When supplied, the local manifest must point to an
entry world with the same ID as the live endpoint. The water asset still
has to match the native dependency digest. The executable must use the
same OS transport as the host. The recipe command disconnects its bridge
when it exits, leaving the editor and other clients running. Inspect
again after a revision conflict. An exact retry uses the same endpoint,
world ID, request ID, base revision and recipe arguments.

## Bind spray layers to water flow

Use the [spillway spray recipe](../../examples/vfx/spillway-spray.json) at
the landing of a water sheet or reservoir overflow. Pass `--port` with the
actual authored storage port ID. Use `--parent` for the existing rigid
landing source when the effect should be positioned relative to it. A
placed effect can use either driver on the same parent as an existing
particle or audio source.

A `poima.vfx-flow` version 1 recipe supplies `name` and `layers`. Each
layer supplies `flow` with `microlitres_per_particle`,
`max_particles_per_tick`, and optional `direction`. The author command
binds that profile to the selected port in every layer, and reports the
combined per-tick cap. The engine samples committed transfer volume,
retains each fractional phase and lets existing particles finish after
the gate closes. See the [water-flow contract](../../docs/PARTICLES.md#drive-spray-from-committed-water-flow).

Preview and apply verify the port against the current authored water
asset. The CLI asks native `world.dependencies` to resolve that asset
and checks its bounded, digest-matched port table. Use `plan` while the
water binding is still staged. Its `flow_binding` is unchecked, and its
returned operations can join the intended `water.set` in a guarded authoring
transaction.

## Named burst recipe format

A version 1 `poima.vfx-burst` document supplies `name`, `action`, and
`layers`. An effect has one to 16 layers. Each layer has a unique `key`,
a `count` of 1 to 1,024 births per press, and an `emitter` object using the
native [ParticleEmitter fields](../../docs/PARTICLES.md). Optional
`position_m` and XYZW `rotation` values are relative to the effect root.
Keep layer keys stable to preserve their derived identities.

Specify `spawn_space` and `simulation_space` independently on every layer.
For example, a local simulation flash follows the moving effect root, and
a world simulation mist stays where it was born and drifts in world space.
For a sprite layer, `sprite.texture` is a slot name resolved by
`--texture slot=sha256`. The CLI inspects each cooked image in the project before the native preview
validates the assembled components.

The recipe owns the named burst binding. Its finite layers can use
particle lifetime and opacity curves to stagger the visible beats.
Particle birth takes place on the trigger tick. Continuous rate, rain, and ribbon drivers have their own native authoring contracts.
The CLI reports requested births per press. The engine applies source and
particle capacities at runtime, and observation reports any drops.
