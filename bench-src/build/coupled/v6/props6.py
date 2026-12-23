"""Everything on the desk except the laptop. Footprints come from outline6.py."""
from geo import *
import outline6 as O, layout6 as L

def desk(A):
    """solid oak top: 140 mm boards at true grain scale, satin varnish"""
    m = Mat("desk", Coat_Weight=.22, Coat_Roughness=.28); x, y, z = m.xyz(m.co()); bw = .140; q = m.f("DIVIDE", m.f("ADD", y, 5.047), bw); i = m.f("FLOOR", q); f = m.f("SUBTRACT", q, i)
    wn = m.n("TexWhiteNoise", {"W": i}, noise_dimensions="1D"); r, g, b = m.xyz(wn.outputs["Color"]); fl = m.f("SUBTRACT", m.f("MULTIPLY", m.f("GREATER_THAN", g, .5), 2.0), 1.0)
    v = m.vec(m.f("ADD", m.f("MULTIPLY", x, fl), m.f("MULTIPLY", r, 7.3)), m.f("ADD", y, m.f("MULTIPLY", g, 3.1))); im = lambda n, nc: m.img(f"{A}/oak_veneer_05/{n}_4k.jpg", v, nc)
    c = m.mix(1.0, m.hsv(im("diff", 0), .5, 1.04, 1.0), (1.0, .975, .885), "MULTIPLY"); c = m.mix(1.0, c, m.n("CombineColor", {0: m.rng(b, 0, 1, .90, 1.10, 0), 1: m.rng(b, 0, 1, .89, 1.09, 0), 2: m.rng(b, 0, 1, .86, 1.08, 0)}).outputs[0], "MULTIPLY")
    e = m.f("MINIMUM", f, m.f("SUBTRACT", 1.0, f)); j = m.rng(e, .0009, .0030, 1.0, 0.0); c = m.mix(m.f("MULTIPLY", j, .55), c, (.10, .055, .03)); wear = m.noise(m.co(), 3.2, 6, .62, .4)
    m.set(Base_Color=c, Roughness=m.f("ADD", m.f("MULTIPLY", im("rough", 1), .75), m.rng(wear, .3, .7, -.02, .10)), Coat_Roughness=m.rng(wear, .3, .72, .22, .40), Normal=m.bump(m.f("SUBTRACT", 1.0, j), .35, .0003, m.nmap(im("nor", 1), .75)))
    return rr("table", 3400, 2170, 3, prof(-32, 0, 0, 1.5), m.m, None, cy=-615)

def wall(A):
    """rolled matt paint: faint stipple, a slightly uneven plaster under it"""
    m = Mat("wall", Base_Color=(.60, .585, .555), Roughness=.82); m.p.inputs["Specular IOR Level"].default_value = .3; v = m.co(); a = m.noise(v, 420, 3, .55); b = m.noise(v, 5.5, 3, .5); k = m.rng(m.noise(v, 1.7, 4, .6), .3, .7, 0, 1)
    m.set(Base_Color=m.mix(k, (.585, .57, .54), (.615, .60, .57)), Normal=m.bump(m.f("ADD", m.f("MULTIPLY", a, .20), m.f("MULTIPLY", b, 2.2)), .35, .0011)); return rr("wall", 5000, 30, .1, [(0, -900), (0, 1900)], m.m, None, cy=494)

