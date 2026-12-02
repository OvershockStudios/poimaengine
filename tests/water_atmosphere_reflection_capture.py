#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare matched clear-sky directions and isolated water terms on Vulkan."""
import argparse
import json
import math
from pathlib import Path
import tempfile
import traceback

from copy import copy

from atmosphere_capture import PROFILE, SUN
from height_fog_capture import environment
from sky_capture import rotation
from water_offshore_capture import rough_response
from water_optics_capture import CAMERA, WaterOpticsContract, fresnel, sightline
from world_particles_contract import transform
from world_terrain_contract import CAPTURE_SIZE, file_hash
from world_water_contract import component, success, uid

SURFACE = 5.4
EYE = [25., SURFACE + .35, -3.15]
WATER_PIXELS = [(x, y) for x in (264, 320, 376) for y in (195, 222, 262)]
SKY_PIXELS = [(x, CAPTURE_SIZE[1] - 1 - y) for x, y in WATER_PIXELS]
EXTINCTION = [.24, .32, .40]
FEATURE = 'water_atmosphere_reflection'


def difference(a, b):
    return [x - y for x, y in zip(a, b, strict=True)]


class ReflectionContract(WaterOpticsContract):
    def edit(self, revision, *ops):
        self.request += 1
        return success(self.world_calls(self.transaction(revision, self.request, *ops))[0])['revision']

    def lighting(self, revision, sunset_yaw, reflection, gain):
        lighting = environment()
        lighting['sky'].update(zenith=[0]*3, horizon=[0]*3, ground=[0]*3, sun=uid(5))
        lighting['atmosphere'] = PROFILE
        if reflection is not None:
            lighting['atmosphere'] = PROFILE | dict(water_reflection=reflection)
        lighting['ibl'] = dict(enabled=True, diffuse_intensity=0., specular_intensity=gain)
        return self.edit(revision, component(uid(4), 'LightingEnvironment', lighting),
            component(uid(5), 'Light', SUN),
            component(uid(5), 'Transform', transform([0, 0, 0], rotation(sunset_yaw, 3))))

    def water(self, revision, roughness=None, bulk=0.):
        optics = dict(extinction_per_m=EXTINCTION, scattered_radiance=[bulk]*3, follow_terrain=True,
            offshore=dict(edge='max_x', surface_height_m=SURFACE, depth_m=16.))
        if roughness is not None:
            optics['reflection_roughness'] = roughness
        params = self.water_parameters | dict(revision=revision, exchanges=[], optics=optics)
        pin = self.world_call('world.water.plan', **params)['plan_sha256']
        self.world_call('world.water.cook', **params, expected_plan_sha256=pin)
        return self.edit(revision, dict(op='water.set', asset=pin))

    def frame(self, revision, label, enabled, retained=False):
        if self.args.gpu is None:
            return None
        path = self.root / f'{label}.bmp'
        self.request += 1
        session = uid(self.request)
        contract = self
        if retained:
            contract = copy(self)
            contract.args = argparse.Namespace(**(vars(self.args) | dict(binary=self.args.retained)))
        with contract.owner(label) as (client, _):
            client.call('runtime.start', self.start(session, revision)['params'])
            state = client.call('runtime.lighting', dict(session_id=session, tick=0))
            assert 'solar_lighting' not in state, state
            report = client.call('runtime.capture', dict(session_id=session, tick=0, camera=CAMERA,
                path=self.native(path), width=CAPTURE_SIZE[0], height=CAPTURE_SIZE[1], gpu=self.args.gpu,
                lighting_path=self.args.lighting_path, samples=1, profile=True, capture_frames=2,
                reconstruction='none', scene_product_probes=[dict(x=x,y=y) for x,y in WATER_PIXELS+SKY_PIXELS]))
        assert report['hardware'] and report['capture_written'] and report['frames_presented'] == 2
        assert not report['nvrhi_errors'] and report['tick'] == 0
        diagnostics = report['render_diagnostics']
        optics = diagnostics['water_optics']
        assert optics['active'] and optics['offshore'] and optics['camera_submersion_m'] == 0
        assert optics.get('atmosphere_reflection') == (dict(active=True, reason='active') if enabled else None)
        self.measurements[label] = dict(report=report, sha256=file_hash(path))
        return diagnostics['scene_products']['probes']

    def run(self):
        self.request = 9600
        _, revision = self.author()
        revision = self.edit(revision, component(CAMERA, 'Transform', transform(EYE)))
        revision = self.water(revision)
        revision = self.lighting(revision, 180, None, 1.)
        legacy = self.frame(revision, 'legacy', False)
        if self.args.retained and legacy is not None:
            assert self.frame(revision, 'retained', False, retained=True) == legacy
            assert self.measurements['retained']['sha256'] == self.measurements['legacy']['sha256']
        revision = self.lighting(revision, 180, False, 1.)
        assert 'needs_' + FEATURE not in self.world_call('world.dependencies')
        disabled = self.frame(revision, 'explicit-false', False)
        assert disabled == legacy
        before = self.world.read_bytes()
        malformed = environment() | dict(atmosphere=PROFILE | dict(water_reflection='true'))
        malformed['sky']['sun'] = uid(5)
        rejected = self.cases(('invalid_atmosphere_water_reflection',
            self.transaction(revision, 9599, component(uid(4), 'LightingEnvironment', malformed)), -32602))
        assert 'Atmosphere water_reflection must be boolean' in json.dumps(rejected), rejected
        assert self.world.read_bytes() == before
        captures = {}
        for roughness in (None, .48):
            revision = self.water(revision, roughness)
            for yaw in (180, 0):
                for gain in (1., 0.):
                    revision = self.lighting(revision, yaw, True, gain)
                    assert self.world_call('world.dependencies')['needs_' + FEATURE]
                    project = success(json.loads(self.cli('project', 'inspect', self.native(self.manifest))))
                    assert project['needs_' + FEATURE]
                    captures[roughness, yaw, gain] = self.frame(revision, f'r{roughness}-az{yaw}-gain{gain}', True)
        revision = self.water(revision, .48, .12)
        # Retain the previous zero-reflection light to isolate bulk water.
        bulk = self.frame(revision, 'bulk-only', True)
        if bulk is None:
            return

        signals = {}
        incident = {}
        count = len(WATER_PIXELS)
        for roughness in (None, .48):
            for yaw in (180, 0):
                present = captures[roughness, yaw, 1.]
                zero = captures[roughness, yaw, 0.]
                signals[roughness, yaw] = []
                incident[roughness, yaw] = []
                assert present[count:] == zero[count:], 'Specular gain changed the visible sky'
                for index, pixel in enumerate(WATER_PIXELS):
                    raw, control = present[index], zero[index]
                    for key in ('raw_hdr', 'depth', 'normal'):
                        assert raw.get(key) == control.get(key), (pixel, key, raw, control)
                    assert raw['depth'] == 1., (pixel, raw)
                    ray, _ = sightline(pixel)
                    visible_sky = present[count + index]['raw_hdr']
                    response = fresnel(ray[1]) if roughness is None else rough_response(-ray[1], roughness)
                    reflected = difference(raw['resolved_hdr'], control['resolved_hdr'])
                    signals[roughness, yaw].append(sum(reflected))
                    incident[roughness, yaw].append(sum(reflected) / response)
                    if roughness is None:
                        expected = [value * response for value in visible_sky]
                        assert all(math.isclose(a, b, rel_tol=.035, abs_tol=.00006)
                            for a, b in zip(reflected, expected, strict=True)), (pixel, reflected, expected)
        for roughness in (None, .48):
            aligned, opposite = signals[roughness, 180], signals[roughness, 0]
            assert sum(aligned) > sum(opposite) + .0005, (roughness, aligned, opposite)
        # Remove the Fresnel/BRDF response before testing the incident lobe.
        # A shader that changes only its Fresnel response must fail this check.
        assert any(abs(a-b) > .001 for a, b in zip(incident[None, 180], incident[.48, 180], strict=True))
        bulk_zero = captures[.48, 0, 0.]
        assert bulk[count:] == bulk_zero[count:]
        for present, zero in zip(bulk[:count], bulk_zero[:count], strict=True):
            assert present['raw_hdr'] == zero['raw_hdr'] and present['depth'] == zero['depth']
            assert all(value > .01 for value in difference(present['resolved_hdr'], zero['resolved_hdr']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--retained', type=Path)
    parser.add_argument('--gpu', type=int)
    parser.add_argument('--lighting-path', choices=('forward', 'deferred'), default='forward')
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='water-atmosphere-reflection-', dir=args.output))
    test = ReflectionContract(args, root)
    evidence = dict(passed=False, calls=test.calls, measurements=test.measurements)
    try:
        test.run()
        evidence['passed'] = True
    except BaseException:
        evidence['failure'] = traceback.format_exc()
        raise
    finally:
        (root / 'evidence.json').write_text(json.dumps(evidence, indent=2, allow_nan=False) + '\n', encoding='utf-8')
        print(root / 'evidence.json')


if __name__ == '__main__':
    main()
