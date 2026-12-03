#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure imported hands and stage grip layers with the installed engine."""

import argparse
from pathlib import Path
import runpy
import sys

HAND = Path(__file__).resolve().parent
EXAMPLES = HAND / 'examples' / 'hand-grip'
COMMANDS = {
    'measure': 'measure_pose.py',
    'pose': 'author_measured_pose.py',
    'probe': 'probe_fingertip.py',
    'review': 'review_limits.py',
    'stage': 'author.py',
    'fit': 'fit_planar.py',
}


def main():
    parser = argparse.ArgumentParser(prog='poima-hand.cmd', description=__doc__)
    parser.add_argument('command', choices=COMMANDS,
                        help='Measure joints, author a pose, probe contact, review joint limits, stage a layer, or fit a grip.')
    parser.add_argument('arguments', nargs=argparse.REMAINDER, help='See the selected command with --help.')
    args = parser.parse_args()
    sys.path.insert(0, str(EXAMPLES))
    script = EXAMPLES / COMMANDS[args.command]
    sys.argv = [f'poima-hand.cmd {args.command}', *args.arguments, '--binary', str(HAND.parent / 'poima.exe')]
    runpy.run_path(str(script), run_name='__main__')


if __name__ == '__main__':
    main()
