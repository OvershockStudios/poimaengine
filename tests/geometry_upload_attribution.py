#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure exact named geometry uploads across a retained Vulkan camera path."""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import struct
import tempfile
import traceback
import uuid

from rigid_visibility_residency import CAMERA, ResidencyFixture, WorldClient, digest, transform
from rigid_mesh_lod_capture import BASE_INDICES, BASE_POINTS
from poima_client import transport
from solar_lighting_contract import VALIDATION_FAILURES, VALIDATION_LAYER
from vertex_color_contract import POLICY, make_glb


@contextmanager
def validation_announcement(log_path):
    if log_path is None:
        yield
        return
    prefix = b'Validation Layer Info - Logging validation error to '
    announcement = prefix + os.environ['VK_KHRONOS_VALIDATION_LOG_FILENAME'].encode()
    marker = object()
    parse = transport._strict_json
    accept = transport.JsonRpcProcess._accept_response

    def parse_frame(frame):
        return marker if frame.removesuffix(b'\r') == announcement else parse(frame)

    def accept_frame(owner, frame):
        if frame is not marker:
            accept(owner, frame)

    # The transport traces stdout before parsing. Only the SDK's exact log
    # destination announcement bypasses JSON-RPC parsing in this fixture.
    transport._strict_json = parse_frame
    transport.JsonRpcProcess._accept_response = accept_frame
    try:
        yield
    finally:
        transport._strict_json = parse
        transport.JsonRpcProcess._accept_response = accept


def primitive_bytes(path, index):
    raw = path.read_bytes()
    metadata_length, = struct.unpack_from('<I', raw, 8)
    primitive = json.loads(raw[16:16 + metadata_length])['primitives'][index]
    return dict(vertex_bytes=48*primitive['vertices'], index_bytes=4*primitive['indices'],
                color_bytes=16*primitive['vertices'] if primitive.get('vertex_color') == 'base_color' else 0)


