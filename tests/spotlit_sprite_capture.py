#!/usr/bin/env python3
"""Focused stock-light sprite witness. Run a renderer only under the shared GPU lock."""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import shutil
import tempfile
import sys

from texture_fixture import png
from world_particles_contract import ParticleContract, component, inputs, near_vector, transform
from world_terrain_contract import error, file_hash, rpc, success, tree_hashes, uid

LIGHT, CAMERA, BLOCKER, LOCAL, WORLD, BACKDROP = map(uid, (81, 82, 83, 84, 85, 86))
BURST = 'spotlight-sprites'
TEMPLATE_BURST = 'template-spotlight-sprite'
TEMPLATE, TEMPLATE_EMITTER, TEMPLATE_LIGHT = map(uid,(87,88,89))
FEATURE, NEEDS = 'scene_particle_spotlights','needs_particle_spotlights'
PIXEL = dict(x=128, y=128)
POSE = [0, 0, 0, 1]
@contextmanager
def gpu_access(path):
    try:
        import fcntl
    except ImportError as error:
        raise RuntimeError('Use WSL for a GPU capture guarded by the shared flock.') from error
    with path.open('a+',encoding='utf-8') as handle:
        try:
            fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError(f'Shared GPU lock is busy: {path}') from error
        yield


class Witness(ParticleContract):
    def author(self):
        success(json.loads(self.cli('project', 'create', self.native(self.project), '--name', 'Spotlit sprites')))
        image = self.project/'white.png'
        image.write_bytes(png(1, 1, [255,255,255,255]))
        texture = self.world_call('asset.image.import', source=image.name, color_space='srgb')['asset']
        ops = [dict(op='component.remove', id=uid(1), type='MeshRenderer'),
               dict(op='component.remove', id=uid(5), type='Light'),
               component(uid(4), 'LightingEnvironment', dict(ambient=[0,0,0], exposure=1))]

        def entity(id,name,position):
            ops.extend([dict(op='entity.create', id=id, name=name),
                        component(id,'Transform', transform(position))])

        entity(CAMERA,'Fixed depth camera',[0,0,0])
        ops.append(component(CAMERA,'Camera',dict(vertical_fov=90,near=.25,far=12)))
        entity(BACKDROP,'Zero radiance backdrop',[0,0,-8])
        ops.extend([component(BACKDROP,'Transform',transform([0,0,-8]) | dict(scale=[20,20,.2])),
                    component(BACKDROP,'MeshRenderer',dict(primitive='box',albedo=[0,0,0],visible=True,
                        cast_shadows=False,receive_shadows=False)),
                    component(BACKDROP,'PbrMaterial',dict(base_color=[0,0,0],emissive=[0,0,0],
                        metallic=1,roughness=1,double_sided=True))])
        entity(LIGHT,'Independent spot',[2,0,0])
        ops.append(component(LIGHT,'Light',dict(kind='spot',enabled=True,color=[1,.5,.25],intensity=8,
             inner_angle=45,outer_angle=60,range=10,shadow=dict(enabled=True,near=.1,distance=10,bias=.0001,normal_bias=0))))
        entity(BLOCKER,'Offset shadow caster',[1,0,-2])
        ops.extend([component(BLOCKER,'Transform', transform([1,0,-2]) | dict(scale=[.6,.6,.2])),
                    component(BLOCKER,'MeshRenderer',dict(primitive='box',albedo=[0,0,0],visible=True,
                        cast_shadows=True,receive_shadows=False)),
                    component(BLOCKER,'BoxCollider',dict(motion='kinematic',half_extents=[.3,.3,.1],
                        mass=1,friction=0,restitution=0))])
        for id,space,position in ((LOCAL,'local',[-1.5,0,-4]),(WORLD,'world',[0,0,-4])):
            entity(id,f'{space} sprite',position)
            ops.extend([component(id,'BoxCollider',dict(motion='kinematic',half_extents=[.03]*3,
                                                       mass=1,friction=0,restitution=0)),
                        component(id,'ParticleEmitter',dict(spawn_space='local',simulation_space=space,
                          lifetime_ticks=120,size_m=.3,linear_rgb=[.25]*3,burst=dict(action=BURST,count=1),
                          sprite=dict(texture=texture,opacity=.5,spotlight=dict(entity=LIGHT,gain=1))))])
        template=dict(op='template.set',id=TEMPLATE,name='Spawned spot and sprite',root=TEMPLATE_EMITTER,
            entities={
                TEMPLATE_EMITTER:dict(name='Local ID of emitter',parent=None,
                    components=dict(Transform=transform([4,0,-6]),ParticleEmitter=dict(
                        spawn_space='local',simulation_space='world',lifetime_ticks=120,size_m=.3,
                        linear_rgb=[.25]*3,burst=dict(action=TEMPLATE_BURST,count=1),
                        sprite=dict(texture=texture,opacity=.5,spotlight=dict(entity=TEMPLATE_LIGHT,gain=.75))))),
                TEMPLATE_LIGHT:dict(name='Local ID of spotlight',parent=TEMPLATE_EMITTER,
                    components=dict(Transform=transform([1,0,3]),Light=dict(
                        kind='spot',enabled=True,color=[1,1,1],intensity=4,range=10,outer_angle=60,
                        shadow=dict(enabled=True,near=.1,distance=10,bias=.0001,normal_bias=0)))),
            })
        revision=self.world_call('world.inspect')['revision']
        broken=json.loads(json.dumps(template))
        broken['entities'][TEMPLATE_EMITTER]['components']['ParticleEmitter']['sprite']['spotlight']['entity']=LIGHT
        error(self.world_calls(rpc('world.transact',request_id=uid(1999),base_revision=revision,ops=[*ops,broken]))[0],-32602)
        ops.append(template)
        return success(self.world_calls(rpc('world.transact',request_id=uid(2000),base_revision=revision,ops=ops))[0])['revision']

    def inspect_ids(self,client,session,tick):
        pages=[]
        params=dict(session_id=session,tick=tick,limit=1)
        while True:
            page=client.call('runtime.particles.inspect',params)
            pages+=page['particles']
            if page['next_after'] is None:
                break
            params['after']=page['next_after']
        assert len(pages)==2 and all(p['presentation']['spotlight']==dict(entity=LIGHT,gain=1) for p in pages)
        return pages

    def open_runtime(self, client,session,revision):
        client.call('runtime.start',dict(session_id=session,revision=revision))

    def capture_probe(self,client,session,revision,tick,tag):
        image=self.root/f'{tag}.bmp'
        result=client.call('runtime.capture',dict(session_id=session,tick=tick,camera=CAMERA,path=self.native(image),
            width=256,height=256,samples=1,gpu=self.args.gpu,reconstruction=self.args.reconstruction,
            lighting_path=self.args.lighting_path,reuse_renderer=True,capture_frames=2,profile=True,
            scene_product_probes=[PIXEL]),timeout=60)
        assert result['capture_written'] and result['nvrhi_errors']==0 and result['hardware'],result
        probe=result['render_diagnostics']['scene_products']['probes'][0]
        # Black background and one half-alpha sprite. Cone = 1, range fades
        # by 1 - distance^4 / range^4. Applying this twice fails the oracle.
        factor=8*(1-(20/100)**2)/20
        lit=tuple(.125*(1+factor*channel) for channel in (1,.5,.25))
        expected=(.125,)*3 if tag in ('shadowed','zero','omitted','disabled') else lit
        near_vector(probe['resolved_hdr'],expected,tolerance=.004)
        return dict(receipt=result,probe=probe,sha256=file_hash(image))

    def template_state(self,revision,saves):
        sess=uid(2300)
        with self.owner('mapped and draining spot') as (client,_):
            self.open_runtime(client,sess,revision)
            client.call('save.configure',dict(request_id=uid(2301),expected_generation=0,root=self.native(saves)))
            spawn=client.call('runtime.structure.transact',dict(session_id=sess,request_id=uid(2302),expected_tick=0,
                expected_structure_revision=0,spawns=[dict(template_id=TEMPLATE)]))
            root,=spawn['spawned']
            nodes=client.call('runtime.instance',dict(session_id=sess,tick=0,id=root))['nodes']
            assert nodes[TEMPLATE_LIGHT]!=TEMPLATE_LIGHT and nodes[TEMPLATE_EMITTER]==root
            self.step(client,sess,0,2303,expected_structure_revision=1,inputs=inputs(TEMPLATE_BURST,True))
            seen=self.observed(client,sess,1)
            active,=seen['particles']
            assert active['presentation']['spotlight']==dict(entity=nodes[TEMPLATE_LIGHT],gain=.75)
            detached=client.call('runtime.structure.transact',dict(session_id=sess,request_id=uid(2304),expected_tick=1,
                expected_structure_revision=1,despawns=[root]))
            assert detached['despawned']==[root]
            seen=self.observed(client,sess,1)
            draining,=seen['particles']
            source,=[row for row in seen['sources'] if row['entity']==root]
            assert source['draining'] and active['id']==draining['id']
            assert 'spotlight' not in draining['presentation']
            self.save(client,saves,'draining',sess,1,2305,structure=2)
            assert client.call('runtime.stop',dict(session_id=sess))['stopped']
        with self.owner('fresh draining spot') as (client,_):
            active=uid(2310)
            client.call('save.configure',dict(request_id=uid(2311),expected_generation=0,root=self.native(saves)))
            client.call('save.load',dict(request_id=uid(2312),configuration_generation=1,slot='draining',
                expected_generation=1,revision=revision,new_session_id=active,
                expected_session_id=None,expected_tick=None,expected_gameplay_revision=None))
            assert self.observed(client,active,1)==dict(seen,session_id=active)
            assert client.call('runtime.stop',dict(session_id=active))['stopped']

    def export_contract(self,revision,saves,expected,records):
        dependencies=self.world_call('world.dependencies')
        project=success(json.loads(self.cli('project','inspect',self.native(self.manifest))))
        assert dependencies[NEEDS] is True and project[NEEDS] is True and dependencies['revision']==revision
        output=self.root/'Spotlight export'
        args=['project','build',self.native(self.manifest),'--output',self.native(output),'--runtime']

        def reject(runtime,diagnostic):
            command=[str(self.args.binary.resolve()),*args,self.native(runtime)]
            result=subprocess.run(command,text=True,capture_output=True,timeout=90)
            self.calls.append(dict(argv=command,exit=result.returncode,stdout=result.stdout,stderr=result.stderr))
            assert result.returncode==4 and not output.exists(),result
            assert diagnostic in result.stdout,result

        feature_refusal='Project particle spotlights require a compatible Vulkan runtime.'
        version_refusal='Runtime engine version does not match the expected engine version.'
        if self.args.previous_runtime_root:
            previous=json.loads((self.args.previous_runtime_root/'runtime.json').read_text())
            assert FEATURE not in previous['features']
            version=success(json.loads(self.cli('--version')))['version']
            reject(self.args.previous_runtime_root,
                   feature_refusal if previous['engine_version']==version else version_refusal)
        if self.args.runtime_root:
            descriptor=json.loads((self.args.runtime_root/'runtime.json').read_text())
            assert descriptor['features'].pop(FEATURE) is True
            incomplete=self.root/'Runtime without spotlight'
            incomplete.mkdir()
            (incomplete/'runtime.json').write_text(json.dumps(descriptor))
            reject(incomplete,feature_refusal)
            success(json.loads(self.cli(*args,self.native(self.args.runtime_root))))
            relocated=self.root/'Relocated spotlight export'
            parked=self.root/'Hidden authored project'
            output.rename(relocated)
            self.project.rename(parked)
            try:
                frozen=tree_hashes(relocated)
                manifest=relocated/'game.json'
                executable=relocated/json.loads(manifest.read_text())['engine']['executable']
                result=success(json.loads(self.cli('game','inspect',self.native(manifest),executable=executable)))
                assert result[NEEDS] is True and tree_hashes(relocated)==frozen
                if self.args.previous_runtime_root and self.args.windows_interop:
                    old=json.loads((self.args.previous_runtime_root/'runtime.json').read_text())
                    predecessor=self.args.previous_runtime_root/old['executable']
                    command=[str(predecessor.resolve()),'game','inspect',self.native(manifest)]
                    refused=subprocess.run(command,text=True,capture_output=True,timeout=90)
                    self.calls.append(dict(argv=command,exit=refused.returncode,stdout=refused.stdout,stderr=refused.stderr))
                    assert refused.returncode==4 and (FEATURE in refused.stdout or version_refusal in refused.stdout),refused
                if self.args.render:
                    external=self.root/'Relocated save root'
                    shutil.copytree(saves,external)
                    with self.owner('relocated spot checkpoint',game=manifest,saves=external) as (client,_):
                        initial=client.call('runtime.status')
                        active=uid(2351)
                        assert self.load(client,revision,initial['session_id'],active,'checkpoint',2,2352)==0
                        assert self.inspect_ids(client,active,2)==expected
                        records['relocated']=self.capture_probe(client,active,revision,2,'relocated')
                        assert records['relocated']['sha256']==records['restored']['sha256']
                    assert tree_hashes(relocated)==frozen
            finally:
                parked.rename(self.project)

    def fallback(self,revision,records):
        values={id:self.world_call('entity.get',id=id,component='ParticleEmitter')['value']
                for id in (LOCAL,WORLD)}
        light=self.world_call('entity.get',id=LIGHT,component='Light')['value']
        asset=values[WORLD]['sprite']['texture']
        invalid=values[WORLD] | dict(sprite=dict(texture=asset,spotlight=dict(entity=uid(999),gain=1)))
        wire=self.world_calls(rpc('world.transact',request_id=uid(2200),base_revision=revision,
                                 ops=[component(WORLD,'ParticleEmitter',invalid)]))[0]
        error(wire,-32602)
        for index,tag in enumerate(('zero','omitted','disabled')):
            updates=[]
            for id,value in values.items():
                style=dict(value['sprite'])
                if tag=='omitted':
                    style.pop('spotlight')
                elif tag=='zero':
                    style['spotlight']=dict(entity=LIGHT,gain=0)
                updates.append(component(id,'ParticleEmitter',value | dict(sprite=style)))
            updates.append(component(LIGHT,'Light',light | dict(enabled=tag!='disabled')))
            revision=success(self.world_calls(rpc('world.transact',request_id=uid(2201+index),
                                                  base_revision=revision,ops=updates))[0])['revision']
            if self.args.render:
                sess=uid(2210+index)
                with self.owner(f'fallback {tag}') as (client,_):
                    self.open_runtime(client,sess,revision)
                    self.step(client,sess,0,2220+index,inputs=inputs(BURST,True))
                    records[tag]=self.capture_probe(client,sess,revision,1,tag)
                    assert client.call('runtime.stop',dict(session_id=sess))['stopped']
        if self.args.render:
            assert records['omitted']['sha256']==records['zero']['sha256']

    def run(self):
        revision=self.author()
        sess=uid(2001)
        saves=self.root/'Saves'
        saves.mkdir()
        records={}
        with self.owner('native particle state') as (client,_):
            self.open_runtime(client,sess,revision)
            client.call('save.configure',dict(request_id=uid(2012),expected_generation=0,root=self.native(saves)))
            self.step(client,sess,0,2002,inputs=inputs(BURST,True))
            before=self.inspect_ids(client,sess,1)
            near_vector(before[0]['position_m'],[-1.5,0,-4])
            near_vector(before[1]['position_m'],[0,0,-4])
            if self.args.render:
                records['shadowed']=self.capture_probe(client,sess,revision,1,'shadowed')
            movements=[dict(entity=id,position=p,rotation=POSE,duration_ticks=1)
                       for id,p in ((LOCAL,[-1.2,0,-4]),(WORLD,[.3,0,-4]),(BLOCKER,[2.4,0,-2]))]
            self.step(client,sess,1,2003,motions=movements)
            moved=self.inspect_ids(client,sess,2)
            near_vector(moved[0]['position_m'],[-1.2,0,-4])
            near_vector(moved[1]['position_m'],[0,0,-4])
            assert [p['id'] for p in moved]==[p['id'] for p in before]
            client.call('save.write',dict(request_id=uid(2013),configuration_generation=1,slot='checkpoint',
              expected_generation=0,session_id=sess,expected_tick=2,expected_gameplay_revision=0))
            if self.args.render:
                records['unblocked']=self.capture_probe(client,sess,revision,2,'unblocked')
                a,b=(records[k]['probe'] for k in ('shadowed','unblocked'))
                assert a['depth']==b['depth']
            assert client.call('runtime.stop',dict(session_id=sess))['stopped']
        with self.owner('cold particle state') as (client,_):
            active=uid(2014)
            client.call('save.configure',dict(request_id=uid(2015),expected_generation=0,root=self.native(saves)))
            client.call('save.load',dict(request_id=uid(2016),configuration_generation=1,slot='checkpoint',
                expected_generation=1,revision=revision,new_session_id=active,
                expected_session_id=None,expected_tick=None,expected_gameplay_revision=None))
            assert self.inspect_ids(client,active,2)==moved
            if self.args.render:
                records['restored']=self.capture_probe(client,active,revision,2,'restored')
            assert client.call('runtime.stop',dict(session_id=active))['stopped']
        self.template_state(revision,saves)
        self.export_contract(revision,saves,moved,records)
        self.fallback(revision,records)
        (self.root/'evidence.json').write_text(json.dumps(dict(revision=revision,render=records,
            particles_before=before,particles_after=moved,wires=self.calls),indent=2)+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--windows-interop',action='store_true')
    parser.add_argument('--render',action='store_true')
    parser.add_argument('--gpu-lock',type=Path,help='Shared hardware GPU flock path, required for rendering.')
    parser.add_argument('--gpu',type=int,default=1)
    parser.add_argument('--runtime-root',type=Path,help='Matching spotlight-capable installed renderer.')
    parser.add_argument('--previous-runtime-root',type=Path,help='Matching earlier installed renderer without the new feature.')
    parser.add_argument('--lighting-path',choices=('forward','deferred'),default='deferred')
    parser.add_argument('--reconstruction',choices=('none','fsr3_native'),default='none')
    args=parser.parse_args()
    if not __debug__:
        parser.error('Assertions must be enabled.')
    if args.render:
        if args.gpu_lock is None:
            parser.error('--render requires the shared --gpu-lock path.')
        with gpu_access(args.gpu_lock):
            run(args)
    else:
        run(args)


def run(args):
    args.output.mkdir(parents=True,exist_ok=True)
    root=Path(tempfile.mkdtemp(prefix='spotlight-sprites-',dir=args.output.resolve()))
    print(root,flush=True)
    Witness(args,root).run()


if __name__=='__main__':
    main()
