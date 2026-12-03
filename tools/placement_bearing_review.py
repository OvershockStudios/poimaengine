#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Project native prop bearing rays and compare them with isolated opaque depth."""

import argparse
import hashlib
import json
import math
from pathlib import Path

from placement_audit import check
from placement_visual_depth import parse_plan

# Join only coincident footprints, to within numeric noise across native
# raycasts. Height agreement independently catches changed collision.
FOOTPRINT_EPSILON_M = .00001
COLLIDER_EPSILON_M = .0001


def project(point, camera, lens, viewport):
    delta = [point[i] - camera[12+i] for i in range(3)]
    x, y, z = [sum(delta[i]*camera[4*a+i] for i in range(3)) for a in range(3)]
    depth = -z
    if not lens['near'] <= depth < lens['far']:
        return None
    width, height = viewport
    focal = height/(2*math.tan(math.radians(lens['vertical_fov'])/2))
    pixel = [math.floor(width/2 + x*focal/depth), math.floor(height/2 - y*focal/depth)]
    return pixel if all(0 <= p < size for p, size in zip(pixel, viewport, strict=True)) else None


def report_identity(report):
    fields = ('world_id', 'tick', 'authored_revision', 'current_authored_revision',
              'structure_revision', 'material_revision', 'content_sha256')
    return {key: report['runtime_before'][key] for key in fields} | {
        'executable_sha256': report['executable_sha256'],
    }


def review(audit, reference, *, reference_comparison=False):
    check(audit['format'] == 'poima.placement-audit-result.v1', 'Expected a native placement audit.')
    check(reference['format'] == 'poima.placement-visual-depth-result.v1', 'Expected a native visual depth report.')
    physical_identity = report_identity(audit)
    visual_identity = report_identity(reference)
    check(physical_identity['world_id'] == visual_identity['world_id'],
          'Physical audit and rendered reference belong to different world IDs.')
    crossed = [key for key in physical_identity if key != 'executable_sha256' and
               physical_identity[key] != visual_identity[key]]
    check(reference_comparison or not crossed,
          f'Recorded state differs ({", ".join(crossed)}). Use --reference-comparison for a hypothetical comparison.')
    capture = reference['capture_reply']
    viewport = [capture['width'], capture['height']]
    usable = [row for row in reference['samples'] if row['status'] == 'measured_in_declared_isolation']
    rows, pixels, support = [], {}, set()
    above = below = .001
    for target in audit['targets']:
        for ray in target['samples']:
            sample = ray['sample']
            if sample['role'] != 'contact':
                continue
            check(len(rows) < 64, 'Review at most 64 bearing witnesses at once.')
            name = f"{target['entity']}/{sample['name']}"
            output = dict(entity=target['entity'], sample=sample['name'], bearing_point_m=ray['world_point'],
                          suggested_pixel=None, collision_gap_m=ray['signed_gap_m'],
                          visual_gap_m=None, render_witness=None, status='inconclusive', reason=None)
            rows.append(output)
            if ray['signed_gap_m'] is None:
                output['reason'] = 'no_qualified_bearing_collider'
                continue
            hit = ray['reply']['hit']
            pixel = project(hit['position'], capture['camera_world'], capture['lens'], viewport)
            output['suggested_pixel'] = pixel
            if pixel is not None:
                support.add(hit['entity'])
                above = max(above, sample['above_m'])
                below = max(below, sample['below_m'])
                pixels.setdefault(tuple(pixel), dict(name=f'bearing pixel {len(pixels)+1}', pixel=pixel))
            point = ray['world_point']
            matches = []
            for visual in usable:
                ref_hit = visual['collider']['reply']['hit']
                if (ref_hit['entity'] != hit['entity'] or ref_hit['surface'] != hit['surface'] or
                        abs(ref_hit['position'][1] - hit['position'][1]) > COLLIDER_EPSILON_M or
                        math.dist(ref_hit['normal'], hit['normal']) > .001):
                    continue
                v = visual['visual_point_m']
                offset = math.hypot(v[0]-point[0], v[2]-point[2])
                if offset <= FOOTPRINT_EPSILON_M:
                    matches.append((offset, visual))
            if not matches:
                output['reason'] = 'no_coincident_isolated_render_witness'
                continue
            offset, visual = min(matches, key=lambda match: match[0])
            gap = point[1] - visual['visual_point_m'][1]
            status = ('clearance' if gap > sample['max_clearance_m'] else
                      'embedded' if gap < -sample['max_embed_m'] else 'supported')
            output.update(visual_gap_m=gap, status=status,
                          render_witness=dict(sample=visual['sample']['name'], pixel=visual['sample']['pixel'],
                                              horizontal_error_m=offset))
    plan = None
    if pixels:
        plan = parse_plan(dict(format='poima.placement-visual-depth-plan.v1', camera=capture['camera'],
            viewport=viewport, support_entities=sorted(support), above_m=above, below_m=below,
            samples=list(pixels.values())))
    return dict(format='poima.placement-bearing-review.v1', samples=rows, suggested_plan=plan,
                physical_identity=physical_identity, visual_reference_identity=visual_identity,
                comparison_mode=('hypothetical_reference_comparison' if reference_comparison else
                                 'matching_recorded_state'),
                differing_state_fields=crossed, gap_basis='relative_to_supplied_rendered_reference',
                visual_capture_sha256=reference['capture_sha256'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audit', type=Path, help='Native physical placement audit JSON')
    parser.add_argument('reference', type=Path, help='Native visual-depth report from the isolated substrate view')
    parser.add_argument('--reference-comparison', action='store_true',
                        help='Compare differing recorded states of the same world as a hypothetical.')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    try:
        audit_bytes = args.audit.read_bytes()
        reference_bytes = args.reference.read_bytes()
        audit, reference = map(json.loads, (audit_bytes, reference_bytes))
        result = review(audit, reference, reference_comparison=args.reference_comparison)
        result.update(audit_report_sha256=hashlib.sha256(audit_bytes).hexdigest(),
                      visual_report_sha256=hashlib.sha256(reference_bytes).hexdigest())
        with args.output.open('x', encoding='utf-8') as stream:
            json.dump(result, stream, indent=2, allow_nan=False)
            stream.write('\n')
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f'Bearing review failed: {error}\n')


if __name__ == '__main__':
    main()
