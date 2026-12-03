#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / 'tools/performance/render_comparison_costs.py'


def frame(tick, count, total=10, *, warmup=False, drops=0):
    gpu = dict(available=True, samples_dropped=drops,
               total=dict(samples=count, last_ms=total),
               shadows=dict(samples=count, last_ms=total/4),
               opaque=dict(samples=count, last_ms=total/4),
               post=dict(samples=count, last_ms=total/2))
    return dict(warmup=warmup, frame_sha256='equal color', receipt=dict(
        tick=tick, width=960, height=540, samples=1, gpu='Hardware adapter',
        hardware=True, capture_written=True, frames_presented=1, nvrhi_errors=0,
        camera_world=[tick], lens={'near':.1}, render_diagnostics=dict(
            lighting_path='deferred', reconstruction={'mode':'none'},
            frame_execution={'renderer_id':1}, gpu=gpu)))


def arms():
    return {name: dict(binary=name[2:], frames=[frame(50, 1, 100, warmup=True), frame(52, 2, cost),
                                                frame(54, 3, cost+2)])
            for name, cost in [('0-stock',10),('1-candidate',9),('2-candidate',30),('3-stock',11)]}


class RenderComparisonCosts(unittest.TestCase):
    def run_tool(self, document, *, wire=None):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'report.json'
            path.write_text(json.dumps(document))
            if wire:
                trace=path.parent/'coast/0-stock/wire/stdout.ndjson'
                trace.parent.mkdir(parents=True)
                trace.write_text(json.dumps({'result':dict(capture_id='test', state='full',
                    count=8192, dropped=1, open=0)})+'\n')
            a=subprocess.run([sys.executable, str(TOOL), '--json', str(path)], capture_output=True, text=True)
            self.assertEqual(a.returncode,0,a.stderr)
            return json.loads(a.stdout)[0]['sections']

    def test_paired_medians_and_slow_repeat_retain_all_samples(self):
        r=self.run_tool({'coast':arms()})['coast']
        self.assertEqual(r['arms']['0-stock']['stages']['total']['median_ms'],11)
        self.assertEqual(r['arms']['0-stock']['warmup'],1)
        self.assertTrue(r['paired']['repeat_binary_identities_recorded'])
        self.assertTrue(r['paired']['measured_color_hashes_match'])
        self.assertEqual(r['paired']['delta']['total']['median_ms'],9)
        self.assertEqual(r['paired']['delta']['total']['samples'],2)
        self.assertEqual(r['repeat_review'],[dict(arm='2-candidate',reference='1-candidate',
                                                  intervals=['shadows','opaque','post'])])

    def test_cumulative_gpu_drop_excludes_stale_sample_only(self):
        rows=arms()
        rows['1-candidate']['frames'][1]=frame(52,1,10,drops=1)
        rows['1-candidate']['frames'][2]=frame(54,2,9,drops=1)
        result=self.run_tool({'coast':rows})['coast']
        actual=result['arms']['1-candidate']
        self.assertEqual((actual['gpu_samples_dropped'],actual['invalid_gpu_frames']),(1,1))
        self.assertEqual(actual['stages']['shadows']['samples'],1)
        self.assertEqual(result['paired']['delta']['total']['samples'],1)
        self.assertEqual(result['repeat_review'],[])

    def test_wire_full_remains_visible_without_timings(self):
        result=self.run_tool({'coast':{}},wire=True)['coast']
        run=result['arms']['0-stock']
        self.assertEqual(run['profiler_trace']['dropped'],1)
        self.assertEqual(run['gpu_samples_dropped'],0)
        self.assertFalse(run['receipt_recorded'])
        self.assertEqual(result['paired']['status'],'incomplete ABBA')

    def test_camera_mismatch_prevents_pairing(self):
        rows=arms()
        rows['3-stock']['frames'][2]['receipt']['camera_world']=[999]
        result=self.run_tool({'coast':rows})['coast']
        self.assertEqual(result['paired']['status'],'unmatched configuration, camera poses or ticks')

    def test_legacy_cases_receipt_supported(self):
        cohorts=self.run_tool(dict(cases={name:arm['frames'] for name,arm in arms().items()}))
        result,=cohorts.values()
        self.assertFalse(result['paired']['repeat_binary_identities_recorded'])
        self.assertEqual(result['paired']['delta']['total']['samples'],2)


if __name__=='__main__':
    unittest.main()
