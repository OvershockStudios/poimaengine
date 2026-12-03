#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Author the Water Carry yard and launch it or verify native gameplay."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import math
import struct
from pathlib import Path
import sys
import threading
import traceback
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/python"))
from poima_client import RpcError, WorldClient

PLAYER, CAMERA, SOCKET = 100, 101, 102
VESSEL, SOURCE, RECEIVER, RACK = 200, 201, 202, 203
TERRAIN = 980
BUTTONS = {"save": 510, "load": 511, "resume": 512}
WATER_TARGETS = {"cistern": 3.7, "trough": -5.5}


def uid(n):
    return f"{n:032x}"


def ticket():
    return uuid.uuid4().hex


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def author(yard):
    recipe = json.dumps(dict(format="poima.terrain.heightfield", version=1, samples_x=3, samples_z=3,
                             tile_cells=2, origin_m=[-8, 0, -8], spacing_m=[8, 8], heights_m=[0] * 9))
    terrain = yard.call("world.terrain.inspect", recipe=recipe)
    terrain_hash = terrain["recipe_sha256"]
    assert yard.call("world.terrain.cook", recipe=recipe, expected_recipe_sha256=terrain_hash) == terrain
    tile, = terrain["tiles"]
    mesh = dict(asset=tile["asset"], primitive=tile["primitive"])
    ops = []

    def component(n, key, **value):
        ops.append(dict(op="component.set", id=uid(n), type=key, value=value))

    def entity(n, name, position, parent=None, scale=(1, 1, 1)):
        ops.append(dict(op="entity.create", id=uid(n), name=name, parent=uid(parent) if parent else None))
        component(n, "Transform", position=position, rotation=[0, 0, 0, 1], scale=scale)

    def box(n, name, position, size, color, parent=None, solid=False):
        entity(n, name, position, parent, size)
        component(n, "MeshRenderer", primitive="box", visible=True, albedo=color)
        if solid:
            component(n, "BoxCollider", half_extents=[.5] * 3, motion="static", mass=1, friction=.7, restitution=0)

    entity(TERRAIN, "Dry stone yard", [0, 0, 0])
    component(TERRAIN, "StaticMesh", **mesh, visible=True)
    component(TERRAIN, "MeshCollider", **mesh, friction=.7, restitution=0)
    entity(PLAYER, "Visitor", [1.8, .02, 5.8])
    entity(CAMERA, "Visitor camera", [0, 1.58, 0], PLAYER)
    entity(SOCKET, "Vessel socket", [.33, -.29, -.57], CAMERA)
    component(CAMERA, "Camera", vertical_fov=75, near=.08, far=60)
    component(PLAYER, "CharacterController", radius=.3, height=1.8, speed=3, jump_speed=5, camera=uid(CAMERA))
    box(RACK, "Vessel rack", [1.8, .85, 4.5], [.7, 1.7, .3], [.31, .24, .16], solid=True)
    entity(VESSEL, "Copper vessel", [1.8, 1.73, 4.5])
    copper = [.63, .31, .18]
    box(204, "Vessel bottom", [0, -.045, 0], [.21, .025, .2], copper, VESSEL)
    for n, x in ((205, -.09), (206, .09)):
        box(n, "Vessel side", [x, .025, 0], [.03, .13, .2], copper, VESSEL)
    for n, z in ((207, -.085), (208, .085)):
        box(n, "Vessel rim", [0, .025, z], [.16, .13, .03], copper, VESSEL)
    for n, (name, z) in enumerate(WATER_TARGETS.items()):
        station = SOURCE + n
        color = [.26, .47, .51] if n == 0 else [.28, .46, .29]
        box(station, name.title(), [0, .88, z - .35], [.72, 1.76, .14], color, solid=True)
        box(220 + n * 4, "Basin base", [0, .55, z], [.72, 1.1, .72], color, solid=True)
        for j, x in enumerate((-.34, .34)):
            box(221 + n * 4 + j, "Basin side", [x, 1.2, z], [.08, .2, .72], color)
        box(223 + n * 4, "Basin lip", [0, 1.14, z + .34], [.72, .08, .08], color)

    entity(40, "Ambient daylight", [0, 0, 0])
    component(40, "LightingEnvironment", ambient=[.55, .56, .57], exposure=1)
    ops.append(dict(op="physics_checkpoint.set", definition=dict(version=1)))
    for n, kind, label, y in [(500, "panel", "Water Carry", 12), (501, "label", "Water Carry", 7),
                               *[(n, "button", action.title(), 85 + 39*i)
                                 for i, (action, n) in enumerate(BUTTONS.items())]]:
        panel = n == 500
        ops.append(dict(op="ui.element.set", id=uid(n), element=dict(
            parent=None if panel else uid(500), kind=kind, name=label,
            text="" if panel else label, action=label.lower() if kind == "button" else None,
            visible=True, enabled=True, layout=dict(position="absolute",
                left=dict(unit="dp", value=12), top=dict(unit="dp", value=y),
                width=dict(unit="dp", value=392 if panel else 368),
                height=dict(unit="dp", value=206 if panel else 72 if kind == "label" else 34)),
            style=dict(background_color={"panel": "#1a282eee", "label": "#00000000", "button": "#35535d"}[kind],
                       color="#eef4f5", font_size=15))))
    revision = yard.call("world.transact", request_id=ticket(), base_revision=0, ops=ops)["revision"]

    def reservoir(name, capacity, initial, placed):
        tank = dict(id=name, capacity_m3=capacity, initial_volume_m3=initial,
                    area_m2=.36 if placed else .018, floor_height_m=1.1 if placed else 0)
        if placed:
            tank["footprint"] = dict(min_xz_m=[-.3, WATER_TARGETS[name] - .3], size_xz_m=[.6, .6])
        return tank

    storage = dict(reservoirs=[reservoir("cistern", .02, .012, True), reservoir("vessel", .004, 0, False),
                               reservoir("trough", .006, 0, True)],
                   ports=[dict(id="yard_drain", **{"from": {"reservoir": "cistern"}, "to": {"cell": [0, 0]}},
                               sill_height_m=1.12, conductance_m2_s=1, max_flow_m3_s=.01, openness=0)])
    water = dict(revision=revision, terrain=dict(recipe=recipe), tile_entities=[uid(TERRAIN)],
                 expected_terrain_recipe_sha256=terrain_hash,
                 grid=dict(cells_x=1, cells_z=1, cell_size_m=2.5, origin_x_m=-2.5, origin_z_m=-1.25),
                 initial_depths_m=[0], optics=dict(follow_terrain=True, extinction_per_m=[.12, .4, .75],
                             scattered_radiance=[.05, .1, .15]), storage=storage)
    plan = yard.call("world.water.plan", **water)
    assert yard.call("world.water.cook", **water, expected_plan_sha256=plan["plan_sha256"]) == plan
    return yard.call("world.transact", request_id=ticket(), base_revision=revision,
                     ops=[dict(op="water.set", asset=plan["plan_sha256"])])["revision"]


