#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify authored sidechain ducking against native solo stems."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from audio_bus_meter_contract import Fixture, create, play, pose, set_component


def qualify(args, root):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/python'))
    from poima_client import RpcError, WorldClient, new_id

    with WorldClient.open(args.binary.resolve(), str(root / 'world.json'),
                          trace_directory=root / 'wire') as client:
        fixture = Fixture(client, root, False, new_id, RpcError)
        # Distinct periods make accidentally ducking dialogue or UI
        # observable even if the same attenuation is applied.
        assets = {bus: fixture.import_wav(bus, [round(9000 * math.sin(i * math.tau / period))
                                               for i in range(period)])
                  for bus, period in [('ambience', 137), ('dialogue', 89), ('ui', 53)]}
        operations = [create(1, 'Listener'), set_component(1, 'Transform', pose([0, 1, 0])),
                      dict(op='audio.buses.set', buses=dict(ambience=1, dialogue=1, ui=1))]
        for index, bus in [(10, 'ambience'), (11, 'dialogue'), (12, 'ui'),
                           (13, 'dialogue'), (14, 'dialogue')]:
            emitter = dict(asset=assets[bus], bus=bus, loop=True, gain=1, enabled=True)
            if index > 12 and not args.control:
                emitter['ducking'] = dict(target_bus='ambience', gain=.5 if index == 13 else .25)
            operations.extend([create(index, bus), set_component(index, 'Transform', pose([0, 1, -1])),
                               set_component(index, 'AudioEmitter', emitter)])
        fixture.edit(*operations)
        stems = [10, 11, 12]
        for index in stems:
            fixture.run(str(index), [play(index)], ticks=20)
        fixture.run('opt-out', [play(index) for index in stems], ticks=20)
        if not args.control:
            for invalid in [dict(target_bus='dialogue', gain=.5),
                            dict(target_bus='missing', gain=.5),
                            dict(target_bus='ambience', gain=1)]:
                try:
                    fixture.edit(set_component(11, 'AudioEmitter',
                                               dict(asset=assets['dialogue'], bus='dialogue', ducking=invalid, loop=True, gain=1, enabled=True)))
                except RpcError:
                    pass
                else:
                    raise AssertionError(invalid)
            # Keep these logical triggers muted so independently captured
            # dialogue and UI are observable alongside the ducked ambience.
            sequence = [dict(ticks=2), dict(ticks=2, sounds=[play(i) for i in stems] + [play(13, 0)]),
                        dict(ticks=2, sounds=[play(14, 0)]),
                        dict(ticks=2, sounds=[dict(op='stop', voice=5)]),
                        dict(ticks=12, sounds=[dict(op='stop', voice=4)])]
            fixture.run('ducked', None, ticks=20, sequence=sequence)
            expected = []
            multiplier = 1
            for frame in range(20 * 800):
                target = .25 if 3200 <= frame < 4800 else .5 if 1600 <= frame < 6400 else 1
                if multiplier > target:
                    multiplier = max(target, multiplier - 1 / 960)
                elif multiplier < target:
                    multiplier = min(target, multiplier + 1 / 7680)
                for sample in (2 * frame, 2 * frame + 1):
                    expected.append(fixture.pcm['10'][sample] * multiplier +
                                    fixture.pcm['11'][sample] + fixture.pcm['12'][sample])
            error = max(abs(a - b) for a, b in zip(fixture.pcm['ducked'], expected))
            fixture.rows['ducked']['max_pcm_error'] = error
            assert error < 1e-5, error
            fixture.run('active', None, ticks=6, sequence=sequence[:3])
            observed = fixture.rows['active']['result']['stream']['ducking']['ambience']
            assert observed == dict(applied_multiplier=.25, target_multiplier=.25,
                                    active_trigger_voice_ids=[4, 5]), observed
            final = fixture.rows['ducked']['result']['stream']['ducking']['ambience']
            assert final == dict(applied_multiplier=1, target_multiplier=1,
                                 active_trigger_voice_ids=[]), final
        assert client.call('session.close')['closed']
    assert client.transport.returncode == 0 and client.cleanup_error is None
    if args.baseline:
        baseline = json.loads(args.baseline.read_text())
        assert fixture.rows['opt-out']['wav_sha256'] == baseline['rows']['opt-out']['wav_sha256']
    (root / 'evidence.json').write_text(json.dumps(dict(rows=fixture.rows), indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--control', action='store_true')
    parser.add_argument('--baseline', type=Path)
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True)
        qualify(args, args.output.resolve())
    else:
        with tempfile.TemporaryDirectory(prefix='poima-audio-ducking-') as root:
            qualify(args, Path(root))


if __name__ == '__main__':
    main()
