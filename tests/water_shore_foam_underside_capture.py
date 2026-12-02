#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify wet-surface underside foam against independent linear-HDR measurements."""

import argparse
import json
import math
from pathlib import Path
import tempfile
import traceback

from solar_lighting_contract import VALIDATION_FAILURES, VALIDATION_LAYER
from water_optics_capture import AMBIENT, OPTICS, fresnel
from water_refraction_capture import LENS, direction, panel
from water_shore_foam_capture import (
    FOAM, LATER, SUN_COLOR, SUN_INTENSITY, SURFACE, ShoreFoamCapture, ease, sample_noise,
)
from world_particles_contract import near_vector, transform
from world_terrain_contract import CAPTURE_SIZE, file_hash
from world_water_contract import bed, component, success, uid


EXTINCTION = [8, 8, 8]
MID = (11.04, -3.0)
GAP = .215
CAMERAS = {
    'air': (uid(7190), (MID[0], SURFACE+GAP, MID[1]), -90),
    'below': (uid(7191), (MID[0], SURFACE-GAP, MID[1]), 90),
    'deep': (uid(7192), (12.9, SURFACE-GAP, MID[1]), 90),
    'dry': (uid(7193), (14.6, SURFACE-GAP, MID[1]), 90),
}
PANEL = (MID[0]+.022, SURFACE-.095, MID[1]-.027)
SITES = [(x, y) for y in (37, 72, 106, 142, 179, 216, 252, 287, 323)
         for x in (116, 184, 252, 320, 388, 456, 524)]
MIRRORED = [(x, CAPTURE_SIZE[1]-1-y) for x, y in SITES]
TOLERANCE = .0025


def footprint_terms(pixel, eye, pitch, tick):
    ray = direction(pixel, pitch)
    distance = (SURFACE-eye[1])/ray[1]
    x, _, z = [position + distance*axis for position, axis in zip(eye, ray, strict=True)]
    wet = 10 < x < 14 and -4 < z < -2
    model = dict(position=[x, SURFACE, z], ray=ray, distance_m=distance, wet=wet, coverage=0)
    if not wet:
        return model
    depth = (SURFACE-bed(max(10.5, min(13.5, x)), max(-3.5, min(-2.5, z))))/FOAM['depth_m']
    model['depth_fraction'] = depth
    if depth >= 1:
        return model
    footprint = 2*distance*math.tan(math.radians(LENS['vertical_fov']/2)) / (CAPTURE_SIZE[1]*abs(ray[1]))
    phase = math.tau*(tick % 240)/240
    dx, dz = .22*math.cos(phase), .22*math.sin(phase)
    coarse = sample_noise(1.7*(x-10)+dx, 1.7*(z+4)+dz)
    coarse = .5 + (coarse-.5)*(1-ease(.16,.60,footprint))
    fine = sample_noise(6.5*(z+4)-2*dx, 6.5*(x-10)-2*dz)
    fine = .5 + (fine-.5)*(1-ease(.036,.15,footprint))
    fragments = ease(.26,.78,.7*coarse+.3*(1-abs(2*fine-1)))
    crest = .5 + .5*math.cos(14*depth + phase + 1.8*(coarse-.5))
    wave = .24 + .76*ease(.36,.92,crest)
    model['coverage'] = FOAM['opacity']*(1-ease(.10,1,depth))*fragments*wave
    return model


def scene_distance(row, ray, pitch):
    depth = row['depth']
    near, far = LENS['near'], LENS['far']
    forward = ray[1]*math.sin(math.radians(pitch))-ray[2]*math.cos(math.radians(pitch))
    return near / ((1-depth) + depth*near/far)/forward


def foam_radiance():
    return [.82*(ambient+SUN_INTENSITY*channel/math.pi)
            for ambient, channel in zip(AMBIENT, SUN_COLOR, strict=True)]


def transmission(channel, distance, optics):
    return math.exp(-optics['extinction_per_m'][channel]*distance)


def compare_underwater(pixels, control, treatment, eye, pitch, tick, optics=OPTICS, *, underside=True, check_clear=True):
    observations = []
    for pixel, before, after in zip(pixels, control, treatment, strict=True):
        assert before['depth'] == after['depth'] and before['raw_hdr'] == after['raw_hdr'], pixel
        model = footprint_terms(pixel, eye, pitch, tick)
        distance = model['distance_m']
        scene_m = scene_distance(before, model['ray'], pitch)
        blocked = before['surface_valid'] and scene_m < distance - .001
        original, actual = before['resolved_hdr'], after['resolved_hdr']
        coverage = model['coverage'] if underside and not blocked else 0
        prediction = original
        if check_clear and model['wet']:
            reflected = fresnel(model['ray'][1]) if not blocked else 0
            water_m = scene_m if blocked else distance
            bare_control = []
            for channel, source in enumerate(optics['scattered_radiance']):
                clear = source+(before['raw_hdr'][channel]-source)*transmission(channel, water_m, optics)
                bare_control.append((1-reflected)*clear+reflected*source)
            near_vector(original, bare_control, tolerance=TOLERANCE)
        if coverage:
            transported = [source + (foam-source)*transmission(channel, distance, optics)
                           for channel, (source, foam) in enumerate(zip(
                               optics['scattered_radiance'], foam_radiance(), strict=True))]
            prediction = [base+coverage*(foam-base) for base, foam in zip(original, transported, strict=True)]
            near_vector(actual, prediction, tolerance=TOLERANCE)
        else:
            assert original == actual, (pixel, original, actual, model)
        observations.append(model | dict(pixel=pixel, original=original, actual=actual, expected=prediction,
                                          scene_distance_m=scene_m, blocked=blocked))
    return observations


