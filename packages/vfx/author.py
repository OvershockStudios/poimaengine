#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Plan, publish and diagnose layered particle effects through Poima authoring."""
import argparse
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import uuid


ACTION = re.compile(r'[a-z][a-z0-9_.-]{0,63}')
IDENTITY = (0, 0, 0, 1)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, required, optional=()):
    require(isinstance(obj, dict), 'Expected a JSON object.')
    missing = set(required) - obj.keys()
    unknown = obj.keys() - set(required) - set(optional)
    require(not missing and not unknown, f'Missing fields {sorted(missing)}. Unknown fields {sorted(unknown)}.')


def name(value):
    return isinstance(value, str) and bool(ACTION.fullmatch(value))


def hex_string(value, length):
    return isinstance(value, str) and bool(re.fullmatch(r'[0-9a-f]{%d}' % length, value))


def vector(value, length):
    return isinstance(value, (list, tuple)) and len(value) == length and all(
        type(axis) in (int, float) and -1_000_000 <= axis <= 1_000_000 for axis in value)


def transform(position, rotation=IDENTITY):
    require(vector(position, 3), 'Position must have three finite axes within one million metres.')
    require(vector(rotation, 4) and math.isclose(math.hypot(*rotation), 1, abs_tol=1e-6),
            'Rotation must be a unit XYZW quaternion.')
    return dict(position=list(position), rotation=list(rotation), scale=[1, 1, 1])


def layer_entity(namespace, key):
    return uuid.uuid5(namespace, 'layer/' + key).hex


def flow_profile(value, port):
    fields(value, ('microlitres_per_particle', 'max_particles_per_tick'), ('direction',))
    volume, limit = value['microlitres_per_particle'], value['max_particles_per_tick']
    require(type(volume) is int and 1 <= volume <= 1_000_000_000,
            'Flow layers need 1 to 1,000,000,000 microlitres per particle.')
    require(type(limit) is int and 1 <= limit <= 64, 'Flow layers need 1 to 64 particles per tick.')
    require(value.get('direction', 'forward') in ('forward', 'reverse', 'both'),
            'Flow layer direction must be forward, reverse or both.')
    return dict(value, port=port)

