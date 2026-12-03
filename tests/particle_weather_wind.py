#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify the committed environmental wind on native burst and water-driven particles."""
import argparse
import json
from pathlib import Path
import tempfile

from water_storage_capture import reservoir
from world_particles_contract import ParticleContract, RpcError, component, fixed, inputs, near_vector, transform
from world_terrain_contract import file_hash, success, uid

ACTORS = tuple(uid(i) for i in range(620, 624))
ACTION = 'spray-test'
GAIN = 2
WINDS = {2: [6, -3], 4: [-3, 6], 5: [0, 0]}
TYPE = 'Poima.Tests.ManagedWeatherWindGame'
CHECKPOINT, END = 3, 6


class WindFixture(ParticleContract):
    def author(self):
        success(json.loads(self.cli('project', 'create', self.native(self.project), '--name', 'Weather spray')))
        discovery = self.world_call('world.describe', view='section', name='weather_wind')['sections']['weather_wind']
        assert discovery['available'] and discovery['axes'] == ['x', 'z'] and discovery['maximum_axis_m_s'] == 100
        schema = self.world_call('world.describe', view='component', name='ParticleEmitter')['components']['ParticleEmitter']
        assert schema['properties']['wind_response_s_inv']['default'] == 0
        revision = self.world_call('world.inspect')['revision']
        environment_saves = self.root/'environment-only saves'
        environment_saves.mkdir()
        with self.owner('environment without emitters') as (client, _):
            session = self.initialize(client, revision, uid(629), environment_saves, None)
            client.call('runtime.weather.step', dict(session_id=session, request_id=uid(627),
                expected_tick=0, ticks=2, wind_m_s=[3, -4]))
            assert self.inspect(client, session, 2) == dict(sample_tick=1, velocity_m_s=[3, -4])
            saved = self.archive(client, environment_saves, 'environment', session, 2, 628)
            payload = json.loads(saved)['snapshot']['payload']
            assert payload['weather_wind'] == dict(version=1, sample_tick=1, velocity_m_s=[3, -4])
            assert 'particles' not in payload
        recipe = json.dumps(dict(format='poima.terrain.heightfield', version=1, samples_x=3, samples_z=3,
            tile_cells=2, origin_m=[-2, 0, -7], spacing_m=[2, 2], heights_m=[0]*9))
        terrain = self.world_call('world.terrain.inspect', recipe=recipe)
        assert self.world_call('world.terrain.cook', recipe=recipe,
            expected_recipe_sha256=terrain['recipe_sha256']) == terrain
        tile, = terrain['tiles']
        tile_id = uid(624)
        mesh = dict(asset=tile['asset'], primitive=tile['primitive'])
        revision = self.world_call('world.inspect')['revision']
        operations = [dict(op='component.remove', id=uid(1), type='BoxCollider'),
                      dict(op='component.remove', id=uid(1), type='MeshRenderer'),
                      dict(op='entity.create', id=tile_id, name='Basin floor'),
                      component(tile_id, 'Transform', transform([0, 0, 0])),
                      component(tile_id, 'StaticMesh', mesh | dict(visible=True)),
                      component(tile_id, 'MeshCollider', mesh | dict(friction=.7, restitution=0))]
        emitters = []
        for index, entity in enumerate(ACTORS):
            emitter = dict(spawn_space='local', simulation_space='world', lifetime_ticks=15,
                           size_m=.08, velocity_m_s=fixed([0, 2, 0]), linear_rgb=[1, .5, .2])
            if index in (0, 2):
                emitter['wind_response_s_inv'] = GAIN
            if index < 2:
                emitter['burst'] = dict(action=ACTION, count=1)
            else:
                emitter['water_flow'] = dict(port='spill', microlitres_per_particle=1_000_000, max_particles_per_tick=1)
            emitters.extend([dict(op='entity.create', id=entity, name=f'Spray {index}'),
                               component(entity, 'Transform', transform([index-1, 3, -4])),
                               component(entity, 'ParticleEmitter', emitter)])
        revision = self.world_call('world.transact', request_id=uid(630), base_revision=revision,
                                   ops=operations)['revision']
        valves = [dict(id='spill', **{'from': dict(reservoir='header'), 'to': dict(cell=[0, 0])},
                       openness=1, sill_height_m=0, conductance_m2_s=1, max_flow_m3_s=.06)]
        water = dict(revision=revision, terrain=dict(recipe=recipe), tile_entities=[tile_id],
                     expected_terrain_recipe_sha256=terrain['recipe_sha256'],
                     grid=dict(cells_x=1, cells_z=1, origin_x_m=-1, origin_z_m=-5.5, cell_size_m=1),
                     initial_depths_m=[0], storage=dict(reservoirs=[reservoir('header', 2, 1)], ports=valves))
        plan = self.world_call('world.water.plan', **water)
        assert self.world_call('world.water.cook', **(water | dict(expected_plan_sha256=plan['plan_sha256']))) == plan
        revision = self.world_call('world.transact', request_id=uid(631), base_revision=revision,
            ops=[dict(op='water.set', asset=plan['plan_sha256']), *emitters])['revision']
        dependencies = self.world_call('world.dependencies')
        assert dependencies['needs_particle_water_flow']
        assert dependencies['needs_particle_weather_wind'] is True
        return revision

    def inspect(self, client, session, tick):
        return client.call('runtime.weather.inspect', dict(session_id=session, tick=tick, structure_revision=0))['wind']

    def start(self, client, revision, saves, identity, managed):
        session = self.initialize(client, revision, uid(identity), saves, None)
        assert self.inspect(client, session, 0) is None
        if managed:
            args = self.args
            if args.native_descriptor:
                descriptor = args.native_descriptor.resolve(strict=True)
                receipt = json.loads(descriptor.read_bytes())
                assert receipt['minimum_services_bytes'] == 608
                assert set(receipt['required_features']) == {'baseline_v7', 'weather_wind_v1'}
                method = 'runtime.gameplay.load_native'
                payload = dict(descriptor=self.native(descriptor), expected_descriptor_sha256=file_hash(descriptor))
            else:
                method = 'runtime.gameplay.load'
                payload = dict(hostfxr=self.native(args.hostfxr), assembly=self.native(args.assembly),
                               bridge=self.native(args.bridge), type=TYPE)
            receipt = client.call(method, dict(session_id=session, request_id=uid(identity+1),
                expected_tick=0, expected_revision=0, **payload))
            assert receipt['revision'] == 1 and receipt['replayed'] is False, receipt
        return session

    def advance(self, client, session, tick, managed, *, calm=False):
        parameters = dict(session_id=session, request_id=uid(680+tick), expected_tick=tick-1, ticks=1)
        if tick == 1:
            parameters['inputs'] = inputs(ACTION, pressed=True)
        method = 'runtime.step'
        if not managed and tick in WINDS and not calm:
            method = 'runtime.weather.step'
            parameters['wind_m_s'] = WINDS[tick]
        result = client.call(method, parameters)
        assert result['current_tick'] == tick and not result['replayed']
        if tick == 2 and method == 'runtime.weather.step':
            assert client.call(method, parameters)['replayed']
        return self.inspect(client, session, tick)

    def check_particles(self, client, session, tick, history):
        state = self.observed(client, session, tick)
        assert state['counts']['live'] == 2 + 2*tick, state
        sources = {row['id']: ACTORS.index(row['entity']) for row in state['sources']}
        for row in state['particles']:
            index = sources[row['emitter']]
            birth = tick-row['age_ticks']
            assert (index >= 2 and birth >= 1) or birth == 1, row
            position = [index-1, 3., -4.]
            velocity = [0., 2., 0.]
            for update in range(birth+1, tick+1):
                if index in (0, 2):
                    wind_x, wind_z = history[update]
                    velocity[0] += GAIN*wind_x/60
                    velocity[2] += GAIN*wind_z/60
                position = [x+v/60 for x, v in zip(position, velocity, strict=True)]
            near_vector(row['position_m'], position)
            near_vector(row['velocity_m_s'], velocity)
        return state

    def archive(self, client, saves, slot, session, tick, serial):
        gameplay = client.call('runtime.gameplay.inspect', dict(session_id=session, tick=tick))
        receipt = client.call('save.write', dict(request_id=uid(serial), configuration_generation=1,
            slot=slot, expected_generation=0, session_id=session, expected_tick=tick,
            expected_gameplay_revision=gameplay['revision'], expected_structure_revision=0))
        path, = (saves/('slot-'+slot)).glob('p-*.bin')
        data = path.read_bytes()
        assert receipt['sha256'] == file_hash(path) and receipt['bytes'] == len(data), receipt
        self.measurements.setdefault('archives', {})[slot] = receipt['sha256']
        return data

    def run(self):
        managed = self.args.assembly is not None or self.args.native_descriptor is not None
        revision = self.author()
        saves = self.root/'wind saves'
        saves.mkdir()
        history, expected, checkpoints = {}, {}, {}
        with self.owner('wind warm') as (client, warm):
            session = self.start(client, revision, saves, 650, managed)
            if not managed:
                for wind in ([101, 0], [True, 0], [0], ['2', 0]):
                    try:
                        client.call('runtime.weather.step', dict(session_id=session, request_id=uid(641),
                            expected_tick=0, ticks=1, wind_m_s=wind))
                    except RpcError as err:
                        assert err.code == -32602, err
                    else:
                        raise AssertionError(f'Out-of-range wind accepted: {wind!r}')
                    assert self.inspect(client, session, 0) is None
            else:
                # A caller and compiled forecast cannot both own the same tick.
                try:
                    client.call('runtime.weather.step', dict(session_id=session, request_id=uid(641),
                        expected_tick=0, ticks=1, wind_m_s=[1, 0]))
                except RpcError as error:
                    assert error.code == -32040 and 'both set weather wind' in error.message, error
                    assert self.inspect(client, session, 0) is None
                else:
                    raise AssertionError('Multiple wind producers committed in one tick.')
            for tick in range(1, END+1):
                wind = checkpoints[tick] = self.advance(client, session, tick, managed)
                if managed:
                    values = client.call('runtime.gameplay.inspect', dict(session_id=session, tick=tick))['module']['values']
                    assert wind['sample_tick'] == tick and wind['velocity_m_s'] == [values['LastWindX'], values['LastWindZ']], (wind,values)
                elif tick == 1:
                    assert wind is None
                else:
                    sample = max(t for t in WINDS if t <= tick)
                    assert wind == dict(sample_tick=sample, velocity_m_s=WINDS[sample]), wind
                history[tick] = wind['velocity_m_s'] if wind else [0, 0]
                expected[tick] = self.check_particles(client, session, tick, history)
                if tick == CHECKPOINT:
                    initial_bytes = self.archive(client, saves, 'gust', session, tick, 660)
                    payload = json.loads(initial_bytes)['snapshot']['payload']
                    assert payload['weather_wind'] == dict(version=1, **wind), payload
            terminal = self.archive(client, saves, 'terminal', session, END, 661)
        if managed:
            assert len({tuple(value) for value in history.values()}) > 1, history
        with self.owner('wind cold') as (client, cold):
            start = self.start(client, revision, saves, 652, managed)
            session = uid(655)
            # The shared helper loads an uncompiled game at gameplay revision zero.
            params = dict(request_id=uid(662), configuration_generation=1, slot='gust',
                expected_generation=1, revision=revision, expected_session_id=start, expected_tick=0,
                expected_gameplay_revision=int(managed), expected_structure_revision=0, new_session_id=session)
            receipt = client.call('save.load', params)
            assert receipt['tick'] == CHECKPOINT and receipt['session_id'] == session, receipt
            assert self.inspect(client, session, CHECKPOINT) == checkpoints[CHECKPOINT]
            assert self.check_particles(client, session, CHECKPOINT, history) == dict(expected[CHECKPOINT], session_id=session)
            for tick in range(CHECKPOINT+1, END+1):
                assert self.advance(client, session, tick, managed) == checkpoints[tick]
                assert self.check_particles(client, session, tick, history) == dict(expected[tick], session_id=session)
            assert self.archive(client, saves, 'replayed', session, END, 663) == terminal
        assert warm['pid'] != cold['pid']
        self.measurements['wind'] = checkpoints


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--assembly', type=Path)
    parser.add_argument('--bridge', type=Path)
    parser.add_argument('--hostfxr', type=Path)
    parser.add_argument('--native-descriptor', type=Path)
    args = parser.parse_args()
    if args.windows_interop and not args.output:
        parser.error('WSL requires a Windows-visible output directory.')
    managed = tuple(bool(getattr(args, name)) for name in ('assembly','bridge','hostfxr'))
    if any(managed) and (not all(managed) or args.native_descriptor):
        parser.error('Select a complete CoreCLR fixture or a Native AOT descriptor.')

    def execute(root):
        fixture = WindFixture(args, root)
        report = dict(passed=False, binary_sha256=file_hash(args.binary), calls=fixture.calls,
                      measurements=fixture.measurements)
        try:
            fixture.run()
            report['passed'] = True
        except BaseException as error:
            report['failure'] = repr(error)
            raise
        finally:
            (root/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')

    if args.output:
        args.output.mkdir()
        execute(args.output.resolve())
    else:
        with tempfile.TemporaryDirectory(prefix='poima-weather-wind-') as directory:
            execute(Path(directory))


if __name__ == '__main__':
    main()
