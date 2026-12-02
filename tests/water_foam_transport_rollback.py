#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check that a failed runtime batch restores fitted-water foam and the full save."""
import argparse
import json
from pathlib import Path
import tempfile
import traceback

from water_foam_transport_authoring import OPTICS
from world_terrain_contract import file_hash, rpc, uid
from world_water_contract import TILES, WaterContract


def read_water(path, pin, tick):
    def search(value):
        if isinstance(value, dict):
            if value.get("format") == "poima.water-region-state":
                return value
            for child in value.values():
                match = search(child)
                if match is not None:
                    return match
        elif isinstance(value, str) and value.startswith("{"):
            return search(json.loads(value))
        return None
    water = search(json.loads(path.read_bytes()))
    assert water and water["version"] == 8 and water["plan_sha256"] == pin and water["tick"] == tick, water
    return water


def probe(fixture):
    terrain, _, revision = fixture.arm_terrain()
    # The closed faces isolate the source in cell (0, 1). The other cells
    # transport foam normally while that source takes five ticks to overflow.
    params = dict(
        revision=revision, terrain={"source": terrain.name}, tile_entities=TILES,
        expected_terrain_recipe_sha256=fixture.terrain["recipe_sha256"],
        grid={"cells_x":4,"cells_z":2,"cell_size_m":1,"origin_x_m":10,"origin_z_m":-4},
        optics=OPTICS, foam_transport={"max_depth_m":1.5,"min_froude":.05,"half_life_s":2.,"source_strength":1.},
        initial_depths_m=[0,0,0,1,925000,0,0,0],
        faces=[{"cell":[0,0],"axis":"z","openness":0},{"cell":[0,1],"axis":"x","openness":0}],
        exchanges=[{"cell":[0,1],"source_m3_per_second":1_000_000,"drain_m3_per_second":0},
                   {"cell":[2,0],"source_m3_per_second":0,"drain_m3_per_second":.24}],
    )
    plan = fixture.world_call("world.water.plan", **params)
    pin = plan["plan_sha256"]
    assert fixture.world_call("world.water.cook", **params, expected_plan_sha256=pin) == plan
    revision = fixture.cases(("bind", fixture.transaction(revision, 6510, {"op":"water.set", "asset":pin})))["bind"]["revision"]

    saves = fixture.root/"save"
    saves.mkdir()
    session = uid(6300)
    results = fixture.cases(
        ("configure", rpc("save.configure", request_id=uid(6511), expected_generation=0, root=fixture.native(saves))),
        ("start", fixture.start(session, revision)),
        ("prepare", fixture.step(session, 0, 3, 6512)),
        ("before_status", fixture.state(session, 3)),
        ("before_save", fixture.write(session, 3, "before", 6513)),
        ("two_tick_failure", fixture.step(session, 3, 2, 6514), -32040),
        ("rollback_status", fixture.state(session, 3)),
        ("rollback_save", fixture.write(session, 3, "rollback", 6515)),
        ("single_advance", fixture.step(session, 3, 1, 6516)),
        ("advanced_status", fixture.state(session, 4)),
        ("advanced_save", fixture.write(session, 4, "advanced", 6517)),
        ("single_tick_failure", fixture.step(session, 4, 1, 6518), -32040),
        ("second_status", fixture.state(session, 4)),
        ("second_save", fixture.write(session, 4, "second", 6519)),
        ("close", rpc("session.close")),
    )
    assert results["before_status"] == results["rollback_status"]
    assert results["advanced_status"] == results["second_status"]
    for name in ("two_tick_failure", "single_tick_failure"):
        assert "exceeds the supported depth" in results[name]["message"], results[name]

    def slot(name, receipt):
        paths = list((saves/f"slot-{name}").glob("p-*.bin"))
        assert len(paths) == 1 and file_hash(paths[0]) == results[receipt]["sha256"]
        return paths[0]

    before = slot("before", "before_save")
    rollback = slot("rollback", "rollback_save")
    advanced = slot("advanced", "advanced_save")
    second = slot("second", "second_save")
    assert before.read_bytes() == rollback.read_bytes()
    assert advanced.read_bytes() == second.read_bytes()
    assert before.read_bytes() != advanced.read_bytes()
    start = read_water(before, pin, 3)
    stop = read_water(advanced, pin, 4)
    foam = start["foam_transport"]
    assert sum(foam["amounts_m"]) > 0 and foam != stop["foam_transport"]
    assert 974999 < start["depths_m"][4] < 975001
    assert 991666 < stop["depths_m"][4] < 991667
    assert results["close"]["closed"]
    fixture.measurements.update(
        plan_sha256=pin, before_tick=3, after_control_tick=4, failing_tick=5,
        before_foam=foam, after_control_foam=stop["foam_transport"],
        before_sha256=file_hash(before), after_control_sha256=file_hash(advanced),
        before_bytes=before.stat().st_size, after_control_bytes=advanced.stat().st_size,
        batch_error=results["two_tick_failure"], single_error=results["single_tick_failure"],
    )



def verify(args, root):
    fixture = WaterContract(args, root)
    evidence = dict(passed=False, calls=fixture.calls, measurements=fixture.measurements)
    try:
        probe(fixture)
        evidence['passed'] = True
    except BaseException:
        evidence['failure'] = traceback.format_exc()
        raise
    finally:
        if args.output:
            path = root / 'evidence.json'
            path.write_text(json.dumps(evidence, indent=2, allow_nan=False) + '\n', encoding='utf-8')
            print(path)
        elif not evidence['passed']:
            print(json.dumps(evidence, allow_nan=False))
    print(json.dumps(fixture.measurements, allow_nan=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path, help='retain requests, checkpoints and evidence in a fresh subdirectory')
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
        verify(args, Path(tempfile.mkdtemp(prefix='foam-transport-rollback-', dir=args.output)))
    else:
        with tempfile.TemporaryDirectory(prefix='foam-transport-rollback-') as root:
            verify(args, Path(root))


if __name__ == '__main__':
    main()
