#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Qualify a static finger layer on the existing original ribbon test rig."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import time

from animation_fixture import ribbon
from authored_rotation_clips import around
from gltf_fixture import glb
from runtime_attachment import node
from runtime_ik_attachment import save
from runtime_pose_frames import frame, id_request, pose_camera, qz, transform, uid
from runtime_two_bone_ik_orientation import same_rotation
import world_physical_contract as native

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples/hand-grip'))
from author import stage_grip

WRIST, BODY, UNMASKED = 1, 2, 3
FINGERS = list(range(4, 19))
ANGLES = [-24, -41, -48, -33, -58, -49, -36, -60, -54, -32, -55, -46, -34, -47, -42]
X_AXIS = [1, 0, 0]
RIG, CONTROL, ITEM = uid(101), uid(102), uid(103)
CAMERAS = {name: uid(200 + i) for i, name in enumerate(('player', 'front', 'side', 'top'))}
OBLIQUE = uid(204)
FOREARM, PALM = uid(1002), uid(1001)
FOREARM_LENGTH, WRIST_HEIGHT = .23, 1.0
ITEM_OFFSET = [0, .128, -.055]


def rx(degrees):
    return around(X_AXIS, degrees)


def rig_source(path):
    doc, blob = ribbon()
    doc['nodes'][WRIST].update(name='Wrist', children=[UNMASKED, *FINGERS[::3]])
    doc['nodes'][BODY]['name'] = 'Body'
    doc['nodes'].append(dict(name='Unmasked wrist descendant', translation=[0, .04, 0]))
    for digit, label in enumerate(('Thumb', 'Index', 'Middle', 'Ring', 'Little')):
        for link, segment in enumerate(('proximal', 'middle', 'distal')):
            index = len(doc['nodes'])
            offset = [(digit - 2) * .034, .07, 0] if link == 0 else [0, .043, 0]
            item = dict(name=f'{label} {segment}', translation=offset)
            if link < 2:
                item['children'] = [index + 1]
            doc['nodes'].append(item)
    path.write_bytes(glb(doc, blob))


