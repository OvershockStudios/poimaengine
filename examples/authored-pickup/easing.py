# SPDX-License-Identifier: Apache-2.0
"""Bake short acceleration and braking ramps into an authored hinge track."""


def eased_hinge_track(node, *, axis, keys, limits_deg, ramp_ticks=2):
    """Sample ordered (tick, degrees) markers at 60 Hz, preserving each marker."""
    if type(ramp_ticks) is not int or ramp_ticks < 1:
        raise ValueError('ramp_ticks must be a positive integer')
    if len(keys) < 2 or any(type(tick) is not int or tick < 0 for tick, _ in keys):
        raise ValueError('Provide at least two markers with nonnegative integer ticks')
    if keys[-1][0] - keys[0][0] >= 256 or keys[-1][0] > 216000:
        raise ValueError('The 60 Hz bake must fit 256 keys and the native clip time bound')
    samples = [dict(time=keys[0][0] / 60, degrees=keys[0][1])]
    for (start, a), (stop, b) in zip(keys, keys[1:]):
        span = stop - start
        if span < 2 * ramp_ticks:
            raise ValueError('Each marker interval must fit both ramps')
        for elapsed in range(1, span):
            if elapsed < ramp_ticks:
                distance = elapsed**2 / (2 * ramp_ticks)
            elif elapsed > span - ramp_ticks:
                remaining = span - elapsed
                distance = span - ramp_ticks - remaining**2 / (2 * ramp_ticks)
            else:
                distance = elapsed - ramp_ticks / 2
            degrees = a + (b-a) * distance / (span-ramp_ticks)
            samples.append(dict(time=(start+elapsed) / 60, degrees=degrees))
        samples.append(dict(time=stop / 60, degrees=b))
    return dict(node=node, hinge=dict(axis=axis, minimum_degrees=limits_deg[0],
                                      maximum_degrees=limits_deg[1]), keys=samples)
