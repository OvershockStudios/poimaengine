#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise the placement audit against a fresh native headless world."""

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'python'))
from poima_client import WorldClient, new_id


def uid(index):
    return f'{index:032x}'


def box(index, name, position, half, *, scale=(1, 1, 1), yaw=0):
    entity = uid(index)
    return [
        dict(op='entity.create', id=entity, name=name),
        dict(op='component.set', id=entity, type='Transform',
             value=dict(position=position, scale=scale, rotation=[0, math.sin(yaw/2), 0, math.cos(yaw/2)])),
        dict(op='component.set', id=entity, type='BoxCollider',
             value=dict(half_extents=half, motion='static', mass=1, friction=.5, restitution=0,
                        surface='paving' if index >= 10 else 'foundation')),
    ]


def sample(name, local, role='contact', **overrides):
    return dict(name=name, role=role, local=local, above_m=.25, below_m=.6,
                max_clearance_m=.025, max_embed_m=.025, min_up_normal=.95) | overrides


def target(index, support, *, policy='grounded', samples=None, **extra):
    return dict(entity=uid(index), support_entities=list(map(uid, support)), policy=policy,
                samples=samples if samples is not None else [
                    sample('left', [-.4, -.25, -.15]), sample('right', [.4, -.25, .15]),
                    sample('top edge', [.4, .25, .15], 'exposure'),
                ], **extra)


def audit_command(binary, plan, output, trace, *source):
    return [sys.executable, str(ROOT / 'tools' / 'placement_audit.py'), str(binary), str(plan),
            '--output', str(output), '--trace-directory', str(trace), *source]


