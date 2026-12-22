"""Sixteen perception tasks read from one submitted scene (GPT-6.3 Astra, kitchen, IMG_2008). draw.py OUT LO HI  (0..1019) | draw.py OUT test
Inputs: p/ (depth + ids from scene.blend), rgb/ (the submission's own render), inp/ (input video, 540 px, faces blurred), manifest.json, camera.json."""
import json, sys, os, re, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
F0, N, INTRO, SEG, WIPE = 3180, 1020, 60, 60, 16; W, H, Y0 = 1080, 1920, 0; Q = 1.25; FT = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
man = json.load(open("/o/manifest.json")); E = {e["id"]: e for e in man["entities"]}; cams = json.load(open("/o/camera.json"))["frames"]; ids = {int(k): v for k, v in json.load(open("p/ids.json")).items()}
OBJ = {}; FULL = json.load(open(f"p/obj_{F0}.json"))[str(F0)]
for k in range(12): OBJ.update({int(a): b for a, b in json.load(open(f"p/obj_{F0 + k * 85}.json")).items()})
def root(n):
    while n in E and E[n].get("parent"): n = E[n]["parent"]
    return n
MERGE = {"pressure_lid": "pressure_cooker", "pressure_plug": "pressure_cooker", "cooker_liner": "pressure_cooker", "rear_saucepan_lid": "rear_saucepan", "left_saucepan_lid": "left_saucepan"}
def grp(n):
    r = root(n); r = r[:-9] if r.endswith("_contents") else "salt_canister" if r == "iodized_salt" else "omelet" if re.match(r"omelet|scallion|egg_in", r) else "spice_counter" if r.startswith("counter_drip") else r; return MERGE.get(r, r)
GID = {i: grp(n) for i, n in ids.items()}; GN = sorted(set(GID.values())); GI = {g: k + 1 for k, g in enumerate(GN)}
LUT = np.zeros(65536, np.uint16); [LUT.__setitem__(i, GI[g]) for i, g in GID.items()]
BOT = ["small_sauce_bottle", "red_lid_jar", "barbecue_seasoning", "turquoise_spice", "pepper_mill", "black_top_shaker", "tall_gold_cap", "yellow_oil", "green_sauce_bottle", "dark_sauce", "olive_bottle", "salt_canister"]
FOOD = ["omelet"]
THING = {"saute_pan": "pan", "wood_spatula": "turner", "pressure_cooker": "pressure cooker", "rear_saucepan": "saucepan", "left_saucepan": "saucepan", "omelet": "eggs", **{b: "bottle" for b in BOT}}
PAL = dict(zip(THING, [(255, 176, 59), (64, 196, 255), (186, 120, 255), (90, 220, 160), (90, 220, 160), (255, 226, 60), (255, 99, 132), (255, 159, 64), (255, 220, 90), (70, 220, 220), (120, 160, 255), (240, 130, 220), (170, 230, 90), (255, 130, 90), (80, 200, 120), (200, 120, 90), (130, 220, 255), (110, 140, 250)]))
CY, AMB, WH = (64, 214, 255), (255, 190, 70), (255, 255, 255); font = lambda s, b=1: ImageFont.truetype(FT + ("-Bold.ttf" if b else ".ttf"), s)
mat = lambda n, f: np.array(OBJ[f][n]["m"]).reshape(4, 4)
def cam(f):
    c = cams[f]; K = np.array(c["K"]); return K, np.linalg.inv(np.array(c["cam_to_world"]))
def proj(P, f):
    K, V = cam(f); P = np.atleast_2d(P).astype(float); q = (V[:3, :3] @ P.T + V[:3, 3:]).T; z = np.maximum(q[:, 2], 1e-3)
    return np.c_[K[0, 0] * q[:, 0] / z + K[0, 2], K[1, 1] * q[:, 1] / z + K[1, 2] - Y0], q[:, 2]
