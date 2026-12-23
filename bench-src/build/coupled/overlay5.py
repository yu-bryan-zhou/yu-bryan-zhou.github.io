"""v5 overlay (cropped to 1440 x 762, volume as one label above the box width): exact gap lines (dashed where an object hides them), labels beside each neighbour.
Run: python3 -I overlay4.py plan4.json proj.json frames_dir out_dir first last"""
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFont
plan = json.load(open(sys.argv[1])); proj = json.load(open(sys.argv[2])); FD, OD = sys.argv[3:5]; F0, F1 = int(sys.argv[5]), int(sys.argv[6])
os.makedirs(OD, exist_ok=True); K = 2; T = "/usr/share/fonts/truetype/dejavu/"
F = lambda b, n: ImageFont.truetype(T + ("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf"), n * K)
f_n, f_v, f_h, f_s, f_l = F(0, 19), F(1, 20), F(1, 25), F(0, 20), F(0, 16)
G, R, AM = (52, 211, 119), (248, 84, 84), (251, 178, 50)
COL = dict(ok=G, held=G, bad=R, collision=R, fitted=AM); CHIP = (17, 20, 25, 232); GREY = (208, 214, 222); WHITE = (255, 255, 255)
OFF = json.load(open("chips5.json"))                # label centres (px), fixed for the whole clip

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
    for q, al in zip(pr["faces"], (20, 12, 16)): d.polygon(S(q), fill=(*vc, al))
    for q in pr["faces"]: d.line(S(q + q[:1]), fill=(*vc, 190), width=2 * K)
    o = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    for k, c in ck.items():
        if k != "volume": seg(d, pj[k], COL[c["status"]])
    for k, c in ck.items():
        if k == "volume": continue
        col = COL[c["status"]]
        if k == "width":
            chip(d, (pj[k]["a"][0] + pj[k]["b"][0]) / 2, (pj[k]["a"][1] + pj[k]["b"][1]) / 2 - 38, text(c), col, W); continue
        cx, cy = OFF[k]; b = pj[k]["b"]; d.line((cx * K, cy * K, b[0] * K, b[1] * K), fill=(*col, 210), width=2 * K); chip(d, cx, cy, text(c), col, W)
    c = ck["volume"]; p = pj["width"]                   # one label for the volume, right above the box-width label
    mark = "\u2713" if c["status"] == "ok" else f"{c['dev'] * 100:+.0f}% \u2717".replace("-", "\u2212")
    chip(d, (p["a"][0] + p["b"][0]) / 2, (p["a"][1] + p["b"][1]) / 2 - 82, [("box volume  ", f_n, GREY), (f"{c['value'] / 1e6:.2f} L  ", f_v, WHITE), (mark, f_v, vc)], vc, W)
    ns = sum(abs(q["dev"]) <= .10 for q in fr["checks"]); nt = len(fr["checks"])      # status: one segment per measurement within 10%
    sc = G if ns == nt else R; r = [(f"{ns} of {nt}", F(1, 27), sc), ("  satisfied", F(0, 25), WHITE)]
    x, y, h, sw, g = 24, 48, 60, 17, 5; mw = nt * (sw + g) - g; w = 20 + mw + 18 + tw(d, [("9 of 9", F(1, 27), 0), ("  satisfied", F(0, 25), 0)]) / K + 20
    d.rounded_rectangle((x * K, y * K, (x + w) * K, (y + h) * K), 12 * K, fill=(17, 20, 25, 242), outline=(*sc, 255), width=int(2.5 * K))
    for i in range(nt):
        u = x + 20 + i * (sw + g); d.rounded_rectangle((u * K, (y + 17) * K, (u + sw) * K, (y + h - 17) * K), 4 * K, fill=(*(G if i < ns else R), 255 if i < ns else 235))
    runs(d, (x + 20 + mw + 18) * K, (y + h / 2) * K, r)
    v.alpha_composite(o); im.alpha_composite(v.resize((W, H), Image.LANCZOS)); im.convert("RGB").crop((0, 26, W, 788)).save(os.path.join(OD, f"o{f:04d}.png"))
