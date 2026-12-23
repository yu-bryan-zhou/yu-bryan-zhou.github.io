"""Desk scene, v6 (Blender 4.5, Cycles on CUDA). blender -b --factory-startup -P desk6.py -- MODE ...
 props                                   box volume from the mesh -> props6.json
 look OUT.png VIEW W H SPP [frame]       one still (VIEW: full or a close-up)
 render plan6.json OUTDIR W H SPP        the clip; frames that share a box state are rendered once; PART=k/n splits the work"""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from geo import *
[bpy.data.objects.remove(o, do_unlink=True) for o in list(bpy.data.objects)]
import laptop6, props6, outline6 as O
A, G = HERE + "/assets", HERE + "/assets/gen"; argv = sys.argv[sys.argv.index("--") + 1:]; MODE = argv[0]; ENV = lambda k, d: type(d)(os.environ.get(k, d))
ROOT, BODY, HARD, HULL = props6.box(G); ROOT.rotation_euler = (0, 0, math.radians(O.BOX["rot"])); place = lambda b: (setattr(ROOT, "location", (b["xc"] * MM, b["yc"] * MM, 0)), setattr(ROOT, "scale", (b["s"],) * 3))
if MODE == "props":
    bpy.context.view_layer.update(); v = volume(HULL); print("closed box", v, "boards", sum(volume(o) for o in BODY), "brass", sum(volume(o) for o in HARD)); json.dump(dict(volume_mm3=v), open(HERE + "/props6.json", "w")); sys.exit()
place(dict(xc=O.BOX["x"], yc=O.BOX["y"], s=1.0))
props6.desk(A); props6.wall(A); q = O.LAPTOP; LAP = empty("LAP", (q["x"], q["y"], 0), q["rot"]); _, lp = laptop6.build(G, LAP); PHN, phg = props6.phone(G); props6.notebook(A); props6.pen(); props6.bottle(); props6.mug(A); LMP, bulb = props6.lamp(); props6.books(A, G)
PLANT, _ = props6.gltf(f"{A}/potted_plant_04/potted_plant_04.gltf", "PLANT", (-400, 345, 0), 40, .82)
def gain(m, v): m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = v
gain(lp["gl"], ENV("SCREEN", 1.3)); gain(phg, ENV("PHONE", .7)); gain(bulb, ENV("BULB", 110.0))

# ------------------------------------------------------------------ light: a tall window on the left, a dim room around it, the lamp
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; N, Lk = w.node_tree.nodes, w.node_tree.links
hd = ENV("HDRI", "brown_photostudio_04"); e = N.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(f"{A}/{hd}/{hd}_4k.hdr"); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(ENV("ENVROT", 150.0))); tc = N.new("ShaderNodeTexCoord")
Lk.new(tc.outputs["Generated"], mp.inputs[0]); Lk.new(mp.outputs[0], e.inputs[0]); Lk.new(e.outputs[0], N["Background"].inputs[0]); N["Background"].inputs[1].default_value = ENV("ENVS", .20)
def light(name, kind, p, t, pw, col, **k):
    l = bpy.data.lights.new(name, kind); l.energy = pw; l.color = col; [setattr(l, a, b) for a, b in k.items()]; o = link(bpy.data.objects.new(name, l)); o.location = p; o.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False; return o
WT, WIN = Vector((.05, .03, .10)), ENV("WIN", 200.0); az, el, WD, WS = math.radians(ENV("WAZ", 180.0)), math.radians(ENV("WEL", 30.0)), ENV("WDIST", 2.6), ENV("WSIZE", 1.0)
WC = WT + WD * Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))); fw = (WT - WC).normalized(); rt = fw.cross(Vector((0, 0, 1))).normalized(); upv = rt.cross(fw)
for i in range(2):                                      # 2 x 3 panes with glazing bars, so highlights look like a window
    for j in range(3): c = WC + (rt * (i - .5) * .50 + upv * (j - 1) * .44) * WS; light(f"pane{i}{j}", "AREA", c, c + fw, WIN / 6, (1.0, .975, .94), shape="RECTANGLE", size=.455 * WS, size_y=.40 * WS)
def only(l, *names):                                    # light linking: this lamp touches the named objects alone
    k = bpy.data.collections.new(l.name + "_to"); [k.objects.link(o) for o in bpy.data.objects if o.name.startswith(names)]; l.light_linking.receiver_collection = k; l.visible_diffuse = False
