#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare a bounded source against native direct and late-return controls."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

from audio_bus_meter_contract import Fixture, create, load_wave, play, pose, set_component, uid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/python'))
from poima_client import RpcError, WorldClient, new_id

LOOP, CRITICAL, BURST = 2, 3, 4


def native_path(path, windows):
    if windows:
        return subprocess.check_output(['wslpath','-w',str(path)],text=True).strip()
    return str(path)


def qualify(binary, root, windows=False):
    world = root / 'world.json'
    slots = root / 'saves'
    slots.mkdir()
    results = {}

    @contextmanager
    def owner(label):
        with WorldClient.open(binary, native_path(world,windows), trace_directory=root / (label + '-wire')) as client:
            yield client
            assert client.call('session.close')['closed']
        assert client.transport.returncode == 0 and client.cleanup_error is None

    def start(client, revision):
        session = new_id()
        client.call('runtime.start', dict(session_id=session, revision=revision))
        return session

    def voices(client, session, tick):
        result = client.call('runtime.audio.voices', dict(session_id=session, tick=tick))
        return {key: value for key, value in result.items() if key != 'session_id'}

    def replay(client, session, tick, events, label):
        path = root / (label + '.wav')
        params = dict(session_id=session, request_id=new_id(), expected_tick=tick, listener=uid(1),
                      sequence=events, path=native_path(path,windows))
        result = client.call('runtime.audio.replay', params)
        assert result['success'] and result['capture']['frames'] == 800 * sum(e['ticks'] for e in events), result
        assert result['capture']['sha256'] == hashlib.sha256(path.read_bytes()).hexdigest()
        assert client.call('runtime.audio.replay', params) == result | dict(replayed=True)
        results[label] = result
        return path, result['stream']

    def write(client, session, tick, slot):
        return client.call('save.write', dict(request_id=new_id(), configuration_generation=1, slot=slot,
            expected_generation=0, session_id=session, expected_tick=tick, expected_gameplay_revision=0,
            expected_structure_revision=0))['sha256']

    def stop(voice):
        return dict(op='stop', voice=voice)

    with owner('dry-and-room-controls') as client:
        fixture = Fixture(client, root, windows, new_id, RpcError)
        caps = client.call('world.describe.select', dict(components=['AudioEmitter'],
                                                        sections=['audio_emitter_concurrency']))
        assert caps['sections']['audio_emitter_concurrency']['available']
        assert 'max_presented_voices' in caps['components']['AudioEmitter']['properties']
        loop = fixture.import_wav('loop', [round(4800 * math.sin(i * math.tau / 313)) for i in range(313)])
        burst = fixture.import_wav('burst', [13000] + [0] * 900)
        profile = dict(asset=loop, gain=.5, enabled=True, loop=True)
        rooms = dict(half_extents=[3,2,1.5], decay_seconds=1.4, high_frequency_decay_seconds=.55,
                     wet_gain=.8, portal_send=.9)
        fixture.edit(create(1,'Listener'), set_component(1,'Transform',pose([0,2.6,2])),
                     create(LOOP,'Repeat-limited wind'), set_component(LOOP,'Transform',pose([-1,2.6,1])),
                     set_component(LOOP,'AudioEmitter',profile),
                     create(CRITICAL,'Critical cue'), set_component(CRITICAL,'Transform',pose([1,2.6,1])),
                     set_component(CRITICAL,'AudioEmitter',profile | dict(asset=burst,loop=False)),
                     create(BURST,'Repeat-limited impulse'), set_component(BURST,'Transform',pose([0,2.6,-2])),
                     set_component(BURST,'AudioEmitter',profile | dict(asset=burst,loop=False,max_presented_voices=1)))
        for bad in (0, 9, 1.2, True, -1):
            try:
                fixture.edit(set_component(LOOP,'AudioEmitter',profile | dict(max_presented_voices=bad)))
            except RpcError as error:
                assert error.code == -32602, error
            else:
                raise AssertionError(('Bad emitter limit accepted',bad))
            assert client.call('world.inspect')['revision'] == fixture.revision
        fixture.edit(set_component(LOOP,'AudioEmitter',profile | dict(max_presented_voices=1)))
        assert client.call('world.dependencies')['needs_audio_emitter_concurrency']

        peaks = []
        for label,held,repeated in (('quiet-held',.2,2),('loud-held',2,.2)):
            for with_overflow in (False, True):
                session = start(client,fixture.revision)
                route = [dict(ticks=2,sounds=[play(LOOP,held)]),
                         dict(ticks=1,sounds=[play(LOOP,repeated)] if with_overflow else []),
                         dict(ticks=2,sounds=[play(CRITICAL,.3)]),
                         dict(ticks=1,sounds=[stop(1)]),
                         dict(ticks=13,sounds=[play(LOOP,.5)])]
                path, stream = replay(client,session,0,route,label+('-overflow' if with_overflow else '-control'))
                state = voices(client,session,19)
                assert stream['voices_started'] == 3
                if not with_overflow:
                    reference = path.read_bytes()
                    peaks.append(stream['peak'])
                    assert 'voices_suppressed_by_emitter_limit' not in stream
                else:
                    assert path.read_bytes() == reference
                    assert stream['voices_suppressed_by_emitter_limit'] == 1
                    assert state['next_voice'] == 5 and state['emitting'] == 2
                    assert [row.get('presentation_admission') for row in state['voices']] == [
                        'admitted','emitter_limit',None,'admitted']
                    assert state['voices'][1]['clip_frame'] == 17*800 % 313
                client.call('runtime.stop',dict(session_id=session))
        assert 0 < peaks[0] < peaks[1]

        fixture.edit(dict(op='audio.buses.set',buses={'critical':1}),
                     set_component(LOOP,'AudioEmitter',profile | dict(max_presented_voices=1,
                                   ducking=dict(target_bus='critical',gain=.2))),
                     set_component(CRITICAL,'AudioEmitter',profile | dict(bus='critical')))
        for overflow in (False,True):
            session=start(client,fixture.revision)
            tag='duck-overflow' if overflow else 'duck-control'
            route=[dict(ticks=2,sounds=[play(LOOP,.4),play(CRITICAL,.3)]),
                   dict(ticks=4,sounds=[play(LOOP,2)] if overflow else []),
                   dict(ticks=17,sounds=[stop(1)])]
            path,stream=replay(client,session,0,route,tag)
            duck=stream['ducking']['critical']
            assert duck['active_trigger_voice_ids']==[] and duck['applied_multiplier']==1
            if not overflow:
                duck_reference=path.read_bytes()
            else:
                assert stream['voices_suppressed_by_emitter_limit']==1
                assert path.read_bytes()==duck_reference
                assert voices(client,session,23)['voices'][-1]['emitting']
            client.call('runtime.stop',dict(session_id=session))
        fixture.edit(set_component(LOOP,'AudioEmitter',profile | dict(max_presented_voices=1)),
                     set_component(CRITICAL,'AudioEmitter',profile | dict(asset=burst,loop=False)))

        fixture.edit(create(20,'Open side doorway'),set_component(20,'Transform',pose([2.15,2.6,0])),
            set_component(20,'AudioPortal',dict(half_extents=[.45,.6],gain=.9)),
            create(21,'Blocking wall'),set_component(21,'Transform',pose([-3.1,2.7,0])),
            set_component(21,'BoxCollider',dict(half_extents=[4.6,4,.1],motion='static',
                         mass=1,friction=.5,restitution=0)),
            set_component(21,'AcousticMaterial',dict(absorption=[.5]*3,transmission=[0]*3,
                         scattering=.5,enabled=True)),
            create(22,'Sending room'),set_component(22,'Transform',pose([0,2.6,-2])),
            set_component(22,'AudioRoom',rooms))
        wet_revision=fixture.revision
        report = client.call('world.audio.inspect',dict(revision=wet_revision,listener=uid(1)))
        returned, = report['room_returns']
        assert returned['entity'] == uid(22) and returned['portal_path']['visible_samples'] > 0
        for label,events in (('wet-control',[play(BURST,.3)]),
                             ('wet-overflow',[play(BURST,.3),play(BURST,2)])):
            session=start(client,wet_revision)
            path,stream=replay(client,session,0,[dict(ticks=45,sounds=events)],label)
            pcm=path.read_bytes()
            if label=='wet-control':
                wet_reference=pcm
                wet_samples=load_wave(path)
            else:
                assert pcm==wet_reference and stream['voices_suppressed_by_emitter_limit']==1
            assert stream['voices_started']==1
            client.call('runtime.stop',dict(session_id=session))
        fixture.edit(set_component(22,'AudioRoom',rooms | dict(portal_send=0)))
        revision=fixture.revision
        session=start(client,revision)
        path,_=replay(client,session,0,[dict(ticks=45,sounds=[play(BURST,.3)])],'remote-dry')
        dry=load_wave(path)
        first_late_sample=10*800*2
        assert max(abs(a-b) for a,b in zip(dry[first_late_sample:],
                    wet_samples[first_late_sample:],strict=True)) > 1e-8
        client.call('runtime.stop',dict(session_id=session))

    with owner('warm') as client:
        client.call('save.configure',dict(request_id=new_id(),expected_generation=0,root=native_path(slots,windows)))
        session=start(client,revision)
        prefix=[dict(ticks=5,sounds=[play(LOOP,.4),play(LOOP,2)])]
        _,stream=replay(client,session,0,prefix,'checkpoint-prefix')
        assert stream['voices_suppressed_by_emitter_limit']==1
        checkpoint=voices(client,session,5)
        try:
            client.call('runtime.step',dict(session_id=session,request_id=new_id(),expected_tick=5,ticks=1,
                                           sounds=[play(LOOP,.8),stop(999)]))
        except RpcError as error:
            assert error.code==-32040 and 'Sound voice is unknown' in str(error),error
        else:
            raise AssertionError('Invalid stop did not roll back the attempted play.')
        assert voices(client,session,5)==checkpoint
        write(client,session,5,'checkpoint')
        tail=[dict(ticks=2,sounds=[stop(1)]),dict(ticks=8,sounds=[play(LOOP,.5),play(CRITICAL,.2)])]
        warm,stream=replay(client,session,5,tail,'warm-tail')
        assert stream['voices_suppressed_by_emitter_limit']==1
        terminal=write(client,session,15,'warm-tail')
    with owner('cold') as client:
        client.call('save.configure',dict(request_id=new_id(),expected_generation=0,root=native_path(slots,windows)))
        session=new_id()
        client.call('save.load',dict(request_id=new_id(),configuration_generation=1,slot='checkpoint',
            expected_generation=1,revision=revision,expected_session_id=None,expected_tick=None,
            expected_gameplay_revision=None,new_session_id=session))
        assert voices(client,session,5)==checkpoint
        cold,stream=replay(client,session,5,tail,'cold-tail')
        assert stream['voices_suppressed_by_emitter_limit']==1 and cold.read_bytes()==warm.read_bytes()
        assert write(client,session,15,'cold-tail')==terminal
    return dict(replays=results,checkpoint=checkpoint,final_save_sha256=terminal)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--windows-interop',action='store_true',help='Use Windows paths for a native PE driven from WSL.')
    args=parser.parse_args()
    if args.output:
        args.output.mkdir(exist_ok=True)
        directory=Path(tempfile.mkdtemp(prefix='audio-emitter-concurrency-',dir=args.output))
        report=qualify(args.binary.resolve(),directory,args.windows_interop)
        (directory/'evidence.json').write_text(json.dumps(report,indent=2)+'\n')
    else:
        with tempfile.TemporaryDirectory(prefix='audio-emitter-concurrency-') as directory:
            qualify(args.binary.resolve(),Path(directory),args.windows_interop)


if __name__=='__main__':
    main()
