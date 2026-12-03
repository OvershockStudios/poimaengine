#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run an authored, fixed-tick pickup with a measured socket transfer."""

import argparse
import json
from pathlib import Path
from uuid import uuid4


class Pickup:
    """Drive an existing runtime. The caller owns the action schedule and session."""

    def __init__(self, rpc, session_id, recipe):
        self.rpc, self.session_id, self.recipe = rpc, session_id, recipe

    def call(self, method, **params):
        return self.rpc(method, dict(session_id=self.session_id, **params))

    def guard(self):
        status = self.rpc('runtime.status', {})
        return dict(expected_tick=status['tick'],
                    expected_structure_revision=status['structure_revision'])

    def seek(self, action_tick, open_amount):
        """Commit a pose and advance one runtime tick, including on a return."""
        if type(action_tick) is not int or action_tick < 0:
            raise ValueError('action_tick must be a nonnegative integer')
        if type(open_amount) not in (int, float) or not 0 <= open_amount <= 1:
            raise ValueError('open_amount must be between zero and one')
        grip = self.recipe['opening']
        arm = dict(entity=self.recipe['rig'], clip=self.recipe['clip'],
                   time=action_tick / 60, playing=False, loop=False, speed=1)
        fingers = dict(arm, layer=grip['slot'], clip=grip['clip'],
                       time=grip['seconds'] * open_amount, weight=1)
        return self.call('runtime.step', request_id=uuid4().hex, ticks=1,
                         animations=[arm, fingers], **self.guard())

    def transfer(self, *, place=False):
        """Change owner on the committed pose and keep the item's world frame."""
        recipe = self.recipe
        anchor = recipe['rest'] if place else recipe['socket']
        contact = recipe['place_contact'] if place else recipe['pickup_contact']
        return self.call('runtime.attachment.apply', request_id=uuid4().hex,
                         commands=[dict(entity=recipe['item'], anchor=anchor,
                                        mode='keep_world', contact=contact)], **self.guard())

    def samples(self):
        guard = self.guard()
        return self.call('runtime.observe', tick=guard['expected_tick'],
                         structure_revision=guard['expected_structure_revision'],
                         ids=[self.recipe[key] for key in ('rig', 'socket', 'item')],
                         entity_fields=['world_matrix', 'animation'])


def run(pickup, sequence):
    """Replay explicit seek, pick and place events and return their receipts."""
    events = []
    for event in sequence:
        command = event['command']
        if command == 'seek':
            result = pickup.seek(event['action_tick'], event['open_amount'])
        elif command in ('pick', 'place'):
            result = pickup.transfer(place=command == 'place')
        else:
            raise ValueError(f'Unsupported pickup command: {command}')
        events.append(dict(event=event, receipt=result, observation=pickup.samples()))
    return events


def main():
    from poima_client import WorldClient

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', required=True)
    parser.add_argument('--world', required=True, help='Path in the native executable’s platform format')
    parser.add_argument('--recipe', type=Path, required=True)
    parser.add_argument('--trace', type=Path, required=True)
    args = parser.parse_args()
    recipe = json.loads(args.recipe.read_text(encoding='utf-8'))
    session = uuid4().hex
    with WorldClient.open(args.binary, args.world, trace_directory=args.trace) as engine:
        revision = engine.inspect()['revision']
        engine.call('runtime.start', dict(session_id=session, revision=revision))
        pickup = Pickup(engine.call, session, recipe)
        try:
            observations = run(pickup, recipe['sequence'])
        finally:
            pickup.call('runtime.stop')
    print(json.dumps(observations, indent=2))


if __name__ == '__main__':
    main()