def plan(recipe, effect_id, bindings, *, mode='place', parent=None, position=(0, 0, 0), rotation=IDENTITY, port=None):
    """Compile a recipe into native operations without changing a world."""
    require(hex_string(effect_id, 32) and int(effect_id, 16) != 0, 'Effect ID must be a nonzero lowercase UUID.')
    require(mode in ('place', 'template'), 'Choose place or template.')
    require(parent is None or (mode == 'place' and hex_string(parent, 32) and parent != effect_id
                               and int(parent, 16) != 0), 'Only placed effects may have an existing parent.')
    require(isinstance(recipe, dict), 'Expected a JSON recipe object.')
    driver = recipe.get('format')
    require(driver in ('poima.vfx-burst', 'poima.vfx-flow'), 'Expected a poima.vfx-burst or poima.vfx-flow recipe.')
    burst = driver == 'poima.vfx-burst'
    required = ('format', 'version', 'name', 'layers') + (('action',) if burst else ())
    fields(recipe, required)
    require(type(recipe['version']) is int and recipe['version'] == 1, 'Expected recipe version 1.')
    title, layers = recipe['name'], recipe['layers']
    require(isinstance(title, str) and title.strip() and len(title) <= 96, 'An effect needs a name up to 96 characters.')
    if burst:
        require(port is None and name(recipe['action']), 'Burst recipes need a named input action and no port binding.')
    else:
        require(name(port), 'Flow recipes need a named storage port binding.')
    require(isinstance(layers, list) and 1 <= len(layers) <= 16, 'An effect needs 1 to 16 emitter layers.')
    require(isinstance(bindings, dict) and all(name(key) and hex_string(digest, 64) for key, digest in bindings.items()),
            'Each texture binding needs a slot name and lowercase cooked image SHA-256.')

    namespace = uuid.UUID(effect_id)
    root = effect_id if mode == 'place' else uuid.uuid5(namespace, 'root').hex
    nodes = {root: dict(name=title, parent=parent, components={'Transform': transform(position, rotation)})}
    roles = {}
    slots = set()
    requested = 0
    for layer in layers:
        fields(layer, ('key', 'emitter', 'count' if burst else 'flow'), ('position_m', 'rotation'))
        key, emitter = layer['key'], deepcopy(layer['emitter'])
        require(name(key) and key not in roles, 'Each layer needs a unique stable key.')
        require(isinstance(emitter, dict), f'Layer {key} needs a ParticleEmitter object.')
        require(emitter.get('spawn_space') in ('local', 'world') and emitter.get('simulation_space') in ('local', 'world'),
                f'Layer {key} must specify both particle spaces.')
        require(type(emitter.get('particles_per_second', 0)) is int and emitter.get('particles_per_second', 0) == 0
                and not emitter.keys() & {'burst', 'emission_toggle_action', 'rain', 'water_flow', 'ribbon'},
                f'Layer {key} must use the recipe trigger as its birth driver.')
        if 'sprite' in emitter:
            sprite = emitter['sprite']
            require(isinstance(sprite, dict) and name(sprite.get('texture')),
                    f'Layer {key} needs a named texture slot.')
            slot = sprite['texture']
            require(slot in bindings, f'No cooked texture bound to slot {slot!r}.')
            slots.add(slot)
            sprite['texture'] = bindings[slot]
        if burst:
            count = layer['count']
            require(type(count) is int and 1 <= count <= 1024, f'Layer {key} needs 1 to 1024 particles per press.')
            emitter['burst'] = dict(action=recipe['action'], count=count)
        else:
            emitter['water_flow'] = flow_profile(layer['flow'], port)
            count = emitter['water_flow']['max_particles_per_tick']
        node = layer_entity(namespace, key)
        roles[key] = node
        nodes[node] = dict(name=key, parent=root, components={
            'Transform': transform(layer.get('position_m', (0, 0, 0)), layer.get('rotation', IDENTITY)),
            'ParticleEmitter': emitter,
        })
        requested += count

    require(slots == bindings.keys(), f'Unused texture bindings {sorted(bindings.keys() - slots)}.')
    if mode == 'template':
        operations = [dict(op='template.set', id=effect_id, name=title, root=root, entities=nodes)]
    else:
        operations = []
        for node, definition in nodes.items():
            operations.append(dict(op='entity.create', id=node, name=definition['name'], parent=definition['parent']))
            operations.extend(dict(op='component.set', id=node, type=kind, value=value)
                              for kind, value in definition['components'].items())
    birth_driver = (dict(action=recipe['action'], requested_births_per_press=requested) if burst
                    else dict(port=port, max_requested_births_per_tick=requested,
                              flow_binding=dict(status='unchecked', method='offline_plan')))
    return dict(mode=mode, id=effect_id, root=root, layers=roles, textures=dict(sorted(bindings.items())),
                ops=operations, **birth_driver)


def validate_revision_target(client, result, revision):
    from poima_client import RpcError

    root = result['root']
    try:
        client.call('entity.get', dict(id=root, revision=revision))
    except RpcError as error:
        if error.code != -32004:
            raise
        raise ValueError(f'Placed effect root {root} does not exist. Use placement for a new effect.') from error

    # An extra direct emitter could be an old recipe layer. Refuse to guess ownership.
    children = client.call('entity.query', dict(parent=root, revision=revision, component='ParticleEmitter', limit=17))
    actual = {row['id'] for row in children['entities']}
    expected = set(result['layers'].values())
    require(actual == expected and children['next_after'] is None,
            'Unsupported layer structure. Revision requires the same layer keys and direct emitter children. '
            f'Missing IDs: {", ".join(sorted(expected - actual)) or "(none)"}. '
            f'Unexpected IDs: {", ".join(sorted(actual - expected)) or "(none)"}'
            f'{" (truncated)" if children["next_after"] is not None else ""}.')
    driver = 'water_flow' if 'port' in result else 'burst'
    for key, entity in sorted(result['layers'].items()):
        emitter = client.call('entity.get', dict(id=entity, component='ParticleEmitter', revision=revision))['value']
        require(driver in emitter and not emitter.keys() & ({'burst', 'water_flow', 'rain', 'ribbon'} - {driver})
                and not emitter.get('particles_per_second', 0),
                f'Unsupported driver change on layer {key!r}. Keep the placed layer’s burst or flow driver.')


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f'Duplicate JSON key {key!r}.')
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError(f'Non-finite JSON number {value!r}.')


