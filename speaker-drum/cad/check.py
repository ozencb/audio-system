# Read-only checks for the drum speaker (Fusion design "speaker-drum"). Run via Fusion: exec this file, then main().
import math
import adsk.core
import adsk.fusion

AX, AY = 325.0, 65.0
PRINTED = ('DRM_Plinth', 'DRM_Chamber', 'DRM_Bay', 'DRM_Tray', 'DRM_Shell', 'DRM_Top', 'DRM_Knob', 'DRM_Hub', 'DRM_EC11Gear')
MOVING = ('DRM_Knob', 'DRM_Hub', 'REF_DRM_Lens', 'REF_DRM_LED', 'REF_DRM_Bearing')   # go down with a press
STROKE, KNOB_GEAR_FACE = 3.0, 6.0                  # keep in sync with build.py
MXS, MX_ANGLES, MX_R = ('REF_DRM_MX', 'REF_DRM_MX2'), (90.0, 270.0), 17.0   # two MX switches, opposite across the hub
EC11_XY = (24.0 * math.cos(math.radians(-35)), 24.0 * math.sin(math.radians(-35)))
STOP_Z = 160.0                                     # hub up-stop rod (along x)
BAF_Z1, TUBE_TOP = 47.5, 183.5                     # keep in sync with build.py
DISH_FLOOR = TUBE_TOP + 2.0
DISH_SPH_R = (60.0 ** 2 + 5.0 ** 2) / (2 * 5.0)
KNOB_TOP = DISH_FLOOR + DISH_SPH_R - math.sqrt(DISH_SPH_R ** 2 - 22.0 ** 2)   # flush with the dish at r 22
CHAMBER_CM3 = 346.5669                              # DRM_Chamber with the 73.8 driver holes (2026-12-05): change only on purpose
# overlaps that are intended (tool, tool) -> reason
EXPECTED = {frozenset(('DRM_Tray', 'REF_DRM_EC11')): 'nut seat on tower roof',
            frozenset(('DRM_Knob', 'REF_DRM_Bearing')): 'bearing pressed into the knob',
            frozenset(('DRM_EC11Gear', 'REF_DRM_EC11')): 'gear pressed onto the knurl'}

app = adsk.core.Application.get()
design = adsk.fusion.Design.cast(app.activeProduct)
root = design.rootComponent
tb = adsk.fusion.TemporaryBRepManager.get()
results = []


def check(name, value, ok, limit):
    results.append(ok)
    print('%-34s %10s  %-18s %s' % (name, value, limit, 'PASS' if ok else 'FAIL'))


def body(n):
    return root.bRepBodies.itemByName(n)


def cyl(r, z0, z1):
    return tb.createCylinderOrCone(adsk.core.Point3D.create(AX / 10, AY / 10, z0 / 10), r / 10,
                                   adsk.core.Point3D.create(AX / 10, AY / 10, z1 / 10), r / 10)


