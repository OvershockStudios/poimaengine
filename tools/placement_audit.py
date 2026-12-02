#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure selected environment prop contact points against native colliders."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / 'python'))
from poima_client import RpcError, TransportError, WorldClient, new_id


IDENTITY_FIELDS = ('session_id', 'world_id', 'content_sha256', 'tick', 'structure_revision',
                   'authored_revision', 'current_authored_revision', 'source_stale',
                   'material_revision', 'control_sequence')
ID = re.compile('[0-9a-f]{32}')


def check(condition, message):
    if not condition:
        raise ValueError(message)


def valid_id(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None


def number(value, low, high):
    return type(value) in (int, float) and low <= value <= high


def parse_plan(plan):
    check(isinstance(plan, dict) and set(plan) == {'format', 'targets'} and
          plan['format'] == 'poima.placement-audit-plan.v1', 'Expected a placement audit plan v1.')
    targets = plan['targets']
    check(isinstance(targets, list) and 1 <= len(targets) <= 64, 'Supply 1–64 audit targets.')
    entities = set()
    for target in targets:
        fields = {'entity', 'policy', 'support_entities', 'ignore_entities', 'samples'}
        check(isinstance(target, dict) and fields - {'ignore_entities'} <= target.keys() <= fields,
              'Invalid target fields.')
        entity = target['entity']
        check(valid_id(entity) and entity not in entities, 'Expected a distinct target entity ID.')
        entities.add(entity)
        policy = target['policy']
        check(policy in ('grounded', 'overhang', 'spanning'), f'{entity}: invalid placement policy.')
        support, ignore = target['support_entities'], target.get('ignore_entities', [])
        for ids, minimum, maximum in ((support, 1, 128), (ignore, 0, 127)):
            check(isinstance(ids, list) and minimum <= len(ids) <= maximum and all(map(valid_id, ids))
                  and len(set(ids)) == len(ids), f'{entity}: invalid support or ignore IDs.')
        check(entity not in ignore and not set(support).intersection([entity, *ignore]),
              f'{entity}: support and self/ignore IDs must be disjoint.')
        samples = target['samples']
        check(isinstance(samples, list) and 2 <= len(samples) <= 32, f'{entity}: supply 2–32 samples.')
        names, contact_points = set(), set()
        for sample in samples:
            fields = {'name', 'role', 'local', 'above_m', 'below_m',
                      'max_clearance_m', 'max_embed_m', 'min_up_normal'}
            check(isinstance(sample, dict) and fields <= sample.keys() <= fields | {'support_entities'},
                  f'{entity}: invalid sample fields.')
            name, role, local = sample['name'], sample['role'], sample['local']
            check(isinstance(name, str) and 1 <= len(name) <= 80 and name not in names,
                  f'{entity}: expected a distinct sample name.')
            names.add(name)
            sample_support = sample.get('support_entities', support)
            check(isinstance(sample_support, list) and sample_support and all(map(valid_id, sample_support))
                  and len(set(sample_support)) == len(sample_support) and set(sample_support) <= set(support),
                  f'{entity}/{name}: expected a subset of the target support IDs.')
            check(role in ('contact', 'overhang', 'exposure') and
                  (role != 'overhang' or policy != 'grounded'), f'{entity}/{name}: invalid sample role.')
            check(isinstance(local, list) and len(local) == 3 and
                  all(number(value, -1e6, 1e6) for value in local), f'{entity}/{name}: invalid local point.')
            above, below = sample['above_m'], sample['below_m']
            check(number(above, .001, 5000) and number(below, .001, 5000) and
                  number(sample['max_embed_m'], 0, above) and sample['max_embed_m'] < above and
                  number(sample['max_clearance_m'], 0, below) and sample['max_clearance_m'] < below and
                  number(sample['min_up_normal'], .001, 1), f'{entity}/{name}: invalid search or tolerance bounds.')
            if role == 'contact':
                contact_points.add(tuple(local))
        minimum = 1 if policy == 'overhang' else 2
        check(len(contact_points) >= minimum, f'{entity}: expected at least {minimum} distinct contact points.')
        if policy != 'grounded':
            check(any(sample['role'] == 'overhang' for sample in samples), f'{entity}: add an overhang sample.')
    return targets


def transform(matrix, local):
    return [matrix[12 + row] + sum(matrix[4 * axis + row] * local[axis] for axis in range(3))
            for row in range(3)]


def observe_sample(client, guard, point, sample, support, ignore):
    above, below = sample['above_m'], sample['below_m']
    origin = [point[0], point[1] + above, point[2]]
    end = [point[0], point[1] - below, point[2]]
    check(all(number(value, -1e6, 1e6) for value in origin + end),
          f'{sample["name"]}: world probe outside native bounds.')
    query = dict(guard, origin=origin, direction=[0, -1, 0], distance=above + below, ignore=ignore)
    reply = client.call('runtime.surface.raycast', query)
    check(all(reply[key] == value for key, value in guard.items()), 'Ray reply belongs to another runtime observation.')
    hit = reply['hit']
    row = dict(sample=sample, world_point=point, query=query, reply=reply, signed_gap_m=None,
               status='unknown', reason=None)
    if hit is None:
        row['reason'] = 'no_collider_in_search'
        if sample['role'] == 'overhang':
            row['status'] = 'open_within_search'
    elif hit['entity'] not in support:
        row['reason'] = 'nearest_collider_outside_support_set'
    elif hit['normal'] is None:
        row['reason'] = 'inside_collider_at_probe_origin'
    elif hit['normal'][1] < sample['min_up_normal']:
        row['reason'] = 'surface_normal_below_minimum_up'
    else:
        gap = point[1] - hit['position'][1]
        row['signed_gap_m'] = gap
        if sample['role'] == 'exposure':
            row['status'] = 'measured'
        elif sample['role'] == 'overhang':
            row['status'] = 'allowed_clearance' if gap > sample['max_clearance_m'] else 'unexpected_contact'
        elif gap < -sample['max_embed_m']:
            row['status'] = 'embedded'
        elif gap > sample['max_clearance_m']:
            row['status'] = 'clearance'
        else:
            row['status'] = 'supported'
    return row


def audit(client, targets, session, tick):
    before = client.call('runtime.inspect', dict(session_id=session))
    identity = {key: before[key] for key in IDENTITY_FIELDS}
    check(identity['tick'] == tick and identity['session_id'] == session,
          'The requested runtime observation is stale.')
    guard = dict(session_id=session, tick=tick)
    entity_guard = dict(guard, structure_revision=identity['structure_revision'])
    results = []
    for target in targets:
        entity_id = target['entity']
        query = dict(entity_guard, id=entity_id)
        reply = client.call('runtime.entity', query)
        check(all(reply[key] == query[key] for key in ('session_id', 'tick', 'structure_revision', 'id')),
              'Entity reply belongs to another runtime observation.')
        matrix = reply['world_matrix']
        points = [transform(matrix, sample['local']) for sample in target['samples']]
        footprints = {(point[0], point[2]) for point, sample in zip(points, target['samples'], strict=True)
                      if sample['role'] == 'contact'}
        minimum = 1 if target['policy'] == 'overhang' else 2
        check(len(footprints) >= minimum, f'{entity_id}: contact rays share one world footprint.')
        ignore = [entity_id, *target.get('ignore_entities', [])]
        rows = [observe_sample(client, guard, point, sample, sample.get('support_entities', target['support_entities']), ignore)
                for point, sample in zip(points, target['samples'], strict=True)]
        statuses = {row['status'] for row in rows if row['sample']['role'] == 'contact'}
        status = next(candidate for candidate in ('embedded', 'clearance', 'unknown', 'supported')
                      if candidate in statuses)
        if len(statuses - {'supported', 'unknown'}) > 1:
            status = 'mixed_defect'
        overhang = {row['status'] for row in rows if row['sample']['role'] == 'overhang'}
        if 'unexpected_contact' in overhang:
            status = 'unexpected_overhang_contact' if status in ('supported', 'unknown') else 'mixed_defect'
        elif 'unknown' in overhang and status == 'supported':
            status = 'unknown'
        results.append(dict(entity=entity_id, policy=target['policy'], status=status,
                            contact_statuses=sorted(statuses), overhang_statuses=sorted(overhang), support_entities=target['support_entities'],
                            entity_query=query, entity_reply=reply, samples=rows))
    after = client.call('runtime.inspect', dict(session_id=session))
    check(all(after[key] == value for key, value in identity.items()),
          'Runtime identity changed while gathering placement evidence.')
    return dict(format='poima.placement-audit-result.v1', runtime_before=before,
                runtime_after=after, targets=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('plan', type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--world', help='Existing world path in the native executable’s path syntax')
    source.add_argument('--endpoint', help='Existing shared headless host')
    parser.add_argument('--session')
    parser.add_argument('--tick', type=int)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--trace-directory', type=Path, help='Optional fresh directory retaining wire bytes')
    args = parser.parse_args()
    if args.endpoint is not None:
        if not valid_id(args.session) or args.tick is None or args.tick < 0:
            parser.error('--endpoint requires --session and an exact nonnegative --tick.')
    elif args.session is not None or args.tick is not None:
        parser.error('--session and --tick apply to --endpoint.')
    try:
        with args.plan.open(encoding='utf-8') as stream:
            targets = parse_plan(json.load(stream))
        binary = args.binary.resolve()
        with binary.open('rb') as executable:
            executable_sha256 = hashlib.file_digest(executable, 'sha256').hexdigest()
        if args.world is None:
            owner = WorldClient.connect(binary, args.endpoint, trace_directory=args.trace_directory)
        else:
            owner = WorldClient.open(binary, args.world, trace_directory=args.trace_directory)
        with owner as client:
            if args.endpoint is not None:
                report = audit(client, targets, args.session, args.tick)
            else:
                authored = client.call('world.inspect')
                check(authored['revision'] > 0, 'Expected an existing authored world with a positive revision.')
                session = new_id()
                start = client.call('runtime.start', dict(session_id=session, revision=authored['revision']))
                try:
                    report = audit(client, targets, session, start['tick'])
                finally:
                    client.call('runtime.stop', dict(session_id=session))
                report['authored_world'] = authored
                report['runtime_start'] = start
        report['executable_sha256'] = executable_sha256
        with args.output.open('x', encoding='utf-8') as stream:
            json.dump(report, stream, indent=2, allow_nan=False)
            stream.write('\n')
    except (OSError, ValueError, RpcError, TransportError) as error:
        parser.exit(2, f'Placement audit failed: {error}\n')


if __name__ == '__main__':
    main()
