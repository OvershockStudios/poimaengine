#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Plan a bounded swing, contact hold and return to sampled playback."""

import argparse
import json
import math
from pathlib import Path
from typing import NamedTuple

import fit_sole_contact as sole

MAX_TICKS = 120
MAX_LANDINGS = 16


class StrideFrame(NamedTuple):
    tick: int
    origin: tuple
    basis: tuple
    center: tuple
    orientation: tuple
    pole: tuple
    fit: dict
    stance_supported: bool


def count(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"Expected an integer in [{low}, {high}]")
    return value


def smooth(value):
    return value * value * (3 - 2 * value)


def interpolate(a, b, weight):
    return sole.add(sole.scale(a, 1 - weight), sole.scale(b, weight))


def blend_rotation(a, b, weight):
    if sole.dot(a, b) < 0:
        b = sole.scale(b, -1)
    return sole.normalized(interpolate(a, b, weight))


def rotation_distance(a, b):
    aligned = b if sole.dot(a, b) >= 0 else sole.scale(b, -1)
    return 4 * math.asin(min(1., math.dist(a, aligned) / 2))


def rigid_marker(frame, name):
    bindings, *_ = sole.parse_marker(frame.fit["markers"][name])
    if any(joint != "end" for joint, _, _ in bindings):
        raise ValueError("The support roll pivot and center must follow the end joint")
    return tuple(math.fsum(offset[axis] * weight for _, offset, weight in bindings)
                 for axis in range(3))


def support_roll_rotation(orientation, right_axis, angle):
    axis = sole.normalized(right_axis)
    turn = (*sole.scale(axis, math.sin(angle / 2)), math.cos(angle / 2))
    return sole.product(turn, orientation)


def prepare_roll(frame, center, orientation, pivot, supports):
    local = sole.subtract(rigid_marker(frame, pivot), rigid_marker(frame, "center"))
    point = sole.add(center, sole.rotate(orientation, local))
    support = sole.sample_surface(point, supports)
    if support is None:
        return None, "roll_pivot_outside_sampled_support"
    forward = local if pivot == "toe" else sole.scale(local, -1)
    axis = sole.cross(support[1], sole.rotate(orientation, forward))
    if math.hypot(*axis) <= sole.EPSILON:
        return None, "roll_pivot_axis_undefined"
    return (point, sole.normalized(axis)), None


def sample_frame(frame):
    sole.fields(frame, "tick", "origin", "orientation", "pole", "fit", "stance_supported")
    tick = count(frame["tick"], 0, 2**53 - 1)
    origin, orientation = sole.vector(frame["origin"], 3), sole.rotation(frame["orientation"])
    if math.dist(sole.rotate(orientation, (0., 1., 0.)), (0., 1., 0.)) > sole.EPSILON:
        raise ValueError("The rig frame must be upright")
    fit = frame["fit"]
    sole.fields(fit, "entity", "slot", "root_parent_rotation", "joints", "sole_up", "markers")
    if not isinstance(fit["joints"], list) or len(fit["joints"]) != 3:
        raise ValueError("Expected three sampled joints per stride frame")
    end_position, end_rotation, *_ = sole.parse_joint(fit["joints"][-1])
    center = sole.parse_marker(fit["markers"]["center"])[0]
    if len(center) != 1 or center[0][0] != "end" or center[0][2] != 1:
        raise ValueError("The center marker must be rigidly attached to the end joint")
    center_in_rig = sole.add(end_position, sole.rotate(end_rotation, center[0][1]))
    current_center = sole.add(origin, sole.rotate(orientation, center_in_rig))
    current_orientation = sole.product(orientation, end_rotation)
    supported = frame["stance_supported"]
    if type(supported) is not bool:
        raise ValueError("Stance support must be a recorded Boolean")
    return StrideFrame(tick, origin, orientation, current_center, current_orientation,
                       sole.vector(frame["pole"], 3), fit, supported)


