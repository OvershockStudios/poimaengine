# SPDX-License-Identifier: Apache-2.0
import copy
import sys
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from review_camera_framing import review


class Framing(unittest.TestCase):
    def sample(self):
        return {'format':'poima.camera-framing.samples.v1','samples':[{'tick':4,'phase':'draw',
            'camera_world':[1,0,0,0,0,1,0,0,0,0,1,0,2,0,0,1],
            'lens':{'vertical_fov_degrees':90,'aspect':2,'near':.1,'far':10},
            'groups':{'hand':[[2,0,-1],[4.1,0,-1],[2,-1.1,-1],[2,0,-.05],[2,0,-11]]}}]}

    def test_translated_camera_and_planes(self):
        r=review(self.sample())['samples'][0]['groups']['hand']
        self.assertEqual(r['inside_count'],1)
        self.assertEqual(r['plane_outside'],{'near':1,'far':1,'left':0,'right':1,'top':0,'bottom':1})
        self.assertEqual(r['inside_fraction'],.2)

    def test_reject_nonrigid_camera_and_bad_lens(self):
        d=self.sample();d['samples'][0]['camera_world'][0]=2
        with self.assertRaises(ValueError): review(d)
        d=self.sample();d['samples'][0]['lens']['near']=0
        with self.assertRaises(ValueError): review(d)

    def test_rotated_camera_and_behind_corner(self):
        d=self.sample(); sample=d['samples'][0]
        # Camera local -Z points along world +X; local +X points along world +Z.
        sample['camera_world']=[0,0,1,0,0,1,0,0,-1,0,0,0,0,0,0,1]
        sample['groups']={'hand':[[1,0,0],[-1,0,0]]}
        r=review(d)['samples'][0]['groups']['hand']
        self.assertEqual(r['inside_count'],1)
        self.assertEqual(r['plane_outside'],{'near':1,'far':0,'left':1,'right':1,'top':1,'bottom':1})
        sample['groups']['hand'].append([2, 0, 1])
        bounds = review(d, viewport=(800, 400))['samples'][0]['groups']['hand']['projected_bounds_px']
        self.assertAlmostEqual(bounds['max'][0], 500)
        self.assertEqual(bounds['min'], [400, 200])

    def test_projected_extents_use_viewport_pixels_with_top_left_origin(self):
        data = self.sample()
        data['samples'][0]['groups'] = {
            'branch': [[0, 1, -2], [4, -1, -2]],
            'upper marker': [[2, 1, -2]],
            'tiny shoot': [[2, 0, -2], [2.001, .001, -2]],
        }
        result = review(data, viewport=(800, 400))
        self.assertEqual(result['format'], 'poima.camera-framing.report.v2')
        self.assertEqual(result['viewport_px'], {'width': 800, 'height': 400})
        groups = result['samples'][0]['groups']
        bounds = groups['branch']['projected_bounds_px']
        for actual, expected in zip(bounds['min'] + bounds['max'], [200, 100, 600, 300]):
            self.assertAlmostEqual(actual, expected)
        self.assertAlmostEqual(bounds['width'], 400)
        self.assertAlmostEqual(bounds['height'], 200)
        marker = groups['upper marker']['projected_bounds_px']
        self.assertAlmostEqual(marker['min'][1], 100)
        self.assertEqual((marker['width'], marker['height']), (0, 0))
        tiny = groups['tiny shoot']['projected_bounds_px']
        self.assertEqual(groups['tiny shoot']['inside_count'], 2)
        self.assertAlmostEqual(tiny['width'], .1)
        self.assertAlmostEqual(tiny['height'], .1)

    def test_offscreen_and_depth_clipped_points_do_not_expand_bounds(self):
        data = self.sample()
        data['samples'][0]['groups'] = {
            'mixed': [[2, 0, -.1], [2, 0, -10], [2, 0, -.09], [2, 0, -10.01],
                      [2, 0, 0], [2, 0, 1], [100, 100, -2]],
            'all clipped': [[2, 0, 0], [2, 0, -11], [6, 0, -1]],
        }
        groups = review(data, viewport=(800, 400))['samples'][0]['groups']
        self.assertEqual(groups['mixed']['inside_count'], 2)
        self.assertEqual(groups['mixed']['projected_bounds_px'],
                         {'min': [400, 200], 'max': [400, 200], 'width': 0, 'height': 0})
        self.assertEqual(groups['all clipped']['inside_count'], 0)
        self.assertIsNone(groups['all clipped']['projected_bounds_px'])

    def test_viewport_validation(self):
        for viewport in ((0, 1), (800, False), (800, 400.0), (800,), (2**53, 2)):
            with self.subTest(viewport=viewport), self.assertRaises(ValueError):
                review(self.sample(), viewport=viewport)

    def test_cli_default_report_is_unchanged(self):
        script = Path(__file__).resolve().parents[1] / 'scripts/review_camera_framing.py'
        expected = {
            'format': 'poima.camera-framing.report.v1',
            'visibility': 'frustum_only_not_occlusion',
            'samples': [{'tick': 4, 'phase': 'draw', 'groups': {
                'hand': {'sample_count': 5,
                         'plane_outside': {'near': 1, 'far': 1, 'left': 0, 'right': 1, 'top': 0, 'bottom': 1},
                         'inside_count': 1, 'inside_fraction': .2}}}],
        }
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / 'input.json'
            sample.write_text(json.dumps(self.sample()))
            base = [sys.executable, str(script), str(sample)]
            default = subprocess.check_output(base, text=True)
            self.assertEqual(default, json.dumps(expected, indent=2) + '\n')
            with_viewport = json.loads(subprocess.check_output(base + ['--viewport', '800', '400'], text=True))
            self.assertEqual(with_viewport['viewport_px'], {'width': 800, 'height': 400})
            self.assertEqual(with_viewport['samples'][0]['groups']['hand']['projected_bounds_px']['min'],
                             [400, 200])

    def test_cli_malformed_inputs(self):
        script=Path(__file__).resolve().parents[1] / 'scripts/review_camera_framing.py'
        for data in ([], {'format':'poima.camera-framing.samples.v1','samples':[[]]},
                     {'format':'poima.camera-framing.samples.v1','samples':[dict(self.sample()['samples'][0],tick=-1)]}):
            with self.subTest(data=data), tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'input.json'; path.write_text(json.dumps(data))
                result=subprocess.run([sys.executable,str(script),str(path)],capture_output=True,text=True)
                self.assertEqual(result.returncode,2)
                self.assertIn('framing review:',result.stderr)
                self.assertNotIn('Traceback',result.stderr)

    def test_duplicate_tick(self):
        d=self.sample();d['samples'].append(copy.deepcopy(d['samples'][0]))
        with self.assertRaises(ValueError): review(d)

if __name__ == '__main__': unittest.main()
