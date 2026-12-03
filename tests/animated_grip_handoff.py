#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure a fitted opening clip on a rotating prop through the native handoff."""

import argparse
from contextlib import closing
import hashlib
import json
import math
from pathlib import Path
import struct
import time

from gltf_fixture import glb
from hand_contact_fit import CAMERA,HOLDOUT,ITEM,RIG,WRIST,probes
from hand_grip_planar_cli import assets,cli
from hand_grip_shared_pad_cli import fixture
from item_attachment_gameplay import Run
from item_attachment_pickup import restore_unmanaged
from item_attachment_release import body_state,release_params
from runtime_attachment import close_matrix,node
from runtime_pose_frames import id_request,qz,transform,uid
import world_physical_contract as native

DRIVER, PROXY = uid(801), uid(802)
ROOT, MIDDLE = 10,11
POLE = [.15,.08,-.68]


def arm(path,source):
    data=source.read_bytes()
    size=struct.unpack_from('<I',data,12)[0]
    document=json.loads(data[20:20+size])
    assert len(document['nodes'])==10
    document['nodes'][0]['translation']=[0,.105,0]
    document['nodes'].extend([dict(name='Arm root',children=[MIDDLE]),
        dict(name='Elbow',translation=[0,.106,0],children=[0])])
    document['scenes'][0]['nodes']=[ROOT,9]
    path.write_bytes(glb(document,data[28+size:]))


def authored(args):
    with closing(native.Session(args.output/'import')) as owner:
        _,prop,_,_,_=fixture(owner)
        hand=owner.directory/'articulated-arm.glb'
        arm(hand,owner.directory/'shared-pad.glb')
        asset=owner.rpc('asset.import',dict(source=native.native(hand)))['asset']
    world=owner.world
    recipe=dict(asset=asset,wrist=0,hand_mesh=dict(node=9,primitive=0),pad_skinning='proximal-distal',
        prop=dict(asset=prop,node=0,primitive=0,item_to_wrist=dict(position=[0,0,0],rotation=[0,0,0,1])),
        compatible_clips=[0],name='Lantern handoff',opening=dict(ticks=12,joint_degrees=[[0,0]]*4),
        digits=[dict(proximal=1+2*i,distal=2+2*i,axis_wrist=[1,0,0],proximal_limits_deg=[0,70],
            distal_limits_deg=[0,95],preferred_proximal_deg=20,pad_triangle=i,target_triangles=[2*i,2*i+1])
            for i in range(4)])
    before=assets(world.with_suffix('.json.assets'))
    incompatible=recipe | dict(opening=dict(ticks=12,joint_degrees=[[-20,0]]*4))
    rejected=cli(args,args.output,incompatible,world,'rejected-opening')
    assert rejected.returncode==1 and 'outside its declared interval' in rejected.stderr
    assert 'asset.animation.author' not in (args.output/'rejected-opening-wire'/'stdin.ndjson').read_text()
    assert before==assets(world.with_suffix('.json.assets'))
    result=cli(args,args.output,recipe,world,'authored-grip')
    assert result.returncode==0,result.stderr
    staged=json.loads(result.stdout)
    assert set(assets(world.with_suffix('.json.assets')))-set(before)=={staged['asset']+'.pmodel'}
    publication=[json.loads(line)['params'] for line in (args.output/'authored-grip-wire'/'stdin.ndjson').read_text().splitlines()
        if json.loads(line)['method']=='asset.animation.author']
    assert len(publication)==1 and len(publication[0]['clips'])==2
    return world,prop,staged


def configure(owner,prop,staged,show_markers):
    asset=staged['asset']
    ops=[dict(op='entity.create',id=CAMERA,name='First person camera'),
        native.component(CAMERA,'Transform',transform()),
        native.component(CAMERA,'Camera',dict(vertical_fov=50,near=.01,far=8)),
        dict(op='asset.instantiate',id=RIG,asset=asset,name='Arm with shared digit pads',parent=CAMERA),
        native.component(RIG,'Transform',transform((0,-.17,-.6))),
        native.component(RIG,'AnimationRig',dict(asset=asset,clip=0,time=0,speed=1,playing=False,loop=False,
             layers=[staged['opening']['layer']],ik=[dict(slot=1,root=ROOT,middle=MIDDLE,end=0,
                 space='world',target=[.05,-.04,-.55],pole=POLE,weight=0,enabled=False)])),
        dict(op='entity.create',id=DRIVER,name='Moving prop mount'),
        native.component(DRIVER,'Transform',transform((.062,-.025,-.51))),
        native.component(DRIVER,'BoxCollider',dict(half_extents=[.004]*3,motion='kinematic',mass=1,friction=.5,restitution=0)),
        dict(op='entity.create',id=ITEM,name='Lantern handle',parent=DRIVER),
        native.component(ITEM,'Transform',transform()),
        native.component(ITEM,'StaticMesh',dict(asset=prop,primitive=0,visible=True)),
        dict(op='template.set',id=PROXY,name='Released handle proxy',components=dict(
            Transform=transform(),BoxCollider=dict(half_extents=[.012]*3,motion='dynamic',mass=.4,friction=.5,restitution=0)))]
    if show_markers:
        ops.extend(arm_markers())
    return native.transact(owner,ops,0)['revision']


