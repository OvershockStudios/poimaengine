#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Drive the authored courier, save an active swing and replay the same live inputs."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import time
import uuid

import traversal_yard_courier_step as courier
from traversal_yard_swept_sole import blend, crossing
from run import ACTOR, COURIER_DISPATCH, COURIER_GUIDE, PLAYER, RIG, uid

SLOT = 'traversal-yard'


def dispatch(app):
    state, module = app.inspect(), app.module()
    result = app.rpc('runtime.ui.activate', dict(request_id=uuid.uuid4().hex,
        session_id=app.session, expected_tick=app.tick, expected_ui_revision=state['ui_revision'],
        expected_control_sequence=state['control_sequence'], expected_gameplay_revision=module['revision'],
        expected_structure_revision=state['structure_revision'], id=uid(COURIER_DISPATCH)))
    app.session, app.tick = result['current_session_id'], result['current_tick']


def inputs(sample):
    # The player remains independently playable while the courier crosses.
    return [dict(entity=uid(PLAYER), move=[.35 if sample < 17 else 0.,0.],
                 look=[0,0], jump=False, use=False, actions=[])]


def observe(app, pairs, corrected):
    guard = dict(session_id=app.session,tick=app.tick)
    actor, player, visual = (app.entity(entity) for entity in (ACTOR, PLAYER, RIG))
    row = dict(tick=app.tick, actor=actor['world_matrix'], ground=actor['ground'],
               player=player['world_matrix'], playback=visual['animation'])
    if corrected:
        values = app.values()
        row['swing'] = {name: values[name] for name in
                        ('SwingLift','SwingSampleTick','SwingToeX','SwingToeY','SwingToeZ')}
        row['guide'] = app.entity(COURIER_GUIDE)['animation']
        row['ik'] = app.rpc('runtime.ik', guard | dict(entity=uid(RIG),slot=1,
                                                      include_end_orientation=True))['state']
    if not -1.5 < actor['world_matrix'][12] < 1.5:
        return row
    points = app.rpc('runtime.surface.measure',guard | dict(pairs=list(pairs.values())))['pairs']
    row['sole'] = {}
    for name,result in zip(pairs,points,strict=True):
        x,y,z = result['source']['point_m']
        support = app.rpc('runtime.raycast',guard | dict(origin=[x,y+.5,z],direction=[0,-1,0],
                          distance=2,ignore=[uid(ACTOR)]))['hit']
        assert support and support['entity'] in (uid(courier.TREAD),uid(1))
        assert support['normal'][1]>.9999 and result['distance_m']<1e-6
        row['sole'][name] = dict(point=[x,y,z], support=support['entity'],
                                 gap_m=y-support['position'][1])
    return row


def swept_toe(rows,profile):
    top, depth = profile['height_m'], profile['depth_m']
    observed = [row for row in rows if 'sole' in row]
    minimum = math.inf
    for a,b in zip(observed,observed[1:]):
        for marker in ('54/357','54/361'):
            points = [(x,y-top,z+5) for x,y,z in (a['sole'][marker]['point'],b['sole'][marker]['point'])]
            portion = crossing(*points,depth/2,1.5)
            if portion is not None:
                minimum = min(minimum,*(blend(*points,t)[1] for t in portion))
    return minimum


def close(app, record, path):
    try:
        app.close()
    finally:
        path.write_text(json.dumps(record,allow_nan=False))