class UndersideCapture(ShoreFoamCapture):
    def author(self):
        revision = super().author()
        operations = []
        for label, (camera, eye, pitch) in CAMERAS.items():
            half = math.radians(pitch)/2
            operations.extend([
                dict(op='entity.create', id=camera, name=f'Foam {label}'),
                component(camera, 'Transform', transform(eye, [math.sin(half), 0, 0, math.cos(half)])),
                component(camera, 'Camera', LENS),
            ])
        operations += panel(uid(7194), 'Sub-interface emissive occluder', PANEL,
                            (.055, .015, .047), (.55, .01, .24))
        return self.apply(revision, 7195, *operations)

    def cook_profile(self, revision, foam, strong=False):
        if not strong:
            return self.cook(revision, foam)
        optics = OPTICS | dict(extinction_per_m=EXTINCTION)
        if foam:
            optics['shore_foam'] = foam
        parameters = self.params | dict(revision=revision, optics=optics)
        planned = self.world_call('world.water.plan', **parameters)
        pin = planned['plan_sha256']
        assert self.world_call('world.water.cook', **parameters, expected_plan_sha256=pin) == planned
        assert file_hash(self.assets/(pin+'.pwater')) == pin
        return pin

    def group(self, revision, pin, prefix, foam, views):
        revision = self.apply(revision, prefix, dict(op='water.set', asset=pin))
        output = {}
        with self.owner(f'group-{prefix}') as (client, _):
            session = uid(prefix+1)
            client.call('runtime.start', self.start(session, revision)['params'])
            for view in views:
                output[view] = self.capture(client, session, f'{prefix}-{view}', 0, foam,
                                            camera=CAMERAS[view][0], pixels=MIRRORED if view == 'air' else SITES)
            if prefix == 7220:
                saves = self.root/'external saves'
                saves.mkdir()
                client.call('save.configure', dict(request_id=uid(7222), expected_generation=0, root=self.native(saves)))
                client.call('runtime.step', self.step(session, 0, LATER, 7223)['params'])
                client.call('save.write', self.write(session, LATER, 'checkpoint', 7224)['params'])
                output['later'] = self.capture(client, session, 'later', LATER, foam,
                                               camera=CAMERAS['below'][0], pixels=SITES)
        if prefix == 7220 and self.args.runtime_root:
            self.relocate_underwater(revision, pin, saves)
        return revision, output

    def relocate_underwater(self, revision, pin, saves):
        original, moved = self.root/'original export', self.root/'relocated export'
        success(json.loads(self.cli('project', 'build', self.native(self.manifest), '--output',
                                    self.native(original), '--runtime', self.native(self.args.runtime_root))))
        original.rename(moved)
        parked = self.root/'parked authoring project'
        self.project.rename(parked)
        try:
            game = moved/'game.json'
            executable = moved/json.loads(game.read_bytes())['engine']['executable']
            assert success(json.loads(self.cli('game', 'inspect', self.native(game), executable=executable)))['needs_water_shore_foam']
            package, = moved.rglob('*.pwater')
            assert file_hash(package) == pin
            with self.owner('relocated underwater', game=game, saves=saves) as (client, _):
                active = client.call('runtime.status')['session_id']
                restored = uid(7230)
                client.call('save.load', self.load(restored, revision, 7231, active=active, active_tick=0)['params'])
                self.capture(client, restored, 'relocated-later', LATER, FOAM,
                             camera=CAMERAS['below'][0], pixels=SITES)
            assert self.measurements['relocated-later']['sha256'] == self.measurements['later']['sha256']
        finally:
            parked.rename(self.project)

    def run(self):
        revision = self.author()
        zero = FOAM | dict(opacity=0)
        pinned = [self.cook_profile(revision, foam, strong) for foam, strong in
                  ((None, False), (zero, False), (FOAM, False), (None, True), (FOAM, True))]
        revision, baseline = self.group(revision, pinned[0], 7200, None, ('air', 'below', 'deep', 'dry'))
        revision, off = self.group(revision, pinned[1], 7210, zero, ('below',))
        revision, enabled = self.group(revision, pinned[2], 7220, FOAM, ('air', 'below', 'deep', 'dry'))
        revision, high_control = self.group(revision, pinned[3], 7240, None, ('below',))
        _, high_treatment = self.group(revision, pinned[4], 7250, FOAM, ('below',))
        assert baseline['below'] == off['below']
        assert self.measurements['7200-below']['sha256'] == self.measurements['7210-below']['sha256']
        assert self.measurements['7200-deep']['sha256'] == self.measurements['7220-deep']['sha256']
        assert self.measurements['7200-dry']['sha256'] == self.measurements['7220-dry']['sha256']
        _, eye, pitch = CAMERAS['below']
        low = compare_underwater(SITES, baseline['below'], enabled['below'], eye, pitch, 0,
                                 underside=not self.args.stock)
        later = compare_underwater(SITES, baseline['below'], enabled['later'], eye, pitch, LATER,
                                   underside=not self.args.stock)
        high = compare_underwater(SITES, high_control['below'], high_treatment['below'],
                                  eye, pitch, 0, OPTICS | dict(extinction_per_m=EXTINCTION),
                                  underside=not self.args.stock)
        _, eye, pitch = CAMERAS['air']
        co_site = []
        for index, (pixel, before, after) in enumerate(zip(MIRRORED, baseline['air'], enabled['air'], strict=True)):
            predicted = footprint_terms(pixel, eye, pitch, 0)
            assert before['depth'] == after['depth'] and before['raw_hdr'] == after['raw_hdr'], pixel
            across = low[index]
            near_vector(across['position'], predicted['position'], tolerance=1e-10)
            assert math.isclose(across['coverage'], predicted['coverage'], abs_tol=1e-10), (across, predicted)
            start, actual = before['resolved_hdr'], after['resolved_hdr']
            coverage = predicted['coverage']
            expect = [base+coverage*(foam-base) for base, foam in zip(start, foam_radiance(), strict=True)]
            near_vector(actual, expect, tolerance=TOLERANCE)
            co_site.append(predicted | dict(original=start, actual=actual, expected=expect, pixel=pixel))
        assert sum(row['blocked'] for row in low) >= 3
        assert sum(row['coverage']>.035 and not row['blocked'] for row in low) >= 10
        assert all(row['wet'] and row['coverage'] == 0 for row in (
            footprint_terms(pixel, CAMERAS['deep'][1], CAMERAS['deep'][2], 0) for pixel in SITES))
        assert not any(footprint_terms(pixel, CAMERAS['dry'][1], CAMERAS['dry'][2], 0)['wet'] for pixel in SITES)
        if self.args.stock:
            assert self.measurements['7200-below']['sha256'] == self.measurements['7220-below']['sha256']
            assert self.measurements['7200-below']['sha256'] == self.measurements['later']['sha256']
        else:
            assert self.measurements['7200-below']['sha256'] != self.measurements['7220-below']['sha256']
            assert self.measurements['7220-below']['sha256'] != self.measurements['later']['sha256']
            paired = [(math.dist(a['original'], a['actual']), math.dist(b['original'], b['actual']))
                      for a, b in zip(low, high, strict=True) if a['coverage']>.035 and not a['blocked']]
            assert all(previous > next_ + .004 for previous, next_ in paired), paired
        self.measurements['reference'] = dict(initial=low, later=later, extinct=high, above=co_site)
        if self.args.baseline:
            stock = json.loads(self.args.baseline.read_bytes())
            assert stock['passed'] and stock['stock'] and (stock['gpu'], stock['lighting_path']) == (
                self.args.gpu, self.args.lighting_path)
            for label in ('7200-air','7200-below','7200-deep','7200-dry','7210-below',
                          '7220-air','7220-deep','7220-dry','7240-below'):
                assert stock['measurements'][label]['sha256'] == self.measurements[label]['sha256'], label


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--gpu', required=True, type=int)
    parser.add_argument('--lighting-path', choices=('forward', 'deferred'), default='forward')
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--stock', action='store_true')
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--runtime-root', type=Path)
    args = parser.parse_args()
    if not __debug__ or (args.stock and (args.baseline or args.runtime_root)):
        parser.error('Use assertions and run the stock control separately.')
    args.refraction = False
    args.output.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='water-shore-foam-underside-', dir=args.output))
    fixture = UndersideCapture(args, root)
    evidence = dict(passed=False, stock=args.stock, gpu=args.gpu, lighting_path=args.lighting_path,
                    fixture_sha256=file_hash(Path(__file__)), executable_sha256=file_hash(args.binary),
                    calls=fixture.calls, measurements=fixture.measurements)
    try:
        fixture.run()
        logs = [call['wire']['stderr.log'] for call in fixture.calls if 'wire' in call]
        assert any(VALIDATION_LAYER in log for log in logs)
        assert all(all(marker not in log for marker in VALIDATION_FAILURES) for log in logs)
        evidence['passed'] = True
    except BaseException:
        evidence['failure'] = traceback.format_exc()
        raise
    finally:
        path = root/'evidence.json'
        path.write_text(json.dumps(evidence, indent=2, allow_nan=False)+'\n', encoding='utf-8')
        print(path)


if __name__ == '__main__':
    main()
