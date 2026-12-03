#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Select a bounded sole placement for an existing manual two-bone IK slot."""

import argparse
import json
import math
from pathlib import Path
import re

EPSILON = 1e-8
MAX_CANDIDATES = 256
MAX_TRIANGLES = 64


def fields(row, *keys):
    if not isinstance(row, dict) or row.keys() != set(keys):
        raise ValueError(f"Expected fields {', '.join(keys)}")


def number(value, low, high):
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(f"Expected a finite number in [{low}, {high}]")
    return value


def vector(values, length):
    if not isinstance(values, list) or len(values) != length:
        raise ValueError(f"Expected a vector with {length} components")
    return tuple(number(value, -1000, 1000) for value in values)


def add(a, b):
    return tuple(x + y for x, y in zip(a, b, strict=True))


def subtract(a, b):
    return tuple(x - y for x, y in zip(a, b, strict=True))


def scale(a, factor):
    return tuple(x * factor for x in a)


def dot(a, b):
    return math.fsum(x * y for x, y in zip(a, b, strict=True))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def normalized(values):
    magnitude = math.hypot(*values)
    if magnitude <= EPSILON:
        raise ValueError("A direction is degenerate")
    return scale(values, 1 / magnitude)


def rotation(values):
    q = vector(values, 4)
    if abs(math.hypot(*q) - 1) > 1e-6:
        raise ValueError("Expected a unit XYZW rotation")
    return normalized(q)


def conjugate(q):
    return (*scale(q[:3], -1), q[3])


def product(a, b):
    v = add(add(scale(a[:3], b[3]), scale(b[:3], a[3])), cross(a[:3], b[:3]))
    return (*v, a[3] * b[3] - dot(a[:3], b[:3]))


def rotate(q, p):
    cross_term = scale(cross(q[:3], p), 2)
    return add(p, add(scale(cross_term, q[3]), cross(q[:3], cross_term)))


def swing(source, target, plane):
    a, b = normalized(source), normalized(target)
    axis = cross(a, b)
    if math.hypot(*axis) <= EPSILON:
        return (0., 0., 0., 1.) if dot(a, b) >= 0 else (*plane, 0.)
    return normalized((*axis, 1 + max(-1., min(1., dot(a, b)))))


def parse_joint(row):
    fields(row, "position", "rotation", "reference_rotation", "limit_frame", "limits")
    limits = row["limits"]
    fields(limits, "twist_min", "twist_max", "swing_y", "swing_z")
    lower = number(limits["twist_min"], -3., 0.)
    upper = number(limits["twist_max"], 0., 3.)
    if upper - lower < .01 or max(-lower, upper) < .01:
        raise ValueError("Twist limits must admit a span of at least 0.01 radians")
    return (vector(row["position"], 3), rotation(row["rotation"]),
            rotation(row["reference_rotation"]), rotation(row["limit_frame"]),
            lower, upper, number(limits["swing_y"], .01, 3.),
            number(limits["swing_z"], .01, 3.))


def joint_result(joint, absolute, parent):
    _, _, reference, frame, lower, upper, swing_y, swing_z = joint
    local = normalized(product(conjugate(parent), absolute))
    relative = normalized(product(conjugate(frame), product(conjugate(reference), product(local, frame))))
    x, y, z, w = relative
    chart = math.hypot(x, w)
    if chart <= EPSILON:
        return dict(status="indeterminate", twist_radians=None, swing_ratio=None, local_rotation=local)
    twist = (2 * math.atan2(x, w) + math.pi) % math.tau - math.pi
    ratio = math.hypot((w * y - x * z) / (chart * math.sin(swing_y / 2)),
                       (w * z + x * y) / (chart * math.sin(swing_z / 2)))
    inside = lower - EPSILON <= twist <= upper + EPSILON and ratio <= 1 + EPSILON
    return dict(status="within_limits" if inside else "outside_limits",
                twist_radians=twist, swing_ratio=ratio, local_rotation=local)


