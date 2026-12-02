#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise fixed windows with retained native clock rows and deterministic series."""

import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'performance'))
from memory_growth_windows import analyze, collect, load


class Windows(unittest.TestCase):
    def test_legacy_native_window_selection(self):
        report = load(ROOT / 'docs/evidence/performance-yard-reliability-native.json.gz')
        result = analyze(report, None, 'soak', 'play', 120, 1200, 2400, 100)
        self.assertEqual(result['tail_windows_with_samples'], 10)
        self.assertEqual(result['pre_tail_windows_with_samples'], 10)
        self.assertEqual(result['tail_drift']['private_commit_bytes']['delta_bytes'], 8790016)
        self.assertEqual(result['tail_drift']['private_commit_bytes']['median_pairwise_slope_bytes_per_minute'], 333824)
        self.assertIn('all harness operations mixed', result['clock'])

    def test_missing_window_blocks_drift_summary(self):
        rows = [dict(elapsed_seconds=t, private_commit_bytes=100, working_set_bytes=80)
                for t in (0, 10, 20, 35, 45, 50)]
        report = dict(format='poima.performance-yard.reliability.native', version=2, memory={'soak': rows})
        ready = analyze(report, None, 'soak', 'play', 10, 20, 60, 1)
        self.assertEqual(ready['tail_drift']['private_commit_bytes']['delta_bytes'], 0)
        rows.remove(rows[3])
        missing = analyze(report, None, 'soak', 'play', 10, 20, 60, 1)
        self.assertIsNone(missing['tail_drift'])
        self.assertEqual(missing['windows'][3]['samples'], 0)

    def test_original_phase_and_query_clock(self):
        witness = json.loads((ROOT / 'docs/evidence/memory-timeline-windows-native.json').read_text())
        samples, clock, exclusions = collect(witness['memory_report'], witness['phase_report'], 'probe', 'play')
        expected = [i for i, item in enumerate(witness['association']['assignments']) if item['phase']=='play']
        self.assertEqual([row for _, _, row in samples], [witness['memory_report']['samples'][i] for i in expected])
        self.assertGreater(exclusions['crosses_phase_boundary'], 0)
        self.assertIn('query clock', clock)
        self.assertEqual(sum(exclusions.values()) + len(samples), 7)


if __name__ == '__main__':
    unittest.main()
