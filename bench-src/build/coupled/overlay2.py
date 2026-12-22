"""Draw exact measurement segments, callouts and the phase header over rendered frames.
Run: python3 -I overlay.py plan.json proj.json frames_dir out_dir [first last]"""
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFont

plan = json.load(open(sys.argv[1])); proj = json.load(open(sys.argv[2])); FD, OD = sys.argv[3], sys.argv[4]
F0 = int(sys.argv[5]) if len(sys.argv) > 5 else 0; F1 = int(sys.argv[6]) if len(sys.argv) > 6 else len(plan["frames"]) - 1
os.makedirs(OD, exist_ok=True)
K = 2                                    # supersampling
FT = "/usr/share/fonts/truetype/dejavu/"
f_name = ImageFont.truetype(FT + "DejaVuSans.ttf", 19 * K)
f_val = ImageFont.truetype(FT + "DejaVuSans-Bold.ttf", 19 * K)
f_h1 = ImageFont.truetype(FT + "DejaVuSans-Bold.ttf", 25 * K)
f_h2 = ImageFont.truetype(FT + "DejaVuSans.ttf", 19 * K)
f_leg = ImageFont.truetype(FT + "DejaVuSans.ttf", 16 * K)
COL = {"ok": (34, 197, 94), "bad": (239, 68, 68), "collision": (239, 68, 68), "fitted": (245, 166, 35), "held": (34, 197, 94)}
CHIP = (17, 20, 25, 228)
# fixed callout anchors (top-left, 1x px) chosen in the empty table areas around the box
ANCHOR = {"books": ("L", 950, 24), "laptop": ("L", 30, 722), "bottle": ("R", 1418, 300), "width": ("R", 1418, 545),
          "notebook": ("R", 1418, 615), "volume": ("R", 1418, 685), "mass": ("R", 1418, 755)}


def unit(c, v):
    if c["id"] == "volume":
        return f"{v / 1e6:.2f} L  "
    if c["id"] == "mass":
        return f"{v:.2f} kg  "
    return f"{v:.0f} mm  "


def fmt(c):
    v, st = c["value"], c["status"]
    if st == "collision":
        return [(c["name"] + "  ", f_name, (205, 212, 220)), (f"overlap {abs(v):.0f} mm  ", f_val, (255, 255, 255)), ("\u2717 collision", f_val, COL[st])]
    val = unit(c, v)
    if st == "ok":
        return [(c["name"] + "  ", f_name, (205, 212, 220)), (val, f_val, (255, 255, 255)), ("\u2713", f_val, COL[st])]
    if st == "held":
        return [(c["name"] + "  ", f_name, (205, 212, 220)), (val, f_val, (255, 255, 255)), ("\u2713 held exact", f_val, COL[st])]
    if st == "fitted":
        return [(c["name"] + "  ", f_name, (205, 212, 220)), (val, f_val, (255, 255, 255)), ("tuned to fit", f_val, COL[st])]
    d = c["dev"] * 100
    return [(c["name"] + "  ", f_name, (205, 212, 220)), (val, f_val, (255, 255, 255)), (f"{d:+.0f}%  \u2717".replace("-", "\u2212"), f_val, COL[st])]


def runs_w(dr, runs):
    return sum(dr.textlength(t, font=f) for t, f, _ in runs)


def chip(dr, x, y, runs, border):
    pad_x, pad_y, h = 12 * K, 8 * K, 23 * K
    w = runs_w(dr, runs) + 2 * pad_x
    dr.rounded_rectangle((x, y, x + w, y + h + 2 * pad_y), radius=9 * K, fill=CHIP, outline=border + (255,), width=2 * K)
    cx = x + pad_x
    for t, f, col in runs:
        dr.text((cx, y + pad_y + h / 2), t, font=f, fill=col + (255,), anchor="lm"); cx += dr.textlength(t, font=f)
    return (x, y, x + w, y + h + 2 * pad_y)