def configure(session, motion=False, base_revision=0, *, wrist_owned_forearm=False):
    source = session.directory / 'segmented-ribbon.glb'
    rig_source(source)
    imported = session.rpc('asset.import', dict(source=native.native(source)))['asset']
    motion = dict(name='Moving wrist and body', tracks=[
        dict(node=BODY, keys=[dict(time=0, rotation=qz(-10)), dict(time=1, rotation=qz(18))]),
        dict(node=WRIST, keys=[dict(time=0, rotation=qz(15)), dict(time=1, rotation=qz(-17))]),
        dict(node=UNMASKED, keys=[dict(time=0, rotation=rx(4)), dict(time=1, rotation=rx(18))]),
        *[dict(node=i, keys=[dict(time=0, rotation=rx(-4))]) for i in FINGERS],
    ])
    incompatible = dict(name='Finger with animated length', tracks=[
        dict(node=FINGERS[0], path='translation', keys=[dict(time=0, translation=[.005, .07, 0])]),
    ])
    base = session.rpc('asset.animation.author', dict(asset=imported, clips=[motion, incompatible]))['asset']
    hinge = dict(axis=X_AXIS, minimum_degrees=-65, maximum_degrees=15)
    fingers = [dict(node=i, hinge=hinge, degrees=angle) if i % 2 else
               dict(node=i, rotation=rx(angle)) for i, angle in zip(FINGERS, ANGLES)]
    profile = dict(asset=base, wrist=WRIST, joints=fingers, compatible_clips=[1, 0])
    (session.directory / 'grip-profile.json').write_text(json.dumps(profile, indent=2) + '\n')
    packages = session.world.with_name(session.world.name + '.assets')
    before = set(packages.iterdir())
    for changed, message in (
        (dict(joints=[dict(node=WRIST, rotation=rx(20))]), 'strict descendant'),
        (dict(joints=[fingers[0], fingers[0]]), 'distinct model node'),
        (dict(compatible_clips=[1, 2]), 'keys translation'),
    ):
        try:
            stage_grip(session.rpc, **(profile | changed))
        except ValueError as error:
            assert message in str(error), error
        else:
            raise AssertionError('Incompatible grip was accepted')
    assert set(packages.iterdir()) == before
    grip = stage_grip(session.rpc, **profile)
    assert stage_grip(session.rpc, **(profile | dict(joints=list(reversed(fingers))))) == grip
    assert grip['layer']['mask'] == [dict(node=number, weight=1) for number in FINGERS]

    ops = []

    def entity(identity, label, local, parent=None, **components):
        creation = dict(op='entity.create', id=identity, name=label)
        if parent is not None:
            creation['parent'] = parent
        ops.extend([creation, native.component(identity, 'Transform', local)])
        ops.extend(native.component(identity, kind, values) for kind, values in components.items())

    for rig, asset in ((RIG, grip['asset']), (CONTROL, base)):
        ops.extend([
            dict(op='asset.instantiate', id=rig, name='Segmented analytic rig', asset=asset),
            native.component(rig, 'Transform', transform((0, -.97, -.65))),
            native.component(rig, 'AnimationRig', dict(asset=asset, clip=1, time=0, speed=1,
                loop=False, playing=True, **(dict(layers=[grip['layer']]) if rig == RIG else {}))),
            native.component(hashlib.sha256(f"poima.instance.v1/{rig}/node/0/primitive/0".encode()).hexdigest()[:32], 'SkinnedMesh', dict(asset=asset, rig=rig, node=0, primitive=0, visible=False)),
        ])
    blue = [.12, .36, .8]
    amber = [.8, .35, .055]

    def box(identity, name, center, scale, parent, color):
        entity(identity, name, transform(center, scale=scale), parent,
               MeshRenderer=dict(primitive='box', visible=True, albedo=color))

    for index in FINGERS:
        box(uid(1000 + index), f'Joint marker {index}', (0, .0215, 0), (.023, .041, .022),
            node(RIG, index), blue if index % 2 else [.26, .59, .9])
    box(PALM, 'Palm marker', (0, .035, 0), (.177, .071, .029), node(RIG, WRIST), blue)
    # Only the palm and fingers inherit wrist flex. Put the forearm's distal
    # face at the wrist's rest origin in the driving body's frame.
    parent, wrist_height = (WRIST, 0) if wrist_owned_forearm else (BODY, WRIST_HEIGHT)
    box(FOREARM, 'Forearm marker', (0, wrist_height - FOREARM_LENGTH / 2, 0),
        (.11, FOREARM_LENGTH, .039), node(RIG, parent), blue)
    entity(ITEM, 'Lantern handle anchor', transform())
    box(uid(1100), 'Lantern grip bar', (0, 0, 0), (.19, .023, .025), ITEM, amber)
    for index, x in enumerate((-.091, .091)):
        box(uid(1101 + index), 'Lantern handle support', (x, -.065, 0), (.012, .132, .022), ITEM, amber)
    box(uid(1103), 'Lantern case', (0, -.174, 0), (.206, .092, .078), ITEM, amber)
    for name, eye in (
        ('player', (0, -.18, .03)), ('front', (0, .13, .19)),
        ('side', (.65, .12, -.52)), ('top', (0, .76, -.62)),
    ):
        entity(CAMERAS[name], f'{name} camera', pose_camera(eye, (0, .01, -.67)),
               Camera=dict(vertical_fov=38, near=.01, far=10))
    if motion:
        entity(OBLIQUE, 'Oblique motion camera', pose_camera((.62, .23, -.14), (0, .01, -.67)),
               Camera=dict(vertical_fov=38, near=.01, far=10))
    revision = native.transact(session, ops, base_revision)['revision']
    return revision, grip


