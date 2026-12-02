#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare native linear grip motion with the optional compiled weight controller."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import time

from item_attachment_gameplay import Run as GameRun
from runtime_attachment import node
from runtime_pose_frames import id_request, transform
from static_hand_grip import ANGLES, ITEM, RIG, WRIST, ITEM_OFFSET, GripRun, configure
import world_physical_contract as native


def command(layer, clip, weight, ramp=0, *, playing=False, blend=0):
    return dict(entity=RIG, layer=layer, clip=clip, time=0, speed=1, loop=False,
                playing=playing, weight=weight, weight_blend_ticks=ramp, blend_ticks=blend)


def attach(owner, session):
    result = owner.rpc('runtime.attachment.apply', dict(session_id=session, request_id=id_request(),
        expected_tick=0, expected_structure_revision=0, commands=[dict(entity=ITEM, mode='snap',
            anchor=node(RIG, WRIST), offset=transform(ITEM_OFFSET))]))
    assert result['structure_revision'] == 1


def observe(owner, session, tick):
    run = GripRun(owner, session, tick)
    measured = run.finger_pose()
    assert measured['status'] == 'within_limits'
    degrees = [math.degrees(row['twist_radians']) for row in measured['joints']]
    weights = [(angle + 4) / (target + 4) for angle, target in zip(degrees, ANGLES, strict=True)]
    assert max(weights) - min(weights) <= 1e-6 and -1e-6 <= min(weights) <= max(weights) <= 1 + 1e-6
    return dict(tick=tick, angles_deg=degrees, inferred_weight=sum(weights) / len(weights))


def layers(owner, session, tick):
    view = owner.rpc('runtime.entity', dict(session_id=session, tick=tick, structure_revision=1, id=RIG))
    return view['animation']['layers']


class SmoothGame(GameRun):
    def start(self, clip, **values):
        self.call('runtime.start', revision=self.revision)
        attach(self.owner, self.id)
        self.structure = 1
        response = self.call('runtime.gameplay.load', request_id=id_request(), expected_tick=0,
            expected_structure_revision=1, expected_revision=0, **self.config, values=dict(
                Rig=RIG, Slot=1, Clip=clip, **values))
        assert response['module']['backend'] == 'coreclr'
        self.game_revision = response['revision']

    def step(self, ticks=1, animations=(), error=None):
        result = self.call('runtime.step', error, request_id=id_request(),
                           expected_tick=self.tick, expected_structure_revision=1,
                           ticks=ticks, animations=list(animations))
        if error is None:
            self.tick += ticks
            assert result['tick'] == self.tick

    def snapshot(self):
        values = self.game()['values']
        grip, spectator = layers(self.owner, self.id, self.tick)
        state = grip['playback']
        assert state['clip'] == values['Clip'] and state['time'] == 0 and state['duration'] == 0
        assert not state['playing'] and state['transition'] is None and grip['weight_transition'] is None
        return dict(values=values, grip=grip, spectator=spectator,
                    anchor=GripRun(self.owner, self.id, self.tick).anchor_alignment())


def native_linear(owner, revision, clip, changes, horizon):
    session = id_request()
    owner.rpc('runtime.start', dict(session_id=session, revision=revision))
    attach(owner, session)
    samples = [observe(owner, session, 0)]
    for tick in range(horizon):
        animations = []
        if tick in changes:
            target, duration = changes[tick]
            animations.append(command(1, clip, int(target), duration))
        reply = owner.rpc('runtime.step', dict(session_id=session, request_id=id_request(), ticks=1,
            expected_tick=tick, expected_structure_revision=1, animations=animations))
        assert reply['tick'] == tick + 1
        samples.append(observe(owner, session, tick + 1))
    owner.rpc('runtime.stop', dict(session_id=session))
    return samples