only(light("glint", "AREA", (-1.15, -3.1, .95), (.2, .3, .15), ENV("GLINT", 260.0), (1.0, .97, .93), shape="RECTANGLE", size=.8, size_y=1.5), "book")      # room light on the foil lettering
only(light("pane_far", "AREA", (.40, -3.0, 1.02), (-.2, .13, .12), ENV("SHEEN", 4.0), (.90, .95, 1.0), shape="RECTANGLE", size=.55, size_y=.8), "lap_glass", "ph_glass")      # a far window mirrored faintly in the glass
if ENV("SUN", 0.0):                                     # low sun through the same kind of window: soft-edged light with glazing-bar shadows
    a2, e2 = math.radians(ENV("SAZ", 205.0)), math.radians(ENV("SEL", 27.0)); D = Vector((math.cos(a2) * math.cos(e2), math.sin(a2) * math.cos(e2), math.sin(e2))); SP = Vector((ENV("SX", .15), .474, ENV("SZ", .25))); light("sun", "SUN", SP + D * 3, SP, ENV("SUN", 0.0), (1.0, .86, .68), angle=math.radians(1.6))
    c = SP + D * 1.9; r2 = D.cross(Vector((0, 0, 1))).normalized(); u2 = r2.cross(D); gm = Mat("gobo", Base_Color=(.3, .3, .3), Roughness=1.0).m; hw_, hh_, bar, big = ENV("SW", .30), ENV("SH", .34), .022, 6.0
    def quad(x0, x1, y0, y1):
        me = bpy.data.meshes.new("gobo"); me.from_pydata([c + r2 * x + u2 * y for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [], [(0, 1, 2, 3)]); me.materials.append(gm); o = link(bpy.data.objects.new("gobo", me)); o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
    quad(-big, -hw_, -big, big); quad(hw_, big, -big, big); quad(-hw_, hw_, hh_, big); quad(-hw_, hw_, -big, -hh_); quad(-bar / 2, bar / 2, -hh_, hh_); quad(-hw_, hw_, .06 - bar / 2, .06 + bar / 2)
cam = bpy.data.cameras.new("cam"); co = link(bpy.data.objects.new("cam", cam)); sc.camera = co; cam.sensor_width = 36; cam.clip_start = .05
CAM, TGT, LENS, SHX, SHY = (-60, -1140, 880), (25, 55, 35), 48.5, -.014, .0465
VIEWS = dict(laptop=((-150, 60, 70), 118), box=((208, 70, 50), 170), latch=((205, 0, 50), 420), right=((300, 250, 130), 95), books=((250, 270, 150), 170), lamp=((430, 230, 190), 150), front=((190, -180, 0), 95), phone=((67, -150, 0), 190), note=((280, -180, 0), 150), mug=((-370, -80, 50), 260), bottle=((62, 262, 130), 190), left=((-300, 60, 100), 95), plant=((-400, 340, 120), 200))
def setcam(view):
    co.location = Vector(CAM) * MM; t, f = VIEWS.get(view, (TGT, LENS)); co.rotation_euler = (Vector(t) * MM - co.location).to_track_quat("-Z", "Y").to_euler(); cam.lens = f; cam.shift_x, cam.shift_y = (0, 0) if view in VIEWS else (SHX, SHY)
    cam.dof.use_dof = view not in VIEWS; cam.dof.focus_distance = (Vector((208, 60, 60)) * MM - co.location).length; cam.dof.aperture_fstop = ENV("FSTOP", 8.0)
pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "CUDA"; pr.get_devices()
for d in pr.devices: d.use = d.type == "CUDA"
sc.render.engine = "CYCLES"; c = sc.cycles; c.device = "GPU"; c.use_adaptive_sampling = True; c.adaptive_threshold = .008; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 10; c.glossy_bounces = 6; c.sample_clamp_indirect = 5; c.blur_glossy = .5; c.caustics_reflective = False; c.caustics_refractive = False; c.seed = 7; c.use_light_tree = True
vs = sc.view_settings; vs.view_transform = "AgX"; vs.look = ENV("LOOK", "AgX - High Contrast"); vs.exposure = ENV("EXPO", .28); sc.render.image_settings.file_format = "PNG"; sc.render.use_persistent_data = True
def size(W, H, spp): sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100; c.samples = spp
if MODE == "look":
    OUT, VIEW = argv[1:3]; size(*map(int, argv[3:6])); setcam(VIEW)
    if len(argv) > 6: place(json.load(open(HERE + "/plan6.json"))["frames"][int(argv[6])]["box"])
    sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)

