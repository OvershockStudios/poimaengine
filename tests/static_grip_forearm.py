#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare the player-relative proximal forearm before and after reparenting the marker."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import time

from imported_character_contract import point
from runtime_foot_planting import inverse_rigid_point
from static_hand_grip import (BODY, CAMERAS, FINGERS, FOREARM, FOREARM_LENGTH, GripRun, ITEM,
    ITEM_OFFSET, PALM, RIG, WRIST, WRIST_HEIGHT, configure, id_request, native, node, transform)

# Each control selects the same authored finger weight, including the
# interrupted opening. The wrist and body keep their original base motion.
COMMANDS = {1: (1, 12), 13: (0, 16), 17: (1, 6), 23: (0, 8)}
ACTORS = [node(RIG, BODY), node(RIG, WRIST), PALM, ITEM, *[node(RIG, i) for i in FINGERS]]


def sample(run):
    camera_id = CAMERAS['player']
    rows = run.read('runtime.observe', ids=[camera_id, FOREARM, *ACTORS], entity_fields=['world_matrix'])
    matrices = {row['id']: row['state']['world_matrix'] for row in rows['entities']}
    camera = matrices[camera_id]
    forearm = matrices[FOREARM]
    body = matrices[node(RIG, BODY)]
    wrist_origin = matrices[node(RIG, WRIST)][12:15]
    proximal = inverse_rigid_point(camera, point(forearm, [0, -.5, 0]))
    proximal_target = inverse_rigid_point(camera, point(body, [0, WRIST_HEIGHT - FOREARM_LENGTH, 0]))
    distal = inverse_rigid_point(camera, point(forearm, [0, .5, 0]))
    wrist = inverse_rigid_point(camera, wrist_origin)
    expected_axis = [a - b for a, b in zip(wrist, proximal_target, strict=True)]
    forearm_axis = [a - b for a, b in zip(distal, proximal, strict=True)]
    cosine = math.fsum(a * b for a, b in zip(expected_axis, forearm_axis, strict=True))
    cosine /= math.hypot(*expected_axis) * math.hypot(*forearm_axis)
    angle = math.degrees(math.acos(max(-1, min(1, cosine))))
    return dict(tick=run.tick, matrices=matrices, proximal_camera_m=proximal,
        proximal_target_in_camera_m=proximal_target, proximal_error_m=math.dist(proximal, proximal_target),
        wrist_seam_error_m=math.dist(distal, wrist), forearm_angle_error_deg=angle,
        **run.anchor_alignment())


def take(args, label, legacy):
    session = native.Session(args.output / label)
    observed, captures = [], {}
    try:
        revision, _ = configure(session, motion=args.gpu is not None, wrist_owned_forearm=legacy)
        owner = id_request()
        session.rpc('runtime.start', dict(session_id=owner, revision=revision))
        session.rpc('runtime.attachment.apply', dict(session_id=owner, request_id=id_request(),
            expected_tick=0, expected_structure_revision=0, commands=[dict(entity=ITEM, mode='snap',
                anchor=node(RIG, WRIST), offset=transform(ITEM_OFFSET))]))
        run = GripRun(session, owner)
        for tick in range(31):
            if tick:
                run.step(1, *COMMANDS.get(tick, ()))
            observed.append(sample(run))
            if args.gpu is not None:
                for camera in ('player', 'oblique'):
                    filename = f'tick-{tick:03d}'
                    captures[f'{filename}-{camera}'] = run.capture(session.directory, args.gpu, filename,
                        camera, width=480, height=270, reuse_renderer=True)
                if tick in (0, 12):
                    for camera in ('front', 'side', 'top'):
                        captures[f'{filename}-{camera}'] = run.capture(session.directory, args.gpu,
                            filename, camera, reuse_renderer=True)
        if args.gpu is not None:
            session.rpc('runtime.capture.release', dict(session_id=owner))
        session.rpc('runtime.stop', dict(session_id=owner))
    finally:
        session.close()
    return dict(observations=observed, captures=captures)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--gpu', type=int)
    args = parser.parse_args()
    args.output.mkdir()
    native.ARGS, native.DEADLINE = args, time.monotonic() + 450
    native.MAX_CALLS = 600
    report = dict(passed=False, binary_sha256=hashlib.sha256(args.binary.read_bytes()).hexdigest())
    try:
        baseline = report['wrist_owned'] = take(args, 'wrist-owned', True)
        fixed = report['body_owned'] = take(args, 'body-owned', False)
        for before, after in zip(baseline['observations'], fixed['observations'], strict=True):
            assert before['tick'] == after['tick']
            for entity in [CAMERAS['player'], *ACTORS]:
                assert before['matrices'][entity] == after['matrices'][entity]
            assert after['wrist_seam_error_m'] < 1e-10 and before['wrist_seam_error_m'] < 1e-10
            assert after['proximal_error_m'] < 1e-10 and after['forearm_angle_error_deg'] < 1e-5
            expected_swing = 2 * FOREARM_LENGTH * math.sin(math.radians(before['forearm_angle_error_deg']) / 2)
            assert math.isclose(before['proximal_error_m'], expected_swing, abs_tol=1e-10)
        assert baseline['observations'][0]['proximal_error_m'] > .060
        assert baseline['observations'][12]['proximal_error_m'] > .034
        report['largest_proximal_error_mm'] = {
            label: 1000 * max(row['proximal_error_m'] for row in report[label]['observations'])
            for label in ('wrist_owned', 'body_owned')}
        report['passed'] = True
    except BaseException as exc:
        report['failure'] = repr(exc)
        raise
    finally:
        report.update(owners=native.REPORT['owners'], rpc_count=len(native.REPORT['calls']))
        (args.output / 'report.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
