#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Plan, preview and publish layered particle effects through Poima authoring."""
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
        node = uuid.uuid5(namespace, 'layer/' + key).hex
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

    manifest = load_recipe(project_path)
    entry = manifest.get('entry', {}).get('world') if isinstance(manifest, dict) else None
    require(isinstance(entry, str) and '\\' not in entry and ':' not in entry,
            'The project manifest needs a relative entry world path.')
    relative_world = PurePosixPath(entry)
    require(entry and not relative_world.is_absolute() and '..' not in relative_world.parts,
            'The entry world path must stay inside the project.')
    package = project_path.parent / (str(relative_world) + '.assets') / filename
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('plan', 'preview', 'apply'))
    parser.add_argument('recipe', type=Path)
    parser.add_argument('--id', required=True, help='Stable UUID for the effect or template.')
    parser.add_argument('--mode', choices=('place', 'template'), default='place')
    parser.add_argument('--parent', help='Existing parent entity for a placed effect.')
    parser.add_argument('--position', type=float, nargs=3, default=(0, 0, 0), metavar=('X', 'Y', 'Z'))
    parser.add_argument('--rotation', type=float, nargs=4, default=IDENTITY, metavar=('X', 'Y', 'Z', 'W'))
    parser.add_argument('--port', help='Bind a flow recipe to a named water storage port.')
    parser.add_argument('--texture', action='append', default=[], help='Bind a recipe texture slot to a cooked image digest.')
    parser.add_argument('--binary', type=Path)
    parser.add_argument('--project', type=Path)
    parser.add_argument('--base-revision', type=int)
    parser.add_argument('--request-id')
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args()
    if args.command != 'plan' and (args.binary is None or args.project is None or args.base_revision is None
                                   or args.base_revision < 0 or not hex_string(args.request_id, 32)
                                   or int(args.request_id, 16) == 0):
        parser.error('Preview and apply require --binary, --project, --base-revision and a nonzero --request-id.')
    try:
        result = plan(load_recipe(args.recipe), args.id, texture_bindings(args.texture), mode=args.mode,
                      parent=args.parent, position=args.position, rotation=args.rotation, port=args.port)
        if args.command != 'plan':
            sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'tools/python'))
            from poima_client import RpcError, WorldClient
            project_path = args.project.resolve()
            project = str(project_path)
            if args.windows_interop:
                project = subprocess.check_output(['wslpath', '-w', project], text=True).strip()
            with WorldClient.open(args.binary.resolve(), project=project) as client:
                try:
                    for digest in sorted(set(result['textures'].values())):
                        image = client.call('asset.image.inspect', dict(asset=digest))
                        require(image['asset'] == digest, f'Cooked texture identity differs for {digest}.')
                    if args.port is not None:
                        world = client.call('world.inspect')
                        if world['revision'] == args.base_revision:
                            result['flow_binding'] = verify_port(client, project_path, world, args.port)
                        elif world['revision'] < args.base_revision:
                            raise ValueError('The requested base revision is ahead of the authored world.')
                    result['transaction'] = client.call('world.transact', dict(
                        request_id=args.request_id, base_revision=args.base_revision, ops=result['ops'],
                        preview=args.command == 'preview'))
                    if args.port is not None and result['transaction']['replayed']:
                        result['flow_binding'] = dict(status='replayed', method='original_transaction_receipt')
                except RpcError as error:
                    client.call('session.close')
                    print(json.dumps(dict(error=dict(code=error.code, message=error.message, data=error.data))))
                    return 1
                client.call('session.close')
    except (OSError, ValueError) as error:
        parser.exit(2, f'{error}\n')
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    raise SystemExit(main())
