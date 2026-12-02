#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Cooked channel metadata parity and paging with the native authoring service."""
import argparse
import hashlib
import json
from pathlib import Path
from shutil import copyfile
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/python'))
from poima_client import RpcError, WorldClient

HEADER = {'asset', 'section', 'clip', 'items', 'total', 'next_offset'}
ROW = {'index', 'node', 'path', 'interpolation', 'keys'}


def rejects(owner, method, params, code):
    try:
        owner.call(method, params)
    except RpcError as error:
        assert error.code == code, error
    else:
        raise AssertionError((method, params, code))


def verify(binary, directory):
    world = directory / 'world.json'
    original = directory / 'reference.glb'
    copyfile(ROOT / 'examples/assets/animated-ribbon.glb', original)
    with WorldClient.open(binary, world, trace_directory=directory / 'cook') as owner:
        base = owner.call('asset.import', {'source': str(original)})['asset']
        clips = [
            {'name': 'Pager fixture two channels', 'tracks': [
                {'node': 1, 'keys': [{'time': 0, 'rotation': [0, 0, 0, 1]}]},
                {'node': 2, 'path': 'translation', 'interpolation': 'step', 'keys': [
                    {'time': 0, 'translation': [0, 0, 0]},
                    {'time': 1, 'translation': [0, 1, 0]}]},
            ]},
            {'name': 'Pager fixture one channel', 'tracks': [
                {'node': 1, 'keys': [{'time': 0, 'rotation': [0, 0, 0, 1]}]},
            ]},
        ]
        asset = owner.call('asset.animation.author', {'asset': base, 'clips': clips})['asset']
    assert owner.transport.returncode == 0
    original.unlink()
    package = directory / 'world.json.assets' / (asset + '.pmodel')
    before = package.read_bytes()
    assert hashlib.sha256(before).hexdigest() == asset
    results = []
    with WorldClient.open(binary, world, trace_directory=directory / 'compare') as owner:
        schema = owner.call('world.describe', {'view': 'method', 'name': 'asset.inspect'})['methods']['asset.inspect']
        assert 'animation_channels' in schema['properties']['section']['enum']
        assert schema['properties']['limit']['maximum'] == 64
        assert len(schema['allOf']) == 2
        summary = owner.call('asset.inspect', {'asset': asset})
        assert 'clip' not in summary and 'items' not in summary
        items = owner.call('asset.inspect', {'asset': asset, 'section': 'animations'})['items']
        resolved = [item for item in items if item['name'].startswith('Pager fixture')]
        assert len(resolved) == 2 and all(item['index'] > 0 for item in resolved), resolved
        for take in resolved:
            query = {'asset': asset, 'section': 'animation_channels', 'clip': take['index']}
            full = owner.call('asset.inspect', query)
            assert set(full) == HEADER and full['asset'] == asset and full['clip'] == take['index']
            assert full['section'] == 'animation_channels' and full['total'] == take['channels']
            assert full['next_offset'] is None and len(full['items']) == take['channels']
            assert [row['index'] for row in full['items']] == list(range(take['channels']))
            for index, row in enumerate(full['items']):
                page = owner.call('asset.inspect', dict(query, offset=index, limit=1))
                detail = owner.call('asset.animation.channel',
                                    {'asset': asset, 'clip': take['index'], 'channel': index, 'limit': 1})
                assert set(row) == ROW and page['items'] == [row]
                assert page['next_offset'] == (index + 1 if index + 1 < full['total'] else None)
                assert detail['asset'] == asset and detail['clip'] == take['index']
                assert detail['channel'] == index and len(detail['items']) == 1 and 'value' in detail['items'][0]
                assert row == dict(index=detail['channel'], node=detail['node'], path=detail['path'],
                                   interpolation=detail['interpolation'], keys=detail['total'])
            for offset in (take['channels'], (1 << 53) - 1):
                empty = owner.call('asset.inspect', dict(query, offset=offset))
                assert empty['items'] == [] and empty['next_offset'] is None and empty['total'] == full['total']
            results.append(full)
        valid = {'asset': asset, 'section': 'animation_channels', 'clip': resolved[0]['index']}
        for invalid in [
            {'asset': asset, 'section': 'animation_channels'},
            dict(valid, section='animations'), dict(valid, clip=-1), dict(valid, clip=False),
            dict(valid, clip=0.0), dict(valid, clip=len(items)), dict(valid, limit=0),
            dict(valid, limit=65), dict(valid, offset=-1), dict(valid, offset=1 << 53), dict(valid, asset='bad'),
        ]:
            rejects(owner, 'asset.inspect', invalid, -32602)
        rejects(owner, 'asset.inspect', dict(valid, asset='0' * 64), -32050)
        assert before == package.read_bytes() and not world.exists()
        # Retain the same content-addressed filename while substituting different bytes.
        with package.open('wb') as corrupted:
            corrupted.write(before[:-1] + bytes([before[-1] ^ 1]))
        try:
            rejects(owner, 'asset.inspect', valid, -32050)
        finally:
            package.write_bytes(before)
        assert owner.call('asset.inspect', valid) == results[0]
    assert owner.transport.returncode == 0
    print(json.dumps({'asset': asset, 'clips': results}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if sys.flags.optimize:
        parser.error('Run without Python optimization.')
    binary = args.binary.resolve()
    if args.output:
        directory = args.output.resolve()
        directory.mkdir()
        verify(binary, directory)
    else:
        with tempfile.TemporaryDirectory(prefix='poima-channel-metadata-') as directory:
            verify(binary, Path(directory))


if __name__ == '__main__':
    main()
