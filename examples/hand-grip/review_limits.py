#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Review committed wrist and finger limits against a cooked neutral pose."""

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import uuid

from author import inspect_section
from fit_planar import digest
from measure_pose import descendant, matches, read_pose


def resolve_node(nodes, selector):
    found = matches(nodes, selector)
    if len(found) != 1:
        raise ValueError(f'Joint selector {selector!r} must resolve to one cooked node.')
    return found[0]


def prepare_checks(rpc, *, asset, wrist, neutral, joints):
    """Resolve local reference rotations and validate wrist ownership."""
    if not isinstance(joints, list) or not 1 <= len(joints) <= 64:
        raise ValueError('Select 1–64 wrist or finger joints.')
    nodes = {row['index']: row for row in inspect_section(rpc, asset, 'nodes')}
    wrist = resolve_node(nodes, wrist)
    selected = {}
    for row in joints:
        if (not isinstance(row, dict) or not {'joint', 'limits'} <= row.keys()
                or row.keys() - {'joint', 'limits', 'limit_frame'}):
            raise ValueError('Each check requires joint and limits, with optional limit_frame.')
        node = resolve_node(nodes, row['joint'])
        if node != wrist and not descendant(nodes, node, wrist):
            raise ValueError(f"Joint {nodes[node]['name']!r} is outside the selected wrist.")
        if node in selected:
            raise ValueError(f"Joint {nodes[node]['name']!r} was selected more than once.")
        selected[node] = row

    clips = {row['index']: row for row in inspect_section(rpc, asset, 'animations')}
    sample, pose = read_pose(rpc, asset, clips, neutral, {})
    checks = {}
    for node, row in selected.items():
        checks[node] = dict(node=node, reference_rotation=pose[node]['rotation'],
                            limits=row['limits'])
        if 'limit_frame' in row:
            checks[node]['limit_frame'] = row['limit_frame']
    return wrist, sample, checks, {node: nodes[node]['name'] for node in checks}


MAX_TICKS = 240


def annotate(report, names):
    for row in report['joints']:
        row['name'] = names[row['node']]
        # Radians remain the engine's authoritative representation.
        row['degrees'] = {key: math.degrees(row[f'{key}_radians'])
                          if row[f'{key}_radians'] is not None else None
                          for key in ('rotation', 'twist', 'swing')}
        row['degrees']['correction'] = (math.degrees(row['fit']['correction_radians'])
                                          if row['fit'] is not None else None)


class SequenceSummary:
    """Aggregate committed joint reports with one summary row per selected joint."""

    def __init__(self, names):
        self.counts = dict(within_limits=0, outside_limits=0, indeterminate=0)
        self.tick_counts = self.counts.copy()
        self.joints = {node: dict(node=node, name=name, first_violation_tick=None,
                                  peak_rotation=None, peak_correction=None)
                       for node, name in names.items()}
        self.first_violation = None

    def record(self, sample):
        tick = sample['tick']
        self.tick_counts[sample['status']] += 1
        for row in sample['joints']:
            summary = self.joints[row['node']]
            status = row['status']
            self.counts[status] += 1
            if status == 'outside_limits' and summary['first_violation_tick'] is None:
                summary['first_violation_tick'] = tick
                if self.first_violation is None:
                    self.first_violation = dict(tick=tick, node=row['node'], name=row['name'])
            for field in ('rotation', 'correction'):
                value = row['degrees'][field]
                peak = summary[f'peak_{field}']
                if value is not None and (peak is None or value > peak['degrees']):
                    summary[f'peak_{field}'] = dict(tick=tick, degrees=value)

    def result(self):
        status = next(key for key in ('outside_limits', 'indeterminate', 'within_limits')
                      if self.counts[key])
        return dict(status=status, counts=self.counts, first_violation=self.first_violation,
                    joints=list(self.joints.values()))


def review_limits(rpc, *, rig, asset, wrist, neutral, joints, ticks=0, summary_only=False):
    """Read the authored rig at startup and optionally after each fixed step."""
    if type(ticks) is not int or not 0 <= ticks <= MAX_TICKS:
        raise ValueError(f'Ticks must be an integer from zero to {MAX_TICKS}.')
    if type(summary_only) is not bool:
        raise ValueError('summary_only must be a boolean.')
    asset = digest(asset)
    definition = rpc('entity.get', dict(id=rig, component='AnimationRig'))
    if definition['value']['asset'] != asset:
        raise ValueError('The cooked asset does not match the authored AnimationRig.')
    wrist, sample, checks, names = prepare_checks(rpc, asset=asset, wrist=wrist,
                                                  neutral=neutral, joints=joints)
    session = uuid.uuid4().hex
    opened = rpc('runtime.start', dict(session_id=session, revision=definition['revision']))
    first_tick = tick = opened['tick']
    summary = SequenceSummary(names) if ticks or summary_only else None
    samples = []
    try:
        for offset in range(ticks + 1):
            if offset:
                stepped = rpc('runtime.step', dict(session_id=session, request_id=uuid.uuid4().hex,
                                                   expected_tick=tick, ticks=1))
                if stepped['tick'] != tick + 1:
                    raise ValueError('Native runtime did not advance exactly one fixed tick.')
                tick = stepped['tick']
            report = rpc('runtime.pose.joints', dict(session_id=session, tick=tick,
                                                     rig=rig, joints=list(checks.values())))
            annotate(report, names)
            if summary is not None:
                summary.record(report)
            if ticks and not summary_only:
                samples.append(report)
    finally:
        rpc('runtime.stop', dict(session_id=session))
    if summary_only:
        result = dict(**summary.result(), first_tick=first_tick, last_tick=tick,
                      tick_count=sum(summary.tick_counts.values()), tick_counts=summary.tick_counts)
    elif ticks:
        result = dict(**summary.result(), samples=samples)
    else:
        result = report
    return dict(asset=asset, wrist=wrist, neutral=sample, authored_pose=definition['value'],
                **result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', required=True)
    parser.add_argument('--world', type=Path, required=True)
    parser.add_argument('--profile', type=Path, required=True)
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--ticks', type=int, help=f'Fixed steps to review after startup (0–{MAX_TICKS})')
    parser.add_argument('--summary-only', action='store_true',
                        help='Report tick counts and joint peaks without per-tick rows')
    parser.add_argument('--require-within', action='store_true')
    args = parser.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/python'))
    from poima_client import RpcError, WorldClient
    try:
        profile = json.loads(args.profile.read_text(encoding='utf-8'))
        if args.ticks is not None:
            profile['ticks'] = args.ticks
        if args.summary_only:
            profile['summary_only'] = True
        world = str(args.world.resolve())
        if args.windows_interop:
            world = subprocess.check_output(['wslpath', '-w', world], text=True, timeout=10).strip()
        with WorldClient.open(args.binary, world) as client:
            report = review_limits(client.call, **profile)
    except (OSError, RpcError, TypeError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f'{error}\n')
    print(json.dumps(report, indent=2, allow_nan=False))
    if args.require_within and report['status'] != 'within_limits':
        raise SystemExit(2)


if __name__ == '__main__':
    main()