def finite_float(value):
    result = float(value)
    require(math.isfinite(result), f'Non-finite JSON number {value!r}.')
    return result


def load_recipe(path):
    with path.open('rb') as stream:
        data = stream.read(65537)
    require(len(data) <= 65536, 'Recipe exceeds 64 KiB.')
    return json.loads(data, object_pairs_hook=unique_object, parse_float=finite_float,
                      parse_constant=invalid_constant)



def project_world_path(project_path):
    manifest = load_recipe(project_path)
    entry = manifest.get('entry', {}).get('world') if isinstance(manifest, dict) else None
    require(isinstance(entry, str) and '\\' not in entry and ':' not in entry,
            'The project manifest needs a relative entry world path.')
    relative_world = PurePosixPath(entry)
    require(entry and not relative_world.is_absolute() and '..' not in relative_world.parts,
            'The entry world path must stay inside the project.')
    world_path = project_path.parent / str(relative_world)
    require(world_path.resolve().is_relative_to(project_path.parent), 'The entry world path leaves the project.')
    return world_path


def verify_project_world(project_path, expected_world_id):
    world_path = project_world_path(project_path)
    limit = 16 * 1024 * 1024  # Native authored-world document limit.
    with world_path.open('rb') as stream:
        contents = stream.read(limit + 1)
    require(len(contents) <= limit, 'The project entry world exceeds 16 MiB.')
    world = json.loads(contents)
    require(isinstance(world, dict) and world.get('world_id') == expected_world_id,
            'The local project entry world ID does not match the shared endpoint.')



def verify_port(client, project_path, world, port):
    revision = world['revision']
    binding = world.get('water') or {}
    digest = binding.get('asset')
    require(hex_string(digest, 64), 'The project needs a bound water region to verify a port. Use plan for staged authoring.')
    dependencies = client.call('world.dependencies')
    require(dependencies['revision'] == revision, 'The authored water binding changed. Inspect the project and retry.')
    filename = digest + '.pwater'
    assets = [row for row in dependencies['assets'] if row.get('sha256') == digest and row.get('filename') == filename]
    require(len(assets) == 1, 'The bound water package was not resolved by native dependency inspection.')
    byte_count = assets[0]['bytes']
    require(type(byte_count) is int and 0 < byte_count <= 256 * 1024, 'The water package exceeds its native byte bounds.')

    world_path = project_world_path(project_path)
    package = world_path.with_name(world_path.name + '.assets') / filename
    require(package.resolve().is_relative_to(project_path.parent), 'The water package path leaves the project.')
    with package.open('rb') as stream:
        contents = stream.read(byte_count + 1)
    require(len(contents) == byte_count and hashlib.sha256(contents).hexdigest() == digest,
            'The water package changed after native dependency inspection.')
    region = json.loads(contents)
    storage = region.get('storage') or {}
    ports = storage.get('ports', [])
    require(region.get('format') == 'poima.water.region' and isinstance(ports, list) and len(ports) <= 128,
            'Could not read authored storage ports from the verified water package.')
    names = sorted(row['id'] for row in ports)
    require(port in names, f'Water port {port!r} is absent from the bound region. Available ports: {", ".join(names) or "(none)"}.')
    return dict(status='verified', method='authored_water_asset', asset=digest, revision=revision, port=port)

