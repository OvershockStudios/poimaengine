#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Adopt a published static grip into its creator project and replay a relocated NativeAOT game."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from runtime_pose_frames import id_request
from static_grip_motion import SmoothGame, attach, continue_braking, command
from static_hand_grip import RIG, configure
import world_physical_contract as native

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/python'))
from poima_client import WorldClient


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cli(binary, output, label, *arguments):
    result = subprocess.run([str(binary), *arguments], stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, timeout=120)
    (output / f'{label}.stdout.json').write_bytes(result.stdout)
    (output / f'{label}.stderr.log').write_bytes(result.stderr)
    response = json.loads(result.stdout)
    assert result.returncode == 0 and response['status'] == 'ok', response
    return response['result']


class ClientOwner:
    def __init__(self, client):
        self.client = client

    def rpc(self, method, params=None, error=None):
        assert error is None
        return self.client.call(method, params)


def bundled_game(client, revision, saves, expected_hash):
    owner = ClientOwner(client)
    description = owner.rpc('world.describe')
    assert description['read_only'] is True and description['mode'] == 'read_only_runtime'
    status = owner.rpc('runtime.status')
    assert status['tick'] == 0 and owner.rpc('player.inspect')['active'] is False
    game = SmoothGame(owner, revision, saves, {}, configure_saves=False)
    game.id = status['session_id']
    inspected = game.call('runtime.gameplay.inspect', tick=0, include_schema=True)
    game.game_revision = inspected['revision']
    module = inspected['module']
    assert module['backend'] == 'native_aot' and module['assembly_sha256'] == expected_hash
    assert module['native_diagnostics'] == dict(dynamic_code_supported=False, dynamic_code_compiled=False)
    return game, module


def warm_run(game):
    attach(game.owner, game.id)
    game.structure = 1
    game.step(4, [command(2, 1, 0, playing=True, blend=10)])
    before = game.snapshot()
    assert before['grip']['weight'] == .5
    game.edit(Closed=0, TransitionTicks=24)
    game.step()
    checkpoint_state = game.snapshot()
    assert checkpoint_state['values']['SourceVelocity'] == 1/6
    assert checkpoint_state['values']['PlanElapsed'] == 1
    checkpoint = game.save('braking')
    continuation = continue_braking(game, partitioned=False)
    expected = game.save('continued')
    return checkpoint_state, checkpoint, continuation, expected


def launch(args, bundle, saves, label):
    binary = bundle / 'runtime' / 'bin' / args.binary.name
    return WorldClient.open_game(str(binary), native.native(bundle/'game.json'),
        save_root=native.native(saves), close_timeout=20, trace_directory=args.output/label)


def record_close(client, report):
    client.close()
    transport = client.transport
    assert transport.returncode == 0 and not transport.stderr_tail
    report.append(dict(pid=transport.process_id, exit_code=transport.returncode))


