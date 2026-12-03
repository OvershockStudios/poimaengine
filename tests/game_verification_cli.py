#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise gameplay verification on a newly exported starter game."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import uuid


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--installed-preview', type=Path, help='Use the installed Windows reducer and embedded Python.')
    args = parser.parse_args()
    root, out = args.runtime.resolve(strict=True), args.output.resolve()
    out.mkdir()
    runtime = json.loads((root / 'runtime.json').read_text(encoding='utf-8'))
    engine = root / runtime['executable']

    def run(label, binary, *values, code=0):
        command = subprocess.run([binary, *values], capture_output=True, timeout=120)
        (out / f'{label}.stdout.json').write_bytes(command.stdout)
        (out / f'{label}.stderr.log').write_bytes(command.stderr)
        if command.returncode != code:
            raise RuntimeError(f'{label} exited {command.returncode}, expected {code}: {command.stdout[:768]!r}')
        return json.loads(command.stdout)

    def require(condition, message):
        if not condition:
            raise AssertionError(message)

    project = out / 'Starter'
    created = run('create', engine, 'project', 'create', project, '--name', 'Verification Starter')['result']
    manifest = Path(created['manifest'])
    source = run('source', engine, 'project', 'inspect', manifest)['result']
    controller = source['entry']['controller']
    # Give the fixture a declared 2.5 m, straight-ahead collider rule.
    # Keep the probe lanes away from the starter's independent walk test.
    reach = 2.5
    clear, far, blocked, blocker = (f'{i:032x}' for i in range(112, 116))
    colliders = [
        (clear, 'Clear target', [20, 1.5, -1.5]),
        (far, 'Far target', [24, 1.5, -4]),
        (blocked, 'Blocked target', [28, 1.5, -1.5]),
        (blocker, 'Blocking collider', [28, 1.5, -.75]),
    ]
    operations = []
    for entity, name, position in colliders:
        operations.extend([
            {'op': 'entity.create', 'id': entity, 'name': name, 'parent': None},
            {'op': 'component.set', 'id': entity, 'type': 'Transform',
             'value': {'position': position, 'rotation': [0, 0, 0, 1], 'scale': [1, 1, 1]}},
            {'op': 'component.set', 'id': entity, 'type': 'BoxCollider',
             'value': {'half_extents': [.2, .2, .2], 'motion': 'static',
                       'mass': 1, 'friction': .5, 'restitution': 0}},
        ])
    instruction = f'{903:032x}'
    for identity, title, text in (
            (f'{901:032x}', 'Title', 'Verification Starter'),
            (f'{902:032x}', 'Destination', 'Far end'),
            (instruction, 'Instruction', 'Walk toward the far end')):
        operations.append(dict(op='ui.element.set', id=identity,
                               element=dict(parent=None, name=title, kind='label', text=text,
                                            action=None, visible=True, enabled=True)))
    request = {'jsonrpc': '2.0', 'id': 1, 'method': 'world.transact',
               'params': {'request_id': uuid.uuid4().hex, 'base_revision': source['revision'], 'ops': operations}}
    ray_fixture_request = json.dumps(request) + '\n'
    (out / 'interaction-fixture.request.json').write_text(ray_fixture_request, encoding='utf-8')
    arranged = subprocess.run([engine, 'world', project / source['entry']['world']],
                              input=ray_fixture_request, capture_output=True, text=True, timeout=30)
    (out / 'interaction-fixture.stdout.json').write_text(arranged.stdout, encoding='utf-8')
    (out / 'interaction-fixture.stderr.log').write_text(arranged.stderr, encoding='utf-8')
    require(arranged.returncode == 0 and json.loads(arranged.stdout)['result']['committed'],
            'Could not arrange the collider fixture')
    bundle = out / 'Bundle'
    run('export', engine, 'project', 'build', manifest, '--output', bundle, '--runtime', root)
    project.rename(out / 'Original unavailable')
    bundle.rename(out / 'Relocated game')
    bundle = out / 'Relocated game'
    game = bundle / 'game.json'
    packaged = bundle / 'runtime' / runtime['executable']
    inventory = {str(path.relative_to(bundle)): sha(path) for path in bundle.rglob('*') if path.is_file()}

    requests = [{'jsonrpc': '2.0', 'id': 1, 'method': 'world.describe', 'params': {'view': 'full'}},
                {'jsonrpc': '2.0', 'id': 2, 'method': 'project.verification.write', 'params': {}},
                {'jsonrpc': '2.0', 'id': 3, 'method': 'development.verify', 'params': {}},
                {'jsonrpc': '2.0', 'id': 4, 'method': 'development.candidate', 'params': {}},
                {'jsonrpc': '2.0', 'id': 5, 'method': 'project.candidate.retain', 'params': {}},
                {'jsonrpc': '2.0', 'id': 6, 'method': 'world.reference', 'params': {}}]
    session = subprocess.run([packaged, 'game', 'stdio', game],
                             input=''.join(json.dumps(request) + '\n' for request in requests),
                             capture_output=True, text=True, timeout=30, check=True)
    (out / 'read-only.stdout.ndjson').write_text(session.stdout, encoding='utf-8')
    description, *refusals = [json.loads(line) for line in session.stdout.splitlines()]
    require(all(method not in description['result']['methods'] for method in
                ('project.verification.read', 'project.verification.write', 'development.verify',
                 'development.candidate', 'project.candidate.retain', 'world.reference')),
            'Packaged world advertises authoring or development verification')
    require(len(refusals) == 5 and all(reply['error']['code'] == -32081 for reply in refusals),
            'Packaged world did not reject authoring and verification requests')

    def expect(label, path, comparison, value):
        return {'expect': {'label': label, 'method': 'runtime.entity', 'params': {'id': controller},
                           'path': path, comparison: value}}

    def voice(label, path, value):
        return {'expect': {'label': label, 'method': 'runtime.audio.voices',
                           'params': {'limit': 1}, 'path': path, 'equals': value}}

    def suite(path, groups):
        path.write_text(json.dumps({'format': 'poima.game-verification', 'version': 1, 'groups': groups}) + '\n',
                        encoding='utf-8')

    first = {'name': 'Walk forward', 'sequence': [
        {'expect': {'label': 'Read the instruction by its stable ID', 'method': 'runtime.ui.inspect',
                    'params': {'id': instruction}, 'path': '/elements/0/text',
                    'equals': 'Walk toward the far end'}},
        voice('No voice is emitting before input', '/emitting', 0),
        voice('Inspecting voices leaves the next handle unchanged', '/next_voice', 1),
        {'step': {'ticks': 15, 'inputs': [{'entity': controller, 'move': [0, 1]}]}},
        expect('Walk advances the controller', '/world_matrix/14', 'between', [0.5, 1.8]),
        voice('No sound is retained in this silent starter', '/retained', 0),
    ]}
    second = {'name': 'Start fresh', 'sequence': [expect('Independent start position', '/world_matrix/14', 'equals', 2)]}
    specification, report = out / 'pass.json', out / 'report.json'
    suite(specification, [first, second])
    params = ('game', 'verify', game, '--suite', specification)
    passed = run('passed', packaged, *params, '--report', report)['result']
    require(passed == json.loads(report.read_text(encoding='utf-8')) and passed['passed'], 'Wrong published report')
    require(passed['bundle_sha256'] == inventory['game.json'] and passed['suite_sha256'] == sha(specification),
            'Report identity differs from the verified inputs')
    require(passed['groups_passed'] == passed['groups_total'] == 2 and passed['groups'][0]['ticks'] == 15,
            'Passed response lacks completed native steps')
    require(passed['groups'][0]['checks'][0]['actual'] == 'Walk toward the far end',
            'Read-only verification did not observe the ID-selected instruction')
    voice_checks = [check for check in passed['groups'][0]['checks'] if check['method'] == 'runtime.audio.voices']
    require([(check['tick'], check['actual']) for check in voice_checks] == [(0, 0), (0, 1), (15, 0)],
            'Voice observations did not preserve the committed ticks or logical sound state')
    require(run('passed-repeat', packaged, *params)['result'] == passed, 'Same suite reported different observations')
    report_sha = sha(report)
    require(run('report-exists', packaged, *params, '--report', report, code=4)['result'] is None and sha(report) == report_sha,
            'Existing report was reused or overwritten')
    require(run('wrong-executable', engine, *params, code=4)['result'] is None,
            'External executable claimed bundle verification')
    unsafe = bundle / 'unexpected.json'
    require(run('bundle-report', packaged, *params, '--report', unsafe, code=4)['result'] is None and not unsafe.exists(),
            'Verifier wrote into the immutable bundle')

    fail_spec = out / 'fail.json'
    suite(fail_spec, [{'name': 'Wrong expected values', 'sequence': [
        expect('Incorrect position', '/world_matrix/14', 'equals', 500),
        expect('Absent field differs from null', '/missing', 'equals', None),
        expect('Large expected value is omitted', '/world_matrix/14', 'equals', 'x' * 300),
        expect('An exact array is supported', '/world_matrix/14', 'equals', [0, 1]),
        voice('Incorrect emitting voice count', '/emitting', 1),
    ]}, second])
    failure = run('failed', packaged, 'game', 'verify', game, '--suite', fail_spec, code=4)['result']
    require(not failure['passed'] and failure['groups_passed'] == 1 and failure['groups_total'] == 2,
            'A failed group was ignored or prevented independent verification')
    require(failure['groups'][0]['checks'][0]['actual'] == 2 and not failure['groups'][0]['checks'][1]['observed'],
            'Failure observations are incomplete')
    wrong_voice = failure['groups'][0]['checks'][2]
    require(wrong_voice['observed'] and wrong_voice['tick'] == 0 and wrong_voice['actual'] == 0 and
            not wrong_voice['passed'], 'Wrong sound count did not produce a failed logical observation')

    failed_checks = failure['groups'][0]['checks']
    require([check['expectation'] for check in failed_checks] == [
        {'operator': 'equals', 'value': 500, 'value_omitted': False},
        {'operator': 'equals', 'value': None, 'value_omitted': False},
        {'operator': 'equals', 'value': None, 'value_omitted': True},
        {'operator': 'equals', 'value': [0, 1], 'value_omitted': False},
    ], 'Failure report lost the exact or bounded expected values')

    def reach_checks(x, target):
        def probe(label, distance, path, comparison, value):
            return {'expect': {'label': label, 'method': 'runtime.raycast',
                               'params': {'origin': [x, 1.5, 0], 'direction': [0, 0, -1],
                                          'distance': distance, 'ignore': [controller]},
                               'path': path, comparison: value}}

        return [
            probe('Use ray first hits target', reach, '/hit/entity', 'equals', target),
            probe('Longer ray first hits target', 5, '/hit/entity', 'equals', target),
            probe('First collider is within Use range', 5, '/hit/distance', 'between', [0, reach]),
        ]

    interaction = out / 'interaction.json'
    interaction_report = out / 'interaction.checks.json'
    suite(interaction, [
        {'name': 'Clear approach', 'sequence': reach_checks(20, clear)},
        {'name': 'Out of range', 'sequence': reach_checks(24, far)},
        {'name': 'Occluded approach', 'sequence': reach_checks(28, blocked)},
    ])
    verdict = run('interaction', packaged, 'game', 'verify', game, '--suite', interaction,
                  '--report', interaction_report, code=4)['result']
    require(verdict == json.loads(interaction_report.read_text(encoding='utf-8')) and
            verdict['groups_passed'] == 1 and verdict['groups_total'] == 3,
            'Interaction report lost expected passing and failing groups')
    clear_checks, far_checks, blocked_checks = (group['checks'] for group in verdict['groups'])
    require([check['passed'] for check in clear_checks] == [True, True, True] and
            clear_checks[0]['actual'] == clear, 'Clear ray did not hit the intended collider within reach')
    require([check['passed'] for check in far_checks] == [False, True, False] and
            not far_checks[0]['observed'] and far_checks[1]['actual'] == far and
            math.isclose(far_checks[2]['actual'], 3.8, abs_tol=1e-6) and
            far_checks[2]['expectation'] == {'operator': 'between', 'value': [0, reach], 'value_omitted': False},
            'Far target did not produce distinct range evidence')
    require([check['passed'] for check in blocked_checks] == [False, False, True] and
            blocked_checks[0]['actual'] == blocked_checks[1]['actual'] == blocker and
            math.isclose(blocked_checks[2]['actual'], .55, abs_tol=1e-6), 'Blocked approach did not identify the nearer collider')
    require(all(check['tick'] == 0 for group in verdict['groups'] for check in group['checks']),
            'Companion probes did not observe the same committed tick')
    completed = out / 'completed-failure.json'
    guards = ('--expected-bundle-sha256', inventory['game.json'], '--expected-suite-sha256', sha(fail_spec))
    outcome = run('completed-failure', packaged, 'game', 'verify', game, '--suite', fail_spec,
                  '--report', completed, '--completed-exit', 'true', *guards)
    require(outcome['status'] == 'ok' and outcome['result'] == failure and
            json.loads(completed.read_text(encoding='utf-8')) == failure, 'Completion lost the failed check verdict')
    for key, label in [('--expected-bundle-sha256', 'bundle'), ('--expected-suite-sha256', 'suite')]:
        rejected = out / f'wrong-{label}.json'
        reply = run(f'guard-{label}', packaged, 'game', 'verify', game, '--suite', fail_spec,
                    '--report', rejected, '--completed-exit', 'true', key, '0' * 64, code=4)
        require(reply['result'] is None and not rejected.exists(), f'Wrong {label} hash wrote a verdict')
    # Reduce a real failed native walk. The neutral record is removable.
    # Removing the walk also fails the intentionally wrong expectation but
    # changes the observation, which the reducer must refuse.
    reducer = Path(__file__).resolve().parents[1] / 'scripts/reduce_game_check.py'
    python = Path(sys.executable)
    if args.installed_preview:
        installed = args.installed_preview.resolve(strict=True)
        definition = json.loads((installed / 'diagnostics/replay-diagnostics.json').read_bytes())
        require((definition['format'], definition['version'], definition['python'], definition['script']) ==
                ('poima.replay-diagnostics', 1, 'publisher-python/python.exe', 'diagnostics/reduce_game_check.py'),
                'Unexpected install command descriptor')
        python, reducer = (installed / definition[key] for key in ('python', 'script'))
        require(sha(python) == definition['python_sha256'] and sha(reducer) == definition['sha256'] and
                reducer.stat().st_size == definition['size'], 'An installed replay tool changed')
        guide = (installed / 'reference/GAME_VERIFICATION.md').read_text(encoding='utf-8')
        require('Reduce a failed check for replay' in guide and 'diagnostics\\reduce_game_check.py' in guide,
                'The installed guide does not identify the runnable command')
        require(not project.exists(), 'The old source project is still at its original path')

    def reduce(name, suite_path, original, group, *, expected_exit):
        evidence = out / name
        command = subprocess.run([python, '-B', reducer, game, '--suite', suite_path, '--report', original,
            '--group', group, '--check', '0', '--output', evidence], capture_output=True, text=True, timeout=90, cwd=out)
        require(command.returncode == expected_exit, (command.stdout, command.stderr))
        return evidence, json.loads((evidence / 'reduction.json').read_bytes())

    walk_failure = out / 'walk-failure.json'
    walk_report = out / 'walk-failure.checks.json'
    suite(walk_failure, [{'name': 'Observe failed walk', 'sequence': [
        {'step': {'ticks': 15, 'inputs': [{'entity': controller, 'move': [0, 1]}]}},
        {'step': {'ticks': 1, 'inputs': [{'entity': controller, 'move': [0, 0]}]}},
        expect('Incorrect final depth', '/world_matrix/14', 'equals', 500),
        expect('Later companion assertion', '/world_matrix/14', 'between', [0, 2]),
    ]}, second])
    walk = run('walk-failure', packaged, 'game', 'verify', game, '--suite', walk_failure,
               '--report', walk_report, code=4)['result']
    evidence, reduction = reduce('walk-reduction', walk_failure, walk_report, 'Observe failed walk', expected_exit=0)
    require(reduction['status'] == 'reproduced' and reduction['simulated_ticks'] == 16 and
            reduction['expectation']['params']['id'] == controller and
            reduction['tool_sha256'] == sha(reducer) and reduction['runtime_sha256'] == sha(packaged) and
            reduction['original_observation'] == walk['groups'][0]['checks'][0],
            'The reduced replay lost the failed tick, entity or observation')
    require((evidence/'original-report.json').read_bytes() == walk_report.read_bytes() and
            (evidence/'original-suite.json').read_bytes() == walk_failure.read_bytes(),
            'Reduction did not preserve the exact original bytes')
    require([row['step'] for row in reduction['removed_inputs']] == [1] and
            reduction['removal_trials'] == 2, 'The reduction removed the causal walk or retained the neutral record')
    final = json.loads((evidence / 'reduced/report.json').read_bytes())
    require(final['passed'] is False and final['groups'][0]['checks'] == [walk['groups'][0]['checks'][0]],
            'The minimized suite changed the original native failure')

    volatile = out / 'volatile.json'
    volatile_report = out / 'volatile.checks.json'
    suite(volatile, [{'name': 'Process identity varies', 'sequence': [{'expect': {
        'label': 'Session ID is fixed', 'method': 'runtime.inspect', 'path': '/session_id', 'equals': 'impossible'
    }}]}])
    volatile_result = run('volatile-failure', packaged, 'game', 'verify', game, '--suite', volatile,
                          '--report', volatile_report, code=4)['result']
    require(volatile_result['groups'][0]['checks'][0]['observed'], 'No native volatile value was observed')
    evidence, reduction = reduce('volatile-reduction', volatile, volatile_report, 'Process identity varies', expected_exit=1)
    require(reduction['status'] == 'original_unstable' and 'diagnostic_suite' not in reduction,
            'A changing native observation was presented as a stable reduction')
    malformed = out / 'duplicate.json'
    malformed.write_text(specification.read_text(encoding='utf-8').replace('"version": 1', '"version": 1, "version": 1'),
                         encoding='utf-8')
    require(run('duplicate', packaged, 'game', 'verify', game, '--suite', malformed, code=4)['result'] is None,
            'Duplicate field was admitted')
    suite(malformed, [{'name': 'Mutation', 'sequence': [{'expect': {'label': 'Set state',
          'method': 'runtime.gameplay.edit', 'path': '', 'equals': {}}}]}])
    require(run('mutation', packaged, 'game', 'verify', game, '--suite', malformed, code=4)['result'] is None,
            'A mutation was admitted as an expectation')
    for operation in ('runtime.audio.replay', 'runtime.audio.capture'):
        suite(malformed, [{'name': 'Audio side effect', 'sequence': [{'expect': {
            'label': 'Audio presentation is unavailable to a verification observer',
            'method': operation, 'path': '', 'equals': {}}}]}])
        declined = run(operation, packaged, 'game', 'verify', game, '--suite', malformed, code=4)
        require(declined['result'] is None and any(row['message'] == f'Unsupported verification observation: {operation}'
                for row in declined['diagnostics']), f'{operation} was not refused by observation admission')
    require(inventory == {str(path.relative_to(bundle)): sha(path) for path in bundle.rglob('*') if path.is_file()},
            'Qualification modified the relocated bundle')
    print(json.dumps({'passed': True, 'platform': os.name, 'passed_groups': passed['groups_passed'],
                      'bundle_sha256': passed['bundle_sha256'], 'bundle_files': len(inventory)}))


if __name__ == '__main__':
    main()
