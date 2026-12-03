#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Prove an explicit two-joint shared pad recipe through the stock native CLI."""

import argparse
from contextlib import closing
import copy
import hashlib
import json
import math
import shutil
from pathlib import Path
import struct
import time

from authored_rotation_clips import around
from gltf_fixture import glb
from hand_contact_fit import CAMERA, DONOR_ANGLES, HOLDOUT, ITEM, LIMIT, RIG, STRETCHED, WRIST, hand, handle, probes
from hand_grip_planar_cli import assets, cli, configure
from item_attachment_gameplay import Run
from runtime_pose_frames import id_request, transform
import world_physical_contract as native

WITNESS_ANGLES = ((29.23, 62.81), (17.91, 69.17), (33.14, 58.91), (19.27, 71.84))
INDEPENDENT = ((.12,.70,.18),(.15,.45,.40))


def shared_hand(path, *, bad_bind=False, third_node=False):
    """Substitute two independently varying weights into the original rig."""
    hand(path, STRETCHED)
    payload=path.read_bytes()
    size=struct.unpack_from('<I',payload,12)[0]
    doc=json.loads(payload[20:20+size])
    blob=bytearray(payload[28+size:])
    attrs=doc['meshes'][0]['primitives'][0]['attributes']

    def offset(accessor):
        item=doc['accessors'][accessor]
        return doc['bufferViews'][item['bufferView']].get('byteOffset',0)+item.get('byteOffset',0)

    joints,weights=(offset(attrs[key]) for key in ('JOINTS_0','WEIGHTS_0'))
    for i in range(12):
        proximal=2*(i//3)
        left=(.65,.65,.20)[i%3]
        struct.pack_into('<4B',blob,joints+4*i,2 if third_node and i==0 else proximal,proximal+1,0,0)
        struct.pack_into('<4f',blob,weights+16*i,left,1-left,0,0)
    if bad_bind:
        bind=offset(doc['skins'][0]['inverseBindMatrices'])
        struct.pack_into('<f',blob,bind+64+14*4,.003)
    path.write_bytes(glb(doc,blob))


def append_pose(session,asset,name,angles):
    data=session.rpc('asset.animation.author',dict(asset=asset,clips=[dict(name=name,tracks=[
        dict(node=i+1,keys=[dict(time=0,rotation=around([1,0,0],angle))])
        for i,angle in enumerate(a for pair in angles for a in pair)])]))
    return dict(asset=data['asset'],layer=dict(slot=1,mode='override',clip=data['clips'][0]['index'],
        time=0,speed=1,loop=False,playing=False,weight=0,mask=[dict(node=i,weight=1) for i in range(1,9)]))


def fixture(session):
    def import_hand(name,**changes):
        source=session.directory/f'{name}.glb'
        shared_hand(source,**changes)
        return session.rpc('asset.import',dict(source=native.native(source)))['asset']

    asset=import_hand('shared-pad')
    bad_bind=import_hand('inconsistent-bind',bad_bind=True)
    third=import_hand('outside-chain',third_node=True)
    witness=append_pose(session,asset,'Independent fixture calibration',WITNESS_ANGLES)
    vertices=session.rpc('asset.animation.sample',dict(asset=witness['asset'],time=0,
        clip=witness['layer']['clip'],section='vertices',node=9,primitive=0,limit=12))['items']
    patches=[]
    for i in range(4):
        left,right,far=(v['world_position'] for v in vertices[i*3:i*3+3])
        # The calibrated witness plane is constructed independently from
        # native-skinned points, without using the fitter's FK or weights.
        tangent=[far[k]-(left[k]+right[k])/2 for k in (1,2)]
        direction=math.hypot(*tangent)
        normal=(tangent[1]/direction,-tangent[0]/direction)
        raw=[(left[k]+right[k]+far[k])/3 for k in (1,2)]
        origin=tuple(a-.0004*n for a,n in zip(raw,normal,strict=True))
        patches.append((origin,normal,math.degrees(math.atan2(tangent[1],tangent[0]))))
    prop=session.directory/'calibrated-handle.glb'
    handle(prop,patches)
    prop_asset=session.rpc('asset.import',dict(source=native.native(prop)))['asset']
    baseline=append_pose(session,asset,'Uncorrected donor orientations',DONOR_ANGLES)
    return asset,prop_asset,baseline,bad_bind,third


def observe(session,revision,staged):
    game=Run(session,revision,None,{},configure_saves=False)
    game.call('runtime.start',revision=revision)
    bound=game.call('runtime.attachment.apply',request_id=id_request(),expected_tick=0,
        expected_structure_revision=0,commands=[dict(entity=ITEM,anchor=WRIST,mode='snap',offset=transform())])
    game.structure=bound['structure_revision']
    layer=staged['layer']
    animation={key:layer[key] for key in ('clip','time','speed','loop','playing')}
    animation.update(entity=RIG,layer=layer['slot'],weight=1,weight_blend_ticks=4)
    samples=[]
    for tick in range(5):
        if tick:
            game.tick=game.call('runtime.step',request_id=id_request(),expected_tick=game.tick,
                expected_structure_revision=game.structure,ticks=1,animations=[animation] if tick==1 else [])['tick']
        guard=dict(tick=game.tick,structure_revision=game.structure)
        pads=game.call('runtime.surface.measure',**guard,pairs=probes(HOLDOUT)+probes(INDEPENDENT))['pairs']
        frames=[row['state']['world_matrix'] for row in
            game.call('runtime.observe',**guard,ids=[CAMERA,WRIST,ITEM],entity_fields=['world_matrix'])['entities']]
        samples.append(dict(tick=tick,pads=pads[:8],unseen=pads[8:],frames=frames))
    game.call('runtime.stop')
    return samples


def match(row):
    return row['distance_m']<=.003 and row['normal_offset_m']>=-.001 and row['normal_alignment']<=-LIMIT


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--windows-interop',action='store_true')
    args=parser.parse_args()
    args.output.mkdir()
    native.ARGS,native.DEADLINE=args,time.monotonic()+210
    report=dict(passed=False)
    try:
        with closing(native.Session(args.output/'import')) as session:
            asset,prop,baseline,bad_bind,third=fixture(session)
        world=session.world
        package=world.with_suffix('.json.assets')
        authored=world.read_bytes() if world.exists() else None
        store=assets(package)
        recipe=dict(asset=asset,wrist=0,hand_mesh=dict(node=9,primitive=0),compatible_clips=[0],
            prop=dict(asset=prop,node=0,primitive=0,item_to_wrist=dict(position=[0,0,0],rotation=[0,0,0,1])),
            pad_skinning='proximal-distal',name='Fitted shared pad',
            digits=[dict(proximal=1+2*i,distal=2+2*i,axis_wrist=[1,0,0],proximal_limits_deg=[5,70],
                distal_limits_deg=[5,95],preferred_proximal_deg=20,pad_triangle=i,
                target_triangles=[2*i,2*i+1]) for i in range(4)])
        for label, override, message in (
            ('implicit-distal',{'pad_skinning':'distal'},'rigidly weighted'),
            ('different-bind',{'asset':bad_bind},'common bind frame'),
            ('third-influence',{'asset':third},'only the two declared hinge nodes'),
            ('bad-mode',{'pad_skinning':'full-hand'},'must be distal or proximal-distal'),
            ('unreachable',{'prop':dict(recipe['prop'],item_to_wrist=dict(position=[0,.3,0],rotation=[0,0,0,1]))},
                'No bounded shared-weight pose'),
        ):
            altered=copy.deepcopy(recipe)|override
            if label=='implicit-distal':
                del altered['pad_skinning']
            result=cli(args,args.output,altered,world,label)
            assert result.returncode==1 and message in result.stderr and not result.stdout,result.stderr
            wire=(args.output/f'{label}-wire'/'stdin.ndjson').read_text()
            assert 'asset.animation.author' not in wire and assets(package)==store
            assert (world.read_bytes() if world.exists() else None)==authored
        result=cli(args,args.output,recipe,world,'accepted')
        assert result.returncode==0,result.stderr
        staged=json.loads(result.stdout)
        assert staged['pad_skinning']=='proximal-distal'
        assert set(assets(package))-set(store)=={staged['asset']+'.pmodel'}
        again=cli(args,args.output,recipe,world,'repeat')
        assert again.returncode==0 and json.loads(again.stdout)==staged,again.stderr
        assert (world.read_bytes() if world.exists() else None)==authored
        # Use two same-tick native playback controls with the same authored
        # IDs and transforms. Change only the hand package carrying the pose.
        for key,take in [('baseline',baseline),('corrected',staged)]:
            fresh=args.output/f'{key}.json'
            shutil.copytree(package,fresh.with_suffix('.json.assets'))
            with closing(native.Session(args.output/key,world=fresh)) as session:
                revision=configure(session,take,prop)
                report[key]=observe(session,revision,take)
        assert [sample['frames'] for sample in report['baseline']]==[sample['frames'] for sample in report['corrected']]
        assert all(pad['normal_offset_m']>=-.001 for sample in report['corrected'] for pad in sample['pads'])
        before=report['baseline'][-1]['pads']
        after=report['corrected'][-1]['pads']
        assert sum(map(match,before))<=4 and all(map(match,after))
        assert sum(map(match,report['baseline'][-1]['unseen']))<=4 and all(map(match,report['corrected'][-1]['unseen']))
        predicted=[gap for digit in staged['fit'] for gap in digit['check_signed_gaps_m']]
        expected_angles=[digit['normal_error_degrees'] for digit in staged['fit'] for _ in HOLDOUT]
        for row,expected,angle in zip(after,predicted,expected_angles,strict=True):
            actual_angle=math.degrees(math.acos(max(-1,min(1,-row['normal_alignment']))))
            assert abs(row['normal_offset_m']-expected)<2e-7
            assert abs(actual_angle-angle)<.001
        report.update(passed=True,staged=staged)
    except BaseException as error:
        report['error']=repr(error)
        raise
    finally:
        report.update(owners=native.REPORT['owners'],calls=len(native.REPORT['calls']),
            binary_sha256=hashlib.sha256(args.binary.read_bytes()).hexdigest())
        (args.output/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
