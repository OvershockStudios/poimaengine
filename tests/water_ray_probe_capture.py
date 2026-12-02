#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check primary GPU water rays against the independent cell-slab oracle."""
import argparse
import json
import math
import os
from pathlib import Path
import tempfile
import traceback

from water_optics_capture import (
    CAMERA, EYE, SITES, SURFACES, WaterOpticsContract, bed, cell_center,
    intersect, oracle, sightline,
)
from world_terrain_contract import CAPTURE_SIZE, file_hash
from world_water_contract import near, success, uid
from poima_client import RpcError


def enable_probe(windows_interop):
    os.environ['POIMA_WATER_RAY_PROBES'] = '1'
    if windows_interop:
        os.environ['WSLENV'] = ':'.join(filter(None, (os.environ.get('WSLENV'), 'POIMA_WATER_RAY_PROBES')))


def unavailable(fixture):
    enable_probe(fixture.args.windows_interop)
    with fixture.owner('unavailable') as (client, _):
        catalog = client.call('world.describe', {'view': 'catalog'})
        assert 'capture_diagnostics' not in catalog['sections'], catalog
        try:
            client.call('world.describe', {'view': 'section', 'name': 'capture_diagnostics'})
        except RpcError as error:
            assert error.code == -32602 and 'capture_diagnostics' in error.message, error
        else:
            raise AssertionError('Default build exposed the developer diagnostic')


def capture(fixture, revision, enabled):
    if enabled:
        enable_probe(fixture.args.windows_interop)
    label = 'probe-on' if enabled else 'probe-off'
    result = []
    with fixture.owner(label) as (client, _):
        session = uid(6523)
        discovery = client.call('world.describe', {'view': 'section', 'name': 'capture_diagnostics'})
        feature = discovery['sections']['capture_diagnostics']['water_rays']
        assert feature['scope'] == 'gpu_primary_visibility_segment', feature
        assert feature['result_path'] == 'render_diagnostics.scene_products.water_rays', feature
        assert feature['process_opt_in'] == {'variable': 'POIMA_WATER_RAY_PROBES', 'value': '1'}, feature
        assert feature['requirements'] == {
            'scene_product_probes': {'minItems': 1, 'maxItems': 64}, 'samples': 1,
            'reconstruction': 'none', 'profile': False, 'profiler_trace': False,
        }, feature
        client.call('runtime.start', fixture.start(session, revision)['params'])
        for tick in (0, 2):
            if tick:
                fixture.advance(client, session, tick, 6525)
            path = fixture.root / f'{label}-{tick}.bmp'
            params = dict(session_id=session, tick=tick, camera=CAMERA, path=fixture.native(path),
                width=CAPTURE_SIZE[0], height=CAPTURE_SIZE[1], gpu=fixture.args.gpu,
                lighting_path=fixture.args.lighting_path, samples=1, capture_frames=2,
                scene_product_probes=[dict(x=x, y=y) for x, y in SITES])
            if enabled and tick == 2:
                bad_path = fixture.root / 'rejected-profile.bmp'
                try:
                    client.call('runtime.capture', params | dict(path=fixture.native(bad_path), profile=True))
                except RpcError as error:
                    assert error.code == -32020 and 'require unreconstructed, untimed capture' in error.message, error
                else:
                    raise AssertionError('Profiled water ray capture unexpectedly succeeded')
                assert not bad_path.exists()
            row = client.call('runtime.capture', params)
            fixture.measurements[f'{label}-{tick}'] = dict(report=row, sha256=file_hash(path))
            assert row['hardware'] and row['capture_written'] and row['nvrhi_errors'] == 0, row
            assert row['frames_presented'] == 2 and row['tick'] == tick, row
            result.append(fixture.measurements[f'{label}-{tick}'])
        if enabled:
            no_probes = fixture.root / 'after-probed-capture.bmp'
            row = client.call('runtime.capture',
                              params | dict(path=fixture.native(no_probes), scene_product_probes=[]))
            fixture.measurements['no-probes-after-opt-in'] = dict(report=row, sha256=file_hash(no_probes))
            assert 'water_rays' not in row['render_diagnostics']['scene_products']
    return result


