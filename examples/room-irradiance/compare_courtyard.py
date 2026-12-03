#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare stock room irradiance on the covered arcade in Poima's Courtyard."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import uuid

from bake import bake

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'tools/python'))
from poima_client.transport import JsonRpcProcess
WIDTH, HEIGHT = 960, 540
FOV = 54.
ENV = dict(ambient=[.035, .043, .060], exposure=1.42, shadow_resolution=512)
EMITTER_CENTER, EMITTER_SIZE = (-1.10, 2.40, -2.75), (.48, .58, .05)
EMISSION = [1., .38, .12]
LIT = (-1.12, 1.68, -4.75)
MASKED = (-3.04, 1.68, -4.75)
PROBE = (LIT[0], LIT[1], LIT[2]+.012)
VOLUMES = {
    'uniform': ((-3.55, .09, -4.91), (-.51, 3.42, -3.20)),
    'localized': ((-1.36, .55, -4.91), (-.68, 2.85, -4.12)),
}
FADE = .13
CAMERAS = {
    'inside': ((-2.025, 1.64, -2.99), 0.),
    'opening': ((-.93, 1.72, -1.45), 19.),
}


def uid(number):
    return f'{number:032x}'


def native(path, interop):
    return subprocess.check_output(['wslpath','-w',str(path.resolve())],text=True).strip() if interop else str(path.resolve())


def authored(name, number, **components):
    identifier = uid(number)
    return [dict(op='entity.create', id=identifier, name=name),
            *(setting(identifier, component, value) for component,value in components.items())]


def setting(identifier, component, value):
    return dict(op='component.set', id=identifier, type=component, value=value)


def transform(position, scale=(1.,1.,1.), rotation=(0.,0.,0.,1.)):
    return dict(position=position, rotation=rotation, scale=scale)


def box(number, name, center, size, color, emission=None):
    components = dict(Transform=transform(center,size), MeshRenderer=dict(primitive='box',visible=True,albedo=color))
    if emission is not None:
        components['PbrMaterial'] = dict(base_color=color, metallic=0., roughness=.85,
                                         double_sided=False, emissive=emission)
    return authored(name, number, **components)


def supplemental():
    ops = box(1100,'Warm colonnade practical',EMITTER_CENTER,EMITTER_SIZE,[.12,.075,.038],EMISSION)
    ops += box(1101,'Iron practical hood',(-1.10,2.43,-2.695),(.61,.71,.07),[.045,.052,.067])
    ops += box(1102,'Iron mounting stem',(-1.10,3.1,-2.69),(.085,1.29,.08),[.045,.052,.067])
    ops += authored('Fixed Courtyard lighting',1103,LightingEnvironment=ENV)
    down = math.radians(-58)/2
    ops += authored('Courtyard daylight',1104,Transform=transform((0,0,0),rotation=(math.sin(down),0,0,math.cos(down))),
                    Light=dict(kind='directional',color=[.82,.87,1.],intensity=.62,enabled=True,
                               shadow=dict(enabled=True,distance=18.)))
    for index,(label,(eye,degrees)) in enumerate(CAMERAS.items(),1110):
        yaw=math.radians(degrees)/2
        ops += authored(label, index, Transform=transform(eye,rotation=(0.,math.sin(yaw),0.,math.cos(yaw))),
                        Camera=dict(vertical_fov=FOV,near=.1,far=40.))
    return ops


def open_host(args, output, label, world):
    return JsonRpcProcess([str(args.binary), 'world', native(world, args.windows_interop)],
                          trace_directory=output/f'{label}-trace')


def segment_hits(point,target,center,size):
    lo,hi=1e-6,1-1e-6
    for at,end,middle,length in zip(point,target,center,size,strict=True):
        delta=end-at
        if abs(delta)<1e-10:
            if abs(at-middle)>length/2:
                return False
            continue
        first,last=sorted(((middle-length/2-at)/delta,(middle+length/2-at)/delta))
        lo,hi=max(lo,first),min(hi,last)
        if hi<=lo:
            return False
    return True


