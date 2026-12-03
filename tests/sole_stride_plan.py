#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Plan and replay a continuous short procedural stride on the original Knight."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time

from character_library_intake import LICENSE_SHA, LibraryOracle
from imported_character_contract import node_id, point
from runtime_ground_contacts import CALIBRATION, CHAINS
from runtime_pose_frames import id_request
from sky_capture import rotation
from sole_contact_fit import (EXAMPLE, POSITION_EPSILON, boot_probes, box, observe_boot,
                              sampled_leg, sole)
from plan_sole_stride import rotation_distance
import world_physical_contract as native
from world_terrain_contract import file_hash, uid


RIG, ACTOR, FLOOR, TREAD = native.RIG, uid(15101), uid(15102), uid(15103)
CAMERA, GROUND_VISUAL = uid(15104), uid(15105)
SWING, HOLD, RETURN, FIRST = 22, 5, 8, 2
LAST = FIRST + SWING + HOLD + RETURN
ACTOR_TRAVEL = .11
CLEARANCE_MIN = .001
STRIDE_STEP_LIMIT = .025
ROTATION_STEP_LIMIT = .1


def transform(position):
    return dict(position=position, rotation=[0, 0, 0, 1], scale=[1, 1, 1])


def author(session, source, oracle, raised, capture=False):
    asset = session.rpc("asset.import", dict(source=native.native(source)))["asset"]
    chains = [dict(slot=slot, root=root, middle=knee, end=end, target=[0, 0, 0],
                   pole=[-.171, .28, .5], enabled=True, space="rig", metric="near-uniform-v1")
              for slot, root, knee, end in CHAINS]
    chains[0]["enabled"] = False
    chains[1]["grounding"] = dict(CALIBRATION[1], reference_height=0, plant_lock=True, max_correction=.3)
    operations = [
        dict(op="entity.create", id=ACTOR, name="Kinematic stride path"),
        native.component(ACTOR, "Transform", transform([0, .03, 0])),
        native.component(ACTOR, "BoxCollider", dict(motion="kinematic", half_extents=[.02]*3,
            mass=1, friction=.5, restitution=0)),
        dict(op="asset.instantiate", id=RIG, asset=asset, name="Original Knight", parent=ACTOR),
        native.component(RIG, "Transform", transform([0, -.022, 0])),
        native.component(RIG, "AnimationRig", dict(asset=asset, clip=36, time=.46, speed=.22,
            loop=True, playing=True, ik=chains)),
        *box(FLOOR, [0, -.06, 0], [1.5, .06, 1.5]),
    ]
    if raised:
        operations.extend(box(TREAD, [.4, .06, .53], [.4, .06, .42]))
    if capture:
        operations.extend([
            dict(op="entity.create", id=CAMERA, name="Matched stride camera"),
            native.component(CAMERA, "Transform", dict(position=[4.55, .86, .99],
                rotation=rotation(yaw=math.degrees(math.atan2(4.55, .89)), pitch=0), scale=[1, 1, 1])),
            native.component(CAMERA, "Camera", dict(near=.05, far=20, vertical_fov=43)),
            dict(op="entity.create", id=GROUND_VISUAL, name="Stride floor"),
            native.component(GROUND_VISUAL, "Transform", dict(position=[0, -.06, 0],
                rotation=[0, 0, 0, 1], scale=[3, .12, 3])),
            native.component(GROUND_VISUAL, "MeshRenderer", dict(primitive="box", visible=True, albedo=[.38,.40,.42])),
        ])
        # Preserve the original skinned rig and hide only its rigid equipment
        # in the matched diagnostic views so the boots and knees are visible.
        scene = oracle.document["scenes"][oracle.document.get("scene", 0)]
        visible = list(scene["nodes"])
        for node in visible:
            visible.extend(oracle.nodes[node].get("children", []))
        for node in (0, 1, 2, 3, 4, 10, 11):
            if node in visible:
                draw = hashlib.sha256(f"poima.instance.v1/{RIG}/node/{node}/primitive/0".encode()).hexdigest()[:32]
                operations.append(native.component(draw, "StaticMesh",
                    dict(asset=asset, primitive=oracle.nodes[node]["mesh"], visible=False)))
    revision = native.transact(session, operations, 0)["revision"]
    return revision, boot_probes(session, asset, oracle)


def step(session, owner, tick, planned):
    extra = {}
    if tick == FIRST + 1:
        extra["motions"] = [dict(entity=ACTOR, position=[0, .03, ACTOR_TRAVEL],
                                 rotation=[0, 0, 0, 1], duration_ticks=SWING + HOLD)]
    if tick in planned:
        extra["ik"] = [planned[tick]]
    session.rpc("runtime.step", dict(session_id=owner, request_id=id_request(), ticks=1,
        expected_tick=tick-1, expected_structure_revision=0, **extra))


