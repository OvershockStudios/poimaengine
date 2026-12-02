#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify opt-in rigid RGBA import, cooked seams and bounded asset inspection."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from fbx_fixture import colored
from gltf_fixture import glb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools' / 'python'))
from poima_client import RpcError, WorldClient

POSITIONS = [(-1,-1,0),(1,-1,0),(1,1,0),(-1,-1,0),(1,1,0),(-1,1,0)]
UVS = [(0,0),(1,0),(1,1),(0,0),(1,1),(0,1)]
COLORS = [(0,64,128,255),(255,128,64,128),(32,192,16,255),
          (255,64,128,64),(32,192,240,255),(64,0,255,0)]
POLICY = dict(vertex_colors='preserve')


def native(path, interop):
    if interop:
        return subprocess.check_output(['wslpath', '-w', str(path.resolve())], text=True).strip()
    return str(path.resolve())


def make_glb(kind, value=None):
    raw = bytearray()
    views, accessors = [], []

    def attribute(values, dtype, code, dimensions, stride, normalized=False, **bounds):
        start = len(raw)
        raw.extend(b''.join(struct.pack('<' + dtype * dimensions, *value).ljust(stride, b'\0') for value in values))
        views.append(dict(buffer=0, byteOffset=start, byteLength=len(raw)-start, byteStride=stride))
        accessors.append(dict(bufferView=len(views)-1, componentType=code, count=len(values),
                              type=f'VEC{dimensions}', **bounds))
        if normalized:
            accessors[-1]['normalized'] = True
        return len(accessors)-1

    attrs = dict(POSITION=attribute(POSITIONS, 'f', 5126, 3, 12, min=[-1,-1,0],max=[1,1,0]),
                 TEXCOORD_0=attribute(UVS, 'f', 5126, 2, 8))
    if kind != 'float-flat':
        attrs['NORMAL'] = attribute([(0,0,1)]*6, 'f', 5126, 3, 12)
    if kind == 'unorm8':
        attrs['COLOR_0'] = attribute(COLORS, 'B', 5121, 4, 4, normalized=True)
    elif kind == 'unorm16':
        attrs['COLOR_0'] = attribute([tuple(channel*257 for channel in rgba[:3]) for rgba in COLORS],
                                     'H', 5123, 3, 8, normalized=True)
    elif kind == 'float-flat':
        attrs['COLOR_0'] = attribute(value or [tuple(channel/255 for channel in rgba) for rgba in COLORS],
                                     'f', 5126, 4, 16)
    document = dict(asset=dict(version='2.0'), buffers=[dict(byteLength=len(raw))],
                    bufferViews=views, accessors=accessors,
                    meshes=[dict(primitives=[dict(attributes=attrs),dict(attributes={key: index
                        for key,index in attrs.items() if key != 'COLOR_0'})])],
                    nodes=[dict(name='Original seam cards', mesh=0)], scenes=[dict(nodes=[0])], scene=0)
    return glb(document, bytes(raw))


def reject(client, method, code, **params):
    try:
        client.call(method, params)
    except RpcError as error:
        assert error.code == code, error
    else:
        raise AssertionError((method, params))


def read_meshes(path):
    raw = path.read_bytes()
    assert raw[:8] == b'POIMAM06' and hashlib.sha256(raw).hexdigest() == path.stem
    length, payload_bytes = struct.unpack_from('<II', raw, 8)
    assert len(raw) == 16 + length + payload_bytes
    header = json.loads(raw[16:16+length])
    assert header['version'] == 6 and header['animated'] is False
    offset = 16 + length
    meshes = []
    for primitive in header['primitives']:
        count = primitive['vertices']
        vertices = [struct.unpack_from('<12f',raw,offset+i*48) for i in range(count)]
        offset += count*48
        start = offset
        color = None
        if 'vertex_color' in primitive:
            color = [struct.unpack_from('<4f',raw,offset+i*16) for i in range(count)]
            offset += count*16
        indices = struct.unpack_from(f"<{primitive['indices']}I",raw,offset)
        offset += len(indices)*4
        meshes.append(dict(vertices=vertices, color=color, indices=indices, color_offset=start))
    assert offset == 16 + length + header['geometry_bytes']
    return raw, meshes


