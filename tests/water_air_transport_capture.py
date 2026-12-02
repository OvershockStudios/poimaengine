#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare joined air and water with an independent rotated shoreline oracle."""

import argparse
import json
import math
from pathlib import Path
import tempfile
import traceback

from height_fog_capture import Board, author_board, environment
from water_optics_capture import AMBIENT, OPTICS
from water_refraction_capture import LENS
from water_terrain_fit_capture import AIR, EYE, SURFACE, TerrainFitContract
from world_particles_contract import transform
from world_terrain_contract import CAPTURE_SIZE, file_hash
from world_water_contract import bed, component, uid


BELOW=uid(7460)
WET_EYE=(12.23,4.74,-2.35)
FOG=dict(ambient_radiance=[.19,.26,.34],density_per_m=.26,start_distance_m=0,
         max_distance_m=33,base_height_m=7,height_falloff_per_m=.25,anisotropy=0.)
PROBES=[(x,y) for y in (42,86,132,172,214,255,294,329)
              for x in (51,124,196,272,340,413,487,564)]


def normalized(vector):
    length=math.hypot(*vector)
    return tuple(v/length for v in vector)


def view_ray(matrix,pixel):
    width,height=CAPTURE_SIZE
    slope=math.tan(math.radians(LENS['vertical_fov'])/2)
    x=(2*(pixel[0]+.5)/width-1)*slope*width/height
    y=(1-2*(pixel[1]+.5)/height)*slope
    direction=normalized(tuple(x*matrix[i]+y*matrix[4+i]-matrix[8+i] for i in range(3)))
    return direction,math.hypot(x,y,1)


def wet_interval(origin,ray,distance):
    x,y,z=origin
    dx,dy,dz=ray
    near,far=0.,distance
    # At the initial tick the three wet cells on each row meet a common
    # horizontal stage, on an independently authored inclined bed.
    for offset,slope in ((x-11,dx),(14-x,-dx),(z+4,dz),(-2-z,-dz),
                         (y-bed(x,z),dy+.25*dx-.125*dz),(SURFACE-y,-dy)):
        if abs(slope)<1e-12:
            if offset<0:
                return None
            continue
        if slope>0:
            near=max(near,-offset/slope)
        else:
            far=min(far,-offset/slope)
    return (near,far) if far>near else None


def interface_fresnel(normal_cosine,entry):
    ratio=1/1.333 if entry else 1.333
    sin_squared=ratio**2*(1-normal_cosine**2)
    if sin_squared>=1:
        return 1.
    cosine=math.sqrt(1-sin_squared)
    s=(ratio*normal_cosine-cosine)/(ratio*normal_cosine+cosine)
    p=(normal_cosine-ratio*cosine)/(normal_cosine+ratio*cosine)
    return (s*s+p*p)/2


def transport(radiance,source,coefficient,length):
    return tuple(s+(r-s)*math.exp(-k*length) for r,s,k in zip(radiance,source,coefficient,strict=True))


def expected_hdr(probe,matrix,pixel,water_bound=True):
    if not probe['surface_valid'] or not 0<probe['depth']<1:
        return None
    ray,view_scale=view_ray(matrix,pixel)
    origin=matrix[12:15]
    distance=view_scale*LENS['near']/(1-probe['depth']+probe['depth']*LENS['near']/LENS['far'])
    if distance>=FOG['max_distance_m'] or max(origin[1],origin[1]+distance*ray[1])>=FOG['base_height_m']:
        return None  # This oracle uses constant density below the authored base.
    def fog(rgb, span):
        return transport(rgb,FOG['ambient_radiance'],[FOG['density_per_m']]*3,span)

    wet=wet_interval(origin,ray,distance) if water_bound else None
    if wet is None:
        rgb=fog(probe['raw_hdr'],distance)
        return dict(kind='dry',wet=None,distance=distance,expected=rgb,previous=rgb,
                    actual=probe['resolved_hdr'])
    start,end=wet
    length=end-start
    if length<.045:
        return None
    top=(SURFACE-origin[1])/ray[1] if abs(ray[1])>1e-12 else -1.
    entry=ray[1]<0
    at_top=0<=top<distance and abs(top-(start if entry else end))<1e-8
    if at_top and min(abs(top),abs(top-distance))<.04:
        return None
    if at_top:
        interface_x=origin[0]+top*ray[0]
        interface_z=origin[2]+top*ray[2]
        if min(interface_x-11,14-interface_x,interface_z+4,-2-interface_z)<.04:
            return None
    raw=probe['raw_hdr']
    scatter=OPTICS['scattered_radiance']
    extinction=OPTICS['extinction_per_m']
    def water(rgb, span):
        return transport(rgb,scatter,extinction,span)
    primary=water(fog(raw,distance-end),length)
    medium='submerged' if start<1e-8 and distance-end<1e-8 else 'side-boundary'
    legacy=water(raw,length)
    if at_top:
        reflectance=interface_fresnel(abs(ray[1]),entry)
        reflection=AMBIENT if entry else water(scatter,length)
        primary=tuple((1-reflectance)*a+reflectance*b for a,b in zip(primary,reflection,strict=True))
        legacy=tuple((1-reflectance)*a+reflectance*b for a,b in zip(legacy,reflection,strict=True))
        medium='entry' if entry else ('total-internal-reflection' if reflectance==1 else 'exit')
    corrected=fog(primary,start)
    # The old scene path applied full-distance fog for this local water body.
    previous=fog(legacy,distance)
    return dict(kind=medium,wet=wet,distance=distance,expected=corrected,previous=previous,
                actual=probe['resolved_hdr'])


