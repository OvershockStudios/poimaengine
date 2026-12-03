#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise the layered VFX authoring CLI and verify a timed beacon pulse."""
import argparse
from contextlib import nullcontext
import json
import math
import runpy
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid

from scene_capture import pixels
from texture_fixture import png
from world_particles_contract import ParticleContract, component, counters, inputs, near_vector, transform
from world_terrain_contract import CAPTURE_LENS, CAPTURE_SIZE, file_hash, projection, success, tree_hashes, uid
from world_water_contract import TILES, WaterContract
from poima_client import RpcError, WorldClient

REPO = Path(__file__).resolve().parents[1]
RECIPE = REPO/'examples/vfx/beacon-pulse.json'
AUTHOR = REPO/'packages/vfx/author.py'
ACTOR, CAMERA, EFFECT, TEMPLATE = map(uid, (150, 151, 152, 153))
ORIGIN, MOVED, CAMERA_POSITION = [-.65, 1.5, -4], [.85, 1.5, -4], [0, 1.75, 0]
ACTION = 'pulse-beacon'
ROLES = ('core', 'flares', 'mist')
EXPIRED = 46


def disc_png():
    data = []
    for y in range(32):
        for x in range(32):
            radius_squared = ((x-15.5)/15.5)**2 + ((y-15.5)/15.5)**2
            data.extend([255, 255, 255, round(255*max(0, 1-radius_squared)**2)])
    return png(32, 32, data)


def sample(curve, phase):
    for (x0, y0), (x1, y1) in zip(curve, curve[1:]):
        if phase <= x1:
            return y0 + (y1-y0)*(phase-x0)/(x1-x0)
    raise AssertionError(phase)


