#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise the public Creator course and goal recipe through native stdio MCP."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import re
import runpy
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]


def guide_blocks(title):
    guide = (ROOT/'docs/CREATOR_GAMEPLAY.md').read_text(encoding='utf-8')
    section = guide.split(f'## {title}\n', 1)[1].split('\n## ', 1)[0]
    return [json.loads(block) for block in re.findall(r'```json\n(.*?)\n```', section, re.S)]


def pointer(value, path):
    for part in path.split('/')[1:]:
        name = part.replace('~1', '/').replace('~0', '~')
        value = value[int(name)] if isinstance(value, list) else value[name]
    return value


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def equal_scalar(actual, expected):
    if number(expected):
        return number(actual) and actual == expected
    return type(actual) is type(expected) and actual == expected


@contextmanager
def relocated_standalone(project, bundle, expected_suite_sha256):
    output = bundle.parent
    detached_suite = output/'standalone-suite.json'
    unavailable = output/'Course unavailable'
    relocated = output/'Relocated Bundle'
    for path in (unavailable, relocated):
        assert not path.exists() and not path.is_symlink(), path

    source_suite = project/'game.verify.json'
    suite_bytes = source_suite.read_bytes()
    assert hashlib.sha256(suite_bytes).hexdigest() == expected_suite_sha256
    with detached_suite.open('xb') as target:
        target.write(suite_bytes)
    bundle.rename(relocated)
    try:
        project.rename(unavailable)
        try:
            assert not project.exists() and not project.is_symlink()
            yield relocated, detached_suite
        finally:
            unavailable.rename(project)
    finally:
        relocated.rename(bundle)