def local_box(g):                                  # box of the whole assembly in its root object's frame
    if g not in FULL or g == "omelet": return None
    I = np.linalg.inv(np.array(FULL[g]["m"]).reshape(4, 4)); P = []
    for n, o in FULL.items():
        if (n == g or n in ("pressure_lid", "rear_saucepan_lid") and MERGE[n] == g) or (g in BOT and grp(n) == g): M = I @ np.array(o["m"]).reshape(4, 4); P += [(M @ np.array([*c, 1]))[:3] for c in o["b"]]
    P = np.array(P); return P.min(0), P.max(0)
BOX = {g: local_box(g) for g in THING}
def load(f):
    d = np.load(f"p/p{f:05d}.npz"); return d["z"], d["id"], clean(d["id"])
TI = {g: k + 1 for k, g in enumerate([*THING, "spice_counter", "range", "grate_0", "grate_1", "flat_griddle"]) if g in GI}
CL = np.zeros(65536, np.uint8); [CL.__setitem__(i, TI.get(g, 0)) for i, g in GID.items()]; BACK = np.zeros(256, np.uint16); [BACK.__setitem__(k, GI[g]) for g, k in TI.items()]
def clean(I): return BACK[cv2.medianBlur(CL[I], 9)]     # one sample per pixel is noisy on glass: majority-like filter
def rgb(f, d="rgb"): return cv2.cvtColor(cv2.imread(f"{d}/{f:05d}." + ("png" if d == "nv" else "jpg")), cv2.COLOR_BGR2RGB)
def dim(a, k=.55): g = a.mean(2, keepdims=True); return np.clip((a * .72 + g * .28) * min(1, k * 1.12), 0, 255).astype(np.uint8)
def pil(a): im = Image.fromarray(a).convert("RGB"); return im, ImageDraw.Draw(im, "RGBA")
def line(d, p, c, w=6): d.line([tuple(map(float, q)) for q in p], fill=(0, 0, 0, 130), width=w + 6, joint="curve"); d.line([tuple(map(float, q)) for q in p], fill=c, width=w, joint="curve")
def tag(d, x, y, t, c=WH, s=36, bg=(14, 17, 22, 225), a="mm"):
    s = int(s * Q); f = font(s); w = d.textlength(t, font=f) + 32; h = s + 26; x0 = x - w / 2 if a[0] == "m" else x if a[0] == "l" else x - w; x0 = min(max(x0, 12), W - 12 - w); y0 = min(max(y - h / 2, 12), H - 12 - h)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), 11, fill=bg); d.text((x0 + 16, y0 + h / 2), t, font=f, fill=c, anchor="lm"); return x0, y0, x0 + w, y0 + h
def bbox(m):
    ys, xs = np.where(m); return None if len(xs) < 900 else (*np.percentile(xs, (.5, 99.5)), *np.percentile(ys, (.5, 99.5)))
def edges(G, w=2):
    e = np.zeros(G.shape, np.uint8); e[:, 1:] |= G[:, 1:] != G[:, :-1]; e[1:] |= G[1:] != G[:-1]; return cv2.dilate(e, np.ones((w, w), np.uint8)) > 0
# --- one function per task
def t_intr(f, u):
    im, d = pil(dim(rgb(f), .6)); fx = cams[f]["K"][0][0]
    for deg in range(-25, 26, 5):
        x = 540 + fx * math.tan(math.radians(deg)); y = 960 + fx * math.tan(math.radians(deg))
        for p in (((x, 0), (x, H)), ((0, y), (W, y))): d.line(p, fill=(64, 214, 255, 255 if deg == 0 else 120), width=6 if deg == 0 else 3)
        if abs(deg) == 10: tag(d, x, 1330, f"{deg:+d}°".replace("-", "\u2212"), CY, 34)
    d.ellipse((540 - 20, 960 - 20, 540 + 20, 960 + 20), outline=WH, width=6); tag(d, 580, 890, "principal point", WH, 34, a="lm"); tag(d, 1060, 60, f"focal length {fx:.0f} px", CY, 38, a="rm"); return im
