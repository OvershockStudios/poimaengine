#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reopen staged particle and audio port bindings through a project manifest."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import traceback

from world_terrain_contract import encode, rpc, success, tree_hashes, uid
from world_water_contract import TILES, WaterContract, component

PARTICLE = uid(1100)
AUDIO = uid(1101)


class Repair(WaterContract):
    def cook(self, params, port):
        storage = dict(reservoirs=[dict(id='header', floor_height_m=0, area_m2=1,
                                        capacity_m3=2, initial_volume_m3=.85)],
                       ports=[dict(id=port, **{'from': {'reservoir': 'header'}, 'to': {'cell': [0, 0]}},
                                   sill_height_m=0, conductance_m2_s=12, max_flow_m3_s=20, openness=0)])
        args = params | dict(storage=storage)
        plan = self.world_call('world.water.plan', **args)
        assert self.world_call('world.water.cook', **args, expected_plan_sha256=plan['plan_sha256']) == plan
        return plan['plan_sha256']

    def refuse_strict_project_commands(self, expected):
        rejected_output = self.root/'Rejected export'
        for arguments in (('inspect', self.native(self.manifest)),
                          ('build', self.native(self.manifest), '--output', self.native(rejected_output),
                           '--runtime', self.native(self.root))):
            command = [str(self.args.binary.resolve()), 'project', *arguments]
            child = subprocess.run(command, text=True, encoding='utf-8', capture_output=True, timeout=60)
            call = dict(argv=command, exit=child.returncode, stdout=child.stdout, stderr=child.stderr)
            self.calls.append(call)
            reply = json.loads(child.stdout)
            assert child.returncode != 0 and reply['status'] == 'error', call
            assert reply['diagnostics'][0]['message'] == expected, reply
        assert not rejected_output.exists()

    def verify_incomplete(self, revision, prefix, port):
        expected = f'{prefix} references an unknown storage port: {port}.'
        # Check the payload and retained prior revision independently of the
        # lock sidecar, which can be created by a fresh authoring owner.
        before = tree_hashes(self.project)
        raw = self.cases(('open', rpc('world.inspect')), raw_world=True)
        assert raw['open']['revision'] == revision, raw
        results = self.cases(('open', rpc('world.inspect')), ('dependencies', rpc('world.dependencies'), -32050),
                             ('play', self.start(uid(1179), revision), -32050))
        assert results['open'] == raw['open'], results
        assert results['dependencies']['message'] == results['play']['message'] == expected, results
        self.refuse_strict_project_commands(expected)
        assert tree_hashes(self.project) == before

    def run(self):
        recipe, _, revision = self.arm_terrain()
        params = dict(revision=revision, terrain=dict(source=recipe.name),
                      expected_terrain_recipe_sha256=self.terrain['recipe_sha256'], tile_entities=TILES,
                      grid=dict(cells_x=4, cells_z=2, cell_size_m=1, origin_x_m=10, origin_z_m=-4),
                      initial_depths_m=[.25]*8)
        spill = self.cook(params, 'spill')
        drain = self.cook(params, 'replacement')

        clip = Path(__file__).resolve().parents[1]/'examples/assets/acoustic-probe.wav'
        audio_asset = self.world_call('asset.audio.import', source=self.native(clip))['asset']

        def spray(port):
            return component(PARTICLE, 'ParticleEmitter', dict(spawn_space='local', simulation_space='world',
                lifetime_ticks=12, live_limit=32, size_m=.065, linear_rgb=[.45,.83,1], seed='0000000000000442',
                water_flow=dict(port=port, microlitres_per_particle=300000, max_particles_per_tick=24)))

        def sound(port):
            return component(AUDIO, 'AudioEmitter', dict(asset=audio_asset, gain=1, loop=True, enabled=True,
                water_flow=dict(port=port, full_discharge_m3_s=.3)))

        def edit(request, *ops):
            nonlocal revision
            result = success(self.world_calls(self.transaction(revision, request, *ops))[0])
            assert result['committed'] and result['revision'] == revision+1, result
            revision += 1

        edit(1110, dict(op='entity.create', id=PARTICLE, name='Spill spray'), spray('spill'))
        self.verify_incomplete(revision, 'Water-driven particle emitter', 'spill')
        # The new emitter precedes the binding in the same transaction.
        edit(1111, dict(op='entity.create', id=AUDIO, name='Spill audio'), sound('spill'),
             dict(op='water.set', asset=spill))
        self.verify_complete(revision)

        edit(1112, dict(op='water.set', asset=drain))
        self.verify_incomplete(revision, 'Water-driven particle emitter', 'spill')
        edit(1113, spray('replacement'))
        self.verify_incomplete(revision, 'Water-driven audio', 'spill')

        before = tree_hashes(self.project)
        invalid = self.transaction(revision, 1114, sound('replacement'), dict(op='water.set', asset='f'*64))
        self.cases(('bad water asset', invalid, -32050))
        assert tree_hashes(self.project) == before
        assert self.world_call('world.inspect')['revision'] == revision

        # Repair with the binding before both emitters, and reuse the refused
        # request identity to prove it did not add a durable receipt.
        edit(1114, dict(op='water.set', asset=spill), spray('spill'), sound('spill'))
        self.verify_complete(revision)
        self.verify_draft_reopen(revision, spray)
        self.measurements['final_revision'] = revision
        self.measurements['assets'] = dict(spill=spill, replacement=drain, clip=audio_asset)

    def verify_complete(self, revision):
        cases = self.cases(('dependencies', rpc('world.dependencies')), ('play', self.start(uid(1180), revision)))
        assert cases['dependencies']['needs_particle_water_flow'] and cases['dependencies']['needs_audio_water_flow']
        assert cases['play']['authored_revision'] == revision
        checked = success(json.loads(self.cli('project', 'inspect', self.native(self.manifest))))
        assert checked['revision'] == revision


    def verify_draft_reopen(self, revision, spray):
        source = tree_hashes(self.project)
        checkpoint = self.root/'Base checkpoint'
        result = success(json.loads(self.cli('project', 'checkpoint', self.native(self.manifest),
                                            '--output', self.native(checkpoint))))
        worker = self.root/'Worker draft'
        self.cli('project', 'draft', self.native(checkpoint/'checkpoint.json'), '--output', self.native(worker),
                 '--expected-base-sha256', result['source_sha256'])
        draft = worker/self.manifest.name

        def mcp(request):
            replies = self.cli('mcp', '--project', self.native(draft), '--draft', stdin=[
                rpc('initialize', protocolVersion='2024-11-05', capabilities={},
                    clientInfo=dict(name='flow-repair', version='1')) | dict(id=1),
                dict(jsonrpc='2.0', method='notifications/initialized'),
                rpc('tools/call', name='poima_call', arguments=dict(method=request['method'],
                                                                   params=request.get('params', {}))) | dict(id=2)])
            initialized, called = map(json.loads, replies.splitlines())
            assert initialized['id'] == 1 and called['id'] == 2, replies
            assert called['result']['isError'] is False, called
            return success(called['result']['structuredContent'])

        staged = mcp(self.transaction(revision, 1140, spray('draft.missing')))
        assert staged['committed'] and staged['revision'] == revision+1, staged
        repaired = mcp(self.transaction(revision+1, 1141, spray('spill')))
        assert repaired['committed'] and repaired['revision'] == revision+2, repaired
        inspected = success(json.loads(self.cli('project', 'inspect', self.native(draft))))
        assert inspected['revision'] == revision+2
        assert tree_hashes(self.project) == source
        self.measurements['draft_repaired_revision'] = revision+2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()

    def execute(root):
        repair = Repair(args, root)
        report = dict(passed=False, calls=repair.calls, measurements=repair.measurements)
        try:
            repair.run()
            report['passed'] = True
        except Exception:
            report['failure'] = traceback.format_exc()
            raise
        finally:
            (root/'evidence.json').write_text(encode(report)+'\n', encoding='utf-8')

    if args.output:
        args.output.mkdir(parents=True)
        execute(args.output.resolve())
    else:
        scratch = Path(__file__).resolve().parents[1]/'build/project-water-flow-repair'
        scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as output:
            execute(Path(output))
    print('Project authoring reopened staged flow bindings. Play and export required resolved ports.')


if __name__ == '__main__':
    main()
