#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Author a real static room, bake its donor, and compare native captures."""
import argparse
import json
import math
from pathlib import Path
import struct
import sys
import traceback
import uuid

from gltf_fixture import glb
from texture_fixture import png, quad
from project_post_effect_capture import Qualification, WIDTH, HEIGHT, sha256
from screen_contact_shadow_capture import transform, uid
from world_particles_contract import WorldClient, component

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'examples/room-irradiance'))
from bake import bake

CAMERA, AWAY, ENV, POINT, DONOR, SEALED, A, ROTATED, B, FLOOR, FRONT, BACK, CONTROLLER = map(uid, range(9800,9813))
LENS = dict(vertical_fov=60, near=.1, far=50)
ROOMS = (((-4.,.01,-7.),(-.1,3.,-.7),(-1.8,1.4,-3.3)),
         ((.1,.01,-7.),(4.,3.,-.7),(1.8,1.4,-3.3)))
EYE = (0, 1.35, .5)
AWAY_EYE = (-2.35, 1.35, -1.5)
BASE = [.6,.6,.6]
RED = [.8,.025,.015]
BLUE = [.015,.035,.85]
BLACK = [0.,0.,0.]
GEO = (DONOR, SEALED, FLOOR, FRONT, BACK)
ROOM_IDS = (A, ROTATED, B)
CENTER_OBSTRUCTION = uid(9815)
PROBE_POINTS = ((-2.35,1.65,-5.035),(-1.15,.63,-5.1),(2.25,1.65,-5.035))
NORMALS = ((0,0,1), (math.sin(math.radians(55)),0,math.cos(math.radians(55))), (0,0,1))
SCALAR = .96 / math.pi


def material(color):
    return dict(base_color=color, emissive=BLACK, metallic=0, roughness=.8, double_sided=False)


def box(identifier, center, size, color, angle=0):
    rotation=(0, math.sin(math.radians(angle)/2), 0, math.cos(math.radians(angle)/2))
    return [component(identifier,'Transform',transform(center,rotation,size)),
        component(identifier,'MeshRenderer',dict(primitive='box',visible=True,albedo=color)),
        component(identifier,'PbrMaterial',material(color))]


def pixel(point, eye):
    x,y,z=(p-e for p,e in zip(point,eye,strict=True))
    focal=HEIGHT/(2*math.tan(math.radians(LENS['vertical_fov'])/2))
    return dict(x=round(WIDTH/2+focal*x/(-z)-.5),y=round(HEIGHT/2-focal*y/(-z)-.5))


def uniform_radiance_control():
    # Every cosine ray hits the same radiance in this closed box. The
    # analytic cosine integral over a hemisphere is exactly pi.
    emission=(.2,.4,.8)
    geometry={}
    for axis in range(3):
        for direction in (-1,1):
            center=[0.,0.,0.]
            size=[8.,8.,8.]
            center[axis]=3.*direction
            size[axis]=.2
            name=f'{axis}/{direction}'
            operations=box(name,center,size,BLACK)
            components={op['type']:op['value'] for op in operations}
            components['PbrMaterial']['emissive']=emission
            geometry[name]=dict(parent=None,components=components)
    max_error=0.
    for probe in ((0,0,0),(1.5,-.7,.3)):
        room=bake(dict(entities=geometry),list(geometry),[],probe,(-2,-2,-2),(2,2,2))
        max_error=max(max_error,max(abs(observed-math.pi*reference)
            for row in room['irradiance'] for observed,reference in zip(row,emission,strict=True)))
    assert max_error<=1e-12,max_error
    return dict(coefficients=36,max_absolute_error=max_error)


def sampling_quality_control():
    donor, blocker = uid(9813), uid(9814)
    radiation = (1., .25, .125)
    geometry = {}
    for entity, center, size, emission in (
            (donor, (2.025, 0., 0.), (.05, .25, .25), radiation),
            (blocker, (1., 0., 0.), (.07, .20, .20), BLACK)):
        operations = box(entity, center, size, BLACK)
        components = {op['type']: op['value'] for op in operations}
        components['PbrMaterial']['emissive'] = emission
        geometry[entity] = dict(parent=None, components=components)
    world = dict(entities=geometry)
    bounds = ((0., 0., 0.), (-.8, -.8, -.8), (.8, .8, .8))
    ordinary = bake(world, [donor], [], *bounds)
    assert ordinary == bake(world, [donor], [], *bounds, samples_per_axis=96)
    precise = bake(world, [donor], [], *bounds, samples_per_axis=768)
    assert precise == bake(world, [donor], [], *bounds, samples_per_axis=768)

    # Integrate a square facing the origin. The projected solid angle of
    # each differential panel element is distance² / radius⁴ times its area.
    def expected(samples):
        step = .25 / samples
        coordinates = [(index + .5) * step - .125 for index in range(samples)]
        return math.fsum(4 / (4 + y*y + z*z)**2 for y in coordinates for z in coordinates) * step**2

    reference = expected(128)
    assert abs(reference - expected(64)) < 1e-7
    control_error = abs(ordinary['irradiance'][0][0] - reference)
    precise_error = abs(precise['irradiance'][0][0] - reference)
    assert control_error > .01 and precise_error < .1 * control_error, (control_error, precise_error)
    assert all(abs(actual - reference * emission) < .001
               for actual, emission in zip(precise['irradiance'][0], radiation, strict=True))

    masked = bake(world, [donor, blocker], [], *bounds, samples_per_axis=3072)
    assert all(channel == 0. for face in masked['irradiance'] for channel in face), masked
    for invalid in (95, 3073, 768., True):
        try:
            bake(world, [donor], [], *bounds, samples_per_axis=invalid)
        except ValueError as error:
            assert 'Samples per axis must be an integer' in str(error)
        else:
            raise AssertionError(f'Out-of-range or noninteger ray count was accepted: {invalid!r}')
    return dict(reference_red=reference, default_red=ordinary['irradiance'][0][0],
                high_quality_red=precise['irradiance'][0][0], masked_red=masked['irradiance'][0][0],
                default_error=control_error, high_quality_error=precise_error)


def axis_irradiance(room, normal):
    rows=room['irradiance']
    return [sum(n*n*rows[2*axis+(n<0)][channel] for axis,n in enumerate(normal)) for channel in range(3)]


