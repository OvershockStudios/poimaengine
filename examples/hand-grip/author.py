#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Stage a calibrated hand pose using Poima's cooked clips and masked layers."""
import argparse
import json
import math
from pathlib import Path
import sys


def inspect_section(rpc, asset, name, **selectors):
    offset = 0
    while offset is not None:
        page = rpc('asset.inspect', dict(asset=asset, section=name, offset=offset, limit=64, **selectors))
        yield from page['items']
        offset = page['next_offset']


def grip_channels(rpc, asset, selected_clips, supports_channel_pages):
    if supports_channel_pages:
        for clip in selected_clips:
            for row in inspect_section(rpc, asset, 'animation_channels', clip=clip):
                yield clip, row
        return

    clips = {row['index']: row for row in inspect_section(rpc, asset, 'animations')}
    for clip in selected_clips:
        if clip not in clips:
            raise ValueError(f'base clip {clip} does not exist')
        for channel in range(clips[clip]['channels']):
            row = rpc('asset.animation.channel', dict(asset=asset, clip=clip, channel=channel, limit=1))
            yield clip, row


def stage_grip(rpc, *, asset, wrist, joints, compatible_clips, slot=1, name='Static hand grip', opening=None):
    """Cook a closed grip and optionally an opening specified by duration and angles by node."""
    if type(slot) is not int or not 1 <= slot <= 4:
        raise ValueError('slot must be an integer from 1 to 4')
    if type(wrist) is not int or wrist < 0:
        raise ValueError('wrist must be a model node index')
    if not isinstance(joints, list) or not 1 <= len(joints) <= 64:
        raise ValueError('select between 1 and 64 finger joints')
    if not isinstance(compatible_clips, list) or not 1 <= len(compatible_clips) <= 32:
        raise ValueError('select between 1 and 32 base clips to check')
    if any(type(clip) is not int or clip < 0 for clip in compatible_clips):
        raise ValueError('compatible_clips must contain model clip indices')

    nodes = {row['index']: row for row in inspect_section(rpc, asset, 'nodes')}
    if wrist not in nodes:
        raise ValueError(f'wrist node {wrist} does not exist')

    tracks = {}
    for joint in joints:
        if not isinstance(joint, dict):
            raise ValueError('each finger joint must be an object')
        node = joint.get('node')
        if type(node) is not int or node not in nodes or node in tracks:
            raise ValueError(f'expected a distinct model node for each finger joint, got {node!r}')
        parent = nodes[node]['parent']
        while parent in nodes and parent != wrist:
            parent = nodes[parent]['parent']
        if parent != wrist:
            raise ValueError(f'finger node {node} must be a strict descendant of wrist {wrist}')
        if set(joint) == {'node', 'rotation'}:
            tracks[node] = dict(node=node, keys=[dict(time=0, rotation=joint['rotation'])])
        elif set(joint) == {'node', 'hinge', 'degrees'}:
            tracks[node] = dict(node=node, hinge=joint['hinge'],
                                keys=[dict(time=0, degrees=joint['degrees'])])
        else:
            raise ValueError(f'finger node {node} requires rotation or hinge and degrees')

    method = rpc('world.describe', dict(view='method', name='asset.inspect'))['methods']['asset.inspect']
    supports_channel_pages = 'animation_channels' in method['properties']['section']['enum']
    checked_clips = sorted(set(compatible_clips))
    for clip, row in grip_channels(rpc, asset, checked_clips, supports_channel_pages):
        if row['node'] in tracks and row['path'] in ('translation', 'scale'):
            raise ValueError(f"base clip {clip} keys {row['path']} on finger node {row['node']}")

    ordered_nodes = sorted(tracks)
    closed_tracks = [tracks[node] for node in ordered_nodes]
    clips = [dict(name=name, tracks=closed_tracks)]
    if opening is not None:
        seconds, degrees = opening
        if type(seconds) not in (int, float) or not math.isfinite(seconds) or seconds <= 0:
            raise ValueError('Opening duration must be positive and finite')
        if not isinstance(degrees, dict) or set(degrees) != set(tracks) or any(
            'hinge' not in track for track in closed_tracks
        ):
            raise ValueError('Opening must specify a hinge angle for every selected grip joint')
        action_tracks = [dict(track, keys=[*track['keys'], dict(time=seconds, degrees=degrees[track['node']])])
                         for track in closed_tracks]
        clips.append(dict(name=name+' opening',tracks=action_tracks))
    cooked = rpc('asset.animation.author',dict(asset=asset,clips=clips))
    clip = cooked['clips'][0]['index']
    result = dict(asset=cooked['asset'],base_asset=asset,compatible_clips=checked_clips,
                  layer=dict(slot=slot,mode='override',clip=clip,time=0,speed=1,
                             loop=False,playing=False,weight=0,
                             mask=[dict(node=node,weight=1) for node in ordered_nodes]))
    if opening is not None:
        action=cooked['clips'][1]
        result['opening']=dict(clip=action['index'],seconds=action['duration'],
            layer=dict(result['layer'],clip=action['index']))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', required=True, help='Poima authoring executable')
    parser.add_argument('--world', required=True, help="world containing the source model's cooked asset")
    parser.add_argument('--profile', type=Path, required=True, help='calibrated grip profile JSON')
    args = parser.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/python'))
    from poima_client import RpcError, WorldClient
    try:
        profile = json.loads(args.profile.read_text(encoding='utf-8'))
        with WorldClient.open(args.binary, args.world) as client:
            result = stage_grip(client.call, **profile)
    except (OSError, RpcError, TypeError, ValueError) as error:
        parser.exit(1, f'{error}\n')
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
