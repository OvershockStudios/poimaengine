#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check indexed rigid uploads through a retained Vulkan capture renderer."""

import argparse
import json
from pathlib import Path
import struct
import tempfile
import traceback
import uuid

from gltf_fixture import glb
from rigid_mesh_lod_capture import Fixture, WorldClient, component, digest, transform, uid
from scene_capture import pixels
from solar_lighting_contract import VALIDATION_FAILURES, VALIDATION_LAYER
from texture_fixture import png, quad


CAMERA = uid(1)
WIDTH, HEIGHT = 320, 180
COUNTERS = ('batches', 'meshes', 'textures', 'payload_bytes')
COUNTER_PREFIX = 'renderer.asset_upload_'
DRAW_FIELDS = ('objects', 'camera_draws', 'camera_culled', 'camera_triangles',
               'shadow_draws', 'shadow_culled', 'shadow_triangles', 'shadow_views')
CARDS = (
    ('Near card', (0, 1.25, 1), (255, 30, 10, 255), False, False),
    ('Far card', (0, .4, 11), (15, 30, 255, 255), False, False),
    ('Opaque caster', (5, 0, 4), (40, 255, 15, 255), True, False),
    ('Masked caster', (5, 1.2, 4), (255, 230, 15, 255), True, True),
)


class ResidencyFixture(Fixture):
    def entity(self, number, name, **components):
        entity = uid(number)
        return [dict(op='entity.create', id=entity, name=name),
                *(component(entity, kind, value) for kind, value in components.items())]

    def author(self, client):
        operations = [
            *self.entity(1, 'Turntable camera', Transform=transform((0, 0, 6)),
                         Camera=dict(vertical_fov=60, near=.1, far=100)),
            *self.entity(2, 'Shadow light', Transform=transform((7.5, 0, 6)),
                         Light=dict(kind='point', color=[1, 1, 1], intensity=314, enabled=True,
                                    shadow=dict(enabled=True, distance=30, bias=.0001))),
            *self.entity(3, 'Ambient light', LightingEnvironment=dict(ambient=[.06]*3,
                                                                    exposure=1, shadow_resolution=512)),
            *self.entity(4, 'Non-casting receiver',
                         Transform=transform((0, 0, -.1)) | dict(scale=[10, 6, .2]),
                         MeshRenderer=dict(primitive='box', albedo=[.6, .2, .05],
                                           visible=True, cast_shadows=False)),
        ]
        self.caster_controls = []
        for index, (name, position, color, cast, masked) in enumerate(CARDS):
            image = png(4, 4, [channel for pixel in range(16) for channel in
                               (*color[:3], 0 if masked and pixel % 4 < 2 else color[3])])
            material = dict(doubleSided=True, pbrMetallicRoughness=dict(
                baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=.8))
            if not cast:
                material.update(emissiveTexture=dict(index=0), emissiveFactor=[.4]*3)
            if masked:
                material.update(alphaMode='MASK', alphaCutoff=.5)
            doc, blob = quad([image], material)
            # Distinct vertex payloads as well as distinct images.
            offset = index * .01
            adjusted = bytearray(blob)
            for vertex in range(4):
                x, = struct.unpack_from('<f', adjusted, vertex * 32)
                struct.pack_into('<f', adjusted, vertex * 32, x + offset)
            doc['accessors'][0]['min'][0] += offset
            doc['accessors'][0]['max'][0] += offset
            source = self.project / (name + '.glb')
            source.write_bytes(glb(doc, adjusted))
            asset = self.call(client, 'asset.import', source=self.native(source))['asset']
            mesh = dict(asset=asset, primitive=0, visible=True, cast_shadows=cast)
            rotation = [0, 1, 0, 0] if index == 1 else [0, 0, 0, 1]
            operations += self.entity(index + 10, name, StaticMesh=mesh,
                                      Transform=transform(position) | dict(
                                          rotation=rotation, scale=[.62, .62, .62]))
            if cast:
                self.caster_controls.append(component(uid(index + 10), 'StaticMesh',
                                                      dict(mesh, cast_shadows=False)))
        self.revision = self.transaction(client, 0, operations)['revision']

    def upload_counters(self, client, capture):
        status = self.call(client, 'profiler.stop', capture_id=capture)
        assert status['state'] == 'stopped' and status['dropped'] == status['open'] == 0, status
        result = dict.fromkeys(COUNTERS, 0)
        offset = 0
        while offset is not None:
            page = self.call(client, 'profiler.events', capture_id=capture, offset=offset, limit=1024)
            for event in page['events']:
                if event['name'].startswith(COUNTER_PREFIX):
                    key = event['name'].removeprefix(COUNTER_PREFIX)
                    assert key in result and event['kind'] == 'counter', event
                    result[key] += event['value']
            offset = page['next_offset']
        return result

    def capture(self, client, label, **parameters):
        path = self.root / f'{label}.bmp'
        result = self.call(client, 'runtime.capture', session_id=self.session, tick=self.tick,
                           camera=CAMERA, path=self.native(path), width=WIDTH, height=HEIGHT,
                           gpu=self.args.gpu, lighting_path=self.args.lighting_path, samples=1,
                           capture_frames=1, reconstruction='none', **parameters)
        diagnostics = result['render_diagnostics']
        assert result['hardware'] and result['capture_written'] and result['nvrhi_errors'] == 0, result
        assert result['frames_presented'] == 1 and diagnostics['completed_submissions'] >= 1, result
        assert result['width'] == WIDTH and result['height'] == HEIGHT and result['tick'] == self.tick, result
        row = dict(sha256=digest(path), camera_world=result['camera_world'],
                   draws={key: diagnostics['last_draws'][key] for key in DRAW_FIELDS},
                   visibility=diagnostics.get('gpu_visibility'),
                   renderer_id=diagnostics['frame_execution']['renderer_id'],
                   submission=diagnostics['frame_execution']['last_completed_submission_id'])
        self.evidence['captures'][label] = row
        return result, row

    def start(self, client):
        self.session, self.tick = uuid.uuid4().hex, 0
        receipt = self.call(client, 'runtime.start', session_id=self.session, revision=self.revision)
        assert receipt['started'] and receipt['tick'] == 0, receipt

    def step_camera(self, client, rotation):
        result = self.call(client, 'runtime.step', session_id=self.session, request_id=uuid.uuid4().hex,
                           expected_tick=self.tick, ticks=1, camera_poses=[
                               dict(entity=CAMERA, world=dict(position=[0, 0, 0], rotation=rotation))])
        self.tick += 1
        assert result['tick'] == self.tick, result

    def sequence(self, client, mode):
        self.start(client)
        previous_capture = self.call(client, 'profiler.status')['capture_id']
        previous = None
        for label, rotation in (('cold', None), ('turn', [0, 1, 0, 0]), ('return', [0, 0, 0, 1])):
            if rotation:
                self.step_camera(client, rotation)
            profile = uuid.uuid4().hex
            status = self.call(client, 'profiler.start', capture_id=profile,
                               expected_capture_id=previous_capture, capacity=4096)
            assert status['state'] == 'recording', status
            result, row = self.capture(client, f'{mode}-{label}', reuse_renderer=True,
                                       gpu_visibility=(mode == 'gpu'))
            row['uploads'] = self.upload_counters(client, profile)
            previous_capture = profile
            assert result['renderer_reused'] is (label != 'cold'), result
            if previous:
                assert previous['renderer_id'] == row['renderer_id'] and previous['submission'] < row['submission']
            previous = row
        assert self.call(client, 'runtime.capture.release', session_id=self.session)['released']
        self.call(client, 'runtime.stop', session_id=self.session)

    def run(self):
        with WorldClient.open(str(self.args.binary.resolve()), self.native(self.world),
                              trace_directory=self.root/'transport') as client:
            self.author(client)
            self.sequence(client, 'direct')
            self.sequence(client, 'gpu')
            self.revision = self.transaction(client, self.revision, self.caster_controls)['revision']
            self.start(client)
            self.capture(client, 'without-casters', gpu_visibility=False)
            self.call(client, 'runtime.stop', session_id=self.session)

        stderr = (self.root/'transport'/'stderr.log').read_text(encoding='utf-8')
        assert VALIDATION_LAYER in stderr and all(marker not in stderr for marker in VALIDATION_FAILURES), stderr
        self.check()

    def check(self):
        frames = self.evidence['captures']
        for label, visible in (('cold', 2), ('turn', 1), ('return', 2)):
            direct, gpu = (frames[f'{mode}-{label}'] for mode in ('direct', 'gpu'))
            assert direct['sha256'] == gpu['sha256'], (label, direct, gpu)
            assert direct['draws'] == gpu['draws'], (label, direct, gpu)
            assert direct['draws']['camera_draws'] == visible, (label, direct)
            assert gpu['visibility']['active'] and gpu['visibility']['visible'] == 1, (label, gpu)
            assert gpu['visibility']['indirect_batches'] > 0, (label, gpu)
        cold, turn, returned = (frames[f'direct-{label}'] for label in ('cold', 'turn', 'return'))
        assert cold['sha256'] == returned['sha256'] != turn['sha256']
        assert cold['camera_world'] == returned['camera_world'] != turn['camera_world']
        assert cold['draws']['shadow_draws'] > 0 and cold['draws']['shadow_culled'] > 0
        controls = pixels(self.root/'without-casters.bmp')
        shaded = pixels(self.root/'direct-cold.bmp')
        changed = sum(max(after - before for before, after in zip(a, b, strict=True)) >= 8
                      for original, control in zip(shaded, controls, strict=True)
                      for a, b in zip(original, control, strict=True))
        assert changed > 20, changed
        self.evidence['shadow_brightened_pixels_without_casters'] = changed
        assert not any(returned['uploads'].values()), returned
        assert not any(frames['gpu-return']['uploads'].values()), frames['gpu-return']
        if self.args.baseline:
            self.compare_baseline(frames, json.loads(self.args.baseline.read_text(encoding='utf-8')))

    def compare_baseline(self, frames, reference):
        assert reference['passed'] and reference['gpu'] == self.args.gpu
        assert reference['lighting_path'] == self.args.lighting_path
        for label, row in frames.items():
            old = reference['captures'][label]
            assert row['sha256'] == old['sha256'], (label, row, old)
            assert row['draws'] == old['draws'], (label, row, old)
        old = reference['captures']['direct-cold']['uploads']
        cold = frames['direct-cold']['uploads']
        turn = frames['direct-turn']['uploads']
        assert 0 < cold['meshes'] < old['meshes'] and 0 < cold['textures'] < old['textures'], (cold, old)
        assert 0 < cold['payload_bytes'] < old['payload_bytes'], (cold, old)
        assert (turn['meshes'], turn['textures'], turn['batches']) == (1, 1, 1) and turn['payload_bytes'] > 0, turn


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--gpu', required=True, type=int)
    parser.add_argument('--lighting-path', choices=('forward', 'deferred'), default='forward')
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--baseline', type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    args.output.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='rigid-residency-', dir=args.output.resolve()))
    evidence = dict(format='poima.rigid-visibility-residency.v1', passed=False, requests=[],
                    captures={}, gpu=args.gpu, lighting_path=args.lighting_path,
                    fixture_sha256=digest(Path(__file__)), executable_sha256=digest(args.binary))
    try:
        ResidencyFixture(args, root, evidence).run()
        evidence['passed'] = True
    except BaseException:
        evidence['failure'] = traceback.format_exc()
        raise
    finally:
        path = root/'evidence.json'
        path.write_text(json.dumps(evidence, indent=2, allow_nan=False)+'\n', encoding='utf-8')
        print(path)


if __name__ == '__main__':
    main()
