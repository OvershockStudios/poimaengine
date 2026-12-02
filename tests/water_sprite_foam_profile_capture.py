#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Qualify foam phase, clipped sprite paths and omitted-profile compatibility."""

import argparse
import json
import math
from pathlib import Path
import tempfile
import traceback

from solar_lighting_contract import VALIDATION_FAILURES, VALIDATION_LAYER
from water_optics_capture import OPTICS, fresnel, intersect
from water_shore_foam_capture import ease, sample_noise
from water_sprite_capture import BURST, CAMERAS, CARDS, LENS, SITES, SIZE, SURFACE, TICK, WaterSpriteCapture, probes
from world_particles_contract import action, near_vector
from world_terrain_contract import file_hash
from world_water_contract import bed, uid


PROFILES = {'omitted': None, 'zero': dict(depth_m=2.4, opacity=0), 'enabled': dict(depth_m=2.4, opacity=.95)}
AMBIENT = (.35, .47, .56)
SUN = (1, .86, .7)
IRRADIANCE = [0.82*(ambient + 1.4*sun/math.pi) for ambient, sun in zip(AMBIENT, SUN, strict=True)]
FOCAL = SIZE[1]/(2*math.tan(math.radians(LENS['vertical_fov'])/2))


def camera_ray(pixel):
    unnormalized = ((pixel[0]+.5-SIZE[0]/2)/FOCAL, (SIZE[1]/2-pixel[1]-.5)/FOCAL, -1)
    scale = math.hypot(*unnormalized)
    return tuple(component/scale for component in unnormalized), scale


def coverage_at(x, z, distance, direction_y, tick, profile):
    if profile is None or profile['opacity'] == 0:
        return 0.
    fraction = (SURFACE-bed(x, z))/profile['depth_m']
    if fraction >= 1:
        return 0.
    footprint = distance/(FOCAL*abs(direction_y))
    phase = math.tau*(tick % 240)/240
    dx, dz = .22*math.cos(phase), .22*math.sin(phase)
    coarse = sample_noise(1.7*(x-10)+dx, 1.7*(z+4)+dz)
    fine = sample_noise(6.5*(z+4)-2*dx, 6.5*(x-10)-2*dz)
    coarse = .5+(coarse-.5)*(1-ease(.16,.60,footprint))
    fine = .5+(fine-.5)*(1-ease(.036,.15,footprint))
    breakup = ease(.26,.78,.7*coarse+.3*(1-abs(2*fine-1)))
    crest = .5+.5*math.cos(14*fraction+phase+1.8*(coarse-.5))
    return profile['opacity']*(1-ease(.1,1,fraction))*breakup*(.24+.76*ease(.36,.92,crest))


def compose(eye, ray, endpoint, rgba, tick, profile):
    # The fixture fits the affine terrain exactly. The left column is dry;
    # the other columns share a horizontal top and a single sloping bottom.
    span = intersect(eye, ray, (11, -20, -4), (14, SURFACE, -2), endpoint)
    lower, upper = span or (0., 0.)
    above_bed = eye[1]-bed(eye[0],eye[2])
    slope = ray[1]+.25*ray[0]-.125*ray[2]
    if slope > 0:
        lower = max(lower, -above_bed/slope)
    elif slope < 0:
        upper = min(upper, -above_bed/slope)
    else:
        assert above_bed > 0
    wet_m = max(0., upper-lower)
    surface_m = (SURFACE-eye[1])/ray[1]
    x, _, z = [origin + surface_m*axis for origin, axis in zip(eye, ray, strict=True)]
    exits_at_top = 0 < surface_m < endpoint and 11 < x < 14 and -4 < z < -2
    reflectance = fresnel(ray[1]) if exits_at_top else 0.
    coverage = coverage_at(x, z, surface_m, ray[1], tick, profile) if exits_at_top else 0.
    model = []
    for raw, scattering, extinction, foam in zip(
            rgba, OPTICS['scattered_radiance'], OPTICS['extinction_per_m'], IRRADIANCE, strict=True):
        clear = scattering + (1-reflectance)*(raw-scattering)*math.exp(-extinction*wet_m)
        through_foam = scattering+(foam-scattering)*math.exp(-extinction*wet_m)
        model.append(clear+coverage*(through_foam-clear))
    return dict(hdr=model, wet_m=wet_m, surface_m=surface_m, endpoint_m=endpoint,
                fresnel=reflectance, coverage=coverage, exits_at_top=exits_at_top)


