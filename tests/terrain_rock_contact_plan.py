#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Review an offset uneven rock on native sloped terrain and apply one selected edit."""

import argparse
import json
import math
from pathlib import Path

from ground_placements_contract import (
    WorldClient, component, invoke, native, new_id, pose, save, uid,
)
from terrain_contact_plan import write_mesh


ROCK = [(.52, .46, -.40), (.87, .48, .58), (1.65, .51, .51), (1.9, .49, -.30),
        (1.1, .43, .1), (1.18, 1.08, .19)]
SLOPE = .15
ANGLE = math.atan(SLOPE)


def fixture(binary, world, root, windows):
    # Close the four-sided ring around distinct lower and upper points.
    indices = [4, 1, 0, 4, 2, 1, 4, 3, 2, 4, 0, 3,
               5, 0, 1, 5, 1, 2, 5, 2, 3, 5, 3, 0]
    source = write_mesh(root/'rock.gltf', ROCK, indices)
    rocks = (
        (10, 'Embedded rock', -2, -2, -.09, [.8, 1.2, .9]),
        (11, 'Deliberate clearance', -1, 0, .15, [1.05, .75, 1.15]),
        (12, 'Overhanging the terrain edge', 2.7, 1, .08, [1, 1, 1]),
        (13, 'Conflicting point clearances', 0, 2, -.04, [.7, 1.1, 1.3]),
    )
    with WorldClient.open(binary, world, trace_directory=root/'authoring-wire') as client:
        recipe = save(root/'terrain.json', dict(format='poima.terrain.heightfield', version=1,
                      samples_x=2, samples_z=2, tile_cells=1, origin_m=[-4, 0, -4],
                      spacing_m=[8, 8], heights_m=[0, 8*SLOPE, 0, 8*SLOPE])).read_text(encoding='utf-8')
        preview = client.call('world.terrain.inspect', dict(recipe=recipe))
        tile, = client.call('world.terrain.cook', dict(recipe=recipe,
                            expected_recipe_sha256=preview['recipe_sha256']))['tiles']
        terrain = dict(asset=tile['asset'], primitive=tile['primitive'])
        model = client.call('asset.import', dict(source=native(source, windows)))
        operations = [
            *pose(1, 'Sloping terrain'),
            component(1, 'StaticMesh', terrain | dict(visible=True)),
            component(1, 'MeshCollider', terrain | dict(surface='ground', friction=.5, restitution=0)),
        ]
        for index, name, x, z, gap, scale in rocks:
            y = SLOPE*(x + 4) + gap - ROCK[4][1]*scale[1]/math.cos(ANGLE)
            operations.extend(pose(index, name, position=[x, y, z], scale=scale,
                                   rotation=[0, 0, math.sin(ANGLE/2), math.cos(ANGLE/2)]))
            operations.append(component(index, 'StaticMesh', dict(asset=model['asset'], primitive=0, visible=True)))
        edit = client.call('world.transact', dict(base_revision=0, request_id=new_id(), ops=operations))
        assert edit['committed'] and edit['revision'] == 1


def verify_review(review):
    targets = {row['entity']: row for row in review['baseline']['targets']}
    embedded = targets[uid(10)]['samples']
    # The tilted entity follows the terrain plane, so each witness differs
    # from the deepest witness by its scaled height in the rock's frame.
    by_xz = {(round(x, 3), round(z, 3)): y for x, y, z in ROCK[:5]}
    for row in embedded:
        x, _, z = row['sample']['local']
        y = by_xz[round(x, 3), round(z, 3)]
        expected = -.09 + (y - ROCK[4][1])*1.2/math.cos(ANGLE)
        assert math.isclose(row['signed_gap_m'], expected, abs_tol=1e-6)
        hit = row['reply']['hit']
        assert hit['entity'] == uid(1) and type(hit['triangle']) is int
        assert math.isclose(hit['normal'][1], math.cos(ANGLE), abs_tol=1e-6)
    assert {sample['reason'] for sample in targets[uid(12)]['samples']} == {None, 'no_collider_in_search'}
    assert targets[uid(13)]['status'] == 'mixed_defect'
    proposed, elevated, edge, conflicted = review['decisions']
    assert proposed['status'] == 'proposed'
    assert math.isclose(proposed['world_shift_m'], .06502, abs_tol=1e-6)
    assert elevated['status'] == 'unchanged'
    assert (edge['status'], edge['reason']) == ('refused', 'unknown_contact')
    assert (conflicted['status'], conflicted['reason']) == ('refused', 'incompatible_contact_intervals')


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
    fixture(binary, world, root, args.windows_interop)
    before = path.read_bytes()
    inputs = dict(format='poima.near-base-contact-input.v1', targets=[
        dict(entity=uid(index), node=0, support_entities=[uid(1)], above_m=.3, below_m=.5,
             max_clearance_m=clearance, max_embed_m=embed, min_up_normal=.95, base_band_m=.1)
        for index, clearance, embed in ((10, .10, .025), (11, .24, .025),
                                        (12, .02, .025), (13, .01, .01))
    ])
    source = save(root/'near-base-input.json', inputs)
    plan = invoke(binary, world, root, 'plan-near-base', source, 'plan')
    invoke(binary, world, root, 'plan-near-base', source, 'repeated-plan')
    assert (root/'plan.json').read_bytes() == (root/'repeated-plan.json').read_bytes()
    expected = {tuple(round(axis, 3) for axis in point) for point in ROCK[:5]}
    for target in plan['targets']:
        assert {tuple(round(axis, 3) for axis in row['local']) for row in target['samples']} == expected
    flat_target = {key: val for key, val in inputs['targets'][0].items() if key != 'base_band_m'}
    flat_source = save(root/'flat-input.json', dict(format='poima.flat-base-contact-input.v1', targets=[flat_target]))
    assert invoke(binary, world, root, 'plan-flat-base', flat_source, 'flat-refusal', success=False) is None

    review = invoke(binary, world, root, 'propose', root/'plan.json', 'review')
    verify_review(review)
    repeated = invoke(binary, world, root, 'propose', root/'repeated-plan.json', 'repeated-review')
    verify_review(repeated)
    assert [row.get('reason') for row in review['decisions']] == [row.get('reason') for row in repeated['decisions']]
    assert path.read_bytes() == before

    selected = save(root/'selected-plan.json', plan | dict(targets=[plan['targets'][0]]))
    invoke(binary, world, root, 'propose', selected, 'selected-proposal')
    applied = invoke(binary, world, root, 'apply', root/'selected-proposal.json', 'applied')
    selected_result, = applied['verification']['targets']
    assert applied['status'] == 'verified'
    assert selected_result['entity'] == uid(10) and selected_result['status'] == 'supported'
    old = json.loads(before)['entities']
    current = json.loads(path.read_bytes())['entities']
    assert set(old) == set(current)
    assert [entity for entity in old if old[entity] != current[entity]] == [uid(10)]
    print(root/'applied.json')


if __name__ == '__main__':
    main()