def landing_point(candidate, triangles):
    sole.fields(candidate, "x", "z", "clearance_m", "orientation", "swing_height_m")
    x, z = (sole.number(candidate[axis], -1000, 1000) for axis in ("x", "z"))
    clearance = sole.number(candidate["clearance_m"], 0., .1)
    orientation = sole.rotation(candidate["orientation"])
    height = sole.number(candidate["swing_height_m"], .005, .4)
    hit = sole.sample_surface((x, 0., z), triangles)
    return None if hit is None else ((x, hit[0] + clearance, z), orientation, height)


def fit_frame(frame, center, orientation, supports, returning_weight=None):
    tick, origin, basis, pole, fit = frame.tick, frame.origin, frame.basis, frame.pole, frame.fit
    inverse = sole.conjugate(basis)
    center_in_rig = sole.rotate(inverse, sole.subtract(center, origin))
    in_rig = sole.product(inverse, orientation)
    if returning_weight is not None:
        pole = interpolate(pole, fit["joints"][1]["position"], returning_weight)
    triangles = [[sole.rotate(inverse, sole.subtract(vertex, origin)) for vertex in triangle]
                 for triangle in supports]
    # The contact fitter also accepts standalone JSON input. Keep that one
    # representation for the sampled stride data.
    profile = dict(fit, supports=[[list(v) for v in triangle] for triangle in triangles],
                   candidates=[dict(center=list(center_in_rig), rotation=list(in_rig), pole=list(pole))])
    outcome = sole.fit(profile)
    report = outcome["examined"][0]
    if not outcome["ik"]:
        return None, report, None
    positions = {name: sole.add(origin, sole.rotate(basis, reading["point"]))
                 for name, reading in report["markers"].items()}
    return dict(tick=tick, ik=outcome["ik"], markers_world=positions, fit=report), None, positions