def inspect(session, guard, probes, verify):
    actor = session.rpc("runtime.entity", guard | dict(id=ACTOR))["world_matrix"]
    right = session.rpc("runtime.ik", dict(session_id=guard["session_id"], tick=guard["tick"],
        entity=RIG, slot=2, include_grounding=True, include_planting=True))["state"]
    result = dict(actor=actor, right=right)
    if not verify:
        return result
    actual = observe_boot(session, guard, probes)
    end_node = node_id(RIG, CHAINS[0][-1])
    matrix = session.rpc("runtime.entity", guard | dict(id=end_node))["world_matrix"]
    actual["center"] = point(matrix, CALIBRATION[0]["sole_offset"])
    result["markers"] = actual
    result["clearances"] = {}
    for name, (x, y, z) in actual.items():
        hit = session.rpc("runtime.raycast", dict(session_id=guard["session_id"], tick=guard["tick"],
            origin=[x, y+.5, z], direction=[0, -1, 0], distance=1))["hit"]
        assert hit["entity"] == FLOOR
        result["clearances"][name] = y - hit["position"][1]
    return result


def sample_stride(session, owner, probes, oracle, planned=None, frames=None, gpu=None):
    result = {}
    for tick in range(LAST + 1):
        if tick:
            step(session, owner, tick, planned or {})
        if tick < FIRST:
            continue
        guard = dict(session_id=owner, tick=tick, structure_revision=0)
        result[tick] = inspect(session, guard, probes, planned is not None or tick == LAST)
        if frames is not None and planned is None:
            rig = session.rpc("runtime.entity", guard | dict(id=RIG))
            shift = rig["world_matrix"][12:15]
            sampled, _ = sampled_leg(oracle, session, guard, probes, shift,
                rig["animation"]["clip"], rig["animation"]["time"])
            phase_index = tick-FIRST
            for marker in sampled["markers"].values():
                marker["clearance_m"] = [CLEARANCE_MIN, .13 if 0 < phase_index < SWING else .033]
                marker["max_normal_angle_rad"] = .38
            knee = sampled["joints"][1]["position"]
            stance = result[tick]["right"]["planting"]
            supported = stance["status"] == "locked" and stance["position_error"] < .001
            frames.append(dict(tick=tick, origin=shift, orientation=[0, 0, 0, 1],
                               pole=sole.add(knee, (0., 0., .5)), fit=sampled,
                               stance_supported=supported))
        if planned is not None:
            fit = frames[tick-FIRST]["fit"]
            joints = [dict(node=node, limits=dict(kind="swing_twist", **row["limits"]))
                      for node, row in zip(CHAINS[0][1:], fit["joints"], strict=True)]
            result[tick]["angles"] = session.rpc("runtime.pose.joints", guard | dict(
                rig=RIG, joints=joints))["joints"]
        if gpu is not None:
            path = session.directory / f"side-{tick-FIRST:03d}.bmp"
            capture = session.rpc("runtime.capture", guard | dict(camera=CAMERA, width=800, height=450,
                gpu=gpu, samples=1, lighting_path="forward", capture_frames=1, reconstruction="none",
                reuse_renderer=True, path=native.native(path)))
            assert capture["hardware"] and capture["frames_presented"] == 1 and capture["nvrhi_errors"] == 0
            assert capture["capture_written"] and path.is_file()
    if gpu is not None:
        session.rpc("runtime.capture.release", dict(session_id=owner))
    return result


def measured_patch(session, owner, support, x0, x1, z0, z1):
    vertices = []
    for x, z in ((x0, z0), (x0, z1), (x1, z1), (x1, z0)):
        hit = session.rpc("runtime.raycast", dict(session_id=owner, tick=0,
            origin=[x, .5, z], direction=[0, -1, 0], distance=1))["hit"]
        assert hit["entity"] == support and hit["normal"][1] > .999, hit
        vertices.append(hit["position"])
    a, b, c, d = vertices
    return [[a, b, c], [a, c, d]]


def profile(frames, supports):
    last = frames[-1]
    end = last["fit"]["joints"][-1]
    offset = last["fit"]["markers"]["center"]["bindings"][0]["offset"]
    center = sole.add(last["origin"], sole.add(end["position"], sole.rotate(end["rotation"], offset)))
    return dict(frames=frames, supports=supports, swing_ticks=SWING, hold_ticks=HOLD,
                return_ticks=RETURN, max_marker_step_m=STRIDE_STEP_LIMIT, max_rotation_step_rad=ROTATION_STEP_LIMIT,
                landings=[dict(x=center[0], z=z, clearance_m=center[1],
                    orientation=end["rotation"], swing_height_m=.045) for z in (1.2, center[2])])


