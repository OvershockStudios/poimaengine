#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure solver-driven foam coverage, optical composition, and saved continuation."""

import argparse
import json
import math
from pathlib import Path
import tempfile
import traceback

from height_fog_capture import environment
from scene_capture import pixels
from solar_lighting_contract import VALIDATION_FAILURES, VALIDATION_LAYER
from water_optics_capture import OPTICS, fresnel
from water_refraction_capture import panel
from world_particles_contract import ParticleContract, action, near_vector, transform
from world_terrain_contract import file_hash, tree_hashes
from world_water_contract import CELLS, TILES, WaterContract, bed, cell_center, component, success, uid


PROFILE = dict(max_depth_m=.7, min_froude=.05, half_life_s=.3, source_strength=1.)
OPTICS = OPTICS | dict(follow_terrain=True)
ANALYTIC = dict(depth_m=.8, opacity=.6)
AMBIENT, SUN = (.08, .16, .28), (1., .89, .72)
INTENSITY = 2.1
LIGHT = [.82*(a+INTENSITY*s/math.pi) for a,s in zip(AMBIENT,SUN,strict=True)]
SIZE = (320, 180)
LENS = dict(vertical_fov=50, near=.015, far=40)
CELLS = tuple(CELLS)
UPHILL = dict(cell=[1,1], axis='x')
DOWNHILL = dict(cell=[1,0], axis='z')
SOURCE, TRAIL, DONOR = (1,1), (1,0), (2,1)
FLOORS = [bed(*cell_center(cell)) for cell in CELLS]
DEPTHS = [{SOURCE:.22, TRAIL:.20, DONOR:.85}.get(cell,0) for cell in CELLS]
FLOW = 12/60
DECAY = 2**(-1/60/PROFILE['half_life_s'])
LATE = 20
POINTS = [(x,y) for y in (29,58,90,123,151) for x in (74,119,160,202,247)]
# Retain the historical missed top (160,90) and straddle its fitted fan seam.
POINTS += [(160,91),(161,90)]
VIEWS = {
    'above': (uid(8220), (11.5,5.65,-2.5), -90, SOURCE),
    'below': (uid(8221), (11.5,4.9,-2.5), 90, SOURCE),
    'trail': (uid(8222), (11.5,5.65,-3.5), -90, TRAIL),
    'dry': (uid(8223), (10.5,5.65,-2.5), -90, (0,1)),
}


def analytic_step(depths, amounts, tick, active):
    """The fixture admits one face at a time. Compute its transfer and ledger."""
    if tick == 1:
        donor, receiver = DONOR, SOURCE
    else:
        donor, receiver = SOURCE, TRAIL
    d, r = (CELLS.index(cell) for cell in (donor,receiver))
    old_depth = depths[d]
    transfer = FLOW*((FLOORS[d]+depths[d])-(FLOORS[r]+depths[r]))
    assert transfer > 0
    depths = depths.copy()
    depths[d] -= transfer
    depths[r] += transfer
    result = amounts.copy()
    moved = transfer*amounts[d]/old_depth
    result[d] -= moved
    result[r] += moved
    generated = 0.
    if active and tick == 1:
        speed_ratio = (transfer*60/old_depth)/math.sqrt(9.80665*old_depth)
        assert speed_ratio >= 2*PROFILE['min_froude'] and depths[r] <= PROFILE['max_depth_m']
        generated = transfer*PROFILE['source_strength']
        result[r] += generated
    before_decay = sum(result)
    result = [a*DECAY for a in result]
    ledger = dict(before_m3=sum(amounts),generated_m3=generated,drained_m3=0.,
                  decayed_m3=before_decay-sum(result),discarded_m3=0.,after_m3=sum(result))
    return depths, result, ledger, transfer


def trajectory(active):
    depths, concentrations = DEPTHS, [0.]*len(CELLS)
    data = {0: dict(depths=depths, amounts=concentrations, ledger=None, transfer=0.)}
    for tick in range(1,LATE+1):
        depths, concentrations, ledger, transfer = analytic_step(depths,concentrations,tick,active)
        data[tick] = dict(depths=depths,amounts=concentrations,ledger=ledger,transfer=transfer)
    return data


def mix(a,b,factor):
    return (1-factor)*a+factor*b


