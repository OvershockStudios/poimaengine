#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Observe every committed Tidebreak camera pose from the compiled path source."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import uuid

from character_library_intake import transform_matrix

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/python"))
from poima_client import WorldClient

CAMERA = "00000000000000000000000000004273"
KEYS = (
    (0, [-4., .85, -10.6], [-.052238339134766394, -.06096487463314033, -.0031950336937918962, .9967668893703793]),
    (126, [-3.6979693615385822, .9166244055429598, -10.919797146606207],
     [-.04860866898984868, -.09956219501542632, -.004869624543067812, .9938314008822398]),
    (268, [-3.32, 1., -11.32], [-.044002507216799686, -.14766304671525493, -.006576218765422936, .988036516197733]),
)


def fresh():
    return uuid.uuid4().hex


def native(path, windows):
    path = str(path.resolve(strict=True))
    return subprocess.check_output(["wslpath", "-w", path], text=True).strip() if windows else path


def expected_world(tick):
    for authored_tick, eye, orientation in KEYS:
        if tick == authored_tick or (authored_tick == KEYS[-1][0] and tick > authored_tick):
            return transform_matrix(eye, orientation, [1, 1, 1])
    first, last = KEYS[:2] if tick < KEYS[1][0] else KEYS[1:]
    t = (tick - first[0]) / (last[0] - first[0])
    # Reference uses positive-hemisphere authored world quaternions directly.
    weight = 10*t**3 - 15*t**4 + 6*t**5
    a, b = first[2], last[2]
    angle = math.acos(math.fsum(x*y for x, y in zip(a,b,strict=True)))
    coefficients = [math.sin((1-weight)*angle)/math.sin(angle), math.sin(weight*angle)/math.sin(angle)]
    orientation = [x*coefficients[0] + y*coefficients[1] for x,y in zip(a,b,strict=True)]
    eye = [(1-weight)*x + weight*y for x,y in zip(first[1],last[1],strict=True)]
    return transform_matrix(eye,orientation,[1,1,1])


def angle_between(a,b):
    cosine = (math.fsum(a[i]*b[i] for i in (0,1,2,4,5,6,8,9,10))-1)*.5
    return math.degrees(math.acos(max(-1,min(1,cosine))))


def run(args):
    project = args.project.resolve(strict=True)
    world = project.parent / "world.json"
    before = world.read_bytes()
    authored = json.loads(before)
    camera = authored["entities"][CAMERA]
    assert camera["name"] == "Morning rock wash" and camera["parent"] is None
    assert camera["components"]["Transform"]["position"] == KEYS[0][1]
    args.output.mkdir()
    session = fresh()
    config = {k: native(getattr(args,k),args.windows_interop) for k in ("hostfxr","bridge","assembly")}
    rows, seeks = [], []
    output = dict(samples=rows,seeks=seeks,passed=False)
    client = WorldClient.open(args.binary,project=native(project,args.windows_interop),
                             trace_directory=args.output/"wire",trace_limit_bytes=16*1024*1024)
    try:
        with client:
            def rpc(method, **params):
                return client.call(method,{"session_id":session,**params})

            rpc("runtime.start", revision=authored["revision"])
            loaded = rpc("runtime.gameplay.load",request_id=fresh(),expected_tick=0,
                         expected_structure_revision=0,expected_revision=0,**config,
                         type="Poima.Tests.CinematicCamera.TidebreakCamera",
                         values={"Camera":CAMERA,"SeekTick":"-1"})
            assert loaded["module"]["backend"] == "coreclr"
            output["gameplay_load"] = loaded
            revision = loaded["revision"]
            tick = 0
            base = rpc("runtime.entity",tick=0,id=CAMERA)["world_matrix"]
            baseline_lens = rpc("runtime.camera_lens",tick=0,entity=CAMERA)["state"]
            for sample in range(KEYS[-1][0]+1):
                reply = rpc("runtime.step",request_id=fresh(),expected_tick=tick,
                            expected_structure_revision=0,ticks=1)
                tick = reply["current_tick"]
                assert tick == sample+1
                actual = rpc("runtime.entity",tick=tick,id=CAMERA)["world_matrix"]
                pose = rpc("runtime.camera_pose",tick=tick,entity=CAMERA)["state"]
                assert pose["base_world_matrix"] == base and pose["viewmodel"] is None
                error = max(abs(a-b) for a,b in zip(actual,expected_world(sample),strict=True))
                assert error < 1e-11,(sample,error)
                rows.append(dict(path_tick=sample,committed_tick=tick,matrix=actual,offset=pose["world"],max_absolute_error=error))
            assert rows[0]["matrix"] == base
            assert rows[0]["offset"] == dict(position=[0,0,0],rotation=[0,0,0,1])
            assert rows[126]["offset"]["rotation"][3] < 0 # Exact middle key representation.
            assert rows[268]["offset"]["rotation"][3] > 0
            peak = max(angle_between(a["matrix"],b["matrix"]) for a,b in zip(rows,rows[1:]))
            assert 0 < peak < .2,peak
            output["max_orientation_step_degrees"] = peak
            forward = [[-component for component in row["matrix"][8:11]] for row in rows]
            crossing = forward[125:128]
            assert all(math.fsum(x*y for x,y in zip(a,b,strict=True)) > .99999
                       for a,b in zip(crossing,crossing[1:]))
            assert math.dist(forward[0], forward[-1]) > .1
            output["key_crossing_world_forward"] = crossing
            output["max_world_forward_error"] = max(
                math.dist(ray,[-x for x in expected_world(i)[8:11]]) for i,ray in enumerate(forward))
            for seek in (126,49,0,268,5000):
                edit = rpc("runtime.gameplay.edit",request_id=fresh(),expected_tick=tick,
                           expected_structure_revision=0,expected_revision=revision,values={"SeekTick":str(seek)})
                revision = edit["revision"]
                tick = rpc("runtime.step",request_id=fresh(),expected_tick=tick,
                           expected_structure_revision=0,ticks=1)["current_tick"]
                endpoint = min(seek,268)
                actual = rpc("runtime.entity",tick=tick,id=CAMERA)["world_matrix"]
                pose = rpc("runtime.camera_pose",tick=tick,entity=CAMERA)["state"]
                assert actual == rows[endpoint]["matrix"] and pose["world"] == rows[endpoint]["offset"]
                seeks.append(dict(requested_path_tick=seek,compared_path_tick=endpoint,committed_tick=tick))
            assert rpc("runtime.camera_lens",tick=tick,entity=CAMERA)["state"] == baseline_lens
            assert client.call("session.close")["closed"]
        assert client.closed and client.transport.returncode == 0 and client.cleanup_error is None
        assert world.read_bytes() == before
        output["passed"] = True
    finally:
        output.update(authored_world_sha256=hashlib.sha256(before).hexdigest(),
                      native_exit=client.transport.returncode,owner_closed=client.closed)
        (args.output/"evidence.json").write_text(json.dumps(output,indent=2,allow_nan=False)+"\n")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("binary","project","hostfxr","bridge","assembly","output"):
        parser.add_argument("--"+key,type=Path,required=True)
    parser.add_argument("--windows-interop",action="store_true")
    run(parser.parse_args())


if __name__=="__main__":
    main()