class UploadFixture(ResidencyFixture):
    def author(self, client):
        base_source = self.project/'Repeated colored primitive.glb'
        base_source.write_bytes(make_glb('unorm8'))
        base = self.call(client, 'asset.import', source=self.native(base_source), **POLICY)['asset']
        lod = self.imported(client, 'Coarse triangle', BASE_POINTS[:3], [0, 1, 2], 0, uvs=True)
        caster = self.imported(client, 'Off-screen caster', BASE_POINTS, BASE_INDICES, 1)
        self.assets_by_label = dict(base=base, lod=lod, caster=caster)
        self.shape = {asset: primitive_bytes(self.assets/f'{asset}.pmodel', 0)
                      for asset in self.assets_by_label.values()}
        assert self.shape[base]['color_bytes'] > 0
        shared = dict(asset=base, primitive=0, visible=True, cast_shadows=False,
                      lods=[dict(asset=lod, primitive=0, min_distance_m=6)])
        ops = [
            *self.entity(1, 'Camera', Transform=transform((0, 0, 6)),
                         Camera=dict(vertical_fov=60, near=.1, far=100)),
            *self.entity(2, 'Off-screen shadow light', Transform=transform((7.5, 0, 6)),
                         Light=dict(kind='point', color=[1, 1, 1], intensity=314, enabled=True,
                                    shadow=dict(enabled=True, distance=30, bias=.0001))),
            *self.entity(3, 'Lighting', LightingEnvironment=dict(ambient=[.06]*3, exposure=1,
                                                                 shadow_resolution=512)),
            *self.entity(4, 'Receiver', Transform=transform((0, 0, -.1)) | dict(scale=[10, 6, .2]),
                         MeshRenderer=dict(primitive='box', albedo=[.6, .2, .05], visible=True, cast_shadows=False)),
            *self.entity(10, 'Left shared primitive', StaticMesh=shared,
                         Transform=transform((-.75, 0, 1)) | dict(scale=[.45]*3)),
            *self.entity(11, 'Right shared primitive', StaticMesh=shared,
                         Transform=transform((.75, 0, 1)) | dict(scale=[.45]*3)),
            *self.entity(12, 'Off-screen shadow caster',
                         StaticMesh=dict(asset=caster, primitive=0, visible=True, cast_shadows=True),
                         Transform=transform((5, 0, 4)) | dict(scale=[.62]*3)),
        ]
        self.revision = self.transaction(client, 0, ops)['revision']
        self.evidence['assets'] = self.assets_by_label
        self.evidence['reference_bytes'] = self.shape

    def step_view(self, client, z):
        result = self.call(client, 'runtime.step', session_id=self.session, request_id=uuid.uuid4().hex,
                           expected_tick=self.tick, ticks=1, camera_poses=[dict(
                               entity=CAMERA, world=dict(position=[0, 0, z], rotation=[0, 0, 0, 1]))])
        self.tick += 1
        assert result['current_tick'] == self.tick

    def read_events(self, client, capture):
        status = self.call(client, 'profiler.stop', capture_id=capture)
        assert status['dropped'] == status['open'] == 0, status
        events, offset = [], 0
        while offset is not None:
            page = self.call(client, 'profiler.events', capture_id=capture, offset=offset, limit=1024)
            events.extend(page['events'])
            offset = page['next_offset']
        return events

    def check_batches(self, events, result, expected):
        by_id = {event['id']: event for event in events}
        names = {name: [] for name in ('asset_geometry_copy_bytes', 'asset_upload_preparation')}
        resources = []
        for event in events:
            name = event['name'].removeprefix('renderer.')
            if name in names:
                names[name].append(event)
            if 'geometry_upload' in event:
                resources.append(event)
        assert len(resources) == len(expected), (resources, expected)
        observed = set()
        for row in resources:
            item = row['geometry_upload']
            asset = item['asset']
            observed.add((asset, item['lod'], item['consumer']))
            assert item['primitive'] == 0 and 'render_submission' not in row
            assert all(item[key] == value for key, value in self.shape[asset].items())
            assert row['value'] == sum(self.shape[asset].values())
            assert by_id[row['parent']]['name'] == 'renderer.asset_upload'
        assert observed == set(expected)
        batches = names['asset_geometry_copy_bytes']
        joined = names['asset_upload_preparation']
        assert bool(batches) == bool(joined) == bool(expected)
        for total in batches:
            assert total['parent'] in by_id
            counters = {row['name'].removeprefix('renderer.'): row['value'] for row in events
                        if row['parent'] == total['parent'] and 'geometry_upload' not in row}
            assert counters['asset_upload_batch_wait_ns'] >= 0
            exact = sum(row['value'] for row in resources if row['parent'] == total['parent'])
            exact += counters['asset_geometry_unattributed_bytes'] + counters['asset_geometry_detail_overflow_bytes']
            assert exact == total['value']
            assert counters['asset_upload_payload_bytes'] >= exact
            prep = counters['asset_upload_preparation_id']
            assert by_id[prep]['name'] == 'renderer.prepare'
            link, = [row for row in joined if row['value'] == prep]
            frame = result['render_diagnostics']['frame_execution']
            assert link['render_submission'] == dict(renderer_id=frame['renderer_id'],
                                                    submission_id=frame['last_completed_submission_id'])

    def sequence(self, client, enabled):
        self.start(client)
        asset = self.assets_by_label
        cases = [('cold', None, [(asset['base'], 0, 'camera'), (asset['caster'], 0, 'shadow')]),
                 ('lod', 2, [(asset['lod'], 1, 'camera')]), ('warm', 0, [])]
        for label, shift, expected in cases:
            if shift is not None:
                self.step_view(client, shift)
            prefix = 'attributed' if enabled else 'control'
            if self.args.gpu is None:
                continue
            previous = self.call(client, 'profiler.status')['capture_id']
            capture = uuid.uuid4().hex
            self.call(client, 'profiler.start', capture_id=capture, expected_capture_id=previous,
                      capacity=4096, **({'geometry_uploads': True} if enabled else {}))
            result, row = self.capture(client, f'{prefix}-{label}', reuse_renderer=True, gpu_visibility=False)
            assert result['renderer_reused'] is (label != 'cold')
            events = self.read_events(client, capture)
            self.check_batches(events, result, expected if enabled else [])
            row['prepare_ns'] = [e['duration_ns'] for e in events if e['name'] == 'renderer.prepare']
        if self.args.gpu is not None:
            assert self.call(client, 'runtime.capture.release', session_id=self.session)['released']
            if self.args.validation_log is not None:
                # The next renderer opens this path again. Save the previous
                # renderer's messages before the SDK truncates its log.
                layer_log = self.args.validation_log.read_bytes()
                (self.root / f'{prefix}-validation.log').write_bytes(layer_log)
                assert b'  - Synchronization' in layer_log
                assert all(marker.encode() not in layer_log for marker in VALIDATION_FAILURES)
        self.call(client, 'runtime.stop', session_id=self.session)

    def run(self):
        with WorldClient.open(str(self.args.binary.resolve()), self.native(self.world),
                              trace_directory=self.root/'transport') as client:
            self.author(client)
            self.sequence(client, False)
            self.sequence(client, True)
        if self.args.gpu is not None:
            for phase in ('cold', 'lod', 'warm'):
                a, b = (self.evidence['captures'][f'{label}-{phase}'] for label in ('control', 'attributed'))
                assert a['sha256'] == b['sha256'] and a['draws'] == b['draws']
            for variant in ('control', 'attributed'):
                cold, lod, warm = (self.evidence['captures'][f'{variant}-{phase}']
                                   for phase in ('cold', 'lod', 'warm'))
                assert cold['sha256'] == warm['sha256'] != lod['sha256']
            stderr = (self.root/'transport/stderr.log').read_text(encoding='utf-8')
            assert VALIDATION_LAYER in stderr and all(marker not in stderr for marker in VALIDATION_FAILURES), stderr


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--gpu', type=int, help='Omit to exercise authoring and simulation only.')
    parser.add_argument('--lighting-path', choices=('forward', 'deferred'), default='deferred')
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--validation-log', type=Path,
                        help='Retain each renderer’s routed Khronos SDK validation log.')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    root = Path(tempfile.mkdtemp(prefix='geometry-upload-', dir=args.output.resolve()))
    evidence = dict(passed=False, gpu=args.gpu, requests=[], captures={}, executable_sha256=digest(args.binary))
    try:
        fixture = UploadFixture(args, root, evidence)
        if args.validation_log is not None:
            assert args.gpu is not None, '--validation-log requires --gpu.'
            assert os.environ.get('VK_KHRONOS_VALIDATION_LOG_FILENAME') == fixture.native(args.validation_log), (
                'VK_KHRONOS_VALIDATION_LOG_FILENAME must be the native path of --validation-log.')
        with validation_announcement(args.validation_log):
            fixture.run()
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