def texture_bindings(entries):
    bindings = {}
    for entry in entries:
        key, separator, digest = entry.partition('=')
        require(separator and key not in bindings, 'Use one --texture slot=sha256 per slot.')
        bindings[key] = digest
    return bindings


def flow_issue(source, flow, profile, port, spawned, dropped):
    if not source['emitting']:
        return 'emission_disabled'
    if port is None:
        return 'runtime_port_missing'
    discharge = port['discharge_m3_s']
    if discharge == 0:
        return 'no_port_transfer'
    if (profile.get('direction', 'forward') == 'forward' and discharge < 0
            or profile.get('direction') == 'reverse' and discharge > 0):
        return 'transfer_opposes_direction'
    if flow['volume_microlitres'] == 0:
        return 'transfer_below_volume_resolution'
    if dropped:
        return 'births_dropped'
    if flow['scheduled_births'] == 0:
        return 'accumulating_flow_credit'
    if flow['volume_microlitres'] > profile['microlitres_per_particle'] * profile['max_particles_per_tick']:
        return 'per_tick_flow_cap'
    return 'births_observed' if spawned else 'scheduled_without_observed_births'


def diagnose_flow(client, recipe, effect_id, ticks):
    fields(recipe, ('format', 'version', 'name', 'layers'))
    require(recipe['format'] == 'poima.vfx-flow' and type(recipe['version']) is int and recipe['version'] == 1,
            'Diagnosis requires a version 1 flow recipe.')
    require(hex_string(effect_id, 32) and int(effect_id, 16) != 0, 'Effect ID must be a nonzero lowercase UUID.')
    layers = recipe['layers']
    require(isinstance(layers, list) and 1 <= len(layers) <= 16, 'An effect needs 1 to 16 emitter layers.')
    keys = [layer.get('key') if isinstance(layer, dict) else None for layer in layers]
    require(all(name(key) for key in keys) and len(set(keys)) == len(keys), 'Each layer needs a unique stable key.')
    require(type(ticks) is int and 1 <= ticks <= 120, 'Choose 1 to 120 simulation ticks.')

    # Authoring reads are pinned to the revision that starts this fresh probe.
    from poima_client import RpcError
    revision = client.call('world.inspect')['revision']
    authored = {}
    namespace = uuid.UUID(effect_id)
    for key in keys:
        entity = layer_entity(namespace, key)
        try:
            authored[key] = (entity, client.call('entity.get', dict(id=entity, revision=revision))['value'])
        except RpcError as error:
            if error.code != -32004:
                raise
            authored[key] = (entity, None)

    session = uuid.uuid4().hex
    client.call('runtime.start', dict(session_id=session, revision=revision))

    def step(before, count):
        return client.call('runtime.step', dict(session_id=session, request_id=uuid.uuid4().hex,
                                                expected_tick=before, ticks=count))['current_tick']

    def sources(tick):
        observed = client.call('runtime.particles.inspect', dict(session_id=session, tick=tick, limit=1))
        return {row['entity']: row for row in observed['sources'] if not row['draining']}

    before = step(0, ticks - 1) if ticks > 1 else 0
    previous = sources(before)
    tick = step(before, 1)
    current = sources(tick)
    water = client.call('runtime.water.inspect', dict(session_id=session, tick=tick))
    ports = {port['id']: port for port in (water.get('storage') or {}).get('ports', [])}
    result = {}
    for key, (entity, definition) in authored.items():
        layer = result[key] = dict(entity=entity)
        if definition is None:
            layer['status'] = 'layer_missing'
            continue
        emitter = definition['components'].get('ParticleEmitter', {})
        profile = emitter.get('water_flow')
        if definition.get('parent') != effect_id:
            layer['status'] = 'unexpected_parent'
        elif profile is None:
            layer['status'] = 'flow_emitter_missing'
        elif entity not in current:
            layer['status'] = 'runtime_source_missing'
        else:
            source = current[entity]
            flow = source['water_flow']
            port = ports.get(flow['port'])
            prior_counts = previous.get(entity, {}).get('counts', {})
            spawned, dropped = (source['counts'][name] - prior_counts.get(name, 0) for name in ('spawned', 'dropped'))
            status = (flow_issue(source, flow, profile, port, spawned, dropped)
                      if flow['tick'] == tick or not source['emitting'] else 'flow_sample_not_current')
            layer.update(status=status, emitting=source['emitting'], counts=source['counts'],
                         spawned_last_tick=spawned, dropped_last_tick=dropped, flow=flow, budget=profile,
                         port=None if port is None else {name: port[name] for name in ('openness', 'discharge_m3_s')},
                         world_position_m=source['position_m'], world_rotation=source['rotation'],
                         spawn_space=emitter['spawn_space'], simulation_space=emitter['simulation_space'],
                         texture=emitter.get('sprite', {}).get('texture'))
    return dict(scope='fresh_runtime_probe', revision=revision, tick=tick, effect=effect_id, layers=result)


