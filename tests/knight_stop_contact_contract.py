#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare a walk-to-idle crossfade with a rate-held outgoing walk on the original Knight."""

import argparse
import json
import math
from pathlib import Path
import sys
import traceback

from imported_character_contract import node_id, point
from runtime_foot_planting import inverse_rigid_point
from runtime_ground_contacts import CALIBRATION, CHAINS
import snow_compaction_contract as terrain
from snow_sole_locomotion_contract import ACTOR, FADE, IDLE, LEGS, RIG, SETTLE, WALK, LocomotionContract, yaw_rotation
from world_particles_contract import WorldClient, component
from world_terrain_contract import file_hash, uid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples' / 'locomotion-yard'))
from knight_stop import knight_stop_writes

BASE_HEIGHT = terrain.base
END_NODES = [node_id(RIG, chain[-1]) for chain in CHAINS]


def rolling_height(x, z):
    gx, gz = x * terrain.SPACING, z * terrain.SPACING
    wave = .021 * math.sin(math.tau * gx / .65) + .012 * math.sin(math.tau * gz / .70)
    return BASE_HEIGHT(x, z) + round(wave / terrain.HEIGHT_UNIT) * terrain.HEIGHT_UNIT


def walk_commands(rate):
    commands = {}
    previous = tick = 0
    for end, position, yaw in LEGS:
        duration = round((end - previous) / rate)
        commands[tick + 1] = dict(motions=[dict(entity=ACTOR, position=position,
            rotation=yaw_rotation(yaw), duration_ticks=duration)])
        previous = end
        tick += duration
    return commands, tick


