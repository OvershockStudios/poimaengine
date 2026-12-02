#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify packed immutable geometry with offset-sensitive Vulkan captures."""

import argparse
import json
from pathlib import Path
import struct
import tempfile
import traceback
import uuid

from gltf_fixture import glb
from rigid_visibility_residency import CAMERA, COUNTERS, ResidencyFixture
from rigid_mesh_lod_capture import WorldClient, component, digest, transform, uid
from scene_capture import pixels
from solar_lighting_contract import VALIDATION_FAILURES, VALIDATION_LAYER
from texture_fixture import png, quad


TEMPLATES = {name: uid(index) for index, name in enumerate(('mask', 'first', 'second'), 100)}
STRIDE = 48
QUAD_BYTES = 4 * STRIDE + 6 * 4
PAGE_BYTES = 1536 * 1024
PREFIX = 'renderer.asset_geometry_'
METRICS = ('allocate_buffers', 'pages', 'page_reserved_bytes', 'page_written_bytes', 'page_live_bytes')
VISIBLE_CARDS = 8
RETIREMENT_TEMPLATES = tuple(f'retirement-{index}' for index in range(VISIBLE_CARDS))
TEMPLATES.update({name: uid(200+index) for index, name in enumerate(RETIREMENT_TEMPLATES)})
STAGES = ('cold', 'born', 'removed', 'replaced', 'returned', 'no-mask')


