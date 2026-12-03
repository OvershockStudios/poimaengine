#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Author and capture an original hillside rock placement exercise."""

import argparse
import base64
import hashlib
import json
import math
from pathlib import Path
import random
import struct
import subprocess
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/python'))
from poima_client import WorldClient, new_id


def uid(number):
    return f'{number:032x}'


def component(entity, kind, value):
    return dict(op='component.set', id=entity, type=kind, value=value)


def create(entity, name):
    return dict(op='entity.create', id=entity, name=name)


def transform(position, rotation=(0, 0, 0, 1), scale=(1, 1, 1)):
    return dict(position=position, rotation=rotation, scale=scale)


def write_json(path, content):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(content, stream, indent=2, allow_nan=False)
        stream.write('\n')


def height(x, z):
    rise = max(0, -z-4)/20
    hills = rise*rise*(2.3 + .7*math.sin(x*.4) + .6*math.cos((x+z)*.35))
    return .03*x - .015*z + hills


def write_ground(path):
    # Periodic color variation and seeded grain give the terrain a scale cue.
    size = 256
    random_color = random.Random(1409)
    rows = bytearray()
    for z in range(size):
        rows.append(0)
        for x in range(size):
            u, v = math.tau*x/size, math.tau*z/size
            variation = (.42*math.sin(6*u+7*v)*math.cos(9*v-3*u) +
                         .33*math.sin(14*u-11*v) + .25*random_color.uniform(-1, 1))
            rows.extend(round(channel+span*variation) for channel, span in ((104, 26), (113, 28), (74, 19)))

    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag+data))

    path.write_bytes(b'\x89PNG\r\n\x1a\n' +
                     chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 2, 0, 0, 0)) +
                     chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


def write_rock(path):
    # Each ring is clockwise in XZ, with an irregular waist and a chipped crown.
    feet = [(-.53, .155, -.33), (-.64, .167, .12), (-.36, .160, .40),
            (.28, .164, .38), (.62, .157, .13), (.54, .163, -.32), (.04, .155, -.43)]
    sides = [(-.76, .49, -.41), (-.83, .39, .17), (-.46, .42, .52),
             (.32, .44, .54), (.73, .45, .18), (.68, .36, -.43), (-.02, .46, -.52)]
    shoulders = [(-.50, .92, -.30), (-.59, .82, .16), (-.32, .86, .36),
                 (.25, .69, .39), (.55, .69, .16), (.50, .72, -.28), (-.01, .96, -.37)]
    points = [*feet, *sides, *shoulders, (-.17, 1.03, -.02), (0, .155, 0)]
    count = len(feet)
    triangles = []
    for i in range(count):
        j = (i+1) % count
        triangles.append((22, j, i))
        for base in (0, count):
            a, b = base+i, base+j
            c, d = a+count, b+count
            triangles.extend([(a, b, c), (b, d, c)])
        triangles.append((21, 2*count+i, 2*count+j))

    raw = b''.join(struct.pack('<3f', *points[vertex]) for triangle in triangles for vertex in triangle)
    write_json(path, dict(
        asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)],
        meshes=[dict(primitives=[dict(attributes=dict(POSITION=0), material=0)])],
        materials=[dict(pbrMetallicRoughness=dict(baseColorFactor=[.34,.32,.30,1],
                                                  metallicFactor=0, roughnessFactor=.94))],
        buffers=[dict(byteLength=len(raw),
                      uri='data:application/octet-stream;base64,'+base64.b64encode(raw).decode('ascii'))],
        bufferViews=[dict(buffer=0, byteOffset=0, byteLength=len(raw))],
        accessors=[dict(bufferView=0, componentType=5126, count=3*len(triangles), type='VEC3',
                        min=[min(axis) for axis in zip(*points)], max=[max(axis) for axis in zip(*points)])],
    ))
    return feet


def paths(args):
    binary, root = args.binary.resolve(strict=True), args.output.resolve()

    def native(path):
        if args.windows_interop:
            return subprocess.check_output(['wslpath', '-w', str(path)], text=True).strip()
        return str(path)

    return binary, root, native


