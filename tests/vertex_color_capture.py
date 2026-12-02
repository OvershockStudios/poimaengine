#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Capture rigid linear vertex color and cutout shadows from relocated exports."""

import argparse
import json
import math
from pathlib import Path
import struct
import tempfile
import traceback

from foliage_motion_capture import FoliageCapture, LENS, LIGHT_TRAVEL, PITCH
from gltf_fixture import glb
from world_particles_contract import component, transform
from world_terrain_contract import CAPTURE_SIZE, projection, success, tree_hashes, uid


LEFT, RIGHT, FLOOR, CAMERA = map(uid, range(8730, 8734))
EYE = (0, 3.15, 7)
ORIGINS = {LEFT: -1.3, RIGHT: 1.2}
MATERIAL = dict(base_color=[.8]*3, roughness=.85, metallic=0, emissive=[0]*3,
                double_sided=True, alpha_mode='mask', alpha_cutoff=.5)


def cards(color):
    """Each model has two perpendicular vanes and either RGBA or no color stream."""
    vertices = []
    normals = []
    for x, z in ((1, 0), (0, 1)):
        corners = [(-.55*x, .05, -.55*z), (.55*x, .05, .55*z),
                   (.55*x, 1.95, .55*z), (-.55*x, 1.95, -.55*z)]
        for index in (0, 1, 2, 0, 2, 3):
            vertices.append(corners[index])
            normals.append((-z, 0, x))
    streams = dict(POSITION=vertices, NORMAL=normals)
    if color is not None:
        streams['COLOR_0'] = [color]*len(vertices)
    raw = bytearray()
    views, accessors, attrs = [], [], {}
    for name, values in streams.items():
        dimensions = len(values[0])
        payload = b''.join(struct.pack('<'+'f'*dimensions, *v) for v in values)
        views.append(dict(buffer=0, byteOffset=len(raw), byteLength=len(payload)))
        attrs[name] = len(accessors)
        accessor = dict(bufferView=len(views)-1, componentType=5126, count=len(values),
                        type=f'VEC{dimensions}')
        if name == 'POSITION':
            accessor.update(min=[-.55,.05,-.55], max=[.55,1.95,.55])
        accessors.append(accessor)
        raw.extend(payload)
    doc = dict(asset=dict(version='2.0'), buffers=[dict(byteLength=len(raw))],
               bufferViews=views, accessors=accessors,
               meshes=[dict(primitives=[dict(attributes=attrs)])],
               nodes=[dict(mesh=0)], scenes=[dict(nodes=[0])], scene=0)
    return glb(doc, bytes(raw))