def check_results(report):
    assert report['runtime_before'] == report['runtime_after']
    targets = {item['entity']: item for item in report['targets']}
    expected = {10: 'supported', 11: 'clearance', 12: 'embedded',
                13: 'unknown', 14: 'supported', 15: 'unknown', 16: 'unknown',
                17: 'unexpected_overhang_contact', 18: 'supported'}
    assert {k: v['status'] for k, v in targets.items()} == {uid(k): v for k, v in expected.items()}
    grounded = targets[uid(10)]['samples']
    assert math.isclose(grounded[0]['world_point'][0], -.075, abs_tol=1e-9), grounded
    assert math.isclose(grounded[0]['world_point'][2], .8, abs_tol=1e-9), grounded
    assert grounded[0]['query']['ignore'] == [uid(10)]
    assert grounded[0]['reply']['hit']['surface'] == 'foundation'
    assert grounded[2]['status'] == 'measured' and math.isclose(grounded[2]['signed_gap_m'], .5, abs_tol=1e-6)
    for index, gap in ((11, .1), (12, -.1)):
        rows = targets[uid(index)]['samples'][:2]
        assert all(math.isclose(row['signed_gap_m'], gap, abs_tol=1e-6) for row in rows), rows
    wrong_surface = targets[uid(13)]['samples'][0]
    assert wrong_surface['reply']['hit']['entity'] == uid(4)
    assert wrong_surface['reason'] == 'nearest_collider_outside_support_set'
    span = targets[uid(14)]['samples']
    assert [row['reply']['hit']['entity'] for row in span[:2]] == [uid(2), uid(3)]
    assert span[2]['reason'] == 'no_collider_in_search'
    assert span[2]['status'] == 'open_within_search'
    assert targets[uid(17)]['samples'][2]['status'] == 'unexpected_contact'
    terrain = targets[uid(18)]['samples']
    assert all(row['reply']['hit']['entity'] == uid(5) and
               type(row['reply']['hit']['triangle']) is int and row['reply']['hit']['normal'][1] > .95
               for row in terrain), terrain
    assert targets[uid(15)]['samples'][0]['reason'] == 'inside_collider_at_probe_origin'
    outside = targets[uid(16)]['samples'][0]
    assert outside['reason'] == 'no_collider_in_search' and outside['signed_gap_m'] is None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    root = args.output.resolve()
    root.mkdir(parents=True)
    binary = args.binary.resolve()
    world = root / 'world.json'
    operations = [
        *box(1, 'Foundation', (0, -.5, 0), (10, .5, 8)),
        *box(2, 'Left pier', (18, -.5, 0), (.65, .5, .65)),
        *box(3, 'Right pier', (22, -.5, 0), (.65, .5, .65)),
        *box(4, 'Unexpected cover', (6, .04, 0), (1, .04, .5)),
        *box(10, 'Supported rotated block', (0, .25, 0), (.5, .25, .5),
             scale=(2, 1, .5), yaw=math.pi/2),
        *box(11, 'Clearance block', (2, .35, 0), (.5, .25, .5)),
        *box(12, 'Embedded block', (4, .15, 0), (.5, .25, .5)),
        *box(13, 'Blocked probe', (6, .33, 0), (.5, .25, .5)),
        *box(14, 'Bridge', (20, .25, 0), (2.5, .25, .5)),
        *box(15, 'Deep penetration', (8, -.1, 0), (.5, .25, .5)),
        *box(16, 'Beyond search', (-3, 1.25, 0), (.5, .25, .5)),
        *box(17, 'Span with poor underside clearance', (0, .25, 3), (2, .25, .5)),
        *box(18, 'Terrain witnesses', (-21, .25, 0), (.75, .15, .5)),
    ]
    with WorldClient.open(binary, world, trace_directory=root/'authoring-wire') as client:
        recipe = json.dumps(dict(format='poima.terrain.heightfield', version=1,
            samples_x=2, samples_z=2, tile_cells=1, origin_m=[-22, 0, -1],
            spacing_m=[2, 2], heights_m=[0, .5, 0, .5]))
        preview = client.call('world.terrain.inspect', dict(recipe=recipe))
        cooked = client.call('world.terrain.cook', dict(recipe=recipe,
                             expected_recipe_sha256=preview['recipe_sha256']))
        assert cooked == preview
        tile, = cooked['tiles']
        operations.extend([
            dict(op='entity.create', id=uid(5), name='Sloped cooked terrain'),
            dict(op='component.set', id=uid(5), type='Transform',
                 value=dict(position=[0, 0, 0], rotation=[0, 0, 0, 1], scale=[1, 1, 1])),
            dict(op='component.set', id=uid(5), type='StaticMesh', value=dict(asset=tile['asset'], primitive=tile['primitive'], visible=True)),
            dict(op='component.set', id=uid(5), type='MeshCollider', value=dict(
                asset=tile['asset'], primitive=tile['primitive'],
                surface='foundation', friction=.5, restitution=0)),
        ])
        edit = client.call('world.transact', dict(base_revision=0, request_id=new_id(), ops=operations))
        assert edit['committed'] and edit['revision'] == 1
    before = world.read_bytes()
    plan = root / 'audit-plan.json'
    data = dict(format='poima.placement-audit-plan.v1', targets=[
        *(target(index, [1]) for index in (10, 11, 12, 13)),
        target(14, [2, 3], policy='spanning', samples=[
            sample('left pier', [-2, -.25, 0], support_entities=[uid(2)]),
            sample('right pier', [2, -.25, 0], support_entities=[uid(3)]),
            sample('unsupported span', [0, -.25, 0], 'overhang'),
        ]),
        target(15, [1]), target(16, [1]),
        target(17, [1], policy='spanning', samples=[
            sample('left', [-1, -.25, 0]), sample('right', [1, -.25, 0]),
            sample('blocked span', [0, -.25, 0], 'overhang'),
        ]),
        target(18, [5], samples=[
            sample('downhill', [-.5, -.125, -.3]), sample('uphill', [.5, .125, .3]),
        ]),
    ])
    plan.write_text(json.dumps(data, indent=2)+'\n', encoding='utf-8')
    output = root / 'audit.json'
    command = audit_command(binary, plan, output, root/'audit-wire', '--world', str(world))
    subprocess.run(command, check=True, timeout=60)
    report = json.loads(output.read_text(encoding='utf-8'))
    assert report['runtime_start']['tick'] == 0 and report['authored_world']['revision'] == 1
    check_results(report)
    assert world.read_bytes() == before
    endpoint = 'placement-audit-'+uuid.uuid4().hex
    with (root/'host-stderr.log').open('xb') as stderr:
        host = subprocess.Popen([str(binary), 'serve', str(world), '--endpoint', endpoint],
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=stderr)
        try:
            with WorldClient.connect(binary, endpoint, trace_directory=root/'host-control-wire') as client:
                session = new_id()
                client.call('runtime.start', dict(session_id=session, revision=1))
                attached_output = root/'attached-audit.json'
                attach = audit_command(binary, plan, attached_output, root/'attached-audit-wire',
                                       '--endpoint', endpoint, '--session', session, '--tick')
                try:
                    subprocess.run([*attach, '0'], check=True, timeout=60)
                    check_results(json.loads(attached_output.read_text(encoding='utf-8')))
                    # A stale guard must fail without publishing a report or changing the owner.
                    attach[attach.index(str(attached_output))] = str(root/'stale-audit.json')
                    attach[attach.index(str(root/'attached-audit-wire'))] = str(root/'stale-audit-wire')
                    stale = subprocess.run([*attach, '1'], capture_output=True, text=True, timeout=60)
                    assert stale.returncode == 2 and 'observation is stale' in stale.stderr, stale
                    assert not (root/'stale-audit.json').exists()
                    assert client.call('runtime.inspect', dict(session_id=session))['tick'] == 0
                finally:
                    client.call('runtime.stop', dict(session_id=session))
                    client.call('host.shutdown')
            assert host.wait(timeout=15) == 0
        finally:
            if host.poll() is None:
                host.kill()
                host.wait(timeout=10)
    assert world.read_bytes() == before
    print(output)


if __name__ == '__main__':
    main()
