#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Controlled screen-space underwater TIR receiver and fallback witnesses."""
import argparse
import json
import math
import subprocess
from pathlib import Path
import tempfile
import traceback

from atmosphere_capture import PROFILE as ATMOSPHERE
from height_fog_capture import environment
from water_refraction_capture import CAPTURE_SIZE as SIZE, LENS, direction, panel, project
from world_particles_contract import ParticleContract, transform
from world_terrain_contract import encode, file_hash, rpc
from world_water_contract import WaterContract, component, success, uid

SURFACE = 1.75
DRY_GAP = (-4., -3.)
OUTER_STAGE = 3.9
FOG = dict(ambient_radiance=[.22,.31,.44],density_per_m=.19,start_distance_m=0,
           max_distance_m=40,base_height_m=5,height_falloff_per_m=.1,anisotropy=0)
EYE = (0., 1.25, -1.)
PITCH = 11.
MOVED_EYE=(EYE[0]+.12,EYE[1],EYE[2])
CAMERA, TILE = uid(35901), uid(35902)
FEATURE = 'screen_space_underwater_tir'
EXTINCTION = (.12,.23,.31)
SCATTER = (.025,.055,.085)
BOXES = (
    ('red', ((-1.37,.87,-5.22), (1.84,1.58,.04), (.96,.021,.033))),
    ('blue', ((1.38,.87,-5.22), (2.04,1.58,.04), (.027,.16,.94))),
    ('decoy', ((0.,2.73,-5.22), (5.,1.80,.04), (.07,.99,.08))),
    ('guard', ((-.83,1.09,-3.72), (.34,.78,.04), (.94,.61,.032))),
)
MODES = ('omitted','off','on')


def advance(point, ray, length):
    return tuple(a+b*length for a,b in zip(point,ray,strict=True))


def panels_on_ray(origin, ray):
    if ray[2]>=0:
        return []
    hits=[]
    for tag,(center,size,color) in BOXES:
        z=center[2]+size[2]/2
        distance=(z-origin[2])/ray[2]
        position=advance(origin,ray,distance)
        margin=min(size[i]/2-abs(position[i]-center[i]) for i in (0,1))
        if distance>0 and margin>=0:
            hits.append(dict(tag=tag,distance=distance,position=position,margin=margin,color=color))
    return sorted(hits,key=lambda hit:hit['distance'])


def oracle(eye,pixel):
    ray=direction(pixel,PITCH)
    if not .02<ray[1]<.64:
        return None
    entry_m=(SURFACE-eye[1])/ray[1]
    incident=panels_on_ray(eye,ray)
    if incident and incident[0]['distance']<=entry_m:
        return None
    interface=advance(eye,ray,entry_m)
    if not -13<interface[2]<-.01:
        return None
    reflected=(ray[0],-ray[1],ray[2])
    hits=panels_on_ray(interface,reflected)
    if not hits:
        bed_m=-SURFACE/reflected[1]
        bed=advance(interface,reflected,bed_m)
        source=project(eye,PITCH,bed)
        if bed_m>12 or source is None or any(value<0 or value>=bound for value,bound in zip(source,SIZE,strict=True)):
            return dict(receiver=None,entry_m=entry_m)
        return None
    hit=hits[0]
    source=project(eye,PITCH,hit['position'])
    if source is None:
        return dict(receiver=None,entry_m=entry_m)
    hit['pixel']=[math.floor(v) for v in source]
    if any(value<-4 or value>=bound+4 for value,bound in zip(hit['pixel'],SIZE,strict=True)):
        return dict(receiver=None,entry_m=entry_m)
    if any(not 8<=value<bound-8 for value,bound in zip(hit['pixel'],SIZE,strict=True)):
        return None
    sight=tuple(a-b for a,b in zip(hit['position'],eye,strict=True))
    blockers=panels_on_ray(eye,sight)
    hidden=bool(blockers and blockers[0]['tag']!=hit['tag'])
    return dict(receiver=hit,entry_m=entry_m,hidden=hidden)


