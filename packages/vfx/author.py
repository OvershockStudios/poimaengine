#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Plan, preview and publish layered named-burst effects through Poima authoring."""
import argparse
from copy import deepcopy
import json
import math
from pathlib import Path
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


def plan(recipe, effect_id, bindings, *, mode='place', parent=None, position=(0, 0, 0), rotation=IDENTITY):
    """Compile a recipe into native operations without changing a world."""
    require(hex_string(effect_id, 32) and int(effect_id, 16) != 0, 'Effect ID must be a nonzero lowercase UUID.')
    require(mode in ('place', 'template'), 'Choose place or template.')
    require(parent is None or (mode == 'place' and hex_string(parent, 32) and parent != effect_id
                               and int(parent, 16) != 0), 'Only placed effects may have an existing parent.')
    fields(recipe, ('format', 'version', 'name', 'action', 'layers'))
    require(recipe['format'] == 'poima.vfx-burst' and type(recipe['version']) is int and recipe['version'] == 1,
            'Expected poima.vfx-burst version 1.')
    title, action, layers = recipe['name'], recipe['action'], recipe['layers']
    require(isinstance(title, str) and title.strip() and len(title) <= 96, 'An effect needs a name up to 96 characters.')
    require(name(action), 'The trigger must be a valid named input action.')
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
        fields(layer, ('key', 'count', 'emitter'), ('position_m', 'rotation'))
        key, count, emitter = layer['key'], layer['count'], deepcopy(layer['emitter'])
        require(name(key) and key not in roles, 'Each layer needs a unique stable key.')
        require(type(count) is int and 1 <= count <= 1024, f'Layer {key} needs 1 to 1024 particles per press.')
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
        emitter['burst'] = dict(action=action, count=count)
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
    return dict(mode=mode, id=effect_id, root=root, layers=roles, action=action,
                requested_births_per_press=requested, textures=dict(sorted(bindings.items())), ops=operations)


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
                      parent=args.parent, position=args.position, rotation=args.rotation)
        if args.command != 'plan':
            sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'tools/python'))
            from poima_client import RpcError, WorldClient
            project = str(args.project.resolve())
            if args.windows_interop:
                project = subprocess.check_output(['wslpath', '-w', project], text=True).strip()
            with WorldClient.open(args.binary.resolve(), project=project) as client:
                try:
                    for digest in sorted(set(result['textures'].values())):
                        image = client.call('asset.image.inspect', dict(asset=digest))
                        require(image['asset'] == digest, f'Cooked texture identity differs for {digest}.')
                    result['transaction'] = client.call('world.transact', dict(
                        request_id=args.request_id, base_revision=args.base_revision, ops=result['ops'],
                        preview=args.command == 'preview'))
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
