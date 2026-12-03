#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check cloud visibility at opaque depths with a fixed-exposure native crossing."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import uuid

from scene_capture import pixels

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SOURCE/'tools/python'))
from poima_client.errors import RpcError
from poima_client.transport import JsonRpcProcess

WIDTH, HEIGHT = 768, 432
NEAR, FAR, FOV = .5, 10000., 46
EARTH = dict(sea_level_m=0., aerosol_strength=1., radiance_scale=4.)
CLOUDS = dict(base_height_m=250., thickness_m=400., coverage=1., extinction_per_km=6.,
              wind_m_per_s=[0.,0.])
POSES = {'below':180., 'inside':380., 'above':705.}
EYE_X = 0.
RIDGE_PROBE_X = 485
NEAR_PROBE_X = 280


def uid(i):
    return f'{i:032x}'


def setting(i, component, value):
    return dict(op='component.set',id=uid(i),type=component,value=value)


def add(i, name, **components):
    return [dict(op='entity.create',id=uid(i),name=name),
            *(setting(i,key,value) for key,value in components.items())]


def location(position, scale=(1.,1.,1.), rotation=(0.,0.,0.,1.)):
    return dict(position=position,scale=scale,rotation=rotation)


def box(i, name, center, scale, emission, yaw=0.):
    angle=math.radians(yaw)/2
    return add(i,name,Transform=location(center,scale,(0.,math.sin(angle),0.,math.cos(angle))),
               MeshRenderer=dict(primitive='box', visible=True, albedo=[0.,0.,0.],
                                 cast_shadows=False, receive_shadows=False),
               PbrMaterial=dict(base_color=[0.,0.,0.], emissive=emission,
                     roughness=.85, metallic=0.,double_sided=False))


def env(cloud_state, aerial=False, depth=False):
    atmosphere=EARTH.copy()
    if cloud_state:
        atmosphere['clouds']=CLOUDS | (dict(depth_composition=True) if depth else {})
    if aerial:
        atmosphere['aerial_perspective_m']=8500.
    sky=dict(enabled=True, zenith=[.003,.004,.006], horizon=[.004,.004,.004], ground=[.004,.004,.004],
             horizon_falloff=.35, sun=uid(9001), sun_size_degrees=1., sun_intensity=0.)
    return dict(ambient=[0.,0.,0.],exposure=.72,atmosphere=atmosphere,sky=sky)


def geometry():
    ops=[]
    half_pitch=math.radians(-35.)/2
    ops+=add(9001,'Daylight',Transform=location((0.,0.,0.),rotation=(0.,math.cos(half_pitch),-math.sin(half_pitch),0.)),
            Light=dict(kind='directional', color=[1.,.94,.85], intensity=0., enabled=True))
    ops+=add(9002,'Sea level and atmosphere',LightingEnvironment=env(False))
    for i,(label,y) in enumerate(POSES.items(),9010):
        ops+=add(i,label,Transform=location((EYE_X,y,0.)),
                Camera=dict(vertical_fov=FOV, near=NEAR, far=FAR))
    ops+=box(9040,'Near basalt spire',(-49.,387.,-225.),(39.,800.,24.),[.022,.03,.037])
    ops+=box(9041,'Near spire crown',(-49.,790.,-219.),(48.,18.,31.),[.035,.045,.055])
    ops+=box(9050,'Distant ridge shoulder',(485.,260.,-3600.),(1050.,520.,550.),[.016,.03,.044])
    ops+=box(9051,'Distant ridge main face',(825.,295.,-3100.),(760.,590.,460.),[.026,.049,.064])
    ops+=box(9052,'Distant ridge upper shelf',(1180.,522.,-3300.),(580.,245.,170.),[.026,.049,.064],yaw=17.)
    ops+=box(9053,'Distant ridge northern rise',(1465.,328.,-3600.),(260.,660.,250.),[.03,.055,.075],yaw=-13.)
    ops+=box(9054,'Far valley floor',(0.,-63.,-4100.),(15000.,120.,11200.),[.045,.058,.07])
    return ops


def native(path, windows_interop):
    resolved = str(path.resolve())
    if windows_interop:
        return subprocess.check_output(['wslpath', '-w', resolved], text=True, timeout=10).strip()
    return resolved


def probes(altitude):
    if altitude == 'below':
        far_y=196
    elif altitude == 'inside':
        far_y=205
    else:
        far_y=251
    return tuple(dict(x=x,y=y) for x,y in ((NEAR_PROBE_X,far_y),(RIDGE_PROBE_X,far_y),(403,132)))


