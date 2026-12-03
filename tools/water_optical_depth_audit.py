#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare opaque depth and native primary optical entry in one capture receipt."""

import argparse
import hashlib
import json
import math
from pathlib import Path

from placement_visual_depth import DEPTH_CONVENTION, unproject
from placement_audit import check, number


def analyze(packet):
    request, capture = packet['capture_request'], packet['capture_reply']
    for key in ('session_id', 'tick', 'camera', 'path', 'width', 'height'):
        check(request[key] == capture[key], f'Capture receipt does not match requested {key}.')
    check(capture['source'] == 'runtime' and capture['hardware'] is True and
          capture['capture_written'] is True and capture['nvrhi_errors'] == 0 and
          request['samples'] == capture['samples'] == 1 and
          request.get('capture_frames', 2) == capture['frames_presented'] and
          capture['frames_presented'] >= 1 and request.get('reconstruction', 'none') == 'none',
          'Expected a completed single-sample, unreconstructed runtime capture.')
    products = capture['render_diagnostics']['scene_products']
    check(products['available'] is True and products['depth_convention'] == DEPTH_CONVENTION,
          'Expected native device-depth scene products.')
    requested = [(p['x'], p['y']) for p in request['scene_product_probes']]
    check(len(requested) == len(set(requested)) <= 64, 'Capture pixels must be unique and bounded.')
    scene = products['probes']
    rays = products.get('water_rays', [])
    check(requested == [(p['x'], p['y']) for p in scene], 'Opaque depth probe order differs from capture request.')
    check(not rays or requested == [(p['x'], p['y']) for p in rays],
          'Optical ray order differs from capture request.')
    pixels = [tuple(p) for p in packet.get('witness_pixels', requested)]
    check(1 <= len(pixels) == len(set(pixels)) <= 64 and all(len(p) == 2 and
          type(p[0]) is int and type(p[1]) is int and
          0 <= p[0] < capture['width'] and 0 <= p[1] < capture['height'] for p in pixels),
          'Expected 1–64 distinct in-viewport witness pixels.')
    observations = {xy: (probe, rays[i] if rays else None)
                    for i, (xy, probe) in enumerate(zip(requested, scene, strict=True))}
    rows = [compare(xy, *observations.get(xy, (None, None)), capture) for xy in pixels]
    return dict(format='poima.water-optical-depth-audit.v1',
                capture_identity={k: capture[k] for k in ('world_id', 'revision', 'material_revision',
                    'session_id', 'tick', 'camera', 'camera_world', 'lens', 'width', 'height',
                    'frames_presented', 'build_version', 'gpu')},
                # External identities must be recorded by the capture owner.
                input_provenance=packet['provenance'], rows=rows)


def compare(pixel, scene, water, capture):
    row = dict(pixel=pixel, opaque_probe=scene, optical_probe=water, opaque_distance_m=None,
               entry_minus_opaque_m=None, status='unavailable')
    if scene is None:
        row['status'] = 'pixel_not_probed'
        return row
    viewport = [capture['width'], capture['height']]
    camera, lens = capture['camera_world'], capture['lens']
    eye = camera[12:15]
    depth = scene['depth']
    check(number(depth, 0, 1), f'{pixel}: invalid device depth.')
    has_opaque_depth = scene['surface_valid'] is True and depth < 1
    if has_opaque_depth:
        point = unproject(pixel, depth, viewport, lens, camera)
        row['opaque_distance_m'] = math.dist(eye, point)
    if water is None or water['active'] is False:
        row['status'] = 'optical_probe_missing' if water is None else 'water_composite_inactive'
        return row
    check(water['active'] is True and water['scope'] == 'gpu_primary_visibility_segment' and
          number(water['limit_m'], 0, 1e8) and number(water['water_m'], 0, water['limit_m']+.002),
          f'{pixel}: invalid native primary optical segment.')
    if (water['endpoint'] == 'opaque') != has_opaque_depth:
        row['status'] = 'depth_endpoint_disagrees'
        return row
    check(water['endpoint'] in ('opaque', 'sky_limit'), f'{pixel}: invalid native optical endpoint.')
    ray = [p-e for p,e in zip(unproject(pixel, .5, viewport, lens, camera), eye, strict=True)]
    norm = math.hypot(*ray)
    if math.dist((v/norm for v in ray), water['direction']) > 2e-5:
        row['status'] = 'ray_direction_disagrees'
        return row
    # Conservative one-step float32 device depth envelope, plus a small
    # floor for float32 camera and water ray math.
    tolerance = .002
    if has_opaque_depth:
        distances = [math.dist(eye, unproject(pixel, min(1,max(0,depth+d)), viewport, lens, camera))
                     for d in (-2**-23, 2**-23)]
        opaque = row['opaque_distance_m']
        tolerance += max(abs(d-opaque) for d in distances)
        if abs(water['limit_m']-opaque) > tolerance:
            row['status'] = 'opaque_limit_disagrees'
            return row
    row['comparison_tolerance_m'] = tolerance
    interface = water['first_interface']
    if interface is None:
        row['status'] = 'wet_without_selected_interface' if water['water_m'] > 0 else 'dry_segment'
        return row
    distance = interface['distance_m']
    check(number(distance, 0, 1e8) and interface['direction'] in ('enter', 'exit'),
          f'{pixel}: invalid native optical interface.')
    if distance > water['limit_m'] + tolerance:
        row['status'] = 'interface_beyond_optical_limit'
    elif interface['direction'] == 'exit':
        row['status'] = 'exit_first'
    elif not has_opaque_depth:
        row['status'] = 'entry_before_sky_limit'
    else:
        gap = distance - row['opaque_distance_m']
        row.update(entry_minus_opaque_m=gap, status=('entry_before_opaque' if gap < -tolerance else
                    'entry_at_opaque_within_tolerance' if gap <= tolerance else
                    'entry_beyond_opaque_disagrees'))
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet', type=Path, help='Saved capture request, native receipt and provenance JSON')
    parser.add_argument('--frame', type=Path, required=True, help='Original captured BMP')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    try:
        source = args.packet.read_bytes()
        packet = json.loads(source)
        with args.frame.open('rb') as frame:
            digest = hashlib.file_digest(frame, 'sha256').hexdigest()
        check(digest == packet['provenance']['frame_sha256'], 'Capture BMP does not match the recorded SHA-256.')
        result = analyze(packet)
        result['packet_sha256'] = hashlib.sha256(source).hexdigest()
        with args.output.open('x', encoding='utf-8') as output:
            json.dump(result, output, indent=2, allow_nan=False)
            output.write('\n')
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f'Optical depth audit failed: {error}\n')


if __name__ == '__main__':
    main()