class SpriteProfileCapture(WaterSpriteCapture):
    def world_call(self, method, **params):
        if method in ('world.water.plan', 'world.water.cook'):
            optics = dict(params['optics'])
            if self.profile is None:
                del optics['shore_foam']
            else:
                optics['shore_foam'] = self.profile
            params['optics'] = optics
        return super().world_call(method, **params)

    def observe(self, client, session, tick, camera, label, particles):
        sites = probes(camera)
        image = self.root/f'{label}-{camera}.bmp'
        result = client.call('runtime.capture', dict(session_id=session, tick=tick, camera=CAMERAS[camera][0],
            path=self.native(image), width=SIZE[0], height=SIZE[1], gpu=self.args.gpu, samples=1,
            lighting_path=self.args.lighting_path, capture_frames=2,
            scene_product_probes=[dict(x=x, y=y) for x, y in sites.values()]))
        assert result['hardware'] and result['capture_written'] and result['nvrhi_errors'] == 0, result
        diagnostic = result['render_diagnostics']
        optics = diagnostic['water_optics']
        assert result['tick'] == tick and result['frames_presented'] == 2 and optics['active']
        assert optics['follow_terrain'] and optics.get('sprites',False) is particles
        assert (optics['camera_submersion_m'] > .1) is (camera == 'water')
        if self.profile is None:
            assert 'shore_foam' not in optics
        else:
            assert optics['shore_foam']['active'] is (self.profile['opacity'] > 0)
        rows = dict(zip(sites, diagnostic['scene_products']['probes'], strict=True))
        self.measurements[label+'-'+camera] = dict(report=result, sha256=file_hash(image), probes=rows)
        return rows

    def run_profile(self, label):
        self.profile = PROFILES[label]
        revision = self.author()
        with self.owner(f'{label} empty') as (client, _):
            session = uid(7310)
            self.start_capture(client, session, revision, 7311)
            initial = self.observe(client, session, 0, 'water', 'initial', False)
            client.call('runtime.step', self.step(session, 0, TICK, 7312)['params'])
            empty = self.observe(client, session, TICK, 'water', 'empty', False)
            self.observe(client, session, TICK, 'air', 'empty', False)
        with self.owner(f'{label} live') as (client, _):
            session = uid(7313)
            self.start_capture(client, session, revision, 7314)
            step = self.step(session, 0, TICK, 7315)['params']
            step['inputs'] = [dict(entity=uid(2), actions=[action(BURST, pressed=True)])]
            client.call('runtime.step', step)
            live = self.observe(client, session, TICK, 'water', 'live', True)
            self.observe(client, session, TICK, 'air', 'live', True)
        self.measurements['reference'] = self.compare(initial, empty, live)

    def compare(self, initial, empty, live):
        eye = CAMERAS['water'][1]
        profile = None if self.args.stock else self.profile
        evidence = {}
        for site, order in SITES['water'].items():
            for frame in (initial, live):
                assert frame[site]['raw_hdr'] == empty[site]['raw_hdr']
                assert frame[site]['depth'] == empty[site]['depth']
            pixel = probes('water')[site]
            ray, scale = camera_ray(pixel)
            depth = empty[site]['depth']
            near, far = LENS['near'], LENS['far']
            opaque_m = scale*near/((1-depth)+depth*near/far)
            base = compose(eye, ray, opaque_m, empty[site]['raw_hdr'], TICK, profile)
            early = compose(eye, ray, opaque_m, initial[site]['raw_hdr'], 0, profile)
            near_vector(empty[site]['resolved_hdr'],base['hdr'],tolerance=.002)
            near_vector(initial[site]['resolved_hdr'],early['hdr'],tolerance=.002)
            prediction = base['hdr']
            sprites = []
            for name in order:
                center, color, alpha, _ = CARDS[name]
                endpoint_m = (eye[2]-center[2])*scale
                sprite = compose(eye, ray, endpoint_m, color, TICK, profile)
                assert endpoint_m < opaque_m, (site, endpoint_m, opaque_m)
                prediction = [(1-alpha)*b+alpha*s for b,s in zip(prediction,sprite['hdr'],strict=True)]
                sprites.append(sprite | dict(name=name))
            near_vector(live[site]['resolved_hdr'],prediction,tolerance=.002)
            if site == 'occluded':
                clipped_sprite_m = (eye[2]-CARDS[site][0][2])*scale
                assert base['surface_m'] < opaque_m < clipped_sprite_m, base
                assert empty[site]['resolved_hdr'] == live[site]['resolved_hdr'], site
            elif site in ('far', 'near'):
                assert all(sprite['coverage'] == 0 and not sprite['exits_at_top'] for sprite in sprites)
            else:
                assert sprites[0]['exits_at_top'] and sprites[0]['fresnel'] == 1
            if site in ('occluded','above') and profile and profile['opacity'] > 0:
                assert base['coverage'] > 0 and base['coverage'] != early['coverage'], base
                assert initial[site]['resolved_hdr'] != empty[site]['resolved_hdr'], site
            evidence[site] = dict(pixel=pixel, base=base, early=early, sprites=sprites,
                                  prediction=prediction, measured=live[site]['resolved_hdr'])
        return evidence


