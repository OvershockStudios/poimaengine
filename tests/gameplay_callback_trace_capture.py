#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check joined allocation counters, trace export and rollback in an actual headless host.

Run once per selected host/bridge pairing. A supervising Windows Job is
required under native Windows. On Linux, the qualified invocation owns the
test process tree externally and retains the native process's close result.
"""
import argparse
import json
import os
from pathlib import Path
import time
import traceback

from gameplay_callback_metrics_contract import (
    ALLOCATE, Probe, assigned_job, bucket, check_timeline, need, pin, reload_state,
    same, start_timeline, tiny_world, uint, unchanged_failure,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('engine', 'bridge', 'hostfxr', 'assembly', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--expect', required=True, choices=('traced', 'aggregate-only'))
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run without disabling assertions.')
    if os.name == 'nt':
        assigned_job()
    inputs = {key: getattr(args, key).resolve(strict=True)
              for key in ('engine', 'bridge', 'hostfxr', 'assembly')}
    output = args.output.resolve()
    need(not output.exists(), 'Use a new output directory')
    need(all(not output.is_relative_to(path.parent) for path in inputs.values()),
         'Output must be separate from the selected artifact closures')
    output.mkdir(parents=True)
    (output/'saves').mkdir()
    artifacts = {key: pin(path) for key, path in inputs.items()}
    report = dict(passed=False, expected=args.expect, artifacts=artifacts, checkpoints={},
                  whole_state_pairs=[], observations={})
    owner = None
    try:
        owner = Probe(inputs['engine'], output/'owner', time.monotonic()+180,
                      output/'world.json', output/'saves', bridge=inputs['bridge'],
                      assembly=inputs['assembly'], hostfxr=inputs['hostfxr'])
        tiny_world(owner)
        owner.load(False)
        owner.metrics(False)
        capture = start_timeline(owner)
        owner.step()
        report['observations']['disabled'] = check_timeline(owner, capture, 1)

        before = owner.checkpoint('opt-in-before', report)
        owner.load(True)
        reload_state(before, owner.checkpoint('opt-in-after', report))
        owner.step()
        initial = owner.metrics(True)[1]
        bucket(initial, 'tick', calls=1, returned=1, threw=0, minimum_bytes=4096)

        capture = start_timeline(owner)
        owner.step(2)
        owner.control(ALLOCATE, 'allocate')
        owner.edit(Mode=1)
        report['observations']['thrown'] = unchanged_failure(
            owner, report, 'throw', lambda: owner.fail_step('CallbackProbe actual Tick throw.'))
        owner.edit(Mode=2)
        report['observations']['native_rejection'] = unchanged_failure(
            owner, report, 'native-reject', lambda: owner.fail_step('reference'))
        final = owner.metrics(True)[1]
        bucket(final, 'tick', calls=5, returned=4, threw=1, minimum_bytes=20480)
        delta = uint(final['tick']['allocated_bytes'])-uint(initial['tick']['allocated_bytes'])
        report['observations']['trace'] = check_timeline(
            owner, capture, 4, allocated=delta if args.expect=='traced' else None, throw_attempt=2)
        report['observations']['cached_tick_bytes_delta'] = delta
        before = owner.checkpoint('read-before', report)
        owner.call('profiler.export', dict(capture_id=capture))
        owner.metrics(True)
        same(before, owner.checkpoint('read-after', report), report, 'diagnostic read isolation')

        report['owner'] = owner.close_recorded()
        owner = None
        need({key: pin(path) for key, path in inputs.items()}==artifacts,'Selected execution artifact changed')
        report['passed'] = True
    except BaseException:
        report['failure'] = traceback.format_exc()
        if owner is not None:
            try:
                report['owner'] = owner.close_recorded()
            except BaseException:
                report['cleanup_failure'] = traceback.format_exc()
        raise
    finally:
        with (output/'report.json').open('x', encoding='utf-8') as stream:
            json.dump(report, stream, indent=2, allow_nan=False)


if __name__ == '__main__':
    main()
