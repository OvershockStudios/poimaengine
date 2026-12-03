#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Author independent accepted and rejected limit controls on an imported hand."""

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'examples/hand-grip'), str(ROOT / 'tools/python')]

from author import inspect_section
from author_measured_pose import adjusted_rotation
from measure_pose import angular_distance, read_pose
from poima_client import WorldClient
from review_limits import resolve_node, review_limits


def qualify(rpc, args, world, native_path):
    rig = '00000000000000000000000000000001'
    asset = rpc('asset.import', dict(source=native_path(args.source)))['asset']
    nodes = {row['index']: row for row in inspect_section(rpc, asset, 'nodes')}
    neutral = dict(time=0)
    _, pose = read_pose(rpc, asset, {}, neutral, {})

    def track(selector, *keyframes):
        node = resolve_node(nodes, selector)
        keys = []
        for time, offsets in keyframes:
            rotation = pose[node]['rotation']
            for axis, degrees in offsets:
                rotation = adjusted_rotation(rotation, dict(axis=axis, degrees=degrees))
            keys.append(dict(time=time, rotation=rotation))
        return dict(node=node, keys=keys)

    def variant(name, finger, wrist):
        return dict(name=name, tracks=[
            track(args.wrist, (0, wrist)), track(args.finger, (0, finger)),
            track(args.neighbor, (0, []))])

    x, y = [1, 0, 0], [0, 1, 0]
    requested = [
        variant('Admitted grip diagnostic', [(x, 20)], [(y, 5)]),
        variant('Broken grip diagnostic', [(y, 35), (x, 65)], [(y, 45)]),
    ]
    if args.motion_clip:
        requested.append(dict(name='Transient fingertip fault', tracks=[
            track(args.finger, (0, []), (.1, [(x, 65)]), (.2, [])),
            track(args.wrist, (0, [])),
            track(args.neighbor, (0, [])),
        ]))
    cooked = rpc('asset.animation.author', dict(asset=asset, clips=requested))
    derived = cooked['asset']
    checks = [
        dict(joint=args.wrist, limits=dict(kind='swing_twist', swing_y=.4,
                                         swing_z=.3, twist_min=-.3, twist_max=.3)),
        dict(joint=args.finger, limits=dict(kind='hinge', minimum=-.1, maximum=.6)),
        dict(joint=args.neighbor, limits=dict(kind='hinge', minimum=-.1, maximum=.6)),
    ]
    profile = dict(rig=rig, asset=derived, wrist=args.wrist, neutral=neutral, joints=checks)
    (args.output / 'profile.json').write_text(json.dumps(profile, indent=2) + '\n')
    reports = {}
    def play(clip, playing=False, instantiate=False):
        revision = rpc('world.inspect', {})['revision']
        ops = [dict(op='component.set', id=rig, type='AnimationRig',
                    value=dict(asset=derived, clip=clip, time=0,
                               loop=False, playing=playing, speed=1))]
        if instantiate:
            ops.insert(0, dict(op='asset.instantiate', id=rig, asset=derived, name='Imported hands'))
        rpc('world.transact', dict(request_id=uuid.uuid4().hex, base_revision=revision, ops=ops))
    def inspect(**selection):
        authored = world.read_bytes()
        result = review_limits(rpc, **profile, **selection)
        assert world.read_bytes() == authored
        return result

    for label, clip in zip(('control', 'broken'), cooked['clips'][:2], strict=True):
        play(clip['index'], instantiate=label == 'control')
        result = inspect()
        wrist, finger, neighbor = result['joints']
        assert neighbor['status'] == 'within_limits'
        assert neighbor['degrees']['rotation'] < .0001
        if label == 'control':
            assert result['status'] == 'within_limits'
            assert abs(finger['degrees']['twist'] - 20) < .0001
            assert abs(wrist['degrees']['swing'] - 5) < .0001
        else:
            assert result['counts'] == dict(within_limits=1, outside_limits=2, indeterminate=0)
            assert finger['fit']['twist_clamped'] and finger['fit']['hinge_projected']
            assert wrist['fit']['swing_clamped']
            assert abs(finger['degrees']['swing'] - 35) < .0001
            assert abs(finger['degrees']['twist'] - 65) < .0001
            assert abs(wrist['degrees']['swing'] - 45) < .0001
        reports[label] = result
    for invalid in (
        dict(profile, asset=asset),
        dict(profile, ticks=241),
        dict(profile, joints=[dict(checks[1], joint=args.outside_wrist)]),
    ):
        try:
            review_limits(rpc, **invalid)
        except ValueError:
            pass
        else:
            raise AssertionError('An invalid asset or wrist mapping passed.')
    if args.motion_clip:
        clips = [row for row in inspect_section(rpc, asset, 'animations')
                 if row['name'] == args.motion_clip and row['duration'] > 0]
        if len(clips) != 1:
            raise ValueError('Select one original moving source clip.')
        play(clips[0]['index'], playing=True)
        original = inspect(ticks=24)
        start = original['samples'][0]['joints']
        assert any(angular_distance(a['local_rotation'], b['local_rotation']) > .01
                   for sample in original['samples'][1:]
                   for a, b in zip(start, sample['joints'], strict=True))
        reports['imported_motion'] = original

        play(cooked['clips'][2]['index'], playing=True)
        endpoint = inspect()
        transient = inspect(ticks=12)
        assert endpoint['status'] == 'within_limits'
        assert transient['samples'][0]['status'] == transient['samples'][-1]['status'] == 'within_limits'
        assert [row['tick'] for row in transient['samples']] == list(range(13))
        assert transient['status'] == 'outside_limits'
        assert transient['first_violation'] == dict(tick=4, node=resolve_node(nodes, args.finger),
                                                     name=args.finger)
        _, finger, neighbor = transient['joints']
        assert finger['peak_rotation']['tick'] == finger['peak_correction']['tick'] == 6
        assert abs(finger['peak_rotation']['degrees'] - 65) < .0001
        assert abs(finger['peak_correction']['degrees'] - (65 - .6 * 180 / math.pi)) < .0001
        for sample in transient['samples']:
            assert sample['joints'][2]['status'] == 'within_limits'
        assert neighbor['peak_rotation']['degrees'] < .0001
        compact = inspect(ticks=12, summary_only=True)
        interval = dict(first_tick=0, last_tick=12, tick_count=13,
                        tick_counts=dict(within_limits=8, outside_limits=5, indeterminate=0))
        assert compact == dict(interval, **{key: value for key, value in transient.items() if key != 'samples'})
        reports['transient'] = transient
        reports['transient_summary'] = compact
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', required=True)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--wrist', required=True)
    parser.add_argument('--finger', required=True)
    parser.add_argument('--neighbor', required=True)
    parser.add_argument('--outside-wrist', required=True)
    parser.add_argument('--motion-clip', help='Original moving clip for the extra sequence check')
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args()

    def native_path(path):
        path = str(path.resolve())
        return (subprocess.check_output(['wslpath', '-w', path], text=True, timeout=10).strip()
                if args.windows_interop else path)

    args.output.mkdir(parents=True)
    world = args.output / 'world.json'
    with ((args.output / 'native.jsonl').open('w', encoding='utf-8') as trace,
          WorldClient.open(args.binary, native_path(world)) as client):
        def rpc(method, params):
            result = client.call(method, params)
            trace.write(json.dumps(dict(method=method, params=params, result=result), allow_nan=False) + '\n')
            return result

        reports = qualify(rpc, args, world, native_path)
    (args.output / 'report.json').write_text(json.dumps(reports, indent=2, allow_nan=False) + '\n')
    print('Native checks caught the broken wrist and fingertip while admitting the control and neighbor.')
    if args.motion_clip:
        print(f"First transient violation at tick {reports['transient']['first_violation']['tick']}.")


if __name__ == '__main__':
    main()
