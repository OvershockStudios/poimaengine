#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise the authored-spawn example with actual headless collider queries."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/spawn-affordance/check.py"
sys.path.insert(0, str(ROOT / "tools/python"))
from poima_client import WorldClient

ACTOR, CAMERA, TARGET, BLOCKER = (f"{i:032x}" for i in range(1, 5))
ENTRY = dict(world="world.json", controller=ACTOR, camera=CAMERA)
USE_MISS = "forward_use_ray_did_not_hit_target"
CASES = {
    "clear": ([0, 1.5, -1.5], None, [], TARGET, TARGET),
    "rotated-parent": ([-1.5, 1.5, 0], None, [], TARGET, TARGET),
    "behind": ([0, 1.5, 1.5], None, ["behind_camera", USE_MISS], TARGET, None),
    "blocked": ([0, 1.5, -1.5], [0, 1.5, -.75], ["occluded", USE_MISS], BLOCKER, BLOCKER),
    "out-of-range": ([0, 1.5, -4], None, ["out_of_use_range", USE_MISS], TARGET, None),
    "needs-aim": ([.6, 1.5, -1.5], None, [USE_MISS], TARGET, None),
}


def arrange(client, target, blocker, rotated):
    operations = []

    def component(entity, kind, **value):
        operations.append(dict(op="component.set", id=entity, type=kind, value=value))

    def place(entity, name, position, parent=None, rotation=(0, 0, 0, 1)):
        operations.append(dict(op="entity.create", id=entity, name=name, parent=parent))
        component(entity, "Transform", position=position, rotation=list(rotation), scale=[1, 1, 1])

    def box(entity, name, position):
        place(entity, name, position)
        component(entity, "BoxCollider", half_extents=[.2, .2, .2], motion="static",
                  mass=1, friction=.5, restitution=0)

    yaw = math.sqrt(.5)
    rotation = (0, yaw, 0, yaw) if rotated else (0, 0, 0, 1)
    place(ACTOR, "Actor", [0, 0, 0], rotation=rotation)
    component(ACTOR, "CharacterController", radius=.3, height=1.8, speed=3, jump_speed=5, camera=CAMERA)
    place(CAMERA, "Spawn camera", [0, 1.5, 0], ACTOR)
    component(CAMERA, "Camera", vertical_fov=65, near=.1, far=30)
    box(TARGET, "Affordance", target)
    if blocker is not None:
        box(BLOCKER, "Collision-only blocker", blocker)
    result = client.call("world.transact", dict(request_id=uuid.uuid4().hex, base_revision=0, ops=operations))
    assert result["committed"] and result["revision"] == 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if sys.flags.optimize:
        parser.error("Run without Python optimization.")
    output = args.output.resolve()
    output.mkdir()
    binary = args.binary.resolve()
    observations = {}
    for name, (target, blocker, reasons, point_hit, forward_hit) in CASES.items():
        fixture = output / name
        fixture.mkdir()
        world = fixture / ENTRY["world"]
        with WorldClient.open(binary, world, trace_directory=fixture / "author") as owner:
            arrange(owner, target, blocker, name == "rotated-parent")
        assert owner.transport.returncode == 0
        before = world.read_bytes()
        project = fixture / "project.poimaproject"
        project.write_text(json.dumps(dict(format="poima.project", version=1, name="Spawn affordance fixture",
            project_id=uuid.uuid4().hex, entry=ENTRY, audio=False)), encoding="utf-8")
        process = subprocess.run([sys.executable, EXAMPLE, binary, "--project", project,
            "--target", TARGET, "--aspect", "1.7777777777777777", "--reach", "2.5"],
            capture_output=True, timeout=30)
        (fixture / "check.stdout.json").write_bytes(process.stdout)
        (fixture / "check.stderr").write_bytes(process.stderr)
        assert process.returncode == bool(reasons), (name, process.returncode, process.stderr)
        result = json.loads(process.stdout)
        hit = lambda key: (result[key] or {}).get("entity")
        assert result["reasons"] == reasons and result["passed"] == (not reasons), result
        assert result["tick"] == 0 and result["revision"] == 1, result
        assert hit("point_ray_first_hit") == point_hit and hit("forward_use_first_hit") == forward_hit, result
        if name == "blocked":
            assert math.isclose(result["point_ray_first_hit"]["distance"], .55, abs_tol=1e-6), result
        if name == "out-of-range":
            assert math.isclose(result["point_ray_first_hit"]["distance"], 3.8, abs_tol=1e-6), result
        assert before == world.read_bytes(), name
        observations[name] = result
    print(json.dumps(observations, indent=2))


if __name__ == "__main__":
    main()