def optical_coverage(depths, amounts, x, z, tick, *, gate_aware=True):
    values = [math.floor(a/d*65535+.5)/65535 if d else 0 for d,a in zip(depths,amounts,strict=True)]
    ix, iz = x-10.5, z+3.5
    lx,lz = math.floor(ix),math.floor(iz)
    owner = (int(x-10),int(z+4))
    connected_pair = {SOURCE,DONOR} if tick==1 else {SOURCE,TRAIL} if tick>1 else set()
    def at(u,v):
        sampled = (max(0,min(3,u)),max(0,min(1,v)))
        # This fixture has one open face. No four-edge diagonal stencil can
        # be connected, and every other cardinal tap stays in the owner.
        if gate_aware and {owner,sampled}!=connected_pair:
            sampled = owner
        return values[CELLS.index(sampled)]
    return mix(mix(at(lx,lz),at(lx+1,lz),ix-lx),mix(at(lx,lz+1),at(lx+1,lz+1),ix-lx),iz-lz)


def compare_frame(view, tick, state, before, after):
    _, eye, pitch, cell = VIEWS[view]
    index = CELLS.index(cell)
    interface_y = FLOORS[index]+state['depths'][index]
    focal = SIZE[1]/(2*math.tan(math.radians(LENS['vertical_fov'])/2))
    result = []
    for pixel, old, actual in zip(POINTS,before,after,strict=True):
        assert old['depth']==actual['depth'] and old['raw_hdr']==actual['raw_hdr'], (view,pixel)
        x,y=(pixel[0]+.5-SIZE[0]/2)/focal,(SIZE[1]/2-pixel[1]-.5)/focal
        scale = math.hypot(x,y,1)
        # A +/-90-degree pitch sends the forward ray along +/- world Y.
        sign = 1 if pitch>0 else -1
        interface_view_m = sign*(interface_y-eye[1])
        position = (eye[0]+x*interface_view_m, eye[2]+sign*y*interface_view_m)
        assert int(position[0]-10)==cell[0] and int(position[1]+4)==cell[1], position
        distance = LENS['near']/((1-old['depth'])+old['depth']*LENS['near']/LENS['far'])
        blocked = old['surface_valid'] and distance < interface_view_m-.001
        coverage = 0 if view=='dry' or blocked else optical_coverage(state['depths'],state['amounts'],*position,tick)
        original, measured = old['resolved_hdr'],actual['resolved_hdr']
        path_m = interface_view_m*scale if pitch>0 else 0.
        foam = [scatter+(lit-scatter)*math.exp(-extinction*path_m)
                for scatter,lit,extinction in zip(OPTICS['scattered_radiance'],LIGHT,OPTICS['extinction_per_m'],strict=True)]
        expected = [mix(clear,bright,coverage) for clear,bright in zip(original,foam,strict=True)]
        clear_expected = None
        if pitch>0:
            # The shallow eye stays under this fitted cell. At a blocker the
            # ray ends entirely in water, otherwise it sees the dielectric
            # top. This also catches missing reflections on the original fan
            # diagonal in the unfoamed image.
            reflection = 0 if blocked else fresnel(1/scale)
            clear_expected = [scatter+(1-reflection)*(raw-scatter)*
                              math.exp(-extinction*min(interface_view_m,distance)*scale)
                              for scatter,raw,extinction in zip(OPTICS['scattered_radiance'],
                                  old['raw_hdr'],OPTICS['extinction_per_m'],strict=True)]
            near_vector(original,clear_expected,tolerance=.00035)
        if coverage:
            near_vector(measured,expected,tolerance=.0025)
        else:
            assert original==measured, (view,pixel,original,measured)
        result.append(dict(pixel=pixel, coverage=coverage, interface_y=interface_y, interface_xz=position,
                           blocked=blocked, path_m=path_m, baseline=original, clear_expected=clear_expected,
                           expected=expected, actual=measured,
                           ungated_coverage=optical_coverage(state['depths'],state['amounts'],*position,tick,
                                                          gate_aware=False)))
    return result


