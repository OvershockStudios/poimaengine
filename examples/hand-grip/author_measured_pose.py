#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Cook a wrist-scoped rotation pose from a freshly verified hand review."""

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys

from author import stage_grip
from measure_pose import measure_hands


def reviewed_profile(review):
    """Recover only the original selectors. Never send uploaded rotation data to the cooker."""
    if not isinstance(review, dict) or review.get('status') != 'complete':
        raise ValueError('A complete hand review is required.')
    profiles = {}
    try:
        for side, hand in review['hands'].items():
            profile = dict(wrist=hand['wrist']['selector'], digits={
                digit:[row['selector'] for row in chain] for digit,chain in hand['digits'].items()})
            for key in ('reference','comparison'):
                if key in hand:
                    profile[key] = {field:value for field,value in hand[key].items() if value is not None}
            profiles[side] = profile
    except (AttributeError,KeyError,TypeError) as error:
        raise ValueError('The hand review must use the measure_pose.py output format.') from error
    return profiles


def adjusted_rotation(rotation, change):
    if not isinstance(change, dict) or change.keys() != {'axis','degrees'}:
        raise ValueError('An adjustment requires a local axis and degrees.')
    axis, degrees = change['axis'], change['degrees']
    if (not isinstance(axis,list) or len(axis)!=3 or
            any(type(value) not in (int,float) or not math.isfinite(value) for value in axis) or
            not math.isclose(math.hypot(*axis),1.,abs_tol=1e-6)):
        raise ValueError('An adjustment axis must be a finite unit vector.')
    if type(degrees) not in (int,float) or not -90 <= degrees <= 90:
        raise ValueError('Adjustment degrees must be in [-90, 90].')
    half = math.radians(degrees)/2
    u,v,t = [value*math.sin(half) for value in axis]
    s = math.cos(half)
    x,y,z,w = rotation
    # Postmultiply by the offset, expressed in the reviewed joint's local axes.
    result = (w*u+x*s+y*t-z*v, w*v-x*t+y*s+z*u,
              w*t+x*v-y*u+z*s, w*s-x*u-y*v-z*t)
    length = math.hypot(*result)
    return [value/length for value in result]


def stage_measured_pose(rpc, review, *, asset, side, joints, name='Measured hand pose',
                        compatible_clips=None):
    if not isinstance(review, dict) or asset != review.get('asset'):
        raise ValueError('Target asset must match the reviewed cooked model hash.')
    profiles = reviewed_profile(review)
    if side not in ('left','right') or side not in profiles:
        raise ValueError('Select a wrist side declared in the complete review.')
    if not isinstance(joints,list) or not 1 <= len(joints) <= 64:
        raise ValueError('Select 1–64 reviewed digit segments.')
    if not isinstance(name,str) or not 1 <= len(name) <= 64:
        raise ValueError('Supply a clip name from 1 to 64 characters.')

    verified = measure_hands(rpc,asset=asset,hands=profiles)
    if verified['status']!='complete' or (
            json.dumps(verified,sort_keys=True,allow_nan=False) !=
            json.dumps(review,sort_keys=True,allow_nan=False)):
        raise ValueError('The review did not reproduce against the target model and wrist mapping.')
    hand = verified['hands'][side]
    selections, used = [], set()
    for joint in joints:
        if (not isinstance(joint,dict) or not {'digit','segment','sample'} <= joint.keys() or
                joint.keys()-{'digit','segment','sample','adjustment'}):
            raise ValueError('Each selection requires digit, segment and sample, with optional adjustment.')
        digit, segment, sample = joint['digit'], joint['segment'], joint['sample']
        if (not isinstance(digit,str) or digit not in hand['digits'] or type(segment) is not int or
                not 1 <= segment <= len(hand['digits'][digit])):
            raise ValueError('Select a digit and one-based reviewed segment on the selected side.')
        row = hand['digits'][digit][segment-1]
        if sample not in ('reference','comparison') or sample not in row:
            raise ValueError('Select reference or an available comparison for each segment.')
        node = row['node']
        if node in used:
            raise ValueError(f'Finger node {node} was selected more than once.')
        used.add(node)
        rotation = row[sample]['local']['rotation']
        if 'adjustment' in joint:
            rotation = adjusted_rotation(rotation,joint['adjustment'])
        selections.append(dict(joint,node=node,rotation=rotation))

    values = [dict(node=row['node'],rotation=row['rotation'])
              for row in sorted(selections,key=lambda row:row['node'])]
    if compatible_clips is not None:
        staged = stage_grip(rpc,asset=asset,wrist=hand['wrist']['node'],joints=values,
                            compatible_clips=compatible_clips,name=name)
        result = dict(asset=staged['asset'],clip=staged['layer']['clip'],layer=staged['layer'],
                      compatible_clips=staged['compatible_clips'])
    else:
        tracks = [dict(node=row['node'],keys=[dict(time=0,rotation=row['rotation'])]) for row in values]
        staged = rpc('asset.animation.author',dict(asset=asset,clips=[dict(name=name,tracks=tracks)]))
        result = dict(asset=staged['asset'],clip=staged['clips'][0]['index'])
    return dict(result,base_asset=asset,side=side,wrist=hand['wrist']['node'],selection=selections)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary',required=True)
    for name in ('world','review','recipe'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--windows-interop',action='store_true')
    args = parser.parse_args()
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools/python'))
    from poima_client import RpcError, WorldClient
    try:
        review, recipe = (json.loads(path.read_text(encoding='utf-8')) for path in (args.review,args.recipe))
        world = str(args.world.resolve())
        if args.windows_interop:
            world = subprocess.check_output(['wslpath','-w',world],text=True,timeout=10).strip()
        with WorldClient.open(args.binary,world) as client:
            result = stage_measured_pose(client.call,review,**recipe)
    except (KeyError, OSError, RpcError, TypeError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1,f'{error}\n')
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__ == '__main__':
    main()