def plan(profile):
    required = ("frames", "supports", "landings", "swing_ticks", "hold_ticks",
                "return_ticks", "max_marker_step_m", "max_rotation_step_rad")
    has_roll = isinstance(profile, dict) and "hold_roll" in profile
    sole.fields(profile, *required, *(("hold_roll",) if has_roll else ()))
    swing = count(profile["swing_ticks"], 2, MAX_TICKS)
    hold = count(profile["hold_ticks"], 1, MAX_TICKS)
    returning = count(profile["return_ticks"], 2, MAX_TICKS)
    if has_roll:
        roll = profile["hold_roll"]
        sole.fields(roll, "ticks", "pivot", "pitch_rad")
        roll_ticks = count(roll["ticks"], 2, hold)
        pivot = roll["pivot"]
        if pivot not in ("heel", "toe"):
            raise ValueError("The hold roll pivot must be heel or toe")
        pitch = sole.number(roll["pitch_rad"], -.8, .8)
    duration = swing + hold + returning
    max_step = sole.number(profile["max_marker_step_m"], .001, .2)
    max_rotation = sole.number(profile["max_rotation_step_rad"], .001, 1.)
    if duration > MAX_TICKS or not isinstance(profile["frames"], list) or len(profile["frames"]) != duration + 1:
        raise ValueError(f"Supply a starting frame and {duration} action frames, within {MAX_TICKS} ticks")
    frames = [sample_frame(row) for row in profile["frames"]]
    first = frames[0]
    for i, frame in enumerate(frames):
        if (frame.tick != first.tick + i or
                (frame.fit["entity"], frame.fit["slot"]) != (first.fit["entity"], first.fit["slot"])):
            raise ValueError("Stride frames must be consecutive and use one rig and slot")
    supports = profile["supports"]
    if not isinstance(supports, list) or not 1 <= len(supports) <= sole.MAX_TRIANGLES:
        raise ValueError(f"Supply 1 to {sole.MAX_TRIANGLES} world support triangles")
    triangles = [sole.parse_triangle(row) for row in supports]
    landings = profile["landings"]
    if not isinstance(landings, list) or not 1 <= len(landings) <= MAX_LANDINGS:
        raise ValueError(f"Supply 1 to {MAX_LANDINGS} ordered landings")
    landings = [landing_point(candidate, triangles) for candidate in landings]
    start, start_rotation = first.center, first.orientation
    start_command, failure, start_positions = fit_frame(first, start, start_rotation, supports, 1.)
    if failure:
        return dict(status="no_solution", commands=[], rejected=[
            dict(tick=first.tick, phase="start", fit=failure)])
    rejected = []
    for index, landing in enumerate(landings):
        if landing is None:
            rejected.append(dict(landing=index, status="outside_sampled_support"))
            continue
        target, target_rotation, height = landing
        roll_state = None
        if has_roll:
            roll_state, failure = prepare_roll(frames[swing], target, target_rotation, pivot, triangles)
            if failure:
                rejected.append(dict(landing=index, status=failure))
                continue
        commands = []
        departure, departure_rotation = target, target_rotation
        last_positions, last_rotation = start_positions, start_rotation
        last_joints = start_command["fit"]["joints"]
        for i, frame in enumerate(frames[1:], 1):
            weight = None
            if i <= swing:
                phase = "swing" if i < swing else "land"
                time = i / swing
                progress = smooth(time)
                center = interpolate(start, target, progress)
                center = sole.add(center, (0., height * math.sin(math.pi * time)**2, 0.))
                orientation = blend_rotation(start_rotation, target_rotation, progress)
            elif i <= swing + hold:
                phase = "hold"
                center, orientation = target, target_rotation
                if roll_state and i > swing + hold - roll_ticks:
                    phase = "roll"
                    point, axis = roll_state
                    progress = smooth((i - swing - hold + roll_ticks) / roll_ticks)
                    orientation = support_roll_rotation(target_rotation, axis, pitch * progress)
                    local = sole.subtract(rigid_marker(frame, pivot), rigid_marker(frame, "center"))
                    center = sole.subtract(point, sole.rotate(orientation, local))
                    departure, departure_rotation = center, orientation
            else:
                phase = "return"
                weight = smooth((i - swing - hold) / returning)
                center = interpolate(departure, frame.center, weight)
                orientation = blend_rotation(departure_rotation, frame.orientation, weight)
            if phase not in ("hold", "roll") and not frame.stance_supported:
                rejected.append(dict(landing=index, tick=frame.tick, phase=phase, status="stance_unavailable"))
                break
            command, failure, positions = fit_frame(frame, center, orientation, supports, weight)
            if failure:
                rejected.append(dict(landing=index, tick=frame.tick, phase=phase, fit=failure))
                break
            distance = max(math.dist(position, last_positions[name]) for name, position in positions.items())
            joints = command["fit"]["joints"]
            angle = max(rotation_distance(last_rotation, orientation), *(
                rotation_distance(a["local_rotation"], b["local_rotation"])
                for a, b in zip(last_joints, joints, strict=True)))
            if distance > max_step or angle > max_rotation:
                rejected.append(dict(landing=index, tick=frame.tick, phase=phase,
                    status="motion_limit", marker_step_m=distance, rotation_step_rad=angle))
                break
            command.update(phase=phase, marker_step_m=distance, rotation_step_rad=angle)
            if i == duration:
                # The requested end frame and pole now match the sampled free
                # pose. Disabling the slot returns it to the source owner.
                command["ik"].update(enabled=False, weight=0)
                command["ik"].pop("end_orientation")
            commands.append(command)
            last_positions, last_rotation, last_joints = positions, orientation, joints
        else:
            return dict(status="fit", landing=index, commands=commands, rejected=rejected)
    return dict(status="no_solution", commands=[], rejected=rejected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    args = parser.parse_args()
    try:
        outcome = plan(json.loads(args.profile.read_text(encoding="utf-8")))
        print(json.dumps(dict(format="poima.sole-stride-plan.v1", **outcome), indent=2, allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
