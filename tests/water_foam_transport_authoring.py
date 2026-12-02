#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check foam transport authoring, cooked compatibility and feature-gated relocation."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile
import traceback

from world_terrain_contract import file_hash, read_inventory, rpc, success, tree_hashes, uid
from world_water_contract import TILES, WaterContract

FEATURE = 'water_foam_transport'
NEEDS = 'needs_' + FEATURE
PROFILE = dict(max_depth_m=.75, min_froude=.25, half_life_s=2, source_strength=.8)
OPTICS = dict(extinction_per_m=[.6, .2, .1], scattered_radiance=[.1, .2, .3], follow_terrain=True)


class FoamTransportAuthoring(WaterContract):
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
        assert section['available'] is True and section['profile'] == 'world.water.plan.foam_transport'
        assert section['runtime_feature'] == FEATURE and section['observation'] == 'runtime.water.inspect'
        schema = self.world_call('world.describe', view='method', name='world.water.plan')
        profile = schema['methods']['world.water.plan']['properties']['foam_transport']
        assert set(profile['required']) == set(PROFILE) and not profile['additionalProperties']
        assert profile['properties']['max_depth_m']['minimum'] == .02
        assert profile['properties']['min_froude']['maximum'] == 4
        assert profile['properties']['half_life_s']['maximum'] == 60
        assert profile['properties']['source_strength']['minimum'] == 0

    def check_plan_rejections(self, plain, active):
        invalid_profiles = {
            'extra_field': PROFILE | {'width': 1},
            'missing_field': {field: value for field, value in PROFILE.items() if field != 'max_depth_m'},
            'wrong_object_type': None,
            'boolean_strength': PROFILE | {'source_strength': True},
            'negative_strength': PROFILE | {'source_strength': -.01},
            'excessive_strength': PROFILE | {'source_strength': 1.01},
            'insufficient_depth': PROFILE | {'max_depth_m': .01},
            'excessive_depth': PROFILE | {'max_depth_m': 3.1},
            'insufficient_froude': PROFILE | {'min_froude': .04},
            'excessive_froude': PROFILE | {'min_froude': 4.1},
            'insufficient_half_life': PROFILE | {'half_life_s': .09},
            'excessive_half_life': PROFILE | {'half_life_s': 60.1},
            'invalid_disabled_profile': PROFILE | {'half_life_s': 0, 'source_strength': 0},
        }
        before, assets = self.world.read_bytes(), read_inventory(self.assets)
        self.cases(*[(label, rpc('world.water.plan', **(active | {'foam_transport': profile})), -32602)
                     for label, profile in invalid_profiles.items()],
                   ('unfitted', rpc('world.water.plan', **(active | {'optics': OPTICS | {'follow_terrain': False}})), -32602),
                   ('no_optics', rpc('world.water.plan', **(plain | {'foam_transport': PROFILE})), -32602),
                   ('stale_pin', rpc('world.water.cook', **active, expected_plan_sha256='0' * 64), -32009))
        assert self.world.read_bytes() == before and read_inventory(self.assets) == assets

    def check_asset_rejections(self, package, revision):
        raw = package.read_bytes()
        asset = json.loads(raw)
        mutations = {
            'legacy_version': asset | {'version': 25},
            'future_version': asset | {'version': 27},
            'no_profile': {field: value for field, value in asset.items() if field != 'foam_transport'},
            'disabled_profile': asset | {'foam_transport': PROFILE | {'source_strength': 0}},
            'unfitted_profile': asset | {'optics': OPTICS | {'follow_terrain': False}},
        }
        variants = {name: json.dumps(doc, separators=(',', ':'), sort_keys=True).encode()
                    for name, doc in mutations.items()}
        variants['noncanonical_bytes'] = raw + b'\n'
        before = self.world.read_bytes()
        for request, (name, data) in enumerate(variants.items(), 8100):
            sha = hashlib.sha256(data).hexdigest()
            (self.assets / (sha + '.pwater')).write_bytes(data)
            self.cases((name, self.transaction(revision, request, dict(op='water.set', asset=sha)), -32050))
            assert self.world.read_bytes() == before

    def bind(self, revision, plan, request, required):
        pin = plan['plan_sha256']
        result = success(self.world_calls(self.transaction(revision, request, dict(op='water.set', asset=pin)))[0])
        assert result['committed'] and result['revision'] == revision + 1
        world = self.world_call('world.dependencies')
        project = success(json.loads(self.cli('project', 'inspect', self.native(self.manifest))))
        for report in (world, project):
            assert report['revision'] == revision + 1 and report.get(NEEDS, False) is required
            assert any(asset['sha256'] == pin for asset in report['assets'])
        return revision + 1

    def check_runtime_inspection(self, revision, enabled):
        session = uid(8251 if enabled else 8250)
        receiver, donor, dry = [0, 0], [1, 0], [2, 0]
        samples = [receiver, donor, dry]
        observations = self.cases(
            ('mounted', self.start(session, revision)),
            ('initial', self.state(session, 0, cells=samples)),
            ('too_many', self.state(session, 0, cells=[receiver] * 65), -32602),
            ('stepped', self.step(session, 0, 1, 8252)),
            ('stale', self.state(session, 0, cells=samples), -32009),
            ('advanced', self.state(session, 1, cells=[dry, receiver, donor])),
            ('summary', self.state(session, 1, cells=[])),
        )
        initial, advanced, summary = (observations[key] for key in ('initial', 'advanced', 'summary'))
        assert initial['tick'] == 0 and advanced['tick'] == summary['tick'] == 1
        assert [cell['cell'] for cell in advanced['cells']] == [dry, receiver, donor]
        assert summary['cells'] == []
        if not enabled:
            for observation in (initial, advanced, summary):
                assert 'foam_transport' not in observation
                assert all('foam_transport' not in row for row in observation['cells'])
            self.measurements['omitted_foam_observation'] = advanced
            return

        keys = ('before_m3', 'generated_m3', 'drained_m3', 'decayed_m3', 'discarded_m3', 'after_m3')
        assert initial['foam_transport'] == PROFILE | {'last_report': dict.fromkeys(keys, 0)}
        assert all(cell['foam_transport'] == dict(amount_m=0, coverage=0) for cell in initial['cells'])
        # The eastern donor has .75 m water and the western sill is .25 m
        # higher. The .125 m receiver sets the opposing head. The resulting
        # Froude proxy saturates the source ramp at the authored .25 cutoff.
        transferred = (.75 - .25 - .125) * .1
        generated = transferred * PROFILE['source_strength']
        after_decay = generated * 2 ** (-1 / (60 * PROFILE['half_life_s']))
        actual = advanced['foam_transport']
        assert set(actual) == set(PROFILE) | {'last_report'}
        assert {key: actual[key] for key in PROFILE} == PROFILE
        assert actual == summary['foam_transport']
        expected = (0, generated, 0, generated - after_decay, 0, after_decay)
        report = actual['last_report']
        assert set(report) == set(keys)
        for key, value in zip(keys, expected, strict=True):
            assert math.isclose(report[key], value, abs_tol=1e-12), (key, report, expected)
        dry_cell, wet_cell, donor_cell = advanced['cells']
        assert dry_cell['depth_m'] == 0 and dry_cell['foam_transport'] == dict(amount_m=0, coverage=0)
        assert donor_cell['foam_transport'] == dict(amount_m=0, coverage=0)
        assert math.isclose(wet_cell['depth_m'], .125 + transferred, abs_tol=1e-12)
        assert math.isclose(wet_cell['foam_transport']['amount_m'], after_decay, abs_tol=1e-12)
        assert math.isclose(wet_cell['foam_transport']['coverage'], after_decay / wet_cell['depth_m'], abs_tol=1e-12)
        self.measurements['active_foam_observation'] = advanced

    def check_relocation(self, plan):
        original, relocated = self.root / 'Export', self.root / 'Relocated'
        incomplete = self.root / 'Runtime without transport'
        incomplete.mkdir()
        descriptor = json.loads((self.args.runtime_root / 'runtime.json').read_bytes())
        assert descriptor['features'].pop(FEATURE) is True
        (incomplete / 'runtime.json').write_text(json.dumps(descriptor), encoding='utf-8')
        build = ['project', 'build', self.native(self.manifest), '--output', self.native(original), '--runtime']
        command = [str(self.args.binary.resolve()), *build, self.native(incomplete)]
        rejection = subprocess.run(command, capture_output=True, text=True, timeout=60)
        self.calls.append(dict(argv=command, exit=rejection.returncode, stdout=rejection.stdout, stderr=rejection.stderr))
        assert rejection.returncode == 4 and not original.exists(), rejection
        assert 'Water foam transport requires a compatible Vulkan runtime.' in rejection.stdout
        success(json.loads(self.cli(*build, self.native(self.args.runtime_root))))

        original.rename(relocated)
        inventory = tree_hashes(relocated)
        parked = self.root / 'Hidden authoring source'
        self.project.rename(parked)
        try:
            game = relocated / 'game.json'
            engine = relocated / json.loads(game.read_bytes())['engine']['executable']
            inspected = success(json.loads(self.cli('game', 'inspect', self.native(game), executable=engine)))
            assert inspected[NEEDS] is True
            pin = plan['plan_sha256']
            assert file_hash(relocated / 'content/world.json.assets' / (pin + '.pwater')) == pin
            assert tree_hashes(relocated) == inventory
        finally:
            parked.rename(self.project)
        self.measurements['export'] = dict(files=len(inventory), incompatible_refused=True, relocated_inspected=True)

    def run(self):
        recipe, raw, revision = self.arm_terrain()
        plain = dict(revision=revision, terrain=dict(source=recipe.name), tile_entities=TILES,
                     expected_terrain_recipe_sha256=self.terrain['recipe_sha256'],
                     grid=dict(cells_x=4, cells_z=2, cell_size_m=1, origin_x_m=10, origin_z_m=-4),
                     initial_depths_m=[.4] * 8)
        fitted = plain | {'optics': OPTICS}
        shafts = fitted | {'optics': OPTICS | {'sun_shafts': .5}}
        blocked = [dict(cell=[x, z], axis=axis, openness=0)
                   for axis, nx, nz in (('x', 3, 2), ('z', 4, 1))
                   for z in range(nz) for x in range(nx) if (axis, x, z) != ('x', 0, 0)]
        active = shafts | dict(foam_transport=PROFILE, faces=blocked, initial_depths_m=[.125, .75, 0, 0, 0, 0, 0, 0])
        self.check_discovery()
        self.check_plan_rejections(plain, active)
        legacy_cohorts = []
        for base, version in ((plain, 1), (fitted, 10), (shafts, 25)):
            old, package = self.cook(base, version)
            assert self.cook(base | {'foam_transport': PROFILE | {'source_strength': -0.0}}, version) == (old, package)
            assert 'foam_transport' not in json.loads(package.read_bytes())
            if self.args.baseline:
                call = rpc('world.water.plan', **base) | {'id': 1}
                output = self.cli('world', '--project', self.native(self.manifest), stdin=[call], executable=self.args.baseline)
                assert success(json.loads(output)) == old
            legacy_cohorts.append(dict(version=version, pin=old['plan_sha256']))
        latest, package = self.cook(active, 26)
        decoded = json.loads(package.read_bytes())
        assert latest['foam_transport'] == decoded['foam_transport'] == PROFILE
        assert decoded['optics']['sun_shafts'] == .5 and decoded['shore_corner_heights_m']
        inline = active | {'terrain': {'recipe': raw}, 'foam_transport': dict(reversed(list(PROFILE.items())))}
        assert self.world_call('world.water.plan', **inline) == latest
        self.check_asset_rejections(package, revision)
        revision = self.bind(revision, old, 8200, False)
        self.check_runtime_inspection(revision, False)
        revision = self.bind(revision, latest, 8201, True)
        self.check_runtime_inspection(revision, True)
        self.measurements.update(legacy_cohorts=legacy_cohorts, matched_prior_engine=bool(self.args.baseline),
                                 version=26, profile=decoded['foam_transport'], asset=latest['plan_sha256'])
        if self.args.runtime_root:
            self.check_relocation(latest)


def verify(args, root):
    fixture = FoamTransportAuthoring(args, root)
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
        elif not evidence['passed']:
            print(json.dumps(evidence, allow_nan=False))
    print(json.dumps(fixture.measurements, allow_nan=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path, help='retain requests, cooked data and evidence in a fresh subdirectory')
    parser.add_argument('--baseline', type=Path, help='previous engine for omitted profile plan equality')
    parser.add_argument('--runtime-root', type=Path, help='compatible installed Vulkan runtime for export and relocation')
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args()
    prefix = 'foam-transport-authoring-'
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
        verify(args, Path(tempfile.mkdtemp(prefix=prefix, dir=args.output)))
    else:
        with tempfile.TemporaryDirectory(prefix=prefix) as root:
            verify(args, Path(root))


if __name__ == '__main__':
    main()
