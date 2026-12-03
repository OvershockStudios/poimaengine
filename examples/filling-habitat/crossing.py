#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Author and play or replay the courier's flooded ford and dry bank route."""
import argparse
import json
import math
from pathlib import Path
from run import Habitat, ticket

ACTOR, PLAYER, CAMERA = 40, 50, 51
CHECKPOINT, EARLY_CHECKPOINT, END = 175, 49, 300
RETARGET_TICK, ROUTE_CHECKPOINT, NAVIGATION_END = 63, 115, 330
ROUTE_COMPONENT = "d802d69829c44d9fa03c3b0128077d08"
PROBES = [[-.65 + 3.75 * i / 15, 0, .5] for i in range(16)]
EDGE_PROBES = [[.25, 0, .5], [1.75, 0, .5]]
BANK_HEIGHT = .35


def uid(value):
    return f"{value:032x}"


class Crossing(Habitat):
    def __init__(self, args, world, label):
        self.world = world
        self.navigation = getattr(args, "navigation", False)
        super().__init__(args, world, label)

    def configure_saves(self):
        saves = self.world / "saves"
        saves.mkdir(exist_ok=True)
        return self.call("save.configure", request_id=ticket(), expected_generation=0, root=self.native(saves))["generation"]

    def module(self, kind="FloodCrossingGame"):
        return super().module(kind)

    def author(self, scenario):
        if self.navigation:
            manifest = json.loads((Path(__file__).parent / "navigation/components.json").read_text())
            self.call("component.schema.import", request_id=ticket(), base_revision=0, manifest=manifest)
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
        if scenario == "partial":
            box(7, "Disconnected landing", [8, -.10, .5], [2, .20, 2], [.78, .53, .14])
            component(7, "BoxCollider", half_extents=[.5] * 3, motion="static", mass=1, friction=.7, restitution=0)
        if scenario == "retarget":
            box(8, "Bank trail crate", [1.0, BANK_HEIGHT + .24, -.98], [.65, .48, .64], [.57, .38, .20])
            component(8, "BoxCollider", half_extents=[.5] * 3, motion="static", mass=1, friction=.7, restitution=0)
        entity(ACTOR, "Courier", [-2.5, 0, .5])
        component(ACTOR, "CharacterController", radius=.26, height=1.65, speed=2, jump_speed=4, camera=None)
        if self.navigation:
            component(ACTOR, "game:" + ROUTE_COMPONENT, **{uid(1): [], uid(2): 0})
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
        if scenario == "rising":
            water["storage"] = dict(
                reservoirs=[dict(id="upstream", floor_height_m=.45, area_m2=1, capacity_m3=.6,
                                 initial_volume_m3=.55)],
                ports=[dict(id="inlet", **{"from": dict(reservoir="upstream"), "to": dict(cell=[0, 0])},
                            sill_height_m=0, conductance_m2_s=3, max_flow_m3_s=.65, openness=1)])
        if scenario in ("interior", "receding"):
            depth = .23 if scenario == "interior" else .156
            water["grid"].update(cells_x=4, cells_z=2, cell_size_m=.5)
            water["initial_depths_m"] = [.012, depth, depth, .012] * 2
            water["faces"] = [dict(cell=[x, z], axis="x", openness=0) for x in (0, 2) for z in range(2)]
            if scenario == "receding":
                water["exchanges"] = [dict(cell=[x, z], source_m3_per_second=0, drain_m3_per_second=.018)
                                      for x in (1, 2) for z in range(2)]
        plan = self.call("world.water.plan", **water)
        assert self.call("world.water.cook", **water, expected_plan_sha256=plan["plan_sha256"]) == plan
        self.transact(dict(op="water.set", asset=plan["plan_sha256"]))

    def bind_navigation(self):
        revision = self.call("world.inspect")["revision"]
        bake = self.call("world.navigation.bake", revision=revision,
                         profile=dict(radius=.26, height=1.65, climb=.15, slope=35, cell_size=.10, cell_height=.05))
        self.transact(dict(op="navigation.set", asset=bake["asset"]))
        return bake["asset"]

    def pose(self):
        return self.call("runtime.entity", session_id=self.session, tick=self.tick, id=uid(ACTOR))

    def snapshot(self):
        state = self.call("runtime.gameplay.inspect", session_id=self.session, tick=self.tick)["module"]["values"]
        pose = self.pose()
        snapshot = dict(state=state, matrix=pose["world_matrix"], velocity=pose["velocity"])
        if self.navigation:
            component = self.call("runtime.component.get", session_id=self.session, tick=self.tick,
                                  id=uid(ACTOR), type=ROUTE_COMPONENT)
            snapshot["route"] = component["values"]
            snapshot["component_revision"] = component["component_revision"]
        return snapshot

    def restore_crossing(self, checkpoint, kind="FloodCrossingGame"):
        restored = self.call("save.load", request_id=ticket(), configuration_generation=self.configure_saves(),
                             slot="filling-habitat", expected_generation=1, revision=self.call("world.inspect")["revision"],
                             expected_session_id=None, expected_tick=None, expected_gameplay_revision=None,
                             new_session_id=self.session, gameplay=self.module(kind))
        self.tick = restored["tick"]
        assert self.tick == checkpoint, restored


