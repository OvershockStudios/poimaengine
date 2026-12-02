#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare native particle impact marks with an otherwise identical unmarked emitter."""

import math

from particle_collision_capture import IDENTITY, box, main
from retained_capture import CAMERA, Fixture, component, new_id, transform, uid
from scene_capture import pixels
from surface_marks_capture import DRAWABLE, MATERIAL
from world_particles_contract import fixed

SOURCE, RECEIVER = map(uid, (901, 902))
SIZE = (480, 320)
FOV = 50
INITIAL = (-.65, 1, -4.5)
MOVED = (.72, 1, -4.5)
ROLL = [0, 0, math.sqrt(.5), math.sqrt(.5)]
BIRTH = [-.58, 1.06, -2.7]
PARKED = [-1.9, 1.06, -2.7]
VELOCITY = [12, 0, -96]
STYLE = dict(half_extent_m=[.19, .075], half_depth_m=.045, minimum_normal_dot=.85,
             edge_fraction=.25, linear_rgb=[.94, .035, .01], opacity=1, roughness=.7,
             lifetime_ticks=8)
EMITTER = dict(spawn_space='world', simulation_space='world', surface_collision='expire',
               lifetime_ticks=4, live_limit=8, particles_per_second=60, size_m=.06,
               linear_rgb=[.02, .8, .1], velocity_m_s=fixed(VELOCITY))
CARRIED_TICK, EXPIRES_TICK = 7, 10
CAPTURE_TICKS = {2: 'impact', CARRIED_TICK: 'carried', EXPIRES_TICK: 'expired'}


def motion(entity, position, rotation=IDENTITY, ticks=1):
    return dict(entity=entity, position=list(position), rotation=rotation, duration_ticks=ticks)


def close(actual, expected):
    assert math.dist(actual, expected) < .0001, (actual, expected)


def project(point):
    width, height = SIZE
    focal = height / (2 * math.tan(math.radians(FOV) / 2))
    return (width / 2 + focal * point[0] / -point[2],
            height / 2 - focal * (point[1] - 1) / -point[2])


def measure(marked, control, center, *, rotated):
    # Compare corresponding rendered frames. Only the impact option differs.
    # Strong differences must cluster about the independently projected
    # surface point and reflect the orientation of the rectangular basis.
    assert len(marked) == len(control) == SIZE[1]
    changed = []
    for y, (marked_row, control_row) in enumerate(zip(marked, control, strict=True)):
        assert len(marked_row) == len(control_row) == SIZE[0]
        for x, (on, off) in enumerate(zip(marked_row, control_row, strict=True)):
            if max(abs(a-b) for a, b in zip(on, off, strict=True)) >= 24:
                changed.append((x + .5, y + .5))
    assert len(changed) >= 75, len(changed)
    centroid = [sum(point[i] for point in changed) / len(changed) for i in range(2)]
    assert math.dist(centroid, center) < 3, (centroid, center)
    extent = [max(point[i] for point in changed) - min(point[i] for point in changed) for i in range(2)]
    major, minor = (extent[1], extent[0]) if rotated else extent
    assert major >= 1.5 * minor and 15 <= major <= 36 and 4 <= minor <= 16, (extent, center)
    return dict(strong_pixels=len(changed), centroid=centroid, expected_center=center, extent=extent)


