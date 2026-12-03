#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Track a live filling basin and verify committed gameplay reads and cold restore."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/python"))
from poima_client import RpcError, WorldClient

TERRAIN, MARKER = f"{1:032x}", f"{2:032x}"
POINTS = [[.75, .1, .5], [3.25, .1, .5], [-.5, .1, .5]]
PARITY_POINTS = POINTS + [[8, .1, .5], [.75, .4, .5], [.75, -.1, .5]]
SLOT = "filling-habitat"
MID, END = 8, 18


def ticket():
    return uuid.uuid4().hex


class Habitat:
    def __init__(self, args, outer, name):
        self.args = args
        self.session = ticket()
        self.tick = 0
        self.owner = WorldClient.open(str(args.binary), self.native(outer / "world.json"),
                                      trace_directory=str(args.output / name), close_timeout=10)

    def native(self, path):
        if self.args.windows_interop:
            return subprocess.check_output(["wslpath", "-w", str(path)], text=True, timeout=10).strip()
        return str(path)

    def __enter__(self):
        return self

    def __exit__(self, *error):
        self.owner.close()
        if self.owner.transport.returncode != 0:
            raise RuntimeError(f"Native process exited with {self.owner.transport.returncode}")

    def call(self, method, **params):
        return self.owner.call(method, params, timeout=60)

    def transact(self, *ops):
        revision = self.call("world.inspect")["revision"]
        return self.call("world.transact", request_id=ticket(), base_revision=revision, ops=ops)["revision"]

    def author(self):
        recipe = json.dumps(dict(format="poima.terrain.heightfield", version=1, samples_x=3, samples_z=3,
                                 tile_cells=2, origin_m=[0, 0, 0], spacing_m=[1, 1], heights_m=[0] * 9))
        terrain = self.call("world.terrain.inspect", recipe=recipe)
        assert terrain == self.call("world.terrain.cook", recipe=recipe,
                                    expected_recipe_sha256=terrain["recipe_sha256"])
        tile, = terrain["tiles"]
        mesh = dict(asset=tile["asset"], primitive=tile["primitive"])

        def component(entity, kind, **value):
            return dict(op="component.set", id=entity, type=kind, value=value)

        revision = self.transact(
            dict(op="entity.create", id=TERRAIN, name="Filling basin bed"),
            component(TERRAIN, "StaticMesh", **mesh, visible=True),
            component(TERRAIN, "MeshCollider", **mesh, friction=.6, restitution=0),
            dict(op="entity.create", id=MARKER, name="Live water-height follower"),
            component(MARKER, "Transform", position=[.75, .25, .5], rotation=[0, 0, 0, 1], scale=[.1] * 3),
            component(MARKER, "MeshRenderer", primitive="box", visible=True, albedo=[.87, .42, .06]),
            component(MARKER, "BoxCollider", motion="kinematic", half_extents=[.5] * 3,
                      friction=.5, restitution=0, mass=1),
            dict(op="physics_checkpoint.set", definition=dict(version=1)),
        )

        def tank(name, initial, **extra):
            return dict(id=name, floor_height_m=0, area_m2=1, capacity_m3=1, initial_volume_m3=initial, **extra)

        water = dict(
            revision=revision, terrain=dict(recipe=recipe), tile_entities=[TERRAIN],
            expected_terrain_recipe_sha256=terrain["recipe_sha256"],
            grid=dict(cells_x=2, cells_z=1, origin_x_m=0, origin_z_m=0, cell_size_m=1, relaxation_per_second=6),
            initial_depths_m=[.4, .02], currents=dict(max_speed_m_s=5, min_depth_m=.01),
            optics=dict(follow_terrain=True, extinction_per_m=[0, 0, 0], scattered_radiance=[0, 0, 0],
                        offshore=dict(edge="min_x", surface_height_m=.5, depth_m=2)),
            exchanges=[dict(cell=[0, 0], source_m3_per_second=4, drain_m3_per_second=0)],
            storage=dict(
                reservoirs=[tank("buffer", .5), tank("tank", .25, footprint=dict(min_xz_m=[3, 0], size_xz_m=[1, 1]))],
                ports=[dict(id="unused", **{"from": dict(reservoir="tank"), "to": dict(cell=[0, 0])},
                            sill_height_m=0, conductance_m2_s=1, max_flow_m3_s=1, openness=0)]))
        plan = self.call("world.water.plan", **water)
        assert self.call("world.water.cook", **water, expected_plan_sha256=plan["plan_sha256"]) == plan
        self.transact(dict(op="water.set", asset=plan["plan_sha256"]))
        return plan["plan_sha256"]

    def module(self, kind="FillingHabitatGame"):
        if self.args.native_descriptor:
            return dict(descriptor=self.native(self.args.native_descriptor),
                        expected_descriptor_sha256=self.args.descriptor_sha256)
        return dict(hostfxr=self.native(self.args.hostfxr), bridge=self.native(self.args.bridge),
                    assembly=self.native(self.args.assembly), type="Poima.Examples." + kind)

    def start_runtime(self):
        self.call("runtime.start", session_id=self.session, revision=self.call("world.inspect")["revision"])

    def load_game(self, kind="FillingHabitatGame"):
        method = "runtime.gameplay.load_native" if self.args.native_descriptor else "runtime.gameplay.load"
        return self.call(method, session_id=self.session, request_id=ticket(),
                         expected_tick=0, expected_revision=0, **self.module(kind))

    def initial_water(self):
        raw = self.call("runtime.water.inspect", session_id=self.session, tick=0, points=PARITY_POINTS)
        return json.dumps(raw["points"], sort_keys=True)

    def step(self):
        self.call("runtime.step", request_id=ticket(), session_id=self.session, expected_tick=self.tick, ticks=1)
        self.tick += 1

    def snapshot(self):
        params = dict(session_id=self.session, tick=self.tick)
        game = self.call("runtime.gameplay.inspect", **params)
        marker = self.call("runtime.entity", id=MARKER, **params)
        return dict(state=game["module"]["values"], marker=marker["world_matrix"])

    def check_step(self):
        raw = self.call("runtime.water.inspect", session_id=self.session, tick=self.tick, points=POINTS)
        grid, tank, offshore = raw["points"]
        self.step()
        snapshot = self.snapshot()
        state = snapshot["state"]
        assert [state[key] for key in ("Floor", "Surface", "Depth")] == [
            grid["column"][key] for key in ("floor_height_m", "surface_height_m", "depth_m")], (raw, state)
        assert state["Submersion"] == grid["submersion_m"] > 0, (raw, state)
        assert state["HasCurrent"] == 1, state
        assert [state["CurrentX"], 0, state["CurrentZ"]] == grid["water_velocity_m_s"], (raw, state)
        assert state["TankBefore"] == state["TankAfter"] == tank["column"]["surface_height_m"], (raw, state)
        assert offshore["column"]["offshore"] and state["OffshoreDepth"] == offshore["column"]["depth_m"] == 2
        assert state["Transferred"] == .2 and state["TankAfter"] == (.25 if self.tick == 1 else .45), state
        assert [state[k] for k in ("AtSurface", "BelowBed", "DryGridColumn", "OutsideRegion", "OutsideColumn",
                                   "OutsideCurrent")] == [0, 0, 1, 1, 0, 0], state
        assert abs(snapshot["marker"][13] - (state["Surface"] - .15)) < 2e-6, snapshot
        return snapshot

    def configure_saves(self):
        saves = self.args.output / "saves"
        saves.mkdir(exist_ok=True)
        return self.call("save.configure", request_id=ticket(), expected_generation=0, root=self.native(saves))["generation"]

    def save(self):
        return self.call("save.write", request_id=ticket(), configuration_generation=self.configure_saves(),
                         slot=SLOT, expected_generation=0, session_id=self.session, expected_tick=self.tick,
                         expected_gameplay_revision=1)

    def restore(self):
        restored = self.call("save.load", request_id=ticket(), configuration_generation=self.configure_saves(),
                             slot=SLOT, expected_generation=1, revision=self.call("world.inspect")["revision"],
                             expected_session_id=None, expected_tick=None, expected_gameplay_revision=None,
                             expected_component_revision=None, expected_structure_revision=None,
                             expected_ui_revision=None, expected_control_sequence=None,
                             new_session_id=self.session, gameplay=self.module())
        self.tick = restored["tick"]
        assert self.tick == MID, restored