class MediaContract(TerrainFitContract):
    def run(self):
        revision=self.author()
        yaw,pitch=map(lambda v:math.radians(v)/2,(15,32))
        sy,cy=math.sin(yaw),math.cos(yaw)
        sx,cx=math.sin(pitch),math.cos(pitch)
        rotation=[cy*sx,sy*cx,-sy*sx,cy*cx]
        # Right, up and back columns of yaw * pitch; place independent
        # opaque targets along nearby, grazing and transmissive sightlines.
        yaw_full,pitch_full=2*yaw,2*pitch
        syf,cyf=math.sin(yaw_full),math.cos(yaw_full)
        sxf,cxf=math.sin(pitch_full),math.cos(pitch_full)
        matrix=[cyf,0,-syf,0,syf*sxf,cxf,cyf*sxf,0,syf*cxf,-sxf,cyf*cxf,0]
        ops=[]
        for n,pixel,distance,size in ((0,(340,294),.65,.13),(1,(272,172),1.26,.19),
                                     (2,(413,42),1.62,.21)):
            sightline,_=view_ray(matrix,pixel)
            position=tuple(p+d*distance for p,d in zip(WET_EYE,sightline,strict=True))
            ops.extend(author_board(Board(uid(7470+n),position,(size,)*3),f'Underwater sightline target {n}'))
        revision=self.apply(revision,7461,
            component(uid(4),'LightingEnvironment',environment(FOG)|dict(ambient=AMBIENT)),
            dict(op='entity.create',id=BELOW,name='Oblique underwater camera'),
            component(BELOW,'Transform',transform(WET_EYE,rotation)),
            component(BELOW,'Camera',LENS),*ops)
        self.definition.update(revision=revision)
        asset=self.cook(True)
        revision=self.apply(revision,7462,dict(op='water.set',asset=asset))
        session=uid(7463)
        with self.owner('combined media') as (client,_):
            client.call('runtime.start',self.start(session,revision)['params'])
            state=client.call('runtime.water.inspect',dict(session_id=session,tick=0,points=[EYE,WET_EYE]))
            assert state['points'][0]['submersion_m']==0 and state['points'][1]['submersion_m']>.15
            self.measurements['water']=state
            if self.args.gpu is not None:
                for camera,label in ((AIR,'above'),(BELOW,'below')):
                    self.capture(client,session,camera,label)
            client.call('runtime.stop',dict(session_id=session))
        if self.args.gpu is not None:
            revision=self.apply(revision,7464,dict(op='water.set',asset=None))
            dry_session=uid(7465)
            with self.owner('water unbound') as (client,_):
                client.call('runtime.start',self.start(dry_session,revision)['params'])
                self.capture(client,dry_session,AIR,'unbound',water_bound=False)
                client.call('runtime.stop',dict(session_id=dry_session))

    def capture(self,client,session,camera,label,*,water_bound=True):
        path=self.root/(label+'.bmp')
        result=client.call('runtime.capture',dict(session_id=session,tick=0,camera=camera,path=self.native(path),
            width=CAPTURE_SIZE[0],height=CAPTURE_SIZE[1],gpu=self.args.gpu,samples=1,
            capture_frames=2,lighting_path=self.args.lighting_path,profile=True,
            scene_product_probes=[dict(x=x,y=y) for x,y in PROBES]))
        assert result['hardware'] and result['capture_written'] and result['frames_presented']==2
        assert result['nvrhi_errors']==0
        render=result['render_diagnostics']
        assert render['height_fog']['active']
        optics=render.get('water_optics',{})
        assert optics.get('active',False)==water_bound
        assert optics.get('follow_terrain',False)==water_bound
        self.measurements[label]=dict(report=result,sha256=file_hash(path))
        observations=[]
        for probe,pixel in zip(render['scene_products']['probes'],PROBES,strict=True):
            oracle=expected_hdr(probe,result['camera_world'],pixel,water_bound)
            if oracle is not None:
                oracle['pixel']=pixel
                observations.append(oracle)
        self.measurements[label]['observations']=observations
        if label=='above':
            required={'entry'}
        elif label=='below':
            required={'submerged','exit','total-internal-reflection'}
        else:
            required=set()
        assert required<={row['kind'] for row in observations}
        distinguished=[]
        for row in observations:
            distance=math.dist(row['expected'],row['previous'])
            if distance>.004:
                distinguished.append(row)
                expected=row['previous'] if self.args.baseline else row['expected']
                assert math.dist(row['actual'],expected)<.004,row
            elif row['kind']=='dry':
                assert math.dist(row['actual'],row['expected'])<.004,row
        assert required<={row['kind'] for row in distinguished}
        if not water_bound:
            assert len(observations)>=4 and all(row['kind']=='dry' for row in observations)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--windows-interop',action='store_true')
    parser.add_argument('--gpu',type=int)
    parser.add_argument('--lighting-path',choices=('forward','deferred'),default='deferred')
    parser.add_argument('--baseline',action='store_true')
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    root=Path(tempfile.mkdtemp(prefix='water-air-transport-',dir=args.output))
    fixture=MediaContract(args,root)
    evidence=dict(passed=False,calls=fixture.calls,measurements=fixture.measurements)
    try:
        fixture.run()
        evidence['passed']=True
    except BaseException:
        evidence['failure']=traceback.format_exc()
        raise
    finally:
        (root/'evidence.json').write_text(json.dumps(evidence,indent=2,allow_nan=False)+'\n',encoding='utf-8')
        print(root/'evidence.json')


if __name__=='__main__':
    main()
