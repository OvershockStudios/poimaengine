#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fit explicitly selected planar grip contacts on an imported cooked rig."""

import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import sys

from author import stage_grip

CLEARANCE_M = .0004
PLANE_TOLERANCE_M = .00001
DISTANCE_LIMIT_M = .003
PENETRATION_LIMIT_M = .001
MAX_NORMAL_ANGLE_DEG = 25
FIT = (1/3, 1/3, 1/3)
HOLDOUT = ((.68, .16, .16), (.16, .20, .64))


def required(row, *fields):
    if not isinstance(row, dict) or set(row) != set(fields):
        raise ValueError(f'Expected fields: {", ".join(fields)}')
    return row


def index(value, label):
    if type(value) is not int or not 0 <= value <= 2**32-1:
        raise ValueError(f'{label} must be a nonnegative integer index')
    return value


def vector(value, size, label, bound=1000):
    if not isinstance(value, list) or len(value) != size or any(
        type(x) not in (int, float) or not -bound <= x <= bound for x in value
    ):
        raise ValueError(f'{label} requires {size} finite components within ±{bound:g}')
    return value


def digest(value):
    if not isinstance(value, str) or re.fullmatch('[0-9a-f]{64}',value) is None:
        raise ValueError('Asset selectors require lowercase cooked SHA-256 hashes')
    return value


def add(a,b): return [x+y for x,y in zip(a,b,strict=True)]
def sub(a,b): return [x-y for x,y in zip(a,b,strict=True)]
def mul(a,s): return [x*s for x in a]
def dot(a,b): return math.fsum(x*y for x,y in zip(a,b,strict=True))


def cross(a,b):
    return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]


def unit(v, label):
    length=math.hypot(*v)
    if not 1e-9 < length < math.inf:
        raise ValueError(f'{label} is degenerate')
    return mul(v,1/length)


def rotate(v, axis, radians):
    c,s=math.cos(radians),math.sin(radians)
    return add(add(mul(v,c),mul(cross(axis,v),s)),mul(axis,dot(axis,v)*(1-c)))


def transform(v, position, q):
    doubled=mul(cross(q[:3],v),2)
    return add(position,add(v,add(mul(doubled,q[3]),cross(q[:3],doubled))))


def basis(matrix, label):
    axes=[matrix[i:i+3] for i in (0,4,8)]
    if max(abs(math.hypot(*a)-1) for a in axes)>1e-6 or math.dist(cross(axes[0],axes[1]),axes[2])>1e-6:
        raise ValueError(f'{label} requires a rigid unscaled rest frame')
    return axes


def bary(triangle, weights):
    return [dot([v[i] for v in triangle],weights) for i in range(3)]


def triangle_normal(points, label):
    return unit(cross(sub(points[1],points[0]),sub(points[2],points[0])),label)


def in_triangle(point, triangle, normal):
    return all(dot(cross(sub(b,a),sub(point,a)),normal)>=-1e-10
        for a,b in zip(triangle,[triangle[1],triangle[2],triangle[0]],strict=True))


def compose(a,b):
    return [math.fsum(a[k*4+r]*b[c*4+k] for k in range(4)) for c in range(4) for r in range(4)]


class CookedGeometry:
    def __init__(self, rpc, asset, mesh):
        self.rpc=rpc
        self.mesh=dict(asset=digest(asset),node=index(mesh['node'],'mesh node'),
            primitive=index(mesh['primitive'],'mesh primitive'))
        self.vertices={}

    def triangle(self, ordinal):
        ordinal=index(ordinal,'triangle')
        selector={key:self.mesh[key] for key in ('asset','primitive')}
        page=self.rpc('asset.mesh.triangles',dict(selector,offset=ordinal,limit=1))['items']
        if len(page)!=1:
            raise ValueError(f'Triangle {ordinal} is outside the selected cooked primitive')
        rows=[]
        for vid in page[0]['vertices']:
            if vid not in self.vertices:
                items=self.rpc('asset.animation.sample',dict(self.mesh,time=0,section='vertices',offset=vid,limit=1))['items']
                if len(items)!=1:
                    raise ValueError(f'Cooked triangle references unavailable vertex {vid}')
                self.vertices[vid]=items[0]
            rows.append(self.vertices[vid])
        return rows


def signed_sample(point, target, normal):
    depth=dot(sub(point,target[0][0]),normal)
    projected=sub(point,mul(normal,depth))
    if not any(in_triangle(projected,t,normal) for t in target):
        return None
    return depth


