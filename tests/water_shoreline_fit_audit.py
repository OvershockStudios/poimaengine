#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check foam depth accounting at dry and very thin wet columns."""

from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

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


class VisualFoamSegment(unittest.TestCase):
    source = dict(label='held-out-wet-1', from_world=[0, 2, 0], to_world=[0, -3, 0])
    entry = dict(position_m=[0, 0, 0])
    visual = dict(reason='depth_eligible', coarse_bed_height_m=-.75, visual_bed_height_m=-1.9)
    ground = dict(entity='bound-tile', distance=21.8, position=[0, -1.8, 0])
    args = SimpleNamespace(ray_top_m=20, ray_length_m=40)

    def test_entry_without_prior_collider_compares_both_beds_to_same_ground(self):
        client = Mock()
        client.call.side_effect = [{'hit': None}, {'hit': self.ground}]
        sample = audit.segment_observation(client, {}, self.args, self.source, self.entry,
                                           self.visual, {'bound-tile'})
        self.assertEqual(sample['status'], 'compared')
        self.assertEqual(sample['cooked_depth_m'], 1.8)
        self.assertAlmostEqual(sample['coarse_bed_minus_cooked_m'], 1.05)
        self.assertAlmostEqual(sample['visual_bed_minus_cooked_m'], -.1)
        self.assertEqual(client.call.call_count, 2)

    def test_collider_first_hit_excludes_segment_from_comparison(self):
        client = Mock()
        client.call.return_value = {'hit': {'distance': 1.0}}
        sample = audit.segment_observation(client, {}, self.args, self.source, self.entry,
                                           self.visual, {'bound-tile'})
        self.assertEqual(sample['status'], 'collider_at_or_before_water_entry')
        self.assertNotIn('cooked_depth_m', sample)
        self.assertEqual(client.call.call_count, 1)

    def test_no_water_entry_keeps_collider_hit_without_depth_claim(self):
        client = Mock()
        client.call.return_value = {'hit': {'distance': 1.0}}
        sample = audit.segment_observation(client, {}, self.args, self.source, None,
                                           {'reason':'no_entry'}, {'bound-tile'})
        self.assertEqual(sample['status'], 'no_water_entry')
        self.assertEqual(sample['first_collider_hit']['distance'], 1.0)
        self.assertNotIn('cooked_depth_m', sample)


if __name__ == '__main__':
    unittest.main()
