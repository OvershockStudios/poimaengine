#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check foam depth accounting at dry and very thin wet columns."""

from pathlib import Path
import unittest

# Use an explicit module spec because the test and tool share a basename.
from importlib.util import module_from_spec, spec_from_file_location

tool_path = Path(__file__).resolve().parents[1] / 'tools/water_shoreline_fit_audit.py'
spec = spec_from_file_location('shoreline_audit_tool', tool_path)
audit = module_from_spec(spec)
spec.loader.exec_module(audit)


class FoamAtWaterline(unittest.TestCase):
    foam = {'depth_m': 2.5, 'opacity': 0.68}
    tile = '00000000000000000000000000011179'

    def observation(self, floor, surface, depth, cooked):
        sample = {'column': {'cell': [2, 7], 'floor_height_m': floor,
                             'surface_height_m': surface, 'depth_m': depth}}
        ground = {'entity': self.tile, 'position': [0, cooked, 0]}
        return audit.observe([0,0], sample, ground, {self.tile}, self.foam)

    def test_dry_sample_preserves_offset_and_excludes_foam(self):
        dry = self.observation(248.299540, 248.299540, 0.0, 248.299377)
        self.assertEqual(dry['status'], 'compared')
        self.assertAlmostEqual(dry['fitted_minus_cooked_m'], .000163)
        self.assertEqual(dry['foam_status'], 'unavailable_dry_column')
        self.assertNotIn('fitted_in_foam_depth_band', dry)
        self.assertNotIn('cooked_in_foam_depth_band', dry)
        summary = audit.summarize([dry], self.foam)
        self.assertEqual(summary['compared'], 1)
        self.assertEqual(summary['foam_depth_band_compared'], 0)
        self.assertEqual(summary['foam_depth_band_unavailable_dry'], 1)
        self.assertEqual(summary['foam_depth_band_disagreements'], 0)

    def test_positive_thin_column_still_compares_foam(self):
        wet = self.observation(0.0, 1e-9, 1e-9, -3.0)
        self.assertEqual(wet['foam_status'], 'compared')
        self.assertTrue(wet['fitted_in_foam_depth_band'])
        self.assertFalse(wet['cooked_in_foam_depth_band'])
        summary = audit.summarize([wet], self.foam)
        self.assertEqual(summary['foam_depth_band_compared'], 1)
        self.assertEqual(summary['foam_depth_band_unavailable_dry'], 0)
        self.assertEqual(summary['foam_depth_band_disagreements'], 1)


if __name__ == '__main__':
    unittest.main()
