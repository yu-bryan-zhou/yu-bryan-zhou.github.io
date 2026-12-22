"""Blender 4.5: build the desk scene from plan.json, render frames, project every measured segment.
Run: blender -b --factory-startup --python-exit-code 1 -P render_blend.py -- plan.json outdir first last res_x res_y samples"""
import bpy, bmesh, json, math, sys, os
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index("--") + 1:]
plan = json.load(open(argv[0])); OUT = argv[1]; F0, F1 = int(argv[2]), int(argv[3])
RX, RY, SPP = int(argv[4]), int(argv[5]), int(argv[6])
L = plan["layout"]; MM = 0.001
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)


def mat(name, rgb, rough=0.5, metal=0.0, coat=0.0, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1); p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal; p.inputs["Coat Weight"].default_value = coat
    if emit:
        p.inputs["Emission Color"].default_value = (*emit, 1); p.inputs["Emission Strength"].default_value = 1.0
    return m


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def box(name, x0, x1, y0, y1, z0, z1, m, bevel=0.0015):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0))) * MM
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.data.materials.append(m)
    if bevel:
        b = o.modifiers.new("bev", "BEVEL"); b.width = bevel; b.segments = 4; b.limit_method = "ANGLE"
    for p in me.polygons:
        p.use_smooth = True
    return o


def cyl(name, cx, cy, r, z0, z1, m, verts=128, bevel=0.002):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r * MM, radius2=r * MM, depth=(z1 - z0) * MM)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.data.materials.append(m)
    o.location = (cx * MM, cy * MM, (z0 + z1) / 2 * MM)
    if bevel:
        b = o.modifiers.new("bev", "BEVEL"); b.width = bevel; b.segments = 4; b.limit_method = "ANGLE"
    me.shade_smooth() if hasattr(me, "shade_smooth") else None
    return o


# ---- materials (soft studio palette)
M_TABLE = mat("table", srgb("#d9d3c8"), 0.6)
M_BOX = mat("box", srgb("#45a592"), 0.32, coat=0.3)
M_LAP = mat("laptop", srgb("#9a9ea6"), 0.3, metal=0.9)
M_LAPK = mat("laptop_dark", srgb("#2a2d33"), 0.5)
M_BOT = mat("bottle", srgb("#27406a"), 0.42, coat=0.2)
M_CAP = mat("cap", srgb("#d9d6cf"), 0.45)
M_FILE = mat("filebox", srgb("#b48a5c"), 0.85)
def handhole(m, y0, cx, cz, hw, hh):
    nt = m.node_tree; N = nt.nodes; Lk = nt.links; p = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); Lk.new(tc.outputs["Object"], sep.inputs[0])
    def cond(sock, lo, hi):
        a = N.new("ShaderNodeMath"); a.operation = "GREATER_THAN"; Lk.new(sock, a.inputs[0]); a.inputs[1].default_value = lo
        b = N.new("ShaderNodeMath"); b.operation = "LESS_THAN"; Lk.new(sock, b.inputs[0]); b.inputs[1].default_value = hi
        m_ = N.new("ShaderNodeMath"); m_.operation = "MULTIPLY"; Lk.new(a.outputs[0], m_.inputs[0]); Lk.new(b.outputs[0], m_.inputs[1]); return m_.outputs[0]
    cx_ = cond(sep.outputs[0], (cx - hw) * MM, (cx + hw) * MM); cz_ = cond(sep.outputs[2], (cz - hh) * MM, (cz + hh) * MM); cy_ = cond(sep.outputs[1], -1, (y0 + 0.5) * MM)
    m1 = N.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; Lk.new(cx_, m1.inputs[0]); Lk.new(cz_, m1.inputs[1])
    m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; Lk.new(m1.outputs[0], m2.inputs[0]); Lk.new(cy_, m2.inputs[1])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; Lk.new(m2.outputs[0], mix.inputs["Factor"])
    mix.inputs["A"].default_value = p.inputs["Base Color"].default_value[:]; mix.inputs["B"].default_value = (*srgb("#4a3624"), 1)
    Lk.new(mix.outputs["Result"], p.inputs["Base Color"])
