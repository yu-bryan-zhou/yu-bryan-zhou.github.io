"""Motion, exact gaps and pass counts for the desk clip. mm. Needs props6.json (box volume from the mesh).
python3 plan6.py solve   put laptop, pen and books where their gaps equal the committed scene
python3 plan6.py         write plan6.json"""
import json, math, sys
import outline6 as O
TOL = .10; WANT = dict(laptop=106.645, notebook=94.036, pen=165.034, books=92.986)
def pt_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = dx * dx + dy * dy; t = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L)); return (a[0] + t * dx, a[1] + t * dy)
def edges(P): return [(P[i], P[(i + 1) % len(P)]) for i in range(len(P))]
def gap(A, B):
    """signed gap and the two surface points (on A, on B)."""
    (P, r1), (Q, r2) = A, B; best = None
    for a, b in edges(P) + edges(Q):                             # separating axes of the cores
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L == 0: continue
        for sg in (1, -1):
            n = (sg * (b[1] - a[1]) / L, -sg * (b[0] - a[0]) / L); ov = max(p[0] * n[0] + p[1] * n[1] for p in P) - min(q[0] * n[0] + q[1] * n[1] for q in Q)
            if best is None or ov < best[0]: best = (ov, n)
    if best and best[0] > 0: raise SystemExit("objects overlap")
    c = [(p, pt_seg(p, *e)) for p in P for e in edges(Q)] + [(pt_seg(q, *e), q) for q in Q for e in edges(P)]; p, q = min(c, key=lambda k: math.dist(*k)); d = math.dist(p, q); n = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
    return d - r1 - r2, (p[0] + n[0] * r1, p[1] + n[1] * r1), (q[0] - n[0] * r2, q[1] - n[1] * r2)
B = O.BOX
def outline(xc, yc, s): return O.rrect(dict(w=B["w"] * s, d=B["d"] * s, r=B["bev"] * s, x=xc, y=yc, rot=B["rot"]))
C = (B["x"], B["y"], 1.0)
if sys.argv[1:] == ["solve"]:
    sol = {}
    for k, name, (ux, uy) in (("LAPTOP", "laptop", O.rot((-1, 0), O.LAPTOP["rot"])), ("PEN", "pen", O.rot((1, 0), -80.0)), ("BOOKS", "books", (0, 1)), ("NOTEBOOK", "notebook", (0, -1))):
        q = getattr(O, k); x0, y0 = q["x"], q["y"]; lo, hi = -25, 25
        for _ in range(60):
            m = (lo + hi) / 2; q["x"], q["y"] = x0 + m * ux, y0 + m * uy; g = min(gap(outline(*C), f)[0] for f in O.footprints()[name][0]); lo, hi = (m, hi) if g < WANT[name] else (lo, m)
        sol[k] = dict(x=round(q["x"], 4), y=round(q["y"], 4)); print(name, round(m, 3), "mm shift, gap", round(g, 3))
    json.dump(sol, open("solved6.json", "w")); sys.exit()
V0 = json.load(open("props6.json"))["volume_mm3"]; FP = O.footprints()
NAMES = dict(width="box width", laptop="to laptop", books="to books", lamp="to lamp base", bottle="to bottle", notebook="to notebook", pen="to pen", phone="to phone", volume="box volume")
def measures(xc, yc, s):
    w, d, h = B["w"] * s, B["d"] * s, B["h"] * s; A = outline(xc, yc, s); zt = h - B["bev"] * s
    o = {"width": (w, (*O.rot((-w / 2, -d / 2), B["rot"], (xc, yc)), zt), (*O.rot((w / 2, -d / 2), B["rot"], (xc, yc)), zt))}
    for k, (parts, z) in FP.items(): g, p, q = min((gap(A, P) for P in parts), key=lambda t: t[0]); z = zt if z is None else z; o[k] = (g, (*p, z), (*q, z))
    o["volume"] = (V0 * s ** 3, (xc, yc, h), (xc, yc, h)); return o
TRUTH = {k: v[0] for k, v in measures(*C).items()}
ease = lambda t: t * t * (3 - 2 * t)
A_, B_ = (C[0] + 78, C[1] + 24, 1), (C[0], C[1], 1.4)
SEG = [(45, "hold", C, C), (75, "A", C, A_), (30, "A", A_, A_), (30, "A", A_, C), (75, "B", C, B_), (30, "B", B_, B_), (30, "B", B_, C), (120, "C", 0, 0), (15, "hold", C, C)]
bx, by = O.BOTTLE["x"], O.BOTTLE["y"]
def phase_c(u):                                                  # move and resize while the bottle gap stays exact
    s = 1 + .33 * math.sin(2 * math.pi * u); a = math.atan2(C[1] - by, C[0] - bx) + math.radians(11) * math.sin(math.pi * u); lo, hi = 60, 600; bot = FP["bottle"][0][0]
    for _ in range(60): m = (lo + hi) / 2; lo, hi = (m, hi) if gap(outline(bx + m * math.cos(a), by + m * math.sin(a), s), bot)[0] < TRUTH["bottle"] else (lo, m)
    return (bx + m * math.cos(a), by + m * math.sin(a), s)
SP = {"A": ("laptop", "fitted"), "B": ("width", "fitted"), "C": ("bottle", "held")}      # the one query each move is made for
out = []
for n, ph, a, b in SEG:
    for i in range(n):
        st = phase_c(i / (n - 1)) if ph == "C" else tuple(a[j] + (b[j] - a[j]) * ease(i / (n - 1)) for j in range(3)); ch = [dict(id=k, name=NAMES[k], value=v, truth=TRUTH[k], dev=v / TRUTH[k] - 1, status=SP[ph][1] if ph in SP and SP[ph][0] == k else "ok" if abs(v / TRUTH[k] - 1) <= TOL + 1e-9 else "bad", p0=p, p1=q) for k, (v, p, q) in measures(*st).items()]
        out.append(dict(phase=ph, box=dict(xc=st[0], yc=st[1], s=st[2]), ok=sum(abs(c["dev"]) <= TOL + 1e-9 for c in ch), checks=ch))
json.dump(dict(frames=out), open("plan6.json", "w"))
assert all(abs(c["value"] - c["truth"]) < 1e-3 for f in out if f["phase"] == "C" for c in f["checks"] if c["id"] == "bottle")
print({k: round(v / (1e6 if k == "volume" else 1), 3) for k, v in TRUTH.items()}); g = min((c["value"], c["id"], i) for i, f in enumerate(out) for c in f["checks"] if c["id"] not in ("width", "volume")); print("smallest gap", g)
q, r = None, []
for i, f in enumerate(out):
    if f["ok"] != q: r.append((i, f["ok"])); q = f["ok"]
print("satisfied:", r)
