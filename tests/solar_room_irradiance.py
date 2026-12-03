#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Replay two rooms with offscreen sun bounce and a shielded receiver."""

import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

from room_irradiance_capture import BLACK, BASE, box
from solar_lighting_contract import SolarContract, main, solar_reference
from world_particles_contract import component, near_vector, transform
from world_terrain_contract import error, file_hash, rpc, success, uid

from bake import bake_volume, scene_inputs, validate_probe

DONOR, DIVIDER, SHUTTER, ROOF, LEFT, RIGHT, LEFT_CAMERA, RIGHT_CAMERA = map(uid, range(9980, 9988))
ROOM_IDS = [uid(9988), uid(9989)]
POSITIONS = [(-2.1, 1.4, -2.35), (2.1, 1.4, -2.35)]
ROOMS = [((-4., .01, -6.), (-.125, 2.6, -.3), (-2., 1.05, -2.7)),
         ((.125, .01, -6.), (4., 2.6, -.3), (2., 1.05, -2.7))]
AUTHORED_MINUTES = [360, 540, 720, 900, 1080]
TRAINING_MINUTES = [360, 480, 540, 600, 720, 780, 840, 900, 960, 1080]
HOLDOUT_MINUTES = [420, 660, 1020]
DENSE_TRAINING_MINUTES = [minute for minute in range(360, 1081, 15) if minute not in HOLDOUT_MINUTES]
BAKER = Path(__file__).resolve().parents[1] / 'examples/room-irradiance/bake.py'
VISIBLE_GEOMETRY = [
    (DONOR, 'Warm stone apron', (-2.3, .08, -1), (1.85, .16, 1.25), [.75, .18, .065]),
    (DIVIDER, 'Stone return', (0, 1.55, -3.15), (.25, 3.1, 6.3), BLACK),
    (SHUTTER, 'West aperture edge', (-3.58, 1.24, -1), (.18, 2.45, 2.5), BLACK),
    (ROOF, 'Receiver cover', (0, 2.45, -4.7), (7.9, .16, 2.65), BLACK),
    (LEFT, 'Apron-side matte receiver', (-2.1, 1.4, -4.85), (1.6, 1.15, .13), BASE),
    (RIGHT, 'Shielded matte receiver', (2.1, 1.4, -4.85), (1.6, 1.15, .13), BASE),
]
BAKED_GEOMETRY = [DONOR, DIVIDER, SHUTTER, ROOF]
LENS = dict(vertical_fov=56, near=.1, far=30)
SITES = [dict(x=x, y=y) for y in (74, 90, 105) for x in (143, 160, 177)]


def sun_direction(minute):
    hour = math.tau * (minute / 1440 - .5)
    return (-math.sin(hour), math.cos(hour)*math.sqrt(3)/2, math.cos(hour)/2)


def interpolate(room, minute):
    keys = room['solar']['keys']
    extended = [(keys[-1]['minute_of_day']-1440, keys[-1]['irradiance_per_lux'])]
    extended.extend((key['minute_of_day'], key['irradiance_per_lux']) for key in keys)
    extended.append((keys[0]['minute_of_day']+1440, keys[0]['irradiance_per_lux']))
    for (lo, a), (hi, b) in zip(extended, extended[1:]):
        if lo <= minute < hi:
            blend = (minute-lo)/(hi-lo)
            return [[x + blend*(y-x) for x, y in zip(u, v, strict=True)] for u, v in zip(a, b, strict=True)]
    raise AssertionError(minute)


def transfer_error(a, b):
    return max(math.dist(u, v) for u, v in zip(a, b, strict=True))


def select_training_keys(training, count):
    selected = [training[0], training[-1]]
    while len(selected) < count:
        track = dict(solar=dict(keys=selected))
        candidates = (key for key in training if key not in selected)
        key = max(candidates,key=lambda sample:transfer_error(
            interpolate(track,sample['minute_of_day']),sample['irradiance_per_lux']))
        selected.append(key)
        selected.sort(key=lambda sample:sample['minute_of_day'])
    return selected