def run_planner(directory, input_profile):
    config = directory / "stride-profile.json"
    config.write_text(json.dumps(input_profile, indent=2) + "\n")
    process = subprocess.run([sys.executable, str(EXAMPLE / "plan_sole_stride.py"), str(config)],
                             check=True, text=True, capture_output=True, timeout=20)
    (directory / "plan.json").write_text(process.stdout)
    return json.loads(process.stdout)


def start(session, revision):
    owner = id_request()
    session.rpc("runtime.start", dict(session_id=owner, revision=revision))
    return owner


def stop(session, owner):
    session.rpc("runtime.stop", dict(session_id=owner))
    session.close()
    assert session.owner["natural_exit"] and session.owner["exit_code"] == 0


def verify(replay, baseline, planned, directory, support_roll=False):
    assert all(row["actor"] == baseline[tick]["actor"] and row["right"] == baseline[tick]["right"]
               for tick, row in replay.items())
    feet = [row["right"]["planting"] for row in replay.values()]
    anchor = feet[0]["anchor"]
    assert anchor and all(row["anchor"] == anchor and row["position_error"] < .001 for row in feet)
    first_actor, last_actor = replay[FIRST]["actor"], replay[LAST]["actor"]
    assert math.isclose(last_actor[14] - first_actor[14], ACTOR_TRAVEL, abs_tol=1e-7)
    commands = {row["tick"]: row for row in planned["commands"]}
    released = commands[LAST]
    assert released["ik"]["enabled"] is False and released["ik"]["weight"] == 0
    max_step = 0.
    max_rotation_step = 0.
    prior_angles = replay[FIRST]["angles"]
    min_clearance = 1.
    max_error = 0.
    last = replay[FIRST]["markers"]
    for tick, row in replay.items():
        if tick in commands:
            reported = commands[tick]["markers_world"]
            max_error = max(max_error, *(math.dist(value, reported[name]) for name, value in row["markers"].items()))
            for angular, predicted in zip(row["angles"], commands[tick]["fit"]["joints"], strict=True):
                assert angular["status"] == "within_limits", (tick, angular)
                assert abs(angular["twist_radians"] - predicted["twist_radians"]) < .0005, (
                    tick, angular, predicted)
        max_rotation_step = max(max_rotation_step, *(rotation_distance(a["local_rotation"], b["local_rotation"])
            for a, b in zip(prior_angles, row["angles"], strict=True)))
        prior_angles = row["angles"]
        clearances = row["clearances"].values()
        low = min(clearances)
        assert low >= CLEARANCE_MIN - POSITION_EPSILON, (tick, row["clearances"])
        min_clearance = min(min_clearance, low)
        max_step = max(max_step, *(math.dist(value, last[name]) for name, value in row["markers"].items()))
        last = row["markers"]
    assert max_error < POSITION_EPSILON and max_step <= STRIDE_STEP_LIMIT
    assert max_rotation_step <= ROTATION_STEP_LIMIT
    assert replay[LAST]["markers"] == baseline[LAST]["markers"]
    landed = FIRST + SWING
    holds = [replay[tick]["markers"]["center"] for tick in range(landed, landed + HOLD + 1)]
    if support_roll:
        assert [commands[tick]["phase"] for tick in range(landed + 1, landed + HOLD + 1)] == ["roll"] * HOLD
        toe = replay[landed]["markers"]["toe"]
        drift = max(math.dist(toe, replay[tick]["markers"]["toe"])
                    for tick in range(landed + 1, landed + HOLD + 1))
        heel_lift = replay[landed + HOLD]["markers"]["heel"][1] - replay[landed]["markers"]["heel"][1]
        assert drift < POSITION_EPSILON and heel_lift > .010
    else:
        assert max(math.dist(holds[0], item) for item in holds) < POSITION_EPSILON
    swing_lift = max(replay[tick]["clearances"]["center"] for tick in range(FIRST, landed+1))
    assert swing_lift > .035
    final_markers = replay[LAST]["markers"]
    stride_distance = math.dist(holds[0], replay[FIRST]["markers"]["center"])
    assert .10 < stride_distance < .18
    assert math.dist(final_markers["center"], holds[0] if support_roll else holds[-1]) < .003
    report = dict(minimum_clearance_m=min_clearance, maximum_marker_step_m=max_step,
                  maximum_joint_rotation_step_rad=max_rotation_step, largest_prediction_error_m=max_error, left_stride_m=stride_distance,
                  swing_lift_m=swing_lift, right_anchor=anchor, released_tick=LAST)
    if support_roll:
        report.update(toe_drift_m=drift, heel_lift_m=heel_lift)
    (directory / "measurements.json").write_text(json.dumps(report, indent=2) + "\n")


