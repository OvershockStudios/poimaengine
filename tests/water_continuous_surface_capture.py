#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Native fitted-interface observation and optical gap witness.

Run on a candidate exposing continuous fitted optics. Omit --gpu for headless
water and listener observations. The fixture uses only original geometry.
"""
import argparse
import json
import math
from pathlib import Path
import tempfile
import traceback

from height_fog_capture import environment
from water_optics_capture import fresnel
from world_particles_contract import ParticleContract, near_vector, transform
from world_terrain_contract import file_hash
from world_water_contract import CELLS, TILES, WaterContract, bed, cell_center, component, success, uid


STAGES = {(0,0): 5.40, (1,0): 5.52, (2,0): 5.85,
          (0,1): 5.46, (1,1): 5.56, (3,1): 4.50}
AMBIENT = (.70,.33,.08)
BACKING = (.05,.10,.35)
PROFILE = dict(max_stage_step_m=.2)
MEDIUM = dict(cutoff_hz=900,gain=.6,full_depth_m=.1)
STYLE = dict(scale_m=.26,density_scale=.48)
TRANSPORT = dict(max_depth_m=.7,min_froude=.05,half_life_s=1,source_strength=1)
SIZE = (321,181)
LENS = dict(vertical_fov=46,near=.02,far=20)
SITES = [(157,90),(159,90),(160,90),(161,90),(163,90)]
OPEN, CLOSED, FALL, LISTENER, FLOAT = map(uid, (8820,8821,8822,8823,8824))
EYE = (11.02,5.44,-3.50)
POSITIONS = ((10.5, 5.3,-3.5),(11.5,5.3,-3.5), (10.999,5.3,-3.5),(11.0,5.3,-3.5),(11.001,5.3,-3.5),
             (10.999,5.3,-2.5),(11.001,5.3,-2.5),
             (11.999,5.3,-3.5),(12.001,5.3,-3.5),
             (12.5,4.56,-2.5),(12.98,4.47,-2.5),(13.02,4.47,-2.5), EYE)
HEIGHTS = (5.40,5.52,5.45988,5.46,5.46012,5.46,5.56,5.52,5.85,None,4.5025,4.50,5.4624)


def facing(source,target):
    dx,dy,dz=(b-a for a,b in zip(source,target,strict=True))
    yaw=math.atan2(-dx,-dz)/2
    pitch=math.atan2(dy,math.hypot(dx,dz))/2
    return [math.cos(yaw)*math.sin(pitch),math.sin(yaw)*math.cos(pitch),
            -math.sin(yaw)*math.sin(pitch),math.cos(yaw)*math.cos(pitch)]


def near(a,b,tolerance=2e-6):
    assert math.isclose(a,b,rel_tol=0.,abs_tol=tolerance), (a,b)


class SurfaceFixture(WaterContract):
    owner=ParticleContract.owner

    def author(self):
        recipe,_,revision=self.arm_terrain()
        operations=[dict(op='component.remove',id=uid(1),type=k) for k in ('BoxCollider','MeshRenderer')]
        operations += [dict(op='component.remove',id=uid(5),type='Light'),
            component(uid(4),'LightingEnvironment',environment() | dict(ambient=AMBIENT))]
        backing=uid(8825)
        operations += [dict(op='entity.create',id=backing,name='Contrasting optical receiver'),
            component(backing,'Transform',transform((11.40,5.08,-3.50)) | dict(scale=[.60,.01,.35])),
            component(backing,'MeshRenderer',dict(primitive='box',visible=True,cast_shadows=False,
                                                  receive_shadows=False,albedo=[0,0,0])),
            component(backing,'PbrMaterial',dict(base_color=[0,0,0],metallic=1,roughness=.9,
                                                 double_sided=False,emissive=BACKING))]
        cameras = (
            (OPEN,(10.35,6.10,-3.50),(11.0,5.46,-3.50)),
            (CLOSED,(10.35,6.15,-2.50),(11.0,5.51,-2.50)),
            (FALL,(11.35,6.325,-3.50),(12.0,5.685,-3.50)),
            (LISTENER,EYE,(11.02,5.44,-4.5)),
        )
        for entity,eye,target in cameras:
            operations += [dict(op='entity.create',id=entity,name=f'Probe {entity}'),
                           component(entity,'Transform',transform(eye,facing(eye,target))),
                           component(entity,'Camera',LENS)]
        operations += [dict(op='entity.create',id=FLOAT,name='Hydraulic buoyancy probe'),
                       component(FLOAT,'Transform',transform((11.03,5.49,-3.50))),
                       component(FLOAT,'BoxCollider',dict(half_extents=[.018,.035,.035],motion='dynamic',
                           mass=.05,friction=.5,restitution=0,buoyancy={}))]
        revision=success(self.world_calls(self.transaction(revision,8800,*operations))[0])['revision']
        terrain=dict(source=recipe.name)
        self.plan = dict(revision=revision,terrain=terrain,tile_entities=TILES,
             expected_terrain_recipe_sha256=self.terrain['recipe_sha256'],
             grid=dict(cells_x=4,cells_z=2,cell_size_m=1,origin_x_m=10,origin_z_m=-4,relaxation_per_second=0),
             initial_depths_m=[STAGES[c]-bed(*cell_center(c)) if c in STAGES else 0 for c in CELLS],
             optics=dict(extinction_per_m=[0,0,0],scattered_radiance=[0,0,0],follow_terrain=True),
             listener_audio=MEDIUM, faces=[dict(cell=[0,1],axis='x',openness=0)],
             currents=dict(max_speed_m_s=3,min_depth_m=.02))
        return revision

    def bind(self,revision,enabled,styled=False):
        params=self.plan | dict(revision=revision)
        if enabled:
            params['optics'] = params['optics'] | dict(continuous_surface=PROFILE)
        if styled:
            params['optics'] = params['optics'] | dict(foam_surface=STYLE)
            params['foam_transport'] = TRANSPORT
        plan=self.world_call('world.water.plan',**params)
        pin=plan['plan_sha256']
        assert self.world_call('world.water.cook',**params,expected_plan_sha256=pin)==plan
        assert file_hash(self.assets/(pin+'.pwater'))==pin
        return success(self.world_calls(self.transaction(revision,8801+int(enabled)+2*int(styled),dict(op='water.set',asset=pin)))[0])['revision']

    def capture(self,client,session,camera,label):
        path=self.root/f'{label}.bmp'
        report=client.call('runtime.capture',dict(session_id=session,tick=0,camera=camera,path=self.native(path),
            width=SIZE[0],height=SIZE[1],gpu=self.args.gpu, samples=1,capture_frames=2,
            lighting_path=self.args.lighting_path,scene_product_probes=[dict(x=x,y=y) for x,y in SITES]))
        assert report['hardware'] and report['capture_written'] and report['nvrhi_errors']==0,report
        return dict(report=report,sha256=file_hash(path))

    def observe(self,revision,enabled,styled=False):
        name='continuous' if enabled else 'legacy'
        if styled:
            name+='-style'
        data={}
        with self.owner(name) as (client,_):
            session=uid(8830)
            client.call('runtime.start',self.start(session,revision)['params'])
            segments=[dict(from_world=[p[0],6.5,p[2]],to_world=[p[0],4,p[2]]) for p in POSITIONS]
            params=dict(session_id=session,tick=0)
            state=client.call('runtime.water.inspect',dict(params,cells=CELLS,points=POSITIONS,segments=segments))
            listener=client.call('runtime.audio.inspect',dict(params,listener=LISTENER))
            data.update(water=state,listener=listener)
            if self.args.gpu is not None:
                data['captures']={key:self.capture(client,session,cam,f'{name}-{key}') for key,cam in (
                    ('open',OPEN),('closed',CLOSED),('drop',FALL),('listener',LISTENER))}
            client.call('runtime.step',self.step(session,0,1,8840)['params'])
            data['buoyancy']=client.call('runtime.water.inspect',dict(session_id=session,tick=1,bodies=[FLOAT]))['bodies']
            data['body']=client.call('runtime.entity',dict(session_id=session,tick=1,id=FLOAT))
            client.call('runtime.stop',dict(session_id=session))
        self.measurements[name]=data
        return data

    def run(self):
        revision=self.author()
        revision=self.bind(revision,False)
        before=self.observe(revision,False)
        near(before['listener']['listener_water']['submersion_m'], .08)
        if self.args.legacy_only:
            return
        revision=self.bind(revision,True)
        after=self.observe(revision,True)
        for key in ('cells','faces','volume_m3','last_step'):
            assert before['water'][key]==after['water'][key],key
        assert before['buoyancy']==after['buoyancy'] and before['body']==after['body']
        near(before['listener']['listener_water']['submersion_m'], .08)
        near(after['listener']['listener_water']['submersion_m'], .0224)
        for point,hit,height in zip(after['water']['points'],after['water']['segments'],HEIGHTS,strict=True):
            column=point['column']
            assert column['surface_model']=='continuous_fitted'
            owner=tuple(column['cell'])
            if owner in STAGES:
                near(column['hydraulic_center_stage_m'],STAGES[owner])
            if height is None:
                assert hit is None and point['column']['depth_m']==0
            else:
                near(hit['position_m'][1],height)
                near(point['column']['surface_height_m'],height)
        if self.args.water_style:
            for enabled,reference in ((False,before),(True,after)):
                revision=self.bind(revision,enabled,styled=True)
                held=self.observe(revision,enabled,styled=True)
                assert held['water']['volume_m3']==reference['water']['volume_m3']
                for cell,orig in zip(held['water']['cells'],reference['water']['cells'],strict=True):
                    assert cell['foam_transport']==dict(amount_m=0,coverage=0)
                    assert all(cell[field]==value for field,value in orig.items())
                for name,frame in held.get('captures',{}).items():
                    assert frame['sha256']==reference['captures'][name]['sha256']
                    optics=frame['report']['render_diagnostics']['water_optics']
                    assert ('continuous_surface' in optics) is enabled
                    assert optics['foam_surface']==dict(STYLE,active=False),optics
        if self.args.gpu is None:
            return
        old,new=(row['captures'] for row in (before,after))
        optics=new['listener']['report']['render_diagnostics']['water_optics']
        near(optics['camera_submersion_m'],.0224)
        info=optics['continuous_surface']
        near(info['camera_fitted_surface_m'],5.4624)
        near(info['camera_hydraulic_stage_m'],5.52)
        for label in ('closed','drop'):
            a,b=(rows[label]['report']['render_diagnostics']['scene_products']['probes'] for rows in (old,new))
            assert a==b,(label,a,b)
        a,b=(rows['open']['report']['render_diagnostics']['scene_products']['probes'] for rows in (old,new))
        for unjoined,joined in zip(a,b,strict=True):
            assert unjoined['depth']==joined['depth'] and unjoined['raw_hdr']==joined['raw_hdr']
        center=len(SITES)//2
        clear,styled=a[center],b[center]
        near_vector(clear['raw_hdr'],BACKING,tolerance=.001)
        near_vector(clear['raw_hdr'],clear['resolved_hdr'],tolerance=.001)
        # In this case the centerline joins two faces under a +0.12 m/m
        # grade. The central ray approaches from the lower side and the
        # optical surface normal has a known -X component.
        ray=(.65,-.64,0); normal=(-.12,1,0)
        dot=-sum(u*v for u,v in zip(ray,normal,strict=True))/(math.hypot(*ray)*math.hypot(*normal))
        reflectance=fresnel(-dot)
        expected=[(1-reflectance)*raw+reflectance*r for raw,r in zip(clear['raw_hdr'],AMBIENT,strict=True)]
        near_vector(styled['resolved_hdr'],expected,tolerance=.003)
        assert math.dist(styled['resolved_hdr'],clear['resolved_hdr'])>.004


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--gpu',type=int)
    parser.add_argument('--lighting-path',default='forward')
    parser.add_argument('--windows-interop',action='store_true')
    parser.add_argument('--water-style',action='store_true')
    parser.add_argument('--legacy-only',action='store_true')
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    root=Path(tempfile.mkdtemp(prefix='fitted-interface-',dir=args.output))
    fixture=SurfaceFixture(args,root)
    summary=dict(passed=False,calls=fixture.calls,measurements=fixture.measurements)
    try:
        fixture.run()
        summary['passed']=True
    except BaseException:
        summary['failure']=traceback.format_exc()
        raise
    finally:
        path=root/'evidence.json'
        path.write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
        print(path)
if __name__=='__main__': main()