def diagnose(argv):
    parser = argparse.ArgumentParser(prog=f'{Path(sys.argv[0]).name} diagnose',
                                     description='Inspect committed flow and births for a placed effect.')
    parser.add_argument('recipe', type=Path)
    parser.add_argument('--id', required=True, help='Stable UUID of the placed effect.')
    parser.add_argument('--project', required=True, type=Path)
    parser.add_argument('--binary', required=True, type=Path)
    parser.add_argument('--ticks', default=30, type=int, help='Sample the final tick after advancing 1 to 120 ticks.')
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args(argv)
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'tools/python'))
    from poima_client import RpcError, TransportError, WorldClient
    try:
        project = str(args.project.resolve())
        if args.windows_interop:
            project = subprocess.check_output(['wslpath', '-w', project], text=True).strip()
        with WorldClient.open(args.binary.resolve(), project=project) as client:
            try:
                result = diagnose_flow(client, load_recipe(args.recipe), args.id, args.ticks)
            finally:
                client.call('session.close')
    except RpcError as error:
        print(json.dumps(dict(error=dict(code=error.code, message=error.message, data=error.data))))
        return 1
    except (OSError, ValueError, TransportError) as error:
        parser.exit(2, f'{error}\n')
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0

def main():
    if sys.argv[1:2] == ['diagnose']:
        return diagnose(sys.argv[2:])
    parser = argparse.ArgumentParser(description=__doc__, epilog='Use diagnose --help to inspect placed flow layers.')
    parser.add_argument('command', choices=('plan', 'preview', 'apply'))
    parser.add_argument('recipe', type=Path)
    parser.add_argument('--id', required=True, help='Stable UUID for the effect or template.')
    parser.add_argument('--mode', choices=('place', 'template'), default='place')
    parser.add_argument('--revise', action='store_true', help='Preview or apply new emitter parameters on existing placed layers.')
    parser.add_argument('--parent', help='Existing parent entity for a placed effect.')
    parser.add_argument('--position', type=float, nargs=3, metavar=('X', 'Y', 'Z'))
    parser.add_argument('--rotation', type=float, nargs=4, metavar=('X', 'Y', 'Z', 'W'))
    parser.add_argument('--port', help='Bind a flow recipe to a named water storage port.')
    parser.add_argument('--texture', action='append', default=[], help='Bind a recipe texture slot to a cooked image digest.')
    parser.add_argument('--binary', type=Path)
    parser.add_argument('--project', type=Path, help='Project manifest, required for standalone or shared flow authoring.')
    parser.add_argument('--endpoint', help='Attach to an already open local authoring session.')
    parser.add_argument('--world-id', help='Expected native world ID when using a shared endpoint.')
    parser.add_argument('--base-revision', type=int)
    parser.add_argument('--request-id')
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args()
    if args.command == 'plan' and (args.endpoint is not None or args.world_id is not None):
        parser.error('Use --endpoint and --world-id with preview or apply.')
    if args.endpoint is not None and (not hex_string(args.world_id, 32) or int(args.world_id, 16) == 0):
        parser.error('A shared endpoint requires --world-id from the intended project.')
    if args.endpoint is None and args.world_id is not None:
        parser.error('--world-id requires --endpoint.')
    if args.command != 'plan' and (args.binary is None or args.base_revision is None or args.base_revision < 0
                                   or not hex_string(args.request_id, 32) or int(args.request_id, 16) == 0):
        parser.error('Preview and apply require --binary, --base-revision and a nonzero --request-id.')
    if args.command != 'plan' and args.project is None and (args.endpoint is None or args.port is not None):
        parser.error('Standalone and shared flow authoring require --project.')
    if args.revise and (args.command == 'plan' or args.mode != 'place'
                        or any(value is not None for value in (args.parent, args.position, args.rotation))):
        parser.error('--revise requires placed preview or apply without placement options.')
    try:
        result = plan(load_recipe(args.recipe), args.id, texture_bindings(args.texture), mode=args.mode,
                      parent=args.parent, position=args.position or (0, 0, 0), rotation=args.rotation or IDENTITY,
                      port=args.port)
    except (OSError, ValueError) as error:
        parser.exit(2, f'{error}\n')
    if args.command == 'plan':
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'tools/python'))
    from poima_client import OutcomeUnknown, RpcError, TransportError, WorldClient

    try:
        if args.revise:
            result['ops'] = sorted((op for op in result['ops'] if op.get('type') == 'ParticleEmitter'),
                                   key=lambda op: op['id'])
            result['revision_scope'] = 'particle_emitter_components_only'
        project_path = None if args.project is None else args.project.resolve()
        if args.endpoint is not None:
            connection = WorldClient.connect(args.binary.resolve(), args.endpoint)
        else:
            project = str(project_path)
            if args.windows_interop:
                project = subprocess.check_output(['wslpath', '-w', project], text=True).strip()
            connection = WorldClient.open(args.binary.resolve(), project=project)
        with connection as client:
            shared = args.endpoint is not None
            world = client.call('world.inspect') if shared or args.revise or args.port is not None else None
            if shared:
                require(world['world_id'] == args.world_id, 'The shared endpoint has a different world ID.')
                require(not world['read_only'], 'The shared endpoint is read-only.')
                client.discover('method', 'world.transact')
                if project_path is not None:
                    verify_project_world(project_path, world['world_id'])
                result['world_id'] = world['world_id']
            if world is not None and world['revision'] < args.base_revision:
                raise ValueError('The requested base revision is ahead of the authored world.')
            # A stale revision can only resolve an exact committed request or fail the native guard.
            if world is None or world['revision'] == args.base_revision:
                if args.revise:
                    validate_revision_target(client, result, args.base_revision)
                for digest in sorted(set(result['textures'].values())):
                    image = client.call('asset.image.inspect', dict(asset=digest))
                    require(image['asset'] == digest, f'Cooked texture identity differs for {digest}.')
                if args.port is not None and world['revision'] == args.base_revision:
                    result['flow_binding'] = verify_port(client, project_path, world, args.port)
            result['transaction'] = client.call('world.transact', dict(
                request_id=args.request_id, base_revision=args.base_revision, ops=result['ops'],
                preview=args.command == 'preview'))
            if args.port is not None and result['transaction']['replayed']:
                result['flow_binding'] = dict(status='replayed', method='original_transaction_receipt')
    except RpcError as error:
        print(json.dumps(dict(error=dict(code=error.code, message=error.message, data=error.data))))
        return 1
    except OutcomeUnknown as error:
        parser.exit(2, f'{error} Recheck the endpoint and repeat the exact request if its outcome is unknown.\n')
    except (OSError, ValueError, TransportError, subprocess.CalledProcessError) as error:
        parser.exit(2, f'{error}\n')
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    raise SystemExit(main())
