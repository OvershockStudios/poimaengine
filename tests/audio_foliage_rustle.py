#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check committed foliage wind modulation through native offline stereo."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from audio_bus_meter_contract import Fixture, create, play, pose, set_component, uid
from gltf_fixture import glb, sphere


def qualify(binary, root):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/python'))
    from poima_client import RpcError, WorldClient, new_id

    with WorldClient.open(binary, str(root / 'world.json'), trace_directory=root / 'wire') as owner:
        fixture = Fixture(owner, root, False, new_id, RpcError)
        model_path = root / 'analytic-stem.glb'
        model_path.write_bytes(glb(*sphere(rings=6, segments=10)))
        model = owner.call('asset.import', dict(source=str(model_path)))['asset']
        clip = fixture.import_wav('test-tone', [round(9000 * math.sin(i * math.tau / 137))
                                               for i in range(137)])
        emitter = dict(asset=clip, loop=True, gain=1, enabled=True)
        wind = dict(direction=[1,0], tip_m=.2, period_ticks=60, wavelength_m=8)
        mesh = dict(asset=model, primitive=0, visible=True,
                    foliage_motion=dict(root_y=0,tip_y=1,wind=wind))
        rule = dict(stems=[uid(100)], onset_speed_m_s=.3, full_speed_m_s=.9, floor_gain=.2)
        fixture.edit(create(1,'Listener'), set_component(1,'Transform',pose([0,1,0])),
                     create(10,'Cue'), set_component(10,'Transform',pose([0,1,-1])),
                     set_component(10,'AudioEmitter',emitter), create(100,'Wind-driven stem'),
                     set_component(100,'StaticMesh',mesh))
        sequence = [dict(ticks=120, sounds=[play(10)])]
        fixture.run('stock', None, ticks=120, sequence=sequence)
        bind = emitter | dict(foliage_rustle=rule)
        try:
            fixture.edit(set_component(10,'AudioEmitter',emitter | dict(foliage_rustle=rule | dict(stems=[uid(100)]*2))))
        except RpcError as error:
            assert 'distinct' in error.message, error
        else:
            raise AssertionError('Duplicate stems accepted')
        fixture.edit(set_component(10,'AudioEmitter',bind))
        assert owner.call('world.describe')['audio_foliage_rustle']['available'] is True
        fixture.run('coupled', None, ticks=120, sequence=sequence)
        def expected_speed(tick):
            return 60 * abs(.2 * math.sin(math.tau * tick / 60) -
                            .2 * math.sin(math.tau * (tick-1) / 60))
        def target(tick):
            fraction = min(1, max(0, (expected_speed(tick) - .3) / .6))
            return .2 + .8 * fraction
        oracle = []
        for frame in range(120 * 800):
            tick, i = divmod(frame, 800)
            gain = target(tick) + (target(tick+1) - target(tick)) * (i+1) / 800
            oracle.extend(sample * gain for sample in fixture.pcm['stock'][2*frame:2*frame+2])
        max_error = max(abs(a-b) for a,b in zip(oracle,fixture.pcm['coupled'],strict=True))
        assert max_error < 1e-5, max_error
        assert fixture.rows['coupled']['result']['stream']['voices_started'] == 1
        assert fixture.rows['coupled']['voices']['voices'][0]['clip_frame'] == (120*800)%137

        session = new_id()
        owner.call('runtime.start',dict(session_id=session,revision=fixture.revision))
        owner.call('runtime.step',dict(session_id=session,request_id=new_id(),expected_tick=0,ticks=15))
        params = dict(session_id=session,tick=15,listener=uid(1))
        sample = owner.call('runtime.audio.inspect',params)['sources'][0]['foliage_rustle']
        assert owner.call('runtime.audio.inspect',params)['sources'][0]['foliage_rustle'] == sample
        assert sample['stems'][0]['entity'] == uid(100)
        assert abs(sample['stems'][0]['speed_m_s'] - expected_speed(15)) < 1e-5
        assert abs(sample['gain'] - target(15)) < 1e-6
        owner.call('runtime.stop',dict(session_id=session))
        still = mesh | dict(foliage_motion=mesh['foliage_motion'] | dict(wind=wind | dict(tip_m=0)))
        fixture.edit(set_component(100,'StaticMesh',still))
        fixture.run('still', None, ticks=120, sequence=sequence)
        assert fixture.rows['still']['result']['stream']['voices_started'] == 1
        assert max(abs(a*.2 - b) for a,b in zip(fixture.pcm['stock'],fixture.pcm['still'],strict=True)) < 1e-6
        owner.call('session.close')
    assert owner.transport.returncode == 0 and owner.cleanup_error is None
    (root / 'evidence.json').write_text(json.dumps(dict(max_pcm_error=max_error,motion_sample=sample,
        cases=fixture.rows),indent=2)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True)
        qualify(args.binary.resolve(),args.output.resolve())
    else:
        with tempfile.TemporaryDirectory(prefix='poima-foliage-rustle-') as root:
            qualify(args.binary.resolve(),Path(root))


if __name__ == '__main__':
    main()
