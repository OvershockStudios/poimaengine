#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify an installed Windows starter command using independent cold processes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--launcher', required=True, type=Path)
parser.add_argument('--output', required=True, type=Path)
args = parser.parse_args()
if os.name != 'nt':
    parser.error('Run with Windows Python and an installed Windows Creator package.')

launcher = args.launcher.resolve(strict=True)
engine = launcher.with_name('poima.exe')
output = args.output.resolve()
output.mkdir()
project = output / 'Cold starter café 水'
requests = output / 'requests and replies'
requests.mkdir()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def native(label, *arguments):
    run = subprocess.run([str(engine), *map(str, arguments)], cwd=output,
                         capture_output=True, text=True, encoding='utf-8', timeout=30)
    (requests / (label + '.stdout')).write_text(run.stdout, encoding='utf-8')
    (requests / (label + '.stderr')).write_text(run.stderr, encoding='utf-8')
    result = json.loads(run.stdout)
    assert run.returncode == 0 and result['status'] == 'ok', result
    return result['result']


def call(label, parameters=None, *, error=None, cwd=None):
    request = requests / (label + '.json')
    argument = '--describe'
    if parameters is not None:
        request.write_text(json.dumps(parameters) + '\n', encoding='utf-8-sig')
        argument = str(request)
    # Keep cmd.exe's outer quotes intact around the quoted batch file and
    # inner request filename. Every action gets a fresh launcher process.
    cmd = os.environ['COMSPEC']
    command = f'"{cmd}" /d /s /c ""{launcher}" "{argument}""'
    run = subprocess.run(command, cwd=cwd or project, capture_output=True,
                         text=True, encoding='utf-8', timeout=220)
    (requests / (label + '.stdout')).write_text(run.stdout, encoding='utf-8')
    (requests / (label + '.stderr')).write_text(run.stderr, encoding='utf-8')
    (requests / (label + '.exit')).write_text(f'{run.returncode}\n', encoding='ascii')
    assert len(run.stdout.splitlines()) == 1, (run.stdout, run.stderr)
    result = json.loads(run.stdout)
    assert result['command'] == 'starter-preview', result
    if error is None:
        assert run.returncode == 0 and result['status'] == 'ok', result
        return result['result']
    assert run.returncode == 4 and result['status'] == 'error', result
    assert error in result['diagnostics'][0]['message'], result
    return result


described = call('capability', cwd=output)
assert described['platform'] == 'windows-x64'
assert described['tool']['inputSchema']['properties']['action']['enum'] == ['read', 'write', 'build', 'playtest']

created = native('create', 'project', 'create', project, '--name', 'Cold Starter', '--gameplay')
manifest = Path(created['manifest'])
source = project / 'gameplay-src/Game.cs'
# If preparation evaluated this project file, its nonexistent target would stop the compile.
(project / 'gameplay-src/Game.csproj').write_text(
    '<Project><Import Project="unavailable-test-target.props"/></Project>\n', encoding='utf-8')
initial = native('inspect-initial', 'project', 'inspect', manifest)
before = call('read', {'action': 'read'})
assert before['source_sha256'] == sha(source)

call('stale-write', {'action': 'write', 'expected_source_sha256': '0' * 64, 'text': before['text']},
     error='changed')
assert sha(source) == before['source_sha256']
changed = before['text'].replace('state = default;', 'state = new State { Uses = 31 };') + '\n// café 水\n'
assert changed != before['text']
written = call('write', {'action': 'write', 'expected_source_sha256': before['source_sha256'], 'text': changed})
assert written['source_sha256'] == sha(source)
call('arbitrary-output', {'action': 'build', 'expected_source_sha256': written['source_sha256'], 'output': 'elsewhere'},
     error='accepts only')
built = call('build', {'action': 'build', 'expected_source_sha256': written['source_sha256']})
assert built['state'] == 'built' and built['playtest'] == 'not_run'
assert built['source_sha256'] == sha(source) and built['manifest_sha256'] == initial['manifest_sha256']
assert built['world_sha256'] == initial['world_sha256']
slot = project.parent / '.poima-build' / built['project_id'] / 'starter-preview'
receipt = slot / 'prepared.json'
prepared = sha(receipt)
assemblies = list(slot.glob('ProjectGameplay-*.dll'))
assert len(assemblies) == 1 and sha(assemblies[0]) == built['assembly_sha256']

def play(label, moving=False, error=None):
    steps = ([{'ticks': 1, 'move': [0, 1], 'use': True},
              {'ticks': 14, 'move': [0, 1]},
              {'ticks': 1, 'move': [0, 1], 'use': True}] if moving else
             [{'ticks': ticks} for ticks in (1, 14, 1)])
    return call(label, {'action': 'playtest', 'expected_assembly_sha256': built['assembly_sha256'],
                        'steps': steps}, error=error)

bad = call('introduce-compile-error', {'action': 'write', 'expected_source_sha256': written['source_sha256'],
                                        'text': changed + '\nthis deliberately fails C# syntax'})
play('stale-playtest', error='source changed')
call('failed-build', {'action': 'build', 'expected_source_sha256': bad['source_sha256']},
     error='preview build could not finish')
assert sha(receipt) == prepared and sha(assemblies[0]) == built['assembly_sha256']
restored = call('restore-source', {'action': 'write', 'expected_source_sha256': bad['source_sha256'], 'text': changed})
assert restored['source_sha256'] == built['source_sha256']
idle, active = play('idle'), play('move-and-use', moving=True)
for receipt_result in (idle, active):
    assert receipt_result['state'] == 'completed' and receipt_result['mode'] == 'headless'
    assert receipt_result['ticks'] == 16 and receipt_result['step_end_ticks'] == [1, 15, 16]
    for field in ('project_id', 'revision', 'assembly_sha256', 'source_sha256', 'manifest_sha256', 'world_sha256'):
        assert receipt_result[field] == built[field]
    assert receipt_result['initial_values']['Uses'] == 31
assert idle['observed_values']['Uses'] == 31 and active['observed_values']['Uses'] == 33
idle_from, idle_to = idle['initial_player']['position'], idle['observed_player']['position']
active_from, active_to = active['initial_player']['position'], active['observed_player']['position']
assert idle_from == active_from and abs(idle_to[2] - idle_from[2]) < 1e-6
assert 0.5 < active_from[2] - active_to[2] < 1.2
finished = native('inspect-final', 'project', 'inspect', manifest)
assert finished['manifest_sha256'] == initial['manifest_sha256']
assert finished['world_sha256'] == initial['world_sha256']
print(json.dumps({'passed': True, 'assembly_sha256': built['assembly_sha256'],
                  'forward_metres': active_from[2] - active_to[2],
                  'initial_uses': 31, 'observed_uses': 33, 'prepared_receipt_sha256': prepared}))
