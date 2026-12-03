#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise two standalone planar grip recipes on real imported cooked assets."""

import argparse
from contextlib import closing
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from authored_rotation_clips import around
from hand_contact_fit import CAMERA,DRAW,HOLDOUT,ITEM,LIMIT,ORIGINAL,RIG,STRETCHED,WRIST,hand,handle,probes,targets,xrot
from item_attachment_gameplay import Run
from runtime_pose_frames import id_request,transform
import world_physical_contract as native

TOOL=Path(__file__).resolve().parents[1]/'examples'/'hand-grip'/'fit_planar.py'


def assets(path):
    return {file.name:hashlib.sha256(file.read_bytes()).hexdigest() for file in path.glob('*.pmodel')}


def cli(args,case,recipe,world,label):
    profile=case/f'{label}.json'
    profile.write_text(json.dumps(recipe,indent=2)+'\n')
    command=[sys.executable,str(TOOL),'--binary',str(args.binary.resolve()),'--world',str(world),
        '--recipe',str(profile),'--trace-directory',str(case/f'{label}-wire')]
    if args.windows_interop:
        command.append('--windows-interop')
    result=subprocess.run(command,capture_output=True,text=True,timeout=90)
    (case/f'{label}.stdout.json').write_text(result.stdout)
    (case/f'{label}.stderr').write_text(result.stderr)
    return result


def configure(session, staged, prop):
    camera=dict(op='entity.create',id=CAMERA,name='Camera reference')
    ops=[camera,native.component(CAMERA,'Transform',transform()),
        native.component(CAMERA,'Camera',dict(vertical_fov=50,near=.01,far=8)),
        dict(op='asset.instantiate',id=RIG,asset=staged['asset'],name='Imported skinned digits',parent=CAMERA),
        native.component(RIG,'Transform',transform((.05,-.1,-.6))),
        native.component(RIG,'AnimationRig',dict(asset=staged['asset'],clip=0,time=0,
            speed=1,playing=True,loop=False,layers=[staged['layer']])),
        dict(op='entity.create',id=ITEM,name='Imported planar grip surface'),
        native.component(ITEM,'Transform',transform()),
        native.component(ITEM,'StaticMesh',dict(asset=prop,primitive=0,visible=True))]
    return native.transact(session,ops,0)['revision']


def playback(session,revision,staged):
    game=Run(session,revision,None,{},configure_saves=False)
    game.call('runtime.start',revision=revision)
    mount=staged['prop']['item_to_wrist']
    bound=game.call('runtime.attachment.apply',request_id=id_request(),expected_tick=0,
        expected_structure_revision=0,commands=[dict(entity=ITEM,anchor=WRIST,mode='snap',
            offset=dict(mount,scale=[1,1,1]))])
    game.structure=bound['structure_revision']
    layer=staged['layer']
    animation={key:layer[key] for key in ('clip','time','speed','loop','playing')}
    animation.update(entity=RIG,layer=layer['slot'],weight=1,weight_blend_ticks=4)
    receipt=game.call('runtime.step',request_id=id_request(),expected_tick=0,
        expected_structure_revision=game.structure,ticks=4,animations=[animation])
    game.tick=receipt['tick']
    observed=game.call('runtime.surface.measure',tick=game.tick,structure_revision=game.structure,
        pairs=probes(HOLDOUT))['pairs']
    predicted=[gap for digit in staged['fit'] for gap in digit['check_signed_gaps_m']]
    assert len(observed)==len(predicted)==8
    for pad,expected in zip(observed,predicted,strict=True):
        assert pad['source']['entity']==DRAW
        assert pad['normal_alignment']<=-LIMIT and pad['distance_m']<=.003
        assert abs(pad['normal_offset_m']-expected)<2e-7, (pad,expected)
    game.call('runtime.stop')
    return observed