def floats(values):
    return struct.unpack('<4f', struct.pack('<4f', *values))


def run(binary, work, interop):
    world = work / 'vertex-color.world.json'
    assets = work / (world.name+'.assets')
    with WorldClient.open(binary, native(world, interop)) as client:
        assets_created = []
        for kind in ('unorm8','unorm16','float-flat','fbx','legacy'):
            source = work / (kind+('.fbx' if kind=='fbx' else '.glb'))
            source.write_bytes(colored([channel/255 for rgba in COLORS[:3] for channel in rgba]).encode()
                               if kind=='fbx' else make_glb(kind))
            common = dict(source=native(source, interop))
            if kind != 'legacy':
                reject(client, 'asset.import', -32050, **common)
            preview = client.call('asset.source.inspect', common | POLICY | dict(section='primitives', limit=1))
            assert preview['published'] is False and len(preview['items']) == 1
            if kind == 'legacy':
                omitted = client.call('asset.import', common)
                preserved = client.call('asset.import', common | POLICY)
                assert omitted == preserved and omitted['format']=='poima.static-model.v3'
                assert 'vertex_color' not in preview['items'][0]
                continue
            fingerprint = preview['model_sha256']
            reject(client,'asset.import',-32050,**(common | POLICY | dict(expected_model_sha256='1'*64)))
            result = client.call('asset.import', common | POLICY | dict(expected_model_sha256=fingerprint))
            assert result == client.call('asset.import', common | POLICY)
            assert result['format']=='poima.model.v6'
            assets_created.append(result['asset'])
            details = client.call('asset.inspect', dict(asset=result['asset'], section='primitives'))
            role = 'authored_data' if kind=='fbx' else 'base_color'
            assert details['items'][0]['vertex_color']['role']==role
            assert preview['items'][0]['vertex_color']==details['items'][0]['vertex_color']
            raw, meshes = read_meshes(assets / (result['asset']+'.pmodel'))
            mesh = meshes[0]
            expected = [floats(tuple(channel/255 for channel in pixel)) for pixel in COLORS]
            if kind == 'unorm16':
                expected = [(*pixel[:3],1) for pixel in expected]
            if kind=='fbx':
                assert Counter(mesh['color'])==Counter(expected[:3]), mesh
            else:
                assert [mesh['vertices'][index][:3] for index in mesh['indices']]==POSITIONS
                assert [mesh['color'][index] for index in mesh['indices']]==expected, mesh
                assert mesh['indices'][0]!=mesh['indices'][3] and mesh['indices'][2]!=mesh['indices'][4]
                assert meshes[1]['color'] is None and 'vertex_color' not in details['items'][1]
            bad = bytearray(raw)
            struct.pack_into('<f', bad, mesh['color_offset'], 1.5)
            corrupt = hashlib.sha256(bad).hexdigest()
            (assets / (corrupt+'.pmodel')).write_bytes(bad)
            reject(client, 'asset.inspect', -32050, asset=corrupt)
        assert len(set(assets_created)) == 4
        bad = work / 'nonfinite.glb'
        bad.write_bytes(make_glb('float-flat', [(float('nan'),0,0,1)]+[(1,1,1,1)]*5))
        reject(client,'asset.import',-32050,source=native(bad,interop),**POLICY)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--output', type=Path, help='Keep the authored and cooked fixture files in this new directory.')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    binary = args.binary.resolve(strict=True)
    if args.output:
        args.output.mkdir(parents=True)
        run(binary, args.output, args.windows_interop)
    else:
        with tempfile.TemporaryDirectory(prefix='poima-vertex-color-') as temporary:
            run(binary, Path(temporary), args.windows_interop)
    print('Vertex color import, authored roles, exact cooked seams and corrupt-package checks passed.')


if __name__ == '__main__':
    main()
