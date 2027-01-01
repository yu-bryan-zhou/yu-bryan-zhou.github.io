"""Ground Truth, difficulty, failure and protocol blocks for the lab page.

Pictures come from the Dec 14 deck (slides 18-25 and 31-34, copied to src/deck/) and from on-site evidence photos
(src/evidence/).
"""
import re
from html import escape as esc
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

SRC = Path(__file__).resolve().parent.parent / "src"


# ------------------------------------------------------------------ assets
def _save(im, dst, max_w):
    im = im.convert("RGB")
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    im.save(dst, quality=86, optimize=True)          # re-encoded: no EXIF or other metadata is carried over


def _deck(n, img, max_w):
    dst = img / f"deck-{n}.jpg"
    _save(Image.open(SRC / "deck" / f"image{n}.jpg"), dst, max_w)
    return dst.name


def _evidence(name, img, blur=None):
    im = ImageOps.exif_transpose(Image.open(SRC / "evidence" / f"{name}.jpg")).convert("RGB")
    if blur:                                           # an asset sticker that names the building
        box = im.crop(blur).filter(ImageFilter.GaussianBlur(40))
        im.paste(box, blur[:2])
    w, h = im.size                                     # 3:4 crop, centred
    th = round(w * 4 / 3)
    if th < h:
        top = (h - th) // 2
        im = im.crop((0, top, w, top + th))
    dst = img / f"ev-{name.lower()}.jpg"
    _save(im, dst, 600)
    return dst.name


# ------------------------------------------------------------------ the eight tools (slide 26 photos)
TOOLS = [
    (69, "Tape measure", "lengths, heights, gaps"),
    (68, "Soft tape", "circumferences, cables"),
    (70, "Digital caliper", "thin walls, small gaps"),
    (71, "Laser measure", "room-scale distances"),
    (72, "Kitchen scale", "mass"),
    (73, "Measuring jug", "liquid volume, capacity"),
    (74, "Measuring cups", "small volumes"),
    (75, "Probe thermometer", "temperature"),
]


def _cutout(n, img, max_w=400, follow=False):
    """The slide's product photo with its plain backdrop made transparent (flood fill from the border, soft edge),
    so the tool sits on the page background in light and dark mode."""
    import numpy as np
    from collections import deque
    im = Image.open(SRC / "deck" / f"image{n}.jpg").convert("RGB")
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    h, w, _ = a.shape
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    bg = np.median(border, axis=0)
    dist = np.sqrt(((a - bg) ** 2).sum(-1))
    t0, t1 = 14.0, 40.0                                # fully backdrop below t0, fully object above t1
    # the jug and cups backdrops shade into grey (and show through the glass): there, also follow light,
    # unsaturated pixels that change only a little step by step
    pale = (a.min(-1) > 150) & (a.max(-1) - a.min(-1) < 22)
    seen = np.zeros((h, w), bool)
    q = deque([(y, x, None) for y in range(h) for x in (0, w - 1)] + [(y, x, None) for x in range(w) for y in (0, h - 1)])
    while q:
        y, x, prev = q.popleft()
        if y < 0 or x < 0 or y >= h or x >= w or seen[y, x]:
            continue
        step = 0 if prev is None else float(np.abs(a[y, x] - a[prev]).max())
        if not (dist[y, x] <= t1 or (follow and pale[y, x] and step < 7)):
            continue
        seen[y, x] = True
        q.extend(((y + 1, x, (y, x)), (y - 1, x, (y, x)), (y, x + 1, (y, x)), (y, x - 1, (y, x))))
    soft = np.clip((dist - t0) / (t1 - t0), 0, 1)
    alpha = np.where(seen, np.where(dist <= t1, soft, 0.0), 1.0)
    out = Image.fromarray(np.dstack([a, alpha * 255]).astype(np.uint8), "RGBA")
    dst = img / f"tool-{n}.png"
    out.save(dst, optimize=True)
    return dst.name


