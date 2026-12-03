#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Qualify a playable moving spray with a saved continuous-emission toggle."""
import argparse
from contextlib import nullcontext
import json
import math
from pathlib import Path
import subprocess
import tempfile

from scene_capture import pixels
from world_particles_contract import (COLORS, EMITTERS, IDENTITY, TURN, ParticleContract,
                                      component, counters, fixed, inputs, near_vector, transform)
from world_terrain_contract import (CAPTURE_LENS, CAPTURE_SIZE, encode, error, file_hash,
                                    projection, rpc, success, tagged, tree_hashes, uid)


ACTION = 'toggle-spray'
FEATURE = 'particle_emission_toggle'
NEED = 'needs_' + FEATURE
CAMERA = uid(151)
CAMERA_POSITION = [0, 1.7, 0]
ORIGINS = ([-1.5, 1.4, -4], [1.5, 1.4, -4])
MOVED = ([-1.1, 2.0, -4], [1.9, 2.0, -4])
SIZE = .12
RATE = 31
SPEED = .9


def emitter(index):
    return dict(spawn_space='local', simulation_space=('local', 'world')[index],
                seed=f'{index+41:016x}', lifetime_ticks=20, size_m=SIZE, linear_rgb=COLORS[index],
                live_limit=8, offset_m=fixed([.25, 0, 0]), velocity_m_s=fixed([SPEED, 0, 0]),
                emitting=False, particles_per_second=RATE, emission_toggle_action=ACTION)


def expected_particle(index, birth, tick):
    age = tick - birth
    distance = .25 + SPEED * age / 60
    # The sources have finished a quarter turn by tick 10. Older world births
    # keep their original horizontal direction while local particles rotate.
    turned = tick >= 10 and (index == 0 or birth >= 10)
    x, y, z = MOVED[index] if turned else ORIGINS[index]
    if turned:
        return [x, y + distance, z], [0, SPEED, 0]
    return [x + distance, y, z], [SPEED, 0, 0]


def verify_mask(points, centers, half_width, channel):
    if not centers:
        assert not points, ('unexpected color mask', channel, points[:10])
        return
    assert points, ('missing color mask', channel)

    def distance(point, center):
        return max(abs(point[0] - center[0]), abs(point[1] - center[1]))

    for center in centers:
        assert min(distance(point, center) for point in points) <= 1, ('uncovered center', channel, center)
    assert max(min(distance(point, center) for center in centers) for point in points) <= half_width + 1, (
        'color outside sprite footprint', channel, centers)


