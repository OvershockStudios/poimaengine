#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify candidate grip geometry, atomic rejection and guarded receipts."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import time

from runtime_surface_measure import geometry, HIDDEN, MANY, probe, REVERSED, SKIN, TARGET
from runtime_ik_attachment import save
from runtime_pose_frames import id_request, transform, uid
import world_physical_contract as native

ITEM, ANCHOR = uid(61), uid(62)


def configure(session, *, oriented_grip=False):
    revision = geometry(session, pad_approach=oriented_grip)
    ops = []
    for identity in (ITEM, ANCHOR, *[uid(i) for i in range(63, 67)]):
        ops.extend((dict(op='entity.create', id=identity, name='Attachment fixture'),
                    native.component(identity, 'Transform', transform())))
    if oriented_grip:
        scale = (.02,) * 3
        ops.extend((
            native.component(native.RIG, 'Transform', transform(scale=scale)),
            native.component(TARGET, 'Transform', transform(scale=scale)),
            native.component(REVERSED, 'Transform', transform(rotation=(0,1,0,0), scale=scale)),
            native.component(MANY, 'Transform', transform((.029,.02,0), scale=scale)),
            dict(op='entity.reparent', id=REVERSED, parent=ITEM, mode='keep_local'),
        ))
    for identity in (TARGET, MANY):
        ops.append(dict(op='entity.reparent', id=identity, parent=ITEM, mode='keep_local'))
    return native.transact(session, ops, revision)['revision']


def verify(session, revision):
    name = id_request()
    session.rpc('runtime.start', dict(session_id=name, revision=revision))
    saves = native.save_root(session)
    tick = structure = 0

    def read(*probes):
        return session.rpc('runtime.surface.measure', dict(session_id=name, tick=tick,
            structure_revision=structure, pairs=list(probes)))['pairs']

    def attach(surface, *others, error=None, request_id=None):
        request = dict(session_id=name, request_id=request_id or id_request(), expected_tick=tick,
            expected_structure_revision=structure, commands=[dict(entity=ITEM, anchor=ANCHOR,
                mode='keep_world', contact=dict(position_limit_m=0, rotation_limit_deg=0, surface=surface)), *others])
        return request, session.rpc('runtime.attachment.apply', request, error=error)

    def snapshot(label):
        return save(session, saves, label, name, tick, structure)

    def bindings():
        return session.rpc('runtime.attachment.inspect', dict(session_id=name,tick=tick,
            structure_revision=structure))['bindings']

    initial = snapshot('before')
    exact = probe(distance_limit_m=.125)
    missed = probe(distance_limit_m=.124999)
    expected = read(exact, missed)
    assert [row['within_distance_limit'] for row in expected] == [True, False]
    req, rejected = attach([exact, missed], error=-32040)
    assert rejected['data'] == dict(entity=ITEM, anchor=ANCHOR, probe_index=1,
        distance_limit_m=.124999, surface=expected[1])

    wrong_target = probe(target=REVERSED, distance_limit_m=1)
    invalid_source = probe(source=TARGET, distance_limit_m=1)
    hidden_source = probe(source=HIDDEN, distance_limit_m=1)
    duplicates = copy.deepcopy(exact); duplicates['target']['triangles'] = [0, 0]
    invalid_vertex = dict(source=dict(entity=SKIN, vertex=100), target=dict(entity=TARGET), distance_limit_m=1)
    collapsing = dict(entity=TARGET, mode='snap', anchor=ANCHOR, offset=transform())
    for bad in ([], [exact]*9, [probe()], [wrong_target], [invalid_source], [hidden_source],
                [duplicates], [invalid_vertex], [probe(target=MANY, distance_limit_m=1)]):
        attach(bad, error=-32602)
    attach([exact], collapsing, error=-32602)
    excessive = [dict(entity=uid(i),anchor=ANCHOR,mode='keep_world',
        contact=dict(position_limit_m=0,rotation_limit_deg=0,surface=[exact]*8)) for i in range(63,67)]
    attach([exact]*8, *excessive, error=-32602)

    # The other command moves the sampled drawable in the candidate. Its
    # committed point is close, but the pending position is a quarter metre off.
    moving = dict(source=dict(entity=REVERSED,vertex=0), target=dict(entity=TARGET), distance_limit_m=0.0)
    former = read(moving)[0]
    assert former['distance_m']==0
    displacement = dict(entity=REVERSED,mode='snap',anchor=ANCHOR,offset=transform((0,0,.25)))
    _, failed = attach([moving], displacement, error=-32040)
    candidate = failed['data']['surface']
    assert candidate['distance_m']==.25 and candidate['source']['point_m'][2]==.25
    assert read(moving)[0]==former and bindings()==[] and snapshot('after-misses')==initial

    fixed_request, accepted = attach([exact, moving], dict(displacement, offset=transform()),
                                     request_id=req['request_id'])
    structure = 1
    assert accepted['structure_revision']==structure and not accepted['replayed']
    assert session.rpc('runtime.attachment.apply',fixed_request)==dict(accepted,replayed=True)
    assert {entry['entity'] for entry in bindings()} == {ITEM, REVERSED}
    assert read(exact)[0] == expected[0]

    tick = session.rpc('runtime.step', dict(session_id=name, request_id=id_request(), expected_tick=0,
        expected_structure_revision=structure, ticks=30))['tick']
    drifting = probe(triangle=3,weights=(.3,.6,.1),distance_limit_m=.125)
    expected_moved = read(drifting)[0]
    assert expected_moved['distance_m']>.3
    before_late = snapshot('animated-before')
    _, moving_miss = attach([drifting],error=-32040)
    assert moving_miss['data']['surface']==expected_moved and snapshot('animated-after')==before_late
    session.rpc('runtime.stop',dict(session_id=name))
    return dict(committed_surface_miss=expected[1], proposed_surface_miss=candidate,
                moved_finger_miss=expected_moved, atomic_saves=2, corrected_request_replayed=True)