def main():
    bodies = [b for b in root.bRepBodies if b.name.startswith(('DRM_', 'REF_DRM_'))]
    names = {b.name for b in bodies}
    for n in PRINTED + ('REF_DRM_Driver', 'REF_DRM_Amp', 'REF_DRM_EC11', 'REF_DRM_Lens', 'REF_DRM_Bearing') + MXS + ('REF_DRM_StopRod',):
        check('present ' + n, n in names, n in names, 'yes')

    for n in PRINTED:
        bb = body(n).boundingBox
        dims = [(bb.maxPoint.x - bb.minPoint.x) * 10, (bb.maxPoint.y - bb.minPoint.y) * 10,
                (bb.maxPoint.z - bb.minPoint.z) * 10]
        check('fits 256 ' + n, '%.0fx%.0fx%.0f' % tuple(dims), max(dims) < 256, '< 256')

    sh = body('DRM_Shell').boundingBox
    check('shell OD', '%.1f' % ((sh.maxPoint.x - sh.minPoint.x) * 10), abs((sh.maxPoint.x - sh.minPoint.x) * 10 - 200) < 0.2, '200')
    top_z = body('DRM_Top').boundingBox.maxPoint.z * 10
    check('overall height (top face)', '%.1f' % top_z, 175 <= top_z <= 195, '175-195')   # 190.5 since the 10 mm driver drop

    top = body('DRM_Chamber').boundingBox.maxPoint.z * 10
    void = cyl(94, BAF_Z1, top)
    for n in ('DRM_Chamber', 'REF_DRM_Driver'):
        tb.booleanOperation(void, tb.copy(body(n)), adsk.fusion.BooleanTypes.DifferenceBooleanType)
    gross = cyl(94, BAF_Z1, top)
    tb.booleanOperation(gross, tb.copy(body('DRM_Chamber')), adsk.fusion.BooleanTypes.DifferenceBooleanType)
    check('chamber gross L', '%.2f' % (gross.volume / 1000), 2.45 <= gross.volume / 1000 <= 2.60, '2.45-2.60')
    # REF driver is a solid cylinder (real basket is open, ~0.1 L less), so this net is pessimistic
    check('chamber net L (solid REF drv)', '%.2f' % (void.volume / 1000), 2.15 <= void.volume / 1000 <= 2.40, '2.15-2.40')

    band = cyl(100, 9, 36)
    tb.booleanOperation(band, cyl(97.5, 8, 37), adsk.fusion.BooleanTypes.DifferenceBooleanType)
    full = band.volume
    cut = tb.copy(band)
    tb.booleanOperation(cut, tb.copy(body('DRM_Shell')), adsk.fusion.BooleanTypes.IntersectionBooleanType)
    win = 44 * 2.5 * 26 / 1000  # back window (cm3) is open but not grille
    open_pct = (1 - cut.volume / (full - win)) * 100
    check('exit band open area %', '%.1f' % open_pct, open_pct >= 35, '>= 35')

    mm = app.measureManager
    for n in ('DRM_Chamber', 'DRM_Bay', 'DRM_Tray'):
        d = mm.measureMinimumDistance(body('DRM_Shell'), body(n)).value * 10
        check('shell gap to ' + n, '%.2f' % d, d >= 0.45, '>= 0.45')
    pl = body('DRM_Plinth').boundingBox
    check('plinth inside shell wall', '%.1f' % (pl.maxPoint.x * 10 - AX), pl.maxPoint.x * 10 - AX <= 97.0, '<= 97.0')
    check('shell hem = plinth underside', '%.1f/%.1f' % (sh.minPoint.z * 10, pl.minPoint.z * 10), abs(sh.minPoint.z - pl.minPoint.z) < 0.01, 'equal')
    for n in ('DRM_Tray', 'REF_DRM_EC11', 'REF_DRM_LED'):
        d = mm.measureMinimumDistance(body('REF_DRM_Amp'), body(n)).value * 10
        check('amp clearance to ' + n, '%.2f' % d, d >= 0 if n == 'DRM_Tray' else d >= 5, '>= 5' if n != 'DRM_Tray' else '>= 0')
    ec = body('REF_DRM_EC11').boundingBox
    below = TUBE_TOP - ec.maxPoint.z * 10
    check('EC11 shaft under the top plate', '%.1f' % below, below >= 0.5, '>= 0.5')
    holes = sorted({(round((f.geometry.origin.x * 10 - AX), 2), round((f.geometry.origin.y * 10 - AY), 2))
                    for f in body('DRM_Chamber').faces if f.geometry.surfaceType == adsk.core.SurfaceTypes.CylinderSurfaceType
                    and abs(f.geometry.radius * 20 - 5.2) < 0.01})   # M4 insert holes
    side = max(x for x, y in holes) - min(x for x, y in holes) if len(holes) == 4 else 0
    check('driver holes 73.8 square (c-c)', '%d holes %.2f' % (len(holes), side), len(holes) == 4 and abs(side - 73.8) < 0.05, '4 x 73.8')
    vol = body('DRM_Chamber').volume
    check('chamber unchanged since print', '%.4f' % vol, abs(vol - CHAMBER_CM3) < 0.001, '%.4f' % CHAMBER_CM3)
    seat = tb.copy(body('DRM_Top'))                    # plate underside away from the screw bosses
    tb.booleanOperation(seat, cyl(80, TUBE_TOP - 20, TUBE_TOP + 20), adsk.fusion.BooleanTypes.IntersectionBooleanType)
    tp = seat.boundingBox
    check('top plate seated on tube', '%.1f/%.1f' % (tp.minPoint.z * 10, TUBE_TOP), abs(tp.minPoint.z * 10 - TUBE_TOP) < 0.01, '%.1f' % TUBE_TOP)
    for g in (30.0, 150.0, 270.0):                     # top screws: plate underside 0.3 above the tube tab
        pr = tb.createCylinderOrCone(adsk.core.Point3D.create((AX + 93.5 * math.cos(math.radians(g)) + 2.5 * math.cos(math.radians(g + 90))) / 10,
                                                              (AY + 93.5 * math.sin(math.radians(g)) + 2.5 * math.sin(math.radians(g + 90))) / 10, (TUBE_TOP - 12) / 10), 0.05,
                                     adsk.core.Point3D.create((AX + 93.5 * math.cos(math.radians(g)) + 2.5 * math.cos(math.radians(g + 90))) / 10,
                                                              (AY + 93.5 * math.sin(math.radians(g)) + 2.5 * math.sin(math.radians(g + 90))) / 10, (TUBE_TOP + 3) / 10), 0.05)
        t = tb.copy(pr)
        tb.booleanOperation(t, tb.copy(body('DRM_Shell')), adsk.fusion.BooleanTypes.IntersectionBooleanType)
        b = tb.copy(pr)
        tb.booleanOperation(b, tb.copy(body('DRM_Top')), adsk.fusion.BooleanTypes.IntersectionBooleanType)
        gap = (b.boundingBox.minPoint.z - t.boundingBox.maxPoint.z) * 10 if t.volume > 0 and b.volume > 0 else -1
        check('top screw %d plate/tab gap' % g, '%.2f' % gap, 0.2 <= gap <= 0.4, '0.3')
    for n in ('DRM_Bay', 'DRM_Tray', 'REF_DRM_EC11'):
        d = mm.measureMinimumDistance(body('DRM_Top'), body(n)).value * 10
        check('top plate gap to ' + n, '%.2f' % d, d >= 0.45, '>= 0.45')
    for name, ang, want in (('key rib in plate groove', 90.0, True), ('no rib elsewhere', 270.0, False)):
        probe = tb.createCylinderOrCone(adsk.core.Point3D.create(AX / 10, (AY + 98.0) / 10 if ang == 90 else (AY - 98.0) / 10, (TUBE_TOP + 0.5) / 10), 0.04,
                                        adsk.core.Point3D.create(AX / 10, (AY + 98.0) / 10 if ang == 90 else (AY - 98.0) / 10, (TUBE_TOP + 2.5) / 10), 0.04)
        tb.booleanOperation(probe, tb.copy(body('DRM_Top')), adsk.fusion.BooleanTypes.IntersectionBooleanType)
        hit = probe.volume > 0
        check(name, hit, hit == want, str(want))
    def column_below(bb, top, grow=0.1):               # material of the tray in the part's footprint, from below the tray up to top
        ob = adsk.core.OrientedBoundingBox3D.create(
            adsk.core.Point3D.create((bb.minPoint.x + bb.maxPoint.x) / 2, (bb.minPoint.y + bb.maxPoint.y) / 2, (top / 10 + 13) / 2),
            adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0),
            bb.maxPoint.x - bb.minPoint.x + grow / 5, bb.maxPoint.y - bb.minPoint.y + grow / 5, top / 10 - 13)
        path = tb.createBox(ob)
        tb.booleanOperation(path, tb.copy(body('DRM_Tray')), adsk.fusion.BooleanTypes.IntersectionBooleanType)
        return path.volume * 1000
    v = column_below(ec, ec.minPoint.z * 10 + 10.0)    # EC11 is pushed up into its tower from below: body + pins
    check('EC11 fits in from below the tray', '%.1f mm3' % v, v < 0.01, '0')
    def obox(cx, cy, cz, ang, lr, lt, h):              # mm, box along (radial at ang, tangential, z)
        a = math.radians(ang)
        return tb.createBox(adsk.core.OrientedBoundingBox3D.create(
            adsk.core.Point3D.create((AX + cx) / 10, (AY + cy) / 10, cz / 10), adsk.core.Vector3D.create(math.cos(a), math.sin(a), 0),
            adsk.core.Vector3D.create(-math.sin(a), math.cos(a), 0), lr / 10, lt / 10, h / 10))

    def tray_in(tool):
        tb.booleanOperation(tool, tb.copy(body('DRM_Tray')), adsk.fusion.BooleanTypes.IntersectionBooleanType)
        return tool.volume * 1000
    floor_z = body('DRM_Tray').boundingBox.minPoint.z * 10
    for n, ang in zip(MXS, MX_ANGLES):
        mx = body(n)
        mxb = mx.boundingBox
        lower = tb.copy(mx)                             # 14 x 14 housing + pins under the plate: column must be clear
        tb.booleanOperation(lower, tb.createBox(adsk.core.OrientedBoundingBox3D.create(
            adsk.core.Point3D.create((mxb.minPoint.x + mxb.maxPoint.x) / 2, (mxb.minPoint.y + mxb.maxPoint.y) / 2, mxb.minPoint.z + 0.415),
            adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0), 3, 3, 0.83)), adsk.fusion.BooleanTypes.IntersectionBooleanType)
        v = column_below(lower.boundingBox, mxb.minPoint.z * 10 + 8.3, 0.0)
        check(n + ' fits (housing column)', '%.1f mm3' % v, v < 0.01, '0')
        d = mm.measureMinimumDistance(body('REF_DRM_Amp'), mx).value * 10
        check('amp clearance to ' + n, '%.2f' % d, d >= 2.0, '>= 2')
        v = tray_in(obox(MX_R * math.cos(math.radians(ang)), MX_R * math.sin(math.radians(ang)), floor_z + 5, ang, 0.1, 13.9, 0.1)
                    ) + tray_in(obox((MX_R + 8.5) * math.cos(math.radians(ang)), (MX_R + 8.5) * math.sin(math.radians(ang)), floor_z + 5, ang, 4, 7.8, 0.2))
        check(n + ' wire slot >= 8 wide', '%.1f mm3' % v, v < 0.01, '0')
    v = tray_in(obox(EC11_XY[0], EC11_XY[1] - 11, floor_z + 5, 0, 11.8, 2, 0.2))
    check('EC11 wire slot >= 12 wide', '%.1f mm3' % v, v < 0.01, '0')
    knob, hub, eg = body('DRM_Knob'), body('DRM_Hub'), body('DRM_EC11Gear')
    kb, gb, hb, tr = knob.boundingBox, eg.boundingBox, hub.boundingBox, body('DRM_Tray').boundingBox
    kt = kb.maxPoint.z * 10
    check('knob top flush with dish', '%.2f' % kt, abs(kt - KNOB_TOP) < 0.3, '%.2f +-0.3' % KNOB_TOP)
    d = mm.measureMinimumDistance(knob, body('DRM_Top')).value * 10
    check('knob/plate radial gap', '%.2f' % d, 0.4 <= d <= 0.6, '0.4-0.6')
    d = mm.measureMinimumDistance(hub, body('DRM_Tray')).value * 10
    check('hub/sleeve radial gap', '%.2f' % d, 0.15 <= d <= 0.25, '0.15-0.25')
    top, floor = tr.maxPoint.z * 10, tr.minPoint.z * 10   # sleeve + floor bore both guide the hub
    eng = min(top - max(hb.minPoint.z * 10 - s, floor) for s in (0, STROKE))
    mu = eng / 44.0                                     # edge press at r 22 vs MX reaction at r 17 (+22): locks if mu >= L / 44
    check('hub no-jam friction limit', '%.2f' % mu, mu >= 0.5, '>= 0.5')
    gap = hb.minPoint.z * 10 - STROKE - (body('DRM_Bay').boundingBox.minPoint.z * 10 + 4.0)
    check('LED wires under the pressed hub', '%.1f' % gap, gap >= 1.8, '>= 1.8')
    for n in MXS:                                       # MX cut-out, FDM holes print ~0.1 small
        mxb = body(n).boundingBox
        probe = tb.createBox(adsk.core.OrientedBoundingBox3D.create(
            adsk.core.Point3D.create((mxb.minPoint.x + mxb.maxPoint.x) / 2, (mxb.minPoint.y + mxb.maxPoint.y) / 2, mxb.minPoint.z + 0.415),
            adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0), 1.41, 1.41, 0.83))
        v = tray_in(probe)
        check(n + ' cut-out >= 14.1', '%.1f mm3' % v, v < 0.01, '0')
    c = lambda b: ((b.minPoint.x + b.maxPoint.x) * 5, (b.minPoint.y + b.maxPoint.y) * 5)
    cd = math.dist(c(kb), c(gb))
    check('gear centre distance', '%.2f' % cd, abs(cd - 24) < 0.01, '24')
    k0 = kb.minPoint.z * 10
    ov = min(min(k0 + KNOB_GEAR_FACE - s, gb.maxPoint.z * 10) - max(k0 - s, gb.minPoint.z * 10) for s in (0, STROKE))
    check('gear face overlap over the stroke', '%.1f' % ov, ov >= 3, '>= 3')
    for n in MXS:
        d = mm.measureMinimumDistance(hub, body(n)).value * 10
        check('hub arm rests on ' + n, '%.2f' % d, d < 0.05, '0')
    rod = body('REF_DRM_StopRod')
    for up, want in ((0.2, False), (0.5, True)):        # rod stops the hub rising: free at +0.2, blocked by +0.5
        h = tb.copy(hub)
        mv = adsk.core.Matrix3D.create()
        mv.translation = adsk.core.Vector3D.create(0, 0, up / 10)
        tb.transform(h, mv)
        tb.booleanOperation(h, tb.copy(rod), adsk.fusion.BooleanTypes.IntersectionBooleanType)
        check('hub up-stop at +%.1f' % up, 'hit' if h.volume > 0 else 'free', (h.volume > 0) == want, 'hit' if want else 'free')
    rb = rod.boundingBox
    v = tray_in(obox((rb.maxPoint.x * 10 - AX) + 20, 0, STOP_Z, 0, 40, 3.2, 3.2))
    check('stop rod goes in from +x', '%.1f mm3' % v, v < 0.01, '0')
    fixed = [b for b in root.bRepBodies if b.name.startswith(('DRM_', 'REF_DRM_')) and b.name not in MOVING and b.name not in MXS]
    mv = adsk.core.Matrix3D.create()
    mv.translation = adsk.core.Vector3D.create(0, 0, -STROKE / 10)
    hit = 0.0
    for n in MOVING:
        m = tb.copy(body(n))
        tb.transform(m, mv)
        for f in fixed:
            t = tb.copy(m)
            tb.booleanOperation(t, tb.copy(f), adsk.fusion.BooleanTypes.IntersectionBooleanType)
            if frozenset((n, f.name)) not in EXPECTED:
                hit += t.volume * 1000
    check('pressed %.0f mm: no collisions' % STROKE, '%.1f mm3' % hit, hit < 0.5, '< 0.5')
    bb = body('REF_DRM_Bearing').boundingBox            # 608 goes into the knob from below: nothing of the knob under it
    path = tb.createCylinderOrCone(adsk.core.Point3D.create(AX / 10, AY / 10, kb.minPoint.z - 0.1), 1.095,
                                   adsk.core.Point3D.create(AX / 10, AY / 10, bb.minPoint.z), 1.095)   # press-fit bore
    tb.booleanOperation(path, tb.copy(knob), adsk.fusion.BooleanTypes.IntersectionBooleanType)
    check('bearing goes in from below', '%.1f mm3' % (path.volume * 1000), path.volume * 1000 < 0.01, '0')
    lens = body('REF_DRM_Lens').boundingBox.maxPoint.z * 10
    check('lens top flush with knob top', '%.2f' % lens, abs(lens - KNOB_TOP) < 0.05, '%.2f' % KNOB_TOP)

    col = adsk.core.ObjectCollection.create()
    for b in bodies:
        col.add(b)
    ii = design.createInterferenceInput(col)
    ii.areCoincidentFacesIncluded = False
    res = design.analyzeInterference(ii)
    bad = []
    for r in res:
        pair = frozenset((r.entityOne.name, r.entityTwo.name))
        vol = r.interferenceBody.volume * 1000
        if pair in EXPECTED or vol < 0.5:
            continue
        bad.append('%s/%s %.1f mm3' % (r.entityOne.name, r.entityTwo.name, vol))
    for b in bad:
        print('   interference', b)
    check('interference (unexpected)', len(bad), not bad, '0')

    fails = results.count(False)
    print('ALL PASS' if not fails else '%d FAIL' % fails)