def verify_completion_save(executable, game, arrival, finish_id, hud_ids, output, native, *, instruction_id=None):
    """Replay the authored arrival, then restore its save in a second exported host."""
    sys.path.insert(0, str(ROOT/'tools/python'))
    from poima_client import RpcError, WorldClient

    bundle = json.loads(game.read_bytes())
    revision = bundle['source']['revision']
    output.mkdir()
    saves = output/'saves'
    saves.mkdir()
    slot = 'course-completed'
    owners = []

    @contextmanager
    def owner(name):
        with WorldClient.open_game(str(executable), native(game), save_root=native(saves),
                                   save_write_mode='synchronous', trace_directory=output/name) as client:
            yield client.call
        assert client.transport.returncode == 0 and client.cleanup_error is None
        owners.append(dict(label=name, pid=client.transport.process_id, exit_code=client.transport.returncode))

    def capture(call):
        status = call('runtime.status')
        assert status['active']
        boundary = dict(session_id=status['session_id'], tick=status['tick'])
        runtime = call('runtime.inspect', dict(session_id=status['session_id']))
        components = call('runtime.components', dict(session_id=status['session_id']))
        gameplay = call('runtime.gameplay.inspect', boundary)
        assert runtime['authored_revision'] == revision and not runtime['source_stale']
        assert runtime['tick'] == components['tick'] == gameplay['tick'] == status['tick']
        guard = {f'expected_{key}': runtime[key] for key in
                 ('structure_revision','ui_revision','control_sequence','material_revision')}
        guard.update(expected_tick=status['tick'], expected_component_revision=components['component_revision'],
                     expected_gameplay_revision=gameplay['revision'])
        elements = {}
        for identity in hud_ids:
            observed = call('runtime.ui.inspect', dict(boundary, id=identity, ui_revision=runtime['ui_revision']))
            row, = observed['elements']
            assert row['id'] == identity and observed['next_after'] is None
            elements[identity] = row
        state = {}
        for key in ('controller','camera'):
            observed = call('runtime.entity', dict(boundary, id=bundle['entry'][key]))
            state[key] = {field: observed[field] for field in ('world_matrix','velocity','ground','yaw','pitch')}
        return boundary, guard, dict(ui=elements, entities=state)

    with owner('original') as call:
        start = call('runtime.status')
        assert start['active'] and start['tick'] == 0
        tick = 0
        for entry in arrival['sequence']:
            if 'step' in entry:
                step = entry['step']
                advanced = call('runtime.step', dict(step, session_id=start['session_id'],
                    request_id=uuid.uuid4().hex, expected_tick=tick))
                tick += step['ticks']
                assert advanced['current_tick'] == tick and advanced['current_session_id'] == start['session_id']
            else:
                expect = entry['expect']
                observed = call(expect['method'], dict(expect['params'], session_id=start['session_id'], tick=tick))
                value = pointer(observed, expect['path'])
                if 'equals' in expect:
                    assert equal_scalar(value, expect['equals'])
                else:
                    low, high = expect['between']
                    assert number(value) and low <= value <= high
        completed, completion_guard, expected = capture(call)
        finish = expected['ui'][finish_id]
        assert finish['effective_visible'] and completed['tick'] == tick
        assert finish['goal'].get('hide_label') == instruction_id
        if instruction_id:
            assert instruction_id in hud_ids and instruction_id != finish_id
            assert expected['ui'][instruction_id]['effective_visible'] is False
            assert completion_guard['expected_ui_revision'] == 1
        saved = call('save.write', dict(completion_guard, request_id=uuid.uuid4().hex, slot=slot,
            configuration_generation=call('save.status')['generation'], expected_generation=0,
            session_id=completed['session_id']))
        payload, = (saves/f'slot-{slot}').glob('*.bin')
        raw = payload.read_bytes()
        assert saved['generation'] == 1 and saved['bytes'] == len(raw)
        assert saved['sha256'] == hashlib.sha256(raw).hexdigest()

    with owner('fresh') as call:
        fresh, guard, initial = capture(call)
        assert fresh['session_id'] != completed['session_id'] and fresh['tick'] == 0
        assert not initial['ui'][finish_id]['effective_visible'] and initial['entities'] != expected['entities']
        params = dict(guard, request_id=uuid.uuid4().hex, slot=slot, expected_generation=saved['generation'],
            revision=revision, configuration_generation=call('save.status')['generation'],
            expected_session_id=fresh['session_id'], new_session_id=uuid.uuid4().hex)
        if instruction_id:
            assert initial['ui'][instruction_id]['effective_visible'] is True

        def refused(request, code):
            try:
                call('save.load', request)
            except RpcError as err:
                assert err.code == code, err
            else:
                raise AssertionError(f'Save load accepted a request that should fail with {code}.')

        refused(dict(params, request_id=uuid.uuid4().hex, revision=revision+1), -32009)
        refused(dict(params, request_id=uuid.uuid4().hex,
                     expected_ui_revision=guard['expected_ui_revision']+1), -32009)
        assert capture(call) == (fresh, guard, initial)
        loaded = call('save.load', params)
        assert loaded['authored_revision'] == loaded['current_authored_revision'] == revision
        assert loaded['selected_generation'] == saved['generation'] and not loaded['recovered']
        assert not loaded['source_stale'] and loaded['session_id'] == params['new_session_id']
        boundary, restored_guards, restored = capture(call)
        assert boundary == dict(session_id=loaded['session_id'], tick=completed['tick'])
        assert restored_guards == completion_guard and restored_guards['expected_ui_revision'] == loaded['ui_revision']
        assert restored == expected and payload.read_bytes() == raw

        call('runtime.step', dict(session_id=boundary['session_id'], expected_tick=completed['tick'],
            request_id=uuid.uuid4().hex, ticks=1, inputs=[]))
        advanced, advanced_guards, later = capture(call)
        assert advanced == dict(session_id=boundary['session_id'], tick=completed['tick']+1)
        assert later['ui'] == restored['ui'] and advanced_guards['expected_ui_revision'] == loaded['ui_revision']
        refused(dict(params, request_id=uuid.uuid4().hex), -32009)
        refused(dict(params, new_session_id=uuid.uuid4().hex), -32010)
        retry = call('save.load', params)
        assert retry == dict(loaded, replayed=True)
        assert capture(call) == (advanced, advanced_guards, later) and payload.read_bytes() == raw
    return dict(authored_revision=revision, original=completed, fresh=fresh, restored=boundary,
                initial=initial, selected_state=restored, save=saved, load=loaded, instruction_id=instruction_id,
                wrong_revision_code=-32009, stale_ui_revision_code=-32009, stale_session_code=-32009,
                conflicting_retry_code=-32010, replay=retry, advanced_after_retry=advanced,
                original_slot_unchanged=True, owners=owners)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    runtime_options = parser.add_mutually_exclusive_group()
    runtime_options.add_argument('--runtime', type=Path, help='Matching game-UI-enabled distribution for standalone verification.')
    runtime_options.add_argument('--runtime-descriptor', type=Path, help='Matching native runtime.json for authored-world checks only.')
    capability = parser.add_mutually_exclusive_group()
    capability.add_argument('--legacy', action='store_true', help='Require an older host without goal discovery.')
    capability.add_argument('--require-instruction-transition', action='store_true',
                            help='Fail before course edits unless goal discovery advertises hide_label.')
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--verify-completed-save', action='store_true',
                        help='Save the completed relocated course and reopen it in a fresh native process.')
    args = parser.parse_args()
    if args.verify_completed_save and not args.runtime:
        parser.error('--verify-completed-save requires --runtime.')
    if not __debug__:
        parser.error('The course checks require Python assertions.')
    if args.legacy:
        if args.runtime or args.runtime_descriptor:
            parser.error('--legacy checks discovery without a runtime profile.')
    elif not (args.runtime or args.runtime_descriptor):
        parser.error('Choose --runtime or --runtime-descriptor for goal-enabled authoring.')
    args.output.mkdir()
    args.output = args.output.resolve()
    binary = args.binary.resolve()
    # Reuse the regression client's real bounded stdio MCP transport and handshake.
    harness = ROOT/'tests/mcp_contract.py'
    sys.argv = [str(harness), str(binary)] + (['--windows-interop'] if args.windows_interop else [])
    client_api = runpy.run_path(str(harness))
    native, Client = client_api['native'], client_api['Client']
    course, suite = guide_blocks('Add a jump-and-finish course without a compiler')
    discover, label, checks = guide_blocks('Show a finish message when the player reaches the pad')
    hud, instruction_checks = guide_blocks('Retire the active instruction on completion')
    def receipt(name, value):
        (args.output/f'{name}.json').write_text(json.dumps(value,indent=2)+'\n', encoding='utf-8')

    def cli(name, *command, executable=binary):
        proc = subprocess.run([str(executable), *command], capture_output=True, text=True, timeout=90)
        (args.output/f'{name}.stdout').write_text(proc.stdout, encoding='utf-8')
        (args.output/f'{name}.stderr').write_text(proc.stderr, encoding='utf-8')
        assert proc.returncode == 0, (name, proc.stdout, proc.stderr)
        return json.loads(proc.stdout)['result']

    descriptor_path = descriptor_bytes = runtime = version = None
    if not args.legacy:
        version = cli('version', '--version')
        descriptor_path = (args.runtime.resolve()/'runtime.json' if args.runtime
                           else args.runtime_descriptor.resolve())
        assert descriptor_path.name == 'runtime.json', 'Choose the generated native runtime.json.'
        runtime = descriptor_path.parent
        descriptor_bytes = descriptor_path.read_bytes()
        descriptor = json.loads(descriptor_bytes)
        assert descriptor['format'] == 'poima.runtime' and descriptor['version'] == 1
        assert all(descriptor[descriptor_key] == version[native_key] for descriptor_key, native_key in (
            ('engine_version', 'version'), ('target_os', 'target_os'), ('target_arch', 'target_arch'))), (
                'Runtime descriptor does not match the authoring executable.', descriptor_path, version)
    project = args.output/'Course'
    cli('create', 'project', 'create', native(project), '--name', 'Verified Goal Course', '--gameplay')
    manifest = project/'project.poimaproject'
    world = project/'world.json'
    original = world.read_bytes()
    manifest_original = manifest.read_bytes()
    gameplay = {p.name: p.read_bytes() for p in (project/'gameplay-src').iterdir()}
    profiles = None
    selector = {'profile': 'creator', 'project': manifest.name}
    if not args.legacy:
        # An authoring-only descriptor does not establish a deployable runtime.
        products = args.output/'products'
        products.mkdir()
        profiles = args.output/'profiles.json'
        profiles.write_text(json.dumps(dict(format='poima.development-profiles', version=1,
            profiles=[dict(name='creator', project_root=native(project), output_root=native(products),
                runtime_root=native(runtime), exporter=native(binary), environment=[],
                precompiled_only=True,
                target_rid='win-x64' if version['target_os']=='Windows' else 'linux-x64')])),
            encoding='utf-8')

    client = Client(project=manifest, profiles=profiles)
    try:
        client.initialize()
        world_before = client.world('world.inspect')
        tools = client.rpc('tools/list')['tools']
        discovery_tool = next(tool for tool in tools if tool['name'] == 'poima_discover')
        if 'variant' not in discovery_tool['inputSchema']['properties']:
            discover.pop('variant', None)
        discovery = client.tool('poima_discover', discover)
        receipt('discovery', discovery)
        variants = discovery['methods']['world.transact']['properties']['ops']['items']['oneOf']
        ui = next(item for item in variants if item['properties']['op']['const'] == 'ui.element.set')
        elements = ui['properties']['element']['oneOf']
        labels = next(item for item in elements if item['properties']['kind']['const'] == 'label')
        goal_properties = labels['properties'].get('goal', {}).get('properties', {})
        transition = 'hide_label' in goal_properties
        if args.require_instruction_transition and not transition:
            assert client.world('world.inspect') == world_before and world.read_bytes() == original
            receipt('transition-refusal', dict(hide_label_advertised=False, authored_bytes_unchanged=True))
            raise SystemExit('Required instruction transition is missing from goal discovery: hide_label.')
        supported = 'goal' in labels['properties']
        assert supported != args.legacy, supported
        if args.legacy:
            assert client.world('world.inspect') == world_before and world.read_bytes() == original
            receipt('legacy-control', dict(goal_advertised=False, authored_bytes_unchanged=True))
            return
        assert [row['properties']['kind']['const'] for row in elements
                if 'goal' in row['properties']] == ['label']
        inspect = client.tool('poima_discover', {'view': 'method', 'name': 'runtime.ui.inspect'})
        inspect_schema = inspect['methods']['runtime.ui.inspect']
        receipt('runtime-ui-discovery', inspect_schema)
        focused_ui = any('id' in schema.get('properties', {})
                         for schema in inspect_schema.get('anyOf', [inspect_schema]))
        if args.verify_completed_save and not focused_ui:
            raise SystemExit('--verify-completed-save requires stable UI ID inspection.')
        finish_id = label['id']
        assert hud['id'] < finish_id
        if transition:
            assert focused_ui
            label['element']['goal']['hide_label'] = hud['id']
        goal_ops = [hud, label] if focused_ui else [label]
        for index, operations in enumerate((course, goal_ops)):
            revision = client.world('world.inspect')['revision']
            saved = world.read_bytes()
            request = dict(request_id=uuid.uuid4().hex, base_revision=revision, ops=operations)
            if index:
                client.world('world.transact', dict(request, base_revision=revision-1), error=-32009)
                assert world.read_bytes() == saved
                if transition:
                    client.world('world.transact', dict(request, request_id=uuid.uuid4().hex,
                                                        ops=[label], preview=True), error=-32602)
                    assert world.read_bytes() == saved
            preview = client.world('world.transact', dict(request, preview=True))
            assert not preview['committed'] and world.read_bytes() == saved
            receipt(f'preview-{index}', preview)
            result = client.world('world.transact', dict(request, request_id=uuid.uuid4().hex))
            assert result['committed'] and result['revision'] == revision+1
            receipt(f'commit-{index}', result)

        authored_ui = client.world('world.ui.list')
        expected_ui_ids = [op['id'] for op in goal_ops]
        assert authored_ui['next_after'] is None
        assert [row['id'] for row in authored_ui['elements']] == expected_ui_ids
        if transition:
            saved = world.read_bytes()
            client.world('world.transact', dict(request_id=uuid.uuid4().hex,
                base_revision=authored_ui['revision'], ops=[dict(op='ui.element.remove', id=hud['id'])]), error=-32602)
            assert world.read_bytes() == saved
        for group, key in zip(suite['groups'], ('blocked', 'arrival'), strict=True):
            for entry in checks[key]:
                assert entry['expect']['params'] == {'id': finish_id}
                if not focused_ui:
                    entry['expect']['params'] = {}
                group['sequence'].append(entry)
            if transition:
                group['sequence'].extend(instruction_checks[key])

        old_suite = client.world('project.verification.read', selector)
        suite_text = json.dumps(suite, indent=2)+'\n'
        saved_suite = client.tool('poima_checks', dict(method='project.verification.write',
            params=dict(selector, text=suite_text, expected_sha256=old_suite['sha256'])))
        suite_path = project/'game.verify.json'
        assert saved_suite['sha256'] == hashlib.sha256(suite_path.read_bytes()).hexdigest()
        receipt('suite', saved_suite)
        authored = world.read_bytes()
        revision = client.world('world.inspect')['revision']
        observed, ordering_controls = [], []
        for group in suite['groups']:
            session = uuid.uuid4().hex
            client.world('runtime.start', dict(session_id=session, revision=revision))
            tick = 0
            try:
                if focused_ui:
                    unfiltered = client.world('runtime.ui.inspect', dict(session_id=session, tick=0, limit=1))
                    assert unfiltered['elements'][0]['id'] == hud['id']
                    assert unfiltered['elements'][0]['effective_visible'] is True
                    ordering_controls.append(dict(group=group['name'], first=unfiltered['elements'][0]))
                for entry in group['sequence']:
                    if 'step' in entry:
                        params = dict(session_id=session, request_id=uuid.uuid4().hex, expected_tick=tick)
                        client.world('runtime.step', dict(params, **entry['step']))
                        tick += entry['step']['ticks']
                    else:
                        check = entry['expect']
                        reply = client.world(check['method'], dict(check['params'], session_id=session, tick=tick))
                        if check['method'] == 'runtime.ui.inspect':
                            expected_id = check['params'].get('id', finish_id)
                            assert [row['id'] for row in reply['elements']] == [expected_id]
                        actual = pointer(reply, check['path'])
                        if 'equals' in check:
                            assert equal_scalar(actual, check['equals']), (check, actual)
                        else:
                            low, high = check['between']
                            assert number(actual) and low <= actual <= high, (check, actual)
                        observed.append(dict(tick=tick, label=check['label'], actual=actual, method=check['method']))
            finally:
                client.world('runtime.stop', dict(session_id=session))
        receipt('live-checks', observed)
        if focused_ui:
            receipt('unfiltered-hud-controls', ordering_controls)
        assert world.read_bytes() == authored
        assert manifest.read_bytes() == manifest_original
        assert {p.name: p.read_bytes() for p in (project/'gameplay-src').iterdir()} == gameplay
    finally:
        client.close()

    if args.runtime:
        bundle = args.output/'Bundle'
        cli('project-build','project','build',native(manifest),'--runtime',native(args.runtime),'--output',native(bundle))
        game = bundle/'game.json'
        game_bytes = game.read_bytes()
        game_spec = json.loads(game_bytes)
        assert 'gameplay' not in game_spec
        bundle_sha256 = hashlib.sha256(game_bytes).hexdigest()
        report = args.output/'standalone-report.json'
        with relocated_standalone(project, bundle, saved_suite['sha256']) as (relocated, detached_suite):
            game = relocated/'game.json'
            assert hashlib.sha256(game.read_bytes()).hexdigest() == bundle_sha256
            assert hashlib.sha256(detached_suite.read_bytes()).hexdigest() == saved_suite['sha256']
            receipt('standalone-relocation', dict(
                original_project=str(project), original_bundle=str(bundle), relocated_game=str(game), detached_suite=str(detached_suite),
                bundle_sha256=bundle_sha256, suite_sha256=saved_suite['sha256']))
            result = cli('game-verify', 'game', 'verify', native(game), '--suite', native(detached_suite),
                         '--report', native(report), '--expected-suite-sha256', saved_suite['sha256'],
                         '--expected-bundle-sha256', bundle_sha256,
                         executable=relocated/game_spec['engine']['executable'])
            assert not project.exists() and not project.is_symlink()
            assert result['passed'] and result == json.loads(report.read_bytes())
            assert result['bundle_sha256'] == bundle_sha256 and result['suite_sha256'] == saved_suite['sha256']
            assert hashlib.sha256(game.read_bytes()).hexdigest() == bundle_sha256
            assert hashlib.sha256(detached_suite.read_bytes()).hexdigest() == saved_suite['sha256']
            for expected, actual in zip(suite['groups'], result['groups'], strict=True):
                assert actual['name'] == expected['name'] and actual['passed']
                assert len(actual['checks']) == sum('expect' in entry for entry in expected['sequence'])
            standalone = [check for group in result['groups'] for check in group['checks']]
            for source, exported in zip(observed, standalone, strict=True):
                assert exported['observed'] and not exported['actual_omitted'] and exported['passed']
                assert all(source[key] == exported[key] for key in ('tick', 'label', 'method'))
                assert equal_scalar(source['actual'], exported['actual']), (source, exported)
            receipt('standalone', result)
            if args.verify_completed_save:
                continuation = verify_completion_save(relocated/game_spec['engine']['executable'],
                    game, suite['groups'][1], finish_id, expected_ui_ids, args.output/'save-continuation', native,
                    instruction_id=hud['id'] if transition else None)
                assert not project.exists() and hashlib.sha256(game.read_bytes()).hexdigest() == bundle_sha256
                receipt('save-continuation', continuation)
    assert descriptor_path.read_bytes() == descriptor_bytes
    receipt('qualification', dict(native_mcp=True, authored_checks=len(observed),
                                  focused_ui=focused_ui, hides_instruction=transition,
                                  authored_ui_ids=expected_ui_ids,
                                  standalone_verified=args.runtime is not None,
                                  runtime_descriptor_sha256=hashlib.sha256(descriptor_bytes).hexdigest(),
                                  suite_sha256=hashlib.sha256(suite_path.read_bytes()).hexdigest()))


if __name__ == '__main__':
    main()
