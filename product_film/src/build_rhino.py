"""Write Product_Model.3dm: every primitive as a closed solid (Brep / capped Extrusion), one layer per part, mm units.
Usage: python3 build_rhino.py <out.3dm>"""
import sys, os, math
import rhino3dm as r
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import PARTS, MATS
m = r.File3dm(); m.Settings.ModelUnitSystem = r.UnitSystem.Millimeters
m.Settings.ModelAbsoluteTolerance = 0.01
mat_idx = {}
for name, (rgb, metal, rough, alpha) in MATS.items():
    mt = r.Material(); mt.Name = name; c = tuple(int(255 * min(1, v ** (1 / 2.2))) for v in rgb)
    mt.DiffuseColor = (*c, 255); mt.Transparency = 1 - alpha; mt.Shine = (1 - rough) * 255 if hasattr(mt, "Shine") else 0
    try:
        mt.ToPhysicallyBased(); pb = mt.PhysicallyBased; pb.BaseColor = (*rgb, 1.0); pb.Metallic = metal; pb.Roughness = rough; pb.Opacity = alpha
    except Exception as e: pass
    m.Materials.Add(mt); mat_idx[name] = len(m.Materials) - 1

def rrect_curve(sx, sy, rad, z):
    rad = min(rad, sx / 2 - 1e-3, sy / 2 - 1e-3)
    P = lambda x, y: r.Point3d(x, y, z)
    if rad <= 1e-6:
        return r.Polyline([P(-sx/2, -sy/2), P(sx/2, -sy/2), P(sx/2, sy/2), P(-sx/2, sy/2), P(-sx/2, -sy/2)]).ToPolylineCurve()
    pc = r.PolyCurve(); k = rad * (1 - math.sqrt(0.5))
    x, y = sx / 2, sy / 2
    corners = [((x - rad, -y), (x - k, -y + k), (x, -y + rad)), ((x, y - rad), (x - k, y - k), (x - rad, y)),
               ((-x + rad, y), (-x + k, y - k), (-x, y - rad)), ((-x, -y + rad), (-x + k, -y + k), (-x + rad, -y))]
    prev_end = corners[-1][2]
    for a, mid, b in corners:
        pc.Append(r.LineCurve(P(*prev_end), P(*a)))
        pc.Append(r.ArcCurve(r.Arc(P(*a), P(*mid), P(*b)))); prev_end = b
    return pc

count = 0
for p in PARTS:
    layer = r.Layer(); layer.Name = p["name"]
    first = next(q for q in p["prims"] if q["mat"] in MATS); rgb = MATS[first["mat"]][0]
    layer.Color = tuple(int(255 * min(1, v ** (1 / 2.2))) for v in rgb) + (255,)
    m.Layers.Add(layer); li = len(m.Layers) - 1
    for i, q in enumerate(p["prims"]):
        geo = None
        if q["t"] == "rbox":
            c, s = q["c"], q["s"]
            crv = rrect_curve(s[0], s[1], q["r"], 0.0)
            crv.Translate(r.Vector3d(c[0], c[1], c[2] - s[2] / 2))
            geo = r.Extrusion.Create(crv, s[2], True)
            if geo is None: raise RuntimeError("extrusion failed " + p["name"])
            bb = geo.GetBoundingBox(True)
            if abs(bb.Min.Z - (c[2] - s[2] / 2)) > 1e-6:      # extruded downwards -> flip direction
                geo = r.Extrusion.Create(crv, -s[2], True)
        elif q["t"] == "cyl":
            p0, p1 = r.Point3d(*q["p0"]), r.Point3d(*q["p1"]); ax = r.Vector3d(p1.X - p0.X, p1.Y - p0.Y, p1.Z - p0.Z)
            h = math.sqrt(ax.X ** 2 + ax.Y ** 2 + ax.Z ** 2)
            cy = r.Cylinder(r.Circle(r.Plane(p0, ax), q["r"]), h)
            geo = r.Brep.CreateFromCylinder(cy, True, True)
        elif q["t"] == "sph":
            geo = r.Brep.CreateFromSphere(r.Sphere(r.Point3d(*q["c"]), q["r"]))
        else:
            continue      # decals / display artwork live in the .blend / .glb as textures
        at = r.ObjectAttributes(); at.LayerIndex = li; at.Name = "%s_%02d_%s" % (p["name"], i, q["mat"])
        at.MaterialIndex = mat_idx[q["mat"]]; at.MaterialSource = r.ObjectMaterialSource.MaterialFromObject
        (m.Objects.AddExtrusion if isinstance(geo, r.Extrusion) else m.Objects.AddBrep)(geo, at); count += 1
m.Write(sys.argv[1], 7)
# verify by re-opening
f = r.File3dm.Read(sys.argv[1]); bb = None; solid = 0
for o in f.Objects:
    g = o.Geometry; b = g.GetBoundingBox(True); solid += int(bool(getattr(g, "IsSolid", False)) or (isinstance(g, r.Extrusion) and g.IsCappedAtBottom and g.IsCappedAtTop))
    bb = b if bb is None else r.BoundingBox.Union(bb, b)
print("3dm ok: objects", len(f.Objects), "solids", solid, "layers", len(f.Layers), "materials", len(f.Materials))
print("bbox mm", [round(v, 1) for v in (bb.Min.X, bb.Min.Y, bb.Min.Z, bb.Max.X, bb.Max.Y, bb.Max.Z)])