def verify_oriented_grip(session, revision):
    owner = id_request()
    session.rpc('runtime.start', dict(session_id=owner, revision=revision))
    saves = native.save_root(session)
    tick = 0

    def attach(*probes, request_id=None, error=None):
        request = dict(session_id=owner, request_id=request_id or id_request(),
            expected_tick=tick, expected_structure_revision=0, commands=[dict(entity=ITEM,
                anchor=ANCHOR, mode='keep_world', contact=dict(position_limit_m=0,
                    rotation_limit_deg=0, surface=probes))])
        return request, session.rpc('runtime.attachment.apply', request, error=error)

    def step(count, **pose):
        nonlocal tick
        args = dict(session_id=owner, request_id=id_request(), expected_tick=tick,
                    expected_structure_revision=0, ticks=count)
        if pose:
            args['animations'] = [dict(entity=native.RIG,speed=1,loop=False,**pose)]
        tick = session.rpc('runtime.step',args)['tick']

    def snapshot(label):
        return save(session, saves, label, owner, tick, 0)

    pad = probe(target=REVERSED, triangle=3, weights=(.3,.6,.1), distance_limit_m=.006)
    guard = dict(pad, minimum_normal_offset_m=-.001, maximum_normal_alignment=-.95)
    initial = snapshot('behind-handle')
    denied, error = attach(guard,error=-32040)
    behind = error['data']['surface']
    assert error['data']['failed_limit']=='minimum_normal_offset_m'
    assert error['data']['minimum_normal_offset_m']==-.001
    assert behind['within_distance_limit'] and math.isclose(behind['normal_offset_m'],-.005,abs_tol=1e-8)
    expected_alignment = -math.cos(math.asin(.005/.034))
    assert math.isclose(behind['normal_alignment'],expected_alignment,abs_tol=1e-8)

    same_winding = dict(guard, target=dict(entity=TARGET))
    _, error = attach(same_winding,error=-32040)
    assert error['data']['failed_limit']=='maximum_normal_alignment'
    assert math.isclose(error['data']['surface']['normal_alignment'],-expected_alignment,abs_tol=1e-8)
    for invalid in (dict(guard, maximum_normal_alignment=1.01), dict(guard,minimum_normal_offset_m=True),
                    dict(guard, source=dict(entity=SKIN,vertex=0))):
        attach(invalid,error=-32602)
    session.rpc('runtime.surface.measure',dict(session_id=owner,tick=tick,pairs=[guard]),error=-32602)
    assert snapshot('after-orientation-rejections')==initial

    step(1,clip=1,time=2,playing=False)
    before_degenerate = snapshot('collapsed-pad')
    _, error = attach(dict(pad,maximum_normal_alignment=1),error=-32040)
    assert error['data']['failed_limit']=='maximum_normal_alignment'
    assert error['data']['surface']['normal_alignment'] is None
    assert snapshot('after-collapsed-rejection')==before_degenerate

    step(60,clip=2,time=0,playing=True)
    edge = dict(pad, target=dict(entity=MANY,triangles=[0]), minimum_normal_offset_m=-.001)
    _, error = attach(edge,error=-32040)
    tangent = error['data']['surface']
    assert error['data']['failed_limit']=='distance_limit_m'
    assert math.isclose(tangent['normal_offset_m'],0,abs_tol=1e-8)
    assert math.isclose(tangent['distance_m'],.011,abs_tol=1e-8)

    step(60)
    front = session.rpc('runtime.surface.measure',dict(session_id=owner,tick=tick,
        structure_revision=0,pairs=[pad]))['pairs'][0]
    assert math.isclose(front['normal_offset_m'],.005,abs_tol=1e-8)
    assert math.isclose(front['distance_m'],behind['distance_m'],abs_tol=1e-8)
    assert math.isclose(front['normal_alignment'],expected_alignment,abs_tol=1e-8)

    request, accepted = attach(guard,request_id=denied['request_id'])
    assert accepted['structure_revision']==1 and not accepted['replayed']
    assert session.rpc('runtime.attachment.apply',request)==dict(accepted,replayed=True)
    bindings = session.rpc('runtime.attachment.inspect',dict(session_id=owner,tick=tick,structure_revision=1))
    assert len(bindings['bindings'])==1 and bindings['bindings'][0]['anchor']==ANCHOR
    session.rpc('runtime.stop',dict(session_id=owner))

    # A new owner starts at the same authored back-side pose. Leave out the
    # optional limits and verify the ordinary distance guard still accepts it.
    owner, tick = id_request(), 0
    session.rpc('runtime.start',dict(session_id=owner,revision=revision))
    baseline = session.rpc('runtime.surface.measure',dict(session_id=owner,tick=tick,
        structure_revision=0,pairs=[pad]))['pairs'][0]
    assert baseline==behind
    _, prior_control = attach(pad)
    assert prior_control['structure_revision']==1 and not prior_control['replayed']
    session.rpc('runtime.stop',dict(session_id=owner))
    return dict(behind=behind, front=front, tangent=tangent, exact_refused_saves=2,
                approach_ticks=120, original_request_id_reused=True, committed_request_replayed=True,
                distance_only_control_accepts_back_side=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--windows-interop',action='store_true')
    args=parser.parse_args()
    args.output=args.output.resolve()
    args.output.mkdir()
    native.ARGS,native.DEADLINE=args,time.monotonic()+180
    report=dict(passed=False,engine_sha256=hashlib.sha256(args.binary.read_bytes()).hexdigest())
    session=native.Session(args.output/'session')
    try:
        info=session.rpc('world.describe',dict(view='method',name='runtime.attachment.apply'))
        assert info['schema_revision']>=270
        commands=info['methods']['runtime.attachment.apply']['properties']['commands']['items']['oneOf']
        surface=commands[1]['properties']['contact']['properties']['surface']
        assert surface['maxItems']==8 and 'distance_limit_m' in surface['items']['required']
        assert {'minimum_normal_offset_m','maximum_normal_alignment'} <= surface['items']['properties'].keys()
        revision=configure(session)
        authored=session.world.read_bytes()
        report.update(verify(session,revision))
        assert session.world.read_bytes()==authored
        session.close()
        session=native.Session(args.output/'oriented-grip')
        revision=configure(session, oriented_grip=True)
        authored=session.world.read_bytes()
        report['oriented_grip']=verify_oriented_grip(session,revision)
        assert session.world.read_bytes()==authored
        session.close()
        report['passed']=True
    except BaseException as error:
        report['failure']=repr(error)
        raise
    finally:
        session.close()
        report['owners']=native.REPORT['owners']
        report['rpc_count']=len(native.REPORT['calls'])
        (args.output/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(f'Verified sampled attachment contact in {report["rpc_count"]} native calls.')


if __name__=='__main__':
    main()
