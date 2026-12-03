#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare original and softened socket joins from two Native AOT station runs."""

import argparse
import json
import math
from pathlib import Path


def report(path):
    rows = json.loads(path.read_bytes())['observations']
    turns = {}
    travels = {}
    cancel_boundaries = []
    for previous, current in zip(rows, rows[1:]):
        a, b = previous['wrist'], current['wrist']
        yaw = math.atan2(b[1], b[0]) - math.atan2(a[1], a[0])
        tick = current['tick']
        turns[tick] = math.degrees(math.atan2(math.sin(yaw), math.cos(yaw)))
        travels[tick] = math.dist(a[12:15], b[12:15]) * 1000
        if current['values']['Cancels'] != previous['values']['Cancels']:
            cancel_boundaries.append(abs(turns[tick] - turns[tick-1]))
    handoffs = [row for row in rows if row['outcomes']]
    assert len(cancel_boundaries) == len(handoffs) == 2
    joints = [abs(turns[row['tick']+1] - turns[row['tick']]) for row in handoffs]
    return dict(pickup_place_ticks=[row['tick'] for row in handoffs],
                marker_matrices=[row['wrist'] for row in handoffs],
                handoff_matrices=[row['item'] for row in handoffs],
                handoffs_delta_degrees_per_tick=joints,
                cancellations_delta_degrees_per_tick=cancel_boundaries,
                peak_degrees_per_tick=max(map(abs, turns.values())),
                peak_millimetres_per_tick=max(travels.values()))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('linear', type=Path)
    ap.add_argument('eased', type=Path)
    args = ap.parse_args()
    baseline, eased = report(args.linear), report(args.eased)
    for field in ('marker_matrices','handoff_matrices'):
        for original, changed in zip(baseline[field],eased[field],strict=True):
            assert max(abs(a-b) for a,b in zip(original,changed,strict=True)) < 1e-7
    for field in ('handoffs_delta_degrees_per_tick','cancellations_delta_degrees_per_tick'):
        assert all(improved < old for old,improved in zip(baseline[field],eased[field],strict=True))
    for field in ('peak_degrees_per_tick','peak_millimetres_per_tick'):
        assert eased[field] < baseline[field]
    print(json.dumps(dict(linear=baseline,eased=eased),indent=2))


if __name__=='__main__':
    main()