def compare_cases(cases, stock=None):
    frames = ('initial-water','empty-water','empty-air','live-water','live-air')
    def eq(a, b, key):
        assert a[key]['sha256'] == b[key]['sha256'], (key, a[key]['sha256'], b[key]['sha256'])
        assert a[key]['probes'] == b[key]['probes'], key

    for frame in frames:
        eq(cases['omitted'], cases['zero'], frame)
        if stock:
            for name in ('omitted','zero'):
                eq(cases[name],stock[name],frame)
        if stock and frame.endswith('-air'):
            eq(cases['enabled'],stock['enabled'],frame)
        if stock and frame.endswith('-water'):
            for label in ('far','near'):
                assert cases['enabled'][frame]['probes'][label] == stock['enabled'][frame]['probes'][label], (frame,label)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--windows-interop',action='store_true')
    parser.add_argument('--lighting-path',choices=('forward','deferred'),default='forward')
    parser.add_argument('--gpu',type=int,required=True)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--stock',action='store_true')
    modes.add_argument('--baseline',type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    args.sun, args.rough_reflection, args.solar_native_descriptor = True, False, None
    args.output.mkdir(parents=True,exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='water-sprite-foam-profile-',dir=args.output))
    evidence = dict(passed=False, stock=args.stock, gpu=args.gpu, lighting_path=args.lighting_path,
                    verifier_sha256=file_hash(Path(__file__)), executable_sha256=file_hash(args.binary), cases={})
    try:
        for label in PROFILES:
            output = root/label
            output.mkdir()
            fixture = SpriteProfileCapture(args,output)
            evidence['cases'][label] = dict(calls=fixture.calls, measurements=fixture.measurements)
            fixture.run_profile(label)
            logs = [call['wire']['stderr.log'] for call in fixture.calls if 'wire' in call]
            assert any(VALIDATION_LAYER in log for log in logs)
            assert all(all(marker not in log for marker in VALIDATION_FAILURES) for log in logs)
        stock = None
        if args.baseline:
            before = json.loads(args.baseline.read_bytes())
            assert before['passed'] and before['stock'] and before['verifier_sha256'] == evidence['verifier_sha256']
            assert (before['gpu'],before['lighting_path']) == (args.gpu,args.lighting_path)
            stock = {key: value['measurements'] for key,value in before['cases'].items()}
        compare_cases({key: value['measurements'] for key,value in evidence['cases'].items()},stock)
        evidence['passed'] = True
    except BaseException:
        evidence['failure'] = traceback.format_exc()
        raise
    finally:
        path = root/'evidence.json'
        path.write_text(json.dumps(evidence,indent=2,allow_nan=False)+'\n',encoding='utf-8')
        print(path)


if __name__ == '__main__':
    main()