if MODE == "clay":                                      # the model as a viewport shows it: plain grey shapes, grid floor, the box selected
    OUT = argv[1]; size(1000, 796, 64); setcam("full"); cam.lens, cam.shift_x, cam.shift_y = 39, .0, .02; cam.dof.use_dof = False; co.location = Vector((330, -1080, 860)) * MM; co.rotation_euler = (Vector((55, 70, 50)) * MM - co.location).to_track_quat("-Z", "Y").to_euler()
    [setattr(o, "hide_render", True) for o in list(bpy.data.objects) if o.type == "LIGHT" or o.name.startswith(("table", "wall", "gobo"))]; clay = Mat("clay", Base_Color=(.36, .37, .39), Roughness=.7).m; sel = Mat("sel", Base_Color=(.42, .38, .33), Roughness=.7).m
    kids = lambda o: [o] + [q for c_ in o.children for q in kids(c_)]; mine = [o for o in kids(ROOT) if o.type == "MESH"]
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.hide_render: m_ = sel if o in mine else clay; [setattr(s_, "material", m_) for s_ in o.material_slots]
    gd = Mat("grid", Roughness=1.0); X, Y, Z = gd.xyz(gd.co()); ln = lambda v, p, t: gd.f("LESS_THAN", gd.f("ABSOLUTE", gd.f("SUBTRACT", gd.f("FRACT", gd.f("ADD", gd.f("DIVIDE", v, p), .5)), .5)), t); k = gd.f("MAXIMUM", gd.f("MAXIMUM", ln(X, .1, .010), ln(Y, .1, .010)), gd.f("MULTIPLY", gd.f("MAXIMUM", ln(X, .5, .004), ln(Y, .5, .004)), 1.0)); gd.set(Base_Color=gd.mix(k, (.040, .043, .050), (.085, .09, .10))); rr("gridfloor", 6000, 6000, 1, [(0, -2), (0, 0)], gd.m)
    N["Background"].inputs[1].default_value = 1.0; [Lk.remove(l_) for l_ in list(N["Background"].inputs[0].links)]; N["Background"].inputs[0].default_value = (.34, .36, .40, 1); light("k", "AREA", (-1.0, -.8, 1.6), (.1, .1, 0), 34, (1, 1, 1), size=.9); light("k2", "AREA", (1.2, .4, 1.1), (.1, .1, 0), 9, (.8, .9, 1), size=1.0)
    vs.view_transform = "Standard"; vs.look = "None"; vs.exposure = 0; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
    wh = bpy.data.materials.new("wh"); wh.use_nodes = True; wh.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, 1, 1, 1); wh.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 5; bk = Mat("bk", Base_Color=(0, 0, 0), Roughness=1.0).m
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.hide_render: m_ = wh if o in mine else bk; [setattr(s_, "material", m_) for s_ in o.material_slots]
    N["Background"].inputs[1].default_value = 0; size(1000, 796, 16); c.use_denoising = False; c.max_bounces = 0; sc.render.filepath = OUT.replace(".png", "_mask.png"); bpy.ops.render.render(write_still=True)