class ImpactMarkCapture(Fixture):
    def author(self, client):
        revision = client.call('world.inspect')['revision']
        operations = [
            dict(op='component.remove', id=uid(1), type='MeshRenderer'),
            dict(op='component.remove', id=uid(1), type='BoxCollider'),
            dict(op='component.remove', id=uid(5), type='Light'),
            component(uid(4), 'LightingEnvironment', dict(ambient=[.45]*3, exposure=1)),
            dict(op='entity.create', id=CAMERA, name='Fixed impact camera'),
            component(CAMERA, 'Transform', transform([0, 1, 0])),
            component(CAMERA, 'Camera', dict(vertical_fov=FOV, near=.1, far=15)),
            dict(op='entity.create', id=RECEIVER, name='Kinematic impact receiver'),
            component(RECEIVER, 'Transform', transform(list(INITIAL))),
            component(RECEIVER, 'MeshRenderer', DRAWABLE),
            component(RECEIVER, 'PbrMaterial', MATERIAL),
            component(RECEIVER, 'BoxCollider', box('kinematic', [.5]*3) | dict(surface='steel')),
            dict(op='entity.create', id=SOURCE, name='Moving impact source'),
            component(SOURCE, 'Transform', transform(PARKED)),
            component(SOURCE, 'BoxCollider', box('kinematic', [.0125]*3)),
            component(SOURCE, 'ParticleEmitter', EMITTER),
        ]
        result = client.call('world.transact', dict(base_revision=revision, request_id=new_id(), ops=operations))
        assert result['committed'], result
        return result['revision']

    def run_control(self, client, label, *, enabled):
        session = self.mount(client)
        snapshots, captured = {}, {}
        hit = [BIRTH[0] + 1.3 * VELOCITY[0] / -VELOCITY[2], BIRTH[1], -4]
        local = [hit[i] - INITIAL[i] for i in range(3)]
        carried = [MOVED[0] - local[1], MOVED[1] + local[0], hit[2]]
        for tick in range(1, EXPIRES_TICK + 1):
            moves = {
                1: [motion(SOURCE, BIRTH)],
                2: [motion(SOURCE, PARKED)],
                3: [motion(RECEIVER, MOVED, ROLL, ticks=5)],
            }.get(tick, [])
            step = client.call('runtime.step', dict(session_id=session, request_id=new_id(), ticks=1,
                expected_tick=tick-1, expected_structure_revision=0, motions=moves))
            assert step['current_tick'] == tick
            state = client.call('runtime.particles.inspect', dict(session_id=session, tick=tick, limit=32))
            assert state['next_after'] is None and state['tick'] == tick and state['session_id'] == session
            source, = state['sources']
            assert source['entity'] == SOURCE
            impact = source.get('impact_mark')
            assert (impact is not None) is enabled
            marks = client.call('runtime.surface_marks.inspect',
                dict(session_id=session, tick=tick, structure_revision=0))
            assert marks['tick'] == tick and marks['session_id'] == session
            snapshot = dict(source=source, particles=state['particles'], marks=marks['marks'],
                            lifecycle=marks.get('lifecycle'), tick=tick)
            snapshots[tick] = snapshot
            if tick == 1:
                born, = state['particles']
                assert born['age_ticks'] == 0
                close(born['position_m'], BIRTH)
            if tick == 2:
                contact = source['surface_collision']['last_step']['first']
                assert contact['receiver'] == RECEIVER and contact['surface'] == 'steel'
                close(contact['position_m'], hit)
                close(contact['normal'], [0, 0, 1])
                if enabled:
                    placement = impact['last_step']['first']
                    assert placement['outcome'] == 'placed' and placement['particle'] == contact['particle']
                    assert placement['receiver'] == RECEIVER and placement['surface'] == 'steel'
                    mark, = marks['marks']
                    assert mark['id'] == placement['mark_id'] and mark['receiver'] == RECEIVER
                    assert mark['expires_tick'] == EXPIRES_TICK
                    close(mark['center_m'], local)
                    assert abs(mark['tangent'][0]) > .99, mark
            if tick == CARRIED_TICK:
                receiver = client.call('runtime.entity', dict(session_id=session, tick=tick, id=RECEIVER))
                matrix = receiver['world_matrix']
                close(matrix[12:15], MOVED)
                close(matrix[:3], [0, 1, 0])
                close(matrix[4:7], [-1, 0, 0])
                snapshot['receiver_matrix'] = matrix
            if 2 <= tick < EXPIRES_TICK and enabled:
                assert marks['marks'] == snapshots[2]['marks'], snapshot
            else:
                assert not marks['marks'], snapshot
            if tick == EXPIRES_TICK:
                if enabled:
                    assert marks['lifecycle']['expired'] == 1, snapshot
                else:
                    assert 'lifecycle' not in marks, snapshot
            if tick in CAPTURE_TICKS and self.args.gpu is not None:
                capture_label = f'{label}-{CAPTURE_TICKS[tick]}'
                capture = self.capture(client, session, tick, capture_label, reuse=True,
                    width=SIZE[0], height=SIZE[1], reconstruction='none', structure_revision=0)
                assert capture['report']['revision'] == self.revision
                captured[tick] = pixels(self.root / (capture_label + '.bmp'))
        if self.args.gpu is not None:
            self.release(client, session, True)
        client.call('runtime.stop', dict(session_id=session))
        self.data['continuations'][label] = snapshots
        return snapshots, captured, [hit, carried]

    def run(self):
        self.data['scope'] = 'rendered and headless' if self.args.gpu is not None else 'headless simulation'
        self.cli('project', 'create', self.native(self.project), '--name', 'Particle Impact Mark Capture')
        with self.owner('comparison') as client:
            self.revision = self.author(client)
            control, control_frames, _ = self.run_control(client, 'control', enabled=False)
            result = client.call('world.transact', dict(base_revision=self.revision, request_id=new_id(),
                ops=[component(SOURCE, 'ParticleEmitter', EMITTER | dict(impact_mark=dict(fallback=STYLE)))]))
            assert result['committed'], result
            self.revision = result['revision']
            marked, marked_frames, centers = self.run_control(client, 'marked', enabled=True)
        for tick in range(1, EXPIRES_TICK + 1):
            before, after = control[tick], marked[tick]
            assert before['source'] == {key: val for key, val in after['source'].items() if key != 'impact_mark'}
            assert before['particles'] == after['particles']
        if self.args.gpu is not None:
            for tick, center in zip((2, CARRIED_TICK), centers, strict=True):
                self.data['pixel_counts'][CAPTURE_TICKS[tick]] = measure(
                    marked_frames[tick], control_frames[tick], project(center), rotated=tick == CARRIED_TICK)
            assert marked_frames[EXPIRES_TICK] == control_frames[EXPIRES_TICK], "Expired mark changed the unmarked control image."
            self.data['pixel_counts']['expired'] = dict(equal_to_control=True)


if __name__ == '__main__':
    main(ImpactMarkCapture)
