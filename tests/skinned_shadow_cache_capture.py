#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare exact posed shadow reuse against an unchanged Vulkan runtime."""

import argparse
import json
from pathlib import Path
import subprocess
import traceback

from gltf_fixture import glb
from shadow_cache_capture import CAMERA, IDENTITY, LEFT, LEFT_LIGHT, component, digest, operations, transform
from shadow_controls_capture import skinned_quad
from poima_client import WorldClient, new_id

RIG = f'{100:032x}'


def presentation(args, binary, root, candidate):
    root.mkdir()
    world = root / 'world.json'
    model = root / 'caster.glb'
    document, blob = skinned_quad()
    model.write_bytes(glb(document, blob))

    def native(path):
        return subprocess.check_output(['wslpath', '-aw', str(path)], text=True).strip() if args.windows_interop else str(path)

    report = dict(binary=digest(binary), captures={})
    with WorldClient.open(binary, native(world), cwd=root, trace_directory=root/'wire') as client:
        revision = client.call('world.inspect')['revision']
        asset = client.call('asset.import', dict(source=native(model)))['asset']
        ops = operations() + [
            dict(op='component.remove', id=LEFT, type='MeshRenderer'),
            dict(op='asset.instantiate', id=RIG, name='Skinned left caster', asset=asset),
            dict(op='entity.reparent', id=RIG, parent=LEFT, mode='keep_local'),
            component(RIG, 'AnimationRig', dict(asset=asset, clip=0, time=0, speed=1, loop=False, playing=True)),
            component(LEFT_LIGHT, 'BoxCollider', dict(half_extents=[.01]*3, motion='kinematic',
                      mass=1, friction=.5, restitution=0)),
        ]
        edit = client.call('world.transact', dict(request_id=new_id(), base_revision=revision, ops=ops))
        assert edit['committed'], edit
        session = new_id()
        assert client.call('runtime.start', dict(session_id=session, revision=edit['revision']))['started']
        tick = 0

        def capture(label, reused):
            frame = root / f'{label}.bmp'
            receipt = client.call('runtime.capture', dict(session_id=session, tick=tick, camera=CAMERA,
                path=native(frame), width=480, height=270, samples=1, lighting_path='deferred',
                reconstruction='none', capture_frames=1, gpu=args.gpu, reuse_renderer=True,
                scene_product_probes=[dict(x=x,y=y) for x in (80,130,240,350,400) for y in (115,150)]))
            counts = receipt['render_diagnostics']['last_draws']
            assert receipt['hardware'] and receipt['capture_written'] and not receipt['nvrhi_errors'], receipt
            assert counts['skinned_instances']==1 and counts['shadow_views']==2, counts
            assert counts['shadow_reused_views']==reused, (label, counts)
            report['captures'][label] = dict(sha256=digest(frame), receipt=receipt)

        def step(ticks, **updates):
            nonlocal tick
            advanced = client.call('runtime.step', dict(session_id=session, expected_tick=tick,
                request_id=new_id(), ticks=ticks, **updates))
            assert advanced['current_tick']==tick+ticks, advanced
            tick += ticks

        capture('cold',0)
        capture('warm',2 if candidate else 1)
        step(60)
        capture('pose-changed',1)
        step(60)
        capture('pose-at-end',1)
        step(2,camera_poses=[dict(entity=CAMERA,world=dict(position=[.25,0.,0.],rotation=IDENTITY))])
        capture('camera-moved-pose-still',2 if candidate else 1)
        step(1,motions=[dict(entity=LEFT_LIGHT,position=[-2.9,.39,-.85],rotation=IDENTITY,duration_ticks=1)])
        capture('light-moved',1)
        capture('light-still',2 if candidate else 1)
        assert client.call('runtime.capture.release',dict(session_id=session))['released']
        assert client.call('runtime.stop',dict(session_id=session))['stopped']
        assert client.call('session.close')['closed']
    assert client.transport.returncode==0
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('--reference',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--gpu',type=int,required=True)
    parser.add_argument('--windows-interop',action='store_true')
    args = parser.parse_args()
    args.output=args.output.resolve()
    args.output.mkdir()
    result=dict(passed=False)
    try:
        result['stock']=stock=presentation(args,args.reference.resolve(),args.output/'stock',False)
        result['candidate']=candidate=presentation(args,args.binary.resolve(),args.output/'candidate',True)
        for label,row in candidate['captures'].items():
            reference=stock['captures'][label]
            assert row['sha256']==reference['sha256'],label
            assert row['receipt']['gpu']==reference['receipt']['gpu'],label
            assert row['receipt']['render_diagnostics']['scene_products']['probes']==reference['receipt']['render_diagnostics']['scene_products']['probes'],label
        frames=candidate['captures']
        assert frames['cold']['sha256']==frames['warm']['sha256']
        assert frames['warm']['sha256']!=frames['pose-changed']['sha256']
        assert frames['camera-moved-pose-still']['sha256']!=frames['light-moved']['sha256']
        assert frames['light-moved']['sha256']==frames['light-still']['sha256']
        result['passed']=True
    except BaseException:
        result['failure']=traceback.format_exc()
        raise
    finally:
        (args.output/'report.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    main()