def bed(z):
    return BANK_HEIGHT * min(1, max(0, -z, z - 1))


def replay(run, scenario, reference=None):
    detour = scenario != "dry"
    checkpoint = {"rising": CHECKPOINT, "receding": EARLY_CHECKPOINT}.get(scenario)
    observations = {}
    previous = run.pose()["world_matrix"][12:15]
    initial_depth = None
    decision = None
    minimum_clearance = float("inf")
    maximum_foot_gap = 0
    if reference is None:
        initial_depth, _ = ford_depth(run)
    while run.tick < END:
        approaching_fork = reference is None and decision is None and math.hypot(previous[0] + .65, previous[2] - .5) < .06
        if approaching_fork:
            depth, edges = ford_depth(run)
            decision = dict(tick=run.tick, depth=depth, edges=edges)
        run.step()
        pose = run.pose()
        x, y, z = pose["world_matrix"][12:15]
        foot_gap = abs(y - bed(z))
        assert foot_gap < .035 and math.dist(previous, [x, y, z]) < .081, (foot_gap, pose)
        maximum_foot_gap = max(maximum_foot_gap, foot_gap)
        previous = [x, y, z]
        if detour:
            margin = math.hypot(max(0, -x, x - 2), max(0, -z, z - 1)) - .26
            assert margin > .30, (margin, pose)
            minimum_clearance = min(minimum_clearance, margin)
        if not detour:
            assert abs(z - .5) < .025, pose
        if run.tick == checkpoint or run.tick % 10 == 0:
            sample = run.snapshot()
            observations[run.tick] = sample
            if reference is not None:
                assert sample == reference[run.tick], (run.tick, sample, reference[run.tick])
        if run.tick == checkpoint and reference is None:
            sample = observations[run.tick]
            assert sample["state"]["Route"] == (2 if scenario == "rising" else 0), sample
            assert sample["state"]["Arrived"] == 0 and sample["state"]["FordBlocked"] == 1, sample
            if scenario == "receding":
                depth, _ = ford_depth(run)
                assert .07 < depth <= .1, depth
            run.save()
    assert math.dist(previous, [3.1, 0, .5]) < .08, previous
    final = observations[END]["state"]
    assert final["Arrived"] == 1 and final["Route"] == (2 if detour else 1), final
    assert final["FordReads"] == len(PROBES) and (final["BankReads"] > 0) == detour, final
    assert final["FordReads"] + final["BankReads"] <= 64, final
    if scenario == "receding":
        assert .07 < final["FordDepthAtDecision"] <= .1 and final["FordBlocked"] == 1, final
    else:
        assert (final["FordDepthAtDecision"] > .1) == detour, final
    if reference is None:
        assert decision["tick"] == int(final["DecisionTick"])
        assert math.isclose(decision["depth"], final["FordDepthAtDecision"], abs_tol=1e-12), (decision, final)
        if scenario in ("interior", "receding"):
            assert max(decision["edges"]) <= .02, decision
    return observations, dict(initial_depth_m=initial_depth, decision=decision,
                             minimum_capsule_to_ford_m=minimum_clearance if detour else None,
                             maximum_foot_to_terrain_gap_m=maximum_foot_gap)


def ford_depth(run):
    water = run.call("runtime.water.inspect", session_id=run.session, tick=run.tick, points=PROBES + EDGE_PROBES)
    assert water["active"], water
    depths = [row["submersion_m"] for row in water["points"]]
    return max(depths[:len(PROBES)]), depths[len(PROBES):]