def solve_chain(joints, goal, pole):
    root, knee, ankle = (joint[0] for joint in joints)
    upper, lower = subtract(knee, root), subtract(ankle, knee)
    a, b = math.hypot(*upper), math.hypot(*lower)
    target = subtract(goal, root)
    reach = math.hypot(*target)
    if not abs(a - b) + EPSILON < reach < a + b - EPSILON:
        return None, dict(status="outside_reach", distance_m=reach, range_m=[abs(a - b), a + b])
    aim = normalized(target)
    pole_offset = subtract(pole, root)
    bend = subtract(pole_offset, scale(aim, dot(aim, pole_offset)))
    if math.hypot(*bend) <= EPSILON:
        return None, dict(status="degenerate_pole")
    bend = normalized(bend)
    plane = normalized(cross(aim, bend))
    along = .5 * (reach + (a - b) * (a + b) / reach)
    projected_upper = add(scale(aim, along), scale(bend, math.sqrt((a - along) * (a + along))))
    projected_lower = subtract(target, projected_upper)
    upper_swing = swing(upper, projected_upper, plane)
    lower_swing = swing(rotate(upper_swing, lower), projected_lower, plane)
    return (add(root, projected_upper), product(upper_swing, joints[0][1]),
            product(lower_swing, product(upper_swing, joints[1][1]))), None


def sample_surface(point, surfaces):
    witness = None
    for index, (a, b, c, normal) in enumerate(surfaces):
        ground_y = a[1] - (normal[0] * (point[0] - a[0]) +
                           normal[2] * (point[2] - a[2])) / normal[1]
        projected = (point[0], ground_y, point[2])
        inside = all(dot(cross(subtract(end, start), subtract(projected, start)), normal) >= -EPSILON
                     for start, end in ((a, b), (b, c), (c, a)))
        if inside and (witness is None or ground_y > witness[0]):
            witness = (ground_y, normal, index)
    return witness


def parse_marker(row):
    fields(row, "bindings", "clearance_m", "max_normal_angle_rad")
    if not isinstance(row["bindings"], list) or not 1 <= len(row["bindings"]) <= 4:
        raise ValueError("Each marker needs 1 to 4 skin contributions")
    bindings = []
    for binding in row["bindings"]:
        fields(binding, "joint", "offset", "weight")
        joint = binding["joint"]
        if not isinstance(joint, str) or joint not in ("root", "middle", "end"):
            raise ValueError("Marker bindings must name root, middle or end")
        bindings.append((joint, vector(binding["offset"], 3), number(binding["weight"], EPSILON, 1.)))
    if abs(math.fsum(weight for _, _, weight in bindings) - 1.) > EPSILON:
        raise ValueError("Marker weights must sum to one")
    clearance = vector(row["clearance_m"], 2)
    if not -.01 <= clearance[0] <= clearance[1] <= 2.:
        raise ValueError("Clearance intervals must be ordered within [-.01, 2] m")
    angle = row["max_normal_angle_rad"]
    return bindings, clearance, None if angle is None else number(angle, 0., math.pi / 2)


def parse_triangle(vertices):
    if not isinstance(vertices, list) or len(vertices) != 3:
        raise ValueError("Each support triangle requires three vertices")
    a, b, c = (vector(vertex, 3) for vertex in vertices)
    normal = normalized(cross(subtract(b, a), subtract(c, a)))
    if normal[1] <= 0.1:
        raise ValueError("Each support normal must have an upward component greater than 0.1")
    return a, b, c, normal


def parse_candidate(candidate):
    fields(candidate, "center", "rotation", "pole")
    return vector(candidate["center"], 3), rotation(candidate["rotation"]), vector(candidate["pole"], 3)


