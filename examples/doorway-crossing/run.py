#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Author Doorway Crossing, then open its interactive player or replay native gameplay."""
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

MODULE = "Poima.Examples.DoorwayCrossingGame"
ROUTE = "754c1ef1ca5045a2905224d7a68330e0"
CORNERS = "872239bc0ee6425f98bb340626616419"
CURSOR = "c6bbc9048a4f4f8485753da44af0e6e4"
STAGE = "e9fa70d844ba4c9bb582a79c737e1608"
SIDE = "53fe4de69f7d437bb8805a43b4011e5e"
PLANS = "3e16485087f44ae68c14c27cd85762b2"
AT_STATION, TO_BAY, WAITING, CROSSING, TO_STATION = range(5)
MARA, IVO, VISITOR = 300, 303, 100
ACTIONS = {
    "save": (514, "Save checkpoint"),
    "load": (515, "Load checkpoint"),
    "resume": (516, "Resume play"),
}
STATIONS = [(-4, 0, -1.45), (4, 0, 1.45)]
BAYS = [(-1.75, 0, -1.45), (1.75, 0, 1.45)]
EXITS = [(-2.5, 0, 0), (2.5, 0, 0)]
GAP = 1.15
WALL_HALF = .18
RADIUS = .3
VISITOR_YAW = -1.05
BLOCKED_CAPTION = "Mara waiting for the doorway to clear"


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

    box(1, "Stone courtyard", [0, -.5, 0], [7, .5, 4.8], [.35, .38, .36], solid=True)
    half_length = (5 - GAP / 2) / 2
    for n, sign in [(2, -1), (3, 1)]:
        box(n, "Masonry by the doorway", [0, 1.15, sign * (half_length + GAP / 2)],
            [WALL_HALF, 1.15, half_length], [.55, .45, .34], solid=True)
    box(4, "Door lintel", [0, 2.32, 0], [WALL_HALF, .15, GAP / 2], [.48, .35, .24])
    for side, (name, entity_id, color) in enumerate([
        ("Mara", MARA, [.06, .79, .69]), ("Ivo", IVO, [.83, .29, .13])
    ]):
        x, _, z = STATIONS[side]
        direction = -1 if side == 0 else 1
        entity(entity_id, name, [x, .02, z], rotation=[0, direction * math.sqrt(.5), 0, math.sqrt(.5)])
        component(entity_id, "CharacterController", radius=RADIUS, height=1.8, speed=3, jump_speed=5, camera=None)
        component(entity_id, "game:" + ROUTE, **{CORNERS: [], CURSOR: 0, STAGE: AT_STATION,
                                                SIDE: side + 1, PLANS: 0})
        box(entity_id + 1, name + " coat", [0, .76, 0], [.24, .50, .18], color, parent=entity_id)
        box(entity_id + 2, name + " head", [0, 1.45, 0], [.15, .19, .15], [.84, .62, .47], parent=entity_id)
        box(entity_id + 100, name + " cap brim", [0, 1.56, -.16], [.20, .04, .12], color, parent=entity_id)

    for side, name in enumerate(("West", "East")):
        x, _, z = STATIONS[side]
        sign = -1 if side == 0 else 1
        entity(310 + side, name + " stall", STATIONS[side])
        entity(320 + side, name + " waiting bay", BAYS[side])
        entity(330 + side, name + " clear point", EXITS[side])
        box(340 + side, name + " stall paving", [x, .016, z], [.67, .016, .67], [.49, .37, .24])
        box(350 + side * 4, name + " workbench", [x + sign * 1.2, .62, z],
            [.36, .12, .73], [.51, .32, .18], solid=True)
        for leg, offset in enumerate((-.48, .48)):
            box(351 + side * 4 + leg, name + " workbench leg", [x + sign * 1.2, .27, z + offset],
                [.16, .27, .15], [.38, .25, .16])
        box(360 + side, name + " bay paving", [BAYS[side][0], .016, BAYS[side][2]],
            [.49, .016, .49], [.26, .43, .65])
    box(370, "Door threshold", [0, .016, 0], [.48, .016, GAP / 2], [.55, .48, .35])

    entity(VISITOR, "Visitor", [-3, .02, 2.2],
           rotation=[0, math.sin(VISITOR_YAW / 2), 0, math.cos(VISITOR_YAW / 2)])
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
    ui(500, "panel", "Doorway controls", 12, 205)
    ui(501, "label", "Doorway Crossing", 8, 66)
    for index, (action, (n, name)) in enumerate(ACTIONS.items()):
        ui(n, "button", name, 78 + index * 39, 34, action)
    return ops