# ------------------------------------------------------------------ the box: walnut boards, box joints, inlaid lid, brass hasp
def box(G):
    B = O.BOX; w, d, h, s, b = B["w"], B["d"], B["h"], B["seam"], B["bev"]; root = empty("BOXROOT"); ms = []
    for n in ("front", "back", "left", "right", "top"):
        m = Mat("wal_" + n, Coat_Weight=.16, Coat_Roughness=.24); u = m.n("TexCoord").outputs["UV"]; c = m.img(f"{G}/box_{n}.png", u, ext="EXTEND"); hh = m.img(f"{G}/box_{n}_h.png", u, 1, "EXTEND"); lu = m.n("RGBToBW", {0: c}).outputs[0]; k = m.noise(m.co(), 24, 5, .6)
        m.set(Base_Color=c, Roughness=m.f("ADD", m.rng(lu, .02, .16, .62, .50), m.rng(k, .3, .7, -.03, .06)), Coat_Roughness=m.rng(k, .3, .7, .18, .32), Normal=m.bump(m.f("ADD", hh, m.f("MULTIPLY", lu, 1.6)), .30, .00018)); ms.append(m.m)
    t = np.linspace(0, math.pi / 2, 6); low = [(b * (1 - math.sin(a)), b * (1 - math.cos(a))) for a in t]; top = [(b * (1 - math.cos(a)), h - b * (1 - math.sin(a))) for a in t]
    g = .16; ch = .45                                   # the lid closes on the base: 0.3 mm hairline between two eased edges
    env = rr("box_envelope", w, d, b, low + [(0, s - g - ch), (ch, s - g), (ch, s + g), (0, s + g + ch)] + top, None, root, n=5); env.hide_render = True      # outer surface of the closed box: this is the measured volume
    parts = [rr("box_base", w, d, b, low + [(0, s - g - ch), (ch, s - g)], ms, root, n=5), rr("box_lid", w, d, b, [(ch, s + g), (0, s + g + ch)] + top, ms, root, n=5)]
    for o in parts:
        me = o.data; N = np.array([p.normal for p in me.polygons]); ax = np.abs(N) * (1, 1, 1.0); k = ax.argmax(1); mi = np.where(k == 2, 4, np.where(k == 1, np.where(N[:, 1] < 0, 0, 1), np.where(N[:, 0] < 0, 2, 3))); me.polygons.foreach_set("material_index", mi.astype(np.int32)); per = np.repeat(mi, [p.loop_total for p in me.polygons])
        def f(c, per=per):
            x, y, z = c.T; H = z / h; return np.c_[np.select([per == 0, per == 1, per == 2, per == 3], [(x + w / 2) / w, (w / 2 - x) / w, (d / 2 - y) / d, (y + d / 2) / d], (x + w / 2) / w), np.where(per == 4, (y + d / 2) / d, H)]
        uv(o, f)
    br = Mat("brass", Metallic=1.0); v = br.co(); k = br.noise(v, 60, 5, .65); sc_ = br.noise(br.co(scale=(300, 4000, 300)), 1, 2); br.set(Base_Color=br.mix(br.rng(k, .3, .75, 0, 1), (.78, .52, .215), (.60, .37, .14)), Roughness=br.f("ADD", br.rng(k, .3, .7, .22, .36), br.f("MULTIPLY", sc_, .06)), Normal=br.bump(k, .08, .0001))
    dk = Mat("slot", Base_Color=(.05, .03, .012), Roughness=.7, Metallic=.6).m; HW = empty("HW", (0, -d / 2, 0), 0, root); HW.rotation_euler = (math.pi / 2, 0, 0); hw = []
    pl = lambda n, w_, h_, r, cy, z0, z1, bev=.28: hw.append(rr(n, w_, h_, r, [(0, z0)] + [(bev * (1 - math.cos(a)), z1 - bev * (1 - math.sin(a))) for a in np.linspace(0, math.pi / 2, 4)], br.m, HW, cy=cy, n=8))
    pl("br_top", 34, 13.5, 2.2, 86.5, 0, 1.2); pl("br_low", 34, 13.5, 2.2, 58.5, 0, 1.2); q = lathe("br_knuckle", [(1.5, -8), (1.9, -7.6), (1.9, 7.6), (1.5, 8)], br.m, HW, n=28, axis="x"); q.location = Vector((0, 80.2, 1.6)) * MM; hw.append(q)
    pl("br_strap", 14.5, 26.5, 4.2, 66.6, 1.5, 2.9, .35); q = lathe("br_knob", [(1.9, 1.2), (1.9, 4.2), (2.9, 4.5), (3.7, 5.3), (3.9, 6.2), (3.5, 7.1), (2.4, 7.7), (.8, 7.95)], br.m, HW, n=48); q.location = Vector((0, 58.6, 0)) * MM; hw.append(q)
    for x in (-12.6, 12.6):
        for y in (86.5, 58.5):
            q = lathe("br_pin", [(1.75, 1.05), (1.72, 1.3), (1.5, 1.62), (1.05, 1.9), (.5, 2.04), (.05, 2.07)], br.m, HW, n=28); q.location = Vector((x, y, 0)) * MM
    return root, parts, hw, env

