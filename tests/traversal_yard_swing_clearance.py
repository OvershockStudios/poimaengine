#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Replay a sampled swing lift with native IK and retained Traversal Yard controls."""

import argparse
import json
import math
from pathlib import Path
import subprocess
import uuid

import traversal_yard_courier_step as courier
from traversal_yard_swing_plan import CHAINS, MAX_JOINT_STEP, Study
from plan_sole_stride import rotation_distance

RIG = courier.uid(courier.RIG)
ACTOR = courier.uid(courier.ACTOR)
TREAD = courier.uid(courier.TREAD)


class ClearanceReplay(courier.OwnedGame):
    def __init__(self, *args, study, plan, control):
        super().__init__(*args)
        self.study, self.plan, self.control = study, plan, control
        self.witness = []

    def author(self, source):
        result = super().author(source)
        revision = result['revision']
        authored = json.loads(self.world.read_text())['entities']
        source_tread = self.control['tread']
        assert authored[TREAD]['components']['Transform'] == source_tread
        rig = authored[RIG]['components']['AnimationRig']
        assert not rig.get('ik'), 'This fixture uses an imported rig with no existing IK.'
        slots = [dict(slot=slot, root=root, middle=knee, end=end, space='rig', metric='near-uniform-v1',
                      enabled=False, target=[0,0,0], pole=[0,1,1])
                 for slot, root, knee, end in CHAINS.values()]
        result['revision'] = self.rpc('world.transact', dict(
            request_id=uuid.uuid4().hex, base_revision=revision, ops=[
                dict(op='component.set', id=RIG, type='AnimationRig', value=dict(rig, ik=slots))]))['revision']

        vertices = {node: [] for node in CHAINS}
        for (node, vertex), *_ in self.study.markers:
            vertices[node].append(vertex)
        self.pairs = courier.probes(self.world, result['asset'], self.study.oracle, vertices)
        return result

    def joint_witness(self,guard,tick):
        limits=dict(kind='swing_twist',twist_min=-MAX_JOINT_STEP,twist_max=MAX_JOINT_STEP,
                    swing_y=MAX_JOINT_STEP,swing_z=MAX_JOINT_STEP)
        requests, expected = [], []
        for mesh,(_, *nodes) in CHAINS.items():
            source = self.study.joint_rotations(tick,mesh,0.)
            lift = self.plan['lifts'][mesh].get(tick,0.)
            expected.extend(self.study.joint_rotations(tick,mesh,lift))
            requests.extend(dict(node=node,limits=limits,reference_rotation=rotation)
                            for node,rotation in zip(nodes,source,strict=True))
        response = self.rpc('runtime.pose.joints',guard | dict(rig=RIG,joints=requests))['joints']
        for pose,rotation in zip(response,expected,strict=True):
            assert pose['status']=='within_limits'
            assert rotation_distance(pose['local_rotation'],rotation)<.005, (tick,pose)
        return response

    def step(self, count=1, error=None, inputs=None):
        tick = self.tick+1
        commands = self.plan['commands'].get(tick)
        if commands is None or count != 1:
            return super().step(count,error,inputs)
        result = self.rpc('runtime.step', dict(session_id=self.session, expected_tick=self.tick,
            request_id=uuid.uuid4().hex, ticks=1, ik=commands))
        self.session, self.tick = result['current_session_id'], result['current_tick']
        assert tick == self.tick
        guard = dict(session_id=self.session, tick=tick)
        actor = self.rpc('runtime.entity', guard | dict(id=ACTOR))
        baseline_actor = self.control['actors'][tick]
        for field in ('world_matrix','velocity','ground','ground_entity','locomotion'):
            assert actor.get(field) == baseline_actor.get(field), (tick,field)
        states = [self.rpc('runtime.ik', guard | dict(entity=RIG,slot=slot))['state'] for slot in (1,2)]
        assert sum(state['enabled'] for state in states)<=1
        assert all(not state['clamped'] and state['target_error']<.0005
                   for state in states if state['enabled']), (tick,states)
        errors = {}
        markers = list(self.pairs)
        for index in range(0,len(markers),16):
            group = markers[index:index+16]
            rows = self.rpc('runtime.surface.measure', guard | dict(
                pairs=[self.pairs[marker] for marker in group]))['pairs']
            for marker,row in zip(group,rows,strict=True):
                assert row['distance_m']<1e-6
                key = tuple(map(int, marker.split('/')))
                lift = self.plan['lifts'][key[0]].get(tick,0.)
                expected = [a+b for a,b in zip(self.study.foot(tick,key,lift),self.study.origin)]
                error_m = math.dist(expected,row['source']['point_m'])
                tolerance = .0006 if lift else 1e-6
                assert error_m<tolerance, (tick,marker,error_m)
                errors[marker] = dict(error_m=error_m, lift_m=lift, point=row['source']['point_m'])
        self.witness.append(dict(tick=tick, ground=actor['ground'], ik=states, geometry=errors,
                                 joints=self.joint_witness(guard,tick)))
        return result


