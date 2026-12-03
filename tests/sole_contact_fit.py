#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run a planned sole contact and rejection on the original Knight in the native runtime."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time

from character_library_intake import LICENSE_SHA, LibraryOracle, decode_cooked
from imported_character_contract import node_id, point
from runtime_ground_contacts import CALIBRATION, CHAINS
from runtime_pose_frames import id_request
import world_physical_contract as native
from world_terrain_contract import file_hash, uid

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "locomotion-yard"
sys.path.insert(0, str(EXAMPLE))
import fit_sole_contact as sole


RIG, FLOOR, TREAD = native.RIG, uid(15001), uid(15002)
POSITION_EPSILON = .0002
ANGLE_EPSILON = .0002


def box(entity, position, half_extents):
    return [dict(op="entity.create", id=entity, name="Sole support"),
            native.component(entity, "Transform", dict(position=position,
                rotation=[0, 0, 0, 1], scale=[1, 1, 1])),
            native.component(entity, "BoxCollider", dict(motion="static",
                half_extents=half_extents, mass=1, friction=.5, restitution=0))]


def patch(y, near=-1.5, far=1.5):
    a, b, c, d = [[x, y, z] for x, z in [(-1.5, near), (-1.5, far), (1.5, far), (1.5, near)]]
    return [[a, b, c], [a, c, d]]


def author(session, source, oracle, case):
    asset = session.rpc("asset.import", dict(source=native.native(source)))["asset"]
    slot, root, knee, ankle = CHAINS[0]
    operations = [
        dict(op="asset.instantiate", id=RIG, asset=asset, name="Original Knight"),
        native.component(RIG, "AnimationRig", dict(asset=asset, clip=None, time=0, speed=1,
            loop=False, playing=False, ik=[dict(slot=slot, root=root, middle=knee, end=ankle,
                target=[0, 0, 0], pole=[0, 0, 1], enabled=False, metric="near-uniform-v1")])),
        *box(FLOOR, [0, 0, 0], [1.5, .06, 1.5]),
    ]
    if case == "cross-edge":
        operations.extend(box(TREAD, [0, .12, .8], [1.5, .06, .7]))
    if case == "tread":
        operations.extend(box(TREAD, [0, .12, 0], [1.5, .06, 1.5]))
        operations.append(native.component(RIG, "Transform", dict(position=[0, .12, 0],
            rotation=[0, 0, 0, 1], scale=[1, 1, 1])))
    revision = native.transact(session, operations, 0)["revision"]
    return revision, boot_probes(session, asset, oracle)


def boot_probes(session, asset, oracle):
    path = Path(str(session.world) + ".assets") / (asset + ".pmodel")
    _, meshes, _ = decode_cooked(path.read_bytes(), oracle)
    boot_node = 54
    draw = hashlib.sha256(f"poima.instance.v1/{RIG}/node/{boot_node}/primitive/0".encode()).hexdigest()[:32]
    mesh_index = oracle.nodes[boot_node]["mesh"]
    mesh = oracle.meshes[mesh_index]
    probes = {}
    for name, source_vertex in (("heel", 116), ("toe", 361)):
        mapping = meshes[mesh_index]["mapping"]
        vertex = next(key for key, item in mapping.items() if item == source_vertex)
        triangle = mesh["indices"].index(source_vertex) // 3
        probes[name] = dict(source=dict(entity=draw, vertex=vertex),
                            target=dict(entity=draw, triangles=[triangle]))
    return probes


def observe_boot(session, guard, probes):
    rows = session.rpc("runtime.surface.measure", guard | dict(pairs=list(probes.values())))["pairs"]
    assert all(row["distance_m"] < 1e-6 for row in rows)
    return {name: row["source"]["point_m"] for name, row in zip(probes, rows, strict=True)}