class Yard:
    def __init__(self, args, attempt, evidence, name):
        self.args, self.evidence, self.name = args, evidence, name
        self.session, self.tick = ticket(), 0
        self.client = WorldClient.open(str(args.binary), str(args.project / "world.json"),
                                       trace_directory=str(attempt / name))

    def call(self, method, **params):
        row = dict(owner=self.name, method=method, params=params)
        self.evidence["calls"].append(row)
        try:
            timeout = threading.TIMEOUT_MAX / 2 if method == "runtime.play" else 60
            row["result"] = self.client.call(method, params, timeout=timeout)
            return row["result"]
        except RpcError as error:
            row["error"] = dict(code=error.code, message=error.message)
            raise

    @contextmanager
    def own(self):
        try:
            root = self.args.project / "saves"
            root.mkdir(exist_ok=True)
            self.generation = self.call("save.configure", request_id=ticket(), expected_generation=0,
                                        root=str(root))["generation"]
            yield self
        finally:
            self.client.close()
            code = self.client.transport.returncode
            self.evidence["owners"].append(dict(name=self.name, exit_code=code))
            if code != 0:
                raise RuntimeError(f"Water Carry native owner exited with code {code}.")

    def gameplay(self, fault=False):
        if self.args.descriptor:
            path = self.args.fault_descriptor if fault else self.args.descriptor
            return dict(descriptor=str(path))
        path = self.args.fault_assembly if fault else self.args.assembly
        game_type = "Poima.Verification.ReservoirExchangeFault" if fault else "Poima.Examples.WaterCarryGame"
        return dict(hostfxr=str(self.args.hostfxr), bridge=str(self.args.bridge),
                    assembly=str(path), type=game_type)

    def start(self, fault=False):
        revision = self.call("world.inspect")["revision"]
        if not revision:
            revision = author(self)
        self.call("runtime.start", revision=revision, session_id=self.session)
        method = "runtime.gameplay.load_native" if self.args.descriptor else "runtime.gameplay.load"
        loaded = self.call(method, session_id=self.session, request_id=ticket(),
                           expected_tick=0, expected_revision=0, **self.gameplay(fault))
        self.check_backend(loaded["module"])

    def check_backend(self, module):
        assert module["backend"] == self.args.backend, module
        if self.args.descriptor:
            diagnostics = module["native_diagnostics"]
            assert diagnostics["dynamic_code_supported"] is False and diagnostics["dynamic_code_compiled"] is False

    def step(self, count=1, move=(0, 0), use=False):
        reply = self.call("runtime.step", request_id=ticket(), session_id=self.session,
                          expected_tick=self.tick, expected_structure_revision=self.inspect()["structure_revision"],
                          ticks=count, inputs=[dict(entity=uid(PLAYER), move=move, use=use)])
        assert reply["current_tick"] == self.tick + count
        self.session, self.tick = reply["current_session_id"], reply["current_tick"]

    def observe(self, method, **params):
        return self.call(method, session_id=self.session, tick=self.tick, **params)

    def inspect(self):
        return self.call("runtime.inspect", session_id=self.session)

    def control(self, action):
        live = self.inspect()
        module = self.observe("runtime.gameplay.inspect")
        reply = self.call("runtime.ui.activate", session_id=self.session, request_id=ticket(),
                          expected_tick=self.tick, expected_ui_revision=live["ui_revision"],
                          expected_control_sequence=live["control_sequence"],
                          expected_structure_revision=live["structure_revision"],
                          expected_gameplay_revision=module["revision"], id=uid(BUTTONS[action]))
        self.session, self.tick = reply["current_session_id"], reply["current_tick"]
        return reply

    def restore(self):
        revision = self.call("world.inspect")["revision"]
        reply = self.call("save.load", request_id=ticket(), configuration_generation=self.generation,
                          slot="water-carry", expected_generation=1, revision=revision,
                          expected_session_id=None, expected_tick=None, expected_gameplay_revision=None,
                          expected_component_revision=None, expected_structure_revision=None,
                          expected_ui_revision=None, expected_control_sequence=None,
                          new_session_id=self.session, gameplay=self.gameplay())
        self.tick = reply["tick"]
        module = self.observe("runtime.gameplay.inspect", include_schema=True)["module"]
        self.check_backend(module)

    def snapshot(self):
        player = self.observe("runtime.entity", id=uid(PLAYER))["world_matrix"]
        vessel = self.observe("runtime.entity", id=uid(VESSEL))["world_matrix"]
        water = self.observe("runtime.water.inspect", cells=[[0, 0]], points=[player[12:15]])
        state = self.observe("runtime.gameplay.inspect")["module"]["values"]
        ui = self.observe("runtime.ui.inspect")["elements"]
        attachments = self.observe("runtime.attachment.inspect")["bindings"]
        return dict(tick=self.tick, player=player, vessel=vessel, water=water["storage"], total=water["volume_m3"],
                    grid_height=water["cells"][0]["depth_m"], point=water["points"][0],
                    ledger=water.get("last_step"), state=state, ui=ui, attachments=attachments)


