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


class UnavailableVisualFoam(RuntimeError):
    pass


def segments(path):
    values = json.loads(path.read_text())
    if not isinstance(values, list) or not 1 <= len(values) <= 64:
        raise ValueError('Supply an array of 1–64 visual foam segments.')
    for row in values:
        if (not isinstance(row, dict) or set(row) != {'label', 'from_world', 'to_world'} or
            not isinstance(row['label'], str) or not row['label'].strip()):
            raise ValueError('Each segment needs a label, from_world, and to_world.')
        for name in ('from_world', 'to_world'):
            endpoint = row[name]
            if not isinstance(endpoint, list) or len(endpoint) != 3 or any(
                type(v) not in (int, float) or not math.isfinite(v) or abs(v) > 1e6 for v in endpoint
            ):
                raise ValueError('Segment endpoints need three finite coordinates within ±1,000,000 m.')
        if not .001 <= math.dist(row['from_world'], row['to_world']) <= 10000:
            raise ValueError('Each segment length must be 0.001–10,000 m.')
    if len({row['label'] for row in values}) != len(values):
        raise ValueError('Segment labels must be unique.')
    return values


def has_visual_foam(client):
    description = client.call('world.describe', dict(view='method', name='runtime.water.inspect'))
    schema = description['methods']['runtime.water.inspect']
    return 'visual_foam' in schema['properties']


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


def terrain_hit(client, guard, args, x, z):
    result = client.call('runtime.raycast', guard | dict(origin=[x,args.ray_top_m,z],
        direction=[0,-1,0],distance=args.ray_length_m))
    return result['hit']


def segment_observation(client, guard, args, source, entry, visual, tiles):
    eye, end = source['from_world'], source['to_world']
    length = math.dist(eye, end)
    direction = [(b-a)/length for a,b in zip(eye,end,strict=True)]
    collider = client.call('runtime.raycast', guard | dict(origin=eye,direction=direction,distance=length))['hit']
    row = dict(label=source['label'], segment=source, water_entry=entry,
               reported_visual_foam=visual, first_collider_hit=collider)
    if entry is None:
        return row | dict(status='no_water_entry')
    x,y,z = entry['position_m']
    if collider and collider['distance'] <= math.dist(eye, [x,y,z]):
        return row | dict(status='collider_at_or_before_water_entry')
    if 'coarse_bed_height_m' not in visual or 'visual_bed_height_m' not in visual:
        return row | dict(status='no_local_foam_bed')
    support = terrain_hit(client, guard, args, x, z)
    row['terrain_hit'] = support
    if not support or support['entity'] not in tiles:
        return row | dict(status='terrain_hidden_or_absent')
    cooked = support['position'][1]
    return row | dict(status='compared', cooked_depth_m=y-cooked,
        coarse_bed_minus_cooked_m=visual['coarse_bed_height_m']-cooked,
        visual_bed_minus_cooked_m=visual['visual_bed_height_m']-cooked)


def audit(args, world, points_to_sample, segments_to_sample, tiles, foam):
    world_arg = str(args.world)
    if args.windows_interop:
        world_arg = subprocess.check_output(['wslpath', '-w', world_arg], text=True).strip()
    session = new_id()
    with WorldClient.open(args.binary, world_arg, cwd=args.world.parent,
                          trace_directory=args.trace_directory) as client:
        if segments_to_sample and not has_visual_foam(client):
            if not client.call('session.close')['closed']:
                raise RuntimeError('Native session did not close.')
            raise UnavailableVisualFoam('This native host does not advertise runtime.water.inspect visual_foam.')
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
        rows = []
        if points_to_sample:
            observed = client.call('runtime.water.inspect', guard | dict(points=[
                [x,args.query_y_m,z] for x,z in points_to_sample]))['points']
            for point, water in zip(points_to_sample, observed, strict=True):
                hit = terrain_hit(client, guard, args, *point)
                rows.append(observe(point, water, hit, tiles, foam))
        segment_rows = []
        if segments_to_sample:
            request_segments = [dict(from_world=row['from_world'], to_world=row['to_world'])
                                for row in segments_to_sample]
            response = client.call('runtime.water.inspect',
                                   guard | dict(segments=request_segments, visual_foam=True))
            for source, entry, visual in zip(segments_to_sample,response['segments'],response['visual_foam'],strict=True):
                segment_rows.append(segment_observation(client,guard,args,source,entry,visual,tiles))
        if not client.call('runtime.stop', dict(session_id=session))['stopped']:
            raise RuntimeError('Native runtime did not stop.')
        if not client.call('session.close')['closed']:
            raise RuntimeError('Native session did not close.')
    if client.transport.returncode != 0:
        raise RuntimeError('Native audit did not exit successfully.')
    return rows, segment_rows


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
    parser.add_argument('--points', type=Path)
    parser.add_argument('--visual-foam-segments', type=Path)
    parser.add_argument('--ray-top-m', type=float, required=True)
    parser.add_argument('--ray-length-m', type=float, required=True)
    parser.add_argument('--query-y-m', type=float, default=0.)
    parser.add_argument('--tick', type=int, default=0)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--trace-directory', type=Path)
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args()
    if not args.points and not args.visual_foam_segments:
        parser.error('Supply --points, --visual-foam-segments, or both.')
    heights=(args.ray_top_m,args.ray_top_m-args.ray_length_m,args.query_y_m)
    if (not 0 <= args.tick <= 3600 or not .001 <= args.ray_length_m <= 10000 or
        not all(math.isfinite(v) and abs(v) <= 1e6 for v in heights)):
        parser.error('Use tick 0–3600, a ray length of 0.001–10,000 m, and heights within ±1,000,000 m.')
    args.world = args.world.resolve()
    args.binary = args.binary.resolve()
    original = args.world.read_bytes()
    world = json.loads(original)
    samples = points(args.points) if args.points else []
    paths = segments(args.visual_foam_segments) if args.visual_foam_segments else []
    asset, package, tiles = water_package(args.world, world)
    foam = package['optics'].get('shore_foam')
    try:
        rows, segment_rows = audit(args, world, samples, paths, tiles, foam)
    except UnavailableVisualFoam as error:
        parser.error(str(error))
    if args.world.read_bytes() != original:
        raise RuntimeError('World changed during the audit.')
    summary = summarize(rows, foam)
    result = dict(format='poima.water-shoreline-fit-audit.v1', world=str(args.world),
                  world_sha256=hashlib.sha256(original).hexdigest(), water_asset=asset,
                  revision=world['revision'], tick=args.tick, foam=foam, summary=summary, samples=rows)
    if paths:
        compared = [row for row in segment_rows if row['status'] == 'compared']
        result['visual_foam_segments'] = segment_rows
        result['visual_foam_summary'] = dict(
            compared=len(compared), collider_at_or_before_water_entry=sum(row['status'] == 'collider_at_or_before_water_entry' for row in segment_rows),
            mean_absolute_coarse_error_m=statistics.mean(abs(row['coarse_bed_minus_cooked_m'])
                                                         for row in compared) if compared else None,
            mean_absolute_visual_error_m=statistics.mean(abs(row['visual_bed_minus_cooked_m'])
                                                          for row in compared) if compared else None)
    text = json.dumps(result, indent=2, allow_nan=False) + '\n'
    if args.output:
        with args.output.open('x', encoding='utf-8') as output:
            output.write(text)
    else:
        sys.stdout.write(text)


if __name__ == '__main__':
    main()
