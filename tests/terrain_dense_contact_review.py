#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check sampled coverage on a dense rock against native terrain and an independent oracle."""

import argparse
import math
from pathlib import Path

from ground_placements_contract import (
    WorldClient, component, invoke, native, new_id, pose, save, uid,
)
from terrain_contact_plan import write_mesh


SIDE = 25
GRID = 17
SPACING = .5
ORIGIN = -4
PROPS = (
    (10, 'Rock above a terrain depression', (-2.1, 0, -1.1), (1, 1, 1)),
    (11, 'Rock overhanging the terrain edge', (2.5, .16, .9), (1.15, 1.05, .8)),
    (12, 'Rock on intact ground', (-2.28, -.015, 1.89), (1.15, 1.05, 1.1)),
)


def rock_geometry():
    vertices = []
    for z in range(SIDE):
        for x in range(SIDE):
            u, v = (2*x/(SIDE-1)-1), (2*z/(SIDE-1)-1)
            # Round the square parameterization and deform the perimeter asymmetrically.
            px = 1.1 + u*math.sqrt(1-v*v/2)*(.83 + .06*v)
            pz = .1 + v*math.sqrt(1-u*u/2)*(.74 - .09*u)
            py = .42 + .025*math.sin(4*u+v)*math.cos(5*v-2*u) + .015*(u*u+v*v)
            vertices.append((px, py, pz))
    indices = []
    for z in range(SIDE-1):
        for x in range(SIDE-1):
            a = z*SIDE+x
            indices.extend([a, a+1, a+SIDE+1, a, a+SIDE+1, a+SIDE])
    # Close the basal surface with a raised off-center crown.
    boundary = [*range(SIDE), *range(2*SIDE-1, SIDE**2, SIDE),
                *range(SIDE**2-2, SIDE**2-SIDE-1, -1),
                *range(SIDE**2-2*SIDE, 0, -SIDE)]
    crown = len(vertices)
    vertices.append((1.25, 1.11, -.06))
    for i, j in zip(boundary, boundary[1:] + boundary[:1], strict=True):
        indices.extend([j, i, crown])
    return vertices, indices


def terrain_grid():
    points = []
    for j in range(GRID):
        for i in range(GRID):
            x, z = ORIGIN + i*SPACING, ORIGIN + j*SPACING
            depression = .33 * max(0, 1-max(abs(x+1), abs(z+1))/.75)
            points.append(.28+.04*(x-ORIGIN)-depression)
    return points


def expected_terrain_hit(x, z, heights):
    # Independently interpolate the two triangles of the containing cell.
    offset_x, offset_z = (x-ORIGIN)/SPACING, (z-ORIGIN)/SPACING
    if not (0 <= offset_x <= GRID-1 and 0 <= offset_z <= GRID-1):
        return None
    i, j = min(int(offset_x), GRID-2), min(int(offset_z), GRID-2)
    u, v = offset_x-i, offset_z-j
    a, b = heights[j*GRID+i:j*GRID+i+2]
    c, d = heights[(j+1)*GRID+i:(j+1)*GRID+i+2]
    return a + (b-a)*u + (d-b)*v if u >= v else a + (d-c)*u + (c-a)*v


def fixture(binary, world, root, windows):
    vertices, indices = rock_geometry()
    source = write_mesh(root/'rock.gltf', vertices, indices)
    heights = terrain_grid()
    recipe = save(root/'terrain.json', dict(format='poima.terrain.heightfield', version=1,
                  samples_x=GRID, samples_z=GRID, tile_cells=GRID-1, origin_m=[ORIGIN, 0, ORIGIN],
                  spacing_m=[SPACING, SPACING], heights_m=heights)).read_text(encoding='utf-8')
    with WorldClient.open(binary, world, trace_directory=root/'authoring-wire') as client:
        preview = client.call('world.terrain.inspect', dict(recipe=recipe))
        tile, = client.call('world.terrain.cook', dict(recipe=recipe,
                            expected_recipe_sha256=preview['recipe_sha256']))['tiles']
        terrain = dict(asset=tile['asset'], primitive=tile['primitive'])
        model = client.call('asset.import', dict(source=native(source, windows)))
        operations = [
            *pose(1, 'Terrain with a central depression'),
            component(1, 'StaticMesh', terrain | dict(visible=True)),
            component(1, 'MeshCollider', terrain | dict(surface='ground', friction=.5, restitution=0)),
        ]
        for index, name, position, scale in PROPS:
            operations.extend(pose(index, name, position=position, scale=scale))
            operations.append(component(index, 'StaticMesh', dict(asset=model['asset'], primitive=0, visible=True)))
        edit = client.call('world.transact', dict(base_revision=0, request_id=new_id(), ops=operations))
        assert edit['committed'] and edit['revision'] == 1
    return vertices[:-1], heights


