#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare automatic cooked fingertip samples with committed native geometry."""

import argparse
import json
import math
from pathlib import Path
import sys
import time

from animation_fixture import ribbon
from gltf_fixture import glb
from runtime_pose_frames import id_request, transform, uid
from runtime_surface_measure import SKIN
import world_physical_contract as native

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples' / 'hand-grip'))
from probe_fingertip import measure_fingertip


def verify(session):
    def cook(label, rigid=False):
        doc, blob = ribbon()
        if rigid:
            del doc['skins'], doc['animations']
            doc['nodes'] = [dict(mesh=0)]
            doc['scenes'] = [dict(nodes=[0])]
            attrs = doc['meshes'][0]['primitives'][0]['attributes']
            del attrs['JOINTS_0'], attrs['WEIGHTS_0']
        path = session.directory / f'{label}.glb'
        path.write_bytes(glb(doc, blob))
        return session.rpc('asset.import', dict(source=native.native(path)))['asset']

    skin, solid = cook('finger'), cook('handle', rigid=True)
    profiles, report = {}, {}
    ops = [dict(op='asset.instantiate', id=native.RIG, asset=skin, name='Weighted finger')]
    for i, (state, z) in enumerate((('separated', -.004), ('touching', 0), ('overlap', .004))):
        target = uid(i + 51)
        profiles[state] = (z, target)
        ops.extend([
            dict(op='entity.create', id=target, name=state),
            native.component(target, 'Transform', transform((0, 0, z))),
            native.component(target, 'StaticMesh', dict(asset=solid, primitive=0, visible=True)),
        ])
    revision = native.transact(session, ops, 0)['revision']
    owner = id_request()
    authored = session.world.read_bytes()
    session.rpc('runtime.start', dict(session_id=owner, revision=revision))
    try:
        for state, (z, target) in profiles.items():
            # Exact rectangle of the rigid test mesh with a +Z facing surface.
            handle = dict(center=[0, 1, z], normal=[0, 0, 1], tangent=[1, 0, 0],
                          half_extents=[.50001, 1.00001], tolerance=.0002)
            profile = dict(asset=skin, mesh=dict(node=0, primitive=0), wrist='Root', distal='Tip',
                           reference=dict(time=0), facing=[0, 0, 1], minimum_weight=.5,
                           tip_depth=.1, handle=handle)
            result = measure_fingertip(session.rpc, **profile, pose=dict(time=0))
            assert result['patch'] == [dict(triangle=3, vertices=[3, 5, 4])]
            assert result['counts'][state] == len(result['samples']) == 9
            pairs = [dict(source=dict(entity=SKIN, triangle=sample['triangle'],
                                      barycentric=sample['barycentric']), target=dict(entity=target))
                     for sample in result['samples']]
            committed = session.rpc('runtime.surface.measure', dict(session_id=owner, tick=0, pairs=pairs))
            for sample, row in zip(result['samples'], committed['pairs'], strict=True):
                assert math.dist(row['source']['point_m'], sample['position']) < 1e-7
                assert math.isclose(sample['signed_gap_m'], -z, abs_tol=1e-8)
                assert math.isclose(row['normal_offset_m'], sample['signed_gap_m'], abs_tol=1e-7)
            report[state] = dict(analytic=result, committed=committed)
            if state == 'touching':
                moved = measure_fingertip(session.rpc, **profile, pose=dict(clip='Bend', time=1))
                assert moved['patch'] == result['patch']
                for before, after in zip(result['samples'], moved['samples'], strict=True):
                    # The animated Tip moves +1 X. Vertex 3 is half weighted.
                    assert before['barycentric'] == after['barycentric']
                    expected = 1 - .5 * before['barycentric'][0]
                    assert math.isclose(after['position'][0] - before['position'][0],
                                        expected, abs_tol=1e-7)
                assert moved['counts']['outside_face'] > 0
                report['moving_clip'] = moved
    finally:
        session.rpc('runtime.stop', dict(session_id=owner))
    assert session.world.read_bytes() == authored
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args()
    native.ARGS, native.DEADLINE = args, time.monotonic() + 180
    args.output.mkdir(parents=True)
    session = native.Session(args.output / 'session')
    try:
        report = verify(session)
    finally:
        session.close()
    report['owners'] = native.REPORT['owners']
    (args.output / 'report.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print('Verified 27 committed fingertip samples across three signed-gap controls.')


if __name__ == '__main__':
    main()