def native_run(args, binary, output, depth_supported):
    output.mkdir()
    world = output / 'crossing.world.json'
    trace = output / 'wire'
    reports = {}
    with JsonRpcProcess([str(binary), 'world', native(world, args.windows_interop)],
                        trace_directory=trace) as host:
        def call(method, params=None):
            return host.request(method, params, timeout=55.)

        revision = call('world.inspect')['revision']

        def transaction(ops):
            return dict(base_revision=revision, request_id=uuid.uuid4().hex, ops=ops)

        def edit(ops):
            nonlocal revision
            receipt = call('world.transact', transaction(ops))
            assert receipt['committed'] and receipt['revision'] == revision + 1, receipt
            revision = receipt['revision']

        def read_profile(depth):
            environment = call('world.lighting', dict(revision=revision))
            dependencies = call('world.dependencies')
            if depth is None:
                assert 'needs_cloud_depth_composition' not in dependencies
            else:
                assert dependencies['needs_cloud_depth_composition'] is True
                assert environment['atmosphere']['clouds']['depth_composition'] is depth

        edit(geometry())
        read_profile(None)
        discovery = call('world.describe')
        assert discovery['protocol_version'] == 1
        if depth_supported:
            component = call('world.describe', dict(view='component', name='LightingEnvironment'))
            fields = component['components']['LightingEnvironment']['properties']['atmosphere']['properties']['clouds']
            assert fields['properties']['depth_composition']['type'] == 'boolean'
            assert 'depth_composition' not in fields['required']
            before = world.read_bytes()
            bad = env(True)
            bad['atmosphere']['clouds'] = CLOUDS | dict(depth_composition='true')
            try:
                call('world.transact', transaction([setting(9002, 'LightingEnvironment', bad)]))
            except RpcError as error:
                assert error.code == -32602 and 'depth_composition' in error.message
            else:
                raise AssertionError('Cloud depth composition accepted a string')
            assert world.read_bytes() == before and call('world.inspect')['revision'] == revision

            opted_out = env(True)
            opted_out['atmosphere']['clouds'] = CLOUDS | dict(depth_composition=False)
            edit([setting(9002, 'LightingEnvironment', opted_out)])
            read_profile(False)

        if args.gpu is not None:
            variants = [(False, False), (True, False)]
            if depth_supported:
                variants.append((True, True))
            for aerial in (False, True):
                for clouds, depth in variants:
                    segment = 'air' if aerial else 'clear-air'
                    variant = 'depth' if depth else 'clouds' if clouds else 'omitted'
                    edit([setting(9002, 'LightingEnvironment', env(clouds, aerial, depth))])
                    read_profile(True if depth else None)
                    for index, height in enumerate(POSES, 9010):
                        if aerial and height != 'inside':
                            continue
                        label = f'{height}-{segment}-{variant}'
                        image = output / (label + '.bmp')
                        capture = call('world.capture', dict(revision=revision, camera=uid(index),
                            path=native(image, args.windows_interop), width=WIDTH, height=HEIGHT, samples=1,
                            gpu=args.gpu, lighting_path='deferred', reconstruction='none', capture_frames=2,
                            profile=True, scene_product_probes=probes(height)))
                        assert capture['capture_written'] and capture['hardware'] and capture['frames_presented'] == 2
                        assert capture['nvrhi_errors'] == 0
                        diagnostics = capture['render_diagnostics']
                        assert diagnostics['atmosphere_sky']['texture_bytes'] > 0
                        if clouds:
                            assert diagnostics['volumetric_clouds']['active']
                        if depth:
                            state = diagnostics['volumetric_clouds']['depth_composition']
                            assert state['active'] is not aerial
                            assert state['reason'] == ('other_world_media' if aerial else 'active')
                            assert state['prefix_bytes'] == (0 if aerial else 3981312)
                        reports[label] = dict(sha256=hashlib.sha256(image.read_bytes()).hexdigest(), report=capture)
                        (output / 'captures.json').write_text(json.dumps(reports, indent=2))

    assert host.returncode == 0, host.returncode
    (output / 'identity.json').write_text(json.dumps(dict(
        binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(), schema_revision=discovery['schema_revision'],
        owned_exit=host.returncode), indent=2))
    return reports


def patch(path, probe):
    image = pixels(path)
    x, y = probe['x'], probe['y']
    return [pixel for row in image[y - 8:y + 9] for pixel in row[x - 8:x + 9]]


def compare(output, captures, stock):
    for name, value in stock.items():
        assert captures[name]['sha256'] == value['sha256'], ('stock image parity', name)
    assert captures['inside-air-depth']['sha256'] == captures['inside-air-clouds']['sha256']
    result = {}
    for pose in POSES:
        legacy, composed = (f'{pose}-clear-air-{mode}' for mode in ('clouds', 'depth'))
        before, after = (captures[name]['report']['render_diagnostics']['scene_products']['probes'][:2]
                         for name in (legacy, composed))
        deltas = []
        for raw, combined in zip(before, after, strict=True):
            assert raw['surface_valid']
            for key in ('depth', 'shading_normal', 'surface_valid', 'raw_hdr'):
                assert raw[key] == combined[key], (pose, key)
            deltas.append([b - a for a, b in zip(raw['resolved_hdr'], combined['resolved_hdr'], strict=True)])
        if pose != 'inside':
            assert deltas[0] == [0., 0., 0.], pose
            assert patch(output / f'{legacy}.bmp', before[0]) == patch(output / f'{composed}.bmp', after[0]), pose
        assert deltas[1][0] > .008, (pose, deltas)
        diag = captures[composed]['report']['render_diagnostics']['volumetric_clouds']
        result[pose] = dict(near=deltas[0], ridge=deltas[1], timing=diag)
    (output / 'comparison.json').write_text(json.dumps(result, indent=2))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--stock', type=Path, help='optional old Vulkan binary for exact image controls')
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--gpu', type=int, help='omit for headless authoring and validation')
    args = parser.parse_args()
    if args.stock and args.gpu is None:
        parser.error('--stock requires --gpu')
    args.output.mkdir(parents=True, exist_ok=True)
    run = args.output / uuid.uuid4().hex
    run.mkdir()
    candidate = native_run(args, args.binary.resolve(strict=True), run / 'candidate', True)
    if args.gpu is not None:
        stock = native_run(args, args.stock.resolve(strict=True), run / 'stock', False) if args.stock else {}
        compare(run / 'candidate', candidate, stock)
    print(run)


if __name__ == '__main__':
    main()
