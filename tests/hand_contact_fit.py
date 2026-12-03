#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Bounded authoring experiment on an original skinned four-digit fixture."""

import argparse
from contextlib import closing
import hashlib
import json
import math
from pathlib import Path
import struct
import time

from authored_rotation_clips import around
from gltf_fixture import glb
from item_attachment_gameplay import Run
from item_attachment_pickup import restore_unmanaged
from runtime_attachment import node
from runtime_pose_frames import id_request, qz, transform, uid
from runtime_surface_measure import accessor as add_accessor
import world_physical_contract as native

CAMERA, RIG, ITEM = map(uid, (701, 702, 703))
WRIST = node(RIG, 0)
DRAW = hashlib.sha256(f'poima.instance.v1/{RIG}/node/9/primitive/0'.encode()).hexdigest()[:32]
ORIGINAL = (.043, .046, .050, .044)
STRETCHED = (.056, .060, .061, .059)
LANES = (-.057, -.019, .020, .059)
BASE_Y = (.007, .015, .015, .012)
DONOR_ANGLES = ((22, 52), (25, 43), (19, 50), (27, 48))
PAD_Y = .016
FACE_HALF_LENGTH = .045
FIT = (1/3, 1/3, 1/3)
HOLDOUT = ((.68, .16, .16), (.16, .20, .64))
LIMIT = math.cos(math.radians(25))
KEYS = {1: (1, 10), 19: (0, 12), 24: (1, 6), 35: (0, 8)}
HELD = frozenset([*range(10, 19), *range(29, 35)])
END = 43


def xrot(yz, angle):
    y, z = yz
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return c*y - s*z, s*y + c*z


def dot(a, b):
    return math.fsum(x*y for x, y in zip(a, b, strict=True))


def center(length, digit, a, b):
    dy, dz = xrot((length, 0), a)
    fy, fz = xrot((PAD_Y, 0), a+b)
    return BASE_Y[digit]+dy+fy, dz+fz


def targets(offsets, tilts=(0,0,0,0)):
    result = []
    for i, (length, (a, b), offset, tilt) in enumerate(zip(ORIGINAL, DONOR_ANGLES, offsets, tilts, strict=True)):
        angle = a+b+tilt
        normal = tuple(-v for v in xrot((0, 1), angle))
        origin = center(length, i, a, b)
        result.append((tuple(p-n*(.0004+offset) for p,n in zip(origin,normal,strict=True)), normal, angle))
    return result


def fit(lengths, patches):
    """Fixed one-dimensional search with the terminal normal set by each patch."""
    solved = []
    for i, (length, (origin, normal, angle), (seed, _)) in enumerate(
        zip(lengths, patches, DONOR_ANGLES, strict=True)):
        tangent=xrot((1,0),angle)

        def offset(a):
            position=center(length,i,a,angle-a)
            return tuple(x-y for x,y in zip(position,origin,strict=True))

        def rank(a):
            d=offset(a)
            return abs(dot(d,normal)-.0004), abs(a-seed), a

        expected_normal=tuple(-v for v in xrot((0,1),angle))
        if not math.isclose(dot(expected_normal,normal),1,abs_tol=1e-12):
            raise ValueError('Patch normal disagrees with its authored outward orientation')
        # The finite face bounds the centre sample as well as its plane
        # distance. The independent native holdouts check the rest of the pad.
        candidates = (k/4 for k in range(20, 281) if 5 <= angle-k/4 <= 95)
        a = min((a for a in candidates if abs(dot(offset(a),tangent))<=FACE_HALF_LENGTH),
            key=rank,default=None)
        if a is None or rank(a)[0] > .0005:
            raise ValueError(f'Unreachable calibrated contact on digit {i+1}')
        solved.append((a, angle-a))
    return solved


def model():
    return dict(asset=dict(version='2.0', generator='Poima original contact-fit fixture'),
        buffers=[dict(byteLength=0)], bufferViews=[], accessors=[]), bytearray()


def accessor(doc, blob, values, shape, storage, count):
    return add_accessor(doc, blob, struct.pack(f'<{len(values)}{storage}', *values), shape,
        {'f':5126,'B':5121,'H':5123}[storage], count)


