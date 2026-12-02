#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check continuous fitted-water authoring, canonical assets and export admission."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import traceback

from water_foam_transport_authoring import OPTICS, PROFILE as TRANSPORT
from world_terrain_contract import file_hash, read_inventory, rpc, success, tree_hashes, uid
from world_water_contract import TILES, WaterContract

FEATURE = 'water_continuous_surface'
NEEDS = 'needs_' + FEATURE
PROFILE = {'max_stage_step_m': .18}
FOAM_FEATURE = 'water_foam_surface'
FOAM_NEEDS = 'needs_' + FOAM_FEATURE
FOAM_STYLE = {'scale_m': .37, 'density_scale': .7}
CONTINUOUS_REFUSAL = 'Water continuous surface requires a compatible Vulkan runtime.'
FOAM_REFUSAL = 'Installed runtime does not support transported foam surface styling.'


class ContinuousSurfaceAuthoring(WaterContract):
    def cook(self, params, version):
        plan = self.world_call('world.water.plan', **params)
        pin = plan['plan_sha256']
        assert self.world_call('world.water.cook', **params, expected_plan_sha256=pin) == plan
        package = self.assets / (pin + '.pwater')
        assert file_hash(package) == pin and package.stat().st_size == plan['asset_bytes']
        assert json.loads(package.read_bytes())['version'] == version
        return plan, package

    def check_discovery(self):
        section = self.world_call('world.describe', view='section', name=FEATURE)['sections'][FEATURE]
        assert section['available'] is True and section['profile'] == 'world.water.plan.optics.continuous_surface'
        assert section['runtime_feature'] == FEATURE and section['observation'] == 'runtime.water.inspect'
        foam_profiles = []
        for method in ('world.water.plan', 'world.water.cook'):
            schema = self.world_call('world.describe', view='method', name=method)
            optics = schema['methods'][method]['properties']['optics']
            continuous = optics['properties']['continuous_surface']
            assert continuous['required'] == ['max_stage_step_m'] and not continuous['additionalProperties']
            assert continuous['properties']['max_stage_step_m'] == dict(type='number', minimum=.001, maximum=3.)
            assert {'required': ['continuous_surface']} in optics['if']['anyOf']
            assert optics['then']['properties']['follow_terrain'] == {'const': True}
            foam_profiles.append('foam_surface' in optics['properties'])
        assert foam_profiles[0] == foam_profiles[1]
        if self.args.require_foam_surface:
            assert foam_profiles[0], 'Integrated candidate must disclose foam_surface.'
        return foam_profiles[0]

    def reject_plans(self, active):
        optics = active['optics']
        invalid = {
            'missing_stage_step': {},
            'null_profile': None,
            'nonobject': .18,
            'boolean_stage_step': {'max_stage_step_m': True},
            'string_stage_step': {'max_stage_step_m': '0.18'},
            'unknown_field': PROFILE | {'strength': 1},
            'under_minimum': {'max_stage_step_m': .000999},
            'over_maximum': {'max_stage_step_m': 3.000001},
        }
        before, assets = self.world.read_bytes(), read_inventory(self.assets)
        cases = [(label, rpc('world.water.plan', **(active | {'optics': optics | {'continuous_surface': value}})), -32602)
                 for label, value in invalid.items()]
        for label, value in (
                ('unfitted', optics | {'follow_terrain': False}),
                ('implicit_unfitted', {key: val for key, val in optics.items() if key != 'follow_terrain'}),
                ('unknown_optics', optics | {'continuous_surfaces': PROFILE})):
            cases.append((label, rpc('world.water.plan', **(active | {'optics': value})), -32602))
        cases.append(('stale_pin', rpc('world.water.cook', **active, expected_plan_sha256='0' * 64), -32009))
        self.cases(*cases)
        assert self.world.read_bytes() == before and read_inventory(self.assets) == assets

    def reject_assets(self, package, revision):
        source = json.loads(package.read_bytes())
        optics = source['optics']
        variants = {
            'old_version': source | {'version': 26},
            'future_version': source | {'version': 29},
            'missing_opt_in': source | {'optics': {key: val for key, val in optics.items() if key != 'continuous_surface'}},
            'unknown_profile_key': source | {'optics': optics | {'continuous_surface': PROFILE | {'strength': 1}}},
            'outside_bounds': source | {'optics': optics | {'continuous_surface': {'max_stage_step_m': 0}}},
            'unfitted': source | {'optics': optics | {'follow_terrain': False}},
        }
        data = {label: json.dumps(row, separators=(',', ':'), sort_keys=True).encode() for label, row in variants.items()}
        data['noncanonical_bytes'] = package.read_bytes() + b'\n'
        before = self.world.read_bytes()
        for number, (label, raw) in enumerate(data.items(), 8800):
            pin = hashlib.sha256(raw).hexdigest()
            (self.assets / (pin + '.pwater')).write_bytes(raw)
            self.cases((label, self.transaction(revision, number, {'op': 'water.set', 'asset': pin}), -32050))
            assert self.world.read_bytes() == before

    def bind(self, revision, plan, request):
        expected = 'continuous_surface' in plan['optics']
        foam = 'foam_surface' in plan['optics']
        pin = plan['plan_sha256']
        result = self.cases(('bind', self.transaction(revision, request, {'op': 'water.set', 'asset': pin})))['bind']
        assert result['committed'] and result['revision'] == revision + 1
        projects = success(json.loads(self.cli('project', 'inspect', self.native(self.manifest))))
        for report in (self.world_call('world.dependencies'), projects):
            assert report['revision'] == revision + 1 and report.get(NEEDS, False) is expected
            assert report.get(FOAM_NEEDS, False) is foam
            assert any(asset['sha256'] == pin for asset in report['assets'])
        session = uid(request + 10)
        observation = self.cases(('start', self.start(session, revision + 1)),
                                 ('state', self.state(session, 0)), ('close', rpc('session.close')))
        assert observation['close']['closed']
        assert observation['state']['optics'] == plan['optics']
        return revision + 1

    def reject_export(self, runtime, message=CONTINUOUS_REFUSAL):
        output = self.root / 'Refused export'
        command = [str(self.args.binary.resolve()), 'project', 'build', self.native(self.manifest),
                   '--output', self.native(output), '--runtime', self.native(runtime)]
        result = subprocess.run(command, capture_output=True, text=True, timeout=60)
        self.calls.append(dict(argv=command, exit=result.returncode, stdout=result.stdout, stderr=result.stderr))
        assert result.returncode == 4 and not output.exists(), result
        assert message in result.stdout, result

    def verify_export(self, runtime, plan):
        descriptor = json.loads((runtime / 'runtime.json').read_bytes())
        assert descriptor['features'].get(FEATURE) is True
        foam = 'foam_surface' in plan['optics']
        if foam:
            assert descriptor['features'].get(FOAM_FEATURE) is True
        caps = [(FEATURE, CONTINUOUS_REFUSAL)] + ([(FOAM_FEATURE, FOAM_REFUSAL)] if foam else [])
        for feature, refusal in caps:
            without = self.root / f'Runtime without {feature}'
            without.mkdir()
            reduced = descriptor | {'features': {k: v for k, v in descriptor['features'].items() if k != feature}}
            (without / 'runtime.json').write_text(json.dumps(reduced), encoding='utf-8')
            self.reject_export(without, refusal)
        output = self.root / 'Built continuous water'
        success(json.loads(self.cli('project', 'build', self.native(self.manifest),
                                    '--output', self.native(output), '--runtime', self.native(runtime))))
        relocated = self.root / 'Relocated continuous water'
        output.rename(relocated)
        before = tree_hashes(relocated)
        hidden = self.root / 'Hidden authoring project'
        self.project.rename(hidden)
        try:
            game = success(json.loads(self.cli('game', 'inspect', self.native(relocated / 'game.json'))))
            assert game[NEEDS] is True and game.get(FOAM_NEEDS, False) is foam
            asset = relocated / 'content/world.json.assets' / (plan['plan_sha256'] + '.pwater')
            assert file_hash(asset) == plan['plan_sha256'] and tree_hashes(relocated) == before
        finally:
            hidden.rename(self.project)
        self.measurements['relocated_bundle_inspected'] = True

    def run(self):
        recipe, raw, revision = self.arm_terrain()
        base = dict(revision=revision, terrain={'source': recipe.name}, tile_entities=TILES,
                    expected_terrain_recipe_sha256=self.terrain['recipe_sha256'],
                    grid=dict(cells_x=4, cells_z=2, cell_size_m=1, origin_x_m=10, origin_z_m=-4),
                    initial_depths_m=[.4] * 8)
        fitted = base | {'optics': OPTICS}
        active = base | {'optics': OPTICS | {'continuous_surface': PROFILE}}
        foam_available = self.check_discovery()
        self.reject_plans(active)
        legacy_cohorts = []
        for params, version in ((base, 1), (fitted, 10), (fitted | {'foam_transport': TRANSPORT}, 26)):
            plan, asset = self.cook(params, version)
            assert 'continuous_surface' not in json.loads(asset.read_bytes()).get('optics', {})
            if self.args.baseline:
                call = rpc('world.water.plan', **params) | {'id': 1}
                reply = self.cli('world', '--project', self.native(self.manifest), stdin=[call], executable=self.args.baseline)
                assert success(json.loads(reply)) == plan
            legacy_cohorts.append(dict(version=version, pin=plan['plan_sha256']))
        for step in (.001, 3):
            params = base | {'optics': OPTICS | {'continuous_surface': {'max_stage_step_m': step}}}
            assert self.cook(params, 28)[0]['optics']['continuous_surface']['max_stage_step_m'] == step
        plan, package = self.cook(active, 28)
        assert plan['optics']['continuous_surface'] == PROFILE == json.loads(package.read_bytes())['optics']['continuous_surface']
        inline = active | {'terrain': {'recipe': raw}, 'optics': dict(reversed(list(active['optics'].items())))}
        assert self.world_call('world.water.plan', **inline) == plan
        combined, mixed = self.cook(active | {'foam_transport': TRANSPORT}, 28)
        assert combined['plan_sha256'] != plan['plan_sha256'] and json.loads(mixed.read_bytes())['foam_transport'] == TRANSPORT
        self.reject_assets(package, revision)
        baseline, _ = self.cook(fitted, 10)
        revision = self.bind(revision, baseline, 8810)
        revision = self.bind(revision, plan, 8811)
        if self.args.previous_runtime_root:
            descriptor = json.loads((self.args.previous_runtime_root / 'runtime.json').read_bytes())
            assert not descriptor['features'].get(FEATURE, False)
            self.reject_export(self.args.previous_runtime_root)
        export_plan = plan
        if foam_available:
            styled = fitted | {'revision': revision, 'optics': OPTICS | {'foam_surface': FOAM_STYLE}, 'foam_transport': TRANSPORT}
            styled_plan, styled_asset = self.cook(styled, 27)
            assert json.loads(styled_asset.read_bytes())['optics']['foam_surface'] == FOAM_STYLE
            mixed_params = styled | {'optics': styled['optics'] | {'continuous_surface': PROFILE}}
            export_plan, mixed_asset = self.cook(mixed_params, 28)
            assert export_plan['plan_sha256'] != styled_plan['plan_sha256']
            assert json.loads(mixed_asset.read_bytes())['optics'] == export_plan['optics']
            revision = self.bind(revision, styled_plan, 8812)
            self.bind(revision, export_plan, 8813)
            self.measurements['mixed_profiles'] = dict(v27=styled_plan['plan_sha256'], v28=export_plan['plan_sha256'])
        if self.args.runtime_root:
            self.verify_export(self.args.runtime_root, export_plan)
        self.measurements.update(legacy_cohorts=legacy_cohorts, matched_prior_engine=bool(self.args.baseline),
                                 asset=plan['plan_sha256'], profile=PROFILE, version=28,
                                 incompatible_export_refused=bool(self.args.previous_runtime_root))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path, help='retain requests, assets and evidence here')
    parser.add_argument('--baseline', type=Path, help='previous engine to compare omitted profile plans')
    parser.add_argument('--previous-runtime-root', type=Path, help='same-version Vulkan descriptor missing the feature')
    parser.add_argument('--runtime-root', type=Path, help='matching installed Vulkan runtime with the feature')
    parser.add_argument('--require-foam-surface', action='store_true', help='require and test the integrated v27 styling profile')
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='continuous-water-') as scratch:
        root = Path(tempfile.mkdtemp(prefix='continuous-water-', dir=args.output)) if args.output else Path(scratch)
        fixture = ContinuousSurfaceAuthoring(args, root)
        evidence = dict(passed=False, calls=fixture.calls, measurements=fixture.measurements)
        try:
            fixture.run()
            evidence['passed'] = True
        except BaseException:
            evidence['failure'] = traceback.format_exc()
            raise
        finally:
            if args.output:
                path = root / 'evidence.json'
                path.write_text(json.dumps(evidence, indent=2, allow_nan=False) + '\n', encoding='utf-8')
                print(path)


if __name__ == '__main__':
    main()
