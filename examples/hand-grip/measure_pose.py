#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure named imported finger chains in a reproducible wrist frame."""

import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import sys

from author import inspect_section


def selector(value):
    if type(value) is int and value >= 0 or isinstance(value, str) and 0 < len(value) <= 256:
        return value
    raise ValueError('A node or clip selector must be an exact name or a nonnegative index.')


def matches(rows, value):
    selector(value)
    key = 'index' if type(value) is int else 'name'
    return [row['index'] for row in rows.values() if row[key] == value]


def descendant(nodes, node, ancestor):
    parent = nodes[node]['parent']
    seen = set()
    while parent in nodes and parent not in seen:
        if parent == ancestor:
            return True
        seen.add(parent)
        parent = nodes[parent]['parent']
    return False


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def dot(a, b):
    return math.fsum(x*y for x,y in zip(a,b,strict=True))


def wrist_coordinates(frame, point):
    x, y, z = frame[0:3], frame[4:7], frame[8:11]
    inverse_rows = (cross(y,z), cross(z,x), cross(x,y))
    determinant = dot(x,inverse_rows[0])
    scale = math.hypot(*x)*math.hypot(*y)*math.hypot(*z)
    if not scale or abs(determinant) <= scale*1e-9:
        raise ValueError('The sampled wrist frame is singular.')
    delta = [value-origin for value,origin in zip(point,frame[12:15],strict=True)]
    return [dot(delta,row)/determinant for row in inverse_rows]


def read_pose(rpc, asset, clips, request, cache):
    if not isinstance(request, dict) or request.keys() not in ({'time'}, {'clip','time'}):
        raise ValueError('A sample requires time and optionally a clip.')
    time = request['time']
    if type(time) not in (int, float) or not math.isfinite(time) or time < 0:
        raise ValueError('Sample time must be a finite nonnegative number.')
    indices = matches(clips, request['clip']) if 'clip' in request else []
    if 'clip' in request and len(indices) != 1:
        raise ValueError(f"Clip selector {request['clip']!r} needs exactly one match.")
    clip = indices[0] if indices else None
    if time > (clips[clip]['duration'] if clip is not None else 0):
        raise ValueError('Sample time exceeds the clip duration. Use zero for rest.')
    key = clip, time
    if key not in cache:
        params = dict(asset=asset,time=time,loop=False,section='nodes',limit=64)
        if clip is not None:
            params['clip'] = clip
        rows, offset = {}, 0
        while offset is not None:
            page = rpc('asset.animation.sample',dict(params,offset=offset))
            rows.update((row['index'],row) for row in page['items'])
            offset = page['next_offset']
        cache[key] = dict(clip=clip,time=page['sample_time']), rows
    return cache[key]


def observation(pose, wrist, node, previous):
    sample = pose[node]
    point = sample['world'][12:15]
    result = dict(local={field:sample[field] for field in ('position','rotation','scale')},
                  wrist_coordinates=wrist_coordinates(pose[wrist]['world'],point))
    if previous is not None:
        result.update(span_from=previous, span_m=math.dist(pose[previous]['world'][12:15],point))
    return result


def angular_distance(a, b):
    return math.degrees(2*math.acos(min(1.,abs(dot(a,b))/(math.hypot(*a)*math.hypot(*b)))))


