#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Author and play or replay the courier's flooded ford and dry bank route."""
import argparse
import json
import math
import subprocess
from pathlib import Path
from run import Habitat, WorldClient, ticket

ACTOR, PLAYER, CAMERA = 40, 50, 51
CHECKPOINT, END = 175, 300
PROBES = [[.5, 0, .5], [1.5, 0, .5]]
BANK_HEIGHT = .35


def uid(value):
    return f"{value:032x}"


class Crossing(Habitat):
    def __init__(self, args, world, label):
        self.args = args
        self.session = ticket()
        self.tick = 0
        self.owner = WorldClient.open(str(args.binary), self.native(world / "world.json"),
                                      trace_directory=str(args.output / label), close_timeout=10)

    def native(self, path):
        if self.args.windows_interop:
            return subprocess.check_output(["wslpath", "-w", str(path)], text=True, timeout=10).strip()
        return str(path)

    def configure_saves(self):
        saves = self.args.output / "saves"
        saves.mkdir(exist_ok=True)
        return self.call("save.configure", request_id=ticket(), expected_generation=0, root=self.native(saves))["generation"]

    def module(self, kind="FloodCrossingGame"):
        return dict(hostfxr=self.native(self.args.hostfxr), bridge=self.native(self.args.bridge),
                    assembly=self.native(self.args.assembly), type="Poima.Examples." + kind)

    def author(self, rising):
        heights = [bed(z) for z in range(-4, 4) for _ in range(10)]
        recipe = json.dumps(dict(format="poima.terrain.heightfield", version=1, samples_x=10, samples_z=8,
                                 tile_cells=16, origin_m=[-4, 0, -4], spacing_m=[1, 1], heights_m=heights))
        terrain = self.call("world.terrain.inspect", recipe=recipe)
        assert terrain == self.call("world.terrain.cook", recipe=recipe,
                                    expected_recipe_sha256=terrain["recipe_sha256"])
        tile, = terrain["tiles"]
        mesh = dict(asset=tile["asset"], primitive=tile["primitive"])
        ops = []

        def component(entity, component_type, **value):
            ops.append(dict(op="component.set", id=uid(entity), type=component_type, value=value))

        def entity(n, name, position=(0, 0, 0), scale=(1, 1, 1), parent=None, rotation=(0, 0, 0, 1)):
            ops.append(dict(op="entity.create", id=uid(n), name=name, parent=uid(parent) if parent else None))
            component(n, "Transform", position=position, rotation=rotation, scale=scale)

        def box(n, name, position, scale, color, parent=None):
            entity(n, name, position, scale, parent)
            component(n, "MeshRenderer", primitive="box", visible=True, albedo=color)

        entity(1, "Ford bed and banks")
        component(1, "StaticMesh", **mesh, visible=True)
        component(1, "MeshCollider", **mesh, friction=.7, restitution=0)
        box(3, "Dry bank trail", [1, BANK_HEIGHT + .008, -1.08], [3.35, .016, .16], [.46, .35, .24])
        for n, x in enumerate([-.48, 2.45], 4):
            box(n, "Bank trail marker", [x, BANK_HEIGHT + .34, -1.54], [.15, .68, .15], [.60, .37, .22])
            component(n, "BoxCollider", half_extents=[.5] * 3, motion="static", mass=1, friction=.7, restitution=0)
        box(6, "Delivery landing", [3.16, .07, .96], [.26, .14, .26], [.78, .53, .14])
        entity(ACTOR, "Courier", [-2.5, 0, .5])
        component(ACTOR, "CharacterController", radius=.26, height=1.65, speed=2, jump_speed=4, camera=None)
        box(41, "Courier work coat", [0, .89, 0], [.40, 1.23, .34], [.93, .47, .16], ACTOR)
        box(42, "Courier head", [0, 1.52, -.06], [.27, .27, .25], [.73, .55, .35], ACTOR)
        for n, x in ((43, -.11), (44, .11)):
            box(n, "Courier boots", [x, .14, -.02], [.15, .28, .27], [.21, .17, .13], ACTOR)
        yaw = -.20
        entity(PLAYER, "Visitor", [-.1, BANK_HEIGHT, 2.5], rotation=[0, math.sin(yaw/2), 0, math.cos(yaw/2)])
        component(PLAYER, "CharacterController", radius=.26, height=1.7, speed=3, jump_speed=4, camera=uid(CAMERA))
        entity(CAMERA, "Visitor camera", [0, 1.52, 0], parent=PLAYER)
        component(CAMERA, "Camera", vertical_fov=78, near=.07, far=50)
        entity(70, "Sun", rotation=[-.5, 0, 0, math.sqrt(.75)])
        component(70, "Light", kind="directional", color=[1, .95, .86], intensity=3, enabled=True)
        entity(71, "Ambient")
        component(71, "LightingEnvironment", ambient=[.24, .25, .23], exposure=1, shadow_resolution=512)
        ops.append(dict(op="physics_checkpoint.set", definition=dict(version=1)))
        revision = self.transact(*ops)
        water = dict(revision=revision, terrain=dict(recipe=recipe), tile_entities=[uid(1)],
                     expected_terrain_recipe_sha256=terrain["recipe_sha256"],
                     grid=dict(cells_x=2, cells_z=1, origin_x_m=0, origin_z_m=0, cell_size_m=1),
                     initial_depths_m=[.012, .012],
                     optics=dict(follow_terrain=True, extinction_per_m=[.42, .20, .14],
                                 scattered_radiance=[.06, .20, .24]))
        if rising:
            water["storage"] = dict(
                reservoirs=[dict(id="upstream", floor_height_m=.45, area_m2=1, capacity_m3=.6,
                                 initial_volume_m3=.55)],
                ports=[dict(id="inlet", **{"from": dict(reservoir="upstream"), "to": dict(cell=[0, 0])},
                            sill_height_m=0, conductance_m2_s=3, max_flow_m3_s=.65, openness=1)])
        plan = self.call("world.water.plan", **water)
        assert self.call("world.water.cook", **water, expected_plan_sha256=plan["plan_sha256"]) == plan
        self.transact(dict(op="water.set", asset=plan["plan_sha256"]))

    def pose(self):
        return self.call("runtime.entity", session_id=self.session, tick=self.tick, id=uid(ACTOR))

    def snapshot(self):
        state = self.call("runtime.gameplay.inspect", session_id=self.session, tick=self.tick)["module"]["values"]
        pose = self.pose()
        return dict(state=state, matrix=pose["world_matrix"], velocity=pose["velocity"])

    def restore_crossing(self):
        restored = self.call("save.load", request_id=ticket(), configuration_generation=self.configure_saves(),
                             slot="filling-habitat", expected_generation=1, revision=self.call("world.inspect")["revision"],
                             expected_session_id=None, expected_tick=None, expected_gameplay_revision=None,
                             new_session_id=self.session, gameplay=self.module())
        self.tick = restored["tick"]
        assert self.tick == CHECKPOINT, restored


