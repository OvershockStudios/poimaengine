#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify a supplied bilateral imported hand reference using native cooked and live poses."""

import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import uuid

from imported_character_contract import point

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'examples'/'hand-grip'))
sys.path.insert(0,str(ROOT/'tools'/'python'))
from measure_pose import angular_distance, measure_hands
from poima_client import WorldClient


def run(args):
    args.output.mkdir()
    world = args.output/'world.json'

    def native(path):
        value = str(path.resolve())
        if args.windows_interop:
            return subprocess.check_output(['wslpath','-w',value],text=True,timeout=10).strip()
        return value

    trace = []
    profile = json.loads(args.profile.read_text(encoding='utf-8'))
    with WorldClient.open(str(args.binary.resolve()),native(world)) as client:
        def rpc(method, params):
            result = client.call(method,params)
            trace.append(dict(method=method,params=params,result=result))
            return result

        def sample_nodes(asset, selection):
            rows, offset = {}, 0
            params = dict(asset=asset,time=selection['time'],loop=False,section='nodes',limit=64)
            if selection['clip'] is not None:
                params['clip'] = selection['clip']
            while offset is not None:
                page = rpc('asset.animation.sample',dict(params,offset=offset))
                rows.update((row['index'],row) for row in page['items'])
                offset = page['next_offset']
            return rows

        imported = rpc('asset.import',dict(source=native(args.source)))
        profile['asset'] = imported['asset']
        baseline = rpc('world.inspect',{})
        report = measure_hands(rpc,**profile)
        assert report['status']=='complete' and report['hands'].keys()=={'left','right'}
        assert report==measure_hands(rpc,**profile) and baseline==rpc('world.inspect',{})
        (args.output/'reference.json').write_text(json.dumps(report,indent=2)+'\n')
        for hand in report['hands'].values():
            observed = sample_nodes(imported['asset'],hand['reference'])
            matrix = observed[hand['wrist']['node']]['world']
            for chain in hand['digits'].values():
                for marker in chain:
                    expected = observed[marker['node']]['world'][12:15]
                    calibrated = point(matrix,marker['reference']['wrist_coordinates'])
                    assert math.dist(calibrated,expected)<1e-8

        partial = copy.deepcopy(profile)
        first = next(iter(partial['hands']['left']['digits'].values()))
        first[0] = 10_000_000
        last = next(iter(partial['hands']['right']['digits'].values()))
        other = next(node for chain in report['hands']['left']['digits'].values()
                     for node in chain)
        last[-1] = other['node']
        rejected = measure_hands(rpc,**partial)
        assert rejected['status']=='partial'
        missing = next(iter(rejected['hands']['left']['digits'].values()))
        assert missing[0]['status']=='missing'
        if len(missing)>1:
            assert 'span_from' not in missing[1]['reference']
        assert next(iter(rejected['hands']['right']['digits'].values()))[-1]['status']=='outside_wrist'
        assert baseline==rpc('world.inspect',{})
        (args.output/'partial.json').write_text(json.dumps(rejected,indent=2)+'\n')

        neutral = copy.deepcopy(profile)
        for hand in neutral['hands'].values():
            hand['reference'] = dict(time=0)
            hand.pop('comparison',None)
        rest = measure_hands(rpc,**neutral)
        hands = report['hands']
        clips, references = [], {}
        for side, hand in hands.items():
            references[side] = {row['node']:row['reference']['local']['rotation']
                                for digit in hand['digits'].values() for row in digit}
            clips.append(dict(name=f'Measured {side} reference',
                tracks=[dict(node=node,keys=[dict(time=0,rotation=rotation)])
                        for node,rotation in references[side].items()]))
        assert not references['left'].keys() & references['right'].keys()
        authored = rpc('asset.animation.author',dict(asset=imported['asset'],clips=clips))
        poses, ops, rigs = {}, [], {}
        for index,(side,clip) in enumerate(zip(hands,authored['clips'],strict=True),1):
            rig = rigs[side] = f'{index:032x}'
            ops.extend([dict(op='asset.instantiate',id=rig,asset=authored['asset'],name=side+' reference'),
                        dict(op='component.set',id=rig,type='AnimationRig',value=dict(
                             asset=authored['asset'],clip=clip['index'],time=0,speed=1,loop=False,playing=False))])
            rows = sample_nodes(authored['asset'],dict(clip=clip['index'],time=0))
            poses[side]=rows
            for node,rotation in references[side].items():
                assert angular_distance(rotation,rows[node]['rotation']) < .0001
            unmodified = 'right' if side=='left' else 'left'
            for chain in rest['hands'][unmodified]['digits'].values():
                for marker in chain:
                    node = rows[marker['node']]
                    assert all(node[field]==marker['reference']['local'][field] for field in
                               ('position','rotation','scale'))
        staged = rpc('world.transact',dict(request_id=uuid.uuid4().hex,base_revision=baseline['revision'],ops=ops))
        session=uuid.uuid4().hex
        rpc('runtime.start',dict(session_id=session,revision=staged['revision']))
        try:
            error = 0.
            for side,rig in rigs.items():
                for node in references[side]:
                    identity=hashlib.sha256(f'poima.instance.v1/{rig}/node/{node}'.encode()).hexdigest()[:32]
                    live=rpc('runtime.entity',dict(session_id=session,tick=0,id=identity))['world_matrix']
                    error=max(error,math.dist(point(live,(0,0,0)),point(poses[side][node]['world'],(0,0,0))))
            assert error<1e-6,error
        finally:
            rpc('runtime.stop',dict(session_id=session))
    (args.output/'native.json').write_text(json.dumps(trace,indent=2)+'\n')
    print(json.dumps(dict(joints={side:len(poses) for side,poses in references.items()},
                          native_calls=len(trace),live_position_error_m=error),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('binary','source','profile','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--windows-interop',action='store_true')
    run(parser.parse_args())
