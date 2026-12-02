#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify broad scatter props against native triangulated terrain and collision."""

import argparse
import copy
import json
import math
import struct
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/python"))
from poima_client import WorldClient

from gltf_fixture import glb
from texture_fixture import quad
from world_foliage_contract import FoliageContract, PATCH, component
from world_terrain_contract import encode, error, file_hash, read_inventory, rpc, success, uid


CONTACTS = [[-.6, 0, -.32], [.6, .018, -.32], [.6, 0, .32], [-.6, .012, .32]]
FITTING = dict(contacts=CONTACTS, max_tilt_degrees=54, max_clearance_m=.045,
               max_embed_m=.065, preferred_embed_m=.034)


def world_point(transform, local):
    x, y, z, w = transform['rotation']
    matrix = (
        (1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)),
        (2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)),
        (2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)),
    )
    scaled = [a*b for a, b in zip(local, transform['scale'])]
    return [sum(a*b for a, b in zip(row, scaled))+value
            for row, value in zip(matrix, transform['position'])]


def plan_case(params, scatter=None, **updates):
    return rpc('world.foliage.plan', **(params | (dict(scatter=scatter) if scatter else {}) | updates))


def run(test):
    success(json.loads(test.cli('project', 'create', test.native(test.project), '--name', 'Broad props')))
    terrain_source = test.project / 'Uneven terrain.json'
    heights = []
    for z in range(5):
        for x in range(9):
            ramp = .25*x+.125*z
            # A slope change at x=4 and alternating relief force some
            # footprints to cross incompatible cooked triangles.
            rough = 0 if x <= 4 else .4*(x-4)+.65*((x+z) % 2)
            heights.append(ramp+rough)
    terrain_source.write_text(encode(dict(format='poima.terrain.heightfield', version=1,
        samples_x=9, samples_z=5, tile_cells=2, origin_m=[0, 0, 0], spacing_m=[1, 1],
        heights_m=heights)), encoding='utf-8')
    terrain = test.world_call('world.terrain.inspect', source=terrain_source.name)
    assert test.world_call('world.terrain.cook', source=terrain_source.name,
                          expected_recipe_sha256=terrain['recipe_sha256']) == terrain
    model_doc, model_data = quad([], material={'pbrMetallicRoughness': {}})
    mesh = bytearray(model_data)
    for index, point in enumerate(CONTACTS):
        struct.pack_into('<6f', mesh, index*32, *point, 0, 1, 0)
    struct.pack_into('<6I', mesh, 128, 0, 2, 1, 0, 3, 2)
    model_doc['accessors'][0].update(min=list(map(min, zip(*CONTACTS))), max=list(map(max, zip(*CONTACTS))))
    model = test.import_model('Broad prop.glb', glb(model_doc, bytes(mesh)))
    plain = dict(asset=model, primitive=0)
    fit = plain | dict(footprint=FITTING)
    recipe = dict(patch_key=PATCH, seed='fedcba9876543210', origin_m=[0, 0],
        cell_size_m=.5, grid=[16, 8], species=[
            dict(id=10, weight=3, uniform_scale=[1.1, 1.5], variants=[fit]),
            dict(id=20, weight=1, variants=[plain]),
        ])
    params = dict(terrain={'source': terrain_source.name}, expected_terrain_recipe_sha256=terrain['recipe_sha256'],
                  scatter=recipe)
    method = test.world_call('world.describe', view='method', name='world.foliage.plan')['methods']['world.foliage.plan']
    scatter = method['properties']['scatter']['properties']
    variant = scatter['species']['items']['properties']['variants']['items']
    profile = variant['properties']['footprint']
    assert set(profile['required']) == {'contacts', 'max_tilt_degrees', 'max_clearance_m', 'max_embed_m'}
    limits = profile['properties']
    contacts = limits['contacts']
    assert contacts['minItems']==3 and contacts['maxItems']==8 and contacts['uniqueItems'] is True
    assert contacts['items']['items'] == dict(type='number', minimum=-64, maximum=64)
    assert limits['max_tilt_degrees']['maximum'] == 60
    assert limits['max_clearance_m']['maximum'] == limits['max_embed_m']['maximum'] == 5
    assert limits['max_adjustment_m']['default'] == 2
    for name in ('footprint_fit', 'tilt_degrees', 'minimum_gap_m', 'maximum_gap_m',
                 'footprint_unsupported', 'footprint_tilt_rejected', 'footprint_fit_rejected'):
        assert name in method['description'], name
    initial = test.world.read_bytes()
    inventory = read_inventory(test.assets)
    legacy_recipe = copy.deepcopy(recipe)
    legacy_recipe['species'][0]['variants'][0] = plain
    legacy = success(test.world_calls(plan_case(params, legacy_recipe, limit=64))[0])
    whole = success(test.world_calls(plan_case(params, limit=23))[0])
    assert whole['next_offset'] == 23
    rows = list(whole['placements'])
    offset = whole['next_offset']
    while offset is not None:
        page = success(test.world_calls(plan_case(params, limit=23, offset=offset,
                       expected_plan_sha256=whole['plan_sha256']))[0])
        assert page['offset']==offset and page['plan_sha256']==whole['plan_sha256']
        assert page['counts']==whole['counts']
        rows.extend(page['placements'])
        offset=page['next_offset']
    assert len(rows)==whole['counts']['placed']
    assert len({row['key'] for row in rows})==len(rows)
    assert whole['counts']['footprint_unsupported'] > 0
    assert whole['counts']['footprint_fit_rejected'] > 0
    assert sum(value for name, value in whole['counts'].items() if name != 'cells') == whole['counts']['cells']
    repeated = success(test.world_calls(plan_case(params, limit=23))[0])
    assert repeated == whole

    legacy_tail = success(test.world_calls(plan_case(params, legacy_recipe, limit=64,
        offset=legacy['next_offset'], expected_plan_sha256=legacy['plan_sha256']))[0])
    legacy_rows = legacy['placements']+legacy_tail['placements']
    assert len(legacy_rows) == 128
    by_key = {row['key']:row for row in legacy_rows}
    for row in rows:
        previous = by_key[row['key']]
        assert (row['cell'],row['species'],row['variant']) == (previous['cell'],previous['species'],previous['variant'])
        assert row['transform']['position'][::2] == previous['transform']['position'][::2]
        assert row['transform']['scale'] == previous['transform']['scale']
        if row['species']==20:
            assert row==previous, row
        else:
            assert row['footprint_fit']['minimum_gap_m'] >= -.065-1e-10
            assert row['footprint_fit']['maximum_gap_m'] <= .045+1e-10
    assert {row['key'] for row in rows if row['species']==20} == {
            row['key'] for row in legacy_rows if row['species']==20}

    spaced = recipe | dict(minimum_spacing_m=.9)
    spaced_plan = success(test.world_calls(plan_case(params, spaced, limit=64))[0])
    assert spaced_plan['next_offset'] is None and spaced_plan['counts']['spacing_rejected'] > 0
    without_spacing = {row['key']:row for row in rows}
    for item in spaced_plan['placements']:
        assert item == without_spacing[item['key']]
    for i,item in enumerate(spaced_plan['placements']):
        x, _, z = item['transform']['position']
        for other in spaced_plan['placements'][i+1:]:
            ox, _, oz = other['transform']['position']
            assert math.hypot(ox-x, oz-z) >= .9-1e-12

    strict = copy.deepcopy(recipe)
    strict['species'][0]['variants'][0]['footprint']['max_tilt_degrees'] = 1
    strict_plan = success(test.world_calls(plan_case(params, strict, limit=64))[0])
    assert strict_plan['counts']['footprint_tilt_rejected'] > 0
    assert strict_plan['counts']['placed'] < whole['counts']['placed']
    error(test.world_calls(plan_case(params, strict, expected_plan_sha256=whole['plan_sha256']))[0], -32009)
    invalid = copy.deepcopy(recipe)
    invalid['species'][0]['variants'][0]['footprint']['contacts'] = [[0, 0, 0], [1, 0, 0], [2, .4, 0]]
    error(test.world_calls(plan_case(params, invalid))[0], -32602)
    assert test.world.read_bytes() == initial and read_inventory(test.assets) == inventory

    selected_keys = {row['key'] for row in rows}
    assert any(row['species']==10 and row['key'] not in selected_keys
               and 4.8 < row['transform']['position'][0] < 7
               and 1 < row['transform']['position'][2] < 3 for row in legacy_rows)
    # Include witnesses straddling the cooked tile boundary at x=2.
    witnesses = []
    for row in rows:
        if 'footprint_fit' not in row:
            continue
        xs = [world_point(row['transform'], p)[0] for p in CONTACTS]
        if min(xs) < 2 < max(xs):
            witnesses.append(row)
    witnesses = witnesses[:4]
    assert len(witnesses)==4 and all(row['footprint_fit']['tilt_degrees'] > 5 for row in witnesses)
    assert all(math.isclose(row['footprint_fit']['minimum_gap_m'], -.034, abs_tol=1e-10) for row in witnesses)
    assert all(row['transform']['scale'][0]>1 and abs(row['transform']['rotation'][1])>.01 for row in witnesses)

    witness = witnesses[0]
    x, _, z = world_point(witness['transform'], CONTACTS[0])
    rectangle = [x - .003, z - .003, x + .003, z + .003]
    def inside(position):
        px, _, pz = position
        return rectangle[0] <= px < rectangle[2] and rectangle[1] <= pz < rectangle[3]
    assert not any(inside(row['transform']['position']) for row in legacy_rows)
    # Exclude one contact without excluding any candidate pivot.
    excluded_recipe = recipe | dict(exclude_rectangles_m=[rectangle])
    page = success(test.world_calls(plan_case(params, excluded_recipe, limit=64))[0])
    excluded_rows = list(page['placements'])
    excluded_counts = page['counts']
    while page['next_offset'] is not None:
        page = success(test.world_calls(plan_case(params, excluded_recipe, limit=64,
            offset=page['next_offset'], expected_plan_sha256=page['plan_sha256']))[0])
        assert page['counts'] == excluded_counts
        excluded_rows += page['placements']
    assert excluded_counts['rectangle_excluded'] == whole['counts']['rectangle_excluded']
    assert excluded_counts['footprint_unsupported'] == whole['counts']['footprint_unsupported'] + 1
    assert excluded_counts['placed'] == whole['counts']['placed'] - 1
    assert witness['key'] not in {row['key'] for row in excluded_rows}
    assert all(row == without_spacing[row['key']] for row in excluded_rows)
    test.measurements['contact_exclusion'] = dict(rectangle_m=rectangle, contact=[x,z],
        pivot=witness['transform']['position'], key=witness['key'], before=whole['counts'],
        after=excluded_counts, baseline_plan_sha256=whole['plan_sha256'],
        excluded_plan_sha256=page['plan_sha256'])

    tiles = []
    for index, tile in enumerate(terrain['tiles']):
        entity = uid(100+index)
        ref = dict(asset=tile['asset'], primitive=tile['primitive'])
        tiles.extend([dict(op='entity.create', id=entity, name='Terrain '+str(index)),
                      component(entity,'StaticMesh',ref | dict(visible=True)),
                      component(entity,'MeshCollider',ref | dict(friction=.5,restitution=0))])
    props = []
    for index,row in enumerate(witnesses):
        entity = uid(200+index)
        props.extend([dict(op='entity.create', id=entity, name='Footprint-tested prop '+str(index)),
                      component(entity,'Transform',row['transform']),
                      component(entity,'StaticMesh',row['static_mesh'])])
    base = whole['revision']
    tiles_revision = success(test.world_calls(test.transaction(base, 1, tiles))[0])['revision']
    error(test.world_calls(test.transaction(base, 2, props))[0], -32009)
    requests = [test.transaction(tiles_revision, 3, props)]
    settled = tiles_revision+1
    session = uid(300)
    checks = []
    for index,row in enumerate(witnesses):
        for contact in CONTACTS:
            checks.append((uid(200+index), world_point(row['transform'],contact)))
    if test.args.runtime:
        requests.append(rpc('runtime.start', session_id=session, revision=settled))
        requests.extend(rpc('runtime.raycast', session_id=session, tick=0, origin=[x,y+6,z],
                            direction=[0,-1,0], distance=8) for _,(x,y,z) in checks)
        requests.extend(rpc('runtime.entity', session_id=session, tick=0, id=uid(200+i))
                        for i in range(len(witnesses)))
        requests.append(rpc('runtime.stop',session_id=session))
    requests.extend([rpc('world.undo', base_revision=settled, request_id=uid(4)),
                     rpc('world.redo', base_revision=settled+1, request_id=uid(5)), rpc('session.close')])
    replies = list(map(success,test.world_calls(*requests)))
    assert replies[0]['committed'] and replies[0]['revision']==settled
    assert replies[-3]['committed'] and replies[-3]['revision']==settled+1
    assert replies[-2]['committed'] and replies[-2]['revision']==settled+2
    assert replies[-1]['closed']
    if test.args.runtime:
        by_entity={}
        for (entity,(x,y,z)),reply in zip(checks,replies[2:2+len(checks)]):
            hit=reply['hit']
            assert hit and uid(100)<=hit['entity']<uid(100+len(terrain['tiles'])), reply
            assert isinstance(hit['triangle'],int)
            px,py,pz=hit['position']
            assert math.isclose(px,x,abs_tol=2e-5) and math.isclose(pz,z,abs_tol=2e-5)
            by_entity.setdefault(entity, []).append(y-py)
        for i,row in enumerate(witnesses):
            entity = replies[2+len(checks)+i]
            matrix = entity['world_matrix']
            for p in CONTACTS:
                native = [sum(matrix[4*column+axis]*p[column] for column in range(3))+matrix[12+axis]
                          for axis in range(3)]
                assert all(math.isclose(a,b,abs_tol=2e-5) for a,b in
                           zip(native, world_point(row['transform'],p))), (entity,row)
            gaps=by_entity[uid(200+i)]
            fit_result=row['footprint_fit']
            assert math.isclose(min(gaps),fit_result['minimum_gap_m'],abs_tol=2e-5)
            assert math.isclose(max(gaps),fit_result['maximum_gap_m'],abs_tol=2e-5)
            assert all(-.065-2e-5<=gap<=.045+2e-5 for gap in gaps), gaps
        test.measurements['signed_raycast_gaps_m']=by_entity

    if test.args.runtime_root:
        output = test.root/'Staged footprint game'
        success(json.loads(test.cli('project','build',test.native(test.manifest),'--output',
            test.native(output),'--runtime',test.native(test.args.runtime_root))))
        relocated = test.root/'Relocated footprint game'
        output.rename(relocated)
        test.project.rename(test.root/'Detached authored prop project')
        assert not test.project.exists()
        manifest=relocated/'game.json'
        executable=relocated/json.loads(manifest.read_bytes())['engine']['executable']
        success(json.loads(test.cli('game','inspect',test.native(manifest),executable=executable,cwd=relocated)))
        entities=json.loads((relocated/'content/world.json').read_bytes())['entities']
        for index,row in enumerate(witnesses):
            assert entities[uid(200+index)]['components']['Transform']==row['transform']
        assert not list(relocated.rglob(terrain_source.name))
        if test.args.runtime:
            with WorldClient.open_game(str(executable), test.native(manifest), cwd=relocated,
                                       trace_directory=(test.args.output or test.root)/'relocated-runtime-trace') as owner:
                status = owner.call('runtime.status')
                assert status['tick'] == 0
                restored_gaps = {key: [] for key in by_entity}
                for entity, (x, y, z) in checks:
                    hit = owner.call('runtime.raycast', dict(session_id=status['session_id'],
                        tick=0, origin=[x,y+6,z], direction=[0,-1,0], distance=8))
                    stored = hit['hit']
                    assert stored and uid(100) <= stored["entity"] < uid(100+len(terrain["tiles"]))
                    assert isinstance(stored["triangle"], int)
                    px, py, pz = stored['position']
                    assert math.isclose(px,x,abs_tol=2e-5) and math.isclose(pz,z,abs_tol=2e-5)
                    gap = y-py
                    assert math.isclose(gap, by_entity[entity][len(restored_gaps[entity])], abs_tol=2e-5)
                    restored_gaps[entity].append(gap)
            assert owner.transport.returncode == 0
            test.measurements['relocated_signed_raycast_gaps_m'] = restored_gaps
        test.measurements['relocated_export_inventory'] = {
            p.relative_to(relocated).as_posix(): [p.stat().st_size, file_hash(p)]
            for p in sorted(relocated.rglob('*')) if p.is_file()}
        test.measurements['relocated_export']=True
    test.measurements.update(counts=whole['counts'], witness_rows=witnesses, plan_sha256=whole['plan_sha256'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('--runtime',type=int,choices=(0,1),default=1)
    parser.add_argument('--runtime-root',type=Path)
    parser.add_argument('--windows-interop',action='store_true')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='poima-foliage-footprint-', dir=args.output) as root:
        test=FoliageContract(args,Path(root))
        try:
            run(test)
        finally:
            if args.output:
                (args.output/'footprint-evidence.json').write_text(json.dumps(dict(
                    calls=test.calls,measurements=test.measurements),indent=2),encoding='utf-8')
    print('Terrain footprints passed deterministic plans, guarded placement and signed contact checks.')


if __name__=='__main__':
    main()
