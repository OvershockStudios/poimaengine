#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Render the moving-spray birth velocity fixture from a held camera."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace
from particle_birth_velocity import BASE_VELOCITY, FACTORS, SOURCE, InheritanceContract
from world_particles_contract import component, fixed, transform
from world_terrain_contract import uid
from scene_capture import pixels
WIDTH, HEIGHT = 960, 540
CAMERA_Y, CAMERA_Z, FOV = 5.35, 8, 50
SIZE_M = .1
PIXELS_PER_M = HEIGHT / (2 * math.tan(math.radians(FOV) / 2) * CAMERA_Z)
CENTROID_TOLERANCE_PX = 5
CENTER_TOLERANCE_PX = 1
FOOTPRINT_TOLERANCE_PX = SIZE_M * PIXELS_PER_M / 2 + 1


def project(position):
    x, y, z = position
    assert z == 0, position
    return WIDTH / 2 + PIXELS_PER_M * x, HEIGHT / 2 - PIXELS_PER_M * (y - CAMERA_Y)


def verify_mask(points, centers, tick, factor):
    assert points, (tick, factor, 'missing color mask')
    measured = tuple(sum(point[axis] for point in points) / len(points) for axis in range(2))
    projected = tuple(sum(center[axis] for center in centers) / len(centers) for axis in range(2))
    centroid_error = math.dist(measured, projected)
    assert centroid_error <= CENTROID_TOLERANCE_PX, (tick, factor, 'color centroid', measured, projected)
    center_error = max(min(max(abs(x - cx), abs(y - cy)) for x, y in points) for cx, cy in centers)
    assert center_error <= CENTER_TOLERANCE_PX, (tick, factor, 'uncovered particle center', center_error)
    footprint_error = max(min(max(abs(x - cx), abs(y - cy)) for cx, cy in centers) for x, y in points)
    assert footprint_error <= FOOTPRINT_TOLERANCE_PX, (tick, factor, 'mask outside sprite footprint', footprint_error)
    return dict(pixel_count=len(points), pixel_centroid_x=measured[0], pixel_centroid_y=measured[1],
                centroid_error_px=centroid_error, center_error_px=center_error,
                footprint_error_px=footprint_error)


def verify_frame(image, records, tick):
    assert len(image) == HEIGHT and all(len(row) == WIDTH for row in image), tick
    for channel, record in enumerate(records):
        # BMP rows start at the top. Projection coordinates refer to pixel centers.
        points = [(x + .5, y + .5) for y, row in enumerate(image) for x, rgb in enumerate(row)
                  if rgb[channel] > 70 and all(rgb[channel] > rgb[j] * 1.7 for j in range(3) if j != channel)]
        centers = [project(position) for position in record['analytic_positions']]
        record.update(verify_mask(points, centers, tick, record['factor']))


def verify_particles(state, offsets, tick):
    records = []
    for source, offset, factor in zip(SOURCE[1:], offsets, FACTORS[1:], strict=True):
        source_row = next(row for row in state['sources'] if row['entity'] == source)
        particles = [row for row in state['particles'] if row['emitter'] == source_row['id']]
        assert sorted(p['age_ticks'] for p in particles) == list(range(tick)), (tick, source, particles)
        expected = []
        for particle in particles:
            age = particle['age_ticks']
            birth = tick - age
            birth_x = (birth if birth <= 10 else 20 - birth) * .1
            velocity = 6 if birth <= 10 else -6
            position = [offset + birth_x + factor * velocity * age / 60, 5 + 2 * age / 60, 0]
            assert max(abs(a - b) for a, b in zip(position, particle['position_m'], strict=True)) < .0001, (
                tick, birth, position, particle)
            expected_velocity = [factor * velocity, 2, 0]
            assert max(abs(a - b) for a, b in zip(expected_velocity, particle['velocity_m_s'], strict=True)) < .0001, (
                tick, birth, expected_velocity, particle)
            expected.append(position)
        projected = [project(position) for position in expected]
        records.append(dict(factor=factor, particle_count=len(particles), analytic_positions=expected,
                            analytic_centroid_x=sum(x for x, _ in projected) / len(projected),
                            analytic_centroid_y=sum(y for _, y in projected) / len(projected)))
    return records


class CaptureContract(InheritanceContract):
    def observed(self, client, session, tick, **params):
        params.setdefault('limit', 64)
        return super().observed(client, session, tick, **params)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--gpu', type=int, default=0)
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir()
    binary = args.binary.resolve()
    args = SimpleNamespace(binary=binary, windows_interop=args.windows_interop, runtime=False, gpu=args.gpu)
    fixture = CaptureContract(args, root)
    report = dict(binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
                  scope='held-camera authored fixture', passed=False, captures=[])
    camera = uid(9010)
    try:
        revision = fixture.author()
        base = dict(spawn_space='local', simulation_space='world', particles_per_second=60,
                    lifetime_ticks=20, live_limit=20, size_m=SIZE_M, velocity_m_s=fixed(BASE_VELOCITY))
        offsets = [-2, 0, 2]
        colors = [[1, .005, .005], [.005, 1, .005], [.005, .005, 1]]
        operations = [
            dict(op='component.remove', id=SOURCE[0], type='ParticleEmitter'),
            dict(op='entity.create', id=camera, name='Held review camera'),
            component(camera, 'Transform', transform([0, CAMERA_Y, CAMERA_Z])),
            component(camera, 'Camera', dict(vertical_fov=FOV, near=.1, far=100)),
            dict(op='component.remove', id=uid(1), type='MeshRenderer'),
            dict(op='component.remove', id=uid(5), type='Light'),
            component(uid(4), 'LightingEnvironment', dict(ambient=[0, 0, 0], exposure=1)),
        ]
        for source, offset, color, factor in zip(SOURCE[1:], offsets, colors, FACTORS[1:], strict=True):
            operations.extend([
                component(source, 'Transform', transform([offset, 0, 0])),
                component(source, 'ParticleEmitter', dict(base, inherit_velocity=factor, linear_rgb=color)),
            ])
        revision = fixture.world_call('world.transact', request_id=uid(9000),
                                      base_revision=revision, ops=operations)['revision']
        with fixture.owner('visual authoring') as (client, _):
            session = uid(9001)
            client.call('runtime.start', dict(session_id=session, revision=revision))
            for previous_tick in range(20):
                tick = previous_tick + 1
                x = (tick if tick <= 10 else 20 - tick) * .1
                state = fixture.motion(client, session, previous_tick, 9100 + previous_tick, x)
                if tick not in (8, 10, 12, 18, 20):
                    continue
                records = verify_particles(state, offsets, tick)
                image = root / f'tick-{tick:03d}.bmp'
                capture = client.call('runtime.capture', dict(
                    session_id=session, tick=tick, structure_revision=0, camera=camera,
                    width=WIDTH, height=HEIGHT, samples=1, gpu=args.gpu, path=fixture.native(image)))
                assert capture['capture_written'] and capture['hardware'] and capture['nvrhi_errors'] == 0, capture
                assert capture['camera_world'] == [
                    1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, CAMERA_Y, CAMERA_Z, 1,
                ], capture
                report['captures'].append(dict(tick=tick, image=image.name,
                                               sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
                                               records=records, capture=capture))
                verify_frame(pixels(image), records, tick)
            client.call('runtime.stop', dict(session_id=session))
        report['passed'] = True
    except BaseException as exc:
        report['failure'] = repr(exc)
        raise
    finally:
        report['calls'] = fixture.calls
        (root / 'report.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == "__main__":
    main()