if MODE == "render":                                    # OUTDIR gets f####.png and part#.json: gap lines, visibility, box faces, true footprint in pixels
    from bpy_extras.object_utils import world_to_camera_view as w2c
    plan = json.load(open(argv[1])); OUT = argv[2]; RW, RH, SPP = map(int, argv[3:6]); os.makedirs(OUT, exist_ok=True); size(RW, RH, max(SPP, 1)); setcam("full"); B = O.BOX
    first = {}; key = lambda f: tuple(round(v, 6) for v in f["box"].values()); [first.setdefault(key(f), i) for i, f in enumerate(plan["frames"])]
    PART, NP = map(int, ENV("PART", "0/1").split("/")); todo = sorted(first.values())[PART::NP][::-1 if ENV("REV", 0) else 1]; px = lambda p: (lambda q: (q.x * RW, (1 - q.y) * RH))(w2c(sc, co, p))
    def seen(dg, p, q, n):                              # is each of n points between p and q visible from the camera?
        r = []
        for k in range(n): d = p.lerp(q, (k + .5) / n) - co.location; r.append(not sc.ray_cast(dg, co.location, d.normalized(), distance=d.length - .0015)[0])
        return r
    HULL.hide_viewport = True; proj = {}; w_, d_ = B["w"] / 2, B["d"] / 2; cor = [O.rot(p, B["rot"], (B["x"], B["y"])) for p in ((-w_, -d_), (w_, -d_), (w_, d_), (-w_, d_))]
    for f in todo:
        fr = plan["frames"][f]; b = fr["box"]; place(b); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); segs = []
        for ck in fr["checks"]:
            p, q = (Vector(ck[k]) * MM for k in ("p0", "p1")); segs.append(dict(id=ck["id"], a=px(p), b=px(q), vis=seen(dg, p, q, 48) if (q - p).length > 1e-6 else []))
        X, Y, Z = (B[k] * b["s"] / (2 if k != "h" else 1) for k in ("w", "d", "h")); W3 = lambda p: px(ROOT.matrix_world @ (Vector(p) / b["s"] * MM)); lx = (ROOT.matrix_world.inverted() @ co.location).x; sx = 0 if abs(lx) < B["w"] / 2 * MM else (1 if lx > 0 else -1)
        faces = [[W3(p) for p in ((-X, -Y, Z), (X, -Y, Z), (X, Y, Z), (-X, Y, Z))], [W3(p) for p in ((-X, -Y, 0), (X, -Y, 0), (X, -Y, Z), (-X, -Y, Z))]] + ([[W3((sx * X, y, z)) for y, z in ((-Y, 0), (Y, 0), (Y, Z), (-Y, Z))]] if sx else [])
        ghost = [dict(a=px(Vector((*m, .3)) * MM), b=px(Vector((*n, .3)) * MM), vis=seen(dg, Vector((*m, .3)) * MM, Vector((*n, .3)) * MM, 60)) for m, n in zip(cor, cor[1:] + cor[:1])]
        proj[f] = dict(segs=segs, faces=faces, ghost=ghost)
        fp = f"{OUT}/f{f:04d}.png"
        if SPP and not os.path.exists(fp): sc.render.filepath = fp; bpy.ops.render.render(write_still=True); print("FRAME", f, flush=True)
    json.dump(proj, open(f"{OUT}/proj{PART:02d}.json" if SPP else f"{OUT}/proj.json", "w")); print("PROJ", len(proj))

if MODE == "verify":                                    # shortest distance between the meshes themselves, against the numbers in the labels
    from mathutils.bvhtree import BVHTree
    plan = json.load(open(argv[1]))["frames"]; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); by = lambda *n: [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(n)]
    def geom(objs):
        V, T = [], []
        for o in objs: ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles(); n = len(V); V += [o.matrix_world @ v.co for v in me.vertices]; T += [tuple(n + i for i in t.vertices) for t in me.loop_triangles]; ev.to_mesh_clear()
        return V, BVHTree.FromPolygons(V, T)
    tg = dict(laptop=by("lap_base", "lap_lid", "lap_glass", "lap_gasket"), phone=by("ph_body", "ph_glass"), notebook=by("nb_back", "nb_front", "nb_spine"), pen=by("pen_body", "pen_clip"), bottle=by("bt_body", "bt_foot", "bt_cap"), lamp=by("lamp_base"), books=[o for o in by("book")]); tg = {k: geom(v) for k, v in tg.items()}; worst = 0
    for f in map(int, argv[2].split(",")):
        fr = plan[f]; place(fr["box"]); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); Vb, Tb = geom(BODY); row = []
        for c_ in fr["checks"]:
            k = c_["id"]
            if k in tg: V, T = tg[k]; z_ = c_["p0"][2] * MM; m = min(min(T.find_nearest(p)[3] for p in Vb + [Vector((p.x, p.y, z_)) for p in Vb]), min(Tb.find_nearest(p)[3] for p in V)) / MM; worst = max(worst, abs(m - c_["value"])); row.append(f"{k} {c_['value']:.2f}/{m:.2f}")
            elif k == "width": xs = [(ROOT.matrix_world.inverted() @ p).x for p in Vb]; m = (max(xs) - min(xs)) / MM * fr["box"]["s"]; worst = max(worst, abs(m - c_["value"])); row.append(f"width {c_['value']:.2f}/{m:.2f}")
        print("VERIFY", f, "label/mesh mm:", "  ".join(row))
    print("VERIFY worst difference", round(worst, 3), "mm")