def _photo(n, img, max_w=400):
    """The slide's product photo as it is (its own light backdrop), the same in light and dark mode (Bryan, 2026-12-17)."""
    im = Image.open(SRC / "deck" / f"image{n}.jpg").convert("RGB")
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    dst = img / f"tool-{n}.jpg"
    im.save(dst, quality=86, optimize=True, progressive=True)
    return dst.name


def tools_html(img):
    # Photos only under one plain subtitle (Bryan, 2026-12-18); each tool's name stays as alt text
    tiles = [f'<figure><img src="img/{_photo(n, img)}" alt="{esc(name)}" loading="lazy"></figure>' for n, name, _ in TOOLS]
    return f'<details class="sub"><summary>Measurement Tools</summary>\n<div class="tools">{"".join(tiles)}</div>\n</details>'


# ------------------------------------------------------------------ what is measured (slides 18-23)
KINDS = [
    ("Mass, volume and count", [
        (38, "Mass", "one object on a kitchen scale"),
        (39, "Combined mass", "all the drumsticks together"),
        (40, "Liquid volume", "broth in two measuring jugs"),
        (41, "Capacity", "the pot filled to the brim"),
        (42, "Count", "eggs in the carton"),
        (43, "Count and mass", "shrimp: how many, and their weight"),
    ]),
    ("Sizes and distances", [
        (44, "Box size", "largest extent along each axis"),
        (46, "Diameter and thickness", "glass lid: rim and glass"),
        (47, "Rim diameter", "bowl on a high shelf"),
        (48, "Gap between objects", "closest points of the two meshes"),
        (50, "Height above a surface", "cup handle above the counter"),
        (49, "Clearance", "closet rail below the shelf"),
    ]),
    ("Robot states and temperature", [
        (51, "Robot pose", "humanoid seated by a walker"),
        (52, "Rebuilt pose", "GPT-6.2 Astra, same frame"),
        (53, "Joint angles", "every joint of the arm is a measurement"),
        (54, "Temperature", "probe in the soup"),
    ]),
]
TWOD = [
    (55, "Pixel distance", "the same frame: real, then GPT-6.2 Astra in Blender and OpenUSD. Red box to blue jerrycan: 108 px real, 41 px Blender, 84 px OpenUSD."),
    (56, "Colour", "median hue and chroma inside each mask, real then the two rebuilds."),
]


# Every labelled question of the round-3 scenes, drawn from its input video (3d/gt-illustrations/draw.py: SAM 3 finds the
# objects; yellow marks them, the label is the measured value). Images in bench/img/gtx/, index in src/gtx/index.json.
GTX_GROUPS = [("Mass and volume", {"mass", "volume"}), ("Counts", {"count"}),
              ("Sizes", {"extent", "height", "width", "length", "diameter", "perimeter", "area"}),
              ("Distances and gaps", {"distance", "gap"}), ("Heights above a surface", {"height_above"})]
GTX_NAMES = {"xiaoliang-s02": "Dorm room", "xiaoliang-s03": "Parking garage", "xiaoliang-s04": "Cubicle office",
             "xiaoliang-s06": "Gym studio", "xiaoliang-s07": "Barbecue area", "xiaoliang-s08": "Living room",
             "yiminwang-s04": "Bathroom", "yuanyuan-s05": "Sidewalk café", "yuanguo-s06": "Studio apartment",
             "yuanguo-s09": "Apartment kitchen", "yuanguo-s10": "Garden walkway", "yuanguo-s11": "Night courtyard"}
GTX_SHORT = {"xiaoliang": "xl", "yuanguo": "yg", "yuanyuan": "yy", "yiminwang": "ym"}


