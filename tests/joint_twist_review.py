#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise twist wrap and missing turns with original, committed native poses."""

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from animation_fixture import ribbon
from authored_rotation_clips import around, step
from gltf_fixture import glb
from runtime_pose_frames import id_request
import world_physical_contract as native

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from review_joint_twist import METHOD, orientation_step, parse_joint, twist_aliases


def configure(session):
    doc, blob = ribbon()
    doc["nodes"][1]["children"] = [3]
    doc["nodes"].append(dict(name="Swing witness"))
    source = session.directory / "twist-ribbon.glb"
    source.write_bytes(glb(doc, blob))
    base = session.rpc("asset.import", dict(source=native.native(source)))["asset"]

    def track(node, axis, degrees):
        return dict(node=node, keys=[dict(time=i/60, rotation=around(axis, angle))
                                    for i, angle in enumerate(degrees)])

    tracks = [
        track(1, (1, 0, 0), (0, 120, 240, 360)),
        track(2, (1, 0, 0), (170, 170, 190, 190)),
        track(3, (0, 1, 0), (0, 180, 180, 0)),
    ]
    asset = session.rpc("asset.animation.author", dict(asset=base,
        clips=[dict(name="Measured twist and wrap", tracks=tracks)]))["asset"]
    revision = native.transact(session, [
        dict(op="asset.instantiate", id=native.RIG, asset=asset, name="Original twist strip"),
        native.component(native.RIG, "AnimationRig",
            dict(asset=asset, clip=1, time=0, speed=1, loop=False, playing=True)),
    ], 0)["revision"]
    return revision


def observe(session, revision, stride):
    owner = id_request()
    session.rpc("runtime.start", dict(session_id=owner, revision=revision))
    joints = [dict(node=i, limits=dict(kind="hinge", minimum=-3., maximum=3.)) for i in (1, 2, 3)]
    tick = 0
    rows = []
    while True:
        report = session.rpc(METHOD, dict(session_id=owner, rig=native.RIG, tick=tick,
                                          structure_revision=0, joints=joints))
        rows.append(report["joints"])
        if tick == 3:
            break
        tick = step(session, owner, tick, stride)
    session.rpc("runtime.stop", dict(session_id=owner))
    return owner, rows


def review_command(directory, owner, nodes, bound):
    command = [sys.executable, str(ROOT / "scripts/review_joint_twist.py"),
        str(directory / "requests.jsonl"), str(directory / "responses.jsonl"),
        "--session", owner, "--rig", native.RIG, "--first", "0", "--last", "3",
        "--large-step-degrees", "90"]
    for node in nodes:
        command.extend(["--node", str(node)])
    if bound is not None:
        command.extend(["--max-twist-degrees-per-tick", str(bound)])
    return command


def report(session, owner, label, nodes, bound=None):
    command = review_command(session.directory, owner, nodes, bound)
    result = subprocess.run(command, check=True, capture_output=True, text=True, timeout=20)
    (session.directory / (label + ".json")).write_text(result.stdout)
    return json.loads(result.stdout)["joints"]


def check_decreasing_ticks(session, owner, directory):
    # Reverse the original paired messages together to isolate the clock regression.
    directory.mkdir()
    for name in ("requests.jsonl", "responses.jsonl"):
        rows = (session.directory / name).read_bytes().splitlines(keepends=True)
        (directory / name).write_bytes(b"".join(reversed(rows)))
    command = review_command(directory, owner, (1,), 125)
    result = subprocess.run(command, capture_output=True, text=True, timeout=20)
    assert result.returncode == 2 and "observation tick decreased" in result.stderr, result.stderr


