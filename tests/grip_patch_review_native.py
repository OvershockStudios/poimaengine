#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Classify original posed surface patches from actual guarded native observations."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

from item_attachment_surface import ANCHOR, configure
from item_attachment_gameplay import Run
from runtime_pose_frames import id_request
from runtime_surface_measure import REVERSED, SKIN, probe
import world_physical_contract as native

REVIEWER = Path(__file__).resolve().parents[1] / 'scripts/review_grip_motion.py'
WRIST = native.node(2)


def point(source, vertex, target, triangles):
    return dict(source=dict(entity=source, vertex=vertex),target=dict(entity=target,triangles=triangles))


def review(args, *, collapsed=False):
    output=args.output/('collapsed' if collapsed else 'curl')
    owner=native.Session(output)
    try:
        revision=configure(owner,oriented_grip=True)
        game=Run(owner,revision,output,{},configure_saves=False)
        game.call('runtime.start',revision=revision)
        source,target=(REVERSED,SKIN) if collapsed else (SKIN,REVERSED)
        if collapsed:
            pairs=[point(source,0,target,[0])]
            patches=[dict(name='collapsed target',probes=[0],outward_normal=[0,0,1])]
        else:
            inner=probe(target=target,triangle=3,weights=(.3,.6,.1))
            pairs=[
                point(SKIN,0,target,[0,1,2,3]),
                dict(inner,target=dict(entity=target,triangles=[2,3])),
                dict(inner,target=dict(entity=target,triangles=[0])),
                point(SKIN,1,target,[0,1,2,3]),
            ]
            patches=[
                dict(name='index and palm',probes=[0,1],outward_normal=[0,0,1]),
                dict(name='outer edge',probes=[2],outward_normal=[0,0,1]),
                dict(name='misoriented calibration',probes=[3],outward_normal=[0,0,-1]),
            ]

        def advance(clip, pose_time):
            result=game.call('runtime.step',request_id=id_request(),expected_tick=game.tick,
                expected_structure_revision=0,ticks=1,animations=[dict(entity=native.RIG,clip=clip,
                    time=pose_time,speed=1,loop=False,playing=False)])
            game.tick+=1
            assert result['tick']==game.tick

        def observe():
            game.call('runtime.observe',tick=game.tick,structure_revision=0,ids=[ANCHOR,WRIST,target],
                      entity_fields=['world_matrix'])
            game.call('runtime.surface.measure',tick=game.tick,structure_revision=0,pairs=pairs)

        if collapsed:
            advance(1,2)
        first=game.tick
        observe()
        for pose_time in ((2,) if collapsed else (1,2)):
            advance(1 if collapsed else 2,pose_time)
            observe()
        owner.close()
        assert owner.owner['natural_exit'] and owner.owner['exit_code']==0
        profile=output/'patches.json'
        profile.write_text(json.dumps(dict(penetration_mm=1,patches=patches),indent=2)+'\n')
        cli=[sys.executable,str(REVIEWER),str(output/'requests.jsonl'),str(output/'responses.jsonl'),
            '--session',game.id,'--camera',ANCHOR,'--hand',WRIST,'--item',target,
            '--finger-drawable',source,'--first',str(first),'--last',str(game.tick),
            '--contact-mm','3','--patches',str(profile)]
        result=subprocess.run(cli,check=True,capture_output=True,text=True,timeout=15)
        (output/'patch-report.json').write_text(result.stdout)
        patch_rows=json.loads(result.stdout)['patch_contact']['patches']
        if collapsed:
            rows=patch_rows[0]['samples']
            assert [r['status'] for r in rows]==['invalid','invalid']
            assert all(r['samples'][0]['invalid_reason']=='unavailable_target_normal' for r in rows)
        else:
            rows=patch_rows[0]['samples']
            assert [r['status'] for r in rows]==['penetration','contact','partial_contact'],patch_rows
            assert rows[0]['counts']==dict(contact=1,separation=0,penetration=1,invalid=0)
            edge=patch_rows[1]['samples'][0]
            assert edge['status']=='separation' and edge['samples'][0]['signed_gap_mm'] < -1
            assert edge['samples'][0]['tangential_gap_mm'] > 3
            assert all(r['samples'][0]['invalid_reason']=='inconsistent_target_winding'
                       for r in patch_rows[2]['samples'])
    finally:
        owner.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--windows-interop',action='store_true')
    args=parser.parse_args()
    args.output=args.output.resolve()
    args.output.mkdir()
    native.ARGS,native.DEADLINE=args,time.monotonic()+120
    review(args)
    review(args,collapsed=True)
    print(f'Patch classification verified from {len(native.REPORT["calls"])} native calls.')


if __name__=='__main__':
    main()