def check_baker(world, environment, sun, root):
    lo, hi, probe = ROOMS[0]
    command = [sys.executable, str(BAKER), str(world), '--environment', environment]
    for entity in BAKED_GEOMETRY:
        command.extend(('--box', entity))
    for flag, vector in (('--probe', probe), ('--minimum', lo), ('--maximum', hi)):
        command.extend([flag, *map(str, vector)])
    solar = ['--solar-id', ROOM_IDS[0], '--solar-key', '0', '0', '-1', '0',
             '--solar-key', '720', '0', '1', '0']

    def run(label, argv):
        result = subprocess.run(argv, capture_output=True, text=True, timeout=20)
        return dict(label=label, argv=argv, status=result.returncode,
                    stdout=result.stdout, stderr=result.stderr)

    before = world.read_bytes()
    accepted = run('linked solar bake', command + solar)
    static = run('static-only bake', command)
    assert accepted['status'] == static['status'] == 0, (accepted, static)
    accepted_value = json.loads(accepted['stdout'])['params']['ops'][0]['value']
    static_value = json.loads(static['stdout'])['params']['ops'][0]['value']
    track = accepted_value['irradiance_volumes'][0].pop('solar')
    assert accepted_value == static_value and track['id'] == ROOM_IDS[0]
    dark, noon = track['keys']
    assert dark['minute_of_day'] == 0 and max(map(max, dark['irradiance_per_lux'])) == 0
    assert noon['minute_of_day'] == 720 and max(map(max, noon['irradiance_per_lux'])) > .02
    receipts = [accepted, static]
    for label in ('missing-sky', 'disabled-sky', 'missing-sun', 'point-sun', 'disabled-sun'):
        document = json.loads(before)
        owner = document['entities'][environment]['components']['LightingEnvironment']
        light = document['entities'][sun]['components']['Light']
        if label == 'missing-sky':
            del owner['sky']
        elif label == 'disabled-sky':
            owner['sky']['enabled'] = False
        elif label == 'missing-sun':
            del document['entities'][sun]
        elif label == 'point-sun':
            light['kind'] = 'point'
        else:
            light['enabled'] = False
        path = root / f'baker-{label}.json'
        code = json.dumps(document)
        path.write_text(code, encoding='utf-8')
        rejected = run(label, [*command[:2], str(path), *command[3:], *solar])
        assert rejected['status'] == 2 and rejected['stdout'] == '', rejected
        assert 'Solar bake needs an enabled' in rejected['stderr'], rejected
        assert path.read_text(encoding='utf-8') == code
        receipts.append(rejected)
    assert world.read_bytes() == before
    return receipts


