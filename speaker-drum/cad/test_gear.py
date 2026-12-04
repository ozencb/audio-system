# Host test for gear.py: python3 -I speaker-drum/cad/test_gear.py
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gear import spur_profile  # noqa: E402


def radii(pts):
    return [math.hypot(x, y) for x, y in pts]


def area(pts):
    return sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts))) / 2


def tips(pts):
    r = radii(pts)
    hi = max(r)
    groups, on = 0, False
    for v in r + r[:1]:
        if v > hi - 0.05 and not on:
            groups += 1
        on = v > hi - 0.05
    return groups


p = spur_profile(32, 1.0)
assert abs(max(radii(p)) - 17.0) < 0.01, max(radii(p))
assert abs(min(radii(p)) - 14.75) < 0.01, min(radii(p))
assert tips(p) == 32, tips(p)
assert area(p) > 0
assert abs(max(radii(spur_profile(16, 1.0))) - 9.0) < 0.01
assert tips(spur_profile(16, 1.0)) == 16
print('OK')
