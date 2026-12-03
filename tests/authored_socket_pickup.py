#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify an authored carry clip with guarded pickup, lowering and cold continuation."""

import argparse
from contextlib import closing
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

from animated_grip_handoff import ROOT, authored
from hand_contact_fit import CAMERA, HOLDOUT, ITEM, RIG, WRIST, probes
from item_attachment_gameplay import Run
from item_attachment_pickup import restore_unmanaged
from runtime_attachment import close_matrix
from runtime_pose_frames import id_request, qz, transform, uid
import world_physical_contract as native

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR/'examples'/'hand-grip'))
from authored_pickup import Pickup, run

REST = uid(211)
CONTACT, LIFT = 12, 24
ROOT_OFFSET = [0,-.18,-.60]


def configure(owner, prop, fitted, arm_track=None, *, contact_tick=CONTACT, lift_tick=LIFT):
    if arm_track is None:
        arm_track = dict(node=ROOT, keys=[
            dict(time=tick/60, rotation=qz(angle))
            for tick, angle in ((0,0),(contact_tick,21),(lift_tick,-4))
        ])
    action = owner.rpc('asset.animation.author', dict(asset=fitted['asset'], clips=[
        dict(name='Reach then lift', tracks=[arm_track])]))
    clip = action['clips'][0]['index']
    wrist = owner.rpc('asset.animation.sample', dict(asset=action['asset'], clip=clip, time=contact_tick/60))['items'][0]
    position = [a+b for a,b in zip(ROOT_OFFSET,wrist['world'][12:15],strict=True)]
    ops = [
        dict(op='entity.create',id=CAMERA,name='Static review camera'),
        native.component(CAMERA,'Transform',transform()),
        native.component(CAMERA,'Camera',dict(vertical_fov=56,near=.01,far=8)),
        dict(op='asset.instantiate',id=RIG,asset=action['asset'],name='Authored arm and socket',parent=CAMERA),
        native.component(RIG,'Transform',transform(ROOT_OFFSET)),
        native.component(RIG,'AnimationRig',dict(asset=action['asset'],clip=clip,time=0,speed=1,
             playing=False,loop=False,layers=[fitted['opening']['layer']])),
        dict(op='entity.create',id=REST,name='Resting socket'),
        native.component(REST,'Transform',transform(position,qz(21))),
        dict(op='entity.create',id=ITEM,name='Full-size handle',parent=REST),
        native.component(ITEM,'Transform',transform()),
        native.component(ITEM,'StaticMesh',dict(asset=prop,primitive=0,visible=True)),
    ]
    surface = [dict(probe,distance_limit_m=.003,minimum_normal_offset_m=-.001,
                    maximum_normal_alignment=-.9063) for probe in probes(HOLDOUT)]
    frame = dict(position_limit_m=.0001,rotation_limit_deg=.02)
    recipe = dict(rig=RIG,socket=WRIST,item=ITEM,rest=REST,clip=clip,
                  opening=dict(slot=fitted['opening']['layer']['slot'],clip=fitted['opening']['clip'],
                               seconds=fitted['opening']['seconds']),
                  pickup_contact=dict(frame,surface=surface),place_contact=frame,
                  sequence=[*seeks(range(1,6),lambda _:1), *seeks(range(4,-1,-1),lambda _:1),
                    *seeks(range(1,contact_tick+1),lambda t:1-t/contact_tick),dict(command='pick'),
                    *seeks(range(contact_tick+1,lift_tick+1),lambda _:0),
                    *seeks(range(lift_tick-1,contact_tick-1,-1),lambda _:0),dict(command='place'),
                    *seeks(range(contact_tick-1,-1,-1),lambda t:1-t/contact_tick)])
    return native.transact(owner,ops,0)['revision'],recipe


def seeks(ticks, openness):
    return [dict(command='seek', action_tick=tick, open_amount=openness(tick)) for tick in ticks]


def step_events(game, recipe, events, placed):
    pickup = Pickup(game.owner.rpc,game.id,recipe)
    out=[]
    for event in events:
        before = game.matrix(ITEM)
        row = run(pickup,[event])[0]
        view = row['observation']
        game.tick,game.structure = view['tick'],view['structure_revision']
        after = game.matrix(ITEM)
        if event['command'] in ('pick','place'):
            assert row['receipt']['tick']==game.tick
            close_matrix(after,before)
            anchor = WRIST if event['command']=='pick' else REST
            assert game.bindings()[0]['anchor']==anchor
        if event['command']=='place':
            close_matrix(after,placed)
        assert all(abs(math.hypot(*after[i:i+3])-1) < 1e-9 for i in (0,4,8))
        if game.structure==1:
            hand = game.matrix(WRIST)
            close_matrix(after,hand)
            gaps = game.call('runtime.surface.measure',tick=game.tick,structure_revision=game.structure,
                             pairs=probes(HOLDOUT))['pairs']
            assert all(row['distance_m'] < .003 and row['normal_alignment'] < -.9063 for row in gaps)
        out.append(dict(event=event,tick=game.tick,structure=game.structure,item=after,arm=game.entity(RIG)['animation']))
    return out



