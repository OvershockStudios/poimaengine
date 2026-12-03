#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reconstruct settled courier boot trajectories between native observations."""

import argparse
import json
import math
from pathlib import Path

from character_library_intake import LibraryOracle
from imported_character_contract import multiply, point, transform_matrix


def blend(a, b, fraction):
    return [x + (y-x)*fraction for x, y in zip(a, b, strict=True)]


def sole_vertices(oracle):
    candidates = []
    for node in (54, 55):
        mesh = oracle.meshes[oracle.nodes[node]['mesh']]
        for vertex, position in enumerate(mesh['positions']):
            weights = mesh['weights'][vertex]
            joints = mesh['joints'][vertex]
            total = sum(weights)
            terms = [(joint, weight/total) for joint, weight in zip(joints, weights) if weight]
            candidates.append(((node, vertex), None, position, terms))
    rest = model_markers(oracle, None, 0, candidates)
    sole = [row for row in candidates if rest[row[0]][1] <= .045]
    for node in (54, 55):
        candidates = [row for row in sole if row[0][0]==node]
        longitudinal = [rest[key][2] for key, *_ in candidates]
        rear, front = min(longitudinal), max(longitudinal)
        for key, _, position, terms in candidates:
            part = (rest[key][2]-rear)/(front-rear)
            region = 'heel' if part < .33 else 'toe' if part > .67 else 'sole'
            yield key, region, position, terms


def settled(rows, clip):
    return [(first, second) for first, second in zip(rows, rows[1:])
            if first['tick'] + 1 == second['tick'] and 'sole' in first and 'sole' in second
            and all(row['playback']['clip']==clip and row['playback']['transition'] is None
                    for row in (first, second))]


def crossing(a, b, extent_x, extent_z):
    """Return the portion of a segment projected inside the local tread top."""
    begin, end = 0., 1.
    for axis, extent in ((0, extent_x), (2, extent_z)):
        delta = b[axis]-a[axis]
        if abs(delta)<1e-10:
            if abs(a[axis])>extent:
                return None
            continue
        first, last = sorted(((-extent-a[axis])/delta, (extent-a[axis])/delta))
        begin, end = max(begin, first), min(end, last)
    return (begin, end) if begin <= end else None


def model_markers(oracle, clip, time, markers):
    _, _, matrices = oracle.pose(clip, time)
    palette = [multiply(matrices[joint], bind) for joint, bind in zip(oracle.skin['joints'], oracle.binds)]
    values = {}
    for key, _region, position, terms in markers:
        weighted = [(point(palette[joint], position), weight) for joint, weight in terms]
        values[key] = [sum(vertex[axis]*weight for vertex, weight in weighted) for axis in range(3)]
    return values


def inspect(trace, oracle, markers, offset, subdivisions):
    world = json.loads((trace/'world.json').read_text())
    rows = json.loads((trace/'observations.json').read_text())
    attachment = transform_matrix(**world['entities'][f'{400:032x}']['components']['Transform'])
    tread = world['entities'][f'{260:032x}']['components']['Transform']
    assert tread['rotation']==[0, 0, 0, 1], 'Review uses the authored axis-aligned tread.'
    ox, oy, oz = tread['position']
    depth, height, width = tread['scale']
    top = oy+height/2
    clip = 48
    duration = oracle.clips[clip]['duration']
    if not math.isfinite(offset) or abs(offset) >= duration:
        raise ValueError("Offset must be finite and shorter than the original clip.")
    intervals = settled(rows, clip)
    assert intervals, 'Capture consecutive settled running samples around the tread.'
    assert all(math.dist(first['actor'][:12], second['actor'][:12]) < 1e-5 for first, second in intervals)
    regions = {key: section for key, section, *_ in markers}
    worst = {}
    witness = {}
    errors = []
    for first, second in intervals:
        before = first['playback']['time']
        elapsed = (second['playback']['time']-before) % duration
        previous = None
        source = f'{first["tick"]}-{second["tick"]}'
        for sample in range(subdivisions+1):
            fraction = sample/subdivisions
            time = (before + elapsed*fraction + offset) % duration
            matrix = multiply(blend(first['actor'], second['actor'], fraction), attachment)
            poses = model_markers(oracle, clip, time, markers)
            measured = {}
            for marker, position in poses.items():
                x, y, z = point(matrix, position)
                measured[marker] = (x-ox, y-top, z-oz)
            if offset==0 and sample in (0, subdivisions):
                row = first if sample==0 else second
                for label, native in row['sole'].items():
                    key = tuple(map(int, label.split('/')))
                    if key in measured:
                        expected = point(matrix, poses[key])
                        errors.append(math.dist(expected, native['point']))
            if sample in (0, subdivisions//2) and offset==0:
                witness.setdefault(source, []).append(dict(fraction=fraction, phase_s=time, markers={
                    f'{node}/{vertex}': measured[(node,vertex)] for node,vertex in measured
                    if (node,vertex) in {(54,88),(54,116),(54,357),(54,361),(55,88),(55,357)}}))
            if previous is not None:
                for key, value in measured.items():
                    prior = previous[key]
                    inside = crossing(prior, value, depth/2, width/2)
                    if inside is None:
                        continue
                    lo, hi = inside
                    relative = [blend(prior, value, t) for t in (lo, hi)]
                    which = min(range(2), key=lambda index: relative[index][1])
                    coordinate = relative[which]
                    at = (sample-1+inside[which])/subdivisions
                    name = f'{key[0]}/{regions[key]}'
                    result = (coordinate[1], first['tick'], at, key[1], coordinate[0], coordinate[2])
                    worst[name] = min(worst.get(name,result), result)
            previous = measured
    if offset==0:
        assert errors and max(errors)<.0005, max(errors,default=None)
    minima = {region: dict(gap_m=gap, tick=tick, fraction=fraction, vertex=vertex,
                           forward_m=x, lateral_m=z)
              for region, (gap,tick,fraction,vertex,x,z) in worst.items()}
    return dict(offset_seconds=offset, samples_per_tick=subdivisions, marker_count=len(markers),
                covered_ticks=[intervals[0][0]['tick'],intervals[-1][1]['tick']],
                whole_tick_marker_error_m=max(errors,default=None), minima=minima,
                witness_axes=('tread_x_m','gap_m','tread_z_m'), witness=witness)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace',type=Path)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--offset',type=float,action='append')
    parser.add_argument('--subdivisions',type=int,default=16,choices=(4,8,16,32,64))
    args=parser.parse_args()
    oracle=LibraryOracle(args.source.read_bytes())
    markers=list(sole_vertices(oracle))
    results=[inspect(args.trace,oracle,markers,offset,args.subdivisions) for offset in (args.offset or [0.])]
    print(json.dumps(results,indent=2,allow_nan=False))