class GeometryFixture(ResidencyFixture):
    def mesh(self, client, identity, name, color, mask=False):
        material = dict(doubleSided=True, emissiveFactor=color,
                        pbrMetallicRoughness=dict(baseColorFactor=[0, 0, 0, 1], metallicFactor=0))
        images = []
        if mask:
            images = [png(4, 4, [channel for pixel in range(16) for channel in
                                 (255, 255, 255, 255 if pixel % 4 < 2 else 0)])]
            material.update(alphaMode='MASK', alphaCutoff=.5, emissiveFactor=[0, 0, 0],
                            pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0))
        document, raw = quad(images, material)
        data = bytearray(raw)
        # Encode distinct geometry in the vertex bytes. The variation includes
        # different quad extents and non-symmetric silhouettes.
        for vertex, x in enumerate((-1, 1, 1, -1)):
            vertex_x = (x + identity / 80) * (1 - (vertex == 2) * identity / 100)
            struct.pack_into('<f', data, vertex * 32, vertex_x)
        # A repeated triangle uses all of its own indices while leaving part
        # of the original quad empty. Reading the first mesh's index range
        # here would fill that region and change the captured pixels.
        triangle = {21: (0, 2, 3), 23: (0, 1, 3), 24: (0, 1, 2), 29: (1, 2, 3)}.get(identity)
        if triangle is not None:
            struct.pack_into('<6I', data, document['bufferViews'][1]['byteOffset'], *(triangle * 2))
        xs = [struct.unpack_from('<f', data, vertex * 32)[0] for vertex in range(4)]
        document['accessors'][0]['min'][0] = min(xs)
        document['accessors'][0]['max'][0] = max(xs)
        # Authored tangents preserve unreferenced vertices and the authored
        # index order through import. Auto-generated tangents reindex corners.
        data.extend(b'\0' * (-len(data) % 4))
        view = len(document['bufferViews'])
        tangents = struct.pack('<16f', *(1, 0, 0, 1) * 4)
        document['bufferViews'].append(dict(buffer=0, byteOffset=len(data), byteLength=len(tangents)))
        document['meshes'][0]['primitives'][0]['attributes']['TANGENT'] = len(document['accessors'])
        document['accessors'].append(dict(bufferView=view, componentType=5126, count=4, type='VEC4'))
        data.extend(tangents)
        document['buffers'][0]['byteLength'] = len(data)

        source = self.project / f'{name}.glb'
        source.write_bytes(glb(document, data))
        asset = self.call(client, 'asset.import', source=self.native(source))['asset']
        return dict(asset=asset, primitive=0, visible=True, cast_shadows=mask)

    def author(self, client, tiny):
        lens = dict(vertical_fov=60, near=.1, far=100)
        if not tiny:
            lens['viewmodel'] = dict(vertical_fov=60, near=.01, far=10)
        operations = self.entity(1, 'Camera', Transform=transform((0, 0, 6)), Camera=lens)
        colors = ((.8, .02, .01), (.01, .8, .04), (.03, .04, .8), (.5, .3, .01))
        count = 1 if tiny else VISIBLE_CARDS
        for index in range(count):
            position = (0, 0, 1) if tiny else ((index % 4 - 1.5) * 2.35, (index // 4 * 2 - 1) * 1.85, 1)
            operations += self.entity(5 if index == 0 else 10+index, f'Card {index}',
                                      StaticMesh=self.mesh(client, index, f'card-{index}', colors[index % 4]),
                                      Transform=transform(position) | dict(scale=[.46, .36, 1]))
        if not tiny:
            foreground = self.mesh(client, 23, 'foreground', [.85, 0, .85])
            operations += [
                *self.entity(2, 'Point light', Transform=transform((7.5, 0, 6)),
                             Light=dict(kind='point', color=[1, 1, 1], intensity=314, enabled=True,
                                        shadow=dict(enabled=True, distance=30, bias=.0001))),
                *self.entity(3, 'Ambient', LightingEnvironment=dict(ambient=[.06]*3,
                                                                     exposure=1, shadow_resolution=512)),
                *self.entity(4, 'Receiver', MeshRenderer=dict(primitive='box', albedo=[.6, .2, .05],
                                                              visible=True, cast_shadows=False),
                             Transform=transform((0, 0, -.1)) | dict(scale=[10, 6, .2])),
                *self.entity(25, 'World alias of the foreground mesh', StaticMesh=foreground,
                             Transform=transform((-.9, -.85, 2)) | dict(scale=[.31, .31, 1])),
                dict(op='entity.create', id=uid(30), name='Foreground', parent=CAMERA),
                component(uid(30), 'Transform', transform((.19, -.12, -.5)) | dict(scale=[.09, .075, 1])),
                component(uid(30), 'StaticMesh', foreground),
                component(uid(30), 'CameraDraw', dict(camera=CAMERA, mode='viewmodel')),
            ]
            for number, name, position, scale, color in (
                (21, 'mask', (5, 0, 4), .72, (0, 0, 0)),
                (24, 'first', (0, 0, 2), .42, (.01, .75, .9)),
                (29, 'second', (0, 0, 2), .42, (.9, .65, .02)),
            ):
                operations.append(dict(op='template.set', id=TEMPLATES[name], name=name, components=dict(
                    StaticMesh=self.mesh(client, number, name, color, mask=name == 'mask'),
                    Transform=transform(position) | dict(scale=[scale, scale, 1]))))
        if tiny:
            for index, name in enumerate(RETIREMENT_TEMPLATES):
                position = ((index % 4 - 1.5) * 2.35, (index // 4 * 2 - 1) * 1.85, 1)
                operations.append(dict(op='template.set', id=TEMPLATES[name], name=name, components=dict(
                    StaticMesh=self.mesh(client, 31+index, name, colors[index % 4]),
                    Transform=transform(position) | dict(scale=[.46, .36, 1]))))
        self.revision = self.transaction(client, 0, operations)['revision']

    def structure(self, client, add=(), remove=()):
        result = self.call(client, 'runtime.structure.transact', session_id=self.session,
                           request_id=uuid.uuid4().hex, expected_tick=0,
                           expected_structure_revision=self.structure_revision,
                           spawns=[dict(template_id=TEMPLATES[name]) for name in add], despawns=list(remove))
        self.structure_revision += 1
        assert result['structure_revision'] == self.structure_revision and result['tick'] == 0, result
        assert len(result['spawned']) == len(add) and result['despawned'] == list(remove), result
        return result['spawned']

    def profile_frame(self, client, label, gpu):
        previous = self.call(client, 'profiler.status')['capture_id']
        profile = uuid.uuid4().hex
        self.call(client, 'profiler.start', capture_id=profile, expected_capture_id=previous, capacity=4096)
        result, row = self.capture(client, label, reuse_renderer=True, gpu_visibility=gpu,
                                   structure_revision=self.structure_revision)
        row['reused'] = result['renderer_reused']
        row['viewmodel'] = result['render_diagnostics'].get('viewmodel')
        status = self.call(client, 'profiler.stop', capture_id=profile)
        assert status['state'] == 'stopped' and status['dropped'] == status['open'] == 0, status
        metrics, uploads = {}, {}
        wait_ns = None
        offset = 0
        while offset is not None:
            page = self.call(client, 'profiler.events', capture_id=profile, offset=offset, limit=1024)
            for event in page['events']:
                if event['kind'] != 'counter':
                    continue
                name = event['name']
                if name.startswith(PREFIX) and name.removeprefix(PREFIX) in (*METRICS, 'pages_retired'):
                    key = name.removeprefix(PREFIX)
                    assert key not in metrics, event
                    metrics[key] = event['value']
                if name.startswith('renderer.asset_upload_'):
                    key = name.removeprefix('renderer.asset_upload_')
                    if key in COUNTERS:
                        uploads[key] = uploads.get(key, 0) + event['value']
                    elif key == 'wait_ns':
                        assert wait_ns is None and type(event['value']) is int and event['value'] >= 0, event
                        wait_ns = event['value']
            offset = page['next_offset']
        row.update(metrics=metrics, uploads=uploads, upload_wait_ns=wait_ns)
        return row

    def sequence(self, client, gpu):
        prefix = 'gpu' if gpu else 'direct'
        self.start(client)
        self.structure_revision = 0
        mask, = self.structure(client, add=('mask',))
        assert mask > uid(5), mask  # A unique world mesh precedes the caster in ID order.
        cold = self.profile_frame(client, prefix+'-cold', gpu)
        first, = self.structure(client, add=('first',))
        self.profile_frame(client, prefix+'-born', gpu)
        self.structure(client, remove=(first,))
        self.profile_frame(client, prefix+'-removed', gpu)
        second, = self.structure(client, add=('second',))
        self.profile_frame(client, prefix+'-replaced', gpu)
        returned, = self.structure(client, add=('first',), remove=(second,))
        self.profile_frame(client, prefix+'-returned', gpu)
        self.structure(client, remove=(mask,))
        self.profile_frame(client, prefix+'-no-mask', gpu)
        assert len({mask, first, second, returned}) == 4
        self.evidence.setdefault('spawned_ids', {})[prefix] = dict(mask=mask, first=first, second=second, returned=returned)
        previous = None
        for stage in STAGES:
            row = self.evidence['captures'][prefix+'-'+stage]
            assert row['renderer_id'] == cold['renderer_id'] and row['reused'] is (stage != 'cold'), row
            if previous is not None:
                assert row['submission'] > previous
            previous = row['submission']
        assert self.call(client, 'runtime.capture.release', session_id=self.session)['released']
        self.call(client, 'runtime.stop', session_id=self.session)

    def check_pages(self, frames):
        paged = 'pages' in frames['direct-cold']['metrics']
        assert paged is bool(self.args.baseline), frames['direct-cold']
        tiny = frames['tiny']
        assert tiny['metrics']['allocate_buffers'] == 2 and tiny['uploads']['meshes'] == 1, tiny
        if paged:
            assert all(tiny['metrics'][key] == 0 for key in METRICS[1:]), tiny
        for label, meshes in (('tiny-filled', 8), ('tiny-emptied', 0), ('tiny-refilled', 8)):
            row = frames[label]
            assert row['renderer_id'] == tiny['renderer_id'] and row['reused'], row
            assert row['uploads'].get('meshes', 0) == meshes, row
            if paged:
                assert row['metrics'] == (
                    dict(allocate_buffers=2, pages=1, page_reserved_bytes=PAGE_BYTES,
                         page_written_bytes=meshes*QUAD_BYTES, page_live_bytes=meshes*QUAD_BYTES)
                    if meshes else
                    dict(allocate_buffers=0, pages=0, page_reserved_bytes=0,
                         page_written_bytes=0, page_live_bytes=0, pages_retired=1)
                ), row
            else:
                assert row['metrics'] == dict(allocate_buffers=2*meshes), row
        assert frames['tiny-filled']['sha256'] == frames['tiny-refilled']['sha256'] != tiny['sha256']
        assert frames['tiny-emptied']['sha256'] == tiny['sha256']
        for prefix in ('direct', 'gpu'):
            for stage, newly_uploaded, written_extra, live_extra in (
                ('cold', 10, 0, 0), ('born', 1, 1, 1), ('removed', 0, 1, 0),
                ('replaced', 1, 2, 1), ('returned', 1, 3, 1), ('no-mask', 0, 3, 0),
            ):
                row = frames[prefix+'-'+stage]
                uploads, metrics = row['uploads'], row['metrics']
                assert uploads.get('meshes', 0) == newly_uploaded, row
                if paged:
                    assert metrics == dict(allocate_buffers=2 if stage == 'cold' else 0, pages=1,
                        page_reserved_bytes=PAGE_BYTES, page_written_bytes=(10+written_extra)*QUAD_BYTES,
                        page_live_bytes=(10+live_extra)*QUAD_BYTES), row
                else:
                    assert metrics == dict(allocate_buffers=2*newly_uploaded), row

    def check(self):
        frames = self.evidence['captures']
        for stage in STAGES:
            direct, gpu = (frames[prefix+'-'+stage] for prefix in ('direct', 'gpu'))
            assert direct['sha256'] == gpu['sha256'] and direct['draws'] == gpu['draws'], stage
            assert direct['viewmodel'] == gpu['viewmodel'], stage
            assert direct['viewmodel']['rendered'] and direct['viewmodel']['draws']['camera_draws'] == 1
            visible = VISIBLE_CARDS + 1 + (stage in ('born', 'replaced', 'returned', 'no-mask'))
            assert direct['draws']['camera_draws'] == visible+1, direct
            assert gpu['visibility']['active'] and gpu['visibility']['visible'] == visible, gpu
            assert gpu['visibility']['candidates'] == visible + (stage != 'no-mask'), gpu
        images = {stage: frames['direct-'+stage]['sha256'] for stage in STAGES}
        assert images['cold'] == images['removed'] and images['born'] == images['returned'], images
        assert len({images[stage] for stage in ('cold', 'born', 'replaced', 'no-mask')}) == 4, images
        assert frames['direct-returned']['draws']['shadow_draws'] > frames['direct-no-mask']['draws']['shadow_draws'] == 0
        current = pixels(self.root/'direct-returned.bmp')
        no_mask = pixels(self.root/'direct-no-mask.bmp')
        brightened = sum(max(b-a for a, b in zip(before, after, strict=True)) >= 8
                         for old, new in zip(current, no_mask, strict=True)
                         for before, after in zip(old, new, strict=True))
        foreground = sum(r > 75 and b > 75 and min(r, b) > g*2
                         for row in current[90:] for r, g, b in row[175:])
        assert brightened > 20 and foreground > 100, (brightened, foreground)
        self.evidence.update(brightened_pixels=brightened, foreground_pixels=foreground)
        self.check_pages(frames)
        if self.args.baseline is not None:
            before = json.loads(self.args.baseline.read_text(encoding='utf-8'))
            assert before['passed'] and before['fixture_sha256'] == self.evidence['fixture_sha256']
            assert (before['gpu'], before['lighting_path']) == (self.args.gpu, self.args.lighting_path)
            for label, row in frames.items():
                prior = before['captures'][label]
                for key in ('sha256', 'camera_world', 'draws', 'visibility', 'viewmodel', 'uploads'):
                    assert prior[key] == row[key], (label, key, prior[key], row[key])

    def run(self):
        with WorldClient.open(self.args.binary, self.native(self.world),
                              trace_directory=self.root/'transport') as client:
            self.author(client, tiny=False)
            self.sequence(client, gpu=False)
            self.sequence(client, gpu=True)
        self.world = self.project/'tiny.json'
        with WorldClient.open(self.args.binary, self.native(self.world),
                              trace_directory=self.root/'tiny-transport') as client:
            self.author(client, tiny=True)
            self.start(client)
            self.structure_revision = 0
            self.profile_frame(client, 'tiny', False)
            spawned = self.structure(client, add=RETIREMENT_TEMPLATES)
            self.profile_frame(client, 'tiny-filled', False)
            self.structure(client, remove=spawned)
            self.profile_frame(client, 'tiny-emptied', False)
            respawned = self.structure(client, add=RETIREMENT_TEMPLATES)
            self.profile_frame(client, 'tiny-refilled', False)
            assert len(set(spawned + respawned)) == 2 * len(RETIREMENT_TEMPLATES)
            self.evidence['retirement_entities'] = dict(spawned=spawned, respawned=respawned)
            assert self.call(client, 'runtime.capture.release', session_id=self.session)['released']
            self.call(client, 'runtime.stop', session_id=self.session)
        for directory in ('transport', 'tiny-transport'):
            stderr = (self.root/directory/'stderr.log').read_text(encoding='utf-8')
            assert VALIDATION_LAYER in stderr and all(marker not in stderr for marker in VALIDATION_FAILURES), stderr
        self.check()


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
    args.binary = args.binary.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='geometry-pages-', dir=args.output.resolve()))
    evidence = dict(format='poima.geometry-pages-capture.v1', passed=False, requests=[], captures={},
                    fixture_sha256=digest(Path(__file__)), executable_sha256=digest(args.binary),
                    gpu=args.gpu, lighting_path=args.lighting_path)
    try:
        GeometryFixture(args, root, evidence).run()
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