# ------------------------------------------------------------------ phone, notebook, pen
def phone(G):
    q = O.PHONE; P = empty("PH", (q["x"], q["y"], 0), q["rot"]); w, d, h, r = q["w"], q["d"], q["h"], q["r"]; m = Mat("ph_frame", Base_Color=(.20, .205, .215), Metallic=1.0); g = m.noise(m.co(), 2600, 2); m.set(Roughness=m.f("ADD", .27, m.f("MULTIPLY", g, .10)))
    rr("ph_body", w, d, r, prof(.0, h - .25, 1.5, 1.0, 6), m.m, P, n=18); dark = Mat("ph_line", Base_Color=(.05, .05, .055), Roughness=.5).m
    for sx, y0, ln in ((1, 22, 17), (-1, 34, 9), (-1, 18, 15)): o = rr("ph_btn", ln, 2.7, 1.3, [(0, -1.5), (0, .28), (.2, .42)], m.m, P, n=5); o.rotation_euler = (math.pi / 2, 0, sx * math.pi / 2); o.location = Vector((sx * w / 2, y0, h / 2 - .1)) * MM
    gl = Mat("ph_glass", Base_Color=(.003, .003, .004), IOR=1.5); u = gl.n("TexCoord").outputs["UV"]; im = gl.img(f"{G}/phone.png", u, ext="EXTEND"); v = gl.co(); s = gl.noise(v, 26, 6, .7, 1.6); gl.set(Emission_Color=im, Emission_Strength=1.0, Roughness=gl.rng(s, .46, .76, .015, .20))
    gw, gd = w - 2.6, d - 2.6; o = rr("ph_glass", gw, gd, r - 1.3, [(0, h - .6), (0, h - .28), (.10, h - .10), (.32, h - .02), (.6, h)], gl.m, P, n=18); uv(o, lambda c: np.c_[(c[:, 0] + gw / 2) / gw, (c[:, 1] + gd / 2) / gd]); return P, gl.m

def cloth(name, rgb, A, tex="rough_linen", mm=270, rough=.78, bump=.5, var=.35, mask=None):
    m = Mat(name, Roughness=rough, Sheen_Weight=.05, Sheen_Roughness=.5); m.p.inputs["Specular IOR Level"].default_value = .28; v = m.co(scale=1000 / mm); im = lambda n, nc: m.img(f"{A}/{tex}/{n}_2k.jpg", v, nc, box=.2)
    l = m.n("RGBToBW", {0: im("diff", 0)}).outputs[0]; k = m.rng(l, .05, .42, 1 - var, 1 + var, 0); w = m.rng(m.noise(m.co(), 9, 5, .6), .3, .7, .93, 1.07); c = m.mix(1.0, rgb, m.n("CombineColor", {0: m.f("MULTIPLY", k, w), 1: m.f("MULTIPLY", k, w), 2: m.f("MULTIPLY", k, w)}).outputs[0], "MULTIPLY"); m.set(Base_Color=c, Normal=m.nmap(im("nor", 1), bump)); return m
def paper(name, axis, rgb=(.74, .69, .58), scale=1.0):
    """page edges: fine uneven lines along the leaves"""
    m = Mat(name, Roughness=.9); m.p.inputs["Specular IOR Level"].default_value = .15; s = [1.5, 1.5, 1.5]; s[axis] = 5200 * scale; a = m.noise(m.co(scale=tuple(s)), 1, 2, .6); s[axis] = 1150 * scale; b = m.noise(m.co(scale=tuple(s)), 1, 3, .7)
    k = m.f("ADD", m.f("MULTIPLY", a, .6), m.f("MULTIPLY", b, .4)); m.set(Base_Color=m.mix(m.rng(k, .32, .62, 0, 1), tuple(.74 * c ** 1.08 for c in rgb), rgb), Normal=m.bump(k, .35, .0002)); return m.m
