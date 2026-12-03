#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check live current-driven foliage against opposing native flows and a dry control."""

import math

from gltf_fixture import glb, sphere
from retained_capture import component, transform, uid
from water_currents_capture import CurrentFixture, run_fixture

PROFILE = dict(sample_y=.35, response_s=.75, max_tip_m=.48)
FORWARD_PLANT, REVERSE_PLANT, DRY_PLANT = map(uid, range(973, 976))
YAW_90 = [0, math.sqrt(.5), 0, math.sqrt(.5)]
WITNESSES = {
    FORWARD_PLANT: transform([-.625, .325, -6.5], YAW_90) | dict(scale=[2, 1.5, .5]),
    REVERSE_PLANT: transform([.625, .5, -5.5]),
    DRY_PLANT: transform([-.625, 2.65, -6.5]),
}


class AquaticFixture(CurrentFixture):
    def author(self, client):
        revision = super().author(client)
        source = self.root/'original-analytic-leaf.glb'
        source.write_bytes(glb(*sphere(rings=6, segments=10)))
        asset = client.call('asset.import', dict(source=self.native(source)))['asset']
        operations = []
        for index, (entity, pose) in enumerate(WITNESSES.items()):
            operations.extend((
                dict(op='entity.create', id=entity, name=f'Current witness {index}'),
                component(entity, 'Transform', pose),
                component(entity, 'StaticMesh', dict(asset=asset, primitive=0, visible=True,
                    foliage_motion=dict(root_y=0, tip_y=1, current=PROFILE))),
            ))
        revision = self.transact(client, revision, *operations)
        assert client.call('world.dependencies')['needs_foliage_water_current']
        assert self.cli('project', 'inspect', self.native(self.manifest))['needs_foliage_water_current']
        return revision

    def observe(self, client, session, tick):
        state = super().observe(client, session, tick)
        guard = dict(session_id=session, tick=tick)
        foliage = {}
        for (entity, pose), point in zip(WITNESSES.items(), state['points'], strict=True):
            root = pose['position']
            stem = [root[0], root[1]+pose['scale'][1]*PROFILE['sample_y'], root[2]]
            assert all(math.isclose(a, b, abs_tol=1e-12)
                       for a, b in zip(stem, point['point_world'], strict=True))
            row = client.call('runtime.foliage.inspect', guard | dict(entity=entity))
            assert row['water_velocity_m_s'] == point['water_velocity_m_s'], (row, point)
            vx, _, vz = row['water_velocity_m_s']
            speed = math.hypot(vx, vz)
            scale = min(PROFILE['response_s'], PROFILE['max_tip_m']/speed) if speed else 0
            expected = [vx*scale, 0, vz*scale]
            assert all(math.isclose(a, b, rel_tol=0, abs_tol=5e-8)
                       for a, b in zip(expected, row['tip_world_offset_m'], strict=True)), row
            if entity == FORWARD_PLANT:
                # Local Z becomes world X after yaw, with a one-half scale.
                assert math.isclose(row['tip_local_xz'][1], 2*expected[0], rel_tol=0, abs_tol=1e-7), row
            assert row['touch_weight'] == 0
            foliage[entity] = {key: value for key, value in row.items() if key != 'session_id'}
        forward, reverse, dry = foliage.values()
        assert dry['tip_world_offset_m'] == [0, 0, 0]
        if tick > 0 and state['discharge'][1] != 0:
            assert forward['tip_world_offset_m'][0] > 0 > reverse['tip_world_offset_m'][0]
        return state | dict(foliage=foliage)

    def run(self):
        super().run()
        # Use witnesses from the same open-gate run. The native field begins
        # at zero, then relaxes towards sustained flow from the paired ports.
        initial = self.data['initial'][0][0]['foliage']
        final = self.data['continuations']['source'][-1]['foliage']
        assert all(row['tip_world_offset_m'] == [0, 0, 0] for row in initial.values())
        assert max(row['tip_world_offset_m'][0] for row in final.values()) > .2
        if self.args.runtime_root:
            bundle = self.root/'Relocated'/'game.json'
            assert self.cli('game', 'inspect', self.native(bundle))['needs_foliage_water_current']


if __name__=='__main__':
    run_fixture(AquaticFixture)
