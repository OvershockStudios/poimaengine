#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Author Underwater School, then open its interactive player or replay native gameplay."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import traceback
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/python"))
from poima_client import RpcError, WorldClient

MODULE = "Poima.Examples.UnderwaterSchoolGame"
WATER_SCHEMA = "a7d26b89c1134a25b3f809ec5cba42ad"
FLOOR = "41efa0fa493a4bb7bb39c4a4f9e058a4"
SURFACE = "39408a5bf5744a939d4ee7030ab554f9"
TRACK = "914e588a6c5f4f8894bc7e28f08c3b14"
TRACK_POSITION = ("cd361b97302346bf828f6824d09fed5f", "3f15b9ab63ed43dbba49511d8f2ff274",
                  "854bad1ea5c94390a216f35bd0af6a16")
HAS_SAMPLE = "159c208db9474c7eb8be32fc4543aa6f"
HABITAT, TERRAIN, VISITOR = 10, 20, 100
FISH = [
    (300, (-2.6, -1.45, -.7), [.82, .57, .17]),
    (301, (-2.7, -1.85, .6), [.86, .66, .27]),
    (302, (-1.5, -2.15, .1), [.72, .46, .13]),
    (303, (-3.7, -2.1, .15), [.93, .71, .27]),
    (304, (-1.7, -2.55, -1.15), [.83, .52, .16]),
]
ACTIONS = {
    "save": (514, "Save checkpoint"),
    "load": (515, "Load checkpoint"),
    "resume": (516, "Resume play"),
}
RADIUS = .24
END_TICK = 720
FISH_YAW = {"+x": math.pi / 2, "-x": -math.pi / 2, "+z": math.pi, "-z": 0}


def uid(n):
    return f"{n:032x}"


def ticket():
    return uuid.uuid4().hex


