"""Footprints of the measured objects (mm). The 3-D models are built from these same numbers, and plan6.py measures between them.
A footprint is a list of (convex polygon, radius) pairs: the polygon grown by the radius."""
import math, json, os
import layout6 as L
BOX = dict(w=200.0, d=140.0, h=100.0, seam=74.0, bev=2.2, rot=9.0, x=208.0, y=92.0)
LAPTOP = dict(w=304.0, d=212.0, r=12.0, x=-146.0, y=20.0, rot=11.0, z=9.0)
PHONE = dict(w=74.0, d=152.0, h=7.8, r=11.0, x=67.0, y=-150.0, rot=-9.0, z=4.0)
NOTEBOOK = dict(w=210.0, d=163.0, h=12.0, r=(6.0, 2.0, 2.0, 6.0), x=268.0, y=-172.0, rot=-7.0, z=11.0)      # radii ++ -+ -- +-
PEN = dict(x=290.0, y=-170.0, rot=38.0, z=12.0 + 5.15)
BOTTLE = dict(x=62.0, y=262.0, r=38.0); LAMP = dict(x=452.0, y=250.0, r=62.0, z=9.0); BOOKS = dict(x=126.0, y=278.0, rot=-2.0)
PEN_PROFILE = [(-67.0, .35), (-66.5, .62), (-64.6, 1.0), (-64.4, 1.35), (-58, 2.55), (-51.2, 3.85), (-50.8, 4.15), (-49.8, 4.35), (-30, 4.72), (-6, 4.95), (1.6, 5.0), (1.9, 5.15), (4.6, 5.15), (4.9, 5.0), (30, 4.9), (52, 4.62), (60.4, 4.4), (60.8, 4.0), (61.2, 4.0),
               (61.6, 4.3), (65.2, 4.15), (66.4, 3.6), (67.0, 2.4)]                                         # (position along the axis, radius)
if os.path.exists(p := os.path.join(os.path.dirname(os.path.abspath(__file__)), "solved6.json")):
    for k, v in json.load(open(p)).items(): globals()[k].update(v)
def rot(p, a, o=(0, 0)): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return (o[0] + p[0] * c - p[1] * s, o[1] + p[0] * s + p[1] * c)
def place(P, q): return [rot(p, q["rot"], (q["x"], q["y"])) for p in P]
def arc(cx, cy, r, a0, n=24): return [(cx + r * math.cos(math.radians(a0 + 90 * k / n)), cy + r * math.sin(math.radians(a0 + 90 * k / n))) for k in range(n + 1)]
def rrect(q):
    if not isinstance(q["r"], tuple): u, v = q["w"] / 2 - q["r"], q["d"] / 2 - q["r"]; return place([(-u, -v), (u, -v), (u, v), (-u, v)], q), q["r"]
    P = [];
    for (sx, sy, a0), r in zip(((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)), q["r"]): P += arc(sx * (q["w"] / 2 - r), sy * (q["d"] / 2 - r), r, a0)
    return place(P, q), 0.0
def book_case(b, n=16):
    """plan section of a case-bound book: x across the thickness from 0 to t, y = 0 at the crown of the rounded spine."""
    t, d = b["t"], b["d"]; s = .13 * t; P = [(t / 2 + (t / 2) * math.sin(a), s * (1 - math.cos(a)) / (1 - math.cos(math.pi / 2.35)) * 1.0) for a in [math.pi / 2.35 * (2 * k / n - 1) for k in range(n + 1)]]
    k = (t / 2) / (P[-1][0] - t / 2); P = [(t / 2 + (x - t / 2) * k, y) for x, y in P]; return P + [(t, d), (0, d)]
def book_places():
    """(book, x offset, yaw) in the frame of the row; books stand 0.4 mm apart."""
    x = 0.0
    for b in L.BOOKS: yield b, x; x += b["t"] + .4
def book_world(b, x): c = b["t"] / 2; return [rot(rot((px - c, py), b["yaw"], (x + c, b["jit"])), BOOKS["rot"], (BOOKS["x"], BOOKS["y"])) for px, py in book_case(b)]
def hull(P):
    P = sorted(set(P))
    def half(Q):
        h = []
        for p in Q:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0: h.pop()
            h.append(p)
        return h
    a, b = half(P), half(P[::-1]); return a[:-1] + b[:-1]
def footprints():
    """name -> (parts, height at which the gap is drawn; None = just under the top edge of the box)."""
    return {"laptop": ([rrect(LAPTOP)], LAPTOP["z"]), "phone": ([rrect(PHONE)], PHONE["z"]), "notebook": ([rrect(NOTEBOOK)], NOTEBOOK["z"]),
            "pen": ([(place(hull([(x, s * r) for x, r in PEN_PROFILE for s in (-1, 1)]), PEN), 0.0)], PEN["z"]), "bottle": ([([(BOTTLE["x"], BOTTLE["y"])], BOTTLE["r"])], None),
            "lamp": ([([(LAMP["x"], LAMP["y"])], LAMP["r"])], LAMP["z"]), "books": ([(hull(book_world(b, x)), 0.0) for b, x in book_places()], None)}
