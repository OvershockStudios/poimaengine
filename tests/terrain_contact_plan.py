#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Derive contact points from a cooked offset mesh and review them on native terrain."""

import argparse
import base64
import json
import math
from pathlib import Path
import struct

from ground_placements_contract import (
    WorldClient, component, invoke, native, new_id, pose, save, uid,
)


def write_block(path):
    points = [(x, y, z) for y in (.5, 1) for x in (1, 2) for z in (-.25, .25)]
    indices = [0, 2, 3, 0, 3, 1, 4, 7, 6, 4, 5, 7, 0, 4, 6, 0, 6, 2,
               1, 3, 7, 1, 7, 5, 0, 1, 5, 0, 5, 4, 2, 6, 7, 2, 7, 3]
    return write_mesh(path, points, indices)


def write_mesh(path, points, indices):
    positions = b''.join(struct.pack('<3f', *point) for point in points)
    data = positions + struct.pack(f'<{len(indices)}H', *indices)
    return save(path, dict(
        asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])],
        nodes=[dict(mesh=0, translation=[8, 9, 10])],
        meshes=[dict(primitives=[dict(attributes=dict(POSITION=0), indices=1)])],
        buffers=[dict(byteLength=len(data),
                      uri='data:application/octet-stream;base64,' + base64.b64encode(data).decode())],
        bufferViews=[dict(buffer=0, byteOffset=0, byteLength=len(positions)),
                     dict(buffer=0, byteOffset=len(positions), byteLength=len(data)-len(positions))],
        accessors=[dict(bufferView=0, componentType=5126, count=len(points), type='VEC3',
                        min=[min(axis) for axis in zip(*points)], max=[max(axis) for axis in zip(*points)]),
                   dict(bufferView=1, componentType=5123, count=len(indices), type='SCALAR')],
    ))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    root = args.output.resolve()
    root.mkdir(parents=True)
    binary = args.binary.resolve()
    path = root/'world.json'
    world = native(path, args.windows_interop)
    source = write_block(root/'block.gltf')
    slope = .25
    angle = math.atan(slope)
    fixtures = ((10, 'Float', -2, .1, .02),
                (11, 'Embed', -1, -.08, .02),
                (12, 'Intentional clearance', 0, .2, .24))
    with WorldClient.open(binary, world, trace_directory=root/'authoring-wire') as client:
        recipe = save(root/'terrain.json', dict(format='poima.terrain.heightfield', version=1,
                      samples_x=2, samples_z=2, tile_cells=1, origin_m=[-4, 0, -4],
                      spacing_m=[8, 8], heights_m=[0, 2, 0, 2])).read_text(encoding='utf-8')
        preview = client.call('world.terrain.inspect', dict(recipe=recipe))
        cooked = client.call('world.terrain.cook', dict(recipe=recipe,
                             expected_recipe_sha256=preview['recipe_sha256']))
        tile, = cooked['tiles']
        terrain = dict(asset=tile['asset'], primitive=tile['primitive'])
        model = client.call('asset.import', dict(source=native(source, args.windows_interop)))
        operations = [
            *pose(1, 'Sloped terrain'),
            component(1, 'StaticMesh', terrain | dict(visible=True)),
            component(1, 'MeshCollider', terrain | dict(surface='ground', friction=.5, restitution=0)),
        ]
        for index, name, x, gap, _ in fixtures:
            y = slope * (x + 4) + gap - .5 / math.cos(angle)
            operations.extend(pose(index, name, position=[x, y, index-11],
                                   rotation=[0, 0, math.sin(angle/2), math.cos(angle/2)]))
            operations.append(component(index, 'StaticMesh', dict(asset=model['asset'], primitive=0, visible=True)))
        edit = client.call('world.transact', dict(base_revision=0, request_id=new_id(), ops=operations))
        assert edit['committed'] and edit['revision'] == 1

    before = path.read_bytes()
    before_intentional = json.loads(before)['entities'][uid(12)]
    inputs = save(root/'base-input.json', dict(format='poima.flat-base-contact-input.v1', targets=[
        dict(entity=uid(index), node=0, support_entities=[uid(1)], above_m=.3, below_m=.4,
             max_clearance_m=tolerance, max_embed_m=.02, min_up_normal=.95)
        for index, _, _, _, tolerance in fixtures
    ]))
    bad_input = json.loads(inputs.read_text(encoding='utf-8'))
    bad_input['targets'][0]['node'] = 1
    bad_path = save(root/'bad-node-input.json', bad_input)
    assert invoke(binary, world, root, 'plan-flat-base', bad_path, 'bad-node', success=False) is None
    plan = invoke(binary, world, root, 'plan-flat-base', inputs, 'plan')
    assert plan['format'] == 'poima.placement-audit-plan.v1'
    for target in plan['targets']:
        assert {tuple(sample['local']) for sample in target['samples']} == {
            (x, .5, z) for x in (1, 2) for z in (-.25, .25)
        }
    proposal = invoke(binary, world, root, 'propose', root/'plan.json', 'proposal')
    assert path.read_bytes() == before
    for contact, (_, _, _, expected_gap, _) in zip(proposal['baseline']['targets'], fixtures, strict=True):
        for sample in contact['samples']:
            assert math.isclose(sample['signed_gap_m'], expected_gap, abs_tol=1e-6)
            hit = sample['reply']['hit']
            assert hit['entity'] == uid(1) and type(hit['triangle']) is int
            assert math.isclose(hit['normal'][1], math.cos(angle), abs_tol=1e-6)
    floated, embedded, intentional = proposal['decisions']
    for decision, expected_shift in ((floated, -.08002), (embedded, .06002)):
        assert decision['status'] == 'proposed', decision
        assert math.isclose(decision['world_shift_m'], expected_shift, abs_tol=1e-6)
        prior = decision['prior_transform']['position']
        proposed = decision['proposed_transform']['position']
        assert (prior[0], prior[2]) == (proposed[0], proposed[2])
        assert math.isclose(proposed[1] - prior[1], expected_shift, abs_tol=1e-6)
    assert intentional['status'] == 'unchanged'
    verified = invoke(binary, world, root, 'apply', root/'proposal.json', 'applied')
    assert verified['status'] == 'verified'
    assert [row['entity'] for row in verified['verification']['targets']] == [uid(10), uid(11)]
    assert all(row['status'] == 'supported' for row in verified['verification']['targets'])
    after_intentional = json.loads(path.read_bytes())['entities'][uid(12)]
    assert before_intentional == after_intentional
    print(root/'applied.json')


if __name__ == '__main__':
    main()
