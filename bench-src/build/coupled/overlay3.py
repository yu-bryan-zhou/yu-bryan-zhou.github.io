"""v3 overlay: exact gap lines (dashed where an object hides them), labels beside each neighbour, litre cubes for volume.
Run: python3 -I overlay3.py plan3.json proj.json frames_dir out_dir first last"""
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFont
plan = json.load(open(sys.argv[1])); proj = json.load(open(sys.argv[2])); FD, OD = sys.argv[3:5]; F0, F1 = int(sys.argv[5]), int(sys.argv[6])
os.makedirs(OD, exist_ok=True); K = 2; T = "/usr/share/fonts/truetype/dejavu/"
F = lambda b, n: ImageFont.truetype(T + ("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf"), n * K)
f_n, f_v, f_h, f_s, f_l = F(0, 19), F(1, 20), F(1, 25), F(0, 20), F(0, 16)
G, R, AM = (52, 211, 119), (248, 84, 84), (251, 178, 50)
COL = dict(ok=G, held=G, bad=R, collision=R, fitted=AM); CHIP = (17, 20, 25, 232); GREY = (208, 214, 222); WHITE = (255, 255, 255)
OFF = json.load(open("chips3.json"))                # label centres (px), fixed for the whole clip

def text(c):
    v, st = c["value"], c["status"]; pct = f"{c['dev'] * 100:+.0f}%".replace("-", "\u2212")
    r = [(c["name"] + "  ", f_n, GREY), (f"{-v if v < 0 else v:.0f} mm  ", f_v, WHITE)]
    return r + [({"ok": "\u2713", "held": "\u2713 held", "fitted": "fitted", "collision": "overlap \u2717"}.get(st, pct + " \u2717"), f_v, COL[st])]
def tw(d, r): return sum(d.textlength(t, font=f) for t, f, _ in r)
def runs(d, x, y, r):
    for t, f, c in r: d.text((x, y), t, font=f, fill=(*c, 255), anchor="lm"); x += d.textlength(t, font=f)
def chip(d, cx, cy, r, col, W):
    w = tw(d, r) + 24 * K; h = 38 * K; x = min(max(cx * K - w / 2, 14 * K), W * K - 14 * K - w); y = cy * K - h / 2
    d.rounded_rectangle((x, y, x + w, y + h), 9 * K, fill=CHIP, outline=(*col, 255), width=2 * K); runs(d, x + 12 * K, cy * K, r)
def seg(d, s, col):
    (ax, ay), (bx, by) = [(p[0] * K, p[1] * K) for p in (s["a"], s["b"])]; L = math.hypot(bx - ax, by - ay) or 1
    ux, uy = (bx - ax) / L, (by - ay) / L; t = 9 * K; vis = s["vis"]; n = len(vis)
    for w_, c in ((7 * K, (0, 0, 0, 120)), (3 * K, (*col, 255))):
        u = 0.0
        while u < L:                                # solid where visible, short dashes where hidden
            e = min(u + 5 * K, L); i = min(int((u + e) / 2 / L * n), n - 1)
            if vis[i] or int(u / (5 * K)) % 2 == 0: d.line((ax + ux * u, ay + uy * u, ax + ux * e, ay + uy * e), fill=c, width=w_)
            u = e
        for x, y in ((ax, ay), (bx, by)): d.line((x + uy * t, y - ux * t, x - uy * t, y + ux * t), fill=c, width=w_)
def cube(d, x, y, a, f, fill, line):                # one litre cube, front width scaled by f
    w = a * f; o = a * .32
    d.polygon([(x, y - a), (x + w, y - a), (x + w + o, y - a - o), (x + o, y - a - o)], fill=tuple(min(255, int(c * 1.12)) for c in fill) + (255,), outline=line)
    d.polygon([(x + w, y - a), (x + w + o, y - a - o), (x + w + o, y - o), (x + w, y)], fill=tuple(int(c * .62) for c in fill) + (255,), outline=line)
    d.rectangle((x, y - a, x + w, y), fill=tuple(int(c * .85) for c in fill) + (255,), outline=line)