def sampled_leg(oracle, session, guard, probes, shift, clip=None, clip_time=0.):
    local, _, world = oracle.pose(clip, clip_time)
    absolute = {}

    def frame(node):
        if node not in absolute:
            q = sole.rotation(local[node]["rotation"])
            absolute[node] = sole.product(frame(oracle.parents[node]), q) if node in oracle.parents else q
        return absolute[node]

    slot, root, knee, ankle = CHAINS[0]
    bones = (root, knee, ankle)
    nodes = [node_id(RIG, node) for node in bones]
    observed = session.rpc("runtime.observe", guard | dict(ids=nodes, entity_fields=["world_matrix"]))["entities"]
    matrices = {row["id"]: row["state"]["world_matrix"] for row in observed}
    positions = [sole.subtract(matrices[key][12:15], shift) for key in nodes]
    for node, position in zip(bones, positions, strict=True):
        assert math.dist(world[node][12:15], position) < POSITION_EPSILON
    current = observe_boot(session, guard, probes)
    calibration = CALIBRATION[0]
    sole_center = sole.subtract(point(matrices[nodes[-1]], calibration["sole_offset"]), shift)
    mesh = oracle.meshes[oracle.nodes[54]["mesh"]]
    marker_bindings = {}
    labels = dict(zip(bones, ("root", "middle", "end"), strict=True))
    for name, vertex in (("heel", 116), ("toe", 361)):
        parts = []
        weights = mesh["weights"][vertex]
        for index, weight in zip(mesh["joints"][vertex], weights, strict=True):
            if weight == 0:
                continue
            skin_node = oracle.skin["joints"][index]
            ancestor = skin_node
            while ancestor not in labels:
                ancestor = oracle.parents[ancestor]
            bind_point = point(oracle.binds[index], mesh["positions"][vertex])
            world_point = point(world[skin_node], bind_point)
            delta = sole.subtract(world_point, world[ancestor][12:15])
            offset = sole.rotate(sole.conjugate(frame(ancestor)), delta)
            parts.append(dict(joint=labels[ancestor], offset=offset, weight=weight / sum(weights)))
        marker_bindings[name] = parts
    marker_bindings["center"] = [dict(joint="end", offset=calibration["sole_offset"], weight=1)]
    limits = [(-1.1, 1.1, .5), (-.35, 2.45, .4), (-1.4, 1.1, .55)]
    measured = [dict(position=pos, rotation=frame(node), reference_rotation=oracle.nodes[node].get("rotation", [0., 0., 0., 1.]),
        limit_frame=[0, 0, 0, 1], limits=dict(twist_min=low, twist_max=high, swing_y=swing, swing_z=swing))
        for node, pos, (low, high, swing) in zip(bones, positions, limits, strict=True)]
    for name, world_point in current.items():
        predicted = (0., 0., 0.)
        for binding in marker_bindings[name]:
            node = next(index for index, label in labels.items() if label == binding["joint"])
            local_point = sole.add(world[node][12:15], sole.rotate(frame(node), binding["offset"]))
            predicted = sole.add(predicted, sole.scale(sole.add(local_point, shift), binding["weight"]))
        assert math.dist(world_point, predicted) < POSITION_EPSILON
    markers = {name: dict(bindings=bindings, clearance_m=[.003, .026], max_normal_angle_rad=.1)
               for name, bindings in marker_bindings.items()}
    result = dict(entity=RIG, slot=slot, root_parent_rotation=frame(oracle.parents[root]),
                  joints=measured, markers=markers, sole_up=calibration["sole_up"])
    return result, sole_center


def fit_profile(oracle, session, guard, probes, case):
    shift = (0., .12, 0.) if case == "tread" else (0., 0., 0.)
    profile, sole_center = sampled_leg(oracle, session, guard, probes, shift)
    supports = patch(.06)
    if case == "cross-edge":
        supports.extend(patch(.18, .1, 1.5))
    position = [sole_center[0], .067, sole_center[2]]
    pole = sole.add(profile["joints"][1]["position"], (0., .0, .5))
    end_orientation = profile["joints"][-1]["rotation"]
    excessive = sole.product(end_orientation, (math.sin(1.), 0., 0., math.cos(1.)))
    foot_offset = CALIBRATION[0]["sole_offset"]
    goal = sole.subtract(position, sole.rotate(end_orientation, foot_offset))
    excessive_center = sole.add(goal, sole.rotate(excessive, foot_offset))
    return dict(profile, supports=supports, candidates=[
                    dict(center=[position[0], 1.5, position[2]], rotation=end_orientation, pole=pole),
                    dict(center=excessive_center, rotation=excessive, pole=pole),
                    dict(center=position, rotation=end_orientation, pole=pole),
                ])


def run_planner(directory, profile):
    config = directory / "sole-profile.json"
    config.write_text(json.dumps(profile, indent=2) + "\n")
    process = subprocess.run([sys.executable, str(EXAMPLE / "fit_sole_contact.py"), str(config)],
                             check=True, text=True, capture_output=True, timeout=15)
    (directory / "plan.json").write_text(process.stdout)
    return json.loads(process.stdout)


