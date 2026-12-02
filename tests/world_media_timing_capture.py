#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Qualify split world-media queue timings on a committed Vulkan snapshot."""

import argparse
import json
import math
from pathlib import Path
import struct
import tempfile
import traceback
import uuid

from water_optics_capture import ATMOSPHERE, CAMERA, WaterOpticsContract, environment, transform
from world_terrain_contract import file_hash
from world_water_contract import component, success, uid

MEDIA = ('gpu.height_fog.ns', 'gpu.aerial_table.ns', 'gpu.world_media_composite.ns')
TICK = 2


class WorldMediaTiming(WaterOpticsContract):
    def edit(self, revision, request, *ops):
        return success(self.world_calls(self.transaction(revision, request, *ops))[0])['revision']

    def record(self, client, session, label, *, water, aerial, profile, trace, previous=None):
        cap = uuid.uuid4().hex if trace else None
        if trace:
            client.call('profiler.start', dict(capture_id=cap, expected_capture_id=previous, capacity=16384))
        path = self.root / f'{label}.bmp'
        width, height = self.args.resolution
        args = dict(session_id=session, tick=TICK, camera=CAMERA, path=self.native(path),
                    width=width, height=height, gpu=self.args.gpu, samples=1,
                    lighting_path=self.args.lighting_path, profile=profile, capture_frames=self.args.frames,
                    frames_in_flight=2)
        report = client.call('runtime.capture', args)
        row = self.measurements[label] = dict(report=report)
        assert report['hardware'] and report['capture_written'] and report['nvrhi_errors'] == 0, report
        assert report['tick'] == TICK and report['frames_presented'] == self.args.frames, report
        assert report['session_id'] == session and report['camera'] == CAMERA, report
        assert (report['width'], report['height']) == (width, height), report
        with path.open('rb') as image:
            header = image.read(26)
        assert header.startswith(b'BM')
        assert tuple(map(abs, struct.unpack_from('<ii', header, 18))) == (width, height), header
        row['sha256'] = file_hash(path)
        diag = report['render_diagnostics']
        gpu = diag['gpu']
        assert diag['profile_requested'] is profile
        assert diag.get('water_optics', {}).get('active', False) is water, diag
        assert diag.get('aerial_perspective', {}).get('active', False) is aerial, diag
        assert 'world_media_samples_dropped' not in gpu, gpu
        if profile:
            assert gpu['available'] and gpu['samples_dropped'] == 0, gpu
        for key, active in [('aerial_table', aerial), ('world_media_composite', water or aerial)]:
            assert (key in gpu) is (active and profile), gpu
            if active and profile:
                summary = gpu[key]
                assert summary['samples'] == self.args.frames, summary
                assert all(math.isfinite(summary[key]) and summary[key] >= 0
                           for key in ('last_ms', 'min_ms', 'max_ms', 'mean_ms')), summary
        if trace:
            self.verify_trace(client, cap, session, diag, water, aerial, row)
        return cap, row['sha256']

    def verify_trace(self, client, cap, session, diag, water, aerial, row):
        stopped = client.call('profiler.stop', dict(capture_id=cap))
        assert stopped['state'] == 'stopped' and stopped['open'] == stopped['dropped'] == 0, stopped
        offset = 0
        while offset is not None:
            page = client.call('profiler.events', dict(capture_id=cap, offset=offset, limit=128))
            assert page['offset'] == offset and page['total'] == stopped['count'], page
            row.setdefault('events', []).extend(page['events'])
            offset = page['next_offset']
        events = row['events']
        assert len(events) == stopped['count']
        trace = client.call('profiler.export', dict(capture_id=cap))['trace']
        (self.root / f'{cap}.trace.json').write_text(json.dumps(trace) + '\n', encoding='utf-8')
        exported = {event['args']['event_id']: event for event in trace['traceEvents']
                    if event.get('name') in MEDIA}
        assert set(exported) == {event['id'] for event in events if event['name'] in MEDIA}
        execution = diag['frame_execution']
        assert not execution['outstanding'] and execution['submitted'] == diag['completed_submissions'] == self.args.frames
        totals = {}
        submissions = set()
        for event in events:
            name = event['name']
            if name == 'gpu.world_media.samples_dropped':
                raise AssertionError(event)
            if name not in (*MEDIA, 'render.submit', 'gpu.total.ns'):
                continue
            key = event['render_submission']
            assert event['session'] == session and event['tick'] == TICK, event
            assert key['renderer_id'] == execution['renderer_id'], event
            index = key['submission_id']
            if name == 'render.submit':
                assert index not in submissions, event
                submissions.add(index)
            else:
                assert event['kind'] == 'gpu' and type(event['value']) is int and event['value'] >= 0, event
                samples = totals.setdefault(index, {})
                assert name not in samples, event
                samples[name] = event['value']
                if name in MEDIA:
                    saved = exported[event['id']]
                    assert saved['cat'] == 'gpu' and saved['ph'] == 'C' and 'dur' not in saved, saved
                    assert (saved['name'], saved['args']['duration_ns']) == (name, event['value']), saved
                    for field in ('session', 'tick', 'render_submission'):
                        assert saved['args'][field] == event[field], saved
        assert set(totals) == submissions and len(submissions) == self.args.frames, totals
        assert max(submissions) == execution['last_completed_submission_id']
        for samples in totals.values():
            coarse, table, composite = MEDIA
            expected = {'gpu.total.ns'} | ({coarse, composite} if water or aerial else set()) | ({table} if aerial else set())
            assert set(samples) == expected, samples
            if aerial:
                assert abs(samples[coarse] - samples[table] - samples[composite]) <= 1, samples
            elif water:
                assert samples[coarse] == samples[composite], samples
        last = totals[max(submissions)]
        for counter, summary in [('gpu.aerial_table.ns', 'aerial_table'),
                                 ('gpu.world_media_composite.ns', 'world_media_composite')]:
            if summary in diag['gpu']:
                assert abs(diag['gpu'][summary]['last_ms'] * 1e6 - last[counter]) <= 1.000001
        row['queues_ns'] = totals

    def variant(self, label, revision, offset, *, water, aerial):
        with self.owner(label) as (client, _):
            session = uid(offset)
            client.call('runtime.start', self.start(session, revision)['params'])
            self.advance(client, session, TICK, offset + 1)
            self.record(client, session, label, water=water, aerial=aerial, profile=True, trace=True)

    def run(self):
        pin, revision = self.author()
        self.variant('neither', revision, 6700, water=False, aerial=False)
        revision = self.edit(revision, 6710, dict(op='water.set', asset=pin))
        self.variant('water', revision, 6720, water=True, aerial=False)
        sky = environment()
        sky['sky'].update(sun=uid(5), sun_intensity=1)
        sky['atmosphere'] = ATMOSPHERE | dict(aerial_perspective_m=128)
        sky['ibl'] = dict(enabled=True, diffuse_intensity=.2, specular_intensity=1)
        half_angle = math.radians(-35) / 2
        revision = self.edit(revision, 6730, dict(op='water.set', asset=None),
            component(uid(4), 'LightingEnvironment', sky),
            component(uid(5), 'Light', dict(kind='directional', color=[1, .92, .78], enabled=True, intensity=2)),
            component(uid(5), 'Transform', transform([0, 0, 0], [math.sin(half_angle), 0, 0, math.cos(half_angle)])))
        self.variant('aerial', revision, 6740, water=False, aerial=True)
        revision = self.edit(revision, 6750, dict(op='water.set', asset=pin))
        saves = self.root / 'saves'
        saves.mkdir()
        with self.owner('combined timing') as (client, _):
            session = uid(6760)
            client.call('runtime.start', self.start(session, revision)['params'])
            self.advance(client, session, TICK, 6761)
            client.call('save.configure', dict(request_id=uid(6762), expected_generation=0, root=self.native(saves)))
            client.call('save.write', self.write(session, TICK, 'checkpoint', 6763)['params'])
            flags = dict(water=True, aerial=True)
            _, off = self.record(client, session, 'combined-off', profile=False, trace=False, **flags)
            cap, on = self.record(client, session, 'combined-on', profile=True, trace=True, **flags)
            _, trace = self.record(client, session, 'combined-trace-only', profile=False, trace=True, previous=cap, **flags)
            assert off == on == trace
        original, moved = self.root / 'original export', self.root / 'relocated export'
        success(json.loads(self.cli('project', 'build', self.native(self.manifest), '--output',
                                    self.native(original), '--runtime', self.native(self.args.runtime_root))))
        original.rename(moved)
        hidden = self.root / 'parked source'
        self.project.rename(hidden)
        try:
            game = moved / 'game.json'
            executable = moved / json.loads(game.read_bytes())['engine']['executable']
            inspected = success(json.loads(self.cli('game', 'inspect', self.native(game), executable=executable)))
            assert inspected['revision'] == revision and inspected['needs_water_optics'] and inspected['needs_atmosphere_sky']
            self.measurements['export'] = dict(game_sha256=file_hash(game), executable_sha256=file_hash(executable),
                                               saves={str(p.relative_to(saves)): file_hash(p) for p in saves.rglob('*') if p.is_file()})
            with self.owner('relocated combined timing', game=game, saves=saves) as (client, _):
                active = client.call('runtime.status')['session_id']
                session = uid(6770)
                client.call('save.load', self.load(session, revision, 6771, active=active, active_tick=0)['params'])
                _, relocated = self.record(client, session, 'relocated-on', water=True, aerial=True, profile=True, trace=True)
                assert relocated == on
                before, after = (self.measurements[label]['report'] for label in ('combined-on', 'relocated-on'))
                for key in ('world_id', 'revision', 'tick', 'camera', 'camera_world', 'lens'):
                    assert before[key] == after[key], (key, before[key], after[key])
        finally:
            hidden.rename(self.project)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--runtime-root', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--gpu', type=int, default=0)
    parser.add_argument('--lighting-path', choices=('forward', 'deferred'), default='forward')
    parser.add_argument('--resolution', type=int, nargs=2, default=(3840, 2160))
    parser.add_argument('--frames', type=int, default=8)
    parser.add_argument('--keep-images', action='store_true', help='Keep all BMP payloads after a passing run.')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='world-media-timing-', dir=args.output))
    test = WorldMediaTiming(args, root)
    evidence = dict(passed=False, calls=test.calls, measurements=test.measurements,
                    executable_sha256=file_hash(args.binary), harness_sha256=file_hash(Path(__file__)),
                    resolution=args.resolution,
                    frames=args.frames, gpu=args.gpu, lighting_path=args.lighting_path)
    try:
        test.run()
        logs = [call['wire']['stderr.log'] for call in test.calls if 'wire' in call]
        assert logs and all(not any(error in log for error in
            ('VUID-', 'Validation Error', 'Validation Warning', 'SYNC-HAZARD')) for log in logs), logs
        evidence['passed'] = True
        if not args.keep_images:
            for image in root.glob('*.bmp'):
                image.unlink()
    except BaseException:
        evidence['failure'] = traceback.format_exc()
        raise
    finally:
        destination = root / 'evidence.json'
        destination.write_text(json.dumps(evidence, indent=2, allow_nan=False) + '\n', encoding='utf-8')
        print(f'World media timing evidence {destination}', flush=True)


if __name__ == '__main__':
    main()
