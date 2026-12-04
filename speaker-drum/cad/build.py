# Drum speaker generator for the Fusion design "speaker-drum".
# Run through Fusion (MCP/script): exec this file, then main(parts) with parts from PARTS (None = all).
# Deletes and rebuilds the DRM_* / REF_DRM_* base features. All sizes in mm, z from the table, coordinates
# relative to the drum axis (AX, AY). +y = back (power panel), -y = front.
import math
import adsk.core
import adsk.fusion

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
DRV_CUT_R, DRV_HOLE = 47.5, 35.0                   # REF_Driver_FSF041 / box drv_cut, drv_holesq / 2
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
EC11_PANEL = TUBE_TOP - 7.5                         # EC11 mounting face = tower roof underside; roof +0..+2, bushing +0..+7
EC11_SHAFT_L = 20.0                                 # datasheet L (20K9): shaft top above the mounting face
LED_Z = EC11_PANEL - 7                              # LED flange bottom; rod sits on the LED dome
PIPE = (33.8, -9.1)                                  # 35 from the axis at 345 deg (right of the knob)
PIPE_D, PIPE_HOLE_D, LED_BODY_D = 3.0, 3.2, 5.2        # acrylic light pipe; 5 mm LED body bore (box speaker)
KNOB_D, KNOB_H, KNOB_KNURL = 44.0, 13.0, 104        # user: wider + shorter (assumed until the real knob is chosen)
KNOB_DIMPLE = (13.0, 6.0, 4.0, 300.0)               # centre radius, face radius, depth, angle
JACK = (-13.0, 22.0)                                # (x, z) on the back panel
TOGGLE = (9.0, 22.0)                                # switch turned 90 deg (lever moves sideways): body clears the driver
PANEL_Y = 75.0                                      # panel wall 75-77, pocket outward from 77; switch stick flush with the shell
JACK_HOLE_D, TOGGLE_HOLE_D, TOGGLE_STICK = 12.0, 12.2, 15.0   # box speaker parts (rear panel / hanger holes)
# box speaker -> tray mapping (box coords of the point that lands on the axis)
BOX_CX, BOX_CY, BOX_PLATE_Z = 86.0, 59.0, 40.0

APPEARANCE = {'DRM_Shell': 'Plastic - Matte (White)', 'DRM_Top': 'Plastic - Matte (White)', 'DRM_Plinth': 'Plastic - Matte (Gray)',
              'DRM_Chamber': 'Plastic - Matte (Gray)', 'DRM_Bay': 'Plastic - Matte (Gray)',
              'DRM_Tray': 'Plastic - Matte (Gray)',
              'REF_DRM_Knob': 'Coating - Black Oxide', 'REF_DRM_Rod': 'Acrylic (Clear)'}

PARTS = ('Plinth', 'Chamber', 'Bay', 'Tray', 'Shell', 'Ref')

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
    tower = S(box(-8.2, 8.2, -11, 11, TRAY_Z1 - 0.5, EC11_PANEL + 2),      # pins stick out to y -7.5 / +7.0
              box(-6.8, 6.8, -9.5, 9.5, TRAY_Z1, EC11_PANEL),
              box(-5, 5, -12, -9, TRAY_Z1, EC11_PANEL - 6),                 # wire slot (A/C/B side)
              cyl(3.6, EC11_PANEL - 1, EC11_PANEL + 3),
              box(-1.3, 1.3, 5.6, 7.0, EC11_PANEL - 0.1, EC11_PANEL + 1),  # reliefs for the 0.7 locating tabs
              box(-1.3, 1.3, -7.0, -5.6, EC11_PANEL - 0.1, EC11_PANEL + 1))
    col = S(cyl(5, TRAY_Z1 - 0.5, INSERT_Z0 - 0.5, PIPE),
            cyl(LED_BODY_D / 2, LED_Z, LED_Z + 8.6, PIPE), cyl(PIPE_HOLE_D / 2, LED_Z + 8, INSERT_Z0, PIPE),
            box(PIPE[0] - 2, PIPE[0] + 2, PIPE[1] - 6, PIPE[1], TRAY_Z1, LED_Z - 2))
    U(tray, tower, col)
    S(tray, cyl(3.05, TRAY_Z0 - 1, LED_Z + 1, PIPE))      # LED goes in from below; flange stops at the body bore
    S(tray, box(-6.8, 6.8, -9.5, 9.5, TRAY_Z0 - 1, TRAY_Z1 + 0.1))   # EC11 goes in from below: bushing up through the roof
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
    S(top, cyl(3.7, TUBE_TOP - 1, SH_TOP1 + 1), cyl(PIPE_HOLE_D / 2, TUBE_TOP - 1, SH_TOP1 + 1, PIPE))
    for g in GROOVES:                                          # pilot holes, plate stays flat underneath
        S(top, cyl(TOP_PILOT[0] / 2, TUBE_TOP - 1, TUBE_TOP + TOP_PILOT[1], polar(TOP_SCREW_R, g)))
    return top


def make_knob():  # bought aluminium knob, knurled side, finger dimple (size assumed until measured)
    r = KNOB_D / 2
    z0 = dish_z(r) + 0.7
    z1 = z0 + KNOB_H
    k = cyl(r, z0, z1)
    S(k, S(cyl(r + 1, z1 - 0.6, z1 + 1),
           tb.createCylinderOrCone(P(0, 0, z1 - 0.6), r / 10, P(0, 0, z1 + 1), (r - 1.6) / 10)))
    for i in range(KNOB_KNURL):
        S(k, cyl(0.45, z0 - 1, z1 + 1, polar(r + 0.15, 360.0 * i / KNOB_KNURL)))
    R = (KNOB_DIMPLE[1] ** 2 + KNOB_DIMPLE[2] ** 2) / (2 * KNOB_DIMPLE[2])
    dx, dy = polar(KNOB_DIMPLE[0], KNOB_DIMPLE[3])
    S(k, tb.createSphere(P(dx, dy, z1 + R - KNOB_DIMPLE[2]), R / 10))
    S(k, cyl(3.05, z0 - 1, z0 + 12))
    return k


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
    out['REF_DRM_EC11'] = ec
    out['REF_DRM_Knob'] = make_knob()
    out['REF_DRM_LED'] = U(cyl(2.9, LED_Z, LED_Z + 1, PIPE), cyl(2.5, LED_Z + 1, LED_Z + 8.6, PIPE))
    out['REF_DRM_Rod'] = cyl(PIPE_D / 2, LED_Z + 8.8, dish_z(math.hypot(*PIPE)), PIPE)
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
          'Shell': make_shell, 'Ref': make_ref}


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
