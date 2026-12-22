"""v2 coupled-geometry clip: layout, box motion, exact measurements incl. volume + mass (mm, mm3, kg).
Needs props.json (exact box volume from the Blender mesh). Writes plan2.json."""
import json, math

FPS = 30
BOX = dict(w=200.0, d=140.0, h=100.0, seam=74.0, wall=10.0)        # walnut box, lid closed
LAPTOP = dict(x0=-464.0, x1=-160.0, y0=-96.0, y1=116.0, h=15.0)    # base; lid hinged at y1
BOTTLE = dict(cx=193.0, cy=-10.0, r=38.0, body_h=205.0)
BOOKS_FRONT, BOOKS_X0 = 140.0, -190.0                                # all spines flush at y = 140
NOTEBOOK = dict(x0=-135.0, x1=95.0, y0=-283.0, y1=-120.0, h=12.0)
TOL = 0.10
props = json.load(open("props.json"))
V0, M0 = props["volume_mm3"], props["mass_kg"]
books = json.load(open("books.json")); BOOKS_X1 = BOOKS_X0 + sum(b["t"] for b in books); BOOK_HMIN = min(b["h"] for b in books)


def ease(t):
    t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)


def measures(xc, yc, s):
    w, d, h = BOX["w"] * s, BOX["d"] * s, BOX["h"] * s
    x0, x1, y0, y1 = xc - w / 2, xc + w / 2, yc - d / 2, yc + d / 2
    o = {}
    o["width"] = (w, (x0, y0, h), (x1, y0, h))
    z = min(h, LAPTOP["h"]); y = (max(y0, LAPTOP["y0"]) + min(y1, LAPTOP["y1"])) / 2
    o["laptop"] = (x0 - LAPTOP["x1"], (LAPTOP["x1"], y, z), (x0, y, z))
    assert y0 < BOTTLE["cy"] < y1 and h < BOTTLE["body_h"]
    xs = BOTTLE["cx"] - BOTTLE["r"]
    o["bottle"] = (xs - x1, (x1, BOTTLE["cy"], h), (xs, BOTTLE["cy"], h))
    assert BOOKS_X0 < x0 and x1 < BOOKS_X1 and h < BOOK_HMIN
    x = (x0 + x1) / 2
    o["books"] = (BOOKS_FRONT - y1, (x, y1, h), (x, BOOKS_FRONT, h))
    z = min(h, NOTEBOOK["h"]); x = (max(x0, NOTEBOOK["x0"]) + min(x1, NOTEBOOK["x1"])) / 2
    o["notebook"] = (y0 - NOTEBOOK["y1"], (x, NOTEBOOK["y1"], z), (x, y0, z))
    top = (xc, y0, BOX["seam"] * s)                     # callout anchor: brass plate on the front face
    o["volume"] = (V0 * s ** 3, top, top)
    o["mass"] = (M0 * s ** 3, top, top)
    return o


NAMES = {"width": "box width", "laptop": "gap \u2192 laptop", "bottle": "gap \u2192 bottle", "books": "gap \u2192 books",
         "notebook": "gap \u2192 notebook", "volume": "box volume", "mass": "box mass"}
TRUTH = {k: v[0] for k, v in measures(0.0, 0.0, 1.0).items()}
C = (0.0, 0.0, 1.0); A = (70.0, 25.0, 1.0); B = (0.0, 0.0, 1.42)
SEG = [(45, "hold", C, C), (75, "A", C, A), (30, "A", A, A), (30, "A", A, C),
       (75, "B", C, B), (30, "B", B, B), (30, "B", B, C), (120, "C", None, None), (15, "hold", C, C)]


def phase_c(u):
    s = 1 + 0.33 * math.sin(2 * math.pi * u)
    return ((BOX["w"] / 2) * (1 - s), 28 * math.sin(math.pi * u), s)    # right face fixed -> gap to bottle held


frames = []
for n, ph, a, b in SEG:
    for i in range(n):
        st = phase_c(i / (n - 1)) if ph == "C" else tuple(a[j] + (b[j] - a[j]) * ease(i / max(n - 1, 1)) for j in range(3))
        frames.append((ph, st))
HEAD = {"hold": "Committed scene", "A": "Shift the box to fit one query: gap \u2192 laptop",
        "B": "Resize the box to fit one query: box width", "C": "Move and resize, holding gap \u2192 bottle exact"}
SPECIAL = {"A": ("laptop", "fitted"), "B": ("width", "fitted"), "C": ("bottle", "held")}
out = []
for ph, (xc, yc, s) in frames:
    ms = measures(xc, yc, s); sp = SPECIAL.get(ph); checks = []; nbad = 0
    for k, (v, p0, p1) in ms.items():
        t = TRUTH[k]; dev = (v - t) / t
        st = sp[1] if sp and sp[0] == k else ("collision" if v < 0 else ("ok" if abs(dev) <= TOL + 1e-9 else "bad"))
        nbad += st in ("bad", "collision")
        checks.append(dict(id=k, name=NAMES[k], value=v, truth=t, dev=dev, status=st, p0=p0, p1=p1))
    out.append(dict(phase=ph, box=dict(xc=xc, yc=yc, s=s), head=HEAD[ph], nbad=nbad, nother=len(ms) - (1 if sp else 0), checks=checks))
json.dump(dict(layout=dict(BOX=BOX, LAPTOP=LAPTOP, BOTTLE=BOTTLE, BOOKS_FRONT=BOOKS_FRONT, BOOKS_X0=BOOKS_X0, NOTEBOOK=NOTEBOOK), frames=out),
          open("plan2.json", "w"))
print(len(out), "frames; truth", {k: round(v, 3) for k, v in TRUTH.items()})
for i in (0, 119, 254, 345, 375):
    f = out[i]; print(i, f["phase"], f["nbad"], {c["id"]: (round(c["value"], 2), c["status"]) for c in f["checks"]})