def notebook(A):
    q = O.NOTEBOOK; P = empty("NB", (q["x"], q["y"], 0), q["rot"]); w, d, h, r = q["w"], q["d"], q["h"], q["r"]; m = cloth("nb_cloth", srgb("#16212c"), A, "rough_linen", 200, .78, .6, .34); x, y, z = m.xyz(m.co())
    gr = m.f("SUBTRACT", 1.0, m.rng(m.f("ABSOLUTE", m.f("SUBTRACT", x, -.0935)), .0006, .0026, 1, 0)); old = m.p.inputs["Normal"].links[0].from_socket; m.set(Normal=m.bump(gr, .9, .0011, old))
    t = 2.2; rr("nb_back", w, d, r, prof(0, t, .7, .7, 4), m.m, P, n=10); rr("nb_front", w, d, r, prof(h - t, h, .7, .7, 4), m.m, P, n=10); rr("nb_spine", 3.2, d - 3.6, .9, prof(.6, h - .6, .5, .5, 3), m.m, P, cx=-w / 2 + 1.62, n=5)
    rr("nb_pages", w - 6.4, d - 6.0, (3.2, .4, .4, 3.2), [(.25, t - .1), (0, t + .5), (0, h - t - .5), (.25, h - t + .1)], paper("nb_paper", 2, (.76, .71, .60)), P, cx=-.2, n=6)
    e = Mat("elastic", Base_Color=(.022, .024, .028), Roughness=.72, Sheen_Weight=.3); k = e.noise(e.co(scale=(2600, 60, 60)), 1, 1); e.set(Normal=e.bump(k, .35, .0002)); bx = w / 2 - 25; pts = fillet([(-d / 2 - .55, .3), (-d / 2 - .55, h + .45), (d / 2 + .55, h + .45), (d / 2 + .55, .3)], [0, 1.4, 1.4, 0], 6)
    pts = [pts[0]] + [p for a, b in zip(pts, pts[1:]) for p in ([tuple(np.array(a) + (np.array(b) - np.array(a)) * k / 6) for k in range(1, 7)] if math.dist(a, b) > 20 else [b])]; sweep("nb_band", [(bx, y_, z_) for y_, z_ in pts], ring(6.2, 1.0, .35, 3), e.m, P, up=(0, -1, 0), angle=50)
    rb = Mat("ribbon", Base_Color=srgb("#a8752e"), Roughness=.42, Sheen_Weight=.5, Anisotropic=.5); path = spline([(-66, -d / 2 + 8, 5.6), (-66.3, -d / 2 - 1, 5.2), (-67, -d / 2 - 8, 2.4), (-69, -d / 2 - 17, .55), (-72, -d / 2 - 25, .35), (-75.5, -d / 2 - 32, .7), (-79, -d / 2 - 37, .35)], 10); sweep("nb_ribbon", path, ring(5.2, .28, .1, 2), rb.m, P, angle=50); return P
def pen():
    q = O.PEN; P = empty("PN", (q["x"], q["y"], q["z"]), q["rot"]); lac = Mat("pen_lacquer", Base_Color=(.010, .011, .013), Roughness=.22, Coat_Weight=1.0, Coat_Roughness=.03).m; st = Mat("pen_metal", Base_Color=(.80, .78, .74), Metallic=1.0, Roughness=.16).m
    pr = O.PEN_PROFILE; mi = [1 if (x < -50.9 or 1.55 < x < 4.85 or x > 60.0) else 0 for x, _ in pr[:-1]]; lathe("pen_body", [(r_, x) for x, r_ in pr], [lac, st], P, n=72, axis="x", mi=mi, angle=30)
    path = [(59.5, 0, 3.6), (59.6, 0, 5.4), (58.8, 0, 6.5), (57, 0, 6.9), (45, 0, 6.75), (32, 0, 6.2), (24, 0, 5.75), (21.5, 0, 5.8), (19.5, 0, 6.5)]; roll = empty("PNC", (0, 0, 0), 0, P); roll.rotation_euler = (math.radians(-28), 0, 0); sweep("pen_clip", spline(path, 6), ring(3.1, .9, .3, 3), st, roll, up=(1, 0, 0)); return P