class KnightStop(LocomotionContract):
    def author_rate(self, rate):
        revision = super().author()
        rig = json.loads(self.world.read_bytes())['entities'][RIG]['components']['AnimationRig']
        rig['speed'] = rate
        return self.world_call('world.transact', request_id=uid(11200), base_revision=revision, ops=[
            component(RIG, 'AnimationRig', rig),
            dict(op='snow.set', definition=dict(tiles=terrain.TILES, thickness_units=terrain.THICKNESS)),
        ])['revision']

    def sample(self, client, session, tick):
        guard = dict(session_id=session, tick=tick, structure_revision=0)
        actor = client.call('runtime.entity', guard | dict(id=ACTOR))['world_matrix']
        animation = client.call('runtime.entity', guard | dict(id=RIG))['animation']
        observation = client.call('runtime.observe', guard | dict(
            ids=[*terrain.TILES, *END_NODES], entity_fields=['world_matrix']))
        matrices = {row['id']: row['state']['world_matrix'] for row in observation['entities']}
        assert set(matrices) == {*terrain.TILES, *END_NODES}
        supports = {id_: matrices[id_] for id_ in terrain.TILES}
        feet = []
        for id_, calibration, state in zip(END_NODES, CALIBRATION, self.states(client, session, tick), strict=True):
            ground, plant = state['grounding'], state['planting']
            sole = point(matrices[id_], calibration['sole_offset'])
            assert ground['decision_tick'] == tick
            if tick == 0:
                assert plant['status'] == 'uninitialized' and ground['casts'] == 0
            else:
                assert math.dist(sole, ground['actual_sole']) < 3e-7, (tick, id_, sole, ground)
            feet.append(dict(sole=sole, ground=ground, plant=plant))
        return dict(tick=tick, actor=actor, animation=animation, supports=supports, feet=feet)

    def measure(self, rate, hold_source):
        revision = self.author_rate(rate)
        path, stop = walk_commands(rate)
        saves = self.root / 'saves'
        saves.mkdir()
        client = WorldClient.open(self.args.binary, project=self.native(self.manifest), cwd=self.root,
            trace_directory=self.root / 'wire', trace_limit_bytes=16 * 1024 * 1024)
        history = self.measurements.setdefault('history', [])
        try:
            with client:
                session = self.initialize(client, revision, uid(11300), saves, None)
                history.append(self.sample(client, session, 0))
                for tick in range(1, stop + FADE + SETTLE + 2):
                    commands = path.get(tick, {})
                    if tick > stop:
                        if hold_source:
                            commands = self.writes(history[-1]['animation'], False, rate)
                        elif tick == stop + 1:
                            commands = dict(animations=[dict(entity=RIG, clip=IDLE, time=0,
                                speed=1, loop=True, playing=True, blend_ticks=FADE)])
                    self.plain_step(client, session, tick - 1, 11500 + tick, **commands)
                    history.append(self.sample(client, session, tick))
                if hold_source:
                    self.check_resume(client, session, history[-1], rate)
                assert client.call('session.close')['closed']
        finally:
            self.measurements['owner'] = dict(closed=client.closed, exit=client.transport.returncode)
        assert client.closed and client.cleanup_error is None and client.transport.returncode == 0
        if hold_source:
            held = history[stop + 1]['animation']
            fade = history[stop + 2]['animation']['transition']
            outgoing_rate = rate * self.outgoing_rate_scale
            assert held['speed'] == outgoing_rate
            assert math.isclose(held['time'] - history[stop]['animation']['time'],
                                outgoing_rate / 60, abs_tol=1e-12)
            assert fade['source_speed'] == outgoing_rate
            assert math.isclose(fade['source_time'] - held['time'], outgoing_rate / 60, abs_tol=1e-12)
        return stop, history

    @property
    def outgoing_rate_scale(self):
        return .75 if self.args.partial_rate else 0

    @property
    def stop_blend_ticks(self):
        return 20 if self.args.partial_rate else FADE

    def writes(self, observed, moving, rate):
        return knight_stop_writes(RIG, observed, moving=moving, walk=WALK, idle=IDLE,
            walk_rate=rate, blend_ticks=self.stop_blend_ticks,
            outgoing_rate_scale=self.outgoing_rate_scale)

    def check_resume(self, client, session, stopped, rate):
        tick, observed = stopped['tick'], stopped['animation']

        def step(moving, **motion):
            nonlocal tick, observed
            self.plain_step(client, session, tick, 13000 + tick,
                **(self.writes(observed, moving, rate) | motion))
            tick += 1
            observed = client.call('runtime.entity', dict(session_id=session, tick=tick,
                structure_revision=0, id=RIG))['animation']
            return observed

        position = stopped['actor'][12:15]
        target = [position[0] + .084 * rate, position[1], position[2]]
        resumed = step(True, motions=[dict(entity=ACTOR, position=target,
            rotation=yaw_rotation(90), duration_ticks=6)])
        actor = client.call('runtime.entity', dict(session_id=session, tick=tick,
            structure_revision=0, id=ACTOR))['world_matrix']
        resumed_travel = math.dist(actor[12:15], position)
        assert math.isclose(resumed_travel, .014 * rate, abs_tol=1e-6)
        assert resumed['clip'] == WALK and resumed['speed'] == rate
        assert resumed['transition']['source_clip'] == IDLE
        assert math.isclose(resumed['time'], rate / 60, abs_tol=1e-12)
        for _ in range(self.stop_blend_ticks):
            step(True)
        assert observed['transition'] is None

        before_hold = observed
        held = step(False)
        assert held['clip'] == WALK and held['speed'] == rate * self.outgoing_rate_scale
        assert math.isclose(held['time'] - before_hold['time'],
                            held['speed'] / 60, abs_tol=1e-12)
        unheld = step(True)
        assert unheld['clip'] == WALK and unheld['transition'] is None
        assert math.isclose(unheld['time'] - held['time'], rate / 60, abs_tol=1e-12)

        step(False)
        fading = step(False)
        assert fading['clip'] == IDLE and fading['transition'] is not None
        interrupted = step(True)
        assert interrupted['clip'] == WALK and interrupted['transition']['source_frozen']
        after = step(True)
        assert math.isclose(after['time'] - interrupted['time'], rate / 60, abs_tol=1e-12)
        self.measurements['resume'] = dict(after_idle=resumed, during_hold=unheld,
            during_idle_fade=interrupted, next_walk_tick=after, resumed_travel_m=resumed_travel)