class Doorway:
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
            operations = world_operations()
            operations.append(dict(op="physics_checkpoint.set", definition=dict(version=1)))
            self.call("world.transact", request_id=ticket(), base_revision=1, ops=operations)
            bake = self.call("world.navigation.bake", revision=2, profile=dict(radius=.3, height=1.8, climb=0))
            self.call("world.transact", request_id=ticket(), base_revision=2,
                      ops=[dict(op="navigation.set", asset=bake["asset"])])
        elif not world.get("navigation"):
            raise ValueError("Incomplete project setup. Use a fresh destination for Doorway Crossing.")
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

    def step(self, count, move=None, look=None):
        remaining = count
        while remaining:
            batch = min(remaining, 120)
            params = dict(request_id=ticket(), session_id=self.session, expected_tick=self.tick, ticks=batch)
            if move is not None or look is not None:
                params["inputs"] = [dict(entity=uid(VISITOR), move=move or [0, 0], look=look or [0, 0])]
            result = self.call("runtime.step", **params)
            assert result["current_tick"] == self.tick + batch
            self.session, self.tick = result["current_session_id"], result["current_tick"]
            remaining -= batch

    def snapshot(self):
        params = dict(session_id=self.session, tick=self.tick)
        actors = {}
        for name, entity in [("mara", MARA), ("ivo", IVO), ("visitor", VISITOR)]:
            pose = self.call("runtime.entity", id=uid(entity), **params)
            actors[name] = dict(pose=pose["world_matrix"])
            if entity != VISITOR:
                route = self.call("runtime.component.get", id=uid(entity), type=ROUTE, **params)
                actors[name]["walk"] = route["values"]
        ui = self.call("runtime.ui.inspect", **params)
        return dict(tick=self.tick, values=self.module()["module"]["values"], actors=actors, ui=ui["elements"])

    def restore_cold(self):
        self.session = ticket()
        result = self.call("save.load", request_id=ticket(), configuration_generation=self.generation,
                           slot="doorway-crossing", expected_generation=1, revision=self.call("world.inspect")["revision"],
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


def check_station(snapshot, actor, side):
    goal = STATIONS[side - 1]
    x, _, z = position(snapshot, actor)
    state = walk(snapshot, actor)
    assert math.hypot(x - goal[0], z - goal[2]) < .2, snapshot
    assert state[SIDE] == side and state[STAGE] == AT_STATION, snapshot


def jamb_distance(x, z):
    return math.hypot(max(abs(x) - WALL_HALF, 0), max(GAP / 2 - abs(z), 0))


def clearance(snapshot):
    positions = [position(snapshot, actor) for actor in ("mara", "ivo")]
    ap, bp = positions
    separation = math.hypot(ap[0] - bp[0], ap[2] - bp[2])
    assert separation > 2 * RADIUS, snapshot
    occupants = []
    min_jamb_distance = math.inf
    for name, (x, _, z) in zip(("mara", "ivo"), positions):
        # Test the controller center against both solid doorway jambs.
        gap_distance = jamb_distance(x, z)
        assert gap_distance >= RADIUS, snapshot
        min_jamb_distance = min(min_jamb_distance, gap_distance)
        if abs(x) < WALL_HALF + RADIUS:
            occupants.append(name)
    assert len(occupants) <= 1, snapshot
    if occupants:
        owner = MARA if occupants[0] == "mara" else IVO
        assert snapshot["values"]["Owner"] == uid(owner), snapshot
    return separation, min_jamb_distance, occupants


def simulate(village, ticks, evidence, move=None, look=None):
    observations = evidence["observations"]
    for offset in range(ticks):
        village.step(1, move, look if offset == 0 else None)
        sample = village.snapshot()
        separation, nearest_jamb, occupants = clearance(sample)
        observations[str(sample["tick"])] = sample
        evidence["min_separation"] = min(evidence.get("min_separation", math.inf), separation)
        evidence["min_jamb_distance"] = min(evidence.get("min_jamb_distance", math.inf), nearest_jamb)
        evidence.setdefault("occupants", []).extend(occupants)
        if village.args.blocked:
            visitor = position(sample, "visitor")[::2]
            assert jamb_distance(*visitor) >= RADIUS, sample
            clearance_to_visitor = min(math.dist(visitor, position(sample, actor)[::2])
                                       for actor in ("mara", "ivo"))
            assert clearance_to_visitor > 2 * RADIUS, sample
            evidence["min_visitor_separation"] = min(evidence.get("min_visitor_separation", math.inf),
                                                     clearance_to_visitor)
            assert not occupants or abs(visitor[0]) >= WALL_HALF + RADIUS, sample
    return sample


def approach_tick(village, evidence):
    if village.args.blocked and 35 <= village.tick + 1 <= 69:
        turn = [-math.degrees(VISITOR_YAW), 0] if village.tick + 1 == 35 else None
        return simulate(village, 1, evidence, move=[1, 0], look=turn)
    return simulate(village, 1, evidence)


def check_obstruction(sample, reference):
    assert BLOCKED_CAPTION in caption(sample), sample
    assert sample["values"]["Owner"] == uid(MARA) and sample["values"]["Grants"] == 1, sample
    assert walk(sample, "mara") == walk(reference, "mara"), sample
    assert walk(sample, "ivo")[STAGE] == WAITING, sample
    assert position(sample, "mara")[::2] == position(reference, "mara")[::2], sample


def threshold_hit(village):
    return village.call("runtime.raycast", session_id=village.session, tick=village.tick,
                        origin=[-1.5, .85, 0], direction=[1, 0, 0], distance=3,
                        ignore=[uid(MARA), uid(IVO)])["hit"]


def occupy_threshold(village, evidence, granted):
    alongside = simulate(village, 69 - village.tick, evidence, move=[1, 0])
    observations = evidence["observations"]
    assert all(BLOCKED_CAPTION not in caption(observations[str(tick)]) for tick in range(granted["tick"], 70))
    assert math.dist(position(granted, "mara"), position(alongside, "mara")) > .15, alongside
    assert math.dist(position(granted, "visitor"), position(alongside, "visitor")) > .6, alongside
    simulate(village, 32, evidence, move=[0, 1])
    in_threshold = simulate(village, 10, evidence, move=[1, 0])
    visitor_x, _, visitor_z = position(in_threshold, "visitor")
    assert abs(visitor_x) < WALL_HALF and abs(visitor_z) < GAP / 2 - RADIUS, in_threshold
    checkpoint = simulate(village, 8, evidence)
    hit = threshold_hit(village)
    assert hit and hit["entity"] == uid(VISITOR), hit
    for tick in range(in_threshold["tick"], checkpoint["tick"] + 1):
        check_obstruction(observations[str(tick)], in_threshold)
    evidence["visitor_alongside_tick"] = alongside["tick"]
    evidence["threshold_entry_tick"] = in_threshold["tick"]
    return checkpoint


def clear_threshold(village, evidence):
    checkpoint = evidence["observations"][str(village.tick)]
    hit = threshold_hit(village)
    assert hit and hit["entity"] == uid(VISITOR), hit
    held = simulate(village, 8, evidence)
    for tick in range(checkpoint["tick"], held["tick"] + 1):
        check_obstruction(evidence["observations"][str(tick)], checkpoint)
    simulate(village, 10, evidence, move=[-1, 0])
    backed_out = simulate(village, 32, evidence, move=[0, -1])
    assert threshold_hit(village) is None
    for tick in range(held["tick"], backed_out["tick"] + 1):
        sample = evidence["observations"][str(tick)]
        if BLOCKED_CAPTION not in caption(sample):
            for moving_tick in range(tick, backed_out["tick"] + 1):
                moving = evidence["observations"][str(moving_tick)]
                assert "Mara crossing" in caption(moving), moving
            assert sample["values"]["Owner"] == uid(MARA), sample
            assert walk(sample, "mara")[PLANS] == walk(checkpoint, "mara")[PLANS], sample
            assert math.dist(position(backed_out, "mara"), position(checkpoint, "mara")) > .2, backed_out
            evidence["resumed_tick"] = tick
            break
    else:
        raise AssertionError("Mara did not resume after the visitor cleared her route.")


def replay(village, evidence):
    initial = simulate(village, 1, evidence)
    assert walk(initial, "mara")[STAGE] == TO_BAY and walk(initial, "ivo")[STAGE] == TO_BAY, initial
    # The authored starts and approach distances are symmetric. Keep sampling
    # until both actors request the passage on the same committed tick.
    for _ in range(100):
        waiting = approach_tick(village, evidence)
        if all(walk(waiting, actor)[STAGE] == WAITING for actor in ("mara", "ivo")):
            break
    else:
        raise AssertionError("Both actors did not arrive at their bays together.")
    assert waiting["values"]["Grants"] == 0, waiting
    granted = approach_tick(village, evidence)
    assert granted["values"]["Owner"] == uid(MARA), granted
    assert walk(granted, "mara")[STAGE] == CROSSING and walk(granted, "ivo")[STAGE] == WAITING, granted
    checkpoint = (occupy_threshold(village, evidence, granted) if village.args.blocked
                  else simulate(village, 12, evidence))
    assert checkpoint["values"]["Owner"] == uid(MARA) and walk(checkpoint, "ivo")[STAGE] == WAITING, checkpoint
    assert walk(checkpoint, "mara")[STAGE] == CROSSING, checkpoint
    written = village.control("save")
    assert written["save_serviced"] and written["save_operation"]["state"] == 3, written
    selected = village.call("save.inspect", slot="doorway-crossing")["selected"]
    payload, = (village.args.project / "saves/slot-doorway-crossing").glob("p-*.bin")
    assert identity(payload) == selected["sha256"]
    saved = json.loads(payload.read_bytes())["snapshot"]["payload"]
    assert "physical" in saved
    evidence["save_sha256"] = selected["sha256"]
    evidence["checkpoint_tick"] = checkpoint["tick"]
    continue_replay(village, evidence)
    verify_handovers(evidence)


def continue_replay(village, evidence):
    first_deadline = 430
    if village.args.blocked:
        clear_threshold(village, evidence)
        first_deadline = 470
    first_arrival = simulate(village, first_deadline - village.tick, evidence)
    check_station(first_arrival, "mara", 2)
    check_station(first_arrival, "ivo", 1)
    assert first_arrival["values"]["Grants"] == 2, first_arrival
    assert first_arrival["values"]["Owner"] == uid(0), first_arrival
    assert first_arrival["values"]["LastGranted"] == uid(IVO), first_arrival

    village.step(479 - village.tick)
    second_arrival = simulate(village, 430, evidence)
    check_station(second_arrival, "mara", 1)
    check_station(second_arrival, "ivo", 2)
    assert second_arrival["values"]["Grants"] == 4, second_arrival
    assert second_arrival["values"]["Owner"] == uid(0), second_arrival
    for actor in ("mara", "ivo"):
        assert walk(second_arrival, actor)[PLANS] == 6, second_arrival
    assert set(evidence["occupants"]) == {"mara", "ivo"}, evidence["occupants"]


def caption(sample):
    return next(row["text"] for row in sample["ui"] if row["id"] == uid(501))


def verify_handovers(evidence):
    observations = evidence["observations"]
    transitions = []
    for sample in observations.values():
        grants = sample["values"]["Grants"]
        if grants == len(transitions):
            continue
        assert grants == len(transitions) + 1, sample
        transitions.append(sample)
    assert [sample["values"]["Owner"] for sample in transitions] == [
        uid(MARA), uid(IVO), uid(MARA), uid(IVO)]

    encounters = []
    for admitted, handover in zip(transitions[::2], transitions[1::2]):
        admission_tick, handover_tick = admitted["tick"], handover["tick"]
        simultaneous = observations[str(admission_tick - 1)]
        assert all(walk(simultaneous, actor)[STAGE] == WAITING for actor in ("mara", "ivo")), simultaneous
        assert "Mara crossing" in caption(admitted) and "Ivo waiting in the bay" in caption(admitted), admitted
        assert "Ivo crossing" in caption(handover), handover
        bay = position(simultaneous, "ivo")[::2]
        for tick in range(admission_tick, handover_tick):
            waiting = observations[str(tick)]
            assert walk(waiting, "ivo")[STAGE] == WAITING and position(waiting, "ivo")[::2] == bay, waiting
        cleared = observations[str(handover_tick - 1)]
        assert walk(cleared, "mara")[STAGE] == TO_STATION, cleared
        cleared_x = position(cleared, "mara")[0]
        assert abs(cleared_x) > 2.3, cleared
        encounters.append(dict(arrival_tick=simultaneous["tick"], admission_tick=admission_tick,
                               handover_tick=handover_tick, first_actor_clear_x=cleared_x))
    evidence["encounters"] = encounters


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


def observe_restored(village, evidence, reference, phase):
    observations = {str(village.tick): village.snapshot()}
    evidence["restored_observations"][phase] = observations
    continue_replay(village, dict(observations=observations))
    evidence["differences"][phase] = differences(reference, observations)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for n in ("binary", "hostfxr", "bridge", "assembly", "manifest", "project"):
        parser.add_argument("--" + n, required=True, type=lambda s: Path(s).resolve())
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--blocked", action="store_true", help="Drive a visitor through the blocked-door replay.")
    parser.add_argument("--windows-interop", action="store_true")
    parser.add_argument("--gpu", type=int, default=0)
    args = parser.parse_args()
    if args.blocked and not args.verify:
        parser.error("--blocked requires --verify.")
    if args.verify and (args.project.exists() or not __debug__):
        parser.error("Verification needs a fresh project and Python assertions enabled.")
    args.project.mkdir(parents=True, exist_ok=True)
    args.trace = args.project / ("replay" if args.verify else f"play-{ticket()}")
    args.trace.mkdir()
    evidence = dict(passed=False, blocked=args.blocked, calls=[], owners=[], observations={}, restored_observations={}, differences={},
                    runner_sha256=identity(Path(__file__)),
                    sha256={n: identity(getattr(args, n)) for n in ("binary", "hostfxr", "bridge", "assembly", "manifest")})
    try:
        yard = Doorway(args, "first", evidence)
        try:
            yard.configure_saves()
            yard.start()
            if args.verify:
                replay(yard, evidence)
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
        if args.verify:
            cold = Doorway(args, "cold", evidence)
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
        (args.trace / "doorway-crossing-evidence.json").write_text(json.dumps(evidence, separators=(",", ":")) + "\n", encoding="utf-8")
    return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