class Beacon(ParticleContract):
    def author_cli(self, command, revision, serial, *, mode='place', recipe=RECIPE, digest=None, port=None, status=0, revise=False, endpoint=None, world_id=None, project=None):
        argv = [sys.executable, str(AUTHOR), command, str(recipe), '--mode', mode,
                '--id', EFFECT if mode == 'place' else TEMPLATE,
                '--texture', f'soft-disc={digest or self.texture}', '--binary', str(self.args.binary.resolve()),
                '--base-revision', str(revision), '--request-id', uid(serial)]
        if endpoint is None:
            argv.extend(['--project', str(self.manifest)])
        else:
            argv.extend(['--endpoint', endpoint, '--world-id', world_id])
            if project is not None:
                argv.extend(['--project', str(project)])
        if revise:
            argv.append('--revise')
        elif mode == 'place':
            argv.extend(['--parent', ACTOR])
        if port is not None:
            argv.extend(['--port', port])
        if self.args.windows_interop:
            argv.append('--windows-interop')
        child = subprocess.run(argv, capture_output=True, encoding='utf-8', timeout=45)
        self.calls.append(dict(argv=argv, exit=child.returncode, stdout=child.stdout, stderr=child.stderr))
        assert child.returncode == status, (argv, child.stdout, child.stderr)
        return json.loads(child.stdout) if child.stdout else child.stderr

    def check_flow_plan(self, revision):
        flow = RECIPE.with_name('spillway-spray.json')
        assert 'named storage port' in self.author_cli('plan', revision, 4207, recipe=flow, status=2)
        compiled = self.author_cli('plan', revision, 4208, recipe=flow, port='cistern.spill', mode='template')
        assert compiled['max_requested_births_per_tick'] == 9 and compiled['port'] == 'cistern.spill', compiled
        assert compiled['flow_binding'] == dict(status='unchecked', method='offline_plan')
        for command in ('preview', 'apply'):
            response = self.author_cli(command, revision, 4208, recipe=flow, port='cistern.spill',
                                       mode='template', status=2)
            assert 'bound water region' in response, response
        template, = compiled['ops']
        assert template['op'] == 'template.set'
        nodes = template['entities']
        effects = {key: nodes[node]['components']['ParticleEmitter'] for key, node in compiled['layers'].items()}
        for emitter in effects.values():
            assert emitter['water_flow']['port'] == 'cistern.spill' and 'burst' not in emitter
            assert emitter['spawn_space'] == 'local' and emitter['simulation_space'] == 'world'
            assert emitter['sprite']['texture'] == self.texture
        assert effects['breakup']['water_flow']['max_particles_per_tick'] == 6
        assert effects['mist']['water_flow']['max_particles_per_tick'] == 3

    def revise(self, revision):
        baseline = json.loads(RECIPE.read_bytes())
        revised = json.loads(RECIPE.read_bytes())
        revised['layers'][0]['emitter']['size_m'] = .55
        candidate = self.root/'revised-beacon.json'

        def write(value):
            candidate.write_text(json.dumps(value), encoding='utf-8')

        def entity(entity_id, at):
            return self.world_call('entity.get', id=entity_id, revision=at)['value']

        def birth_sizes(label, at, serial):
            with self.owner(label) as (client, _):
                session = uid(serial)
                client.call('runtime.start', dict(session_id=session, revision=at))
                self.step(client, session, 0, serial+1, inputs=inputs(ACTION, pressed=True))
                observed = self.observed(client, session, 1)
                sources = {row['entity']: row['id'] for row in observed['sources']}
                return {role: [row['presentation']['size_m'] for row in observed['particles']
                               if row['emitter'] == sources[item]] for role, item in self.layers.items()}

        neighbor = uid(154)
        revision = self.world_call('world.transact', request_id=uid(4250), base_revision=revision, ops=[
            dict(op='entity.create', id=neighbor, name='Beacon mount', parent=EFFECT),
            component(neighbor, 'Transform', transform([.3, 0, 0])),
            dict(op='entity.rename', id=EFFECT, name='Field-adjusted beacon'),
            dict(op='entity.rename', id=self.layers['mist'], name='Field-adjusted mist'),
        ])['revision']
        preserved = (ACTOR, CAMERA, EFFECT, neighbor)
        neighbors = {item: entity(item, revision) for item in preserved}
        layers = {item: entity(item, revision) for item in self.layers.values()}
        before_sizes = birth_sizes('before revision', revision, 4260)
        original = self.world.read_bytes()
        missing_layer = dict(revised, layers=revised['layers'][:-1])
        write(missing_layer)
        structural = self.author_cli('preview', revision, 4251, recipe=candidate, revise=True, status=2)
        assert 'Unsupported layer structure' in structural and self.layers['mist'] in structural, structural
        assert self.world.read_bytes() == original

        write(revised)
        preview = self.author_cli('preview', revision, 4252, recipe=candidate, revise=True)
        assert preview['layers'] == self.layers and preview['revision_scope'] == 'particle_emitter_components_only'
        assert all(op['op'] == 'component.set' and op['type'] == 'ParticleEmitter' for op in preview['ops'])
        assert preview['transaction']['committed'] is False and self.world.read_bytes() == original
        result = self.author_cli('apply', revision, 4252, recipe=candidate, revise=True)
        assert result['ops'] == preview['ops'] and result['transaction']['revision'] == revision+1
        applied = self.world.read_bytes()
        stale = self.author_cli('apply', revision, 4253, recipe=candidate, revise=True, status=1)
        assert stale['error']['code'] == -32009 and self.world.read_bytes() == applied, stale
        retry = self.author_cli('apply', revision, 4252, recipe=candidate, revise=True)
        assert retry['transaction']['replayed'] and retry['transaction']['revision'] == revision+1
        assert self.world.read_bytes() == applied
        changed = self.author_cli('apply', revision, 4252, recipe=RECIPE, revise=True, status=1)
        assert changed['error']['code'] == -32010 and self.world.read_bytes() == applied, changed
        assert neighbors == {item: entity(item, revision+1) for item in preserved}
        for key, item in self.layers.items():
            observed = entity(item, revision+1)
            expected = layers[item]
            if key == 'core':
                assert expected['components']['ParticleEmitter']['size_m'] == baseline['layers'][0]['emitter']['size_m']
                expected['components']['ParticleEmitter']['size_m'] = revised['layers'][0]['emitter']['size_m']
            assert observed == expected, (key, observed)
        after_sizes = birth_sizes('after revision', revision+1, 4262)
        near_vector(before_sizes['core'], [.44*.45])
        near_vector(after_sizes['core'], [.55*.45])
        assert all(before_sizes[key] == after_sizes[key] for key in ('flares', 'mist'))
        self.measurements['revision_birth_sizes_m'] = dict(before=before_sizes, after=after_sizes)
        self.recipe = {layer['key']: layer for layer in revised['layers']}
        return revision+1

    def author(self):
        success(json.loads(self.cli('project', 'create', self.native(self.project), '--name', 'Beacon Pulse')))
        image = self.project/'soft-disc.png'
        image.write_bytes(disc_png())
        self.texture = self.world_call('asset.image.import', source=image.name, color_space='srgb')['asset']
        image.rename(self.root/image.name)
        revision = self.world_call('world.inspect')['revision']
        operations = [
            dict(op='component.remove', id=uid(1), type='MeshRenderer'),
            dict(op='component.remove', id=uid(5), type='Light'),
            component(uid(4), 'LightingEnvironment', dict(ambient=[0, 0, 0], exposure=1)),
            dict(op='entity.create', id=ACTOR, name='Beacon cart'),
            component(ACTOR, 'Transform', transform(ORIGIN)),
            component(ACTOR, 'BoxCollider', dict(motion='kinematic', half_extents=[.1]*3,
                                                  mass=1, friction=.5, restitution=0)),
            dict(op='entity.create', id=CAMERA, name='Held beacon review camera'),
            component(CAMERA, 'Transform', transform(CAMERA_POSITION)),
            component(CAMERA, 'Camera', CAPTURE_LENS),
        ]
        revision = self.world_call('world.transact', request_id=uid(4210), base_revision=revision,
                                   ops=operations)['revision']
        before = self.world.read_bytes()
        self.check_flow_plan(revision)
        assert 'SHA-256' in self.author_cli('preview', revision, 4211, digest='bad', status=2)
        missing = self.author_cli('preview', revision, 4209, digest='1'.zfill(64), status=1)
        assert missing['error']['code'] == -32050 and self.world.read_bytes() == before, missing
        bad = json.loads(RECIPE.read_bytes())
        bad['layers'][1]['emitter']['sprite']['opacity_over_life'] = [[0, 1], [.5, 1.25], [1, 0]]
        bad_recipe = self.root/'invalid-envelope.json'
        bad_recipe.write_text(json.dumps(bad), encoding='utf-8')
        rejected = self.author_cli('preview', revision, 4212, recipe=bad_recipe, status=1)
        assert rejected['error']['code'] == -32602, rejected
        preview = self.author_cli('preview', revision, 4213)
        assert preview['requested_births_per_press'] == 6 and preview['action'] == ACTION
        assert preview['transaction']['committed'] is False and self.world.read_bytes() == before
        placed = self.author_cli('apply', revision, 4213)
        assert placed['ops'] == preview['ops'] and placed['layers'] == preview['layers']
        assert placed['transaction']['committed'] and placed['transaction']['revision'] == revision+1, placed
        again = self.author_cli('apply', revision, 4213)
        assert again['transaction']['replayed'] is True and again['transaction']['revision'] == revision+1
        stale = self.author_cli('apply', revision, 4214, mode='template', status=1)
        assert stale['error']['code'] == -32009, stale
        template = self.author_cli('apply', revision+1, 4215, mode='template')
        assert template['transaction']['committed'] and template['transaction']['revision'] == revision+2
        assert len(template['ops']) == 1 and template['ops'][0]['op'] == 'template.set'
        self.layers = placed['layers']
        dependencies = self.world_call('world.dependencies')
        assert dependencies['needs_particles'] and dependencies['needs_sprite_particles']
        assert [asset['sha256'] for asset in dependencies['assets']] == [self.texture], dependencies
        return self.revise(revision+2)

    def check(self, client, session, tick, initial=None):
        observation = self.observed(client, session, tick)
        source_map = {row['entity']: row for row in observation['sources']}
        assert set(source_map) == set(self.layers.values()), source_map
        spawn_count = 6 if tick >= 2 else 0
        age = tick - 2
        visible = {}
        expired = 0
        born = {}
        for role in ROLES:
            layer = self.recipe[role]
            emitter = layer['emitter']
            source = source_map[self.layers[role]]
            offset = layer.get('position_m', [0, 0, 0])
            birth_position = [a+b for a, b in zip(ORIGIN, offset, strict=True)]
            source_position = [a+b for a, b in zip(MOVED if tick >= 8 else ORIGIN, offset, strict=True)]
            near_vector(source['position_m'], source_position)
            held = [row for row in observation['particles'] if row['emitter'] == source['id']]
            count = layer['count'] if tick >= 2 else 0
            live = count if age < emitter['lifetime_ticks'] else 0
            expired += count-live
            assert source['counts'] == counters(live, count, expired=count-live), source
            assert len(held) == live, held
            visible[role] = []
            for row in held:
                assert row['age_ticks'] == age and row['lifetime_ticks'] == emitter['lifetime_ticks']
                if age == 0:
                    near_vector(row['position_m'], birth_position)
                    bounds = emitter.get('velocity_m_s', dict(minimum=[0]*3, maximum=[0]*3))
                    assert all(lo-4e-5 <= axis <= hi+4e-5 for lo, axis, hi in zip(
                        bounds['minimum'], row['velocity_m_s'], bounds['maximum'], strict=True)), row
                    born[row['id']] = row['velocity_m_s']
                else:
                    velocity = initial[row['id']]
                    accel = emitter.get('acceleration_m_s2', [0, 0, 0])
                    origin = source_position if emitter['simulation_space'] == 'local' else birth_position
                    position = [x + v*age/60 + a*age*(age+1)/(2*60**2) for x, v, a in zip(
                        origin, velocity, accel, strict=True)]
                    near_vector(row['position_m'], position)
                    near_vector(row['velocity_m_s'], [v + a*age/60 for v, a in zip(velocity, accel, strict=True)])
                size = emitter['size_m'] * sample(emitter['sprite']['size_over_life'], age/emitter['lifetime_ticks'])
                opacity = sample(emitter['sprite']['opacity_over_life'], age/emitter['lifetime_ticks'])
                presentation = row['presentation']
                near_vector([presentation['size_m'], presentation['opacity']], [size, opacity])
                assert presentation['visible'] is (size > 0 and opacity > 0), row
                assert presentation['texture'] == self.texture and presentation['frame'] is None
                if presentation['visible']:
                    visible[role].append(row['position_m'])
        assert observation['counts'] == counters(spawn_count-expired, spawn_count, expired=expired)
        return observation, visible, born

    def capture(self, client, session, tick, centers, label):
        if self.args.gpu is None:
            return None
        width, height = CAPTURE_SIZE
        path = self.root/f'{label}-{tick:03d}.bmp'
        result = client.call('runtime.capture', dict(session_id=session, tick=tick, structure_revision=0,
            camera=CAMERA, width=width, height=height, samples=1, gpu=self.args.gpu, path=self.native(path)))
        assert result['capture_written'] and result['hardware'] and result['nvrhi_errors'] == 0, result
        camera = result['camera_world']
        near_vector(camera, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, *CAMERA_POSITION, 1])
        image = pixels(path)
        assert len(image) == height and all(len(row) == width for row in image)
        masks = []
        for channel, role in enumerate(ROLES):
            points = [(x+.5, y+.5) for y, row in enumerate(image) for x, rgb in enumerate(row)
                      if rgb[channel] > 32 and all(rgb[channel] > 1.25*rgb[k] for k in range(3) if k != channel)]
            expected = [projection(camera, CAPTURE_LENS, point) for point in centers[role]]
            assert bool(points) is bool(expected), (tick, role, len(points), expected)
            for cx, cy in expected:
                assert any(max(abs(cx-x), abs(cy-y)) <= 2 for x, y in points), (tick, role, cx, cy)
            # Reject displaced or swapped layers even when another colored patch appears.
            assert all(any(max(abs(cx-x), abs(cy-y)) <= 24 for cx, cy in expected) for x, y in points), (
                tick, role, len(points), expected)
            masks.append(dict(role=role, pixels=len(points), centers=expected))
        digest = file_hash(path)
        self.measurements.setdefault('captures', {})[path.name] = dict(receipt=result, sha256=digest, masks=masks)
        return digest

    def revise_shared(self, revision):
        revised = json.loads(RECIPE.read_bytes())
        revised['layers'][0]['emitter']['size_m'] = .575
        recipe = self.root/'shared-beacon.json'
        recipe.write_text(json.dumps(revised), encoding='utf-8')
        endpoint = 'vfx-' + uuid.uuid4().hex
        binary = self.args.binary.resolve()
        command = [str(binary), 'serve', '--project', self.native(self.manifest), '--endpoint', endpoint]
        record = dict(argv=command, observer=[])
        self.calls.append(record)
        with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
            host = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr)
            try:
                with WorldClient.connect(binary, endpoint, timeout_ms=10000) as observer:
                    def observe(method, params=None):
                        call = dict(method=method, params=params)
                        record['observer'].append(call)
                        try:
                            result = observer.call(method, params)
                        except RpcError as error:
                            call['error'] = dict(code=error.code, message=error.message, data=error.data)
                            raise
                        call['result'] = result
                        return result

                    try:
                        initial = observe('world.inspect')
                        assert initial['revision'] == revision
                        world_id = initial['world_id']
                        before = self.world.read_bytes()
                        other = self.root/'unrelated-project'
                        success(json.loads(self.cli('project', 'create', self.native(other), '--name', 'Unrelated')))
                        options = dict(endpoint=endpoint, world_id=world_id, recipe=recipe, revise=True)
                        wrong_id = self.author_cli('preview', revision, 4270, status=2,
                                                   **(options | dict(world_id=uid(159))))
                        assert 'different world ID' in wrong_id
                        wrong_path = self.author_cli('preview', revision, 4270, status=2,
                                                     project=other/'project.poimaproject', **options)
                        assert 'entry world ID does not match' in wrong_path
                        preview = self.author_cli('preview', revision, 4270, **options)
                        assert preview['world_id'] == world_id and not preview['transaction']['committed']
                        assert observe('world.inspect') == initial and self.world.read_bytes() == before
                        applied = self.author_cli('apply', revision, 4270, **options)
                        assert applied['ops'] == preview['ops'] and applied['layers'] == self.layers
                        assert applied['transaction']['committed'] and applied['transaction']['revision'] == revision+1
                        assert observe('world.inspect')['revision'] == revision+1
                        observed = observe('entity.get', dict(id=self.layers['core'], revision=revision+1,
                                                               component='ParticleEmitter'))
                        assert observed['value']['size_m'] == .575
                        human = dict(request_id=uid(4271), base_revision=revision,
                                     ops=[dict(op='entity.rename', id=EFFECT, name='Stale editor draft')])
                        try:
                            observe('world.transact', human)
                        except RpcError as error:
                            assert error.code == -32009
                        else:
                            raise AssertionError('Stale editor draft committed after the recipe update.')
                        after = self.world.read_bytes()
                        retry = self.author_cli('apply', revision, 4270, **options)
                        assert retry['transaction']['replayed'] and self.world.read_bytes() == after
                        assert observe('world.inspect')['revision'] == revision+1 and host.poll() is None
                        self.measurements['shared_revision'] = dict(world_id=world_id, before=revision, after=revision+1)
                    finally:
                        observe('host.shutdown')  # The test owns this headless host.
            finally:
                try:
                    host.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    host.kill()
                    host.wait(timeout=10)
                    record['forced_cleanup'] = True
                stdout.seek(0)
                stderr.seek(0)
                record.update(exit=host.returncode, stdout=stdout.read().decode(), stderr=stderr.read().decode())
            assert record['exit'] == 0 and not record.get('forced_cleanup'), record
        self.recipe = {layer['key']: layer for layer in revised['layers']}
        return revision+1

    def run(self):
        revision = self.revise_shared(self.author())
        saves = self.root/'beacon saves'
        saves.mkdir()
        with self.owner('authored warm') as (client, first_owner):
            session = self.initialize(client, revision, uid(4220), saves, None)
            self.step(client, session, 0, 4221, inputs=inputs(ACTION))
            _, centers, _ = self.check(client, session, 1)
            self.capture(client, session, 1, centers, 'warm')
            self.step(client, session, 1, 4222, inputs=inputs(ACTION, pressed=True))
            _, centers, initial = self.check(client, session, 2)
            self.capture(client, session, 2, centers, 'warm')
            motion = dict(entity=ACTOR, position=MOVED, rotation=[0, 0, 0, 1], duration_ticks=6)
            self.step(client, session, 2, 4223, ticks=6, motions=[motion], inputs=inputs(ACTION))
            _, centers, _ = self.check(client, session, 8, initial)
            self.capture(client, session, 8, centers, 'warm')
            self.step(client, session, 8, 4224, ticks=10)
            checkpoint, centers, _ = self.check(client, session, 18, initial)
            self.capture(client, session, 18, centers, 'warm')
            self.save(client, saves, 'mixed-layers', session, 18, 4225)
            self.step(client, session, 18, 4226, ticks=12)
            final, centers, _ = self.check(client, session, 30, initial)
            frame = self.capture(client, session, 30, centers, 'warm')
            archive = self.save(client, saves, 'mist', session, 30, 4227)
            self.step(client, session, 30, 4228, ticks=16)
            _, centers, _ = self.check(client, session, EXPIRED, initial)
            self.capture(client, session, EXPIRED, centers, 'warm')
        with self.owner('authored cold') as (client, cold_owner):
            original = self.initialize(client, revision, uid(4230), saves, None)
            session = uid(4231)
            assert self.load(client, revision, original, session, 'mixed-layers', 18, 4232) == 0
            assert self.check(client, session, 18, initial)[0] == dict(checkpoint, session_id=session)
            self.step(client, session, 18, 4226, ticks=12)
            restored, centers, _ = self.check(client, session, 30, initial)
            assert restored == dict(final, session_id=session)
            assert self.capture(client, session, 30, centers, 'cold') == frame
            assert self.save(client, saves, 'mist-replayed', session, 30, 4233) == archive
        assert first_owner['pid'] != cold_owner['pid']
        with self.owner('template spawn') as (client, _):
            session = self.initialize(client, revision, uid(4240), saves, None)
            spawned = client.call('runtime.structure.transact', dict(
                session_id=session, request_id=uid(4241), expected_tick=0, expected_structure_revision=0,
                spawns=[dict(template_id=TEMPLATE)], despawns=[]))
            assert len(spawned['spawned']) == 1 and spawned['structure_revision'] == 1
            self.step(client, session, 0, 4242, expected_structure_revision=1, inputs=inputs(ACTION, pressed=True))
            observed = self.observed(client, session, 1)
            assert len(observed['sources']) == 6 and observed['counts'] == counters(12, 12), observed
        self.measurements['verified'] = dict(ticks=[1, 2, 8, 18, 30, 46], template_layers=3,
                                             exact_cold_archive=True, cold_frame_sha256=frame)


