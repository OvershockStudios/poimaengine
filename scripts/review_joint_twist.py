#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Review inter-observation joint twist in guarded native pose traces."""

import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import re

from review_grip_motion import guarded_results

METHOD = "runtime.pose.joints"
EPSILON_DEGREES = 1e-5


def quaternion(values):
    if (not isinstance(values, list) or len(values) != 4 or
            any(type(x) not in (int, float) or not math.isfinite(x) for x in values)):
        raise ValueError("Joint rotation must contain four finite components.")
    length = math.hypot(*values)
    if abs(length - 1) > 1e-5:
        raise ValueError("Joint rotation must be normalized.")
    return tuple(x / length for x in values)


def orientation_step(first, second):
    dot = math.fsum(a * b for a, b in zip(first, second))
    aligned = tuple(-x for x in second) if dot < 0 else second
    angle = math.degrees(4 * math.asin(min(1., math.dist(first, aligned) / 2)))
    return angle, dot < 0


def wrapped_degrees(value):
    return (value + 180) % 360 - 180


def parse_joint(row):
    status = row["status"]
    twist = row["twist_radians"]
    orientation = quaternion(row["local_rotation"])
    reference = quaternion(row["reference_rotation"])
    frame = quaternion(row["limit_frame"])
    if status == "indeterminate":
        if twist is not None:
            raise ValueError("An indeterminate joint chart must have null twist.")
        return orientation, reference, frame, None
    if (status not in ("within_limits", "outside_limits") or
            type(twist) not in (float, int) or not math.isfinite(twist) or
            abs(twist) > math.pi + 1e-7):
        raise ValueError("Joint chart must report a valid signed twist.")
    relative = quaternion(row["relative_rotation"])
    chart = math.degrees(2 * math.atan2(relative[0], relative[3]))
    degrees = math.degrees(twist)
    if abs(wrapped_degrees(chart - degrees)) > EPSILON_DEGREES:
        raise ValueError("Signed twist differs from the measured relative rotation.")
    return orientation, reference, frame, degrees


def collect(args):
    wanted = set(args.node)
    samples = {node: {} for node in args.node}
    previous_tick = None
    for line, request, result in guarded_results(args, {METHOD}):
        params = request["params"]
        if params.get("rig") != args.rig:
            continue
        if result.get("rig") != args.rig or result.get("format") != "poima.runtime-joint-pose.v1":
            raise ValueError("Joint pose response differs from the requested rig or format.")
        expected = [row["node"] for row in params["joints"]]
        returned = [row["node"] for row in result["joints"]]
        if any(type(node) is not int for node in expected + returned) or expected != returned:
            raise ValueError("Joint pose response differs from the requested nodes.")
        tick = params["tick"]
        if previous_tick is not None and tick < previous_tick:
            raise ValueError(f"Joint observation tick decreased on line {line}. Select one chronological take.")
        previous_tick = tick
        key = (tick, params["structure_revision"], result["authored_revision"])
        for row in result["joints"]:
            if row["node"] in wanted:
                saved = (key, row)
                if samples[row["node"]].setdefault(key[0], saved) != saved:
                    raise ValueError(f"Conflicting joint observations at tick {key[0]}.")
    return samples


def twist_aliases(delta, tick_gap, bound):
    if bound is None:
        return dict(status="unbounded", turn_offsets=None, net_twist_degrees=None)
    # The endpoint span and admissible turn range can be large. Keep the
    # integer boundaries exact after the bound's JSON/CLI number is read.
    allowed = Fraction(bound) * tick_gap + Fraction(EPSILON_DEGREES)
    measured = Fraction(delta)
    first = math.ceil((-allowed - measured) / 360)
    last = math.floor((allowed - measured) / 360)
    if first > last:
        return dict(status="incompatible_bound", turn_offsets=None, net_twist_degrees=None)
    if first < last:
        return dict(status="ambiguous_aliases", turn_offsets=[first, last], net_twist_degrees=None)
    return dict(status="unique_net_twist", turn_offsets=[first, last],
                net_twist_degrees=delta + 360 * first)


