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
