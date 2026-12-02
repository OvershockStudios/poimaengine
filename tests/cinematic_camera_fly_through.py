#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure a compiled camera fly-through with an independent native-pose oracle."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import sys
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/python"))
from poima_client import WorldClient

CAMERA = "00000000000000000000000000004273"
# Local coordinates and Euler angles independently specify the fixture keys.
KEYS = [
    (0, (-8, 0, -8), (-15, 0)), (34, (-2, 1, -6), (-4, -8)),
    (91, (4, 3, -1), (30, -12)), (127, (10, 4, 3), (67, -16)),
    (181, (10, 4, 3), (67, -16)), (229, (6, -2, 8), (50, -8)),
    (263, (-4, -4, 10), (25, -4)), (303, (-10, -5, 5), (70, 12)),
]
HZ = 60


def fresh():
    return uuid.uuid4().hex


def expected_basis(angles):
    yaw, pitch = map(math.radians, angles)
    y, p = math.cos(yaw), math.cos(pitch)
    sy, sp = math.sin(yaw), math.sin(pitch)
    return (y, 0, -sy, sy * sp, p, y * sp, sy * p, -sp, y * p)


def columns(matrix):
    return tuple(tuple(matrix[col * 4 + row] for row in range(3)) for col in range(3))


def rotation_log(anchor, sample):
    a, b = columns(anchor), columns(sample)
    # Relative pose in the anchor frame. No quaternion representation or
    # tangent construction from the implementation enters this comparison.
    relative = [[math.fsum(x*y for x,y in zip(col, other, strict=True)) for other in b] for col in a]
    skew = (relative[2][1] - relative[1][2], relative[0][2] - relative[2][0],
            relative[1][0] - relative[0][1])
    sine = math.hypot(*skew) / 2
    cosine = (sum(relative[i][i] for i in range(3)) - 1) / 2
    scale = .5 if sine == 0 else math.atan2(sine, cosine) / (2*sine)
    return tuple(value*scale for value in skew)


def boundary_velocity(rows, tick, direction, angular):
    base = rows[tick]["matrix"]
    sample = [rows[tick + direction * interval]["matrix"] for interval in range(4)]
    values = [rotation_log(base, row) if angular else row[12:15] for row in sample]
    coefficients = (-11, 18, -9, 2)
    return tuple(direction * HZ * math.fsum(weight*value for weight,value in zip(coefficients, axis)) / 6
                 for axis in zip(*values, strict=True))


def measure(rows):
    positions = [item["matrix"][12:15] for item in rows]
    speeds = [math.dist(a,b)*HZ for a,b in zip(positions,positions[1:])]
    angular = [math.degrees(math.hypot(*rotation_log(a["matrix"],b["matrix"])))*HZ
               for a,b in zip(rows,rows[1:])]
    return dict(maximum_speed_m_s=max(speeds), maximum_angular_speed_deg_s=max(angular),
        waypoints=[dict(tick=tick,
            incoming_m_s=boundary_velocity(rows,tick,-1,False),
            outgoing_m_s=boundary_velocity(rows,tick,1,False),
            incoming_rad_s=boundary_velocity(rows,tick,-1,True),
            outgoing_rad_s=boundary_velocity(rows,tick,1,True))
            for tick, _, _ in KEYS[1:-1]])


def validate_path(rows):
    for tick, position, angles in KEYS:
        matrix = rows[tick]["matrix"]
        assert rows[tick]["pose"]["position"] == list(position)
        assert math.dist(sum(columns(matrix), ()), expected_basis(angles)) < 1e-12
    for (start, a, _), (end, b, _) in zip(KEYS, KEYS[1:]):
        for row in rows[start:end+1]:
            for axis, (x, y) in enumerate(zip(a,b,strict=True)):
                value = row["pose"]["position"][axis]
                assert min(x,y) <= value <= max(x,y), (start,end,axis,value)
            assert abs(math.hypot(*row["pose"]["rotation"])-1) < 1e-12
    held = rows[127]["matrix"]
    assert all(math.dist(held,row["matrix"]) < 1e-12 for row in rows[127:182])