class FoamCapture(WaterContract):
    owner = ParticleContract.owner

    def author(self):
        recipe,_,revision = self.arm_terrain()
        lighting = environment() | dict(ambient=AMBIENT)
        lighting['sky']['sun'] = uid(5)
        ops = [dict(op='component.remove',id=uid(1),type=kind) for kind in ('MeshRenderer','BoxCollider')]
        ops += [
            component(uid(4),'LightingEnvironment',lighting),
            component(uid(5),'Transform',transform([0,0,0],[-math.sqrt(.5),0,0,math.sqrt(.5)])),
            component(uid(5),'Light',dict(kind='directional',color=SUN,intensity=INTENSITY,enabled=True)),
        ]
        for view,(entity,eye,pitch,_) in VIEWS.items():
            angle=math.radians(pitch)/2
            ops += [dict(op='entity.create',id=entity,name=f'Foam {view}'),
                    component(entity,'Transform',transform(eye,[math.sin(angle),0,0,math.cos(angle)])),
                    component(entity,'Camera',LENS)]
        ops += panel(uid(8224),'Sub-interface occluder',(11.512,4.95,-2.51),(.018,.012,.020),(.4,.04,.12))
        revision=self.apply(revision,8225,*ops)
        faces = [dict(cell=[x,z],axis='x',openness=0) for z in range(2) for x in range(3)]
        faces += [dict(cell=[x,0],axis='z',openness=0) for x in range(4)]
        for face in faces:
            identity = dict(cell=face['cell'],axis=face['axis'])
            if identity==UPHILL:
                face.update(openness=1,action='stop-foam-source',action_openness=0)
            if identity==DOWNHILL:
                face.update(action='open-foam-trail',action_openness=1)
        self.plan=dict(terrain=dict(source=recipe.name),tile_entities=TILES,
                       expected_terrain_recipe_sha256=self.terrain['recipe_sha256'],
                       grid=dict(cells_x=4,cells_z=2,cell_size_m=1,origin_x_m=10,origin_z_m=-4,
                                 relaxation_per_second=12),initial_depths_m=DEPTHS,
                       optics=OPTICS,faces=faces,currents=dict(max_speed_m_s=6,min_depth_m=.02))
        return revision

    def apply(self, revision, request, *ops):
        return success(self.world_calls(self.transaction(revision,request,*ops))[0])['revision']

    def cook(self, revision, mode):
        params = self.plan | dict(revision=revision)
        if mode=='analytic':
            params['optics'] = OPTICS | dict(shore_foam=ANALYTIC)
        elif mode in ('zero','tracer'):
            params['foam_transport'] = PROFILE | dict(source_strength=0 if mode=='zero' else 1.)
        wanted = self.world_call('world.water.plan',**params)
        pin = wanted['plan_sha256']
        assert self.world_call('world.water.cook',**params,expected_plan_sha256=pin)==wanted
        package = self.assets/(pin+'.pwater')
        assert file_hash(package)==pin
        assert ('foam_transport' in json.loads(package.read_bytes())) is (mode=='tracer')
        return pin

    def capture(self, client, session, tick, view, group, mode, state):
        camera=VIEWS[view][0]
        path=self.root/f'{group}-{tick}-{view}.bmp'
        report=client.call('runtime.capture',dict(session_id=session,tick=tick,camera=camera,
            path=self.native(path),width=SIZE[0],height=SIZE[1],gpu=self.args.gpu,samples=1,
            capture_frames=2, lighting_path=self.args.lighting_path,
            scene_product_probes=[dict(x=x,y=y) for x,y in POINTS]))
        assert report['hardware'] and report['capture_written'] and report['nvrhi_errors']==0,report
        optics=report['render_diagnostics']['water_optics']
        assert report['tick']==tick and report['frames_presented']==2 and optics['active']
        assert optics['follow_terrain'] and (optics['camera_submersion_m']>.01)==(view=='below')
        assert ('shore_foam' in optics) is (mode=='analytic')
        if mode=='tracer':
            covered=sum(math.floor(a/d*65535+.5)>0 for a,d in zip(state['amounts'],state['depths'],strict=True) if d)
            assert optics['foam_transport']==dict(active=bool(covered),covered_columns=covered,sun_lighting=bool(covered)),optics
        else:
            assert 'foam_transport' not in optics
        self.measurements.setdefault(group,{})[f'{tick}-{view}']=dict(report=report,sha256=file_hash(path))

    def observe(self,client,session,tick,states,group):
        result=client.call('runtime.water.inspect',dict(session_id=session,tick=tick,cells=CELLS,current_faces=[UPHILL,DOWNHILL]))
        expected=states[tick]
        near_vector([row['depth_m'] for row in result['cells']],expected['depths'],tolerance=1e-10)
        discharges=[row['discharge_m3_s'] for row in result['current_faces']]
        near_vector(discharges,([-60*expected['transfer'],0] if tick==1 else [0,-60*expected['transfer']]),tolerance=1e-10)
        self.measurements.setdefault('native_states',{}).setdefault(group,{})[str(tick)]=result
        return result

    def step_to(self, client, session, tick, target):
        params=self.step(session,tick,target-tick,8300+target)['params']
        if target==2:
            params['inputs']=[dict(entity=uid(2),actions=[action('open-foam-trail',True),action('stop-foam-source',True)])]
        assert client.call('runtime.step',params)['current_tick']==target

    def saved(self, client, session, tick, slot, saves, pin, expected):
        receipt=client.call('save.write',self.write(session,tick,slot,8350+tick+len(slot))['params'])
        archive,= (saves/f'slot-{slot}').glob('p-*.bin')
        assert archive.stat().st_size==receipt['bytes'] and file_hash(archive)==receipt['sha256']
        decoded=json.loads(archive.read_bytes())['snapshot']['payload']['water']
        assert decoded['version']==8 and decoded['tick']==tick and decoded['plan_sha256']==pin,decoded
        state=decoded['foam_transport']
        near_vector(state['amounts_m'],expected['amounts'],tolerance=1e-10)
        for key,value in expected['ledger'].items():
            assert math.isclose(state['last_report'][key],value,abs_tol=1e-10), (key,state,expected)
        self.measurements.setdefault('saves',{})[slot]=dict(receipt=receipt,water=decoded)
        return decoded

    def view_sequence(self,revision,pin,mode,trace):
        states=trajectory(mode=='tracer')
        with self.owner(mode) as (client,_):
            session=uid(8400)
            client.call('runtime.start',self.start(session,revision)['params'])
            self.capture(client,session,0,'above',mode,mode,states[0])
            if trace:
                client.call('save.configure',dict(request_id=uid(8410),expected_generation=0,root=self.native(self.saves)))
            tick=0
            for target,views in ((1,('above','below','trail')),(2,('above','trail','dry')),(LATE,('above','trail'))):
                self.step_to(client,session,tick,target)
                tick=target
                self.observe(client,session,tick,states,mode)
                if trace:
                    slot={1:'source',2:'checkpoint',LATE:'uninterrupted'}[tick]
                    self.saved(client,session,tick,slot,self.saves,pin,states[tick])
                for view in views if mode!='analytic' else ('above',):
                    self.capture(client,session,tick,view,mode,mode,states[tick])

    def continue_saved(self,revision,pin,group,game=None):
        states=trajectory(True)
        with self.owner(group,game=game,saves=self.saves) as (client,_):
            active=client.call('runtime.status')['session_id'] if game else None
            if not game:
                client.call('save.configure',dict(request_id=uid(8451),expected_generation=0,root=self.native(self.saves)))
            session=uid(8452)
            client.call('save.load',self.load(session,revision,8453,active=active,active_tick=0)['params'])
            self.observe(client,session,2,states,group)
            self.capture(client,session,2,'trail',group,'tracer',states[2])
            self.step_to(client,session,2,LATE)
            self.observe(client,session,LATE,states,group)
            water=self.saved(client,session,LATE,group,self.saves,pin,states[LATE])
            assert water==self.measurements['saves']['uninterrupted']['water']
            self.capture(client,session,LATE,'trail',group,'tracer',states[LATE])
        for label, row in self.measurements[group].items():
            assert row['sha256']==self.measurements['tracer'][label]['sha256']
            assert probes(row)==probes(self.measurements['tracer'][label])

    def relocate(self,revision,pin):
        original,moved=self.root/'export',self.root/'relocated'
        success(json.loads(self.cli('project','build',self.native(self.manifest),'--output',
                                    self.native(original),'--runtime',self.native(self.args.runtime_root))))
        original.rename(moved)
        inventory=tree_hashes(moved)
        parked=self.root/'parked project'
        self.project.rename(parked)
        try:
            game=moved/'game.json'
            executable=moved/json.loads(game.read_bytes())['engine']['executable']
            assert success(json.loads(self.cli('game','inspect',self.native(game),executable=executable)))['needs_water_foam_transport']
            package,=moved.rglob('*.pwater')
            assert file_hash(package)==pin
            self.continue_saved(revision,pin,'relocated',game)
            assert tree_hashes(moved)==inventory
        finally:
            parked.rename(self.project)

    def run(self):
        revision=self.author()
        pins={name:self.cook(revision,name) for name in (
            ('omitted','analytic') if self.args.stock else ('omitted','analytic','zero','tracer'))}
        self.measurements['pins']=pins
        if not self.args.stock:
            assert pins['zero']==pins['omitted']
        for index, (mode,pin) in enumerate(pins.items()):
            revision=self.apply(revision,8500+index,dict(op='water.set',asset=pin))
            trace=mode=='tracer'
            if trace:
                self.saves=self.root/'external saves'
                self.saves.mkdir()
            self.view_sequence(revision,pin,mode,trace)
            if trace:
                self.continue_saved(revision,pin,'reopened')
                if self.args.runtime_root:
                    self.relocate(revision,pin)
        if self.args.stock:
            return
        self.compare_modes(pins)

    def compare_modes(self,pins):
        old=json.loads(self.args.baseline.read_bytes())
        assert old['passed'] and old['stock'] and old['fixture_sha256']==file_hash(Path(__file__))
        assert (old['gpu'],old['lighting_path'])==(self.args.gpu,self.args.lighting_path)
        seam_changes = {}
        for mode in ('omitted','analytic'):
            assert pins[mode]==old['measurements']['pins'][mode]
            for label,row in self.measurements[mode].items():
                previous=old['measurements'][mode][label]
                seam_changes[f'{mode}-{label}'] = self.compare_legacy_frame(mode,label,previous,row)
                if mode=='omitted':
                    zero=self.measurements['zero'][label]
                    assert zero['sha256']==row['sha256'] and probes(zero)==probes(row),label
        states=trajectory(True)
        samples={}
        for label,row in self.measurements['tracer'].items():
            tick,view=label.split('-',1)
            samples[label]=compare_frame(view,int(tick),states[int(tick)],
                probes(self.measurements['omitted'][label]),probes(row))
            if label in ('0-above','1-trail','2-dry'):
                assert self.measurements['omitted'][label]['sha256']==row['sha256']
        assert sum(row['blocked'] for row in samples['1-below'])>=1
        for label in ('1-above','1-below','2-trail','20-trail'):
            assert sum(row['coverage']>.01 for row in samples[label])>=5, (label,samples[label])
        assert all(row['coverage']==0 for row in samples['1-trail'])
        assert max(row['ungated_coverage'] for row in samples['1-trail'])>.02
        assert states[1]['amounts'][CELLS.index(TRAIL)]==0 < states[2]['amounts'][CELLS.index(TRAIL)]
        assert states[LATE]['ledger']['after_m3'] < states[2]['ledger']['after_m3']
        self.measurements['comparison']=samples
        self.measurements['legacy_fan_seam_changes']=seam_changes

    def compare_legacy_frame(self,mode,label,previous,row):
        changed_probes=[]
        for old,new in zip(probes(previous),probes(row),strict=True):
            if old!=new:
                pixel=(old['x'],old['y'])
                assert fan_diagonal(pixel), (mode,label,old,new)
                assert all(value==new[key] for key,value in old.items() if key!='resolved_hdr'), (mode,label,old,new)
                changed_probes.append(pixel)
        changed_pixels=[]
        if previous['sha256']!=row['sha256']:
            filename=f'{mode}-{label}.bmp'
            stock=self.args.baseline.parent/filename
            candidate=self.root/filename
            assert file_hash(stock)==previous['sha256'] and file_hash(candidate)==row['sha256']
            for y,(old,new) in enumerate(zip(pixels(stock),pixels(candidate),strict=True)):
                for x,(a,b) in enumerate(zip(old,new,strict=True)):
                    if a!=b:
                        assert fan_diagonal((x,y)), (mode,label,x,y,a,b)
                        changed_pixels.append((x,y))
        return dict(changed_probes=changed_probes,changed_pixels=changed_pixels)


