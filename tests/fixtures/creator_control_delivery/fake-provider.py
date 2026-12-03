#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Local Codex and ACP peers for the virtual Creator control fixture."""
import json
import os
from pathlib import Path
import sys
import time

log = Path(os.environ['POIMA_FAKE_LOG'])
reply_text = 'Collect three crystals in a quiet cave. Touch the exit after collecting all three.'
thread = 'isolated-fake-thread'
interview = any('--review-revision' in argument for argument in sys.argv)


def notify(method, params):
    print(json.dumps(dict(method=method, params=params)), flush=True)


def run_acp():
    session = f'local-acp-{os.getpid()}'
    for line in sys.stdin:
        request = json.loads(line)
        method = request.get('method', '')
        params = request.get('params', {})
        with log.open('a') as output:
            output.write(json.dumps(dict(method=method, params=params, protocol='acp', pid=os.getpid())) + '\n')
        if 'id' not in request:
            continue
        if method == 'initialize':
            result = dict(protocolVersion=1,
                          agentInfo=dict(name='@agentclientprotocol/claude-agent-acp', version='0.106.0'),
                          agentCapabilities=dict(promptCapabilities=dict(image=True)))
        elif method == 'session/new':
            result = dict(sessionId=session)
        elif method == 'session/prompt':
            assert params['sessionId'] == session
            update = dict(sessionUpdate='agent_message_chunk', content=dict(type='text', text=reply_text))
            print(json.dumps(dict(jsonrpc='2.0', method='session/update',
                                  params=dict(sessionId=session, update=update))), flush=True)
            result = dict(stopReason='end_turn')
        else:
            raise AssertionError(f'Unexpected ACP request {method}')
        print(json.dumps(dict(jsonrpc='2.0', id=request['id'], result=result)), flush=True)


def run_project(args):
    command, target, *options = args
    target = Path(target)
    if command == 'create':
        assert options == ['--name', target.name]
        target.mkdir()
        target = target / 'project.poimaproject'
        target.write_text(target.parent.name)
        (target.parent / 'world.json').write_text('{}')
        result = {'manifest': str(target)}
    elif command == 'inspect':
        assert not options
        result = dict(manifest=str(target), name=target.read_text(), project_id='fixture-project',
                      revision=1, entry=dict(world='world.json', camera='fixture-camera'),
                      input_profile='settings/input.json', audio=False,
                      manifest_sha256='manifest-fixture', world_sha256='world-fixture')
    else:
        raise AssertionError(f'Unexpected project command {command}')
    print(json.dumps(dict(status='ok', result=result)))


if sys.argv[1:2] == ['project']:
    run_project(sys.argv[2:])
    sys.exit(0)


if 'app-server' not in sys.argv:
    run_acp()
    sys.exit(0)


for line in sys.stdin:
    request = json.loads(line)
    method = request.get('method', '')
    params = request.get('params', {})
    with log.open('a') as output:
        output.write(json.dumps(dict(method=method, params=params, interview=interview, pid=os.getpid())) + '\n')
    if 'id' not in request:
        continue

    result = {}
    if method == 'account/read':
        result = dict(requiresOpenaiAuth=False)
    elif method == 'model/list':
        result = dict(data=[dict(model='poima-fake', isDefault=True, inputModalities=['text', 'image'])])
    elif method in ('thread/start', 'thread/resume', 'thread/read'):
        result = dict(cwd=os.getcwd(), approvalPolicy=params.get('approvalPolicy', 'never'),
                      sandbox=dict(type='readOnly', networkAccess=False),
                      thread=dict(id=thread, cwd=os.getcwd(), environments=[]))
    elif method == 'thread/turns/list':
        result = dict(data=[])
    elif method == 'mcpServerStatus/list':
        tools = {name: {} for name in ('poima_inspect', 'poima_discover', 'poima_reference')}
        result = dict(data=[dict(name='poima', tools=tools)])
    elif method == 'turn/start':
        # Record delivery before closing the process without an acknowledgment.
        fault = log.parent / 'dropped-first-image'
        if len(params['input']) == 2 and not fault.exists():
            fault.write_text('dropped')
            sys.exit(0)
        result = dict(turn=dict(id=f"turn-{os.getpid()}-{request['id']}"))

    print(json.dumps(dict(id=request['id'], result=result)), flush=True)
    if method == 'turn/start':
        turn = result['turn']
        notify('turn/started', dict(threadId=thread, turn=turn))
        notify('item/agentMessage/delta', dict(threadId=thread, turnId=turn['id'], delta=reply_text))
        notify('item/completed', dict(threadId=thread, turnId=turn['id'],
                                     item=dict(type='agentMessage', text=reply_text)))
        time.sleep(0.1)
        notify('turn/completed', dict(threadId=thread, turn=dict(turn, status='completed')))
