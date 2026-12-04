# Involute spur gear outline (no Fusion imports, host-tested by test_gear.py).
import math

PRESSURE_ANGLE = math.radians(20.0)


def _inv(a):
    return math.tan(a) - a


def spur_profile(teeth, module, clearance=0.1, flank_pts=8, arc_pts=3):
    """Closed CCW outline in mm around (0, 0). clearance thins every flank by that much (printing backlash)."""
    rp = module * teeth / 2
    rb = rp * math.cos(PRESSURE_ANGLE)
    ra, rf = rp + module, rp - 1.25 * module
    half = math.pi / (2 * teeth) - clearance / rp          # half tooth angle at the pitch circle
    r0 = max(rb, rf)

    def theta(r):                                         # half tooth angle at radius r on the involute
        return half + _inv(PRESSURE_ANGLE) - _inv(math.acos(rb / max(r, rb)))

    flank = [r0 + (ra - r0) * k / (flank_pts - 1) for k in range(flank_pts)]
    pts = []
    for i in range(teeth):
        c = 2 * math.pi * i / teeth
        side = []
        if rf < rb:
            side.append((rf, theta(rb)))
        side += [(r, theta(r)) for r in flank]
        for r, t in side:                                 # rising flank
            pts.append((r * math.cos(c - t), r * math.sin(c - t)))
        ta = theta(ra)
        for k in range(1, arc_pts):                       # tip arc
            a = c - ta + 2 * ta * k / arc_pts
            pts.append((ra * math.cos(a), ra * math.sin(a)))
        for r, t in reversed(side):                       # falling flank
            pts.append((r * math.cos(c + t), r * math.sin(c + t)))
        tr = side[0][1]
        nxt = c + 2 * math.pi / teeth
        for k in range(1, arc_pts):                       # root arc to the next tooth
            a = c + tr + (nxt - tr - (c + tr)) * k / arc_pts
            pts.append((rf * math.cos(a), rf * math.sin(a)))
    return pts