def proof(args):
    world,prop,fitted=authored(args)
    saves=args.output/'saves'
    saves.mkdir()
    with closing(native.Session(args.output/'warm',world=world)) as owner:
        revision,recipe=configure(owner,prop,fitted)
        (args.output/'recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
        game=Run(owner,revision,saves,{})
        game.call('runtime.start',revision=revision)
        placed=game.matrix(ITEM)
        initial=game.save('before-premature')
        rejected=game.call('runtime.attachment.apply',-32040,request_id=id_request(),
                  expected_tick=0,expected_structure_revision=0,commands=[dict(entity=ITEM,
                      anchor=WRIST,mode='keep_world',contact=recipe['pickup_contact'])])
        assert game.save('after-premature')==initial
        events=recipe['sequence']
        pre=step_events(game,recipe,events[:5],placed)
        mid=game.save('interrupted')
        assert game.structure==0 and all(row['item']==placed for row in pre)
        pick_index=next(i for i,event in enumerate(events) if event['command']=='pick')
        middle=step_events(game,recipe,events[5:pick_index+4],placed)
        assert all(row['item']==placed and row['structure']==0 for row in middle[:pick_index-5])
        assert middle[4]['arm']['time']==0
        fingers = middle[4]['arm']['layers'][0]['playback']
        assert fingers['time'] == fitted['opening']['seconds']
        assert math.dist(game.matrix(ITEM)[12:15],placed[12:15])>.01
        held=game.save('held')
        remain=events[pick_index+4:]
        end=step_events(game,recipe,remain,placed)
        lifted = next(row['item'] for row in end if row['event'].get('action_tick') == LIFT)
        assert lifted[13] - placed[13] > .012
        final=game.save('final')
        game.call('runtime.stop')
    for label,expected,tick,structure,upcoming,comparison in (
        ('interrupted',mid,5,0,events[5:],middle+end),
        ('held',held,middle[-1]['tick'],1,remain,end),
    ):
        with closing(native.Session(args.output/('cold-'+label),world=world)) as owner:
            game=Run(owner,revision,saves,{})
            restore_unmanaged(game,label,tick,structure)
            assert game.save('resumed-'+label)==expected
            assert step_events(game,recipe,upcoming,placed)==comparison
            assert game.save('final-'+label)==final
            game.call('runtime.stop')
    return dict(sequence=pre+middle+end,premature=rejected,world=native.native(world),
                save_comparisons=5,owners=native.REPORT['owners'],rpc_count=len(native.REPORT['calls']))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--windows-interop',action='store_true')
    args=parser.parse_args()
    args.output.mkdir()
    native.ARGS,native.DEADLINE,native.MAX_CALLS=args,time.monotonic()+180,10000
    result=proof(args)
    cli=[sys.executable,str(ROOT_DIR/'examples'/'hand-grip'/'authored_pickup.py'),'--binary',str(args.binary),
         '--world',result['world'],'--recipe',str(args.output/'recipe.json'),'--trace',str(args.output/'cli-wire')]
    env=dict(os.environ,PYTHONPATH=str(ROOT_DIR/'tools'/'python'))
    normal=subprocess.run(cli,env=env,capture_output=True,text=True,timeout=90)
    (args.output/'cli-result.json').write_text(normal.stdout)
    (args.output/'cli-stderr.log').write_text(normal.stderr)
    assert normal.returncode==0,normal.stderr
    entries=json.loads(normal.stdout)
    assert [row['event'] for row in entries]==[row['event'] for row in result['sequence']]
    for entry, witness in zip(entries,result['sequence'],strict=True):
        view=entry['observation']
        item=next(row['state'] for row in view['entities'] if row['id']==ITEM)
        assert view['tick']==witness['tick'] and view['structure_revision']==witness['structure']
        assert item['world_matrix']==witness['item']
    assert entries[-1]['observation']['structure_revision']==2
    (args.output/'report.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    main()