def summary(samples):
    angles = [row['angles_deg'] for row in samples]
    steps = [[b - a for a, b in zip(left, right)] for left, right in zip(angles, angles[1:])]
    step_changes = [abs(b - a) for left, right in zip(steps, steps[1:]) for a, b in zip(left, right)]
    return dict(peak_step_deg=max(abs(value) for row in steps for value in row),
                peak_step_change_deg=max(step_changes),
                first_tick_weight=samples[1]['inferred_weight'],
                first_half_weight_tick=next(row['tick'] for row in samples if row['inferred_weight'] >= .5 - 1e-6))


def verify_primary(owner, revision, clip, saves, config):
    changes = {0: (True, 12), 12: (False, 16), 16: (True, 6), 22: (False, 8)}
    linear = native_linear(owner, revision, clip, changes, 30)
    game = SmoothGame(owner, revision, saves, config, configure_saves=False)
    game.start(clip, Closed=1, TransitionTicks=12)
    smooth = [observe(owner, game.id, 0)]
    for tick in range(30):
        if tick > 0 and tick in changes:
            target, duration = changes[tick]
            game.edit(Closed=int(target), TransitionTicks=duration)
        game.step()
        smooth.append(observe(owner, game.id, game.tick))
    endpoint = game.snapshot()
    assert endpoint['grip']['weight'] == 0 and endpoint['values']['PlanElapsed'] == 8
    assert linear[-1]['angles_deg'] == smooth[-1]['angles_deg']
    stats = dict(linear=summary(linear), smooth=summary(smooth))
    assert stats['smooth']['peak_step_change_deg'] < stats['linear']['peak_step_change_deg']
    assert stats['smooth']['first_half_weight_tick'] == stats['linear']['first_half_weight_tick']
    owner.rpc('runtime.stop', dict(session_id=game.id))
    return dict(statistics=stats, linear=linear, smooth=smooth)


def start_braking(game, clip):
    game.start(clip, Closed=1, TransitionTicks=8)
    # Another slot on this rig continues a distinct native clip blend.
    game.step(4, [command(2, 1, 0, playing=True, blend=10)])
    mid = game.snapshot()
    assert mid['grip']['weight'] == .5
    assert mid['spectator']['playback']['transition']['elapsed_ticks'] == 4
    game.edit(Closed=0, TransitionTicks=24)
    before = game.snapshot()
    game.step(1, [command(1, clip, .125)], error=-32040)
    assert game.snapshot() == before
    game.step()
    brake = game.snapshot()
    # The two-tick entry ramp begins at weight .5 and slope 1/6 per tick.
    # The 24-tick reversal has cruise slope (-.5 - 1/6) / 22 = -1/33.
    # After one tick the slope is still positive, before the reversal.
    assert brake['values']['SourceVelocity'] == 1/6 and brake['values']['PlanElapsed'] == 1
    assert math.isclose(brake['grip']['weight'], .5 + (3/6 - 1/33)/4, abs_tol=1e-14)
    assert brake['spectator']['playback']['transition']['elapsed_ticks'] == 5
    return brake