first = {}; SRC = [first.setdefault(tuple(round(v, 6) for v in x["box"].values()), i) for i, x in enumerate(plan["frames"])]
for f in range(F0, F1 + 1):
    fr = plan["frames"][f]; pr = proj[str(f)]; pj = {s["id"]: s for s in pr["segs"]}; ck = {c["id"]: c for c in fr["checks"]}
    im = Image.open(os.path.join(FD, f"f{SRC[f]:04d}.png")).convert("RGBA"); W, H = im.size; vc = COL[ck["volume"]["status"]]
    v = Image.new("RGBA", (W * K, H * K), (*vc, 0)); d = ImageDraw.Draw(v); S = lambda q: [(x * K, y * K) for x, y in q]
    for q, al in zip(pr["faces"], (40, 24, 32)): d.polygon(S(q), fill=(*vc, al))
    for q in pr["faces"]: d.line(S(q + q[:1]), fill=(*vc, 190), width=2 * K)
    for q in pr["grid"]: d.line(S(q), fill=(255, 255, 255, 215), width=2 * K)
    o = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    for k, c in ck.items():
        if k != "volume": seg(d, pj[k], COL[c["status"]])
    for k, c in ck.items():
        if k == "volume": continue
        col = COL[c["status"]]
        if k == "width":
            chip(d, (pj[k]["a"][0] + pj[k]["b"][0]) / 2, (pj[k]["a"][1] + pj[k]["b"][1]) / 2 - 38, text(c), col, W); continue
        cx, cy = OFF[k]; b = pj[k]["b"]; d.line((cx * K, cy * K, b[0] * K, b[1] * K), fill=(*col, 210), width=2 * K); chip(d, cx, cy, text(c), col, W)
    n = fr["nbad"]; sc = R if n else G                 # header
    sub = f"{n} of {fr['nother']} other checks fail" if n else f"All {fr['nother']}{'' if fr['phase'] == 'hold' else ' other'} checks pass"
    w = max(d.textlength(fr["head"], font=f_h), 330 * K) + 36 * K
    d.rounded_rectangle((20 * K, 18 * K, 20 * K + w, 98 * K), 11 * K, fill=CHIP); d.text((38 * K, 44 * K), fr["head"], font=f_h, fill=WHITE, anchor="lm")
    d.ellipse((38 * K, 69 * K, 50 * K, 81 * K), fill=(*sc, 255)); d.text((60 * K, 75 * K), sub, font=f_s, fill=(*sc, 255), anchor="lm")
    c = ck["volume"]; lit = c["value"] / 1e6; tr = c["truth"] / 1e6; a = 42 * K; st = 60 * K; x0, y1 = 40 * K, 866 * K      # volume panel
    d.rounded_rectangle((20 * K, 754 * K, 534 * K, 882 * K), 11 * K, fill=CHIP, outline=(*vc, 255), width=2 * K)
    mark = "\u2713" if c["status"] == "ok" else f"{c['dev'] * 100:+.0f}% \u2717".replace("-", "\u2212")
    runs(d, 38 * K, 779 * K, [("box volume  ", f_n, GREY), (f"{lit:.2f} L  ", f_v, WHITE), (mark, f_v, vc)])
    d.text((518 * K, 779 * K), "1 cube = 1 litre", font=f_l, fill=(170, 178, 188, 255), anchor="rm")
    for i in range(8):
        x = x0 + i * st; d.rectangle((x, y1 - a, x + a, y1), outline=(92, 99, 110, 255), width=K)
    for i in range(8):
        q = min(max(lit - i, 0), 1)
        if q > 0.01: cube(d, x0 + i * st, y1, a, q, vc, (17, 20, 25, 255))
    x = x0 + int(tr) * st + (tr % 1) * a; d.line((x, y1 - a - 18 * K, x, y1 + 6 * K), fill=WHITE, width=3 * K)
    leg = "\u2713 within 10%    \u2717 off by more than 10%    white mark, dashed outline: committed scene"; w = d.textlength(leg, font=f_l) + 28 * K
    d.rounded_rectangle((W * K - 20 * K - w, 850 * K, W * K - 20 * K, 882 * K), 9 * K, fill=(255, 255, 255, 220)); d.text((W * K - 6 * K - w, 866 * K), leg, font=f_l, fill=(40, 44, 52, 255), anchor="lm")
    v.alpha_composite(o); im.alpha_composite(v.resize((W, H), Image.LANCZOS)); im.convert("RGB").save(os.path.join(OD, f"o{f:04d}.png"))
