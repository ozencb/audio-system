# Drum speaker generator for the Fusion design "speaker-drum".
# Run through Fusion (MCP/script): exec this file, then main(parts) with parts from PARTS (None = all).
# Deletes and rebuilds the DRM_* / REF_DRM_* base features. All sizes in mm, z from the table, coordinates
# relative to the drum axis (AX, AY). +y = back (power panel), -y = front.
import math
import os
import sys
import adsk.core
import adsk.fusion

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib  # noqa: E402
import gear  # noqa: E402
importlib.reload(gear)                                # Fusion keeps modules loaded between runs
spur_profile = gear.spur_profile

AX, AY = 325.0, 65.0

# shell
SH_R, SH_T, SH_Z0 = 100.0, 2.5, 3.0
TONGUE = (97.5, 98.5, 3.0)                          # tube tongue r0, r1, height; glued in the plate groove
SEAM_CH = 1.0                                       # 45 deg chamfer on both sides of the joint -> V shadow line
KEY_ANGLE, KEY_W = 90.0, 6.0                        # notch in the tongue / rib in the groove: top plate fits one way
HOLE_D, HOLE_COLS, HOLE_Z0, HOLE_PITCH_Z, HOLE_ROWS = 2.05, 213, 9.0, 3.0, 57
STRIPE_COLS = 3                                     # solid vertical stripes: hole columns left out at each GROOVES angle
WIN_X, WIN_Z0, WIN_Z1 = 22.0, 9.0, 35.0          # back window (power panel)
TAB_R0, TAB_W, TAB_Z0, TAB_Z1 = 91.5, 14.0, 7.0, 15.0
TOP_SCREW_R, TOP_TAB_R0, TOP_PILOT = 93.5, 89.7, (2.5, 5.0)   # top plate: M3 self-tapping from below through a tube tab
GROOVES = (30.0, 150.0, 270.0)                     # shell tab channels through the core
GROOVE_R0, GROOVE_W = 90.5, 16.0
# core
CORE_R = 97.0
PL_R, PL_Z0, PL_Z1 = 96.0, 3.0, 7.0
CONE_R, CONE_TOP = 30.0, 28.0
DRV_DROP, CONE_GAP = 10.0, 3.5                      # driver front 10 below the baffle (measured), gap to the cone tip
BAF_Z0 = CONE_TOP + CONE_GAP + DRV_DROP             # everything above is stacked on the baffle
BAF_Z1 = BAF_Z0 + 6
CH_RI, CH_Z1 = 94.0, BAF_Z0 + 98
DRV_CUT_R, DRV_HOLE = 47.5, 36.9                   # FSF041 frame holes: 73.8 square c-c (104.4 diagonal), as in the box speaker Body
BAY_Z1 = CH_Z1 + 4
TRAY_R, TRAY_Z0, TRAY_Z1 = 93.0, BAY_Z1 + 3, BAY_Z1 + 7
TUBE_TOP = CH_Z1 + 44                               # drum tube / top plate joint
SH_TOP1 = TUBE_TOP + 7
BAY_TOP = TUBE_TOP - 0.5
CONDUIT = (0.0, 70.0)
DRV_WIRE = (0.0, -60.0)
STRUTS = (210.0, 330.0)
STRUT_R = 86.0
SPINE_SCREWS = ((-29.0, 72.0), (29.0, 72.0))
JOINT_R, JOINTS = 89.0, (45.0, 135.0, 225.0, 315.0)
POSTS_POLAR = ((86.0, -60.0), (86.0, -120.0), (86.0, 100.0), (86.0, 20.0))
TRAY_WIRE_HOLES = ((-6.0, 74.0), (0.0, -60.0))
INS_M3, INS_M4, CLR_M3, CB_M3 = 3.8, 5.2, 3.4, 6.5     # heat-set insert holes: tight, pick from the testfit ladders
FOOT_D, FOOT_H = 16.0, 3.0                          # silicone bumper feet
# controls
# top plate: one piece, printed flat side down / dish up, glued onto the drum tube
EDGE_CH = 2.5                                       # 45 deg chamfer on the outer top edge
DISH_R, DISH_DEPTH = 60.0, 5.0                      # concave centre dish radius, sag at the centre
INSERT_Z0 = TUBE_TOP                                # plate underside
DISH_SPH_R = (DISH_R ** 2 + DISH_DEPTH ** 2) / (2 * DISH_DEPTH)
DISH_FLOOR = SH_TOP1 - DISH_DEPTH
# knob on a 608ZZ, LED fixed in the centre, press = MX switch, turn = EC11 via a 2:1 gear
KNOB_D, KNOB_CAP, STROKE = 44.0, 3.0, 3.0           # cap diameter / thickness, press stroke to the hard stop
KNOB_TOP = DISH_FLOOR + DISH_SPH_R - math.sqrt(DISH_SPH_R ** 2 - (KNOB_D / 2) ** 2)   # flush with the dish at the rim
BRG = (8.0, 22.0, 7.0)                              # 608ZZ bore, OD, width
BRG_Z1 = KNOB_TOP - KNOB_CAP                        # bearing top = cap underside
BRG_Z0 = BRG_Z1 - BRG[2]
GEAR_M, KNOB_T, EC11_T = 1.0, 32, 16                # module, teeth: centre distance 24
KNOB_GEAR = (BRG_Z0 - 2.0, BRG_Z0 + 4.0)            # knob gear face (rest), teeth around the bearing tube: pressed it clears the amp
EC11_GEAR = (KNOB_GEAR[0] - 1.0, KNOB_GEAR[0] + 4.0)   # overlaps the knob gear by 4 at rest and fully pressed
EC11_XY = (24.0 * math.cos(math.radians(-35)), 24.0 * math.sin(math.radians(-35)))   # front-right: MX pair takes +/-y
EC11_PANEL = EC11_GEAR[1] - 20.0                    # EC11 mounting face: shaft top flush with the gear, gear inside the 9 mm knurl
EC11_SHAFT_L = 20.0                                 # datasheet L (20K9): shaft top above the mounting face
MX_ANGLES, MX_R = (90.0, 270.0), 17.0               # two MX switches opposite across the hub: balanced lift, no tilt
MX_XYS = [(1.0 + MX_R * math.cos(math.radians(a)), MX_R * math.sin(math.radians(a))) for a in MX_ANGLES]   # +1 x: 2 mm from the amp
STOP_D, STOP_Z = 3.0, 160.0                         # hub up-stop: Ø3 steel rod along x through the sleeve and a hub slot
SLEEVE = (7.2, 9.0, KNOB_GEAR[0] - STROKE - 0.5)    # hub sleeve inner / outer radius, top z (clears the pressed knob gear)
HUB_GUIDE_Z0 = 148.5                                # hub guide bottom at rest: guided by sleeve + floor bore (no-jam L/44 >= 0.5),
                                                    # pressed it stays 2 above the bay floor for the LED wires