def seg(dr, a, b, col):
    ax, ay, bx, by = a[0] * K, a[1] * K, b[0] * K, b[1] * K
    L = math.hypot(bx - ax, by - ay) or 1; nx, ny = -(by - ay) / L, (bx - ax) / L; t = 9 * K
    for w_, c_ in ((8 * K, (0, 0, 0, 110)), (3 * K, col + (255,))):
        dr.line((ax, ay, bx, by), fill=c_, width=w_)
        for px, py in ((ax, ay), (bx, by)):
            dr.line((px - nx * t, py - ny * t, px + nx * t, py + ny * t), fill=c_, width=w_)


def leader(dr, box, p, col):
    x0, y0, x1, y1 = box; px, py = p[0] * K, p[1] * K
    qx, qy = min(max(px, x0), x1), min(max(py, y0), y1)
    dr.line((qx, qy, px, py), fill=col + (200,), width=2 * K)
    dr.ellipse((px - 5 * K, py - 5 * K, px + 5 * K, py + 5 * K), fill=col + (255,), outline=(0, 0, 0, 140), width=K)


for f in range(F0, F1 + 1):
    fr = plan["frames"][f]; pj = {s["id"]: s for s in proj[str(f)]["segs"]}
    im = Image.open(os.path.join(FD, f"f{f:04d}.png")).convert("RGBA")
    W, H = im.size
    ov = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0)); dr = ImageDraw.Draw(ov)
    order = ["books", "laptop", "notebook", "bottle", "width", "volume", "mass"]
    checks = {c["id"]: c for c in fr["checks"]}
    for k in order:                                  # segments first, chips on top
        if k not in ("volume", "mass"):
            seg(dr, pj[k]["a"], pj[k]["b"], COL[checks[k]["status"]])
    for k in order:
        c = checks[k]; col = COL[c["status"]]; runs = fmt(c)
        side, ax, ay = ANCHOR[k]
        if side == "R":                              # right-aligned callout
            ax = ax - (runs_w(dr, runs) / K + 24)
        bx = (ax * K, ay * K, ax * K + runs_w(dr, runs) + 24 * K, ay * K + 39 * K)
        mid = ((pj[k]["a"][0] + pj[k]["b"][0]) / 2, (pj[k]["a"][1] + pj[k]["b"][1]) / 2)
        leader(dr, bx, mid, col)
        chip(dr, ax * K, ay * K, runs, col)
    # header
    if fr["phase"] == "hold":
        sub, scol = f"All {len(checks)} checks pass", COL["ok"]
    else:
        n = fr["nbad"]; sub = f"{n} of {fr['nother']} other checks fail" if n else f"All {fr['nother']} other checks pass"
        scol = COL["bad"] if n else COL["ok"]
    x, y = 22 * K, 20 * K
    w = max(dr.textlength(fr["head"], font=f_h1), dr.textlength(sub, font=f_h2) + 22 * K) + 36 * K
    dr.rounded_rectangle((x, y, x + w, y + 82 * K), radius=11 * K, fill=CHIP)
    dr.text((x + 18 * K, y + 14 * K), fr["head"], font=f_h1, fill=(255, 255, 255, 255))
    dr.ellipse((x + 18 * K, y + 55 * K, x + 30 * K, y + 67 * K), fill=scol + (255,))
    dr.text((x + 40 * K, y + 61 * K), sub, font=f_h2, fill=scol + (255,), anchor="lm")
    # legend
    leg = "\u2713 within 10% of the committed scene    \u2717 off by more than 10%    dashed outline: committed position"
    lw = dr.textlength(leg, font=f_leg) + 28 * K; ly = H * K - 52 * K
    dr.rounded_rectangle((22 * K, ly, 22 * K + lw, ly + 34 * K), radius=9 * K, fill=(255, 255, 255, 215))
    dr.text((36 * K, ly + 17 * K), leg, font=f_leg, fill=(40, 44, 52, 255), anchor="lm")
    ov = ov.resize((W, H), Image.LANCZOS)
    Image.alpha_composite(im, ov).convert("RGB").save(os.path.join(OD, f"o{f:04d}.png"))
print("overlay done", F0, F1)