def verify(report, base, heights):
    for row, audited, (index, _, position, scale) in zip(
            report['coverage'], report['evidence']['targets'], PROPS, strict=True):
        assert row['entity'] == audited['entity'] == uid(index)
        # Importing this normal-less source splits vertices at triangle corners.
        assert row['cooked_vertices'] == 6*(SIDE-1)**2 + 12*(SIDE-1)
        assert row['near_base_vertex_footprints'] == SIDE**2
        assert row['selected_footprints'] == 32 and row['unprobed_footprints'] == SIDE**2 - 32
        sampled = []
        gaps = []
        for sample in audited['samples']:
            local = sample['sample']['local']
            assert any(math.dist(local, vertex) < 1e-6 for vertex in base)
            expected = [value*extent + offset for value, extent, offset in zip(local, scale, position, strict=True)]
            assert math.dist(sample['world_point'], expected) < 1e-6
            x, y, z = expected
            sampled.append((x, z))
            expected_hit = expected_terrain_hit(x, z, heights)
            if expected_hit is None:
                assert sample['reason'] == 'no_collider_in_search'
                continue
            assert sample['reply']['hit']['entity'] == uid(1)
            assert type(sample['reply']['hit']['triangle']) is int
            gap = sample['signed_gap_m']
            assert math.isclose(gap, y-expected_hit, abs_tol=5e-6)
            gaps.append(gap)
        assert len(set(sampled)) == 32
        actual_farthest = max(min(math.hypot(x*scale[0]+position[0]-sx, z*scale[2]+position[2]-sz)
                                  for sx, sz in sampled) for x, _, z in base)
        assert .1 < actual_farthest < .28
        assert math.isclose(row['max_unprobed_distance_world_xz_m'], actual_farthest, abs_tol=1e-6)
        fx, _, fz = row['farthest_unprobed_local']
        assert math.isclose(min(math.hypot(fx*scale[0]+position[0]-sx, fz*scale[2]+position[2]-sz)
                                for sx, sz in sampled), actual_farthest, abs_tol=1e-6)
        if index == 10:
            assert len(gaps) == 32 and max(gaps) > .30 and min(gaps) < .06
            assert min(math.dist(point, (-1, -1)) for point in sampled) < .02
        elif index == 11:
            assert 0 < len(gaps) < 32 and audited['status'] == 'unknown'
        else:
            assert len(gaps) == 32 and audited['status'] == 'supported'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    root = args.output.resolve()
    root.mkdir(parents=True)
    binary = args.binary.resolve()
    path = root/'world.json'
    world = native(path, args.windows_interop)
    base, heights = fixture(binary, world, root, args.windows_interop)
    before = path.read_bytes()
    source = save(root/'near-base-input.json', dict(format='poima.near-base-contact-input.v1', targets=[
        dict(entity=uid(index), node=0, support_entities=[uid(1)], above_m=.5, below_m=.6,
             max_clearance_m=.10, max_embed_m=.07, min_up_normal=.7, base_band_m=.09)
        for index, _, _, _ in PROPS
    ]))
    assert invoke(binary, world, root, 'plan-near-base', source, 'strict-refusal', success=False) is None
    review = invoke(binary, world, root, 'review-near-base', source, 'review')
    assert review['format'] == 'poima.near-base-coverage-review.v1'
    verify(review, base, heights)
    repeated = invoke(binary, world, root, 'review-near-base', source, 'repeated-review')
    assert review['coverage'] == repeated['coverage']
    for first, second in zip(review['evidence']['targets'], repeated['evidence']['targets'], strict=True):
        assert [row['sample'] for row in first['samples']] == [row['sample'] for row in second['samples']]
    assert invoke(binary, world, root, 'apply', root/'review.json', 'review-apply-refusal', success=False) is None
    assert path.read_bytes() == before
    print(root/'review.json')


if __name__ == '__main__':
    main()
