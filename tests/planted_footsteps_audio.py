#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Observe native plant acquisitions, licensed offline PCM and cold continuation."""
import argparse
from array import array
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'examples/locomotion-yard'), str(ROOT/'tools/python')]
from knight_footsteps import author_operations
from knight_profile import SOURCE_SHA
from poima_client import WorldClient
from run import node_id, uid

RIG, ACTOR, FLOOR, PAVERS, QUIET, CAMERA = map(uid, (919, 920, 910, 914, 915, 913))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def transform(position):
    return dict(position=position, rotation=[0, 0, 0, 1], scale=[1, 1, 1])


def motion(entity, position, duration_ticks=1):
    return dict(entity=entity, position=position, rotation=[0, 0, 0, 1], duration_ticks=duration_ticks)


def set_component(entity, kind, value):
    return dict(op='component.set', id=entity, type=kind, value=value)


def read_pcm(raw):
    assert raw[:4] == b'RIFF' and raw[8:12] == b'WAVE'
    offset = 12
    fmt, pcm = None, None
    while offset < len(raw):
        name, count = struct.unpack_from('<4sI', raw, offset)
        data = raw[offset+8:offset+8+count]
        if name == b'fmt ':
            fmt = struct.unpack_from('<HHI', data)
        elif name == b'data':
            pcm = array('f')
            pcm.frombytes(data)
            if sys.byteorder!='little':
                pcm.byteswap()
        offset += 8+count+(count%2)
    assert fmt == (3, 2, 48000) and pcm is not None and all(math.isfinite(x) for x in pcm)
    return pcm