class SolarRoom(SolarContract):
    def author(self):
        super().author()
        operations = []
        for entity, name, center, size, color in VISIBLE_GEOMETRY:
            operations.append(dict(op='entity.create',id=entity,name=name))
            operations.extend(box(entity,center,size,color))
        for camera, position in zip((LEFT_CAMERA, RIGHT_CAMERA), POSITIONS, strict=True):
            operations.extend((dict(op='entity.create',id=camera,name='Receiver view'),
                               component(camera,'Transform',transform(position)),component(camera,'Camera',LENS)))
        transaction = self.world_call('world.transact',request_id=uid(9989),
                                      base_revision=self.revision,ops=operations)
        assert transaction['committed']
        self.measurements['baker'] = check_baker(self.world, self.environment, self.sun, self.root)
        authored = json.loads(self.world.read_bytes())
        geometry, lights = scene_inputs(authored,BAKED_GEOMETRY,[],[],768)
        assert not lights
        self.rooms = []
        convergence = []
        for room_id, (lo, hi, probe) in zip(ROOM_IDS,ROOMS,strict=True):
            validate_probe(probe,lo,hi,geometry)
            room = bake_volume(geometry,lights,probe,lo,hi,1.,.1,768)
            keys = []
            for minute in AUTHORED_MINUTES:
                sample = bake_volume(geometry,(),probe,lo,hi,1.,.1,768,toward_sun=sun_direction(minute))
                keys.append(dict(minute_of_day=minute,irradiance_per_lux=sample['irradiance']))
            room['solar'] = dict(id=room_id,keys=keys)
            training = {}
            for minute in DENSE_TRAINING_MINUTES:
                sample = bake_volume(geometry,(),probe,lo,hi,1.,.1,768,toward_sun=sun_direction(minute))
                training[minute] = dict(minute_of_day=minute,irradiance_per_lux=sample['irradiance'])
            adaptive = select_training_keys([training[minute] for minute in TRAINING_MINUTES],len(keys))
            adaptive_track = dict(solar=dict(keys=adaptive))
            limit_track = room | dict(solar=dict(id=room_id,keys=select_training_keys(list(training.values()),8)))
            self.rooms.append(limit_track)
            checks = []
            for minute in HOLDOUT_MINUTES:
                reference = [bake_volume(geometry,(),probe,lo,hi,1.,.1,count,
                    toward_sun=sun_direction(minute))['irradiance'] for count in (1536,3072)]
                checks.append(dict(minute=minute,numerical_floor=transfer_error(*reference),
                    interpolation_error=transfer_error(interpolate(room,minute),reference[-1]),
                    adaptive_error=transfer_error(interpolate(adaptive_track,minute),reference[-1]),
                    authored_error=transfer_error(interpolate(limit_track,minute),reference[-1]),
                    static_noon_error=transfer_error(keys[2]['irradiance_per_lux'],reference[-1])))
            convergence.append(dict(fixed_minutes=AUTHORED_MINUTES,training_minutes=TRAINING_MINUTES,
                dense_training_minutes=DENSE_TRAINING_MINUTES,
                authored_minutes=[key['minute_of_day'] for key in limit_track['solar']['keys']],
                adaptive_minutes=[key['minute_of_day'] for key in adaptive],holdout=checks))
        noon = next(key for key in self.rooms[0]['solar']['keys'] if key['minute_of_day'] == 720)
        assert max(f[0] for f in noon['irradiance_per_lux'])>.02
        assert all(v==0 for key in self.rooms[1]['solar']['keys'] for face in key['irradiance_per_lux'] for v in face)
        environment = self.authored_environment | dict(irradiance_volumes=self.rooms)
        self.revision = transaction['revision']
        # Both failure modes must leave the authored world unchanged.
        invalid = (self.rooms[0]['solar'] | dict(keys=self.rooms[0]['solar']['keys'][::-1]),
                   self.rooms[1]['solar'])
        for index, mutation in enumerate(invalid):
            wrong = [self.rooms[0] | dict(solar=mutation), self.rooms[1]]
            reply, = self.world_calls(rpc('world.transact',request_id=uid(9992+index),base_revision=self.revision,
                ops=[component(self.environment,'LightingEnvironment',environment | dict(irradiance_volumes=wrong))]))
            error(reply,-32602)
            assert json.loads(self.world.read_bytes())==authored
        applied = self.world_call('world.transact',request_id=uid(9991),base_revision=self.revision,
                                  ops=[component(self.environment,'LightingEnvironment',environment)])
        self.revision = applied['revision']
        assert self.world_call('world.dependencies')['needs_solar_irradiance']
        assert success(json.loads(self.cli('project','inspect',self.native(self.manifest))))['needs_solar_irradiance']
        self.legacy_lighting = self.world_call('world.lighting',revision=self.revision)
        self.measurements.update(authored_lighting=self.legacy_lighting,baked_rooms=self.rooms,
                                 held_out_reference=convergence)

    def legacy(self):
        initial = super().legacy()
        for room, authored in zip(initial['irradiance_volumes'], self.rooms, strict=True):
            assert room['solar_id'] == authored['solar']['id']
            assert room['irradiance'] == authored['irradiance']
        self.measurements['absent_module_lighting'] = initial

    def configure_artifact(self):
        configured = super().configure_artifact()
        if self.args.runtime_root:
            without_solar = self.root / 'Runtime without solar room support'
            without_solar.mkdir()
            descriptor = json.loads((self.args.runtime_root / 'runtime.json').read_bytes())
            assert descriptor['features'].pop('solar_irradiance') is True
            (without_solar / 'runtime.json').write_text(json.dumps(descriptor), encoding='utf-8')
            output = self.root / 'Refused solar room export'
            command = [str(self.args.binary.resolve()), 'project', 'build', self.native(self.manifest),
                       '--output', self.native(output), '--runtime', self.native(without_solar)]
            refused = subprocess.run(command, capture_output=True, text=True, timeout=60)
            self.measurements['unsupported_export'] = dict(command=command, status=refused.returncode,
                                                          stdout=refused.stdout, stderr=refused.stderr)
            assert refused.returncode == 4 and not output.exists(), refused
            assert 'Solar irradiance requires' in json.loads(refused.stdout)['diagnostics'][0]['message']
        return configured

    def state(self, client, session, tick, fail_at=-1):
        result = super().state(client,session,tick,fail_at)
        sample = solar_reference(tick)
        resolved = result['lighting']['irradiance_volumes']
        for volume, authored in zip(resolved,self.rooms,strict=True):
            assert volume['solar_id']==authored['solar']['id']
            expected = authored['irradiance']
            if sample:
                sun = result['lighting']['sky_sun']
                phase = (sample['world_milliseconds'] % 86_400_000)/60_000
                transfer = interpolate(authored,phase)
                expected = [[min(64, x+y*sun['intensity']*sun['color'][i])
                             for i,(x,y) in enumerate(zip(a,b,strict=True))]
                            for a,b in zip(expected,transfer,strict=True)]
            for face, reference in zip(volume['irradiance'],expected,strict=True):
                near_vector(face,reference,tolerance=1e-6)
        return result

    def run(self):
        super().run()
        if self.args.gpu is None or self.args.runtime_root:
            return
        source = self.project, self.manifest, self.world, self.assets, self.revision
        copied = self.root/'Direct light control'
        shutil.copytree(self.project,copied)
        self.project, self.manifest, self.world, self.assets = (
            copied,copied/self.manifest.name,copied/self.world.name,copied/self.assets.name)
        try:
            environment = self.authored_environment | dict(
                irradiance_volumes=[room | dict(strength=0) for room in self.rooms])
            self.revision = self.world_call('world.transact',request_id=uid(9995),base_revision=self.revision,
                ops=[component(self.environment,'LightingEnvironment',environment)])['revision']
            saves = self.root/'Direct light saves'
            saves.mkdir()
            with self.owner('matched direct-only receivers',saves=saves) as (client, _):
                session = self.start(client,saves,9996)
                self.advance(client,session,0,9998,ticks=2)
                control = self.capture(client,session,self.state(client,session,2),'direct-2')
        finally:
            self.project, self.manifest, self.world, self.assets, self.revision = source
        dynamic = self.measurements['captures']['warm-2']
        delta = []
        for room, matched in zip(dynamic,control,strict=True):
            assert (room['camera'],room['tick'])==(matched['camera'],matched['tick'])
            changes = []
            for lit, dark in zip(room['probes'],matched['probes'],strict=True):
                assert lit['depth']==dark['depth'] and lit['shading_normal']==dark['shading_normal']
                changes.append([a-b for a,b in zip(lit['raw_hdr'],dark['raw_hdr'],strict=True)])
            delta.append(changes)
        assert all(red>.005 and red>green>blue>=0 for red,green,blue in delta[0]),delta
        assert all(row==[0,0,0] for row in delta[1]),delta
        self.measurements['matched_receiver_hdr_delta'] = delta

    def capture(self, client, session, state, label):
        tick = state['lighting']['tick']
        rows = []
        for camera in (LEFT_CAMERA, RIGHT_CAMERA):
            path = self.root/f'{label}-{camera}.bmp'
            row = client.call('runtime.capture',dict(session_id=session,tick=tick,structure_revision=0,camera=camera,
                path=self.native(path),width=320,height=180,gpu=self.args.gpu,samples=1,capture_frames=2,
                lighting_path=self.args.lighting_path,reconstruction='none',scene_product_probes=SITES))
            assert row['hardware'] and row['capture_written'] and row['frames_presented']==2 and row['nvrhi_errors']==0
            assert row['lighting']['irradiance_volumes']==state['lighting']['irradiance_volumes']
            probes = row['render_diagnostics']['scene_products']['probes']
            assert all(p['surface_valid'] for p in probes),probes
            rows.append(dict(camera=camera,tick=tick,sha256=file_hash(path),probes=probes))
        self.measurements['captures'][label] = rows
        return rows


if __name__=='__main__':
    main(SolarRoom, ibl_replay_supported=False)
