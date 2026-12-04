# Save the active Fusion design to the cloud and export it into the repo:
#   <variant>/cad/<variant>.f3d  and  <variant>/print/*.3mf (per PRINTS below).
# The Fusion document name is the variant folder name. Run via Fusion: exec this file, then main(description).
import os
import zipfile

import adsk.core
import adsk.fusion

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 3mf file -> bodies. Model coordinates unless the variant is in AT_ORIGIN (moved to x,y,z >= 0).
# FLAT files are first rotated so the largest planar face lies on the bed.
# hs3-mixer knob_caps_x3.3mf is hand-made (not the WEDGE_Knob_* bodies) and is not exported.
PRINTS = {
    'speaker': {'body': ['Body'], 'mount_plate': ['MountPlate'], 'cover': ['Cover'], 'rear_panel': ['RearPanel'],
                'grille': ['Grille'], 'esp32_strap': ['ESP32_Strap'], 'key_prev': ['Key_Prev'],
                'key_play': ['Key_Play'], 'key_next': ['Key_Next'], 'knob': ['Knob']},
    'hs3-mixer': {'stand_active': ['WEDGE_Active'], 'stand_passive': ['WEDGE_Passive'],
                  'stand_lid': ['WEDGE_Active_Lid']},
    'speaker-drum': {'plinth': ['DRM_Plinth'], 'chamber': ['DRM_Chamber'], 'bay': ['DRM_Bay'],
                     'tray': ['DRM_Tray'], 'shell': ['DRM_Shell'], 'top': ['DRM_Top'],
                     'knob': ['DRM_Knob'], 'hub': ['DRM_Hub'], 'ec11_gear': ['DRM_EC11Gear']},
}
AT_ORIGIN = {'hs3-mixer'}
FLAT = {'stand_lid'}

app = adsk.core.Application.get()


def down_rotation(body):  # matrix turning the largest planar face's outward normal to -Z
    faces = [f for f in body.faces if f.geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType]
    f = max(faces, key=lambda f: f.area)
    n = f.evaluator.getNormalAtPoint(f.pointOnFace)[1]
    m = adsk.core.Matrix3D.create()
    m.setToRotateTo(n, adsk.core.Vector3D.create(0, 0, -1))
    return m


def mesh_mm(body, flat=False):
    calc = body.meshManager.createMeshCalculator()
    calc.setQuality(adsk.fusion.TriangleMeshQualityOptions.HighQualityTriangleMesh)
    m = calc.calculate()
    pts = m.nodeCoordinates
    if flat:
        rot = down_rotation(body)
        for p in pts:
            p.transformBy(rot)
    weld, verts, idx = {}, [], []
    for i in m.nodeIndices:  # faces are meshed separately: merge coincident nodes so the mesh is watertight
        p = pts[i]
        key = (round(p.x * 10, 4), round(p.y * 10, 4), round(p.z * 10, 4))
        if key not in weld:
            weld[key] = len(verts)
            verts.append(key)
        idx.append(weld[key])
    return verts, idx


def write_3mf(path, meshes, at_origin):
    verts, tris = [], []
    for v, idx in meshes:
        base = len(verts)
        verts += v
        tris += [(base + idx[i], base + idx[i + 1], base + idx[i + 2]) for i in range(0, len(idx), 3)]
    if at_origin:
        lo = [min(p[k] for p in verts) for k in range(3)]
        verts = [(p[0] - lo[0], p[1] - lo[1], p[2] - lo[2]) for p in verts]
    model = ['<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n<resources>\n'
             '<object id="1" type="model">\n<mesh>\n<vertices>\n']
    model += ['<vertex x="%.4f" y="%.4f" z="%.4f"/>\n' % p for p in verts]
    model.append('</vertices>\n<triangles>\n')
    model += ['<triangle v1="%d" v2="%d" v3="%d"/>\n' % t for t in tris]
    model.append('</triangles>\n</mesh>\n</object>\n</resources>\n<build>\n<item objectid="1"/>\n</build>\n</model>\n')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml',
                   '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/'
                   'package/2006/content-types"><Default Extension="rels" ContentType="application/'
                   'vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" '
                   'ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels',
                   '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/'
                   'package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" '
                   'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model', ''.join(model))


def main(description='', prints=None):
    doc = app.activeDocument
    variant = doc.dataFile.name if doc.dataFile else doc.name
    if variant not in PRINTS:
        raise ValueError('document %r is not one of %s' % (variant, sorted(PRINTS)))
    if doc.isModified:
        if not doc.save(description):
            raise RuntimeError('cloud save failed')
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent
    em = design.exportManager

    f3d = os.path.join(REPO, variant, 'cad', variant + '.f3d')
    os.makedirs(os.path.dirname(f3d), exist_ok=True)
    if not em.execute(em.createFusionArchiveExportOptions(f3d, root)):
        raise RuntimeError('f3d export failed')
    print('wrote', os.path.relpath(f3d, REPO))

    for name, bodies in PRINTS[variant].items():
        if prints is not None and name not in prints:
            continue
        found = [root.bRepBodies.itemByName(b) for b in bodies]
        missing = [b for b, f in zip(bodies, found) if not f]
        if missing:
            raise ValueError('%s: bodies not found: %s' % (name, missing))
        path = os.path.join(REPO, variant, 'print', name + '.3mf')
        write_3mf(path, [mesh_mm(b, name in FLAT) for b in found], variant in AT_ORIGIN)
        print('wrote', os.path.relpath(path, REPO))