class Replay:
    def __init__(self, args):
        self.args, self.output = args, args.output.resolve()
        self.world = self.output/'world.json'
        self.saves = self.output/'saves'
        self.report = {'passed': False, 'captures': {}, 'traces': [], 'observations': {}}
        self.request = 4400

    def native(self, path):
        return str(Path(path).resolve())

    def rpc(self, method, params=None):
        return self.client.call(method, params or {}, timeout=120)

    def id(self):
        self.request += 1
        return uid(self.request)

    def txn(self, ops):
        revision = self.rpc('world.inspect')['revision']
        return self.rpc('world.transact', dict(request_id=self.id(), base_revision=revision, ops=ops))['revision']

    def open(self, label):
        trace = self.output/(label+' wire')
        self.report['traces'].append(str(trace))
        self.client = WorldClient.open(self.args.binary.resolve(), self.world, cwd=self.output, trace_directory=trace)
        return self.client

    def author(self):
        source = self.args.knight.resolve()
        assert sha(source.read_bytes())==SOURCE_SHA, 'Original Knight has changed.'
        model = self.rpc('asset.import', dict(source=str(source)))['asset']
        discovery = self.rpc('world.describe.select', dict(components=['AnimationRig'],
                            sections=['planted_footsteps'], methods=['runtime.ik']))
        assert discovery['sections']['planted_footsteps']['offline_pcm'] is True
        assert 'include_footsteps' in discovery['methods']['runtime.ik']['properties']
        stage = []
        for entity, name, position in ((ACTOR, 'Contact actor', [0,0,0]),
                (FLOOR, 'Moving concrete support', [0,-.15,0]),
                (PAVERS, 'Concrete pavers with their own selection history', [1.25,-.15,0]),
                (QUIET, 'Concrete pad without an audio route', [2.5,-.15,0]),
                (CAMERA, 'Off-axis listening camera', [.55,1.1,1.4])):
            stage += [dict(op='entity.create', id=entity, name=name),
                      set_component(entity,'Transform',transform(position))]
        for entity, surface, half in ((ACTOR,'',[.05]*3),(FLOOR,'concrete',[.68,.2,3]),
                                      (PAVERS,'pavers',[.5,.2,3]),(QUIET,'unmapped',[.5,.2,3])):
            collider=dict(motion='kinematic', half_extents=half, mass=1, friction=.5, restitution=0)
            if surface:
                collider['surface']=surface
            stage.append(set_component(entity,'BoxCollider',collider))
        stage += [set_component(CAMERA,'Camera',dict(vertical_fov=60,near=.1,far=100)),
                  dict(op='asset.instantiate', id=RIG, name='Original planted Knight', asset=model, parent=ACTOR)]
        # The public example author uses this same binding path and licensed takes.
        authored = author_operations(self, RIG, model, sys.modules[__name__], 36)
        rig = authored[-1]['value']
        rig['playing']=False
        for chain in rig['ik']:
            routes=chain['footsteps']['by_surface']
            routes['concrete']['gain']=.1
            routes['pavers']=dict(routes['concrete'],gain=.4)
        self.revision=self.txn(stage+authored)
        assert self.rpc('world.dependencies')['needs_planted_footsteps']

    def initialize(self, configure=True):
        self.session=self.id()
        self.rpc('runtime.start',dict(session_id=self.session, revision=self.revision))
        if configure:
            self.saves.mkdir(exist_ok=True)
            self.rpc('save.configure',dict(request_id=self.id(), expected_generation=0, root=str(self.saves)))
        self.tick=0

    def feet(self):
        out=[]
        for slot in (1,2):
            result=self.rpc('runtime.ik',dict(session_id=self.session,tick=self.tick,entity=RIG,slot=slot,
                                            include_planting=True,include_footsteps=True,include_grounding=True))
            out.append(result['state'])
        return out

    def voices(self):
        return self.rpc('runtime.audio.voices',dict(session_id=self.session,tick=self.tick))['voices']

    def step(self, **args):
        result=self.rpc('runtime.step',dict(session_id=self.session,request_id=self.id(),expected_tick=self.tick,ticks=1,**args))
        self.tick+=1
        assert result['current_tick']==self.tick

    def ground(self, enabled, **args):
        self.step(grounding=[dict(entity=RIG,slot=slot,enabled=enabled,weight=1) for slot in (1,2)],**args)

    def capture(self, label, segments, expected_voices):
        path=self.output/(label+'.wav')
        before=self.tick
        params=dict(session_id=self.session, request_id=self.id(),expected_tick=before,
                    listener=CAMERA,path=str(path),sequence=segments)
        result=self.rpc('runtime.audio.replay',params)
        assert result['success'],result
        self.tick=before+sum(row['ticks'] for row in segments)
        assert result['tick']==self.tick and result['capture']['frames']==(self.tick-before)*800,result
        raw=path.read_bytes()
        pcm=read_pcm(raw)
        assert sha(raw)==result['capture']['sha256'] and len(pcm)==(self.tick-before)*1600
        # Paused inspections and a repeated guarded capture never create more voices.
        once=self.voices()
        assert self.rpc('runtime.audio.replay',params)==dict(result,replayed=True)
        assert self.voices()==once and path.read_bytes()==raw
        assert result['stream']['voices_started']==expected_voices,result
        self.report['captures'][label]=dict(result=result,seconds=len(pcm)/96000,
                                           peak=max(map(abs,pcm),default=0),voice_handles=[row['voice'] for row in once])
        return raw,pcm

    def save(self, slot):
        receipt=self.rpc('save.write',dict(request_id=self.id(),configuration_generation=1,slot=slot,
            expected_generation=0,session_id=self.session,expected_tick=self.tick,expected_gameplay_revision=0))
        file,= (self.saves/f'slot-{slot}').glob('p-*.bin')
        raw=file.read_bytes()
        assert sha(raw)==receipt['sha256']
        data=json.loads(raw)['snapshot']['payload']['footsteps']
        assert data['version']==1 and len(data['feet'])==2
        return raw

    def load(self, slot):
        replacement=self.id()
        result=self.rpc('save.load',dict(request_id=self.id(),configuration_generation=1,slot=slot,
            expected_generation=1,revision=self.revision,expected_session_id=self.session,expected_tick=0,
            expected_gameplay_revision=0,new_session_id=replacement))
        self.session=replacement
        self.tick=result['tick']

    def acquired(self, support, surface, acquisition_tick, reason='played'):
        rows=self.feet()
        world=self.rpc('runtime.entity',dict(session_id=self.session,tick=self.tick,id=support))['world_matrix']
        events=[]
        for row in rows:
            plant=row['planting']['anchor']
            foot=row['footsteps']
            event=foot['last_acquisition']
            assert plant['acquired_tick']==event['tick']==acquisition_tick and plant['support']==event['support']==support
            assert event['surface']==surface and event['reason']==reason and not foot['acquired_now']
            # Each acquired() call holds the support at its acquisition pose.
            # Reconstruct the world contact from the anchor and rigid support.
            local=plant['local_point']
            predicted=[world[12+axis]+sum(world[4*i+axis]*local[i] for i in range(3)) for axis in range(3)]
            assert max(abs(a-b) for a,b in zip(event['position_m'],predicted,strict=True))<2e-6
            assert abs(event['position_m'][1]-.05)<2e-6
            assert row['grounding']['hit']['entity']==support
            if reason=='played':
                assert event['voice'] and event['emitter']
            else:
                assert event['voice'] is None and event['emitter'] is None
            events.append(event)
        if reason=='played':
            assert events[0]['voice']+1==events[1]['voice']
        return events

    def branch(self, prefix, first):
        baseline=self.voices()
        held_tick=self.tick
        _, held=self.capture(prefix+'-held',[dict(ticks=12,motions=[motion(FLOOR,[.12,-.15,0],12)])],0)
        assert all(x==0 for x in held) and self.voices()[:2]==baseline[:2]
        held_rows=self.feet()
        assert all(row['planting']['anchor']['acquired_tick']==first[i]['tick'] for i,row in enumerate(held_rows))
        assert all(abs(row['planting']['target_sole'][0]-first[i]['position_m'][0])>.1 and
                   row['footsteps']['last_acquisition']==first[i] for i,row in enumerate(held_rows))
        assert self.tick==held_tick+12
        self.ground(False,motions=[motion(ACTOR,[0,.9,0])])
        self.ground(True)
        _, air=self.capture(prefix+'-air',[dict(ticks=12)],0)
        assert all(x==0 for x in air) and all(row['planting']['anchor'] is None for row in self.feet())
        next_tick=self.tick+1
        next_wav, next_pcm=self.capture(prefix+'-second',[dict(ticks=12,motions=[motion(ACTOR,[0,0,0])])],2)
        assert max(map(abs,next_pcm))>1e-4 and all(x==0 for x in next_pcm[:1600])
        second=self.acquired(FLOOR,'concrete',next_tick)
        assert all(before['emitter']!=after['emitter'] for before,after in zip(first,second,strict=True))
        self.ground(False,motions=[motion(ACTOR,[1.25,.9,0])])
        self.ground(True)
        third_tick=self.tick+1
        other_wav, other_pcm=self.capture(prefix+'-pavers',[dict(ticks=12,motions=[motion(ACTOR,[1.25,0,0])])],2)
        assert max(map(abs,other_pcm))>1e-4
        third=self.acquired(PAVERS,'pavers',third_tick)
        assert all(abs(row['gain']-.4)<1e-5 for row in third)
        assert all([(route['surface'],route['plays']) for route in row['footsteps']['routes']]==
                   [('concrete',2),('pavers',1)] for row in self.feet())
        self.ground(False,motions=[motion(ACTOR,[2.5,.9,0])])
        self.ground(True)
        self.capture(prefix+'-wait-quiet',[dict(ticks=9)],0)
        quiet_tick=self.tick+1
        _, quiet=self.capture(prefix+'-unmapped',[dict(ticks=12,motions=[motion(ACTOR,[2.5,0,0])])],0)
        assert all(x==0 for x in quiet)
        silent=self.acquired(QUIET,'unmapped',quiet_tick,'unmapped_surface')
        self.report['observations'][prefix]=dict(initial=first,recontact=second,other_surface=third,unmapped=silent)
        return next_wav,other_wav,self.feet(),self.save(prefix)

    def run(self):
        with self.open('original'):
            self.author()
            self.initialize()
            assert all(row['footsteps']['last_acquisition'] is None for row in self.feet())
            initial, pcm=self.capture('first',[dict(ticks=12)],2)
            assert max(map(abs,pcm))>1e-4 and all(x==0 for x in pcm[:1600])
            first=self.acquired(FLOOR,'concrete',1)
            assert all(abs(row['gain']-.1)<1e-6 for row in first)
            self.save('contact')
            expected=self.branch('warm',first)
            assert initial!=expected[0]
            assert self.rpc('session.close')['closed']
        with self.open('cold'):
            self.initialize()
            self.load('contact')
            assert self.tick==12 and self.acquired(FLOOR,'concrete',1)==first
            assert self.branch('cold',first)==expected
            assert self.rpc('session.close')['closed']


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('knight',type=Path,help='Exact original licensed KayKit Knight GLB from Locomotion Yard.')
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True)
    run=Replay(args)
    try:
        run.run()
        run.report['passed']=True
    except BaseException:
        run.report['failure']=traceback.format_exc()
        raise
    finally:
        (run.output/'evidence.json').write_text(json.dumps(run.report,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