class ToggleContract(ParticleContract):
    def transaction(self, revision, serial, operations):
        result = self.world_call('world.transact', request_id=uid(serial), base_revision=revision, ops=operations)
        assert result['committed'] and result['revision'] == revision + 1, result
        return result['revision']

    def check_dependencies(self, value):
        project = success(json.loads(self.cli('project', 'inspect', self.native(self.manifest))))
        for result in (self.world_call('world.dependencies'), project):
            if value:
                assert result[NEED] is True, result
            else:
                assert NEED not in result, result

    def refuse_older_runtime(self, feature, reason):
        version = success(json.loads(self.cli('version')))
        executable = 'bin/poima.exe' if version['target_os'] == 'Windows' else 'bin/poima'
        runtime, output = self.root/'descriptor-only runtime', self.root/'refused export'
        (runtime/'bin').mkdir(exist_ok=True, parents=True)
        features = dict(simulation=True, renderer=True, scene_particles=True, audio=False, managed=False, editor=False)
        if feature is not None:
            features[FEATURE] = feature
        descriptor = dict(format='poima.runtime', version=1, engine_version=version['version'],
                          target_os=version['target_os'], target_arch=version['target_arch'],
                          executable=executable, features=features)
        (runtime/'runtime.json').write_text(encode(descriptor), encoding='utf-8')
        argv = [str(self.args.binary.resolve()), 'project', 'build', self.native(self.manifest),
                '--output', self.native(output), '--runtime', self.native(runtime)]
        child = subprocess.run(argv, capture_output=True, text=True, encoding='utf-8', timeout=90)
        self.calls.append(dict(argv=argv, descriptor=descriptor, exit=child.returncode,
                               stdout=child.stdout, stderr=child.stderr))
        result = json.loads(child.stdout)
        assert child.returncode == 4 and result['status'] == 'error', result
        assert any(reason in item['message'] for item in result['diagnostics']), result
        assert not output.exists()

    def author(self):
        success(json.loads(self.cli('project', 'create', self.native(self.project), '--name', 'Moving spray switch')))
        schema = self.world_call('world.describe', view='component', name='ParticleEmitter')
        assert schema['components']['ParticleEmitter']['properties']['emission_toggle_action']['type'] == 'string'
        discovery = self.world_call('world.describe', view='section', name=FEATURE)['sections'][FEATURE]
        assert discovery == dict(available=True, component='ParticleEmitter.emission_toggle_action',
                                 observation='runtime.particles.inspect', runtime_feature=FEATURE,
                                 trigger='pressed', retains_rate_phase=True), discovery
        revision = self.world_call('world.inspect')['revision']
        self.check_dependencies(False)
        template = uid(150)
        revision = self.transaction(revision, 3200, [
            dict(op='template.set', id=template, name='Optional spray switch',
                 components=dict(Transform=transform([0, 0, 0]), ParticleEmitter=emitter(0))),
        ])
        self.check_dependencies(True)
        diagnostic = 'particle emission toggle requires a compatible simulation runtime'
        self.refuse_older_runtime(None, diagnostic)
        self.refuse_older_runtime(False, diagnostic)
        self.refuse_older_runtime(True, 'Expected an existing regular file without symlink')

        operations = [
            dict(op='template.remove', id=template),
            dict(op='component.remove', id=uid(1), type='MeshRenderer'),
            dict(op='component.remove', id=uid(5), type='Light'),
            component(uid(4), 'LightingEnvironment', dict(ambient=[0, 0, 0], exposure=1)),
            dict(op='entity.create', id=CAMERA, name='Held spray review camera'),
            component(CAMERA, 'Camera', CAPTURE_LENS),
            component(CAMERA, 'Transform', transform(CAMERA_POSITION)),
        ]
        for index, entity in enumerate(EMITTERS):
            operations.extend([
                dict(op='entity.create', id=entity, name=('Attached spray', 'Detached spray')[index]),
                component(entity, 'Transform', transform(ORIGINS[index])),
                component(entity, 'BoxCollider', dict(motion='kinematic', half_extents=[.08]*3,
                                                     mass=1, friction=.5, restitution=0)),
                component(entity, 'ParticleEmitter', emitter(index)),
            ])
        revision = self.transaction(revision, 3201, operations)
        self.check_dependencies(True)
        before = self.world.read_bytes()
        for serial, change in enumerate([
            dict(emission_toggle_action=True), dict(emission_toggle_action=''),
            dict(emission_toggle_action='Bad action'), dict(particles_per_second=0),
            dict(particles_per_second=0, rain=dict(nm_per_particle=30, max_particles_per_tick=1)),
        ], 3210):
            request = rpc('world.transact', request_id=uid(serial), base_revision=revision,
                          ops=[component(EMITTERS[0], 'ParticleEmitter', emitter(0) | change)])
            error(self.world_calls(request)[0], -32602)
        assert self.world.read_bytes() == before

        defaults = self.world_call('input.describe')['defaults']
        profile = self.world_call('input.transact', path='spray.poima-input.json', request_id=uid(3220),
                                  expected_revision=0, profile=dict(defaults, actions={ACTION: ['key.g']}))
        assert profile['revision'] == 1, profile
        edges = self.world_call('input.evaluate', path='spray.poima-input.json', events=[
            dict(control='key.g', down=True), dict(consume=True), dict(consume=True),
            dict(control='key.g', down=False), dict(consume=True),
        ])['frames']
        assert [frame['actions'] for frame in edges] == [
            [dict(name=ACTION, held=True, pressed=True, released=False)],
            [dict(name=ACTION, held=True, pressed=False, released=False)],
            [dict(name=ACTION, held=False, pressed=False, released=True)],
        ], edges
        return revision

    def verify(self, client, session, tick, enabled, births):
        state = self.observed(client, session, tick)
        assert state['counts'] == counters(2 * len(births), 2 * len(births)), state
        sources = {row['entity']: row for row in state['sources']}
        assert set(sources) == set(EMITTERS), sources
        for index, entity in enumerate(EMITTERS):
            source = sources[entity]
            assert source['emitting'] is enabled and source['draining'] is False, source
            assert source['counts'] == counters(len(births), len(births)), source
            near_vector(source['position_m'], (MOVED if tick >= 10 else ORIGINS)[index])
            rotation = TURN if tick >= 10 else IDENTITY
            sign = 1 if sum(a * b for a, b in zip(source['rotation'], rotation, strict=True)) >= 0 else -1
            near_vector([sign * value for value in source['rotation']], rotation)
            particles = [row for row in state['particles'] if row['emitter'] == source['id']]
            assert [tick - row['age_ticks'] for row in particles] == list(births), particles
            for row, birth in zip(particles, births, strict=True):
                position, velocity = expected_particle(index, birth, tick)
                near_vector(row['position_m'], position)
                near_vector(row['velocity_m_s'], velocity)
        return state

    def capture(self, client, session, label, tick, births):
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
        centers_by_color = []
        measurements = []
        # Both cohorts remain at z=-4, so each sprite projects to the same size.
        half_width = height * SIZE / (16 * math.tan(math.radians(CAPTURE_LENS['vertical_fov']) / 2))
        for index in range(len(EMITTERS)):
            centers = [expected_particle(index, birth, tick)[0] for birth in births]
            projected = [projection(camera, CAPTURE_LENS, center) for center in centers]
            points = [(x+.5, y+.5) for y, row in enumerate(image) for x, color in enumerate(row) if tagged(color, index)]
            masks.append(points)
            centers_by_color.append(projected)
            measurements.append(dict(channel=index, centers=projected, pixel_count=len(points)))
            verify_mask(points, projected, half_width, index)

        rejected = []
        if label == 'warm-resumed':
            controls = {
                'swapped colors': masks[1],
                'missing red': [],
                'shifted right 12 px': [(x + 12, y) for x, y in masks[0]],
                'shifted down 12 px': [(x, y + 12) for x, y in masks[0]],
            }
            for name, points in controls.items():
                try:
                    verify_mask(points, centers_by_color[0], half_width, 0)
                except AssertionError:
                    rejected.append(name)
                else:
                    raise AssertionError(f'Capture check accepted {name}')
        digest = file_hash(path)
        self.measurements.setdefault('captures', {})[path.name] = dict(
            sha256=digest, capture=result, measurements=measurements, rejected_masks=rejected)
        return digest

    def first_half(self, client, session, render):
        self.verify(client, session, 0, False, ())
        self.step(client, session, 0, 3300, inputs=inputs(ACTION))
        self.verify(client, session, 1, False, ())
        if render:
            self.capture(client, session, 'held', 1, ())
        self.step(client, session, 1, 3301, ticks=2, inputs=inputs(ACTION, pressed=True))
        self.verify(client, session, 3, True, (3,))
        self.step(client, session, 3, 3302)
        self.verify(client, session, 4, True, (3,))
        self.step(client, session, 4, 3303, inputs=inputs(ACTION, pressed=True))
        paused = self.verify(client, session, 5, False, (3,))
        if render:
            self.capture(client, session, 'paused', 5, (3,))
        return paused

    def second_half(self, client, session, render, label):
        moves = [dict(entity=entity, position=target, rotation=TURN, duration_ticks=5)
                 for entity, target in zip(EMITTERS, MOVED, strict=True)]
        self.step(client, session, 5, 3310, ticks=5, motions=moves, inputs=inputs(ACTION))
        moved = self.verify(client, session, 10, False, (3,))
        if render and label == 'warm':
            self.capture(client, session, 'moved-while-paused', 10, (3,))
        self.step(client, session, 10, 3312, inputs=inputs(ACTION, pressed=True))
        resumed = self.verify(client, session, 11, True, (3, 11))
        digest = None
        if render:
            digest = self.capture(client, session, label+'-resumed', 11, (3, 11))
        self.step(client, session, 11, 3313, ticks=2, inputs=inputs(ACTION))
        ended = self.verify(client, session, 13, True, (3, 11, 13))
        return [moved, resumed, ended], digest

    def continuation(self, revision, *, game=None):
        label = 'standalone' if game else 'authored'
        render = self.args.gpu is not None and game is None
        saves = self.root/(label+' saves')
        saves.mkdir()
        with self.owner(label+' warm', game=game, saves=saves) as (client, warm_owner):
            session = self.initialize(client, revision, uid(3400), saves, game)
            paused = self.first_half(client, session, render)
            checkpoint = self.save(client, saves, 'paused', session, 5, 3420)
            state = json.loads(checkpoint)['snapshot']['payload']['particles']['state']
            statuses = [row['status'] for row in state['emitters'] if row['id']]
            assert len(statuses) == 2 and all(row['emitting'] is False and row['rate_phase'] == 33
                                              for row in statuses), statuses
            expected, digest = self.second_half(client, session, render, 'warm')
            final = self.save(client, saves, 'terminal', session, 13, 3421)
        with self.owner(label+' cold', game=game, saves=saves) as (client, cold_owner):
            initial = self.initialize(client, revision, uid(3401), saves, game)
            restored = uid(3402)
            assert self.load(client, revision, initial, restored, 'paused', 5, 3422) == 0
            assert self.verify(client, restored, 5, False, (3,)) == dict(paused, session_id=restored)
            replayed, cold_digest = self.second_half(client, restored, render, 'cold')
            assert replayed == [dict(row, session_id=restored) for row in expected]
            assert cold_digest == digest
            assert self.save(client, saves, 'replayed', restored, 13, 3423) == final
        with self.owner(label+' resumed archive', game=game, saves=saves) as (client, active_owner):
            initial = self.initialize(client, revision, uid(3403), saves, game)
            restored = uid(3404)
            assert self.load(client, revision, initial, restored, 'terminal', 13, 3424) == 0
            assert self.verify(client, restored, 13, True, (3, 11, 13)) == dict(expected[-1], session_id=restored)
            assert self.save(client, saves, 'resumed-replayed', restored, 13, 3425) == final
        assert len({warm_owner['pid'], cold_owner['pid'], active_owner['pid']}) == 3
        self.measurements[label] = dict(exact_archive=True, checkpoint_tick=5, terminal_tick=13,
                                        pause_phase=33, resumed_frame_sha256=digest)

    def verify_game(self, game, executable, external, revision):
        def expect(label, path, value):
            return dict(expect=dict(method='runtime.particles.inspect', label=label, path=path, equals=value))

        sequence = [
            dict(step=dict(ticks=1, inputs=inputs(ACTION))),
            expect('Held without a press', '/counts/spawned', 0),
            dict(step=dict(ticks=2, inputs=inputs(ACTION, pressed=True))),
            expect('One birth from each source', '/counts/spawned', 2),
            dict(step=dict(ticks=1)),
            dict(step=dict(ticks=6, inputs=inputs(ACTION, pressed=True))),
            expect('Paused sources retained the earlier cohort', '/counts/spawned', 2),
            expect('Continuous rate disabled', '/sources/0/emitting', False),
            dict(step=dict(ticks=1, inputs=inputs(ACTION, pressed=True))),
            expect('Resume kept the partial rate phase', '/counts/spawned', 4),
        ]
        suite_path, report_path = external/'spray.verify.json', external/'spray.report.json'
        suite = dict(format='poima.game-verification', version=1, groups=[dict(name='Spray switch', sequence=sequence)])
        suite_path.write_text(encode(suite), encoding='utf-8')
        result = success(json.loads(self.cli('game', 'verify', self.native(game), '--suite', self.native(suite_path),
            '--report', self.native(report_path), '--completed-exit', 'true', '--expected-bundle-sha256', file_hash(game),
            '--expected-suite-sha256', file_hash(suite_path), executable=executable, cwd=external)))
        assert result == json.loads(report_path.read_bytes()) and result['passed'] and result['revision'] == revision, result
        assert result['groups'][0]['ticks'] == 11 and len(result['groups'][0]['checks']) == 5, result
        assert all(check['passed'] and check['observed'] and not check['actual_omitted']
                   for check in result['groups'][0]['checks']), result
        self.measurements['standalone_verification'] = result

    def run(self):
        revision = self.author()
        before = tree_hashes(self.project)
        self.continuation(revision)
        assert tree_hashes(self.project) == before
        if self.args.runtime_root:
            descriptor = self.args.runtime_root/'runtime.json'
            assert json.loads(descriptor.read_bytes())['features'][FEATURE] is True
            self.measurements['runtime_descriptor_sha256'] = file_hash(descriptor)
            self.export(revision)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--runtime-root', type=Path)
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--gpu', type=int)
    parser.add_argument('--gpu-lock', type=Path)
    args = parser.parse_args()
    if args.gpu is not None and not (args.output and args.gpu_lock):
        parser.error('--gpu requires an evidence output directory and shared GPU lock')
    if args.windows_interop and not args.output:
        parser.error('--windows-interop requires a Windows-visible output directory')
    args.runtime = True
    args.capture_output = None

    def execute(output):
        fixture = ToggleContract(args, output)
        report = dict(passed=False, binary_sha256=file_hash(args.binary), calls=fixture.calls,
                      measurements=fixture.measurements)
        try:
            fixture.run()
            report['passed'] = True
        except BaseException as exc:
            report['failure'] = repr(exc)
            raise
        finally:
            (output/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')

    with args.gpu_lock.open('a') if args.gpu is not None else nullcontext() as lock:
        if lock:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        if args.output:
            args.output.mkdir()
            execute(args.output.resolve())
        else:
            with tempfile.TemporaryDirectory() as directory:
                execute(Path(directory))
    print('Named spray toggle and exact cold continuation passed.')


if __name__ == '__main__':
    main()