def expect(yard, label, volumes, feedback, transfers, record=True):
    sample = yard.snapshot()
    if record:
        yard.evidence["observations"][label] = sample
    assert math.isclose(sample["total"], .012, rel_tol=0, abs_tol=1e-12), sample
    stocks = {tank["id"]: tank["volume_m3"] for tank in sample["water"]["reservoirs"]}
    assert all(math.isclose(stocks[name], volume, rel_tol=0, abs_tol=1e-12)
               for name, volume in zip(("cistern", "vessel", "trough"), volumes)), stocks
    assert sample["state"] == dict(Feedback=feedback, SuccessfulTransfers=transfers), sample
    ledger = sample["ledger"]
    assert ledger["supplied_m3"] == ledger["drained_m3"] == sample["grid_height"] == sample["point"]["submersion_m"] == 0
    assert all(math.isclose(ledger[k], .012, rel_tol=0, abs_tol=1e-12)
               for k in ("volume_before_m3", "volume_after_m3")), ledger
    return sample


def finish(yard, record):
    yard.step(70, (0, 1))
    yard.step(36, (1, 0))
    yard.step(use=True)
    expect(yard, "first_pour", (.008, 0, .004), 5, 2, record)
    yard.step(use=True)
    expect(yard, "empty_vessel", (.008, 0, .004), 8, 2, record)

    yard.step(36, (-1, 0))
    yard.step(186, (0, -1))
    yard.step(36, (1, 0))
    yard.step(use=True)
    expect(yard, "second_fill", (.004, .004, .004), 4, 3, record)
    yard.step(36, (-1, 0))
    yard.step(186, (0, 1))
    yard.step(36, (1, 0))
    yard.step(use=True)
    expect(yard, "capped_pour", (.004, .002, .006), 6, 4, record)
    yard.step(use=True)
    return expect(yard, "full_receiver", (.004, .002, .006), 10, 4, record)


