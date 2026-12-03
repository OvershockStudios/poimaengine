#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Replay the original and phase-aligned Traversal Yard courier on the native runtime."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time
import uuid

from character_library_intake import LibraryOracle, decode_cooked

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples' / 'traversal-yard'))
from run import ACTOR, COURIER_CAMERA as CAMERA, COURIER_TREAD as TREAD
from run import CONFIG, COURIER_CLIMB, COURIER_PHASE_MARKER, RIG, OwnedGame, courier_profile, uid

BOOT_VERTICES = {54: (88, 357, 116, 361), 55: (88, 357)}
TICKS = 145


def probes(world, asset, oracle, vertices_by_node=BOOT_VERTICES):
    _, meshes, _ = decode_cooked((Path(str(world) + '.assets') / (asset + '.pmodel')).read_bytes(), oracle)
    pairs = {}
    for node, vertices in vertices_by_node.items():
        draw = hashlib.sha256(f'poima.instance.v1/{uid(RIG)}/node/{node}/primitive/0'.encode()).hexdigest()[:32]
        mesh = oracle.nodes[node]['mesh']
        cooked = {source: vertex for vertex, source in meshes[mesh]['mapping'].items()}
        for vertex in vertices:
            triangle = oracle.meshes[mesh]['indices'].index(vertex) // 3
            pairs[f'{node}/{vertex}'] = dict(source=dict(entity=draw, vertex=cooked[vertex]),
                                           target=dict(entity=draw, triangles=[triangle]))
    return pairs


def expose_boots(app, asset, oracle, revision):
    # Leave the original skinned limbs and physics unchanged in this diagnostic view.
    operations = [dict(op='component.set',
                      id=hashlib.sha256(f'poima.instance.v1/{uid(RIG)}/node/{node}/primitive/0'.encode()).hexdigest()[:32],
                      type='StaticMesh', value=dict(asset=asset, primitive=oracle.nodes[node]['mesh'], visible=False))
                  for node in (0, 1, 2, 3, 4, 10, 11)]
    return app.rpc('world.transact', dict(request_id=uuid.uuid4().hex, base_revision=revision,
                                          ops=operations))['revision']


def holdout_departure(app, authored, mode):
    revision = authored['revision']
    actor = app.rpc('entity.get', dict(revision=revision, id=uid(ACTOR)))['value']['components']
    transform = actor['Transform']
    transform['position'][0] -= .15
    controller = dict(actor['CharacterController'], speed=3.52)
    config = actor['game:' + CONFIG]
    config[uid(6)] = transform['position'][0]
    values = [(ACTOR, 'Transform', transform), (ACTOR, 'CharacterController', controller),
              (ACTOR, 'game:' + CONFIG, config)]
    if mode == 'phase-aligned':
        values.append((COURIER_PHASE_MARKER, 'Transform', transform))
    ops = [dict(op='component.set', id=uid(entity), type=kind, value=value)
           for entity, kind, value in values]
    changed = app.rpc('world.transact', dict(request_id=uuid.uuid4().hex, base_revision=revision, ops=ops))
    revision = changed['revision']
    asset = app.rpc('world.navigation.bake', dict(revision=revision, profile=dict(
        **authored['capsule'], climb=COURIER_CLIMB)))['asset']
    return app.rpc('world.transact', dict(request_id=uuid.uuid4().hex, base_revision=revision,
        ops=[dict(op='navigation.set', asset=asset)]))['revision']


def replay(args, mode, oracle, manifest, native, owner=OwnedGame):
    args.courier_step = mode
    directory = args.output / mode
    directory.mkdir()
    world = directory / 'world.json'
    evidence = dict(calls=[], transport=[], owners=[])
    app = owner(args, world, mode, evidence, time.monotonic() + 240, native, manifest)
    rows = []
    profile = courier_profile(args.courier_step_profile)
    try:
        authored = app.author(args.source_directory)
        revision = holdout_departure(app, authored, mode) if args.holdout else authored['revision']
        pairs = probes(world, authored['asset'], oracle)
        if args.gpu is not None:
            app.revision = expose_boots(app, authored['asset'], oracle, revision)
        app.start()
        samples = TICKS + (15 if args.holdout else 0)
        for sample in range(1, samples + 1):
            app.step()
            tick = app.tick
            guard = dict(session_id=app.session, tick=tick)
            actor = app.rpc('runtime.entity', guard | dict(id=uid(ACTOR)))['world_matrix']
            playback = app.rpc('runtime.entity', guard | dict(id=uid(RIG)))['animation']
            row = dict(tick=tick, sample=sample, actor=actor, playback=playback)
            rows.append(row)
            if -1.5 < actor[12] < 1.5:
                actual = app.rpc('runtime.surface.measure', guard | dict(pairs=list(pairs.values())))['pairs']
                assert all(result['distance_m'] < 1e-6 for result in actual)
                row['sole'] = {}
                for marker, result in zip(pairs, actual, strict=True):
                    x, y, z = result['source']['point_m']
                    hit = app.rpc('runtime.raycast', guard | dict(origin=[x, y+.5, z],
                                       direction=[0, -1, 0], distance=2, ignore=[uid(ACTOR)]))['hit']
                    assert hit and hit['entity'] in (uid(TREAD), uid(1)), hit
                    if hit['entity'] == uid(TREAD):
                        assert math.isclose(hit['position'][1], profile['height_m'], abs_tol=1e-6)
                        assert hit['normal'][1] > .9999
                    row['sole'][marker] = dict(point=[x, y, z], support=hit['entity'],
                                               gap_m=y-hit['position'][1])
            if args.gpu is not None and 38 <= sample <= 92:
                path = native(directory / f'side-{sample:03}.bmp')
                ui_revision = app.inspect()['ui_revision']
                result = app.rpc('runtime.capture', guard | dict(camera=uid(CAMERA), gpu=args.gpu,
                    ui_revision=ui_revision, ui_scale=.35,
                    width=960, height=540, samples=1, capture_frames=1, lighting_path='forward',
                    reconstruction='none', reuse_renderer=True, path=path))
                assert result['hardware'] and result['capture_written'] and result['frames_presented']==1
                assert result['nvrhi_errors']==0
        if args.gpu is not None:
            app.rpc('runtime.capture.release', dict(session_id=app.session))
    finally:
        try:
            app.close()
        finally:
            (directory / 'commands.json').write_text(json.dumps(evidence, allow_nan=False))
            (directory / 'observations.json').write_text(json.dumps(rows, allow_nan=False))
    return rows