def exercise(args,label,lengths,offsets,tilts,mount_angle,mount_yz):
    case=args.output/label
    case.mkdir()
    with closing(native.Session(case/'import')) as session:
        source=session.directory/'digit-rig.glb'
        prop_source=session.directory/'handle.glb'
        hand(source,lengths)
        local_patches=[]
        for (y,z),normal,angle in targets(offsets,tilts):
            yz=xrot((y-mount_yz[0],z-mount_yz[1]),-mount_angle)
            local_patches.append((yz,xrot(normal,-mount_angle),angle-mount_angle))
        handle(prop_source,local_patches)
        asset=session.rpc('asset.import',dict(source=native.native(source)))['asset']
        prop=session.rpc('asset.import',dict(source=native.native(prop_source)))['asset']
    world=session.world
    before_world=world.read_bytes() if world.exists() else None
    package=world.with_suffix('.json.assets')
    before=assets(package)
    recipe=dict(asset=asset,wrist=0,hand_mesh=dict(node=9,primitive=0),compatible_clips=[0],
        prop=dict(asset=prop,node=0,primitive=0,item_to_wrist=dict(
            position=[0,*mount_yz],rotation=around([1,0,0],mount_angle))),name=f'Fit {label}',
        digits=[dict(proximal=1+2*i,distal=2+2*i,axis_wrist=[1,0,0],proximal_limits_deg=[5,70],
            distal_limits_deg=[5,95],preferred_proximal_deg=20,pad_triangle=i,
            target_triangles=[2*i,2*i+1]) for i in range(4)])
    for kind,mutate,message in (
        ('wrong-pad',lambda r:r['digits'][0].update(pad_triangle=1),'rigidly weighted'),
        ('reversed-face',lambda r:r['digits'][0].update(target_triangles=[0,8]),'consistent winding'),
        ('infeasible',lambda r:r['prop']['item_to_wrist']['position'].__setitem__(1,.3),'No bounded hinge pose'),
        ('disconnected-chain',lambda r:r['digits'][0].update(distal=4),'distinct direct'),
    ):
        malformed=copy.deepcopy(recipe)
        mutate(malformed)
        result=cli(args,case,malformed,world,kind)
        assert result.returncode==1 and message in result.stderr and not result.stdout, result.stderr
        trace=(case/f'{kind}-wire'/'stdin.ndjson').read_text()
        assert 'asset.animation.author' not in trace and assets(package)==before
        assert (world.read_bytes() if world.exists() else None)==before_world
    first=cli(args,case,recipe,world,'accepted')
    assert first.returncode==0,first.stderr
    staged=json.loads(first.stdout)
    assert staged['base_asset']==asset and len(staged['fit'])==4 and len(staged['joints'])==8
    assert set(assets(package))-set(before)=={staged['asset']+'.pmodel'}
    second=cli(args,case,recipe,world,'repeat')
    assert second.returncode==0 and json.loads(second.stdout)==staged,second.stderr
    assert (world.read_bytes() if world.exists() else None)==before_world
    with closing(native.Session(case/'play',world=world)) as session:
        revision=configure(session,staged,prop)
        observed=playback(session,revision,staged)
    return dict(label=label,asset=asset,prop=prop,staged=staged,native_pads=observed,rejected_recipes=4)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--windows-interop',action='store_true')
    args=parser.parse_args()
    args.output.mkdir()
    native.ARGS=args
    native.DEADLINE=time.monotonic()+240
    result=dict(passed=False,takes=[],binary_sha256=hashlib.sha256(args.binary.read_bytes()).hexdigest())
    try:
        result['takes'].append(exercise(args,'longer-digits',STRETCHED,(0,0,0,0),(0,0,0,0),0,(0,0)))
        result['takes'].append(exercise(args,'tilted-handle',ORIGINAL,(.008,-.006,.010,-.008),
            (28,0,28,0),11,(.018,-.014)))
        result['passed']=True
    except BaseException as error:
        result['failure']=repr(error)
        raise
    finally:
        result.update(native_owners=native.REPORT['owners'],native_calls=len(native.REPORT['calls']))
        (args.output/'report.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