def math_checks():
    # An exact antipodal sign change is a synthetic trace-code input.
    # The native joint method canonicalizes its quaternion samples.
    first = (.6, 0., 0., .8)
    angle, changed = orientation_step(first, tuple(-x for x in first))
    assert angle == 0 and changed

    # Near a perpendicular half-turn, an orientation step under 0.01° can
    # change the signed twist by 90° while both endpoint charts are defined.
    epsilon = 1e-5
    swing = math.sqrt(1 - epsilon ** 2)
    neutral = [0., 0., 0., 1.]
    endpoints = []
    for twist in (0., math.pi / 2):
        rotation = [epsilon * math.sin(twist / 2), swing, 0.,
                    epsilon * math.cos(twist / 2)]
        endpoints.append(parse_joint(dict(status="outside_limits", twist_radians=twist,
                                          local_rotation=rotation, relative_rotation=rotation,
                                          reference_rotation=neutral, limit_frame=neutral)))
    first, second = endpoints
    assert orientation_step(first[0], second[0])[0] < .01
    assert second[3] - first[3] == 90.

    assert twist_aliases(-180, 1, 180)["status"] == "ambiguous_aliases"
    assert twist_aliases(20, 1, 19)["status"] == "incompatible_bound"
    assert twist_aliases(20, 1, None)["status"] == "unbounded"


def run(args, output):
    math_checks()
    output.mkdir()
    native.ARGS, native.DEADLINE = args, time.monotonic() + 150
    dense = native.Session(output / "every-tick")
    try:
        revision = configure(dense)
        authored = dense.world.read_bytes()
        owner, raw = observe(dense, revision, 1)
        assert len(raw) == 4 and dense.world.read_bytes() == authored
        dense.close()
        assert dense.owner["natural_exit"] and dense.owner["exit_code"] == 0
        fast, = report(dense, owner, "twist-review", (1,), 125)
        wrap, swing = report(dense, owner, "unbounded-review", (2, 3))
        check_decreasing_ticks(dense, owner, output / "reverse-order")
        increments = [row["sampling"]["net_twist_degrees"] for row in fast["steps"]]
        assert all(row["large_chart_step"] for row in fast["steps"]), fast
        assert all(math.isclose(a, 120, abs_tol=.0001) for a in increments), increments
        assert math.isclose(sum(increments), 360, abs_tol=.0001)
        crossing = wrap["steps"][1]
        assert crossing["chart_wrapped"] and crossing["local_quaternion_hemisphere_changed"]
        assert not crossing["sign_change_without_orientation_step"] and not crossing["large_orientation_step"]
        assert math.isclose(crossing["raw_chart_step_degrees"], -340, abs_tol=.0001), crossing
        assert math.isclose(crossing["shortest_chart_step_degrees"], 20, abs_tol=.0001)
        assert all(row["sampling"]["status"] == "indeterminate_chart" for row in swing["steps"])

        sparse = native.Session(output / "endpoints", world=dense.world)
        try:
            sparse_owner, raw = observe(sparse, revision, 3)
            assert len(raw) == 2 and sparse.world.read_bytes() == authored
            sparse.close()
            assert sparse.owner["natural_exit"] and sparse.owner["exit_code"] == 0
            hidden, = report(sparse, sparse_owner, "twist-review", (1,), 125)
            interval, = hidden["steps"]
            assert interval["missing_ticks"] == 2
            assert interval["orientation_step_degrees"] < .0001
            assert interval["sampling"]["status"] == "ambiguous_aliases"
            assert interval["sampling"]["turn_offsets"] == [-1, 1]
            unbounded, swing = report(sparse, sparse_owner, "unbounded-review", (1, 3))
            assert unbounded["steps"][0]["sampling"]["status"] == "unbounded"
            assert swing["steps"][0]["sampling"]["status"] == "unbounded"
        finally:
            sparse.close()
    finally:
        dense.close()
    print(f"Twist wrap and hidden turn verified from {len(native.REPORT['calls'])} native calls.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--windows-interop", action="store_true")
    args = parser.parse_args()
    if args.output is not None:
        run(args, args.output.resolve())
    else:
        with tempfile.TemporaryDirectory(prefix="poima-joint-twist-", dir=args.binary.resolve().parent) as directory:
            run(args, Path(directory) / "check")
