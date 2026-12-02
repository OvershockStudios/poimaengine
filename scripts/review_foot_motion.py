#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure committed sole motion relative to physical support in native RPC logs."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import sys

from review_grip_motion import frame, paired_messages


def delta(a, b):
    return [x - y for x, y in zip(a, b, strict=True)]


def dot(a, b):
    return math.fsum(x * y for x, y in zip(a, b, strict=True))


def vector(values):
    if len(values) != 3 or any(type(x) not in (int, float) or not math.isfinite(x) for x in values):
        raise ValueError("Foot observations require finite three-component vectors.")
    return values


def measure(offset, normal):
    vertical = dot(offset, normal)
    tangent = [x - vertical * y for x, y in zip(offset, normal, strict=True)]
    return dict(tangent_mm=1000 * math.hypot(*tangent), normal_mm=1000 * vertical,
                support_up_mm=1000 * offset[1])


def to_support(world, support):
    origin, axes = support
    return [dot(axis, delta(world, origin)) for axis in axes]


def read_take(args):
    samples, drives, fades = {}, [], []
    pending_actor = active = None
    frozen = None
    for line, request, response in paired_messages(args):
        method, params = request.get("method"), request.get("params", {})
        result = response.get("result")
        in_window = args.first in samples and set(samples.get(args.last, {}).get("feet", {})) != set(args.slots)
        if in_window and method not in ("runtime.step", "runtime.entity", "runtime.observe", "runtime.ik"):
            raise ValueError(f"Unexpected command within the observation window at line {line}.")
        if method == "runtime.step" and params.get("session_id") == args.session and result:
            end = result["current_tick"]
            if args.first < end <= args.last:
                drive = {k: v for k, v in params.items() if k not in ("session_id", "request_id")}
                for key in ("animations", "animation_phase_matches"):
                    for row in drive.get(key, []):
                        if row["entity"] == args.rig and "layer" not in row and "blend_ticks" in row:
                            fades.append(dict(tick=end, ticks=row["blend_ticks"]))
                    if key in drive:
                        drive[key] = [
                            {k: v for k, v in row.items() if k != "blend_ticks"} if
                            row["entity"] == args.rig and "layer" not in row else row for row in drive[key]
                        ]
                if (params.get("expected_tick") != end - 1 or params.get("ticks") != 1 or
                        params.get("expected_structure_revision") != frozen[0] or
                        result["previous_tick"] != end - 1 or result["current_session_id"] != args.session or
                        result["replayed"] or result["runtime_replaced"]):
                    raise ValueError(f"Expected one committed step at line {line}.")
                drives.append(drive)
        tick = params.get("tick")
        if params.get("session_id") != args.session or type(tick) is not int or not args.first <= tick <= args.last:
            active = pending_actor = None
            continue
        if method not in ("runtime.entity", "runtime.observe", "runtime.ik"):
            active = pending_actor = None
            continue
        if not result or result.get("tick") != tick or result.get("session_id") != args.session:
            raise ValueError(f"Missing or mismatched observation at line {line}.")
        if method == "runtime.entity":
            active = None
            if params["id"] == args.actor:
                if (result["id"] != args.actor or type(params.get("structure_revision")) is not int or
                        result.get("structure_revision") != params["structure_revision"]):
                    raise ValueError(f"Mismatched actor observation at line {line}.")
                pending_actor = tick, result["structure_revision"], frame(result["world_matrix"])[0]
        elif method == "runtime.observe":
            revision = params.get("structure_revision")
            if type(revision) is not int or result.get("structure_revision") != revision:
                raise ValueError(f"Mismatched support observation at line {line}.")
            key = revision, result["authored_revision"], result["current_authored_revision"]
            if result["source_stale"] or key[1] != key[2] or (frozen is not None and frozen != key):
                raise ValueError(f"Authored or structural state changed at line {line}.")
            frozen = key
            if tick in samples or pending_actor is None or pending_actor[:2] != (tick, revision):
                raise ValueError(f"Expected one actor and support observation per tick at line {line}.")
            supports = {r["id"]: r["state"]["world_matrix"] for r in result["entities"]
                        if "world_matrix" in r["state"]}
            if not set(args.support).issubset(supports.keys() & set(params["ids"])):
                raise ValueError(f"Missing tracked support at line {line}.")
            active = dict(tick=tick, position=pending_actor[2],
                          supports={key: frame(supports[key]) for key in args.support}, feet={})
            samples[tick] = active
            pending_actor = None
        elif params.get("entity") == args.rig and params.get("slot") in args.slots:
            state = result["state"]
            slot = params["slot"]
            if (active is None or active["tick"] != tick or slot in active["feet"] or
                    result["source"] != "runtime" or not state or
                    (state["entity"], state["slot"]) != (args.rig, slot) or
                    params.get("include_grounding") is not True or params.get("include_planting") is not True):
                raise ValueError(f"Expected one cached foot read after the support observation at line {line}.")
            ground, plant = state["grounding"], state["planting"]
            if not plant or ground["decision_tick"] != tick:
                raise ValueError(f"Missing committed plant decision at line {line}.")
            weight = ground["weight"]
            if type(weight) not in (int, float) or not 0 <= weight <= 1:
                raise ValueError(f"Invalid grounding weight at line {line}.")
            active["feet"][slot] = weight, plant, vector(ground["actual_sole"])
    ticks = range(args.first, args.last + 1)
    if any(t not in samples or set(samples[t]["feet"]) != set(args.slots) for t in ticks):
        raise ValueError("Missing actor, support or foot observations in the selected interval.")
    if [x["expected_tick"] for x in drives] != list(range(args.first, args.last)):
        raise ValueError("Select a consecutive interval with one native step per tick.")
    digest = hashlib.sha256(json.dumps(drives, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return [samples[t] for t in ticks], digest, fades


def anchor_id(anchor):
    return (anchor["support"], anchor["acquired_tick"]) if anchor else None


def report(args, samples, digest, fades):
    rows = []
    previous = None
    for sample in samples:
        root_step = (math.dist(previous["position"], sample["position"]) * 1000 if previous else None)
        for slot, (weight, plant, sole) in sample["feet"].items():
            anchor = plant["anchor"]
            if previous:
                _, last_plant, last_sole = previous["feet"][slot]
                last_anchor = last_plant["anchor"]
            else:
                last_anchor = None
            reference = anchor or last_anchor
            event = error = step = None
            if reference:
                support = reference["support"]
                if support not in sample["supports"]:
                    raise ValueError(f"Track support {support} for every tick in both takes.")
                normal = vector(reference["local_normal"])
                if not math.isclose(math.hypot(*normal), 1, abs_tol=1e-5):
                    raise ValueError("Expected a unit support-local normal.")
                position = to_support(sole, sample["supports"][support])
                if anchor:
                    error = measure(delta(position, vector(anchor["local_point"])), normal)
                if previous:
                    step = measure(delta(position, to_support(last_sole, previous["supports"][support])), normal)
                    if anchor_id(anchor) != anchor_id(last_anchor):
                        event = "replant" if anchor and last_anchor else "plant" if anchor else "release"
            rows.append(dict(tick=sample["tick"], slot=slot, root_step_mm=root_step, weight=weight,
                             root_position_m=sample["position"], status=plant["status"], event=event,
                             support=reference["support"] if reference else None,
                             anchor_error=error, sole_step=step))
        previous = sample
    return dict(actor=args.actor, rig=args.rig, first=args.first, last=args.last,
                steps_sha256_excluding_base_blend_duration=digest, base_blends=fades, samples=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("requests", type=Path)
    parser.add_argument("responses", type=Path)
    for field in ("session", "actor", "rig"):
        parser.add_argument("--" + field, required=True)
    parser.add_argument("--support", required=True, action="append")
    parser.add_argument("--slots", type=int, nargs="+", default=(1, 2))
    parser.add_argument("--first", type=int, required=True)
    parser.add_argument("--last", type=int, required=True)
    parser.add_argument("--csv", action="store_true", help="Print chart-ready per-foot samples.")
    args = parser.parse_args()
    if any(re.fullmatch("[0-9a-f]{32}", x) is None for x in (args.session, args.actor, args.rig, *args.support)):
        parser.error("Use lowercase 32-character hexadecimal IDs.")
    if args.first < 0 or args.last <= args.first or any(not 1 <= x <= 8 for x in args.slots):
        parser.error("Select at least two consecutive ticks and IK slots in 1–8.")
    if len(set(args.slots)) != len(args.slots) or len(set(args.support)) != len(args.support):
        parser.error("Supply distinct slots and support IDs.")
    try:
        result = report(args, *read_take(args))
    except (AttributeError, KeyError, TypeError, ValueError, OSError) as error:
        parser.error(str(error))
    if not args.csv:
        print(json.dumps(result, indent=2, allow_nan=False))
        return
    rows = []
    for sample in result["samples"]:
        row = {key: value for key, value in sample.items()
               if key not in ("anchor_error", "sole_step", "root_position_m")}
        row.update(zip(("root_x_m", "root_y_m", "root_z_m"), sample["root_position_m"], strict=True))
        for key in ("anchor_error", "sole_step"):
            for direction in ("tangent_mm", "normal_mm", "support_up_mm"):
                row[key + "_" + direction] = (sample[key] or {}).get(direction)
        rows.append(row)
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()