# ------------------------------------------------------------------ bottle, mug, lamp, books, plant
def bottle():
    q = O.BOTTLE; P = empty("BT", (q["x"], q["y"], 0), 0); r = q["r"]; m = Mat("powder", Base_Color=srgb("#c9c4b8"), Coat_Weight=.0); v = m.co(); a = m.noise(v, 1500, 2, .5); b = m.noise(v, 620, 2, .5)
    m.set(Roughness=m.f("ADD", .46, m.f("MULTIPLY", a, .10)), Normal=m.bump(m.f("ADD", a, b), .22, .00022)); st = Mat("steel", Base_Color=(.66, .655, .645), Metallic=1.0, Roughness=.24); k = st.noise(st.co(scale=(40, 40, 4200)), 1, 2); st.set(Roughness=st.rng(k, .3, .7, .18, .34)); cap = Mat("cap", Base_Color=(.016, .017, .019), Roughness=.50); cap.set(Normal=cap.bump(cap.noise(cap.co(), 1700, 2), .12, .00015))
    lathe("bt_foot", fillet([(0.1, 1.5), (31, 1.5), (32.5, 0), (r - 1.2, 0), (r - .6, 4.0), (r - .6, 6)], [0, 1, .6, 1.2, .8, 0], 4), st.m, P, n=128)
    lathe("bt_body", [(r - 1.2, 4.6), (r - .3, 4.8), (r, 5.6)] + [(r, z) for z in range(12, 186, 6)] + [(r - 11.2 * (3 * t * t - 2 * t ** 3), 186 + 38 * t) for t in np.linspace(0, 1, 40)] + [(26.6, 224.5), (26.2, 224.6)], m.m, P, n=160, angle=60); lathe("bt_neck", [(26.2, 218), (26.2, 228.5)], st.m, P, n=128, caps=(0, 0))
    lathe("bt_cap", fillet([(26, 227.6), (30.2, 227.6), (30.6, 231), (30.6, 251.5), (27, 255.2), (.1, 255.8)], [0, .8, 1.5, 3.4, 9, 0], 8), cap.m, P, n=160, angle=45)
    V = [];  a = np.linspace(0, math.pi, 25); path = [(24.0 * math.cos(t) * (1 if abs(math.cos(t)) < .98 else 1), 0, 252 + 19.5 * math.sin(t) ** .72) for t in a]; lp = sweep("bt_loop", path, ring(11.5, 4.2, 1.7, 5), cap.m, P, up=(1, 0, 0), angle=60); lp.rotation_euler = (0, 0, math.radians(24)); return P