def verify_relocated(args, relocated, revision, descriptor, library_hash):
    owners = []
    assert not args.project.exists() and not args.artifact.exists()
    bundled_descriptor = relocated / json.loads((relocated/'game.json').read_bytes())['gameplay']['descriptor']
    relocated_binary = relocated/'runtime/bin'/args.binary.name
    cli(relocated_binary, args.output, 'inspect', 'game', 'inspect', native.native(relocated/'game.json'))
    saves = args.output/'saves'
    saves.mkdir()
    warm = launch(args, relocated, saves, 'warm')
    try:
        game, module = bundled_game(warm, revision, saves, library_hash)
        assert module['schema'] == descriptor['schema']
        initial, checkpoint, continued, expected = warm_run(game)
    finally:
        record_close(warm, owners)

    cold = launch(args, relocated, saves, 'cold')
    try:
        game, cold_module = bundled_game(cold, revision, saves, library_hash)
        assert module == cold_module
        replacement = id_request()
        result = game.owner.rpc('save.load', dict(request_id=id_request(), configuration_generation=1,
            slot='braking', expected_generation=1, revision=revision, expected_session_id=game.id,
            expected_tick=0, expected_gameplay_revision=game.game_revision, expected_structure_revision=0,
            new_session_id=replacement))
        assert result['session_id'] == replacement and result['tick'] == 5
        game.id, game.tick, game.structure = replacement, 5, 1
        game.game_revision = game.call('runtime.gameplay.inspect')['revision']
        assert game.snapshot() == initial
        assert game.save('restored') == checkpoint
        assert continue_braking(game, partitioned=True) == continued
        assert game.save('continued-cold') == expected
    finally:
        record_close(cold, owners)
    assert owners[0]['pid'] != owners[1]['pid']
    assert not args.project.exists() and not args.artifact.exists()
    evidence = dict(passed=True, executable_sha256=sha(relocated_binary),
        native_library_sha256=library_hash, native_payloads=descriptor['files'],
        descriptor_sha256=sha(bundled_descriptor), game_sha256=sha(relocated/'game.json'),
        checkpoint_sha256=hashlib.sha256(checkpoint).hexdigest(),
        continuation_sha256=hashlib.sha256(expected).hexdigest(),
        exact_archive_pairs=2, owners=owners, brake=initial['grip']['weight'],
        near_bound=continued['reversal_near_lower_bound'])
    (args.output/'report.json').write_text(json.dumps(evidence, indent=2)+'\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('binary', 'runtime', 'project', 'artifact', 'output'):
        parser.add_argument('--'+name, required=True, type=Path)
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args()
    for name in ('binary', 'runtime', 'project', 'artifact', 'output'):
        setattr(args, name, getattr(args, name).resolve())
    args.output.mkdir()
    native.ARGS, native.DEADLINE = args, time.monotonic() + 180
    manifest = args.project/'project.poimaproject'
    world = args.project/'world.json'
    assert (args.project/'gameplay-src/Game.csproj').is_file() and args.artifact.is_file()
    base_revision = json.loads(world.read_bytes())['revision']
    with (args.output/'initial-project.json').open('wb') as record:
        record.write(manifest.read_bytes())
    owner = native.Session(args.output/'author', world=world)
    try:
        revision, grip = configure(owner, base_revision=base_revision)
        clip = grip['layer']['clip']
        spectator = dict(grip['layer'], slot=2, clip=0, playing=True, mask=[])
        revision = native.transact(owner, [native.component(RIG, 'AnimationRig', dict(asset=grip['asset'],
            clip=1, time=0, speed=1, playing=True, loop=False, layers=[grip['layer'], spectator]))], revision)['revision']
    finally:
        owner.close()

    request = args.output/'adopt-request.json'
    request.write_text(json.dumps(dict(request_id=id_request(), expected_project_sha256=sha(manifest),
        expected_artifact_sha256=sha(args.artifact), values=dict(Rig=RIG, Slot=1, Clip=clip,
            Closed=1, TransitionTicks=8))), encoding='utf-8')
    descriptor = json.loads(args.artifact.read_bytes())
    library = args.artifact.parent/descriptor['library']
    library_hash = sha(library)
    cli(args.binary, args.output, 'adopt', 'project', 'adopt-gameplay', native.native(manifest),
        '--artifact', native.native(args.artifact), '--request', native.native(request))
    bundled = args.output/'initial-export'
    cli(args.binary, args.output, 'export', 'project', 'build', native.native(manifest),
        '--output', native.native(bundled), '--runtime', native.native(args.runtime))
    relocated = args.output/'relocated'
    bundled.rename(relocated)
    manifest = json.loads((relocated/'game.json').read_bytes())
    assert manifest['source']['revision'] == revision
    bundled_descriptor = relocated/manifest['gameplay']['descriptor']
    assert sha(bundled_descriptor) == sha(args.artifact)
    assert sha(bundled_descriptor.parent/descriptor['library']) == library_hash
    assert sha(relocated/'runtime/bin'/args.binary.name) == sha(args.binary)
    for row in descriptor['files']:
        path = bundled_descriptor.parent/row['path']
        assert path.stat().st_size == row['size'] and sha(path) == row['sha256']
    assert not any(path.name.lower() in {'poima.animation.dll', 'projectgameplay.dll', 'game.csproj'}
                   or path.suffix.lower() in {'.cs', '.deps.json'} for path in relocated.rglob('*'))

    # The test owns fresh inputs. Temporarily withdraw both original selectors
    # throughout verification and both native standalone process lifetimes.
    hidden_project = args.project.with_name(args.project.name+'-held')
    hidden_artifact = args.artifact.parent.with_name(args.artifact.parent.name+'-held')
    assert not hidden_project.exists() and not hidden_artifact.exists()
    args.project.rename(hidden_project)
    try:
        args.artifact.parent.rename(hidden_artifact)
        try:
            assert not bundled.exists()
            verify_relocated(args, relocated, revision, descriptor, library_hash)
        finally:
            hidden_artifact.rename(args.artifact.parent)
    finally:
        hidden_project.rename(args.project)
    print('Verified the relocated NativeAOT module and two complete save pairs.')


if __name__ == '__main__':
    main()
