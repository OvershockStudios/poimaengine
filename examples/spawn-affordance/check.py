#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check a point on a collidable affordance at the unadvanced player spawn."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/python"))
from poima_client import WorldClient


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def check(client, entry, revision, target, local_point, aspect, reach):
    """Run in a dedicated authored-world owner pinned to the inspected revision."""
    camera = entry["camera"]
    controller = entry["controller"]
    lens = client.call("entity.get", dict(id=camera, component="Camera", revision=revision))["value"]
    session = uuid.uuid4().hex
    client.call("runtime.start", dict(session_id=session, revision=revision))
    guard = dict(session_id=session, tick=0)
    pose = client.call("runtime.camera_pose", dict(guard, entity=camera))["state"]
    camera_world = pose["base_world_matrix"]
    target_world = client.call("runtime.entity", dict(guard, id=target))["world_matrix"]

    # The columns are camera right, up and back. The spawn view looks along local -Z.
    origin = camera_world[12:15]
    right, up, back = [camera_world[i:i + 3] for i in (0, 4, 8)]
    axes = (right, up, back)
    if any(not math.isclose(dot(axis, other), i == j, abs_tol=1e-6)
           for i, axis in enumerate(axes) for j, other in enumerate(axes)):
        raise ValueError("This example requires a rigid camera transform.")
    forward = [-axis for axis in back]
    point = [target_world[12 + row] + dot(target_world[row:12:4], local_point) for row in range(3)]
    toward = [b - a for a, b in zip(origin, point)]
    distance = math.hypot(*toward)
    if not 0.001 <= distance <= 10_000:
        raise ValueError("The target point must be 0.001 to 10,000 metres from the camera.")

    x, y, depth = (dot(toward, axis) for axis in (right, up, forward))
    spread = depth * math.tan(math.radians(lens["vertical_fov"]) / 2)
    in_frame = lens["near"] <= depth <= lens["far"] and abs(x) <= spread * aspect and abs(y) <= spread
    # Probe to a point inside the target collider, then test the actual straight-ahead Use segment.
    def first_hit(direction, length):
        return client.call("runtime.raycast", dict(guard, origin=origin, direction=direction,
                           distance=length, ignore=[controller]))["hit"]

    toward_hit = first_hit([axis / distance for axis in toward], distance)
    aimed_hit = first_hit(forward, reach)
    clear = toward_hit is not None and toward_hit["entity"] == target
    aimed = aimed_hit is not None and aimed_hit["entity"] == target
    reasons = []
    if not in_frame:
        reasons.append("behind_camera" if depth <= 0 else "outside_camera_frustum")
    if not clear:
        reasons.append("occluded" if toward_hit else "probe_did_not_hit_target")
    if clear and toward_hit["distance"] > reach and not aimed:
        reasons.append("out_of_use_range")
    if not aimed:
        reasons.append("forward_use_ray_did_not_hit_target")
    return dict(
        passed=not reasons, reasons=reasons, revision=revision, session_id=session, tick=0,
        camera=camera, controller=controller, target=target, aspect=aspect, use_range=reach,
        lens=lens, camera_origin=origin, camera_forward=forward, target_point=point,
        target_point_camera_coordinates=[x, y, depth], point_inside_frustum=in_frame,
        point_ray_first_hit=toward_hit, forward_use_first_hit=aimed_hit,
        point_ray_hits_target=clear, forward_use_ray_hits_target=aimed,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--target", required=True, help="Entity ID of the target collider.")
    parser.add_argument("--point", type=float, nargs=3, default=(0, 0, 0),
                        help="Sample point in the target entity's local space, inside its collider.")
    parser.add_argument("--aspect", type=float, required=True, help="Viewport width divided by height.")
    parser.add_argument("--reach", type=float, required=True, help="Camera-centred Use range in metres.")
    args = parser.parse_args()
    if not math.isfinite(args.aspect) or args.aspect <= 0:
        parser.error("--aspect must be finite and positive")
    if not 0.001 <= args.reach <= 10_000 or not all(map(math.isfinite, args.point)):
        parser.error("Supply a Use range from 0.001 to 10,000 and a finite local point.")

    binary, project = args.binary.resolve(), args.project.resolve()
    inspected = subprocess.run([binary, "project", "inspect", project], capture_output=True, timeout=30)
    if inspected.returncode:
        raise SystemExit(inspected.stdout.decode("utf-8") or inspected.stderr.decode("utf-8"))
    project_info = json.loads(inspected.stdout)["result"]
    with WorldClient.open(binary, project=project) as client:
        result = check(client, project_info["entry"], project_info["revision"],
                       args.target, args.point, args.aspect, args.reach)
    if client.transport.returncode != 0:
        raise RuntimeError("The native world owner did not exit cleanly.")
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
