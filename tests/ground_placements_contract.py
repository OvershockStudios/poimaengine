#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise guarded grounding, replay and rollback with a stock native CLI."""

import argparse
from copy import deepcopy
import json
import math
from pathlib import Path
import subprocess
import sys

from placement_audit_contract import ROOT, WorldClient, box, new_id, sample, target, uid

sys.path.insert(0,str(ROOT/'tools'))
from ground_placements import request_ids, transaction, candidates
from placement_audit import RpcError


def native(path, windows):
    if windows:
        return subprocess.check_output(['wslpath','-w',str(path)],text=True).strip()
    return str(path)


def component(index, kind, value):
    return dict(op='component.set',id=uid(index),type=kind,value=value)


def visual(index):
    return component(index,'MeshRenderer',dict(primitive='box',albedo=[.45,.4,.37],visible=True))


def prop(index, title, position, half=(.5,.25,.5)):
    return [*box(index,title,position,half),visual(index)]


def pose(index, title, parent=None, position=(0,0,0), scale=(1,1,1), rotation=(0,0,0,1)):
    return [dict(op='entity.create',id=uid(index),name=title,parent=None if parent is None else uid(parent)),
            component(index,'Transform',dict(position=position,scale=scale,rotation=rotation))]


def fixture(binary, world, root):
    theta = .48
    operations = [
        *box(1,'Terrain witness',(0,-.5,0),(10,.5,8)),
        *box(2,'Left support',(14.55,-.5,0),(.45,.5,1)),
        *box(3,'Right raised support',(15.45,-.34,0),(.45,.5,1)),
        *box(4,'Undesignated obstruction',(5,.04,0),(.65,.04,.65)),
        *prop(10,'Floating',(0,.35,0)),
        *prop(11,'Embedded',(2,.15,0)),
        *prop(12,'Already supported',(4,.25,2)),
        *prop(13,'Wrong support',(5,.34,0)),
        *prop(14,'Outside correction bound',(7,.52,0)),
        *prop(15,'Separate height levels',(15,.33,0)),
        *prop(16,'Intentional span',(15,.55,3)),
        *pose(20,'Tilted and nonuniform scaled group',position=(-5,.09+.5*math.cos(theta),0),
              scale=(1.3,2,.7),rotation=(0,0,math.sin(theta/2),math.cos(theta/2))),
        *pose(21,'Under a tilted parent',parent=20),
        visual(21),
        *prop(22,'Visible parent that must remain static',(-8,.35,0)),
        *pose(23,'Existing child',parent=22),
        *prop(24,'Dynamic unsupported',(8,.34,3)),
        *prop(25,'Separate collision proxy',(8,.33,1)),
        component(24,'BoxCollider',dict(half_extents=[.5,.25,.5],motion='dynamic',mass=1,friction=.5,restitution=0)),
        *prop(30,'Embedded thin blocker',(0,-.085,5),(.5,.015,.5)),
        *pose(31,'Visual-only floater',position=(0,.35,5)),
        visual(31),
    ]
    with WorldClient.open(binary,world,trace_directory=root/'author-wire') as client:
        receipt = client.call('world.transact',dict(base_revision=0,request_id=new_id(),ops=operations))
        assert receipt['committed'] and receipt['revision']==1


def invoke(binary, world, root, mode, source, label, success=True):
    output = root/(label+'.json')
    command = [sys.executable,str(ROOT/'tools/ground_placements.py'),mode,str(binary),str(source),
               '--world',world,'--output',str(output),'--trace-directory',str(root/(label+'-wire'))]
    result = subprocess.run(command,text=True,capture_output=True,timeout=90)
    (root/(label+'.log')).write_text(result.stdout+result.stderr,encoding='utf-8')
    assert result.returncode==(0 if success else 2),result
    payload = output.read_text(encoding='utf-8')
    return json.loads(payload) if payload else None


def save(path, value):
    path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
    return path


def read_entity(client, index):
    return client.call('entity.get',dict(id=uid(index)))['value']


