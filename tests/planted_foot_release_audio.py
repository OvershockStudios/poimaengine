#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check surface-routed lift cues on the original licensed Knight, with native PCM."""

import argparse
import json
import math
from pathlib import Path
import struct
import wave

from planted_footsteps_audio import ACTOR, CAMERA, FLOOR, PAVERS, QUIET, RIG, Replay, motion, set_component, transform, uid
from poima_client import RpcError

RELEASE = dict(concrete=uid(7700), pavers=uid(7701))
LIFT = dict(entity=RIG, clip=48,time=0,speed=1,loop=False,playing=False)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def subtract(a,b):
    return [x-y for x,y in zip(a,b)]


class ReleaseReplay(Replay):
    def author(self):
        super().author()
        document=json.loads(self.world.read_bytes())
        rig=document['entities'][RIG]['components']['AnimationRig']
        changes=[]
        for i,(surface,emitter) in enumerate(RELEASE.items()):
            # Distinct quiet test transients give an independently measurable onset.
            wav=self.output/(surface+' lift probe.wav')
            with wave.open(str(wav),'wb') as stream:
                stream.setparams((1,2,48000,0,'NONE','not compressed'))
                samples=[round(20000*math.exp(-n/90)*math.cos((i+1)*n*.16)) for n in range(480)]
                stream.writeframes(struct.pack('<480h',*samples))
            asset=self.rpc('asset.audio.import',dict(source=str(wav)))['asset']
            changes.extend((dict(op='entity.create',id=emitter,name=surface+' release cue'),
                set_component(emitter,'Transform',transform([.1+i,.05,0])),
                set_component(emitter,'AudioEmitter',dict(asset=asset,gain=.3,enabled=True,loop=False))))
        for chain in rig['ik']:
            chain['footsteps']['release']=dict(min_upward_speed_m_s=.15,
                by_surface={key:dict(emitter=value,gain=.08 if key=='concrete' else .06)
                            for key,value in RELEASE.items()})
        changes.append(set_component(RIG,'AnimationRig',rig))
        self.revision=self.txn(changes)
        assert self.rpc('world.dependencies')['needs_footstep_release_audio']
        original=self.world.read_bytes()
        for invalid in (dict(min_upward_speed_m_s=True),dict(min_upward_speed_m_s=0),
                        dict(by_surface=dict(concrete=dict(emitter=FLOOR)))):
            broken=json.loads(json.dumps(rig))
            broken['ik'][0]['footsteps']['release'].update(invalid)
            try:
                self.txn([set_component(RIG,'AnimationRig',broken)])
            except RpcError as error:
                assert error.code==-32602
            else:
                raise AssertionError(('Invalid release binding accepted',invalid))
            assert self.world.read_bytes()==original

    def check_pcm(self,surface,name,voices):
        inspect=self.rpc('runtime.audio.inspect',dict(session_id=self.session,tick=self.tick,listener=CAMERA))
        route=next(row for row in inspect['sources'] if row['entity']==RELEASE[surface])
        delay=route['propagation_delay_samples']
        raw,pcm=self.capture(name,[dict(ticks=10)],2)
        onset=next(i//2 for i,x in enumerate(pcm) if x)
        assert delay<=onset<=delay+32,(surface,delay,onset)
        assert all(v['start_tick']==voices[0]['start_tick'] for v in voices)
        assert max(map(abs,pcm))>1e-4
        self.report['observations'][name+' timing']=dict(native_delay_frames=delay,first_audible_frame=onset,
            trigger_tick=voices[0]['start_tick'],absolute_audible_frame=voices[0]['start_tick']*800+onset)
        return raw

    def lift(self,surface,label,suppress=False,save_active=None):
        before=self.feet()
        assert all(g['planting']['status']=='locked' for g in before)
        support=FLOOR if surface=='concrete' else PAVERS
        y=.75 if suppress else -.15
        # Match the locked positive test's horizontal support drift in both cases.
        x=.12 if surface=='concrete' else 1.25
        self.step(animations=[LIFT],motions=[motion(support,[x,y,0])])
        tick=self.tick
        frame=self.rpc('runtime.entity',dict(session_id=self.session,tick=tick,id=support))['world_matrix']
        outcomes=[]
        for previous,row in zip(before,self.feet()):
            assert row['planting']['status']=='lifted' and row['planting']['anchor'] is None,row
            release=row['footsteps']['last_release']
            assert row['footsteps']['released_now'] and release['tick']==tick
            assert release['support']==support and release['surface']==surface
            anchor=previous['planting']['anchor']
            local=anchor['local_point']
            point=[frame[12+a]+sum(frame[a+4*k]*local[k] for k in range(3)) for a in range(3)]
            normal=[sum(frame[a+4*k]*anchor['local_normal'][k] for k in range(3)) for a in range(3)]
            old=dot(subtract(previous['grounding']['input_sole'],previous['planting']['target_sole']),
                    previous['planting']['target_normal'])
            new=dot(subtract(row['grounding']['input_sole'],point),normal)
            assert release['acquired_tick']==anchor['acquired_tick']
            assert max(abs(a-b) for a,b in zip(release['position_m'],point))<2e-6
            assert abs(release['upward_speed_m_s']-(new-old)*60)<1e-5
            if suppress:
                assert release['reason']=='speed_below_threshold' and release['voice'] is None and (new-old)*60<.15,release
            else:
                assert release['reason']=='played' and release['emitter']==RELEASE[surface],release
            outcomes.append(release)
        self.report['observations'][label]=outcomes
        if suppress:
            _,pcm=self.capture(label,[dict(ticks=10)],0)
            assert not any(pcm)
            return None
        voices=[v for v in self.voices() if v['start_tick']==tick and v['emitter']==RELEASE[surface]]
        assert len(voices)==2 and voices[1]['voice']==voices[0]['voice']+1
        assert [v['voice'] for v in voices]==[r['voice'] for r in outcomes]
        if save_active:
            self.save(save_active)
        return self.check_pcm(surface,label,voices)

    def hold_on_moving_support(self,label):
        previous=self.voices()
        _,pcm=self.capture(label+'-co-moving',[dict(ticks=12,motions=[motion(FLOOR,[.12,-.15,0],12),
            motion(ACTOR,[.12,0,0],12)])],0)
        assert not any(pcm) and self.voices()==previous
        assert all(row['footsteps']['last_release'] is None for row in self.feet())

    def branch(self,label):
        self.hold_on_moving_support(label)
        raw=self.lift('concrete',label+'-lift',save_active=label+'-active-release')
        assert all(not row['footsteps']['released_now'] for row in self.feet())
        return raw,self.save(label+'-released')

    def run(self):
        with self.open('warm'):
            self.author()
            self.initialize()
            self.capture('impact',[dict(ticks=12)],2)
            self.save('plant')
            reference,snapshot=self.branch('warm')
            assert self.rpc('session.close')['closed']
        with self.open('cold'):
            self.initialize()
            self.load('plant')
            assert self.tick==12 and all(row['footsteps']['last_release'] is None for row in self.feet())
            raw,cold_save=self.branch('cold')
            assert raw==reference and cold_save==snapshot
            assert self.rpc('session.close')['closed']
        with self.open('restored-active-release'):
            self.initialize()
            self.load('warm-active-release')
            assert self.tick==25 and all(row['footsteps']['released_now'] for row in self.feet())
            voices=[v for v in self.voices() if v['start_tick']==self.tick and v['emitter']==RELEASE['concrete']]
            assert len(voices)==2
            assert self.check_pcm('concrete','restored-active-release',voices)==reference
            assert self.save('restored-active-tail')==snapshot
            assert self.rpc('session.close')['closed']
        with self.open('restored-release'):
            self.initialize()
            self.load('warm-released')
            assert all(row['footsteps']['last_release']['reason']=='played' for row in self.feet())
            _,pcm=self.capture('post-release-restore',[dict(ticks=10)],0)
            assert not any(pcm)
            assert self.rpc('session.close')['closed']
        with self.open('rising-support-control'):
            self.initialize()
            self.load('plant')
            self.hold_on_moving_support('rising-support')
            self.lift('concrete','rising-support-suppressed',suppress=True)
            assert self.rpc('session.close')['closed']
        with self.open('different-surface'):
            self.revision=self.txn([set_component(ACTOR,'Transform',transform([1.25,0,0]))])
            self.initialize(False)
            self.capture('pavers-impact',[dict(ticks=12)],2)
            self.lift('pavers','pavers-lift')
            self.rpc('runtime.stop',dict(session_id=self.session))
            self.revision=self.txn([set_component(ACTOR,'Transform',transform([2.5,0,0]))])
            self.initialize(False)
            _,pcm=self.capture('unmapped-impact',[dict(ticks=12)],0)
            assert not any(pcm)
            self.step(animations=[LIFT])
            latest=[]
            for row in self.feet():
                release=row['footsteps']['last_release']
                assert row['footsteps']['released_now'] and release['support']==QUIET
                assert release['reason']=='unmapped_surface' and release['voice'] is None
                latest.append(release)
            _,pcm=self.capture('unmapped-lift',[dict(ticks=10)],0)
            assert not any(pcm)
            self.report['observations']['unmapped']=latest
            assert self.rpc('session.close')['closed']


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('knight',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True)
    run=ReleaseReplay(args)
    try:
        run.run()
        run.report['passed']=True
    finally:
        (args.output/'evidence.json').write_text(json.dumps(run.report,indent=2)+'\n')