def navigation_trial(run, scenario):
    disconnected = scenario == "partial"
    asset = run.bind_navigation()
    run.start_runtime()
    game = run.call("runtime.gameplay.load", session_id=run.session, request_id=ticket(),
                    expected_tick=0, expected_revision=0, values=dict(Disconnected=int(disconnected)),
                    **run.module("FloodNavigationGame"))
    assert game["module"]["backend"] == "coreclr", game
    selected, previous, minimum_margin = {}, run.pose()["world_matrix"][12:15], float("inf")
    fork = None
    largest_backward_step = 0
    refusal_ticks = 0
    refusal_pose = None
    interrupted_from = None
    reload_revision = None
    for _ in range(NAVIGATION_END if not disconnected else 100):
        if scenario == "retarget" and run.tick == RETARGET_TICK:
            interrupted_from = run.snapshot()
            assert interrupted_from["state"]["Route"] == 1 and interrupted_from["state"]["Plans"] == 1, interrupted_from
            assert interrupted_from["state"]["CornerX"] > 3 and interrupted_from["state"]["HasCorner"] == 1
            run.call("runtime.gameplay.edit", session_id=run.session, request_id=ticket(),
                     expected_tick=run.tick, expected_revision=1, values=dict(RequestBank=1))
        if fork is None and math.hypot(previous[0] + .65, previous[2] - .5) < .06:
            goal = [8, 0, .5] if disconnected else [3.1, 0, .5]
            native = run.call("runtime.navigation.path", session_id=run.session, tick=run.tick,
                              structure_revision=0, entity=uid(ACTOR), goal=goal,
                              extents=[.45, .65, .45], max_corners=10)
            fork = dict(tick=run.tick, path=native["path"], edge_depths=ford_depth(run)[1])
        run.step()
        pose = run.pose()
        x, y, z = pose["world_matrix"][12:15]
        assert abs(y - bed(z)) < .035 and math.dist(previous, [x, y, z]) < .081, (previous, pose)
        if scenario == "dry":
            largest_backward_step = max(largest_backward_step, previous[0] - x)
            assert largest_backward_step < 1e-6 and abs(z - .5) < .025, (previous, pose)
        previous = [x, y, z]
        margin = math.hypot(max(0, -x, x - 2), max(0, -z, z - 1)) - .26
        minimum_margin = min(minimum_margin, margin)
        if scenario == "retarget" and run.tick == ROUTE_CHECKPOINT:
            checkpoint = run.snapshot()
            state = checkpoint["state"]
            assert state["Route"] == 2 and state["Interruptions"] == 1 and state["HasCorner"] == 1, checkpoint
            assert checkpoint["route"][uid(2)] > 0 and len(checkpoint["route"][uid(1)]) >= 9, checkpoint
            selected[run.tick] = checkpoint
            run.call("save.write", request_id=ticket(), configuration_generation=run.configure_saves(),
                     slot="filling-habitat", expected_generation=0, session_id=run.session, expected_tick=run.tick,
                     expected_gameplay_revision=2, expected_component_revision=checkpoint["component_revision"])
            reloaded = run.call("runtime.gameplay.load", session_id=run.session, request_id=ticket(),
                                expected_tick=run.tick, expected_revision=2, **run.module("FloodNavigationGame"))
            reload_revision = reloaded["revision"]
            assert reload_revision == 3 and run.snapshot() == checkpoint, reloaded
        if disconnected and fork is not None:
            sample = run.snapshot()
            state = sample["state"]
            refusal = tuple(state[key] for key in ("Refused", "Route", "HasCorner", "Plans", "PrimaryReads"))
            assert refusal == (1, 0, 0, 1, 0), sample
            if refusal_pose is None:
                refusal_pose = sample["matrix"]
            assert sample["matrix"] == refusal_pose, sample
            refusal_ticks += 1
            if run.tick % 10 == 0:
                selected[run.tick] = sample
        elif run.tick % 10 == 0:
            selected[run.tick] = run.snapshot()
    final = selected[run.tick]["state"]
    assert fork is not None and len(fork["path"]["corners"]) == final["PrimaryCorners"], (fork, final)
    assert max(fork["edge_depths"]) <= .02, fork
    if disconnected:
        assert fork["path"]["status"] == "partial" and fork["path"]["projected_end"] is not None, fork
        assert final["PrimaryStatus"] == 1 and final["PrimaryCorners"] > 1, final
        assert final["PrimaryWater"] == 0 and final["PrimaryReads"] == 0 and final["Refused"] == 1, final
        assert refusal_ticks == run.tick - fork["tick"] and refusal_ticks >= 40, refusal_ticks
    else:
        assert fork["path"]["status"] == "complete", fork
        assert final["PrimaryStatus"] == 0 and final["PrimaryCorners"] > 1 and final["PrimaryReads"] > 2, final
        assert final["Arrived"] == 1 and final["Refused"] == 0 and math.hypot(previous[0] - 3.1, previous[2] - .5) <= .061, final
        if scenario == "dry":
            assert final["PrimaryDepth"] <= .10 and final["PrimaryWater"] == 1, final
            assert (final["Route"], final["Leg"], final["Plans"], final["BankReads"]) == (1, 1, 1, 0), final
        else:
            assert final["Route"] == 2 and final["Plans"] == 5, final
            assert final["BankPaths"] == 4 and final["BankReads"] > 4, final
            if scenario == "interior":
                assert final["PrimaryDepth"] > .10 and final["PrimaryWater"] == 2 and minimum_margin > .25, final
            else:
                assert interrupted_from and final["Interruptions"] == 1 and final["PrimaryWater"] == 1, final
    return dict(navigation_asset=asset, fork=fork, observations=selected,
                minimum_capsule_clearance_m=minimum_margin if scenario == "interior" else None,
                largest_backward_step_m=largest_backward_step if scenario == "dry" else None,
                stationary_refusal_ticks=refusal_ticks, interrupted_from=interrupted_from, reload_revision=reload_revision)