class Take:
    def __init__(self, owner, args, revision, mode):
        self.owner, self.session, self.tick = owner, fresh(), 0
        self.rpc("runtime.start", revision=revision)
        loaded = self.rpc("runtime.gameplay.load", request_id=fresh(), expected_revision=0,
            expected_tick=0, expected_structure_revision=0,
            hostfxr=str(args.hostfxr), bridge=str(args.bridge), assembly=str(args.assembly),
            type="Poima.Tests.CinematicCamera.FlyThroughCamera",
            values=dict(Camera=CAMERA, Mode=mode, SeekTick="-1"))
        assert loaded["module"]["backend"] == "coreclr"
        self.revision = loaded["revision"]

    def rpc(self, method, **params):
        return self.owner.call(method, dict(session_id=self.session, **params))

    def sample(self, path_tick=None, mode=None):
        if path_tick is not None:
            values = dict(SeekTick=str(path_tick))
            if mode is not None:
                values["Mode"] = mode
            edited = self.rpc("runtime.gameplay.edit", request_id=fresh(), expected_revision=self.revision,
                expected_tick=self.tick, expected_structure_revision=0, values=values)
            self.revision = edited["revision"]
        stepped = self.rpc("runtime.step", request_id=fresh(), expected_tick=self.tick,
                           expected_structure_revision=0, ticks=1)
        assert stepped["current_tick"] == self.tick + 1
        self.tick += 1
        matrix = self.rpc("runtime.entity", tick=self.tick, id=CAMERA)["world_matrix"]
        pose = self.rpc("runtime.camera_pose", tick=self.tick, entity=CAMERA)["state"]
        assert pose["viewmodel"] is None
        return dict(matrix=matrix, pose=pose["world"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("binary","hostfxr","bridge","assembly","output"):
        parser.add_argument("--"+name, required=True, type=Path)
    parser.add_argument("--project", type=Path,
        help="Optional disposable creator project whose world will receive the fixture camera")
    args = parser.parse_args()
    for name in ("binary","hostfxr","bridge","assembly","output"):
        setattr(args,name,getattr(args,name).resolve())
    args.output.mkdir()
    if args.project:
        project = args.project.resolve(strict=True)
        manifest = project.read_bytes()
        world = project.parent/json.loads(manifest)["entry"]["world"]
        target = dict(project=project)
        base_revision = json.loads(world.read_bytes())["revision"]
    else:
        world = args.output/"world.json"
        target = dict(world_path=world)
        base_revision = 0
    with WorldClient.open(args.binary,**target,trace_directory=args.output/"author") as owner:
        written = owner.call("world.transact", dict(request_id=fresh(), base_revision=base_revision,
            ops=[dict(op="entity.create",id=CAMERA,name="Curved coast camera"),
                 dict(op="component.set",id=CAMERA,type="Transform",value=dict(
                     position=[0,0,0],rotation=[0,0,0,1],scale=[1,1,1])),
                 dict(op="component.set",id=CAMERA,type="Camera",value=dict(vertical_fov=45,near=.01,far=100))]))
    assert owner.transport.returncode == 0 and owner.cleanup_error is None
    before = world.read_bytes()

    takes, seeks = {}, []
    for name, mode in (("stop",0),("fly_through",1)):
        with WorldClient.open(args.binary,**target,trace_directory=args.output/name) as owner:
            game = Take(owner,args,written["revision"],mode)
            rows = [game.sample() for _ in range(KEYS[-1][0]+1)]
            validate_path(rows)
            takes[name] = dict(measurements=measure(rows), samples=rows)
            if mode == 1:
                shuffled = random.Random(5843).sample(range(304),24)
                for tick in [181,34,5000,0,127,263,303,*shuffled]:
                    expected = rows[min(tick,303)]
                    assert game.sample(tick,1) == expected
                    flipped = game.sample(tick,2)
                    assert math.dist(flipped["matrix"],expected["matrix"]) < 1e-12
                    seeks.append(tick)
                for tick in (4,6,11,12,1,0):
                    assert math.dist(game.sample(tick,3)["matrix"],game.sample(tick,4)["matrix"]) < 1e-12
            assert owner.call("session.close")["closed"]
        assert owner.transport.returncode == 0 and owner.cleanup_error is None

    stop = takes["stop"]["measurements"]["waypoints"]
    fly = takes["fly_through"]["measurements"]["waypoints"]
    for row in fly:
        assert math.dist(row["incoming_m_s"],row["outgoing_m_s"]) < 1e-10
        assert math.dist(row["incoming_rad_s"],row["outgoing_rad_s"]) < 3e-3
    for fixed, moving in zip(stop[:2],fly[:2],strict=True):
        assert math.hypot(*fixed["outgoing_m_s"]) < .03
        assert math.hypot(*moving["outgoing_m_s"]) > 3
        assert math.hypot(*fixed["outgoing_rad_s"]) < .003
        assert math.hypot(*moving["outgoing_rad_s"]) > .1
    assert abs(fly[-1]["outgoing_m_s"][2]) < 1e-10
    assert math.hypot(*fly[-1]["outgoing_rad_s"]) < .003
    assert world.read_bytes() == before
    if args.project:
        assert project.read_bytes() == manifest
    report = dict(passed=True, rate_hz=HZ, seeks=seeks, exact_half_turn_sign_pairs=6, takes=takes,
        authored_world_sha256=hashlib.sha256(before).hexdigest(),
        executable_sha256=hashlib.sha256(args.binary.read_bytes()).hexdigest(),
        bridge_sha256=hashlib.sha256(args.bridge.read_bytes()).hexdigest(),
        assembly_sha256=hashlib.sha256(args.assembly.read_bytes()).hexdigest())
    (args.output/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print("Verified continuous curved camera playback, bounds, holds, and exact seeks.")


if __name__ == "__main__":
    main()
