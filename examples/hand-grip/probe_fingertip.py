#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Select a distal finger surface from cooked skin weights and probe a planar handle."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import subprocess
import sys

from author import inspect_section
from fit_planar import (
    FIT, HOLDOUT, add, bary, cross, digest, dot, index, mul, paged, required,
    signed_sample, sub, triangle_normal, unit, vector,
)
from measure_pose import descendant, matches, read_pose

SAMPLES = ((1, 0, 0), (0, 1, 0), (0, 0, 1), (0.5, 0.5, 0),
           (0, 0.5, 0.5), (0.5, 0, 0.5), FIT, *HOLDOUT)


def bounded(value, low, high, label):
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(f'{label} must be between {low} and {high}')
    return value


def unique(rows, selector, label):
    found = matches(rows, selector)
    if len(found) != 1:
        raise ValueError(f'{label} must resolve to one cooked node')
    return found[0]


def select_patch(triangles, vertices, distal_slots, facing, minimum_weight,
                 tip_axis, tip_depth):
    """Return the edge-connected distal patch, seeded at its distal-most face."""
    candidates = {}
    for triangle in triangles:
        ids = triangle['vertices']
        rows = [vertices[i] for i in ids]
        if any(math.fsum(w for j, w in zip(row['joints'], row['weights'], strict=True)
                         if j in distal_slots) < minimum_weight for row in rows):
            continue
        points = [row['world_position'] for row in rows]
        try:
            normal = triangle_normal(points, 'Cooked finger triangle')
        except ValueError:
            continue
        alignment = dot(normal, facing)
        if alignment >= 0.5:
            candidates[triangle['index']] = (ids, dot(bary(points, FIT), tip_axis), alignment)
    if not candidates:
        raise ValueError('No outward-facing weighted distal triangles at the declared thresholds')
    seed = max(candidates, key=lambda i: (*candidates[i][1:], -i))
    edges = defaultdict(list)
    by_face = {}
    for ordinal, (ids, position, _) in candidates.items():
        if candidates[seed][1] - position <= tip_depth:
            by_face[ordinal] = [tuple(sorted((a, b))) for a, b in zip(ids, ids[1:] + ids[:1], strict=True)]
            for edge in by_face[ordinal]:
                edges[edge].append(ordinal)
    visited = {seed}
    pending = [seed]
    while pending:
        for edge in by_face[pending.pop()]:
            for neighbor in edges[edge]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    pending.append(neighbor)
    return [(ordinal, candidates[ordinal][0]) for ordinal in sorted(visited)]


def handle_face(handle):
    required(handle, 'center', 'normal', 'tangent', 'half_extents', 'tolerance')
    center = vector(handle['center'], 3, 'Handle center')
    n = unit(vector(handle['normal'], 3, 'Handle outward normal'), 'Handle outward normal')
    u = unit(vector(handle['tangent'], 3, 'Handle tangent'), 'Handle tangent')
    if abs(dot(n, u)) > 1e-6:
        raise ValueError('Handle tangent must be perpendicular to its normal')
    width, height = vector(handle['half_extents'], 2, 'Handle half extents', 10)
    bounded(width, 1e-5, 10, 'Handle half width')
    bounded(height, 1e-5, 10, 'Handle half height')
    tolerance = bounded(handle['tolerance'], 1e-6, .01, 'Contact tolerance')
    v = cross(n, u)
    a, b, c, d = [add(center, add(mul(u, x), mul(v, y)))
                  for x, y in ((-width, -height), (width, -height),
                               (width, height), (-width, height))]
    return ((a, b, c), (a, c, d)), n, tolerance


