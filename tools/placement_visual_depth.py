#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare sampled opaque render depth with native vertical collider hits."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess

from placement_audit import (IDENTITY_FIELDS, RpcError, TransportError, WorldClient,
                             check, new_id, number, observe_sample, transform, valid_id)

DEPTH_CONVENTION = 'device depth [0,1], near 0, far/clear 1'


def parse_plan(plan):
    fields = {'format', 'camera', 'viewport', 'support_entities', 'above_m', 'below_m', 'samples'}
    check(isinstance(plan, dict) and set(plan) == fields, 'Invalid visual-depth plan fields.')
    check(plan['format'] == 'poima.placement-visual-depth-plan.v1', 'Unknown visual-depth plan format.')
    check(valid_id(plan['camera']), 'Expected a camera entity ID.')
    viewport = plan['viewport']
    check(isinstance(viewport, list) and len(viewport) == 2 and
          all(type(n) is int and 16 <= n <= 4096 for n in viewport), 'Invalid viewport dimensions.')
    supports = plan['support_entities']
    check(isinstance(supports, list) and 1 <= len(supports) <= 128 and all(map(valid_id, supports)) and
          len(set(supports)) == len(supports), 'Expected unique support entity IDs.')
    check(all(number(plan[k], .001, 5000) for k in ('above_m', 'below_m')), 'Invalid vertical ray distances.')
    samples = plan['samples']
    check(isinstance(samples, list) and 1 <= len(samples) <= 64, 'Expected 1 to 64 pixel samples.')
    names, pixels = set(), set()
    for sample in samples:
        check(isinstance(sample, dict) and {'name', 'pixel'} <= set(sample) <= {'name', 'pixel', 'isolated_control'},
              'Invalid pixel sample fields.')
        name, pixel = sample['name'], sample['pixel']
        check(isinstance(name, str) and 1 <= len(name) <= 80 and name not in names, 'Invalid or duplicate sample name.')
        check(isinstance(pixel, list) and len(pixel) == 2 and all(
            type(p) is int and 0 <= p < size for p, size in zip(pixel, viewport, strict=True)) and
            tuple(pixel) not in pixels, f'{name}: invalid or duplicate pixel.')
        names.add(name)
        pixels.add(tuple(pixel))
        if 'isolated_control' in sample:
            note = sample['isolated_control']
            check(isinstance(note, str) and 1 <= len(note.strip()) <= 240,
                  f'{name}: identify the isolated substrate-only view/control.')
    return plan


def unproject(pixel, depth, viewport, lens, camera):
    """Unproject a pixel center using the captured perspective camera."""
    near, far, fov = (lens[k] for k in ('near', 'far', 'vertical_fov'))
    check(0 < near < far < math.inf and 0 < fov < 180, 'Invalid perspective lens in capture.')
    check(isinstance(camera, list) and len(camera) == 16 and
          all(number(v, -1e6, 1e6) for v in camera), 'Invalid camera transform in capture.')
    width, height = viewport
    x, y = pixel
    z = near * far / (far - (far - near) * depth)
    focal = height / (2 * math.tan(math.radians(fov) / 2))
    return transform(camera, [(x + .5 - width / 2) * z / focal,
                              (height / 2 - y - .5) * z / focal, -z])


def samples_from_capture(client, guard, plan, capture):
    products = capture['render_diagnostics']['scene_products']
    check(products['available'] is True and products['depth_convention'] == DEPTH_CONVENTION,
          'Capture does not supply supported scene depth.')
    probes = products['probes']
    samples = plan['samples']
    check(len(probes) == len(samples), 'Native capture returned an unexpected probe count.')
    rows = []
    for sample, probe in zip(samples, probes, strict=True):
        check([probe['x'], probe['y']] == sample['pixel'], 'Native capture returned the wrong pixel.')
        row = dict(sample=sample, depth_probe=probe, visual_point_m=None, collider=None,
                   visual_minus_collision_y_m=None, status='inconclusive', reason=None)
        rows.append(row)
        if probe['surface_valid'] is False or probe['depth'] == 1:
            row['reason'] = 'no_opaque_surface_or_far_plane'
            continue
        check(probe['surface_valid'] is True and number(probe['depth'], 0, 1),
              'Native depth sample is invalid.')
        visual = unproject(sample['pixel'], probe['depth'], plan['viewport'], capture['lens'], capture['camera_world'])
        row['visual_point_m'] = visual
        physical_sample = dict(name=sample['name'], role='exposure', above_m=plan['above_m'],
                               below_m=plan['below_m'], min_up_normal=.001)
        hit = observe_sample(client, guard, visual, physical_sample, plan['support_entities'], [])
        row['collider'] = hit
        if hit['reason'] is not None:
            row['reason'] = hit['reason']
        elif 'isolated_control' not in sample:
            row['reason'] = 'rendered_surface_identity_ambiguous'
        else:
            row['status'] = 'measured_in_declared_isolation'
            row['visual_minus_collision_y_m'] = hit['signed_gap_m']
    return rows


