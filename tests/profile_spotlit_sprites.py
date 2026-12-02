"""Run matched, serialized spotlight-sprite GPU cost cohorts on a built candidate."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import tempfile
from uuid import uuid4

from spotlit_sprite_capture import BURST, CAMERA, LOCAL, WORLD, Witness, gpu_access
from world_particles_contract import component, inputs
from world_terrain_contract import rpc, success
from poima_client import WorldClient

PASS, TOTAL = 'gpu.pass.particle_sprites.ns', 'gpu.render_schedule.total.ns'
COUNTER = 'renderer.sprite_spotlight_candidates'
WIDTH, HEIGHT = 960,540


def ident():
    return uuid4().hex


def stats(numbers):
    ordered=sorted(numbers)
    size=len(ordered)
    def percentile(p):
        return ordered[(size*p+99)//100-1]
    return dict(samples=size,p50_ns=percentile(50),p95_ns=percentile(95))


def build_cohort(witness,count,heavy,lit):
    revision=witness.author()
    ops=[]
    for index,emitter in enumerate((LOCAL,WORLD)):
        value=witness.world_call('entity.get',id=emitter,component='ParticleEmitter')['value']
        value['simulation_space']='world'
        value['seed']=f'{23+index:016x}'
        value['live_limit']=count//2
        value['burst']['count']=count//2
        value['size_m']=.32 if heavy else .16
        value['offset_m']=dict(minimum=[-.08,-.08,-.01],maximum=[.08,.08,.01]) if heavy else dict(
            minimum=[-.55,-.38,-.08],maximum=[.55,.38,.08])
        if not lit:
            value['sprite'].pop('spotlight')
        ops.append(component(emitter,'ParticleEmitter',value))
    return success(witness.world_calls(rpc('world.transact',request_id=ident(),base_revision=revision,ops=ops))[0])['revision']


def frames(witness,client,session,tag,count):
    image=witness.root/f'{tag}.bmp'
    result=client.call('runtime.capture',dict(session_id=session,tick=1,camera=CAMERA,path=witness.native(image),
        width=WIDTH,height=HEIGHT,samples=1,gpu=witness.args.gpu,lighting_path=witness.args.lighting_path,
        reconstruction=witness.args.reconstruction,reuse_renderer=True,capture_frames=count,
        frames_in_flight=2),timeout=120)
    assert result['capture_written'] and result['frames_presented']==count and result['nvrhi_errors']==0,result
    return result


def run_cohort(args,folder,count,heavy,lit):
    witness=Witness(args,folder)
    revision=build_cohort(witness,count,heavy,lit)
    session=ident()
    capture=ident()
    with WorldClient.open(args.binary.resolve(),project=witness.native(witness.manifest),cwd=folder,
        trace_directory=folder/'wire',trace_limit_bytes=64*1024*1024) as client:
        witness.open_runtime(client,session,revision)
        witness.step(client,session,0,28100,inputs=inputs(BURST,True))
        if not count==client.call('runtime.particles.inspect',dict(session_id=session,tick=1,limit=1))['counts']['live']:
            raise AssertionError('Committed birth count missed the cohort.')
        warm=frames(witness,client,session,'warm',16)
        result=client.call('profiler.start',dict(capture_id=capture,expected_capture_id=None,capacity=65536,gpu_passes=True))
        assert result['gpu_passes']
        measured=frames(witness,client,session,'measured',128)
        assert not warm['renderer_reused'] and measured['renderer_reused']
        stop=client.call('profiler.stop',dict(capture_id=capture))
        assert stop['state']=='stopped' and stop['open']==0 and stop['dropped']==0,stop
        events=[]
        cursor=0
        while cursor is not None:
            page=client.call('profiler.events',dict(capture_id=capture,offset=cursor,limit=256))
            events.extend(page['events'])
            cursor=page['next_offset']
        assert len(events)==stop['count']
        assert client.call('runtime.stop',dict(session_id=session))['stopped']
        assert client.call('session.close')['closed']
    assert client.transport.returncode==0 and client.closed
    latest=defaultdict(dict)
    counted=[event['value'] for event in events if event['name']==COUNTER]
    if lit:
        assert len(counted)>=120 and set(counted)=={count}, counted
    else:
        assert not counted
    for event in events:
        name=event['name']
        assert name not in ('gpu.render_schedule.samples_dropped','gpu.render_schedule.unavailable')
        if name in (PASS,TOTAL):
            identity=event['render_submission']
            key=identity['renderer_id'],identity['submission_id']
            assert name not in latest[key] and type(event['value']) is int,event
            latest[key][name]=event['value']
    assert len(latest)==128 and len({key[0] for key in latest})==1 and all(set(row)=={PASS,TOTAL} for row in latest.values())
    sealed=[latest[key] for key in sorted(latest)[8:]]
    assert len(sealed)==120
    nominal_card_area=((.32 if heavy else .16)*(HEIGHT/2)/4)**2
    report=dict(count=count,high_overdraw=heavy,lit=lit,renderer=measured['gpu'],
        nominal_projected_pixels_with_overlap=round(count*nominal_card_area),
        p50_p95={name:stats([row[name] for row in sealed]) for name in (PASS,TOTAL)},
        events=events,warmed_frames=warm['frames_presented'],retained=measured)
    (folder/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--gpu',type=int,required=True)
    parser.add_argument('--gpu-lock',type=Path,required=True)
    parser.add_argument('--cards',type=int,choices=(512,2048),action='append')
    parser.add_argument('--fill',choices=('low','high'),action='append')
    parser.add_argument('--lighting-path',choices=('deferred','forward'),required=True)
    parser.add_argument('--reconstruction',choices=('none','fsr3_native'),required=True)
    args=parser.parse_args()
    args.windows_interop=True
    if not __debug__:
        parser.error('Assertions must remain enabled.')
    args.output.mkdir(exist_ok=True,parents=True)
    with gpu_access(args.gpu_lock):
        root=Path(tempfile.mkdtemp(prefix='spotlight-sprite-cost-',dir=args.output.resolve()))
        print(root,flush=True)
        summary=[]
        for count in args.cards or (512,2048):
            for fill in args.fill or ('low','high'):
                heavy=fill=='high'
                pair=[]
                for lit in (False,True):
                    name=f'{count}-{"high" if heavy else "low"}-{"on" if lit else "off"}'
                    folder=root/name
                    folder.mkdir()
                    pair.append(run_cohort(args,folder,count,heavy,lit))
                    print(name,pair[-1]['p50_p95'],flush=True)
                report=dict(count=count,high_overdraw=heavy,renderer=pair[1]['renderer'],
                    control=pair[0]['p50_p95'],treatment=pair[1]['p50_p95'],
                    delta_ns={metric:{p:pair[1]['p50_p95'][metric][p]-pair[0]['p50_p95'][metric][p]
                        for p in ('p50_ns','p95_ns')} for metric in (PASS,TOTAL)})
                summary.append(report)
        (root/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')


if __name__=='__main__':
    main()