def probe_patch(patch, vertices, handle):
    target, normal, tolerance = handle_face(handle)
    samples = []
    counts = dict(separated=0, touching=0, overlap=0, outside_face=0)
    gaps = []
    for ordinal, ids in patch:
        points = [vertices[i]['world_position'] for i in ids]
        for weights in SAMPLES:
            point = bary(points, weights)
            gap = signed_sample(point, target, normal)
            if gap is None:
                state = 'outside_face'
            else:
                gaps.append(gap)
                state = ('overlap' if gap < -tolerance else
                         'separated' if gap > tolerance else 'touching')
            counts[state] += 1
            samples.append(dict(triangle=ordinal, barycentric=weights, position=point,
                                signed_gap_m=gap, state=state))
    return dict(counts=counts, min_signed_gap_m=min(gaps, default=None),
                max_signed_gap_m=max(gaps, default=None), samples=samples)


def measure_fingertip(rpc, *, asset, mesh, wrist, distal, reference, pose, facing,
                      minimum_weight, tip_depth, handle):
    asset = digest(asset)
    required(mesh, 'node', 'primitive')
    mesh = {field: index(value, f'Mesh {field}') for field, value in mesh.items()}
    minimum_weight = bounded(minimum_weight, .5, 1, 'Minimum distal weight')
    tip_depth = bounded(tip_depth, .0001, .1, 'Tip depth')
    facing = unit(vector(facing, 3, 'Reference pad direction'), 'Reference pad direction')
    handle_face(handle)
    nodes = {row['index']: row for row in inspect_section(rpc, asset, 'nodes')}
    clips = {row['index']: row for row in inspect_section(rpc, asset, 'animations')}
    wrist = unique(nodes, wrist, 'Wrist')
    distal = unique(nodes, distal, 'Distal joint')
    if not descendant(nodes, distal, wrist):
        raise ValueError('Distal joint must descend from the declared wrist')
    skin = nodes.get(mesh['node'], {}).get('skin', -1)
    if skin < 0:
        raise ValueError('Select a cooked skinned mesh node')
    distal_slots = {row['index'] for row in paged(rpc, 'asset.animation.skin', dict(asset=asset, skin=skin))
                    if row['node'] == distal}
    if not distal_slots:
        raise ValueError('The declared distal joint is outside the selected skin palette')
    cache = {}
    reference_sample, joints = read_pose(rpc, asset, clips, reference, cache)
    pose_sample, _ = read_pose(rpc, asset, clips, pose, cache)
    tip_axis = unit(sub(joints[distal]['world'][12:15],
                        joints[nodes[distal]['parent']]['world'][12:15]), 'Distal growth axis')

    def vertices(sample):
        params = dict(asset=asset, **mesh, section='vertices', time=sample['time'], loop=False)
        if sample['clip'] is not None:
            params['clip'] = sample['clip']
        return {row['index']: row for row in paged(rpc, 'asset.animation.sample', params)}

    sampled_reference = vertices(reference_sample)
    triangles = paged(rpc, 'asset.mesh.triangles', dict(asset=asset, primitive=mesh['primitive']))
    patch = select_patch(triangles, sampled_reference, distal_slots, facing, minimum_weight,
                         tip_axis, tip_depth)
    sampled_pose = sampled_reference if pose_sample == reference_sample else vertices(pose_sample)
    return dict(asset=asset, mesh=mesh, wrist=wrist, distal=distal, reference=reference_sample,
                pose=pose_sample, handle=handle, patch=[dict(triangle=i, vertices=ids) for i, ids in patch],
                **probe_patch(patch, sampled_pose, handle))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', required=True)
    parser.add_argument('--world', type=Path, required=True)
    parser.add_argument('--profile', type=Path, required=True)
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/python'))
    from poima_client import RpcError, WorldClient
    try:
        profile = json.loads(args.profile.read_text(encoding='utf-8'))
        world = str(args.world.resolve())
        if args.windows_interop:
            world = subprocess.check_output(['wslpath', '-w', world], text=True, timeout=10).strip()
        with WorldClient.open(args.binary, world) as client:
            report = measure_fingertip(client.call, **profile)
    except (OSError, RpcError, TypeError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f'{error}\n')
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