class FlowDiagnosis(WaterContract):
    def probe(self, recipe, ticks):
        before = tree_hashes(self.project)
        argv = [sys.executable, str(AUTHOR), 'diagnose', str(recipe), '--id', EFFECT,
                '--project', str(self.manifest), '--binary', str(self.args.binary.resolve()), '--ticks', str(ticks)]
        if self.args.windows_interop:
            argv.append('--windows-interop')
        child = subprocess.run(argv, capture_output=True, encoding='utf-8', timeout=45)
        self.calls.append(dict(argv=argv, exit=child.returncode, stdout=child.stdout, stderr=child.stderr))
        assert child.returncode == 0, child
        assert tree_hashes(self.project) == before
        return json.loads(child.stdout)['layers']

    def run(self):
        bed, _, revision = self.arm_terrain()
        image = self.project/'soft-disc.png'
        image.write_bytes(disc_png())
        texture = self.world_call('asset.image.import', source=image.name, color_space='srgb')['asset']
        spillway = RECIPE.with_name('spillway-spray.json')
        plan = runpy.run_path(str(AUTHOR))['plan']
        effect = plan(json.loads(spillway.read_bytes()), EFFECT, {'soft-disc': texture}, port='spill')
        breakup, mist = effect['layers']['breakup'], effect['layers']['mist']
        emitter = {op['id']: op['value'] for op in effect['ops'] if op.get('type') == 'ParticleEmitter'}
        emitter[breakup]['live_limit'] = 1
        emitter[mist]['water_flow']['max_particles_per_tick'] = 1

        def water(openness):
            port = {'id': 'spill', 'from': {'reservoir': 'header'}, 'to': {'cell': [0, 0]},
                    'sill_height_m': 0, 'conductance_m2_s': 1, 'max_flow_m3_s': .06, 'openness': openness}
            reservoir = dict(id='header', floor_height_m=6, area_m2=1, capacity_m3=2, initial_volume_m3=1)
            params = dict(revision=revision, terrain=dict(source=bed.name), tile_entities=TILES,
                          expected_terrain_recipe_sha256=self.terrain['recipe_sha256'],
                          grid=dict(cells_x=4, cells_z=2, cell_size_m=1, origin_x_m=10, origin_z_m=-4),
                          initial_depths_m=[.25]*8, storage=dict(reservoirs=[reservoir], ports=[port]))
            planned = self.world_call('world.water.plan', **params)
            self.world_call('world.water.cook', **params, expected_plan_sha256=planned['plan_sha256'])
            return dict(op='water.set', asset=planned['plan_sha256'])

        def edit(request, *ops):
            nonlocal revision
            revision = success(self.world_calls(self.transaction(revision, request, *ops))[0])['revision']

        edit(4300, water(1), *effect['ops'])
        first = self.probe(spillway, 1)
        assert first['breakup']['status'] == 'births_observed' and first['breakup']['spawned_last_tick'] == 1
        assert first['mist']['status'] == 'per_tick_flow_cap' and first['mist']['texture'] == texture
        later = self.probe(spillway, 3)
        assert later['breakup']['status'] == 'births_dropped' and later['breakup']['dropped_last_tick'] > 0
        edit(4301, water(0))
        assert all(row['status'] == 'no_port_transfer' for row in self.probe(spillway, 1).values())