def mug(A, x=-366.0, y=-84.0, rot=28.0):
    P = empty("MUG", (x, y, 0), rot); ck = Mat("cork", Roughness=.88); v = ck.co(); c1 = ck.voro(v, 980, "Color"); g = ck.n("RGBToBW", {0: c1}).outputs[0]; n = ck.noise(v, 260, 4, .6)
    ck.set(Base_Color=ck.mix(ck.rng(g, .15, .85, 0, 1), (.36, .205, .10), (.47, .29, .155)), Normal=ck.bump(ck.f("ADD", g, n), .55, .0004)); c = ck.p.inputs["Base Color"].links[0].from_socket; ck.set(Base_Color=ck.mix(ck.rng(n, .62, .72, 0, .75), c, (.11, .05, .02))); lathe("coaster", fillet([(.1, 0), (49.4, 0), (50, .8), (50, 3.6), (49.2, 4.4), (.1, 4.4)], [0, .3, .6, .7, .5, 0], 4), ck.m, P, n=128)
    gz = Mat("stoneware", Coat_Weight=.55, Coat_Roughness=.05); v = gz.co(); X, Y, Z = gz.xyz(v); R_ = gz.f("SQRT", gz.f("ADD", gz.f("MULTIPLY", X, X), gz.f("MULTIPLY", Y, Y))); d1 = gz.voro(v, 420, "Distance"); s1 = gz.n("RGBToBW", {0: gz.voro(v, 420, "Color")}).outputs[0]; d2 = gz.voro(v, 900, "Distance"); s2 = gz.n("RGBToBW", {0: gz.voro(v, 900, "Color")}).outputs[0]
    sp = gz.f("MAXIMUM", gz.f("MULTIPLY", gz.rng(d1, .10, .22, 1, 0), gz.f("GREATER_THAN", s1, .70)), gz.f("MULTIPLY", gz.rng(d2, .12, .26, .8, 0), gz.f("GREATER_THAN", s2, .68))); base = gz.mix(gz.rng(gz.noise(v, 28, 5, .6), .3, .7, 0, 1), (.69, .655, .59), (.76, .73, .67)); col = gz.mix(gz.f("MULTIPLY", sp, .72), base, (.16, .095, .05))
    edge = gz.rng(gz.f("ADD", Z, gz.f("MULTIPLY", gz.noise(v, 70, 2), .0016)), .0052, .0064, 0, 1); col = gz.mix(edge, (.36, .25, .165), col); rim = gz.f("MULTIPLY", gz.rng(Z, .0932, .0948, 0, 1), gz.rng(gz.noise(v, 90, 3), .35, .6, .25, .75)); col = gz.mix(rim, col, (.42, .28, .17))
    gz.set(Base_Color=col, Roughness=gz.rng(edge, 0, 1, .75, .20), Coat_Weight=gz.f("MULTIPLY", edge, .55), Normal=gz.bump(gz.noise(v, 110, 3, .5), .10, .0006))
    Zn = np.load(f"{A}/mesh/mug.npz"); me = bpy.data.meshes.new("mug"); V, F = Zn["V"].astype(np.float32), Zn["F"].astype(np.int32); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(3 * len(F)); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(F), 3, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.update(calc_edges=True); me.materials.append(gz.m); o = link(bpy.data.objects.new("mug", me), P); o.location = (0, 0, 4.4 * MM); sm = o.modifiers.new("sm", "SMOOTH"); sm.factor = .5; sm.iterations = 24      # removes the voxel steps of the source mesh
    cf = Mat("coffee", Roughness=.035, IOR=1.34); X, Y, Z = cf.xyz(cf.co()); R_ = cf.f("SQRT", cf.f("ADD", cf.f("MULTIPLY", X, X), cf.f("MULTIPLY", Y, Y))); ang = cf.noise(cf.co(), 55, 3); d = cf.voro(cf.co(), 640, "Distance"); foam = cf.f("MULTIPLY", cf.rng(cf.f("ADD", R_, cf.f("MULTIPLY", cf.f("SUBTRACT", ang, .5), .010)), .0325, .0362, 0, 1), cf.rng(d, .25, .6, 1, .45))
    cf.set(Base_Color=cf.mix(cf.f("MULTIPLY", foam, .8), (.012, .0045, .0018), (.32, .165, .062)), Roughness=cf.rng(foam, 0, .5, .03, .30), Normal=cf.bump(cf.f("MULTIPLY", foam, d), .25, .0004)); ri = 37.45; lathe("coffee", [(ri, 79.6), (ri - .5, 78.9), (ri - 1.4, 78.45), (ri - 3, 78.25), (.05, 78.2)][::1], cf.m, P, n=128, caps=(0, 1)); return P
