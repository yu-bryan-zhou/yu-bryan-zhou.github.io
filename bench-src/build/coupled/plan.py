"""Coupled-geometry clip: scene layout, box motion and exact measurements (all in mm).
Writes plan.json. Every measured segment is computed from the same boxes/cylinders Blender renders."""
import json, math

FPS = 30
BOX = dict(w=180.0, d=130.0, h=110.0)               # the one object that is moved / resized (base-centre origin)
LAPTOP = dict(x0=-454.0, x1=-150.0, y0=-96.0, y1=116.0, h=16.0)
BOTTLE = dict(cx=183.0, cy=-10.0, r=38.0, h=230.0)
FILEBOX = dict(x0=-130.0, x1=130.0, y0=135.0, y1=235.0, h=200.0)
NOTEBOOK = dict(x0=-125.0, x1=85.0, y0=-263.0, y1=-115.0, h=12.0)
TOL = 0.10                                           # a check passes within 10 % of the committed value


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def box_extent(xc, yc, s):
    w, d, h = BOX["w"] * s, BOX["d"] * s, BOX["h"] * s
    return dict(x0=xc - w / 2, x1=xc + w / 2, y0=yc - d / 2, y1=yc + d / 2, h=h)


def measures(xc, yc, s):
    b = box_extent(xc, yc, s)
    out = {}
    # width: along the box's top front edge
    out["width"] = (b["x1"] - b["x0"], (b["x0"], b["y0"], b["h"]), (b["x1"], b["y0"], b["h"]))
    # laptop (left, lower): at laptop-top height, mid of the y overlap
    z = min(b["h"], LAPTOP["h"]); y = (max(b["y0"], LAPTOP["y0"]) + min(b["y1"], LAPTOP["y1"])) / 2
    out["laptop"] = (b["x0"] - LAPTOP["x1"], (LAPTOP["x1"], y, z), (b["x0"], y, z))
    # bottle (right, taller): at box-top height, through the bottle axis (its y lies inside the box face)
    assert b["y0"] < BOTTLE["cy"] < b["y1"]
    z = min(b["h"], BOTTLE["h"]); xs = BOTTLE["cx"] - BOTTLE["r"]
    out["bottle"] = (xs - b["x1"], (b["x1"], BOTTLE["cy"], z), (xs, BOTTLE["cy"], z))
    # file box (back, taller)
    z = min(b["h"], FILEBOX["h"]); x = (max(b["x0"], FILEBOX["x0"]) + min(b["x1"], FILEBOX["x1"])) / 2
    out["filebox"] = (FILEBOX["y0"] - b["y1"], (x, b["y1"], z), (x, FILEBOX["y0"], z))
    # notebook (front, lower)
    z = min(b["h"], NOTEBOOK["h"]); x = (max(b["x0"], NOTEBOOK["x0"]) + min(b["x1"], NOTEBOOK["x1"])) / 2
    out["notebook"] = (b["y0"] - NOTEBOOK["y1"], (x, NOTEBOOK["y1"], z), (x, b["y0"], z))
    return out


NAMES = {"width": "box width", "laptop": "gap \u2192 laptop", "bottle": "gap \u2192 bottle",
         "filebox": "gap \u2192 file box", "notebook": "gap \u2192 notebook"}
TRUTH = {k: v[0] for k, v in measures(0.0, 0.0, 1.0).items()}

# timeline: (frames, phase, start state, end state); state = (xc, yc, s)
C = (0.0, 0.0, 1.0)
A = (70.0, 25.0, 1.0)          # shift to fit "gap -> laptop"
B = (0.0, 0.0, 1.45)           # resize to fit "box width"
SEG = [(45, "hold", C, C),
       (75, "A", C, A), (30, "A", A, A), (30, "A", A, C),
       (75, "B", C, B), (30, "B", B, B), (30, "B", B, C),
       (120, "C", None, None),
       (15, "hold", C, C)]


def phase_c(u):
    s = 1 + 0.35 * math.sin(2 * math.pi * u)
    xc = (BOX["w"] / 2) - (BOX["w"] / 2) * s           # keeps the box's right face (gap -> bottle) fixed
    yc = 30 * math.sin(math.pi * u)
    return (xc, yc, s)


frames = []
for n, ph, a, b in SEG:
    for i in range(n):
        if ph == "C":
            st = phase_c(i / (n - 1))
        else:
            t = ease(i / max(n - 1, 1))
            st = tuple(a[j] + (b[j] - a[j]) * t for j in range(3))
        frames.append((ph, st))

HEAD = {"hold": "Committed scene", "A": "Shift the box to fit one query: gap \u2192 laptop",
        "B": "Resize the box to fit one query: box width", "C": "Move and resize, holding gap \u2192 bottle exact"}
SPECIAL = {"A": ("laptop", "fitted"), "B": ("width", "fitted"), "C": ("bottle", "held")}

out = []
for ph, (xc, yc, s) in frames:
    ms = measures(xc, yc, s)
    sp = SPECIAL.get(ph)
    checks, nbad = [], 0
    for k, (v, p0, p1) in ms.items():
        t = TRUTH[k]; dev = (v - t) / t
        if sp and sp[0] == k:
            st = sp[1]
        elif v < 0:
            st = "collision"
        elif abs(dev) <= TOL + 1e-9:
            st = "ok"
        else:
            st = "bad"
        if st in ("bad", "collision") and not (sp and sp[0] == k):
            nbad += 1
        checks.append(dict(id=k, name=NAMES[k], value=v, truth=t, dev=dev, status=st, p0=p0, p1=p1))
    n_other = 5 if not sp else 4
    out.append(dict(phase=ph, box=dict(xc=xc, yc=yc, s=s), head=HEAD[ph], nbad=nbad, nother=n_other, checks=checks))

layout = dict(BOX=BOX, LAPTOP=LAPTOP, BOTTLE=BOTTLE, FILEBOX=FILEBOX, NOTEBOOK=NOTEBOOK, TOL=TOL, FPS=FPS)
json.dump(dict(layout=layout, frames=out), open("plan.json", "w"), indent=0)
print(len(out), "frames;", "truth", {k: round(v, 1) for k, v in TRUTH.items()})
for i in (0, 119, 254, 330, 375):
    f = out[i]; print(i, f["phase"], {c["id"]: (round(c["value"], 1), c["status"]) for c in f["checks"]})
