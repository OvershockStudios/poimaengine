#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise the grip review CLI with known camera/hand motion and stale logs."""

import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
SESSION, CAMERA, HAND, ITEM, SKIN = (f"{n:032x}" for n in range(1, 6))
SHOULDER, ELBOW = (f"{n:032x}" for n in (6, 7))


def matrix(position, degrees):
    angle = math.radians(degrees)
    c, s = math.cos(angle), math.sin(angle)
    return [c, 0, -s, 0, 0, 1, 0, 0, s, 0, c, 0, *position, 1]


def samples():
    requests, responses = [], []
    for tick, travel, camera_yaw, lateral, hand_yaw, distance in (
        (12, 0, 0, 0, 0, .002),
        (13, 1, 90, 0, 0, .003),
        (14, 1, 90, .025, 30, .006),
    ):
        guard = dict(session_id=SESSION, tick=tick, structure_revision=3)
        camera = matrix((travel, 0, 0), camera_yaw)
        cos = math.cos(math.radians(camera_yaw))
        sin = math.sin(math.radians(camera_yaw))
        hand = matrix((travel + lateral*cos, 0, -lateral*sin), camera_yaw + hand_yaw)
        item = matrix((hand[12], .1, hand[14]), camera_yaw + hand_yaw)
        ids = [CAMERA, HAND, ITEM]
        poses = [dict(id=key, state=dict(world_matrix=value)) for key, value in zip(ids, [camera, hand, item])]
        selector = dict(source=dict(entity=SKIN, vertex=7), target=dict(entity=ITEM))
        for method, params, result in (
            ("runtime.observe", dict(ids=ids, entity_fields=["world_matrix"]), dict(entities=poses)),
            ("runtime.surface.measure", dict(pairs=[selector]), dict(pairs=[
                dict(source=dict(entity=SKIN), target=dict(entity=ITEM), distance_m=distance)])),
        ):
            number = len(requests) + 1
            requests.append(dict(jsonrpc="2.0", id=number, method=method, params=dict(guard, **params)))
            responses.append(dict(jsonrpc="2.0", id=number, result=dict(guard, authored_revision=1, **result)))
    return requests, responses