def continue_braking(game, partitioned):
    if partitioned:
        game.step(1)
        game.step(1)
    else:
        game.step(2)
    first = game.snapshot()
    # Rapid changes exercise both directions, including constraints near
    # settled endpoints. Leave the final target unchanged for exact settling.
    for target, ticks, advance in [
        (True, 8, 2), (False, 24, 1), (True, 3, 1), (False, 3, 1),
        (True, 10, 1), (False, 22, 1), (True, 7, 7),
    ]:
        game.edit(Closed=int(target), TransitionTicks=ticks)
        game.step(advance)
        snap = game.snapshot()
        assert 0 <= snap['grip']['weight'] <= 1
    assert snap['values']['PlanElapsed'] == 7 and snap['grip']['weight'] == 1
    assert snap['spectator']['playback']['transition'] is None
    game.step(5)
    assert game.game()['values'] == snap['values']
    assert layers(game.owner, game.id, game.tick)[0] == snap['grip']

    # With two extra ticks, the centered opening phase reaches the legacy
    # eight-tick peak speed. Interrupt just above the lower end to exercise
    # shortening the entry ramp before it reaches that bound.
    game.edit(Closed=0, TransitionTicks=10)
    game.step(4)
    fourth = observe(game.owner, game.id, game.tick)['angles_deg']
    game.step()
    fifth = observe(game.owner, game.id, game.tick)['angles_deg']
    opening_peak = max(abs(b - a) for a, b in zip(fourth, fifth, strict=True))
    assert math.isclose(opening_peak, 7, abs_tol=1e-6)
    game.step(4)
    near_bound = layers(game.owner, game.id, game.tick)[0]['weight']
    assert near_bound == 1/32
    game.edit(Closed=1, TransitionTicks=24)
    game.step()
    after_bound = layers(game.owner, game.id, game.tick)[0]['weight']
    # The outgoing velocity is -1/16. Available room restricts the entry
    # ramp to half a tick. Solve the remaining cruise back to weight one.
    cruise = (1 - near_bound + (1/16)*(1/2)/2) / (24 - (2 + 1/2)/2)
    assert math.isclose(after_bound, 1 - cruise * (24 - 1 - 2/2), abs_tol=1e-14)
    game.step(23)
    end = game.snapshot()
    assert end['grip']['weight'] == 1 and end['values']['PlanElapsed'] == 24
    return dict(first_after_brake=first, end=end, longer_opening_peak_deg=opening_peak,
                reversal_near_lower_bound=dict(before=near_bound, after=after_bound))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('binary', 'output', 'hostfxr', 'bridge', 'assembly'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--windows-interop', action='store_true')
    args = parser.parse_args()
    args.output = args.output.resolve()
    args.output.mkdir()
    native.ARGS, native.DEADLINE = args, time.monotonic() + 240
    report = dict(passed=False, identities={name:hashlib.sha256(getattr(args,name).read_bytes()).hexdigest()
                  for name in ('binary', 'hostfxr', 'bridge', 'assembly')})
    config = dict(hostfxr=native.native(args.hostfxr), bridge=native.native(args.bridge),
                  assembly=native.native(args.assembly), type='Poima.HandGrip.StaticGripGame')
    owner = native.Session(args.output / 'source')
    try:
        revision, grip = configure(owner)
        clip = grip['layer']['clip']
        spectator = dict(grip['layer'], slot=2, clip=0, playing=True, mask=[])
        revision = native.transact(owner, [native.component(RIG, 'AnimationRig', dict(asset=grip['asset'],
            clip=1, time=0, speed=1, playing=True, loop=False, layers=[grip['layer'], spectator]))], revision)['revision']
        authored = owner.world.read_bytes()
        saves = native.save_root(owner)
        report['matched_take'] = verify_primary(owner, revision, clip, saves, config)

        game = SmoothGame(owner, revision, saves, config, configure_saves=False)
        report['braking_checkpoint'] = start_braking(game, clip)
        checkpoint = game.save('braking')
        first_tick, first_revision = game.tick, game.game_revision
        continuation = continue_braking(game, partitioned=False)
        report['continued_motion'] = continuation
        expected = game.save('after-repeated-interrupts')
        owner.rpc('runtime.stop', dict(session_id=game.id))
        owner.close()
        owner = native.Session(args.output / 'cold', world=owner.world)
        cold = SmoothGame(owner, revision, saves, config)
        cold.restore('braking', first_tick, 1, first_revision)
        assert cold.snapshot() == report['braking_checkpoint']
        assert cold.save('restored-braking') == checkpoint
        assert continue_braking(cold, partitioned=True) == continuation
        assert cold.save('restored-after-repeated-interrupts') == expected
        assert owner.world.read_bytes() == authored
        owner.rpc('runtime.stop', dict(session_id=cold.id))
        report.update(passed=True, exact_archive_pairs=2, rapid_retargets=7)
    except BaseException as error:
        report['failure'] = repr(error)
        raise
    finally:
        owner.close()
        report.update(owners=native.REPORT['owners'], rpc_count=len(native.REPORT['calls']))
        (args.output / 'report.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(f"Verified interruptible grip motion in {report['rpc_count']} native calls.")


if __name__ == '__main__':
    main()