def arm_markers():
    ops = []
    markers=[('Upper arm',node(RIG,ROOT),[0,.053,0],[.050,.106,.040]),
        ('Forearm',node(RIG,MIDDLE),[0,.0525,0],[.047,.105,.034]),
        ('Palm',WRIST,[0,.008,-.007],[.12,.035,.018])]
    for i in range(4):
        markers.append((f'Digit {i+1} proximal',node(RIG,2*i+1),[0,.022,0],[.012,.044,.012]))
        markers.append((f'Digit {i+1} distal',node(RIG,2*i+2),[0,.012,-.007],[.012,.024,.014]))
    for i,(name,parent,offset,scale) in enumerate(markers,900):
        marker=uid(i)
        ops.extend([dict(op='entity.create',id=marker,name=name,parent=parent),
            native.component(marker,'Transform',transform(offset,scale=scale)),
            native.component(marker,'MeshRenderer',dict(primitive='box',albedo=[.14,.38,.70],visible=True))])
    return ops


def ease(t):
    return t*t*(3-2*t)


def drive(game,staged,tick):
    phase='reach'
    moves=[]
    if tick<=20:
        target=[.062+.0012*tick,-.025+.00055*tick,-.51-.001*tick]
        angle=8+tick*.75
        moves=[dict(entity=DRIVER,position=target,rotation=qz(angle),duration_ticks=1)]
        if tick<=4:
            weight=ease(tick/10)
            open_amount=1.
        elif tick<=8:
            phase='interrupted'
            weight=ease(.4)*(1-ease((tick-4)/4))
            open_amount=1.
        else:
            weight=ease((tick-8)/12)
            open_amount=1-ease((tick-8)/12)
    else:
        phase='carry' if tick<=30 else 'release recovery'
        target=[.086+.0018*(tick-20),-.014-.0008*(tick-20),-.53+.0009*(tick-20)]
        angle=23+2.1*(tick-20)
        weight=1.
        open_amount=0 if tick<=30 else ease((tick-30)/12)
        if tick==21:
            moves=[dict(entity=DRIVER,position=[1,1,-1],rotation=qz(23),duration_ticks=8)]
    opening=staged['opening']
    animations=[dict(entity=RIG,layer=opening['layer']['slot'],clip=opening['clip'],loop=False,
        playing=False,speed=1,time=opening['seconds']*open_amount,weight=1)]
    ik=[dict(entity=RIG,slot=1,space='world',target=target,pole=POLE,enabled=weight>0,weight=weight,
        end_orientation=dict(rotation=qz(angle),weight=weight))]
    result=game.call('runtime.step',request_id=id_request(),expected_tick=game.tick,
        expected_structure_revision=game.structure,ticks=1,motions=moves,animations=animations,ik=ik)
    game.tick=tick
    assert result['tick']==tick
    return phase


def observe(game,phase):
    guard=dict(tick=game.tick,structure_revision=game.structure)
    result=game.call('runtime.observe',**guard,ids=[CAMERA,WRIST,ITEM],entity_fields=['world_matrix'])
    matrices={row['id']:row['state']['world_matrix'] for row in result['entities']}
    pads=game.call('runtime.surface.measure',**guard,pairs=probes(HOLDOUT))['pairs']
    return dict(tick=game.tick,phase=phase,frames=matrices,pads=pads)


def acquire(game,expected_error=None):
    checks=probes(HOLDOUT)
    for row in checks:
        row.update(distance_limit_m=.003,minimum_normal_offset_m=-.001,maximum_normal_alignment=-.9063)
    result=game.call('runtime.attachment.apply',expected_error,request_id=id_request(),
        expected_tick=game.tick,expected_structure_revision=game.structure,
        commands=[dict(entity=ITEM,anchor=WRIST,mode='keep_world',contact=dict(
            position_limit_m=.0001,rotation_limit_deg=.02,surface=checks))])
    if expected_error is None:
        game.structure=result['structure_revision']
    return result


def matrix_angle(a,b):
    dot=math.fsum(a[i]*b[i] for j in (0,4,8) for i in range(j,j+3))
    return math.acos(max(-1,min(1,(dot-1)/2)))


def frame(game,args,name):
    path=args.output/'frames'/f'{name}.bmp'
    receipt=game.call('runtime.capture',tick=game.tick,structure_revision=game.structure,
        camera=CAMERA,path=native.native(path),width=480,height=270,samples=1,gpu=args.gpu,
        capture_frames=1,reconstruction='none',reuse_renderer=True)
    assert receipt['capture_written'] and receipt['hardware'] and receipt['frames_presented']==1 and receipt['nvrhi_errors']==0
    return dict(name=name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),receipt=receipt)


