#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check birth-only world velocity through a native fixed-tick project."""
import argparse
import json
import subprocess
from pathlib import Path
import tempfile

from world_particles_contract import ParticleContract, RpcError, component, fixed, near_vector, transform
from world_terrain_contract import error, file_hash, rpc, success, tree_hashes, uid


SOURCE = tuple(uid(index) for index in range(60, 64))
MOVE, ANCHOR, NEAR_ANCHOR = uid(70), uid(71), uid(73)
SOURCE_PARENT = uid(72)
SPRAY_TEMPLATE = uid(74)
FACTORS = (None, 0, .5, 1)
BASE_VELOCITY = [0, 2, 0]


class InheritanceContract(ParticleContract):
    def author(self):
        success(json.loads(self.cli('project', 'create', self.native(self.project), '--name', 'Moving spray')))
        schema = self.world_call('world.describe', view='component', name='ParticleEmitter')
        factor = schema['components']['ParticleEmitter']['properties']['inherit_velocity']
        assert (factor['minimum'], factor['maximum'], factor['default']) == (0, 1, 0), factor
        discovery = self.world_call('world.describe', view='section', name='particle_velocity_inheritance')
        available = discovery['sections']['particle_velocity_inheritance']
        assert available == dict(available=True, component='ParticleEmitter.inherit_velocity',
                                 observation='runtime.particles.inspect', runtime_feature='particle_velocity_inheritance',
                                 sample_rate_hz=60, max_displacement_m=4), available
        collider = dict(motion='kinematic', half_extents=[.1]*3, mass=1, friction=.5, restitution=0)
        operations = []
        for entity, name, position in [(MOVE, 'First boom', [0, 5, 0]), (ANCHOR, 'Second boom', [20, 5, 0]),
                                       (NEAR_ANCHOR, 'Nearby socket', [.4, 5, 0])]:
            operations.extend([dict(op='entity.create', id=entity, name=name),
                               component(entity, 'Transform', transform(position)),
                               component(entity, 'BoxCollider', collider)])
        operations.extend([dict(op='entity.create', id=SOURCE_PARENT, name='Spray rig'),
                           dict(op='entity.reparent', id=SOURCE_PARENT, parent=MOVE, mode='keep_local')])
        base = dict(spawn_space='local', simulation_space='world', particles_per_second=60, lifetime_ticks=20,
                    live_limit=20, size_m=.1, linear_rgb=[1, 1, 1], velocity_m_s=fixed(BASE_VELOCITY))
        for index, (source, factor) in enumerate(zip(SOURCE, FACTORS, strict=True)):
            configuration = base if factor is None else dict(base, inherit_velocity=factor)
            operations.extend([dict(op='entity.create', id=source, name=f'Spray {index}'),
                               dict(op='entity.reparent', id=source, parent=SOURCE_PARENT, mode='keep_local'),
                               component(source, 'ParticleEmitter', configuration)])
        operations.append(dict(op='template.set', id=SPRAY_TEMPLATE, name='Removable spray',
            components=dict(Transform=transform([2, 5, 0]),
                            ParticleEmitter=dict(base, inherit_velocity=.5, lifetime_ticks=4))))
        revision = self.world_call('world.inspect')['revision']
        commit = self.world_call('world.transact', request_id=uid(800), base_revision=revision, ops=operations)
        revision = commit['revision']
        before = self.world.read_bytes()
        bad = [dict(inherit_velocity=True), dict(inherit_velocity=-.001), dict(inherit_velocity=1.001),
               dict(inherit_velocity=1, simulation_space='local'),
               dict(inherit_velocity=.5, spawn_space='world', particles_per_second=0,
                    rain=dict(nm_per_particle=1, max_particles_per_tick=1)),
               dict(inherit_velocity=.5, particles_per_second=0, water_flow=dict(port='gate',
                    microlitres_per_particle=1, max_particles_per_tick=1))]
        for index, change in enumerate(bad):
            request = rpc('world.transact', request_id=uid(810+index), base_revision=revision,
                          ops=[component(SOURCE[0], 'ParticleEmitter', base | change)])
            error(self.world_calls(request)[0], -32602)
        assert self.world.read_bytes() == before
        return revision

    def motion(self, client, session, tick, serial, x, anchor=MOVE, structure=0):
        self.step(client, session, tick, serial, expected_structure_revision=structure,
                  motions=[dict(entity=anchor, position=[x, 5, 0], rotation=[0, 0, 0, 1], duration_ticks=1)])
        return self.observed(client, session, tick+1)

    @staticmethod
    def particle_at_age(state, entity, age):
        source, = [source for source in state['sources'] if source['entity'] == entity]
        particle, = [row for row in state['particles']
                     if row['emitter'] == source['id'] and row['age_ticks'] == age]
        return particle

    def verify_birth(self, state, velocity_x):
        by_entity = {row['entity']: row for row in state['sources']}
        for entity, factor in zip(SOURCE, FACTORS, strict=True):
            source = by_entity[entity]
            birth = self.particle_at_age(state, entity, 0)
            speed = (factor or 0) * velocity_x
            near_vector(birth['position_m'], source['position_m'])
            near_vector(birth['velocity_m_s'], [speed, 2, 0])
            if factor:
                detail = source['velocity_inheritance']
                assert detail['factor'] == factor and detail['authored_velocity_m_s'] == fixed(BASE_VELOCITY), detail
                near_vector(detail['contribution_m_s'], [speed, 0, 0])
            else:
                assert 'velocity_inheritance' not in source
        omitted, disabled = (by_entity[source] for source in SOURCE[:2])
        assert omitted['counts'] == disabled['counts']
        for row_a, row_b in zip(*(list(row for row in state['particles'] if row['emitter'] == source['id'])
                                  for source in (omitted, disabled)), strict=True):
            assert row_a == dict(row_b, id=row_a['id'], emitter=row_a['emitter']), (row_a, row_b)

    def continue_motion(self, client, session):
        reversed_sample = self.motion(client, session, 1, 823, 0)
        self.verify_birth(reversed_sample, -6)
        last = self.particle_at_age(reversed_sample, SOURCE[-1], 1)
        assert last['age_ticks'] == 1
        near_vector(last['velocity_m_s'], [6, 2, 0])
        near_vector(last['position_m'], [.2, 5+2/60, 0])
        try:
            self.motion(client, session, 2, 824, 10)
        except RpcError as error:
            assert 'Motion exceeds 100 meters per second' in str(error), error
        else:
            raise AssertionError('Kinematic motion exceeded its speed limit.')
        assert self.observed(client, session, 2) == reversed_sample
        moved = self.motion(client, session, 2, 824, 1)
        self.verify_birth(moved, 60)
        resumed = self.motion(client, session, 3, 825, 1.1)
        self.verify_birth(resumed, 6)
        changed = client.call('runtime.attachment.apply', dict(session_id=session, request_id=uid(826),
            expected_tick=4, expected_structure_revision=0,
            commands=[dict(entity=SOURCE_PARENT, mode='snap', anchor=ANCHOR, offset=transform([0, 0, 0]))]))
        assert changed['structure_revision'] == 1, changed
        transferred = self.observed(client, session, 4)
        assert resumed['particles'] == transferred['particles']
        for source in transferred['sources']:
            near_vector(source['position_m'], [20, 5, 0])
            if 'velocity_inheritance' in source:
                near_vector(source['velocity_inheritance']['contribution_m_s'], [0, 0, 0])
        self.step(client, session, 4, 827, expected_structure_revision=1)
        after_transfer = self.observed(client, session, 5)
        self.verify_birth(after_transfer, 0)
        moving_holder = self.motion(client, session, 5, 828, 20.1, ANCHOR, structure=1)
        self.verify_birth(moving_holder, 6)
        still = client.call('runtime.attachment.apply', dict(session_id=session, request_id=uid(829),
            expected_tick=6, expected_structure_revision=1,
            commands=[dict(entity=SOURCE_PARENT, mode='keep_world', anchor=MOVE)]))
        assert still['structure_revision'] == 2
        assert self.observed(client, session, 6)['particles'] == moving_holder['particles']
        inherited_after_keep_world = self.motion(client, session, 6, 830, 1.2, structure=2)
        self.verify_birth(inherited_after_keep_world, 6)
        return inherited_after_keep_world

    def detached_drain(self, revision):
        with self.owner('detached drain') as (client, _):
            session = uid(850)
            client.call('runtime.start', dict(session_id=session, revision=revision))
            result = client.call('runtime.structure.transact', dict(session_id=session, request_id=uid(851),
                expected_tick=0, expected_structure_revision=0, spawns=[dict(template_id=SPRAY_TEMPLATE)]))
            entity, = result['spawned']
            client.call('runtime.attachment.apply', dict(session_id=session, request_id=uid(852),
                expected_tick=0, expected_structure_revision=1,
                commands=[dict(entity=entity, mode='snap', anchor=MOVE, offset=transform([0, 0, 0]))]))
            born = self.motion(client, session, 0, 853, .1, structure=2)
            source, = [source for source in born['sources'] if source['entity'] == entity]
            particle, = [row for row in born['particles'] if row['emitter'] == source['id']]
            near_vector(particle['velocity_m_s'], [3, 2, 0])
            client.call('runtime.attachment.apply', dict(session_id=session, request_id=uid(854),
                expected_tick=1, expected_structure_revision=2, commands=[dict(entity=entity, mode='reset')]))
            result = client.call('runtime.structure.transact', dict(session_id=session, request_id=uid(855),
                expected_tick=1, expected_structure_revision=3, despawns=[entity]))
            assert result['despawned'] == [entity] and result['structure_revision'] == 4
            draining = self.observed(client, session, 1)
            detached, = [row for row in draining['sources'] if row['entity'] == entity]
            assert detached['id'] == source['id'] and detached['draining'] and not detached['emitting']
            step = self.motion(client, session, 1, 856, 0, structure=4)
            continued, = [row for row in step['particles'] if row['emitter'] == source['id']]
            assert continued['id'] == particle['id'] and continued['age_ticks'] == 1
            near_vector(continued['position_m'], [.15, 5+2/60, 0])
            near_vector(continued['velocity_m_s'], [3, 2, 0])
            self.step(client, session, 2, 857, ticks=3, expected_structure_revision=4)
            assert all(row['id'] != source['id'] for row in self.observed(client, session, 5)['sources'])

    def gameplay_transfer(self, revision):
        with self.owner('gameplay snap') as (client, _):
            session = uid(840)
            client.call('runtime.start', dict(session_id=session, revision=revision))
            loaded = client.call('runtime.gameplay.load', dict(session_id=session,
                request_id=uid(841), expected_tick=0, expected_revision=0, expected_structure_revision=0,
                hostfxr=self.native(self.args.hostfxr), bridge=self.native(self.args.bridge),
                assembly=self.native(self.args.assembly), type='Poima.Tests.ItemAttachmentGame',
                values=dict(Item=SOURCE_PARENT, First=MOVE, Second=NEAR_ANCHOR)))
            self.verify_birth(self.motion(client, session, 0, 842, .1), 6)
            client.call('runtime.gameplay.edit', dict(session_id=session, request_id=uid(843),
                expected_tick=1, expected_revision=loaded['revision'], expected_structure_revision=0,
                values=dict(Command=4)))
            self.step(client, session, 1, 844, expected_structure_revision=0)
            snapped = self.observed(client, session, 2)
            self.verify_birth(snapped, 0)
            for source in snapped['sources']:
                # The C# module snaps to the nearby anchor with a sub-metre offset.
                near_vector(source['position_m'], [.65, 5.5, -.25])
            near_vector(self.particle_at_age(snapped, SOURCE[-1], 1)['velocity_m_s'], [6, 2, 0])
            binding, = client.call('runtime.attachment.inspect', dict(session_id=session,
                tick=2, structure_revision=1))['bindings']
            assert binding['anchor'] == NEAR_ANCHOR, binding
            self.verify_birth(self.motion(client, session, 2, 845, .5, NEAR_ANCHOR, structure=1), 6)

    def export_checks(self, revision):
        need = 'needs_particle_velocity_inheritance'
        feature = 'particle_velocity_inheritance'
        version = success(json.loads(self.cli('version')))
        executable = 'bin/poima.exe' if version['target_os'] == 'Windows' else 'bin/poima'
        flags = dict(simulation=True, renderer=True, scene_particles=True,
                     audio=False, managed=False, editor=False)
        descriptor = dict(format='poima.runtime', version=1, engine_version=version['version'],
                          target_os=version['target_os'], target_arch=version['target_arch'],
                          executable=executable)
        runtime, destination = self.root/'runtime descriptor fixture', self.root/'refused bundle'
        (runtime/'bin').mkdir(parents=True)

        def needs(expected):
            inspected = success(json.loads(self.cli('project', 'inspect', self.native(self.manifest))))
            for result in (self.world_call('world.dependencies'), inspected):
                assert (need in result) == expected
                if expected:
                    assert result[need] is True

        def refuses(features, reason):
            runtime_json = dict(descriptor, features=features)
            (runtime/'runtime.json').write_text(json.dumps(runtime_json), encoding='utf-8')
            command = [str(self.args.binary.resolve()), 'project', 'build', self.native(self.manifest),
                       '--output', self.native(destination), '--runtime', self.native(runtime)]
            child = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', timeout=90)
            self.calls.append(dict(argv=command, runtime=runtime_json, exit=child.returncode,
                                   stdout=child.stdout, stderr=child.stderr))
            reply = json.loads(child.stdout)
            assert child.returncode == 4 and reply['status'] == 'error', reply
            assert any(reason in row['message'] for row in reply['diagnostics']), reply
            assert not destination.exists()

        needs(True)
        required = 'particle velocity inheritance requires a compatible simulation runtime'
        refuses(flags, required)
        refuses(flags | {feature: False}, required)
        refuses(flags | {feature: True, 'scene_particles': False},
                'runtime feature requires simulation and scene particles')
        # This fixture deliberately has no executable. Reaching that check
        # proves the descriptor and feature dependency passed without packaging.
        missing = 'Expected an existing regular file without symlink'
        refuses(flags | {feature: True}, missing)

        def remove(revision, number, operations):
            return self.world_call('world.transact', request_id=uid(number),
                                   base_revision=revision, ops=operations)['revision']

        revision = remove(revision, 860, [
            dict(op='component.remove', id=entity, type='ParticleEmitter') for entity in SOURCE[2:]])
        needs(True)  # Only the explicit zero entity and opted-in template remain.
        revision = remove(revision, 861, [dict(op='component.remove', id=SOURCE[1], type='ParticleEmitter')])
        needs(True)  # Template-only dependencies must also gate bundles.
        refuses(flags, required)
        remove(revision, 862, [dict(op='template.remove', id=SPRAY_TEMPLATE)])
        needs(False)  # The remaining omitted-value emitter uses the old descriptor.
        refuses(flags, missing)

    def standalone(self, revision):
        output, bundle = self.root/'initial export', self.root/'relocated spray game'
        hidden = self.root/'unavailable authoring project'
        success(json.loads(self.cli('project', 'build', self.native(self.manifest), '--output',
                                   self.native(output), '--runtime', self.native(self.args.runtime_root))))
        output.rename(bundle)
        self.project.rename(hidden)
        assert not self.project.exists() and not output.exists()
        try:
            source_hashes, bundle_hashes = tree_hashes(hidden), tree_hashes(bundle)
            game = bundle/'game.json'
            engine = bundle/json.loads(game.read_bytes())['engine']['executable']
            assert file_hash(engine) == file_hash(self.args.binary)
            info = success(json.loads(self.cli('game', 'inspect', self.native(game), executable=engine)))
            assert info['revision'] == revision and info['needs_particle_velocity_inheritance'] is True
            runtime_descriptor = self.args.runtime_root/'runtime.json'
            descriptor = (bundle/'runtime'/'runtime.json').read_bytes()
            assert descriptor == runtime_descriptor.read_bytes()
            installed = json.loads(descriptor)
            reported = success(json.loads(self.cli('version', executable=engine)))
            assert installed['engine_version'] == reported['version']
            assert installed['features']['particle_velocity_inheritance'] is True
            saves = self.root/'standalone slots'
            saves.mkdir()
            with self.owner('standalone original', game=game, saves=saves) as (client, warm):
                session = self.initialize(client, revision, None, saves, game)
                first = self.motion(client, session, 0, 870, .1)
                self.verify_birth(first, 6)
                self.save(client, saves, 'checkpoint', session, 1, 871)
                reverse = self.motion(client, session, 1, 872, 0)
                self.verify_birth(reverse, -6)
                near_vector(self.particle_at_age(reverse, SOURCE[-1], 1)['velocity_m_s'], [6, 2, 0])
                final = self.save(client, saves, 'final', session, 2, 873)
            with self.owner('standalone restored', game=game, saves=saves) as (client, cold):
                previous = self.initialize(client, revision, None, saves, game)
                restored = uid(874)
                assert self.load(client, revision, previous, restored, 'checkpoint', 1, 875) == 0
                assert self.observed(client, restored, 1) == dict(first, session_id=restored)
                replay = self.motion(client, restored, 1, 876, 0)
                assert replay == dict(reverse, session_id=restored)
                assert self.save(client, saves, 'replayed', restored, 2, 877) == final
            assert warm['pid'] != cold['pid']
            assert not self.project.exists()
            assert tree_hashes(hidden) == source_hashes and tree_hashes(bundle) == bundle_hashes
            self.measurements['standalone'] = dict(bundle_sha256=file_hash(game), executable_sha256=file_hash(engine),
                                                   descriptor_sha256=file_hash(runtime_descriptor),
                                                   source_hidden=True, cold_exact=True)
        finally:
            hidden.rename(self.project)

    def run_fixture(self):
        revision = self.author()
        saves = self.root/'slots'
        saves.mkdir()
        with self.owner('source') as (client, _):
            session = self.initialize(client, revision, uid(820), saves, None)
            first = self.motion(client, session, 0, 821, .1)
            self.verify_birth(first, 6)
            checkpoint = self.save(client, saves, 'checkpoint', session, 1, 822)
            expected = self.continue_motion(client, session)
            end = self.save(client, saves, 'final', session, 7, 831, structure=2)
        with self.owner('cold restore') as (client, _):
            original = self.initialize(client, revision, uid(832), saves, None)
            cold = uid(833)
            assert self.load(client, revision, original, cold, 'checkpoint', 1, 834) == 0
            assert self.observed(client, cold, 1) == dict(first, session_id=cold)
            assert self.continue_motion(client, cold) == dict(expected, session_id=cold)
            assert self.save(client, saves, 'replayed', cold, 7, 835, structure=2) == end
        assert checkpoint != end
        self.detached_drain(revision)
        if self.args.assembly:
            self.gameplay_transfer(revision)
        if self.args.runtime_root:
            self.standalone(revision)
        self.export_checks(revision)
        (self.root/'result.json').write_text(json.dumps(dict(passed=True, calls=self.calls,
            measurements=self.measurements), indent=2)+'\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--runtime-root', type=Path, help='Matching installed runtime for a standalone check.')
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--hostfxr', type=Path)
    parser.add_argument('--bridge', type=Path)
    parser.add_argument('--assembly', type=Path)
    args = parser.parse_args()
    managed = [args.hostfxr, args.bridge, args.assembly]
    if any(managed) and not all(managed):
        parser.error('Supply all three managed fixture paths together.')
    if args.output:
        args.output.mkdir()
        InheritanceContract(args, args.output.resolve()).run_fixture()
    else:
        with tempfile.TemporaryDirectory(prefix='poima-birth-velocity-') as name:
            InheritanceContract(args, Path(name)).run_fixture()
    print('Particle birth velocity, attachment transfer, and cold continuation matched.')


if __name__ == '__main__':
    main()