def measure_hands(rpc, *, asset, hands):
    """Return a read-only report. The caller supplies side labels and names."""
    if not isinstance(asset, str) or not re.fullmatch('[0-9a-f]{64}',asset):
        raise ValueError('Use an inspected cooked model asset hash.')
    if not isinstance(hands, dict) or not hands or hands.keys()-{'left','right'}:
        raise ValueError('Declare one or both of left and right.')
    nodes = {row['index']:row for row in inspect_section(rpc,asset,'nodes')}
    clips = {row['index']:row for row in inspect_section(rpc,asset,'animations')}
    cache, report = {}, {}
    complete = True
    wrists = {}
    for side, profile in hands.items():
        if not isinstance(profile, dict) or not {'wrist','digits','reference'} <= profile.keys() or (
                profile.keys()-{'wrist','digits','reference','comparison'}):
            raise ValueError(f'{side} requires wrist, digits and reference, with optional comparison.')
        indices = matches(nodes,profile['wrist'])
        if len(indices) == 1:
            wrists[side] = indices[0]
    if len(wrists) == 2:
        left, right = wrists['left'], wrists['right']
        if left == right or descendant(nodes,left,right) or descendant(nodes,right,left):
            raise ValueError('The two wrist selections must name disjoint rig branches.')
    for side in sorted(hands):
        profile = hands[side]
        digits = profile['digits']
        if not isinstance(digits,dict) or not 1 <= len(digits) <= 8 or any(
                not label or len(label)>64 or not isinstance(chain,list) or not 1 <= len(chain) <= 8
                for label,chain in digits.items()):
            raise ValueError(f'{side} requires 1–8 named proximal-to-distal chains of 1–8 nodes.')
        reference, pose = read_pose(rpc,asset,clips,profile['reference'],cache)
        compared, comparison = (read_pose(rpc,asset,clips,profile['comparison'],cache)
                                if 'comparison' in profile else (None,None))
        wrist = wrists.get(side)
        wrist_matches = matches(nodes,profile['wrist'])
        saved = dict(wrist=dict(selector=profile['wrist'],matches=wrist_matches),
                     reference=reference,digits={})
        if wrist is not None:
            saved['wrist'].update(node=wrist,name=nodes[wrist]['name'],status='ok')
        else:
            saved['wrist']['status'] = 'ambiguous' if wrist_matches else 'missing'
            complete = False
        if compared is not None:
            saved['comparison'] = compared
        used = set()
        for name, chain in digits.items():
            prior, adjacent = wrist, wrist
            items = saved['digits'][name] = []
            for value in chain:
                found = matches(nodes,value)
                owned = [node for node in found if wrist is not None and descendant(nodes,node,wrist)]
                item = dict(selector=value,matches=found)
                items.append(item)
                if wrist is None:
                    status = 'wrist_unresolved'
                elif not found:
                    status = 'missing'
                elif not owned:
                    status = 'outside_wrist'
                elif len(owned) > 1:
                    status = 'ambiguous'
                elif owned[0] in used:
                    status = 'duplicate'
                elif not descendant(nodes,owned[0],prior):
                    status = 'out_of_chain'
                else:
                    status = 'ok'
                    node = owned[0]
                    used.add(node)
                    item.update(node=node,name=nodes[node]['name'],reference=observation(pose,wrist,node,adjacent))
                    if comparison is not None:
                        measured = observation(comparison,wrist,node,adjacent)
                        base = item['reference']
                        item.update(comparison=measured, change=dict(
                            local_angle_deg=angular_distance(base['local']['rotation'],measured['local']['rotation']),
                            wrist_distance=math.dist(base['wrist_coordinates'],measured['wrist_coordinates'])))
                    prior = node
                item['status'] = status
                adjacent = prior if status == 'ok' else None
                complete &= status == 'ok'
        report[side] = saved
    return dict(asset=asset,status='complete' if complete else 'partial',hands=report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary',required=True)
    parser.add_argument('--world',type=Path,required=True)
    parser.add_argument('--profile',type=Path,required=True)
    parser.add_argument('--windows-interop',action='store_true')
    parser.add_argument('--require-complete',action='store_true')
    args = parser.parse_args()
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools/python'))
    from poima_client import RpcError, WorldClient
    try:
        profile = json.loads(args.profile.read_text(encoding='utf-8'))
        world = str(args.world.resolve())
        if args.windows_interop:
            world = subprocess.check_output(['wslpath','-w',world],text=True,timeout=10).strip()
        with WorldClient.open(args.binary,world) as client:
            result = measure_hands(client.call,**profile)
    except (OSError,RpcError,TypeError,ValueError,subprocess.SubprocessError) as error:
        parser.exit(1,f'{error}\n')
    print(json.dumps(result,indent=2,allow_nan=False))
    if args.require_complete and result['status']!='complete':
        raise SystemExit(2)


if __name__ == '__main__':
    main()
