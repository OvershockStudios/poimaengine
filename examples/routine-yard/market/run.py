#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify the native night-market routine and a fresh-process checkpoint."""
import argparse
import json
import math
import subprocess
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools/python"))
from poima_client import WorldClient

CHECKPOINT, END = 106, 350
BOUNDARIES = {CHECKPOINT, 120, 121, 240, 241}
ROUTE = "4bc3ea2add344845bec225bfd00d8f22"
SLOT = "market-routine"


def uid(value):
    return f"{value:032x}"


def ticket():
    return uuid.uuid4().hex


class Market:
    def __init__(self, args, label):
        self.args = args
        self.session = ticket()
        self.tick = 0
        self.client = WorldClient.open(str(args.binary), self.native(args.output / "world.json"),
                                       trace_directory=str(args.output / label), close_timeout=10)

    def __enter__(self):
        return self

    def __exit__(self, *error):
        self.client.close()
        if self.client.transport.returncode != 0:
            raise RuntimeError(f"Native owner exited with {self.client.transport.returncode}.")

    def native(self, path):
        if self.args.windows_interop:
            return subprocess.check_output(["wslpath", "-w", str(path)], text=True, timeout=10).strip()
        return str(path)

    def call(self, method, **params):
        return self.client.call(method, params, timeout=60)

    def transact(self, *ops):
        return self.call("world.transact", request_id=ticket(), base_revision=self.call("world.inspect")["revision"],
                         ops=ops)["revision"]

    def author(self):
        manifest = json.loads(Path(__file__).with_name("components.json").read_text())
        self.call("component.schema.import", request_id=ticket(), base_revision=0, manifest=manifest)
        ops = []

        def component(entity, component_type, **value):
            ops.append(dict(op="component.set", id=uid(entity), type=component_type, value=value))

        def entity(n, name, position, scale=(1, 1, 1), parent=None):
            ops.append(dict(op="entity.create", id=uid(n), name=name, parent=uid(parent) if parent else None))
            component(n, "Transform", position=position, scale=scale, rotation=[0, 0, 0, 1])

        def box(n, name, position, scale, color, motion=None, parent=None):
            entity(n, name, position, scale, parent)
            component(n, "MeshRenderer", primitive="box", visible=True, albedo=color)
            if motion:
                component(n, "BoxCollider", half_extents=[.5] * 3, motion=motion, mass=1, friction=.6, restitution=0)

        box(1, "Market square", [0, -.15, 0], [10, .3, 6], [.50, .43, .35], "static")
        entity(10, "Vendor", [-2, 0, .25])
        component(10, "CharacterController", radius=.26, height=1.65, speed=3, jump_speed=4, camera=None)
        component(10, "game:" + ROUTE, **{uid(1): [], uid(2): 0})
        box(13, "Vendor jacket", [0, .82, 0], [.42, 1.2, .34], [.19, .48, .43], parent=10)
        box(14, "Vendor head", [0, 1.51, 0], [.25, .27, .24], [.76, .55, .39], parent=10)
        entity(11, "Home destination", [-2, 0, .25])
        entity(12, "Stall destination", [2, 0, .25])
        box(20, "Market shutter", [2, .90, -1.15], [1.18, 1.65, .15], [.54, .27, .12], "kinematic")
        box(21, "Market counter", [2, .40, -1.7], [1.34, .8, .45], [.61, .43, .21], "static")
        box(22, "Home doorstep", [-2, .07, -.4], [.8, .14, .38], [.31, .32, .30], "static")
        ops.append(dict(op="physics_checkpoint.set", definition=dict(version=1)))
        revision = self.transact(*ops)
        nav = self.call("world.navigation.bake", revision=revision,
                        profile=dict(radius=.26, height=1.65, climb=.15, slope=35, cell_size=.10, cell_height=.05))
        self.transact(dict(op="navigation.set", asset=nav["asset"]))

    def module(self):
        return dict(hostfxr=self.native(self.args.hostfxr), bridge=self.native(self.args.bridge),
                    assembly=self.native(self.args.assembly), type="Poima.Examples.MarketRoutineGame")

    def start(self):
        self.call("runtime.start", session_id=self.session, revision=self.call("world.inspect")["revision"])
        returned = self.call("runtime.gameplay.load", session_id=self.session, request_id=ticket(),
                             expected_tick=0, expected_revision=0, **self.module())
        assert returned["module"]["backend"] == "coreclr", returned

    def snapshot(self):
        guard = dict(session_id=self.session, tick=self.tick)
        state = self.call("runtime.gameplay.inspect", **guard)["module"]["values"]
        vendor = self.call("runtime.entity", id=uid(10), **guard)
        shutter = self.call("runtime.entity", id=uid(20), **guard)
        component = self.call("runtime.component.get", id=uid(10), type=ROUTE, **guard)
        return dict(state=state, vendor=vendor["world_matrix"], motion=vendor["velocity"],
                    shutter=shutter["world_matrix"], route=component["values"],
                    component_revision=component["component_revision"])

    def save_root(self):
        saves = self.args.output / "saves"
        saves.mkdir(exist_ok=True)
        return self.call("save.configure", request_id=ticket(), expected_generation=0, root=self.native(saves))["generation"]

    def save(self, sample):
        self.call("save.write", request_id=ticket(), configuration_generation=self.save_root(),
                  slot=SLOT, expected_generation=0, session_id=self.session, expected_tick=self.tick,
                  expected_gameplay_revision=1, expected_component_revision=sample["component_revision"])

    def restore(self):
        restored = self.call("save.load", request_id=ticket(), configuration_generation=self.save_root(),
                             slot=SLOT, expected_generation=1, revision=self.call("world.inspect")["revision"],
                             expected_session_id=None, expected_tick=None, expected_gameplay_revision=None,
                             new_session_id=self.session, gameplay=self.module())
        self.tick = restored["tick"]
        assert self.tick == CHECKPOINT, restored

    def replay(self, reference=None):
        selected = {}
        while self.tick < END:
            following = min(t for t in set(range(10, END + 1, 10)) | BOUNDARIES if t > self.tick)
            self.call("runtime.step", request_id=ticket(), session_id=self.session, expected_tick=self.tick,
                      ticks=following - self.tick)
            self.tick = following
            sample = self.snapshot()
            if reference is not None:
                assert sample == reference[self.tick], (self.tick, sample, reference[self.tick])
            selected[self.tick] = sample
            if reference is None and self.tick == CHECKPOINT:
                assert sample["state"]["Arrived"] == sample["state"]["ShutterOpen"] == 1, sample
                self.save(sample)
        return selected


