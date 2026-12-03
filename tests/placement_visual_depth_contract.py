#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare native depth and collision on matching flat-relief and displaced terrain."""

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys

from placement_audit_contract import ROOT, WorldClient, box, new_id, uid
from texture_fixture import png

CAMERA, TILE = uid(1), uid(5)
RELIEF = .08


def author(binary, directory, windows):
    def native(path):
        if windows:
            return subprocess.check_output(['wslpath', '-aw', str(path)], text=True).strip()
        return str(path)

    world = directory/'world.json'
    directory.mkdir()
    image = directory/'white.png'
    image.write_bytes(png(1, 1, [255]*4))
    with WorldClient.open(binary, native(world), trace_directory=directory/'author-wire') as client:
        recipe = json.dumps(dict(format='poima.terrain.heightfield', version=1,
            samples_x=2, samples_z=2, tile_cells=1, origin_m=[-1, 0, -1],
            spacing_m=[2, 2], heights_m=[.05, .25, .15, .35]))
        preview = client.call('world.terrain.inspect', dict(recipe=recipe))
        cooked = client.call('world.terrain.cook', dict(recipe=recipe,
                             expected_recipe_sha256=preview['recipe_sha256']))
        tile, = cooked['tiles']
        asset = client.call('asset.image.import', dict(source=native(image), color_space='linear'))['asset']
        mesh = dict(asset=tile['asset'], primitive=tile['primitive'], visible=True, cast_shadows=False)
        operations = [
            dict(op='entity.create', id=CAMERA, name='Overhead witness'),
            dict(op='component.set', id=CAMERA, type='Transform', value=dict(
                position=[0, 2, 0], rotation=[-math.sqrt(.5), 0, 0, math.sqrt(.5)], scale=[1, 1, 1])),
            dict(op='component.set', id=CAMERA, type='Camera',
                 value=dict(vertical_fov=65, near=.1, far=10)),
            dict(op='entity.create', id=TILE, name='Sloped witness terrain'),
            dict(op='component.set', id=TILE, type='Transform',
                 value=dict(position=[0, 0, 0], rotation=[0, 0, 0, 1], scale=[1, 1, 1])),
            dict(op='component.set', id=TILE, type='StaticMesh', value=mesh),
            dict(op='component.set', id=TILE, type='MeshCollider', value=dict(
                asset=tile['asset'], primitive=tile['primitive'], surface='foundation',
                friction=.5, restitution=0)),
            *box(8, 'Unexpected collision cover', (-.49,.37,0), (.16,.06,.18)),
            dict(op='entity.create', id=uid(9), name='Render-only cover'),
            dict(op='component.set', id=uid(9), type='Transform', value=dict(
                position=[.46,.52,0], rotation=[0,0,0,1], scale=[.36,.16,.36])),
            dict(op='component.set', id=uid(9), type='MeshRenderer',
                 value=dict(primitive='box', visible=True, albedo=[.9,.2,.12])),
        ]
        edit = client.call('world.transact', dict(base_revision=0, request_id=new_id(), ops=operations))
        assert edit['committed'] and edit['revision'] == 1
        return world, mesh, asset


def displace(binary, world, mesh, asset, windows):
    path = subprocess.check_output(['wslpath', '-aw', str(world)], text=True).strip() if windows else str(world)
    with WorldClient.open(binary, path, trace_directory=world.parent/'displace-wire') as client:
        displaced = dict(mesh, displacement=dict(texture=asset, height_m=RELIEF, tile_mm=1000, axis='y'))
        edit = client.call('world.transact', dict(base_revision=1, request_id=new_id(), ops=[
            dict(op='component.set', id=TILE, type='StaticMesh', value=displaced)]))
        assert edit['committed'] and edit['revision'] == 2


def run_audit(args, plan, world, name):
    native_world = subprocess.check_output(['wslpath', '-aw', str(world)], text=True).strip() if args.windows_interop else str(world)
    output = args.output/name
    before = world.read_bytes()
    interop = ['--windows-interop'] if args.windows_interop else []
    subprocess.run([sys.executable, '-B', str(ROOT/'tools/placement_visual_depth.py'),
        str(args.binary), str(plan), '--world', native_world, '--output', str(output),
        '--gpu', str(args.gpu), *interop], check=True)
    assert world.read_bytes() == before
    report = json.loads((output/'visual-depth.json').read_bytes())
    assert report['runtime_before'] == report['runtime_after']
    return report


def check_report(report, relief):
    rows = {r['sample']['name']:r for r in report['samples']}
    draws = report['capture_reply']['render_diagnostics']['last_draws']
    assert (draws['displacement_draws'] > 0) == (relief > 0), draws
    for name in ('center', 'off-center'):
        row = rows[name]
        assert row['status'] == 'measured_in_declared_isolation', row
        assert abs(row['visual_minus_collision_y_m']-relief) < .0001, row
        assert row['collider']['reply']['hit']['entity'] == TILE, row
        x, y, z = row['visual_point_m']
        assert abs(y-(.2+.1*x+.05*z+relief)) < .0001, row
    center = rows['center']['visual_point_m']
    assert abs(center[0]) < 1e-6 and abs(center[2]) < 1e-6, center
    offcenter = rows['off-center']['visual_point_m']
    assert offcenter[0] < 0 < offcenter[2], offcenter
    blocked = rows['wrong collider']
    assert blocked['reason'] == 'nearest_collider_outside_support_set', blocked
    assert blocked['collider']['reply']['hit']['entity'] == uid(8), blocked
    ambiguous = rows['visible cover']
    assert ambiguous['reason'] == 'rendered_surface_identity_ambiguous', ambiguous
    assert ambiguous['visual_point_m'][1] > .59, ambiguous
    sky = rows['sky']
    assert sky['reason'] == 'no_opaque_surface_or_far_plane' and sky['collider'] is None, sky
    for row in (blocked, ambiguous, sky):
        assert row['status'] == 'inconclusive' and row['visual_minus_collision_y_m'] is None, row
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--gpu', type=int, default=0)
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--author-only', action='store_true')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    args.binary = args.binary.resolve(strict=True)
    args.output = args.output.resolve()
    args.output.mkdir()
    plan = args.output/'plan.json'

    def witness(name, x, y, isolated=True):
        sample = dict(name=name, pixel=[x, y])
        if isolated:
            sample['isolated_control'] = 'Known open terrain pixel in this overhead control'
        return sample

    plan.write_text(json.dumps(dict(format='poima.placement-visual-depth-plan.v1',
        camera=CAMERA, viewport=[401,321], support_entities=[TILE], above_m=.35, below_m=.7,
        samples=[witness('center',200,160), witness('off-center',165,209),
                 witness('wrong collider',130,160), witness('visible cover',270,160,False),
                 witness('sky',0,0,False)]), indent=2)+'\n', encoding='utf-8')
    world, mesh, asset = author(args.binary, args.output/'source', args.windows_interop)
    if args.author_only:
        displace(args.binary, world, mesh, asset, args.windows_interop)
        return
    flat = check_report(run_audit(args, plan, world, 'original-relief'), 0)
    displace(args.binary, world, mesh, asset, args.windows_interop)
    lifted = check_report(run_audit(args, plan, world, 'material-relief'), RELIEF)
    a,b = [r['center']['collider']['reply']['hit'] for r in (flat, lifted)]
    assert a['entity'] == b['entity'] and math.dist(a['position'],b['position']) < 2e-7, (a,b)


if __name__ == '__main__':
    main()
