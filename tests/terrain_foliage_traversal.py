#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Author a 640 × 384 m rigid terrain traversal, then optionally sample it on Windows.

Use "author POIMA OUTPUT" to create a new workload and run headless collision
and route checks. Use "capture POIMA OUTPUT --gpu N" with the same authored
output to sample a fresh retained renderer. For an eager/deferred comparison,
capture with each binary against the same authored output. Under WSL, use an
output directory on a Windows drive and add --windows-interop to both phases.
The sampled fixed-tick route and capture timings measure preparation and
uploads, with no claim about continuously presented gameplay cadence.
"""

import argparse
from collections import Counter
import json
import math
from pathlib import Path
import struct
import subprocess
import time
from uuid import uuid4

from gltf_fixture import glb, sphere
from retained_capture import WorldClient
from world_particles_contract import component, transform
from world_terrain_contract import encode, file_hash, success, uid


CARRIER, CAMERA = uid(20), uid(21)
TILE_COLUMNS, TILE_ROWS, TILE_CELLS = 10, 6, 32
SPACING = 2
LOD_LEVELS = [dict(stride=4, min_distance_m=36), dict(stride=8, min_distance_m=68)]
LENS = dict(vertical_fov=58, near=.1, far=112)
CAMERA_TILT = [-.5, 0, 0, math.sqrt(.75)]
STARTS = list(range(96, 545, 64))
ROUTE = [('a-cold', 96), ('a-warm', 96)]
ROUTE += [(f'outbound-{x}', x) for x in STARTS[1:-1]]
ROUTE += [('b-first', 544), ('b-warm', 544)]
ROUTE += [(f'return-{x}', x) for x in reversed(STARTS[1:-1])]
ROUTE += [('a-revisit', 96)]
UPLOAD_PREFIX = 'renderer.asset_upload_'
UPLOAD_FIELDS = ('batches', 'meshes', 'textures', 'payload_bytes')


def position(x):
    return [x, 34, 198]


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def terrain_recipe():
    nx = TILE_COLUMNS * TILE_CELLS + 1
    nz = TILE_ROWS * TILE_CELLS + 1
    heights = []
    for z in range(nz):
        for x in range(nx):
            hill = 7 + 2.8 * math.sin(x / 15) + 2.1 * math.cos((z + x / 3) / 11)
            relief = 1.2 * math.sin((x + z) / 5) * math.cos(z / 8)
            heights.append(round(hill + relief, 4))
    return dict(format='poima.terrain.heightfield', version=2, samples_x=nx, samples_z=nz,
                tile_cells=TILE_CELLS, origin_m=[0, 0, 0], spacing_m=[SPACING] * 2,
                heights_m=heights, lods=LOD_LEVELS)


def plant_model(stand, species):
    """Vegetation proxies with a grounded pivot and distinct rigid geometry per stand."""
    doc, raw = sphere(rings=14 + species * 3, segments=20 + species * 4)
    radius = 1.15 + .34 * species + .025 * stand
    half_height = 1.5 + .72 * species + .05 * stand
    blob = bytearray(raw)
    for offset in range(0, doc['bufferViews'][0]['byteLength'], 24):
        x, y, z, nx, ny, nz = struct.unpack_from('<6f', raw, offset)
        normal = (nx / radius, ny / half_height, nz / radius)
        length = math.hypot(*normal)
        struct.pack_into('<6f', blob, offset, x * radius, (y + 1) * half_height, z * radius,
                         *(value / length for value in normal))
    doc['accessors'][0].update(min=[-radius, 0, -radius], max=[radius, 2 * half_height, radius])
    doc['materials'] = [dict(pbrMetallicRoughness=dict(
        baseColorFactor=[.07 + .015 * species, .25 + .007 * stand, .072, 1],
        metallicFactor=0, roughnessFactor=.8))]
    return glb(doc, bytes(blob)), doc['accessors'][2]['count'] // 3


class Traversal:
    def __init__(self, args):
        self.args = args
        self.root = args.output.resolve()
        self.binary = args.binary.resolve(strict=True)
        self.project = self.root / 'project'
        self.manifest = self.project / 'project.poimaproject'

    def native(self, path):
        if self.args.windows_interop:
            return subprocess.check_output(['wslpath', '-w', str(path)], text=True).strip()
        return str(path)

    def owner(self, trace):
        return WorldClient.open(self.binary, project=self.native(self.manifest), cwd=self.root,
                                trace_directory=trace, trace_limit_bytes=32 * 1024 * 1024)

    def transact(self, client, revision, operations):
        for start in range(0, len(operations), 240):
            result = client.call('world.transact', dict(base_revision=revision, request_id=uuid4().hex,
                                 ops=operations[start:start + 240]), timeout=60)
            assert result['committed'] and result['revision'] == revision + 1, result
            revision = result['revision']
        return revision

    def author_terrain(self, client):
        path = self.project / 'traversal-heightfield.json'
        path.write_text(encode(terrain_recipe()) + '\n', encoding='utf-8')
        plan = client.call('world.terrain.inspect', dict(source=path.name), timeout=60)
        cooked = client.call('world.terrain.cook', dict(
            source=path.name, expected_recipe_sha256=plan['recipe_sha256']), timeout=60)
        assert cooked == plan
        assert (plan['tiles_x'], plan['tiles_z']) == (TILE_COLUMNS, TILE_ROWS)
        tiles = plan['tiles']
        assert len({tile['asset'] for tile in tiles}) == TILE_COLUMNS * TILE_ROWS
        operations = []
        for index, tile in enumerate(tiles):
            entity = uid(100 + index)
            operations.extend([
                dict(op='entity.create', id=entity, name=f"Terrain {tile['x']},{tile['z']}"),
                component(entity, 'StaticMesh', tile['static_mesh']),
                component(entity, 'MeshCollider', dict(asset=tile['asset'], primitive=0,
                                                        friction=.5, restitution=0)),
            ])
        return plan, operations

    def author_stands(self, client, digest, revision):
        operations, stands, witnesses = [], [], []
        for stand, center in enumerate(STARTS):
            assets, triangles = [], {}
            for species in range(3):
                data, count = plant_model(stand, species)
                path = self.project / f'foliage-{stand}-{species}.glb'
                path.write_bytes(data)
                asset = client.call('asset.import', dict(source=self.native(path)))['asset']
                assets.append(asset)
                triangles[asset] = count

            scatter = dict(patch_key=f'{stand + 1:016x}', seed=f'{0xFE10 + stand:016x}',
                           origin_m=[center - 22.5, 164], grid=[18, 12], cell_size_m=2.5,
                           density=.78, minimum_spacing_m=1.25,
                           species=[dict(id=i + 1, weight=4 - i, slope_degrees=[0, 45],
                                         uniform_scale=[.68, 1.24],
                                         variants=[dict(asset=asset, primitive=0)])
                                    for i, asset in enumerate(assets)],
                           exclude_rectangles_m=[[center - 24, 176, center + 24, 180]])
            params = dict(terrain=dict(source='traversal-heightfield.json'),
                          expected_terrain_recipe_sha256=digest, scatter=scatter, limit=64)
            page = client.call('world.foliage.plan', params)
            summary = {key: page[key] for key in ('plan_sha256', 'counts', 'revision')}
            rows = page['placements']
            while page['next_offset'] is not None:
                page = client.call('world.foliage.plan', params | dict(
                    offset=page['next_offset'], expected_plan_sha256=summary['plan_sha256']))
                assert all(page[key] == value for key, value in summary.items()), page
                rows += page['placements']
            assert summary['revision'] == revision and summary['counts']['placed'] == len(rows)
            assert 100 <= len(rows) < 216, summary
            assert len({row['key'] for row in rows}) == len(rows)
            variants = Counter(row['static_mesh']['asset'] for row in rows)
            assert set(variants) == set(assets), variants
            witnesses.append(rows[len(rows) // 2]['transform']['position'])
            mapping = {}
            for index, row in enumerate(rows):
                entity = uid(1000 + 256 * stand + index)
                mapping[row['key']] = entity
                operations.extend([
                    dict(op='entity.create', id=entity, name=f'Stand {stand} plant {index}'),
                    component(entity, 'Transform', row['transform']),
                    component(entity, 'StaticMesh', row['static_mesh']),
                ])
            stands.append(summary | dict(scatter=scatter, entities=mapping, instances_by_asset=variants,
                                         triangles_by_asset=triangles))
        assert len({asset for stand in stands for asset in stand['instances_by_asset']}) == 3 * len(STARTS)
        return stands, operations, witnesses

    def mount(self, client, revision):
        session = uuid4().hex
        started = client.call('runtime.start', dict(session_id=session, revision=revision), timeout=60)
        assert started['started'] and started['tick'] == 0, started
        return session

    def traverse(self, client, session, render=None):
        tick, previous = 0, STARTS[0]
        reports = []
        for label, x in ROUTE:
            if x != previous:
                ticks = 48
                result = client.call('runtime.step', dict(session_id=session, request_id=uuid4().hex,
                    expected_tick=tick, ticks=ticks, motions=[dict(entity=CARRIER,
                        position=position(x), rotation=[0, 0, 0, 1], duration_ticks=ticks)]), timeout=60)
                tick += ticks
                assert result['tick'] == tick, result
            observed = client.call('runtime.entity', dict(session_id=session, tick=tick, id=CAMERA))
            matrix = observed['world_matrix']
            assert all(math.isclose(actual, expected, rel_tol=0, abs_tol=1e-4)
                       for actual, expected in zip(matrix[12:15], position(x), strict=True)), observed
            row = dict(label=label, tick=tick, camera_world=matrix)
            if render:
                row.update(render(label, tick, matrix))
            reports.append(row)
            previous = x
        return reports

    def author(self):
        self.root.mkdir(parents=True)
        command = [str(self.binary), 'project', 'create', self.native(self.project),
                   '--name', 'Terrain and foliage traversal']
        create = subprocess.run(command, capture_output=True, text=True, check=True, timeout=60)
        success(json.loads(create.stdout))
        with self.owner(self.root / 'author-wire') as client:
            revision = client.call('world.inspect')['revision']
            plan, tiles = self.author_terrain(client)
            stands, plants, witnesses = self.author_stands(client, plan['recipe_sha256'], revision)
            operations = [
                dict(op='component.remove', id=uid(1), type='MeshRenderer'),
                dict(op='component.remove', id=uid(1), type='BoxCollider'),
                dict(op='entity.create', id=CARRIER, name='Traversal camera carrier'),
                component(CARRIER, 'Transform', transform(position(STARTS[0]))),
                component(CARRIER, 'BoxCollider', dict(half_extents=[.1] * 3, motion='kinematic',
                                                       mass=1, friction=0, restitution=0)),
                dict(op='entity.create', id=CAMERA, parent=CARRIER, name='Traversal camera'),
                component(CAMERA, 'Transform', transform([0, 0, 0], CAMERA_TILT)),
                component(CAMERA, 'Camera', LENS),
            ]
            revision = self.transact(client, revision, operations + tiles + plants)
            dependencies = client.call('world.dependencies')
            assets = {tile['asset'] for tile in plan['tiles']}
            assets.update(asset for stand in stands for asset in stand['instances_by_asset'])
            assert {item['sha256'] for item in dependencies['assets']} == assets, dependencies
            assert dependencies['revision'] == revision and dependencies['needs_mesh_lod_anchor'], dependencies
            session = self.mount(client, revision)
            contacts = []
            for x, y, z in witnesses:
                ray = client.call('runtime.raycast', dict(session_id=session, tick=0,
                    origin=[x, y + 2, z], direction=[0, -1, 0], distance=4))
                hit = ray['hit']
                assert hit and hit['entity'] in {op['id'] for op in tiles}, ray
                assert math.isclose(hit['position'][1], y, abs_tol=1e-4), (hit, y)
                contacts.append(hit)
            route = self.traverse(client, session)
            client.call('runtime.stop', dict(session_id=session))
            assert client.call('session.close')['closed']
        terrain_triangles = [sum(tile['triangles'] for tile in plan['tiles'])]
        terrain_triangles += [sum(tile['lod_tiers'][i]['triangles'] for tile in plan['tiles'])
                              for i in range(len(LOD_LEVELS))]
        triangle_instances = sum(count * stand['triangles_by_asset'][asset] for stand in stands
                                 for asset, count in stand['instances_by_asset'].items())
        write_json(self.root / 'workload.json', dict(
            format='poima.terrain-foliage-traversal.v1', revision=revision, lens=LENS,
            binary_sha256=file_hash(self.binary), harness_sha256=file_hash(Path(__file__)),
            terrain=plan, terrain_triangles_by_tier=terrain_triangles,
            foliage_instances=len(plants) // 3, foliage_triangle_instances=triangle_instances,
            stands=stands, contacts=contacts, route=route, dependencies=dependencies))

    def capture(self):
        authored = json.loads((self.root / 'workload.json').read_bytes())
        run = self.root / f'capture-gpu{self.args.gpu}-{self.args.lighting_path}-{uuid4().hex[:8]}'
        run.mkdir()
        print(run, flush=True)
        with self.owner(run / 'wire') as client:
            current = client.call('world.dependencies')
            assert current == authored['dependencies'], current
            session = self.mount(client, authored['revision'])
            previous_profile = None

            def render(label, tick, matrix):
                nonlocal previous_profile
                profile = uuid4().hex
                client.call('profiler.start', dict(capture_id=profile,
                            expected_capture_id=previous_profile, capacity=8192))
                target = run / f'{label}.bmp'
                start = time.perf_counter()
                report = client.call('runtime.capture', dict(session_id=session, tick=tick,
                    camera=CAMERA, path=self.native(target), width=960, height=540, samples=1,
                    gpu=self.args.gpu, lighting_path=self.args.lighting_path, capture_frames=1,
                    culling=True, profile=True, reuse_renderer=True), timeout=90)
                wall_s = time.perf_counter() - start
                previous_profile = profile
                stopped = client.call('profiler.stop', dict(capture_id=profile))
                assert stopped['dropped'] == stopped['open'] == 0, stopped
                counters, upload_ns, offset = dict.fromkeys(UPLOAD_FIELDS, 0), 0, 0
                while offset is not None:
                    page = client.call('profiler.events', dict(capture_id=profile, offset=offset, limit=1024))
                    for event in page['events']:
                        name = event['name']
                        if event['kind'] == 'counter' and name.startswith(UPLOAD_PREFIX):
                            metric = name.removeprefix(UPLOAD_PREFIX)
                            if metric in counters:
                                counters[metric] += event['value']
                        if event['kind'] == 'cpu' and name == 'renderer.asset_upload':
                            upload_ns += event['duration_ns']
                    offset = page['next_offset']
                assert report['hardware'] and report['capture_written'] and report['nvrhi_errors'] == 0, report
                assert report['tick'] == tick and report['frames_presented'] == 1, report
                assert report['camera_world'] == matrix, report
                assert report['renderer_reused'] is (label != 'a-cold'), report
                row = dict(image_sha256=file_hash(target), wall_s=wall_s, profile_id=profile,
                           upload_counters=counters, upload_cpu_ns=upload_ns, report=report)
                write_json(run / f'{label}.json', row)
                return row

            route = self.traverse(client, session, render)
            assert client.call('runtime.capture.release', dict(session_id=session))['released']
            client.call('runtime.stop', dict(session_id=session))
            assert client.call('session.close')['closed']
        assert [dict(label=row['label'], tick=row['tick'], camera_world=row['camera_world']) for row in route] == authored['route']
        by_label = {row['label']: row for row in route}
        for matching in (('a-cold', 'a-warm', 'a-revisit'), ('b-first', 'b-warm')):
            assert len({by_label[label]['image_sha256'] for label in matching}) == 1, matching
        assert by_label['a-cold']['image_sha256'] != by_label['b-first']['image_sha256']
        stderr = (run / 'wire' / 'stderr.log').read_text(encoding='utf-8')
        assert not any(marker in stderr for marker in ('VUID-', 'Validation Error', 'SYNC-HAZARD')), stderr
        write_json(run / 'evidence.json', dict(format=authored['format'], route=route,
            gpu=self.args.gpu, lighting_path=self.args.lighting_path, binary_sha256=file_hash(self.binary),
            workload_sha256=file_hash(self.root / 'workload.json')))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('author', 'capture'))
    parser.add_argument('binary', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--gpu', type=int, default=0)
    parser.add_argument('--lighting-path', choices=('forward', 'deferred'), default='forward')
    args = parser.parse_args()
    if not __debug__ or not 0 <= args.gpu <= 4095:
        parser.error('Run with assertions enabled and a GPU index between 0 and 4095.')
    fixture = Traversal(args)
    if args.phase == 'author':
        fixture.author()
    else:
        fixture.capture()


if __name__ == '__main__':
    main()