def drawable(doc, blob, vertices, indices, normals, weights=None):
    position = accessor(doc, blob, vertices, 'VEC3', 'f', len(vertices)//3)
    doc['accessors'][position].update(min=[min(vertices[i::3]) for i in range(3)],
        max=[max(vertices[i::3]) for i in range(3)])
    attrs = dict(POSITION=position, NORMAL=accessor(doc, blob, normals, 'VEC3', 'f', len(vertices)//3))
    if weights:
        attrs.update(JOINTS_0=accessor(doc, blob, weights, 'VEC4', 'B', len(vertices)//3),
            WEIGHTS_0=accessor(doc, blob, [1,0,0,0]*(len(vertices)//3), 'VEC4', 'f', len(vertices)//3))
    doc['meshes']=[dict(primitives=[dict(attributes=attrs,
        indices=accessor(doc,blob,indices,'SCALAR','H',len(indices)))])]


def hand(path, lengths, *, donor=False):
    doc, blob = model()
    fingers = [1,3,5,7]
    nodes = [dict(name='Wrist',children=fingers)]
    vertices=[]; weights=[]; binds=[]
    for i,(x,y,length) in enumerate(zip(LANES,BASE_Y,lengths,strict=True)):
        base = fingers[i]
        nodes.extend([dict(name=f'Digit {i+1} proximal',translation=[x,y,0],children=[base+1]),
            dict(name=f'Digit {i+1} pad',translation=[0,length,0])])
        for height in (y,y+length):
            binds.extend([1,0,0,0,0,1,0,0,0,0,1,0,-x,-height,0,1])
        vertices.extend([x-.006,y+length+.012,0, x+.006,y+length+.012,0, x,y+length+.024,0])
        weights.extend([2*i+1,0,0,0]*3)
    nodes.append(dict(name='Skinned pads',mesh=0,skin=0))
    drawable(doc,blob,vertices,list(range(12)),[0,0,1]*12,weights)
    doc.update(nodes=nodes,scenes=[dict(nodes=[0,9])],scene=0,
        skins=[dict(joints=list(range(1,9)),skeleton=0,
            inverseBindMatrices=accessor(doc,blob,binds,'MAT4','f',8))])
    timestamps=accessor(doc,blob,[0,.75],'SCALAR','f',2)
    doc['accessors'][timestamps].update(min=[0],max=[.75])

    def clip(name, key_time, rotations):
        samplers=[]; channels=[]
        for n,values in rotations:
            rotation=accessor(doc,blob,[v for q in values for v in q],'VEC4','f',len(values))
            channels.append(dict(sampler=len(samplers),target=dict(node=n,path='rotation')))
            samplers.append(dict(input=key_time,output=rotation,interpolation='LINEAR'))
        return dict(name=name,samplers=samplers,channels=channels)

    doc['animations']=[clip('Moving wrist',timestamps,[(0,[qz(-12),qz(31)])])]
    if donor:
        start=accessor(doc,blob,[0],'SCALAR','f',1)
        doc['accessors'][start].update(min=[0],max=[0])
        doc['animations'].append(clip('Donor grip',start,[(i+1,[around([1,0,0],a)])
           for i,a in enumerate(angle for pair in DONOR_ANGLES for angle in pair)]))
    path.write_bytes(glb(doc,blob))


def handle(path, patches):
    doc,blob=model()
    vertices=[]; normals=[]; indices=[]
    for i,(origin,normal,angle) in enumerate(patches):
        tangent=xrot((1,0),angle)
        for dx,dy in ((-.014,-FACE_HALF_LENGTH),(-.014,FACE_HALF_LENGTH),(.014,FACE_HALF_LENGTH),(.014,-FACE_HALF_LENGTH)):
            vertices.extend((LANES[i]+dx,origin[0]+dy*tangent[0],origin[1]+dy*tangent[1]))
            normals.extend((0,*normal))
        a=4*i
        indices.extend((a,a+1,a+2,a,a+2,a+3))
    for i in range(4):
        a=4*i
        indices.extend((a,a+2,a+1))
    drawable(doc,blob,vertices,indices,normals)
    doc.update(nodes=[dict(name='Handle contact faces',mesh=0)],scenes=[dict(nodes=[0])],scene=0)
    path.write_bytes(glb(doc,blob))


def author(session, lengths, patches, donor):
    hand_asset, handle_asset = session.directory/'hand.glb',session.directory/'handle.glb'
    hand(hand_asset,lengths)
    handle(handle_asset,patches)
    def fingerprint(source):
        return session.rpc('asset.source.inspect',dict(source=native.native(source)))['model_sha256']
    imported=session.rpc('asset.import',dict(source=native.native(hand_asset),animations=[dict(
        source=native.native(donor),clip=1,name='Orientation transfer',retarget=dict(
            policy='reference-rotation-v1',expected_source_model_sha256=fingerprint(donor),
            expected_target_model_sha256=fingerprint(hand_asset),source_pose=dict(kind='rest'),
            target_pose=dict(kind='rest'),positions=dict(kind='target_reference'),scales='target_reference'))]))['asset']
    angles=fit(lengths,patches)
    authored=dict(asset=imported,clips=[dict(name='Fitted contact pose',
        tracks=[dict(node=i+1, keys=[dict(time=0, rotation=around([1,0,0],a))])
            for i,a in enumerate(angle for pair in angles for angle in pair)])])
    cooked=session.rpc('asset.animation.author',authored)
    assert cooked==session.rpc('asset.animation.author',authored)
    assert cooked['clips'][0]['index']==2
    asset=cooked['asset']
    prop=session.rpc('asset.import',dict(source=native.native(handle_asset)))['asset']
    layer=dict(slot=1,mode='override',clip=1,time=0,speed=1,loop=False,playing=False,weight=0,
        mask=[dict(node=i,weight=1) for i in range(1,9)])
    ops=[dict(op='entity.create',id=CAMERA,name='Fixed player camera'),
        native.component(CAMERA,'Transform',transform()),
        native.component(CAMERA,'Camera',dict(vertical_fov=50,near=.01,far=8)),
        dict(op='asset.instantiate',id=RIG,asset=asset,name='Four articulated pad chains',parent=CAMERA),
        native.component(RIG,'Transform',transform((0,-.1,-.6))),
        native.component(RIG,'AnimationRig',dict(asset=asset,clip=0,time=0,speed=1,playing=True,loop=False,layers=[layer])),
        dict(op='entity.create',id=ITEM,name='Neutral prop'),
        native.component(ITEM,'Transform',transform()),
        native.component(ITEM,'StaticMesh',dict(asset=prop,primitive=0,visible=True))]
    revision=native.transact(session,ops,0)['revision']
    return revision,angles


def probes(weights):
    return [dict(source=dict(entity=DRAW,triangle=i,barycentric=list(bary)),
                 target=dict(entity=ITEM,triangles=[2*i,2*i+1]))
            for i in range(4) for bary in weights]


def drive(game, tick, clip):
    cmd={}
    if tick in KEYS:
        weight,duration=KEYS[tick]
        cmd['animations']=[dict(entity=RIG,layer=1,clip=clip,time=0,speed=1,loop=False,
            playing=False,weight=weight,weight_blend_ticks=duration)]
    receipt=game.call('runtime.step',request_id=id_request(),expected_tick=game.tick,
        expected_structure_revision=game.structure,ticks=1,**cmd)
    game.tick += 1
    assert receipt['tick']==game.tick


def take(session, revision, clip, saves):
    game=Run(session,revision,saves,{},configure_saves=clip==2)
    game.call('runtime.start',revision=revision)
    snap=game.call('runtime.attachment.apply',request_id=id_request(),expected_tick=0,
        expected_structure_revision=0,commands=[dict(entity=ITEM,anchor=WRIST,mode='snap',offset=transform())])
    game.structure=snap['structure_revision']
    samples=[]; checkpoint=None
    for tick in range(END+1):
        if tick:
            drive(game,tick,clip)
        guard=dict(tick=tick,structure_revision=game.structure)
        obs=game.call('runtime.observe',**guard,ids=[CAMERA,WRIST,ITEM,*[node(RIG,i) for i in range(1,9)]],
            entity_fields=['world_matrix','local_transform'])
        pads=game.call('runtime.surface.measure',**guard,pairs=probes(HOLDOUT))['pairs']
        samples.append(dict(tick=tick,bones=obs['entities'],pads=pads))
        if tick==10:
            fit_witnesses=game.call('runtime.surface.measure',**guard,pairs=probes([FIT]))['pairs']
            samples[-1]['fit_points']=fit_witnesses
            if clip==2:
                adverse=probes([FIT])[0]
                adverse['target']['triangles']=[8]
                reversed_pad=game.call('runtime.surface.measure',**guard,pairs=[adverse])['pairs'][0]
                assert reversed_pad['distance_m']<=.003 and reversed_pad['normal_alignment']>LIMIT
                adverse.update(distance_limit_m=.003,maximum_normal_alignment=-LIMIT)
                before=game.save('before-wrong-face')
                rejected=game.call('runtime.attachment.apply',-32040,request_id=id_request(),
                    expected_tick=tick,expected_structure_revision=game.structure,commands=[dict(entity=ITEM,
                        anchor=WRIST,mode='keep_world',contact=dict(position_limit_m=1e-8,
                            rotation_limit_deg=1e-5,surface=[adverse]))])
                assert rejected['data']['failed_limit']=='maximum_normal_alignment'
                assert game.save('after-wrong-face')==before
                samples[-1]['wrong_facing_guard']=rejected
        if clip==2 and tick==26:
            checkpoint=game.save('checkpoint')
    final=game.save('final') if clip==2 else None
    game.call('runtime.stop')
    return samples,checkpoint,final


def summary(rows):
    ready=[pad for row in rows if row['tick'] in HELD for pad in row['pads']]
    hits=sum(p['distance_m']<=.003 and p['normal_offset_m']>=-.001 and p['normal_alignment']<=-LIMIT for p in ready)
    assert all(p['target']['normal'] is not None and p['source']['normal'] is not None for p in ready)
    ids={node(RIG,i) for i in range(1,9)}
    def hinge(entry):
        x,y,z,w=entry['state']['local_transform']['rotation']
        assert abs(y)<1e-8 and abs(z)<1e-8
        return math.degrees(2*math.atan2(x,w))

    angles=[[hinge(entry) for entry in row['bones'] if entry['id'] in ids] for row in rows]
    assert all(len(row)==8 for row in angles)
    assert all(abs(a)<1e-7 for a in angles[0]+angles[-1])
    velocity=[[b-a for a,b in zip(previous,current,strict=True)] for previous,current in zip(angles,angles[1:])]
    acceleration=[[b-a for a,b in zip(previous,current,strict=True)]
        for previous,current in zip(velocity,velocity[1:])]
    return dict(total=len(ready),hits=hits,misses=len(ready)-hits,
        peak_gap_mm=1000*max(p['distance_m'] for p in ready),
        peak_penetration_mm=1000*max(max(0,-p['normal_offset_m']) for row in rows for p in row['pads']),
        peak_angle_deg=max(math.degrees(math.acos(min(1,max(-1,-p['normal_alignment'])))) for p in ready),
        peak_hinge_step_deg=max(abs(x) for sample in velocity for x in sample),
        peak_hinge_step_change_deg=max(abs(x) for sample in acceleration for x in sample))


def experiment(args,label,lengths,patches,donor):
    path=args.output/label
    path.mkdir()
    saves=path/'saves'
    saves.mkdir()
    with closing(native.Session(path/'warm')) as session:
        revision,angles=author(session,lengths,patches,donor)
        bounds=path/'controls'
        bounds.mkdir()
        baseline,_,_=take(session,revision,1,bounds)
        fixed,checkpoint,final=take(session,revision,2,saves)
    with closing(native.Session(path/'cold',world=session.world)) as session:
        game=Run(session,revision,saves,{})
        restore_unmanaged(game,'checkpoint',26,1)
        assert game.save('restored')==checkpoint
        for tick in range(27,END+1):
            drive(game,tick,2)
        assert game.save('continued')==final
        receipt=game.call('runtime.step',request_id=id_request(),expected_tick=game.tick,
            expected_structure_revision=game.structure,ticks=10,animations=[dict(entity=RIG,layer=1,
                clip=2,time=0,speed=1,loop=False,playing=False,weight=1,weight_blend_ticks=10)])
        game.tick=receipt['tick']
        surface=probes([FIT])
        for probe in surface:
            probe.update(distance_limit_m=.003,minimum_normal_offset_m=-.001,maximum_normal_alignment=-LIMIT)
        accepted=game.call('runtime.attachment.apply',request_id=id_request(),expected_tick=game.tick,
            expected_structure_revision=game.structure,commands=[dict(entity=ITEM,anchor=WRIST,
                mode='keep_world',contact=dict(position_limit_m=1e-8,rotation_limit_deg=1e-5,surface=surface))])
        assert accepted['tick']==game.tick and accepted['structure_revision']==game.structure+1
        game.call('runtime.stop')
    for a,b in zip(baseline,fixed,strict=True):
        for x,y in zip(a['bones'],b['bones'],strict=True):
            if x['id'] in (CAMERA,WRIST,ITEM):
                assert x==y
    result=dict(label=label,baseline=summary(baseline),fitted=summary(fixed),angles=angles,
        oriented_guard_passed=True,cold_save_pairs=2,rejection_save_pairs=1)
    if label=='unchanged':
        assert all(a['bones']==b['bones'] and a['pads']==b['pads'] for a,b in zip(baseline,fixed,strict=True))
    (path/'observations.json').write_text(json.dumps(dict(result=result,baseline=baseline,fitted=fixed),indent=2)+'\n')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--windows-interop',action='store_true')
    args=parser.parse_args()
    args.output.mkdir()
    native.ARGS,native.DEADLINE,native.MAX_CALLS=args,time.monotonic()+450,1800
    donor=args.output/'donor.glb'
    hand(donor,ORIGINAL,donor=True)
    rows=[]
    report=dict(passed=False,cohorts=rows)
    try:
        for label,lengths,offsets,tilts in [('unchanged',ORIGINAL,(0,0,0,0),(0,0,0,0)),
                ('longer-segments',STRETCHED,(0,0,0,0),(0,0,0,0)),
                ('shifted-handle',ORIGINAL,(.008,-.006,.010,-.008),(28,0,28,0))]:
            rows.append(experiment(args,label,lengths,targets(offsets,tilts),donor))
            print(rows[-1],flush=True)
        malformed=targets((0,0,0,0))
        origin,normal,angle=malformed[0]
        tangent=xrot((1,0),angle)
        sideways=[(tuple(a+.20*b for a,b in zip(origin,tangent,strict=True)),normal,angle),*malformed[1:]]
        wrong_normal=[(origin,tuple(-v for v in normal),angle),*malformed[1:]]
        for error,patches in [
                ('Unreachable calibrated contact',targets((.18,0,0,0))),
                ('Unreachable calibrated contact',sideways),
                ('Patch normal disagrees',wrong_normal)]:
            try:
                fit(ORIGINAL,patches)
            except ValueError as rejection:
                assert error in str(rejection)
            else:
                raise AssertionError(f'Unexpected accepted fit for {error}')
        report['rejected_fits']=3
        # Each cohort retains the same native comparison and requires full
        # held-patch success instead of scoring its fitted centre witness.
        assert rows[0]['baseline']==rows[0]['fitted']
        for row in rows[1:]:
            baseline,fitted=row['baseline'],row['fitted']
            assert baseline['misses'] > 0 and fitted['misses'] <= baseline['misses']/2
            assert fitted['hits'] >= .95*fitted['total'] and fitted['peak_penetration_mm'] <= 1
            assert fitted['peak_hinge_step_deg'] <= 10 and fitted['peak_hinge_step_change_deg'] <= 14
        report['passed']=True
    except BaseException as error:
        report['failure']=repr(error)
        raise
    finally:
        report.update(owners=native.REPORT['owners'],rpc_count=len(native.REPORT['calls']),
            binary_sha256=hashlib.sha256(args.binary.read_bytes()).hexdigest())
        (args.output/'report.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
