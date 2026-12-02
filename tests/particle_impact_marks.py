#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify same-hit native particle and surface-mark responses over stdio."""

import json
import math
import shutil

from particle_collision_capture import (
    BLUE, IDENTITY, ORIGIN, RAIN, RED, SHELF, SLAB, TERRAIN,
    CollisionFixture, box, emitter, main,
)
from retained_capture import component, expect_error, new_id, transform, uid
from world_particles_contract import fixed

SPLASH = uid(910)
MATERIAL = dict(base_color=[.72, .64, .55], emissive=[0,0,0], metallic=0,
                roughness=.65, double_sided=True)
STYLE = dict(half_extent_m=[.18,.09], half_depth_m=.04, minimum_normal_dot=.85,
             edge_fraction=.35, linear_rgb=[.14,.055,.02], opacity=.8, roughness=.9,
             lifetime_ticks=6)


class ImpactMarks(CollisionFixture):
    def author(self, client):
        revision = super().author(client)
        source = emitter([1,.05,.01]) | dict(surface_collision='expire',
            impact_burst=dict(emitter=SPLASH, count=1),
            impact_mark=dict(fallback=STYLE, by_surface={'soil': None}))
        rain = emitter([.04,.45,.09]) | dict(surface_collision='expire', particles_per_second=0,
            rain=dict(nm_per_particle=1000, max_particles_per_tick=1),
            impact_mark=dict(by_surface={'soil': STYLE}))
        world = json.loads((self.project/'world.json').read_bytes())
        terrain = world['entities'][TERRAIN]['components']['MeshCollider']
        result = client.call('world.transact', dict(base_revision=revision, request_id=new_id(), ops=[
            dict(op='component.remove', id=SLAB, type='MeshRenderer'),
            component(SHELF, 'BoxCollider', box('kinematic',[.5]*3) | dict(surface='steel')),
            component(SHELF, 'MeshRenderer', dict(primitive='box', albedo=[.3]*3, visible=True)),
            component(SHELF, 'PbrMaterial', MATERIAL),
            component(TERRAIN, 'PbrMaterial', MATERIAL),
            component(TERRAIN, 'MeshCollider', terrain | dict(surface='soil')),
            component(RED, 'ParticleEmitter', source),
            component(RAIN, 'ParticleEmitter', rain),
            dict(op='entity.create', id=SPLASH, name='Impact spark pool'),
            component(SPLASH, 'Transform', transform([3,3,-6])),
            component(SPLASH, 'ParticleEmitter', emitter([.05,.35,.9]) |
                      dict(particles_per_second=0, velocity_m_s=fixed([0,2,0]))),
        ]))
        for invalid in [
            source | dict(impact_mark={}),
            source | dict(impact_mark=dict(fallback=STYLE | dict(lifetime_ticks=0))),
            source | dict(impact_mark=dict(fallback=STYLE | dict(profile=uid(999)))),
            {key: value for key, value in source.items() if key != 'surface_collision'},
        ]:
            expect_error(-32602, 'world.transact', client, dict(base_revision=result['revision'], request_id=new_id(),
                ops=[component(RED,'ParticleEmitter',invalid)]))
        dependencies = client.call('world.dependencies')
        assert dependencies['needs_particle_impact_marks'] and dependencies['needs_particle_impact_bursts']
        return result['revision']

    def marks(self, client, session, tick):
        result = client.call('runtime.surface_marks.inspect',
                             dict(session_id=session, tick=tick, structure_revision=0))
        return {key:value for key,value in result.items() if key != 'session_id'}

    def observation(self, client, session, tick):
        particles = client.call('runtime.particles.inspect', dict(session_id=session,tick=tick,limit=128))
        assert particles['tick'] == tick and particles['session_id'] == session and particles['next_after'] is None
        rows = {row['entity']:row for row in particles['sources']}
        assert 'impact_mark' not in rows[BLUE] and 'impact_mark' not in rows[SPLASH]
        return self.marks(client, session, tick), rows, particles['particles']

    def first_hit(self, client, session):
        self.step_once(client, session, 0)
        before = self.observation(client, session, 1)
        invalid_mark = self.caller_mark() | dict(receiver=TERRAIN)
        expect_error(-32040, 'runtime.step', client, dict(session_id=session, request_id=new_id(),
            expected_tick=1, ticks=2, surface_marks=[invalid_mark]))
        assert self.observation(client, session, 1) == before
        request = dict(session_id=session, request_id=new_id(), expected_tick=1, ticks=1)
        first = client.call('runtime.step', request)
        assert client.call('runtime.step', request) == first | dict(replayed=True)
        marks, rows, particles = self.observation(client, session, 2)
        trace = rows[RED]['impact_mark']['last_step']
        assert trace['counts'] == dict(placed=1, unmapped=0, unsupported_receiver=0, command_budget=0, capacity=0)
        hit = trace['first']
        assert hit['receiver'] == SHELF and hit['surface'] == 'steel' and hit['outcome'] == 'placed'
        assert math.dist(hit['position_m'], [ORIGIN[0],1.6,ORIGIN[2]]) < .0001
        assert math.dist(hit['normal'], [0,1,0]) < .0001
        mark, = marks['marks']
        assert (mark['id'],mark['receiver'],mark['expires_tick']) == (hit['mark_id'],SHELF,8)
        assert math.dist(mark['center_m'], [0,.5,0]) < .0001
        births = [item for item in particles if item['emitter'] == rows[SPLASH]['id']]
        assert len(births) == 1 and births[0]['age_ticks'] == 0
        assert math.dist(births[0]['position_m'], hit['position_m']) < .0001
        return marks

    def continuation(self, client, session):
        observations = []
        for tick in range(2, 9):
            options = {}
            if tick == 2:
                options['motions'] = [dict(entity=SHELF, position=[-1.62,1.1,-4.2],
                    rotation=IDENTITY, duration_ticks=1)]
            self.step_once(client, session, tick, **options)
            marks, rows, particles = self.observation(client, session, tick+1)
            observations.append((marks, rows[RED], particles))
        first, last = observations[0][0], observations[-1][0]
        assert [item['id'] for item in first['marks']] == ['1']
        assert first['marks'][0]['center_m'] == observations[1][0]['marks'][0]['center_m']
        assert any((row['impact_mark']['last_step']['first'] or {}).get('outcome') == 'unmapped'
                   for _, row, _ in observations)
        assert not last['marks'] and last['lifecycle']['expired'] == 1
        return observations

    def record(self, client, session, saves, label):
        marks = self.first_hit(client, session)
        saved = self.save(client, session, 2, 'contacts')
        self.data['save_sha256'][label] = saved['sha256']
        if self.args.gpu is not None:
            self.capture(client, session, 2, label+'-impact', width=480, height=320)
        return marks, self.continuation(client,session)

    def replay(self, client, previous, tick, label):
        session = new_id()
        reply = client.call('save.load', dict(request_id=new_id(), configuration_generation=1, slot='contacts',
            expected_generation=1, revision=self.revision, expected_session_id=previous, expected_tick=tick,
            expected_gameplay_revision=0, expected_structure_revision=0, new_session_id=session))
        assert reply['tick'] == 2 and reply['session_id'] == session and not reply['source_stale']
        marks, rows, _ = self.observation(client, session, 2)
        assert rows[RED]['impact_mark']['last_step'] is None
        return marks, self.continuation(client, session)

    @staticmethod
    def caller_mark():
        return {key:value for key,value in STYLE.items() if key != 'lifetime_ticks'} | dict(
            receiver=SHELF, ray=dict(origin=[-.92,2.3,-4.2], direction=[0,-1,0], distance=1.1))

    def contention(self, client):
        world = json.loads((self.project/'world.json').read_bytes())
        source = world['entities'][RED]['components']['ParticleEmitter']
        dense = source | dict(particles_per_second=1200, live_limit=20)
        edited = client.call('world.transact', dict(base_revision=self.revision, request_id=new_id(),
            ops=[component(RED, 'ParticleEmitter', dense)]))
        self.revision = edited['revision']
        session = self.mount(client)
        self.step_once(client, session, 0)
        self.step_once(client, session, 1, surface_marks=[self.caller_mark()])
        marks, rows, _ = self.observation(client, session, 2)
        trace = rows[RED]['impact_mark']['last_step']
        assert trace['counts'] == dict(placed=3, unmapped=0, unsupported_receiver=0,
                                       command_budget=5, capacity=12), trace
        assert [mark['id'] for mark in marks['marks']] == ['1','2','3','4']
        assert trace['first']['mark_id'] == '2'
        assert trace['first']['particle'] == rows[RED]['surface_collision']['last_step']['first']['particle']
        assert marks['marks'][0].get('expires_tick') is None
        self.step_once(client, session, 2)
        replacement, rows, _ = self.observation(client, session, 3)
        assert [mark['id'] for mark in replacement['marks']] == ['1','5','6','7']
        assert replacement['lifecycle']['recycled'] == 3
        assert rows[RED]['impact_mark']['last_step']['first']['mark_id'] == '5'
        self.data['contention'] = [marks, trace, replacement]
        client.call('runtime.stop', dict(session_id=session))

        edited = client.call('world.transact', dict(base_revision=self.revision, request_id=new_id(),
            ops=[dict(op='component.remove', id=SHELF, type='PbrMaterial'),
                 dict(op='component.remove', id=SHELF, type='MeshRenderer')]))
        self.revision = edited['revision']
        session = self.mount(client)
        self.step_once(client, session, 0)
        self.step_once(client, session, 1)
        marks, rows, _ = self.observation(client, session, 2)
        trace = rows[RED]['impact_mark']['last_step']
        assert trace['counts']['unsupported_receiver'] == 20 and not marks['marks']
        assert trace['first']['receiver'] == SHELF and trace['first']['mark_id'] is None
        assert rows[RED]['impact_burst']['requested_last_step'] == 20
        self.data['unsupported'] = trace
        client.call('runtime.stop', dict(session_id=session))

        soil = source | dict(impact_mark=dict(by_surface={'soil': STYLE}))
        edited = client.call('world.transact', dict(base_revision=self.revision, request_id=new_id(),
            ops=[component(RED, 'Transform', transform([.18,1.5,-5.35])),
                 component(RED, 'ParticleEmitter', soil)]))
        self.revision = edited['revision']
        session = self.mount(client)
        self.step_once(client, session, 0)
        self.step_once(client, session, 1)
        marks, rows, particles = self.observation(client, session, 2)
        hit = rows[RED]['impact_mark']['last_step']['first']
        mark, = marks['marks']
        assert hit['receiver'] == TERRAIN and hit['surface'] == 'soil' and hit['triangle'] is not None
        assert mark['id'] == hit['mark_id'] and mark['receiver'] == TERRAIN
        assert math.dist(mark['center_m'],[.18,.08,-5.35]) < .0001
        assert math.dist(mark['normal'],[0,1,0]) < .0001
        self.data['triangle'] = dict(mark=mark, hit=hit)

    def run(self):
        self.cli('project','create',self.native(self.project),'--name','Maintenance Lantern')
        saves = self.root/'Source saves'
        saves.mkdir()
        with self.owner('source') as client:
            self.revision = self.author(client)
            client.call('save.configure', dict(request_id=new_id(), expected_generation=0, root=self.native(saves)))
            session = self.mount(client)
            expected = self.record(client,session,saves,'source')
            assert self.replay(client,session,9,'restored') == expected
        original_project = self.project
        self.project = self.root/'Contention Project'
        shutil.copytree(original_project, self.project)
        self.manifest = self.project/'project.poimaproject'
        original_revision = self.revision
        with self.owner('contention') as client:
            self.contention(client)
        self.project = original_project
        self.manifest = self.project/'project.poimaproject'
        self.revision = original_revision
        if self.args.runtime_root:
            self.export_fresh(expected)
        self.data['continuations']['source'] = expected


if __name__ == '__main__':
    main(ImpactMarks)
