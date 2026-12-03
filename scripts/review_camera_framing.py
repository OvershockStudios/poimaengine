#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Summarize labeled world-space samples against a rigid player-camera frustum."""
import argparse
import json
import math
from pathlib import Path
from review_grip_motion import frame


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def review(data):
    if not isinstance(data, dict):
        raise ValueError('Input must be an object.')
    if data.get('format') != 'poima.camera-framing.samples.v1':
        raise ValueError('Expected poima.camera-framing.samples.v1.')
    samples = data.get('samples')
    if not isinstance(samples, list) or not samples:
        raise ValueError('Samples must be nonempty.')
    results = []
    seen = set()
    for sample in samples:
        if not isinstance(sample, dict):
            raise ValueError('Each sample must be an object.')
        tick, phase = sample['tick'], sample['phase']
        if type(tick) is not int or tick < 0 or tick in seen or not isinstance(phase, str) or not phase:
            raise ValueError('Ticks must be unique nonnegative integers and phases nonempty strings.')
        seen.add(tick)
        origin, axes = frame(sample['camera_world'], rigid=True)
        lens = sample['lens']
        fov, aspect, near, far = (lens[k] for k in ('vertical_fov_degrees', 'aspect', 'near', 'far'))
        if not all(number(x) for x in (fov, aspect, near, far)) or not (0 < fov < 180 and aspect > 0 and 0 < near < far):
            raise ValueError('Invalid perspective lens.')
        tangent = math.tan(math.radians(fov) / 2)
        groups = sample['groups']
        if not isinstance(groups, dict) or not groups:
            raise ValueError('Groups must be nonempty.')
        row = {'tick': tick, 'phase': phase, 'groups': {}}
        for label, points in groups.items():
            if not isinstance(label, str) or not label or not isinstance(points, list) or not points:
                raise ValueError('Each labeled group must contain points.')
            counts = dict(near=0, far=0, left=0, right=0, top=0, bottom=0, inside=0)
            for point in points:
                if not isinstance(point, list) or len(point) != 3 or not all(number(x) for x in point):
                    raise ValueError('Points must be finite world-space triples.')
                delta = [a-b for a, b in zip(point, origin)]
                x, y, z = (math.fsum(a*b for a, b in zip(axis, delta)) for axis in axes)
                depth = -z
                outside = {'near': depth < near, 'far': depth > far,
                           'left': x < -depth*tangent*aspect, 'right': x > depth*tangent*aspect,
                           'bottom': y < -depth*tangent, 'top': y > depth*tangent}
                for key, value in outside.items():
                    counts[key] += value
                counts['inside'] += not any(outside.values())
            row['groups'][label] = {'sample_count': len(points), 'plane_outside': {k: counts[k] for k in ('near','far','left','right','top','bottom')},
                                    'inside_count': counts['inside'], 'inside_fraction': counts['inside']/len(points)}
        results.append(row)
    return {'format': 'poima.camera-framing.report.v1', 'visibility': 'frustum_only_not_occlusion', 'samples': results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    try:
        result = review(json.loads(args.input.read_text(encoding='utf-8')))
        output = json.dumps(result, indent=2, allow_nan=False) + '\n'
        if args.output:
            args.output.write_text(output, encoding='utf-8')
        else:
            print(output, end='')
    except (ValueError, KeyError, TypeError, OSError, json.JSONDecodeError) as exc:
        parser.exit(2, f'framing review: {exc}\n')


if __name__ == '__main__':
    main()
