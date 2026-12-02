#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check repeated traversal takes and attribute CPU cost using raw profiler events.

Pass completed capture directories in run order, using the same adapter,
lighting path and authored project. The first take supplies the parity reference.
Per-capture timing includes instrumentation and readback.
"""

import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import median

from terrain_foliage_traversal_compare import artifact_hashes, load_take, read
from world_terrain_contract import file_hash


SCOPES = (
    'renderer.prepare',
    'renderer.asset_upload',
    'renderer.asset_retain',
    'render.record',
    'render.wait',
)
COUNTERS = (
    'renderer.asset_geometry_allocate_buffers',
    'renderer.asset_geometry_allocate_ns',
    'renderer.asset_shadow_hierarchies',
    'renderer.asset_shadow_hierarchy_ns',
    'renderer.asset_upload_wait_ns',
)
PAGE_COUNTERS = (
    'renderer.asset_geometry_pages',
    'renderer.asset_geometry_page_reserved_bytes',
    'renderer.asset_geometry_page_written_bytes',
    'renderer.asset_geometry_page_live_bytes',
)
INSTRUMENTATION_VERSION = (0, 0, 477)
PAGING_VERSION = (0, 0, 479)
RIGHT_SIZED_PAGING_VERSION = (0, 0, 480)
PAGE_BYTES = 1536 * 1024
PAGE_LIMIT = 16
PAGE_ROLE_ALIGNMENT = 256
UPLOAD_COUNTERS = ('batches', 'meshes', 'textures', 'payload_bytes')
PARITY_FIELDS = ('tick', 'camera_world', 'image_sha256', 'upload_counters')


def read_events(directory):
    events = defaultdict(list)
    with (directory / 'wire' / 'stdout.ndjson').open(encoding='utf-8') as stream:
        for row in stream:
            reply = json.loads(row)['result']
            if 'events' in reply:
                events[reply['capture_id']].extend(reply['events'])
    return events


def summarize(frames, names):
    result = {}
    for name in names:
        values = [frame[name] for frame in frames if frame[name] is not None]
        if values:
            result[name] = dict(min=min(values), median=median(values), max=max(values),
                                sample_count=len(values))
    return result


def take_statistics(record, directory):
    events = read_events(directory)
    frames = []
    scope_presence = {event['name'] for page in events.values() for event in page if event['kind'] == 'cpu'}
    counter_presence = {event['name'] for page in events.values() for event in page if event['kind'] == 'counter'}
    version = record['route'][0]['report']['build_version']
    release = tuple(map(int, version.split('-', 1)[0].split('.')))
    instrumented = release >= INSTRUMENTATION_VERSION
    paged = release >= PAGING_VERSION
    measured_counters = COUNTERS + PAGE_COUNTERS if paged else COUNTERS
    if instrumented:
        assert set(measured_counters) <= counter_presence and 'renderer.asset_retain' in scope_presence
    else:
        assert not counter_presence.intersection(COUNTERS) and 'renderer.asset_retain' not in scope_presence
    if not paged:
        assert not counter_presence.intersection(PAGE_COUNTERS)
    assert 'renderer.prepare' in scope_presence and 'renderer.asset_upload' in scope_presence
    assert set(events) == {frame['profile_id'] for frame in record['route']}
    geometry_bytes = mesh_count = allocated_buffers = previous_pages = previous_reserved = 0
    for frame in record['route']:
        events_for_frame = events[frame['profile_id']]
        scopes = defaultdict(list)
        counters = {}
        uploads = dict.fromkeys(UPLOAD_COUNTERS, 0)
        prepare_events = [event for event in events_for_frame if event['name'] == 'renderer.prepare']
        assert len(prepare_events) == 1 and prepare_events[0]['kind'] == 'cpu'
        prepare = prepare_events[0]
        for event in events_for_frame:
            if event['kind'] == 'cpu' and event['name'] in SCOPES:
                assert not event['failed'] and not event['name_truncated'], event
                scopes[event['name']].append(event['duration_ns'])
            if event['name'] in measured_counters:
                assert event['kind'] == 'counter' and not event['failed'], event
                name, value = event['name'], event['value']
                assert name not in counters and type(value) is int and value >= 0, event
                assert event['parent'] == prepare['id'] and event['tick'] == frame['tick'], event
                assert event['session'] == frame['report']['session_id'], event
                counters[name] = value
            metric = event['name'].removeprefix('renderer.asset_upload_')
            if metric in uploads:
                assert event['kind'] == 'counter' and type(event['value']) is int and event['value'] >= 0, event
                uploads[metric] += event['value']
        assert uploads == frame['upload_counters'], (frame['label'], uploads)
        # The only image upload is the 1x1 RGBA fallback on the first view.
        assert uploads['textures'] == (1 if frame['label'] == 'a-cold' else 0)
        geometry_bytes += uploads['payload_bytes'] - 4 * uploads['textures']
        mesh_count += uploads['meshes']
        assert sum(scopes['renderer.asset_upload']) == frame['upload_cpu_ns']
        assert len(scopes['renderer.prepare']) == 1
        allocation_share = remaining_ms = storage = None
        if instrumented:
            assert set(counters) == set(measured_counters) and len(scopes['renderer.asset_retain']) == 1
            allocated = counters['renderer.asset_geometry_allocate_buffers']
            dedicated_bound = 2 * frame['upload_counters']['meshes']
            if paged:
                pages, reserved, written, live = (counters[name] for name in PAGE_COUNTERS)
                assert previous_pages <= pages <= PAGE_LIMIT
                new_pages = pages - previous_pages
                if release < RIGHT_SIZED_PAGING_VERSION:
                    assert reserved == pages * PAGE_BYTES
                else:
                    increase = reserved - previous_reserved
                    assert increase % PAGE_ROLE_ALIGNMENT == 0
                    assert new_pages * 2 * PAGE_ROLE_ALIGNMENT <= increase <= new_pages * PAGE_BYTES
                assert 0 < live == written == geometry_bytes <= reserved, (frame['label'], counters, geometry_bytes)
                # Everything fits and nothing leaves this fixed snapshot, so
                # only new pages allocate real vertex/index buffers.
                assert allocated == 2 * new_pages <= dedicated_bound
                previous_pages, previous_reserved = pages, reserved
            else:
                assert allocated == dedicated_bound
                pages, reserved, written, live = None, geometry_bytes, geometry_bytes, geometry_bytes
            allocated_buffers += allocated
            storage = dict(meshes=mesh_count, allocated_buffers=allocated_buffers, pages=pages,
                           requested_capacity_bytes=reserved, written_bytes=written, live_bytes=live,
                           unwritten_capacity_bytes=reserved - written, written_unused_bytes=written - live)
            if not allocated:
                assert counters['renderer.asset_geometry_allocate_ns'] == 0
            # All terrain tiers and foliage meshes are below the hierarchy threshold.
            assert counters['renderer.asset_shadow_hierarchies'] == counters['renderer.asset_shadow_hierarchy_ns'] == 0
            assert counters['renderer.asset_upload_wait_ns'] <= frame['upload_cpu_ns']
            attributed = sum(scopes['renderer.asset_retain']) + frame['upload_cpu_ns']
            attributed += counters['renderer.asset_geometry_allocate_ns'] + counters['renderer.asset_shadow_hierarchy_ns']
            assert attributed <= scopes['renderer.prepare'][0], (frame['label'], attributed, scopes)
            allocation_share = 100 * counters['renderer.asset_geometry_allocate_ns'] / scopes['renderer.prepare'][0]
            remaining_ms = (scopes['renderer.prepare'][0] - attributed) / 1e6
        diagnostics = frame['report']['render_diagnostics']
        frames.append(dict(label=frame['label'], tick=frame['tick'],
                           prepare_ms=diagnostics['cpu']['prepare']['last_ms'],
                           record_ms=diagnostics['cpu']['record']['last_ms'],
                           capture_wall_ms=1000 * frame['wall_s'],
                           scopes_ms={name: sum(scopes[name]) / 1e6 if name in scope_presence else None
                                      for name in SCOPES},
                           scope_calls={name: len(scopes[name]) if name in scope_presence else None
                                        for name in SCOPES},
                           preparation_counters=counters,
                           rigid_geometry=storage,
                           geometry_allocation_prepare_percent=allocation_share,
                           remaining_prepare_ms=remaining_ms))
    outbound = []
    warm_or_return = []
    for frame in frames[1:]:
        if frame['label'].startswith('outbound-') or frame['label'] == 'b-first':
            outbound.append(frame)
        else:
            warm_or_return.append(frame)
    metrics = ('prepare_ms', 'record_ms', 'capture_wall_ms',
               'geometry_allocation_prepare_percent', 'remaining_prepare_ms')
    return dict(
        engine_version=version,
        adapter=record['route'][0]['report']['gpu'], lighting_path=record['lighting_path'],
        binary_sha256=record['binary_sha256'], capture_sha256=file_hash(directory / 'evidence.json'),
        wire_sha256=artifact_hashes(directory / 'wire'),
        first_view=frames[0],
        end_of_route_geometry=frames[-1]['rigid_geometry'],
        outbound_reveal=summarize(outbound, metrics),
        outbound_reveal_scopes=summarize([row['scopes_ms'] for row in outbound], SCOPES),
        outbound_reveal_counters=summarize([row['preparation_counters'] for row in outbound], measured_counters)
        if instrumented else {},
        warm_and_return=summarize(warm_or_return, metrics),
        frames=frames)


def assert_parity(reference, other, directory):
    assert (reference['gpu'], reference['lighting_path']) == (other['gpu'], other['lighting_path']), directory
    for first, second in zip(reference['route'], other['route'], strict=True):
        assert all(first[key] == second[key] for key in PARITY_FIELDS), (directory, first['label'])
        before, after = (frame['report'] for frame in (first, second))
        assert all(before[key] == after[key] for key in ('camera', 'lens', 'lighting', 'gpu', 'world_id'))
        reference_diag, other_diag = (report['render_diagnostics'] for report in (before, after))
        assert reference_diag['last_draws'] == other_diag['last_draws'], (directory, first['label'])
        assert reference_diag['memory_budget']['device'] == other_diag['memory_budget']['device']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workload', type=Path, help='Authored workload.json')
    parser.add_argument('runs', type=Path, nargs='+', help='Capture directories in run order')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    digest = file_hash(args.workload)
    workload = read(args.workload)
    assert workload['format'] == 'poima.terrain-foliage-traversal.v1'
    labels = [frame['label'] for frame in workload['route']]
    takes = [load_take(directory, digest, labels) for directory in args.runs]
    for take, directory in zip(takes[1:], args.runs[1:], strict=True):
        assert_parity(takes[0], take, directory)
    statistics = [take_statistics(take, directory) for take, directory in zip(takes, args.runs, strict=True)]
    totals = dict(workload_manifest_sha256=digest, exact_comparisons_to_first=(len(takes) - 1) * len(labels),
                  takes=statistics)
    print(json.dumps(totals, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