def signed_turn(source,target,axis):
    a=unit(sub(source,mul(axis,dot(source,axis))),'Pad normal projected onto the hinge plane')
    b=unit(sub(target,mul(axis,dot(target,axis))),'Handle normal projected onto the hinge plane')
    angle=math.atan2(dot(axis,cross(a,b)),dot(a,b))
    normal_error=math.degrees(math.acos(max(-1,min(1,dot(rotate(source,axis,angle),target)))))
    if normal_error>MAX_NORMAL_ANGLE_DEG:
        raise ValueError(f'Hinge axes cannot face the selected contact patch ({normal_error:.2f}° residual)')
    return math.degrees(angle),normal_error


def patch_normal(target):
    normal=triangle_normal(target[0],'Handle triangle')
    for triangle in target:
        if dot(normal,triangle_normal(triangle,'Handle triangle'))<1-1e-6 or any(
            abs(dot(sub(v,target[0][0]),normal))>PLANE_TOLERANCE_M for v in triangle
        ):
            raise ValueError('Handle triangles must form an outward coplanar patch with consistent winding')
    return normal


def fit_digit(pad,target,proximal,distal,axis,first_limits,second_limits,preferred):
    normal=patch_normal(target)
    pitch,normal_error=signed_turn(triangle_normal(pad,'Skinned pad triangle'),mul(normal,-1),axis)
    fit=bary(pad,FIT)
    holdouts=[bary(pad,weights) for weights in HOLDOUT]
    best=None
    for step in range(math.ceil(4*first_limits[0]),math.floor(4*first_limits[1])+1):
        a=step/4
        b=next((pitch+turn-a for turn in (-360,0,360)
            if second_limits[0]<=pitch+turn-a<=second_limits[1]),None)
        if b is None:
            continue

        def posed(v):
            local=add(distal,rotate(sub(v,distal),axis,math.radians(b)))
            return add(proximal,rotate(sub(local,proximal),axis,math.radians(a)))

        depth=signed_sample(posed(fit),target,normal)
        if depth is None or abs(depth-CLEARANCE_M)>.0005:
            continue
        held=[signed_sample(posed(v),target,normal) for v in holdouts]
        if any(d is None or not -PENETRATION_LIMIT_M<=d<=DISTANCE_LIMIT_M for d in held):
            continue
        rank=(abs(depth-CLEARANCE_M),abs(a-preferred),a,b)
        if best is None or rank<best[0]:
            best=rank,dict(proximal_degrees=a,distal_degrees=b,fit_gap_m=depth,
                check_signed_gaps_m=held,normal_error_degrees=normal_error)
    if best is None:
        raise ValueError('No bounded hinge pose reaches the finite contact patch with the declared clearance')
    return best[1]


def blended_pad_weights(vertices,palette,rest,p,d):
    """Validate that both influences share a common undeformed pad frame."""
    common=None
    weights=[]
    for vertex in vertices:
        proximal=0.
        total=math.fsum(vertex['weights'])
        if not math.isclose(total,1,rel_tol=0,abs_tol=1e-7):
            raise ValueError('Shared pad weights must sum to one')
        for index,weight in zip(vertex['joints'],vertex['weights'],strict=True):
            if weight<=0:
                continue
            entry=palette.get(index)
            if entry is None or entry['node'] not in (p,d):
                raise ValueError('Shared pad vertices must use only the two declared hinge nodes')
            node=entry['node']
            bind=compose(rest[node],entry['inverse_bind'])
            if common is None:
                common=bind
            elif max(abs(x-y) for x,y in zip(common,bind,strict=True))>1e-6:
                raise ValueError('Shared pad influences must have a common bind frame at model rest')
            if node==p:
                proximal+=weight
        weights.append(proximal/total)
    return weights


def fit_blended_digit(pad,weights,target,proximal,distal,axis,first_limits,second_limits,preferred):
    normal=patch_normal(target)
    desired=mul(normal,-1)
    # The distal influence sees both deltas. The proximal influence sees
    # only the proximal delta, which can be applied to the blended position.
    distal_samples=[]
    for index in range(math.ceil(2*second_limits[0]),math.floor(2*second_limits[1])+1):
        b=index/2
        angle=math.radians(b)
        points=[add(mul(v,w),mul(add(distal,rotate(sub(v,distal),axis,angle)),1-w))
            for v,w in zip(pad,weights,strict=True)]
        distal_samples.append((b,[sub(v,proximal) for v in points]))
    best=None
    angle_limit=math.cos(math.radians(MAX_NORMAL_ANGLE_DEG))
    for index in range(math.ceil(2*first_limits[0]),math.floor(2*first_limits[1])+1):
        a=index/2
        arc=math.radians(a)
        for b,points in distal_samples:
            posed=[add(proximal,rotate(v,axis,arc)) for v in points]
            height=signed_sample(bary(posed,FIT),target,normal)
            if height is None or abs(height-CLEARANCE_M)>.0005:
                continue
            raw_normal=cross(sub(posed[1],posed[0]),sub(posed[2],posed[0]))
            area=math.hypot(*raw_normal)
            if area<=1e-9:
                continue
            alignment=dot(raw_normal,desired)/area
            if alignment<angle_limit:
                continue
            held=[signed_sample(bary(posed,probe),target,normal) for probe in HOLDOUT]
            if any(h is None or not -PENETRATION_LIMIT_M<=h<=DISTANCE_LIMIT_M for h in held):
                continue
            error=math.degrees(math.acos(max(-1,min(1,alignment))))
            rank=(abs(height-CLEARANCE_M)+error*.00005,abs(a-preferred),a,b)
            if best is None or rank<best[0]:
                best=rank,dict(proximal_degrees=a,distal_degrees=b,fit_gap_m=height,
                    check_signed_gaps_m=held,normal_error_degrees=error)
    if best is None:
        raise ValueError('No bounded shared-weight pose reaches the finite contact patch with the declared clearance')
    return best[1]