def review_joint(args, observations):
    if args.first not in observations or args.last not in observations:
        raise ValueError("Select a joint observation at both endpoints.")
    steps = []
    parsed = None
    for tick, ((_, structure, revision), row) in observations.items():
        rotation, reference, frame, twist = parse_joint(row)
        identity = (row["entity"], row["parent"], revision)
        if parsed is not None:
            before, prior_identity, old_q, old_reference, old_frame, old_twist = parsed
            same_frame = (orientation_step(old_reference, reference)[0] <= EPSILON_DEGREES and
                          orientation_step(old_frame, frame)[0] <= EPSILON_DEGREES)
            if identity != prior_identity or not same_frame:
                raise ValueError(f"Joint identity or twist reference changed at tick {tick}.")
            gap = tick - before
            angle, rehemisphere = orientation_step(old_q, rotation)
            step = dict(first_tick=before, last_tick=tick, tick_gap=gap, missing_ticks=gap - 1,
                        last_structure_revision=structure, orientation_step_degrees=angle,
                        local_quaternion_hemisphere_changed=rehemisphere,
                        sign_change_without_orientation_step=rehemisphere and angle <= EPSILON_DEGREES,
                        large_orientation_step=angle >= args.large_step_degrees)
            if twist is None or old_twist is None:
                step.update(raw_chart_step_degrees=None, shortest_chart_step_degrees=None,
                            chart_wrapped=None, half_turn_tie=None, large_chart_step=None,
                            sampling=dict(status="indeterminate_chart", turn_offsets=None, net_twist_degrees=None))
            else:
                raw = twist - old_twist
                shortest = wrapped_degrees(raw)
                step.update(raw_chart_step_degrees=raw, shortest_chart_step_degrees=shortest,
                            chart_wrapped=abs(raw - shortest) > EPSILON_DEGREES,
                            half_turn_tie=abs(abs(shortest) - 180) <= EPSILON_DEGREES,
                            large_chart_step=abs(shortest) >= args.large_step_degrees,
                            sampling=twist_aliases(shortest, gap, args.max_twist_degrees_per_tick))
            steps.append(step)
        parsed = tick, identity, rotation, reference, frame, twist
    return dict(entity=identity[0], parent=identity[1], authored_revision=identity[2],
                observed_tick_count=len(observations), steps=steps)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("requests", type=Path)
    parser.add_argument("responses", type=Path)
    parser.add_argument("--session", required=True)
    parser.add_argument("--rig", required=True)
    parser.add_argument("--node", type=int, action="append", required=True)
    parser.add_argument("--first", type=int, required=True)
    parser.add_argument("--last", type=int, required=True)
    parser.add_argument("--large-step-degrees", type=float, default=90)
    parser.add_argument("--max-twist-degrees-per-tick", type=float,
                        help="Independent upper bound on absolute unwrapped chart travel per tick for each selected joint.")
    args = parser.parse_args()
    if any(re.fullmatch("[0-9a-f]{32}", key) is None for key in (args.session, args.rig)):
        parser.error("Rig and session IDs must be 32 lowercase hexadecimal characters.")
    if args.first < 0 or not args.first < args.last <= 9007199254740991:
        parser.error("Supply an ordered pair of nonnegative endpoint ticks.")
    if len(set(args.node)) != len(args.node) or any(not 0 <= node <= 9999 for node in args.node):
        parser.error("Select distinct cooked node indices from 0 through 9999.")
    if not 0 < args.large_step_degrees <= 180:
        parser.error("The large-step threshold must be within (0, 180] degrees.")
    bound = args.max_twist_degrees_per_tick
    if bound is not None and (not math.isfinite(bound) or bound < 0):
        parser.error("The travel bound must be finite and nonnegative.")
    try:
        joints = [dict(node=node, **review_joint(args, rows)) for node, rows in collect(args).items()]
        result = dict(format="poima.joint-twist-review.v1", session_id=args.session, rig=args.rig,
                      first_tick=args.first, last_tick=args.last, large_step_degrees=args.large_step_degrees,
                      max_twist_degrees_per_tick=args.max_twist_degrees_per_tick, joints=joints)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (AttributeError, KeyError, TypeError, ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