def foot_metrics(stop, history):
    moving, planted = 0, 1
    post_stop = history[stop:]
    moving_foot = [sample['feet'][moving] for sample in post_stop]
    planted_foot = [sample['feet'][planted] for sample in post_stop]
    assert moving_foot[0]['ground']['status'] == 'lifted'
    original_support_anchor = planted_foot[0]['plant']['anchor']
    assert original_support_anchor is not None
    assert all(foot['plant']['anchor'] == original_support_anchor for foot in planted_foot)
    anchor_changes = [(index, foot['plant']['anchor']) for index, foot in enumerate(moving_foot)
        if foot['plant']['anchor'] is not None and foot['plant']['anchor']['acquired_tick'] == stop + index]
    (index, anchor), = anchor_changes
    assert index > 0
    support = anchor['support']
    before = inverse_rigid_point(post_stop[index - 1]['supports'][support], moving_foot[index - 1]['sole'])
    after = inverse_rigid_point(post_stop[index]['supports'][support], moving_foot[index]['sole'])
    change = [b - a for a, b in zip(before, after, strict=True)]
    normal = anchor['local_normal']
    normal_step = math.fsum(a * b for a, b in zip(change, normal, strict=True))
    tangent = [a - n * normal_step for a, n in zip(change, normal, strict=True)]
    drift = max(math.dist(original_support_anchor['local_point'], inverse_rigid_point(
        sample['supports'][original_support_anchor['support']], foot['sole']))
        for sample, foot in zip(post_stop, planted_foot, strict=True))
    return dict(plant_tick=stop + index, plant_point_in_support_m=after, tangent_step_mm=1000 * math.hypot(*tangent),
        normal_step_mm=1000 * normal_step, peak_sole_step_mm=1000 * max(
            math.dist(a['sole'], b['sole']) for a, b in zip(moving_foot, moving_foot[1:])),
        supporting_sole_drift_mm=1000 * drift)


def compare(args, rate):
    takes = {}
    resume = None
    policy = 'partial_rate_then_crossfade' if args.partial_rate else 'hold_then_crossfade'
    for label, hold in [('crossfade', False), (policy, True)]:
        root = args.output / f'{rate:g}-{label}'
        root.mkdir()
        fixture = KnightStop(args, root)
        try:
            takes[label] = fixture.measure(rate, hold)
            if hold:
                resume = fixture.measurements['resume']
        finally:
            (root / 'observations.json').write_text(json.dumps(dict(calls=fixture.calls,
                measurements=fixture.measurements), allow_nan=False) + '\n')
    (stop, baseline), (other_stop, revised) = takes.values()
    assert stop == other_stop and baseline[:stop + 1] == revised[:stop + 1]
    assert [row['actor'] for row in baseline] == [row['actor'] for row in revised]
    assert all(row['actor'] == baseline[stop]['actor'] for row in baseline[stop:])
    original = foot_metrics(stop, baseline)
    revised = foot_metrics(stop, revised)
    if args.partial_rate:
        assert 1 <= revised['plant_tick'] - original['plant_tick'] <= 4, (original, revised)
    else:
        assert revised['plant_tick'] == original['plant_tick'] + 1, (original, revised)
    assert revised['tangent_step_mm'] < original['tangent_step_mm'], (original, revised)
    assert revised['peak_sole_step_mm'] < original['peak_sole_step_mm'], (original, revised)
    assert max(original['supporting_sole_drift_mm'], revised['supporting_sole_drift_mm']) < .001
    landing_shift_mm = 1000 * math.dist(original['plant_point_in_support_m'], revised['plant_point_in_support_m'])
    if args.partial_rate:
        assert landing_shift_mm < 20 and revised['normal_step_mm'] < 2, (original, revised)
    return dict(rate=rate, stop_tick=stop, crossfade=original,
        landing_shift_mm=landing_shift_mm, **{policy: revised},
        resumed_travel_m=resume['resumed_travel_m'],
        resumed_clip_time_s={key: resume[key]['time'] for key in
            ('after_idle', 'during_hold', 'during_idle_fade', 'next_walk_tick')})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    for name in ('source', 'license', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--partial-rate', action='store_true',
        help='Compare a calibrated 75%% outgoing rate and 20-tick fade.')
    args = parser.parse_args()
    args.output.mkdir()
    evidence = dict(passed=False, sha256={name: file_hash(getattr(args, name))
        for name in ('binary', 'source', 'license')}, comparisons=[])
    terrain.base = rolling_height
    try:
        for rate in (1., .75):
            evidence['comparisons'].append(compare(args, rate))
        evidence['passed'] = True
    except Exception:
        evidence['failure'] = traceback.format_exc()
        raise
    finally:
        (args.output / 'report.json').write_text(json.dumps(evidence, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