class GripReview(unittest.TestCase):
    def run_cli(self, requests, responses, *, reach=False, clearance=False, pads=None, patches=None):
        with TemporaryDirectory() as temporary:
            inputs = [Path(temporary) / name for name in ("requests.jsonl", "responses.jsonl")]
            for path, messages in zip(inputs, (requests, responses)):
                path.write_text("".join(json.dumps(row) + "\n" for row in messages), encoding="utf-8")
            options = (["--reach", "--shoulder", SHOULDER, "--elbow", ELBOW] if reach else
                       ["--finger-drawable", SKIN, "--contact-mm", "5"])
            if clearance:
                options.append("--clearance")
            if pads is not None:
                profile = Path(temporary) / "pads.json"
                profile.write_text(json.dumps(dict(pads=pads)), encoding="utf-8")
                options.extend(["--pads", str(profile)])
            if patches is not None:
                profile = Path(temporary) / "patches.json"
                profile.write_text(json.dumps(dict(penetration_mm=1, patches=patches)), encoding="utf-8")
                options.extend(["--patches", str(profile)])
            return subprocess.run([sys.executable, str(ROOT / "scripts/review_grip_motion.py"), *map(str, inputs),
                "--session", SESSION, "--camera", CAMERA, "--hand", HAND, "--item", ITEM,
                "--first", "12", "--last", "14", *options], text=True, capture_output=True, timeout=15)

    def test_camera_motion_is_removed_from_hand_step(self):
        attempt = self.run_cli(*samples())
        self.assertEqual(attempt.returncode, 0, attempt.stderr)
        result = json.loads(attempt.stdout)
        self.assertEqual(result["camera_travel_m"], 1)
        self.assertEqual(result["ticks_outside_contact_limit"], [14])
        self.assertEqual(result["samples"][1]["hand_step_mm"], 0)
        self.assertAlmostEqual(result["samples"][1]["hand_step_degrees"], 0)
        self.assertAlmostEqual(result["peak_hand_step"]["distance_mm"], 25)
        self.assertAlmostEqual(result["peak_hand_rotation"]["degrees"], 30)
        self.assertAlmostEqual(result["samples"][2]["grip_drift_mm"], 0)

    def test_same_tick_different_revisions_are_not_joined(self):
        requests, responses = samples()
        requests[3]["params"]["structure_revision"] = responses[3]["result"]["structure_revision"] = 4
        attempt = self.run_cli(requests, responses)
        self.assertNotEqual(attempt.returncode, 0)
        self.assertIn("ticks [13]", attempt.stderr)

    def test_probe_definitions_remain_fixed(self):
        requests, responses = samples()
        requests[3]["params"]["pairs"][0]["source"]["vertex"] = 8
        attempt = self.run_cli(requests, responses)
        self.assertNotEqual(attempt.returncode, 0)
        self.assertIn("probe definitions changed at tick 13", attempt.stderr)

    def pad_samples(self):
        requests, responses = samples()
        for index, (slide, gap) in enumerate(((0, .002), (.003, .002), (.003, .004))):
            observation = responses[2 * index]["result"]
            item = observation["entities"][2]["state"]["world_matrix"]
            location = [item[12 + axis] + slide * item[axis] + gap * item[4 + axis] for axis in range(3)]
            query = requests[2 * index + 1]["params"]["pairs"][0]
            query["source"] = dict(entity=SKIN, triangle=12, barycentric=[.25, .25, .5])
            query["target"]["triangles"] = [3, 4]
            sample = responses[2 * index + 1]["result"]["pairs"][0]
            sample["source"]["point_m"] = location
            sample["target"].update(normal=item[4:7], triangle=3 + (index == 2))
            sample.update(distance_m=gap, normal_offset_m=gap, normal_alignment=-1)
        return requests, responses

    def test_pad_separates_tangential_and_normal_motion_in_item_space(self):
        pads = [dict(name="index", probe=0, outward_normal=[0, 1, 0],
                     phases=[dict(first=12, last=14, state="planted")])]
        args = self.pad_samples()
        attempt = self.run_cli(*args, pads=pads)
        self.assertEqual(attempt.returncode, 0, attempt.stderr)
        detailed = json.loads(attempt.stdout)
        phase, = detailed.pop("pads")[0]["phases"]
        initial, later, last = phase["samples"]
        self.assertEqual(detailed, json.loads(self.run_cli(*args).stdout))
        self.assertEqual(initial["signed_gap_mm"], 2)
        self.assertAlmostEqual(later["tangential_step_mm"], 3)
        self.assertAlmostEqual(later["normal_drift_mm"], 0)
        self.assertAlmostEqual(last["normal_drift_mm"], 2)
        self.assertAlmostEqual(last["tangential_step_mm"], 0)
        self.assertAlmostEqual(last["signed_gap_step_change_mm"], 2)
        self.assertAlmostEqual(phase["tangential_travel_mm"], 3)
        self.assertEqual(last["target_triangle"], 4)

    def test_pad_requires_known_winding_and_rigid_item(self):
        pads = [dict(name="index", probe=0, outward_normal=[0, -1, 0],
                     phases=[dict(first=12, last=14, state="planted")])]
        messages = self.pad_samples()
        attempt = self.run_cli(*messages, pads=pads)
        self.assertNotEqual(attempt.returncode, 0)
        self.assertIn("inconsistent target winding", attempt.stderr)
        pads[0]["outward_normal"] = [0, 1, 0]
        messages[1][0]["result"]["entities"][2]["state"]["world_matrix"][0] *= 2
        attempt = self.run_cli(*messages, pads=pads)
        self.assertNotEqual(attempt.returncode, 0)
        self.assertIn("rigid unscaled item frame", attempt.stderr)

    def test_pad_reports_only_planted_drift_across_declared_phases(self):
        pads = [dict(name="index", probe=0, outward_normal=[0, 1, 0], phases=[
            dict(first=12, last=12, state="planted"), dict(first=13, last=13, state="sliding"),
            dict(first=14, last=14, state="planted")])]
        attempt = self.run_cli(*self.pad_samples(), pads=pads)
        self.assertEqual(attempt.returncode, 0, attempt.stderr)
        held, sliding, regrip = json.loads(attempt.stdout)["pads"][0]["phases"]
        self.assertIsNone(sliding["samples"][0]["tangential_drift_mm"])
        self.assertEqual(regrip["samples"][0]["tangential_drift_mm"], 0)
        self.assertEqual(regrip["samples"][0]["signed_gap_step_mm"], 2)
        self.assertEqual(held["tangential_travel_mm"], 0)

    def test_patch_classification_checks_native_point_witnesses(self):
        asks, answers = self.pad_samples()
        for i in (1, 3, 5):
            sample = answers[i]["result"]["pairs"][0]
            x, y, z = sample["source"]["point_m"]
            sample["target"]["point_m"] = [x, y - sample["normal_offset_m"], z]
        profile = [dict(name="index", probes=[0], outward_normal=[0, 1, 0])]
        control = self.run_cli(asks, answers, patches=profile)
        self.assertEqual(control.returncode, 0, control.stderr)
        patch, = json.loads(control.stdout)["patch_contact"]["patches"]
        self.assertEqual([row["status"] for row in patch["samples"]], ["contact"] * 3)

        sample = answers[3]["result"]["pairs"][0]
        sample["normal_offset_m"] *= -1
        corrupted = self.run_cli(asks, answers, patches=profile)
        self.assertNotEqual(corrupted.returncode, 0)
        self.assertIn("Signed gap differs", corrupted.stderr)
        sample["normal_offset_m"] *= -1
        sample["target"]["triangle"] = 99
        corrupted = self.run_cli(asks, answers, patches=profile)
        self.assertNotEqual(corrupted.returncode, 0)
        self.assertIn("Target triangle differs", corrupted.stderr)

    def reach_samples(self):
        requests, responses = samples()
        for index in (0, 2, 4):
            observe = requests[index]["params"]
            observe["ids"].extend([SHOULDER, ELBOW])
            poses = responses[index]["result"]["entities"]
            wrist = poses[1]["state"]["world_matrix"]
            for joint, height in ((SHOULDER, .5), (ELBOW, .2)):
                basis = wrist.copy()
                basis[13] += height
                poses.append(dict(id=joint, state=dict(world_matrix=basis)))
            receipt = requests[index + 1]
            receipt["method"] = "runtime.attachment.outcomes"
            del receipt["params"]["pairs"]
            row = responses[index + 1]["result"]
            del row["authored_revision"]
            del row["pairs"]
            row["outcomes"] = [dict(entity=ITEM, status="reach_blocked", pose="animation")] if index == 4 else []
        return requests, responses

    def test_reach_measures_arm_without_including_camera_turn(self):
        attempt = self.run_cli(*self.reach_samples(), reach=True)
        self.assertEqual(attempt.returncode, 0, attempt.stderr)
        result = json.loads(attempt.stdout)
        self.assertEqual(result["format"], "poima.reach-motion.v1")
        first, moved, blocked = result["samples"]
        self.assertIsNone(first["wrist_step_mm"])
        self.assertIsNone(moved["outcome"])
        self.assertEqual(moved["camera_step_mm"], 1000)
        self.assertAlmostEqual(moved["elbow_step_mm"], 0)
        self.assertAlmostEqual(moved["wrist_step_degrees"], 0)
        self.assertAlmostEqual(blocked["wrist_step_degrees"], 30)
        self.assertAlmostEqual(blocked["wrist_step_mm"], 25)
        self.assertAlmostEqual(blocked["forearm_mm"], 200)
        self.assertAlmostEqual(blocked["upper_arm_mm"], 300)
        self.assertEqual(blocked["outcome"]["pose"], "animation")
        self.assertEqual(result["peaks"]["elbow_step_mm"]["tick"], 14)

    def test_reach_rejects_missing_receipt_at_the_observed_structure(self):
        requests, responses = self.reach_samples()
        requests[3]["params"]["structure_revision"] = responses[3]["result"]["structure_revision"] = 4
        attempt = self.run_cli(requests, responses, reach=True)
        self.assertNotEqual(attempt.returncode, 0)
        self.assertIn("pickup outcome observations at ticks [13]", attempt.stderr)

    def clearance_samples(self):
        requests, responses = self.reach_samples()
        previous = None
        for tick in range(12, 15):
            guard = dict(session_id=SESSION, tick=tick, structure_revision=3)
            selector = dict(endpoints=[dict(entity=ELBOW), dict(entity=HAND)], radius=.02)
            points = [[0, .2, 0], [0, 0, 0]]
            row = dict(committed=points, previous_hit=None, committed_hit=None, sweep_blocker=None)
            if previous is not None:
                selector["previous"] = previous
            row["status"] = "endpoint_only" if previous is None else "clear"
            if tick == 13:
                points = row["committed"] = [[1, .2, 0], [1, 0, 0]]
                row.update(status="blocked_sweep", sweep_blocker=dict(interval=2,
                    hit=dict(entity=ITEM, fraction=.6, penetration_depth=0)))
            if tick == 14:
                row.update(status="blocked_endpoint", committed_hit=dict(entity=ITEM, penetration_depth=.003))
            number = len(requests) + 1
            requests.append(dict(jsonrpc="2.0", id=number, method="runtime.pose.clearance",
                                 params=dict(guard, segments=[selector])))
            responses.append(dict(jsonrpc="2.0", id=number, result=dict(guard, segments=[row])))
            previous = points
        return requests, responses

    def test_reach_joins_guarded_pose_clearance(self):
        attempt = self.run_cli(*self.clearance_samples(), reach=True, clearance=True)
        self.assertEqual(attempt.returncode, 0, attempt.stderr)
        first, between, final = json.loads(attempt.stdout)["clearance"]["samples"]
        self.assertEqual(first["statuses"], ["endpoint_only"])
        self.assertEqual(between["blockers"], [dict(segment=1, phase="sweep", obstacle=ITEM,
            interval=2, interval_fraction=.6, penetration_mm=0)])
        self.assertEqual(final["blockers"], [dict(segment=1, phase="committed", obstacle=ITEM, penetration_mm=3)])

    def test_reach_clearance_rejects_a_different_previous_pose(self):
        requests, responses = self.clearance_samples()
        requests[-1]["params"]["segments"][0]["previous"] = [[0, .2, 0], [0, 0, 0]]
        attempt = self.run_cli(requests, responses, reach=True, clearance=True)
        self.assertNotEqual(attempt.returncode, 0)
        self.assertIn("preceding committed points at tick 14", attempt.stderr)


if __name__ == "__main__":
    unittest.main()
