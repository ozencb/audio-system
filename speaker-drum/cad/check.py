# Read-only checks for the drum speaker (Fusion design "speaker-drum"). Run via Fusion: exec this file, then main().
import math
import adsk.core
import adsk.fusion

AX, AY = 325.0, 65.0
PRINTED = ('DRM_Plinth', 'DRM_Chamber', 'DRM_Bay', 'DRM_Tray', 'DRM_Shell', 'DRM_Top')
BAF_Z1, TUBE_TOP = 47.5, 183.5                     # keep in sync with build.py
DISH_FLOOR = TUBE_TOP + 2.0
# overlaps that are intended (tool, tool) -> reason
EXPECTED = {frozenset(('DRM_Tray', 'REF_DRM_EC11')): 'nut seat on tower roof',
            frozenset(('REF_DRM_EC11', 'REF_DRM_Knob')): 'knob on the shaft'}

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
    for n in PRINTED + ('REF_DRM_Driver', 'REF_DRM_Amp', 'REF_DRM_EC11', 'REF_DRM_Rod'):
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
    above = ec.maxPoint.z * 10 - DISH_FLOOR
    check('EC11 shaft above dish floor', '%.1f' % above, 9 <= above <= 16, '9-16')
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
    for n in ('DRM_Bay', 'DRM_Tray', 'REF_DRM_EC11', 'REF_DRM_Knob'):
        d = mm.measureMinimumDistance(body('DRM_Top'), body(n)).value * 10
        check('top plate gap to ' + n, '%.2f' % d, d >= 0.45, '>= 0.45')
    for name, ang, want in (('key rib in plate groove', 90.0, True), ('no rib elsewhere', 270.0, False)):
        probe = tb.createCylinderOrCone(adsk.core.Point3D.create(AX / 10, (AY + 98.0) / 10 if ang == 90 else (AY - 98.0) / 10, (TUBE_TOP + 0.5) / 10), 0.04,
                                        adsk.core.Point3D.create(AX / 10, (AY + 98.0) / 10 if ang == 90 else (AY - 98.0) / 10, (TUBE_TOP + 2.5) / 10), 0.04)
        tb.booleanOperation(probe, tb.copy(body('DRM_Top')), adsk.fusion.BooleanTypes.IntersectionBooleanType)
        hit = probe.volume > 0
        check(name, hit, hit == want, str(want))
    ecb = ec.minPoint.z * 10                            # EC11 is pushed up into the tower from below the tray
    ob = adsk.core.OrientedBoundingBox3D.create(adsk.core.Point3D.create(AX / 10, AY / 10, (ecb + 130) / 20),
                                                adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0),
                                                1.34, 1.64, (ecb - 130) / 10)   # 11.7 body + pins at y -7.5 / +7.0
    path = tb.createBox(ob)
    tb.booleanOperation(path, tb.copy(body('DRM_Tray')), adsk.fusion.BooleanTypes.IntersectionBooleanType)
    check('EC11 fits in from below the tray', '%.1f mm3' % (path.volume * 1000), path.volume * 1000 < 0.01, '0')
    rod = body('REF_DRM_Rod').boundingBox
    check('rod top at dish surface', '%.1f' % (rod.maxPoint.z * 10), DISH_FLOOR < rod.maxPoint.z * 10 < DISH_FLOOR + 2.5, 'dish z')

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
