#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify a source room's late tail can emerge after its dry impulse ends."""

import json
import math
import struct
import subprocess
import wave

from audio_portal import CLOSED, GATE, OPEN, PARTIAL, PORTAL, SOURCE, PortalFixture, energy, main, motion
from retained_capture import component, expect_error, file_hash, new_id, transform, uid
from water_listener_audio_contract import FRAMES_PER_TICK, RATE, pcm

ROOM = uid(920)
PROFILE = dict(half_extents=[3,2,1.5],decay_seconds=2.6,high_frequency_decay_seconds=.8,
               wet_gain=.8,portal_send=.9)
SEQUENCE = [dict(ticks=6,sounds=[dict(op='play',emitter=SOURCE)]),
            motion(OPEN),dict(ticks=24),motion(CLOSED),dict(ticks=10),
            motion(OPEN),dict(ticks=24),motion(CLOSED),dict(ticks=10)]


class RoomReturnFixture(PortalFixture):
    project_name = 'Late return behind a door'
    sequence = SEQUENCE
    total_ticks = sum(part['ticks'] for part in SEQUENCE)

    def author_source(self, client, position):
        wav = self.project/'Door tail impulse.wav'
        with wave.open(str(wav),'wb') as output:
            output.setparams((1,2,RATE,0,'NONE','not compressed'))
            output.writeframes(struct.pack('<h',24576))
        asset = client.call('asset.audio.import',dict(source=self.native(wav)))['asset']
        wav.unlink()
        self.edit(client,dict(op='entity.create',id=SOURCE,name='Short local impulse'),
            component(SOURCE,'Transform',transform(position)),
            component(SOURCE,'AudioEmitter',dict(asset=asset,gain=.8,loop=False,enabled=True)),
            dict(op='entity.create',id=ROOM,name='Reverberant room'),
            component(ROOM,'Transform',transform(position)),component(ROOM,'AudioRoom',PROFILE))
        for invalid in (-1,1.1,True):
            expect_error(-32602,'world.transact',client,dict(base_revision=self.revision,
                request_id=new_id(),ops=[component(ROOM,'AudioRoom',PROFILE | dict(portal_send=invalid))]))

    def inspect_return(self, client, live=None, listener=None):
        listener = listener or self.camera
        if live:
            session,tick = live
            return client.call('runtime.audio.inspect',dict(session_id=session,tick=tick,listener=listener))
        return client.call('world.audio.inspect',dict(revision=self.revision,listener=listener))

    def observe(self, client, live=None):
        report = self.inspect_return(client,live)
        voice, = report['sources']
        returned, = report['room_returns']
        assert voice['entity']==SOURCE and voice['sending_room']==ROOM and voice['direct_visibility']==0
        assert returned['entity']==ROOM and returned['portal_send']==PROFILE['portal_send']
        assert 'listener_room' not in report and not report['audio_portals']['budget_exceeded']
        return voice | dict(room_return=returned['portal_path'])

    def aperture(self, source, visible):
        dry = super().aperture(source,visible)
        returned = source['room_return']
        assert returned==dry
        return returned

    def frozen_capture(self, client, name):
        file = self.root/(name+'.wav')
        report = client.call('world.audio.capture',dict(revision=self.revision,listener=self.camera,
                             path=self.native(file),frames=RATE))
        assert report['capture']['sha256']==file_hash(file)
        return pcm(file)

    def record(self, client, session, label):
        file = self.root/(label+'.wav')
        sequence = [command | dict(inputs=[dict(entity=self.controller)]) for command in self.sequence]
        params = dict(session_id=session,expected_tick=0,request_id=new_id(),listener=self.camera,
                      path=self.native(file),sequence=sequence)
        report = client.call('runtime.audio.replay',params)
        assert report['success'] and report['tick']==self.total_ticks
        assert report['capture']['sha256']==file_hash(file) and report['stream']['voices_started']==1
        assert report['stream']['portal_handoffs']==0 and not report['stream']['portal_budget_exceeded']
        assert client.call('runtime.audio.replay',params) == report | dict(replayed=True)
        self.data['replays'][label] = report
        return pcm(file)

    def replay(self, client, session, label):
        samples = self.record(client,session,label)
        assert self.data['replays'][label]['stream']['room_return_route_changes']==4
        self.aperture(self.observe(client,(session,self.total_ticks)),0)
        return samples

    def static_controls(self, client):
        self.aperture(self.observe(client),0)
        self.edit(client,component(GATE,'Transform',transform(OPEN)))
        open_route = self.aperture(self.observe(client),9)
        self.data['paths']['open'] = open_route
        local = self.inspect_return(client,listener=SOURCE)
        assert local['listener_room']['entity']==ROOM
        assert local['room_returns'][0]['portal_path'] is None
        wet = self.frozen_capture(client,'Frozen room return')
        self.edit(client,component(ROOM,'AudioRoom',PROFILE | dict(portal_send=0)))
        dry = self.frozen_capture(client,'Frozen dry control')
        first = open_route['propagation_delay_samples']+743
        assert wet[:2*first]==dry[:2*first]
        late = energy(wet,12,30)
        dry_late = energy(dry,12,30)
        # Frozen HRTF convolution leaves a numerical floor after the
        # direct impulse. Isolate the room return above that control.
        assert late>1e-7 and dry_late<1e-13 and late>1e8*dry_late
        self.data['frozen'] = dict(identical_frames_before_room_arrival=first,late_energy=late,
                                   dry_late_energy=dry_late)
        self.edit(client,component(GATE,'Transform',transform(CLOSED)))
        session = self.mount(client)
        assert not any(self.record(client,session,'control without return'))
        client.call('runtime.stop',dict(session_id=session))
        self.edit(client,component(ROOM,'AudioRoom',PROFILE))

    def review_capture(self, samples):
        ranges = dict(before_open=(0,6),after_open=(21,39),after_seal=(57,63),
                      after_reopening=(79,96),after_final_seal=(115,122))
        measured = {label:energy(samples,*interval) for label,interval in ranges.items()}
        assert measured['before_open']==measured['after_seal']==measured['after_final_seal']==0
        assert measured['after_open']>1e-7 and 0<measured['after_reopening']<measured['after_open']
        left,right = (energy(samples,*ranges['after_open'],ear) for ear in (0,1))
        assert math.isfinite(left+right) and right>left
        self.data['energy'] = measured | dict(left=left,right=right)
        self.data['energy_windows'] = ranges

    def verify_committed_boundary(self, client):
        # The single-frame impulse is already inaudible directly when the
        # doorway opens. Separately rendered closed PCM is the causal oracle.
        all_ticks = 36
        start_sound = dict(ticks=1,sounds=[dict(op='play',emitter=SOURCE)])
        self.sequence = [start_sound,dict(ticks=all_ticks-1)]
        self.total_ticks = all_ticks
        session = self.mount(client)
        closed = self.record(client,session,'boundary always closed')
        client.call('runtime.stop',dict(session_id=session))
        assert not any(closed)
        rows = []
        for ticks in range(6,22):
            opened = dict(ticks=1,motions=[
                dict(entity=GATE,position=PARTIAL,rotation=[0,0,0,1],duration_ticks=1)])
            self.sequence = [start_sound,dict(ticks=ticks-1),opened,dict(ticks=all_ticks-ticks-1)]
            session = self.mount(client)
            name = f'boundary open after tick {ticks}'
            pcm_open = self.record(client,session,name)
            client.call('runtime.stop',dict(session_id=session))
            boundary = ticks*FRAMES_PER_TICK
            changed = next((i//2 for i,(left,right) in enumerate(zip(pcm_open,closed,strict=True))
                            if left!=right),None)
            assert changed is not None
            late = energy(pcm_open,ticks+4,all_ticks)
            rows.append(dict(closed_ticks=ticks,boundary_frame=boundary,
                             first_different_frame=changed,late_energy=late))
            assert late>1e-7
        self.data['committed_room_returns'] = rows
        assert all(row['first_different_frame']>=row['boundary_frame'] for row in rows),rows
        assert all(row['first_different_frame']-row['boundary_frame']<512 for row in rows),rows

    def verify_source_membership(self, client):
        # Keep the listener and aperture fixed. Only the emitter crosses the
        # x face of a small source room. A matching dry run removes the
        # moving emitter's direct and portal sound from the observation.
        position = [.6,2.6,-2]
        entered = [.4,2.6,-2]
        room = PROFILE | dict(half_extents=[.5,2,1.5])
        source, = self.inspect_return(client)['sources']
        self.camera = uid(921)
        self.edit(client, component(GATE,'Transform',transform(OPEN)),
            component(ROOM,'AudioRoom',room),
            dict(op='entity.create',id=self.camera,name='Fixed listening camera'),
            component(self.camera,'Transform',transform([0,2.6,2])),
            component(self.camera,'Camera',dict(vertical_fov=60,near=.1,far=100)),
            component(SOURCE,'Transform',transform(position)),
            component(SOURCE,'BoxCollider',dict(half_extents=[.05,.05,.05],motion='kinematic',
                                                mass=1,friction=.5,restitution=0)),
            component(SOURCE,'AudioEmitter',dict(asset=source['asset'],gain=.3,loop=True,enabled=True)))
        initial = self.inspect_return(client)
        assert 'sending_room' not in initial['sources'][0]
        route = initial['room_returns'][0]['portal_path']
        assert route and route['visible_samples']==9 and 'listener_room' not in initial
        closed_ticks, self.total_ticks = 7,24
        self.sequence = [dict(ticks=closed_ticks,sounds=[dict(op='play',emitter=SOURCE)]),
            dict(ticks=1,motions=[dict(entity=SOURCE,position=entered,rotation=[0,0,0,1],duration_ticks=1)]),
            dict(ticks=self.total_ticks-closed_ticks-1)]
        session = self.mount(client)
        wet = self.record_crossing(client,session,'emitter enters sending room')
        final = self.inspect_return(client,(session,self.total_ticks))
        assert final['sources'][0]['sending_room']==ROOM
        assert final['room_returns'][0]['portal_path']==route
        assert final['listener_world']==initial['listener_world']
        client.call('runtime.stop',dict(session_id=session))

        self.edit(client,component(ROOM,'AudioRoom',room | dict(portal_send=0)))
        session = self.mount(client)
        dry = self.record_crossing(client,session,'emitter enters dry control', sending=False)
        client.call('runtime.stop',dict(session_id=session))
        assert any(dry)
        first = next((i//2 for i,(a,b) in enumerate(zip(wet,dry,strict=True)) if a!=b),None)
        # The shortest existing FDN line is 743 frames. The already-open,
        # unchanged route adds its declared propagation delay.
        expected = closed_ticks*FRAMES_PER_TICK + 743 + route['propagation_delay_samples']
        energy = sum((a-b)**2 for a,b in zip(wet,dry,strict=True))
        self.data['committed_source_membership'] = dict(first_difference=first,
            expected_first_frame=expected,room_return_energy=energy,source_start=position,source_end=entered)
        assert first==expected and energy>1e-7,(first,expected,energy)

    def record_crossing(self, client, session, label, *, sending=True):
        file = self.root/(label+'.wav')
        params = dict(session_id=session,expected_tick=0,request_id=new_id(),listener=self.camera,
                      path=self.native(file),sequence=self.sequence)
        report = client.call('runtime.audio.replay',params)
        self.data['replays'][label]=report
        assert report['success'] and report['tick']==self.total_ticks,report
        assert report['capture']['sha256']==file_hash(file) and report['stream']['voices_started']==1
        if sending:
            assert report['stream']['room_return_route_changes']==0
        else:
            assert 'room_return_route_changes' not in report['stream']
        return pcm(file)

    def run(self):
        super().run()
        caps = json.loads(subprocess.check_output([self.args.binary,'capabilities'],text=True))['result']['features']
        with self.owner('committed doorway boundary') as client:
            self.verify_committed_boundary(client)
            self.verify_source_membership(client)
        assert caps.get('audio_room_return_committed_samples_v1') is True

    def player(self, game, expected):
        super().player(game,expected)
        audio = json.loads(self.data['player']['stdout'])['result']['play']['audio']
        assert audio['room_return_route_changes']==4


if __name__=='__main__':
    main(RoomReturnFixture,__doc__)