def checks(before, after):
    observed = []
    for tick, off, on in zip((0, 2), before, after, strict=True):
        assert off['sha256'] == on['sha256'], (off['sha256'], on['sha256'])
        a = off['report']['render_diagnostics']['scene_products']
        b = on['report']['render_diagnostics']['scene_products']
        assert 'water_rays' not in a and a == {k: v for k, v in b.items() if k != 'water_rays'}
        for xy, scene, water in zip(SITES, a['probes'], b['water_rays'], strict=True):
            assert (water['x'], water['y']) == xy and water['active']
            assert water['scope'] == 'gpu_primary_visibility_segment'
            ray, _ = sightline(xy)
            assert math.dist(ray, water['direction']) < 2e-5, (xy, ray, water)
            expected = oracle(xy, scene['raw_hdr'], scene['depth'], tick)
            near(water['limit_m'], expected['distance'], .01)
            near(water['water_m'], expected['water_length_m'], .002)
            assert water['endpoint'] == ('opaque' if scene['depth'] < 1 else 'sky_limit')
            hit = water['first_interface']
            if expected['interfaces']:
                assert hit['kind'] == 'grid'
                assert hit['direction'] == ('enter' if ray[1] < 0 else 'exit'), (xy, hit)
                tops, spans = [], []
                for (x, z), top in SURFACES.items():
                    if (x, z) == (0, 1):
                        top += tick * .25
                    x0, z0 = 10 + x, -4 + z
                    t = (top - EYE[1]) / ray[1]
                    xp, zp = EYE[0] + ray[0] * t, EYE[2] + ray[2] * t
                    if 0 <= t < expected['distance'] and x0 < xp < x0 + 1 and z0 < zp < z0 + 1:
                        tops.append(t)
                    span = intersect(EYE, ray, (x0, bed(*cell_center((x, z))), z0),
                                     (x0 + 1, top, z0 + 1), expected['distance'])
                    if span:
                        spans.append(span)
                first = min(tops)
                near(hit['distance_m'], first, .002)
                near(hit['water_before_m'], sum(max(0, min(first, end) - start)
                     for start, end in spans), .002)
                observed.append(hit['direction'])
            else:
                assert hit is None, (tick, xy, water, expected)
                observed.append('wet_without_interface' if water['water_m'] > .002 else 'dry')
    assert {'enter', 'exit', 'wet_without_interface', 'dry'} <= set(observed), observed
    return {label: observed.count(label) for label in set(observed)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--gpu', type=int, default=0)
    parser.add_argument('--lighting-path', choices=('forward', 'deferred'), default='forward')
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--expect-unavailable', action='store_true', help='Check discovery in a build with the option off.')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    assert 'POIMA_WATER_RAY_PROBES' not in os.environ
    root = Path(tempfile.mkdtemp(prefix='water-ray-native-', dir=args.output))
    fixture = WaterOpticsContract(args, root)
    evidence = dict(passed=False, cli_sha256=file_hash(args.binary), calls=fixture.calls,
                    measurements=fixture.measurements)
    try:
        pin, revision = fixture.author()
        revision = success(fixture.world_calls(fixture.transaction(revision, 6522,
            dict(op='water.set', asset=pin)))[0])['revision']
        if args.expect_unavailable:
            unavailable(fixture)
        else:
            evidence['classification_counts'] = checks(capture(fixture, revision, False),
                                                       capture(fixture, revision, True))
        errors = ('VUID-', 'Validation Error', 'Validation Warning', 'SYNC-HAZARD')
        for call in fixture.calls:
            if 'wire' in call:
                assert not any(error in call['wire']['stderr.log'] for error in errors), call
        evidence['passed'] = True
    except BaseException:
        evidence['failure'] = traceback.format_exc()
        raise
    finally:
        path = root / 'evidence.json'
        path.write_text(json.dumps(evidence, indent=2, allow_nan=False) + '\n', encoding='utf-8')
        print(path)


if __name__ == '__main__':
    main()