class GripRun:
    def __init__(self, session, owner, tick=0):
        self.session, self.owner, self.tick = session, owner, tick

    def read(self, method, **parameters):
        return self.session.rpc(method, dict(session_id=self.owner, tick=self.tick,
                                             structure_revision=1, **parameters))

    def step(self, count, weight=None, duration=None):
        args = dict(session_id=self.owner, request_id=id_request(), ticks=count,
                    expected_tick=self.tick, expected_structure_revision=1)
        if weight is not None:
            args['animations'] = [dict(entity=RIG, layer=1, clip=3, time=0, speed=1,
                loop=False, playing=False, weight=weight, weight_blend_ticks=duration)]
        result = self.session.rpc('runtime.step', args)
        self.tick += count
        assert result['tick'] == self.tick

    def finger_pose(self):
        limits = dict(kind='hinge', minimum=-1.2, maximum=.3)
        return self.read('runtime.pose.joints', rig=RIG,
            joints=[dict(node=index, limits=limits) for index in FINGERS])

    def anchor_alignment(self):
        aligned = self.read('runtime.pose.compare', pairs=[dict(source=frame(ITEM),
            target=frame(node(RIG, WRIST), ITEM_OFFSET), position_limit_m=1e-8,
            rotation_limit_deg=1e-5)])['pairs'][0]
        assert aligned['within_position_limit'] and aligned['within_rotation_limit']
        return dict(position_error_m=aligned['position_error_m'], rotation_error_deg=aligned['rotation_error_deg'])

    def observe(self, weight):
        measured = self.finger_pose()
        assert measured['status'] == 'within_limits'
        for row, angle, index in zip(measured['joints'], ANGLES, FINGERS, strict=True):
            assert row['node'] == index
            same_rotation(row['local_rotation'], rx(-4 * (1 - weight) + angle * weight))
        indices = [WRIST, BODY, UNMASKED, *FINGERS]
        states = {}
        for rig in (RIG, CONTROL):
            ids = [rig] + [node(rig, index) for index in indices]
            observed = self.read('runtime.observe', ids=ids,
                                 entity_fields=['local_transform', 'world_matrix', 'animation'])
            states.update((row['id'], row['state']) for row in observed['entities'])
        for index in indices:
            posed = states[node(RIG, index)]['local_transform']
            base = states[node(CONTROL, index)]['local_transform']
            assert posed['position'] == base['position'] and posed['scale'] == base['scale']
            if index not in FINGERS or weight == 0:
                assert posed['rotation'] == base['rotation']
        assert states[RIG]['animation']['layers'][0]['weight'] == weight
        return dict(tick=self.tick, weight=weight, wrist=states[node(RIG, WRIST)]['world_matrix'],
                    **self.anchor_alignment())

    def capture(self, output, gpu, name, camera, *, width=640, height=360, reuse_renderer=False):
        path = output / f'{name}-{camera}.bmp'
        camera_id = OBLIQUE if camera == 'oblique' else CAMERAS[camera]
        reuse = dict(reuse_renderer=True, capture_frames=1, reconstruction='none') if reuse_renderer else {}
        result = self.read('runtime.capture', camera=camera_id, path=native.native(path),
                           width=width, height=height, samples=1, gpu=gpu, **reuse)
        assert result['capture_written'] and result['hardware'] and result['nvrhi_errors'] == 0
        return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--gpu', type=int, help='Windows Vulkan adapter index')
    parser.add_argument('--motion', action='store_true', help='capture player and oblique views at every action tick')
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args()
    if args.motion and args.gpu is None:
        parser.error('--motion requires --gpu')
    args.output = args.output.resolve()
    args.output.mkdir()
    native.ARGS, native.DEADLINE = args, time.monotonic() + 180
    report = dict(passed=False, executable_sha256=hashlib.sha256(args.binary.read_bytes()).hexdigest())
    session = native.Session(args.output / 'source')
    try:
        revision, report['staged_grip'] = configure(session, motion=args.motion)
        authored = session.world.read_bytes()
        saves = native.save_root(session)
        owner = id_request()
        session.rpc('runtime.start', dict(session_id=owner, revision=revision))
        session.rpc('runtime.attachment.apply', dict(session_id=owner, request_id=id_request(),
            expected_tick=0, expected_structure_revision=0, commands=[dict(entity=ITEM, mode='snap',
                anchor=node(RIG, WRIST), offset=transform(ITEM_OFFSET))]))
        run = GripRun(session, owner)
        observations, captures, motion = [], {}, []

        def observe(name, weight, cameras=()):
            observations.append(run.observe(weight))
            if args.gpu is not None and not args.motion:
                for camera in cameras:
                    captures[f'{name}-{camera}'] = run.capture(args.output, args.gpu, name, camera)

        def motion_frame():
            name = f'tick-{run.tick:03d}'
            measured = run.finger_pose()
            assert measured['status'] == 'within_limits'
            motion.append(dict(tick=run.tick, **run.anchor_alignment(),
                local_hinge_radians=[joint['twist_radians'] for joint in measured['joints']]))
            for camera in ('player', 'oblique'):
                captures[f'{name}-{camera}'] = run.capture(args.output, args.gpu, name, camera,
                                                           width=480, height=270)

        def advance(count, weight=None, duration=None):
            if not args.motion:
                run.step(count, weight, duration)
                return
            run.step(1, weight, duration)
            motion_frame()
            for _ in range(count - 1):
                run.step(1)
                motion_frame()

        if args.motion:
            motion_frame()
        observe('neutral', 0, CAMERAS)
        advance(6, 1, 12)
        observe('closing', .5, ['player'])
        advance(6)
        observe('equipped', 1, CAMERAS)
        advance(4, 0, 16)
        observe('releasing', .75, ['player'])
        advance(3, 1, 6)
        observe('interrupted', .875, ['player'])
        checkpoint = save(session, saves, 'checkpoint', owner, run.tick, 1)
        checkpoint_tick = run.tick
        advance(3)
        observe('regripped', 1, ['player'])
        advance(8, 0, 8)
        observe('released', 0, ['player'])
        assert observations[0]['wrist'] != observations[-1]['wrist']
        final = save(session, saves, 'expected', owner, run.tick, 1)
        session.rpc('runtime.stop', dict(session_id=owner))
        session.close()
        session = native.Session(args.output / 'cold', world=session.world)
        session.rpc('save.configure', dict(request_id=id_request(), expected_generation=0, root=native.native(saves)))
        owner = id_request()
        restored = session.rpc('save.load', dict(request_id=id_request(), configuration_generation=1, slot='checkpoint',
            expected_generation=1, revision=revision, expected_session_id=None, expected_tick=None,
            expected_gameplay_revision=None, expected_structure_revision=None, new_session_id=owner))
        assert restored['tick'] == checkpoint_tick
        run = GripRun(session, owner, checkpoint_tick)
        assert run.observe(.875) == observations[-3]
        assert save(session, saves, 'restored', owner, run.tick, 1) == checkpoint
        run.step(3)
        run.step(4, 0, 8)
        run.step(4)
        assert run.observe(0) == observations[-1]
        assert save(session, saves, 'continued', owner, run.tick, 1) == final
        assert session.world.read_bytes() == authored
        session.rpc('runtime.stop', dict(session_id=owner))
        if args.motion:
            assert [row['tick'] for row in motion] == list(range(31))
            report['motion'] = motion
        report.update(passed=True, observations=observations, gpu_captures=captures,
                      rejected_authoring_cases=3, exact_archive_pairs=2)
    except BaseException as error:
        report['failure'] = repr(error)
        raise
    finally:
        session.close()
        report.update(owners=native.REPORT['owners'], rpc_count=len(native.REPORT['calls']))
        (args.output / 'report.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(f"Verified the hand grip in {report['rpc_count']} native calls.")


if __name__ == '__main__':
    main()