def predictions(eye):
    """Pick interior witnesses from geometry, independent of shader outputs."""
    cohorts=dict(red=[],blue=[],guard=[],miss=[],hidden=[],ambiguous=[])
    for y in range(66,231,5):
        for x in range(103,538,11):
            w=oracle(eye,(x,y))
            if w is None:
                continue
            hit=w['receiver']
            row=dict(pixel=[x,y],**w)
            if not hit:
                if w['entry_m']<4.0:
                    cohorts['miss'].append(row)
                continue
            if hit['position'][1] <= .15 or hit['distance']>=9.2:
                continue
            required=.08 if hit['tag']=='guard' else .19
            if w['hidden']:
                if hit['margin']>required:
                    cohorts['hidden'].append(row)
            elif hit['margin']>required:
                cohorts[hit['tag']].append(row)
            elif hit['margin']<.011:
                cohorts['ambiguous'].append(row)
    for name in ('red','blue','guard','miss'):
        assert len(cohorts[name])>=4,(name,cohorts)
    return {name:sample[::max(1,len(sample)//3)][:3] for name,sample in cohorts.items()}


def fixed_probe_pixels():
    candidates=[row for eye in (EYE,MOVED_EYE) for cohort in predictions(eye).values() for row in cohort]
    coords={tuple(row['pixel']) for row in candidates}
    coords.update(tuple(row['receiver']['pixel']) for row in candidates if row['receiver'])
    assert len(coords)<=64
    return sorted(coords)


class Capture(WaterContract):
    owner=ParticleContract.owner

    def author(self):
        success(json.loads(self.cli('project','create',self.native(self.project),'--name','Underwater mirror receiver')))
        recipe=self.project/'Mirror pool bed.json'
        recipe.write_text(encode(dict(format='poima.terrain.heightfield',version=1,samples_x=17,
            samples_z=17,tile_cells=16,origin_m=[-8.,0.,-16.],spacing_m=[1.,1.],heights_m=[0.]*(17*17))))
        terrain=self.world_call('world.terrain.inspect',source=recipe.name)
        assert self.world_call('world.terrain.cook',source=recipe.name,
            expected_recipe_sha256=terrain['recipe_sha256'])==terrain
        tile,=terrain['tiles']
        part=dict(asset=tile['asset'],primitive=0)
        half=math.radians(PITCH)/2
        ops=[dict(op='component.remove',id=uid(1),type=kind) for kind in ('MeshRenderer','BoxCollider')]
        lighting=environment(FOG if self.args.split_tir else None)
        if self.args.aerial:
            lighting['sky'].update(sun=uid(5),sun_intensity=1)
            lighting['atmosphere']=ATMOSPHERE | dict(aerial_perspective_m=128)
            sun_angle=math.radians(-35)/2
            ops += [component(uid(5),'Light',dict(kind='directional',color=[1,.92,.78],enabled=True,intensity=2)),
                    component(uid(5),'Transform',transform([0,0,0],[math.sin(sun_angle),0,0,math.cos(sun_angle)]))]
        else:
            ops.append(dict(op='component.remove',id=uid(5),type='Light'))
        ops += [component(uid(4),'LightingEnvironment',lighting),
            dict(op='entity.create',id=TILE,name='Mirror pool bed'),
            component(TILE,'StaticMesh',part | dict(visible=True)),
            component(TILE,'MeshCollider',part | dict(friction=.5,restitution=0)),
            dict(op='entity.create',id=CAMERA,name='Submerged observer'),
            component(CAMERA,'Transform',transform(EYE,[math.sin(half),0,0,math.cos(half)])),
            component(CAMERA,'Camera',LENS)]
        for i,(name,shape) in enumerate(BOXES):
            ops+=panel(uid(35910+i),name,*shape)
        revision=self.world_call('world.inspect')['revision']
        revision=success(self.world_calls(self.transaction(revision,35920,*ops))[0])['revision']
        self.parameters=dict(terrain=dict(source=recipe.name),tile_entities=[TILE],
            expected_terrain_recipe_sha256=terrain['recipe_sha256'],
            grid=dict(cells_x=16,cells_z=16,cell_size_m=1,origin_x_m=-8,origin_z_m=-16,
                      relaxation_per_second=0),initial_depths_m=[0. if self.args.dry_gap and DRY_GAP[0] <= z-15.5 < DRY_GAP[1]
                                else OUTER_STAGE if self.args.split_tir and z-15.5 <= DRY_GAP[0]
                                else SURFACE for z in range(16) for _ in range(16)])
        return revision

    def parameters_for(self, revision, mode):
        optics=dict(extinction_per_m=EXTINCTION,scattered_radiance=SCATTER,follow_terrain=True)
        if mode!='omitted':
            optics[FEATURE]=mode=='on'
        return self.parameters | dict(revision=revision,optics=optics)

    def bind(self, revision, mode, index):
        params=self.parameters_for(revision,mode)
        plan=self.world_call('world.water.plan',**params)
        pin=plan['plan_sha256']
        assert self.world_call('world.water.cook',**params,expected_plan_sha256=pin)==plan
        artifact=self.assets/(pin+'.pwater')
        assert file_hash(artifact)==pin
        body=json.loads(artifact.read_bytes())
        assert body['version']==(29 if mode=='on' else 10)
        if mode=='on':
            assert body['optics'][FEATURE] is True
        else:
            assert FEATURE not in body['optics']
        revision=success(self.world_calls(self.transaction(revision,35930+index,
            dict(op='water.set',asset=pin)))[0])['revision']
        expected=mode=='on'
        assert self.world_call('world.dependencies').get('needs_water_'+FEATURE,False) is expected
        return revision,body,pin

    def frame(self, client, session, mode, tick, eye):
        cohorts=predictions(eye)
        coords=fixed_probe_pixels()
        path=self.root/f'{mode}-{tick}.bmp'
        receipt=client.call('runtime.capture',dict(session_id=session,tick=tick,camera=CAMERA,
            path=self.native(path),width=SIZE[0],height=SIZE[1],samples=1,gpu=self.args.gpu,
            lighting_path=self.args.lighting_path,reconstruction='none',capture_frames=self.args.frames,
            reuse_renderer=True,profile=True,scene_product_probes=[dict(x=x,y=y) for x,y in coords]),timeout=90)
        assert receipt['capture_written'] and receipt['hardware'] and receipt['nvrhi_errors']==0
        assert receipt['frames_presented']==self.args.frames and receipt['renderer_reused'] is (tick>0)
        diag=receipt['render_diagnostics']
        assert diag.get('aerial_perspective',{}).get('active',False) is self.args.aerial
        assert diag['water_optics']['camera_submersion_m']>.45
        assert diag['water_optics'].get(FEATURE,False) is (mode=='on')
        assert math.dist(receipt['camera_world'][12:15],eye)<1e-6
        probes=diag['scene_products']['probes']
        assert {(sample['x'],sample['y']) for sample in probes}==set(coords)
        return dict(receipt=receipt,sha256=file_hash(path),cohorts=cohorts,probes=probes)

    def exercise(self, revision, mode, index):
        session=uid(36000+index)
        observations=[]
        pass_samples=[]
        with self.owner(mode) as (client,_):
            client.call('runtime.start',self.start(session,revision)['params'])
            positions=(EYE,MOVED_EYE)
            water=[]
            for tick,eye in enumerate(positions):
                if tick:
                    command=self.step(session,0,1,36100+index)['params']
                    command['camera_poses']=[dict(entity=CAMERA,
                        world=dict(position=[.12,0,0],rotation=[0,0,0,1]))]
                    assert client.call('runtime.step',command)['current_tick']==tick
                query=client.call('runtime.water.inspect',dict(session_id=session,tick=tick,points=[eye]))
                water.append(dict(points=query['points'],volume_m3=query['volume_m3']))
                if self.args.gpu is not None:
                    if tick==1 and self.args.profile_passes:
                        capture=uid(36500+index)
                        started=client.call('profiler.start',dict(capture_id=capture,expected_capture_id=None,
                            capacity=32768,gpu_passes=True))
                        assert started['gpu_passes']
                    observations.append(self.frame(client,session,mode,tick,eye))
                    if tick==1 and self.args.profile_passes:
                        stopped=client.call('profiler.stop',dict(capture_id=capture))
                        assert stopped['state']=='stopped' and stopped['open']==stopped['dropped']==0
                        cursor=0
                        count=0
                        while cursor is not None:
                            page=client.call('profiler.events',dict(capture_id=capture,offset=cursor,limit=128))
                            count+=len(page['events'])
                            pass_samples.extend(row for row in page['events'] if row['name'].startswith('gpu.pass.'))
                            cursor=page['next_offset']
                        assert count==stopped['count']
                        assert sum(row['name']=='gpu.pass.height_fog.ns' for row in pass_samples)==self.args.frames
            assert client.call('runtime.stop',dict(session_id=session))['stopped']
        return dict(observations=observations,water=water,pass_samples=pass_samples)

    def export_contract(self, mode, pin):
        if self.args.runtime_root is None:
            return
        runtime=self.args.runtime_root
        manifest=json.loads((runtime/'runtime.json').read_bytes())
        flag='water_'+FEATURE
        assert manifest['features'][flag] is True
        args=['project','build',self.native(self.manifest),'--output']
        diagnostic='Runtime screen-space underwater total internal reflection requires Vulkan water optics.'
        with tempfile.TemporaryDirectory(prefix='bundle-',dir=self.root) as scratch:
            folder=Path(scratch)
            output=folder/'built'
            receipts=self.measurements.setdefault('export_contract',{})
            if mode=='on':
                for label,change,error in (
                    ('missing_feature',{},'Screen-space underwater total internal reflection requires a compatible Vulkan runtime.'),
                    ('missing_optics',{'water_optics':False},diagnostic),
                    ('missing_renderer',{'renderer':False},diagnostic),
                ):
                    features=manifest['features'] | change
                    if label=='missing_feature':
                        del features[flag]
                    descriptor=folder/label
                    descriptor.mkdir()
                    (descriptor/'runtime.json').write_text(encode(manifest | dict(features=features)))
                    failed=subprocess.run([str(self.args.binary.resolve()),*args,self.native(output),
                                          '--runtime',self.native(descriptor)],
                                          capture_output=True,text=True,timeout=60)
                    assert failed.returncode==4 and not output.exists(), failed
                    response=json.loads(failed.stdout)
                    assert response['diagnostics'][0]['message']==error,response
                    receipts[label]=response
            selected=runtime if mode=='on' else self.args.previous_runtime
            if selected is None:
                return
            success(json.loads(self.cli(*args,self.native(output),'--runtime',self.native(selected))))
            game=output/'game.json'
            executable=output/json.loads(game.read_bytes())['engine']['executable']
            inspected=success(json.loads(self.cli('game','inspect',self.native(game),executable=executable)))
            assert inspected.get('needs_'+flag,False) is (mode=='on')
            package,=output.rglob('*.pwater')
            assert file_hash(package)==pin
            receipts[mode]=dict(water_sha256=pin, runtime_manifest_sha256=file_hash(selected/'runtime.json'),
                                inspected=inspected.get('needs_'+flag,False))

    def run(self):
        revision=self.author()
        levels={}
        if self.args.legacy_only:
            modes=('omitted',)
        else:
            modes=MODES
            invalid=self.parameters_for(revision,'on')
            invalid['optics'][FEATURE]=1
            self.cases(('invalid_toggle',rpc('world.water.plan',**invalid),-32602))
        for index,mode in enumerate(modes):
            revision,body,pin=self.bind(revision,mode,index)
            if not self.args.legacy_only:
                self.export_contract(mode,pin)
            levels[mode]=body
            self.measurements[mode]=self.exercise(revision,mode,index) | dict(asset=pin)
        if self.args.legacy_only:
            return
        assert levels['omitted']==levels['off']
        expected=levels['omitted'] | dict(version=29,optics=levels['omitted']['optics'] | {FEATURE:True})
        assert levels['on']==expected
        for mode in MODES[1:]:
            assert self.measurements['omitted']['water']==self.measurements[mode]['water']
        assert self.measurements['omitted']['asset']==self.measurements['off']['asset']
        if self.args.gpu is not None:
            if self.args.stock:
                stock=json.loads(self.args.stock.read_bytes())['measurements']['omitted']
                for before,after in zip(stock['observations'],self.measurements['omitted']['observations'],strict=True):
                    assert before['sha256']==after['sha256'] and before['probes']==after['probes']
            compare_frames=compare_dry_gap if self.args.dry_gap else compare
            self.measurements['witnesses']=(compare_frames(self.measurements,self.args.split_tir)
                if self.args.dry_gap else compare_frames(self.measurements))


def channels(a,b,tolerance=.0015):
    return max(abs(x-y) for x,y in zip(a,b,strict=True))<=tolerance


def net_signal(source,distance):
    return [s+(r-s)*math.exp(-k*distance)
            for s,r,k in zip(SCATTER,source,EXTINCTION,strict=True)]


def indexed(frame):
    return {(p['x'],p['y']):p for p in frame['probes']}


def compare(measurements):
    all_rows=[]
    for old,disabled,enabled in zip(*(measurements[mode]['observations'] for mode in MODES),strict=True):
        assert old['sha256']==disabled['sha256']
        assert old['probes']==disabled['probes']
        source=indexed(old)
        after=indexed(enabled)
        assert source.keys()==after.keys()
        for pixel,a in source.items():
            assert a['raw_hdr']==after[pixel]['raw_hdr'] and a['depth']==after[pixel]['depth'],pixel
        counts={}
        decoy_proofs=0
        rows=[]
        for kind,cohort in enabled['cohorts'].items():
            successes=0
            for evidence in cohort:
                pixel=tuple(evidence['pixel'])
                clear,new=source[pixel],after[pixel]
                hit=evidence['receiver']
                assert channels(clear['resolved_hdr'],SCATTER),(pixel,kind,clear)
                if kind=='miss':
                    assert clear['resolved_hdr']==new['resolved_hdr'],(pixel,clear,new)
                    continue
                target=source[tuple(hit['pixel'])]
                if kind=='hidden':
                    assert not channels(target['raw_hdr'],hit['color'],.004), (pixel,hit,target)
                    assert clear['resolved_hdr']==new['resolved_hdr'], (pixel,clear,new)
                    successes+=1
                    rows.append(dict(pixel=pixel,kind=kind,classify='receiver_hidden',
                                     fallback=True,target=target))
                    continue
                if not channels(target['raw_hdr'],hit['color'],.004):
                    assert clear['resolved_hdr']==new['resolved_hdr'], (pixel,clear,new)
                    rows.append(dict(pixel=pixel,kind=kind,classify='receiver_hidden',target=target))
                    continue
                expected=net_signal(target['raw_hdr'],evidence['entry_m']+hit['distance'])
                observed=new['resolved_hdr']
                error=max(abs(a-b) for a,b in zip(expected,observed,strict=True))
                accepted=error<.006 and not channels(expected,SCATTER,.015)
                fallback=clear['resolved_hdr']==new['resolved_hdr']
                assert accepted or fallback,(pixel,kind,observed,expected)
                successes+=accepted
                if kind in ('red','blue') and accepted:
                    decoy_proofs+=channels(clear['raw_hdr'],BOXES[2][1][2],.004)
                rows.append(dict(pixel=pixel,kind=kind,source=target['raw_hdr'],observed=observed,
                    sample=hit['pixel'],expected=expected,error=error,accepted=accepted,fallback=fallback))
            counts[kind]=successes
        assert counts['red']>=2 and counts['blue']>=2 and counts['guard']>=1 and decoy_proofs>=1,(
            dict(counts=counts,against_decoy=decoy_proofs,rows=rows))
        all_rows.append(dict(tick=enabled['receipt']['tick'],counts=counts,against_decoy=decoy_proofs,rows=rows))
    return all_rows


def compare_dry_gap(measurements, split_tir=False):
    """Keep submerged receivers visible, but separate them from the TIR leg."""
    observations=[]
    for eye, old, disabled, enabled in zip(
            (EYE, MOVED_EYE), *(measurements[mode]['observations'] for mode in MODES), strict=True):
        assert old['sha256']==disabled['sha256']
        assert old['probes']==disabled['probes']
        before, after=indexed(old), indexed(enabled)
        witnesses=[]
        for kind in ('red','blue'):
            for evidence in enabled['cohorts'][kind]:
                pixel=tuple(evidence['pixel'])
                receiver=evidence['receiver']
                interface=advance(eye,direction(pixel,PITCH),evidence['entry_m'])
                assert interface[2]>DRY_GAP[1] and receiver['position'][2]<DRY_GAP[0],evidence
                target=before[tuple(receiver['pixel'])]
                if not channels(target['raw_hdr'],receiver['color'],.004):
                    continue
                a,b=before[pixel],after[pixel]
                if split_tir:
                    assert old['receipt']['render_diagnostics']['height_fog']['active']
                    ray=direction(pixel,PITCH)
                    at_outer_stage=(DRY_GAP[0]-eye[2])/ray[2]
                    assert advance(eye,ray,at_outer_stage)[1]<OUTER_STAGE
                    near,far=LENS['near'],LENS['far']
                    camera_forward=direction((SIZE[0]/2-.5,SIZE[1]/2-.5),PITCH)
                    view_cos=sum(x*y for x,y in zip(camera_forward,ray,strict=True))
                    opaque_distance=near/(1-a['depth']+a['depth']*near/far)/view_cos
                    # Enough path after the gap to meet a second wet span.
                    assert opaque_distance-at_outer_stage>.08,(pixel,a)
                assert a['depth']==b['depth'] and a['raw_hdr']==b['raw_hdr'],pixel
                assert channels(a['resolved_hdr'],SCATTER) and a['resolved_hdr']==b['resolved_hdr'],(pixel,a,b)
                witnesses.append(dict(kind=kind,pixel=pixel,receiver=receiver['pixel'],
                                      interface_z_m=interface[2],dry_interval_m=DRY_GAP))
        assert {witness['kind'] for witness in witnesses}=={'red','blue'},witnesses
        observations.append(dict(tick=enabled['receipt']['tick'],witnesses=witnesses))
    return observations


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('binary',type=Path)
    cli.add_argument('--output',type=Path,required=True)
    cli.add_argument('--gpu',type=int)
    cli.add_argument('--lighting-path',choices=('forward','deferred'),default='forward')
    cli.add_argument('--windows-interop',action='store_true')
    cli.add_argument('--frames',type=int,default=8)
    cli.add_argument('--legacy-only',action='store_true')
    cli.add_argument('--stock',type=Path)
    cli.add_argument('--runtime-root',type=Path)
    cli.add_argument('--previous-runtime',type=Path)
    cli.add_argument('--profile-passes',action='store_true')
    cli.add_argument('--aerial',action='store_true')
    cli.add_argument('--dry-gap',action='store_true')
    cli.add_argument('--split-tir',action='store_true')
    args=cli.parse_args()
    if args.split_tir:
        args.dry_gap=True
    if not 1<=args.frames<=128:
        cli.error('--frames must be between 1 and 128.')
    if not __debug__:
        cli.error('Assertions must remain enabled.')
    args.output.mkdir(parents=True,exist_ok=True)
    scratch=Path(tempfile.mkdtemp(prefix='water-underwater-tir-',dir=args.output.resolve()))
    fixture=Capture(args,scratch)
    report=dict(passed=False,binary_sha256=file_hash(args.binary),
                measurements=fixture.measurements,calls=fixture.calls)
    try:
        fixture.run()
        report['passed']=True
    except Exception:
        report['failure']=traceback.format_exc()
        raise
    finally:
        path=scratch/'evidence.json'
        path.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
        print(path,flush=True)


if __name__=='__main__':
    main()