class Capture(FoliageCapture):
    def import_cards(self, name, color):
        source = self.project/(name+'.glb')
        source.write_bytes(cards(color))
        params = dict(source=self.native(source))
        if color is not None:
            params['vertex_colors'] = 'preserve'
        imported = self.world_call('asset.import', **params)
        assert imported['format'] == ('poima.model.v6' if color else 'poima.static-model.v3')
        return imported['asset']

    @staticmethod
    def mesh_binding(entity, asset):
        return component(entity, 'StaticMesh', dict(asset=asset, primitive=0, visible=True,
                                                   cast_shadows=True, receive_shadows=False))

    def author(self):
        success(json.loads(self.cli('project', 'create', self.native(self.project), '--name', 'Vertex Colors')))
        plain = self.import_cards('no-color', None)
        red = self.import_cards('red-coverage', (1., .03, .03, 1.))
        clear = self.import_cards('no-coverage', (.03, 1., .03, 0.))
        aim = (LIGHT_TRAVEL[1], -LIGHT_TRAVEL[0], 0, math.hypot(*LIGHT_TRAVEL)-LIGHT_TRAVEL[2])
        rotation = [v/math.hypot(*aim) for v in aim]
        ops = [dict(op='component.remove', id=uid(1), type='MeshRenderer'),
               component(uid(4), 'LightingEnvironment', dict(ambient=[.05]*3, exposure=1,
                   shadow_resolution=2048, shadow_filter='pcf3_point')),
               component(uid(5), 'Transform', transform([0,6,0], rotation)),
               component(uid(5), 'Light', dict(kind='directional', color=[1]*3, intensity=3, enabled=True,
                   shadow=dict(enabled=True, near=.05, distance=24, bias=.0002, normal_bias=.001))),
               dict(op='entity.create', id=FLOOR, name='Receiver'),
               component(FLOOR, 'Transform', transform([0,-.1,0]) | dict(scale=[15,.2,15])),
               component(FLOOR, 'MeshRenderer', dict(primitive='box', albedo=[.65]*3, visible=True,
                   cast_shadows=False, receive_shadows=True)),
               component(FLOOR, 'PbrMaterial', dict(base_color=[.65]*3, roughness=.85, metallic=0,
                   emissive=[0]*3, double_sided=False)),
               dict(op='entity.create', id=CAMERA, name='Test Camera'),
               component(CAMERA, 'Transform', transform(list(EYE), [math.sin(PITCH/2),0,0,math.cos(PITCH/2)])),
               component(CAMERA, 'Camera', LENS)]
        for entity, x in ORIGINS.items():
            ops.extend([dict(op='entity.create', id=entity, name=entity),
                        component(entity, 'Transform', transform([x,0,0])),
                        self.mesh_binding(entity, plain), component(entity, 'PbrMaterial', MATERIAL)])
        base = self.transact(self.world_call('world.inspect')['revision'], 8740, ops)
        baseline = self.bundle_variant('plain', False)
        active = self.transact(base, 8741, [self.mesh_binding(LEFT, red), self.mesh_binding(RIGHT, clear)])
        return (baseline, base), (self.bundle_variant('colors', True), active)

    def bundle_variant(self, label, colored):
        info = success(json.loads(self.cli('project', 'inspect', self.native(self.manifest))))
        assert info.get('needs_model_vertex_colors', False) is colored, info
        original, moved = self.root/(label+' export'), self.root/(label+' relocated')
        success(json.loads(self.cli('project', 'build', self.native(self.manifest), '--output',
                                   self.native(original), '--runtime', self.native(self.args.runtime_root))))
        original.rename(moved)
        models = list(moved.rglob('*.pmodel'))
        assert len(models)==(2 if colored else 1), models
        assert all((p.read_bytes()[:8]==b'POIMAM06') is colored for p in models)
        assert not original.exists() and not list(moved.rglob('*.glb'))
        game = moved/'game.json'
        executable = moved/json.loads(game.read_bytes())['engine']['executable']
        info = success(json.loads(self.cli('game', 'inspect', self.native(game), executable=executable)))
        assert info.get('needs_model_vertex_colors', False) is colored, info
        return game

    def capture_variant(self, game, revision, label):
        saves = self.root/(label+' saves')
        saves.mkdir()
        with self.owner(label, game=game, saves=saves) as (client, _):
            session = self.initialize(client, revision, None, saves, game)
            matrix = client.call('runtime.entity', dict(session_id=session, tick=0, id=CAMERA))['world_matrix']
            travel_x, _, travel_z = LIGHT_TRAVEL
            points = dict(left_face=(ORIGINS[LEFT]-.2, 1.1, 0), right_face=(ORIGINS[RIGHT]-.2, 1.1, 0),
                          left_shadow=(ORIGINS[LEFT]+travel_x, 0, travel_z),
                          right_shadow=(ORIGINS[RIGHT]+travel_x, 0, travel_z))
            probes = [dict(zip(('x','y'), map(math.floor, projection(matrix, LENS, p)))) for p in points.values()]
            width, height = CAPTURE_SIZE
            receipt = client.call('runtime.capture', dict(session_id=session, tick=0, structure_revision=0,
                camera=CAMERA, path=self.native(self.root/(label+'.bmp')), width=width, height=height,
                gpu=self.args.gpu, samples=1, lighting_path=self.args.lighting_path,
                reconstruction='none', capture_frames=2, scene_product_probes=probes))
            assert receipt['hardware'] and receipt['capture_written'] and receipt['frames_presented']>0, receipt
            assert receipt['nvrhi_errors']==0, receipt
            info = receipt['render_diagnostics']
            assert info['lighting_path']==self.args.lighting_path and info['last_draws']['shadow_draws']>=2, info
            return dict(zip(points, info['scene_products']['probes'], strict=True))

    def run(self):
        (baseline, base), (active, revision) = self.author()
        detached = self.root/'Detached Vertex Color Source'
        self.project.rename(detached)
        source_inventory = tree_hashes(detached)
        bundles = {game: tree_hashes(game.parent) for game in (baseline, active)}
        before = self.capture_variant(baseline, base, 'plain')
        after = self.capture_variant(active, revision, 'colors')
        self.measurements.update(baseline=before, colored=after)
        assert not self.project.exists() and tree_hashes(detached)==source_inventory
        assert all(tree_hashes(game.parent)==inventory for game, inventory in bundles.items())
        for name in ('left_face','left_shadow'):
            assert abs(before[name]['depth']-after[name]['depth'])<.0001, (name,before,after)
        neutral = before['left_face']['raw_hdr']
        tinted = after['left_face']['raw_hdr']
        assert max(neutral)-min(neutral)<.01 and min(neutral)>.01, neutral
        assert tinted[0]>5*max(tinted[1:]) and abs(tinted[0]-neutral[0])<.02, (neutral,tinted)
        assert abs(before['right_face']['depth']-after['right_face']['depth'])>.001, (before,after)
        assert max(after['left_shadow']['raw_hdr']) < .45*min(after['right_shadow']['raw_hdr']), after
        assert max(before['right_shadow']['raw_hdr']) < .45*min(after['right_shadow']['raw_hdr']), (before,after)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--runtime-root', type=Path, required=True)
    parser.add_argument('--gpu', type=int, required=True)
    parser.add_argument('--lighting-path', choices=('forward','deferred'), required=True)
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--output-root', type=Path, default=Path(tempfile.gettempdir()))
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    root = Path(tempfile.mkdtemp(prefix='poima-vertex-color-capture-', dir=args.output_root))
    test = Capture(args,root)
    try:
        test.run()
    except Exception:
        test.measurements['error'] = traceback.format_exc()
        raise
    finally:
        (root/'evidence.json').write_text(json.dumps(dict(measurements=test.measurements, calls=test.calls), indent=2))
        print(root)


if __name__ == '__main__':
    main()
