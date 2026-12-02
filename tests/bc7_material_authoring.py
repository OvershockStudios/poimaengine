#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify standalone BC7 material cook, dependency closure and detached export."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib

from gltf_fixture import glb
from texture_fixture import quad
from ui_image_contract import box, element
from world_particles_contract import transform


BC7_NOTICE = Path('share/poima/licenses/bc7enc/LICENSE')
BC7_NOTICE_SHA256 = 'b3e843763e8d3bdeb0f469ecd4107fc32b5fa27ebee1af10d2066bc339292800'


def write_png(path, width, height, translucent=False):
    def chunk(kind, payload):
        return (struct.pack('>I', len(payload)) + kind + payload +
                struct.pack('>I', zlib.crc32(kind + payload)))

    def row(c1, c2):
        half = width // 2
        return b'\0' + bytes(c1) * half + bytes(c2) * (width - half)

    compressor = zlib.compressobj()
    first = row((37, 183, 80, 254 if translucent else 255), (142, 67, 180, 255))
    last = row((159, 213, 37, 255), (210, 84, 23, 255))
    encoded = b''.join(compressor.compress(first if i < height // 2 else last) for i in range(height))
    encoded += compressor.flush()
    path.write_bytes(b'\x89PNG\r\n\x1a\n' +
                     chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)) +
                     chunk(b'IDAT', encoded) + chunk(b'IEND', b''))


