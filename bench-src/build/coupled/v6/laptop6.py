"""Aluminium laptop at real 13-inch proportions. Local frame: footprint centre, +y = hinge side, z = 0 on the table."""
from geo import *
import layout6 as L
W, D, R = 304.0, 212.0, 12.0; FT, H = 1.3, 12.3        # feet, deck height (base 11 mm); lid 3.9 mm
LEAN = 21.0; LH, LT = 208.0, 3.9                        # lid leans back 21 degrees from vertical

def alu(name, rgb=(.70, .705, .715), rough=.40):
    """bead-blasted, anodised: broad soft highlight, sub-millimetre grain, faint handling marks"""
    m = Mat(name, Base_Color=rgb, Metallic=1.0); v = m.co(); g = m.noise(v, 2600, 2, .6); s = m.noise(v, 14, 5, .62)
    m.set(Roughness=m.f("ADD", m.f("ADD", rough, m.f("MULTIPLY", m.f("SUBTRACT", g, .5), .10)), m.f("MULTIPLY", m.f("SUBTRACT", s, .5), .10)), Normal=m.bump(g, .10, .00006)); return m.m

def build(G, parent):
    al = alu("alu"); edge = alu("alu_edge", (.78, .785, .795), .30); blk = Mat("well", Base_Color=(.006, .006, .007), Roughness=.55).m
    key = Mat("key", Roughness=.46); u = key.n("TexCoord").outputs["UV"]; im = key.img(f"{G}/keys.png", u, ext="EXTEND"); v = key.co(); sh = key.noise(v, 30, 4, .6)
    key.set(Base_Color=im, Roughness=key.rng(sh, .35, .7, .52, .38), Normal=key.bump(key.noise(v, 3800, 1), .06, .00005)); key.p.inputs["Specular IOR Level"].default_value = .42
    pad = Mat("pad", Base_Color=(.47, .475, .485), Metallic=.55, Coat_Weight=.55, Coat_Roughness=.10); v = pad.co(); s = pad.noise(v, 22, 5, .65, .6); pad.set(Roughness=pad.rng(s, .3, .75, .30, .40), Coat_Roughness=pad.rng(s, .35, .75, .07, .22))
    rub = Mat("rubber", Base_Color=(.012, .012, .013), Roughness=.62).m; hb = Mat("hinge", Base_Color=(.012, .012, .014), Roughness=.36, Metallic=0.0).m
    P = []
    # base: flat sides from 6.9 to 11.6 mm, soft under-curve, fine top edge
    pr = [(6.8 * (1 - math.sin(t)), FT + 5.6 * (1 - math.cos(t))) for t in np.linspace(0, math.pi / 2, 9)] + [(.65 * (1 - math.cos(t)), H - .65 * (1 - math.sin(t))) for t in np.linspace(0, math.pi / 2, 6)]
    base = rr("lap_base", W, D, R, pr, [al, blk], parent, n=20); C = []
    ky = 36.5; kw, kd = L.KW + 2.6, L.KD + 2.6; dz = 1.55
    C.append(rr("c", kw, kd, 3.6, [(0, H - dz), (0, H - .28), (-.28, H), (-.28, H + 3)], blk, parent, cy=ky, n=8))
    PW, PD, PY = 131.0, 77.0, -60.0; C.append(rr("c", PW + .5, PD + .5, 6.2, [(0, H - .45), (0, H - .12), (-.12, H), (-.12, H + 3)], blk, parent, cy=PY, n=10))
    C.append(rr("c", 276, 15, 2.2, [(0, 4.2), (0, H + 3)], blk, parent, cy=D / 2 + 1.0, n=6))                                    # hinge slot
    x = np.linspace(-47, 47, 61); e = np.clip((47 - np.abs(x)) / 13, 0, 1); yy = -D / 2 + 3.6 * (e * e * (3 - 2 * e)); o = np.r_[np.c_[x, yy], [(47, -D / 2 - 6), (-47, -D / 2 - 6)]][::-1]
    C.append(loft("c", [np.c_[o, np.full(len(o), z)] for z in (H - 3.9, H + 3)], al, parent))                                       # finger notch
    for sx, ys in ((1, ((80, 9.2), (62, 9.2), (43, 6.0))), (-1, ((80, 9.2), (62, 9.2)))):
        for y0, ln in ys:
            q = ring(ln, 3.3 if ln > 7 else 5.4, 1.6 if ln > 7 else 2.65, 8); C.append(loft("c", [np.c_[np.full(len(q), sx * (W / 2 + a)), q[:, 0] + y0, q[:, 1] + 9.0][::sx] for a in (-7, 3)], blk, parent))
    for c in C: c.data.materials.clear(); c.data.materials.append(al)
    base = cut(base, C); P.append(base)
    me = base.data; me.materials.clear(); me.materials.append(al); me.materials.append(blk); mi = []
    for p in me.polygons:                                        # floors and walls of the well, slot and ports are black
        c = p.center / MM; inwell = abs(c.x) < kw / 2 + .05 and abs(c.y - ky) < kd / 2 + .05 and c.z < H - .3; slot = c.y > D / 2 - 6.7 and abs(c.x) < 138.2 and 4.1 < c.z < H - .001 and abs(p.normal.z) < .999 or (abs(c.z - 4.2) < .01 and p.normal.z > .9)
        port = abs(c.x) < W / 2 - .3 and abs(c.x) > W / 2 - 7.2 and 5.8 < c.z < 12 and 35 < c.y < 90; padf = abs(c.x) < PW / 2 + .2 and abs(c.y - PY) < PD / 2 + .2 and c.z < H - .2 and c.z > 5
        mi.append(1 if inwell or slot or port or padf else 0)
    me.polygons.foreach_set("material_index", mi)
    P.append(rr("lap_pad", PW, PD, 6.0, [(0, H - .4), (0, H - .10), (.10, H - .02), (.22, H)], pad.m, parent, cy=PY, n=12))
    ks = []
    for cx, cy, w, h, t in L.KEYS:                               # keycaps: straight skirt, soft edge, very slightly dished top
        z1 = H - .12; k = rr("key", w, h, 1.9, [(-.10, H - dz + .1), (0, z1 - .55), (.07, z1 - .28), (.24, z1 - .08), (.52, z1), (1.6, z1 - .05)], key.m, parent, cx=cx, cy=cy + ky, n=5, angle=60); ks.append(k)
    keys = join(ks, "lap_keys"); uv(keys, lambda c: np.c_[(c[:, 0] + L.KW / 2) / L.KW, (c[:, 1] - ky + L.KD / 2) / L.KD]); P.append(keys)
    V, F = [], []; a = np.linspace(0, 2 * np.pi, 8, endpoint=False)                                          # speaker holes, 0.7 mm on a 1.3 mm staggered grid
    for sx in (-1, 1):
        for i in range(6):
            for j in range(82):
                c = (sx * (141.2 + i * 1.13), ky - 52.6 + (j + .5 * (i % 2)) * 1.3); n = len(V); V += [(c[0] + .36 * math.cos(t), c[1] + .36 * math.sin(t), H + .012) for t in a]; F.append(range(n, n + 8))
    P.append(mesh("lap_spk", V, F, blk, parent, flat=range(len(F))))
    for sx in (-1, 1):
        for sy in (-1, 1): P.append(lathe("foot", [(5.2, 0), (6.2, .5), (6.4, FT + 1)], rub, parent, n=40)); P[-1].location = Vector((sx * 128, sy * 86, 0)) * MM
    # hinge barrel in the slot, then the lid in its own frame (x, height, screen normal)
    yh, zh = D / 2 - 3.6, H - 1.2; t = math.radians(LEAN)
    q = lathe("lap_barrel", [(3.6, -137), (3.9, -136.7), (3.9, 136.7), (3.6, 137)], hb, parent, n=48, axis="x"); q.location = Vector((0, yh, zh - .8)) * MM; P.append(q)
    lid = link(bpy.data.objects.new("LID", None), parent); X, Y, N = Vector((1, 0, 0)), Vector((0, math.sin(t), math.cos(t))), Vector((0, -math.cos(t), math.sin(t))); M = Matrix((X, Y, N)).transposed().to_4x4(); M.translation = Vector((0, yh, zh)) * MM; lid.matrix_local = M
    v0 = 1.9; cy = v0 + LH / 2; z1 = 1.7; z0 = z1 - LT
    pr = [(2.6 * (1 - math.sin(a)), z0 + 1.5 * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, 8)] + [(.38 * (1 - math.cos(a)), z1 - .38 * (1 - math.sin(a))) for a in np.linspace(0, math.pi / 2, 5)]
    P.append(rr("lap_lid", W, LH, R, pr, al, lid, cy=cy, n=20))
    P.append(rr("lap_gasket", W - 1.5, LH - 1.5, R - .75, [(0, z1 - .2), (0, z1 + .28), (.2, z1 + .45), (.55, z1 + .45), (.75, z1 + .2)], rub, lid, cy=cy, n=20))
    gl = Mat("display", Base_Color=(.002, .002, .003), IOR=1.36); u = gl.n("TexCoord").outputs["UV"]; im = gl.img(f"{G}/screen.png", u, ext="EXTEND"); sm = gl.noise(gl.co(), 7, 3, .5)
    gl.set(Emission_Color=im, Emission_Strength=1.0, Roughness=gl.rng(sm, .35, .75, .05, .085)); gl.m["emit"] = 1
    gw, gh = W - 3.0, LH - 3.0; g = rr("lap_glass", gw, gh, R - 1.5, [(0, z1 - .1), (0, z1 + .22), (.06, z1 + .3)], gl.m, lid, cy=cy, n=20); uv(g, lambda c: np.c_[(c[:, 0] + gw / 2) / gw, (c[:, 1] - cy + gh / 2) / gh]); P.append(g)
    lens = Mat("lens", Base_Color=(.004, .006, .012), Roughness=.03, Coat_Weight=1.0).m; q = lathe("lap_cam", [(1.5, z1 + .28), (1.5, z1 + .33)], lens, lid, n=32); q.location = Vector((0, cy + gh / 2 - 3.9, 0)) * MM; P.append(q)
    # charging cable from the left port to the back of the desk
    cb = Mat("usb", Base_Color=(.55, .55, .54), Roughness=.6); k = cb.voro(cb.co(), 900); cb.set(Normal=cb.bump(k, .25, .0002)); plug = Mat("plug", Base_Color=(.62, .62, .61), Roughness=.35).m
    q = [(-W / 2 - 1.0, 62, 9.0), (-W / 2 - 14, 62, 9.0)]; r_ = ring(10.4, 5.6, 2.7, 6); sweep("usb_plug", [(x_, 62, 9.0) for x_ in (-W / 2 - .2, -W / 2 - 16, -W / 2 - 18.5, -W / 2 - 19.6)], r_, plug, parent, scale=[1, 1, .93, .72], angle=50)
    sweep("usb_cable", spline([(-W / 2 - 18, 62, 9.0), (-W / 2 - 30, 62.5, 8.4), (-W / 2 - 46, 66, 4.6), (-W / 2 - 66, 80, 1.9), (-W / 2 - 84, 108, 1.9), (-W / 2 - 78, 150, 1.9), (-W / 2 - 44, 196, 1.9), (-W / 2 - 14, 246, 1.9), (-W / 2 + 4, 300, 1.9), (-W / 2 + 40, 400, 1.9)], 12), circle(1.8, 12), cb.m, parent, angle=60)
    return P, dict(gl=gl.m, lid=lid)