def prepare(args):
    binary, root, native = paths(args)
    root.mkdir(parents=True)
    rock, ground, source = (root/name for name in ('quarried-rock.gltf', 'grass-and-grit.png', 'hillside.json'))
    contacts = write_rock(rock)
    write_ground(ground)
    recipe = dict(format='poima.terrain.heightfield', version=1, samples_x=65, samples_z=65,
                  tile_cells=32, origin_m=[-16, 0, -24], spacing_m=[.5, .5],
                  heights_m=[height(-16+x*.5, -24+z*.5) for z in range(65) for x in range(65)])
    write_json(source, recipe)
    world = root/'world.json'
    with WorldClient.open(binary, native(world), trace_directory=root/'authoring-wire') as client:
        source_input = dict(source=source.name)
        preview = client.call('world.terrain.inspect', source_input)
        cooked = client.call('world.terrain.cook', source_input | dict(expected_recipe_sha256=preview['recipe_sha256']))
        assert preview == cooked
        model = client.call('asset.import', dict(source=native(rock)))['asset']
        texture = client.call('asset.image.import', dict(source=native(ground), color_space='srgb'))['asset']
        operations = []
        support = []
        for index, tile in enumerate(cooked['tiles']):
            entity = uid(100+index)
            support.append(entity)
            operations.extend([
                create(entity, f"Hillside tile {tile['x']},{tile['z']}"),
                component(entity, 'StaticMesh', dict(asset=tile['asset'], primitive=tile['primitive'], visible=True)),
                component(entity, 'MeshCollider', dict(asset=tile['asset'], primitive=tile['primitive'],
                                                       friction=.6, restitution=0, surface='hillside')),
                component(entity, 'PbrTextures', dict(base_color=dict(asset=texture))),
                component(entity, 'PbrMaterial', dict(base_color=[.88,.88,.88], roughness=.94, metallic=0,
                                                       emissive=[0,0,0], double_sided=False)),
            ])
        target, control = uid(10), uid(11)
        for entity, title, x, z, shift, scale in (
                (target, 'Survey rock with an offset pivot', -4, .3, 0, (1,1,1)),
                (control, 'Seated reference rock', 4.5, -.1, -.164, (1.12,.91,.86))):
            operations.extend([
                create(entity, title),
                component(entity, 'Transform', transform([x,height(x,z)+shift,z], scale=scale)),
                component(entity, 'StaticMesh', dict(asset=model, primitive=0, visible=True)),
            ])
        for entity, name, x, z in ((uid(20), 'Survey rock contact view', -4, .3),
                                   (uid(21), 'Seated reference view', 4.5, -.1)):
            pitch = math.radians(-10)
            operations.extend([create(entity, name),
                component(entity, 'Transform', transform([x+.12,height(x,z)+.93,z+3.65],
                          [math.sin(pitch/2),0,0,math.cos(pitch/2)])),
                component(entity, 'Camera', dict(vertical_fov=42, near=.05, far=80))])
        sunlight = (.50, -.43, -.65)
        aim = (sunlight[1], -sunlight[0], 0, math.hypot(*sunlight)-sunlight[2])
        operations.extend([
            create(uid(30), 'Low afternoon sun'),
            component(uid(30), 'Transform', transform([0,0,0], [v/math.hypot(*aim) for v in aim])),
            component(uid(30), 'Light', dict(kind='directional', color=[1,.92,.78], intensity=2.4,
                      enabled=True, shadow=dict(enabled=True, distance=20, bias=.00016, normal_bias=.002))),
            create(uid(31), 'Open-sky fill'),
            component(uid(31), 'LightingEnvironment', dict(ambient=[.42,.45,.49], exposure=1,
                                                           shadow_resolution=2048)),
        ])
        transaction = client.call('world.transact', dict(base_revision=0, request_id=new_id(), ops=operations))
        assert transaction['committed'] and transaction['revision'] == 1
        assert client.call('session.close')['closed']
    (root/'before-world.json').write_bytes(world.read_bytes())
    targets = []
    for entity in (target, control):
        samples = [dict(name=f'foot {i}', role='contact', local=point, above_m=.25, below_m=.40,
                        max_clearance_m=.012 if entity == target else .045,
                        max_embed_m=.055, min_up_normal=.9)
                   for i, point in enumerate(contacts, 1)]
        targets.append(dict(entity=entity, policy='grounded', support_entities=support, samples=samples))
    write_json(root/'contact-plan.json', dict(format='poima.placement-audit-plan.v1', targets=targets))
    print(world)


def capture(args):
    binary, root, native = paths(args)
    output = root/args.label
    output.mkdir()
    result = {}
    with WorldClient.open(binary, native(root/'world.json'), trace_directory=output/'wire') as client:
        revision = client.call('world.inspect')['revision']
        session = new_id()
        started = client.call('runtime.start', dict(session_id=session, revision=revision))
        assert started['tick'] == 0
        try:
            for label, camera in (('survey-rock', uid(20)), ('seated-control', uid(21))):
                path = output/(label+'.bmp')
                report = client.call('runtime.capture', dict(session_id=session, tick=0, camera=camera,
                                     path=native(path), width=960, height=540, samples=1,
                                     gpu=args.gpu, capture_frames=1, reuse_renderer=True), timeout=90)
                assert report['capture_written'] and report['hardware'] and report['nvrhi_errors'] == 0
                assert report['tick'] == 0 and report['camera'] == camera and report['frames_presented'] == 1
                result[label] = dict(image_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), receipt=report)
        finally:
            client.call('runtime.capture.release', dict(session_id=session))
            client.call('runtime.stop', dict(session_id=session))
        assert client.call('session.close')['closed']
    with binary.open('rb') as stream:
        executable_sha256 = hashlib.file_digest(stream, 'sha256').hexdigest()
    write_json(output/'capture.json', dict(revision=revision, executable_sha256=executable_sha256, captures=result))
    print(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('prepare', 'capture'))
    parser.add_argument('binary', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--label', choices=('before', 'after'), default='before')
    parser.add_argument('--gpu', type=int, default=0)
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    if args.phase == 'prepare':
        prepare(args)
    else:
        capture(args)


if __name__ == '__main__':
    main()
