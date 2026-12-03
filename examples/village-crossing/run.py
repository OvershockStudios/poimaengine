#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Author Village Crossing, then open its interactive player or replay native gameplay."""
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

MODULE = "Poima.Examples.VillageCrossingGame"
ROUTE = "f610ca26f03d41758ab2956ed2b49206"
SOCIAL = "d877e3f507e14011ad7652d7d9586bea"
PARTNERS = "91602b5ae14e4203990e398b8b26ee1a"
COMPLETED = "54f94998bbdf4985a72f0f5d13b6b627"
DWELL = "040cb801947545eeac8249850d769ebe"
FAMILIAR = "e6538d4ab5274fd1ada13f4d0da29481"
MEMORY_TICKS = 120
CORNERS = "ecb450bcb079478f813067eb7bb71e6c"
CURSOR = "d06bc683ee24417c8b858d5723f75b16"
MARA, IVO, VISITOR = 300, 303, 100
SCHEDULED = "3c8f43749d594b62bd355ffc857a8659"
DESTINATION = "18ece38fce4341a39fb936f167580fa9"
PLANS = "29db6d3627494cfbbf9168f64183f895"
ARRIVED = "d7ce71915db5407b903d290d269f3191"
NOTICED = "a57c3f8e139a40fa9d9907a559bd8d89"
PITCH = math.atan2(10, 12)
STATIONS = [
    (310, "Orchard", [4, 0, -.8], [.38, .57, .30]),
    (311, "Workshop", [-4, 0, .8], [.65, .37, .19]),
    (312, "Well", [-4, 0, -4], [.33, .48, .61]),
    (313, "Storehouse", [4, 0, -4], [.71, .62, .42]),
]
ACTIONS = {
    "midmorning": (510, "Advance to 08:10"),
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

    box(1, "Village green", [0, -.5, 0], [10, .5, 9], [.20, .29, .20], solid=True)
    box(2, "Footpath", [0, .008, 0], [5.4, .008, 1.55], [.56, .45, .29])
    for n, name, x, z, direction, color in [
        (MARA, "Mara", -3.7, -.8, -1, [.06, .80, .70]),
        (IVO, "Ivo", 3.7, .8, 1, [.80, .22, .11]),
    ]:
        entity(n, name, [x, .02, z], rotation=[0, direction * math.sqrt(.5), 0, math.sqrt(.5)])
        component(n, "CharacterController", radius=.3, height=1.8, speed=3, jump_speed=5, camera=None)
        component(n, "game:" + ROUTE, **{CORNERS: [], CURSOR: 0, SCHEDULED: 0, DESTINATION: 0,
                                        PLANS: 0, ARRIVED: 0, NOTICED: 0})
        component(n, "game:" + SOCIAL, **{PARTNERS: [], COMPLETED: [], DWELL: 0, FAMILIAR: 0})
        box(n + 1, name + " coat", [0, .76, 0], [.26, .50, .19], color, parent=n)
        box(n + 2, name + " head", [0, 1.45, 0], [.15, .19, .15], [.83, .61, .45], parent=n)
        box(n + 50, name + " cap brim", [0, 1.55, -.17], [.22, .035, .12], color, parent=n)
        box(n + 51, name + " cap", [0, 1.64, 0], [.18, .08, .17], color, parent=n)
    for n, name, position, color in STATIONS:
        entity(n, name, position)
        box(n + 20, name + " paving", [0, .016, 0], [.85, .016, .85], color, parent=n)

    for n, x, z in [(200, 5.8, -1.1), (202, 7.1, -.5), (204, 6.4, -2.7)]:
        box(n, "Orchard trunk", [x, .85, z], [.13, .85, .13], [.39, .23, .13], solid=True)
        box(n + 1, "Orchard leaves", [x, 2, z], [.63, .50, .58], [.24, .46, .19])
    box(210, "Workshop table", [-5.5, .72, .8], [.34, .12, .72], [.56, .34, .21], solid=True)
    for n, z in [(211, .3), (212, 1.3)]:
        box(n, "Workshop table leg", [-5.5, .33, z], [.18, .33, .12], [.38, .23, .14])
    box(213, "Well curb", [-5.5, .26, -4], [.62, .26, .62], [.45, .52, .56], solid=True)
    box(214, "Well cover", [-5.5, .57, -4], [.38, .06, .38], [.18, .26, .31])
    box(215, "Storehouse", [5.7, .93, -4], [.72, .93, .83], [.71, .55, .29], solid=True)
    box(216, "Storehouse roof", [5.7, 1.97, -4], [.83, .13, .95], [.40, .25, .18])

    entity(VISITOR, "Visitor", [0, .02, 4])
    entity(101, "Visitor camera", [0, 1.62, 0], VISITOR)
    component(VISITOR, "CharacterController", radius=.3, height=1.8, speed=4, jump_speed=5, camera=uid(101))
    component(101, "Camera", vertical_fov=75, near=.1, far=60)
    entity(120, "Village overview", [0, 10, 12],
           rotation=[-math.sin(PITCH / 2), 0, 0, math.cos(PITCH / 2)])
    component(120, "Camera", vertical_fov=52, near=.1, far=60)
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
    ui(500, "panel", "Village controls", 12, 244)
    ui(501, "label", "Village Crossing", 8, 66)
    for index, (action, (n, name)) in enumerate(ACTIONS.items()):
        ui(n, "button", name, 78 + index * 39, 34, action)
    return ops


class Village:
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
            if self.args.contact_checkpoint:
                operations.append(dict(op="physics_checkpoint.set", definition=dict(version=1)))
            self.call("world.transact", request_id=ticket(), base_revision=1, ops=operations)
            bake = self.call("world.navigation.bake", revision=2, profile=dict(radius=.3, height=1.8, climb=0))
            self.call("world.transact", request_id=ticket(), base_revision=2,
                      ops=[dict(op="navigation.set", asset=bake["asset"])])
        elif not world.get("navigation"):
            raise ValueError("Incomplete project setup. Use a fresh destination for Village Crossing.")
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

    def step(self, count, move=None):
        remaining = count
        while remaining:
            batch = min(remaining, 120)
            result = self.call("runtime.step", request_id=ticket(), session_id=self.session,
                               expected_tick=self.tick, ticks=batch,
                               inputs=[] if move is None else [dict(entity=uid(VISITOR), move=move)])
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
                social = self.call("runtime.component.get", id=uid(entity), type=SOCIAL, **params)
                actors[name]["social"] = social["values"]
        ui = self.call("runtime.ui.inspect", **params)
        return dict(tick=self.tick, values=self.module()["module"]["values"], actors=actors, ui=ui["elements"])

    def restore_cold(self):
        self.session = ticket()
        result = self.call("save.load", request_id=ticket(), configuration_generation=self.generation,
                           slot="village-crossing", expected_generation=1, revision=self.call("world.inspect")["revision"],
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


def check_station(snapshot, actor, destination):
    goal = STATIONS[destination - 1][2]
    x, _, z = position(snapshot, actor)
    assert math.hypot(x - goal[0], z - goal[2]) < .2, snapshot
    state = walk(snapshot, actor)
    assert state[DESTINATION] == destination and state[ARRIVED], snapshot


def label(snapshot):
    return next(element["text"] for element in snapshot["ui"] if element["id"] == uid(501))


def capture(village, name):
    if not village.args.capture:
        return
    path = village.args.trace / (name + ".bmp")
    result = village.call("runtime.capture", session_id=village.session, tick=village.tick,
                          ui_revision=village.inspect()["ui_revision"], camera=uid(120),
                          path=village.native(path), width=1280, height=640, samples=1, gpu=village.args.gpu)
    assert result["capture_written"] and result["nvrhi_errors"] == 0, result
    village.evidence["captures"][name] = identity(path)


def start_encounter(village, evidence):
    village.step(1)
    first = village.snapshot()
    assert walk(first, "mara")[DESTINATION] == 1 and walk(first, "ivo")[DESTINATION] == 2, first
    assert "Mara heading to the orchard" in label(first), first
    assert "Ivo heading to the workshop" in label(first), first
    village.step(80 if village.args.early_turn else 108)
    greeting = village.snapshot()
    assert greeting["values"]["GreetingTicks"] > 120 and greeting["values"]["Greetings"] == 1, greeting
    assert "well bucket" in label(greeting), greeting
    assert math.dist(position(greeting, "mara"), position(greeting, "ivo")) <= 2.4, greeting
    for actor in ("mara", "ivo"):
        assert math.dist(position(greeting, actor), position(first, actor)) > 1, greeting
        assert walk(greeting, actor)[PLANS] == 1, greeting
    capture(village, "greeting")
    village.control("midmorning")
    village.step(1 if village.args.early_turn else 15)
    checkpoint = village.snapshot()
    assert walk(checkpoint, "mara")[SCHEDULED] == 3 and walk(checkpoint, "mara")[DESTINATION] == 1, checkpoint
    assert walk(checkpoint, "ivo")[SCHEDULED] == 2 and walk(checkpoint, "ivo")[DESTINATION] == 2, checkpoint
    for actor, partner in (("mara", "ivo"), ("ivo", "mara")):
        assert walk(checkpoint, actor) == walk(greeting, actor) | {SCHEDULED: walk(checkpoint, actor)[SCHEDULED]}, checkpoint
        p = position(checkpoint, actor)
        assert math.dist(p, position(greeting, actor)) < .001, checkpoint
        target = position(checkpoint, partner)
        dx, dz = target[0] - p[0], target[2] - p[2]
        pose = checkpoint["actors"][actor]["pose"]
        facing = (-pose[8] * dx - pose[10] * dz) / math.hypot(dx, dz)
        assert facing > .99, checkpoint
    evidence["observations"].update(initial=first, greeting=greeting, ongoing_greeting=checkpoint)
    return checkpoint


def save_checkpoint(village, evidence, checkpoint):
    written = village.control("save")
    assert written["save_serviced"] and written["save_operation"]["state"] == 3, written
    selected = village.call("save.inspect", slot="village-crossing")["selected"]
    payload, = (village.args.project / "saves/slot-village-crossing").glob("p-*.bin")
    assert identity(payload) == selected["sha256"]
    evidence["save_sha256"] = selected["sha256"]
    saved = json.loads(payload.read_bytes())["snapshot"]["payload"]
    assert ("physical" in saved) == village.args.contact_checkpoint
    for actor, entity in (("mara", MARA), ("ivo", IVO), ("visitor", VISITOR)):
        row = next(entry for entry in saved["entities"] if entry["id"] == uid(entity))
        assert row["body"]["position"] == position(checkpoint, actor), row
    evidence["observations"]["checkpoint"] = checkpoint


def replay(village, evidence):
    greeting = start_encounter(village, evidence)
    if not village.args.social_memory:
        save_checkpoint(village, evidence, greeting)
        continue_replay(village, evidence)
    else:
        replay_social_memory(village, evidence)


def continue_replay(village, evidence):
    if village.args.early_turn:
        for _ in range(16):
            village.step(1)
            sample = village.snapshot()
            evidence["observations"][f"tick_{sample['tick']}"] = sample
    village.step(314 if village.args.early_turn else 330)
    arrived = village.snapshot()
    check_station(arrived, "mara", 3)
    check_station(arrived, "ivo", 2)
    assert walk(arrived, "mara")[PLANS] == 2 and walk(arrived, "ivo")[PLANS] == 1, arrived
    assert arrived["values"]["Greetings"] == 1 and arrived["values"]["GreetingTicks"] == 0, arrived
    assert not arrived["values"]["AwaitingSeparation"], arrived
    # Hold real semantic character input until the visitor comes close to Ivo.
    village.step(56, [-1, 0])
    village.step(25, [0, 1])
    outside = village.snapshot()
    assert not walk(outside, "ivo")[NOTICED] and "Ivo at the workshop" in label(outside), outside
    village.step(1, [0, 1])
    noticed = village.snapshot()
    assert walk(noticed, "ivo")[NOTICED] and not walk(noticed, "mara")[NOTICED], noticed
    assert "Mind the tools" in label(noticed), noticed
    village.step(4, [0, 1])
    village.step(12, [0, -1])
    still_noticed = village.snapshot()
    assert walk(still_noticed, "ivo")[NOTICED] and "Mind the tools" in label(still_noticed), still_noticed
    village.step(1, [0, -1])
    left = village.snapshot()
    assert not walk(left, "ivo")[NOTICED] and walk(left, "ivo")[PLANS] == 1, left
    assert "Ivo at the workshop" in label(left), left
    village.step(27, [0, -1])
    village.step(650)
    late = village.snapshot()
    check_station(late, "mara", 3)
    check_station(late, "ivo", 4)
    assert walk(late, "mara")[PLANS] == 2 and walk(late, "ivo")[PLANS] == 2, late
    evidence["observations"].update(arrived=arrived, outside=outside, noticed=noticed,
                                    still_noticed=still_noticed, left=left, late=late)


def social(snapshot, actor):
    return snapshot["actors"][actor]["social"]


def replay_social_memory(village, evidence):
    village.step(330)
    arrived = village.snapshot()
    check_station(arrived, "mara", 3)
    check_station(arrived, "ivo", 2)
    assert social(arrived, "mara")[PARTNERS] == [uid(IVO)], arrived
    assert social(arrived, "ivo")[PARTNERS] == [uid(MARA)], arrived
    observations = evidence["observations"]
    observations["arrived"] = arrived

    village.step(56, [-1, 0])
    village.step(26, [0, 1])
    entered = village.snapshot()
    assert "Mind the tools" in label(entered) and social(entered, "ivo")[DWELL] == 1, entered
    village.step(10, [0, -1])
    interrupted = village.snapshot()
    assert social(interrupted, "ivo")[PARTNERS] == [uid(MARA)] and social(interrupted, "ivo")[DWELL] == 0, interrupted
    assert not walk(interrupted, "ivo")[NOTICED], interrupted

    village.step(11, [0, 1])
    new_visit = village.snapshot()
    assert "Mind the tools" in label(new_visit) and social(new_visit, "ivo")[FAMILIAR] == 0, new_visit
    village.step(18)
    completed = village.snapshot()
    memory = social(completed, "ivo")
    assert memory[PARTNERS] == [uid(MARA), uid(VISITOR)] and memory[DWELL] == 12, completed
    assert "Mind the tools" in label(completed), completed
    assert social(completed, "mara")[PARTNERS] == [uid(IVO)], completed
    village.step(12, [0, -1])
    checkpoint = village.snapshot()
    assert not walk(checkpoint, "ivo")[NOTICED] and social(checkpoint, "ivo")[DWELL] == 0, checkpoint
    assert social(checkpoint, "ivo")[COMPLETED] == memory[COMPLETED], checkpoint
    observations.update(first_visit=entered, interrupted=interrupted, new_visit=new_visit, completed=completed)
    save_checkpoint(village, evidence, checkpoint)
    continue_social_memory(village, observations)


def continue_social_memory(village, observations):
    checkpoint = observations["checkpoint"]
    remembered_tick = int(social(checkpoint, "ivo")[COMPLETED][-1])
    village.step(11, [0, 1])
    returned = village.snapshot()
    memory = social(returned, "ivo")
    assert "Back for the bucket?" in label(returned) and memory[FAMILIAR] == 1, returned
    assert memory[PARTNERS] == [uid(MARA), uid(VISITOR)] and memory[DWELL] < 12, returned
    village.step(12, [0, -1])
    departed = village.snapshot()
    assert not walk(departed, "ivo")[NOTICED], departed
    assert social(departed, "ivo")[COMPLETED] == social(checkpoint, "ivo")[COMPLETED], departed

    village.step(remembered_tick + MEMORY_TICKS + 1 - village.tick)
    village.step(13, [0, 1])
    expired = village.snapshot()
    assert "Mind the tools" in label(expired) and social(expired, "ivo")[FAMILIAR] == 0, expired
    assert social(expired, "ivo")[COMPLETED] == social(checkpoint, "ivo")[COMPLETED], expired
    observations.update(returned=returned, departed=departed, expired=expired)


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
    observations = {"checkpoint": village.snapshot()}
    evidence["restored_observations"][phase] = observations
    if village.args.social_memory:
        continue_social_memory(village, observations)
    else:
        continue_replay(village, dict(observations=observations))
    evidence["differences"][phase] = differences(reference, observations)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for n in ("binary", "hostfxr", "bridge", "assembly", "manifest", "project"):
        parser.add_argument("--" + n, required=True, type=lambda s: Path(s).resolve())
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--social-memory", action="store_true", help="Verify a completed visitor greeting across saves.")
    parser.add_argument("--early-turn", action="store_true", help="Check strict restoration during the turn.")
    parser.add_argument("--contact-checkpoint", action="store_true",
                        help="Author the version-1 contact-preserving checkpoint profile.")
    parser.add_argument("--capture", action="store_true", help="Capture the active greeting with Vulkan.")
    parser.add_argument("--windows-interop", action="store_true")
    parser.add_argument("--gpu", type=int, default=0)
    args = parser.parse_args()
    if not args.verify and (args.capture or args.early_turn or args.contact_checkpoint or args.social_memory):
        parser.error("Replay options require --verify.")
    if args.social_memory and args.early_turn:
        parser.error("--social-memory and --early-turn select different checkpoint phases.")
    if args.verify and (args.project.exists() or not __debug__):
        parser.error("Verification needs a fresh project and Python assertions enabled.")
    args.project.mkdir(parents=True, exist_ok=True)
    args.trace = args.project / ("replay" if args.verify else f"play-{ticket()}")
    args.trace.mkdir()
    evidence = dict(passed=False, calls=[], owners=[], observations={}, restored_observations={}, differences={},
                    contact_checkpoint=args.contact_checkpoint,
                    checkpoint_phase="social-memory" if args.social_memory else ("early-turn" if args.early_turn else "settled"),
                    captures={}, runner_sha256=identity(Path(__file__)),
                    sha256={n: identity(getattr(args, n)) for n in ("binary", "hostfxr", "bridge", "assembly", "manifest")})
    try:
        yard = Village(args, "first", evidence)
        try:
            yard.configure_saves()
            yard.start()
            if args.verify:
                replay(yard, evidence)
                checkpoint_tick = evidence["observations"]["checkpoint"]["tick"]
                reference = {name: obs for name, obs in evidence["observations"].items()
                             if obs["tick"] >= checkpoint_tick and name != "ongoing_greeting"}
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
            cold = Village(args, "cold", evidence)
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
        (args.trace / "village-crossing-evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