def inspect_candidate(candidate, joints, parent, markers, surfaces, sole_up):
    center, orientation, pole = candidate
    ankle = subtract(center, rotate(orientation, markers["center"][0][0][1]))
    angles, failure = solve_chain(joints, ankle, pole)
    if failure:
        return failure, None
    knee, upper, middle = angles
    readings = [joint_result(joint, absolute, basis) for joint, absolute, basis in
                zip(joints, (upper, middle, orientation), (parent, upper, middle), strict=True)]
    up = rotate(orientation, sole_up)
    contact = {}
    frames = dict(root=(joints[0][0], upper), middle=(knee, middle), end=(ankle, orientation))
    for name, (bindings, clearance, max_normal_angle) in markers.items():
        point = (0., 0., 0.)
        for joint, offset, weight in bindings:
            origin, basis = frames[joint]
            point = add(point, scale(add(origin, rotate(basis, offset)), weight))
        hit = sample_surface(point, surfaces)
        if hit is None:
            contact[name] = dict(status="outside_sampled_support", point=point)
            continue
        height, normal, triangle = hit
        gap = point[1] - height
        angle = math.atan2(math.hypot(*cross(up, normal)), dot(up, normal))
        ok = clearance[0] - EPSILON <= gap <= clearance[1] + EPSILON
        facing = max_normal_angle is None or angle <= max_normal_angle + EPSILON
        contact[name] = dict(status="valid" if ok and facing else "outside_contact_limits",
                             point=point, triangle=triangle, ground_y=height, clearance_m=gap, normal_angle_rad=angle)
    finite_angles = all(result["status"] == "within_limits" for result in readings)
    valid_contact = all(result["status"] == "valid" for result in contact.values())
    report = dict(status="fit" if finite_angles and valid_contact else "constraints_failed",
                  joints=readings, markers=contact)
    if report["status"] != "fit":
        return report, None
    return report, dict(space="rig", target=ankle, pole=pole, enabled=True, weight=1,
                        end_orientation=dict(rotation=orientation, weight=1))


def fit(profile):
    fields(profile, "entity", "slot", "root_parent_rotation", "joints", "sole_up",
           "markers", "supports", "candidates")
    entity, slot = profile["entity"], profile["slot"]
    if not isinstance(entity, str) or re.fullmatch("[0-9a-f]{32}", entity) is None or int(entity, 16) == 0:
        raise ValueError("Expected a nonzero 32-digit lowercase entity ID")
    if type(slot) is not int or not 1 <= slot <= 8:
        raise ValueError("Expected a manual IK slot from 1 through 8")
    parent = rotation(profile["root_parent_rotation"])
    if not isinstance(profile["joints"], list) or len(profile["joints"]) != 3:
        raise ValueError("Expected proximal, middle and end joints in order")
    joints = [parse_joint(row) for row in profile["joints"]]
    if any(math.dist(a[0], b[0]) <= EPSILON for a, b in zip(joints, joints[1:])):
        raise ValueError("The two leg links must have nonzero length")
    sole_up = vector(profile["sole_up"], 3)
    if abs(math.hypot(*sole_up) - 1) > 1e-6:
        raise ValueError("Expected a unit sole normal")
    fields(profile["markers"], "heel", "center", "toe")
    markers = {name: parse_marker(row) for name, row in profile["markers"].items()}
    center = markers["center"][0]
    if len(center) != 1 or center[0][0] != "end" or center[0][2] != 1:
        raise ValueError("The center marker must be rigidly attached to the end joint")
    supports, candidates = profile["supports"], profile["candidates"]
    if not isinstance(supports, list) or not 1 <= len(supports) <= MAX_TRIANGLES:
        raise ValueError(f"Supply 1 to {MAX_TRIANGLES} measured support triangles")
    if not isinstance(candidates, list) or not 1 <= len(candidates) <= MAX_CANDIDATES:
        raise ValueError(f"Supply 1 to {MAX_CANDIDATES} ordered candidates")
    surfaces = [parse_triangle(triangle) for triangle in supports]
    examined = []
    parsed_candidates = [parse_candidate(row) for row in candidates]
    for index, candidate in enumerate(parsed_candidates):
        report, goal = inspect_candidate(candidate, joints, parent, markers, surfaces, sole_up)
        examined.append(dict(candidate=index, **report))
        if goal is not None:
            return dict(status="fit", ik=dict(entity=entity, slot=slot, **goal), examined=examined)
    return dict(status="no_solution", ik=None, examined=examined)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    args = parser.parse_args()
    try:
        result = fit(json.loads(args.profile.read_text(encoding="utf-8")))
        print(json.dumps(dict(format="poima.sole-contact-fit.v1", **result), indent=2, allow_nan=False))
    except (OSError, ValueError, TypeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
