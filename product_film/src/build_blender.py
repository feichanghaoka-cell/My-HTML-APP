"""Build the full Blender scene (model, materials, lights, camera, animation) and export
Product_Animation.blend + Product_Model.glb + timings.json.
Usage: python3 build_blender.py <assets_dir> <output_dir>"""
import sys, os, math, json
import bpy, bmesh
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import PARTS, FPS, FRAMES

ASSETS, OUT = os.path.abspath(sys.argv[-2]), os.path.abspath(sys.argv[-1])
MM = 0.001
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS; scene.frame_start = 0; scene.frame_end = FRAMES - 1

# ------------------------------------------------------------------ easing
def smooth(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)
def smoother(t): t = max(0, min(1, t)); return t * t * t * (t * (t * 6 - 15) + 10)
def ease_out(t, p=3): t = max(0, min(1, t)); return 1 - (1 - t) ** p
def lerp(a, b, t): return a + (b - a) * t
def seg(f, f0, f1, e=smoother): return e((f - f0) / float(f1 - f0))

def fcurves_of(idb):
    act = idb.animation_data.action
    try: return list(act.fcurves)
    except AttributeError: pass
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags: out += list(cb.fcurves)
    return out

# ------------------------------------------------------------------ node helpers
def new_group(name, ins=(), outs=()):
    g = bpy.data.node_groups.new(name, "ShaderNodeTree")
    for n, t in ins: g.interface.new_socket(n, in_out="INPUT", socket_type=t)
    for n, t in outs: g.interface.new_socket(n, in_out="OUTPUT", socket_type=t)
    return g, g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput")

def N(tree, typ, **kw):
    n = tree.nodes.new(typ)
    for k, v in kw.items():
        if k in n.inputs.keys() if hasattr(n.inputs, "keys") else False: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n
def L(tree, a, b): tree.links.new(a, b)
def math_node(tree, op, a=None, b=None, clamp=False):
    n = tree.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: tree.links.new(v, n.inputs[i])
    return n.outputs[0]

# FX_CTRL: shared sweep control (world-Z sweep plane).  Value node "sweep" is keyframed.
g, gi, go = new_group("FX_CTRL", outs=[("Fac", "NodeSocketFloat"), ("Edge", "NodeSocketFloat")])
sweep = g.nodes.new("ShaderNodeValue"); sweep.name = "sweep"; sweep.outputs[0].default_value = -1.0
geo = g.nodes.new("ShaderNodeNewGeometry"); sep = g.nodes.new("ShaderNodeSeparateXYZ"); L(g, geo.outputs["Position"], sep.inputs[0])
d = math_node(g, "SUBTRACT", sweep.outputs[0], sep.outputs["Z"])
mr = g.nodes.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"
mr.inputs["From Min"].default_value = -0.008; mr.inputs["From Max"].default_value = 0.008
L(g, d, mr.inputs["Value"]); L(g, mr.outputs[0], go.inputs["Fac"])
ed = math_node(g, "SUBTRACT", 1.0, math_node(g, "DIVIDE", math_node(g, "ABSOLUTE", d), 0.005), clamp=True)
L(g, math_node(g, "POWER", ed, 2.0), go.inputs["Edge"])
FX_CTRL = g; SWEEP_SOCK = sweep.outputs[0]