def t_pose(f, u):
    z, _, _ = load(f); im, d = pil(dim(rgb(f), .85)); s = np.arange(-1.0, .6001, .1)
    for a in s:
        for P in (np.c_[np.full(161, a), np.linspace(-1, .6, 161), np.zeros(161)], np.c_[np.linspace(-1, .6, 161), np.full(161, a), np.zeros(161)]):
            q, dz = proj(P, f); 
            for i in range(160):
                x, y = q[i]
                if dz[i] > .1 and dz[i + 1] > .1 and 0 <= x < W and 0 <= y < H and dz[i] < z[int(y), int(x)] + .008: d.line((*q[i], *q[i + 1]), fill=(64, 214, 255, 210), width=4)
    d.rounded_rectangle((590, 24, 1056, 376), 16, fill=(14, 17, 22, 232)); T = np.array([np.array(cams[k]["cam_to_world"]) for k in range(F0, F0 + N, 6)]); C = T[:, :3, 3]; R = np.array(cams[f]["cam_to_world"]); mid = C.mean(0)
    A = np.array([[.86, -.5, 0], [.28, .48, -.83]]); L = (C - mid) @ A.T; sc = min(380 / np.ptp(L[:, 0]), 200 / np.ptp(L[:, 1])); off = np.array([823, 225]) - sc * (L.max(0) + L.min(0)) / 2; P2 = lambda X: (X - mid) @ A.T * sc + off
    n = (f - F0) // 6 + 1; line(d, P2(C), (120, 132, 148), 4); 
    if n > 1: line(d, P2(C[:n]), CY, 7)
    h = 62 / sc; c = R[:3, 3]; cor = [c + R[:3, :3] @ (np.array(v) * h) for v in ((-.45, -.6, 1), (.45, -.6, 1), (.45, .6, 1), (-.45, .6, 1))]; q = P2(np.array(cor)); o = P2(c)
    d.polygon([tuple(x) for x in q], fill=(255, 190, 70, 70)); d.line([tuple(x) for x in [*q, q[0]]], fill=AMB, width=5); [d.line((*o, *x), fill=AMB, width=4) for x in q]
    d.text((612, 38), "camera path", font=font(42), fill=WH); return im
def t_det(f, u):
    _, _, G = load(f); im, d = pil(dim(rgb(f), .92)); L = []
    for g, n in THING.items():
        b = bbox(G == GI[g]) if g in GI else None
        if b: d.rectangle((b[0], b[2], b[1], b[3]), outline=(0, 0, 0, 120), width=11); d.rectangle((b[0] + 2, b[2] + 2, b[1] - 2, b[3] - 2), outline=PAL[g], width=6); L.append((g, n, b))
    for g, n, b in L:
        if n != "bottle": tag(d, b[0], b[2] - 4 if n != "pan" else b[3] - 40, n, (12, 14, 18), 34, (*PAL[g], 255), "lm")
    return im
def t_seg(f, u):
    _, I, G = load(f); a = rgb(f).astype(float) * .35 + 20; col = np.zeros((len(GN) + 1, 3)); has = np.zeros(len(GN) + 1, bool)
    for g, i in GI.items():
        c = PAL.get(g, (255, 226, 60) if g in FOOD else (96, 125, 160) if "counter" in g else (110, 110, 125) if g in ("range", "grate_0", "grate_1", "flat_griddle") else None)
        if c: col[i] = c; has[i] = True
    m = has[G]; b = rgb(f).astype(float); sh = b.mean(2, keepdims=True) / 255; a = np.where(m[..., None], col[G] * (.62 + .45 * sh), a); a[edges(G, 3) & m] = 255; im, d = pil(np.clip(a, 0, 255).astype(np.uint8)); return im