def lamp():
    q = O.LAMP; P = empty("LAMP", (q["x"], q["y"], 0), 0); r = q["r"]; m = Mat("lamp_black", Base_Color=(.020, .021, .023)); v = m.co(); a = m.noise(v, 1300, 2, .5); m.set(Roughness=m.f("ADD", .38, m.f("MULTIPLY", a, .12)), Normal=m.bump(a, .20, .0002)); br = Mat("lamp_brass", Base_Color=(.72, .47, .19), Metallic=1.0, Roughness=.27).m
    white = Mat("lamp_white", Base_Color=(.80, .77, .70), Roughness=.42).m; felt = Mat("felt", Base_Color=(.02, .02, .02), Roughness=.95).m
    lathe("lamp_felt", [(r - 3, 0), (r - 3, 1.2)], felt, P); lathe("lamp_base", fillet([(r - 4, 1.0), (r, 1.0), (r, 15.5), (.1, 17.5)], [0, .8, 3.2, 0], 8), m.m, P, n=192, angle=60)
    sx, sy = 16.0, 26.0; dx, dy = -.84, -.54; k = math.hypot(dx, dy); dx, dy = dx / k, dy / k; R0, z0 = 44.0, 268.0; th = np.radians(np.linspace(0, 148, 26)); path = [(sx, sy, z) for z in np.linspace(14, z0, 14)[:-1]] + [(sx + (R0 - R0 * math.cos(t)) * dx, sy + (R0 - R0 * math.cos(t)) * dy, z0 + R0 * math.sin(t)) for t in th]
    sweep("lamp_stem", path, circle(4.6, 24), m.m, P, up=(dx, dy, 0), angle=60); q1 = lathe("lamp_collar", fillet([(4.7, 16.5), (10.5, 16.5), (10.5, 23.5), (4.7, 25.2)], [0, .6, 1.2, 0], 4), br, P, n=64); q1.location = Vector((sx, sy, 0)) * MM
    e = np.array(path[-1]); T = np.array([math.sin(th[-1]) * dx, math.sin(th[-1]) * dy, math.cos(th[-1])]); S = link(bpy.data.objects.new("SHADE", None), P); S.location = Vector(e) * MM; S.rotation_euler = Vector(T).to_track_quat("Z", "Y").to_euler()
    out = fillet([(5.2, -7), (9.5, -7), (9.5, 6), (15, 9), (25, 17), (39, 42), (54, 78), (57.5, 88)], [0, 1, 1.5, 4, 14, 60, 30, 0], 8); lathe("lamp_shade", out + [(58.2, 88.6), (57.6, 89.2), (56.8, 88.4)], m.m, S, n=192, caps=(0, 0), angle=60)
    lathe("lamp_inner", [(56.8, 88.4), (53, 77.5), (38, 41.5), (24, 17.5), (14, 10), (.1, 9)], white, S, n=192, caps=(0, 0), angle=60); lathe("lamp_neck", [(9.6, -7.6), (10.4, -7.2), (10.4, -4.4), (9.6, -4)], br, S, n=64)
    bl = Mat("bulb", Base_Color=(1, .9, .75), Emission_Color=(1.0, .72, .42), Emission_Strength=float(9)); o = lathe("lamp_bulb", [(12, 14), (13, 24)] + [(24 * math.sin(a_), 48 - 24 * math.cos(a_)) for a_ in np.linspace(.6, math.pi - .02, 20)], bl.m, S, n=64); sw = lathe("lamp_switch", fillet([(6.5, 16), (6.5, 20.4), (.1, 21)], [0, 1.0, 0], 4), br, P, n=48); sw.location = Vector((-22, -30, .3)) * MM
    cb = Mat("cable", Base_Color=(.012, .012, .013), Roughness=.55).m; sweep("lamp_cable", spline([(30, 44, 7), (42, 60, 3.4), (60, 84, 2.8), (92, 112, 2.8), (108, 146, 2.8), (100, 184, 2.8), (92, 212, 3.2), (90, 224, 0), (90, 226.5, -9), (90, 227, -40)], 14), circle(2.7, 14), cb, P); return P, bl.m