ARM = (KNOB_GEAR[0] - 1.2 - 3.0, KNOB_GEAR[0] - 1.2)   # hub arm onto the MX stem (moves with the knob)
MX_PLATE = ARM[0] - 11.6                            # MX plate top: stem top touches the arm at rest
LED_TOP = BRG_Z1 - 0.3                              # LED dome top, in the hub post
LED_Z = LED_TOP - 8.6                               # LED flange bottom
PIPE_D, PIPE_HOLE_D, LED_BODY_D = 3.0, 3.2, 5.2        # acrylic light pipe; 5 mm LED body bore (box speaker)
KNOB_DIMPLE = (13.0, 6.0, 1.5, 300.0)               # finger dimple in the knob cap: centre radius, face radius, depth, angle
JACK = (-13.0, 22.0)                                # (x, z) on the back panel
TOGGLE = (9.0, 22.0)                                # switch turned 90 deg (lever moves sideways): body clears the driver
PANEL_Y = 75.0                                      # panel wall 75-77, pocket outward from 77; switch stick flush with the shell
JACK_HOLE_D, TOGGLE_HOLE_D, TOGGLE_STICK = 12.0, 12.2, 15.0   # box speaker parts (rear panel / hanger holes)
# box speaker -> tray mapping (box coords of the point that lands on the axis)
BOX_CX, BOX_CY, BOX_PLATE_Z = 86.0, 59.0, 40.0

APPEARANCE = {'DRM_Shell': 'Plastic - Matte (White)', 'DRM_Top': 'Plastic - Matte (White)', 'DRM_Plinth': 'Plastic - Matte (Gray)',
              'DRM_Chamber': 'Plastic - Matte (Gray)', 'DRM_Bay': 'Plastic - Matte (Gray)',
              'DRM_Tray': 'Plastic - Matte (Gray)',
              'DRM_Knob': 'Plastic - Matte (Gray)', 'DRM_Hub': 'Plastic - Matte (Gray)',
              'DRM_EC11Gear': 'Plastic - Matte (Gray)', 'REF_DRM_Lens': 'Acrylic (Clear)'}

PARTS = ('Plinth', 'Chamber', 'Bay', 'Tray', 'Shell', 'Ref', 'Knob')

app = adsk.core.Application.get()
design = adsk.fusion.Design.cast(app.activeProduct)
root = design.rootComponent
tb = adsk.fusion.TemporaryBRepManager.get()
UNION = adsk.fusion.BooleanTypes.UnionBooleanType
DIFF = adsk.fusion.BooleanTypes.DifferenceBooleanType
INTER = adsk.fusion.BooleanTypes.IntersectionBooleanType


def P(x, y, z):  # relative mm -> world cm
    return adsk.core.Point3D.create((AX + x) / 10, (AY + y) / 10, z / 10)


def polar(r, deg):
    return (r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)))


def cyl(r, z0, z1, xy=(0.0, 0.0)):
    return tb.createCylinderOrCone(P(xy[0], xy[1], z0), r / 10, P(xy[0], xy[1], z1), r / 10)


def rod(r, a, b):  # cylinder between two relative 3D points
    return tb.createCylinderOrCone(P(*a), r / 10, P(*b), r / 10)


