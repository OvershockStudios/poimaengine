#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Rehearse the oriented pickup timeline with matched cameras and mesh probes."""
import argparse
import json
import math
from pathlib import Path
import time

from item_attachment_gameplay import Run, sha
from item_attachment_pickup import BOX, ITEM, START, apply_params
from item_attachment_recovery_gameplay import hold, outcomes
from item_attachment_release import release_params
from item_attachment_surface_gameplay import configuration, load, parameters
from item_pickup_orientation_gameplay import FEATURES, GAME, HOLDER, VALUES, author, measure, press
from runtime_pose_frames import id_request, pose_camera, uid
from runtime_surface_measure import probe, REVERSED, SKIN, TARGET
import world_physical_contract as native

CAMERAS = {name: uid(240 + i) for i, name in enumerate(('player', 'left', 'right', 'top'))}
EYE = {'player': (0,-.037,-.103), 'left': (-.095,.041,-.013),
       'right': (.095,.041,-.013), 'top': (0,.104,.009)}
HINGE, TIP = native.node(2), native.node(1)
STILLS = {0, 30, 60, 90, 120}


def review_scene(owner, *, clear_edge):
    revision = author(owner,clear_edge=clear_edge)
    # Flatten camera ownership for a four-camera geometry review. The original
    # compiled parity fixture retains its authored player-only CameraDraw.
    ops = [dict(op='component.remove',id=TARGET,type='CameraDraw'),
           dict(op='entity.delete',id=REVERSED,recursive=False)]
    for name, identity in CAMERAS.items():
        ops.extend((
            dict(op='entity.create',id=identity,name=f'Pickup review {name}'),
            native.component(identity,'Transform',pose_camera(EYE[name],(0,.020,0))),
            native.component(identity,'Camera',dict(vertical_fov=36,near=.005,far=2)),
        ))
    for identity, eye, intensity in ((uid(245),(-.1,.12,-.2),3),(uid(246),(.10,.09,.20),2)):
        ops.extend((
            dict(op='entity.create',id=identity,name='Pickup review light'),
            native.component(identity,'Transform',pose_camera(eye,(0,.02,0))),
            native.component(identity,'Light',dict(kind='directional',color=[1,1,1],intensity=intensity,enabled=True)),
        ))
    return native.transact(owner,ops,revision)['revision']


def step(game, animations=()):
    result = game.call('runtime.step',request_id=id_request(),expected_tick=game.tick,
        expected_structure_revision=game.structure,ticks=1,animations=list(animations))
    game.tick += 1
    assert result['tick'] == game.tick


def direct_pickup(game, *, miss):
    pad = probe(triangle=3,weights=(.3,.6,.1),distance_limit_m=.007,
                minimum_normal_offset_m=-.001,maximum_normal_alignment=-.95)
    pad['target']['triangles'] = [2,3]
    request = apply_params(game,dict(entity=ITEM,mode='pickup',anchor=HOLDER,
        contact=dict(position_limit_m=.015,rotation_limit_deg=5,surface=[pad])))
    response = game.owner.rpc('runtime.attachment.apply',request,error=-32040 if miss else None)
    if miss:
        assert response['data']['failed_limit']=='minimum_normal_offset_m',response
        return response['data']
    game.structure += 1
    assert response['structure_revision']==game.structure
    return response


def projected_clearance(hinge, handle, normal):
    # The analytic rig has no changing bind offset. These four local corners
    # cover the posed pad, and the handle's X axis bounds the complete face.
    def dot(a,b):
        return sum(x*y for x,y in zip(a,b))

    width = math.hypot(*handle[:3])
    lateral = [x/width for x in handle[:3]]
    corners = [[hinge[i]*x+hinge[i+4]*y+hinge[i+12]-handle[i+12] for i in range(3)]
               for x in (-.5,.5) for y in (0,2)]
    x = [dot(corner,lateral) for corner in corners]
    z = [dot(corner,normal) for corner in corners]
    return max(min(x)-width/2,-width/2-max(x),min(z),-max(z))


