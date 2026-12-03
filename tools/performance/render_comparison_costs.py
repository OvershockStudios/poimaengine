#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare accepted GPU intervals from a Poima moving-capture ABBA receipt."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import statistics

ARMS = ('0-stock', '1-candidate', '2-candidate', '3-stock')
STAGES = ('total', 'shadows', 'opaque', 'skinning', 'light_assignment', 'post',
          'world_media_composite', 'aerial_table')
BROAD = ('shadows', 'opaque', 'skinning', 'light_assignment', 'post')


def describe(values):
    if not values:
        return {'samples': 0}
    median = statistics.median(values)
    return dict(samples=len(values), median_ms=median, min_ms=min(values), max_ms=max(values),
                mad_ms=statistics.median(abs(value-median) for value in values))


def trace_status(path):
    if not path.is_file():
        return {'state': 'unavailable'}
    result = {'state': 'unavailable'}
    try:
        with path.open() as stream:
            for line in stream:
                row = json.loads(line).get('result')
                if (isinstance(row, dict) and row.get('capture_id') and
                        {'state', 'count', 'dropped', 'open'} <= row.keys()):
                    result = {k: row[k] for k in ('state', 'count', 'dropped', 'open')}
    except (OSError, ValueError) as error:
        return {'state': 'unreadable', 'detail': str(error)}
    return result


def configuration(receipt, diagnostics):
    return dict(gpu=receipt.get('gpu'), width=receipt.get('width'), height=receipt.get('height'),
                samples=receipt.get('samples'), lighting_path=diagnostics.get('lighting_path'),
                reconstruction=diagnostics.get('reconstruction', {}).get('mode'),
                ambient_occlusion=diagnostics.get('ambient_occlusion'))


def arm_summary(rows):
    values = {stage: {} for stage in STAGES}
    gpu_losses = defaultdict(int)
    sample_counts = {}
    ticks, cameras, hashes = [], [], {}
    config = None
    configured = True
    warm = 0
    rejected_frames = 0
    for row in rows:
        receipt = row['receipt']
        tick = receipt['tick']
        diagnostics = receipt['render_diagnostics']
        gpu = diagnostics['gpu']
        owner = diagnostics['frame_execution']['renderer_id']
        dropped = gpu['samples_dropped']
        lost = dropped > gpu_losses[owner]
        if dropped < gpu_losses[owner]:
            raise ValueError('GPU drop counter decreased on the same renderer.')
        gpu_losses[owner] = dropped
        valid = (gpu['available'] and receipt['frames_presented'] == 1 and
                 receipt['hardware'] and receipt['capture_written'] and not receipt['nvrhi_errors'] and not lost)
        if type(row['warmup']) is not bool:
            raise ValueError('Each capture requires an explicit Boolean warmup flag.')
        if row['warmup']:
            warm += 1
        else:
            if ticks and tick <= ticks[-1]:
                raise ValueError('Measured ticks must be distinct and strictly increasing in each arm.')
            ticks.append(tick)
            cameras.append((receipt.get('camera_world'), receipt.get('lens')))
            hashes[tick] = row.get('frame_sha256', row.get('sha256'))
            capture_config = configuration(receipt, diagnostics)
            if config is None:
                config = capture_config
            else:
                configured &= config == capture_config
            if not valid:
                rejected_frames += 1
        for stage in STAGES:
            sample = gpu.get(stage, {})
            count = sample.get('samples', 0)
            key = owner, stage
            fresh = count == sample_counts.get(key, 0)+1
            sample_counts[key] = count
            duration = sample.get('last_ms')
            if not row['warmup'] and valid and fresh and type(duration) in (int, float):
                if math.isfinite(duration) and duration >= 0:
                    values[stage][tick] = duration
    return dict(warmup=warm, measured=len(ticks), invalid_gpu_frames=rejected_frames,
                gpu_samples_dropped=sum(gpu_losses.values()), configuration=config, configuration_stable=configured,
                stages={stage: describe(list(samples.values())) for stage,samples in values.items()},
                ticks=ticks, cameras=cameras, hashes=hashes, values=values)


def compare(arms):
    if any(arm not in arms or not arms[arm]['measured'] for arm in ARMS):
        return {'status': 'incomplete ABBA'}
    runs = [arms[name] for name in ARMS]
    if any(any(run['configuration'][k] is None for k in
               ('gpu','width','height','samples','lighting_path','reconstruction')) or
           any(camera is None or lens is None for camera,lens in run['cameras']) for run in runs):
        return {'status': 'missing measured configuration or camera pose'}
    if any(not run['configuration_stable'] for run in runs) or any(
            run['configuration'] != runs[0]['configuration'] or run['ticks'] != runs[0]['ticks'] or
            run['cameras'] != runs[0]['cameras'] for run in runs):
        return {'status': 'unmatched configuration, camera poses or ticks'}
    if any(arms[a]['binary'] != arms[b]['binary'] for a,b in (('0-stock','3-stock'),('1-candidate','2-candidate'))):
        return {'status': 'repeat binary identity changed'}
    paired = {}
    for stage in STAGES:
        a,b,c,d = [run['values'][stage] for run in runs]
        ticks = a.keys() & b.keys() & c.keys() & d.keys()
        paired[stage] = describe([(b[tick]+c[tick]-a[tick]-d[tick])/2 for tick in sorted(ticks)])
    images = [list(run['hashes'].values()) for run in runs]
    parity = None if any(not value for row in images for value in row) else all(row==images[0] for row in images)
    return dict(status='matched', ticks=len(runs[0]['ticks']),
                repeat_binary_identities_recorded=all(run['binary'] for run in runs),
                measured_color_hashes_match=parity, delta=paired)