def execute(args, output):
    fixture = Beacon(args, output)
    report = dict(passed=False, calls=fixture.calls, measurements=fixture.measurements,
                  binary_sha256=file_hash(args.binary), recipe_sha256=file_hash(RECIPE),
                  author_sha256=file_hash(AUTHOR))
    try:
        fixture.run()
        flow_root = output/'flow diagnosis'
        flow_root.mkdir()
        flow = FlowDiagnosis(args, flow_root)
        report['flow_diagnosis_calls'] = flow.calls
        flow.run()
        report['passed'] = True
    except BaseException as error:
        report['failure'] = repr(error)
        raise
    finally:
        (fixture.root/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--gpu', type=int)
    parser.add_argument('--gpu-lock', type=Path)
    args = parser.parse_args()
    if args.gpu is not None and (args.gpu_lock is None or args.output is None):
        parser.error('Pass --gpu-lock and --output to use a shared Vulkan device.')
    if args.windows_interop and args.output is None:
        parser.error('Pass a Windows-visible --output when using WSL.')

    with args.gpu_lock.open('a') if args.gpu is not None else nullcontext() as lock:
        if lock:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        if args.output:
            args.output.mkdir()
            execute(args, args.output.resolve())
        else:
            with tempfile.TemporaryDirectory(prefix='poima-beacon-pulse-') as temporary:
                execute(args, Path(temporary))


if __name__ == '__main__':
    main()