def replay(yard):
    yard.step(36, (-1, 0))
    yard.step(use=True)
    expect(yard, "unheld_source_refused", (.012, 0, 0), 3, 0)
    yard.step(36, (1, 0))
    yard.step(use=True)
    expect(yard, "picked_up", (.012, 0, 0), 1, 0)
    yard.step(36, (-1, 0))
    yard.step(use=True)
    filled = expect(yard, "first_fill", (.008, .004, 0), 4, 1)
    yard.step(use=True)
    expect(yard, "full_vessel", (.008, .004, 0), 7, 1)
    yard.call("runtime.attachment.apply", session_id=yard.session, request_id=ticket(), expected_tick=yard.tick,
              expected_structure_revision=yard.inspect()["structure_revision"],
              commands=[dict(entity=uid(VESSEL), mode="reset")])
    yard.step(use=True)
    detached = expect(yard, "stale_hold_refused", (.008, .004, 0), 3, 1)
    assert detached["attachments"] == []
    yard.step(36, (1, 0))
    yard.step(use=True)
    yard.step(36, (-1, 0))
    yard.step(36, (-1, 0))
    yard.step(116, (0, 1))
    yard.step(use=True)
    carry = expect(yard, "checkpoint_in_dry_yard", (.008, .004, 0), 2, 1)
    assert carry["point"]["column"]["cell"] == [0, 0] and carry["point"]["column"]["depth_m"] == 0
    assert carry["vessel"][14] < filled["vessel"][14] - 5
    assert carry["attachments"][0]["anchor"] == uid(SOCKET)
    saved = yard.control("save")
    assert saved["save_serviced"] and saved["save_operation"]["state"] == 3, saved
    selected = yard.call("save.inspect", slot="water-carry")["selected"]
    payload, = (yard.args.project / "saves/slot-water-carry").glob("p-*.bin")
    assert digest(payload) == selected["sha256"]
    yard.evidence["checkpoint_sha256"] = selected["sha256"]
    final = finish(yard, True)
    loaded = yard.control("load")
    assert loaded["runtime_replaced"] and loaded["save_operation"]["state"] == 3
    assert yard.snapshot() == carry
    assert finish(yard, False) == final
    return carry, final