def replay_stride(path, world, revision, probes, oracle, planned, baseline, frames, gpu, support_roll=False):
    authored = world.read_bytes()
    replay = native.Session(path, world=world)
    try:
        owner = start(replay, revision)
        data = sample_stride(replay, owner, probes, oracle,
                            planned={row["tick"]: row["ik"] for row in planned["commands"]},
                            frames=frames, gpu=gpu)
        manual = replay.rpc("runtime.ik", dict(session_id=owner, tick=LAST, entity=RIG, slot=1))["state"]
        assert manual["enabled"] is False
        stop(replay, owner)
        verify(data, baseline, planned, replay.directory, support_roll)
    finally:
        replay.close()
    assert replay.world.read_bytes() == authored


def run(args):
    native.ARGS, native.MAX_CALLS, native.DEADLINE = args, 1600, time.monotonic() + 240
    assert file_hash(args.license) == LICENSE_SHA
    oracle = LibraryOracle(args.source.read_bytes())
    preview = native.Session(args.output / "preview")
    frames = []
    try:
        revision, probes = author(preview, args.source, oracle, False, capture=args.gpu is not None)
        authored = preview.world.read_bytes()
        owner = start(preview, revision)
        supports = measured_patch(preview, owner, FLOOR, -1.4, 1.4, -1.4, 1.4)
        baseline = sample_stride(preview, owner, probes, oracle, frames=frames, gpu=args.gpu)
        stop(preview, owner)
    finally:
        preview.close()
    assert preview.world.read_bytes() == authored
    planned = run_planner(preview.directory, profile(frames, supports))
    assert planned["status"] == "fit" and planned["landing"] == 1, planned
    unsupported = args.output / "no-return-support"
    unsupported.mkdir()
    missing = FIRST + SWING + HOLD + 1
    modified = [dict(frame, stance_supported=False) if frame["tick"] == missing else frame for frame in frames]
    declined = run_planner(unsupported, profile(modified, supports))
    assert declined["status"] == "no_solution" and not declined["commands"], declined
    assert declined["rejected"][-1]["status"] == "stance_unavailable", declined
    replay_stride(args.output / "replay", preview.world, revision, probes, oracle,
                  planned, baseline, frames, args.gpu)

    roll = dict(ticks=HOLD, pivot="toe", pitch_rad=.04)
    blocked_roll = args.output / "blocked-roll"
    blocked_roll.mkdir()
    declined_roll = run_planner(blocked_roll, dict(profile(frames, supports), hold_roll=roll))
    assert declined_roll["status"] == "no_solution" and not declined_roll["commands"]
    assert declined_roll["rejected"][-1]["phase"] == "roll"

    # Allow the free heel to lift. Keep the original toe, center and joint limits.
    rolled_frames = json.loads(json.dumps(frames))
    for frame in rolled_frames[SWING + 1:]:
        frame["fit"]["markers"]["heel"]["clearance_m"][1] = .065
    roll_trial = args.output / "toe-roll"
    roll_trial.mkdir()
    planned_roll = run_planner(roll_trial, dict(profile(rolled_frames, supports), hold_roll=roll))
    assert planned_roll["status"] == "fit" and planned_roll["landing"] == 1
    replay_stride(roll_trial / "replay", preview.world, revision, probes, oracle,
                  planned_roll, baseline, rolled_frames, None, support_roll=True)
    assert preview.world.read_bytes() == authored

    adverse = native.Session(args.output / "raised-edge")
    try:
        revision, probes = author(adverse, args.source, oracle, True)
        authored = adverse.world.read_bytes()
        owner = start(adverse, revision)
        raised = measured_patch(adverse, owner, TREAD, .02, .78, .12, .94)
        result = run_planner(adverse.directory, profile(frames, supports + raised))
        assert result["status"] == "no_solution" and not result["commands"], result
        tick = adverse.rpc("runtime.inspect", dict(session_id=owner))["tick"]
        assert tick == 0
        markers = observe_boot(adverse, dict(session_id=owner, tick=tick, structure_revision=0), probes)
        x, y, z = markers["toe"]
        hit = adverse.rpc("runtime.raycast", dict(session_id=owner, tick=tick,
            origin=[x, y+.5, z], direction=[0, -1, 0], distance=1))["hit"]
        assert hit["entity"] == TREAD and abs(hit["position"][1]-.12) < POSITION_EPSILON
        stop(adverse, owner)
        assert adverse.world.read_bytes() == authored
    finally:
        adverse.close()
    print(f"Short stride, support hold, toe roll and pose handback verified from {len(native.REPORT['calls'])} native calls.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("binary", "source", "license", "output"):
        parser.add_argument("--" + argument, type=Path, required=True)
    parser.add_argument("--windows-interop", action="store_true")
    parser.add_argument("--gpu", type=int)
    args = parser.parse_args()
    args.output = args.output.resolve()
    args.output.mkdir()
    run(args)


if __name__ == "__main__":
    main()
