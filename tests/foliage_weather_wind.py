#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare committed air velocity, detached particles and rigid foliage in one world."""
import argparse
import json
import math
from pathlib import Path
import tempfile

from gltf_fixture import glb, sphere
from particle_weather_wind import WindFixture
from world_particles_contract import component, near_vector, transform
from world_terrain_contract import error, file_hash, rpc, success, uid

PLANT, CONTROL, PERIODIC = (uid(n) for n in range(1185, 1188))
RESPONSE = .2
MAX_TIP = .8
ROOT_X = 1
YAW_90 = [0, math.sqrt(.5), 0, math.sqrt(.5)]


class WeatherFoliage(WindFixture):
    def author(self):
        revision = super().author()
        source = self.root/'foliage.glb'
        source.write_bytes(glb(*sphere(rings=6, segments=10)))
        asset = self.world_call('asset.import', source=self.native(source))['asset']
        base = dict(root_y=0, tip_y=1)
        profiles = {
            PLANT: dict(weather_wind=dict(response_s=RESPONSE, max_tip_m=MAX_TIP)),
            CONTROL: dict(weather_wind=dict(response_s=0, max_tip_m=MAX_TIP)),
            PERIODIC: dict(wind=dict(direction=[1, 0], tip_m=.3, period_ticks=24, wavelength_m=8)),
        }
        ops = []
        for index, (entity, profile) in enumerate(profiles.items()):
            pose = transform([ROOT_X, 0, -6-index], YAW_90) | dict(scale=[2, 1.5, .5])
            ops.extend((dict(op='entity.create', id=entity, name=f'Foliage {index}'),
                        component(entity, 'Transform', pose),
                        component(entity, 'StaticMesh', dict(asset=asset, primitive=0, visible=True,
                                                              foliage_motion=base | profile))))
        invalid = component(PLANT, 'StaticMesh', dict(asset=asset, primitive=0, visible=True,
            foliage_motion=base | dict(weather_wind=dict(response_s=-.1, max_tip_m=MAX_TIP))))
        rejected, = self.world_calls(rpc('world.transact', request_id=uid(1188), base_revision=revision,
                                         ops=[*ops, invalid]))
        assert 'weather wind' in error(rejected, -32602)['message']
        assert self.world_call('world.inspect')['revision'] == revision
        revision = self.world_call('world.transact', request_id=uid(1189), base_revision=revision,
                                   ops=ops)['revision']
        discovery = self.world_call('world.describe', view='section', name='foliage_weather_wind')
        assert discovery['sections']['foliage_weather_wind']['available']
        assert self.world_call('world.dependencies')['needs_foliage_weather_wind']
        manifest = success(json.loads(self.cli('project', 'inspect', self.native(self.manifest))))
        assert manifest['needs_foliage_weather_wind'] and manifest['revision'] == revision
        return revision

    def foliage(self, client, session, tick, wind):
        observations = {}
        for entity in (PLANT, CONTROL, PERIODIC):
            params = dict(session_id=session, tick=tick, entity=entity, structure_revision=0)
            row = client.call('runtime.foliage.inspect', params)
            assert client.call('runtime.foliage.inspect', params) == row
            assert row['touch_weight'] == 0 and 'water_velocity_m_s' not in row
            if entity == PERIODIC:
                assert 'weather_wind_m_s' not in row
                x = .3*math.sin(math.tau*(tick/24-ROOT_X/8))
                z = 0
            else:
                assert row['weather_wind_m_s'] == wind
                speed = math.hypot(*wind)
                scale = min(RESPONSE, MAX_TIP/speed) if entity == PLANT and speed else 0
                x, z = (axis*scale for axis in wind)
            near_vector(row['tip_world_offset_m'], [x, 0, z], tolerance=2e-7)
            near_vector(row['tip_local_xz'], [-z/2, 2*x], tolerance=2e-7)
            observations[entity] = {key: value for key, value in row.items() if key != 'session_id'}
        return observations

    def start(self, client, revision, saves, identity, managed):
        session = super().start(client, revision, saves, identity, managed)
        self.foliage(client, session, 0, [0, 0])
        return session

    def check_particles(self, client, session, tick, history):
        particles = super().check_particles(client, session, tick, history)
        committed = self.foliage(client, session, tick, history[tick])
        observations = self.measurements.setdefault('foliage', {})
        if tick in observations:
            assert observations[tick] == committed
        observations[tick] = committed
        return particles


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
    managed = (args.assembly, args.bridge, args.hostfxr)
    if (args.windows_interop and not args.output) or (any(managed) and (not all(managed) or args.native_descriptor)):
        parser.error('Select a complete managed fixture and use Windows-visible output for WSL.')

    def execute(path):
        fixture = WeatherFoliage(args, path)
        report = dict(passed=False, binary_sha256=file_hash(args.binary), calls=fixture.calls,
                      measurements=fixture.measurements)
        try:
            fixture.run()
            if not any(managed) and not args.native_descriptor:
                tips = fixture.measurements['foliage']
                assert tips[2][PLANT]['tip_world_offset_m'][0] > 0 > tips[4][PLANT]['tip_world_offset_m'][0]
                assert tips[5][PLANT]['tip_world_offset_m'] == [0, 0, 0]
            report['passed'] = True
        except BaseException as error:
            report['failure'] = repr(error)
            raise
        finally:
            (path/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')

    if args.output:
        args.output.mkdir()
        execute(args.output.resolve())
    else:
        with tempfile.TemporaryDirectory(prefix='poima-foliage-weather-wind-') as path:
            execute(Path(path))


if __name__ == '__main__':
    main()
