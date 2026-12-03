#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise listener fade, overlapping room priority and fresh audio continuation."""

from argparse import ArgumentParser
import json
import math
from pathlib import Path
import tempfile

from audio_room_reverb import RoomFixture, ROOM, OVERLAP, SOURCE, PROFILE
from retained_capture import component, expect_error, file_hash, new_id, transform


class ListenerFadeFixture(RoomFixture):
    def capture_at(self, client, name, x, room):
        self.transact(client, component(ROOM, 'Transform', transform([x, 6, 0])),
                      component(ROOM, 'AudioRoom', room))
        selection = self.inspect(client).get('listener_room')
        return selection, self.capture(client, name)

    @staticmethod
    def close_pcm(a, b):
        assert len(a) == len(b)
        assert max(abs(x-y) for x,y in zip(a,b)) < 2e-7

    def check_frozen(self, client):
        fade = PROFILE | dict(listener_fade_m=1)
        for width in (True, -.1, 1.21):
            expect_error(-32602, 'world.transact', client, dict(request_id=new_id(), base_revision=self.revision,
                ops=[component(ROOM, 'AudioRoom', PROFILE | dict(listener_fade_m=width))]))
        selection, mid = self.capture_at(client, 'mid', .7, fade)
        assert selection['entity'] == ROOM and selection['wet_gain'] == PROFILE['wet_gain']
        assert math.isclose(selection['listener_mix']['wet_gain'], .3)
        assert client.call('world.dependencies')['needs_audio_room_listener_fade']
        selection, oracle = self.capture_at(client, 'mid-equivalent', .7, PROFILE | dict(wet_gain=.3))
        assert 'listener_mix' not in selection
        self.close_pcm(mid, oracle)

        _, stock = self.capture_at(client, 'stock', .7, PROFILE)
        _, zero = self.capture_at(client, 'zero-width', .7, PROFILE | dict(listener_fade_m=0))
        assert stock == zero
        assert stock != mid
        _, face = self.capture_at(client, 'face', 1.2, fade)
        selection, outside = self.capture_at(client, 'outside', 1.25, fade)
        assert selection is None
        assert face == outside

        lower = PROFILE | dict(wet_gain=.2, decay_seconds=.8, high_frequency_decay_seconds=.45)
        self.transact(client, dict(op='entity.create', id=OVERLAP, name='Lower room'),
                      component(OVERLAP, 'Transform', transform([0,6,0])),
                      component(OVERLAP, 'AudioRoom', lower))
        selection, overlap = self.capture_at(client, 'same-priority-overlap', .7, fade)
        assert selection['entity'] == ROOM
        mix = selection['listener_mix']
        for field, expected in dict(wet_gain=.4, decay_seconds=1.1, high_frequency_decay_seconds=.55).items():
            assert math.isclose(mix[field], expected), mix
        selection, oracle = self.capture_at(client, 'overlap-equivalent', .7, PROFILE | mix)
        assert selection['entity'] == ROOM
        self.close_pcm(overlap, oracle)

        self.transact(client, component(OVERLAP, 'AudioRoom', lower | dict(priority=1)))
        selection, legacy = self.capture_at(client, 'higher-legacy', .7, fade)
        assert selection['entity'] == OVERLAP and selection['wet_gain'] == .2
        assert 'listener_mix' not in selection
        self.transact(client, component(OVERLAP, 'AudioRoom', lower))
        selection, face = self.capture_at(client, 'face-in-lower-room', 1.2, fade)
        assert selection['entity'] == ROOM and selection['listener_mix'] == {
            key: lower[key] for key in ('wet_gain','decay_seconds','high_frequency_decay_seconds')}
        assert face == legacy
        self.transact(client, component(ROOM, 'Transform', transform([.7,6,0])))

    def configure(self, client, saves):
        client.call('save.configure', dict(request_id=new_id(),expected_generation=0,root=self.native(saves)))

    def state(self,client,session,tick):
        room = client.call('runtime.audio.inspect',dict(session_id=session,tick=tick,listener=self.camera))['listener_room']
        voice = client.call('runtime.audio.voices',dict(session_id=session,tick=tick))['voices']
        return room,voice

    def continue_from(self,client,session,name):
        path = self.root/(name+'.wav')
        sequence = [dict(ticks=32,motions=[dict(entity=ROOM,position=[1.35,6,0],
                                               rotation=[0,0,0,1],duration_ticks=32)]),
                    dict(ticks=30)]
        request = dict(session_id=session,request_id=new_id(),expected_tick=10,listener=self.camera,
                       path=self.native(path),sequence=sequence)
        result = client.call('runtime.audio.replay',request)
        assert result['success'] and result['tick']==72 and result['stream']['room_transitions']==1
        assert client.call('runtime.audio.replay',request)==result | {'replayed':True}
        assert result['capture']['sha256']==file_hash(path)
        assert result['listener_room']['final']['entity']==OVERLAP
        self.data['replays'][name] = result
        return result['capture']['sha256']

    def run(self):
        self.cli('project','create',self.native(self.project),'--name','Listener fade probe')
        entry=json.loads(self.manifest.read_bytes())['entry']
        self.camera,self.controller=entry['camera'],entry['controller']
        saves=self.root/'Saves'
        saves.mkdir()
        with self.owner('author') as client:
            self.author(client)
            self.check_frozen(client)
            source=client.call('entity.get',dict(id=SOURCE,component='AudioEmitter'))['value']
            self.transact(client,component(SOURCE,'AudioEmitter',source | dict(loop=True,gain=.08)))
            self.configure(client,saves)
            session=self.mount(client)
            client.call('runtime.step',dict(session_id=session,request_id=new_id(),expected_tick=0,
                ticks=10,sounds=[dict(op='play',emitter=SOURCE)]))
            checkpoint=self.state(client,session,10)
            assert checkpoint[0]['entity']==ROOM and checkpoint[1][0]['emitting']
            self.save(client,session,10,'fade')
            digest=self.continue_from(client,session,'warm')
            final=self.state(client,session,72)
        with self.owner('cold') as client:
            self.configure(client,saves)
            prior=self.mount(client)
            session=new_id()
            restored=client.call('save.load',dict(request_id=new_id(),configuration_generation=1,slot='fade',
                expected_generation=1,revision=self.revision,expected_session_id=prior,expected_tick=0,
                expected_gameplay_revision=0,expected_structure_revision=0,new_session_id=session))
            assert restored['tick']==10 and self.state(client,session,10)==checkpoint
            assert self.continue_from(client,session,'cold')==digest
            assert self.state(client,session,72)==final


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--windows-interop',action='store_true')
    args=parser.parse_args()
    args.binary=args.binary.resolve()
    root=Path(tempfile.mkdtemp(prefix='room-listener-fade-',dir=args.output.resolve()))
    evidence=dict(binary_sha256=file_hash(args.binary),owners=[],cli=[],frozen={},replays={},passed=False)
    try:
        ListenerFadeFixture(args,root,evidence).run()
        evidence['passed']=True
    finally:
        path=root/'evidence.json'
        path.write_text(json.dumps(evidence,indent=2,allow_nan=False)+'\n')
        print(path,flush=True)