def record(game, args, report, phase, index, still):
    ids = [*CAMERAS.values(), HINGE, TIP, HOLDER, ITEM, TARGET]
    observed = game.call('runtime.observe',tick=game.tick,structure_revision=game.structure,
                         ids=ids,entity_fields=['world_matrix','local_transform'])['entities']
    sample = measure(game)
    frames = {row['id']:row['state'] for row in observed}
    clearance = projected_clearance(frames[HINGE]['world_matrix'],frames[TARGET]['world_matrix'],sample['target']['normal'])
    report['poses'].append(dict(phase=phase,tick=game.tick,offset=sample['normal_offset_m'],
        alignment=sample['normal_alignment'],distance=sample['distance_m'],surface=sample,
        projected_clearance_m=clearance,frame=frames))
    if args.gpu is None:
        return
    cameras = CAMERAS if still else (('right',) if args.motion and index % 2 == 0 else ())
    for name in cameras:
        label = f'{phase}-{index:03d}-{name}'
        path = args.output/f'{label}.bmp'
        frame = game.call('runtime.capture',tick=game.tick,structure_revision=game.structure,
            camera=CAMERAS[name],path=native.native(path),width=400,height=300,
            samples=1,gpu=args.gpu,reuse_renderer=True)
        assert frame['capture_written'] and frame['hardware'] and frame['nvrhi_errors']==0,frame
        report['captures'][label] = dict(sha256=sha(path),tick=game.tick,
            object_count=frame['object_count'],gpu=frame['gpu'],renderer_reused=frame['renderer_reused'])


def run(args):
    args.output = args.output.resolve()
    args.output.mkdir()
    native.ARGS,native.DEADLINE = args,time.monotonic()+480
    native.MAX_CALLS = 512
    compiled = bool(args.descriptor or args.hostfxr)
    settings = configuration(args,GAME,FEATURES) if compiled else {}
    saves = args.output/'saves'
    saves.mkdir()
    owner = native.Session(args.output/'author')
    report = dict(passed=False,engine_sha256=sha(args.binary),compiled=compiled,
                  edge_route=not args.through_face,poses=[],captures={})
    try:
        revision = review_scene(owner,clear_edge=not args.through_face)
        report['world_sha256'] = sha(owner.world)
        report['authored_models'] = {p.name:sha(p) for p in sorted(owner.directory.glob('*.glb'))}
        game = Run(owner,revision,saves,settings,bool(args.descriptor))
        if compiled:
            load(game,VALUES)
        else:
            game.call('runtime.start',revision=revision)
        hold(game,ITEM,START)
        record(game,args,report,'held',0,True)
        if compiled:
            press(game,'drop',changed=1)
        else:
            step(game)
            release = owner.rpc('runtime.attachment.release',
                release_params(game,item=ITEM,template=BOX,linear=(0,0,0),angular=(0,0,0)))
            game.structure = release['structure_revision']
        body = game.bindings()[0]['anchor']
        game.step(20)
        if compiled:
            press(game,'pickup')
            miss, = outcomes(game)
            assert miss['orientation']['failed_limit']=='minimum_normal_offset_m',miss
        else:
            step(game)
            miss = direct_pickup(game,miss=True)
        assert game.bindings()[0]['anchor']==body
        report['refusal'] = miss
        record(game,args,report,'curl',0,True)
        if compiled:
            press(game,'curl')
        else:
            step(game,[dict(entity=native.RIG,clip=2,time=0,speed=1,loop=False,playing=True)])
        for index in range(1,121):
            if index>1:
                step(game)
            record(game,args,report,'curl',index,index in STILLS)
        assert report['poses'][-1]['offset']>.004 and report['poses'][-1]['alignment']<-.95
        if compiled:
            press(game,'pickup',changed=1)
        else:
            step(game)
            direct_pickup(game,miss=False)
        assert game.bindings()[0]['anchor']==HOLDER
        game.call('runtime.entity',error=-32004,id=body,tick=game.tick,structure_revision=game.structure)
        record(game,args,report,'picked',0,True)
        if args.gpu is not None:
            game.call('runtime.capture.release')
        assert sha(owner.world)==report['world_sha256']
        route = [row for row in report['poses'] if row['phase']=='curl']
        report['minimum_projected_clearance_m'] = min(row['projected_clearance_m'] for row in route)
        if not args.through_face:
            assert report['minimum_projected_clearance_m']>.001
        owner.close()
        report['passed']=True
    except BaseException as error:
        report['failure']=repr(error)
        raise
    finally:
        owner.close()
        report['owners']=native.REPORT['owners']
        (args.output/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parameters(parser)
    parser.add_argument('--gpu',type=int)
    parser.add_argument('--through-face',action='store_true',help='Reproduce the original pure hinge curl.')
    parser.add_argument('--motion',action='store_true',help='Record the right review camera at 30 fps.')
    args=parser.parse_args()
    if args.motion and args.gpu is None:
        parser.error('--motion requires --gpu')
    run(args)