def run(root, args):
    project = root / 'Authoring project'
    manifest = project / 'project.poimaproject'
    world = project / 'world.json'
    captured = []

    def native(path):
        if args.windows_interop:
            return subprocess.check_output(['wslpath', '-w', str(path.resolve())], text=True).strip()
        return str(path.resolve())

    def invoke(*params, requests=None, binary=None, cwd=None, failed=False):
        encoded = None if requests is None else ''.join(json.dumps(req) + '\n' for req in requests)
        executable = args.binary if binary is None else binary
        result = subprocess.run([str(executable.resolve()), *params], input=encoded, cwd=cwd,
                                capture_output=True, text=True, encoding='utf-8', timeout=180)
        captured.append(dict(params=list(params), executable=str(executable), requests=requests,
                             status=result.returncode, stdout=result.stdout, stderr=result.stderr))
        assert (result.returncode != 0) == failed, captured[-1]
        return result.stdout

    def rpc(method, params=None, error=None):
        requests = [dict(jsonrpc='2.0', id=1, method=method, params=params or {}),
                    dict(jsonrpc='2.0', id=2, method='session.close', params={})]
        lines = list(map(json.loads, invoke('world', '--project', native(manifest),
                                           requests=requests).splitlines()))
        assert len(lines) == 2 and lines[1]['result']['closed'] is True, lines
        if error is not None:
            assert lines[0]['error']['code'] == -32050 and error in lines[0]['error']['message'], lines
            return None
        return lines[0]['result']

    try:
        invoke('project', 'create', native(project), '--name', 'Synthetic BC7 material')
        before = world.read_bytes()
        describe = rpc('world.describe.select', {'methods': ['asset.image.import']})
        profile = describe['methods']['asset.image.import']
        assert profile['properties']['compression']['const'] == 'bc7_srgb', profile

        def image(path, **params):
            return rpc('asset.image.import', dict(source=native(path), color_space='srgb',
                                                   compression='bc7_srgb'), **params)

        small = root / 'Odd size source.png'
        write_png(small, 7, 5)
        odd = image(small)
        assert odd['mips'] == [dict(width=7, height=5, bytes=64), dict(width=3, height=2, bytes=16),
                               dict(width=1, height=1, bytes=16)], odd
        assert image(small) == odd
        rgba = rpc('asset.image.import', dict(source=native(small), color_space='srgb'))
        assert rgba['format'] == 'poima.image.v1' and rgba['mips'][0]['bytes'] == 140

        translucent = root / 'Translucent source.png'
        write_png(translucent, 7, 5, translucent=True)
        image(translucent, error='every source alpha texel to be 255')
        rpc('asset.image.cutout', dict(asset=odd['asset'], alpha_threshold=128), error='requires an RGBA8 source')
        rpc('asset.image.normal_variance', dict(asset=odd['asset']), error='requires an RGBA8 source')

        large = root / 'Synthetic four K.png'
        write_png(large, 4096, 4096)
        rpc('asset.image.import', dict(source=native(large), color_space='srgb'), error='dimension/pixel budget')
        cooked = image(large)
        assert cooked['format'] == 'poima.image.v4' and cooked['usage'] == 'opaque_base_color', cooked
        sizes = [4096 >> i for i in range(13)]
        assert cooked['mips'] == [dict(width=size, height=size, bytes=((size + 3) // 4) ** 2 * 16)
                                  for size in sizes]
        assert sum(level['bytes'] for level in cooked['mips']) == 22369648
        assert world.read_bytes() == before
        store = project / 'world.json.assets'
        package = store / (cooked['asset'] + '.pimage')
        content = package.read_bytes()
        assert hashlib.sha256(content).hexdigest() == cooked['asset'] and content.startswith(b'POIMAI04')
        header_bytes, block_bytes = struct.unpack('<II', content[8:16])
        assert block_bytes == 22369648 and len(content) == 16 + header_bytes + block_bytes
        for start in range(16 + header_bytes, len(content), 16):
            first = content[start]
            assert ((first & 3) == 2 or (first & 7) == 4 or
                    ((first & 0x7F) == 0x40 and int.from_bytes(content[start + 6:start + 9], 'little')
                     & 0x1FFFE == 0x1FFFE))

        corrupt = bytearray(content)
        corrupt[16 + header_bytes] = 0
        corrupt_id = hashlib.sha256(corrupt).hexdigest()
        corrupt_path = store / (corrupt_id + '.pimage')
        corrupt_path.write_bytes(corrupt)
        rpc('asset.image.inspect', dict(asset=corrupt_id), error='fully opaque alpha')
        corrupt_path.unlink()

        geometry = root / 'Synthetic UV geometry.glb'
        geometry.write_bytes(glb(*quad([], material={'pbrMetallicRoughness': {}})))
        model = rpc('asset.import', dict(source=native(geometry)))
        key = 'f' * 32
        def component(kind, value):
            return dict(op='component.set', id=key, type=kind, value=value)
        base = rpc('world.inspect')['revision']
        authored = rpc('world.transact', dict(base_revision=base, request_id='a' * 32, ops=[
            dict(op='entity.create', id=key, name='Compressed stone'),
            component('StaticMesh', dict(asset=model['asset'], primitive=0, visible=True)),
            component('PbrTextures', dict(base_color=dict(asset=cooked['asset']))) ]))
        assert authored['committed']
        authored_revision = authored['revision']
        unchanged = world.read_bytes()
        mesh_ref = dict(asset=model['asset'], primitive=0, visible=True)
        color_ref = dict(asset=cooked['asset'])
        wrong_slot = dict(emissive=color_ref)
        second = 'e' * 32

        def reject_edit(request, ops, reason):
            rpc('world.transact', dict(base_revision=authored_revision, request_id=f'{request:032x}',
                                       ops=ops), error=reason)
            assert world.read_bytes() == unchanged
            assert rpc('world.inspect')['revision'] == authored_revision

        slot_error = 'require an opaque PBR base color slot'
        reject_edit(100, [component('PbrTextures', wrong_slot)], slot_error)
        reject_edit(101, [component('PbrMaterial', dict(base_color=[1, 1, 1], emissive=[0, 0, 0],
                        metallic=0, roughness=1, double_sided=False, alpha_mode='mask'))],
                    'requires an opaque PBR material')
        reject_edit(102, [component('PbrTextures', dict(base_color=color_ref | dict(image=0)))],
                    'cannot use an embedded image index')
        reject_edit(103, [dict(op='entity.create', id=second, name='Must stay uncreated'),
                          dict(op='component.set', id=second, type='StaticMesh', value=mesh_ref),
                          dict(op='component.set', id=second, type='PbrTextures', value=wrong_slot),
                          component('PbrTextures', dict(base_color=dict(asset=rgba['asset'])))],
                    slot_error)

        template_components = dict(Transform=transform([0, 0, 0]), StaticMesh=mesh_ref, PbrTextures=wrong_slot)
        reject_edit(104, [dict(op='template.set', id=second, name='Invalid leaf',
                               components=template_components)], slot_error)
        reject_edit(105, [dict(op='template.set', id=second, name='Invalid tree', root=key, entities={
            key: dict(name='Invalid node', parent=None, components=template_components)})], slot_error)
        reject_edit(106, [element(906, None, 'label', box(0, 0, 40, 20),
                                  dict(image=dict(asset=cooked['asset']))) ], 'UI images require RGBA8')
        reject_edit(107, [component('ParticleEmitter', dict(spawn_space='world', simulation_space='world',
                        lifetime_ticks=8, size_m=.5, linear_rgb=[1, 1, 1],
                        burst=dict(action='sprite-burst', count=1), sprite=dict(texture=cooked['asset'])))],
                    'Particle sprites require RGBA8')
        reject_edit(108, [component('StaticMesh', mesh_ref | dict(surface_layer=dict(
                        base_color=cooked['asset'], orm=rgba['asset'], tile_mm=1000)))],
                    'Surface layer images require RGBA8')
        reject_edit(109, [component('StaticMesh', mesh_ref | dict(displacement=dict(
                        texture=cooked['asset'], height_m=.1, tile_mm=1000, axis='y')))],
                    'Displacement requires a linear height texture')

        reject_edit(110, [dict(op='surface_mark.profile.set', id=second, mask=cooked['asset'])],
                    'requires a linear .pimage')

        # Edit history belongs to this owner. Verify each intermediate
        # dependency closure before closing it, then reopen the final state.
        fallback_ops = [component('PbrTextures', dict(base_color=dict(asset=rgba['asset'])))]
        recovery_ops = [component('PbrTextures', dict(base_color=color_ref))]
        history_calls = [
            ('world.transact', dict(base_revision=authored_revision, request_id='d' * 32, ops=fallback_ops)),
            ('world.dependencies', {}),
            ('world.undo', dict(base_revision=authored_revision + 1, request_id='e' * 32)),
            ('world.dependencies', {}),
            ('world.redo', dict(base_revision=authored_revision + 2, request_id='1' * 32)),
            ('world.dependencies', {}),
            ('world.transact', dict(base_revision=authored_revision + 3, request_id='2' * 32, ops=recovery_ops)),
            ('session.close', {}),
        ]
        requests = [dict(jsonrpc='2.0', id=i, method=method, params=params)
                    for i, (method, params) in enumerate(history_calls, 1)]
        replies = list(map(json.loads, invoke('world', '--project', native(manifest),
                                              requests=requests).splitlines()))
        assert [line['id'] for line in replies] == list(range(1, 9)), replies
        rows = [line['result'] for line in replies]
        assert all(rows[i]['committed'] and rows[i]['revision'] == authored_revision + i // 2 + 1
                   for i in (0, 2, 4, 6)), rows
        assert [rows[i].get('needs_bc7_material_images', False) for i in (1, 3, 5)] == [False, True, False]
        assert rows[-1]['closed'] is True
        deps = rpc('world.dependencies')
        assert deps['needs_bc7_material_images'] is True
        assert {asset['sha256'] for asset in deps['assets']} == {model['asset'], cooked['asset']}

        def inspect(kind, path, **kwargs):
            reply = json.loads(invoke(kind, 'inspect', native(path), **kwargs))
            assert reply['status'] == 'ok', reply
            return reply['result']

        fallback = rpc('world.transact', dict(base_revision=rows[6]['revision'],
                                              request_id='3' * 32, ops=fallback_ops))
        assert fallback['committed'], fallback
        legacy_project = inspect('project', manifest)
        assert 'needs_bc7_material_images' not in legacy_project, legacy_project
        legacy = root / 'Legacy RGBA export'
        invoke('project', 'build', native(manifest), '--output', native(legacy),
               '--runtime', native(args.runtime_root))
        legacy_manifest = legacy / 'game.json'
        legacy_executable = legacy / json.loads(legacy_manifest.read_bytes())['engine']['executable']
        legacy_info = inspect('game', legacy_manifest, binary=legacy_executable, cwd=legacy)
        assert 'needs_bc7_material_images' not in legacy_info, legacy_info
        assert 'needs_model_vertex_colors' not in legacy_info, legacy_info
        legacy_images = list(legacy.rglob('*.pimage'))
        assert len(legacy_images) == 1 and legacy_images[0].read_bytes().startswith(b'POIMAI01')

        colored_doc, colored_bytes = quad([], material={'pbrMetallicRoughness': {}})
        colors = struct.pack('<16f', *([.2, .6, .3, 1.0] * 4))
        colored_doc['bufferViews'].append(dict(buffer=0, byteOffset=len(colored_bytes),
                                               byteLength=len(colors)))
        colored_doc['accessors'].append(dict(bufferView=2, componentType=5126, count=4, type='VEC4'))
        colored_doc['meshes'][0]['primitives'][0]['attributes']['COLOR_0'] = 4
        colored_doc['buffers'][0]['byteLength'] += len(colors)
        colored_geometry = root / 'Synthetic colored UV geometry.glb'
        colored_geometry.write_bytes(glb(colored_doc, colored_bytes + colors))
        colored_model = rpc('asset.import', dict(source=native(colored_geometry), vertex_colors='preserve'))
        assert colored_model['format'] == 'poima.model.v6', colored_model
        saved = rpc('world.transact', dict(base_revision=fallback['revision'], request_id='4' * 32, ops=recovery_ops + [
            component('StaticMesh', mesh_ref | dict(asset=colored_model['asset']))]))
        assert saved['committed'], saved
        combined_info = inspect('project', manifest)
        assert combined_info['needs_bc7_material_images'] is True, combined_info
        assert combined_info['needs_model_vertex_colors'] is True, combined_info

        for source in (small, translucent, large, geometry, colored_geometry):
            source.unlink()
        assert rpc('asset.image.inspect', dict(asset=cooked['asset'])) == cooked
        assert rpc('entity.material', dict(id=key))['id'] == key

        output = root / 'Packaged game'
        old = root / 'Old profile'
        old.mkdir()
        descriptor = json.loads((args.runtime_root / 'runtime.json').read_bytes())
        assert descriptor['features'].pop('bc7_material_images') is True
        (old / 'runtime.json').write_text(json.dumps(descriptor), encoding='utf-8')
        build = ('project', 'build', native(manifest), '--output', native(output))
        rejected = invoke(*build, '--runtime', native(old), failed=True)
        assert 'BC7 material images require a compatible runtime' in rejected and not output.exists()
        invoke(*build, '--runtime', native(args.runtime_root))
        moved = root / 'Relocated runtime export'
        output.rename(moved)
        project.rename(root / 'Detached authoring project')
        assert not project.exists()
        standalone = moved / 'runtime' / descriptor['executable']
        installed_notice = (args.runtime_root / BC7_NOTICE).read_bytes()
        bundle_notice = ('runtime' / BC7_NOTICE).as_posix()
        assert hashlib.sha256(installed_notice).hexdigest() == BC7_NOTICE_SHA256
        assert (moved / bundle_notice).read_bytes() == installed_notice
        inventory = json.loads((moved / 'game.json').read_bytes())['files']
        assert dict(path=bundle_notice, role='runtime', size=len(installed_notice),
                    sha256=BC7_NOTICE_SHA256) in inventory
        frozen = list(moved.rglob('*.pimage'))
        assert len(frozen) == 1 and frozen[0].read_bytes() == content
        assert not list(moved.rglob('*.png')) and not list(moved.rglob('*.glb'))
        game_info = inspect('game', moved / 'game.json', binary=standalone, cwd=moved)
        assert game_info['needs_bc7_material_images'] is True, game_info
        assert game_info['needs_model_vertex_colors'] is True, game_info
        print(json.dumps(dict(asset=cooked['asset'], mips=len(cooked['mips']), payload_bytes=block_bytes,
                              package_bytes=len(content), notice_sha256=BC7_NOTICE_SHA256,
                              source_free_relocated_inspection=True)))
    finally:
        (root / 'wire.json').write_text(json.dumps(captured, indent=2), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--runtime-root', required=True, type=Path)
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output:
        args.output.mkdir()
        run(args.output, args)
    else:
        with tempfile.TemporaryDirectory(prefix='poima-bc7-authoring-') as root:
            run(Path(root), args)


if __name__ == '__main__':
    main()