def vis(f): _, _, G = load(f); return {b for b in BOT if b in GI and (G == GI[b]).sum() > 1500}
CNT = sorted(vis(F0 + INTRO + 7 * SEG + SEG // 2), key=lambda b: proj(mat(b, F0 + INTRO + 7 * SEG + SEG // 2)[:3, 3], F0 + INTRO + 7 * SEG + SEG // 2)[0][0][0])
def t_cnt(f, u):
    _, _, G = load(f); a = rgb(f); m = np.isin(G, [GI[b] for b in CNT]); x = dim(a, .5); x[m] = np.clip(a[m] * 1.05, 0, 255); im, d = pil(x); tot = len(CNT); n = min(tot, int(1 + u * 1.7 * tot))
    for k, b in enumerate(CNT[:n]):
        mm = G == GI[b]
        if mm.sum() < 500: continue
        ys, xs = np.where(mm); c = (min(float(np.median(xs)), W - 40.), float(np.median(ys))); d.ellipse((c[0] - 34, c[1] - 34, c[0] + 34, c[1] + 34), fill=(*AMB, 255), outline=(20, 22, 26), width=4); d.text(c, str(k + 1), font=font(40), fill=(20, 22, 26), anchor="mm")
    tag(d, 540, 80, f"{n} bottles and jars", AMB, 46); return im
def dimline(d, p, q, t, c=AMB, off=(0, 0)):
    line(d, (p, q), c, 7); v = np.array(q) - p; n = np.array([-v[1], v[0]]) / (np.hypot(*v) + 1e-6) * 20
    for e in (p, q): line(d, (e - n, e + n), c, 7)
    m = (np.array(p) + q) / 2 + off; tag(d, m[0], m[1], t, c, 40)
def t_size(f, u):
    im, d = pil(dim(rgb(f), .82)); w = lambda g, *P: proj(np.array([(mat(g, f) @ np.array([*p, 1]))[:3] for p in P]), f)[0]
    b = np.array(OBJ[f]["saute_pan"]["b"]); lo, hi = b.min(0), b.max(0); dimline(d, *w("saute_pan", (lo[0], 0, hi[2]), (hi[0], 0, hi[2])), f"{(hi[0] - lo[0]) * 100:.1f} cm", AMB, (0, 52))
    b = np.array(OBJ[f]["wood_spatula"]["b"]); lo2, hi2 = b.min(0), b.max(0); dimline(d, *w("wood_spatula", (0, lo2[1], 0), (0, hi2[1], 0)), f"{(hi2[1] - lo2[1]) * 100:.1f} cm", CY, (-10, -40))
    g = "turquoise_spice"; l, h = BOX[g]; dimline(d, *w(g, (h[0], 0, l[2]), (h[0], 0, h[2])), f"{(h[2] - l[2]) * 100:.1f} cm", (120, 235, 150), (120, 0)); return im
def t_dep(f, u):
    z, _, _ = load(f); a, b = .42, 1.7; k = np.clip((1 / z - 1 / b) / (1 / a - 1 / b), 0, 1); im, d = pil(cv2.cvtColor(cv2.applyColorMap((k * 255).astype(np.uint8), cv2.COLORMAP_TURBO), cv2.COLOR_BGR2RGB))
    for (x, y) in ((230, 1660), (560, 1290), (330, 780), (470, 560), (640, 130)): 
        zz = float(z[y, x]); d.ellipse((x - 10, y - 10, x + 10, y + 10), fill=WH, outline=(0, 0, 0), width=3); tag(d, x + 22, y, f"{zz * 100:.0f} cm", WH, 38, a="lm")
    return im
def t_6d(f, u):
    im, d = pil(dim(rgb(f), .8))
    for g in ("pressure_cooker", "olive_bottle", "green_sauce_bottle", "red_lid_jar", "turquoise_spice", "saute_pan", "wood_spatula"):
        lo, hi = BOX[g]; M = mat(g, f); c = np.array([[(lo, hi)[i >> k & 1][k] for k in range(3)] + [1] for i in range(8)]); q, dz = proj((M @ c.T).T[:, :3], f); far = int(np.argmax(dz))
        if dz.min() < .1: continue
        for hid in (1, 0):
            for i in range(8):
                for k in range(3):
                    if not i >> k & 1 and (far in (i, i | 1 << k)) == bool(hid): d.line((*q[i], *q[i | 1 << k]), fill=(*PAL[g], 95 if hid else 255), width=3 if hid else 6)
        o = (lo + hi) / 2; L = .075 if g in ("saute_pan", "pressure_cooker", "wood_spatula") else .035; P, _ = proj(np.array([(M @ np.array([*v, 1]))[:3] for v in (o, o + [L, 0, 0], o + [0, L, 0], o + [0, 0, L])]), f)
        for e, c in zip(P[1:], ((255, 82, 82), (92, 230, 110), (80, 150, 255))): line(d, (P[0], e), c, 10)
    return im
MATS = [("glass", r"glass", (90, 205, 230)), ("steel", r"steel|chrome", (150, 165, 190)), ("ceramic", r"ceramic", (250, 205, 130)), ("cast iron", r"iron|enamel", (120, 92, 120)), ("hardwood", r"wood", (196, 120, 66)), ("food", r"egg|scallion|sauce|oil|powder|condiment|pepper", (255, 225, 50)), ("stone", r"stone", (120, 140, 150)), ("plastic", r"plastic|polyp|silicone|resin|poly", (215, 110, 190))]
MC = np.full((65536, 3), 70.); MK = np.zeros(65536, int)
for i, n in ids.items():
    for k, (_, r, c) in enumerate(MATS):
        if n in E and re.search(r, E[n]["material"]): MC[i] = c; MK[i] = k + 1; break
for i, n in ids.items():
    if GID[i] in BOT and not re.search("cap|lid", n): MC[i] = MATS[0][2]; MK[i] = 1
MCC = np.array([(70, 70, 74)] + [c for *_, c in MATS], float)
def t_mat(f, u):
    _, I, G = load(f); b = rgb(f).astype(float); sh = b.mean(2, keepdims=True) / 255; Q = cv2.medianBlur(MK[I].astype(np.uint8), 9); a = MCC[Q] * (.5 + .65 * sh); a[edges(Q, 3)] = 20; im, d = pil(np.clip(a, 0, 255).astype(np.uint8)); used = []
    for k, (n, _, c) in enumerate(MATS):
        m = (Q == k + 1).astype(np.uint8); nl, _, st, _ = cv2.connectedComponentsWithStats(m)
        if nl < 2: continue
        j = 1 + int(np.argmax(st[1:, 4]))
        if st[j, 4] < 6000: continue
        t = cv2.distanceTransform(np.pad((cv2.connectedComponents(m)[1] == j).astype(np.uint8), 1), cv2.DIST_L2, 3)[1:-1, 1:-1]; t[:80] = t[-80:] = 0; t[:, :110] = t[:, -110:] = 0; t[-230:, :700] = 0; t[-230:, -300:] = 0
        for x0, y0 in used: t[max(0, y0 - 95):y0 + 95, max(0, x0 - 300):x0 + 300] = 0
        y, x = np.unravel_index(np.argmax(t), t.shape)
        if t[y, x] > 6: used.append((x, y)); tag(d, x, y, n, tuple(int(v * .5 + 127) for v in c), 36)
    return im
def foot(d, g, f, c, r=None):
    lo, hi = (np.array(FULL[g]["b"]).min(0), np.array(FULL[g]["b"]).max(0)) if g == "pressure_cooker" else BOX[g] if g != "saute_pan" else (np.array([-.11, -.11, 0]), np.array([.11, .11, 0])); a = np.linspace(0, 2 * math.pi, 48); m = (lo + hi) / 2; P = np.c_[m[0] + (hi[0] - lo[0]) / 2 * np.cos(a), m[1] + (hi[1] - lo[1]) / 2 * np.sin(a), np.full(48, lo[2]), np.ones(48)]
    q, _ = proj((mat(g, f) @ P.T).T[:, :3], f); d.polygon([tuple(x) for x in q], fill=(*c, 95)); d.line([tuple(x) for x in [*q, q[0]]], fill=(*c, 255), width=5); return q.mean(0)
def touch(f):                                      # is the turner's blade inside the pan?
    p = np.linalg.inv(mat("saute_pan", f)) @ mat("wood_spatula", f) @ np.array([0, 0, 0, 1]); return np.hypot(p[0], p[1]) < .16 and -.01 < p[2] < .093
def t_con(f, u):
    im, d = pil(dim(rgb(f), .6)); 
    for g in ["pressure_cooker", *BOT]:
        c = foot(d, g, f, CY); lo, hi = BOX[g]; t, _ = proj((mat(g, f) @ np.array([*(lo + hi) / 2, 1]))[:3], f); line(d, (t[0], c), CY, 5); d.ellipse((*(t[0] - 11), *(t[0] + 11)), fill=WH)
    foot(d, "rear_saucepan", f, AMB); c = foot(d, "saute_pan", f, AMB); tag(d, c[0], c[1] + 14, "pan on grate", AMB, 38)
    if touch(f): p = proj(mat("wood_spatula", f)[:3, 3], f)[0][0]; d.ellipse((*(p - 30), *(p + 30)), outline=(255, 99, 132), width=8); tag(d, p[0] + 44, p[1] - 40, "turner in pan", (255, 150, 170), 36, a="lm")
    lo, hi = BOX["yellow_oil"]; p = proj((mat("yellow_oil", f) @ np.array([0, 0, hi[2], 1]))[:3], f)[0][0]; tag(d, 1056, p[1] - 50, "bottles on counter", CY, 38, a="rm"); return im
def t_trk(f, u):
    im, d = pil(dim(rgb(f), .82)); 
    for g, lp, c, n in (("wood_spatula", (0, 0, 0), CY, "turner"), ("saute_pan", (0, -.166, .093), AMB, "pan")):
        P = np.array([(mat(g, k) @ np.array([*lp, 1]))[:3] for k in range(max(F0, f - 130), f + 1)]); q, _ = proj(P, f)
        for i in range(1, len(q)): d.line((*q[i - 1], *q[i]), fill=(*c, int(40 + 215 * i / len(q))), width=int(4 + 9 * i / len(q)))
        e = q[-1]; d.ellipse((*(e - 17), *(e + 17)), fill=(*c, 255), outline=WH, width=5); tag(d, e[0] + 30, e[1] - 36, n, c, 38, a="lm")
    return im
TT = np.array([touch(k) for k in range(F0, F0 + N)])
def temp(f): tr = E["saute_pan"]["temperature_track_c"]; return np.interp(f, [t["frame"] for t in tr], [t["c"] for t in tr])
def t_sta(f, u):
    im, d = pil(dim(rgb(f), .85)); d.rounded_rectangle((24, 1490, 1056, 1770), 18, fill=(14, 17, 22, 235)); x = lambda k: 390 + (k - F0) / N * 635
    for y, n in ((1552, "turner in pan"), (1628, "burner lit"), (1708, "pan heating")): d.text((48, y), n, font=font(42), fill=WH, anchor="lm")
    d.rounded_rectangle((390, 1536, 1025, 1568), 8, fill=(60, 66, 76)); s = None
    for k in range(N + 1):
        on = k < N and TT[k]
        if on and s is None: s = k
        if not on and s is not None: d.rectangle((x(F0 + s), 1536, x(F0 + k), 1568), fill=CY); s = None
    d.rounded_rectangle((390, 1612, 1025, 1644), 8, fill=(255, 140, 60)); K = range(F0, F0 + N, 20); t0, t1 = temp(F0), temp(F0 + N); line(d, [(x(k), 1738 - 52 * (temp(k) - t0) / (t1 - t0)) for k in K], (255, 110, 110), 7)
    d.line((x(f), 1514, x(f), 1750), fill=WH, width=6); tag(d, 1056, 80, f"pan {temp(f):.0f} °C", (255, 150, 140), 46, a="rm"); return im
def t_nrm(f, u):
    e = np.load(f"p/p{f:05d}.npz"); n = e["n"].astype(np.float32) / 127; z = cv2.medianBlur(e["z"], 5); K, V = cam(f); c = n @ V[:3, :3].T; yy, xx = np.mgrid[:H, :W]
    hole = cv2.dilate((np.abs(n).sum(2) < .1).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0      # glass has no normal in the pass: take it from the depth there
    X = np.stack([(xx - K[0, 2]) / K[0, 0] * z, (yy - K[1, 2]) / K[1, 1] * z, z], -1); X = cv2.GaussianBlur(X.astype(np.float32), (0, 0), 3); g = np.cross(np.gradient(X, axis=0), np.gradient(X, axis=1)); g /= np.linalg.norm(g, axis=2, keepdims=True) + 1e-9; g[g[..., 2] > 0] *= -1; c[hole] = g[hole]; bg = z > 50; a = np.stack([c[..., 0], -c[..., 1], -c[..., 2]], -1) * .5 + .5; a[bg] = .1; a = cv2.medianBlur((np.clip(a, 0, 1) * 255).astype(np.uint8), 5); gl = cv2.blur(hole.astype(np.float32), (25, 25)) > .25; a[gl] = cv2.medianBlur(cv2.medianBlur(a, 27), 15)[gl]; return pil(a)[0]
TR = np.load("p/tris.npz") if os.path.exists("p/tris.npz") else {}
def t_amo(f, u):                                   # full outline of partly hidden objects; the hidden part is hatched
    _, _, G = load(f); b = dim(rgb(f), .62).astype(float); yy, xx = np.mgrid[:H, :W]; hat = ((xx + yy) // 13) % 2 == 0; L = []; out = []
    for g in ("pressure_cooker", "rear_saucepan", "red_lid_jar", "barbecue_seasoning", "dark_sauce", "pepper_mill", "olive_bottle"):
        if g not in TR: continue
        T = TR[g]; q, dz = proj(T.reshape(-1, 3), f); q = np.rint(np.clip(q, -4000, 6000)).astype(np.int32).reshape(-1, 3, 2); m = np.zeros((H, W), np.uint8)
        for t in q[(dz.reshape(-1, 3) > .1).all(1)]: cv2.fillConvexPoly(m, t, 1)
        m = m > 0; v = m & (G == GI[g]); hid = m & ~v; c = np.array(PAL[g], float); b[v] = b[v] * .45 + c * .55; b[hid & hat] = b[hid & hat] * .25 + c * .75; out.append((g, m)); L.append((g, m, v.sum() / max(m.sum(), 1)))
    a = np.clip(b, 0, 255).astype(np.uint8)
    for g, m in out: cv2.drawContours(a, cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], -1, PAL[g], 6)
    im, d = pil(a)
    for g, m, r_ in L:
        if g in ("pressure_cooker", "rear_saucepan"):
            ys, xs = np.where(m); tag(d, np.median(xs), np.percentile(ys, 30 if g == "pressure_cooker" else 45), f"{100 * (1 - r_):.0f}% hidden", tuple(int(k * .5 + 127) for k in PAL[g]), 38)
    return im
def t_flo(f, u):                                   # image motion over 10 frames, from depth, camera path and object poses
    dt = 10; z, I, _ = load(f); K, V = cam(f); yy, xx = np.mgrid[:H, :W]; X = np.stack([(xx - K[0, 2]) / K[0, 0] * z, (yy - K[1, 2]) / K[1, 1] * z, z], -1); P = (X - V[:3, 3]) @ V[:3, :3]; far = z > 50; P[far] = 0
    G = LUT[I]
    for g, rt in (("wood_spatula", "wood_spatula"), ("saute_pan", "saute_pan"), ("omelet", "saute_pan")):
        m = G == GI[g]; D = mat(rt, f + dt) @ np.linalg.inv(mat(rt, f)); P[m] = P[m] @ D[:3, :3].T + D[:3, 3]
    q, _ = proj(P.reshape(-1, 3), f + dt); F = q.reshape(H, W, 2) - np.stack([xx, yy], -1); F[far] = 0; F = np.stack([cv2.medianBlur(F[..., k].astype(np.float32), 5) for k in (0, 1)], -1)
    mag = np.hypot(F[..., 0], F[..., 1]); hsv = np.stack([((np.degrees(np.arctan2(F[..., 1], F[..., 0])) % 360) / 2), np.clip(mag / 40, 0, 1) ** .6 * 235, np.full((H, W), 250.)], -1).astype(np.uint8); c = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB).astype(float); sh = rgb(f).mean(2, keepdims=True) / 255
    im, d = pil(np.clip(c * (.55 + .5 * sh), 0, 255).astype(np.uint8))
    for y in range(75, H - 150, 110):
        for x in range(65, W, 110):
            v = F[y, x] * 2.2; e = (x + v[0], y + v[1]); L = math.hypot(*v)
            if L > 9: h_ = min(1, L / 34); d.line((x, y, *e), fill=(20, 22, 28, 255), width=5); n = v / L; p = np.array([-n[1], n[0]]); d.polygon([tuple(np.array(e) + n * (6 + 13 * h_)), tuple(np.array(e) + p * (4 + 9 * h_)), tuple(np.array(e) - p * (4 + 9 * h_))], fill=(20, 22, 28, 255))
    return im
CM = np.array(json.load(open("nv_color.json"))) if os.path.exists("nv_color.json") else None
def deg(f): t = min(1, max(0, (f - (F0 + INTRO + 15 * SEG) - 6) / (SEG - 14))); t = t * t * (3 - 2 * t); return 46 * t, 1 + .2 * t
def t_nov(f, u):
    a = cv2.resize(rgb(f, "nv"), (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32) / 255
    if CM is not None: a = np.concatenate([a, a * a, np.ones((H, W, 1), np.float32)], -1) @ CM.astype(np.float32)
    im, d = pil((np.clip(a, 0, 1) * 255).astype(np.uint8)); tag(d, 540, 80, f"{deg(f)[0]:.0f}° off the filmed path", CY, 44); return im
TASKS = [("Camera intrinsics", t_intr), ("Camera pose", t_pose), ("Depth", t_dep), ("Surface normals", t_nrm), ("Object detection", t_det), ("Segmentation", t_seg), ("Amodal completion", t_amo), ("Counting", t_cnt),
         ("Metric size", t_size), ("6-DoF object pose", t_6d), ("Materials", t_mat), ("Contact and support", t_con), ("Optical flow", t_flo), ("Object tracking", t_trk), ("State over time", t_sta), ("Novel views", t_nov)]
def view(s, i, title=True):
    f = F0 + i; u = (i - INTRO - (s - 1) * SEG) / SEG
    if s == 0: im, d = pil(rgb(f, "inp")); n = "Input video"
    else: im = TASKS[s - 1][1](f, max(u, 0)); d = ImageDraw.Draw(im, "RGBA"); n = TASKS[s - 1][0]
    if title: tag(d, 24, H - 66, n, WH, 48, (14, 17, 22, 240), "lm")
    return im
CROP = {1: 560, 2: 560, 3: 430, 4: 620, 5: 640, 8: 330, 9: 480, 10: 420, 11: 620, 12: 380, 13: 420, 14: 760, 15: 1000, 16: 560}     # top of each tile picture
def frame(i):
    s = 0 if i < INTRO else 1 + (i - INTRO) // SEG; k = i - (0 if s == 0 else INTRO + (s - 1) * SEG); im = view(s, i)
    if s and k < WIPE:
        t = (k + 1) / (WIPE + 1); t = t * t * (3 - 2 * t); x = int(W * t); old = view(s - 1, i); im.paste(old.crop((x, 0, W, H)), (x, 0)); d = ImageDraw.Draw(im, "RGBA"); d.rectangle((x - 14, 0, x + 14, H), fill=(255, 255, 255, 70)); d.rectangle((x - 4, 0, x + 4, H), fill=WH)
    return im
if __name__ == "__main__":
    O = sys.argv[1]; os.makedirs(O, exist_ok=True)
    if sys.argv[2] == "test":
        k = int(sys.argv[3]); i = INTRO + (k - 1) * SEG + 45 if k else 30; frame(i).save(f"{O}/t{k:02d}.png"); k and view(k, i, False).crop((0, CROP.get(k, 300), 1080, CROP.get(k, 300) + 810)).resize((432, 324), Image.LANCZOS).save(f"{O}/mt{k:02d}.png")
    else:
        for i in range(int(sys.argv[2]), min(N, int(sys.argv[3]))): frame(i).save(f"{O}/{i:05d}.png", compress_level=1)
