#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Author Routine Yard, then open its interactive player or replay native gameplay."""
import argparse
import hashlib
import json
import math
import os
import struct
from pathlib import Path
import subprocess
import sys
import threading
import traceback
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/python"))
from poima_client import RpcError, WorldClient

MODULE = "Poima.Examples.RoutineYardGame"
ROUTE = "a9ef79ade29743a4906c74065a7b4527"
CORNERS = "914dccb701324bc687026fd6585966ec"
CURSOR = "31390cfc469240cbb0daba1bc7bcc4ea"
OVERVIEW = (0, 12, 12)
PITCH = math.atan2(12, 14)
OVERVIEW_FOV = 52
CAPTURE_SIZE = (1280, 540)
STATIONS = [
    (310, "Garden", [-4, 0, 0], [.32, .66, .32]),
    (311, "Workshop", [4, 0, 0], [.72, .40, .18]),
    (312, "Home", [-4, 0, -5], [.27, .40, .76]),
    (313, "Gate", [4, 0, -5], [.66, .34, .65]),
]
ACTIONS = {
    "midnight": (510, "Advance to midnight"),
    "sunrise": (511, "Advance to sunrise"),
    "call": (512, "Call keeper to the gate"),
    "release": (513, "Release the keeper"),
    "save": (514, "Save checkpoint"),
    "load": (515, "Load checkpoint"),
    "resume": (516, "Resume play"),
}


def uid(n):
    return f"{n:032x}"


def ticket():
    return uuid.uuid4().hex