def panel_irradiance(point, sample_count, blockers):
    # Project each visible emitter face onto the receiver hemisphere.
    # A +Z surface receives the rearward face of the practical.
    total = 0.
    for face_axis in range(3):
        u,v = [axis for axis in range(3) if axis != face_axis]
        for side in (-1,1):
            plane = EMITTER_CENTER[face_axis]+side*EMITTER_SIZE[face_axis]/2
            emitting_cosine = side*(point[face_axis]-plane)
            if emitting_cosine <= 0:
                continue
            area = EMITTER_SIZE[u]*EMITTER_SIZE[v]/sample_count**2
            for iu in range(sample_count):
                for iv in range(sample_count):
                    target=list(EMITTER_CENTER)
                    target[face_axis]=plane
                    target[u]+=((iu+.5)/sample_count-.5)*EMITTER_SIZE[u]
                    target[v]+=((iv+.5)/sample_count-.5)*EMITTER_SIZE[v]
                    delta=[b-a for a,b in zip(point,target,strict=True)]
                    if delta[2]>0 and not any(segment_hits(point,target,*box) for box in blockers):
                        length_squared=sum(d*d for d in delta)
                        total += area*delta[2]*emitting_cosine/length_squared**2
    return [total*radiance for radiance in EMISSION]


def bake_profiles(world, geometry):
    profiles = {}
    for key,count,bounds in (
            ('uniform-96',96,VOLUMES['uniform']),
            ('uniform-768',768,VOLUMES['uniform']),
            ('localized-768',768,VOLUMES['localized'])):
        profiles[key] = bake(world,geometry,[],PROBE,*bounds,fade=FADE,samples_per_axis=count)
    return profiles


def project(point, camera):
    (cx,cy,cz),yaw=CAMERAS[camera]
    angle=math.radians(yaw)
    dx,dy,dz=point[0]-cx,point[1]-cy,point[2]-cz
    x,z=math.cos(angle)*dx-math.sin(angle)*dz,math.sin(angle)*dx+math.cos(angle)*dz
    focal=HEIGHT/(2*math.tan(math.radians(FOV)/2))
    return dict(x=round(WIDTH/2 + focal*x/(-z) - .5), y=round(HEIGHT/2 - focal*dy/(-z) - .5))


def prepare(args, output, world):
    assert not world.exists()
    courtyard=json.loads((REPO/'examples/courtyard.jsonl').read_text())
    ops=courtyard['params']['ops']
    with open_host(args,output,'author',world) as host:
        call = host.request
        auth=call('world.transact',courtyard['params'])
        assert auth['committed']
        supplement=call('world.transact',dict(base_revision=auth['revision'],request_id=uuid.uuid4().hex,
                                             ops=supplemental()))
        assert supplement['committed']
    assert host.returncode == 0, host.returncode
    committed=json.loads(world.read_bytes())
    geometry=[op['id'] for op in ops+supplemental()
              if op['op']=='component.set' and op['type']=='MeshRenderer']
    # Select the rear pillars and the practical's own housing. Other scene
    # geometry lies outside the segment bundles from the chosen stone patches.
    blockers=[]
    for index in (5,8,11,14,17,1101,1102):
        body=committed['entities'][uid(index)]['components']['Transform']
        assert body['rotation']==[0.,0.,0.,1.]
        blockers.append((body['position'],body['scale']))
    expected={}
    for label,point in [('probe',PROBE),('lit',LIT),('masked',MASKED)]:
        expected[label]={str(n):panel_irradiance(point,n,blockers) for n in (64,128)}
        assert max(abs(a-b) for a,b in zip(*expected[label].values(),strict=True))<.001
    assert expected['lit']['128'][0]>.012
    assert expected['masked']['128']==[0.,0.,0.],expected
    profiles=bake_profiles(committed,geometry)
    proof=dict(expected=expected,profiles=profiles,geometry=geometry,
               receiver_albedo=committed['entities'][uid(2)]['components']['MeshRenderer']['albedo'],
               source=hashlib.sha256((REPO/'examples/courtyard.jsonl').read_bytes()).hexdigest(),
               world=hashlib.sha256(world.read_bytes()).hexdigest(),
               binary=hashlib.sha256(args.binary.read_bytes()).hexdigest())
    (output/'prepared.json').write_text(json.dumps(proof,indent=2))
    print(json.dumps(dict(expected=expected,
                          z_faces={label: coefficients['irradiance'][4] for label,coefficients in profiles.items()}),indent=2))


