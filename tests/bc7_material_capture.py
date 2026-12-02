#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare native BC7 sampling with RGBA8 using an original odd-size texture."""

import argparse
import json
import math
import struct
from pathlib import Path
import tempfile
import traceback
import uuid

from gltf_fixture import glb
from rigid_mesh_lod_capture import Fixture, WorldClient, component, digest, transform, uid
from scene_capture import pixels
from solar_lighting_contract import VALIDATION_FAILURES, VALIDATION_LAYER
from texture_fixture import png, quad


TINT = (.25, .65, .9, 0.)

WIDTH, HEIGHT, FOV = 384, 256, 55
TEXTURE_WIDTH, TEXTURE_HEIGHT = 67, 39
CAMERA, ENVIRONMENT = uid(1), uid(2)
CARD_LAYOUT = (
    (uid(10), 110, 113, 125),
    (uid(11), 300, 112, 9),
    (uid(12), 300, 160, 1.5),
)


def source_image():
    texels = []
    for y in range(TEXTURE_HEIGHT):
        for x in range(TEXTURE_WIDTH):
            texels.extend((40 + 2 * x + y, 52 + x // 3 + 3 * y, 192 - 2 * x + y, 255))
    return png(TEXTURE_WIDTH, TEXTURE_HEIGHT, texels)


def region_pixels(image, cx, cy, size):
    radius = max(0, math.floor(size / 2 - 1))
    return [image[y][x] for y in range(cy - radius, cy + radius + 1)
            for x in range(cx - radius, cx + radius + 1)]


class Bc7Fixture(Fixture):
    def author(self, client):
        source = self.root / 'Original gradient.png'
        source.write_bytes(source_image())
        assets = [self.call(client, 'asset.image.import', source=self.native(source), color_space='srgb',
                  **settings) for settings in ({}, {'compression': 'bc7_srgb'})]
        rgba, bc7 = assets
        assert rgba['format'] == 'poima.image.v1' and 'compression' not in rgba
        assert (bc7['format'], bc7['compression'], bc7['usage']) == ('poima.image.v4', 'bc7_srgb', 'opaque_base_color')
        assert rgba['asset'] != bc7['asset']
        assert [self.call(client, 'asset.image.inspect', asset=image['asset']) for image in assets] == assets
        width, height = TEXTURE_WIDTH, TEXTURE_HEIGHT
        for a, b in zip(rgba['mips'], bc7['mips'], strict=True):
            assert a == dict(width=width, height=height, bytes=4 * width * height)
            assert b == dict(width=width, height=height, bytes=((width + 3) // 4) * ((height + 3) // 4) * 16)
            width, height = max(1, width // 2), max(1, height // 2)
        assert bc7['mips'][-1] == dict(width=1, height=1, bytes=16)
        mesh_source = self.root / 'Original quad.glb'
        mesh_source.write_bytes(glb(*quad([], material=dict(doubleSided=True))))
        mesh = self.call(client, 'asset.import', source=self.native(mesh_source))['asset']
        ops = [dict(op='entity.create', id=CAMERA, name='Survey camera'),
               component(CAMERA, 'Camera', dict(near=.1, far=30, vertical_fov=FOV)),
               dict(op='entity.create', id=ENVIRONMENT, name='Constant illumination'),
               component(ENVIRONMENT, 'LightingEnvironment', dict(ambient=[.45] * 3, exposure=1))]
        tinted_mesh = None
        if self.args.vertex_colors:
            doc, blob = quad([], material=dict(doubleSided=True))
            doc['meshes'][0]['primitives'][0]['attributes']['COLOR_0'] = len(doc['accessors'])
            doc['accessors'].append(dict(bufferView=len(doc['bufferViews']), componentType=5126,
                                         count=4, type='VEC4'))
            doc['bufferViews'].append(dict(buffer=0, byteOffset=len(blob), byteLength=64))
            blob += struct.pack('<16f', *(TINT * 4))
            doc['buffers'][0]['byteLength'] = len(blob)
            mesh_source = self.root/'Original tinted quad.glb'
            mesh_source.write_bytes(glb(doc, blob))
            tinted = self.call(client, 'asset.import', source=self.native(mesh_source), vertex_colors='preserve')
            assert tinted['format']=='poima.model.v6', tinted
            tinted_mesh = tinted['asset']
        focal = HEIGHT / (2 * math.tan(math.radians(FOV) / 2))
        for identity, px, py, size in CARD_LAYOUT:
            point = [(px + .5 - WIDTH / 2) * 3 / focal, (HEIGHT / 2 - py - .5) * 3 / focal, -3]
            half_scale = size * 3 / (2 * focal)
            ops.extend([
                dict(op='entity.create', id=identity, name=f'Opaque card {size} pixels'),
                component(identity, 'Transform', transform(point) | dict(scale=[half_scale] * 3)),
                component(identity, 'StaticMesh', dict(asset=mesh, primitive=0, visible=True, cast_shadows=False)),
                component(identity, 'PbrMaterial', dict(base_color=[1] * 3, emissive=[0] * 3, roughness=.7,
                                                         metallic=0, double_sided=True)),
            ])
        revision = self.transaction(client, 0, ops + self.texture_ops(rgba['asset']))['revision']
        return revision, rgba, bc7, tinted_mesh

    @staticmethod
    def texture_ops(asset):
        sampler = dict(asset=asset, wrap_s=33071, wrap_t=33071, min_filter=9984, mag_filter=9728)
        return [component(entity, 'PbrTextures', dict(base_color=sampler)) for entity, *_ in CARD_LAYOUT]

    def capture(self, client, revision, label, image, previous_profile=None):
        capture_id = uuid.uuid4().hex
        self.call(client, 'profiler.start', capture_id=capture_id, expected_capture_id=previous_profile, capacity=4096)
        output = self.root / (label + '.bmp')
        report = self.call(client, 'world.capture', revision=revision, camera=CAMERA, path=self.native(output),
                           width=WIDTH, height=HEIGHT, samples=1, gpu=self.args.gpu,
                           lighting_path=self.args.lighting_path, capture_frames=1,
                           scene_product_probes=[dict(x=x, y=y) for _, x, y, _ in CARD_LAYOUT])
        assert report['hardware'] and report['capture_written'] and report['nvrhi_errors'] == 0
        assert report['frames_presented'] == 1
        diagnostics = report['render_diagnostics']
        assert diagnostics['lighting_path'] == self.args.lighting_path
        assert diagnostics['last_draws']['camera_draws'] == len(CARD_LAYOUT)
        assert all(probe['surface_valid'] for probe in diagnostics['scene_products']['probes'])
        profile = self.call(client, 'profiler.stop', capture_id=capture_id)
        assert profile['dropped'] == profile['open'] == 0, profile
        counters = {}
        offset = 0
        while offset is not None:
            page = self.call(client, 'profiler.events', capture_id=capture_id, offset=offset, limit=512)
            for event in page['events']:
                if event['kind'] == 'counter' and event['name'] in (
                    'renderer.texture_payload_bytes', 'renderer.asset_upload_payload_bytes',
                    'renderer.asset_upload_textures', 'renderer.asset_upload_meshes',
                    'renderer.asset_vertex_color_resident_bytes',
                ):
                    field = event['name'].removeprefix('renderer.')
                    if field == 'asset_vertex_color_resident_bytes':
                        counters.setdefault(field, []).append(event['value'])
                    else:
                        counters[field] = counters.get(field, 0) + event['value']
            offset = page['next_offset']
        assert counters['texture_payload_bytes'] == 4 + sum(level['bytes'] for level in image['mips']), counters
        assert counters['asset_upload_textures'] == 2 and counters['asset_upload_meshes'] == 1, counters
        self.evidence['captures'][label] = dict(sha256=digest(output), report=report, counters=counters)
        return output, capture_id

    def run(self):
        with WorldClient.open(self.args.binary.resolve(), self.native(self.world), trace_directory=self.root/'wire') as owner:
            revision, rgba, bc7, tinted = self.author(owner)
            self.evidence['assets'] = dict(rgba=rgba, bc7=bc7)
            profile = None
            if tinted:
                _, profile = self.capture(owner, revision, 'untinted-rgba', rgba)
                revision = self.transaction(owner, revision, [
                    component(entity, 'StaticMesh', dict(asset=tinted, primitive=0, visible=True, cast_shadows=False))
                    for entity, *_ in CARD_LAYOUT
                ])['revision']
            baseline, profile = self.capture(owner, revision, 'rgba', rgba, profile)
            revision = self.transaction(owner, revision, self.texture_ops(bc7['asset']))['revision']
            compressed, profile = self.capture(owner, revision, 'bc7', bc7, profile)
            if tinted:
                entity = CARD_LAYOUT[0][0]
                rejected = self.transaction(owner, revision, [component(entity, 'PbrMaterial', dict(
                    base_color=[1]*3, emissive=[0]*3, roughness=.7, metallic=0, double_sided=True,
                    alpha_mode='mask', alpha_cutoff=.5))], error=-32050)
                assert 'requires an opaque PBR material' in rejected['message'], rejected
                assert self.call(owner, 'world.inspect')['revision']==revision
            revision = self.transaction(owner, revision, self.texture_ops(rgba['asset']))['revision']
            returned, _ = self.capture(owner, revision, 'rgba-return', rgba, profile)
            assert owner.call('session.close')['closed']
        left, right, replay = (self.evidence['captures'][name] for name in ('rgba', 'bc7', 'rgba-return'))
        assert left['sha256'] == replay['sha256'] == digest(returned)
        assert right['report']['render_diagnostics']['bc7_srgb_supported'] is True
        assert left['report']['gpu'] == right['report']['gpu'] == replay['report']['gpu']
        assert left['report']['render_diagnostics']['last_draws'] == right['report']['render_diagnostics']['last_draws']
        incurred = left['counters']['asset_upload_payload_bytes'] - right['counters']['asset_upload_payload_bytes']
        actual = sum(a['bytes'] - b['bytes'] for a, b in zip(rgba['mips'], bc7['mips'], strict=True))
        assert incurred == actual > 0, (incurred, actual)
        a, b = pixels(baseline), pixels(compressed)
        comparisons = []
        for _, x, y, size in CARD_LAYOUT:
            before, after = (region_pixels(image, x, y, size) for image in (a, b))
            differences = [abs(c - d) for u, v in zip(before, after, strict=True)
                           for c, d in zip(u, v, strict=True)]
            assert max(max(pixel) - min(pixel) for pixel in before) > 5, before[len(before) // 2]
            assert max(differences) <= 12 and math.sqrt(sum(d*d for d in differences) / len(differences)) <= 4, (
                size, max(differences))
            comparisons.append(dict(projected_width_px=size, samples=len(differences)//3,
                                    max_rgb_code_error=max(differences),
                                    rms_rgb_code_error=math.sqrt(sum(d*d for d in differences) / len(differences))))
        for p, q in zip(*(capture['report']['render_diagnostics']['scene_products']['probes']
                         for capture in (left, right)), strict=True):
            assert p['depth'] == q['depth'] and p['shading_normal'] == q['shading_normal']
            assert max(abs(a-b) for a,b in zip(p['raw_hdr'], q['raw_hdr'], strict=True)) <= .025, (p, q)
        self.evidence['comparison'] = dict(texture_payload_saving_bytes=incurred, samples=comparisons)
        if self.args.vertex_colors:
            plain = self.evidence['captures']['untinted-rgba']
            assert 'asset_vertex_color_resident_bytes' not in plain['counters'], plain
            for capture in (left, right, replay):
                assert set(capture['counters']['asset_vertex_color_resident_bytes'])=={64}, capture
            assert left['counters']['asset_upload_payload_bytes']-plain['counters']['asset_upload_payload_bytes']==64
            def probes(capture):
                return capture['report']['render_diagnostics']['scene_products']['probes']
            for untinted, tinted in zip(probes(plain), probes(left), strict=True):
                assert tinted['depth']==untinted['depth']
                assert all(abs(a - b * c) < .003 for a, b, c in
                           zip(tinted['raw_hdr'], untinted['raw_hdr'], TINT[:3], strict=True)), (untinted,tinted)
        stderr = (self.root/'wire'/'stderr.log').read_text(encoding='utf-8')
        assert VALIDATION_LAYER in stderr and all(marker not in stderr for marker in VALIDATION_FAILURES), stderr


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--gpu', type=int, required=True)
    parser.add_argument('--lighting-path', choices=('forward', 'deferred'), required=True)
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--vertex-colors', action='store_true',
                        help='Also qualify linear vertex tint with both texture formats and BC7 mask refusal.')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    args.output.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='bc7-material-', dir=args.output))
    evidence = dict(passed=False, requests=[], captures={}, gpu=args.gpu, lighting_path=args.lighting_path,
                    executable_sha256=digest(args.binary), fixture_sha256=digest(Path(__file__)),
                    vertex_colors=args.vertex_colors)
    try:
        Bc7Fixture(args, root, evidence).run()
        evidence['passed'] = True
    except BaseException:
        evidence['failure'] = traceback.format_exc()
        raise
    finally:
        path = root/'evidence.json'
        path.write_text(json.dumps(evidence, indent=2, allow_nan=False) + '\n', encoding='utf-8')
        print(path)


if __name__ == '__main__':
    main()
