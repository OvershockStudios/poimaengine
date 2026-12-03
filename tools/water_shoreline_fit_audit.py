#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare the committed local water bed against its cooked terrain colliders."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / 'python'))
from poima_client import WorldClient, new_id


def water_package(world_path, world):
    asset = world.get('water', {}).get('asset')
    if not isinstance(asset, str) or not re.fullmatch('[a-f0-9]{64}', asset):
        raise ValueError('World needs a bound cooked water region.')
    path = world_path.with_name(world_path.name + '.assets') / f'{asset}.pwater'
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != asset:
        raise ValueError('Bound water package failed its content check.')
    package = json.loads(data)
    if package.get('format') != 'poima.water.region' or not package.get('optics', {}).get('follow_terrain'):
        raise ValueError('Bound water package needs terrain-fitted optics.')
    tiles = {row['entity'] for row in package['tiles']}
    for tile in package['tiles']:
        entity = world['entities'][tile['entity']]['components']
        for name in ('StaticMesh','MeshCollider'):
            binding = entity.get(name, {})
            if binding.get('asset') != tile['asset'] or binding.get('primitive') != 0:
                raise ValueError(f'{tile["entity"]} has a stale {name} binding.')
    return asset, package, tiles


def points(path):
    values = json.loads(path.read_text())
    if not isinstance(values, list) or not 1 <= len(values) <= 64:
        raise ValueError('Supply an array of 1–64 world-space [x,z] pairs.')
    for pair in values:
        if not isinstance(pair, list) or len(pair) != 2 or any(
            type(x) not in (int, float) or not math.isfinite(x) or abs(x) > 1e6 for x in pair
        ):
            raise ValueError('Each point needs two finite world coordinates within ±1,000,000 m.')
    return values


def observe(xz, water, hit, tiles, foam):
    row = dict(xz_m=xz, water=water, terrain_hit=hit)
    column = water['column']
    if not column or column.get('offshore') or column.get('cell') is None:
        return row | dict(status='no_local_terrain_fit')
    if not hit or hit['entity'] not in tiles:
        return row | dict(status='terrain_hidden_or_absent')
    actual = hit['position'][1]
    floor = column['floor_height_m']
    surface = column['surface_height_m']
    fitted, surveyed = surface - floor, surface - actual
    row.update(status='compared', fitted_minus_cooked_m=floor - actual,
               fitted_depth_m=fitted, cooked_depth_m=surveyed)
    if foam and foam['opacity'] > 0:
        if column['depth_m'] > 0:
            row['foam_status'] = 'compared'
            row['fitted_in_foam_depth_band'] = 0 < fitted < foam['depth_m']
            row['cooked_in_foam_depth_band'] = 0 < surveyed < foam['depth_m']
        else:
            row['foam_status'] = 'unavailable_dry_column'
    return row


def audit(args, world, points_to_sample, tiles, foam):
    world_arg = str(args.world)
    if args.windows_interop:
        world_arg = subprocess.check_output(['wslpath', '-w', world_arg], text=True).strip()
    session = new_id()
    with WorldClient.open(args.binary, world_arg, cwd=args.world.parent,
                          trace_directory=args.trace_directory) as client:
        client.call('runtime.start', dict(session_id=session, revision=world['revision']))
        previous = 0
        while previous < args.tick:
            step = min(600, args.tick - previous)
            moved = client.call('runtime.step', dict(session_id=session, request_id=new_id(),
                expected_tick=previous, ticks=step))
            if moved['current_tick'] != previous + step:
                raise RuntimeError('Unexpected runtime step receipt.')
            previous += step
        guard = dict(session_id=session, tick=previous)
        observed = client.call('runtime.water.inspect', guard | dict(points=[
            [x,args.query_y_m,z] for x,z in points_to_sample]))['points']
        rows = []
        for point, water in zip(points_to_sample, observed, strict=True):
            x,z = point
            ray = client.call('runtime.raycast', guard | dict(origin=[x,args.ray_top_m,z],
                direction=[0,-1,0],distance=args.ray_length_m))
            rows.append(observe(point, water, ray['hit'], tiles, foam))
        if not client.call('runtime.stop', dict(session_id=session))['stopped']:
            raise RuntimeError('Native runtime did not stop.')
        if not client.call('session.close')['closed']:
            raise RuntimeError('Native session did not close.')
    if client.transport.returncode != 0:
        raise RuntimeError('Native audit did not exit successfully.')
    return rows


def summarize(rows, foam):
    errors = [abs(row['fitted_minus_cooked_m']) for row in rows if row['status'] == 'compared']
    summary = dict(compared=len(errors), inconclusive=len(rows)-len(errors),
                   mean_absolute_error_m=statistics.mean(errors) if errors else None,
                   max_absolute_error_m=max(errors) if errors else None)
    if foam and foam['opacity'] > 0:
        compared = [row for row in rows if row.get('foam_status') == 'compared']
        summary['foam_depth_band_compared'] = len(compared)
        summary['foam_depth_band_unavailable_dry'] = sum(
            row.get('foam_status') == 'unavailable_dry_column' for row in rows)
        summary['foam_depth_band_disagreements'] = sum(
            row['fitted_in_foam_depth_band'] != row['cooked_in_foam_depth_band']
            for row in compared)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--world', type=Path, required=True)
    parser.add_argument('--points', type=Path, required=True)
    parser.add_argument('--ray-top-m', type=float, required=True)
    parser.add_argument('--ray-length-m', type=float, required=True)
    parser.add_argument('--query-y-m', type=float, default=0.)
    parser.add_argument('--tick', type=int, default=0)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--trace-directory', type=Path)
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args()
    heights=(args.ray_top_m,args.ray_top_m-args.ray_length_m,args.query_y_m)
    if (not 0 <= args.tick <= 3600 or not .001 <= args.ray_length_m <= 10000 or
        not all(math.isfinite(v) and abs(v) <= 1e6 for v in heights)):
        parser.error('Use tick 0–3600, a ray length of 0.001–10,000 m, and heights within ±1,000,000 m.')
    args.world = args.world.resolve()
    args.binary = args.binary.resolve()
    original = args.world.read_bytes()
    world = json.loads(original)
    samples = points(args.points)
    asset, package, tiles = water_package(args.world, world)
    foam = package['optics'].get('shore_foam')
    rows = audit(args, world, samples, tiles, foam)
    if args.world.read_bytes() != original:
        raise RuntimeError('World changed during the audit.')
    summary = summarize(rows, foam)
    result = dict(format='poima.water-shoreline-fit-audit.v1', world=str(args.world),
                  world_sha256=hashlib.sha256(original).hexdigest(), water_asset=asset,
                  revision=world['revision'], tick=args.tick, foam=foam, summary=summary, samples=rows)
    text = json.dumps(result, indent=2, allow_nan=False) + '\n'
    if args.output:
        with args.output.open('x', encoding='utf-8') as output:
            output.write(text)
    else:
        sys.stdout.write(text)


if __name__ == '__main__':
    main()
