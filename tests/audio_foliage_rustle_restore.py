#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify committed foliage rustle after reopening a save and optionally a detached game."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from audio_bus_meter_contract import Fixture, create, play, pose, set_component, uid
from gltf_fixture import glb, sphere

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/python'))
from poima_client import RpcError, WorldClient, new_id

CHECKPOINT = 12
FINAL = 29


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def qualify(args, root):
    binary = args.binary.resolve()
    root.mkdir(parents=True)
    owners, saves = {}, {}

    def native(path):
        if args.windows_interop:
            return subprocess.check_output(['wslpath','-w',str(path)],text=True).strip()
        return str(path)

    def cli(exe, *arguments):
        child = subprocess.run([str(exe),*arguments],capture_output=True,text=True,timeout=120)
        reply = json.loads(child.stdout)
        assert child.returncode == 0 and reply['status'] == 'ok', (arguments,reply,child.stderr)
        return reply['result']

    project = root / 'Authored project'
    cli(binary,'project','create',native(project),'--name','Foliage rustle continuation')
    manifest = project / 'project.poimaproject'

    @contextmanager
    def owner(label, *, game=None, slots=None):
        options = dict(trace_directory=root / (label+' wire'))
        if game:
            exe = game.parent / json.loads(game.read_bytes())['engine']['executable']
            if args.windows_interop:
                exe.chmod(exe.stat().st_mode|0o100)
            connection = WorldClient.open_game(exe,native(game),save_root=native(slots),**options)
        else:
            connection = WorldClient.open(binary,project=native(manifest),**options)
        with connection as client:
            pid = client.transport.process_id
            yield client
            assert client.call('session.close')['closed']
        owners[label] = dict(pid=pid,exit=client.transport.returncode)
        assert client.transport.returncode==0 and client.cleanup_error is None

    with owner('author') as client:
        fixture = Fixture(client, root,args.windows_interop,new_id,RpcError)
        fixture.revision = client.call('world.inspect')['revision']
        model = root / 'analytic-stem.glb'
        model.write_bytes(glb(*sphere(rings=6,segments=10)))
        mesh = client.call('asset.import',dict(source=native(model)))['asset']
        clip = fixture.import_wav('loop',[round(9000*math.sin(i*math.tau/137)) for i in range(137)])
        fixture.edit(create(100,'Listener'),set_component(100,'Transform',pose([0,1,0])),
                     create(101,'Emitter'),set_component(101,'Transform',pose([0,1,-1])),
                     create(102,'Stem'),set_component(102,'StaticMesh',dict(asset=mesh,primitive=0,visible=True,
                         foliage_motion=dict(root_y=0,tip_y=1,wind=dict(direction=[1,0],tip_m=.2,
                             period_ticks=60,wavelength_m=8)))),
                     dict(op='audio.buses.set',buses=dict(ambience=.7)),
                     set_component(101,'AudioEmitter',dict(asset=clip,gain=.8,loop=True,enabled=True,bus='ambience',
                         foliage_rustle=dict(stems=[uid(102)],onset_speed_m_s=.3,full_speed_m_s=.9,floor_gain=.2))))
        revision = fixture.revision
        assert client.call('world.dependencies')['needs_audio_foliage_rustle'] is True
    assert cli(binary,'project','inspect',native(manifest))['needs_audio_foliage_rustle'] is True

    def start(client, slots, game):
        if not game:
            client.call('save.configure',dict(request_id=new_id(),expected_generation=0,root=native(slots)))
            client.call('runtime.start',dict(session_id=new_id(),revision=revision))
        status = client.call('runtime.status')
        assert status['active'] and status['tick']==0 and status['authored_revision']==revision
        return status['session_id']

    def observation(client, session, tick):
        params = dict(session_id=session,tick=tick)
        audio = client.call('runtime.audio.inspect',params | dict(listener=uid(100)))
        source, = [row for row in audio['sources'] if row['entity']==uid(101)]
        voice, = client.call('runtime.audio.voices',params)['voices']
        assert audio['tick']==tick and voice['voice']==1 and voice['emitting']
        assert voice['clip_frame']==(tick*800)%137
        # Foliage stores the local tip displacement in its float draw record.
        def packed_tip(index):
            return struct.unpack('<f',struct.pack('<f',.2*math.sin(math.tau*index/60)))[0]
        speed = 60*abs(packed_tip(tick)-packed_tip(tick-1))
        gain = .2+.8*min(1,max(0,(speed-.3)/.6))
        assert abs(source['foliage_rustle']['rms_speed_m_s']-speed)<1e-5
        assert abs(source['foliage_rustle']['gain']-gain)<1e-6
        assert abs(source['effective_gain']-.8*.7*gain)<1e-6
        return dict(foliage=source['foliage_rustle'],bus_gain=source['bus_gain'],
                    effective_gain=source['effective_gain'],voice=voice)

    def save(client, session, slots, name, tick):
        receipt = client.call('save.write',dict(request_id=new_id(),configuration_generation=1,slot=name,
            expected_generation=0,session_id=session,expected_tick=tick,expected_gameplay_revision=0,
            expected_structure_revision=0))
        payload, = (slots / ('slot-'+name)).glob('p-*.bin')
        assert digest(payload)==receipt['sha256']
        assert json.loads(payload.read_bytes())['snapshot']['payload']['tick']==tick
        saves[slots.name+'/'+name] = receipt['sha256']
        return receipt['sha256']

    def play_to(client, session, label, begin, end):
        segment = dict(ticks=end-begin)
        if begin==0:
            segment['sounds'] = [play(101)]
        path = root/(label+'.wav')
        reply = client.call('runtime.audio.replay',dict(request_id=new_id(),session_id=session,
            expected_tick=begin,listener=uid(100),sequence=[segment],path=native(path)))
        assert reply['success'] and reply['tick']==end
        assert reply['capture']['frames']==(end-begin)*800 and digest(path)==reply['capture']['sha256']
        return reply['capture']['sha256']

    def restore_pair(label, *, game=None):
        slots = root/(label+' slots')
        slots.mkdir()
        with owner(label+' warm',game=game,slots=slots) as client:
            session = start(client,slots,game)
            play_to(client,session,label+' onset',0,CHECKPOINT)
            checkpoint = observation(client,session,CHECKPOINT)
            save(client,session,slots,'checkpoint',CHECKPOINT)
            expected = play_to(client,session,label+' warm continuation',CHECKPOINT,FINAL)
            terminal = observation(client,session,FINAL)
            expected_save = save(client,session,slots,'warm-end',FINAL)
        with owner(label+' cold',game=game,slots=slots) as client:
            previous = start(client,slots,game)
            session = new_id()
            reply = client.call('save.load',dict(request_id=new_id(),configuration_generation=1,
                slot='checkpoint',expected_generation=1,revision=revision,expected_session_id=previous,
                expected_tick=0,expected_gameplay_revision=0,expected_structure_revision=0,new_session_id=session))
            assert reply['tick']==CHECKPOINT and reply['session_id']==session and not reply['source_stale']
            assert observation(client,session,CHECKPOINT)==checkpoint
            assert play_to(client,session,label+' cold continuation',CHECKPOINT,FINAL)==expected
            assert observation(client,session,FINAL)==terminal
            assert save(client,session,slots,'cold-end',FINAL)==expected_save
        assert owners[label+' warm']['pid']!=owners[label+' cold']['pid']
        return dict(checkpoint=checkpoint,terminal=terminal,pcm_sha256=expected,terminal_save_sha256=expected_save)

    authored = restore_pair('authored')
    previous = None
    if args.previous_binary:
        earlier = args.previous_binary.resolve()
        child = subprocess.run([str(earlier),'project','inspect',native(manifest)],
                               capture_output=True,text=True,timeout=120)
        reply = json.loads(child.stdout)
        assert child.returncode==4 and reply['status']=='error', reply
        assert any(row['message']=='Unknown field: foliage_rustle' for row in reply['diagnostics']), reply
        previous = dict(binary_sha256=digest(earlier),exit=child.returncode,reply=reply)
    detached = None
    if args.runtime_root:
        runtime = args.runtime_root.resolve()
        staged = root/'Initial export'
        bundle = root/'Relocated game'
        hidden = root/'Hidden source'
        cli(binary,'project','build',native(manifest),'--output',native(staged),'--runtime',native(runtime))
        staged.rename(bundle)
        project.rename(hidden)
        game = bundle/'game.json'
        executable = bundle/json.loads(game.read_bytes())['engine']['executable']
        if args.windows_interop:
            executable.chmod(executable.stat().st_mode|0o100)
        assert digest(executable)==digest(binary)
        before = {p.relative_to(bundle):digest(p) for p in bundle.rglob('*') if p.is_file()}
        try:
            assert cli(executable,'game','inspect',native(game))['needs_audio_foliage_rustle'] is True
            descriptor = bundle/'runtime/runtime.json'
            assert descriptor.read_bytes()==(runtime/'runtime.json').read_bytes()
            assert json.loads(descriptor.read_bytes())['features']['audio_foliage_rustle'] is True
            detached = restore_pair('detached',game=game)
            assert detached['pcm_sha256']==authored['pcm_sha256']
            assert detached['checkpoint']==authored['checkpoint']
            assert detached['terminal']==authored['terminal']
            detached['manifest_sha256']=digest(game)
            detached['runtime_sha256']=digest(descriptor)
            assert not project.exists() and not staged.exists()
            assert before=={p.relative_to(bundle):digest(p) for p in bundle.rglob('*') if p.is_file()}
        finally:
            hidden.rename(project)

    (root/'evidence.json').write_text(json.dumps(dict(binary_sha256=digest(binary),owners=owners,
        saves=saves,authored=authored,previous_reader=previous,detached=detached),indent=2)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--runtime-root',type=Path)
    parser.add_argument('--previous-binary',type=Path,help='Earlier executable without foliage rustle support')
    parser.add_argument('--windows-interop',action='store_true')
    args = parser.parse_args()
    if args.output:
        qualify(args,args.output.resolve())
    else:
        with tempfile.TemporaryDirectory(prefix='poima-foliage-restore-') as root:
            qualify(args,Path(root)/'qualification')


if __name__=='__main__':
    main()