def identity(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def world_operations(tile, fish=None):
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

    entity(HABITAT, "Surveyed static habitat", [0, 0, 0])
    entity(TERRAIN, "Aquarium bed", [0, 0, 0])
    component(TERRAIN, "StaticMesh", asset=tile["asset"], primitive=tile["primitive"], visible=True)
    component(TERRAIN, "MeshCollider", asset=tile["asset"], primitive=tile["primitive"], friction=.5, restitution=0)
    for n, (x, z, sx, sz) in enumerate([
        (5.08, 0, .08, 3.66), (0, 3.58, 5.16, .08),
        (-5.08, 0, .08, 3.66), (0, -3.58, 5.16, .08)
    ], 1):
        box(n, "Basin wall", [x, -1.9, z], [sx, 2.1, sz], [.34, .38, .32], solid=True)

    for n, position, color in FISH:
        entity(n, "School marker", position, scale=[.31, .13, .28])
        if fish is None:
            component(n, "MeshRenderer", primitive="box", visible=True, albedo=color)
        component(n, "BoxCollider", half_extents=[.5, .5, .5], motion="kinematic", mass=1,
                  friction=.2, restitution=0)
        component(n, "game:" + TRACK, **(dict.fromkeys(TRACK_POSITION, 0) | {HAS_SAMPLE: 0}))
        if fish is None:
            box(n + 30, "Heading marker", [0, 0, -.51], [.31, .43, .13], [.93, .80, .49], parent=n)
            continue
        # Cancel the collider root's nonuniform scale before rotating the visual.
        basis, visual = n + 30, n + 60
        entity(basis, "Fish visual basis", [0, 0, 0], parent=n, scale=[1/.31, 1/.13, 1/.28])
        ops.append(dict(op="asset.instantiate", id=uid(visual), asset=fish["asset"],
                        name="Swimmer visual", parent=uid(basis)))
        yaw = FISH_YAW[fish["forward"]]
        component(visual, "Transform", position=[0, 0, 0],
                  rotation=[0, math.sin(yaw / 2), 0, math.cos(yaw / 2)], scale=[fish["scale"]] * 3)
        component(visual, "AnimationRig", asset=fish["asset"], clip=fish["clip"],
                  time=(n - FISH[0][0]) * fish["duration"] / len(FISH), speed=1, loop=True, playing=True)

    yaw = -.92
    entity(VISITOR, "Visitor", [-4.42, -3.98, 2.8], rotation=[0, math.sin(yaw / 2), 0, math.cos(yaw / 2)])
    entity(101, "Visitor camera", [0, 1.58, 0], VISITOR)
    component(VISITOR, "CharacterController", radius=.3, height=1.8, speed=3, jump_speed=4, camera=uid(101))
    component(101, "Camera", vertical_fov=75, near=.08, far=60)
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
    ui(500, "panel", "Habitat controls", 12, 196)
    ui(501, "label", "Underwater School", 8, 68)
    for index, (action, (n, name)) in enumerate(ACTIONS.items()):
        ui(n, "button", name, 79 + index * 35, 34, action)
    return ops


class Habitat:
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

    def import_fish(self):
        source = self.args.project / "school-fish.glb"
        with self.args.fish_model.open("rb") as supplied, source.open("xb") as staged:
            shutil.copyfileobj(supplied, staged)
        imported = self.call("asset.import", source=source.name)
        asset = imported["asset"]
        if not imported["skins"]:
            raise ValueError("The fish model must contain a skin.")
        matches = []
        offset = 0
        while offset is not None:
            page = self.call("asset.inspect", asset=asset, section="animations", offset=offset, limit=64)
            matches.extend(item for item in page["items"] if item["name"] == self.args.fish_clip)
            offset = page["next_offset"]
        if len(matches) != 1 or matches[0]["duration"] <= 0 or not matches[0]["channels"]:
            raise ValueError("The fish clip must uniquely name a positive-duration animation.")
        clip = matches[0]
        for index in range(clip["channels"]):
            track = self.call("asset.animation.channel", asset=asset, clip=clip["index"], channel=index, limit=1)
            if track["path"] != "rotation":
                raise ValueError("Use an in-place fish clip containing only rotation tracks.")
        fish = dict(asset=asset, source_sha256=identity(source), clip=clip["index"],
                    name=clip["name"], duration=clip["duration"], forward=self.args.fish_forward,
                    scale=self.args.fish_scale)
        self.evidence["fish_visual"] = fish
        return fish

    def author(self):
        fish = self.import_fish() if self.args.fish_model else None
        self.call("component.schema.import", request_id=ticket(), base_revision=0,
                  manifest=json.loads(self.args.manifest.read_text(encoding="utf-8")))
        terrain = json.dumps(dict(format="poima.terrain.heightfield", version=1, samples_x=11,
                                  samples_z=8, tile_cells=16, origin_m=[-5, -4, -3.5],
                                  spacing_m=[1, 1], heights_m=[0] * 88))
        recipe = self.call("world.terrain.inspect", recipe=terrain)
        assert self.call("world.terrain.cook", recipe=terrain, expected_recipe_sha256=recipe["recipe_sha256"]) == recipe
        tile, = recipe["tiles"]
        operations = world_operations(tile, fish)
        operations.append(dict(op="physics_checkpoint.set", definition=dict(version=1)))
        edit = self.call("world.transact", request_id=ticket(), base_revision=1, ops=operations)
        water = dict(revision=edit["revision"], terrain=dict(recipe=terrain), tile_entities=[uid(TERRAIN)],
                     expected_terrain_recipe_sha256=recipe["recipe_sha256"],
                     grid=dict(cells_x=10, cells_z=7, origin_x_m=-5, origin_z_m=-3.5, cell_size_m=1),
                     initial_depths_m=[4] * 70)
        plan = self.call("world.water.plan", **water)
        assert self.call("world.water.cook", **water, expected_plan_sha256=plan["plan_sha256"]) == plan
        bound = self.call("world.transact", request_id=ticket(), base_revision=edit["revision"],
                          ops=[dict(op="water.set", asset=plan["plan_sha256"])])
        survey_id = ticket()
        self.call("runtime.start", session_id=survey_id, revision=bound["revision"])
        survey = self.call("runtime.water.inspect", session_id=survey_id, tick=0,
                           points=[[x, -2, z] for x, z in [(0, 0), (-4.75, -3.25), (4.75, -3.25),
                                                            (-4.75, 3.25), (4.75, 3.25), (5.25, 0)]])
        assert survey["active"] and survey["points"][-1]["column"] is None, survey
        floor, surface = levels(survey)
        assert floor == -4 and surface == 0, survey
        assert self.call("runtime.stop", session_id=survey_id)["stopped"]
        self.call("world.transact", request_id=ticket(), base_revision=bound["revision"],
                  ops=[dict(op="component.set", id=uid(HABITAT), type="game:" + WATER_SCHEMA,
                            value={FLOOR: floor, SURFACE: surface})])
        self.evidence["survey"] = dict(plan=plan["plan_sha256"], floor=floor, surface=surface)

    def start(self):
        world = self.call("world.inspect")
        if world["revision"] == 0:
            self.author()
        elif not world.get("water"):
            raise ValueError("Incomplete setup. Use a fresh destination for Underwater School.")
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

    def step(self, ticks):
        result = self.call("runtime.step", request_id=ticket(), session_id=self.session,
                           expected_tick=self.tick, ticks=ticks)
        assert result["current_tick"] == self.tick + ticks
        self.session, self.tick = result["current_session_id"], result["current_tick"]

    def snapshot(self):
        params = dict(session_id=self.session, tick=self.tick)
        members = []
        for n, *_ in FISH:
            response = self.call("runtime.entity", id=uid(n), **params)
            track = self.call("runtime.component.get", id=uid(n), type=TRACK, **params)
            member = dict(entity=uid(n), pose=response["world_matrix"], velocity=response["velocity"],
                          track=track["values"])
            if self.args.fish_model:
                visual = self.call("runtime.entity", id=uid(n + 60), **params)
                assert visual["world_matrix"][12:15] == response["world_matrix"][12:15], visual
                member["visual"] = dict(pose=visual["world_matrix"], animation=visual["animation"])
            members.append(member)
        water = self.call("runtime.water.inspect", points=[member["pose"][12:15] for member in members], **params)
        ui = self.call("runtime.ui.inspect", **params)
        return dict(tick=self.tick, values=self.module()["module"]["values"], members=members,
                    water=water["points"], plan=water["plan_sha256"], ui=ui["elements"])

    def restore_cold(self):
        self.session = ticket()
        result = self.call("save.load", request_id=ticket(), configuration_generation=self.generation,
                           slot="underwater-school", expected_generation=1, revision=self.call("world.inspect")["revision"],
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


def levels(survey):
    columns = [row["column"] for row in survey["points"] if row["column"] is not None]
    assert len(columns) == len(FISH), survey
    unique = {(row["floor_height_m"], row["surface_height_m"]) for row in columns}
    assert len(unique) == 1, survey
    return unique.pop()


def verify_snapshot(sample):
    floor, surface = levels(dict(points=sample["water"]))
    for record, point in zip(sample["members"], sample["water"], strict=True):
        x, y, z = record["pose"][12:15]
        assert floor + RADIUS < y < surface - RADIUS, sample
        assert point["submersion_m"] > RADIUS, sample
        assert abs(x) < 5 - RADIUS and abs(z) < 3.5 - RADIUS, sample
        previous = [record["track"][key] for key in TRACK_POSITION]
        assert record["track"][HAS_SAMPLE] and 0 < math.dist(previous, [x, y, z]) < 2.12 / 60, sample
    assert sample["values"]["HeldTicks"] == 0, sample
    assert sample["values"]["MinimumPairDistance"] > 2 * RADIUS, sample


def simulate(habitat, stop, observations):
    while habitat.tick < stop:
        habitat.step(min(20, stop - habitat.tick))
        sample = habitat.snapshot()
        verify_snapshot(sample)
        observations[str(sample["tick"])] = sample
    return sample


def check_motion(evidence):
    samples = list(evidence["observations"].values())
    final = samples[-1]
    state = final["values"]
    assert state["BoundaryTurns"] >= 3 and state["MaximumPairDistance"] < 3.1, final
    assert state["MinimumDepthMargin"] > RADIUS, final
    assert 0 < state["AheadCasts"] <= END_TICK * len(FISH), final
    assert state["MovementCasts"] == END_TICK * len(FISH), final
    assert {sample["plan"] for sample in samples} == {evidence["survey"]["plan"]}
    boundaries = {sample["values"]["LastBoundary"] for sample in samples if sample["values"]["BoundaryTurns"]}
    assert len(boundaries) >= 3 and boundaries <= {uid(n) for n in range(1, 5)}, boundaries
    coordinated = set()
    for sample in samples:
        state = sample["values"]
        target = state["TargetHeading"]
        angle = state["Heading"]
        if abs(math.remainder(target * math.pi / 2 - angle, math.tau)) > .01:
            continue
        projected = []
        for member in sample["members"]:
            dx = member["pose"][12] - member["track"][TRACK_POSITION[0]]
            dz = member["pose"][14] - member["track"][TRACK_POSITION[2]]
            projected.append((dx * math.cos(angle) + dz * math.sin(angle)) / math.hypot(dx, dz))
        if min(projected) > .94:
            coordinated.add(target)
    assert coordinated == {0, 1, 2, 3}, coordinated
    evidence["coordinated_headings"] = sorted(coordinated)
    for earlier, later in zip(samples, samples[1:]):
        elapsed = (later["tick"] - earlier["tick"]) / 60
        for first, second in zip(earlier["members"], later["members"], strict=True):
            distance = math.dist(first["pose"][12:15], second["pose"][12:15])
            assert 0 < distance < 2.12 * elapsed, (earlier, later)
    evidence["boundary_entities"] = sorted(boundaries)


def replay(habitat, evidence):
    observations = evidence["observations"]
    for _ in range(100):
        habitat.step(4)
        state = habitat.module()["module"]["values"]
        if state["BoundaryTurns"]:
            break
    else:
        raise AssertionError("The school did not detect the wall.")
    checkpoint = habitat.snapshot()
    verify_snapshot(checkpoint)
    assert checkpoint["values"]["LastBoundary"] == uid(1), checkpoint
    assert 0 < checkpoint["values"]["Heading"] < math.pi / 2, checkpoint
    assert any("School turning" in element["text"] for element in checkpoint["ui"]), checkpoint
    initial = evidence["initial"]
    for member in checkpoint["members"]:
        assert member["pose"][12] - initial[member["entity"]] > 4, checkpoint
    observations[str(checkpoint["tick"])] = checkpoint
    written = habitat.control("save")
    assert written["save_serviced"] and written["save_operation"]["state"] == 3, written
    selected = habitat.call("save.inspect", slot="underwater-school")["selected"]
    payload, = (habitat.args.project / "saves/slot-underwater-school").glob("p-*.bin")
    assert identity(payload) == selected["sha256"]
    saved = json.loads(payload.read_bytes())["snapshot"]["payload"]
    assert "physical" in saved
    evidence["save_sha256"] = selected["sha256"]
    evidence["checkpoint_tick"] = checkpoint["tick"]
    simulate(habitat, END_TICK, observations)
    check_motion(evidence)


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


def observe_restored(habitat, evidence, reference, phase):
    observations = {str(habitat.tick): habitat.snapshot()}
    evidence["restored_observations"][phase] = observations
    simulate(habitat, END_TICK, observations)
    evidence["differences"][phase] = differences(reference, observations)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for n in ("binary", "hostfxr", "bridge", "assembly", "manifest", "project"):
        parser.add_argument("--" + n, required=True, type=lambda s: Path(s).resolve())
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--trace-directory", type=Path)
    parser.add_argument("--windows-interop", action="store_true")
    parser.add_argument("--gpu", type=int, default=0)
    parser.add_argument("--fish-model", type=lambda value: Path(value).resolve(), help="Optional skinned GLB")
    parser.add_argument("--fish-clip", help="Exact name of an in-place rotation-only swim clip")
    parser.add_argument("--fish-forward", choices=FISH_YAW, help="Model forward axis before mounting")
    parser.add_argument("--fish-scale", type=float, help="Uniform visual scale after model import")
    args = parser.parse_args()
    fish_values = (args.fish_model, args.fish_clip, args.fish_forward, args.fish_scale)
    if any(value is not None for value in fish_values):
        if not all(value is not None for value in fish_values):
            parser.error("Pass --fish-model, --fish-clip, --fish-forward and --fish-scale together.")
        if (args.fish_model.suffix.lower() != ".glb" or not args.fish_model.is_file()
                or not 0.0001 <= args.fish_scale <= 10):
            parser.error("Provide an existing GLB and a finite fish scale in [0.0001, 10].")
        if args.project.exists():
            parser.error("Use a fresh project to import an optional fish model.")
    if args.verify and (args.project.exists() or not __debug__):
        parser.error("Verification needs a fresh project and Python assertions enabled.")
    args.project.mkdir(parents=True, exist_ok=True)
    args.trace = args.trace_directory or args.project / ("replay" if args.verify else f"play-{ticket()}")
    args.trace.mkdir()
    evidence = dict(passed=False, calls=[], owners=[], observations={}, restored_observations={}, differences={},
                    runner_sha256=identity(Path(__file__)),
                    sha256={n: identity(getattr(args, n)) for n in ("binary", "hostfxr", "bridge", "assembly", "manifest")})
    try:
        yard = Habitat(args, "first", evidence)
        try:
            yard.configure_saves()
            yard.start()
            if args.verify:
                evidence["initial"] = {uid(n): xyz[0] for n, xyz, *_ in FISH}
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
            cold = Habitat(args, "cold", evidence)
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
        (args.trace / "underwater-school-evidence.json").write_text(json.dumps(evidence, separators=(",", ":")) + "\n", encoding="utf-8")
    return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
