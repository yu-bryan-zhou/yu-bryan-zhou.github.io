"""Labels for the desk clip, 1740 x 1024. Same design as the live version: exact gap lines (dashed where an object hides them),
one label per measurement, the count of satisfied measurements top left.
python3 -I overlay6.py check plan6.json proj.json                 label overlap test over all frames
python3 -I overlay6.py draw plan6.json proj.json FRAMES OUT a b   frames a..b"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
H0 = os.path.dirname(os.path.abspath(__file__)); K = 2; W, H = 1740, 1024
def F(w, n):
    f = ImageFont.truetype(H0 + "/assets/fonts/Inter.ttf", n * K); ax = f.get_variation_axes(); f.set_variation_by_axes([min(32, max(14, n)) if a["name"] in (b"Optical Size", "Optical Size") or a["minimum"] == 14 else w for a in ax]); return f
f_n, f_v, f_b, f_s = F(450, 25), F(650, 26), F(700, 34), F(450, 32)
G, R, AM = (52, 211, 119), (248, 84, 84), (251, 178, 50); COL = dict(ok=G, held=G, bad=R, fitted=AM); CHIP = (17, 20, 25, 244); GREY, WHITE = (212, 217, 225), (255, 255, 255)
CH, PAD, EDGE = 50, 15, 14
OFF = dict(laptop=(902, 834, 1), phone=(918, 900, 1), notebook=(1078, 985, .5), pen=(1402, 638, 0), lamp=(1726, 244, 1), bottle=(862, 172, 1), books=(964, 266, 0)); UP = dict(width=-48, volume=-106); AT, TL = .40, dict(lamp=.8)      # label anchor (x, y, share of the label left of x); box labels ride above the width line
if os.environ.get("LAB"): _q = json.loads(os.environ["LAB"]); TL.update(_q.pop("T", {})); AT = _q.pop("AT", AT); UP.update(_q.pop("UP", {})); OFF.update({k: tuple(v) for k, v in _q.items()})      # trial layouts
tmp = ImageDraw.Draw(Image.new("RGB", (8, 8)))
def tw(t, f): D = tmp.textlength("0", font=f); return sum(D if c.isdigit() else tmp.textlength(c, font=f) for c in t) if any(c.isdigit() for c in t) else tmp.textlength(t, font=f)
def put(d, x, y, t, f, col):                          # digits sit in equal cells, so a changing number does not shake the label
    if not any(c.isdigit() for c in t): d.text((x, y), t, font=f, fill=(*col, 255), anchor="ls"); return x + tmp.textlength(t, font=f)
    D = tmp.textlength("0", font=f)
    for c in t:
        w = D if c.isdigit() else tmp.textlength(c, font=f); d.text((x + (w - tmp.textlength(c, font=f)) / 2, y), c, font=f, fill=(*col, 255), anchor="ls"); x += w
    return x
def runs(c):
    k, st = c["id"], c["status"]; v = f"{c['value'] / 1e6:.2f} L" if k == "volume" else f"{c['value']:.0f} mm"; pct = f"{c['dev'] * 100:+.0f}%".replace("-", "\u2212"); col = COL[st]
    return [(c["name"], f_n, GREY), (v, f_v, WHITE)] + ({"ok": [("ok", None, col)], "held": [("ok", None, col), ("held", f_v, col)], "fitted": [("fitted", f_v, col)]}.get(st) or [(pct, f_v, col), ("no", None, col)])
GAP = 11 * K
def width(r): return sum(20 * K if t in ("ok", "no") and f is None else tw(t, f) for t, f, _ in r) + GAP * (len(r) - 1)
RIDE = {i: q for i, q in enumerate(json.load(open(H0 + "/ride6.json")))} if os.path.exists(H0 + "/ride6.json") else {}
def place(fr, pr):
    """label boxes (x0, y0, x1, y1) in output pixels."""
    s = {q["id"]: q for q in pr["segs"]}; a, b = s["width"]["a"], s["width"]["b"]; out = {}; rx, ry = RIDE.get(fr["n"], (0, 0))
    for c in fr["checks"]:
        k = c["id"]; w = width(runs(c)) / K + 2 * PAD; cx, cy, sh = OFF[k] if k in OFF else (a[0] + (b[0] - a[0]) * AT + rx, a[1] + (b[1] - a[1]) * AT + UP[k] + ry, .5); x = min(max(cx - w * sh, EDGE), W - EDGE - w); out[k] = (x, cy - CH / 2, x + w, cy + CH / 2)
    return out
def chip(d, bx, r, col):
    x0, y0, x1, y1 = (v * K for v in bx); d.rounded_rectangle((x0, y0, x1, y1), 11 * K, fill=CHIP, outline=(*col, 255), width=round(2.4 * K)); x = x0 + PAD * K; cy = (y0 + y1) / 2; base = cy + 9.3 * K
    for t, f, c in r:
        if f is None:
            p = [(1, .5), (6.2, 5.8), (17, -6.2)] if t == "ok" else None; g = lambda q: [(x + u * K, cy + v * K) for u, v in q]
            for q in ([p] if p else [[(2.5, -6.5), (15.5, 6.5)], [(15.5, -6.5), (2.5, 6.5)]]): d.line(g(q), fill=(*c, 255), width=round(3.1 * K), joint="curve"); [d.ellipse((u - 1.5 * K, v - 1.5 * K, u + 1.5 * K, v + 1.5 * K), fill=(*c, 255)) for u, v in g(q)]
            x += 20 * K
        else: x = put(d, x, base, t, f, c)
        x += GAP
def seg(d, s, col):
    (ax, ay), (bx, by) = [(p[0] * K, p[1] * K) for p in (s["a"], s["b"])]; L = math.hypot(bx - ax, by - ay) or 1; ux, uy = (bx - ax) / L, (by - ay) / L; t = 11 * K; vis = s["vis"]; n = len(vis)
    P = lambda u, v: (ax + ux * u, ay + uy * u, ax + ux * v, ay + uy * v); R_ = []                 # runs of equal visibility
    for i, q in enumerate(vis): R_ = R_[:-1] + [(q, R_[-1][1], i + 1)] if R_ and R_[-1][0] == q else R_ + [(q, i, i + 1)]
    for w_, c in ((8.4 * K, (0, 0, 0, 112)), (3.8 * K, (*col, 255))):
        for q, i, j in R_:                            # solid where the camera sees it, dashes where an object is in front
            u, e = L * i / n, L * j / n
            if q: d.line(P(u, e), fill=c, width=round(w_)); continue
            while u < e: d.line(P(u, min(u + 7 * K, e)), fill=c, width=round(w_ * .82)); u += 13 * K
        for x, y in ((ax, ay), (bx, by)): d.line((x + uy * t, y - ux * t, x - uy * t, y + ux * t), fill=c, width=round(w_))
def edge_of(bx, p):
    """where the leader leaves the label: the point of its border nearest to p."""
    return min(max(p[0], bx[0] + 14), bx[2] - 14) if not bx[0] <= p[0] <= bx[2] else p[0], min(max(p[1], bx[1]), bx[3])
def status_box(): return 30, 28, 30 + 26 + 9 * 29 - 7 + 22 + (tw("9 of 9", f_b) + tw(" ", f_s) + tw("satisfied", f_s)) / K + 14 + 26, 28 + 78
def draw(im, fr, pr):
    ck = {c["id"]: c for c in fr["checks"]}; s = {q["id"]: q for q in pr["segs"]}; vc = COL[ck["volume"]["status"]]; bx = place(fr, pr); S = lambda q: [(x * K, y * K) for x, y in q]
    v = Image.new("RGBA", (W * K, H * K), (*vc, 0)); d = ImageDraw.Draw(v)
    for q in pr["faces"]: d.line(S(q + q[:2]), fill=(*vc, 205), width=round(2.2 * K), joint="curve")
    b = fr["box"]; mv = min(1, max(math.hypot(b["xc"] - B0[0], b["yc"] - B0[1]) / 6, abs(b["s"] - 1) / .04)); g = Image.new("RGBA", v.size, (255, 255, 255, 0)); dg = ImageDraw.Draw(g)
    if mv > 0:                                        # dashed: where the box really stands
        for q in pr["ghost"]:
            (ax, ay), (cx, cy) = S([q["a"], q["b"]]); L = math.hypot(cx - ax, cy - ay); n = len(q["vis"]); u = 0
            while u < L:
                e = min(u + 13 * K, L); i = int((u + e) / 2 / L * n)
                if q["vis"][min(i, n - 1)] and q["vis"][min(int(u / L * n), n - 1)] and q["vis"][min(int(e / L * n), n - 1)]: P = (ax + (cx - ax) * u / L, ay + (cy - ay) * u / L, ax + (cx - ax) * e / L, ay + (cy - ay) * e / L); dg.line(P, fill=(20, 14, 8, int(70 * mv)), width=round(5 * K)); dg.line(P, fill=(255, 255, 255, int(235 * mv)), width=round(2.8 * K))
                u += 22 * K
    o = Image.new("RGBA", v.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    for k in ck:
        if k != "volume": seg(d, s[k], COL[ck[k]["status"]])
    for k in OFF: m = [s[k]["a"][i] + (s[k]["b"][i] - s[k]["a"][i]) * TL.get(k, .5) for i in (0, 1)]; e = edge_of(bx[k], m); d.line((*[t * K for t in e], *[t * K for t in m]), fill=(*COL[ck[k]["status"]], 215), width=round(2.2 * K)); d.ellipse([t * K + q * 4.2 * K for q in (-1, 1) for t in m], fill=(*COL[ck[k]["status"]], 255))
    for k in ck: chip(d, bx[k], runs(ck[k]), COL[ck[k]["status"]])
    ns = sum(abs(q["dev"]) <= .10 + 1e-9 for q in fr["checks"]); sc = G if ns == 9 else R; x0, y0, x1, y1 = status_box(); d.rounded_rectangle([t * K for t in (x0, y0, x1, y1)], 15 * K, fill=(17, 20, 25, 243), outline=(*sc, 255), width=round(3 * K))
    for i in range(9): u = x0 + 26 + i * 29; d.rounded_rectangle([t * K for t in (u, y0 + 22, u + 22, y1 - 22)], 5 * K, fill=(*(G if i < ns else R), 255 if i < ns else 235))
    x = (x0 + 26 + 9 * 29 - 7 + 22) * K; y = ((y0 + y1) / 2 + 12) * K; x = put(d, x, y, f"{ns} of 9", f_b, sc); put(d, x + 14 * K, y, "satisfied", f_s, WHITE)
    im = im.convert("RGBA")
    for q in (v, g, o): im.alpha_composite(q.resize((W, H), Image.LANCZOS))
    return im.convert("RGB")
def grade(im):                                        # lens falloff only
    a = np.asarray(im.convert("RGB"), np.float32); y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]]; r2 = ((x / a.shape[1] - .5) ** 2 + ((y / a.shape[0] - .5) * a.shape[0] / a.shape[1]) ** 2) / .335; return Image.fromarray((a * (1 - .13 * r2[..., None] ** 1.3) + .5).clip(0, 255).astype(np.uint8))
plan = json.load(open(sys.argv[2]))["frames"]; [f.update(n=i) for i, f in enumerate(plan)]; proj = json.load(open(sys.argv[3])); first = {}; SRC = [first.setdefault(tuple(round(v, 6) for v in f["box"].values()), i) for i, f in enumerate(plan)]; b = plan[0]["box"]; B0 = (b["xc"], b["yc"])
if sys.argv[1] == "check":
    bad = {}; st = status_box(); low = 1e9
    for i, f in enumerate(plan):
        bx = place(f, proj[str(SRC[i])]); bx["status"] = st; ks = list(bx)
        for k in ks: x0, y0, x1, y1 = bx[k]; low = min(low, x0, y0, W - x1, H - y1)
        for n, p in enumerate(ks):
            for q in ks[n + 1:]:
                A, C = bx[p], bx[q]; g = max(max(A[0], C[0]) - min(A[2], C[2]), max(A[1], C[1]) - min(A[3], C[3]))
                if g < 6: bad.setdefault((p, q), []).append((i, round(g)))
    print("nearest label to the frame edge:", round(low, 1), "px"); print("label pairs closer than 6 px:", {k: (len(v), min(v, key=lambda t: t[1])) for k, v in bad.items()} or "none")
elif sys.argv[1] == "draw":
    FD, OD, a, b = sys.argv[4], sys.argv[5], int(sys.argv[6]), int(sys.argv[7]); os.makedirs(OD, exist_ok=True)
    for i in range(a, b + 1): im = Image.open(f"{FD}/f{SRC[i]:04d}.png"); im = im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS); draw(grade(im), plan[i], proj[str(SRC[i])]).save(f"{OD}/o{i:04d}.png", compress_level=2)
