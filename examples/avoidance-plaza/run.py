#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Author Avoidance Plaza, then open its interactive player or replay native gameplay."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import threading
import traceback
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/python"))
from poima_client import RpcError, WorldClient

MODULE = "Poima.Examples.AvoidancePlazaGame"
ROUTE = "de45219cfffd45cab2364f6878c39634"
CORNERS = "1ad865dfc09747f08cfa33175cde097d"
CURSOR = "69ee35a118af4ca4b8d6eb660a5208f7"
MODE = "01482b8d3ffa42a99396263a56acf9a0"
PLANS = "31c1395516a041ddb4a6be5b029d15b7"
ARRIVED = "79025ce230ca46bfb2f2a475f783ce5d"
ADJUSTED = "e7524521cf794d6b93b3e2e9c03b65eb"
MARA, IVO, VISITOR = 300, 303, 100
MARA_START, MARA_GOAL = (-4.8, 0), (4.8, 0)
IVO_TRIPS = {
    "solo": None,
    "opposed": ((4.8, 0), (-4.8, 0)),
    "crossing": ((0, 3.6), (0, -4.5)),
    "near-miss": ((4.8, .9), (-4.8, .9)),
    "stopped": ((0, 0), None),
}
ACTIONS = {
    "save": (514, "Save checkpoint"),
    "load": (515, "Load checkpoint"),
    "resume": (516, "Resume play"),
}
RADIUS = .3
END_TICK = 400


def uid(n):
    return f"{n:032x}"


def ticket():
    return uuid.uuid4().hex


def identity(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def world_operations(scenario):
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

    box(1, "Town square", [0, -.5, 0], [8, .5, 8], [.38, .37, .31], solid=True)
    box(2, "Square paving", [0, .012, 0], [6.5, .012, 6], [.53, .48, .39])

    def actor(n, name, trip, goal_id, coat):
        (x, z), goal = trip
        yaw = math.atan2(x - goal[0], z - goal[1]) if goal else 0
        entity(n, name, [x, .02, z], rotation=[0, math.sin(yaw / 2), 0, math.cos(yaw / 2)])
        component(n, "CharacterController", radius=RADIUS, height=1.8, speed=4, jump_speed=5, camera=None)
        component(n, "game:" + ROUTE, **{CORNERS: [], CURSOR: 0, MODE: int(goal is None),
                                        PLANS: 0, ARRIVED: 0, ADJUSTED: 0})
        box(n + 1, name + " coat", [0, .76, 0], [.24, .50, .18], coat, parent=n)
        box(n + 2, name + " head", [0, 1.45, 0], [.15, .19, .15], [.84, .62, .47], parent=n)
        box(n + 50, name + " cap brim", [0, 1.56, -.16], [.20, .04, .12], coat, parent=n)
        if goal:
            gx, gz = goal
            entity(goal_id, name + " destination", [gx, 0, gz])
            box(goal_id + 10, name + " destination paving", [gx, .031, gz], [.64, .012, .64], coat)
        else:
            box(210, "Noticeboard", [.85, 1.25, -.12], [.075, .32, .42], [.27, .18, .09])

    actor(MARA, "Mara", (MARA_START, MARA_GOAL), 310, [.06, .76, .68])
    if IVO_TRIPS[scenario]:
        actor(IVO, "Ivo", IVO_TRIPS[scenario], 311, [.83, .29, .13])

    entity(VISITOR, "Visitor", [0, .02, 6.2])
    entity(101, "Visitor camera", [0, 1.62, 0], VISITOR)
    component(VISITOR, "CharacterController", radius=RADIUS, height=1.8, speed=4, jump_speed=5, camera=uid(101))
    component(101, "Camera", vertical_fov=75, near=.1, far=60)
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
                        top=dict(unit="dp", value=top), width=dict(unit="dp", value=308 if panel else 284),
                        height=dict(unit="dp", value=height)),
            style=dict(background_color={"panel": "#182024ee", "label": "#00000000", "button": "#39524d"}[kind],
                       color="#f4f5f1", font_size=16))))
    ui(500, "panel", "Plaza controls", 12, 181)
    ui(501, "label", "Avoidance Plaza", 8, 52)
    for index, (action, (n, name)) in enumerate(ACTIONS.items()):
        ui(n, "button", name, 64 + index * 35, 34, action)
    return ops


