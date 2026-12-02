#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Render the moving-spray birth velocity fixture from a held camera."""
import argparse, json, math, hashlib
from pathlib import Path
from types import SimpleNamespace
from particle_birth_velocity import InheritanceContract,SOURCE,MOVE,FACTORS,BASE_VELOCITY
from world_particles_contract import component,transform,fixed
from world_terrain_contract import uid
from scene_capture import pixels
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('binary', type=Path)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--gpu', type=int, default=0)
parser.add_argument('--windows-interop', action='store_true')
args = parser.parse_args()
root = args.output.resolve()
root.mkdir()
binary = args.binary.resolve()
a=SimpleNamespace(binary=binary,windows_interop=args.windows_interop,runtime=False)
f=InheritanceContract(a,root)
observed=f.observed
f.observed=lambda client,session,tick: observed(client,session,tick,limit=64)
report={'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'scope':'authored fixture with visual placement and colors; not standalone','passed':False,'captures':[]}
try:
 rev=f.author()
 base=dict(spawn_space='local',simulation_space='world',particles_per_second=60,lifetime_ticks=20,live_limit=20,size_m=.1,velocity_m_s=fixed(BASE_VELOCITY))
 offsets=[-2,0,2]; colors=[[1,.005,.005],[.005,1,.005],[.005,.005,1]]
 ops=[dict(op='component.remove',id=SOURCE[0],type='ParticleEmitter'),dict(op='entity.create',id=uid(9010),name='Held review camera'),component(uid(9010),'Transform',transform([0,5.35,8])),component(uid(9010),'Camera',dict(vertical_fov=50,near=.1,far=100)),dict(op='component.remove',id=uid(1),type='MeshRenderer'),dict(op='component.remove',id=uid(5),type='Light'),component(uid(4),'LightingEnvironment',dict(ambient=[0,0,0],exposure=1))]
 for source,offset,color,factor in zip(SOURCE[1:],offsets,colors,FACTORS[1:]):
  ops += [component(source,'Transform',transform([offset,0,0])),component(source,'ParticleEmitter',base|dict(inherit_velocity=factor,linear_rgb=color))]
 rev=f.world_call('world.transact',request_id=uid(9000),base_revision=rev,ops=ops)['revision']
 with f.owner('visual authoring') as (client,_):
  session=uid(9001);client.call('runtime.start',dict(session_id=session,revision=rev))
  for t in range(20):
   x=(t+1)*.1 if t<10 else (19-t)*.1
   state=f.motion(client,session,t,9100+t,x)
   tick=t+1
   if tick in (8,10,12,18,20):
    records=[]
    for source,offset,factor in zip(SOURCE[1:],offsets,FACTORS[1:]):
     sr=next(q for q in state['sources'] if q['entity']==source)
     ps=[q for q in state['particles'] if q['emitter']==sr['id']]
     expected=[]
     for p in ps:
      birth=tick-p['age_ticks']; bx=birth*.1 if birth<=10 else (20-birth)*.1
      velocity=6 if birth<=10 else -6
      ex=[offset+bx+factor*velocity*p['age_ticks']/60,5+2*p['age_ticks']/60,0]
      assert max(abs(q-r) for q,r in zip(ex,p['position_m']))<.0001,(tick,birth,ex,p)
      expected.append(ex)
     # Horizontal perspective projection with fixed z=0 and camera at z=8.
     focal=540/(2*math.tan(math.radians(50)/2)); projected=[480+focal*v[0]/8 for v in expected]
     records.append(dict(factor=factor,particle_count=len(ps),analytic_positions=expected,analytic_centroid_x=sum(projected)/len(projected)))
    image=root/f'tick-{tick:03d}.bmp'
    cap=client.call('runtime.capture',dict(session_id=session,tick=tick,structure_revision=0,camera=uid(9010),width=960,height=540,samples=1,gpu=args.gpu,path=f.native(image)))
    assert cap['capture_written'] and cap['hardware'] and cap['nvrhi_errors']==0,cap
    assert cap['camera_world'][12:15] == [0,5.35,8],cap
    im=pixels(image)
    for i,rec in enumerate(records):
     pts=[x for row in im for x,rgb in enumerate(row) if rgb[i]>70 and all(rgb[i]>rgb[j]*1.7 for j in range(3) if j!=i)]
     assert pts, (tick, rec)
     rec.update(pixel_count=len(pts),pixel_centroid_x=sum(pts)/len(pts))
    report['captures'].append(dict(tick=tick,image=image.name,sha256=hashlib.sha256(image.read_bytes()).hexdigest(),records=records,capture=cap))
  client.call('runtime.stop',dict(session_id=session))
 report['passed']=True
except BaseException as e:
 report['failure']=repr(e);raise
finally:
 report['calls']=f.calls;(root/'report.json').write_text(json.dumps(report,indent=2)+'\n')
