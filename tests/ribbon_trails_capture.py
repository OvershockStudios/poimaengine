#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Qualify a moving beacon's world-space ribbon through authored, restored and exported owners."""
import argparse
import json
import math
from pathlib import Path
import struct
import subprocess
import traceback

from scene_capture import pixels
from texture_fixture import png
from world_particles_contract import ParticleContract, component, transform
from world_terrain_contract import error, file_hash, rpc, success, uid


DRIVER, TRAIL, CAMERA, OCCLUDER, BACKDROP, LAMP, TEMPLATE, CARD = (uid(i) for i in range(101, 109))
LENS = dict(vertical_fov=90, near=1, far=8)
PATH = [(-1.6, 0, -2), (-1.22, 0, -2), (-.84, 0, -2), (-.46, .05, -2),
        (-.08, .17, -2), (.3, .36, -2), (.68, .55, -2), (.70, .56, -2),
        (-.57, -.46, -2), (-.65, -.75, -2), (.2, -.1, -1.3), (.35, -.08, -.8)]
DRAIN_ORIGIN, DRAIN_NEXT = (-.45, .2, -1.5), (-.85, .25, -1.5)
SPACING, BREAK, LIMIT, LIFETIME = .05, .9, 8, 12
SIZE = 256
BODY = dict(motion='kinematic', half_extents=[.03]*3, mass=1, friction=.5, restitution=0)


def positions(rows):
    return [tuple(row['position_m']) for row in rows]