def type_name(v):
    """Caption of a picture: the type of measurement only (Bryan, 2026-12-31: "Volume Capacity", "Exact Count", "3D Distance", "Diameter").
    The object's own name stays in `label`, which is the picture's alt text."""
    k, w = v["kind"], v["label"].split()
    if k == "extent":   # its label ends in the measured size
        return {"Circumference": "Circumference", "Diameter": "Diameter", "Thickness": "Thickness", "Width": "Width"}.get(w[-1], "Length")
    if k == "volume":
        return "Volume Capacity" if w[-1] == "Capacity" else "Volume"
    if k == "height_above" and w[-1] == "Difference":
        return "Height Difference"
    return {"count": "Exact Count", "mass": "Mass", "gap": "2D Distance" if v.get("unit") else "3D Distance", "distance": "3D Distance",
            "height_above": "Height", "height": "Height", "width": "Width", "length": "Length", "diameter": "Diameter", "perimeter": "Perimeter",
            "area": "2D Area", "edge": "2D Distance to Edge", "corner": "2D Distance to Corner", "colour": "Color in Frame", "patch": "Patch Color"}[k]


def gtx_html(index, site, keep=None, order=None, cls="xgrid"):
    """One grid, no headings. Neighbours differ: a greedy order that keeps repeats of a scene, and of a kind
    (GTX_GROUPS), far apart; portrait frames are then spread evenly among the landscape ones."""
    from PIL import Image as _I
    def short(q):
        a, s, n = q.split("-"); return f"{GTX_SHORT.get(a, a)}{s[1:]}-{n}"
    group = {kd: g for g, (_, kinds) in enumerate(GTX_GROUPS) for kd in kinds}
    def spaced(ks):
        ks = sorted(ks, key=lambda k: (group[index[k]["kind"]], index[k]["scene"], int(k.rsplit("q", 1)[1])))
        out, last_s, last_g = [], {}, {}
        while ks:
            p = len(out)
            k = max(ks, key=lambda k: (min(p - last_s.get(index[k]["scene"], -99), 8) + min(p - last_g.get(group[index[k]["kind"]], -99), 4), -ks.index(k)))
            ks.remove(k); out.append(k); last_s[index[k]["scene"]] = p; last_g[group[index[k]["kind"]]] = p
        return out
    keys = [k for k in index if keep is None or k in keep]
    tall = {k for k in keys if (lambda w, h: h > w)(*_I.open(site / "img" / "gtx" / index[k]["img"]).size)}
    items = spaced([k for k in keys if k not in tall]) + spaced([k for k in keys if k in tall])
    if order:   # featured grid: keep the hand-picked order, so the rows come out as planned
        items = [k for k in order if k in keys]
    port, land, built = [], [], []
    for k in items:
        v = index[k]; w, h = _I.open(site / "img" / "gtx" / v["img"]).size
        fig = (f'<figure style="--a:{w / h:.4f}"><img src="img/gtx/{esc(v["img"])}" alt="{esc(v["label"])}: {esc(v["value"])}. {esc(v["definition"])}" '
               f'title="{esc(v["definition"])}" loading="lazy"><figcaption>{esc(type_name(v))}'
               f'</figcaption></figure>')
        (port if h > w else land).append(fig); built.append(fig)
    keyed = [((n + .5) / len(land), f) for n, f in enumerate(land)] + [((n + .5) / len(port), f) for n, f in enumerate(port)]
    figs = built if order else [f for _, f in sorted(keyed, key=lambda x: x[0])]
    return len(items), f'<div class="{cls}">{"".join(figs)}</div>'


def kinds_html(img):
    out = []
    for title, tiles in KINDS:
        figs = "".join(f'<figure><img src="img/{_deck(n, img, 540)}" alt="{esc(k)}: {esc(d)}" loading="lazy">'
                       f'<figcaption><b>{esc(k)}</b>{esc(d)}</figcaption></figure>' for n, k, d in tiles)
        out.append(f'<h4>{esc(title)}</h4><div class="kgrid">{figs}</div>')
    return "".join(out)


def twod_html(img):
    out = []
    figs = "".join(f'<figure><img src="img/{_deck(n, img, 1400)}" alt="{esc(k)}" loading="lazy">'
                   f'<figcaption><b>{esc(k)}</b>{esc(d)}</figcaption></figure>' for n, k, d in TWOD)
    out.append(f'<h4>2D: the same frame, real and rebuilt</h4><div class="wgrid">{figs}</div>')
    return "".join(out)


