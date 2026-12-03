#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/performance'))
from capture_gpu_profile import CaptureGpuProfile


class Native:
    def __init__(self, *, capture_id=None, bad_frame=False):
        self.calls = []
        self.capture_id = capture_id
        self.bad_frame = bad_frame

    def call(self, method, params, **options):
        self.calls.append((method, params, options))
        if method == 'profiler.start':
            if params['expected_capture_id'] != self.capture_id:
                raise ValueError('Foreign capture')
            self.capture_id = params['capture_id']
        if method == 'runtime.capture':
            if self.bad_frame:
                raise ValueError('Native capture failed')
            return {'render_diagnostics':{'gpu':{'available':True}}}
        if method == 'profiler.stop':
            return dict(capture_id=self.capture_id, open=0, state='full', dropped=1)
        if method == 'profiler.export':
            return dict(capture_id=self.capture_id, trace=dict(poima={'dropped':1}, traceEvents=[]))


class CaptureGpuProfileTest(unittest.TestCase):
    def test_coarse_keeps_recipe_and_does_not_start_a_trace(self):
        native=Native()
        params=dict(camera='selected', tick=22, capture_frames=2, reuse_renderer=False)
        CaptureGpuProfile(native).capture(params)
        self.assertNotIn('profile',params)
        self.assertEqual(native.calls,[('runtime.capture',dict(params,profile=True),{'timeout':90})])

    def test_detailed_saves_native_losses_and_preserves_existing_file(self):
        native=Native()
        profile=CaptureGpuProfile(native)
        with tempfile.TemporaryDirectory() as temp:
            first,second=(Path(temp)/name for name in ('first.json','second.json'))
            profile.capture({},trace_path=first)
            with self.assertRaises(FileExistsError):
                profile.capture({},trace_path=first)
            profile.capture({},trace_path=second)
            for path in (first,second):
                self.assertEqual(json.loads(path.read_bytes())['poima']['dropped'],1)
        self.assertEqual([entry[0] for entry in native.calls],
                         ['profiler.start','runtime.capture','profiler.stop','profiler.export']*2)
        start,later=(native.calls[i][1] for i in (0,4))
        self.assertTrue(start['gpu_passes'])
        self.assertEqual(later['expected_capture_id'],start['capture_id'])

    def test_unowned_and_failed_captures(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp)
            foreign=Native(capture_id='other')
            with self.assertRaisesRegex(ValueError,'Foreign capture'):
                CaptureGpuProfile(foreign).capture({},trace_path=base/'foreign.json')
            self.assertEqual([row[0] for row in foreign.calls],['profiler.start'])
            self.assertFalse((base/'foreign.json').exists())
            foreign.capture_id=None
            CaptureGpuProfile(foreign).capture({},trace_path=base/'foreign.json')
            self.assertTrue((base/'foreign.json').is_file())
            failed=Native(bad_frame=True)
            path=base/'failed.json'
            with self.assertRaisesRegex(ValueError,'Native capture failed'):
                CaptureGpuProfile(failed).capture({},trace_path=path)
            self.assertEqual(json.loads(path.read_bytes())['poima']['dropped'],1)

    def test_unserializable_export_never_publishes_json(self):
        class BadExport(Native):
            def call(self, method, params, **options):
                result=super().call(method,params,**options)
                if method=='profiler.export':
                    result['trace']['traceEvents'].append(float('nan'))
                return result
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp)
            with self.assertRaises(ValueError):
                CaptureGpuProfile(BadExport()).capture({},trace_path=base/'bad.json')
            self.assertEqual(list(base.iterdir()),[])

    def test_concurrent_writer_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'race.json'
            class RacingExport(Native):
                def call(self, method, params, **options):
                    result=super().call(method,params,**options)
                    if method=='profiler.export':
                        path.write_text('{"winner":true}')
                    return result
            with self.assertRaises(FileExistsError):
                CaptureGpuProfile(RacingExport()).capture({},trace_path=path)
            self.assertEqual(json.loads(path.read_bytes()),{'winner':True})
            self.assertEqual(list(path.parent.iterdir()),[path])


if __name__ == '__main__':
    unittest.main()