def ribbon_probe(pixel, older_tick, newer_tick, tick):
    """Independent projected-geometry oracle for a segment with two cap edges."""
    older, newer = PATH[older_tick-1], PATH[newer_tick-1]
    x_delta, y_delta = newer[0]-older[0], newer[1]-older[1]
    length = math.hypot(x_delta, y_delta)
    lateral = (-y_delta/length, x_delta/length)
    ages = [tick-older_tick, tick-newer_tick]
    phases = [age/LIFETIME for age in ages]
    widths = [.35*(1-phase) for phase in phases]
    opacities = [.85*(1-phase) for phase in phases]
    pixel_center = [axis+.5 for axis in pixel]
    endpoints = [older, newer]
    alphas = (0, 128/255, 1, 128/255, 0)

    def f32(value):
        return struct.unpack('<f', struct.pack('<f', value))[0]

    def projected(use_packed):
        centers = [[f32(axis) for axis in point] if use_packed else list(point) for point in endpoints]
        sides = [[axis*width/2 for axis in lateral] for width in widths]
        phase_bits = [round(phase*32767) for phase in phases]
        opacity_bits = [round(opacity*65535) for opacity in opacities]
        if use_packed:
            sides = [[f32(axis) for axis in side] for side in sides]
        vertex_uv = [(0, phases[0]), (1, phases[0]), (0, phases[1]), (1, phases[1])]
        if use_packed:
            vertex_uv = [(u, phase_bits[i//2]/32767) for i, (u, _) in enumerate(vertex_uv)]
        vertices = []
        w = []
        for center, side in zip(centers, sides, strict=True):
            for direction in (-1, 1):
                x, y = [axis+direction*offset for axis, offset in zip(center[:2], side, strict=True)]
                w.append(-center[2])
                vertices.append((128+128*x/w[-1], 128-128*y/w[-1]))

        for triangle in ((0, 1, 3), (0, 3, 2)):
            (ax, ay), (bx, by), (cx, cy) = [vertices[index] for index in triangle]
            dx, dy = pixel_center[0]-ax, pixel_center[1]-ay
            area = (bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
            b = (dx*(cy-ay)-dy*(cx-ax))/area
            c = ((bx-ax)*dy-(by-ay)*dx)/area
            barycentric = [1-b-c, b, c]
            if min(barycentric) < 0:
                continue
            weight_over_w = [weight/w[index] for index, weight in zip(triangle, barycentric, strict=True)]
            reciprocal_w = sum(weight_over_w)
            depth = 1/reciprocal_w
            assert LENS['near'] < depth < LENS['far'], (pixel, tick, depth)
            weights = [value/reciprocal_w for value in weight_over_w]
            u, v = [sum(weight*vertex_uv[index][axis] for index, weight in zip(triangle, weights, strict=True))
                    for axis in range(2)]
            values = [value/65535 for value in opacity_bits] if use_packed else opacities
            opacity = sum(weight*values[index//2] for index, weight in zip(triangle, weights, strict=True))
            coordinate = u*len(alphas)-.5
            low = math.floor(coordinate)
            fraction = coordinate-low
            first, second = [alphas[min(max(index, 0), len(alphas)-1)] for index in (low, low+1)]
            alpha = opacity*((1-fraction)*first + fraction*second)
            hdr = [channel*alpha+.018*(1-alpha) for channel in (.08, .9, 1)]
            return dict(centers=centers, sides=sides, vertices=vertices, vertex_uv=vertex_uv, w=w,
                        opacity_bits=opacity_bits, phase_bits=phase_bits, selected_triangle=triangle,
                        barycentric=barycentric, perspective_weights=weights, depth=depth, uv=[u, v],
                        texel_coordinate=coordinate, alpha=alpha, hdr=hdr)
        raise AssertionError((pixel, tick, vertices))

    return dict(pixel_center=pixel_center, older_tick=older_tick, newer_tick=newer_tick,
                capture_tick=tick, ages=ages, widths=widths, opacities=opacities, texture_alpha=alphas,
                unquantized=projected(False), packed=projected(True))


class RibbonContract(ParticleContract):
    def author(self):
        success(json.loads(self.cli('project', 'create', self.native(self.project), '--name', 'Signal Beacon')))
        texture = self.project/'beacon-profile.png'
        texture.write_bytes(png(5, 1, [channel for alpha in (0, 128, 255, 128, 0)
                                       for channel in (255, 255, 255, alpha)]))
        image = self.world_call('asset.image.import', source=texture.name, color_space='srgb')
        effect = dict(spawn_space='world', simulation_space='world', lifetime_ticks=LIFETIME, size_m=.35,
                      linear_rgb=[.08, .9, 1],
                      ribbon=dict(sample_limit=LIMIT, min_spacing_m=SPACING, break_distance_m=BREAK),
                      sprite=dict(texture=image['asset'], opacity=.85, depth_fade_m=.1,
                                  size_over_life=[[0, 1], [1, 0]], opacity_over_life=[[0, 1], [1, 0]]))
        texture.unlink()
        schema = self.world_call('world.describe', view='component', name='ParticleEmitter')
        focused = self.world_call('world.describe.select', components=['ParticleEmitter'],
                                  sections=['particle_ribbons'], methods=['runtime.particles.inspect'])
        assert focused['components'] == schema['components']
        assert schema['components']['ParticleEmitter']['properties']['ribbon']['properties']['sample_limit']['maximum'] == 64
        ribbon = focused['sections']['particle_ribbons']
        assert ribbon['available'] and ribbon['runtime_feature'] == 'scene_particle_ribbons'
        assert (ribbon['sample_rate_hz'], ribbon['max_sources'], ribbon['max_segments']) == (60, 16, 1008)
        assert 'ribbon samples' in focused['methods']['runtime.particles.inspect']['description']
        ops = [dict(op='component.remove', id=uid(1), type='MeshRenderer'),
               dict(op='component.remove', id=uid(5), type='Light'),
               component(uid(4), 'LightingEnvironment', dict(ambient=[0]*3, exposure=1))]
        for identity, name, pose, parent in (
                (CAMERA, 'Beacon observation camera', [0, 0, 0], None),
                (DRIVER, 'Beacon carriage', PATH[0], None),
                (TRAIL, 'Beacon trail origin', [0, 0, 0], DRIVER),
                (LAMP, 'Beacon lamp', [0, 0, 0], DRIVER),
                (OCCLUDER, 'Support in front of trail', [-.65, .02, -1.7], None),
                (BACKDROP, 'Dark observation wall', [0, 0, -3], None)):
            op = dict(op='entity.create', id=identity, name=name)
            if parent:
                op['parent'] = parent
            ops += [op, component(identity, 'Transform', transform(pose))]
        omitted = dict(effect, particles_per_second=60)
        omitted.pop('ribbon')
        ops += [component(CAMERA, 'Camera', LENS), component(DRIVER, 'BoxCollider', BODY),
                component(TRAIL, 'ParticleEmitter', omitted)]
        for identity, center, scale, rgb in (
                (OCCLUDER, [-.65, .02, -1.7], [.14, .50, .15], [.055]*3),
                (BACKDROP, [0, 0, -3], [8, 8, .1], [.018]*3),
                (LAMP, [0, 0, 0], [.11, .11, .11], [.32, 1, 1])):
            ops += [component(identity, 'Transform', transform(center) | dict(scale=scale)),
                    component(identity, 'MeshRenderer', dict(primitive='box', albedo=[0]*3, visible=True,
                                                             cast_shadows=False, receive_shadows=False)),
                    component(identity, 'PbrMaterial', dict(base_color=[0]*3, emissive=rgb, metallic=0,
                                                            roughness=1, double_sided=True))]
        start = self.world_call('world.inspect')['revision']
        revision = self.world_call('world.transact', request_id=uid(4020), base_revision=start, ops=ops)['revision']
        self.omission(revision)
        ribbon_ops = [component(TRAIL, 'ParticleEmitter', effect),
                      dict(op='template.set', id=TEMPLATE, name='Detachable ribbon marker',
                           components=dict(Transform=transform(DRAIN_ORIGIN), ParticleEmitter=effect))]
        if self.args.mixed:
            # Same full texture, a fixed center away from the ribbon, and a
            # distinct red color for an independent fragment witness.
            card = dict(omitted, size_m=.4, linear_rgb=[1, .08, .08])
            ribbon_ops.extend([dict(op='entity.create', id=CARD, name='Red beacon status sprite'),
                               component(CARD, 'Transform', transform([1.35, -.7, -2])),
                               component(CARD, 'ParticleEmitter', card)])
        revision = self.world_call('world.transact', request_id=uid(4021), base_revision=revision, ops=ribbon_ops)['revision']
        valid = self.world.read_bytes()
        for i, bad in enumerate((
                effect | dict(sprite=None), effect | dict(spawn_space='local'),
                effect | dict(particles_per_second=60), effect | dict(lifetime_ticks=1),
                effect | dict(ribbon=effect['ribbon'] | dict(sample_limit=65)),
                effect | dict(ribbon=effect['ribbon'] | dict(break_distance_m=SPACING)))):
            reply, = self.world_calls(rpc('world.transact', request_id=uid(4030+i), base_revision=revision,
                                         ops=[component(TRAIL, 'ParticleEmitter', bad)]))
            error(reply, -32602)
        assert self.world.read_bytes() == valid
        assert self.world_call('world.dependencies')['needs_particle_ribbons'] is True
        self.measurements['authored'] = dict(revision=revision, effect=effect, image=image, requests=ops+ribbon_ops)
        return revision

    def omission(self, revision):
        assert 'needs_particle_ribbons' not in self.world_call('world.dependencies')
        current_binary = self.args.binary
        candidates = [('omitted-current', current_binary)]
        if self.args.legacy_binary:
            candidates.append(('omitted-legacy', self.args.legacy_binary))
        reference = None
        for index, (label, binary) in enumerate(candidates):
            saves = self.root/(label+' saves')
            saves.mkdir()
            self.args.binary = binary
            try:
                with self.owner(label, saves=saves) as (client, _):
                    session = self.initialize(client, revision, uid(4040+index), saves, False)
                    for tick, point in enumerate(PATH[:7]):
                        self.move(client, session, tick, point, 4050+tick)
                    observed = self.observed(client, session, 7)
                    assert len(observed['particles']) == 7 and 'ribbon' not in observed['sources'][0]
                    archive = self.save(client, saves, 'omitted', session, 7, 4042)
                    capture = self.capture_ribbon(client, session, 7, label, 7) if self.args.capture else None
                    comparison = (dict(observed, session_id=None), archive, capture.read_bytes() if capture else None)
                    if reference:
                        assert comparison == reference
                    reference = comparison
            finally:
                self.args.binary = current_binary

    def export_refusals(self):
        build = success(json.loads(self.cli('version')))
        target = build['target_os']
        descriptor = dict(format='poima.runtime', version=1, engine_version=build['version'],
                          target_os=target, target_arch=build['target_arch'],
                          executable='bin/poima.exe' if target == 'Windows' else 'bin/poima')
        runtime = self.root/'Inapplicable runtime descriptors'
        runtime.mkdir()
        output = self.root/'Refused bundle'
        for features, reason in (
                (dict(scene_particle_ribbons=True), 'requires scene particle sprites, simulation and Vulkan rendering'),
                (dict(scene_particle_sprites=True), 'particle ribbons require a compatible Vulkan runtime')):
            flags = dict(simulation=True, renderer=True, audio=False, managed=False, editor=False, scene_particles=True)
            (runtime/'runtime.json').write_text(json.dumps(dict(descriptor, features=flags | features)), encoding='utf-8')
            argv = [str(self.args.binary.resolve()), 'project', 'build', self.native(self.manifest),
                    '--output', self.native(output), '--runtime', self.native(runtime)]
            completed = subprocess.run(argv, cwd=self.root, capture_output=True, text=True, encoding='utf-8', timeout=90)
            self.calls.append(dict(argv=argv, runtime=dict(descriptor, features=flags | features),
                                   exit=completed.returncode, stdout=completed.stdout, stderr=completed.stderr))
            response = json.loads(completed.stdout)
            assert completed.returncode and response['status'] == 'error' and any(
                reason in diagnostic['message'] for diagnostic in response['diagnostics']), response
            assert not output.exists()

    def move(self, client, session, tick, target, request, structure=0):
        self.step(client, session, tick, request, expected_structure_revision=structure,
                  motions=[dict(entity=DRIVER, position=target, rotation=[0, 0, 0, 1], duration_ticks=1)])

    def trail(self, client, session, tick, entity=TRAIL):
        state = self.observed(client, session, tick)
        if self.args.mixed:
            billboard = next(row for row in state['sources'] if row['entity'] == CARD)
            assert 'ribbon' not in billboard and state['counts']['spawned'] == tick
            assert len(state['particles']) == min(tick, LIFETIME)
            assert all(row['emitter'] == billboard['id'] for row in state['particles'])
        else:
            assert not state['particles'] and not state['counts']['spawned'], state
        source = next(row for row in state['sources'] if row['entity'] == entity)
        return source['ribbon']['samples']

    def save_ribbon(self, client, saves, session, tick, slot, structure=0, request=4090):
        receipt = client.call('save.write', dict(request_id=uid(request), configuration_generation=1, slot=slot,
            expected_generation=0, session_id=session, expected_tick=tick, expected_gameplay_revision=0,
            expected_structure_revision=structure))
        file, = (saves/f'slot-{slot}').glob('p-*.bin')
        raw = file.read_bytes()
        state = json.loads(raw)['snapshot']['payload']['particles']
        assert state['version'] == 3 and state['state']['status']['tick'] == tick
        assert file_hash(file) == receipt['sha256']
        self.measurements.setdefault('archives', {})[str(saves / slot)] = dict(receipt=receipt, archive=raw.decode())
        return raw

    def capture_ribbon(self, client, session, tick, label, expected_segments):
        out = self.root/f'{label}.bmp'
        witness = ([((38, 128), 1, 2)] if label.endswith('-sweep') else
                   [((158, 139), 11, 12)] if label.endswith('-clipped') else [])
        probes = [dict(x=x, y=y) for (x, y), _, _ in witness]
        result = client.call('runtime.capture', dict(session_id=session, tick=tick, structure_revision=0, camera=CAMERA,
            path=self.native(out), width=SIZE, height=SIZE, samples=1, gpu=self.args.gpu,
            frames_in_flight=2, lighting_path=self.args.lighting_path, reconstruction='none', capture_frames=2,
            scene_product_probes=probes))
        assert result['hardware'] and result['capture_written'] and result['frames_presented'] and not result['nvrhi_errors'], result
        draws = result['render_diagnostics']['last_draws']
        assert draws['sprite_instances'] == expected_segments, draws
        self.measurements.setdefault('captures', {})[label] = dict(report=result, sha256=file_hash(out), image=str(out))
        if probes:
            records = []
            sampled = result['render_diagnostics']['scene_products']['probes']
            for (pixel, low_tick, high_tick), probe in zip(witness, sampled, strict=True):
                predicted = ribbon_probe(pixel, low_tick, high_tick, tick)
                expected = predicted['packed']['hdr']
                records.append(dict(probe=probe, predicted=predicted))
                assert max(abs(a-b) for a,b in zip(probe['raw_hdr'], expected, strict=True)) < .006, (probe, expected)
            self.measurements['captures'][label]['hdr_oracle'] = records
        return out

    def branch(self, client, session, start, stop):
        result = {}
        for i in range(start, stop):
            self.move(client, session, i, PATH[i], 4100+i)
            result[i+1] = self.trail(client, session, i+1)
        return result

    def lifecycle(self, client, session):
        spawn = client.call('runtime.structure.transact', dict(session_id=session, request_id=uid(4150),
            expected_tick=12, expected_structure_revision=0, spawns=[dict(template_id=TEMPLATE)]))
        entity, = spawn['spawned']
        self.move(client, session, 12, DRAIN_ORIGIN, 4151, structure=1)
        first = self.trail(client, session, 13, entity)
        assert len(first) == 1 and first[0]['tick'] == 13
        client.call('runtime.attachment.apply', dict(session_id=session, request_id=uid(4152),
            expected_tick=13, expected_structure_revision=1, commands=[dict(entity=entity, mode='snap',
                anchor=DRIVER, offset=transform([0, 0, 0]))]))
        assert self.trail(client, session, 13, entity) == first
        self.move(client, session, 13, DRAIN_NEXT, 4153, structure=2)
        second = self.trail(client, session, 14, entity)
        assert second[:-1] == first and second[-1]['tick'] == 14 and not second[-1]['starts_strip']
        reset = client.call('runtime.attachment.apply', dict(session_id=session, request_id=uid(4154),
            expected_tick=14, expected_structure_revision=2, commands=[dict(entity=entity, mode='reset')]))
        assert reset['structure_revision'] == 3 and self.trail(client, session, 14, entity) == second
        vanished = client.call('runtime.structure.transact', dict(session_id=session, request_id=uid(4156),
            expected_tick=14, expected_structure_revision=3, despawns=[entity]))
        assert vanished['despawned'] == [entity]
        detached = next(row for row in self.observed(client, session, 14)['sources'] if row['entity'] == entity)
        assert detached['draining'] and not detached['emitting'] and detached['ribbon']['samples'] == second
        return entity

    def drained(self, client, session, entity):
        self.step(client, session, 14, 4155, ticks=LIFETIME, expected_structure_revision=4)
        assert all(row['entity'] != entity for row in self.observed(client, session, 14+LIFETIME)['sources'])

    def exercise(self, revision, game=None):
        name = 'exported' if game else 'authored'
        saves = self.root/(name+' saves')
        saves.mkdir()
        with self.owner(name+' original', game=game, saves=saves) as (client, _):
            session = self.initialize(client, revision, uid(4060), saves, bool(game))
            assert self.trail(client, session, 0) == []
            closed = self.capture_ribbon(client, session, 0, name+'-closed', 0) if self.args.capture else None
            early = self.branch(client, session, 0, 7)
            checkpoint = self.save_ribbon(client, saves, session, 7, 'checkpoint')
            tail = self.branch(client, session, 7, 12)
            assert tail[8] == early[7]  # Travel below the minimum spacing.
            assert tail[9][-1]['starts_strip'] and not tail[10][-1]['starts_strip']
            assert tail[11][-1]['starts_strip'] and not tail[12][-1]['starts_strip']
            assert [row['tick'] for row in tail[12]] == [4, 5, 6, 7, 9, 10, 11, 12] and tail[12][0]['starts_strip']
            for sample, expected in zip(positions(early[7]), PATH[:7], strict=True):
                assert max(abs(a-b) for a,b in zip(sample, expected)) < 2e-5, (sample, expected)
            end = self.save_ribbon(client, saves, session, 12, 'end', request=4091)
            assert checkpoint != end
            card_count = LIFETIME if self.args.mixed else 0
            clipped = self.capture_ribbon(client, session, 12, name+'-clipped', 5+card_count) if self.args.capture else None
            if clipped:
                image, base = pixels(clipped), pixels(closed)
                # One segment crosses the near plane. Its in-front middle
                # remains visible; the part in front of the near plane clips.
                assert image[139][158][1] > base[139][158][1] + 20
                assert image[139][174] == base[139][174]
                # This pixel lies between strips, where a teleport bridge would cross.
                assert image[125][132] == base[125][132]
            if not game:
                entity = self.lifecycle(client, session)
                self.save_ribbon(client, saves, session, 14, 'draining', structure=4, request=4092)
                self.drained(client, session, entity)
        with self.owner(name+' cold restore', game=game, saves=saves) as (client, _):
            active = self.initialize(client, revision, uid(4061), saves, bool(game))
            restored = uid(4062)
            assert self.load(client, revision, active, restored, 'checkpoint', 7, 4094) == 0
            assert self.trail(client, restored, 7) == early[7]
            if self.args.capture:
                image = self.capture_ribbon(client, restored, 7, name+'-sweep', 13 if self.args.mixed else 6)
                bmp, base = pixels(image), pixels(closed)
                # World-space trail center, foreground support, and open air beyond the sweep.
                assert bmp[128][52][1] > base[128][52][1] + 20
                assert bmp[128][79] == base[128][79]
                assert bmp[160][116] == base[160][116]
                if self.args.mixed:
                    red, green, blue = bmp[172][214]
                    assert red > max(green, blue)+40 and red > base[172][214][0]+40, bmp[172][214]
            assert self.branch(client, restored, 7, 12) == tail
            assert self.save_ribbon(client, saves, restored, 12, 'replayed', request=4095) == end
            if clipped:
                second = self.capture_ribbon(client, restored, 12, name+'-clipped-restored', 5+card_count)
                assert second.read_bytes() == clipped.read_bytes()
        if not game:
            with self.owner(name+' cold drain', saves=saves) as (client, _):
                active = self.initialize(client, revision, uid(4063), saves, False)
                cold = uid(4064)
                assert self.load(client, revision, active, cold, 'draining', 14, 4096) == 4
                self.drained(client, cold, entity)
        self.measurements[name+'_samples'] = early | tail

    def run(self):
        revision = self.author()
        self.export_refusals()
        self.exercise(revision)
        if self.args.runtime_root:
            bundle, relocated = self.root/'Bundle', self.root/'Relocated Beacon'
            success(json.loads(self.cli('project', 'build', self.native(self.manifest), '--output', self.native(bundle),
                                       '--runtime', self.native(self.args.runtime_root))))
            bundle.rename(relocated)
            self.project.rename(self.root/'Unavailable Source')
            game = relocated/'game.json'
            assert success(json.loads(self.cli('game', 'inspect', self.native(game))))['needs_particle_ribbons']
            self.exercise(revision, game=game)
            assert self.measurements['authored_samples'] == self.measurements['exported_samples']
            if self.args.capture:
                captures = self.measurements['captures']
                for label in ('closed', 'clipped', 'sweep'):
                    assert captures['authored-'+label]['sha256'] == captures['exported-'+label]['sha256']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('output', type=Path, help='New directory for captures, archives and wire evidence.')
    parser.add_argument('--runtime-root', type=Path)
    parser.add_argument('--legacy-binary', type=Path, help='Compare omitted ribbon against a prior native binary.')
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--capture', action='store_true')
    parser.add_argument('--mixed', action='store_true', help='Render a regular sprite and the ribbon together.')
    parser.add_argument('--gpu', type=int, default=0)
    parser.add_argument('--lighting-path', choices=['forward', 'deferred'], default='forward')
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    test = RibbonContract(args, args.output)
    report = dict(passed=False, calls=test.calls, measurements=test.measurements)
    try:
        test.run()
        report['passed'] = True
    except BaseException:
        report['failure'] = traceback.format_exc()
        raise
    finally:
        (args.output/'evidence.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print('Beacon ribbon authoring, history and cold continuation passed.')


if __name__ == '__main__':
    main()