def replay_navigation_checkpoint(run, reference):
    run.restore_crossing(ROUTE_CHECKPOINT, "FloodNavigationGame")
    assert run.snapshot() == reference[run.tick], run.snapshot()
    while run.tick < NAVIGATION_END:
        run.step()
        if run.tick in reference:
            assert run.snapshot() == reference[run.tick], (run.tick, run.snapshot(), reference[run.tick])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("binary", "hostfxr", "bridge", "assembly", "output"):
        parser.add_argument("--" + field, required=True, type=lambda value: Path(value).resolve())
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--play", action="store_true")
    mode.add_argument("--navigation", action="store_true", help="Run the headless Detour route and partial-path trial.")
    parser.add_argument("--windows-interop", action="store_true")
    parser.set_defaults(native_descriptor=None)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Verification requires Python assertions.")
    args.output.mkdir()
    if args.navigation:
        evidence = {}
        for label in ("dry", "interior", "partial", "retarget"):
            world = args.output / (label + "-world")
            world.mkdir()
            with Crossing(args, world, label) as run:
                discovery = run.call("world.describe")
                if not discovery["navigation"]["runtime_available"]:
                    raise RuntimeError("This runtime needs committed water sampling and a native navigation backend.")
                run.author(label)
                evidence[label] = navigation_trial(run, label)
            if label == "retarget":
                with Crossing(args, world, "retarget-cold") as run:
                    replay_navigation_checkpoint(run, evidence[label]["observations"])
        (args.output / "navigation-summary.json").write_text(json.dumps(evidence, indent=2) + "\n")
        return 0
    worlds = ["rising"] if args.play else ["rising", "dry", "interior", "receding"]
    evidence = {}
    for label in worlds:
        world = args.output / (label + "-world")
        world.mkdir()
        with Crossing(args, world, label) as run:
            run.author(label)
            run.start_runtime()
            run.load_game("FloodCrossingGame")
            if args.play:
                report = run.owner.call("runtime.play", dict(session_id=run.session, request_id=ticket(),
                    expected_tick=0, controller=uid(PLAYER), camera=uid(CAMERA), mode="interactive",
                    width=1280, height=720, gamepad={"mode": "disabled"}), timeout=86400)
                return 0 if report["success"] else 1
            observations, clearance = replay(run, label)
            evidence[label] = dict(observations=observations, clearance=clearance)
        checkpoint = {"rising": CHECKPOINT, "receding": EARLY_CHECKPOINT}.get(label)
        if checkpoint is not None:
            with Crossing(args, world, label + "-cold") as run:
                run.restore_crossing(checkpoint)
                assert run.snapshot() == observations[checkpoint]
                replay(run, label, observations)
    (args.output / "crossing-summary.json").write_text(json.dumps(evidence, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
