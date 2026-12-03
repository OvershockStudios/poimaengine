#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / 'tools/performance/render_pass_costs.py'
TOTAL = 'gpu.render_schedule.total.ns'
STATUS = dict(capture_id='fixture', state='stopped', open=0, dropped=0, gpu_passes=True)


def record(name, value, submission=1, renderer=2):
    kind = 'counter' if name.endswith(('.unavailable', '.samples_dropped')) else 'gpu'
    return dict(name=name, kind=kind, value=value,
                render_submission=dict(renderer_id=renderer, submission_id=submission))


EVENTS = [
    record('gpu.pass.shadows.ns', 600000),
    record('gpu.pass.height_fog.ns', 399999),
    record(TOTAL, 1000000),
    record('gpu.total.ns', 1100000),
    record('gpu.world_media_composite.ns', 400000),
    record('gpu.pass.shadows.ns', 1000000, submission=2),
    record(TOTAL, 1000000, submission=2),
    record('gpu.render_schedule.unavailable', 1, submission=3),
    record('gpu.render_schedule.samples_dropped', 1, submission=4),
    record('gpu.pass.opaque.ns', 450000, renderer=3),
    record(TOTAL, 450000, renderer=3),
]


class RenderPassCosts(unittest.TestCase):
    def run_tool(self, events, *, wire=False, status=STATUS):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ('trace.ndjson' if wire else 'trace.json')
            if wire:
                pages = [dict(capture_id='fixture', total=len(events), offset=0,
                              next_offset=4, events=events[:4]),
                         dict(capture_id='fixture', total=len(events), offset=4,
                              next_offset=None, events=events[4:])]
                path.write_text(''.join(json.dumps({'result': r})+'\n' for r in [status, *pages]))
            else:
                trace = [dict(name=r['name'], ph='C', cat=r['kind'], args={
                    'render_submission': r['render_submission'],
                    'duration_ns' if r['kind'] == 'gpu' else 'value': r['value'],
                }) for r in events]
                path.write_text(json.dumps(dict(poima=status, traceEvents=trace)))
            return subprocess.run([sys.executable, str(TOOL), str(path)], text=True, capture_output=True)

    def test_reconcile_and_rank_formats(self):
        a, b = self.run_tool(EVENTS), self.run_tool(EVENTS, wire=True)
        self.assertEqual((a.returncode, b.returncode), (0, 0), (a.stderr, b.stderr))
        self.assertEqual(a.stdout, b.stdout)
        self.assertIn('Renderer 2 | 2 complete submissions | 2 unavailable or dropped', a.stdout)
        self.assertIn('Renderer 3 | 1 complete submissions | 0 unavailable or dropped', a.stdout)
        self.assertRegex(a.stdout, r'80\.0%\s+0\.800\s+2/2\s+shadows')
        self.assertRegex(a.stdout, r'20\.0%\s+0\.200\s+1/2\s+world media composite')

    def test_reject_incomplete_or_repeated_observations(self):
        a = self.run_tool(EVENTS[1:])
        self.assertNotEqual(a.returncode, 0)
        self.assertIn('do not partition', a.stderr)
        b = self.run_tool([*EVENTS, EVENTS[0]])
        self.assertNotEqual(b.returncode, 0)
        self.assertIn('duplicated', b.stderr)

    def test_native_quantization_boundaries(self):
        passes = [record('gpu.pass.shadows.ns', 20), record('gpu.pass.opaque.ns', 10)]
        for total in (30, 31):
            with self.subTest(total=total):
                self.assertEqual(self.run_tool([*passes, record(TOTAL, total)]).returncode, 0)
        for total in (29, 32):
            with self.subTest(total=total):
                a = self.run_tool([*passes, record(TOTAL, total)])
                self.assertNotEqual(a.returncode, 0)
                self.assertIn('do not partition', a.stderr)

    def test_reject_recorder_drops(self):
        a = self.run_tool(EVENTS, status=dict(STATUS,dropped=1))
        self.assertNotEqual(a.returncode, 0)
        self.assertIn('recorder drops', a.stderr)


if __name__ == '__main__':
    unittest.main()