class Room(Qualification):
    def environment(self, rooms=None):
        env=dict(ambient=[.015,.015,.015],exposure=1,shadow_resolution=256)
        if rooms is not None:
            env['irradiance_volumes']=rooms
        return component(ENV,'LightingEnvironment',env)

    def author(self):
        names={CAMERA:'View both receivers',AWAY:'Look away from donor',ENV:'Interior lighting',
            POINT:'Donor point light',DONOR:'Off-camera colored panel',SEALED:'Closed doorway',
            A:'Flat left receiver',ROTATED:'Rotated left receiver',B:'Sealed neighbor receiver',
            FLOOR:'Floor',FRONT:'Front partition',BACK:'Back partition',CONTROLLER:'Preview player'}
        operations=[dict(op='entity.create',id=identifier,name=name) for identifier,name in names.items()]
        for camera,eye in ((CAMERA,EYE),(AWAY,AWAY_EYE)):
            operations += [component(camera,'Transform',transform(eye)), component(camera,'Camera',LENS)]
        operations += [component(CONTROLLER,'Transform',transform((0.,0.,0.))),
            component(CONTROLLER,'CharacterController',dict(radius=.25,height=1.6,speed=3.,jump_speed=0.,camera=CAMERA)),
            dict(op='entity.reparent',id=CAMERA,parent=CONTROLLER,mode='keep_local')]
        operations += [self.environment(),component(POINT,'Transform',transform((-3.,1.45,-1.9))),
            component(POINT,'Light',dict(kind='point',color=[1,1,1],intensity=12.,enabled=True,range=3.))]
        operations += box(DONOR,(-3.,1.45,-.97),(1.65,2.2,.12),RED)
        operations += box(SEALED,(0.,1.5,-3.),(.2,3.,2.),BLACK)
        operations += box(FRONT,(0.,1.5,-1.),(.2,3.,2.),BLACK)
        operations += box(BACK,(0.,1.5,-6.),(.2,3.,4.),BLACK)
        operations += box(FLOOR,(0.,-.1,-3.5),(8.,.2,7.),BLACK)
        operations += box(A,(-2.35,1.65,-5.1),(1.45,.85,.13),BASE)
        operations += box(B,(2.25,1.65,-5.1),(1.45,.85,.13),BASE)
        operations += box(ROTATED,(-1.15,.63,-5.1),(1.15,.6,.13),BASE,angle=55)
        self.edit(operations)

    def rooms(self, geometry=GEO):
        world=json.loads(self.world.read_text())
        return [bake(world,geometry,[POINT],probe,low,high) for low,high,probe in ROOMS]

    def check_sampling_transaction(self, rooms, geometry):
        low, high, probe = ROOMS[0]
        baker = Path(__file__).resolve().parents[1] / 'examples/room-irradiance/bake.py'
        command = [sys.executable, baker, self.world, '--environment', ENV, '--point', POINT]
        for box_id in geometry:
            command.extend(['--box', box_id])
        for field, vector in (('--minimum', low), ('--maximum', high), ('--probe', probe)):
            command.extend([field, *vector])
        default = json.loads(self.invoke(command))
        explicit = json.loads(self.invoke([*command, '--samples-per-axis', 768]))
        default_value = default['params']['ops'][0]['value']
        explicit_value = explicit['params']['ops'][0]['value']
        assert json.dumps(default_value, sort_keys=True) == json.dumps(self.environment(rooms)['value'], sort_keys=True)
        expected = bake(json.loads(self.world.read_text()), geometry, [POINT], probe, low, high,
                        samples_per_axis=768)
        updated = [expected, rooms[1]]
        assert json.dumps(explicit_value, sort_keys=True) == json.dumps(self.environment(updated)['value'], sort_keys=True)
        assert explicit_value != default_value
        reply = self.invoke([self.binary, 'world', self.native(self.world)], stdin=json.dumps(explicit) + '\n')
        receipt = json.loads(reply)['result']
        assert receipt['committed'] and receipt['revision'] == self.revision + 1, receipt
        self.revision = receipt['revision']
        lighting, dependencies = self.rpc(('world.lighting', {}), ('world.dependencies', {}))
        observed = lighting['irradiance_volumes'][0]
        assert observed.keys() == expected.keys()
        for actual, reference in zip(observed['irradiance'], expected['irradiance'], strict=True):
            assert all(abs(a - b) < 1e-7 for a, b in zip(actual, reference, strict=True))
        assert dependencies['needs_irradiance_volumes']
        self.edit([self.environment(rooms)])
        self.report['checks']['sampling_transaction'] = dict(revision=receipt['revision'],
                                                            samples_per_axis=768)

    def frame(self,label, camera=CAMERA, probes=None, binary=None):
        if self.options.gpu is None:
            return None
        if probes is None:
            probes=[pixel(p,EYE) for p in PROBE_POINTS]
        output=self.run/f'{label}.bmp'
        params=dict(revision=self.revision,camera=camera,path=self.native(output),
            width=WIDTH,height=HEIGHT,samples=1,gpu=self.options.gpu,lighting_path=self.options.lighting_path,
            reconstruction='none',capture_frames=2,profile=True,scene_product_probes=probes)
        if binary is None:
            answer,=self.rpc(('world.capture',params))
        else:
            request=dict(jsonrpc='2.0',id=1,method='world.capture',params=params)
            result=self.invoke([binary,'world',self.native(self.world)],stdin=json.dumps(request)+'\n')
            answer=json.loads(result)['result']
        assert answer['hardware'] and answer['capture_written'] and answer['frames_presented']==2 and not answer['nvrhi_errors']
        product=answer['render_diagnostics']['scene_products']['probes']
        assert len(product)==len(probes) and all(row['surface_valid'] for row in product),product
        witness=dict(bmp=sha256(output.read_bytes()), probes=product)
        self.report['images'][label]=dict(witness=witness, report=answer)
        return witness

    def check_effect(self, clean, active, rooms):
        if clean is None:
            return
        for i,(before,after,normal) in enumerate(zip(clean['probes'],active['probes'],NORMALS,strict=True)):
            for field in ('depth','shading_normal','surface_valid'):
                assert before[field]==after[field], (i,field)
            actual=[x-y for x,y in zip(after['raw_hdr'],before['raw_hdr'],strict=True)]
            row=rooms[0 if i<2 else 1]
            target=[a*BASE[c]*SCALAR*row['strength'] for c,a in enumerate(axis_irradiance(row,normal))]
            assert all(abs(a-b)<=.0015 for a,b in zip(actual,target,strict=True)),(i,actual,target)
            if i==2 and not any(target):
                assert before==after, (before,after)

    def rejects_overlap(self, rooms):
        before=self.world.read_bytes()
        request=dict(jsonrpc='2.0',id=1,method='world.transact',params=dict(request_id=uuid.uuid4().hex,
            base_revision=self.revision,ops=[self.environment([rooms[0],rooms[0]])]))
        answer=self.invoke([self.binary,'world',self.native(self.world)],stdin=json.dumps(request)+'\n')
        error=json.loads(answer)['error']
        assert error['code']==-32602 and 'disjoint' in error['message'],error
        assert self.world.read_bytes()==before

    def rejects_moving_entities(self):
        for entity,motion in ((DONOR,'dynamic'),(POINT,'kinematic')):
            body=dict(half_extents=[.1,.1,.1], motion=motion, mass=1, friction=.5, restitution=0)
            self.edit([component(entity,'BoxCollider',body)])
            try:
                self.rooms()
            except ValueError as error:
                assert str(error)==f'{entity} must be an unparented static entity'
            else:
                raise AssertionError(f'Moving {entity} entered the static bake')
            self.edit([dict(op='component.remove',id=entity,type='BoxCollider')])

    def export_hidden(self, reference):
        manifest=self.source/'project.poimaproject'
        project=dict(format='poima.project',version=1,project_id=uuid.uuid4().hex,
            name='Static room irradiance',audio=False,startup_splash=False,
            startup_render=dict(lighting_path=self.options.lighting_path),
            entry=dict(world=self.world.name,camera=CAMERA,controller=CONTROLLER))
        manifest.write_text(json.dumps(project)+'\n')
        authored=self.cli(self.binary,'project','inspect',self.native(manifest))
        assert authored['needs_irradiance_volumes']
        runtime=self.options.runtime.resolve(strict=True)
        old=self.run/'Missing feature descriptor'
        old.mkdir()
        descriptor=json.loads((runtime/'runtime.json').read_text())
        assert descriptor['features'].pop('irradiance_volumes') is True
        (old/'runtime.json').write_text(json.dumps(descriptor))
        denied=self.run/'Unsupported export'
        build=[self.binary,'project','build',self.native(manifest),'--output']
        try:
            self.invoke([*build,self.native(denied),'--runtime',self.native(old)])
        except RuntimeError:
            failure=self.report['calls'][-1]
            assert failure['exit_code']==4 and 'Irradiance volumes require a compatible Vulkan runtime.' in failure['stdout'],failure
        else:
            raise AssertionError('Missing irradiance capability accepted')
        assert not denied.exists()
        initial=self.run/'Initial export'
        self.cli(self.binary,'project','build',self.native(manifest),'--output',self.native(initial),
            '--runtime',self.native(runtime))
        bundle=self.run/'Relocated game'
        initial.rename(bundle)
        hidden=self.run/'Hidden source'
        self.source.rename(hidden)
        inventory=lambda folder:{p.relative_to(folder).as_posix():sha256(p.read_bytes())
            for p in folder.rglob('*') if p.is_file()}
        before=inventory(bundle)
        try:
            assert not self.source.exists()
            game=bundle/'game.json'
            engine=bundle/json.loads(game.read_text())['engine']['executable']
            external=self.run/'External working directory'
            external.mkdir()
            saves=self.run/'External saves'
            saves.mkdir()
            inspected=self.cli(engine,'game','inspect',self.native(game),cwd=external)
            assert inspected['needs_irradiance_volumes'] and inspected['revision']==self.revision
            trace=self.run/'relocated-wire'
            output=self.run/'relocated.bmp'
            with WorldClient.open_game(engine,self.native(game),save_root=self.native(saves),cwd=external,
                                       trace_directory=trace,trace_limit_bytes=1024*1024) as client:
                state=client.call('runtime.status')
                params=dict(session_id=state['session_id'],tick=0,camera=CAMERA,path=self.native(output),
                    width=WIDTH,height=HEIGHT,samples=1,gpu=self.options.gpu,lighting_path=self.options.lighting_path,
                    reconstruction='none',capture_frames=2,profile=True,
                    scene_product_probes=[pixel(point,EYE) for point in PROBE_POINTS])
                actual=client.call('runtime.capture',params)
                assert client.call('session.close')['closed']
            assert client.transport.returncode==0 and client.cleanup_error is None
            assert actual['hardware'] and actual['capture_written'] and actual['frames_presented']==2 and not actual['nvrhi_errors']
            measured=dict(bmp=sha256(output.read_bytes()),probes=actual['render_diagnostics']['scene_products']['probes'])
            assert measured==reference,(measured,reference)
            assert inventory(bundle)==before
            self.report['checks']['relocated_game']=dict(inspect=inspected,inventory=before,
                capture=actual,witness=measured, source_unavailable=True, natural_exit=client.transport.returncode)
        finally:
            hidden.rename(self.source)

    def qualify_wet_boxes(self):
        self.author()
        donor, light = map(uid,range(9870,9872))
        texture = ((203,100,55),(61,149,113),(97,60,218),(166,196,76))
        source = self.run/'wet-floor.png'
        source.write_bytes(png(2,2,[x for texel in texture for x in (*texel,255)]))
        imported,=self.rpc(('asset.image.import',dict(source=self.native(source),color_space='srgb')))
        base = (.62,.51,.44)
        lamp = (.15,.2,.25)
        colors = (1.,.85,.7)
        darkening, light_intensity = .42,15.
        self.edit([dict(op='entity.create',id=donor,name='Wet textured panel'),
                   dict(op='entity.create',id=light,name='Point facing the panel'),
                   *box(donor,(0.,0.,-2.05),(1.4,1.2,.1),base),
                   component(donor,'PbrTextures',dict(base_color=dict(asset=imported['asset'],
                             mag_filter=9728,wrap_s=33071,wrap_t=33071))),
                   component(donor,'SurfaceWetness',dict(capacity_nm=38000,retention_q16=59000,
                       drying_nm_per_second=950,probe_local_m=[0,1,0],darkening=darkening,roughness_factor=.28)),
                   component(light,'Transform',transform(lamp)),
                   component(light,'Light',dict(kind='point',color=colors,intensity=light_intensity,enabled=True,range=5.))])

        def reference(count):
            result=[0.,0.,0.]
            steps=(1.4/count,1.2/count)
            for j in range(count):
                y=steps[1]*(j+.5)-.6
                for i in range(count):
                    x=steps[0]*(i+.5)-.7
                    sample=texture[(y>=0)*2+(x>=0)]
                    light_r2=(x-lamp[0])**2+(y-lamp[1])**2+(2+lamp[2])**2
                    direct=light_intensity*(2+lamp[2])/light_r2**1.5*(1-light_r2**2/5**4)
                    transfer=4/(4+x*x+y*y)**2
                    for c in range(3):
                        t=sample[c]/255
                        value=t/12.92 if t<=.04045 else ((t+.055)/1.055)**2.4
                        result[c]+=base[c]*colors[c]*value*direct*transfer
            return [r*math.prod(steps)*.96/math.pi for r in result]

        script=Path(__file__).resolve().parents[1]/'examples/room-irradiance/bake.py'
        cmd=[sys.executable,script,self.world,'--environment',ENV,'--box',donor,'--point',light,
            '--zone',-.75,-.75,-.75,.75,.75,.75,'--samples-per-axis',3072]
        def reject(args,error):
            before=self.world.read_bytes()
            try:
                self.invoke([*cmd,*args])
            except RuntimeError:
                failed=self.report['calls'][-1]
                assert failed['exit_code']==2 and not failed['stdout'] and error in failed['stderr'],failed
            else:
                raise AssertionError(f'Expected wet donor rejection: {error}')
            assert self.world.read_bytes()==before

        reject([], 'needs --box-wetness')
        reject(['--box-wetness',donor,'nan'], 'fraction in [0, 1]')
        reject(['--box-wetness',light,'.5'], 'must name a selected --box')
        expected=reference(256)
        assert max(abs(a-b) for a,b in zip(expected,reference(128),strict=True))<1e-6
        records={}
        for fraction in (0.,.5,1.):
            plan=json.loads(self.invoke([*cmd,'--box-wetness',donor,fraction]))
            face=plan['params']['ops'][0]['value']['irradiance_volumes'][0]['irradiance'][5]
            if fraction==0.:
                assert all(abs(a-b)<.04*b for a,b in zip(face,expected,strict=True)),(face,expected)
            else:
                assert all(abs(a-b*(1-fraction*darkening))<2e-7
                           for a,b in zip(face,records['0.0'],strict=True)),face
            accepted=json.loads(self.invoke([self.binary,'world',self.native(self.world)],stdin=json.dumps(plan)+'\n'))['result']
            assert accepted['committed'] and accepted['revision']==self.revision+1
            self.revision=accepted['revision']
            records[str(fraction)]=face
        self.report['checks']['wet_textured_box']=dict(reference=expected,samples=records)

    def qualify_textured_meshes(self):
        self.author()
        donor,blocker,source = map(uid,range(9850,9853))
        base = ((205,72,42),(50,180,112),(110,96,220),(236,147,77))
        emission = ((80,200,30),(150,70,55),(40,58,210),(186,120,42))
        metal = ((226,140,15),(5,60,224),(156,201,110),(14,23,179))
        override = ((137,55,100),(20,140,120),(180,235,40),(70,47,191))
        base_factor, emit_factor, metal_factor = (.6,.5,.4),(.2,.16,.135),.8
        light_pos = (.3,.1,.4)
        light_rgb = (1.,.8,.63)
        candela,range_m = 19.,6.
        def pixels(entries):
            return png(2,2,[n for rgb in entries for n in (*rgb,255)])

        colored = dict(emissiveFactor=emit_factor, emissiveTexture=dict(index=1),
            pbrMetallicRoughness=dict(baseColorFactor=(*base_factor,1.),baseColorTexture=dict(index=0),
                                      metallicFactor=metal_factor,metallicRoughnessTexture=dict(index=2)))
        u0,u1,v0,v1 = -.375,1.125,-.25,1.25
        desc,blob=quad([pixels(t) for t in (base,emission,metal)],colored,
                       sampler=dict(magFilter=9728,minFilter=9728,wrapS=10497,wrapT=33648),
                       uvs=[(u0,v1),(u1,v1),(u1,v0),(u0,v0)])
        path=self.run/'textured-donor.glb'
        path.write_bytes(glb(desc,blob))
        imported,=self.rpc(('asset.import',dict(source=self.native(path))))
        override_src=self.run/'base-override.png'
        override_src.write_bytes(pixels(override))
        replacement,=self.rpc(('asset.image.import',dict(source=self.native(override_src),color_space='srgb')))
        asset=imported['asset']
        width,height,dist = 1.5,1.3,1.7
        pose=transform((0.,0.,-dist),scale=(width/2,height/2,1.))
        self.edit([dict(op='entity.create',id=i,name=name) for i,name in
                   ((donor,'Textured donor'),(blocker,'Opaque blocker'),(source,'Diffuse source'))]+[
                   component(donor,'Transform',pose),component(donor,'StaticMesh',dict(asset=asset,primitive=0,visible=True)),
                   component(blocker,'Transform',transform((0.,0.,-1.),(0.,1.,0.,0.),(1.,1.,1.))),
                   component(blocker,'StaticMesh',dict(asset=asset,primitive=0,visible=True)),
                   component(source,'Transform',transform(light_pos)),
                   component(source,'Light',dict(kind='point',intensity=candela,range=range_m,enabled=True,color=light_rgb))])

        def srgb(value):
            c=value/255.
            return c/12.92 if c<.04045 else ((c+.055)/1.055)**2.4

        def reference(use_override, divisions):
            rgb=[0.,0.,0.]
            weights=[(i+.5)/divisions for i in range(divisions)]
            srgb_base=[tuple(map(srgb,p)) for p in base]
            srgb_override=[tuple(map(srgb,p)) for p in override]
            srgb_emission=[tuple(map(srgb,p)) for p in emission]
            for py in weights:
                y=(py-.5)*height
                v=v1-py*(v1-v0)
                # Mirror intervals alternate direction at normalized seams.
                tile=math.floor(v)
                vv=1-(v-tile) if tile%2 else v-tile
                for px in weights:
                    x=(px-.5)*width
                    u=u0+px*(u1-u0)
                    pos=int(vv>=.5)*2+int((u%1.)>=.5)
                    surface_base=srgb_base[pos]
                    outgoing=srgb_emission[pos]
                    if use_override:
                        # Clamp corners at each center, then interpolate the
                        # four predecoded sRGB texels in linear light.
                        s=max(0.,min(1.,u*2-.5))
                        t=max(0.,min(1.,v*2-.5))
                        surface_base=tuple((1-s)*(1-t)*a+s*(1-t)*b+(1-s)*t*c+s*t*d
                                           for a,b,c,d in zip(*srgb_override,strict=True))
                        # Clearing the map leaves the authored emission factor.
                        outgoing=(1.,1.,1.)
                    diffuse=1-metal_factor*metal[pos][2]/255.
                    dz=light_pos[2]+dist
                    light_r2=(x-light_pos[0])**2+(y-light_pos[1])**2+dz*dz
                    irradiance=candela*dz/(light_r2**1.5)*(1-light_r2**2/range_m**4)
                    transport=dist**2/(dist*dist+x*x+y*y)**2
                    for channel in range(3):
                        radiance=(outgoing[channel]*emit_factor[channel]+surface_base[channel]*base_factor[channel]
                                  *diffuse*light_rgb[channel]*irradiance*.96/math.pi)
                        rgb[channel]+=radiance*transport
            return [n*width*height/divisions**2 for n in rgb]

        baker=Path(__file__).resolve().parents[1]/'examples/room-irradiance/bake.py'
        def plan(*blockers):
            argv=[sys.executable,baker,self.world,'--environment',ENV,'--samples-per-axis',3072,
                  '--mesh',donor,'--point',source,'--probe',0,0,0,'--minimum',-.8,-.8,-.8,'--maximum',.8,.8,.8]
            for entity in blockers:
                argv.extend(['--mesh-occluder',entity])
            request=json.loads(self.invoke(argv))
            assert request['params']['base_revision']==self.revision
            return request,request['params']['ops'][0]['value']['irradiance_volumes'][0]['irradiance'][5]

        results={}
        for key,use_override in (('inherited',False),('override',True)):
            if use_override:
                # Replacing base and clearing emissive keeps the inherited
                # metallic map and opaque geometry active.
                self.edit([component(donor,'PbrTextures',dict(base_color=dict(asset=replacement['asset'],
                    wrap_s=33071,wrap_t=33071,mag_filter=9729),emissive=None))])
            request,actual=plan()
            expected,coarse=(reference(use_override,n) for n in (480,240))
            assert all(abs(a-b)<.003 for a,b in zip(expected,coarse,strict=True)), (expected,coarse)
            assert all(abs(a-b)<.04*b for a,b in zip(actual,expected,strict=True)), (actual,expected)
            native=json.loads(self.invoke([self.binary,'world',self.native(self.world)],stdin=json.dumps(request)+'\n'))['result']
            assert native['committed'] and native['revision']==self.revision+1
            self.revision=native['revision']
            results[key]=dict(observed=actual,reference=expected)
        _,masked=plan(blocker)
        assert masked==[0.,0.,0.]
        self.report['checks']['textured_room_mesh']=results | dict(opaque_blocker=masked)

    def qualify_meshes(self):
        self.author()
        donor,blocker,light = map(uid,range(9840,9843))
        emission = [.7,.23,.11]
        def model(alpha=False):
            # First primitive is deliberately irrelevant to the bake. The
            # selected second primitive starts after its full vertex/index data.
            vertices = [(i*.5-.5,j*.5-.5,0.) for j in range(3) for i in range(3)]
            indices = [index for origin in (0,1,3,4) for index in
                       (origin,origin+1,origin+4,origin,origin+4,origin+3)]
            positions = b''.join(struct.pack('<3f',*v) for v in vertices)
            topology = b''.join(struct.pack('<H',i) for i in indices)
            blob = positions+topology
            mat=dict(emissiveFactor=emission, pbrMetallicRoughness=dict(baseColorFactor=[.6,.5,.4,1.],
                     metallicFactor=0.,roughnessFactor=.8))
            if alpha:
                mat['alphaMode']='MASK'
            refs = [dict(attributes=dict(POSITION=0),indices=1,material=i) for i in range(2)]
            document=dict(asset=dict(version='2.0'),buffers=[dict(byteLength=len(blob))],
                bufferViews=[dict(buffer=0,byteLength=len(positions)),
                             dict(buffer=0,byteOffset=len(positions),byteLength=len(topology))],
                accessors=[dict(bufferView=0,componentType=5126,count=len(vertices),type='VEC3',
                                min=[-.5,-.5,0.],max=[.5,.5,0.]),
                           dict(bufferView=1,componentType=5123,count=len(indices),type='SCALAR')],
                materials=[dict(emissiveFactor=[0.,0.,0.]),mat],meshes=[dict(primitives=refs)],
                nodes=[dict(mesh=0,translation=[9.,0.,0.])],scenes=[dict(nodes=[0])],scene=0)
            path=self.run/('masked-panel.glb' if alpha else 'panel.glb')
            path.write_bytes(glb(document,blob))
            imported,=self.rpc(('asset.import',dict(source=self.native(path))))
            return imported['asset']

        asset, alpha_asset = model(),model(alpha=True)
        def binding(entity, content=asset, visible=True):
            return component(entity,'StaticMesh',dict(asset=content,primitive=1,visible=visible))
        q=math.sqrt(.5)
        pose=transform((0.,0.,-2.),(0.,0.,q,q),(1.1,.7,1.))
        self.edit([dict(op='entity.create',id=i,name=name) for i,name in
                   ((donor,'Imported donor'),(blocker,'Imported occluder'),(light,'Diffuse test point'))]+[
            component(donor,'Transform',pose),binding(donor),
            component(blocker,'Transform',transform((0.,0.,.25),(0,1,0,0),(1.3,1.3,1))),
            binding(blocker),component(blocker,'PbrMaterial',material(BLACK)),
            component(light,'Transform',transform((0.,0.,.5))),
            component(light,'Light',dict(kind='point',color=[1,1,1],intensity=12.,range=5.,enabled=True))])
        baker=Path(__file__).resolve().parents[1]/'examples/room-irradiance/bake.py'
        def run(meshes,options=(),error=None):
            cmd=[sys.executable,baker,self.world,'--environment',ENV,'--samples-per-axis',3072,*options]
            for identifier in meshes:
                cmd.extend(['--mesh',identifier])
            if '--zone' not in options and '--probe' not in options:
                cmd.extend(['--probe',0,0,0,'--minimum',-.8,-.8,-.8,'--maximum',.8,.8,.8])
            before=self.world.read_bytes()
            if error is not None:
                try:
                    self.invoke(cmd)
                except RuntimeError:
                    failed=self.report['calls'][-1]
                    assert failed['exit_code']==2 and not failed['stdout'] and error in failed['stderr'],failed
                else:
                    raise AssertionError(f'Expected mesh bake to reject: {error}')
                assert self.world.read_bytes()==before
                return None,None
            request=json.loads(self.invoke(cmd))
            assert request['params']['base_revision']==self.revision and self.world.read_bytes()==before
            return request,request['params']['ops'][0]['value']['irradiance_volumes'][0]

        request,room=run((donor,))
        def integral(divisions):
            # Area-domain midpoint integration of a rectangle 2 m away.
            # Entity yaw swaps the two in-plane scales, leaving area fixed.
            width,height=.7,1.1
            return math.fsum(4/(4+((i+.5)/divisions-.5)**2*width**2+
                ((j+.5)/divisions-.5)**2*height**2)**2 for i in range(divisions) for j in range(divisions)
                )*width*height/divisions**2
        factor=integral(256)
        assert abs(factor-integral(128))<1e-6
        actual=room['irradiance'][5]
        expected=[factor*c for c in emission]
        assert all(abs(a-b)<.03*b for a,b in zip(actual,expected,strict=True)),(actual,expected)
        stored=json.loads(self.invoke([self.binary,'world',self.native(self.world)],stdin=json.dumps(request)+'\n'))['result']
        assert stored['committed'] and stored['revision']==self.revision+1
        self.revision=stored['revision']
        current,=self.rpc(('world.lighting',{}))
        assert all(abs(a-b)<1e-7 for a,b in zip(current['irradiance_volumes'][0]['irradiance'][5],actual,strict=True))
        _,automatic=run((donor,),('--zone',-.8,-.8,-.8,.8,.8,.8))
        assert automatic==room

        # The same opaque plane is invisible as a back face along a
        # probe ray, yet blocks that ray when its visible face faces the
        # probe. It sits in front of the emitter in all three versions.
        away_wall = transform((0.,0.,-1.),(0,1,0,0),(1.3,1.3,1))
        front_wall = transform((0.,0.,-1.),(0,0,0,1),(1.3,1.3,1))
        self.edit([component(blocker,'Transform',away_wall)])
        _,behind_back = run((donor,blocker))
        assert behind_back['irradiance']==room['irradiance']
        self.edit([component(blocker,'Transform',front_wall)])
        _,behind_front = run((donor,blocker))
        assert all(not any(face) for face in behind_front['irradiance'])
        self.edit([component(blocker,'Transform',away_wall),
                   component(blocker,'PbrMaterial',material(BLACK) | dict(double_sided=True))])
        _,behind_double = run((donor,blocker))
        assert all(not any(face) for face in behind_double['irradiance'])
        self.edit([component(blocker,'Transform',transform((0.,0.,.25),(0,1,0,0),(1.3,1.3,1))),
                   component(blocker,'PbrMaterial',material(BLACK))])

        self.edit([component(donor,'Transform',transform((0.,0.,-2.),(0.,1.,0.,0.),(1.1,.7,1.)))])
        _,back=run((donor,))
        assert all(not any(face) for face in back['irradiance'])
        self.edit([component(donor,'PbrMaterial',material(BASE) | dict(double_sided=True,emissive=emission))])
        _,two_sided=run((donor,))
        assert two_sided['irradiance'][5][0]>.10
        self.edit([component(donor,'Transform',pose),component(donor,'PbrMaterial',material(BASE))])
        _,lit=run((donor,),('--point',light))
        assert lit['irradiance'][5][0]>.025
        _,blocked=run((donor,blocker),('--point',light))
        assert all(not any(face) for face in blocked['irradiance'])
        # Reversing winding changes no donor-to-light shadow result.
        self.edit([component(blocker,'Transform',transform((0.,0.,.25),(0,0,0,1),(1.3,1.3,1)))])
        _,reverse_blocked=run((donor,blocker),('--point',light))
        assert reverse_blocked['irradiance']==blocked['irradiance']
        run((donor,FLOOR),error='StaticMesh')
        self.edit([binding(donor,visible=False)])
        run((donor,),error='visible static mesh')
        self.edit([binding(donor,alpha_asset),dict(op='component.remove',id=donor,type='PbrMaterial')])
        run((donor,),error='opaque material')
        run((),('--mesh-occluder',donor),error='opaque material')
        self.edit([binding(donor)])
        run((donor,),('--probe',0,0,-2,'--minimum',-.5,-.5,-2.5,'--maximum',.5,.5,-1.5),
            error='probe must be in free space')
        # A file at the correct path with the wrong content cannot stand in
        # for immutable cooked geometry. Restore the actual imported product.
        package=Path(str(self.world)+'.assets')/(asset+'.pmodel')
        original=package.read_bytes()
        try:
            package.write_bytes(original[:-1]+bytes([original[-1]^1]))
            run((donor,),error='content hash differs')
        finally:
            package.write_bytes(original)
        self.report['checks']['cooked_mesh_room']=dict(actual=actual,reference=expected,
            backface=back['irradiance'],two_sided=two_sided['irradiance'][5],
            emitter_behind_back=behind_back['irradiance'][5],
            emitter_behind_front=behind_front['irradiance'][5],
            emitter_behind_double=behind_double['irradiance'][5],
            lit=lit['irradiance'][5],blocked=blocked['irradiance'],
            reverse_blocked=reverse_blocked['irradiance'])

    def qualify_spots(self):
        self.author()
        donor, blocker, source = map(uid,range(9830,9833))
        panel = .64
        offset = .2
        probe = (.2,0.,-.8)
        bounds = ((-1.,-.65,-1.5),(1.4,.65,-.2))
        light_color = [1.,.7,.45]
        material_color = [.6,.48,.3]
        strength, reach = 15., 4.
        inner, outer = 8., 25.
        front_z = -2.
        aim = -math.atan2(offset,-front_z)
        def pose(yaw):
            return transform((0.,0.,0.),(0.,math.sin(yaw/2),0.,math.cos(yaw/2)))

        def light(enabled=True, radius=reach):
            return component(source,'Light',dict(kind='spot',color=light_color,intensity=strength,enabled=enabled,
                                                 range=radius,inner_angle=inner,outer_angle=outer))

        self.edit([dict(op='entity.create',id=i,name=name) for i,name in
                   ((donor,'Spot donor'),(blocker,'Source-side occluder'),(source,'Baked photometric spot'))]+[
                   *box(donor,(offset,0.,front_z-.05),(panel,panel,.1),material_color),
                   component(source,'Transform',pose(aim)),light()])

        def reference(yaw, divisions):
            # Projected solid angle of the finite donor at the probe. Sample
            # donor area uniformly rather than tracing cosine directions.
            step = panel/divisions
            coords = [(i+.5)*step-panel/2 for i in range(divisions)]
            cos_inner,cos_outer = (math.cos(math.radians(a)) for a in (inner,outer))
            acc = 0.
            for px in coords:
                for py in coords:
                    absolute_x = offset+px
                    lamp_r2 = absolute_x*absolute_x+py*py+front_z*front_z
                    radius = math.sqrt(lamp_r2)
                    lamp_cos = (-math.sin(yaw)*absolute_x-math.cos(yaw)*front_z)/radius
                    transition = min(1.,max(0.,(lamp_cos-cos_outer)/(cos_inner-cos_outer)))
                    irradiance = strength*(-front_z/radius)*(1-(radius/reach)**4)*transition**2/lamp_r2
                    separation = probe[2]-front_z
                    receiver_r2 = px*px+py*py+separation*separation
                    acc += irradiance*separation*separation/(receiver_r2*receiver_r2)
            return [acc*step*step*.96/math.pi*a*c for a,c in zip(material_color,light_color,strict=True)]

        baker = Path(__file__).resolve().parents[1]/'examples/room-irradiance/bake.py'
        def plan(*geometry, source_flag='--spot'):
            cmd = [sys.executable,baker,self.world,'--environment',ENV,source_flag,source,
                   '--samples-per-axis',3072,'--probe',*probe,'--minimum',*bounds[0],'--maximum',*bounds[1]]
            for entity in geometry:
                cmd.extend(['--box',entity])
            request=json.loads(self.invoke(cmd))
            assert request['params']['base_revision']==self.revision
            return request

        def volume(plan):
            return plan['params']['ops'][0]['value']['irradiance_volumes'][0]

        def observe(label,yaw):
            request=plan(donor)
            coarse,expected=(reference(yaw,g) for g in (256,512))
            assert max(abs(a-b) for a,b in zip(coarse,expected,strict=True))<1e-6
            face=volume(request)['irradiance'][5]
            assert all(abs(a-b)<.02*b for a,b in zip(face,expected,strict=True)), (label,face,expected)
            receipt=json.loads(self.invoke([self.binary,'world',self.native(self.world)],stdin=json.dumps(request)+'\n'))['result']
            assert receipt['committed'] and receipt['revision']==self.revision+1
            self.revision=receipt['revision']
            current,=self.rpc(('world.lighting',{}))
            stored = current['irradiance_volumes'][0]['irradiance'][5]
            assert all(abs(a-b)<1e-7 for a,b in zip(stored,face,strict=True))
            native_spot = next(light for light in current['lights'] if light['id']==source)
            assert math.dist(native_spot['direction'],(-math.sin(yaw),0.,-math.cos(yaw)))<1e-8
            assert native_spot['inner_angle']==inner and native_spot['outer_angle']==outer
            assert native_spot['range']==reach and native_spot['intensity']==strength
            return dict(irradiance=face,reference=expected)

        result = {'axis':observe('axis',aim)}
        off_axis = aim+math.radians(16.)
        self.edit([component(source,'Transform',pose(off_axis))])
        result['penumbra'] = observe('penumbra',off_axis)
        assert .15*result['axis']['irradiance'][0] < result['penumbra']['irradiance'][0] < .8*result['axis']['irradiance'][0]
        for label,operations,geometry in (
                ('outside_cone',[component(source,'Transform',pose(aim+math.radians(50.)))],(donor,)),
                ('short_range',[component(source,'Transform',pose(aim)),light(radius=1.9)],(donor,)),
                ('disabled',[light(enabled=False)],(donor,)),
                ('black_donor',[light(),component(donor,'PbrMaterial',material(BLACK))],(donor,)),
                ('source_path_blocked',[component(donor,'PbrMaterial',material(material_color)),
                    *box(blocker,(0.,0.,-.35),(.6,.6,.06),BLACK)],(donor,blocker))):
            self.edit(operations)
            dark=volume(plan(*geometry))
            assert all(not any(face) for face in dark['irradiance']), (label,dark)
            result[label]=dark['irradiance']
        before = self.world.read_bytes()
        try:
            plan(donor,source_flag='--point')
        except RuntimeError:
            failure=self.report['calls'][-1]
            assert failure['exit_code']==2 and not failure['stdout'] and 'must be a point light' in failure['stderr']
        else:
            raise AssertionError('Spotlight accepted using point-only option')
        assert self.world.read_bytes()==before
        self.report['checks']['photometric_spot']=result

    def qualify_zones(self):
        self.author()
        left, right = [(*minimum,*maximum) for minimum,maximum,_ in ROOMS]
        center = [(lo + hi) / 2 for lo,hi in zip(left[:3],left[3:],strict=True)]
        # Keep a 1.2 m doorway in the rear divider while the near jamb
        # masks the adjacent alcove from the off-camera donor.
        self.edit([*box(BACK,(0.,1.5,-6.6),(.2,3.,2.8),BLACK),
                   dict(op='entity.create',id=CENTER_OBSTRUCTION,name='Masonry post in lit zone'),
                   *box(CENTER_OBSTRUCTION,center,(.3,.45,.3),BLACK,angle=25)])
        geometry = (*GEO,CENTER_OBSTRUCTION)
        baker = Path(__file__).resolve().parents[1] / 'examples/room-irradiance/bake.py'
        base = [sys.executable,baker,self.world,'--environment',ENV,'--point',POINT,'--report-probes']
        for identifier in geometry:
            base.extend(['--box',identifier])

        def plan(*zones):
            command = list(base)
            for zone in zones:
                command.extend(['--zone',*zone])
            request = json.loads(self.invoke(command))
            placement_report = json.loads(self.report['calls'][-1]['stderr'])
            assert request['params']['base_revision'] == placement_report['base_revision'] == self.revision
            return request, placement_report['placements']

        before = self.world.read_bytes()
        overlapping = (*left[:3], *right[3:])
        filled = (-.1,1.4,-3.9,.1,1.6,-3.7)
        for label,zones,message in (
                ('overlap',(left,overlapping),'disjoint interiors'),
                ('duplicate',(left,left),'unique bounds'),
                ('filled',(left,filled),'No free probe candidate'),
                ('over-cap',tuple((x,.01,-7,x+1,3,-.7) for x in range(5)),'at most four')):
            try:
                plan(*zones)
            except RuntimeError:
                failure=self.report['calls'][-1]
                assert failure['exit_code']==2 and not failure['stdout'] and message in failure['stderr'], label
            else:
                raise AssertionError(f'Invalid zone plan accepted: {label}')
            assert self.world.read_bytes()==before

        request, placements = plan(left,right)
        repeat_request, repeat_placements = plan(left,right)
        assert request['params']['ops'] == repeat_request['params']['ops']
        assert placements == repeat_placements and self.world.read_bytes()==before
        assert placements[0]['probe_m'] != center
        assert math.dist(placements[1]['probe_m'], [(lo+hi)/2 for lo,hi in zip(right[:3],right[3:],strict=True)]) < 1e-12
        rooms = request['params']['ops'][0]['value']['irradiance_volumes']
        assert rooms[0]['irradiance'][4][0]>.02
        assert all(not any(face) for face in rooms[1]['irradiance'])
        for placement,room in zip(placements,rooms,strict=True):
            manual = bake(json.loads(before),geometry,[POINT],placement['probe_m'],placement['minimum_m'],placement['maximum_m'])
            assert json.dumps(room,sort_keys=True) == json.dumps(manual,sort_keys=True)

        def apply(request):
            response = self.invoke([self.binary,'world',self.native(self.world)],stdin=json.dumps(request)+'\n')
            result = json.loads(response)['result']
            assert result['committed'] and result['revision']==self.revision+1
            self.revision = result['revision']

        omitted = self.frame('zones-omitted')
        apply(request)
        localized = self.frame('zones-automatic')
        self.check_effect(omitted,localized,rooms)
        saved = self.world.read_bytes()
        response = self.invoke([self.binary,'world',self.native(self.world)],stdin=json.dumps(repeat_request)+'\n')
        assert 'error' in json.loads(response) and self.world.read_bytes()==saved
        refresh,_ = plan(left)
        refreshed = refresh['params']['ops'][0]['value']['irradiance_volumes']
        assert len(refreshed)==2 and refreshed[1]==json.loads(saved)['entities'][ENV]['components']['LightingEnvironment']['irradiance_volumes'][1]
        apply(refresh)
        assert self.frame('zones-rebaked')==localized
        source = rooms[0]
        wide=source | dict(maximum_m=right[3:])
        self.edit([self.environment([wide])])
        global_frame = self.frame('zones-room-wide')
        if localized:
            for i,(plain,broad,split) in enumerate(zip(omitted['probes'],global_frame['probes'],localized['probes'],strict=True)):
                if i < 2:
                    assert broad==split
                else:
                    assert plain==split and broad['raw_hdr'][0]-plain['raw_hdr'][0]>.004
                assert plain['depth']==broad['depth'] and plain['shading_normal']==broad['shading_normal']
        self.report['checks']['automatic_zones']=dict(placements=placements,rooms=rooms)

    def qualify(self):
        self.report['checks']['uniform_radiance']=uniform_radiance_control()
        self.report['checks']['sampling_quality']=sampling_quality_control()
        self.author()
        self.rejects_moving_entities()
        red=self.rooms()
        self.edit([dict(op='component.remove',id=DONOR,type='PbrMaterial')])
        assert self.rooms()==red, 'Mesh-only donor did not use the authored dielectric default'
        self.edit([component(DONOR,'PbrMaterial',material(RED))])
        assert sum(red[0]['irradiance'][4])>.03
        assert sum(map(sum,red[1]['irradiance']))==0,red
        self.rejects_overlap(red)
        clean=self.frame('omitted')
        if self.options.retained:
            assert self.frame('retained',binary=self.options.retained)==clean
        away_probe=[pixel(PROBE_POINTS[0],AWAY_EYE)]
        away_clean=self.frame('away-omitted',AWAY,away_probe)
        self.edit([self.environment([room | dict(strength=0) for room in red])])
        assert self.frame('zero-strength')==clean
        dependencies,=self.rpc(('world.dependencies',{}))
        assert dependencies['needs_irradiance_volumes']
        self.edit([self.environment(red)])
        (self.run/'sealed-room.json').write_bytes(self.world.read_bytes())
        active=self.frame('sealed-red')
        self.check_effect(clean,active,red)
        dimmed=[room | dict(strength=.5) for room in red]
        self.edit([self.environment(dimmed)])
        self.check_effect(clean,self.frame('sealed-half-strength'),dimmed)
        self.edit([self.environment(red)])
        away=self.frame('away-red',AWAY,away_probe)
        if away:
            away_delta=[x-y for x,y in zip(away['probes'][0]['raw_hdr'],away_clean['probes'][0]['raw_hdr'],strict=True)]
            expected=[x*BASE[i]*SCALAR for i,x in enumerate(red[0]['irradiance'][4])]
            assert all(abs(a-b)<.0015 for a,b in zip(away_delta,expected,strict=True)),(away_delta,expected)
        self.edit([component(DONOR,'PbrMaterial',material(BLUE))])
        blue=self.rooms()
        assert blue[0]['irradiance'][4][2]>blue[0]['irradiance'][4][0]*10
        self.edit([self.environment(blue)])
        self.check_effect(clean,self.frame('sealed-blue'),blue)
        self.edit([component(DONOR,'PbrMaterial',material(BLACK))])
        dark=self.rooms()
        assert all(sum(map(sum,item['irradiance']))==0 for item in dark)
        self.edit([self.environment(dark)])
        assert self.frame('dark-donor')==clean
        self.edit([component(DONOR,'PbrMaterial',material(RED)),dict(op='component.remove',id=SEALED,type='MeshRenderer'),
            dict(op='component.remove',id=SEALED,type='PbrMaterial'),self.environment()])
        open_geometry = tuple(identifier for identifier in GEO if identifier != SEALED)
        opened=self.rooms(open_geometry)
        assert sum(map(sum,opened[1]['irradiance']))>.001,opened
        opened_clean=self.frame('doorway-omitted')
        self.edit([self.environment(opened)])
        doorway=self.frame('doorway-red')
        self.check_effect(opened_clean,doorway,opened)
        if self.options.runtime is not None:
            assert self.options.gpu is not None
            self.export_hidden(doorway)
        self.check_sampling_transaction(opened, open_geometry)
        self.report['checks']['bakes']=dict(red=red,blue=blue,dark=dark,doorway=opened)

    def run_checks(self):
        try:
            if self.options.wet_boxes:
                self.qualify_wet_boxes()
            elif self.options.textured_meshes:
                self.qualify_textured_meshes()
            elif self.options.mesh_geometry:
                self.qualify_meshes()
            elif self.options.spot_lights:
                self.qualify_spots()
            elif self.options.auto_zones:
                self.qualify_zones()
            else:
                self.qualify()
            self.report['passed']=True
        except BaseException:
            self.report['failure']=traceback.format_exc()
            raise
        finally:
            output=self.run/'evidence.json'
            output.write_text(json.dumps(self.report,indent=2,allow_nan=False)+'\n')
            print(output)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('binary',type=Path)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--gpu',type=int)
    modes=p.add_mutually_exclusive_group()
    modes.add_argument('--auto-zones',action='store_true',help='compare automatic zones with a room-wide bake')
    modes.add_argument('--spot-lights',action='store_true',help='test photometric spot bakes against a projected-area integral')
    modes.add_argument('--mesh-geometry',action='store_true',help='test cooked mesh donors and occluders against an area integral')
    modes.add_argument('--textured-meshes',action='store_true',help='test embedded and overridden maps against an area integral')
    modes.add_argument('--wet-boxes',action='store_true',help='test textured box UVs and static surface film inputs')
    p.add_argument('--retained',type=Path)
    p.add_argument('--runtime',type=Path)
    p.add_argument('--windows-interop',action='store_true')
    p.add_argument('--lighting-path',choices=('forward','deferred'),default='forward')
    Room(p.parse_args()).run_checks()