def fan_diagonal(point):
    x,y=point
    # All fixture eyes lie over a single cell centre and face straight up
    # or down. Square pixels project the fan diagonals at screen slope ±1.
    return abs(2*x+1-SIZE[0])==abs(2*y+1-SIZE[1])


def probes(row):
    return row['report']['render_diagnostics']['scene_products']['probes']


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--gpu',type=int,required=True)
    parser.add_argument('--lighting-path',choices=('forward','deferred'),default='forward')
    parser.add_argument('--windows-interop',action='store_true')
    parser.add_argument('--runtime-root',type=Path)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--stock',action='store_true')
    mode.add_argument('--baseline',type=Path)
    args=parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    args.output.mkdir(parents=True,exist_ok=True)
    root=Path(tempfile.mkdtemp(prefix='water-foam-transport-',dir=args.output))
    fixture=FoamCapture(args,root)
    evidence=dict(passed=False,stock=args.stock,gpu=args.gpu,lighting_path=args.lighting_path,
                  executable_sha256=file_hash(args.binary),fixture_sha256=file_hash(Path(__file__)),
                  calls=fixture.calls,measurements=fixture.measurements)
    try:
        fixture.run()
        logs=[call['wire']['stderr.log'] for call in fixture.calls if 'wire' in call]
        assert any(VALIDATION_LAYER in log for log in logs)
        assert all(all(marker not in log for marker in VALIDATION_FAILURES) for log in logs)
        evidence['passed']=True
    except BaseException:
        evidence['failure']=traceback.format_exc()
        raise
    finally:
        path=root/'evidence.json'
        path.write_text(json.dumps(evidence,indent=2,allow_nan=False)+'\n',encoding='utf-8')
        print(path)


if __name__=='__main__':
    main()