def capture(args, output, world):
    proof=json.loads((output/'prepared.json').read_text())
    assert proof['world']==hashlib.sha256(world.read_bytes()).hexdigest()
    assert proof['binary']==hashlib.sha256(args.binary.read_bytes()).hexdigest()
    report={}
    with open_host(args,output,'capture',world) as host:
        call = host.request
        revision=call('world.inspect',{})['revision']
        for profile, value in [('omitted',None),*proof['profiles'].items()]:
            lighting=ENV if value is None else ENV | dict(irradiance_volumes=[value])
            mut=call('world.transact',dict(base_revision=revision,request_id=uuid.uuid4().hex,
                                         ops=[setting(uid(1103),'LightingEnvironment',lighting)]))
            assert mut['committed'] and mut['revision']==revision+1
            revision=mut['revision']
            branch={}
            for cam_index,camera in enumerate(CAMERAS,1110):
                probes=[project(point,camera) for point in (LIT,MASKED)]
                image=output/f'{camera}-{profile}.bmp'
                result=call('world.capture',dict(revision=revision,camera=uid(cam_index),path=native(image,args.windows_interop),
                    width=WIDTH,height=HEIGHT,samples=1,gpu=args.gpu,lighting_path='deferred',reconstruction='none',
                    capture_frames=2,scene_product_probes=probes), timeout=60.)
                assert result['hardware'] and result['capture_written'] and result['frames_presented']==2
                assert not result['nvrhi_errors'], result
                branch[camera]=dict(capture=result,sha256=hashlib.sha256(image.read_bytes()).hexdigest())
            report[profile]=branch
            (output/'capture-results.json').write_text(json.dumps(report,indent=2))
    assert host.returncode == 0, host.returncode
    validate_picture(report, proof, output)


def validate_picture(report, proof, output):
    results = {}
    for camera, (eye, yaw) in CAMERAS.items():
        captures = {profile: cameras[camera]['capture'] for profile, cameras in report.items()}
        baseline = captures['omitted']['render_diagnostics']['scene_products']['probes']
        for sample, point in zip(baseline, (LIT, MASKED), strict=True):
            angle = math.radians(yaw)
            eye_distance = -((point[0] - eye[0])*math.sin(angle) + (point[2] - eye[2])*math.cos(angle))
            depth = 40./39.9 * (1. - .1/eye_distance)
            assert sample['surface_valid'] and sample['shading_normal'] == [0., 0., 1.], sample
            assert abs(sample['depth'] - depth) < .0002, (camera, sample, depth)
        results[camera] = {}
        for name, capture_result in captures.items():
            assert capture_result['lighting']['exposure'] == captures['omitted']['lighting']['exposure']
            probes = capture_result['render_diagnostics']['scene_products']['probes']
            deltas = []
            for previous, current in zip(baseline, probes, strict=True):
                for key in ('surface_valid', 'depth', 'shading_normal', 'ambient_visibility'):
                    assert current[key] == previous[key], (camera, name, key)
                deltas.append([b-a for a,b in zip(previous['raw_hdr'], current['raw_hdr'], strict=True)])
            results[camera][name] = deltas
        physical = [rgb*base*.96/math.pi for rgb,base in
                    zip(proof['expected']['lit']['128'],proof['receiver_albedo'],strict=True)]
        low = results[camera]['uniform-96']
        high = results[camera]['uniform-768']
        local = results[camera]['localized-768']
        assert abs(high[0][0] - physical[0]) < abs(low[0][0] - physical[0]), (camera, low, high, physical)
        assert high[1][0] > .003, (camera, high)
        assert local[0] == high[0] and local[1] == [0., 0., 0.], (camera, local, high)
        results[camera]['independent_lit_hdr'] = physical
    (output/'comparison.json').write_text(json.dumps(results, indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--windows-interop',action='store_true')
    parser.add_argument('--gpu',type=int)
    args=parser.parse_args()
    args.binary=args.binary.resolve(strict=True)
    args.output.mkdir(parents=True,exist_ok=True)
    world=args.output/'courtyard-irradiance.world.json'
    if not world.exists():
        prepare(args,args.output,world)
    if args.gpu is not None:
        capture(args,args.output,world)

if __name__=='__main__':
    main()