def expect_error(call, contains):
    try:
        call()
    except RpcError as error:
        assert contains.lower() in str(error).lower(), (contains, str(error))
        return
    raise AssertionError(f"Expected rejection containing {contains!r}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("binary", "output"):
        parser.add_argument("--" + field, required=True, type=lambda value: Path(value).resolve())
    for field in ("hostfxr", "bridge", "assembly", "legacy-binary", "native-descriptor"):
        parser.add_argument("--" + field, type=lambda value: Path(value).resolve())
    parser.add_argument("--windows-interop", action="store_true", help="Use a Windows executable from WSL.")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Verification requires Python assertions.")
    managed = (args.hostfxr, args.bridge, args.assembly)
    if args.native_descriptor:
        if any(managed) or args.legacy_binary:
            parser.error("--native-descriptor uses the single AOT module. Omit CoreCLR options and --legacy-binary.")
        args.descriptor_sha256 = hashlib.sha256(args.native_descriptor.read_bytes()).hexdigest()
    elif not all(managed):
        parser.error("Supply --native-descriptor or all of --hostfxr, --bridge and --assembly.")
    args.output.mkdir()
    world = args.output / "basin"
    world.mkdir()
    with Habitat(args, world, "baseline") as basin:
        digest = basin.author()
        basin.start_runtime()
        initial_basin_water = basin.initial_water()
        loaded = basin.load_game()
        backend = "native_aot" if args.native_descriptor else "coreclr"
        assert loaded["revision"] == 1 and loaded["module"]["backend"] == backend, loaded
        if args.native_descriptor:
            diagnostics = loaded["module"]["native_diagnostics"]
            assert diagnostics["dynamic_code_supported"] is False and diagnostics["dynamic_code_compiled"] is False
        samples = {}
        while basin.tick < END:
            sample = basin.check_step()
            samples[basin.tick] = sample
            if basin.tick == MID:
                basin.save()
        assert samples[END]["state"]["Surface"] > samples[MID]["state"]["Surface"] > samples[1]["state"]["Surface"]
        assert any(sample["state"]["CurrentX"] > 0 for sample in samples.values())
    with Habitat(args, world, "cold") as basin:
        basin.restore()
        assert basin.snapshot() == samples[MID]
        while basin.tick < END:
            restored = basin.check_step()
            assert restored == samples[basin.tick], (basin.tick, restored, samples[basin.tick])
    if args.native_descriptor:
        descriptor = json.loads(args.native_descriptor.read_bytes())
        hashes = dict(binary=hashlib.sha256(args.binary.read_bytes()).hexdigest(),
                      native_descriptor=args.descriptor_sha256,
                      native_library=hashlib.sha256((args.native_descriptor.parent / descriptor["library"]).read_bytes()).hexdigest())
    else:
        unbound = args.output / "unbound"
        unbound.mkdir()
        with Habitat(args, unbound, "unbound-game") as world_without_water:
            world_without_water.start_runtime()
            initial_unbound_water = world_without_water.initial_water()
            world_without_water.load_game("WaterSampleUnboundGame")
            world_without_water.step()
            game = world_without_water.call("runtime.gameplay.inspect", session_id=world_without_water.session, tick=1)
            assert game["module"]["values"]["Observed"] == 1, game
        with Habitat(args, unbound, "budget") as budget:
            budget.start_runtime()
            budget.load_game("WaterSampleBudgetGame")
            before = budget.call("runtime.gameplay.inspect", session_id=budget.session, tick=0)
            expect_error(budget.step, "Gameplay water sample budget exceeded")
            assert budget.tick == 0 and budget.call("runtime.gameplay.inspect", session_id=budget.session, tick=0) == before
        hashes = {key: hashlib.sha256(getattr(args, key).read_bytes()).hexdigest() for key in
                  ("binary", "hostfxr", "bridge", "assembly")}
        if args.legacy_binary:
            args.binary = args.legacy_binary
            with Habitat(args, unbound, "legacy-refusal") as legacy:
                legacy.start_runtime()
                assert legacy.initial_water() == initial_unbound_water
                expect_error(lambda: legacy.load_game("WaterSampleUnboundGame"), "water_sample_v1")
            with Habitat(args, world, "legacy-water-points") as legacy:
                legacy.start_runtime()
                assert legacy.initial_water() == initial_basin_water
            hashes["legacy_binary"] = hashlib.sha256(args.legacy_binary.read_bytes()).hexdigest()
    (args.output / "summary.json").write_text(json.dumps(
        dict(plan_sha256=digest, checkpoint=MID, end=END, exact_cold_replay=True, backend=backend, samples=samples, sha256=hashes),
        indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
