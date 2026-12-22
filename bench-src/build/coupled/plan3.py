"""v3 coupled-geometry clip: freely rotated objects, exact shortest gaps, box volume. mm. Needs props.json, books.json.
Each object's footprint is a convex polygon grown by a radius (its rounded corners); gaps are exact 2-D distances
between footprints, drawn at a height where both objects have their full outline."""
import json, math
BOX = dict(w=200.0, d=140.0, h=100.0, seam=74.0, bev=2.2, rot=14.0)
LAPTOP = dict(w=304.0, d=212.0, h=15.0, r=12.0, x=-362.0, y=80.0, rot=16.0)
PHONE = dict(w=74.0, d=152.0, h=7.8, r=11.0, x=-203.0, y=-187.0, rot=-25.0)
NOTEBOOK = dict(w=210.0, d=163.0, h=12.0, r=5.0, x=182.0, y=-232.0, rot=-12.0)
PEN = dict(w=134.0, d=10.0, r=0.8, x=-35.0, y=-187.0, rot=65.0)
BOTTLE = dict(x=200.0, y=100.0, r=38.0)
LAMP = dict(x=265.0, y=-45.0, r=62.0)
BOOKS = dict(x=-125.0, y=178.0, rot=-5.0, n=7, jit=[0, 5, 2, -3, 6, 1, 4])
TOL = 0.10
V0 = json.load(open("props.json"))["volume_mm3"]
books = json.load(open("books.json"))[:BOOKS["n"]]

def rot(p, a, o=(0, 0)):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return (o[0] + p[0] * c - p[1] * s, o[1] + p[0] * s + p[1] * c)
def rect(w, d, r, x, y, a):
    u, v = w / 2 - r, d / 2 - r
    return [rot(p, a, (x, y)) for p in ((-u, -v), (u, -v), (u, v), (-u, v))], r
def pt_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return (a[0] + t * dx, a[1] + t * dy)
def edges(P):
    return [(P[i], P[(i + 1) % len(P)]) for i in range(len(P))]
def gap(A, B):
    """signed gap and the two surface points (on A, on B)."""
    (P, r1), (Q, r2) = A, B
    best = None                                     # separating-axis test on the cores
    for a, b in edges(P) + edges(Q):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L == 0: continue
        for sg in (1, -1):
            n = (sg * (b[1] - a[1]) / L, -sg * (b[0] - a[0]) / L)
            ov = max(p[0] * n[0] + p[1] * n[1] for p in P) - min(q[0] * n[0] + q[1] * n[1] for q in Q)
            if best is None or ov < best[0]: best = (ov, n)
    if best and best[0] > 0:
        ov, n = best; mx = max(p[0] * n[0] + p[1] * n[1] for p in P)
        c = [p for p in P if p[0] * n[0] + p[1] * n[1] > mx - 1e-6]
        p = (sum(k[0] for k in c) / len(c), sum(k[1] for k in c) / len(c))
        return -(ov + r1 + r2), (p[0] + n[0] * r1, p[1] + n[1] * r1), (p[0] - n[0] * (ov + r2), p[1] - n[1] * (ov + r2))
    c = [(p, pt_seg(p, *e)) for p in P for e in edges(Q)] + [(pt_seg(q, *e), q) for q in Q for e in edges(P)]
    p, q = min(c, key=lambda k: math.dist(*k)); d = math.dist(p, q); n = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
    return d - r1 - r2, (p[0] + n[0] * r1, p[1] + n[1] * r1), (q[0] - n[0] * r2, q[1] - n[1] * r2)

def flat(o): return rect(o["w"], o["d"], o["r"], o["x"], o["y"], o["rot"])
OBJ = {"laptop": ([flat(LAPTOP)], 9), "phone": ([flat(PHONE)], 4), "notebook": ([flat(NOTEBOOK)], 11.3), "pen": ([flat(PEN)], 5),
       "bottle": ([([(BOTTLE["x"], BOTTLE["y"])], BOTTLE["r"])], None), "lamp": ([([(LAMP["x"], LAMP["y"])], LAMP["r"])], 12)}
bl, x = [], 0.0
for b, j in zip(books, BOOKS["jit"]):
    c = rot((x + b["t"] / 2, j + b["d"] / 2), BOOKS["rot"], (BOOKS["x"], BOOKS["y"])); bl.append(rect(b["t"], b["d"], 1.0, *c, BOOKS["rot"])); x += b["t"]
