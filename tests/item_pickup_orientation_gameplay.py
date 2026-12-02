#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Release, curl and pick up an oriented handle through compiled gameplay input."""
import argparse
import json
import math
from pathlib import Path
import time

from item_attachment_gameplay import Run, sha
from item_attachment_pickup import ACTOR, BOX, FLOOR, ITEM, START, FEATURES as PICKUP_FEATURES, configure
from item_attachment_recovery_gameplay import hold, outcomes
from item_attachment_release import payload
from item_attachment_surface_gameplay import check_previous, configuration, load, parameters
from runtime_pose_frames import id_request, transform, uid
from runtime_surface_measure import probe, SKIN, TARGET
import world_physical_contract as native

GAME = 'Poima.Tests.PickupOrientationGame'
FEATURE = 'item_attachment_pickup_orientation_v1'
HOLDER = uid(144)
FEATURES = PICKUP_FEATURES | {FEATURE}
VALUES = dict(Item=ITEM, Holder=HOLDER, Pad=SKIN, Handle=TARGET, Rig=native.RIG,
              Actor=ACTOR, ReleaseTemplate=str(int(BOX,16)))


def author(owner, *, clear_edge=False):
    revision=configure(owner,pad_approach=True,clear_edge=clear_edge)
    scale=(.02,)*3
    ops=[
        dict(op='entity.create',id=HOLDER,name='Receiving hand'),
        native.component(HOLDER,'Transform',transform()),
        native.component(native.RIG,'Transform',transform(scale=scale)),
        native.component(TARGET,'Transform',transform(rotation=(0,1,0,0),scale=scale)),
        native.component(FLOOR,'Transform',transform((0,-.43,0))),
    ]
    return native.transact(owner,ops,revision)['revision']


def press(game, action, *, changed=0):
    result=game.call('runtime.step',request_id=id_request(),expected_tick=game.tick,
        expected_structure_revision=game.structure,ticks=1,inputs=[dict(entity=ACTOR,
            actions=[dict(name=action,held=False,pressed=True,released=True)])])
    game.tick+=1
    game.structure+=changed
    status=game.owner.rpc('runtime.status')
    assert result['tick']==game.tick and status['structure_revision']==game.structure, (result,status)


def measure(game):
    pair=probe(triangle=3,weights=(.3,.6,.1),distance_limit_m=.007)
    pair['target']['triangles']=[2,3]
    return game.call('runtime.surface.measure',tick=game.tick,
        structure_revision=game.structure,pairs=[pair])['pairs'][0]


def continue_pickup(game, miss, body, reload_witness, prefix):
    assert outcomes(game)==[miss]
    press(game,'curl')
    state=game.game()['values']
    assert state['ReloadWitness']==reload_witness and state['ObservedOrientationMisses']==1
    assert state['LastTransfer']==3 and state['FailedLimit']==1
    assert state['Measured']==miss['orientation']['value'] and state['Limit']==-.001
    game.step(119)
    front=measure(game)
    assert front['within_distance_limit'] and front['normal_offset_m']>.004
    assert front['normal_alignment']<-.95
    press(game,'pickup',changed=1)
    assert outcomes(game)==[dict(entity=ITEM,anchor=HOLDER,status='transferred')]
    assert game.bindings()[0]['anchor']==HOLDER and 'released' not in game.bindings()[0]
    game.call('runtime.entity',error=-32004,id=body,tick=game.tick,structure_revision=game.structure)
    game.step()
    assert game.game()['values']['LastTransfer']==1
    return game.save(prefix+'-continued'),front


def run(args):
    args.output=args.output.resolve()
    args.output.mkdir()
    native.ARGS,native.DEADLINE=args,time.monotonic()+230
    config=configuration(args,GAME,FEATURES)
    report=dict(passed=False,engine_sha256=sha(args.binary),
                backend='native_aot' if args.descriptor else 'coreclr')
    saves=args.output/'saves'
    saves.mkdir()
    owner=native.Session(args.output/'warm')
    try:
        revision=author(owner)
        world=owner.world
        source=world.read_bytes()
        game=Run(owner,revision,saves,config,bool(args.descriptor))
        load(game,VALUES)
        if args.descriptor:
            module=game.game()
            assert module['backend']=='native_aot'
            assert module['native_diagnostics']==dict(dynamic_code_supported=False,dynamic_code_compiled=False)
            libraries=[row for row in json.loads(args.descriptor.read_bytes())['files'] if row['role']=='library']
            assert len(libraries)==1 and module['assembly_sha256']==libraries[0]['sha256']
            report['native_module_sha256']=module['assembly_sha256']
        hold(game,ITEM,START)
        press(game,'drop',changed=1)
        body=game.bindings()[0]['anchor']
        assert outcomes(game)==[dict(entity=ITEM,anchor=body,status='released')]
        game.step(20)
        behind=measure(game)
        assert behind['within_distance_limit'] and behind['normal_offset_m']<-.004,behind
        assert behind['normal_alignment']<-.95
        press(game,'pickup')
        miss,=outcomes(game)
        assert miss['status']=='surface_miss' and miss['anchor']==HOLDER
        assert miss['distance_m']<=miss['distance_limit_m']
        assert miss['orientation']['failed_limit']=='minimum_normal_offset_m'
        assert math.isclose(miss['orientation']['value'],behind['normal_offset_m'],abs_tol=.0002)
        assert game.bindings()[0]['anchor']==body and game.bindings()[0]['released']
        reload_witness=1
        if args.reload_assembly:
            before=game.game()['values']
            config=dict(config,assembly=native.native(args.reload_assembly))
            receipt=game.call('runtime.gameplay.load',request_id=id_request(),expected_tick=game.tick,
                expected_structure_revision=game.structure,expected_revision=game.game_revision,**config)
            game.game_revision=receipt['revision']
            assert game.game()['values']==before and outcomes(game)==[miss]
            reload_witness=2
        tick,structure,game_revision=game.tick,game.structure,game.game_revision
        checkpoint=game.save('orientation')
        assert payload(checkpoint)['attachment_outcomes']==dict(version=6,tick=tick,outcomes=[miss])
        expected,front=continue_pickup(game,miss,body,reload_witness,'warm')
        owner.close()

        owner=native.Session(args.output/'cold',world=world)
        game=Run(owner,revision,saves,config,bool(args.descriptor))
        game.restore('orientation',tick,structure,game_revision)
        assert game.save('cold-restored')==checkpoint
        assert continue_pickup(game,miss,body,reload_witness,'cold')==(expected,front)
        assert world.read_bytes()==source
        owner.close()
        previous=check_previous(args,args.output,config,world,revision,VALUES,FEATURE) if args.previous_binary else None
        report.update(passed=True,behind=behind,front=front,miss=miss,previous=previous,
                      exact_archives=2,retired_body=body,reloaded=args.reload_assembly is not None)
    except BaseException as error:
        report['failure']=repr(error)
        raise
    finally:
        owner.close()
        report.update(rpc_count=len(native.REPORT['calls']),owners=native.REPORT['owners'])
        (args.output/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(f'Verified compiled oriented pickup in {report["rpc_count"]} native calls.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parameters(parser)
    parser.add_argument('--previous-binary',type=Path)
    parser.add_argument('--reload-assembly',type=Path,help='Compatible CoreCLR revision compiled with PickupReload=true.')
    args=parser.parse_args()
    if args.descriptor and args.reload_assembly:
        parser.error('--reload-assembly requires CoreCLR')
    run(args)
