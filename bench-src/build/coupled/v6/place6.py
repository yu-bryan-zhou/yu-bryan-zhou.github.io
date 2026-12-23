"""Finds fixed label positions: no label may touch another or leave the frame, labels should not cover a gap line or an object, leaders stay short and do not cross.
python3 -I place6.py plan6.json proj.json [T]     T = where a leader meets its gap line (0 = box end, 1 = neighbour's end)"""
import json, math, sys, runpy, itertools, random
import numpy as np
sys.argv = [sys.argv[0], "lib"] + sys.argv[1:]; O = runpy.run_path(__file__.replace("place6", "overlay6")); plan, proj, SRC = O["plan"], O["proj"], O["SRC"]; W, H, CH = O["W"], O["H"], O["CH"]
T = float(sys.argv[4]) if len(sys.argv) > 4 else .5; FR = sorted(set(range(0, 450, 6)) | {92, 119, 222, 254, 336, 351, 381, 397}); KS = list(O["OFF"])
OBJ = [(3.0, [(310, 285), (790, 230), (820, 535), (360, 605)]), (2.2, [(360, 605), (820, 540), (902, 735), (395, 825)]), (2.6, [(940, 752), (1063, 762), (1054, 943), (922, 935)]), (5.0, [(1312, 888), (1452, 762), (1482, 785), (1335, 892)]),
       (.5, [(1163, 745), (1527, 757), (1573, 965), (1180, 955)]), (1.3, [(870, 95), (985, 95), (985, 490), (870, 490)]), (.7, [(1003, 60), (1390, 60), (1388, 440), (1003, 440)]), (2.2, [(1320, 165), (1455, 75), (1490, 90), (1485, 245)]),
       (1.2, [(1386, 400), (1475, 385), (1565, 430), (1540, 490), (1420, 490)]), (2.0, [(88, 630), (322, 630), (322, 865), (88, 865)]), (1.0, [(150, 130), (358, 130), (358, 458), (150, 458)])]
def mask(poly):
    from PIL import Image, ImageDraw
    m = Image.new("L", (W // 4, H // 4)); ImageDraw.Draw(m).polygon([(x / 4, y / 4) for x, y in poly], fill=1); return np.asarray(m, np.float32)
base = sum(w * mask(p) for w, p in OBJ); I0 = lambda a: np.pad(a.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
def rect(I, x0, y0, x1, y1): g = lambda v, m: np.clip((np.asarray(v) / 4).round().astype(int), 0, m); X0, X1, Y0, Y1 = g(x0, W // 4), g(x1, W // 4), g(y0, H // 4), g(y1, H // 4); return (I[Y1, X1] - I[Y0, X1] - I[Y1, X0] + I[Y0, X0]) / (CH * 300 / 16)
D = []
for f in FR:
    pr = proj[str(SRC[f])]; fr = plan[f]; s = {q["id"]: q for q in pr["segs"]}; B = base.copy(); [np.maximum(B, w * mask(q), out=B) for w, q in zip((.9, 1.6, 1.0), pr["faces"])]
    D.append(dict(I=I0(B), seg={k: (s[k]["a"], s[k]["b"], sum(s[k]["vis"]) / len(s[k]["vis"])) for k in KS + ["width"]}, w={c["id"]: O["width"](O["runs"](c)) / O["K"] + 2 * O["PAD"] for c in fr["checks"]}, box=O["place"](fr, pr)))
def hit(r, a, b, pad=9):                              # length share of segment ab inside the grown rectangle
    x0, y0, x1, y1 = r[0] - pad, r[1] - pad, r[2] + pad, r[3] + pad; dx, dy = b[0] - a[0], b[1] - a[1]; t0, t1 = 0.0, 1.0
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if abs(p) < 1e-9:
            if q < 0: return 0.0
        elif p < 0: t0 = max(t0, q / p)
        else: t1 = min(t1, q / p)
    return max(0.0, t1 - t0) * math.hypot(dx, dy)
def cross(a, b, c, d): o = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]); return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0
def box(k, q, d): w = d["w"][k]; x = min(max(q[0] - w * q[2], O["EDGE"]), W - O["EDGE"] - w); return x, q[1] - CH / 2, x + w, q[1] + CH / 2
def lead(k, r, d): a, b, _ = d["seg"][k]; m = [a[i] + (b[i] - a[i]) * T for i in (0, 1)]; return O["edge_of"](r, m), m
ST = O["status_box"]()
def cost(k, q, Q):
    """cost of label k at q while the others stand at Q."""
    if not O["EDGE"] + CH / 2 <= q[1] <= H - O["EDGE"] - CH / 2: return 1e9
    t = 0.0
    for d in D:
        r = box(k, q, d); e, m = lead(k, r, d); others = [(j, box(j, Q[j], d)) for j in KS if j != k] + [("volume", d["box"]["volume"]), ("width", d["box"]["width"]), ("status", ST)]
        for j, o in others:
            g = max(max(r[0], o[0]) - min(r[2], o[2]), max(r[1], o[1]) - min(r[3], o[3]))
            if g < 9: t += 60 + 4 * (9 - g)
            elif g < 14: t += 1.5
            if j != "status": t += .05 * hit(o, e, m, 2)                               # leader runs under another label
            if j in KS:
                e2, m2 = lead(j, o, d); t += 5.0 * cross(e, m, e2, m2) + .05 * hit(r, e2, m2, 2)
        t += 1.6 * float(rect(d["I"], *r))
        for j, (a, b, v) in d["seg"].items(): h = hit(r, a, b); t += (.30 if v > .3 else .12) * h + (2.0 if h > 0 else 0) + (3.0 * cross(e, m, a, b) if j != k else 0)
        L = math.hypot(e[0] - m[0], e[1] - m[1]); t += L / 60 + (3 if L < 14 else 0)
    return t / len(D)
def total(Q): return sum(cost(k, Q[k], Q) for k in KS)
if __name__ == "__main__":
    Q0 = {k: tuple(v) for k, v in O["OFF"].items()}; print("current", round(total(Q0), 2), {k: round(cost(k, Q0[k], Q0), 2) for k in KS}); best = (1e9, None); rng = random.Random(3)
    for trial in range(4):
        Q = dict(Q0)
        if trial: Q = {k: (min(max(v[0] + rng.gauss(0, 120), 30), W - 30), min(max(v[1] + rng.gauss(0, 90), 40), H - 40), v[2]) for k, v in Q0.items()}
        for step in (48, 24, 12, 6):
            for sweep in range(3):
                ch = False
                for k in rng.sample(KS, len(KS)):
                    q = Q[k]; c0 = cost(k, q, Q); C = [(q[0] + i * step, q[1] + j * step, s) for i in range(-3, 4) for j in range(-3, 4) for s in ((0, .5, 1) if step >= 24 else (q[2],))]; c, n = min((cost(k, u, Q), u) for u in C)
                    if c < c0 - 1e-6: Q[k] = n; ch = True
                if not ch: break
        s = total(Q); print("trial", trial, round(s, 2), {k: (round(v[0]), round(v[1]), v[2]) for k, v in Q.items()}, flush=True)
        if s < best[0]: best = (s, Q)
    Q = best[1]; print("BEST", T, round(best[0], 2), "OFF = dict(" + ", ".join(f"{k}=({v[0]:.0f}, {v[1]:.0f}, {v[2]:g})" for k, v in Q.items()) + ")", {k: round(cost(k, Q[k], Q), 2) for k in KS})