def measure(rows):
    observed = [row for row in rows if 'sole' in row]
    samples = [(reading['gap_m'], row['tick'], marker) for row in observed
               for marker, reading in row['sole'].items() if reading['support'] == uid(TREAD)]
    step = max(math.dist(first['sole'][marker]['point'], second['sole'][marker]['point'])
               for first, second in zip(observed, observed[1:]) for marker in first['sole'])
    near_tread = []
    for first, second in zip(observed, observed[1:]):
        for marker in first['sole']:
            a, b = first['sole'][marker], second['sole'][marker]
            if a['support'] == b['support'] == uid(TREAD) and max(abs(a['gap_m']),abs(b['gap_m'])) <= .010:
                displacement = math.hypot(b['point'][0]-a['point'][0], b['point'][2]-a['point'][2])
                near_tread.append(dict(marker=marker, ticks=[first['tick'],second['tick']],
                                       xz_displacement_m=displacement))
    return dict(worst_tread_sample=min(samples), max_marker_step_m=step,
                penetrating_tread_samples=sum(gap < -1e-6 for gap, _, _ in samples),
                near_tread_marker_steps=near_tread)


def run(args):
    oracle = LibraryOracle((args.source_directory / 'Knight.glb').read_bytes())
    manifest = json.loads(args.manifest.read_text(encoding='utf-8'))

    def native(path):
        value = str(Path(path).resolve())
        if args.windows_interop:
            return subprocess.check_output(['wslpath', '-w', value], text=True, timeout=10).strip()
        return value

    base = replay(args, 'source', oracle, manifest, native)
    fixed = replay(args, 'phase-aligned', oracle, manifest, native)
    assert [row['actor'] for row in fixed] == [row['actor'] for row in base]
    start = -2.45 if args.holdout else -2.3
    assert math.isclose(base[0]['actor'][12],start,abs_tol=.01) and base[-1]['actor'][12] > 2.2
    assert max(row['actor'][13] for row in base) > courier_profile(args.courier_step_profile)['height_m'] - .005
    before, after = (next(row['playback'] for row in take if row['playback']['clip']==48) for take in (base,fixed))
    expected = courier_profile(args.courier_step_profile)['run_start_seconds']
    assert 0 <= before['time'] < .02 and math.isclose(after['time']-before['time'], expected, abs_tol=1e-8)
    assert [row['playback']['speed'] for row in base] == [row['playback']['speed'] for row in fixed]
    baseline, aligned = measure(base), measure(fixed)
    if args.courier_step_profile is None and not args.holdout:
        assert baseline['worst_tread_sample'][0] < -.09, baseline
        assert aligned['worst_tread_sample'][0] > -.010, aligned
        assert aligned['penetrating_tread_samples'] < baseline['penetrating_tread_samples'], aligned
        assert aligned['max_marker_step_m'] <= baseline['max_marker_step_m'] + .003, aligned
    report = dict(actor_matrices_equal=True, playback_rates_equal=True,
                  run_entry_clock_s=[before['time'],after['time']], source=baseline, phase_aligned=aligned)
    (args.output / 'measurements.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('binary','source_directory','manifest','assembly','hostfxr','bridge','output'):
        parser.add_argument('--' + name.replace('_','-'),type=Path,required=True)
    parser.add_argument('--courier-step-profile',type=Path)
    parser.add_argument('--windows-interop',action='store_true')
    parser.add_argument('--holdout',action='store_true',help='Move departure back 0.15 m and reduce the capsule speed by 12 percent.')
    parser.add_argument('--gpu',type=int)
    arguments = parser.parse_args()
    arguments.descriptor = None
    arguments.output.mkdir()
    run(arguments)