def bed(z):
    return BANK_HEIGHT * min(1, max(0, -z, z - 1))


def replay(run, rising, reference=None):
    observations = {}
    previous = run.pose()["world_matrix"][12:15]
    initial_depth = None
    decision = None
    minimum_clearance = float("inf")
    maximum_foot_gap = 0
    if reference is None:
        initial_depth = ford_depth(run)
    while run.tick < END:
        approaching_fork = reference is None and decision is None and math.hypot(previous[0] + .65, previous[2] - .5) < .06
        if approaching_fork:
            decision = dict(tick=run.tick, depth=ford_depth(run))
        run.step()
        pose = run.pose()
        x, y, z = pose["world_matrix"][12:15]
        foot_gap = abs(y - bed(z))
        assert foot_gap < .035 and math.dist(previous, [x, y, z]) < .081, (foot_gap, pose)
        maximum_foot_gap = max(maximum_foot_gap, foot_gap)
        previous = [x, y, z]
        if rising:
            margin = math.hypot(max(0, -x, x - 2), max(0, -z, z - 1)) - .26
            assert margin > .30, (margin, pose)
            minimum_clearance = min(minimum_clearance, margin)
        if not rising:
            assert abs(z - .5) < .025, pose
        if run.tick == CHECKPOINT or run.tick % 10 == 0:
            sample = run.snapshot()
            observations[run.tick] = sample
            if reference is not None:
                assert sample == reference[run.tick], (run.tick, sample, reference[run.tick])
        if run.tick == CHECKPOINT and rising and reference is None:
            sample = observations[run.tick]
            assert sample["state"]["Route"] == 2 and sample["state"]["Arrived"] == 0, sample
            run.save()
    assert math.dist(previous, [3.1, 0, .5]) < .08, previous
    final = observations[END]["state"]
    assert final["Arrived"] == 1 and final["Route"] == (2 if rising else 1), final
    assert (final["FordDepthAtDecision"] > .1) == rising, final
    if reference is None:
        assert initial_depth <= .1 and decision == dict(tick=int(final["DecisionTick"]), depth=final["FordDepthAtDecision"])
    return observations, dict(initial_depth_m=initial_depth, decision=decision,
                             minimum_capsule_to_ford_m=minimum_clearance if rising else None,
                             maximum_foot_to_terrain_gap_m=maximum_foot_gap)


def ford_depth(run):
    water = run.call("runtime.water.inspect", session_id=run.session, tick=run.tick, points=PROBES)
    assert water["active"] and all(row["column"]["cell"] is not None for row in water["points"]), water
    return max(row["submersion_m"] for row in water["points"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("binary", "hostfxr", "bridge", "assembly", "output"):
        parser.add_argument("--" + field, required=True, type=lambda value: Path(value).resolve())
    parser.add_argument("--play", action="store_true")
    parser.add_argument("--windows-interop", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Verification requires Python assertions.")
    args.output.mkdir()
    worlds = [("rising", True)] if args.play else [("rising", True), ("dry", False)]
    evidence = {}
    for label, rising in worlds:
        world = args.output / (label + "-world")
        world.mkdir()
        with Crossing(args, world, label) as run:
            run.author(rising)
            run.start_runtime()
            run.load_game("FloodCrossingGame")
            if args.play:
                report = run.owner.call("runtime.play", dict(session_id=run.session, request_id=ticket(),
                    expected_tick=0, controller=uid(PLAYER), camera=uid(CAMERA), mode="interactive",
                    width=1280, height=720, gamepad={"mode": "disabled"}), timeout=86400)
                return 0 if report["success"] else 1
            observations, clearance = replay(run, rising)
            evidence[label] = dict(observations=observations, clearance=clearance)
        if rising:
            with Crossing(args, world, "cold") as run:
                run.restore_crossing()
                assert run.snapshot() == observations[CHECKPOINT]
                replay(run, rising, observations)
    (args.output / "crossing-summary.json").write_text(json.dumps(evidence, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
