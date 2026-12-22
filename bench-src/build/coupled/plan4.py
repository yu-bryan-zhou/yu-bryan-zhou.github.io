"""v4 coupled-geometry clip: freely rotated objects, exact shortest gaps, box volume. mm. Needs props.json, books.json.
Each object's footprint is a convex polygon grown by a radius (its rounded corners); gaps are exact 2-D distances
between footprints, drawn at a height where both objects have their full outline."""
import json, math
BOX = dict(w=200.0, d=140.0, h=100.0, seam=74.0, bev=2.2, rot=9.0)
X0, Y0 = 208.0, 92.0                                # committed box centre: right of the laptop, off the middle of the picture
LAPTOP = dict(w=304.0, d=212.0, h=15.0, r=12.0, x=-150.0, y=20.0, rot=5.0)
PHONE = dict(w=74.0, d=152.0, h=7.8, r=11.0, x=67.0, y=-150.0, rot=-9.0)
NOTEBOOK = dict(w=210.0, d=163.0, h=12.0, r=5.0, x=268.0, y=-172.0, rot=-7.0)
PEN = dict(w=134.0, d=10.0, r=0.8, x=290.0, y=-170.0, rot=38.0, z=12.0)
BOTTLE = dict(x=62.0, y=262.0, r=38.0)
LAMP = dict(x=452.0, y=250.0, r=62.0)
BOOKS = dict(x=126.0, y=278.0, rot=-2.0, n=6, jit=[0, 5, 2, -3, 6, 1, 4])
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
OBJ = {"laptop": ([flat(LAPTOP)], 9), "phone": ([flat(PHONE)], 4), "notebook": ([flat(NOTEBOOK)], 11.3), "pen": ([flat(PEN)], 17),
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
        if {a, b} == {"pen", "notebook"}: continue          # the pen lies on the notebook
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
TRUTH = {k: v[0] for k, v in measures(X0, Y0, 1).items()}
def ease(t): return t * t * (3 - 2 * t)
C, A_, B_ = (X0, Y0, 1), (X0 + 78, Y0 + 24, 1), (X0, Y0, 1.4)
SEG = [(45, "hold", C, C), (75, "A", C, A_), (30, "A", A_, A_), (30, "A", A_, C), (75, "B", C, B_), (30, "B", B_, B_), (30, "B", B_, C),
       (120, "C", 0, 0), (15, "hold", C, C)]
def phase_c(u):
    s = 1 + 0.33 * math.sin(2 * math.pi * u); dx, dy = X0 - BOTTLE["x"], Y0 - BOTTLE["y"]
    a = math.atan2(dy, dx) + math.radians(11) * math.sin(math.pi * u); lo, hi = 0, 600
    for _ in range(60):                             # slide along a ray from the bottle until its gap has the committed value
        m = (lo + hi) / 2
        if measures(BOTTLE["x"] + m * math.cos(a), BOTTLE["y"] + m * math.sin(a), s)["bottle"][0] < TRUTH["bottle"]: lo = m
        else: hi = m
    return (BOTTLE["x"] + m * math.cos(a), BOTTLE["y"] + m * math.sin(a), s)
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
json.dump(dict(layout=dict(BOX=dict(BOX, x=X0, y=Y0), LAPTOP=LAPTOP, PHONE=PHONE, NOTEBOOK=NOTEBOOK, PEN=PEN, BOTTLE=BOTTLE, LAMP=LAMP, BOOKS=BOOKS), frames=out), open("plan4.json", "w"))
assert all(abs(c["value"] - c["truth"]) < 1e-3 for f in out if f["phase"] == "C" for c in f["checks"] if c["id"] == "bottle")
print("smallest gap mm:", min((round(c["value"], 1), c["id"], i) for i, f in enumerate(out) for c in f["checks"]))
for i in (0, 130, 265, 345, 375, 405):
    f = out[i]; print(i, f["phase"], f["nbad"], "/", f["nother"], {c["id"]: (round(c["value"] / (1e6 if c["id"] == "volume" else 1), 1), c["status"]) for c in f["checks"]})