def verify(samples):
    before, midnight, closing, closed = (samples[t] for t in (120, 121, 240, 241))
    assert int(before["state"]["ClockMilliseconds"]) == 86_399_000
    assert int(midnight["state"]["ClockMilliseconds"]) == 86_400_000
    for sample in (before, midnight, closing):
        state = sample["state"]
        assert [state[k] for k in ("Activity", "Destination", "Plans", "ShutterOpen", "ShutterChanges")] == [2, uid(12), 1, 1, 1], sample
        assert abs(sample["shutter"][13] - 2.55) < 2e-6 and math.dist(sample["vendor"][12:15], [2, 0, .25]) < .08, sample
    assert [closed["state"][k] for k in ("Activity", "Destination", "Plans", "ShutterOpen", "ShutterChanges")] == [1, uid(11), 2, 0, 2], closed
    final = samples[END]
    assert [final["state"][k] for k in ("Activity", "Arrived", "Plans", "RouteRefused", "ShutterChanges")] == [1, 1, 2, 0, 2], final
    assert abs(final["shutter"][13] - .90) < 2e-6 and math.dist(final["vendor"][12:15], [-2, 0, .25]) < .08, final


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("binary", "hostfxr", "bridge", "assembly", "output"):
        parser.add_argument("--" + field, required=True, type=lambda value: Path(value).resolve())
    parser.add_argument("--windows-interop", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Verification requires Python assertions.")
    args.output.mkdir()
    with Market(args, "baseline") as market:
        market.author()
        market.start()
        samples = market.replay()
        verify(samples)
    with Market(args, "cold") as market:
        market.restore()
        assert market.snapshot() == samples[CHECKPOINT]
        restored = market.replay(samples)
    (args.output / "summary.json").write_text(json.dumps(dict(checkpoint=CHECKPOINT, restored=len(restored) + 1,
                                                             samples=samples), indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
