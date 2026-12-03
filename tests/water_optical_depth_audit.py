#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise receipt classification, exact pixel joins and scope guards."""

from copy import deepcopy
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from water_optical_depth_audit import analyze


POINT = dict(x=50, y=25)
REQUEST = dict(session_id='session', tick=3, camera='camera', path='frame.bmp', width=101,
               height=51, samples=1, capture_frames=1, scene_product_probes=[POINT])
SCENE = dict(POINT, depth=80/99, surface_valid=True)
RAY = dict(POINT, scope='gpu_primary_visibility_segment', active=True, endpoint='opaque',
           direction=[0,0,-1], limit_m=5, water_m=2,
           first_interface=dict(kind='grid', direction='enter', distance_m=3, water_before_m=0))
PACKET = dict(capture_request=REQUEST, provenance=dict(frame_sha256='0'*64),
    capture_reply=dict(REQUEST, source='runtime', hardware=True, capture_written=True, nvrhi_errors=0,
        frames_presented=1, world_id='world', revision=2, material_revision=0, build_version='test', gpu='test',
        lens=dict(near=1,far=100,vertical_fov=55),
        camera_world=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],
        render_diagnostics=dict(scene_products=dict(available=True,
            depth_convention='device depth [0,1], near 0, far/clear 1',
            probes=[SCENE], water_rays=[RAY]))))


def result(*, scene=None, ray=None, pixels=None):
    packet = deepcopy(PACKET)
    products = packet['capture_reply']['render_diagnostics']['scene_products']
    if scene is not None:
        products['probes'][0].update(scene)
    if ray is not None:
        products['water_rays'][0].update(ray)
    if pixels is not None:
        packet['witness_pixels'] = pixels
    return analyze(packet)['rows'][0]


def main():
    entry = result()
    assert entry['status'] == 'entry_before_opaque' and math.isclose(entry['entry_minus_opaque_m'],-2)
    assert result(ray={'first_interface':dict(direction='enter',distance_m=5)})['status'] == 'entry_at_opaque_within_tolerance'
    assert result(ray={'first_interface':dict(direction='enter',distance_m=5.1)})['status'] == 'interface_beyond_optical_limit'
    assert result(ray={'limit_m':5.1})['status'] == 'opaque_limit_disagrees'
    assert result(ray={'direction':[.1,0,-.995]})['status'] == 'ray_direction_disagrees'
    assert result(ray={'first_interface':None})['status'] == 'wet_without_selected_interface'
    assert result(ray={'water_m':0,'first_interface':None})['status'] == 'dry_segment'
    assert result(scene={'depth':1,'surface_valid':False}, ray={'endpoint':'sky_limit'})['status'] == 'entry_before_sky_limit'
    assert result(scene={'depth':1,'surface_valid':False})['status'] == 'depth_endpoint_disagrees'
    assert result(pixels=[[51,25]])['status'] == 'pixel_not_probed'
    packet = deepcopy(PACKET)
    packet['capture_reply']['tick'] += 1
    try:
        analyze(packet)
    except ValueError as error:
        assert 'tick' in str(error)
    else:
        raise AssertionError('Mismatched tick accepted.')


if __name__ == '__main__':
    main()