# FX_MIX: real shader -> x-ray shader by sweep
g, gi, go = new_group("FX_MIX", ins=[("Shader", "NodeSocketShader")], outs=[("Shader", "NodeSocketShader")])
ctrl = g.nodes.new("ShaderNodeGroup"); ctrl.node_tree = FX_CTRL
lw = g.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
tr = g.nodes.new("ShaderNodeBsdfTransparent")
body = g.nodes.new("ShaderNodeBsdfPrincipled")
body.inputs["Base Color"].default_value = (0.012, 0.02, 0.035, 1); body.inputs["Roughness"].default_value = 0.35
body.inputs["Emission Color"].default_value = (0.25, 0.55, 1.0, 1)
L(g, math_node(g, "MULTIPLY", math_node(g, "POWER", lw.outputs["Facing"], 3.0), 0.5), body.inputs["Emission Strength"])
xmix = g.nodes.new("ShaderNodeMixShader")
L(g, math_node(g, "ADD", 0.05, math_node(g, "MULTIPLY", lw.outputs["Facing"], 0.30), clamp=True), xmix.inputs[0])
L(g, tr.outputs[0], xmix.inputs[1]); L(g, body.outputs[0], xmix.inputs[2])
m = g.nodes.new("ShaderNodeMixShader"); L(g, ctrl.outputs["Fac"], m.inputs[0]); L(g, gi.outputs[0], m.inputs[1]); L(g, xmix.outputs[0], m.inputs[2])
em = g.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.55, 0.8, 1.0, 1)
L(g, math_node(g, "MULTIPLY", ctrl.outputs["Edge"], 40.0), em.inputs["Strength"])
add = g.nodes.new("ShaderNodeAddShader"); L(g, m.outputs[0], add.inputs[0]); L(g, em.outputs[0], add.inputs[1]); L(g, add.outputs[0], go.inputs[0])
FX_MIX = g

# ------------------------------------------------------------------ materials
MATS = {}
def make_mat(name, base, metal=0.0, rough=0.5, alpha=1.0, **extra):
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    b = t.nodes.new("ShaderNodeBsdfPrincipled"); b.name = "BSDF"
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough; b.inputs["Alpha"].default_value = alpha
    for k, v in extra.items(): b.inputs[k].default_value = v
    fx = t.nodes.new("ShaderNodeGroup"); fx.node_tree = FX_MIX; fx.name = "FX"
    o = t.nodes.new("ShaderNodeOutputMaterial"); o.name = "OUT"
    L(t, b.outputs[0], fx.inputs[0]); L(t, fx.outputs[0], o.inputs[0])
    m.diffuse_color = (*base, alpha); m.metallic = metal; m.roughness = rough
    if alpha < 1: m.surface_render_method = "BLENDED" if hasattr(m, "surface_render_method") else None
    MATS[name] = m
    return m, t, b

def bump_from(t, b, fac_out, strength=0.1, dist=0.0002):
    bp = t.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength; bp.inputs["Distance"].default_value = dist
    L(t, fac_out, bp.inputs["Height"]); L(t, bp.outputs[0], b.inputs["Normal"])

def noise(t, scale, detail=2.0, coord=None):
    n = t.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
    if coord is not None: L(t, coord, n.inputs["Vector"])
    return n

# white powder-coated shell: micro texture + soft clear-coat
m, t, b = make_mat("white", (0.74, 0.74, 0.725), 0.0, 0.40, **{"Coat Weight": 0.15, "Coat Roughness": 0.25})
tc = t.nodes.new("ShaderNodeTexCoord"); n = noise(t, 2600, 2, tc.outputs["Object"]); bump_from(t, b, n.outputs["Fac"], 0.06, 0.0001)
# brushed stainless
def brushed(name, base, rough, aniso=0.6):
    m, t, b = make_mat(name, base, 1.0, rough, **{"Anisotropic": aniso})
    tc = t.nodes.new("ShaderNodeTexCoord"); mp = t.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (4, 4, 900)
    L(t, tc.outputs["Object"], mp.inputs[0]); n = noise(t, 60, 3, mp.outputs[0])
    r = t.nodes.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value = rough - 0.07; r.inputs["To Max"].default_value = rough + 0.08
    L(t, n.outputs["Fac"], r.inputs["Value"]); L(t, r.outputs[0], b.inputs["Roughness"])
    return m, t, b
