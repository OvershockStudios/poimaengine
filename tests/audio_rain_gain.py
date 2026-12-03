#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare authored weather gain against independently mixed native stereo stems."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile

from audio_bus_meter_contract import Fixture, create, load_wave, play, pose, set_component, uid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/python'))
from poima_client import RpcError, WorldClient, new_id


def dose(first, *depths):
    return dict(first_quantum=first, rain_nm=depths)


def qualify(binary, root):
    world = root/'world.json'
    slots = root/'slots'
    slots.mkdir()
    owners = {}

    @contextmanager
    def service(label):
        with WorldClient.open(binary, str(world), trace_directory=root/(label+'-wire')) as c:
            pid = c.transport.process_id
            yield c
            assert c.call('session.close')['closed']
        assert c.transport.returncode == 0 and c.cleanup_error is None
        owners[label] = pid

    def start(c):
        s = new_id()
        c.call('runtime.start', dict(session_id=s, revision=revision))
        return s

    def configure(c):
        c.call('save.configure', dict(request_id=new_id(), expected_generation=0, root=str(slots)))

    def state(c, s, tick):
        params = dict(session_id=s, tick=tick)
        rows = c.call('runtime.audio.inspect', params | dict(listener=uid(1)))['sources']
        observation = {row['entity']: row['rain_gain'] for row in rows}
        voices = c.call('runtime.audio.voices', params)['voices']
        return observation, voices

    def replay(c, s, begin, sequence, name):
        output = root/(name+'.wav')
        request = dict(session_id=s, request_id=new_id(), expected_tick=begin, listener=uid(1),
                       sequence=sequence, path=str(output))
        result = c.call('runtime.audio.replay', request)
        assert result['success'], result
        assert result['capture']['sha256'] == hashlib.sha256(output.read_bytes()).hexdigest()
        assert c.call('runtime.audio.replay', request) == result | dict(replayed=True)
        return result

    with service('warm') as c:
        fixture = Fixture(c, root, False, new_id, RpcError)
        assets = [fixture.import_wav(f'cue-{period}',
            [round(10000*math.sin(i*math.tau/period)) for i in range(period)]) for period in (137, 293)]
        emitters = [dict(asset=asset, gain=.6, loop=True, enabled=True) for asset in assets]
        authored = []
        for index, (position, emitter) in enumerate(zip(([1,1,-2],[-2,1,-1]), emitters), 2):
            authored.extend((create(index,f'Spatial cue {index}'), set_component(index,'Transform',pose(position)),
                             set_component(index,'AudioEmitter',emitter)))
        fixture.edit(create(1,'Listener'),set_component(1,'Transform',pose([0,1,0])),*authored)
        fixture.run('rain-stock', None, ticks=100, sequence=[dict(ticks=100,sounds=[play(2)])])
        fixture.run('bed-stock', None, ticks=100, sequence=[dict(ticks=100,sounds=[play(3)])])
        profiles = [dict(full_rain_nm=400000),dict(full_rain_nm=400000,dry_gain=1,wet_gain=.25)]
        for invalid in (dict(full_rain_nm=0),dict(full_rain_nm=400000,wet_gain=True),dict(full_rain_nm=1_000_001)):
            try:
                fixture.edit(set_component(2,'AudioEmitter',emitters[0] | dict(rain_gain=invalid)))
            except RpcError as failure:
                assert failure.code == -32602
            else:
                raise AssertionError(('Invalid rain gain accepted', invalid))
        for incompatible in (dict(loop=False),dict(water_flow={'port':'spill'}),dict(foliage_rustle={})):
            try:
                fixture.edit(set_component(2,'AudioEmitter',
                    emitters[0] | dict(rain_gain=profiles[0]) | incompatible))
            except RpcError as failure:
                assert failure.code == -32602
            else:
                raise AssertionError(('Incompatible rain layer accepted', incompatible))
        fixture.edit(*(set_component(i,'AudioEmitter',e | dict(rain_gain=p))
                       for i,(e,p) in enumerate(zip(emitters, profiles),2)))
        revision = fixture.revision
        assert c.call('world.dependencies')['needs_audio_rain_gain']
        sequence = [dict(ticks=8,sounds=[play(2),play(3)]),
                    dict(ticks=14,wetness_dose=dose(0,0,100000)),
                    dict(ticks=65,wetness_dose=dose(2,800000)),
                    dict(ticks=4,wetness_dose=dose(3,400000)),
                    dict(ticks=9,wetness_dose=dose(4,0))]
        fixture.run('weather', None, ticks=100, sequence=sequence)
        stream = fixture.rows['weather']['result']['stream']
        assert stream['voices_started']==2 and stream['path_updates']==1
        assert [v['clip_frame'] for v in fixture.rows['weather']['voices']['voices']] == [80000%p for p in (137,293)]

        def target(tick):
            if 9 <= tick <= 22:
                return .25
            if 23 <= tick <= 82 or 88 <= tick <= 91:
                return 1.
            return 0.

        rain_pcm, bed_pcm = fixture.pcm['rain-stock'], fixture.pcm['bed-stock']
        native = fixture.pcm['weather']
        assert len(native)==len(rain_pcm)==len(bed_pcm)==160000
        error = 0.
        for frame in range(80000):
            t, sample = divmod(frame,800)
            rain = target(t) + (target(t+1) - target(t))*(sample+1)/800
            bed = 1-.75*rain
            for index in (2*frame,2*frame+1):
                error=max(error,abs(native[index]-rain_pcm[index]*rain-bed_pcm[index]*bed))
        assert error < 5e-7,error

        configure(c)
        session = start(c)
        c.call('runtime.wetness.step',dict(session_id=session,request_id=new_id(),expected_tick=0,ticks=7,
                     wetness_dose=dose(40,200000),sounds=[play(2),play(3)]))
        checkpoint = state(c,session,7)
        clock = c.call('runtime.wetness.inspect',dict(session_id=session,tick=7,structure_revision=0))
        assert clock['next_quantum']==41 and clock['receivers']==[]
        assert checkpoint[0][uid(2)]['target_gain']==.5
        assert checkpoint[0][uid(3)]['target_gain']==.625
        try:
            c.call('runtime.wetness.step',dict(session_id=session,request_id=new_id(),expected_tick=7,ticks=2,
                     wetness_dose=dose(42,999999),sounds=[dict(op='stop',voice=1)]))
        except RpcError as failure:
            assert failure.code == -32040
        else:
            raise AssertionError('Discontinuous weather dose committed')
        assert state(c,session,7)==checkpoint
        assert c.call('runtime.wetness.inspect',dict(session_id=session,tick=7,structure_revision=0))==clock
        c.call('save.write',dict(request_id=new_id(),configuration_generation=1,slot='rain',
            expected_generation=0,session_id=session,expected_tick=7,expected_gameplay_revision=0,
            expected_structure_revision=0))
        follow = [dict(ticks=76)]
        warm = replay(c,session,7,follow,'warm')
        final = state(c,session,83)
        assert final[0][uid(2)]['target_gain']==0 and len(final[1])==2
        assert [v['voice'] for v in final[1]]==[1,2] and all(v['emitting'] for v in final[1])

    with service('cold') as c:
        configure(c)
        prior = start(c)
        session = new_id()
        restored = c.call('save.load',dict(request_id=new_id(),configuration_generation=1,slot='rain',
            expected_generation=1,revision=revision,expected_session_id=prior,expected_tick=0,
            expected_gameplay_revision=0,expected_structure_revision=0,new_session_id=session))
        assert restored['tick']==7 and state(c,session,7)==checkpoint
        assert c.call('runtime.wetness.inspect',dict(session_id=session,tick=7,structure_revision=0))==clock | {'session_id':session}
        cold = replay(c,session,7,follow,'cold')
        assert state(c,session,83)==final
        assert load_wave(root/'warm.wav')==load_wave(root/'cold.wav')
        assert warm['capture']['sha256']==cold['capture']['sha256']
        bad_path = root/'rejected-replay.wav'
        request = dict(session_id=session, request_id=new_id(), expected_tick=83,
                       listener=uid(1), path=str(bad_path), sequence=[
                           dict(ticks=2,wetness_dose=dose(41,100000)),
                           dict(ticks=1,wetness_dose=dose(41,900000))])
        failure = c.call('runtime.audio.replay',request)
        assert not failure['success'] and failure['tick']==85 and failure['capture'] is None
        assert not bad_path.exists()
        assert c.call('runtime.audio.replay',request)==failure | dict(replayed=True)
        next_weather = c.call('runtime.wetness.inspect',dict(session_id=session,tick=85,structure_revision=0))
        assert next_weather['next_quantum']==42
        assert state(c,session,85)[0][uid(2)]['target_gain']==.25
    assert owners['warm']!=owners['cold']
    (root/'evidence.json').write_text(json.dumps(dict(max_pcm_error=error,cases=fixture.rows,
        warm=warm,cold=cold,owners=owners,checkpoint=checkpoint,final=final,rejected=failure),indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True)
        qualify(args.binary.resolve(),args.output.resolve())
    else:
        with tempfile.TemporaryDirectory(prefix='poima-audio-rain-') as temp:
            qualify(args.binary.resolve(),Path(temp))
