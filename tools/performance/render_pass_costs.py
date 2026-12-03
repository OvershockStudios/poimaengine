#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Rank non-overlapping GPU schedule intervals from a sealed Poima profiler capture."""

import argparse
from collections import defaultdict
import json
from pathlib import Path

PASS_PREFIX = 'gpu.pass.'
TOTAL = 'gpu.render_schedule.total.ns'
MISSING = {'gpu.render_schedule.samples_dropped', 'gpu.render_schedule.unavailable'}
LABELS = {
    'height_fog': 'world media composite (water, aerial perspective, height fog)',
    'capture': 'capture readback commands',
    'present': 'transition to presentation state',
}


def read_capture(path):
    if path.suffix != '.ndjson':
        document = json.loads(path.read_text())
        trace = document.get('trace', document)
        status = trace['poima']
        if status['state'] not in ('stopped', 'full') or status['open'] or status['dropped']:
            raise ValueError('Capture must be sealed without recorder drops.')
        if not status['gpu_passes']:
            raise ValueError('Capture did not request GPU pass timing.')
        events = (dict(row['args'], name=row['name'],
                       value=row['args'].get('duration_ns' if row['cat'] == 'gpu' else 'value'))
                  for row in trace['traceEvents'] if row['ph'] == 'C')
        return events

    # The native client can also retain the actual paged profiler.events replies.
    pages = []
    statuses = []
    with path.open() as capture:
        for line in capture:
            result = json.loads(line).get('result')
            if not isinstance(result, dict):
                continue
            if {'capture_id', 'offset', 'next_offset', 'total', 'events'} <= result.keys():
                pages.append(result)
            if {'capture_id', 'state', 'open', 'dropped', 'gpu_passes'} <= result.keys():
                statuses.append(result)
    if not pages:
        raise ValueError('Input has no native profiler.events replies.')
    identity = pages[0]['capture_id']
    if not any(s['capture_id'] == identity and s['state'] in ('stopped', 'full') and not s['open']
               and not s['dropped'] and s['gpu_passes'] for s in statuses):
        raise ValueError('Wire log must include the sealed, loss-free GPU pass capture status.')
    offset = 0
    total = pages[0]['total']
    for page in pages:
        if page['capture_id'] != identity or page['total'] != total or page['offset'] != offset:
            raise ValueError('Expected complete ordered pages for one profiler capture.')
        offset += len(page['events'])
        if page['next_offset'] != (offset if offset < total else None):
            raise ValueError('Profiler pagination did not match returned events.')
    if offset != total:
        raise ValueError('Profiler pages are incomplete.')
    return (event for page in pages for event in page['events'])


def rank(events):
    frames = defaultdict(dict)
    for event in events:
        name = event['name']
        if name != TOTAL and name not in MISSING and not (
                name.startswith(PASS_PREFIX) and name.endswith('.ns')):
            continue
        identity = event.get('render_submission')
        if not identity:
            raise ValueError(f'Missing renderer/submission identity for {name}.')
        key = identity['renderer_id'], identity['submission_id']
        sample = frames[key]
        value = event['value']
        if name in sample or type(value) is not int or value < 0:
            raise ValueError(f'Invalid or duplicated {name} on submission {key}.')
        sample[name] = value

    renderers = defaultdict(lambda: dict(frames=0, missing=0, total=0, passes=defaultdict(list)))
    for (renderer, submission), sample in frames.items():
        report = renderers[renderer]
        if MISSING.intersection(sample) and set(sample) <= MISSING:
            report['missing'] += 1
            continue
        total = sample.pop(TOTAL, None)
        # The native recorder truncates each pass and the schedule total separately.
        # Flooring n pass values can lose up to n-1 additional nanoseconds.
        if not sample or MISSING.intersection(sample) or total is None or not 0 <= total - sum(sample.values()) < len(sample):
            raise ValueError(f'GPU passes do not partition the total on submission {(renderer, submission)}.')
        report['frames'] += 1
        report['total'] += total
        for name, ns in sample.items():
            report['passes'][name[len(PASS_PREFIX):-3]].append(ns)
    if not any(report['frames'] for report in renderers.values()):
        raise ValueError('No complete GPU schedule timing samples.')
    return renderers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path, help='Profiler trace JSON or native stdout NDJSON')
    args = parser.parse_args()
    try:
        reports = rank(read_capture(args.capture))
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f'{error}\n')
    for renderer, report in sorted(reports.items()):
        count, total = report['frames'], report['total']
        print(f'Renderer {renderer} | {count} complete submissions | {report["missing"]} unavailable or dropped')
        if not count:
            continue
        print(f'Mean scheduled GPU time: {total/count/1e6:.3f} ms')
        print('Share    Mean ms   Present    Scheduled pass')
        for name, times in sorted(report['passes'].items(), key=lambda p: (-sum(p[1]), p[0])):
            subtotal = sum(times)
            share = f'{subtotal/total:6.1%}' if total else '    — '
            print(f'{share}  {subtotal/count/1e6:9.3f}   {len(times):3d}/{count:<3}    {LABELS.get(name, name)}')


if __name__ == '__main__':
    main()