brushed("stainless", (0.72, 0.72, 0.74), 0.26)
brushed("boiler", (0.74, 0.73, 0.72), 0.2, 0.4)
make_mat("chrome", (0.92, 0.92, 0.93), 1.0, 0.06)
# slotted grate: stainless with dark slots (procedural)
m, t, b = brushed("grate", (0.70, 0.70, 0.72), 0.3)
geo = t.nodes.new("ShaderNodeTexCoord"); sp = t.nodes.new("ShaderNodeSeparateXYZ"); L(t, geo.outputs["Object"], sp.inputs[0])
sx = math_node(t, "SINE", math_node(t, "MULTIPLY", sp.outputs["X"], 2 * math.pi / 0.009))
slot = math_node(t, "GREATER_THAN", sx, 0.55)
ymask = math_node(t, "LESS_THAN", math_node(t, "ABSOLUTE", math_node(t, "SINE", math_node(t, "MULTIPLY", sp.outputs["Y"], math.pi / 0.056))), 0.93)
slot = math_node(t, "MULTIPLY", slot, ymask)
mx = t.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (0.70, 0.70, 0.72, 1); mx.inputs[7].default_value = (0.004, 0.004, 0.004, 1)
L(t, slot, mx.inputs[0]); L(t, mx.outputs[2], b.inputs["Base Color"])
L(t, math_node(t, "SUBTRACT", 1.0, slot), b.inputs["Metallic"])
make_mat("dark_metal", (0.045, 0.045, 0.05), 1.0, 0.45)
make_mat("black", (0.012, 0.012, 0.013), 0.0, 0.35)
make_mat("black_gloss", (0.008, 0.008, 0.008), 0.0, 0.05, **{"Coat Weight": 1.0, "Coat Roughness": 0.02})
make_mat("rubber", (0.02, 0.02, 0.02), 0.0, 0.8)
make_mat("motor", (0.03, 0.03, 0.035), 0.6, 0.4)
make_mat("brass", (0.78, 0.57, 0.22), 1.0, 0.3)
make_mat("copper", (0.85, 0.45, 0.28), 1.0, 0.25)
make_mat("pcb", (0.02, 0.12, 0.06), 0.0, 0.5)
make_mat("smoked", (0.03, 0.027, 0.024), 0.0, 0.04, 0.40)
# roasted beans
m, t, b = make_mat("beans", (0.07, 0.032, 0.015), 0.0, 0.55)
tc = t.nodes.new("ShaderNodeTexCoord"); v = t.nodes.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 110
L(t, tc.outputs["Object"], v.inputs["Vector"]); bump_from(t, b, v.outputs["Distance"], 1.0, 0.004)
# walnut
m, t, b = make_mat("walnut", (0.2, 0.1, 0.045), 0.0, 0.42, **{"Coat Weight": 0.25, "Coat Roughness": 0.2})
tc = t.nodes.new("ShaderNodeTexCoord"); mp = t.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (30, 3, 30)
L(t, tc.outputs["Object"], mp.inputs[0]); n1 = noise(t, 6, 4, mp.outputs[0])
w = t.nodes.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = 9; w.inputs["Distortion"].default_value = 6; w.inputs["Detail"].default_value = 3
L(t, mp.outputs[0], w.inputs["Vector"])
mixf = math_node(t, "ADD", math_node(t, "MULTIPLY", w.outputs["Fac"], 0.6), math_node(t, "MULTIPLY", n1.outputs["Fac"], 0.4))
cr = t.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.035, 0.014, 0.006, 1); cr.color_ramp.elements[1].color = (0.17, 0.075, 0.03, 1)
L(t, mixf, cr.inputs[0]); L(t, cr.outputs[0], b.inputs["Base Color"]); bump_from(t, b, mixf, 0.15, 0.0003)
# textured: display + logo
IMG = {k: bpy.data.images.load(os.path.join(ASSETS, k + ".png")) for k in ("logo", "screen")}
for im in IMG.values(): im.pack()
m, t, b = make_mat("screen", (0, 0, 0), 0.0, 0.08, **{"Coat Weight": 1.0, "Coat Roughness": 0.02})
tx = t.nodes.new("ShaderNodeTexImage"); tx.image = IMG["screen"]
L(t, tx.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 2.2
SCREEN_BSDF = b
m, t, b = make_mat("logo", (0.16, 0.16, 0.165), 0.3, 0.35)
tx = t.nodes.new("ShaderNodeTexImage"); tx.image = IMG["logo"]; L(t, tx.outputs["Alpha"], b.inputs["Alpha"])
if hasattr(m, "surface_render_method"): m.surface_render_method = "BLENDED"

# wire material
wm = bpy.data.materials.new("FX_wire"); wm.use_nodes = True; t = wm.node_tree; t.nodes.clear()
c = t.nodes.new("ShaderNodeGroup"); c.node_tree = FX_CTRL
e = t.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (0.5, 0.78, 1.0, 1); e.inputs["Strength"].default_value = 2.2
tr = t.nodes.new("ShaderNodeBsdfTransparent"); mx = t.nodes.new("ShaderNodeMixShader"); o = t.nodes.new("ShaderNodeOutputMaterial")
L(t, c.outputs["Fac"], mx.inputs[0]); L(t, tr.outputs[0], mx.inputs[1]); L(t, e.outputs[0], mx.inputs[2]); L(t, mx.outputs[0], o.inputs[0])

# ------------------------------------------------------------------ geometry
def rrect(sx, sy, r, n=10):
    r = min(r, sx / 2 - 1e-6, sy / 2 - 1e-6)
    if r <= 1e-6: return [(-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)]
    pts = []
    for cx, cy, a0 in ((sx / 2 - r, -sy / 2 + r, -90), (sx / 2 - r, sy / 2 - r, 0), (-sx / 2 + r, sy / 2 - r, 90), (-sx / 2 + r, -sy / 2 + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def add_prism(bm, pts2d, z0, z1, mat_i, M=Matrix.Identity(4)):
    bot = [bm.verts.new(M @ Vector((x, y, z0))) for x, y in pts2d]
    top = [bm.verts.new(M @ Vector((x, y, z1))) for x, y in pts2d]
    fs = [bm.faces.new(list(reversed(bot))), bm.faces.new(top)]
    n = len(pts2d)
    for i in range(n):
        j = (i + 1) % n; fs.append(bm.faces.new((bot[i], bot[j], top[j], top[i])))
    for f in fs: f.material_index = mat_i; f.smooth = True
    return fs

def build_part(part, root):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    mats = []
    def mi(name):
        if name not in mats: mats.append(name)
        return mats.index(name)
    for p in part["prims"]:
        if p["t"] == "rbox":
            c, s = Vector(p["c"]) * MM, Vector(p["s"]) * MM
            add_prism(bm, rrect(s.x, s.y, p["r"] * MM), -s.z / 2, s.z / 2, mi(p["mat"]), Matrix.Translation(c))
        elif p["t"] == "cyl":
            p0, p1 = Vector(p["p0"]) * MM, Vector(p["p1"]) * MM; ax = p1 - p0
            M = Matrix.Translation(p0) @ ax.to_track_quat("Z", "Y").to_matrix().to_4x4()
            r = p["r"] * MM; seg_n = 48 if p["r"] > 8 else 24
            pts = [(r * math.cos(2 * math.pi * i / seg_n), r * math.sin(2 * math.pi * i / seg_n)) for i in range(seg_n)]
            add_prism(bm, pts, 0, ax.length, mi(p["mat"]), M)
        elif p["t"] == "sph":
            g = bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=p["r"] * MM, matrix=Matrix.Translation(Vector(p["c"]) * MM))
            for f in {f for v in g["verts"] for f in v.link_faces}: f.material_index = mi(p["mat"]); f.smooth = True
        elif p["t"] == "decal":
            c = Vector(p["c"]) * MM; w, h = p["w"] * MM / 2, p["h"] * MM / 2
            vs = [bm.verts.new(c + Vector(o)) for o in ((-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h))]
            f = bm.faces.new(vs); f.material_index = mi(p["mat"])
            for l, u in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = u
        elif p["t"] == "disc":
            c = Vector(p["c"]) * MM; r = p["r"] * MM; n = 64
            vs = [bm.verts.new(c + Vector((r * math.cos(2 * math.pi * i / n), 0, r * math.sin(2 * math.pi * i / n)))) for i in range(n)]
            f = bm.faces.new(vs); f.material_index = mi(p["mat"])
            for l, i in zip(f.loops, range(n)): l[uv].uv = (0.5 + 0.5 * math.cos(2 * math.pi * i / n), 0.5 + 0.5 * math.sin(2 * math.pi * i / n))
    bm.normal_update()
    me = bpy.data.meshes.new(part["name"]); bm.to_mesh(me); bm.free()
    for mname in mats: me.materials.append(MATS[mname])
    ob = bpy.data.objects.new(part["name"], me); col_parts.objects.link(ob); ob.parent = root
    bv = ob.modifiers.new("Bevel", "BEVEL"); bv.width = 0.0012; bv.segments = 3; bv.limit_method = "ANGLE"; bv.angle_limit = math.radians(40)
    bv.harden_normals = False
    wn = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL"); wn.keep_sharp = True
    # wire twin (un-bevelled CAD-like edges), follows the part
    wo = bpy.data.objects.new("W_" + part["name"], me.copy()); wo.data.materials.clear(); wo.data.materials.append(wm)
    col_wire.objects.link(wo); wo.parent = ob
    wf = wo.modifiers.new("Wire", "WIREFRAME"); wf.thickness = 0.0009; wf.use_replace = True; wf.use_even_offset = False
    wo.visible_shadow = False; wo.visible_diffuse = False; wo.visible_glossy = False
    return ob

col_parts = bpy.data.collections.new("Product"); scene.collection.children.link(col_parts)
col_wire = bpy.data.collections.new("FX_Wireframe"); scene.collection.children.link(col_wire)
col_rig = bpy.data.collections.new("Studio"); scene.collection.children.link(col_rig)
root = bpy.data.objects.new("Product_Root", None); col_parts.objects.link(root)
OBJ = {p["name"]: build_part(p, root) for p in PARTS}

# ------------------------------------------------------------------ timeline (frames)
S1, S2, S2B, S3, S4, S5, S6, END = 0, 90, 135, 180, 270, 390, 480, 600
timings = dict(fps=FPS, shots=dict(reveal=S1, macro=S2, macro_b=S2B, wire=S3, explode=S4, assemble=S5, hero=S6, end=END), clicks=[], explode_starts=[])

# part explode / assemble keyframes
order = sorted(PARTS, key=lambda p: p["order"]); nmax = max(p["order"] for p in PARTS)
for p in PARTS:
    ob = OBJ[p["name"]]; ex = Vector(p["explode"]) * MM
    if ex.length == 0: continue
    o = p["order"]
    # explode: outer/top parts leave first; heavy parts move slower
    e0 = S4 + 4 + (nmax - o) * 2.2; e1 = e0 + 34 + 18 * p["heavy"]
    # assemble: inner/lower parts land first
    a0 = S5 + 6 + o * 3.6; a1 = a0 + 20 + 12 * p["heavy"]
    keys = [(0, 0, "CONSTANT", "AUTO"), (e0, 0, "QUART" if p["heavy"] < 0.6 else "CUBIC", "EASE_IN_OUT"), (e1, 1, "CONSTANT", "AUTO"),
            (a0, 1, "QUART" if p["heavy"] < 0.6 else "CUBIC", "EASE_IN_OUT"), (a1, 0, "CONSTANT", "AUTO")]
    for f, k, _, _ in keys:
        ob.location = ex * k; ob.keyframe_insert("location", frame=round(f))
    for fc in fcurves_of(ob):
        for kp, (f, k, interp, eas) in zip(fc.keyframe_points, keys):
            kp.interpolation = interp
            if eas != "AUTO": kp.easing = eas
    ob.location = (0, 0, 0)
    timings["clicks"].append(dict(part=p["name"], frame=round(a1), heavy=p["heavy"]))
    timings["explode_starts"].append(dict(part=p["name"], frame=round(e0), heavy=p["heavy"]))

# sweep (world Z of the scan plane, metres)
def key_val(sock, pairs, interp="BEZIER"):
    for f, v in pairs:
        sock.default_value = v; sock.keyframe_insert("default_value", frame=f)
key_val(SWEEP_SOCK, [(0, -0.2), (S3 + 12, -0.03), (S3 + 68, 0.44), (S3 + 75, 1.3), (S5 + 22, 1.3), (S5 + 30, 0.9), (S5 + 86, -0.03), (S5 + 89, -0.2)])
for fc in fcurves_of(FX_CTRL):
    for kp in fc.keyframe_points: kp.interpolation = "SINE"; kp.easing = "EASE_IN_OUT"
timings["sweep"] = dict(up=[S3 + 12, S3 + 68], down=[S5 + 30, S5 + 86])
# display dims slightly then comes back for the hero
SCREEN_BSDF.inputs["Emission Strength"].default_value = 2.2

# ------------------------------------------------------------------ camera
cam_d = bpy.data.cameras.new("Camera"); cam = bpy.data.objects.new("Camera", cam_d); col_rig.objects.link(cam); scene.camera = cam
tgt = bpy.data.objects.new("Camera_Target", None); col_rig.objects.link(tgt)
con = cam.constraints.new("TRACK_TO"); con.target = tgt; con.track_axis = "TRACK_NEGATIVE_Z"; con.up_axis = "UP_Y"
cam_d.sensor_fit = "VERTICAL"; cam_d.sensor_height = 36; cam_d.dof.use_dof = True; cam_d.clip_start = 0.02
cam_d.dof.aperture_blades = 0

def cam_state(f):
    """returns target(mm), az(deg), el(deg), dist(m), lens, fstop, focus_offset(m), root_yaw(deg)"""
    if f < S2:      # hero reveal: close on display -> full product
        t = seg(f, S1, S2 - 1, smoother); tr_ = seg(f, S1, S2 - 1, lambda x: ease_out(x, 2.2))
        return (lerp(0, 0, t), lerp(-70, 0, t), lerp(292, 205, t)), lerp(-32, 22, t), lerp(6, 11, t), lerp(0.75, 1.9, t), 70, lerp(4.0, 6.3, t), 0, lerp(-46, 0, tr_)
    if f < S2B:     # macro A: walnut knob -> display
        t = seg(f, S2, S2B - 1, smooth); fo = lerp(0.07, 0.0, seg(f, S2, S2 + 26, smoother))
        return (lerp(-128, -8, t), -122, lerp(300, 298, t)), lerp(-24, -6, t), 6, 0.72, 105, 8, fo, 0
    if f < S3:      # macro B: portafilter / group head / steam wand
        t = seg(f, S2B, S3 - 1, smooth); fo = lerp(0.0, 0.0, t)
        return (lerp(-12, 62, t), lerp(-150, -92, t), lerp(162, 168, t)), lerp(48, 26, t), lerp(10, 4, t), 0.74, 105, 8, lerp(-0.05, 0.0, seg(f, S2B, S2B + 24, smoother)), 0
    if f < S4:      # wireframe transition
        t = seg(f, S3, S4 - 1, smooth)
        return (0, 0, 205), lerp(26, 12, t), 10, lerp(1.95, 1.85, t), 65, 8, 0, 0
    if f < S5:      # explode + orbit
        t = seg(f, S4, S5 - 1, smoother); to = seg(f, S4, S5 + 30, smooth)
        return (0, lerp(0, -20, t), lerp(205, 430, t)), lerp(12, -62, to * 1.0), lerp(10, 13, t), lerp(1.85, 2.7, t), 65, 11, 0, 0
    if f < S6:      # assembly
        t = seg(f, S5, S6 - 1, smoother); to = seg(f, S4, S5 + 30, smooth); t2 = seg(f, S5 + 30, S6 + 60, smooth)
        return (0, lerp(-20, 0, t), lerp(430, 208, t)), lerp(lerp(12, -62, to), -30, t2), lerp(13, 9, t), lerp(2.7, 1.95, t), 65, lerp(11, 6.5, t), 0, 0
    t = seg(f, S6, S6 + 70, smooth); t2 = seg(f, S5 + 30, S6 + 60, smooth)
    az6 = lerp(-62, -30, t2)
    return (0, 0, 208), az6, lerp(9, 8, t), lerp(1.95, 1.8, t), 65, lerp(6.5, 5.6, t), 0, 0

cuts = {S2 - 1, S2B - 1, S3 - 1}
for f in range(FRAMES):
    T, az, el, d, lens, fst, fo, yaw = cam_state(f)
    T = Vector(T) * MM; a, e = math.radians(az), math.radians(el)
    pos = T + d * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = pos; cam.keyframe_insert("location", frame=f)
    tgt.location = T; tgt.keyframe_insert("location", frame=f)
    cam_d.lens = lens; cam_d.keyframe_insert("lens", frame=f)
    cam_d.dof.focus_distance = max(0.05, d - fo - 0.02); cam_d.dof.keyframe_insert("focus_distance", frame=f)
    cam_d.dof.aperture_fstop = fst; cam_d.dof.keyframe_insert("aperture_fstop", frame=f)
    root.rotation_euler = (0, 0, math.radians(yaw)); root.keyframe_insert("rotation_euler", frame=f)
for idb in (cam, tgt, cam_d, root):
    for fc in fcurves_of(idb):
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT" if round(kp.co[0]) in cuts else "LINEAR"

# ------------------------------------------------------------------ lights
def area(name, loc, size, energy, color=(1, 1, 1), aim=(0, 0, 0.21), shape="RECTANGLE", spread=None):
    ld = bpy.data.lights.new(name, "AREA"); ld.shape = shape; ld.size = size[0]; ld.size_y = size[1]; ld.energy = energy; ld.color = color
    if spread: ld.spread = math.radians(spread)
    o = bpy.data.objects.new(name, ld); col_rig.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o
key = area("Key_Softbox", (-1.3, -1.5, 1.6), (1.6, 1.6), 105)
fill = area("Fill", (1.6, -1.2, 0.35), (1.2, 1.2), 10, (0.85, 0.9, 1.0))
rimL = area("Rim_Left", (-1.1, 1.3, 0.75), (0.25, 1.8), 85, (0.9, 0.95, 1.0))
rimR = area("Rim_Right", (1.25, 1.1, 0.9), (0.25, 1.8), 75, (1.0, 0.93, 0.85))
top = area("Top_Strip", (0.0, -0.25, 1.55), (1.8, 0.28), 38)
sw = area("Sweep_Strip", (-1.6, -1.15, 0.45), (0.22, 1.7), 0, aim=(-1.6, 0, 0.3))
# light fade-in (reveal)
for o, e in ((key, 105), (fill, 10), (rimL, 85), (rimR, 75), (top, 38)):
    ld = o.data; d0 = {key: 22, fill: 30, rimL: 0, rimR: 8, top: 14}[o]
    ld.energy = 0; ld.keyframe_insert("energy", frame=d0); ld.energy = e; ld.keyframe_insert("energy", frame=d0 + 50)
# moving sweep strip (reveal + final hero)
for f0, f1, en in ((6, 82, 90), (S6 + 4, S6 + 72, 70)):
    for f, x, e in ((f0, -1.5, 0), (f0 + 10, -1.2, en), (f1 - 10, 1.2, en), (f1, 1.5, 0)):
        sw.location.x = x; sw.keyframe_insert("location", frame=f, index=0); sw.data.energy = e; sw.data.keyframe_insert("energy", frame=f)
timings["light_sweeps"] = [[6, 82], [S6 + 4, S6 + 72]]

# ------------------------------------------------------------------ world: screen-space gradient backdrop + dim studio reflections
w = bpy.data.worlds.new("Studio_World"); scene.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear()
tc = t.nodes.new("ShaderNodeTexCoord"); sp = t.nodes.new("ShaderNodeSeparateXYZ"); L(t, tc.outputs["Window"], sp.inputs[0])
dx = math_node(t, "MULTIPLY", math_node(t, "SUBTRACT", sp.outputs["X"], 0.5), 0.5625 * 1.15)
dy = math_node(t, "SUBTRACT", sp.outputs["Y"], 0.44)
r = math_node(t, "SQRT", math_node(t, "ADD", math_node(t, "MULTIPLY", dx, dx), math_node(t, "MULTIPLY", dy, dy)))
glow = math_node(t, "POWER", math_node(t, "SUBTRACT", 1.0, math_node(t, "DIVIDE", r, 0.62), clamp=True), 2.0)
amber = t.nodes.new("ShaderNodeValue"); amber.name = "amber"; amber.outputs[0].default_value = 0.0
ccol = t.nodes.new("ShaderNodeMix"); ccol.data_type = "RGBA"; ccol.inputs[6].default_value = (0.045, 0.047, 0.052, 1); ccol.inputs[7].default_value = (0.30, 0.125, 0.04, 1)
L(t, amber.outputs[0], ccol.inputs[0])
bgm = t.nodes.new("ShaderNodeMix"); bgm.data_type = "RGBA"; bgm.inputs[6].default_value = (0.0035, 0.0035, 0.004, 1)
L(t, glow, bgm.inputs[0]); L(t, ccol.outputs[2], bgm.inputs[7])
bg_cam = t.nodes.new("ShaderNodeBackground"); L(t, bgm.outputs[2], bg_cam.inputs["Color"])
# reflection environment: soft vertical gradient
tc2 = t.nodes.new("ShaderNodeTexCoord"); sp2 = t.nodes.new("ShaderNodeSeparateXYZ"); L(t, tc2.outputs["Generated"], sp2.inputs[0])
up = math_node(t, "POWER", math_node(t, "ADD", math_node(t, "MULTIPLY", sp2.outputs["Z"], 0.5), 0.5, clamp=True), 2.0)
bg_env = t.nodes.new("ShaderNodeBackground"); bg_env.inputs["Color"].default_value = (0.8, 0.85, 1.0, 1)
L(t, math_node(t, "ADD", 0.015, math_node(t, "MULTIPLY", up, 0.10)), bg_env.inputs["Strength"])
lp = t.nodes.new("ShaderNodeLightPath"); mxw = t.nodes.new("ShaderNodeMixShader"); ow = t.nodes.new("ShaderNodeOutputWorld")
L(t, lp.outputs["Is Camera Ray"], mxw.inputs[0]); L(t, bg_env.outputs[0], mxw.inputs[1]); L(t, bg_cam.outputs[0], mxw.inputs[2]); L(t, mxw.outputs[0], ow.inputs[0])
key_val(amber.outputs[0], [(S6 - 10, 0.0), (S6 + 75, 1.0)])
# warm the rim a touch for the final grade
rimR.data.keyframe_insert("energy", frame=S6); rimR.data.energy = 105; rimR.data.keyframe_insert("energy", frame=S6 + 70)

# ------------------------------------------------------------------ render settings
r = scene.render; r.engine = "CYCLES"; r.resolution_x = 1080; r.resolution_y = 1920; r.resolution_percentage = 100
c = scene.cycles; c.device = "CPU"; c.samples = 48; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03
c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 4
c.transparent_max_bounces = 24; c.transmission_bounces = 4; c.sample_clamp_indirect = 6; c.caustics_reflective = False; c.caustics_refractive = False
r.use_motion_blur = True; r.motion_blur_shutter = 0.4; r.motion_blur_position = "START"; r.use_persistent_data = True
scene.view_settings.view_transform = "AgX"
try: scene.view_settings.look = "AgX - Medium High Contrast"
except Exception as ex: print("look:", ex)
r.image_settings.file_format = "PNG"; r.film_transparent = False
scene.frame_set(S6 + 100)

# ------------------------------------------------------------------ save + export
os.makedirs(OUT, exist_ok=True)
json.dump(timings, open(os.path.join(OUT, "timings.json"), "w"), indent=1)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Product_Animation.blend"), compress=True)

# GLB: plain PBR (bypass FX groups), parts + explode/assemble animation only
for m in MATS.values():
    t = m.node_tree; L(t, t.nodes["BSDF"].outputs[0], t.nodes["OUT"].inputs[0])
col_wire.hide_viewport = True
for o in bpy.data.objects: o.select_set(False)
vl = bpy.context.view_layer
for o in [root] + list(OBJ.values()):
    o.select_set(True)
vl.objects.active = root
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "Product_Model.glb"), export_format="GLB", use_selection=True, export_apply=True,
                          export_animations=True, export_animation_mode="SCENE", export_anim_scene_split_object=False, export_yup=True, export_image_format="AUTO", export_cameras=False, export_lights=False)
print("BUILD OK")