def run_case(args, oracle, case):
    path = args.output / case
    session = native.Session(path)
    try:
        revision, probes = author(session, args.source, oracle, case)
        owner = id_request()
        session.rpc("runtime.start", dict(session_id=owner, revision=revision))
        guard = dict(session_id=owner, tick=0, structure_revision=0)
        authored = session.world.read_bytes()
        profile = fit_profile(oracle, session, guard, probes, case)
        result = run_planner(path, profile)
        assert result["examined"][0]["status"] == "outside_reach", result
        angle_rejection = result["examined"][1]
        assert angle_rejection["joints"][-1]["status"] == "outside_limits", result
        if case == "cross-edge":
            assert result["status"] == "no_solution" and result["ik"] is None, result
            assert result["examined"][-1]["markers"]["toe"]["status"] == "outside_contact_limits", result
            inspected = session.rpc("runtime.inspect", dict(session_id=owner))
            assert inspected["tick"] == 0
            toe = observe_boot(session, guard, probes)["toe"]
            x, y, z = toe
            tread = session.rpc("runtime.raycast", dict(session_id=owner, tick=0,
                origin=[x, y+.5, z], direction=[0, -1, 0], distance=1))["hit"]
            assert tread["entity"] == TREAD and abs(tread["position"][1] - .18) < POSITION_EPSILON
            session.rpc("runtime.stop", dict(session_id=owner))
        else:
            assert result["status"] == "fit", result
            session.rpc("runtime.step", dict(session_id=owner, request_id=id_request(), ticks=1,
                expected_tick=0, expected_structure_revision=0, ik=[result["ik"]]))
            guard["tick"] = 1
            actual = observe_boot(session, guard, probes)
            ankle = node_id(RIG, CHAINS[0][-1])
            matrix = session.rpc("runtime.entity", guard | dict(id=ankle))["world_matrix"]
            actual["center"] = point(matrix, CALIBRATION[0]["sole_offset"])
            fitted = result["examined"][-1]
            for name, position in actual.items():
                x, y, z = position
                surface = session.rpc("runtime.raycast", dict(session_id=owner, tick=1,
                    origin=[x, y+.5, z], direction=[0, -1, 0], distance=1))["hit"]
                assert surface["entity"] == (TREAD if case == "tread" else FLOOR), surface
                low, high = profile["markers"][name]["clearance_m"]
                clearance = y - surface["position"][1]
                assert low <= clearance <= high, (name, position, clearance, fitted["markers"][name])
                expected = fitted["markers"][name]
                shift = (0., .12, 0.) if case == "tread" else (0., 0., 0.)
                assert math.dist(sole.subtract(position, shift), expected["point"]) < POSITION_EPSILON, (
                    name, position, expected)
            selected = []
            for node, row in zip(CHAINS[0][1:], profile["joints"], strict=True):
                selected.append(dict(node=node, limits=dict(kind="swing_twist", **row["limits"])))
            angles = session.rpc("runtime.pose.joints", guard | dict(rig=RIG, joints=selected))["joints"]
            for measured, predicted in zip(angles, fitted["joints"], strict=True):
                assert measured["status"] == predicted["status"] == "within_limits", (measured, predicted)
                assert abs(measured["twist_radians"] - predicted["twist_radians"]) < ANGLE_EPSILON
            trial = dict(result["ik"], end_orientation=dict(rotation=profile["candidates"][1]["rotation"], weight=1))
            session.rpc("runtime.step", dict(session_id=owner, request_id=id_request(), ticks=1,
                expected_tick=1, expected_structure_revision=0, ik=[trial]))
            angles = session.rpc("runtime.pose.joints", guard | dict(tick=2, rig=RIG, joints=selected))["joints"]
            assert angles[-1]["status"] == "outside_limits", angles
            assert abs(angles[-1]["twist_radians"] - angle_rejection["joints"][-1]["twist_radians"]) < ANGLE_EPSILON
            session.rpc("runtime.stop", dict(session_id=owner))
        assert session.world.read_bytes() == authored
    finally:
        session.close()
    assert session.owner["natural_exit"] and session.owner["exit_code"] == 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("binary", "source", "license", "output"):
        parser.add_argument("--" + argument, type=Path, required=True)
    parser.add_argument("--windows-interop", action="store_true")
    args = parser.parse_args()
    args.output = args.output.resolve()
    args.output.mkdir()
    native.ARGS, native.DEADLINE = args, time.monotonic() + 150
    assert file_hash(args.license) == LICENSE_SHA
    oracle = LibraryOracle(args.source.read_bytes())
    for case in ("flat", "tread", "cross-edge"):
        run_case(args, oracle, case)
    print(f"Sole contact fit verified from {len(native.REPORT['calls'])} native calls.")


if __name__ == "__main__":
    main()
