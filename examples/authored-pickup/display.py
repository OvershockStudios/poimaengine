# SPDX-License-Identifier: Apache-2.0
"""Build a solid display face behind each rectangular handle contact patch."""

import math


def pad_box(triangles, *, depth=.018, inset=.0005):
    """Fit a box to an X-aligned rectangle with a positive-Y contact face."""
    a, b, c = triangles[0]
    x = [c[i] - b[i] for i in range(3)]
    tangent = [b[i] - a[i] for i in range(3)]
    width = math.hypot(*x)
    length = math.hypot(*tangent)
    if min(width, length) <= 0 or x[0] <= 0 or math.hypot(*x[1:]) > 1e-7 or abs(tangent[0]) > 1e-7:
        raise ValueError('Display pad requires an X-aligned rectangle')
    expected = tuple(a[i] + x[i] for i in range(3))
    fourth = next((v for v in triangles[1] if v not in triangles[0]), None)
    if fourth is None or math.dist(fourth, expected) > 1e-7 or any(v not in (a, c, fourth) for v in triangles[1]):
        raise ValueError('Display pad requires two matching rectangle triangles')
    normal = [0, tangent[2] / length, -tangent[1] / length]
    if normal[1] <= 0 or depth <= 0 or inset <= 0:
        raise ValueError('Display pad requires a positive-Y face, depth and inset')
    angle = math.atan2(normal[2], normal[1]) / 2
    center = [(a[i] + c[i]) / 2 - normal[i] * (depth / 2 + inset) for i in range(3)]
    return dict(position=center, rotation=[math.sin(angle), 0, 0, math.cos(angle)],
                scale=[width, depth, length]), normal