def audit(client, plan, session, tick, capture_path, gpu=None):
    before = client.call('runtime.inspect', dict(session_id=session))
    identity = {key: before[key] for key in IDENTITY_FIELDS}
    guard = dict(session_id=session, tick=tick)
    check(all(identity[k] == v for k, v in guard.items()), 'Stale runtime observation.')
    width, height = plan['viewport']
    request = dict(guard, structure_revision=identity['structure_revision'],
                   material_revision=identity['material_revision'], camera=plan['camera'],
                   width=width, height=height, path=capture_path, samples=1, capture_frames=1,
                   reconstruction='none',
                   scene_product_probes=[dict(x=x, y=y) for x, y in (s['pixel'] for s in plan['samples'])])
    if gpu is not None:
        request['gpu'] = gpu
    capture = client.call('runtime.capture', request, timeout=60)
    expected = dict(guard, world_id=identity['world_id'], revision=identity['authored_revision'],
                    material_revision=identity['material_revision'], camera=plan['camera'],
                    width=width, height=height, source='runtime', hardware=True, samples=1,
                    capture_written=True, frames_presented=1, nvrhi_errors=0)
    check(all(capture.get(k) == v for k, v in expected.items()), 'Native capture identity or completion mismatch.')
    rows = samples_from_capture(client, guard, plan, capture)
    after = client.call('runtime.inspect', dict(session_id=session))
    check(all(after[k] == v for k, v in identity.items()), 'Runtime changed during visual-depth audit.')
    return dict(format='poima.placement-visual-depth-result.v1', runtime_before=before, runtime_after=after,
                capture_request=request, capture_reply=capture, samples=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('plan', type=Path)
    parser.add_argument('--world', required=True, help='Existing world path in the native executable’s path syntax')
    parser.add_argument('--output', type=Path, required=True, help='New directory for receipt, original capture and wire')
    parser.add_argument('--windows-interop', action='store_true', help='Translate the output capture path from WSL')
    parser.add_argument('--gpu', type=int)
    args = parser.parse_args()
    try:
        plan = parse_plan(json.loads(args.plan.read_bytes()))
        output = args.output.resolve()
        output.mkdir()
        path = output/'opaque.bmp'
        native_path = str(path)
        if args.windows_interop:
            native_path = subprocess.check_output(['wslpath', '-aw', native_path], text=True).strip()
        binary = args.binary.resolve()
        with binary.open('rb') as stream:
            sha256 = hashlib.file_digest(stream, 'sha256').hexdigest()
        with WorldClient.open(binary, args.world, trace_directory=output/'wire') as client:
            authored = client.call('world.inspect')
            session = new_id()
            started = client.call('runtime.start', dict(session_id=session, revision=authored['revision']))
            try:
                report = audit(client, plan, session, started['tick'], native_path, args.gpu)
            finally:
                client.call('runtime.stop', dict(session_id=session))
        check(path.is_file(), 'Native capture is missing from the output directory.')
        with path.open('rb') as image:
            report['capture_sha256'] = hashlib.file_digest(image, 'sha256').hexdigest()
        report['executable_sha256'] = sha256
        (output/'visual-depth.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    except (OSError, ValueError, KeyError, RpcError, TransportError, subprocess.CalledProcessError) as error:
        parser.exit(2, f'Visual-depth audit failed: {error}\n')


if __name__ == '__main__':
    main()