def books(A, G):
    P = empty("BK", (O.BOOKS["x"], O.BOOKS["y"], 0), O.BOOKS["rot"]); pg = {0: (.70, .64, .52), 1: (.76, .72, .62), 2: (.82, .80, .74), 3: (.68, .61, .48), 4: (.80, .77, .69), 5: (.72, .67, .56)}
    for i, (b, x) in enumerate(O.book_places()):
        t, h, d = b["t"], b["h"], b["d"]; E = empty(f"BK{i}", (x + t / 2, b["jit"], 0), b["yaw"], P); sec = np.array(O.book_case(b)) - (t / 2, 0); n = len(sec) - 2; ct = 2.6; pap = i == 2
        c = cloth(f"bk_cloth{i}", srgb(b["cloth"]), A, "hessian_380" if i in (0, 1, 3, 5) else "rough_linen", 210, .46 if pap else .72, .15 if pap else .5, .10 if pap else .28); u = c.n("TexCoord").outputs["UV"]; ink = c.xyz(c.img(f"{G}/spine{i}.png", u, 1, "CLIP"))[0]; ink = c.f("MULTIPLY", ink, c.rng(c.noise(c.co(), 420, 4, .7), .25, .42, .55, 1.0))
        old = c.p.inputs["Base Color"].links[0].from_socket; c.set(Base_Color=c.mix(ink, old, srgb(b["ink"])), Metallic=c.f("MULTIPLY", ink, .9 if b["foil"] else 0.0), Roughness=c.mix(ink, (.46 if pap else .72,) * 3, (.30 if b["foil"] else .55,) * 3)); nz = c.p.inputs["Normal"].links[0].from_socket; X, Y, Z = c.xyz(c.co())
        hinge = c.rng(c.f("ABSOLUTE", c.f("SUBTRACT", Y, (.13 * t + 6.0) * MM)), .0008, .0032, 0, 1); c.set(Normal=c.bump(c.f("SUBTRACT", hinge, c.f("MULTIPLY", ink, .12)), .8, .0010, nz))
        # case: outer section minus an inner section, extruded; top edges eased
        s = .13 * t; inner = [(px * (t - 2 * ct) / t, py + ct * .9) for px, py in sec[:n]] + [(t / 2 - ct, d + 1), (-t / 2 + ct, d + 1)]; outer = [tuple(p) for p in sec[:n]] + [(t / 2, d), (-t / 2, d)]
        def shell(inset, z):
            o_ = np.array(outer); cen = np.array([0, d / 2]); o2 = o_ + inset * np.sign(cen - o_) * np.array([1, .0]) + np.array([0, 1]) * np.where(o_[:, 1:] < d / 2, inset, -inset); i_ = np.array(inner); i2 = i_ + inset * np.sign(i_ - (0, d / 2)) * np.array([1, 0]) * .9 + np.array([0, -1]) * np.where(i_[:, 1:] < d / 2, inset * .9, 0)
            a = np.r_[o2[-1:], o2[:n], o2[n:n + 1]]; q_ = np.r_[i2[n:n + 1], i2[:n][::-1], i2[-1:]]; return np.c_[np.r_[a, q_], np.full(len(a) + len(q_), z)]
        zs = [(.55, 0.0), (.16, .16), (0, .55), (0, h - .7), (.10, h - .30), (.32, h - .08), (.62, h)]; case = loft(f"book{i}", [shell(a, z) for a, z in zs], c.m, E, angle=42); uv(case, lambda co: np.c_[np.where(co[:, 1] < .13 * t + .5, (co[:, 0] + t / 2) / t, -1), co[:, 2] / h])
        W = t - 2 * ct - .3; gy = s * .72; k = 12; xs = np.linspace(-W / 2, W / 2, k + 1); back = [(x_, ct + 1.2 + gy * (2 * x_ / W) ** 2) for x_ in xs]; fore = [(x_, d - 6.5 + gy * .9 * (2 * x_ / W) ** 2) for x_ in xs[::-1]]; blk = np.array(back + fore); lo, hi = 3.2, h - 3.4
        loft(f"pages{i}", [np.c_[blk * (1 - .004 * q_, 1), np.full(len(blk), z)] for q_, z in ((1, lo), (0, lo + .4), (0, hi - .4), (1, hi))], paper(f"pg{i}", 0, pg[i]), E, angle=50)
        hb = Mat(f"hb{i}", Roughness=.7); wx = hb.xyz(hb.co())[0]; hb.set(Base_Color=hb.mix(hb.f("GREATER_THAN", hb.f("SINE", hb.f("MULTIPLY", wx, 2 * math.pi / .0016)), 0), (.70, .66, .56), srgb(b["ink"] if b["foil"] else b["cloth"]))); sweep(f"headband{i}", [(x_, y_ + .2, hi + .5) for x_, y_ in back], circle(1.15, 8), hb.m, E)
    return P
def gltf(path, name, loc, rot, scale):
    b4 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); new = [o for o in bpy.data.objects if o not in b4]; E = empty(name, loc, rot)
    for o in new:
        if o.parent is None: o.parent = E
    E.scale = (scale,) * 3; return E, new