M_NB = mat("notebook", srgb("#22314a"), 0.6)
M_PAGE = mat("pages", srgb("#f3efe6"), 0.8)
M_PEN = mat("pen", srgb("#1f1f22"), 0.3, metal=0.3)
M_MUG = mat("mug", srgb("#f2efe9"), 0.25, coat=0.4)
M_PHONE = mat("phone", srgb("#1c1d21"), 0.15, coat=0.6)
M_POT = mat("pot", srgb("#c07a5c"), 0.7)
M_LEAF = mat("leaf", srgb("#5d8a55"), 0.55)
M_GHOST = mat("ghost", srgb("#4b5563"), 0.9)

# ---- table
box("table", -1600, 1600, -1600, 1600, -30, 0, M_TABLE, bevel=0)

# ---- measured neighbours (exact extents from plan.json)
lp = L["LAPTOP"]
box("laptop", lp["x0"], lp["x1"], lp["y0"], lp["y1"], 0, lp["h"], M_LAP, bevel=0.002)
box("laptop_seam", lp["x0"] + 3, lp["x1"] - 3, lp["y0"] + 3, lp["y1"] - 3, 7.6, 8.4, M_LAPK, bevel=0)   # inset: never outside the shell
bt = L["BOTTLE"]
cyl("bottle", bt["cx"], bt["cy"], bt["r"], 0, bt["h"], M_BOT)
cyl("bottle_cap", bt["cx"], bt["cy"], bt["r"] - 6, bt["h"], bt["h"] + 28, M_CAP)
fb = L["FILEBOX"]
box("filebox", fb["x0"], fb["x1"], fb["y0"], fb["y1"], 0, fb["h"], M_FILE, bevel=0.0015)
handhole(M_FILE, fb["y0"], 0, 172, 42, 11)
nb = L["NOTEBOOK"]
box("nb_bottom", nb["x0"], nb["x1"], nb["y0"], nb["y1"], 0, 1.2, M_NB, bevel=0.0004)
box("nb_pages", nb["x0"] + 2, nb["x1"] - 3, nb["y0"] + 2, nb["y1"] - 2, 1.2, nb["h"] - 1.2, M_PAGE, bevel=0)
box("nb_top", nb["x0"], nb["x1"], nb["y0"], nb["y1"], nb["h"] - 1.2, nb["h"], M_NB, bevel=0.0004)

# ---- set dressing (kept clear of every measured segment)
pen = cyl("pen", 0, 0, 4.5, -70, 70, M_PEN, verts=32, bevel=0.0008)
pen.rotation_euler = (0, math.radians(90), math.radians(28)); pen.location = (-20 * MM, -200 * MM, (nb["h"] + 4.5) * MM)
box("phone", -330, -258, -300, -150, 0, 8, M_PHONE, bevel=0.003)
cyl("pot", -330, 250, 55, 0, 95, M_POT, verts=96)
for i, (dx, dy, dz, r) in enumerate([(0, 0, 135, 55), (-30, 20, 165, 40), (32, -12, 170, 38), (5, 25, 195, 32)]):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r * MM, location=((-330 + dx) * MM, (250 + dy) * MM, dz * MM))
    s = bpy.context.active_object; s.data.materials.append(M_LEAF); s.data.shade_smooth()

# ---- the moved / resized box: mesh with base-centre origin so scale keeps it on the table
B = L["BOX"]
BX = box("BOX", -B["w"] / 2, B["w"] / 2, -B["d"] / 2, B["d"] / 2, 0, B["h"], M_BOX, bevel=0.002)
box("BOX_lid_line", -B["w"] / 2 + 0.6, B["w"] / 2 - 0.6, -B["d"] / 2 + 0.6, B["d"] / 2 - 0.6, B["h"] - 16.5, B["h"] - 15.5, mat("groove", srgb("#3a8a7a"), 0.4), bevel=0).parent = BX