def fault_replay(yard):
    yard.start(fault=True)
    before = yard.snapshot()
    try:
        yard.step(2)
    except RpcError as error:
        assert error.code == -32040 and "Reservoir batch rollback witness" in error.message, error
    else:
        raise AssertionError("Expected the second callback to reject the batch.")
    assert yard.snapshot() == before
    yard.control("resume")
    yard.step()
    first_tick = yard.snapshot()
    saved = yard.control("save")
    assert saved["save_serviced"] and saved["save_operation"]["state"] == 3
    yard.step()
    after = yard.snapshot()
    restored = yard.control("load")
    assert restored["runtime_replaced"] and restored["save_operation"]["state"] == 3
    assert yard.snapshot() == first_tick
    yard.step()
    assert yard.snapshot() == after
    yard.evidence["observations"]["restored_first_tick"] = first_tick
    assert after["state"] == dict(Ticks=2, AllowCommit=1)
    assert next(t for t in after["water"]["reservoirs"] if t["id"] == "vessel")["volume_m3"] == .004
    assert math.isclose(after["total"], before["total"], rel_tol=0, abs_tol=1e-12)
    yard.evidence["observations"]["accepted_batch_retry"] = after


def bmp_patch(path, center, size):
    image = path.read_bytes()
    assert image[:2] == b"BM"
    offset, = struct.unpack_from("<I", image, 10)
    width, signed_height, planes, bits = struct.unpack_from("<iiHH", image, 18)
    assert (width, abs(signed_height)) == size and planes == 1 and bits in (24, 32)
    height = abs(signed_height)
    stride = (width * bits + 31) // 32 * 4
    x, y = center
    assert 3 <= x < width - 3 and 3 <= y < height - 3
    pixels = []
    for row in range(y - 3, y + 4):
        row_start = offset + (height - 1 - row if signed_height > 0 else row) * stride
        for column in range(x - 3, x + 4):
            start = row_start + column * (bits // 8)
            pixels.append(list(image[start:start + 3]))
    return pixels


def visible_replay(yard, attempt):
    yard.start()
    requested_size = (960, 540)

    def play(name, sequence):
        path = attempt / (name + ".bmp")
        expected = yard.tick + sum(segment["ticks"] for segment in sequence)
        report = yard.call("runtime.play", session_id=yard.session, request_id=ticket(), expected_tick=yard.tick,
                           expected_structure_revision=yard.inspect()["structure_revision"], controller=uid(PLAYER),
                           camera=uid(CAMERA), mode="replay", sequence=sequence, width=requested_size[0], height=requested_size[1],
                           gpu=yard.args.gpu, samples=1, path=str(path))
        assert report["success"] and report["stop_reason"] == "replay_complete", report
        assert report["hardware"] and report["capture_written"] and report["nvrhi_errors"] == 0, report
        assert report["frames_presented"] > 0
        yard.tick = yard.inspect()["tick"]
        assert yard.tick == expected
        dimensions = (report["width"], report["height"])
        yard.evidence["presented"][name] = dict(sha256=digest(path), tick=yard.tick, size=dimensions,
                                              frames=report["frames_presented"], gpu=report["gpu"])
        return path, dimensions

    # Stop at the receiving trough with a full carried vessel. Hold the view
    # still before sampling so the second capture differs at the water plane.
    before, size = play("trough-before", [
        dict(ticks=1, use=True), dict(ticks=36, move=[-1, 0]), dict(ticks=1, use=True),
        dict(ticks=36, move=[-1, 0]), dict(ticks=186, move=[0, 1]), dict(ticks=36, move=[1, 0]), dict(ticks=24),
    ])
    expect(yard, "presented_carry", (.008, .004, 0), 4, 1)
    eye_before = yard.observe("runtime.entity", id=uid(CAMERA))["world_matrix"]
    after, wet_size = play("trough-after", [dict(ticks=1, use=True)])
    assert wet_size == size
    expect(yard, "presented_pour", (.008, 0, .004), 5, 2)
    eye_after = yard.observe("runtime.entity", id=uid(CAMERA))["world_matrix"]
    assert max(abs(a-b) for a, b in zip(eye_before, eye_after)) < 1e-4

    # A point over the authored basin bottom is clear of the HUD and carried
    # vessel. Project it from the committed, perspective player camera.
    target = (0, 1.108, WATER_TARGETS["trough"] - .1)
    relative = [target[i] - eye_after[12+i] for i in range(3)]
    right, up, backward = (sum(m*d for m, d in zip(eye_after[i:i+3], relative)) for i in (0, 4, 8))
    assert backward < 0
    focal = size[1] / (2 * math.tan(math.radians(75 / 2)))
    center = (round(size[0] / 2 - focal * right / backward), round(size[1] / 2 + focal * up / backward))
    dry, wet = bmp_patch(before, center, size), bmp_patch(after, center, size)
    changed = sum(max(abs(a-b) for a, b in zip(x, y)) >= 8 for x, y in zip(dry, wet))
    yard.evidence["liquid_pixels"] = dict(center=center, changed=changed, before=dry, after=wet)
    assert changed >= 16, yard.evidence["liquid_pixels"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "project"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("bridge", "hostfxr", "assembly", "descriptor", "fault-assembly", "fault-descriptor"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--present", action="store_true", help="Verify a Windows Vulkan replay and liquid readback.")
    parser.add_argument("--gpu", type=int, default=0)
    args = parser.parse_args()
    if not __debug__ or (args.verify and args.project.exists()):
        parser.error("Use Python assertions, and choose a fresh project for verification.")
    if args.present and not args.verify:
        parser.error("--present requires --verify.")
    coreclr = (args.bridge, args.hostfxr, args.assembly)
    if (args.descriptor and any(coreclr)) or (not args.descriptor and not all(coreclr)):
        parser.error("Supply --descriptor or all three CoreCLR paths (--bridge, --hostfxr, --assembly).")
    if (args.fault_assembly and (args.descriptor or not args.verify)) or (
            args.fault_descriptor and (not args.descriptor or not args.verify)):
        parser.error("The optional fault artifact needs --verify and the same backend as the game.")
    args.backend = "native_aot" if args.descriptor else "coreclr"
    artifact_paths = ("binary", "bridge", "hostfxr", "assembly", "descriptor", "fault_assembly", "fault_descriptor")
    files = {}
    for name in artifact_paths:
        if path := getattr(args, name):
            path = path.resolve(strict=True)
            setattr(args, name, path)
            files[name] = digest(path)
    args.project = args.project.resolve()
    args.project.mkdir(parents=True, exist_ok=True)
    attempt = args.project / ("replay" if args.verify else f"play-{ticket()}")
    attempt.mkdir()
    evidence = dict(passed=False, backend=args.backend, owners=[], calls=[], observations={}, presented={}, sha256=files)
    try:
        with Yard(args, attempt, evidence, "first").own() as yard:
            yard.start()
            if args.verify:
                carry, final = replay(yard)
            else:
                report = yard.call("runtime.play", session_id=yard.session, request_id=ticket(),
                                   expected_tick=0, controller=uid(PLAYER), camera=uid(CAMERA),
                                   width=1280, height=720, gpu=args.gpu, mode="interactive")
                if not report["success"]:
                    raise RuntimeError(report)
        if args.verify:
            with Yard(args, attempt, evidence, "cold").own() as cold:
                cold.restore()
                assert cold.snapshot() == carry
                assert finish(cold, False) == final
        if args.fault_assembly or args.fault_descriptor:
            with Yard(args, attempt, evidence, "fault").own() as fault:
                fault_replay(fault)
        if args.present:
            with Yard(args, attempt, evidence, "window").own() as window:
                visible_replay(window, attempt)
        evidence["passed"] = True
    except Exception:
        evidence["error"] = traceback.format_exc()
        print(evidence["error"], file=sys.stderr)
    finally:
        (attempt / "water-carry-evidence.json").write_text(json.dumps(evidence, indent=2) + "\n")
    return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
