# SPDX-License-Identifier: Apache-2.0
"""Opt-in outgoing walk rate before a walk-to-idle crossfade on a fitted rig."""


def knight_stop_writes(rig, observed, *, moving, walk, idle, walk_rate, blend_ticks=16, outgoing_rate_scale=0):
    """Return the animation fields for one runtime.step from committed playback.

    Invoke only while this policy owns the base walk/idle clock. Supply the
    movement decision for the upcoming tick and a positive fitted walk rate.
    These clips are expected to be playing loops. Supply an outgoing rate
    scale in [0, 1) for a slower moving source; zero holds the phase.
    """
    if not 0 <= outgoing_rate_scale < 1:
        raise ValueError('Outgoing walk rate scale must be in [0, 1)')
    outgoing_rate = walk_rate * outgoing_rate_scale
    current_clip = observed["clip"]
    if moving and current_clip == walk:
        if observed["speed"] != walk_rate:
            return {"animation_rates": [{"entity": rig, "speed": walk_rate}]}
        return {}
    if not moving and current_clip == walk and observed["speed"] != outgoing_rate:
        return {"animation_rates": [{"entity": rig, "speed": outgoing_rate}]}

    next_clip = walk if moving else idle
    if current_clip == next_clip:
        return {}
    return {"animations": [{
        "entity": rig, "clip": next_clip, "time": 0,
        "speed": walk_rate if moving else 1, "loop": True, "playing": True,
        "blend_ticks": blend_ticks,
    }]}