# ghost of the committed footprint: dashes lying on the table (rendered, so the box occludes them)
def ghost():
    w, d = B["w"], B["d"]; dash, gap, t = 9.0, 6.0, 2.2
    edges = [((-w / 2, -d / 2), (w / 2, -d / 2)), ((w / 2, -d / 2), (w / 2, d / 2)), ((w / 2, d / 2), (-w / 2, d / 2)), ((-w / 2, d / 2), (-w / 2, -d / 2))]
    for (ax, ay), (bx, by) in edges:
        ln = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / ln, (by - ay) / ln; p = 0.0
        while p < ln:
            q = min(p + dash, ln); x0, y0, x1, y1 = ax + ux * p, ay + uy * p, ax + ux * q, ay + uy * q
            if abs(ux) > abs(uy):
                box("ghost", min(x0, x1), max(x0, x1), y0 - t / 2, y0 + t / 2, 0.05, 0.35, M_GHOST, bevel=0)
            else:
                box("ghost", x0 - t / 2, x0 + t / 2, min(y0, y1), max(y0, y1), 0.05, 0.35, M_GHOST, bevel=0)
            p += dash + gap
ghost()

# ---- camera + light
cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 42; cam_d.sensor_width = 36
cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam.location = Vector((-0.46, -0.84, 0.74)); tgt = Vector((-0.07, -0.025, 0.03))
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
ld = bpy.data.lights.new("key", "AREA"); ld.size = 1.4; ld.energy = 170
key = bpy.data.objects.new("key", ld); sc.collection.objects.link(key); key.location = (-0.75, -0.25, 1.5)
key.rotation_euler = (Vector((0, 0, 0)) - key.location).to_track_quat("-Z", "Y").to_euler()
ld2 = bpy.data.lights.new("fill", "AREA"); ld2.size = 2.0; ld2.energy = 45
fill = bpy.data.objects.new("fill", ld2); sc.collection.objects.link(fill); fill.location = (0.9, -0.9, 1.0)
fill.rotation_euler = (Vector((0, 0, 0)) - fill.location).to_track_quat("-Z", "Y").to_euler()
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.85, 0.86, 0.88, 1); w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.32

# ---- render settings
sc.render.engine = "CYCLES"
if os.environ.get("RDEV", "CPU") == "GPU":
    sc.cycles.device = "GPU"
    pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "CUDA"; pr.get_devices()
    for d in pr.devices:
        d.use = d.type == "CUDA"
else:
    sc.cycles.device = "CPU"; sc.render.threads_mode = "FIXED"; sc.render.threads = int(os.environ.get("RTHREADS", "48"))
sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.use_adaptive_sampling = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = RX, RY, 100
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.image_settings.file_format = "PNG"; sc.render.film_transparent = False

deps = None
proj = {}
for f in range(F0, F1 + 1):
    fr = plan["frames"][f]; b = fr["box"]
    BX.location = (b["xc"] * MM, b["yc"] * MM, 0); BX.scale = (b["s"], b["s"], b["s"])
    bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
    rec = []
    for c in fr["checks"]:
        pts = []
        for p in (c["p0"], c["p1"]):
            co = world_to_camera_view(sc, cam, Vector(p) * MM)
            pts.append((co.x * RX, (1 - co.y) * RY))
        # visibility: sample 9 interior points of the segment, ray-cast from the camera
        hidden = 0
        P0, P1 = Vector(c["p0"]) * MM, Vector(c["p1"]) * MM
        for k in range(1, 10):
            q = P0.lerp(P1, k / 10); d = q - cam.location; dist = d.length
            hit, loc, nrm, idx, ob, mtx = sc.ray_cast(deps, cam.location, d.normalized(), distance=dist - 0.0008)
            if hit and not ob.name.startswith("ghost"):
                hidden += 1
        rec.append(dict(id=c["id"], a=pts[0], b=pts[1], hidden=hidden))
    gh = {}
    for nm, p in (("c00", (-B["w"] / 2, -B["d"] / 2, 0)), ("c11", (B["w"] / 2, B["d"] / 2, 0))):
        co = world_to_camera_view(sc, cam, Vector(p) * MM); gh[nm] = (co.x * RX, (1 - co.y) * RY)
    proj[f] = dict(segs=rec)
    if SPP > 0:
        sc.render.filepath = os.path.join(OUT, f"f{f:04d}.png"); bpy.ops.render.render(write_still=True)
json.dump(proj, open(os.path.join(OUT, f"proj_{F0:04d}_{F1:04d}.json"), "w"))
print("DONE", F0, F1)
