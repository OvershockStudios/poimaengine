#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Report fixed-window process-memory drift from retained Windows observations."""

import argparse
from collections import Counter
import gzip
import hashlib
import json
import math
from pathlib import Path
from statistics import median

from memory_phases import classify_samples

SECOND = 1_000_000_000
METRICS = ('private_commit_bytes', 'working_set_bytes')
MAX_WINDOWS = 600
MAX_FILE_BYTES = 32 * 1024 * 1024


def load(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rb') as stream:
        encoded = stream.read(MAX_FILE_BYTES + 1)
    if len(encoded) > MAX_FILE_BYTES:
        raise ValueError(f'Input exceeds {MAX_FILE_BYTES} decoded bytes: {path}')
    return json.loads(encoded)


def collect(report, phase_report, owner, phase):
    """Return one process's original observations in its documented clock."""
    excluded = Counter()
    if report.get('format') == 'poima.performance-yard.reliability.native':
        if report.get('version') != 2 or phase_report is not None:
            raise ValueError('Legacy cohort observations require an owner and cannot be phase-assigned')
        rows = report['memory'][owner]
        if len(rows) > 18001:
            raise ValueError('Too many process-memory observations')
        previous = -1
        samples = []
        for row in rows:
            elapsed = row['elapsed_seconds']
            if type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed < 0 or elapsed <= previous:
                raise ValueError('Invalid legacy sampler elapsed time')
            previous = elapsed
            samples.append((elapsed, elapsed, row))
        return samples, 'legacy sampler elapsed seconds, with all harness operations mixed', excluded

    if phase_report is None:
        raise ValueError('Version 2 process memory requires its original phase report')
    association = classify_samples(report, phase_report, owner=owner)
    if not association['supported']:
        raise ValueError('Phase association requires a complete same-clock report and process identity')
    origin = report['sampler_started_ns']
    if origin is None:
        raise ValueError('Missing sampler start')
    samples = []
    for sample, assignment in zip(report['samples'], association['assignments'], strict=True):
        if assignment['phase_sequence'] is None:
            excluded[assignment['reason']] += 1
        elif assignment['phase'] != phase:
            excluded['different_phase'] += 1
        else:
            samples.append((sample['query_begin_ns'] - origin, sample['query_end_ns'] - origin, sample))
    return samples, f'query clock from sampler start, with fully assigned {phase} observations', excluded


def analyze(report, phase_report, owner, phase, window, tail_start, stop, minimum):
    if not (0 < window <= tail_start < stop and tail_start % window == stop % window == 0):
        raise ValueError('Choose nonzero aligned windows and leave both a pre-tail and a tail interval')
    window_count = stop // window
    if window_count > MAX_WINDOWS or minimum < 1 or (stop - tail_start) // window < 3:
        raise ValueError('Require 3 or more tail windows, a positive sample floor and at most 600 windows')
    samples, clock, excluded = collect(report, phase_report, owner, phase)
    unit = 1 if phase_report is None else SECOND
    width = window * unit
    slots = [[] for _ in range(window_count)]
    for begin, end, sample in samples:
        if any(type(sample.get(key)) is not int or sample[key] < 0 for key in METRICS):
            raise ValueError('Invalid process-memory counter')
        index = int(begin // width)
        if index >= window_count:
            excluded['after_requested_interval'] += 1
        elif end >= (index + 1) * width:
            excluded['crosses_window_boundary'] += 1
        else:
            slots[index].append(sample)
    windows = []
    for index, rows in enumerate(slots):
        stats = {}
        if len(rows) >= minimum:
            for metric in METRICS:
                values = [row[metric] for row in rows]
                stats[metric] = dict(minimum=min(values), median=median(values), maximum=max(values))
        windows.append(dict(start_seconds=index * window, end_seconds=(index + 1) * window,
                            samples=len(rows), memory_bytes=stats or None))
    early = [row for row in windows if row['start_seconds'] < tail_start]
    tail = [row for row in windows if row['start_seconds'] >= tail_start]
    drift = None
    if all(row['memory_bytes'] is not None for row in tail):
        drift = {}
        for metric in METRICS:
            values = [row['memory_bytes'][metric]['median'] for row in tail]
            slopes = [(right - left) * 60 / ((j - i) * window)
                      for i, left in enumerate(values) for j, right in enumerate(values) if j > i]
            drift[metric] = dict(first_window_median=values[0], last_window_median=values[-1],
                delta_bytes=values[-1] - values[0],
                median_pairwise_slope_bytes_per_minute=median(slopes))
    return dict(format='poima.memory-growth-windows', version=1, owner=owner, clock=clock,
                process=report.get('process'), window_seconds=window, tail_start_seconds=tail_start,
                stop_seconds=stop, minimum_samples=minimum, exclusions=dict(excluded),
                pre_tail_windows_with_samples=sum(row['memory_bytes'] is not None for row in early),
                tail_windows_with_samples=sum(row['memory_bytes'] is not None for row in tail),
                tail_drift=drift, windows=windows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('memory_report', type=Path)
    parser.add_argument('--phase-report', type=Path, help='Original phase report or containing soak evidence.')
    parser.add_argument('--owner', required=True)
    parser.add_argument('--phase', default='play')
    parser.add_argument('--window-seconds', required=True, type=int)
    parser.add_argument('--tail-start-seconds', required=True, type=int)
    parser.add_argument('--stop-seconds', required=True, type=int)
    parser.add_argument('--minimum-samples', default=20, type=int)
    args = parser.parse_args()
    try:
        report = load(args.memory_report)
        if not isinstance(report, dict):
            raise ValueError('Memory report must be a JSON object')
        phases = load(args.phase_report) if args.phase_report else None
        if phases is not None:
            if not isinstance(phases, dict):
                raise ValueError('Phase report must be a JSON object')
            phases = phases.get('memory_timeline', phases)
            phases = phases.get('phase_report', phases)
        result = analyze(report, phases, args.owner, args.phase, args.window_seconds,
                         args.tail_start_seconds, args.stop_seconds, args.minimum_samples)
        with args.memory_report.open('rb') as stream:
            result['memory_report_sha256'] = hashlib.file_digest(stream, 'sha256').hexdigest()
        if args.phase_report:
            with args.phase_report.open('rb') as stream:
                result['phase_report_sha256'] = hashlib.file_digest(stream, 'sha256').hexdigest()
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(2, f'{error}\n')
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