# ------------------------------------------------------------------ on-site evidence photos
def evidence_html(img, tape_tiles):
    own = [
        ("IMG_2809", None, "Kitchen scale", "beaker and water, 946 g"),
        ("IMG_2808", None, "Measuring beaker", "water volume"),
        ("IMG_1151", (820, 3340, 1440, 3790), "Lab balance", "aluminium block, 674.57 g"),
        ("IMG_1149", None, "Graduated bottle", "liquid volume"),
    ]
    tiles = [f'<figure><img src="img/{_evidence(n, img, b)}" alt="{esc(k)}: {esc(d)}" loading="lazy">'
             f'<figcaption><b>{esc(k)}</b> {esc(d)}</figcaption></figure>' for n, b, k, d in own]
    return f'<div class="egrid">{"".join(tiles + tape_tiles)}</div>'


# ------------------------------------------------------------------ what makes scenes hard (slides 24-25)
HARD = [
    ("Hard to see", [(58, "Night, a clear cup"), (59, "Glass beaker, 2.5 mm wall"), (60, "59 clothes, 10 hangers, overlapping"),
                     (61, "A pile of laundry"), (62, "11 things in the sink, 4 of them chopsticks"), (63, "Six small jars by the stove")]),
    ("Nobody can look these up", [(64, "90 g of powder, 100 g of butter, 20 mL in a cup"), (65, "11 onion wedges, 9 celery, 12 carrot pieces"),
                                  (66, "An egg cooker stacked on an air fryer"), (67, "A counter in the middle of cooking")]),
]


def hard_html(img):
    out = []
    for title, tiles in HARD:
        figs = "".join(f'<figure><img src="img/{_deck(n, img, 540)}" alt="{esc(c)}" loading="lazy"><figcaption>{esc(c)}</figcaption></figure>'
                       for n, c in tiles)
        out.append(f'<h4>{esc(title)}</h4><div class="kgrid">{figs}</div>')
    return "".join(out)


# ------------------------------------------------------------------ where agents fail (slides 31-34)
FAILS = [
    (77, "Empty skin filled", "A scooped-out avocado skin comes back as a full half."),
    (78, "Label too big", "The pressure cooker's warning label comes back about twice its real size."),
    (80, "Two bowls become one", "Two bowls nested in the sink become a single bowl."),
    (79, "Wires hang down", "Two thin wires rise from the glass cell's cap; both rebuilds let them hang."),
    (81, "Box moved and enlarged", "The small box is made bigger and pushed toward the jerrycan."),
    (82, "Handle missing", "The air fryer basket loses its handle: one basket touches the plate, the other stands far off."),
    (83, "Bottle turned", "The soap's label faces the camera; both rebuilds turn the bottle and get the pump wrong."),
    (84, "Tools shrunk", "Two orange-handled tools, heads under a bag, become smaller pliers in the open."),
]


def fails_old_html(img):
    """The eight slide examples (GPT-6.2 Astra), now at the end of the page."""
    figs = "".join(f'<figure><img src="img/{_deck(n, img, 1400)}" alt="{esc(t)}" loading="lazy">'
                   f'<figcaption><b>{esc(t)}</b>{esc(d)}</figcaption></figure>' for n, t, d in FAILS)
    return (f'<p class="cap0">From the slides: real frame, then GPT-6.2 Astra in Blender, then in OpenUSD.</p>'
            f'<div class="wgrid">{figs}</div>')


# ------------------------------------------------------------------ where agents fail, from the top-strip videos (3d/gt-illustrations/fails; Bryan, 2026-12-18)
def fails_html(data, keys, cls="xgrid fgrid"):
    """Real frame and one agent's rebuild at the same moment, from the same camera; caption = what is wrong."""
    ex = data["examples"]
    figs = "".join(f'<figure style="--a:{ex[k]["w"] / ex[k]["h"]:.4f}"><img src="img/fails/{esc(ex[k]["img"])}" '
                   f'alt="{esc(ex[k]["agent"])}: {esc(ex[k]["title"])}" loading="lazy">'
                   f'<figcaption><b>{esc(ex[k]["title"])}</b>{esc(ex[k]["desc"])}</figcaption></figure>' for k in keys)
    return f'<div class="{cls}">{figs}</div>'