def identity(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def world_operations():
    ops = []

    def component(n, component_type, **value):
        ops.append(dict(op="component.set", id=uid(n), type=component_type, value=value))

    def entity(n, name, position, parent=None, rotation=(0, 0, 0, 1), scale=(1, 1, 1)):
        ops.append(dict(op="entity.create", id=uid(n), name=name, parent=uid(parent) if parent else None))
        component(n, "Transform", position=position, rotation=rotation, scale=scale)

    def box(n, name, position, half, color, solid=False, parent=None):
        entity(n, name, position, parent, scale=[2*x for x in half])
        component(n, "MeshRenderer", primitive="box", visible=True, albedo=color)
        if solid:
            component(n, "BoxCollider", half_extents=[.5, .5, .5], motion="static", mass=1, friction=.5, restitution=0)

    box(1, "Yard floor", [0, -.5, 0], [10, .5, 10], [.20, .24, .20], solid=True)
    box(2, "Stone divider", [0, .8, 0], [.5, .8, 2.8], [.41, .43, .46], solid=True)
    entity(300, "Keeper", [-4, .02, 0])
    component(300, "CharacterController", radius=.3, height=1.8, speed=3, jump_speed=5, camera=None)
    component(300, "game:" + ROUTE, **{CORNERS: [], CURSOR: 0})
    box(301, "Keeper coat", [0, .76, 0], [.27, .52, .20], [.06, .84, .79], parent=300)
    box(302, "Keeper head", [0, 1.47, 0], [.16, .18, .16], [.87, .68, .53], parent=300)
    for n, name, position, color in STATIONS:
        entity(n, name, position)
        box(n + 20, name + " destination", [0, .016, 0], [.85, .016, .85], color, parent=n)
        box(n + 30, name + " marker", [.66, .34, -.66], [.12, .34, .12], color, parent=n)

    entity(100, "Visitor", [0, .02, 8], rotation=[0, 0, 0, 1])
    entity(101, "Visitor camera", [0, 1.62, 0], 100)
    component(100, "CharacterController", radius=.3, height=1.8, speed=4, jump_speed=5, camera=uid(101))
    component(101, "Camera", vertical_fov=75, near=.1, far=60)
    entity(120, "Yard overview", OVERVIEW,
           rotation=[-math.sin(PITCH / 2), 0, 0, math.cos(PITCH / 2)])
    component(120, "Camera", vertical_fov=OVERVIEW_FOV, near=.1, far=60)
    entity(40, "Sun", [0, 0, 0], rotation=[-.3826834323650898, 0, 0, .9238795325112867])
    component(40, "Light", kind="directional", color=[1, .94, .86], intensity=3, enabled=True,
              shadow=dict(enabled=True, distance=50))
    entity(41, "Ambient", [0, 0, 0])
    component(41, "LightingEnvironment", ambient=[.12, .13, .14], exposure=1, shadow_resolution=512)

    def ui(n, kind, name, top, height, action=None):
        panel = n == 500
        ops.append(dict(op="ui.element.set", id=uid(n), element=dict(
            parent=None if panel else uid(500), name=name, kind=kind, text="" if panel else name,
            action=action, visible=True, enabled=True,
            layout=dict(position="absolute", left=dict(unit="dp", value=12),
                        top=dict(unit="dp", value=top), width=dict(unit="dp", value=262 if panel else 238),
                        height=dict(unit="dp", value=height)),
            style=dict(background_color={"panel": "#182024ee", "label": "#00000000", "button": "#39524d"}[kind],
                       color="#f4f5f1", font_size=16))))
    ui(500, "panel", "Keeper controls", 12, 344)
    ui(501, "label", "Waiting for the yard clock", 8, 48)
    for index, (action, (n, name)) in enumerate(ACTIONS.items()):
        ui(n, "button", name, 58 + index * 39, 34, action)
    return ops


class Yard:
    def __init__(self, args, label, evidence):
        self.args, self.label, self.evidence = args, label, evidence
        self.session = None
        self.tick = 0
        self.client = WorldClient.open(str(args.binary), self.native(args.project / "world.json"),
                                       trace_directory=str(args.trace / label), close_timeout=10)

    def native(self, path):
        if self.args.windows_interop and os.name != "nt":
            return subprocess.check_output(["wslpath", "-w", str(path)], text=True, timeout=10).strip()
        return str(path)

    def call(self, method, **params):
        receipt = dict(owner=self.label, method=method, params=params)
        self.evidence["calls"].append(receipt)
        try:
            timeout = threading.TIMEOUT_MAX / 2 if method == "runtime.play" else 60
            receipt["result"] = self.client.call(method, params, timeout=timeout)
        except RpcError as error:
            receipt["error"] = dict(code=error.code, message=error.message)
            raise
        return receipt["result"]

    def configure_saves(self):
        root = self.args.project / "saves"
        root.mkdir(exist_ok=True)
        self.generation = self.call("save.configure", request_id=ticket(), expected_generation=0,
                                    root=self.native(root))["generation"]

    def gameplay(self):
        return dict(hostfxr=self.native(self.args.hostfxr), bridge=self.native(self.args.bridge),
                    assembly=self.native(self.args.assembly), type=MODULE)

    def start(self):
        world = self.call("world.inspect")
        if world["revision"] == 0:
            self.call("component.schema.import", request_id=ticket(), base_revision=0,
                      manifest=json.loads(self.args.manifest.read_text(encoding="utf-8")))
            self.call("world.transact", request_id=ticket(), base_revision=1, ops=world_operations())
            bake = self.call("world.navigation.bake", revision=2, profile=dict(radius=.3, height=1.8, climb=0))
            self.call("world.transact", request_id=ticket(), base_revision=2,
                      ops=[dict(op="navigation.set", asset=bake["asset"])])
        elif not world.get("navigation"):
            raise ValueError("Incomplete project setup. Use a fresh destination for Routine Yard.")
        self.session = ticket()
        self.call("runtime.start", session_id=self.session, revision=self.call("world.inspect")["revision"])
        self.call("runtime.gameplay.load", session_id=self.session, request_id=ticket(), expected_tick=0,
                  expected_revision=0, **self.gameplay())

    def inspect(self):
        return self.call("runtime.inspect", session_id=self.session)

    def module(self):
        return self.call("runtime.gameplay.inspect", session_id=self.session, tick=self.tick)

    def control(self, action):
        state, game = self.inspect(), self.module()
        result = self.call("runtime.ui.activate", request_id=ticket(), session_id=self.session,
                           expected_tick=self.tick, expected_ui_revision=state["ui_revision"],
                           expected_control_sequence=state["control_sequence"],
                           expected_structure_revision=state["structure_revision"],
                           expected_gameplay_revision=game["revision"], id=uid(ACTIONS[action][0]))
        self.session, self.tick = result["current_session_id"], result["current_tick"]
        return result

    def step(self, count):
        remaining = count
        while remaining:
            batch = min(remaining, 120)
            result = self.call("runtime.step", request_id=ticket(), session_id=self.session,
                               expected_tick=self.tick, ticks=batch)
            assert result["current_tick"] == self.tick + batch
            self.session, self.tick = result["current_session_id"], result["current_tick"]
            remaining -= batch

    def snapshot(self):
        params = dict(session_id=self.session, tick=self.tick)
        entity = self.call("runtime.entity", id=uid(300), **params)
        route = self.call("runtime.component.get", id=uid(300), type=ROUTE, **params)
        ui = self.call("runtime.ui.inspect", **params)
        # Each restored owner has a new transport session. Retain the full response
        # in the trace and compare the observed keeper pose and committed fields.
        return dict(tick=self.tick, values=self.module()["module"]["values"],
                    keeper_pose=entity["world_matrix"], route=route["values"], ui=ui["elements"])

    def restore_cold(self):
        self.session = ticket()
        result = self.call("save.load", request_id=ticket(), configuration_generation=self.generation,
                           slot="routine-yard", expected_generation=1, revision=self.call("world.inspect")["revision"],
                           expected_session_id=None, expected_tick=None, expected_gameplay_revision=None,
                           expected_component_revision=None, expected_structure_revision=None,
                           expected_ui_revision=None, expected_control_sequence=None,
                           new_session_id=self.session, gameplay=self.gameplay())
        self.tick = result["tick"]

    def close(self):
        self.client.close()
        code = self.client.transport.returncode
        self.evidence["owners"].append(dict(owner=self.label, exit_code=code))
        if code != 0:
            raise RuntimeError(f"{self.label} engine closed with status {code}")


def position(snapshot):
    return snapshot["keeper_pose"][12:15]


def verify_capture(yard, snapshot, name):
    width, height = CAPTURE_SIZE
    path = yard.args.trace / f"{name}.bmp"
    report = yard.call("runtime.capture", session_id=yard.session, tick=yard.tick,
                       ui_revision=yard.inspect()["ui_revision"], camera=uid(120), path=yard.native(path),
                       width=width, height=height, samples=1, gpu=yard.args.gpu)
    assert report["capture_written"] and report["nvrhi_errors"] == 0, report

    # The coat's authored center is translated by the observed committed keeper matrix.
    matrix = snapshot["keeper_pose"]
    x, y, z = (matrix[12 + i] + .76 * matrix[4 + i] - OVERVIEW[i] for i in range(3))
    depth = -math.sin(PITCH) * y - math.cos(PITCH) * z
    vertical = math.cos(PITCH) * y - math.sin(PITCH) * z
    focal = height / (2 * math.tan(math.radians(OVERVIEW_FOV / 2)))
    px, py = round(width / 2 + focal * x / depth), round(height / 2 - focal * vertical / depth)

    data = path.read_bytes()
    offset, = struct.unpack_from("<I", data, 10)
    bmp_width, bmp_height, planes, bits = struct.unpack_from("<iiHH", data, 18)
    assert data[:2] == b"BM" and bmp_width == width and abs(bmp_height) == height and planes == 1
    assert bits in (24, 32)
    stride = ((width * bits + 31) // 32) * 4

    def is_coat(col, row):
        if bmp_height > 0:
            row = height - 1 - row
        start = offset + row * stride + col * (bits // 8)
        blue, green, red = data[start:start + 3]
        return green - red > 26 and blue - red > 26 and abs(green - blue) < 38

    # Count the distinctive coat color near its expected projection and ask
    # for the same color to be absent at the other authored destinations.
    def count(x, y, radius):
        assert radius <= x < width - radius and radius <= y < height - radius
        return sum(is_coat(col, row) for row in range(y-radius, y+radius+1)
                   for col in range(x-radius, x+radius+1))

    active_pixels = count(px, py, 5)
    other_pixels = []
    for i, (_, _, goal, _) in enumerate(STATIONS, start=1):
        if i == snapshot["values"]["Activity"]:
            continue
        dx, dy, dz = (goal[0] - OVERVIEW[0], .76 - OVERVIEW[1], goal[2] - OVERVIEW[2])
        d = -math.sin(PITCH) * dy - math.cos(PITCH) * dz
        v = math.cos(PITCH) * dy - math.sin(PITCH) * dz
        other_pixels.append(count(round(width / 2 + focal * dx / d), round(height / 2 - focal * v / d), 5))
    result = dict(projected_coat_center=[px, py], coat_pixels=active_pixels,
                  other_station_coat_pixels=other_pixels, sha256=identity(path))
    yard.evidence["captures"][name] = result
    assert active_pixels >= 40 and max(other_pixels) < 10, result


def check_arrival(yard, expected, evidence, name):
    yard.step(420)
    snapshot = yard.snapshot()
    state = snapshot["values"]
    goal = STATIONS[expected - 1][2]
    p = position(snapshot)
    assert state["Activity"] == expected and state["RouteStatus"] == 0 and state["Arrived"], snapshot
    assert math.hypot(p[0] - goal[0], p[2] - goal[2]) < .2, (p, goal)
    evidence["observations"][name] = snapshot
    if yard.args.capture and evidence is yard.evidence:
        verify_capture(yard, snapshot, name)
    return snapshot


def replay(yard, evidence):
    yard.step(1)
    initial = yard.snapshot()
    assert initial["values"]["Scheduled"] == 2 and initial["values"]["Activity"] == 2
    ray = yard.call("runtime.raycast", session_id=yard.session, tick=yard.tick, origin=[-4, .8, 0],
                    direction=[1, 0, 0], distance=8, ignore=[uid(300)])
    assert ray["hit"]["entity"] == uid(2), ray
    route = initial["route"][CORNERS]
    assert len(route) >= 12 and any(abs(z) > 3 for z in route[2::3]), route
    check_arrival(yard, 2, evidence, "workshop_before_2200")
    yard.step(179)
    home = check_arrival(yard, 3, evidence, "home_after_2200")
    yard.control("call")
    yard.step(45)
    pending = yard.snapshot()
    assert pending["values"]["Activity"] == 4 and not pending["values"]["Arrived"], pending
    yard.control("midnight")
    yard.step(1)
    checkpoint = yard.snapshot()
    assert checkpoint["values"]["Scheduled"] == 3 and checkpoint["values"]["Activity"] == 4
    assert checkpoint["values"]["WorldMilliseconds"] == "86401000"
    assert checkpoint["values"]["Plans"] == pending["values"]["Plans"]
    assert checkpoint["route"][CORNERS] == pending["route"][CORNERS]
    assert position(home) != position(checkpoint)
    written = yard.control("save")
    assert written["save_serviced"] and written["save_operation"]["state"] == 3, written
    selected = yard.call("save.inspect", slot="routine-yard")["selected"]
    payload, = (yard.args.project / "saves/slot-routine-yard").glob("p-*.bin")
    assert identity(payload) == selected["sha256"]
    evidence["save_sha256"] = selected["sha256"]
    evidence["observations"]["checkpoint"] = checkpoint
    return continue_replay(yard, evidence)


def continue_replay(yard, evidence):
    yard.control("sunrise")
    yard.step(1)
    sunrise = yard.snapshot()
    assert sunrise["values"]["Scheduled"] == 1 and sunrise["values"]["Activity"] == 4
    gate = check_arrival(yard, 4, evidence, "gate_after_sunrise")
    assert gate["values"]["Plans"] == sunrise["values"]["Plans"]
    yard.control("release")
    return check_arrival(yard, 1, evidence, "garden_after_release")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for n in ("binary", "hostfxr", "bridge", "assembly", "manifest", "project"):
        parser.add_argument("--" + n, required=True, type=lambda s: Path(s).resolve())
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--capture", action="store_true", help="Verify four fixed-camera Vulkan readbacks.")
    parser.add_argument("--windows-interop", action="store_true")
    parser.add_argument("--gpu", type=int, default=0)
    args = parser.parse_args()
    if args.capture and not args.verify:
        parser.error("--capture requires --verify.")
    if args.verify and (args.project.exists() or not __debug__):
        parser.error("Verification needs a fresh project and Python assertions enabled.")
    args.project.mkdir(parents=True, exist_ok=True)
    args.trace = args.project / ("replay" if args.verify else f"play-{ticket()}")
    args.trace.mkdir()
    evidence = dict(passed=False, calls=[], owners=[], observations={}, captures={}, runner_sha256=identity(Path(__file__)),
                    sha256={n: identity(getattr(args, n)) for n in ("binary", "hostfxr", "bridge", "assembly", "manifest")})
    try:
        yard = Yard(args, "first", evidence)
        try:
            yard.configure_saves()
            yard.start()
            if args.verify:
                continued = replay(yard, evidence)
                loaded = yard.control("load")
                assert loaded["save_serviced"] and loaded["runtime_replaced"], loaded
                assert yard.snapshot() == evidence["observations"]["checkpoint"]
                assert continue_replay(yard, dict(observations={})) == continued
            else:
                report = yard.call("runtime.play", session_id=yard.session, request_id=ticket(), expected_tick=0,
                                   controller=uid(100), camera=uid(101), mode="interactive", gpu=args.gpu,
                                   width=1280, height=720)
                if not report["success"]:
                    raise RuntimeError(report)
        finally:
            yard.close()
        if args.verify:
            cold = Yard(args, "cold", evidence)
            try:
                cold.configure_saves()
                cold.restore_cold()
                assert cold.snapshot() == evidence["observations"]["checkpoint"]
                assert continue_replay(cold, dict(observations={})) == continued
            finally:
                cold.close()
        evidence["passed"] = True
    except Exception:
        evidence["error"] = traceback.format_exc()
        print(evidence["error"], file=sys.stderr)
    finally:
        (args.trace / "routine-yard-evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