def run(args):
    args.gpu = args.descriptor = None
    args.output.mkdir()
    args.save_root.mkdir()
    oracle = courier.LibraryOracle((args.source_directory/'Knight.glb').read_bytes())
    manifest = json.loads(args.manifest.read_text())

    def native(path):
        value = str(Path(path).resolve())
        if args.windows_interop:
            return subprocess.check_output(['wslpath','-w',value],text=True,timeout=10).strip()
        return value

    def owner(world,label):
        record = dict(calls=[],transport=[],owners=[])
        return courier.OwnedGame(args,world,label,record,time.monotonic()+240,native,manifest), record

    runs = {}
    checkpoint = None
    for mode in ('swing-control','swing-clearance'):
        corrected = mode=='swing-clearance'
        directory = args.output/mode
        directory.mkdir()
        args.courier_step = mode
        app, record = owner(directory/'world.json',mode)
        rows = []
        try:
            authored = app.author(args.source_directory)
            probes = courier.probes(app.world,authored['asset'],oracle)
            app.start()
            if corrected:
                app.saves(args.save_root)
            app.step(args.dispatch_delay)
            assert math.isclose(app.entity(ACTOR)['world_matrix'][12],-2.3,abs_tol=1e-6)
            dispatch(app)
            for sample in range(148):
                app.step(inputs=inputs(sample))
                row = observe(app,probes,corrected)
                rows.append(row)
                if corrected and row['ik']['enabled']:
                    assert not row['ik']['clamped'] and row['ik']['target_error']<.0005
                if corrected and checkpoint is None and row['swing']['SwingLift']>.025 and row['ground']=='on_ground':
                    assert row['ik']['enabled'] and not row['ik']['clamped']
                    result = app.control('save')
                    saved = result['save_operation']
                    assert result['save_serviced'] and saved['state']==3 and app.tick==row['tick']
                    directory_save = args.save_root/('slot-'+SLOT)
                    selected = json.loads((directory_save/'current.json').read_text())['payload']['current']
                    payload = (directory_save/selected['file']).read_bytes()
                    assert selected['generation']==1
                    assert len(payload)==selected['bytes'] and hashlib.sha256(payload).hexdigest()==selected['sha256']
                    assert json.loads(payload)['snapshot']['payload']['tick']==app.tick
                    checkpoint = (sample, row, dict(current=selected, operation=saved))
        finally:
            close(app,record,directory/'commands.json')
            (directory/'observations.json').write_text(json.dumps(rows,allow_nan=False))
        runs[mode] = rows

    raw, live = runs['swing-control'], runs['swing-clearance']
    for a,b in zip(raw,live,strict=True):
        assert all(a[key]==b[key] for key in ('tick','actor','player','ground','playback'))
        for marker,point in a.get('sole',{}).items():
            if marker.startswith('55/'):
                assert point==b['sole'][marker]
    assert raw[-1]['actor'][12]>2.2 and math.dist(raw[0]['player'][12:15],raw[-1]['player'][12:15])>.10
    before,after = courier.measure(raw),courier.measure(live)
    assert after['worst_tread_sample'][0]>before['worst_tread_sample'][0]+.010
    assert after['penetrating_tread_samples']==0 and before['penetrating_tread_samples']>0
    assert after['max_marker_step_m']<=before['max_marker_step_m']+.003
    profile = courier.courier_profile(args.courier_step_profile)
    segment = [swept_toe(rows,profile) for rows in (raw,live)]
    assert segment[0]<0 and segment[1]>0, segment
    assert checkpoint is not None, 'No active swing reached a durable save.'
    sample, saved, receipt = checkpoint

    # Deliberately launch a new process without a running session and load the durable slot.
    world = args.output/'swing-clearance'/'world.json'
    restored, record = owner(world,'fresh-load')
    resumed = []
    try:
        restored.saves(args.save_root)
        restored.restore(SLOT)
        assert observe(restored,probes,True)==saved
        for i in range(sample+1,sample+17):
            restored.step(inputs=inputs(i))
            actual = observe(restored,probes,True)
            assert actual==live[i], (i, actual, live[i])
            resumed.append(actual)
    finally:
        close(restored,record,args.output/'fresh-commands.json')
        (args.output/'fresh-observations.json').write_text(json.dumps(resumed,allow_nan=False))
    assert not resumed[-1]['ik']['enabled']
    report = dict(before=before,after=after,checkpoint_tick=saved['tick'],checkpoint_lift_m=saved['swing']['SwingLift'],
                  matching_fresh_ticks=len(resumed), toe_segment_gap_m=segment, receipt=receipt)
    (args.output/'measurements.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('binary','source-directory','manifest','assembly','hostfxr','bridge','output','save-root'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--courier-step-profile',type=Path)
    parser.add_argument('--dispatch-delay',type=int,default=20,choices=range(1,121),metavar='1..120')
    parser.add_argument('--windows-interop',action='store_true')
    run(parser.parse_args())