class Plaza:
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
            operations = world_operations(self.args.scenario)
            operations.append(dict(op="physics_checkpoint.set", definition=dict(version=1)))
            self.call("world.transact", request_id=ticket(), base_revision=1, ops=operations)
            bake = self.call("world.navigation.bake", revision=2, profile=dict(radius=.3, height=1.8, climb=0))
            self.call("world.transact", request_id=ticket(), base_revision=2,
                      ops=[dict(op="navigation.set", asset=bake["asset"])])
        elif not world.get("navigation"):
            raise ValueError("Incomplete project setup. Use a fresh destination for Avoidance Plaza.")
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

    def step(self):
        result = self.call("runtime.step", request_id=ticket(), session_id=self.session,
                           expected_tick=self.tick, ticks=1)
        assert result["current_tick"] == self.tick + 1
        self.session, self.tick = result["current_session_id"], result["current_tick"]

    def snapshot(self):
        params = dict(session_id=self.session, tick=self.tick)
        actors = {}
        for name, entity in [("mara", MARA), ("ivo", IVO)]:
            if entity == IVO and self.args.scenario == "solo":
                continue
            pose = self.call("runtime.entity", id=uid(entity), **params)
            route = self.call("runtime.component.get", id=uid(entity), type=ROUTE, **params)
            actors[name] = dict(pose=pose["world_matrix"], velocity=pose["velocity"], walk=route["values"])
        ui = self.call("runtime.ui.inspect", **params)
        return dict(tick=self.tick, values=self.module()["module"]["values"], actors=actors, ui=ui["elements"])

    def restore_cold(self):
        self.session = ticket()
        result = self.call("save.load", request_id=ticket(), configuration_generation=self.generation,
                           slot="avoidance-plaza", expected_generation=1, revision=self.call("world.inspect")["revision"],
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


def position(snapshot, actor):
    return snapshot["actors"][actor]["pose"][12:15]


def walk(snapshot, actor):
    return snapshot["actors"][actor]["walk"]


def plane(snapshot, actor):
    return tuple(position(snapshot, actor)[::2])


def check_goal(sample, actor, goal):
    assert math.dist(plane(sample, actor), goal) < .1, sample
    state = walk(sample, actor)
    assert state[ARRIVED] and state[PLANS] == 1, sample
    assert math.dist(state[CORNERS][-3::2], goal) < 1e-5, sample


def simulate(plaza, stop, observations, *, until_adjusted=False):
    while plaza.tick < stop:
        plaza.step()
        sample = plaza.snapshot()
        if "ivo" in sample["actors"]:
            separation = math.dist(plane(sample, "mara"), plane(sample, "ivo"))
            assert separation >= 2 * RADIUS, sample
        assert not sample["values"]["WithoutClearCandidate"], sample
        observations[str(sample["tick"])] = sample
        if until_adjusted and sample["values"]["AdjustedTicks"] == 1:
            return sample
    return sample


def check_trace(plaza, evidence):
    samples = list(evidence["observations"].values())
    final = samples[-1]
    scenario = plaza.args.scenario
    check_goal(final, "mara", MARA_GOAL)
    if scenario in ("solo", "near-miss"):
        assert not final["values"]["AdjustedTicks"], final
        assert max(abs(plane(sample, "mara")[1]) for sample in samples) < 1e-6
    else:
        assert final["values"]["AdjustedTicks"] > 0, final
    trip = IVO_TRIPS[scenario]
    if trip and trip[1] is not None:
        check_goal(final, "ivo", trip[1])
    if scenario == "stopped":
        assert all(plane(sample, "ivo") == trip[0] for sample in samples)
    for actor in final["actors"]:
        initial_route = walk(samples[0], actor)[CORNERS]
        assert all(walk(sample, actor)[CORNERS] == initial_route for sample in samples)
        assert all(max(map(abs, plane(sample, actor))) < 6 for sample in samples)
    if trip:
        evidence["min_separation"] = min(math.dist(plane(sample, "mara"), plane(sample, "ivo")) for sample in samples)
    evidence["adjusted_ticks"] = final["values"]["AdjustedTicks"]


def replay(plaza, evidence):
    observations = evidence["observations"]
    route = plaza.call("runtime.navigation.path", session_id=plaza.session, tick=plaza.tick,
                       structure_revision=0, entity=uid(MARA), goal=[MARA_GOAL[0], 0, MARA_GOAL[1]])
    assert route["path"]["status"] == "complete" and len(route["path"]["corners"]) == 2, route
    assert not route["obstacles"] and not route["obstacle_filtered"], route
    if plaza.args.scenario == "stopped":
        hit = plaza.call("runtime.raycast", session_id=plaza.session, tick=plaza.tick,
                         origin=[MARA_START[0], .85, MARA_START[1]], direction=[1, 0, 0],
                         distance=MARA_GOAL[0] - MARA_START[0], ignore=[uid(MARA)])["hit"]
        assert hit and hit["entity"] == uid(IVO), hit
    first = simulate(plaza, END_TICK, observations, until_adjusted=plaza.args.scenario == "opposed")
    initial = observations["1"]
    assert walk(initial, "mara")[CORNERS] == [value for corner in route["path"]["corners"] for value in corner], initial
    if plaza.args.scenario == "opposed":
        assert first["values"]["AdjustedTicks"] == 1, first
        # Save after a bounded number of adjusted ticks, while both actors are moving.
        plaza.step()
        checkpoint = plaza.snapshot()
        observations[str(checkpoint["tick"])] = checkpoint
        assert checkpoint["values"]["AdjustedTicks"] >= 1, checkpoint
        speeds = [math.hypot(*actor["velocity"][::2]) for actor in checkpoint["actors"].values()]
        assert min(speeds) > 1.5 and abs(speeds[0] - speeds[1]) > .5, checkpoint
        written = plaza.control("save")
        assert written["save_serviced"] and written["save_operation"]["state"] == 3, written
        selected = plaza.call("save.inspect", slot="avoidance-plaza")["selected"]
        payload, = (plaza.args.project / "saves/slot-avoidance-plaza").glob("p-*.bin")
        assert identity(payload) == selected["sha256"]
        saved = json.loads(payload.read_bytes())["snapshot"]["payload"]
        assert "physical" in saved
        evidence["save_sha256"] = selected["sha256"]
        evidence["checkpoint_tick"] = checkpoint["tick"]
        simulate(plaza, END_TICK, observations)
    check_trace(plaza, evidence)


def differences(expected, observed, path=""):
    if type(expected) is not type(observed):
        return [dict(path=path, expected=expected, observed=observed)]
    if isinstance(expected, dict) and expected.keys() == observed.keys():
        return [delta for key in expected
                for delta in differences(expected[key], observed[key], f"{path}/{key}")]
    if isinstance(expected, list) and len(expected) == len(observed):
        return [delta for index, (left, right) in enumerate(zip(expected, observed))
                for delta in differences(left, right, f"{path}/{index}")]
    if expected != observed:
        return [dict(path=path, expected=expected, observed=observed)]
    return []


def observe_restored(plaza, evidence, reference, phase):
    observations = {str(plaza.tick): plaza.snapshot()}
    evidence["restored_observations"][phase] = observations
    simulate(plaza, END_TICK, observations)
    evidence["differences"][phase] = differences(reference, observations)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for n in ("binary", "hostfxr", "bridge", "assembly", "manifest", "project"):
        parser.add_argument("--" + n, required=True, type=lambda s: Path(s).resolve())
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--scenario", choices=IVO_TRIPS, default="opposed")
    parser.add_argument("--windows-interop", action="store_true")
    parser.add_argument("--gpu", type=int, default=0)
    args = parser.parse_args()
    if args.verify and (args.project.exists() or not __debug__):
        parser.error("Verification needs a fresh project and Python assertions enabled.")
    args.project.mkdir(parents=True, exist_ok=True)
    args.trace = args.project / ("replay" if args.verify else f"play-{ticket()}")
    args.trace.mkdir()
    evidence = dict(passed=False, scenario=args.scenario, calls=[], owners=[], observations={}, restored_observations={}, differences={},
                    runner_sha256=identity(Path(__file__)),
                    sha256={n: identity(getattr(args, n)) for n in ("binary", "hostfxr", "bridge", "assembly", "manifest")})
    try:
        yard = Plaza(args, "first", evidence)
        try:
            yard.configure_saves()
            yard.start()
            if args.verify:
                replay(yard, evidence)
                if args.scenario == "opposed":
                    reference = {name: obs for name, obs in evidence["observations"].items()
                                 if int(name) >= evidence["checkpoint_tick"]}
                    loaded = yard.control("load")
                    assert loaded["save_serviced"] and loaded["runtime_replaced"], loaded
                    observe_restored(yard, evidence, reference, "warm")
            else:
                report = yard.call("runtime.play", session_id=yard.session, request_id=ticket(), expected_tick=0,
                                   controller=uid(100), camera=uid(101), mode="interactive", gpu=args.gpu,
                                   width=1280, height=720)
                if not report["success"]:
                    raise RuntimeError(report)
        finally:
            yard.close()
        if args.verify and args.scenario == "opposed":
            cold = Plaza(args, "cold", evidence)
            try:
                cold.configure_saves()
                cold.restore_cold()
                observe_restored(cold, evidence, reference, "cold")
            finally:
                cold.close()
        for owner, delta in evidence["differences"].items():
            if delta:
                print(f"{owner} restore: {len(delta)} exact differences. First difference: {delta[0]}",
                      file=sys.stderr)
        evidence["passed"] = not any(evidence["differences"].values())
    except Exception:
        evidence["error"] = traceback.format_exc()
        print(evidence["error"], file=sys.stderr)
    finally:
        (args.trace / "avoidance-plaza-evidence.json").write_text(json.dumps(evidence, separators=(",", ":")) + "\n", encoding="utf-8")
    return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