def check_verified(report, indices):
    assert report['status']=='verified',report.get('verification_error',report.get('verification_problems'))
    observed = report['verification']
    assert observed['runtime_before']['tick']==0
    assert [t['entity'] for t in observed['targets']]==[uid(i) for i in indices]
    assert all(t['status']=='supported' for t in observed['targets'])
    return report['commit_receipt']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--windows-interop',action='store_true')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    root = args.output.resolve()
    root.mkdir(parents=True)
    binary = args.binary.resolve()
    path = root/'world.json'
    world = native(path,args.windows_interop)
    fixture(binary,world,root)
    prior_bytes = path.read_bytes()
    targets = [
        *(target(i,[1]) for i in (10,11,12,13,14)),
        target(15,[2,3]),
        target(16,[2,3],policy='spanning',samples=[
            sample('left',[-.4,-.25,0]),sample('right',[.4,-.25,0]),
            sample('underneath',[0,-.25,0],'overhang'),
        ]),
        target(21,[1],samples=[sample('front',[0,-.25,-.15]),sample('back',[0,-.25,.15])]),
        target(22,[1]),target(24,[1]),target(25,[1],ignore_entities=[uid(4)]),
        target(1,[2]),target(99,[1]),
    ]
    plan = save(root/'plan.json',dict(format='poima.placement-audit-plan.v1',targets=targets))
    proposal = invoke(binary,world,root,'propose',plan,'proposal')
    rows = {row['entity']:row for row in proposal['decisions']}
    assert path.read_bytes()==prior_bytes
    statuses = {
        10:('proposed',None),11:('proposed',None),12:('unchanged','within_contact_tolerances'),
        13:('refused','unknown_contact'),14:('refused','outside_shift_limit_or_precision_margin'),
        15:('refused','incompatible_contact_intervals'),16:('refused','intentional_span_or_overhang'),
        21:('proposed',None),22:('refused','has_children'),24:('refused','unsupported_prop_or_ancestry'),
        25:('refused','external_ignored_colliders'),
        1:('refused','designated_support'),99:('refused','missing_entity'),
    }
    assert {key:(row['status'],row['reason']) for key,row in rows.items()}=={
        uid(index):pair for index,pair in statuses.items()},proposal['decisions']
    assert rows[uid(10)]['world_shift_m']<0<rows[uid(11)]['world_shift_m']
    parented = rows[uid(21)]
    assert parented['proposed_transform']['position'][0]!=0
    assert parented['proposed_transform']['position'][2]==0
    assert parented['proposed_transform']['rotation']==parented['prior_transform']['rotation']
    assert parented['proposed_transform']['scale']==parented['prior_transform']['scale']

    tampered = deepcopy(proposal)
    candidates(tampered)[0]['prior_transform']['position'][1]+=.07
    bad = save(root/'tampered.json',tampered)
    assert invoke(binary,world,root,'apply',bad,'tampered-before',success=False) is None
    tampered.update(request_ids(tampered))
    forged = save(root/'rehashed-tamper.json',tampered)
    assert invoke(binary,world,root,'apply',forged,'rehashed-before',success=False) is None
    assert path.read_bytes()==prior_bytes

    proposal_path = root/'proposal.json'
    receipt = check_verified(invoke(binary,world,root,'apply',proposal_path,'apply'),(10,11,21))
    assert not receipt['replayed'] and receipt['revision']==2
    applied_bytes = path.read_bytes()
    assert check_verified(invoke(binary,world,root,'apply',proposal_path,'apply-fresh-replay'),
                          (10,11,21))['replayed']
    assert invoke(binary,world,root,'rollback',bad,'tampered-after',success=False) is None
    assert invoke(binary,world,root,'rollback',forged,'rehashed-after',success=False) is None
    with WorldClient.open(binary,world,trace_directory=root/'native-tamper-wire') as client:
        params = transaction(tampered,candidates(tampered)) | dict(request_id=proposal['apply_request_id'])
        try:
            client.call('world.transact',params)
        except RpcError as error:
            assert error.code==-32010 and 'different parameters' in str(error),error
        else:
            raise AssertionError('Native receipt accepted different prior transforms')
    assert path.read_bytes()==applied_bytes

    restore = invoke(binary,world,root,'rollback',proposal_path,'rollback')
    assert restore['status']=='restored' and not restore['restore_receipt']['replayed']
    assert restore['restore_receipt']['revision']==3
    rolled_back_bytes = path.read_bytes()
    assert invoke(binary,world,root,'rollback',proposal_path,'rollback-fresh-replay')['restore_receipt']['replayed']
    assert rolled_back_bytes==path.read_bytes()
    with WorldClient.open(binary,world,trace_directory=root/'restored-wire') as client:
        for index in (10,11,21):
            assert read_entity(client,index)['components']['Transform']==rows[uid(index)]['prior_transform']

    invoke(binary,world,root,'propose',plan,'conflicting-proposal')
    with WorldClient.open(binary,world,trace_directory=root/'concurrent-edit-wire') as client:
        edit = client.call('world.transact',dict(base_revision=3,request_id=new_id(),
            ops=[dict(op='entity.rename',id=uid(12),name='An independent author edit')]))
        assert edit['revision']==4
    concurrent_bytes = path.read_bytes()
    assert invoke(binary,world,root,'apply',root/'conflicting-proposal.json','stale-apply',success=False) is None
    assert invoke(binary,world,root,'rollback',proposal_path,'stale-rollback',success=False) is None
    assert path.read_bytes()==concurrent_bytes

    interaction = save(root/'interacting-plan.json',dict(format='poima.placement-audit-plan.v1',targets=[
        target(30,[1],samples=[sample('left',[-.4,-.015,0]),sample('right',[.4,-.015,0])]),
        target(31,[1]),
    ]))
    uncertain = invoke(binary,world,root,'propose',interaction,'interacting-proposal')
    assert [row['status'] for row in uncertain['decisions']]==['proposed','proposed'],uncertain['decisions']
    restored = invoke(binary,world,root,'apply',root/'interacting-proposal.json','guarded-compensation',success=False)
    assert restored['status']=='verification_failed_restored',restored
    assert restored['verification_problems'][0]['entity']==uid(31)
    assert restored['commit_receipt']['revision']==5 and restored['restore_receipt']['revision']==6
    with WorldClient.open(binary,world,trace_directory=root/'compensated-world-wire') as client:
        assert read_entity(client,12)['name']=='An independent author edit'
        for row in uncertain['decisions']:
            idx = int(row['entity'],16)
            assert read_entity(client,idx)['components']['Transform']==row['prior_transform']
    print(root)


if __name__ == '__main__':
    main()