def run(args):
    args.descriptor = args.gpu = None
    manifest = json.loads(args.manifest.read_text())
    oracle = courier.LibraryOracle((args.source_directory/'Knight.glb').read_bytes())
    study = Study(args.control,oracle)
    reference = json.loads((args.control/'observations.json').read_text())
    trace = json.loads((args.control/'commands.json').read_text())['calls']
    control = dict(
        tread=json.loads((args.control/'world.json').read_text())['entities'][TREAD]['components']['Transform'],
        actors={call['params']['tick']:call['result'] for call in trace
                if call['method']=='runtime.entity' and call['params'].get('id')==ACTOR})
    plan = study.fit()
    args.output.mkdir()
    (args.output/'swing-plan.json').write_text(json.dumps(plan,indent=2,allow_nan=False)+'\n')
    if plan['status'] != 'candidate':
        raise ValueError(f'No bounded swing correction: {plan["notes"]}')
    def native(path):
        value = str(Path(path).resolve())
        if args.windows_interop:
            return subprocess.check_output(['wslpath','-w',value],text=True,timeout=10).strip()
        return value

    owner = None
    def build_owner(*parameters):
        nonlocal owner
        owner = ClearanceReplay(*parameters,study=study,plan=plan,control=control)
        return owner

    try:
        rows = courier.replay(args,'phase-aligned',oracle,manifest,native,owner=build_owner)
    finally:
        if owner:
            (args.output/'pose-witness.json').write_text(json.dumps(owner.witness,allow_nan=False))
    assert [row['tick'] for row in owner.witness] == sorted(plan['commands'])
    for baseline,adjusted in zip(reference,rows,strict=True):
        assert baseline['actor']==adjusted['actor'] and baseline['playback']==adjusted['playback']
        if 'sole' not in baseline:
            continue
        for marker,reading in baseline['sole'].items():
            node = int(marker.split('/')[0])
            if not plan['lifts'][node].get(adjusted['tick']):
                assert reading==adjusted['sole'][marker], (adjusted['tick'],marker)
    before, after = courier.measure(reference), courier.measure(rows)
    assert before['penetrating_tread_samples']>0 and after['penetrating_tread_samples']==0
    assert after['max_marker_step_m']<=before['max_marker_step_m']+.003
    print(json.dumps(dict(before=before,after=after,original=plan['original'],corrected=plan['corrected'],
                          continuity=plan['continuity']),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for field in ('binary','source-directory','manifest','assembly','hostfxr','bridge','output','control'):
        parser.add_argument('--'+field,type=Path,required=True)
    parser.add_argument('--courier-step-profile',type=Path)
    parser.add_argument('--holdout',action='store_true')
    parser.add_argument('--windows-interop',action='store_true')
    run(parser.parse_args())
