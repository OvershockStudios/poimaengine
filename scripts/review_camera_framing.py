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


def project(x, y, half_width, half_height, viewport):
    if not all(math.isfinite(value) and value > 0 for value in (half_width, half_height)):
        raise ValueError('Camera projection extents must be finite and positive.')
    width, height = viewport
    # Plane tests already excluded offscreen points. Limit roundoff at the edges.
    horizontal = min(1., max(0., (x / half_width + 1) / 2))
    vertical = min(1., max(0., (1 - y / half_height) / 2))
    return horizontal * width, vertical * height


def review(data, *, viewport=None):
    if viewport is not None and (
            not isinstance(viewport, (tuple, list)) or len(viewport) != 2
            or any(type(size) is not int or not 0 < size <= 2**53 - 1 for size in viewport)):
        raise ValueError('Viewport needs two positive pixel dimensions representable exactly as floats.')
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
            minimum = maximum = None
            for point in points:
                if not isinstance(point, list) or len(point) != 3 or not all(number(x) for x in point):
                    raise ValueError('Points must be finite world-space triples.')
                delta = [a-b for a, b in zip(point, origin)]
                x, y, z = (math.fsum(a*b for a, b in zip(axis, delta)) for axis in axes)
                depth = -z
                half_height = depth*tangent
                half_width = half_height*aspect
                outside = {'near': depth < near, 'far': depth > far,
                           'left': x < -half_width, 'right': x > half_width,
                           'bottom': y < -half_height, 'top': y > half_height}
                for key, value in outside.items():
                    counts[key] += value
                inside = not any(outside.values())
                counts['inside'] += inside
                if inside and viewport is not None:
                    pixel = project(x, y, half_width, half_height, viewport)
                    minimum = pixel if minimum is None else tuple(map(min, minimum, pixel))
                    maximum = pixel if maximum is None else tuple(map(max, maximum, pixel))
            group = {'sample_count': len(points), 'plane_outside': {k: counts[k] for k in ('near','far','left','right','top','bottom')},
                     'inside_count': counts['inside'], 'inside_fraction': counts['inside']/len(points)}
            if viewport is not None:
                group['projected_bounds_px'] = None if minimum is None else {
                    'min': list(minimum), 'max': list(maximum),
                    'width': maximum[0] - minimum[0], 'height': maximum[1] - minimum[1]}
            row['groups'][label] = group
        results.append(row)
    report = {'format': 'poima.camera-framing.report.v1', 'visibility': 'frustum_only_not_occlusion', 'samples': results}
    if viewport is not None:
        report['format'] = 'poima.camera-framing.report.v2'
        report['viewport_px'] = dict(width=viewport[0], height=viewport[1])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--viewport', nargs=2, type=int, metavar=('WIDTH', 'HEIGHT'),
                        help='Also report in-frustum sample bounds for this viewport in pixels.')
    args = parser.parse_args()
    try:
        result = review(json.loads(args.input.read_text(encoding='utf-8')), viewport=args.viewport)
        output = json.dumps(result, indent=2, allow_nan=False) + '\n'
        if args.output:
            args.output.write_text(output, encoding='utf-8')
        else:
            print(output, end='')
    except (ValueError, KeyError, TypeError, OSError, json.JSONDecodeError) as exc:
        parser.exit(2, f'framing review: {exc}\n')


if __name__ == '__main__':
    main()