OBJ["books"] = (bl, None)
NAMES = dict(width="box width", laptop="to laptop", books="to books", lamp="to lamp base", bottle="to bottle", notebook="to notebook",
             pen="to pen", phone="to phone", volume="box volume")

# neighbours must not touch each other in the committed layout (lid lean included in the laptop outline)
hull = dict(LAPTOP); lean = 78.0; cx = rot((0, lean / 2), LAPTOP["rot"], (LAPTOP["x"], LAPTOP["y"])); hull.update(d=212 + lean, x=cx[0], y=cx[1])
fp = {k: v[0] for k, v in OBJ.items()}; fp["laptop"] = [flat(hull)]; ks = list(fp)
for i, a in enumerate(ks):
    for b in ks[i + 1:]:
        g = min(gap(p, q)[0] for p in fp[a] for q in fp[b]); assert g > 8, (a, b, g)

def measures(xc, yc, s):
    w, d, h = BOX["w"] * s, BOX["d"] * s, BOX["h"] * s; A = rect(w, d, BOX["bev"] * s, xc, yc, BOX["rot"])
    zt = h - BOX["bev"] * s
    o = {"width": (w, (*rot((-w / 2, -d / 2), BOX["rot"], (xc, yc)), zt), (*rot((w / 2, -d / 2), BOX["rot"], (xc, yc)), zt))}
    for k, (parts, z) in OBJ.items():
        g, p, q = min((gap(A, B) for B in parts), key=lambda t: t[0]); z = zt if z is None else z
        o[k] = (g, (*p, z), (*q, z))
    c = (xc, yc, h); o["volume"] = (V0 * s ** 3, c, c)
    return o
TRUTH = {k: v[0] for k, v in measures(0, 0, 1).items()}
def ease(t): return t * t * (3 - 2 * t)
C, A_, B_ = (0, 0, 1), (80, 35, 1), (0, 0, 1.4)
SEG = [(45, "hold", C, C), (75, "A", C, A_), (30, "A", A_, A_), (30, "A", A_, C), (75, "B", C, B_), (30, "B", B_, B_), (30, "B", B_, C),
       (120, "C", 0, 0), (15, "hold", C, C)]
def phase_c(u):
    s, y = 1 + 0.33 * math.sin(2 * math.pi * u), 24 * math.sin(math.pi * u); lo, hi = -150, 100
    for _ in range(60):                             # solve x so the bottle gap keeps its committed value
        m = (lo + hi) / 2
        if measures(m, y, s)["bottle"][0] > TRUTH["bottle"]: lo = m
        else: hi = m
    return (m, y, s)
HEAD = {"hold": "Committed scene", "A": "Move the box to fit one query: distance to laptop", "B": "Resize the box to fit one query: box width",
        "C": "Move and resize, holding distance to bottle exact"}
SP = {"A": ("laptop", "fitted"), "B": ("width", "fitted"), "C": ("bottle", "held")}
out = []
for n, ph, a, b in SEG:
    for i in range(n):
        st = phase_c(i / (n - 1)) if ph == "C" else tuple(a[j] + (b[j] - a[j]) * ease(i / (n - 1)) for j in range(3))
        ch, bad, sp = [], 0, SP.get(ph)
        for k, (v, p, q) in measures(*st).items():
            dev = v / TRUTH[k] - 1
            t = sp[1] if sp and sp[0] == k else "collision" if v < 0 else "ok" if abs(dev) <= TOL + 1e-9 else "bad"
            bad += t in ("bad", "collision"); ch.append(dict(id=k, name=NAMES[k], value=v, truth=TRUTH[k], dev=dev, status=t, p0=p, p1=q))
        out.append(dict(phase=ph, box=dict(xc=st[0], yc=st[1], s=st[2]), head=HEAD[ph], nbad=bad, nother=len(ch) - bool(sp), checks=ch))
json.dump(dict(layout=dict(BOX=BOX, LAPTOP=LAPTOP, PHONE=PHONE, NOTEBOOK=NOTEBOOK, PEN=PEN, BOTTLE=BOTTLE, LAMP=LAMP, BOOKS=BOOKS), frames=out), open("plan3.json", "w"))
for i in (0, 130, 265, 345, 375, 405):
    f = out[i]; print(i, f["phase"], f["nbad"], "/", f["nother"], {c["id"]: (round(c["value"] / (1e6 if c["id"] == "volume" else 1), 1), c["status"]) for c in f["checks"]})