def paged(rpc,method,params):
    offset=0
    while offset is not None:
        page=rpc(method,dict(params,offset=offset,limit=64))
        yield from page['items']
        offset=page['next_offset']


def stage_planar(rpc, *, asset, wrist, hand_mesh, prop, digits, compatible_clips, slot=1, name='Planar grip',
                 pad_skinning='distal',opening=None):
    if pad_skinning not in ('distal','proximal-distal'):
        raise ValueError('pad_skinning must be distal or proximal-distal')
    wrist=index(wrist,'wrist')
    required(hand_mesh,'node','primitive')
    required(prop,'asset','node','primitive','item_to_wrist')
    mount=required(prop['item_to_wrist'],'position','rotation')
    position=vector(mount['position'],3,'Item mount position')
    rotation=vector(mount['rotation'],4,'Item mount quaternion',1)
    if abs(math.hypot(*rotation)-1)>1e-6:
        raise ValueError('Item mount requires a unit XYZW quaternion')
    rotation=unit(rotation,'Item mount quaternion')
    if not isinstance(digits,list) or not 1<=len(digits)<=4:
        raise ValueError('Select between one and four nonoverlapping two-hinge digits')
    opening_times=None
    if opening is not None:
        required(opening,'ticks','joint_degrees')
        ticks=index(opening['ticks'],'Opening duration')
        if not 2<=ticks<=120 or not isinstance(opening['joint_degrees'],list) or len(opening['joint_degrees'])!=len(digits):
            raise ValueError('Opening needs 2–120 ticks and one pair of joint angles per selected digit')
        opening_times=ticks/60,{}
    hand=CookedGeometry(rpc,asset,hand_mesh)
    handle=CookedGeometry(rpc,prop['asset'],prop)
    def selected_node(selected_asset, node):
        rows=rpc('asset.inspect',dict(asset=selected_asset,section='nodes',offset=node,limit=1))['items']
        if not rows:
            raise ValueError(f'Unknown mesh node {node}')
        return rows[0]

    def rest_node(node):
        rows=rpc('asset.animation.sample',dict(asset=asset,time=0,offset=node,limit=1))['items']
        if not rows:
            raise ValueError(f'Unknown hand joint {node}')
        return rows[0]

    skin=selected_node(asset,hand.mesh['node'])['skin']
    if skin<0 or selected_node(prop['asset'],handle.mesh['node'])['skin']>=0:
        raise ValueError('The pad must be skinned and the handle primitive must be rigid')
    palette={row['index']:row for row in paged(rpc,'asset.animation.skin',dict(asset=asset,skin=skin))}
    wrist_frame=rest_node(wrist)['world']
    wrist_axes=basis(wrist_frame,'Wrist')

    def in_wrist(v):
        delta=sub(v,wrist_frame[12:15])
        return [dot(axis,delta) for axis in wrist_axes]

    tracks=[]
    results=[]
    owned=set()
    for i,digit in enumerate(digits,1):
        try:
            required(digit,'proximal','distal','axis_wrist','proximal_limits_deg','distal_limits_deg',
                'preferred_proximal_deg','pad_triangle','target_triangles')
            p=index(digit['proximal'],'proximal node')
            d=index(digit['distal'],'distal node')
            root,end=rest_node(p),rest_node(d)
            if p in owned or d in owned or root['parent']!=wrist or end['parent']!=p:
                raise ValueError('Each digit must be a distinct direct wrist → proximal → distal chain')
            owned.update((p,d))
            limits=[vector(digit[key],2,key,180) for key in ('proximal_limits_deg','distal_limits_deg')]
            if any(not 0<=hi-lo<=179.9 for lo,hi in limits):
                raise ValueError('Each ordered hinge interval must span at most 179.9°')
            if opening_times is not None:
                end_degrees=vector(opening['joint_degrees'][i-1],2,'Opening hinge angles',180)
                for joint,angle,interval in zip((p,d),end_degrees,limits,strict=True):
                    if not interval[0]<=angle<=interval[1]:
                        raise ValueError('Opening hinge angle is outside its declared interval')
                    opening_times[1][joint]=angle
            preferred=vector([digit['preferred_proximal_deg']],1,'Preferred proximal angle',180)[0]
            if not limits[0][0]<=preferred<=limits[0][1]:
                raise ValueError('Preferred proximal angle is outside its hinge interval')
            axis=vector(digit['axis_wrist'],3,'Wrist-space hinge axis',1)
            if abs(math.hypot(*axis)-1)>1e-6:
                raise ValueError('Wrist-space hinge axis must be a unit vector')
            axis=unit(axis,'Wrist-space hinge axis')
            mesh_pad=hand.triangle(digit['pad_triangle'])
            if pad_skinning=='distal':
                for v in mesh_pad:
                    influences={palette[j]['node'] for j,w in zip(v['joints'],v['weights'],strict=True) if w>0}
                    if influences!={d} or abs(sum(v['weights'])-1)>1e-6:
                        raise ValueError('All selected pad vertices must be rigidly weighted to the distal node')
            faces=digit['target_triangles']
            if not isinstance(faces,list) or not 1<=len(faces)<=8 or len({index(f,'target triangle') for f in faces})!=len(faces):
                raise ValueError('Select one to eight distinct target triangles')
            target=[[transform(v['world_position'],position,rotation) for v in handle.triangle(f)] for f in faces]
            matrices=[root['world'],end['world']]
            axes=[basis(m,'Hinge') for m in matrices]
            pad=[in_wrist(v['world_position']) for v in mesh_pad]
            controls=(target,*(in_wrist(m[12:15]) for m in matrices),axis,*limits,preferred)
            if pad_skinning=='proximal-distal':
                weights=blended_pad_weights(mesh_pad,palette,{p:matrices[0],d:matrices[1]},p,d)
                fit=fit_blended_digit(pad,weights,*controls)
            else:
                fit=fit_digit(pad,*controls)
            world_axis=[dot(row,axis) for row in zip(*wrist_axes,strict=True)]
            for node,frame,interval,angle in zip((p,d),axes,limits,
                (fit['proximal_degrees'],fit['distal_degrees']),strict=True):
                local_axis=unit([dot(v,world_axis) for v in frame],'Rest-local hinge axis')
                tracks.append(dict(node=node,hinge=dict(axis=local_axis,minimum_degrees=interval[0],
                    maximum_degrees=interval[1]),degrees=angle))
            results.append(dict(digit=i, pad_triangle=digit['pad_triangle'],target_triangles=faces,**fit))
        except (KeyError,ValueError) as error:
            raise ValueError(f'Digit {i}: {error}') from error

    staged=stage_grip(rpc,asset=asset,wrist=wrist,joints=tracks,
        compatible_clips=compatible_clips,slot=slot,name=name,opening=opening_times)
    # Return the same normalized mount used by the geometric calculation.
    result=staged | dict(fit=results, joints=tracks, wrist=wrist,
        prop=dict(prop,item_to_wrist=dict(position=position,rotation=rotation)))
    if pad_skinning=='proximal-distal':
        result['pad_skinning']=pad_skinning
    if opening_times is not None:
        inverse=[-rotation[0],-rotation[1],-rotation[2],rotation[3]]
        offset=transform(mul(position,-1),[0,0,0],inverse)
        result['opening']['item_grip']=dict(position=offset,rotation=inverse)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary',required=True,type=Path)
    parser.add_argument('--world',required=True,type=Path)
    parser.add_argument('--recipe',required=True,type=Path)
    parser.add_argument('--trace-directory',type=Path)
    parser.add_argument('--windows-interop',action='store_true')
    args=parser.parse_args()
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools/python'))
    from poima_client import RpcError,WorldClient
    try:
        if args.recipe.stat().st_size>16384:
            raise ValueError('Recipe exceeds 16 KiB')
        recipe=json.loads(args.recipe.read_text(encoding='utf-8'))
        world=str(args.world.resolve())
        if args.windows_interop:
            world=subprocess.check_output(['wslpath','-w',world],text=True,timeout=10).strip()
        with WorldClient.open(args.binary.resolve(),world,trace_directory=args.trace_directory) as client:
            staged=stage_planar(client.call,**recipe)
    except (KeyError,OSError,RpcError,subprocess.SubprocessError,TypeError,ValueError) as error:
        parser.exit(1,f'{error}\n')
    print(json.dumps(staged,indent=2,allow_nan=False))


if __name__=='__main__':
    main()