def sequence(game,staged,label,initial,args):
    result=dict(samples=[initial])
    released=None
    capturing=args.gpu is not None and label=='warm'
    if capturing:
        result['captures']=[frame(game,args,'tick-000')]
    for tick in range(game.tick+1,43):
        phase=drive(game,staged,tick)
        sample=observe(game,phase)
        result['samples'].append(sample)
        item=sample['frames'][ITEM]
        if capturing:
            result['captures'].append(frame(game,args,f'tick-{tick:03d}'))
        if tick==4:
            before=game.save('interrupted-before')
            result['interrupted_pickup']=acquire(game,-32040)
            assert game.save('interrupted-after')==before
            close_matrix(game.matrix(ITEM),item)
        if tick==20:
            result['pickup']=acquire(game)
            assert game.bindings()[0]['anchor']==WRIST
            attached=game.matrix(ITEM)
            close_matrix(attached,item)
            result['pickup_world_matrix_error']=max(abs(a-b) for a,b in zip(attached,item,strict=True))
            if capturing:
                result['captures'].append(frame(game,args,'tick-020-attached'))
        if 20<=tick<=30:
            assert max(p['distance_m'] for p in sample['pads'])<.003
            assert max(p['normal_alignment'] for p in sample['pads'])<-.9063
        if tick==30:
            old=result['samples'][-2]['frames'][ITEM]
            linear=[(item[i]-old[i])*60 for i in (12,13,14)]
            # This prescribed carry rotates only about +Z.
            angle=matrix_angle(old,item)
            angular=[0,0,60*angle]
            result['release']=game.owner.rpc('runtime.attachment.release',release_params(game,ITEM,PROXY,linear,angular))
            game.structure=result['release']['structure_revision']
            released_item=game.matrix(ITEM)
            close_matrix(released_item,item)
            result['release_world_matrix_error']=max(abs(a-b) for a,b in zip(released_item,item,strict=True))
            if capturing:
                result['captures'].append(frame(game,args,'tick-030-released'))
            body=result['release']['body']
            binding=game.bindings()[0]
            assert binding['anchor']==body and binding['released']
            released=game.save(label+'-released')
            force=body_state(released,body)
            assert math.dist(force['linear_velocity'],linear)<1e-5
            assert math.dist(force['angular_velocity'],angular)<1e-5
            result['velocities']=dict(linear=linear,angular=angular)
    assert not game.bindings()[0]['anchor']==WRIST
    samples={row['tick']:row for row in result['samples']}
    assert samples[42]['frames'][ITEM]!=samples[30]['frames'][ITEM]
    assert all(row['frames'][CAMERA]==initial['frames'][CAMERA] for row in result['samples'])
    layer=game.entity(RIG)['animation']['layers'][0]['playback']
    assert layer['clip']==staged['opening']['clip'] and layer['time']==staged['opening']['seconds']
    result['held_pad_max_gap_m']=max(p['distance_m'] for tick in range(20,31) for p in samples[tick]['pads'])
    result['camera_wrist_peak_step']={
        'position_m':max(math.dist(a['frames'][WRIST][12:15],b['frames'][WRIST][12:15])
                         for a,b in zip(result['samples'],result['samples'][1:])),
        'rotation_deg':max(math.degrees(matrix_angle(a['frames'][WRIST],b['frames'][WRIST]))
                           for a,b in zip(result['samples'],result['samples'][1:]))}
    if capturing:
        game.call('runtime.capture.release')
    final=game.save(label+'-final')
    game.call('runtime.stop')
    return result,released,final


def exercise(args,world,prop,staged):
    saves=args.output/'saves'
    saves.mkdir()
    if args.gpu is not None:
        (args.output/'frames').mkdir()
    with closing(native.Session(args.output/'motion',world=world)) as owner:
        revision=configure(owner,prop,staged,args.gpu is not None)
        game=Run(owner,revision,saves,{})
        game.call('runtime.start',revision=revision)
        result,released,final=sequence(game,staged,'warm',observe(game,'ready'),args)
    with closing(native.Session(args.output/'cold',world=world)) as owner:
        game=Run(owner,revision,saves,{})
        restore_unmanaged(game,'interrupted-after',4,0)
        assert game.save('cold-interrupted')==game.bytes('interrupted-after')
        replay,released_again,final_again=sequence(game,staged,'cold',observe(game,'reach'),args)
        assert released_again==released and final_again==final
        assert replay['samples']==result['samples'][4:]
        result['exact_save_pairs']=4
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--windows-interop',action='store_true')
    parser.add_argument('--gpu',type=int)
    args=parser.parse_args()
    args.output.mkdir()
    native.ARGS,native.DEADLINE=args,time.monotonic()+220
    native.MAX_CALLS=380
    report=dict(passed=False)
    try:
        world,prop,staged=authored(args)
        report['staged']=staged
        report['motion']=exercise(args,world,prop,staged)
        report['passed']=True
    except BaseException as error:
        report['failure']=repr(error)
        raise
    finally:
        report.update(owners=native.REPORT['owners'],calls=len(native.REPORT['calls']),
            binary_sha256=hashlib.sha256(args.binary.read_bytes()).hexdigest())
        (args.output/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
