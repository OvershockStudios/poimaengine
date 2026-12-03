#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify paired interior and exterior ambience against recorded stereo stems."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile

from audio_bus_meter_contract import Fixture, create, load_wave, play, pose, set_component, uid
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/python"))
from poima_client import RpcError, WorldClient, new_id

OUTSIDE, INSIDE, ROOM, OVERLAP = 2, 3, 4, 5
TICKS = ((4, 1.3), (1, 1.0), (1, .85), (1, .5), (1, .2), (3, 0.),
         (1, .4), (1, .8), (3, 1.3), (1, .6), (3, 0.))
CHECKPOINT = 7
PERIODS = (137, 293)
FRAMES = 800


def motion(x):
    return dict(entity=uid(1), position=[x,1,0],rotation=[0,0,0,1],duration_ticks=1)


def sequence(*sources, ticks=TICKS):
    result=[dict(ticks=count,motions=[motion(x)]) for count,x in ticks]
    if sources:
        result[0]['sounds']=[play(source) for source in sources]
    return result


def inside_power(x):
    # Room local Z is world X after a 90-degree Y rotation. The other faces
    # remain further away throughout this route.
    phase=max(0.,1.-abs(x))
    return phase*phase*(3.-2.*phase)


def qualify(binary, root):
    world=root/'world.json'
    slots=root/'saves'
    slots.mkdir()
    capture_results={}

    @contextmanager
    def owner(label):
        with WorldClient.open(binary,str(world),trace_directory=root/(label+'-wire')) as client:
            yield client
            assert client.call('session.close')['closed']
        assert client.transport.returncode==0 and client.cleanup_error is None

    def start(client, revision):
        session=new_id()
        client.call('runtime.start',dict(session_id=session,revision=revision))
        return session

    def replay(client,session,tick,segments,label):
        path=root/(label+'.wav')
        params=dict(session_id=session,request_id=new_id(),expected_tick=tick,listener=uid(1),
                    sequence=segments,path=str(path))
        result=client.call('runtime.audio.replay',params)
        assert result['success'] and result['capture']['frames']==FRAMES*sum(s['ticks'] for s in segments)
        assert result['capture']['sha256']==hashlib.sha256(path.read_bytes()).hexdigest()
        assert client.call('runtime.audio.replay',params)==result | dict(replayed=True)
        capture_results[label]=result['capture']['sha256']
        return path,result

    def state(client,session,tick):
        params=dict(session_id=session,tick=tick)
        observed=client.call('runtime.audio.inspect',params | dict(listener=uid(1)))
        assert observed['listener_room']['entity']==uid(OVERLAP),observed.get('listener_room')
        rows={source['entity']:source['listener_room_gain'] for source in observed['sources']}
        voices=client.call('runtime.audio.voices',params)['voices']
        return rows,voices

    def write(client,session,tick,slot):
        return client.call('save.write',dict(request_id=new_id(),configuration_generation=1,slot=slot,
           expected_generation=0,session_id=session,expected_tick=tick,expected_gameplay_revision=0,
           expected_structure_revision=0))['sha256']

    with owner('author-and-reference') as client:
        fixture=Fixture(client,root,False,new_id,RpcError)
        discovery=client.call('world.describe.select',dict(components=['AudioEmitter'],sections=['audio_listener_room_gain']))
        assert discovery['sections']['audio_listener_room_gain']['available']
        assert 'listener_room_gain' in discovery['components']['AudioEmitter']['properties']
        clips=[fixture.import_wav(f'tone-{period}',
            [round(9000*math.sin(i*math.tau/period)) for i in range(period)]) for period in PERIODS]
        sources=[dict(asset=clip,gain=.6,loop=True,enabled=True) for clip in clips]
        rotated=pose([0,1,0]) | dict(rotation=[0,math.sqrt(.5),0,math.sqrt(.5)])
        geometry=dict(half_extents=[2,2,1],decay_seconds=1,high_frequency_decay_seconds=.5,
                      wet_gain=0,listener_fade_m=1)
        room_priority=dict(half_extents=[4,4,4],decay_seconds=.6,high_frequency_decay_seconds=.3,
                           wet_gain=0,priority=9)
        fixture.edit(create(1,'Walking listener'),set_component(1,'Transform',pose([1.3,1,0])),
            set_component(1,'BoxCollider',dict(motion='kinematic',half_extents=[.05]*3,mass=1,friction=.5,restitution=0)),
            create(ROOM,'Rotated hall fade'),set_component(ROOM,'Transform',rotated),
            set_component(ROOM,'AudioRoom',geometry),
            create(OVERLAP,'Higher priority acoustic room'),set_component(OVERLAP,'Transform',pose([0,1,0])),
            set_component(OVERLAP,'AudioRoom',room_priority),
            create(OUTSIDE,'Outside reference') | dict(parent=uid(1)),
            set_component(OUTSIDE,'Transform',pose([-1,0,-2])),
            set_component(OUTSIDE,'AudioEmitter',sources[0]),
            create(INSIDE,'Inside reference') | dict(parent=uid(1)),
            set_component(INSIDE,'Transform',pose([1,0,-2])),
            set_component(INSIDE,'AudioEmitter',sources[1]))
        for label,cue in (('outside-stem',OUTSIDE),('inside-stem',INSIDE)):
            session=start(client,fixture.revision)
            _,result=replay(client,session,0,sequence(cue),label)
            assert result['stream']['voices_started']==1
            client.call('runtime.stop',dict(session_id=session))

        inside_rule=dict(room=uid(ROOM),side='inside')
        for invalid in (
            dict(listener_room_gain=inside_rule | dict(room=uid(99))),
            dict(listener_room_gain=inside_rule | dict(room=uid(OVERLAP))),
            dict(listener_room_gain=inside_rule | dict(side='either')),
            dict(listener_room_gain=inside_rule,loop=False),
            dict(listener_room_gain=inside_rule,listener_depth_gain=dict(onset_depth_m=0,full_depth_m=.5)),
        ):
            before=fixture.revision
            try:
                fixture.edit(set_component(INSIDE,'AudioEmitter',sources[1] | invalid))
            except RpcError as error:
                assert error.code==-32602,error
            else:
                raise AssertionError(('Unsupported listener-room binding accepted',invalid))
            assert client.call('world.inspect')['revision']==before
        fixture.edit(set_component(OUTSIDE,'AudioEmitter',sources[0] | dict(listener_room_gain=inside_rule | dict(side='outside'))),
                     set_component(INSIDE,'AudioEmitter',sources[1] | dict(listener_room_gain=inside_rule)))
        revision=fixture.revision
        assert client.call('world.dependencies')['needs_audio_listener_room_gain']
        session=start(client,revision)
        _,result=replay(client,session,0,sequence(OUTSIDE,INSIDE),'paired')
        assert result['stream']['voices_started']==2
        end=sum(count for count,_ in TICKS)
        final=state(client,session,end)
        assert [v['clip_frame'] for v in final[1]]==[end*FRAMES%period for period in PERIODS]
        assert final[0][uid(INSIDE)]['target_gain']==1 and final[0][uid(OUTSIDE)]['target_gain']==0

    paired,outside,inside=[load_wave(root/(name+'.wav')) for name in ('paired','outside-stem','inside-stem')]
    targets=[0.] + [inside_power(x) for count,x in TICKS for _ in range(count)]
    assert len(paired)==len(outside)==len(inside)==end*FRAMES*2
    maximum=linear_gain_error=0.
    for frame in range(end*FRAMES):
        tick,offset=divmod(frame,FRAMES)
        previous,target=targets[tick:tick+2]
        phase=(offset+1)/FRAMES
        power=previous+(target-previous)*phase
        linear_outside=(1-phase)*math.sqrt(1-previous)+phase*math.sqrt(1-target)
        linear_inside=(1-phase)*math.sqrt(previous)+phase*math.sqrt(target)
        for index in (frame*2,frame*2+1):
            predicted=outside[index]*math.sqrt(1.-power)+inside[index]*math.sqrt(power)
            linear=outside[index]*linear_outside+inside[index]*linear_inside
            maximum=max(maximum,abs(paired[index]-predicted))
            linear_gain_error=max(linear_gain_error,abs(paired[index]-linear))
    assert maximum<5e-7 and linear_gain_error>1e-4,(maximum,linear_gain_error)
    assert paired[:8*FRAMES]==outside[:8*FRAMES]
    # Dry again after leaving, with both original handles still alive.
    assert paired[28*FRAMES:32*FRAMES]==outside[28*FRAMES:32*FRAMES]
    assert paired[-2*FRAMES:]==inside[-2*FRAMES:]

    with owner('warm') as client:
        client.call('save.configure',dict(request_id=new_id(),expected_generation=0,root=str(slots)))
        session=start(client,revision)
        replay(client,session,0,sequence(OUTSIDE,INSIDE,ticks=TICKS[:4]),'before-save')
        checkpoint=state(client,session,CHECKPOINT)
        for cue in (OUTSIDE,INSIDE):
            sample=checkpoint[0][uid(cue)]
            assert abs(sample['power']-.5)<1e-7 and abs(sample['target_gain']-math.sqrt(.5))<1e-7
            assert abs(sample['edge_distance_m']-.5)<1e-7 and sample['room']==uid(ROOM)
        assert [v['clip_frame'] for v in checkpoint[1]]==[CHECKPOINT*FRAMES%period for period in PERIODS]
        assert state(client,session,CHECKPOINT)==checkpoint  # Pause and inspect without advancing.
        write(client,session,CHECKPOINT,'checkpoint')
        warm,_=replay(client,session,CHECKPOINT,sequence(ticks=TICKS[4:]),'warm-tail')
        terminal=write(client,session,end,'warm-tail')
    with owner('cold') as client:
        client.call('save.configure',dict(request_id=new_id(),expected_generation=0,root=str(slots)))
        restored=new_id()
        client.call('save.load',dict(request_id=new_id(),configuration_generation=1,slot='checkpoint',
            expected_generation=1,revision=revision,expected_session_id=None,expected_tick=None,
            expected_gameplay_revision=None,new_session_id=restored))
        assert state(client,restored,CHECKPOINT)==checkpoint
        cold,_=replay(client,restored,CHECKPOINT,sequence(ticks=TICKS[4:]),'cold-tail')
        assert cold.read_bytes()==warm.read_bytes()
        assert write(client,restored,end,'cold-tail')==terminal
    return dict(maximum_stereo_error=maximum,linear_gain_error=linear_gain_error,
                checkpoint=checkpoint,captures=capture_results,
                final_save_sha256=terminal)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if args.output:
        args.output.mkdir(exist_ok=True)
        directory=Path(tempfile.mkdtemp(prefix='listener-room-gain-',dir=args.output))
        report=qualify(args.binary.resolve(),directory)
        (directory/'evidence.json').write_text(json.dumps(report,indent=2)+chr(10))
    else:
        with tempfile.TemporaryDirectory(prefix='listener-room-gain-') as directory:
            qualify(args.binary.resolve(),Path(directory))


if __name__=='__main__':
    main()
