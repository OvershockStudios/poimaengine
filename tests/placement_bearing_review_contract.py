#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Join three authored bearing heights against retained native terrain captures."""

import argparse
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from gltf_fixture import glb
from ground_placements_contract import ROOT, WorldClient, component, new_id, pose, save, uid

PROP, TILE = uid(10), uid(5)


def slab():
    positions = tuple((x, .1*x+.05*z+y, z) for y in (0, .12)
                      for x, z in ((0,0),(.25,0),(.25,.25),(0,.25)))
    indices = (0,1,2,0,2,3, 4,6,5,4,7,6, 0,4,5,0,5,1,
               1,5,6,1,6,2, 2,6,7,2,7,3, 3,7,4,3,4,0)
    geometry = b''.join(struct.pack('<3f',*p) for p in positions)
    blob = geometry + struct.pack('<36H',*indices)
    doc = dict(asset=dict(version='2.0'), buffers=[dict(byteLength=len(blob))],
        bufferViews=[dict(buffer=0,byteOffset=0,byteLength=len(geometry)),
                     dict(buffer=0,byteOffset=len(geometry),byteLength=72)],
        accessors=[dict(bufferView=0,componentType=5126,count=8,type='VEC3',
                        min=[0,0,0],max=[.25,.1575,.25]),
                   dict(bufferView=1,componentType=5123,count=36,type='SCALAR')],
        meshes=[dict(primitives=[dict(attributes=dict(POSITION=0),indices=1)])],
        nodes=[dict(mesh=0)],scenes=[dict(nodes=[0])],scene=0)
    return glb(doc,blob)


def refused(audit, reference, output, message, *options):
    process = subprocess.run([sys.executable, '-B', str(ROOT/'tools/placement_bearing_review.py'),
        str(audit), str(reference), '--output', str(output), *options],
        text=True, capture_output=True, timeout=60)
    output.with_suffix('.stderr').write_text(process.stderr, encoding='utf-8')
    assert process.returncode == 2 and message in process.stderr and not output.exists(), process


def invoke(script, *params):
    subprocess.run([sys.executable,'-B',str(ROOT/'tools'/script),*map(str,params)],
                   check=True,timeout=60)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--terrain-world', type=Path, required=True,
                        help='Retained authored terrain from placement_visual_depth_contract.py')
    parser.add_argument('--flat-reference', type=Path, required=True)
    parser.add_argument('--raised-reference', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output = args.output.resolve()
    args.output.mkdir()
    world = args.output/'world.json'
    shutil.copyfile(args.terrain_world,world)
    shutil.copytree(args.terrain_world.with_name(args.terrain_world.name+'.assets'),
                    world.with_name(world.name+'.assets'))
    source = args.output/'slab.glb'
    source.write_bytes(slab())
    near_base = save(args.output/'base-input.json',dict(format='poima.near-base-contact-input.v1',
        targets=[dict(entity=PROP,node=0,support_entities=[TILE],base_band_m=.04,above_m=.35,
                      below_m=.7,max_clearance_m=.025,max_embed_m=.025,min_up_normal=.9)]))
    for label, lift in (('seated',0),('raised',.08),('hovering',.16)):
        case = args.output/label
        case.mkdir()
        with WorldClient.open(args.binary,str(world),trace_directory=case/'author-wire') as client:
            rev=client.call('world.inspect')['revision']
            transform=component(10,'Transform',dict(position=[0,.2+lift,0],
                                rotation=[0,0,0,1],scale=[1,1,1]))
            ops=[transform]
            if label=='seated':
                asset=client.call('asset.import',dict(source=str(source)))['asset']
                ops=[*pose(10,'Sloped-base stone slab',position=(0,.2,0)),
                    component(10,'StaticMesh',dict(asset=asset,primitive=0,visible=True))]
            edit=client.call('world.transact',dict(base_revision=rev,request_id=new_id(),ops=ops))
            assert edit['committed']
        plan, audit=case/'contact-plan.json',case/'physical-audit.json'
        invoke('ground_placements.py','plan-near-base',args.binary,near_base,'--world',world,
               '--output',plan,'--trace-directory',case/'bearing-wire')
        invoke('placement_audit.py',args.binary,plan,'--world',world,
               '--output',audit,'--trace-directory',case/'audit-wire')
        a=json.loads(audit.read_bytes())
        assert len(a['targets'][0]['samples'])==4
        assert [a['targets'][0]['status']]==['supported' if label=='seated' else 'clearance']
        refused(audit, args.raised_reference, case/'default-refusal.json', 'Recorded state differs')
        if label == 'seated':
            unrelated = args.output/'unrelated.json'
            copy = json.loads(world.read_bytes())
            copy['world_id'] = uid(701)
            save(unrelated, copy)
            shutil.copytree(world.with_name(world.name+'.assets'),
                            unrelated.with_name(unrelated.name+'.assets'))
            unrelated_audit = case/'unrelated-audit.json'
            invoke('placement_audit.py', args.binary, plan, '--world', unrelated,
                   '--output', unrelated_audit, '--trace-directory', case/'unrelated-wire')
            for mode in ((), ('--reference-comparison',)):
                refused(unrelated_audit, args.raised_reference, case/f'unrelated-{len(mode)}.json',
                        'different world IDs', *mode)
        for name, ref, surface in (('base',args.flat_reference,0),('relief',args.raised_reference,.08)):
            output=case/f'{name}-joined.json'
            invoke('placement_bearing_review.py',audit,ref,'--output',output,'--reference-comparison')
            report=json.loads(output.read_bytes())
            assert report['comparison_mode'] == 'hypothetical_reference_comparison'
            assert report['gap_basis'] == 'relative_to_supplied_rendered_reference'
            assert 'authored_revision' in report['differing_state_fields']
            assert report['physical_identity']['tick'] == report['visual_reference_identity']['tick'] == 0
            assert report['physical_identity']['executable_sha256'] == a['executable_sha256']
            assert report['visual_reference_identity']['executable_sha256'] == json.loads(ref.read_bytes())['executable_sha256']
            assert len(report['suggested_plan']['samples'])==4
            joined=[r for r in report['samples'] if r['visual_gap_m'] is not None]
            assert len(joined)==1
            result=joined[0]
            assert result['suggested_pixel']==[200,160] and result['render_witness']['pixel']==[200,160]
            assert math.isclose(result['collision_gap_m'],lift,abs_tol=.0001)
            assert math.isclose(result['visual_gap_m'],lift-surface,abs_tol=.0001)
            assert result['status']==('embedded' if lift<surface else 'clearance' if lift>surface else 'supported')
            assert sum(r['reason']=='no_coincident_isolated_render_witness' for r in report['samples'])==3


if __name__=='__main__':
    main()