def review_repeats(arms):
    review = []
    for names in (('0-stock','3-stock'),('1-candidate','2-candidate')):
        if not all(name in arms for name in names):
            continue
        for bad, reference in (names,names[::-1]):
            observed, other = arms[bad],arms[reference]
            if not observed['configuration_stable'] or not other['configuration_stable'] or any(
                observed[k] != other[k] for k in ('ticks','cameras','configuration','binary')):
                continue
            if not observed['ticks'] or not observed['binary']:
                continue
            # Flag a run for review without discarding any observations.
            def doubled(stage):
                a,b=observed['stages'][stage],other['stages'][stage]
                return (a['samples']==observed['measured'] and b['samples']==other['measured'] and
                        a['samples']>0 and b['median_ms']>0 and a['median_ms']>2*b['median_ms'])
            affected=[stage for stage in BROAD if doubled(stage)]
            if doubled('total') and len(affected)>=2:
                review.append(dict(arm=bad, reference=reference, intervals=affected))
    return review


def load_report(path):
    data=json.loads(path.read_text())
    legacy='cases' in data
    if legacy:
        sections={path.parent.name: {arm: dict(frames=frames, binary=data.get('runtime', {}).get(arm[2:]))
                  for arm,frames in data['cases'].items()}}
    else:
        sections=data
    result={}
    for section, rows in sections.items():
        arms={}
        wire_root=path.parent if legacy else path.parent/section
        for name in ARMS:
            wire=wire_root/name/'wire/stdout.ndjson'
            if name not in rows and not wire.is_file():
                continue
            arms[name]=arm_summary(rows.get(name, {}).get('frames', []))
            arms[name]['receipt_recorded']=name in rows
            arms[name]['binary']=rows.get(name, {}).get('binary')
            arms[name]['profiler_trace']=trace_status(wire)
        paired=compare(arms)
        review=review_repeats(arms)
        for arm in arms.values():
            for field in ('ticks','cameras','hashes','values'):
                del arm[field]
        result[section]=dict(arms=arms, paired=paired, repeat_review=review)
    return result


def human(report):
    def metric(row):
        return f'{row["median_ms"]:.3f} ({row["samples"]})' if row['samples'] else '—'
    for name, section in report.items():
        print(name)
        print('  Arm          Warmup Measured GPU drops Invalid  Trace state / event drops')
        for arm,row in section['arms'].items():
            trace=row['profiler_trace']
            status=trace['state']
            if not row['receipt_recorded']:
                status+='; no committed timing receipt'
            print(f'  {arm:<12} {row["warmup"]:>6} {row["measured"]:>8} {row["gpu_samples_dropped"]:>9}'
                  f' {row["invalid_gpu_frames"]:>7}  {status} / {trace.get("dropped","—")}')
        for config in (row['configuration'] for row in section['arms'].values()):
            if config:
                print(f'  {config["gpu"]} · {config["width"]}×{config["height"]} · {config["samples"]} samples · '
                      f'{config["lighting_path"]} · reconstruction {config["reconstruction"]}')
                break
        print('  GPU interval medians in ms (fresh samples); post includes its detailed intervals.')
        print(f'  {"Interval":<24} {"0-stock":>14} {"1-candidate":>14} {"2-candidate":>14} {"3-stock":>14}')
        for stage in STAGES:
            columns=[metric(section['arms'].get(arm, {}).get('stages', {}).get(stage, {'samples':0})) for arm in ARMS]
            if any(value!='—' for value in columns):
                print(f'  {stage:<24}' + ''.join(f'{value:>14}' for value in columns))
        paired=section['paired']
        print(f'  Paired analysis: {paired["status"]}.')
        if paired['status']=='matched':
            if not paired['repeat_binary_identities_recorded']:
                print('  Repeat binary identity unavailable in the capture receipts.')
            parity=paired['measured_color_hashes_match']
            color='unavailable' if parity is None else 'exact' if parity else 'changed'
            print(f'  Measured color digest comparison: {color}.')
            for stage, delta in paired['delta'].items():
                if delta['samples']:
                    print(f'    {stage}: {delta["median_ms"]:+.4f} ms [{delta["min_ms"]:+.4f}, '
                          f'{delta["max_ms"]:+.4f}], MAD {delta["mad_ms"]:.4f}, {delta["samples"]}/{paired["ticks"]} ticks')
        for review in section['repeat_review']:
            print(f'  Review {review["arm"]} vs {review["reference"]}: total and '
                  f'{", ".join(review["intervals"])} exceeded 2×. All samples retained.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reports',type=Path,nargs='+')
    parser.add_argument('--json',action='store_true',help='Emit structured report instead of tables.')
    args=parser.parse_args()
    try:
        results=[dict(report=str(path), sections=load_report(path)) for path in args.reports]
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1,f'{error}\n')
    if args.json:
        print(json.dumps(results,indent=2))
    else:
        for result in results:
            print(result['report'])
            human(result['sections'])


if __name__=='__main__':
    main()
