#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Isolate one failed native game expectation and try removing input records."""

import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import time


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False) + '\n').encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path, limit):
    with path.open('rb') as stream:
        data = stream.read(limit + 1)
    if not data or len(data) > limit:
        raise ValueError(f'Unexpected JSON size for {path.name}')
    return data, json.loads(data)


def matching_row(report, group, index):
    row, = (row for row in report['groups'] if row['name'] == group)
    if 'issue' in row or index >= len(row['checks']):
        return None
    return row['checks'][index]


def reduce_check(args, summary):
    manifest = args.bundle.resolve(strict=True)
    bundle = manifest.parent
    source = args.suite.resolve(strict=True)
    seed = args.report.resolve(strict=True)
    output = args.output.resolve()
    if output.is_relative_to(bundle):
        raise ValueError('Evidence output must be outside the immutable game bundle.')
    manifest_bytes, definition = read(manifest, 16 * 1024 * 1024)
    suite_bytes, suite = read(source, 1024 * 1024)
    report_bytes, report = read(seed, 64 * 1024 * 1024)
    executable = (bundle / definition['engine']['executable']).resolve(strict=True)
    if not executable.is_relative_to(bundle) or not executable.is_file():
        raise ValueError('The bundle must identify its own packaged executable.')
    entry, = (entry for entry in definition['files'] if entry['path'] == definition['engine']['executable'])
    with executable.open('rb') as stream:
        runtime_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
    if (entry['role'], entry['size'], entry['sha256']) != ('runtime', executable.stat().st_size, runtime_hash):
        raise ValueError('The packaged runtime differs from the bundle inventory.')
    tool_hash = digest(Path(__file__).read_bytes())
    bundle_hash, suite_hash = digest(manifest_bytes), digest(suite_bytes)
    if (report['format'], report['version'], report['bundle_sha256'], report['suite_sha256']) != (
            'poima.game-verification-result', 1, bundle_hash, suite_hash):
        raise ValueError('The recorded report does not identify these exact inputs.')
    target = matching_row(report, args.group, args.check)
    if target is None or target['passed'] or target['actual_omitted']:
        raise ValueError('Select a recorded failed expectation with a complete observation.')
    group, = (row for row in suite['groups'] if row['name'] == args.group)
    expect_index = [index for index, row in enumerate(group['sequence']) if 'expect' in row][args.check]
    expectation = group['sequence'][expect_index]['expect']
    if any(target[key] != expectation[key] for key in ('label', 'method', 'path')):
        raise ValueError('The check does not match the recorded expectation.')
    (output / 'original-suite.json').write_bytes(suite_bytes)
    (output / 'original-report.json').write_bytes(report_bytes)
    (output / 'bundle-manifest.json').write_bytes(manifest_bytes)
    summary.update(bundle_sha256=bundle_hash, runtime_sha256=runtime_hash, tool_sha256=tool_hash,
                   suite_sha256=suite_hash, original_report_sha256=digest(report_bytes),
                   group=args.group, check=args.check, expectation=expectation, original_observation=target)
    deadline = time.monotonic() + 180

    def replay(name, specification):
        case = output / name
        case.mkdir()
        trial_suite = case / 'suite.json'
        trial_report = case / 'report.json'
        trial_suite.write_bytes(specification)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('Replay budget expired.')
        with (case / 'stdout.json').open('wb') as stdout, (case / 'stderr.txt').open('wb') as stderr:
            process = subprocess.run([str(executable), 'game', 'verify', str(manifest), '--suite', str(trial_suite),
                '--report', str(trial_report), '--completed-exit', 'true', '--expected-bundle-sha256', bundle_hash,
                '--expected-suite-sha256', digest(specification)], cwd=bundle, stdout=stdout, stderr=stderr,
                timeout=min(45, remaining))
        if process.returncode != 0:
            raise RuntimeError(f'Native verification failed to execute for {name}.')
        content, result = read(trial_report, 64 * 1024 * 1024)
        if result['bundle_sha256'] != bundle_hash or result['suite_sha256'] != digest(specification):
            raise ValueError('Native replay identity changed.')
        summary['runs'].append(dict(name=name, report_sha256=digest(content)))
        return result

    full = replay('original-repeat', suite_bytes)
    if encode(replay('original-confirm', suite_bytes)) != encode(full):
        summary['status'] = 'original_unstable'
        return
    if encode(full) != encode(report):
        summary['status'] = 'original_not_reproduced'
        return

    prefix = [row for row in group['sequence'][:expect_index] if 'step' in row]
    prefix.append({'expect': expectation})
    reduced = suite | {'groups': [{'name': args.group, 'sequence': prefix}]}

    def reproduces(result):
        return encode(matching_row(result, args.group, 0)) == encode(target)

    if not reproduces(replay('isolated-prefix', encode(reduced))):
        summary['status'] = 'prefix_not_reproduced'
        return

    trials = 0
    removed = []
    for index, row in enumerate(prefix[:-1]):
        for slot in reversed(range(len(row['step'].get('inputs', [])))):
            if trials >= args.max_trials:
                break
            candidate = copy.deepcopy(reduced)
            inputs = candidate['groups'][0]['sequence'][index]['step']['inputs']
            removed_input = inputs.pop(slot)
            if not inputs:
                del candidate['groups'][0]['sequence'][index]['step']['inputs']
            trials += 1
            if reproduces(replay(f'trial-{trials:03}', encode(candidate))):
                reduced = candidate
                removed.append(dict(step=index, input_index=slot, input=removed_input))
        if trials >= args.max_trials:
            break
    final_bytes = encode(reduced)
    first = replay('reduced', final_bytes)
    repeat = replay('reduced-confirm', final_bytes)
    if encode(first) != encode(repeat):
        summary['status'] = 'reduction_unstable'
        return
    if not reproduces(first):
        summary['status'] = 'reduction_not_reproduced'
        return
    summary.update(status='reproduced', diagnostic_suite='reduced/suite.json', reduced_suite_sha256=digest(final_bytes),
                   removed_inputs=removed, removal_trials=trials, simulated_ticks=target['tick'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('--suite', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--group', required=True)
    parser.add_argument('--check', required=True, type=int, help='Zero-based expectation index in the selected group.')
    parser.add_argument('--output', required=True, type=Path, help='New evidence directory outside the bundle.')
    parser.add_argument('--max-trials', type=int, default=32, help='Maximum number of input removal attempts.')
    args = parser.parse_args()
    if args.check < 0 or not 0 <= args.max_trials <= 128:
        parser.error('Expected a nonnegative check index and 0–128 trials.')
    if args.output.resolve().is_relative_to(args.bundle.resolve().parent):
        parser.error('Evidence output must be outside the immutable game bundle.')
    args.output.mkdir()
    summary = dict(format='poima.game-check-reduction', version=1, status='error', runs=[])
    try:
        reduce_check(args, summary)
    except (OSError, ValueError, KeyError, IndexError, TypeError, RuntimeError, subprocess.TimeoutExpired) as error:
        summary['error'] = str(error)
    finally:
        (args.output / 'reduction.json').write_bytes(encode(summary))
    print(summary['status'])
    return 0 if summary['status'] == 'reproduced' else 1


if __name__ == '__main__':
    raise SystemExit(main())