def box(x0, x1, y0, y1, z0, z1, rot=0.0):
    """Box given in a frame rotated by rot degrees about the axis (x = radial when rot is a polar angle)."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    ob = adsk.core.OrientedBoundingBox3D.create(
        P(mx * c - my * s, mx * s + my * c, (z0 + z1) / 2),
        adsk.core.Vector3D.create(c, s, 0), adsk.core.Vector3D.create(-s, c, 0),
        (x1 - x0) / 10, (y1 - y0) / 10, (z1 - z0) / 10)
    return tb.createBox(ob)


def box_abs(x0, x1, y0, y1, z0, z1):  # absolute world mm, axis aligned
    ob = adsk.core.OrientedBoundingBox3D.create(
        adsk.core.Point3D.create((x0 + x1) / 20, (y0 + y1) / 20, (z0 + z1) / 20),
        adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0),
        (x1 - x0) / 10, (y1 - y0) / 10, (z1 - z0) / 10)
    return tb.createBox(ob)


def U(a, *bs):
    for b in bs:
        tb.booleanOperation(a, b, UNION)
    return a


def S(a, *bs):
    for b in bs:
        tb.booleanOperation(a, b, DIFF)
    return a


def I(a, b):
    tb.booleanOperation(a, b, INTER)
    return a


def xform(body, rows):  # rows: 3x4 in mm (translation in mm)
    m = adsk.core.Matrix3D.create()
    flat = []
    for r in rows:
        flat += [r[0], r[1], r[2], r[3] / 10]
    m.setWithArray(flat + [0, 0, 0, 1])
    tb.transform(body, m)
    return body


# box speaker plate (flip about y): x_w = -x_b + (BOX_CX + AX), y_w = y_b - BOX_CY + AY, z_w = -z_b + (BOX_PLATE_Z + TRAY_Z1)
TRAY_M = ((-1, 0, 0, BOX_CX + AX), (0, 1, 0, AY - BOX_CY), (0, 0, -1, BOX_PLATE_Z + TRAY_Z1))
# box driver (front at y 4.5, facing -y, axis x 100 / z 122) -> facing down; frame is 6.5 thick, its back on the baffle
DRV_M = ((1, 0, 0, AX - 100), (0, 0, -1, 122 + AY), (0, 1, 0, BAF_Z0 - 6.5 - 4.5))


def prism(pts_xy, z0, z1, xy=(0.0, 0.0)):
    """Temporary body: closed outline (mm, relative to xy) extruded from z0 to z1. Sketch + extrude, copied, then deleted."""
    sk = root.sketches.add(root.xYConstructionPlane)
    sk.isComputeDeferred = True
    lines = sk.sketchCurves.sketchLines
    q = [adsk.core.Point3D.create((AX + xy[0] + x) / 10, (AY + xy[1] + y) / 10, 0) for x, y in pts_xy]
    first = prev = lines.addByTwoPoints(q[0], q[1])
    for pt in q[2:]:
        prev = lines.addByTwoPoints(prev.endSketchPoint, pt)
    lines.addByTwoPoints(prev.endSketchPoint, first.startSketchPoint)
    sk.isComputeDeferred = False
    ext = root.features.extrudeFeatures
    inp = ext.createInput(sk.profiles.item(0), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    inp.setDistanceExtent(False, adsk.core.ValueInput.createByReal((z1 - z0) / 10))
    inp.startExtent = adsk.fusion.OffsetStartDefinition.create(adsk.core.ValueInput.createByReal(z0 / 10))
    f = ext.add(inp)
    body = tb.copy(f.bodies.item(0))
    f.deleteMe()
    sk.deleteMe()
    return body


def box_copy(name, rows):  # SRC_* = frozen copies of speaker-doc bodies (hidden, base feature SRC_Box)
    return xform(tb.copy(root.bRepBodies.itemByName('SRC_' + name)), rows)


def groove_cut(z0, z1, r0=GROOVE_R0, w=GROOVE_W):
    return [box(r0, 101, -w / 2, w / 2, z0, z1, g) for g in GROOVES]


# ---------------------------------------------------------------- parts
def make_plinth():
    pl = cyl(PL_R, PL_Z0, PL_Z1)
    U(pl, tb.createCylinderOrCone(P(0, 0, PL_Z1), CONE_R / 10, P(0, 0, CONE_TOP), 0.05))
    spine = I(box(-34, 34, 62, 100, PL_Z1, BAF_Z0), cyl(PL_R, PL_Z1 - 1, BAF_Z0 + 1))
    S(spine, box(-21, 21, PANEL_Y + 2, 100, WIN_Z0, BAF_Z0 + 1))          # pocket, open to the baffle
    S(spine, box(-24, 24, 62, PANEL_Y, PL_Z1, BAF_Z0 + 1))                # wire cavity (jack + switch), open to the conduit
    S(spine, rod(JACK_HOLE_D / 2, (JACK[0], PANEL_Y - 1, JACK[1]), (JACK[0], PANEL_Y + 3, JACK[1])))
    S(spine, rod(TOGGLE_HOLE_D / 2, (TOGGLE[0], PANEL_Y - 1, TOGGLE[1]), (TOGGLE[0], PANEL_Y + 3, TOGGLE[1])))
    U(pl, spine)
    for a in STRUTS:
        U(pl, cyl(7, PL_Z1, BAF_Z0, polar(STRUT_R, a)))
    for p in [polar(STRUT_R, a) for a in STRUTS] + list(SPINE_SCREWS):
        S(pl, cyl(CLR_M3 / 2, PL_Z0 - 1, BAF_Z0 + 1, p), cyl(CB_M3 / 2, PL_Z0 - 1, BAF_Z0 - 6, p))
    for g in GROOVES:
        p = polar(TAB_R0 + 3, g)
        S(pl, cyl(CLR_M3 / 2, PL_Z0 - 1, PL_Z1 + 1, p), cyl(CB_M3 / 2, PL_Z0 - 1, PL_Z0 + 2, p))
    return {'DRM_Plinth': pl}


def make_chamber():
    ch = cyl(CORE_R, BAF_Z0, CH_Z1)
    void = cyl(CH_RI, BAF_Z1, CH_Z1 + 1)
    S(void, *[box(GROOVE_R0 - 2, 101, -GROOVE_W / 2 - 2, GROOVE_W / 2 + 2, BAF_Z0, CH_Z1 + 2, g) for g in GROOVES])
    S(ch, void)
    for sx in (-DRV_HOLE, DRV_HOLE):
        for sy in (-DRV_HOLE, DRV_HOLE):
            U(ch, cyl(6, BAF_Z1 - 1, BAF_Z1 + 6, (sx, sy)))
    pl_screws = [polar(STRUT_R, a) for a in STRUTS] + list(SPINE_SCREWS)
    for p in pl_screws:
        U(ch, cyl(5, BAF_Z1 - 1, BAF_Z1 + 6, p))
    for a in JOINTS:
        U(ch, cyl(5.5, BAF_Z1 - 1, CH_Z1, polar(JOINT_R, a)))   # 5.5: overlaps the wall (5 was tangent -> non-manifold)
    U(ch, cyl(4.5, BAF_Z1 - 1, CH_Z1, CONDUIT), box(-1.5, 1.5, CONDUIT[1] + 4, CH_RI + 1, BAF_Z1 - 1, CH_Z1))
    S(ch, cyl(DRV_CUT_R, BAF_Z0 - 1, BAF_Z1 + 7))
    for sx in (-DRV_HOLE, DRV_HOLE):
        for sy in (-DRV_HOLE, DRV_HOLE):
            S(ch, cyl(INS_M4 / 2, BAF_Z0 - 1, BAF_Z0 + 8, (sx, sy)))
    for p in pl_screws:
        S(ch, cyl(INS_M3 / 2, BAF_Z0 - 1, BAF_Z0 + 7, p))
    for a in JOINTS:
        S(ch, cyl(INS_M3 / 2, CH_Z1 - 8, CH_Z1 + 1, polar(JOINT_R, a)))
    S(ch, cyl(2.5, BAF_Z0 - 1, CH_Z1 + 1, CONDUIT))
    S(ch, *groove_cut(BAF_Z0 - 1, CH_Z1 + 1))
    return {'DRM_Chamber': ch}


def make_bay():
    bay = cyl(CORE_R, CH_Z1, BAY_Z1)
    wall = S(cyl(CORE_R, BAY_Z1 - 0.5, BAY_TOP), cyl(CH_RI, BAY_Z1 - 1, BAY_TOP + 1))
    for k in range(8):
        S(wall, box(CH_RI - 4, 101, -23, 23, BAY_Z1 + 4, BAY_TOP - 4, 22.5 + 45 * k))
    U(bay, wall)
    posts = [polar(*p) for p in POSTS_POLAR]
    for p in posts:
        U(bay, cyl(4.5, BAY_Z1 - 0.5, TRAY_Z0, p))
    S(bay, *groove_cut(CH_Z1 - 1, BAY_TOP + 1))
    for a in JOINTS:
        p = polar(JOINT_R, a)
        S(bay, cyl(CLR_M3 / 2, CH_Z1 - 1, BAY_Z1 + 1, p), cyl(CB_M3 / 2, BAY_Z1 - 2, BAY_Z1 + 1, p))
    S(bay, cyl(2.5, CH_Z1 - 1, BAY_Z1 + 1, CONDUIT), cyl(2.0, CH_Z1 - 1, BAY_Z1 + 1, DRV_WIRE))
    for p in posts:
        S(bay, cyl(INS_M3 / 2, TRAY_Z0 - 6, TRAY_Z0 + 1, p))
    return {'DRM_Bay': bay}


def make_tray():
    mp = tb.copy(root.bRepBodies.itemByName('SRC_MountPlate'))
    S(mp, box_abs(86.4, 200, 122, 131, 0, 39.9))       # old power switch / jack hangers
    S(mp, box_abs(58, 82, 30, 61, 0, 39.9))            # DRV8833 mounts (removed part)
    xform(mp, TRAY_M)
    tray = U(cyl(TRAY_R, TRAY_Z0, TRAY_Z1), I(mp, cyl(TRAY_R, TRAY_Z0 - 5, 200)))
    S(tray, *groove_cut(TRAY_Z0 - 1, 200, GROOVE_R0 - 1, GROOVE_W + 2))
    for p in [polar(*q) for q in POSTS_POLAR]:
        S(tray, cyl(CLR_M3 / 2, TRAY_Z0 - 1, TRAY_Z1 + 1, p))
    for p in TRAY_WIRE_HOLES:
        S(tray, cyl(4, TRAY_Z0 - 1, TRAY_Z1 + 1, p))
    ex, ey = EC11_XY                                     # EC11 tower: encoder pushed up from below, roof = mounting face
    m = EC11_PANEL
    tower = S(box(ex - 8.2, ex + 8.2, ey - 11, ey + 11, TRAY_Z1 - 0.5, m + 2),   # pins stick out to y -7.5 / +7.0
              box(ex - 6.8, ex + 6.8, ey - 9.5, ey + 9.5, TRAY_Z1, m),
              box(ex - 6, ex + 6, ey - 13, ey - 9, TRAY_Z0 - 1, TRAY_Z1 + 3),  # wire slot (A/C/B side, outward), through the floor
              cyl(3.6, m - 1, m + 3, EC11_XY),
              box(ex - 1.3, ex + 1.3, ey + 5.6, ey + 7.0, m - 0.1, m + 1),     # reliefs for the 0.7 locating tabs
              box(ex - 1.3, ex + 1.3, ey - 7.0, ey - 5.6, m - 0.1, m + 1))
    U(tray, tower)
    for (mx, my), a in zip(MX_XYS, MX_ANGLES):           # MX shelves: 14.1 plate cut-out, housing + pins below
        U(tray, S(box(mx - 9, mx + 9, my - 9, my + 9, TRAY_Z1 - 0.5, MX_PLATE),
                  box(mx - 7.6, mx + 7.6, my - 7.6, my + 7.6, TRAY_Z1, MX_PLATE - 1.5),
                  box(mx - 7.05, mx + 7.05, my - 7.05, my + 7.05, MX_PLATE - 2, MX_PLATE + 1)))   # 14.1: FDM holes print small
    sleeve = ring(SLEEVE[0], SLEEVE[1], TRAY_Z1 - 0.5, SLEEVE[2])
    for a in MX_ANGLES:                                   # arm slots
        S(sleeve, box(SLEEVE[0] - 1, SLEEVE[1] + 1, -3.5, 3.5, ARM[0] - STROKE - 0.5, SLEEVE[2] + 1, a))
    U(tray, sleeve)
    S(tray, box(ex - 6.8, ex + 6.8, ey - 9.5, ey + 9.5, TRAY_Z0 - 1, m),             # encoder goes in from below
         cyl(SLEEVE[0], TRAY_Z0 - 1, SLEEVE[2] + 1),                                    # hub guide (passes the floor when pressed)
         rod(STOP_D / 2 + 0.05, (-SLEEVE[1] - 1, 0, STOP_Z), (SLEEVE[1] + 1, 0, STOP_Z)))   # stop rod, inserted from +x
    for (mx, my), a in zip(MX_XYS, MX_ANGLES):
        S(tray, box(mx - 7.6, mx + 7.6, my - 7.6, my + 7.6, TRAY_Z0 - 1, MX_PLATE - 1.5),   # MX housing + pins
             box(MX_R + 6, MX_R + 11, -4, 4, TRAY_Z0 - 1, TRAY_Z1 + 3, a))                  # wire slot, outward, through the floor
    for x0, x1 in ((18.5, 25.7), (58.3, 65.5)):          # box strap screw posts: ESP32 is glued to the rails
        S(tray, box(x0, x1, 2.5, 11.5, TRAY_Z1, TRAY_Z1 + 16))
    for x0, x1 in ((18.5, 33.5), (50.5, 65.5)):
        S(tray, box(x0, x1, 2.5, 11.5, TRAY_Z1 + 12.5, TRAY_Z1 + 16))
    return {'DRM_Tray': tray}


def ring(r0, r1, z0, z1):
    return S(cyl(r1, z0, z1), cyl(r0, z0 - 1, z1 + 1))


def stripe_cols():
    out = set()
    for g in GROOVES:
        c0 = round(g / 360.0 * HOLE_COLS)
        out |= {(c0 + d) % HOLE_COLS for d in range(-(STRIPE_COLS // 2), STRIPE_COLS - STRIPE_COLS // 2)}
    return out


def make_shell(cols=HOLE_COLS):
    sh = ring(SH_R - SH_T, SH_R, SH_Z0, TUBE_TOP)
    skip = stripe_cols()
    for c in range(cols):
        if c in skip:
            continue
        a = 360.0 * c / HOLE_COLS
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        tool = None
        for rI in range(HOLE_ROWS):
            z = HOLE_Z0 + rI * HOLE_PITCH_Z
            x = SH_R * ca
            if sa > 0 and abs(x) < WIN_X + 2.5 and WIN_Z0 - 2.5 < z < WIN_Z1 + 2.5:
                continue
            h = rod(HOLE_D / 2, (96.8 * ca, 96.8 * sa, z), (100.5 * ca, 100.5 * sa, z))
            tool = h if tool is None else U(tool, h)
        if tool is not None:
            S(sh, tool)
    S(sh, box(-WIN_X, WIN_X, SH_R - SH_T - 1, SH_R + 1, WIN_Z0, WIN_Z1))
    U(sh, S(ring(TONGUE[0], TONGUE[1], TUBE_TOP - 0.5, TUBE_TOP + TONGUE[2]),
            box(TONGUE[0] - 1, TONGUE[1] + 1, -KEY_W / 2, KEY_W / 2, TUBE_TOP, TUBE_TOP + TONGUE[2] + 1, KEY_ANGLE)))
    S(sh, S(cyl(SH_R + 1, TUBE_TOP - SEAM_CH, TUBE_TOP + 0.01),       # seam chamfer, 45 deg
            tb.createCylinderOrCone(P(0, 0, TUBE_TOP - SEAM_CH), SH_R / 10,
                                    P(0, 0, TUBE_TOP), (SH_R - SEAM_CH) / 10)))
    k = 1 / math.sqrt(2)
    for g in GROOVES:
        tab = box(TAB_R0, SH_R - SH_T + 0.1, -TAB_W / 2, TAB_W / 2, TAB_Z0, TAB_Z1 + (SH_R - SH_T - TAB_R0), g)
        c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
        u, z = TAB_R0 + 3 - 10 * k, TAB_Z1 + 3 + 10 * k       # cut above the 45 deg line (u - TAB_R0) = (z - TAB_Z1)
        ob = adsk.core.OrientedBoundingBox3D.create(
            P(u * c, u * s, z), adsk.core.Vector3D.create(c * k, s * k, k),
            adsk.core.Vector3D.create(-s, c, 0), 4.0, 2.0, 2.0)
        S(tab, tb.createBox(ob))
        S(tab, cyl(INS_M3 / 2, TAB_Z0 - 1, TAB_Z0 + 7, polar(TAB_R0 + 3, g)))
        U(sh, tab)
    for g in GROOVES:                                         # top tabs under the plate, 45 deg underside (prints upright)
        z1 = TUBE_TOP - 0.3                                    # 0.3 gap: the plate seats on the tube rim, the screw clamps
        z0 = z1 - 4
        d = SH_R - SH_T - TOP_TAB_R0
        tab = box(TOP_TAB_R0, SH_R - SH_T + 0.1, -TAB_W / 2, TAB_W / 2, z0 - d, z1, g)
        c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
        u, z = TOP_TAB_R0 + d / 2 - 10 * k, z0 - d / 2 - 10 * k   # remove below the line from (TOP_TAB_R0, z0) down to the wall
        ob = adsk.core.OrientedBoundingBox3D.create(
            P(u * c, u * s, z), adsk.core.Vector3D.create(c * k, s * k, -k),
            adsk.core.Vector3D.create(-s, c, 0), 40.0, 2.0 * TAB_W, 2.0)
        S(tab, tb.createBox(ob))
        p = polar(TOP_SCREW_R, g)
        S(tab, cyl(CLR_M3 / 2, z0 - d - 1, z1 + 1, p), cyl(CB_M3 / 2, z0 - d - 1, z0, p))
        U(sh, tab)
    return {'DRM_Shell': sh, 'DRM_Top': make_top()}


def dish_z(r):  # dish surface height at radius r
    return DISH_FLOOR + DISH_SPH_R - math.sqrt(DISH_SPH_R ** 2 - r ** 2)


def make_top():
    top = cyl(SH_R, TUBE_TOP, SH_TOP1)
    S(top, S(cyl(SH_R + 1, SH_TOP1 - EDGE_CH, SH_TOP1 + 1),
             tb.createCylinderOrCone(P(0, 0, SH_TOP1 - EDGE_CH), SH_R / 10,
                                     P(0, 0, SH_TOP1 + 1), (SH_R - EDGE_CH - 1) / 10)))
    S(top, S(cyl(SH_R + 1, TUBE_TOP - 1, TUBE_TOP + SEAM_CH),            # seam chamfer, 45 deg
             tb.createCylinderOrCone(P(0, 0, TUBE_TOP - 1), (SH_R - SEAM_CH - 1) / 10,
                                     P(0, 0, TUBE_TOP + SEAM_CH), SH_R / 10)))
    S(top, S(ring(TONGUE[0] - 0.15, TONGUE[1] + 0.15, TUBE_TOP - 1, TUBE_TOP + TONGUE[2] + 0.3),
             box(TONGUE[0] - 1, TONGUE[1] + 1, -(KEY_W - 0.4) / 2, (KEY_W - 0.4) / 2, TUBE_TOP - 2, SH_TOP1, KEY_ANGLE)))
    S(top, tb.createSphere(P(0, 0, DISH_FLOOR + DISH_SPH_R), DISH_SPH_R / 10))
    S(top, cyl(KNOB_D / 2 + 0.5, TUBE_TOP - 1, SH_TOP1 + 1))                       # knob well, 0.5 around the cap
    for g in GROOVES:                                          # pilot holes, plate stays flat underneath
        S(top, cyl(TOP_PILOT[0] / 2, TUBE_TOP - 1, TUBE_TOP + TOP_PILOT[1], polar(TOP_SCREW_R, g)))
    return top


def rotated(pts, deg):
    c, n = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [(x * c - y * n, x * n + y * c) for x, y in pts]


def make_knob_set():  # printed knob on a 608ZZ, non-rotating hub (LED inside, presses the MX), EC11 gear
    r, z1 = KNOB_D / 2, KNOB_TOP
    knob = cyl(r, z1 - KNOB_CAP, z1)
    S(knob, S(cyl(r + 1, z1 - 0.6, z1 + 1),                                            # top edge chamfer
              tb.createCylinderOrCone(P(0, 0, z1 - 0.6), r / 10, P(0, 0, z1 + 1), (r - 1.6) / 10)))
    R = (KNOB_DIMPLE[1] ** 2 + KNOB_DIMPLE[2] ** 2) / (2 * KNOB_DIMPLE[2])
    dx, dy = polar(KNOB_DIMPLE[0], KNOB_DIMPLE[3])
    S(knob, tb.createSphere(P(dx, dy, z1 + R - KNOB_DIMPLE[2]), R / 10))
    U(knob, ring(BRG[1] / 2 - 0.025, 13.0, BRG_Z0, BRG_Z1 + 0.1))                      # bearing tube, press fit
    U(knob, S(prism(rotated(spur_profile(KNOB_T, GEAR_M), math.degrees(math.atan2(EC11_XY[1], EC11_XY[0]))),
                    KNOB_GEAR[0], KNOB_GEAR[1]),                                                   # tooth faces the EC11
              cyl(BRG[1] / 2 - 0.025, KNOB_GEAR[0] - 1, KNOB_GEAR[1] + 1)))              # bearing pressed in from below
    S(knob, cyl(7.0, BRG_Z1 - 0.1, BRG_Z1 + 0.6),                                      # clear of the inner race
         cyl(PIPE_HOLE_D / 2, BRG_Z1 - 1, z1 + 1))                                      # lens
    hub = U(cyl(BRG[0] / 2 - 0.025, BRG_Z0, BRG_Z1),                                    # post through the inner race
            cyl(5.5, BRG_Z0 - 0.5, BRG_Z0),                                             # shoulder under the inner race
            cyl(SLEEVE[0] - 0.2, HUB_GUIDE_Z0, BRG_Z0 - 0.5),                           # guide, 0.2 in the sleeve
            *[box(5.0, 19.5, -3.0, 3.0, ARM[0], ARM[1], a) for a in MX_ANGLES])        # arms onto the MX stems (anti-rotation in the slots)
    slot_top = STOP_Z + STOP_D / 2 + STROKE + 0.3
    S(hub, cyl(LED_BODY_D / 2, LED_Z + 1, BRG_Z1 + 1), cyl(3.05, HUB_GUIDE_Z0 - 1, LED_Z + 1),   # LED glued in, wires down
         cyl(4.5, HUB_GUIDE_Z0 - 1, slot_top + 1),                                       # wires pass both sides of the stop rod
         box(-8, 8, -STOP_D / 2 - 0.2, STOP_D / 2 + 0.2, STOP_Z - STOP_D / 2 - 0.3, slot_top))   # rod slot: 0.3 up, full stroke down
    gear = S(prism(rotated(spur_profile(EC11_T, GEAR_M), math.degrees(math.atan2(-EC11_XY[1], -EC11_XY[0])) - 180.0 / EC11_T),
                   EC11_GEAR[0], EC11_GEAR[1], EC11_XY),
             cyl(2.95, EC11_GEAR[0] - 1, EC11_GEAR[1] + 1, EC11_XY))                    # gap faces the knob; press on the knurl
    return {'DRM_Knob': knob, 'DRM_Hub': hub, 'DRM_EC11Gear': gear}


def make_ref():
    out = {'REF_DRM_Driver': U(box_copy('REF_Driver_FSF041', DRV_M),           # + surround/cap to the measured 10
                               cyl(53, BAF_Z0 - DRV_DROP, BAF_Z0 - 6.5))}
    for src, dst in (('REF_ESP32S3_DevKitC', 'ESP32'), ('REF_PCM5102A', 'DAC'),
                     ('REF_Amp_XH-M542', 'Amp'), ('REF_Buck_MP1584', 'Buck')):
        out['REF_DRM_' + dst] = box_copy(src, TRAY_M)
    m, bot = EC11_PANEL, EC11_PANEL - 6.5               # EC11 datasheet: 11.7 x 12 body, 6.5 deep, M7 bushing 7, knurled shaft L
    ec = U(box(-5.85, 5.85, -6, 6, bot, m), cyl(3.5, m, m + 7), cyl(3, m + 7, m + EC11_SHAFT_L),
           cyl(5.5, m + 2, m + 4),                                                      # nut on the roof
           box(-1, 1, 6, 6.7, m, m + 0.7), box(-1, 1, -6.7, -6, m, m + 0.7))            # locating tabs
    for x, y in ((-5, -7.5), (0, -7.5), (5, -7.5), (-2.5, 7.0), (2.5, 7.0)):          # A C B / S1 S2, legs cut off
        e = 5.9 if y > 0 else -5.9                                                     # lug from the body edge to the pin
        U(ec, box(x - 0.45, x + 0.45, y - 0.15, y + 0.15, bot - 3.5, bot + 0.5),
              box(x - 0.45, x + 0.45, min(e, y), max(e, y), bot, bot + 0.5))
    out['REF_DRM_EC11'] = xform(ec, ((1, 0, 0, EC11_XY[0]), (0, 1, 0, EC11_XY[1]), (0, 0, 1, 0)))
    out['REF_DRM_LED'] = U(cyl(2.9, LED_Z, LED_Z + 1), cyl(2.5, LED_Z + 1, LED_TOP))
    out['REF_DRM_Lens'] = cyl(PIPE_D / 2, LED_TOP + 0.5, KNOB_TOP)                    # acrylic piece glued in the knob
    out['REF_DRM_Bearing'] = ring(BRG[0] / 2, BRG[1] / 2, BRG_Z0, BRG_Z1)
    mx = MX_PLATE
    for name, (x, y) in zip(('REF_DRM_MX', 'REF_DRM_MX2'), MX_XYS):
        out[name] = U(box(x - 6.95, x + 6.95, y - 6.95, y + 6.95, mx - 5, mx),   # 13.9 housing in the 14.1 cut-out
                      box(x - 7.8, x + 7.8, y - 7.8, y + 7.8, mx, mx + 6.6),
                      box(x - 2, x + 2, y - 2, y + 2, mx + 6.6, mx + 11.6),
                      cyl(0.75, mx - 8.3, mx - 5, (x - 3.81, y + 2.54)), cyl(0.75, mx - 8.3, mx - 5, (x + 2.54, y + 5.08)))
    out['REF_DRM_StopRod'] = rod(STOP_D / 2, (-SLEEVE[1], 0, STOP_Z), (SLEEVE[1], 0, STOP_Z))   # Ø3 steel, 18 long
    # box speaker jack / switch: body face (box y 123.7) against the panel's inner face
    out['REF_DRM_DCjack'] = box_copy('REF_DCjack', ((1, 0, 0, AX + JACK[0] - 160), (0, 1, 0, AY + PANEL_Y - 123.7),
                                                    (0, 0, 1, JACK[1] - 24)))
    tg = box_copy('REF_PowerSwitch', ((0, 0, 1, AX + TOGGLE[0] - 22), (0, 1, 0, AY + PANEL_Y - 123.7),   # turned 90 deg
                                      (-1, 0, 0, TOGGLE[1] + 98)))
    out['REF_DRM_Toggle'] = S(tg, box(-50, 50, PANEL_Y + 9.5 + TOGGLE_STICK, 120, 0, 60))   # bushing 9.5, stick
    for i, g in enumerate(GROOVES):
        out['REF_DRM_Foot%d' % (i + 1)] = cyl(FOOT_D / 2, PL_Z0 - FOOT_H, PL_Z0, polar(75, g))
    return out


MAKERS = {'Plinth': make_plinth, 'Chamber': make_chamber, 'Bay': make_bay, 'Tray': make_tray,
          'Shell': make_shell, 'Ref': make_ref, 'Knob': make_knob_set}


def delete_part(part):
    name = 'DRM_' + part
    for i in range(design.timeline.count - 1, -1, -1):
        it = design.timeline.item(i)
        if it.name == name:
            it.entity.deleteMe()


def add_part(part, bodies):
    bf = root.features.baseFeatures.add()
    bf.startEdit()
    for b in bodies.values():
        root.bRepBodies.add(b, bf)
    bf.finishEdit()
    bf.name = 'DRM_' + part
    for b, n in zip(bf.bodies, bodies.keys()):
        b.name = n


def apply_appearance():
    lib = app.materialLibraries.itemByName('Fusion Appearance Library')
    for n, a in APPEARANCE.items():
        b = root.bRepBodies.itemByName(n)
        if b:
            b.appearance = design.appearances.itemByName(a) or design.appearances.addByCopy(lib.appearances.itemByName(a), a)


def file_bodies():  # browser folders: Drum speaker / Drum printed, Drum speaker / Drum REF
    found = root.bodyGroups.itemByName('Drum speaker')  # returns a vector
    top = found[0] if len(found) else root.bodyGroups.add('Drum speaker', [])
    for g in [top.groups.item(i) for i in range(top.groups.count)]:
        if g.count == 0:  # emptied by the rebuild; Fusion no longer matches it by name
            g.deleteMe()
    subs = {top.groups.item(i).name: top.groups.item(i) for i in range(top.groups.count)}
    for sub in ('Drum printed', 'Drum REF'):
        if sub not in subs:
            subs[sub] = top.groups.add(sub, [])
            subs[sub].name = sub
    for b in root.bRepBodies:
        if b.name.startswith('REF_DRM_'):
            subs['Drum REF'].add(b)
        elif b.name.startswith('DRM_'):
            subs['Drum printed'].add(b)


def main(parts=None):
    for part in parts or PARTS:
        bodies = MAKERS[part]()
        delete_part(part)
        add_part(part, bodies)
    apply_appearance()
    file_bodies()
