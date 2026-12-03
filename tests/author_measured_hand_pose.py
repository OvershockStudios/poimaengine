#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify selective hand pose authoring and a cold native reopen on a supplied rig."""

import argparse
import copy
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'examples'/'hand-grip'))
sys.path.insert(0,str(ROOT/'tools'/'python'))
from author_measured_pose import stage_measured_pose
from measure_pose import angular_distance, measure_hands, read_pose
from poima_client import WorldClient
from author import inspect_section


def cooked(path):
    data = path.read_bytes()
    assert data[:8]==b'POIMAM04'
    metadata_bytes, binary_bytes = struct.unpack_from('<II',data,8)
    assert 16+metadata_bytes+binary_bytes==len(data)
    return json.loads(data[16:16+metadata_bytes]), data[16+metadata_bytes:]


def run(args):
    args.output.mkdir()
    world = args.output/'world.json'
    store = Path(str(world)+'.assets')
    trace = []
    binary = str(args.binary.resolve())

    def native(path):
        value = str(path.resolve())
        if args.windows_interop:
            return subprocess.check_output(['wslpath','-w',value],text=True,timeout=10).strip()
        return value

    def request(client,method,params):
        result = client.call(method,params)
        trace.append(dict(method=method,params=params,result=result))
        return result

    with WorldClient.open(binary,native(world)) as client:
        def rpc(method,params):
            return request(client,method,params)

        imported = rpc('asset.import',dict(source=native(args.source)))['asset']
        original_path = store/(imported+'.pmodel')
        original_digest = hashlib.sha256(original_path.read_bytes()).digest()
        original, payload = cooked(original_path)
        profile = json.loads(args.profile.read_text(encoding='utf-8'))
        review = measure_hands(rpc,asset=imported,**profile)
        assert review['status']=='complete' and review['hands'].keys()=={'left','right'}
        recipe = json.loads(args.recipe.read_text(encoding='utf-8'))
        recipe['asset'] = imported
        side = recipe['side']
        opposite = 'right' if side=='left' else 'left'

        wrong = copy.deepcopy(review)
        own_digit = next(iter(wrong['hands'][side]['digits'].values()))
        other_joint = next(iter(review['hands'][opposite]['digits'].values()))[0]
        own_digit[0]['selector'] = other_joint['node']
        bad = (('target',review,dict(recipe,asset='0'*64)),
               ('partial',dict(review,status='partial'),recipe),
               ('opposite',wrong,recipe))
        initial = rpc('world.inspect',{})
        files = set(store.iterdir())
        for label,sample,parameters in bad:
            before = len(trace)
            try:
                stage_measured_pose(rpc,sample,**parameters)
            except ValueError as error:
                trace.append(dict(rejected=label,message=str(error)))
            else:
                raise AssertionError(label+' unexpectedly authored a clip')
            assert all(row.get('method')!='asset.animation.author' for row in trace[before:])
            assert set(store.iterdir())==files and rpc('world.inspect',{})==initial

        staged = stage_measured_pose(rpc,review,**recipe)
        assert staged['asset'] != imported and rpc('world.inspect',{})==initial
        assert hashlib.sha256(original_path.read_bytes()).digest()==original_digest
        derived, derived_payload = cooked(store/(staged['asset']+'.pmodel'))
        original_image_offset = original['geometry_bytes']+original['animation_bytes']
        derived_image_offset = derived['geometry_bytes']+derived['animation_bytes']
        assert derived_image_offset > original_image_offset
        assert derived_payload[:original_image_offset]==payload[:original_image_offset]
        assert derived_payload[derived_image_offset:]==payload[original_image_offset:]
        changed_metadata = {'animations','animation_bytes','importer'}
        assert all(derived[key]==value for key,value in original.items() if key not in changed_metadata)
        assert derived['animations'][:-1]==original['animations']
        assert staged['clip']==len(original['animations'])
        selected = {row['node']:row for row in staged['selection']}
        for row in selected.values():
            original_pose = review['hands'][side]['digits'][row['digit']][row['segment']-1]
            source_rotation = original_pose[row['sample']]['local']['rotation']
            offset = abs(row.get('adjustment',{}).get('degrees',0.))
            assert abs(angular_distance(source_rotation,row['rotation'])-offset)<.0001
        clip = derived['animations'][-1]
        assert len(clip['channels'])==len(selected)
        assert {row['node'] for row in clip['channels']} == selected.keys()
        assert all(row['path']==1 and row['keys']==1 for row in clip['channels'])
        by_index = {row['index']:row for row in inspect_section(rpc,imported,'animations')}
        _, base = read_pose(rpc,imported,by_index,dict(time=0),{})
        rig = '00000000000000000000000000000001'
        operations = [
            dict(op='asset.instantiate',id=rig,asset=staged['asset'],name='Authored hand pose'),
            dict(op='component.set',id=rig,type='AnimationRig',value=dict(
                asset=staged['asset'],clip=staged['clip'],time=0,speed=1,loop=False,playing=False)),
        ]
        revision = rpc('world.transact',dict(request_id=uuid.uuid4().hex,
                       base_revision=initial['revision'],ops=operations))['revision']
        for name,value in (('review',review),('recipe',recipe),('staged',staged)):
            (args.output/(name+'.json')).write_text(json.dumps(value,indent=2)+'\n')

    with WorldClient.open(binary,native(world)) as fresh:
        def rpc(method,params):
            return request(fresh,method,params)

        clips = {row['index']:row for row in inspect_section(rpc,staged['asset'],'animations')}
        _, pose = read_pose(rpc,staged['asset'],clips,dict(clip=staged['clip'],time=0),{})
        for node,row in pose.items():
            expected = selected[node]['rotation'] if node in selected else base[node]['rotation']
            assert angular_distance(expected,row['rotation'])<.0001
            assert row['position']==base[node]['position'] and row['scale']==base[node]['scale']
        unchanged = [joint['node'] for chain in review['hands'][opposite]['digits'].values() for joint in chain]
        assert all(pose[node]['world']==base[node]['world'] for node in unchanged)
        session = uuid.uuid4().hex
        rpc('runtime.start',dict(session_id=session,revision=revision))
        try:
            for node in [*selected,*unchanged]:
                identity = hashlib.sha256(f'poima.instance.v1/{rig}/node/{node}'.encode()).hexdigest()[:32]
                actual = rpc('runtime.entity',dict(session_id=session,tick=0,id=identity))['world_matrix']
                assert actual==pose[node]['world'],node
        finally:
            rpc('runtime.stop',dict(session_id=session))

    (args.output/'native.json').write_text(json.dumps(trace,indent=2)+'\n')
    print(json.dumps(dict(native_records=len(trace),selected_joints=len(selected),
                          unchanged_opposite_joints=len(unchanged),retained_clips=len(original['animations'])),indent=2))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('binary','source','profile','recipe','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--windows-interop',action='store_true')
    run(parser.parse_args())