# ------------------------------------------------------------------ protocol: key numbers (Eval Harness Guide, section 0)
IMAGE = "ghcr.io/perception-last-exam/r2s-base:0.3.2"
DIGEST = "sha256:8bec6354da95b2adc73cb304aa351bbc9242378e23cb9668e255f8398d1fe668"


def protocol_html(input_line):
    rows = [
        ("Format", '<a href="https://harborframework.com">Harbor</a> 0.27.0 task, the format of Terminal-Bench 4.1. Run it with any agent.'),
        ("Input", esc(input_line)),
        ("Prompt", "Identical for every scene. Queries are hidden until the run ends."),
        ("Output", "Blender or OpenUSD scene, <code>manifest.json</code> (every object, with mass), camera for every frame, <code>render.mp4</code>."),
        ("Time", "2 hours per run."),
        ("Hardware", "1 NVIDIA H100 80 GB, 16 CPUs, 64 GB RAM, 100 GB disk."),
        ("Image", f'Public, pinned by digest: <code>{IMAGE}@{DIGEST[:19]}…</code><br>Ubuntu 24.04, Blender 4.5.3, MuJoCo 3.17.0, PyTorch 2.7.1 (CUDA 12.6).'),
        ("Network", "Allow-list only: PyPI, GitHub, download.blender.org, and the model's own API."),
        ("Format check", "Harbor verifier: no GPU, no network, 40 min."),
        ("Scoring", "Central. Labs return <code>output/</code>; ground truth never leaves us. One judge agent per query reads the value from the submitted geometry: GPT-6.2 Sol, high effort, pinned container."),
        ("Correct", "Within the measurement's tolerance: 10% by default (with a minimum floor on small gaps; 5% for some)."),
    ]
    trs = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows)
    return f'<table class="kv"><tbody>{trs}</tbody></table>'


# ------------------------------------------------------------------ evidence photos (Bryan, 2026-12-18: a few here, all at the end)
def evx_html(items, keys, cls="xgrid"):
    """Plain photos, no marks, no captions (Bryan, 2026-12-18); the reading stays in the alt text."""
    figs = []
    for k in keys:
        v = items[k]
        figs.append(f'<figure style="--a:{v["w"] / v["h"]:.4f}"><img src="img/evx/{esc(v["img"])}" alt="{esc(v["caption"] or "Evidence photo")}" '
                    f'loading="lazy"></figure>')
    return f'<div class="{cls}">{"".join(figs)}</div>'


# ------------------------------------------------------------------ the chosen measurements (Bryan, 2027-01-01): clips for 3D, pictures for 2D, photos for evidence; made by 3d/bench-site/pick (clips.py, draw2.py, tosite.py)
def meas_html(items, kind):
    figs = []
    for f, cap, alt in items:
        m = (f'<video src="media/meas/{f}.mp4" poster="media/meas/{f}.jpg" muted loop playsinline preload="none" aria-label="{esc(alt)}"></video>' if kind == "d3"
             else f'<img src="img/meas/{f}" alt="{esc(alt)}" loading="lazy">')
        figs.append(f'<figure>{m}' + (f'<figcaption>{esc(cap)}</figcaption>' if cap else '') + '</figure>')
    return f'<div class="xgrid meas {kind}">{"".join(figs)}</div>'


# ------------------------------------------------------------------ 2D metrics (3d/gt-illustrations/draw2d.py; Bryan, 2026-12-18)
def g2d_html(index, site, keys, cls="xgrid"):
    """One frame of the input video, measured in pixels or colour; yellow marks. Caption = what is measured."""
    figs = []
    for k in keys:
        v = index[k]; w, h = Image.open(site / "img" / "g2d" / v["img"]).size
        figs.append(f'<figure style="--a:{w / h:.4f}"><img src="img/g2d/{esc(v["img"])}" alt="{esc(v["label"])}" loading="lazy">'
                    f'<figcaption>{esc(type_name(v))}</figcaption></figure>')
    return f'<div class="{cls}">{"".join(figs)}</div>'
