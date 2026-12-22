"""v4 desk scene (Blender 4.5 / Cycles): realistic materials, articulated props, one walnut box moved/resized.
Modes:
  blender -b --factory-startup -P render4.py -- props            -> props.json (exact box volume )
  blender -b --factory-startup -P render4.py -- render plan4.json outdir first last rx ry spp
  (spp 0 = projection + visibility only)"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index("--") + 1:]
MODE = argv[0]
HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else os.getcwd()
A = os.path.join(os.getcwd(), "assets")
MM = 0.001
sc = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

BOX = dict(w=200.0, d=140.0, h=100.0, seam=74.0, wall=10.0)


# ------------------------------------------------------------------ helpers
def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def link(o, parent=None):
    sc.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    return o


def new_obj(name, bm, m, parent=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me), parent)
    if m is not None:
        for mm in (m if isinstance(m, list) else [m]):
            o.data.materials.append(mm)
    return o


def bevel(o, w, seg=4, angle=30):
    b = o.modifiers.new("bev", "BEVEL"); b.width = w * MM; b.segments = seg; b.limit_method = "ANGLE"
    b.angle_limit = math.radians(angle); b.harden_normals = False
    return o


def smooth(o):
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def box(name, x0, x1, y0, y1, z0, z1, m, bev=0.0, parent=None, seg=4):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0))) * MM
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = new_obj(name, bm, m, parent)
    if bev:
        bevel(o, bev, seg); smooth(o)
    return o


def cyl(name, cx, cy, z0, z1, r0, r1, m, seg=128, bev=0.0, parent=None, caps=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, segments=seg, radius1=r0 * MM, radius2=r1 * MM, depth=(z1 - z0) * MM)
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector((cx, cy, (z0 + z1) / 2)) * MM)
    o = new_obj(name, bm, m, parent); smooth(o)
    if bev:
        bevel(o, bev, 3)
    return o


def rod(name, p, q, r, m, seg=48, parent=None):
    p, q = Vector(p), Vector(q); d = q - p
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r * MM, radius2=r * MM, depth=d.length * MM)
    o = new_obj(name, bm, m, parent); smooth(o)
    o.location = (p + q) / 2 * MM; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return o


def sphere(name, c, r, m, parent=None, seg=48):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r * MM)
    o = new_obj(name, bm, m, parent); smooth(o); o.location = Vector(c) * MM
    return o


# ------------------------------------------------------------------ materials
def principled(name, rgb, rough=0.5, metal=0.0, coat=0.0, coat_rough=0.05, spec=0.5, aniso=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1); p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal; p.inputs["Coat Weight"].default_value = coat
    p.inputs["Coat Roughness"].default_value = coat_rough; p.inputs["Specular IOR Level"].default_value = spec
    p.inputs["Anisotropic"].default_value = aniso
    return m


def nodes(m):
    return m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def obj_coords(m, scale=1.0):
    N, L, _ = nodes(m)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); return mp.outputs["Vector"]


def bump(m, height_socket, strength=0.2, dist=0.001):
    N, L, p = nodes(m)
    b = N.new("ShaderNodeBump"); b.inputs["Strength"].default_value = strength; b.inputs["Distance"].default_value = dist
    L.new(height_socket, b.inputs["Height"]); L.new(b.outputs["Normal"], p.inputs["Normal"]); return b


def noise_bump(m, scale, strength, detail=8.0, dist=0.0005):
    N, L, p = nodes(m)
    n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
    L.new(obj_coords(m), n.inputs["Vector"]); bump(m, n.outputs["Fac"], strength, dist); return n


def image_pbr(m, stem, scale, tint=None, tint_fac=0.0, rough_mul=1.0, nrm=0.6, box_proj=True):
    N, L, p = nodes(m); v = obj_coords(m, scale)
    def tex(path, noncolor):
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path, check_existing=True)
        if noncolor:
            t.image.colorspace_settings.name = "Non-Color"
        if box_proj:
            t.projection = "BOX"; t.projection_blend = 0.25
        L.new(v, t.inputs["Vector"]); return t
    d = tex(f"{A}/{stem}_diff_2k.jpg", False)
    col = d.outputs["Color"]
    if tint is not None:
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = tint_fac
        L.new(col, mx.inputs["A"]); mx.inputs["B"].default_value = (*tint, 1); col = mx.outputs["Result"]
    L.new(col, p.inputs["Base Color"])
    r = tex(f"{A}/{stem}_rough_2k.jpg", True)
    mr = N.new("ShaderNodeMath"); mr.operation = "MULTIPLY"; mr.inputs[1].default_value = rough_mul
    L.new(r.outputs["Color"], mr.inputs[0]); L.new(mr.outputs[0], p.inputs["Roughness"])
    n = tex(f"{A}/{stem}_nor_2k.jpg", True)
    nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = nrm
    L.new(n.outputs["Color"], nm.inputs["Color"]); L.new(nm.outputs["Normal"], p.inputs["Normal"])
    return m


def image_color(m, path, uv=True):
    N, L, p = nodes(m)
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path, check_existing=True)
    L.new(t.outputs["Color"], p.inputs["Base Color"]); return t


M_WALNUT = image_pbr(principled("walnut", (1, 1, 1), 0.45, coat=0.35, coat_rough=0.18), "fine_grained_wood", 4.0,
                     tint=srgb("#8a5a38"), tint_fac=0.8, rough_mul=0.9, nrm=0.35)
M_BRASS = principled("brass", srgb("#c9a35a"), 0.28, metal=1.0); noise_bump(M_BRASS, 900, 0.04)
M_TABLE = image_pbr(principled("table", (1, 1, 1), 0.5, coat=0.08, coat_rough=0.35), "oak_veneer_01", 1.1, rough_mul=1.15, nrm=0.4)
M_ALU = principled("alu", srgb("#c4c7cc"), 0.32, metal=1.0, aniso=0.5); noise_bump(M_ALU, 1500, 0.03)
M_KEY = principled("key", srgb("#1d1f23"), 0.55, spec=0.3)
M_WELL = principled("well", srgb("#0e0f11"), 0.6)
M_PAD = principled("pad", srgb("#a9acb2"), 0.18, metal=0.6, coat=0.6)
M_BEZEL = principled("bezel", srgb("#0b0b0c"), 0.08, coat=1.0, coat_rough=0.02)
M_SCREEN = principled("screen", (0, 0, 0), 0.35, coat=0.15, coat_rough=0.25, spec=0.2)
N_, L_, P_ = nodes(M_SCREEN); st = N_.new("ShaderNodeTexImage"); st.image = bpy.data.images.load(f"{A}/gen/screen3.png")
L_.new(st.outputs["Color"], P_.inputs["Emission Color"]); P_.inputs["Emission Strength"].default_value = 1.6
M_BOTTLE = principled("powdercoat", srgb("#55705f"), 0.62, spec=0.4); noise_bump(M_BOTTLE, 2600, 0.12, detail=4)
M_STEEL = principled("steel", srgb("#c7c9cc"), 0.2, metal=1.0, aniso=0.4)
M_CAPTOP = principled("captop", srgb("#1f2124"), 0.5)
M_LEATHER = principled("leather", srgb("#2c3d33"), 0.55, coat=0.1); noise_bump(M_LEATHER, 380, 0.35, detail=10)
M_PAPER = principled("paper", srgb("#efe8d8"), 0.85)
N_, L_, P_ = nodes(M_PAPER); w_ = N_.new("ShaderNodeTexWave"); w_.wave_type = "BANDS"; w_.inputs["Scale"].default_value = 2600
w_.bands_direction = "Z"; L_.new(obj_coords(M_PAPER), w_.inputs["Vector"]); bump(M_PAPER, w_.outputs["Fac"], 0.15)
M_PEN = principled("pen", srgb("#16171a"), 0.3, coat=0.5)
M_CHROME = principled("chrome", (0.9, 0.9, 0.9), 0.08, metal=1.0)
M_CERAMIC = principled("ceramic", srgb("#f1eee8"), 0.18, coat=0.6, coat_rough=0.05)
M_COFFEE = principled("coffee", srgb("#2a170c"), 0.35, spec=0.25)
M_GLASS = principled("phone_glass", srgb("#08090b"), 0.04, coat=1.0, coat_rough=0.01)
M_LAMP = principled("lamp", srgb("#202226"), 0.4, metal=0.6)
M_BULB = principled("bulb", (1, 1, 1), 0.3); nodes(M_BULB)[2].inputs["Emission Color"].default_value = (1.0, 0.78, 0.52, 1)
nodes(M_BULB)[2].inputs["Emission Strength"].default_value = 12.0
M_GHOST = principled("ghost", srgb("#f5f1e8"), 0.7)
M_FELT = principled("felt", srgb("#3a3a3a"), 0.9)


# ------------------------------------------------------------------ the moved object: walnut box with lid + brass plate
def build_box():
    root = link(bpy.data.objects.new("BOXROOT", None))
    w, d, h, s_ = BOX["w"], BOX["d"], BOX["h"], BOX["seam"]
    base = box("box_base", -w / 2, w / 2, -d / 2, d / 2, 0, s_, M_WALNUT, bev=2.2, parent=root)
    lid = box("box_lid", -w / 2, w / 2, -d / 2, d / 2, s_, h, M_WALNUT, bev=2.2, parent=root)
    plate = box("box_brass", -14, 14, -d / 2 - 1.2, -d / 2 + 0.0, s_ - 9, s_ + 7, M_BRASS, bev=0.5, parent=root, seg=2)
    return root, [base, lid, plate]


def mesh_volume(o):
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg)
    bm = bmesh.new(); bm.from_mesh(ev.to_mesh()); bm.transform(o.matrix_world)
    v = bm.calc_volume(signed=False); bm.free(); ev.to_mesh_clear()
    return v / MM ** 3


if MODE == "props":
    root, parts = build_box(); bpy.context.view_layer.update()
    json.dump(dict(volume_mm3=sum(mesh_volume(o) for o in parts)), open("props.json", "w")); sys.exit(0)

plan = json.load(open(argv[1])); OUT = argv[2]; F0, F1 = int(argv[3]), int(argv[4]); RX, RY, SPP = map(int, argv[5:8])
os.makedirs(OUT, exist_ok=True); LY = plan["layout"]


def frame(name, x, y, rot):
    e = link(bpy.data.objects.new(name, None)); e.location = (x * MM, y * MM, 0); e.rotation_euler = (0, 0, math.radians(rot)); return e


def rprism(name, w, d, r, z0, z1, m, bev=0.0, parent=None, cx=0.0, cy=0.0, seg=20, bseg=5):
    """rounded-rectangle prism (true arcs, so the outline matches plan4.py)."""
    bm = bmesh.new(); pts = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg); pts.append((cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (d / 2 - r) + r * math.sin(a)))
    lo, hi = ([bm.verts.new(Vector((x, y, z)) * MM) for x, y in pts] for z in (z0, z1)); n = len(pts)
    bm.faces.new(hi); bm.faces.new(lo[::-1])
    for k in range(n):
        bm.faces.new((lo[k], lo[(k + 1) % n], hi[(k + 1) % n], hi[k]))
    o = new_obj(name, bm, m, parent); smooth(o); o.data.set_sharp_from_angle(angle=math.radians(40))
    if bev:
        bevel(o, bev, bseg, 40); o.modifiers.new("wn", "WEIGHTED_NORMAL").keep_sharp = True
    return o


def top_uv(o, x0, x1, y0, y1, flip=False):
    me = o.data; uv = me.uv_layers.new()
    for p in me.polygons:
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co / MM; v = (c.y - y0) / (y1 - y0); uv.data[li].uv = ((c.x - x0) / (x1 - x0), 1 - v if flip else v)


def cutter(o, c):
    c.hide_render = True; c.hide_viewport = True
    b = o.modifiers.new("cut", "BOOLEAN"); b.operation = "DIFFERENCE"; b.object = c; b.solver = "EXACT"


box("table", -1700, 1700, -1700, 470, -35, 0, M_TABLE, bev=2)
M_WALL = principled("wall", srgb("#d9d4ca"), 0.9, spec=0.2); noise_bump(M_WALL, 220, 0.12)
box("table_wall", -2500, 2500, 474, 500, -900, 1800, M_WALL)

# ------------------------------------------------------------------ laptop: unibody base, recessed keyboard, hinge, thin lid
q = LY["LAPTOP"]; LAP = frame("LAP", q["x"], q["y"], q["rot"]); W, D, H = q["w"], q["d"], q["h"]
M_SPACE = principled("lap_alu", srgb("#a4a7ad"), 0.36, metal=1.0); noise_bump(M_SPACE, 2200, 0.025)
M_LEGEND = principled("legend", (0, 0, 0), 0.5, spec=0.3); image_color(M_LEGEND, f"{A}/gen/keys3.png")
base = rprism("lap_base", W, D, q["r"], 1.2, H, M_SPACE, bev=2.6, parent=LAP)
KW, KD, KY = 272.0, 104.0, 38.0                     # keyboard well (centre KY), then trackpad and speaker holes
cutter(base, rprism("c1", KW + 3, KD + 3, 4, H - 1.9, H + 5, None, parent=LAP, cy=KY))
cutter(base, rprism("c2", 126, 76, 5, H - 0.35, H + 5, None, parent=LAP, cy=-60))
cutter(base, box("c3", -45, 45, -D / 2 - 5, -D / 2 + 3.2, H - 2.2, H + 5, None, parent=LAP))
rprism("lap_well", KW + 2.9, KD + 2.9, 4, H - 1.95, H - 1.85, M_WELL, parent=LAP, cy=KY)
rprism("lap_pad", 125.2, 75.2, 4.6, H - 0.4, H - 0.12, principled("pad3", srgb("#9b9ea5"), 0.3, metal=0.7, coat=0.4), parent=LAP, cy=-60)
ROWS = [[1.0] * 14, [1.0] * 13 + [1.5], [1.5] + [1.0] * 13, [1.75] + [1.0] * 11 + [1.75], [2.25] + [1.0] * 10 + [2.25], [1, 1, 1, 1.25, 5.5, 1.25, 1, 1, 1, 1]]
rp = KD / 6
for r_, ws in enumerate(ROWS):
    x = -KW / 2; S = KW / sum(ws); yc = KY + KD / 2 - (r_ + 0.5) * rp
    for w_ in ws:
        k = rprism("key", w_ * S - 2.4, rp - 2.4, 1.9, H - 1.8, H - 0.1, M_LEGEND, bev=0.35, parent=LAP, cx=x + w_ * S / 2, cy=yc, seg=5, bseg=2)
        top_uv(k, -KW / 2, KW / 2, KY - KD / 2, KY + KD / 2); x += w_ * S
for sx in (-1, 1):
    for i in range(3):
        for j in range(26):
            cyl("spk", sx * (142 + i * 2.6), KY - 48 + j * 3.8, H - 0.2, H + 0.02, 0.6, 0.6, M_WELL, seg=10, parent=LAP)
    for fy in (-90, 90):
        cyl("foot", sx * 125, fy, 0, 1.3, 7, 7, M_FELT, seg=32, parent=LAP)
for i, (yy, ln) in enumerate(((78, 9), (62, 9), (42, 15))):       # ports, sunk in the right side
    cutter(base, box("port", W / 2 - 4, W / 2 + 3, yy - ln / 2, yy + ln / 2, 5.6, 8.8, None, parent=LAP))
rod("lap_barrel", (-W / 2 + 26, D / 2 - 4.5, H + 0.6), (W / 2 - 26, D / 2 - 4.5, H + 0.6), 3.6, M_WELL, parent=LAP)
hinge = link(bpy.data.objects.new("hinge", None), LAP); hinge.location = Vector((0, D / 2 - 4.5, H + 1.0)) * MM; hinge.rotation_euler = (math.radians(-110), 0, 0)
LD = D - 6; LC = -LD / 2 - 1.5
rprism("lap_lid", W, LD, 11, 0.6, 5.4, M_SPACE, bev=1.6, parent=hinge, cy=LC)
rprism("lap_glass", W - 3, LD - 3, 10, 0.2, 0.7, M_BEZEL, parent=hinge, cy=LC)
sw, sd = W - 14, (W - 14) / 1.5
scr = rprism("lap_screen", sw, sd, 4, 0.05, 0.25, M_SCREEN, parent=hinge, cy=LC); top_uv(scr, -sw / 2, sw / 2, LC - sd / 2, LC + sd / 2, flip=True)
cyl("lap_cam", 0, LC - LD / 2 + 3.4, 0.1, 0.25, 1.1, 1.1, M_GLASS, seg=24, parent=hinge)

# ------------------------------------------------------------------ bottle
bt = LY["BOTTLE"]; cx, cy, r, bh = bt["x"], bt["y"], bt["r"], 205.0
cyl("bottle_body", cx, cy, 0, bh, r, r, M_BOTTLE, bev=1.5); cyl("bottle_shoulder", cx, cy, bh, bh + 13, r, 29.5, M_BOTTLE)
cyl("bottle_ring", cx, cy, bh + 13, bh + 18, 30.5, 30.5, M_STEEL, bev=0.6); cyl("bottle_cap", cx, cy, bh + 18, bh + 44, 31, 31, M_CAPTOP, bev=2.0)
bpy.ops.mesh.primitive_torus_add(major_radius=16 * MM, minor_radius=3.6 * MM, major_segments=64, minor_segments=24, location=(cx * MM, cy * MM, (bh + 52) * MM), rotation=(math.radians(90), 0, math.radians(20)))
lo = bpy.context.active_object; lo.data.materials.append(M_CAPTOP); lo.data.shade_smooth()

# ------------------------------------------------------------------ books (group angled, spines pushed in unevenly)
BK = LY["BOOKS"]; BG = frame("BG", BK["x"], BK["y"], BK["rot"]); x = 0.0
books = json.load(open("books.json"))[:BK["n"]]
for i, b in enumerate(books):
    t, hh, dd = b["t"], b["h"], b["d"]; BOOKS_FRONT = BK["jit"][i]
    cloth = principled(f"cloth{i}", srgb("#%02x%02x%02x" % tuple(b["rgb"])), 0.7); noise_bump(cloth, 900, 0.18)
    spine = principled(f"spine{i}", (1, 1, 1), 0.65); image_color(spine, f"{A}/gen/spine{i}.png"); noise_bump(spine, 900, 0.15)
    top = principled(f"top{i}", srgb("#efe8d8"), 0.85)
    TN, TL, TP = nodes(top); sx = TN.new("ShaderNodeSeparateXYZ"); TL.new(obj_coords(top), sx.inputs[0])
    def inside(sock, lo, hi):
        a_ = TN.new("ShaderNodeMath"); a_.operation = "GREATER_THAN"; TL.new(sock, a_.inputs[0]); a_.inputs[1].default_value = lo * MM
        b_ = TN.new("ShaderNodeMath"); b_.operation = "LESS_THAN"; TL.new(sock, b_.inputs[0]); b_.inputs[1].default_value = hi * MM
        m_ = TN.new("ShaderNodeMath"); m_.operation = "MULTIPLY"; TL.new(a_.outputs[0], m_.inputs[0]); TL.new(b_.outputs[0], m_.inputs[1]); return m_.outputs[0]
    mk = TN.new("ShaderNodeMath"); mk.operation = "MULTIPLY"
    TL.new(inside(sx.outputs[0], x + 2.6, x + t - 2.6), mk.inputs[0]); TL.new(inside(sx.outputs[1], BOOKS_FRONT + 3.5, BOOKS_FRONT + dd - 2.6), mk.inputs[1])
    mxn = TN.new("ShaderNodeMix"); mxn.data_type = "RGBA"; TL.new(mk.outputs[0], mxn.inputs["Factor"])
    mxn.inputs["A"].default_value = (*srgb("#%02x%02x%02x" % tuple(b["rgb"])), 1); mxn.inputs["B"].default_value = (*srgb("#ede5d3"), 1)
    TL.new(mxn.outputs["Result"], TP.inputs["Base Color"])
    wv = TN.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"; wv.inputs["Scale"].default_value = 1800
    TL.new(obj_coords(top), wv.inputs["Vector"]); mb = TN.new("ShaderNodeMath"); mb.operation = "MULTIPLY"
    TL.new(wv.outputs["Fac"], mb.inputs[0]); TL.new(mk.outputs[0], mb.inputs[1]); bump(top, mb.outputs[0], 0.25)
    o = box(f"book{i}", x, x + t, BOOKS_FRONT, BOOKS_FRONT + dd, 0, hh, [spine, cloth, top], parent=BG)
    me = o.data; uv = me.uv_layers.new()
    for poly in me.polygons:
        n = poly.normal
        poly.material_index = 0 if n.y < -0.9 else (2 if n.z > 0.9 else 1)
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = ((co.x / MM - x) / t, co.z / MM / hh)
    bevel(o, 1.0, 3); smooth(o)
    x += t
for xa in (-2.2, x + 0.2):
    box("bookend", xa, xa + 2.0, 12, 150, 0, 165, M_STEEL, bev=0.6, parent=BG)

# ------------------------------------------------------------------ notebook, pen, phone, mug
q = LY["NOTEBOOK"]; NB = frame("NB", q["x"], q["y"], q["rot"]); w, d, h, r = q["w"], q["d"], q["h"], q["r"]
rprism("nb_back", w, d, r, 0, 1.4, M_LEATHER, bev=0.5, parent=NB); rprism("nb_front", w, d, r, h - 1.4, h, M_LEATHER, bev=0.5, parent=NB)
rprism("nb_pages", w - 4, d - 5, r - 1, 1.4, h - 1.4, M_PAPER, parent=NB)
box("nb_band", w / 2 - 30, w / 2 - 24, -d / 2 + 0.5, d / 2 - 0.5, h, h + 0.8, principled("band", srgb("#1b1c1e"), 0.5), parent=NB)
q = LY["PEN"]; PN = frame("PN", q["x"], q["y"], q["rot"]); PN.location.z = q["z"] * MM          # lies on the notebook; the flat end faces the box
a = bevel(rod("pen_body", (-46, 0, 5), (67, 0, 5), 5.0, M_PEN, parent=PN), 0.8); rod("pen_ring", (18, 0, 5), (21, 0, 5), 4.99, M_CHROME, parent=PN)
tip = cyl("pen_tip", 0, 0, 0, 21, 1.0, 4.6, M_CHROME, parent=PN); tip.rotation_euler = (0, math.radians(90), 0); tip.location = Vector((-67, 0, 5)) * MM
rod("pen_clip", (26, 0, 11), (62, 0, 11), 1.1, M_CHROME, parent=PN); rod("pen_clip2", (62, 0, 8), (62, 0, 11), 1.1, M_CHROME, parent=PN)
q = LY["PHONE"]; PH = frame("PH", q["x"], q["y"], q["rot"]); w, d, h = q["w"], q["d"], q["h"]
rprism("phone", w, d, q["r"], 0, h, principled("phone_frame", srgb("#3a3d43"), 0.28, metal=0.95), bev=1.8, parent=PH)
rprism("phone_glass", w - 3.8, d - 3.8, q["r"] - 1.9, h - 0.1, h + 0.05, M_GLASS, parent=PH)
M_LOCK = principled("lock", (0, 0, 0), 0.06, coat=1.0); t_ = nodes(M_LOCK)[0].new("ShaderNodeTexImage"); t_.image = bpy.data.images.load(f"{A}/gen/phone3.png")
nodes(M_LOCK)[1].new(t_.outputs["Color"], nodes(M_LOCK)[2].inputs["Emission Color"]); nodes(M_LOCK)[2].inputs["Emission Strength"].default_value = 0.8
top_uv(rprism("phone_lcd", w - 7, d - 7, q["r"] - 3.5, h, h + 0.08, M_LOCK, parent=PH), -w / 2 + 3.5, w / 2 - 3.5, -d / 2 + 3.5, d / 2 - 3.5)
mx, my = -392.0, -70.0
cyl("mugmat", mx, my, 0, 3.0, 50, 50, principled("cork", srgb("#8d6b48"), 0.9), bev=0.8)
cyl("mug", mx, my, 3, 98, 41, 41, M_CERAMIC, bev=1.5, caps=False)
cyl("mug_in", mx, my, 7, 98, 37.5, 37.5, M_CERAMIC, caps=False)
cyl("mug_base", mx, my, 3, 7, 41, 41, M_CERAMIC)
cyl("coffee", mx, my, 73, 74, 37.6, 37.6, M_COFFEE)
cyl("mug_rim", mx, my, 97.9, 98.2, 41, 37.5, M_CERAMIC, caps=False)
bpy.ops.mesh.primitive_torus_add(major_radius=24 * MM, minor_radius=5.5 * MM, major_segments=48, minor_segments=20,
                                 location=((mx - 41) * MM, my * MM, 53 * MM), rotation=(math.radians(90), 0, 0))
hd = bpy.context.active_object; hd.data.materials.append(M_CERAMIC); hd.data.shade_smooth()
cutter(bpy.context.active_object, cyl("mug_cut", mx, my, -5, 100, 39, 39, M_CERAMIC))      # the handle stops inside the wall
LB = Vector((LY["LAMP"]["x"], LY["LAMP"]["y"], 0)); J1 = LB + Vector((0, 0, 30)); J2 = LB + Vector((48, 95, 200)); J3 = LB + Vector((-30, 10, 330))
cyl("lamp_base", LB.x, LB.y, 0, 18, LY["LAMP"]["r"], LY["LAMP"]["r"], M_LAMP, bev=2)
cyl("lamp_post", LB.x, LB.y, 18, 30, 16, 16, M_LAMP)
for a_, b_ in ((J1, J2), (J2, J3)):
    rod("lamp_arm", a_, b_, 6, M_LAMP); rod("lamp_arm2", a_ + Vector((14, 0, 0)), b_ + Vector((14, 0, 0)), 2.2, M_STEEL)
for j in (J1, J2, J3):
    sphere("lamp_joint", j, 11, M_STEEL)
hdir = (Vector((120, 40, 0)) - J3).normalized()
head = rod("lamp_head", J3 + hdir * 10, J3 + hdir * 85, 30, M_LAMP, seg=64)
head2 = link(bpy.data.objects.new("lamp_shade", None))
sh = cyl("lamp_mouth", 0, 0, 0, 30, 30, 56, M_LAMP, seg=96, caps=False)
sh.location = (J3 + hdir * 85) * MM; sh.rotation_euler = hdir.to_track_quat("Z", "Y").to_euler()
sphere("lamp_bulb", J3 + hdir * 92, 18, M_BULB)
spot = bpy.data.lights.new("lampspot", "SPOT"); spot.energy = 9.0; spot.color = (1.0, 0.82, 0.6); spot.spot_size = math.radians(95)
spot.spot_blend = 0.6; spot.shadow_soft_size = 0.015
so = link(bpy.data.objects.new("lampspot", spot)); so.location = (J3 + hdir * 100) * MM
so.rotation_euler = hdir.to_track_quat("-Z", "Y").to_euler()

# ------------------------------------------------------------------ moved box + committed ghost outline
ROOT, PARTS = build_box(); ROOT.rotation_euler = (0, 0, math.radians(LY["BOX"]["rot"]))
GH = frame("GH", LY["BOX"]["x"], LY["BOX"]["y"], LY["BOX"]["rot"])
B = BOX
def ghost():
    w, d = B["w"], B["d"]; dash, gap, t = 9.0, 6.0, 2.2
    for (ax, ay), (bx, by) in [((-w / 2, -d / 2), (w / 2, -d / 2)), ((w / 2, -d / 2), (w / 2, d / 2)),
                               ((w / 2, d / 2), (-w / 2, d / 2)), ((-w / 2, d / 2), (-w / 2, -d / 2))]:
        ln = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / ln, (by - ay) / ln; p = 0.0
        while p < ln:
            q = min(p + dash, ln); x0, y0, x1, y1 = ax + ux * p, ay + uy * p, ax + ux * q, ay + uy * q
            if abs(ux) > abs(uy):
                box("ghost", min(x0, x1), max(x0, x1), y0 - t / 2, y0 + t / 2, 0.05, 0.35, M_GHOST, parent=GH)
            else:
                box("ghost", x0 - t / 2, x0 + t / 2, min(y0, y1), max(y0, y1), 0.05, 0.35, M_GHOST, parent=GH)
            p += dash + gap
ghost()

# ------------------------------------------------------------------ camera, lights, world
cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 43.5; cam_d.sensor_width = 36
cam = link(bpy.data.objects.new("cam", cam_d)); sc.camera = cam
cam_d.shift_x, cam_d.shift_y = -0.036, 0.034
cam.location = Vector((-0.06, -1.14, 0.88)); tgt = Vector((0.025, 0.055, 0.035))
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
ld = bpy.data.lights.new("key", "AREA"); ld.shape = "RECTANGLE"; ld.size = 1.2; ld.size_y = 0.8; ld.energy = 120; ld.color = (1.0, 0.97, 0.93)
key = link(bpy.data.objects.new("key", ld)); key.location = (-0.9, -0.35, 1.35)
key.rotation_euler = (Vector((0, 0, 0)) - key.location).to_track_quat("-Z", "Y").to_euler()
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
WN, WL = w.node_tree.nodes, w.node_tree.links
env = WN.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(f"{A}/studio_small_09_2k.hdr")
mp = WN.new("ShaderNodeMapping"); tc = WN.new("ShaderNodeTexCoord"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(-60))
WL.new(tc.outputs["Generated"], mp.inputs["Vector"]); WL.new(mp.outputs["Vector"], env.inputs["Vector"])
WL.new(env.outputs["Color"], WN["Background"].inputs["Color"]); WN["Background"].inputs["Strength"].default_value = 0.75

sc.render.engine = "CYCLES"
if os.environ.get("RDEV", "CPU") == "GPU":
    sc.cycles.device = "GPU"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "CUDA"; pr.get_devices()
    for d_ in pr.devices:
        d_.use = d_.type == "CUDA"
else:
    sc.cycles.device = "CPU"; sc.render.threads_mode = "FIXED"; sc.render.threads = int(os.environ.get("RTHREADS", "48"))
sc.cycles.samples = max(SPP, 1); sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.01
sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 8; sc.cycles.glossy_bounces = 4; sc.cycles.transmission_bounces = 4; sc.cycles.caustics_reflective = False
sc.cycles.seed = 7
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = RX, RY, 100
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = 0.0
sc.render.image_settings.file_format = "PNG"

proj = {}
key_ = lambda f: tuple(round(v, 6) for v in plan["frames"][f]["box"].values())
first = {}; [first.setdefault(key_(f), f) for f in range(len(plan["frames"]))]        # identical frames are rendered once
PART, NPART = map(int, os.environ.get("PART", "0/1").split("/")); MINE = set(sorted(first.values())[PART::NPART]) if SPP and NPART > 1 else None
for f in range(F0, F1 + 1):
    if MINE is not None and f not in MINE:
        continue
    fr = plan["frames"][f]; b = fr["box"]
    ROOT.location = (b["xc"] * MM, b["yc"] * MM, 0); ROOT.scale = (b["s"],) * 3
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    rec = []
    for c in fr["checks"]:
        pts = []
        for p in (c["p0"], c["p1"]):
            co = world_to_camera_view(sc, cam, Vector(p) * MM); pts.append((co.x * RX, (1 - co.y) * RY))
        P0, P1 = Vector(c["p0"]) * MM, Vector(c["p1"]) * MM; vis = []
        if (P1 - P0).length > 1e-6:
            for k in range(24):
                dv = P0.lerp(P1, (k + 0.5) / 24) - cam.location
                hit, *_, ob, _m = sc.ray_cast(dg, cam.location, dv.normalized(), distance=dv.length - 0.0012)
                vis.append(not (hit and not ob.name.startswith("ghost")))
        rec.append(dict(id=c["id"], a=pts[0], b=pts[1], vis=vis))
    # litre grid: 100 mm lines on the box faces that look at the camera
    def px(p):
        co = world_to_camera_view(sc, cam, ROOT.matrix_world @ (Vector(p) / b["s"] * MM)); return (co.x * RX, (1 - co.y) * RY)
    sw_, sd_, sh_ = (B[k] * b["s"] for k in ("w", "d", "h")); X, Y = sw_ / 2, sd_ / 2; faces, grid = [], []
    loc = ROOT.matrix_world.inverted() @ cam.location; gx = [g * 100.0 for g in range(1, 5) if g * 100 < sw_ - 1]; gy = [g * 100.0 for g in range(1, 5) if g * 100 < sd_ - 1]; gz = [g * 100.0 for g in range(1, 5) if g * 100 < sh_ - 1]
    faces.append([px(p) for p in ((-X, -Y, sh_), (X, -Y, sh_), (X, Y, sh_), (-X, Y, sh_))])
    grid += [[px((-X + g, -Y, sh_)), px((-X + g, Y, sh_))] for g in gx] + [[px((-X, -Y + g, sh_)), px((X, -Y + g, sh_))] for g in gy]
    faces.append([px(p) for p in ((-X, -Y, 0), (X, -Y, 0), (X, -Y, sh_), (-X, -Y, sh_))])
    grid += [[px((-X + g, -Y, 0)), px((-X + g, -Y, sh_))] for g in gx] + [[px((-X, -Y, g)), px((X, -Y, g))] for g in gz]
    sx_ = None if abs(loc.x) < B["w"] / 2 * MM else (X if loc.x > 0 else -X)
    if sx_ is not None:
        faces.append([px(p) for p in ((sx_, -Y, 0), (sx_, Y, 0), (sx_, Y, sh_), (sx_, -Y, sh_))])
        grid += [[px((sx_, -Y + g, 0)), px((sx_, -Y + g, sh_))] for g in gy] + [[px((sx_, -Y, g)), px((sx_, Y, g))] for g in gz]
    proj[f] = dict(segs=rec, faces=faces, grid=grid)
    if SPP > 0:
        sc.render.filepath = os.path.join(OUT, f"f{f:04d}.png"); bpy.ops.render.render(write_still=True)
json.dump(proj, open(os.path.join(OUT, f"proj_{F0:04d}_{F1:04d}.json" if NPART == 1 else f"part{PART}.json"), "w"))
if os.environ.get("CLIP"): exec(open("check_clip.py").read())
print("DONE", F0, F1)
