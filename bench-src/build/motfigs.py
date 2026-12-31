"""Motivation section built in a clean, non-slide editorial layout:
1. Perception bottleneck: concise prose + unified 4-panel visual strip (stave barrel, coding loop, Real2Sim training, test-time safety).
2. Asymmetric verification: editorial two-column row (prose left, verification-asymmetry chart right).
3. Holistic world reconstruction: concise prose + perception-task pills + two looping HD videos (coupled geometry & joint perception skills).
"""
import io
import json
import math
import os
from html import escape
from pathlib import Path

from PIL import Image

import pptx2svg as P

PPTX = Path(os.environ.get("R2S_PPTX", Path(__file__).resolve().parent.parent / "src" / "deck-slides.pptx"))

_deck = None
_img = None


def deck():
    global _deck
    if _deck is None:
        _deck = P.Deck(PPTX)
    return _deck


def pic(el, media, out_name):
    """Crop picture as on the slide (srcRect) and strip metadata."""
    name = media[P.q(el, "p:blipFill/a:blip").get("{%s}embed" % P.R)]
    im = Image.open(io.BytesIO(deck().z.read("ppt/media/" + name)))
    src = P.q(el, "p:blipFill/a:srcRect")
    l, t, r, b = ((int(src.get(k, "0")) / 100000 for k in "ltrb") if src is not None else (0, 0, 0, 0))
    W, H = im.size
    im = im.crop((round(l * W), round(t * H), round(W - r * W), round(H - b * H)))
    ext = P.q(el, "p:spPr/a:xfrm/a:ext")
    ar = int(ext.get("cx")) / int(ext.get("cy"))
    w_out = min(900, im.width)
    im = im.resize((w_out, round(w_out / ar)))
    dst = _img / out_name
    if out_name.endswith(".png"):
        im.save(dst, optimize=True)
    else:
        im.convert("RGB").save(dst, quality=86, optimize=True, progressive=True)
    return "img/" + out_name, ar


# ------------------------------------------------------------------ Beat 1: Perception bottleneck (Barrel + Loop + Robot Training + Test-Time)
def _barrel_svg():
    """Barrel at 1:1 page pixels: the shortest stave (perception) sets the water level and the rest spills over it. Lower and wider since 2026-12-28 (Bryan)."""
    staves, sw, gap, base, top = [.76, .84, 1., .80, .90, .73, .83, .75, .42], 35.3, 3, 245, 241
    n, X = len(staves), lambda k: round(2 + k * (sw + gap), 1)
    H = [round(v * top, 1) for v in staves]; lvl, xe = base - H[-1], X(n - 1) + sw
    clip = "".join(f'<rect x="{X(k)}" y="{base - h:.1f}" width="{sw}" height="{h + 8:.1f}" rx="7"/>' for k, h in enumerate(H))
    p = ['<svg viewBox="0 0 370 252" class="mdraw native-svg" role="img" aria-label="Barrel diagram: coding is the tallest stave; perception is the shortest and caps the achievable capability">'
         f'<defs><clipPath id="bs">{clip}</clipPath><clipPath id="bb"><rect x="0" y="0" width="{xe:.1f}" height="{base}"/></clipPath>'
         '<linearGradient id="bw" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6ea6ee" stop-opacity=".62"/><stop offset="1" stop-color="#3f74bd" stop-opacity=".42"/></linearGradient>'
         '<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".10"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/></linearGradient>'
         '<linearGradient id="bf" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7fb1f2" stop-opacity=".95"/><stop offset="1" stop-color="#7fb1f2" stop-opacity=".15"/></linearGradient></defs>'
         '<g clip-path="url(#bb)">']
    for k, h in enumerate(H):
        fill = "var(--d-tealf)" if k == 2 else "var(--d-redf)" if k == n - 1 else "var(--d-stave)"
        for q in (fill, "url(#bg)"): p.append(f'<rect x="{X(k)}" y="{base - h:.1f}" width="{sw}" height="{h + 8:.1f}" rx="7" fill="{q}"/>')
    xw = X(n - 1) - gap / 2
    p.append(f'<g clip-path="url(#bs)"><rect x="0" y="{lvl:.1f}" width="{xw:.1f}" height="{H[-1]:.1f}" fill="url(#bw)"/></g></g>')
    # water surface, then the spill over the short stave
    p.append(f'<path d="M2,{lvl:.1f} H{xe - 6:.1f} C{xe + 8:.1f},{lvl:.1f} {xe + 13:.1f},{lvl + 11:.1f} {xe + 14:.1f},{lvl + 32:.1f}" fill="none" stroke="#7fb1f2" stroke-width="2.5" stroke-linecap="round"/>'
             f'<path d="M{xe + 12.75:.1f},{lvl + 30:.1f} h2.5 V{base - 29} h-2.5 z" fill="url(#bf)"/>'
             + "".join(f'<circle cx="{xe + x:.1f}" cy="{base - y}" r="{r}" fill="#7fb1f2" fill-opacity="{o}"/>' for x, y, r, o in ((14, 20, 2.5, .8), (10.5, 8, 1.8, .6), (18.5, 10, 2, .6))))
    p.append(f'<rect x="0" y="{base}" width="{xe + 2:.1f}" height="5" rx="2.5" fill="var(--d-ink)"/>')
    rot = lambda k, y, t, z: f'<text transform="translate({X(k) + sw / 2 + z * .35:.1f} {y:.1f}) rotate(-90)" fill="#fff" font-size="{z}" font-weight="700" text-anchor="middle">{t}</text>'
    p.append(rot(2, (base - H[2] + lvl) / 2, "Coding", 16)); p.append(rot(n - 1, base - H[-1] / 2 - .5, "Perception", 15.5))
    p.append(f'<text x="{(2 + xw) / 2:.1f}" y="{lvl + 28:.1f}" fill="#fff" font-size="16.5" font-weight="600" text-anchor="middle">Achievable capability</text></svg>')
    return "".join(p)


def _loop_svg():
    """Flat three-step loop, as on slide 7 (Bryan, 2026-12-23), drawn at 1:1 for the 370 px column."""
    box = lambda x, w, fill, ink, t: (f'<rect x="{x}" y="1" width="{w}" height="33" rx="6" fill="{fill}"/>'
        f'<text x="{x + w / 2}" y="22.4" fill="{ink}" font-size="14" font-weight="700" text-anchor="middle">{t}</text>')
    return ('<svg viewBox="0 0 370 64" class="mdraw native-svg" role="img" aria-label="Visual coding loop: code, render, perceive, then update">'
        '<defs><marker id="pl-gray" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0,1 L10,5 L0,9 z" fill="var(--d-muted)"/></marker></defs>'
        + box(0, 88, "var(--d-tealf)", "#ffffff", "Code") + box(131, 98, "var(--d-stave)", "var(--d-ink)", "Render") + box(272, 98, "var(--d-redf)", "#ffffff", "Perceive")
        + '<g fill="none" stroke="var(--d-muted)" stroke-width="1.5"><path d="M91,17.5 H128" marker-end="url(#pl-gray)"/><path d="M232,17.5 H269" marker-end="url(#pl-gray)"/><path d="M321,35 V46 H44 V36" marker-end="url(#pl-gray)"/></g>'
        '<text x="182.5" y="60.5" fill="var(--d-muted)" font-size="13" font-style="italic" text-anchor="middle">update</text></svg>')


# LPIPS between one frame of the film and the same frame of each saved scene (AlexNet, lower is closer), over the first 6 working hours.
# src/lpips6h.json, per agent: s = [[update, hour, LPIPS]] of the saved whole scenes, p = the same for incomplete scenes before the first whole one (dashed),
# u = hour of every perception update (the agent looks at or measures something, then changes its scene code): one dot each.
# Drawn finished; script.js plays it from hour 0 to 6 (.lpx) and reads the curve from the paths.
LPIPS = Path(__file__).resolve().parent.parent / "src" / "lpips6h.json"
AGENT_COL = {"Opus 5.6": "var(--d-ink)", "GPT-6.3 Astra": "var(--d-blue)", "GPT-6.1 Terra": "var(--d-orange)"}


def _lpips_svg(scene="bbq"):
    runs = json.loads(LPIPS.read_text())[scene]
    W, HH, x0, x1, y0, y1, lo, hi = 370, 182, 28, 367, 18, 147, .1, .8
    fx = lambda h: x0 + h / 6 * (x1 - x0); fy = lambda v: y1 - (v - lo) / (hi - lo) * (y1 - y0)
    p = ['<g fill="var(--d-muted)" font-size="12"><text x="0" y="10" font-weight="500">LPIPS</text>']
    p += [f'<line x1="{x0}" x2="{x1}" y1="{fy(v):.1f}" y2="{fy(v):.1f}" stroke="var(--track)"/><text x="{x0 - 8}" y="{fy(v) + 4.2:.1f}" text-anchor="end">{v}</text>' for v in (.2, .4, .6)]
    p += [f'<text x="{fx(h):.1f}" y="{y1 + 16}" text-anchor="{"middle" if h < 6 else "end"}">{h}{" h" if h == 6 else ""}</text>' for h in range(7)]
    p.append(f'<text x="{(x0 + x1) / 2}" y="{HH - 3}" text-anchor="middle" font-weight="500">Time</text></g>'
             f'<path d="M{x0},{y0} V{y1} H{x1}" fill="none" stroke="var(--axis)" stroke-width="1.2"/>'
             f'<clipPath id="lpc"><rect x="0" y="0" width="{W}" height="{HH}"/></clipPath><line class="now" x1="{x0}" x2="{x0}" y1="{y0}" y2="{y1}" stroke="var(--d-muted)" stroke-opacity=".6" visibility="hidden"/>')
    heads = []
    for r in runs:
        c, S = AGENT_COL[r["name"]], [q[1:] for q in r.get("p", []) + r["s"]]
        first, end = r["s"][0][1], max(r["u"][-1], S[-1][0])
        K = [(S[0][0], S[0][1])]                     # a new scene counts from the hour it was saved; the step into it is slightly rounded
        for (h0, v0), (h1, v1) in zip(S, S[1:]):
            w = min(.1, .9 * (h1 - h0))
            K += [(h1 - w + w * q / 8, v0 + (v1 - v0) * (q / 8) ** 2 * (3 - q / 4)) for q in range(9)] if v1 != v0 else []
        K.append((end, S[-1][1]))
        def at(h):
            for (a, va), (b, vb) in zip(K, K[1:]):
                if h <= b: return va + (vb - va) * (h - a) / (b - a) if b > a else vb
            return K[-1][1]
        line = lambda P, x="": f'<path d="M' + "L".join(f"{fx(h):.1f},{fy(v):.1f}" for h, v in P) + f'" fill="none" stroke="{c}" stroke-width="1.6" stroke-linejoin="round"{x}/>'
        cut = [i for i, q in enumerate(K) if q[0] <= first][-1] if r.get("p") else 0
        p.append('<g class="ag" clip-path="url(#lpc)">' + (line(K[:cut + 1], ' stroke-dasharray="4 3"') if cut else "") + line(K[cut:])
                 + f'<g fill="{c}" stroke="var(--bg)" stroke-width=".6">' + "".join(f'<circle cx="{fx(h):.1f}" cy="{fy(at(h)):.1f}" r="2"/>' for h in r["u"] if h >= K[0][0]) + "</g></g>")
        X, Y = fx(end), fy(K[-1][1])
        heads.append(f'<g class="hd"><circle cx="{X:.1f}" cy="{Y:.1f}" r="4" fill="{c}" stroke="var(--bg)" stroke-width="1.5"/><text x="{x1}" y="{Y - 9:.1f}" text-anchor="end" fill="var(--text)" stroke="var(--bg)" stroke-width="4" stroke-linejoin="round" paint-order="stroke" font-size="12.5" font-weight="600">{r["name"]}</text></g>')
    what = "; ".join(f'{r["name"]} from {(r.get("p") or r["s"])[0][2]:.2f} to {r["s"][-1][2]:.2f} with {r["n"]} perception updates' for r in runs)
    return (f'<svg viewBox="0 0 {W} {HH}" class="mdraw native-svg lpx" data-x="{x0},{x1}" role="img" aria-label="LPIPS over 6 hours of work, one dot per perception update. {what}.">' + "".join(p + heads) + "</svg>")


# Illustrative chart, no measured data (Bryan, 2026-12-29): error of a stronger and a weaker model; curves in src/strength.json, G1 to G8 = one run, H1 to H8 = median and range.
# Source of the curves and all other options: bench-v2/illus. script.js plays it (.lpx).
STRENGTH = Path(__file__).resolve().parent.parent / "src" / "strength.json"
def _strength_svg(pick="G3"):
    d = json.loads(STRENGTH.read_text())[pick]
    W, HH, x0, x1, y0, y1 = 370, 182, 30, 364, 18, 158
    n = len(d["s"]["l"]) - 1; fx = lambda i: x0 + (.02 + .98 * i / n) * (x1 - x0); fy = lambda v: y1 - v * (y1 - y0)
    p = ['<g fill="var(--d-muted)" font-size="12"><text x="0" y="10" font-weight="500">Error (%)</text>']
    p += [f'<line x1="{x0}" x2="{x1}" y1="{fy(v / 100):.1f}" y2="{fy(v / 100):.1f}" stroke="var(--track)"/><text x="{x0 - 6}" y="{fy(v / 100) + 4.2:.1f}" text-anchor="end">{v}</text>' for v in (0, 25, 50, 75, 100)]
    p.append(f'<text x="{x1}" y="10" text-anchor="end">Illustrative</text><text x="{(x0 + x1) / 2}" y="{y1 + 18}" text-anchor="middle" font-weight="500">Time / Cost</text></g>'
             f'<path d="M{x0},{y0} V{y1} H{x1 + 2} M{x1 - 3},{y1 - 4} L{x1 + 3},{y1} L{x1 - 3},{y1 + 4}" fill="none" stroke="var(--axis)" stroke-width="1.2"/><clipPath id="lpc"><rect x="0" y="0" width="{W}" height="{HH}"/></clipPath>')
    heads = []
    for k, name, c, tc, w, dn, tw in (("w", "Weaker", "var(--m-weak,#e0a04a)", "var(--m-weak-t,#f0bd76)", 1.9, 0, 50), ("s", "Stronger", "var(--m-strong,#7fb2f0)", "var(--m-strong-t,#a9cdfb)", 2.3, 1, 56)):
        q = d[k]; pt = lambda a: "L".join(f"{fx(i):.1f},{fy(v):.1f}" for i, v in a)
        area = f'<polygon points="{pt(list(enumerate(q["a"])) + list(enumerate(q["b"]))[::-1]).replace("L", " ")}" fill="{c}" fill-opacity=".25"/>' if "a" in q else ""
        p.append(f'<g class="ag" clip-path="url(#lpc)">{area}<path d="M{pt(enumerate(q["l"]))}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/></g>')
        near = [fy(v) for a in (("a", "b") if "a" in q else ("l",)) for i, v in enumerate(q[a]) if fx(i) >= x1 - tw]
        Y, fin = fy(q["l"][-1]), (max(near) + 16 if dn else min(near) - 7)      # the name ends clear of the line, below the stronger model and above the weaker one
        heads.append(f'<g class="hd" data-y="{fin:.1f}"><circle cx="{x1}" cy="{Y:.1f}" r="{4.2 if dn else 3.6}" fill="{c}" stroke="var(--bg)" stroke-width="1.5"/><text x="{x1}" y="{fin:.1f}" text-anchor="end" fill="{tc}" stroke="var(--bg)" stroke-width="4" stroke-linejoin="round" paint-order="stroke" font-size="12.5" font-weight="600">{name}</text></g>')
    return (f'<svg viewBox="0 0 {W} {HH}" class="mdraw native-svg lpx" data-x="{x0},{x1}" data-run="9" role="img" aria-label="Illustrative chart of error against time or cost. The stronger model starts with a lower error and improves more; the weaker model improves little.">' + "".join(p + heads) + "</svg>")


SIM=dict(ok='sim7',dist='sim7',mass='sim7crack',size='sim7')  # file name prefix per robot clip: a changed video gets a new name
def beat_bottleneck():
    # Four simulated clips of one planned motion (Bryan, 2026-12-22): one wrong property each in clips 2 to 4.
    train_grid = '<div class="pg2 simset">' + "".join(
        f'<figure><video src="media/{SIM[k]}-{k}.mp4" poster="media/{SIM[k]}-{k}.jpg" muted playsinline preload="auto" aria-label="{escape(alt)}"></video>'
        f'<figcaption{c}>{lab}</figcaption></figure>' for k, lab, c, alt in (
            ("ok", "Baseline", "", "A robot arm lifts a blue mug of coffee by the handle, carries it past a wine glass and sets it down on a wooden coaster."),
            ("dist", "Distance off 80 mm", ' class="gate"', "The wine glass stands 80 mm closer to the path than in the baseline. With the same robot motion, the mug hits the glass, and the glass falls and breaks."),
            ("mass", "Mass off 222 g", ' class="gate"', "The filled mug weighs 812 g, not 590 g as in the baseline. With the same robot motion, it tips over in the gripper, pours out its coffee, falls on the worktop and cracks."),
            ("size", "Width off 16 mm", ' class="gate"', "The mug is 98 mm wide, not 82 mm as in the baseline, and its handle is wider too. With the same robot motion, the fingers push against the handle, the mug tips over and the coffee spills."))) + "</div>"
    return f"""<details class="sub mbeat" id="mot-why" open><summary>Precise Perception Capability Bottlenecks both Visual Coding and Agentic Robotics</summary>
  <div class="b4grid">
    <div class="bcol btwo"><div>{_loop_svg()}</div><div>{_barrel_svg()}</div><div>{_strength_svg(os.environ.get("STRENGTH", "G3"))}</div></div>
    <div class="bcol">{train_grid}</div>
  </div>
</details>"""


# ------------------------------------------------------------------ Beat 2: Asymmetric verification (prose left, chart right; its own drawing on phones)
# Point positions are read from Bryan's slide 13 (ppt points): axes origin (507.3, 700.9), 416.6 wide, 354.8 tall. The slide's
# "Data processing code" is Software & systems here and "Competition math" is Research mathematics, which Bryan wants above the line too (2026-12-22): without tests or Lean, both are
# harder to verify than to generate. Only "Construct scene from
# text" is not on the slide; it is placed on the diagonal. Book worth reading (factual essay on the slide) sits left of agentic coding, which moved right by 22.9; the three checks share one height; best diet and book worth reading are a bit harder to verify than on the slide (Bryan, 2026-12-30).
SLIDE13 = dict(diet=(578.1, 372.7), essay=(636.4, 404.6), code=(678.1, 518.2), math=(772.9, 429.0), tests=(678.1, 639.0), lean=(774.2, 639.0),
               percep=(576.9, 640.0), real=(859.3, 392.6), site=(859.3, 639.0), end=(923.9, 336.2))


def _verify_svg(phone=False):
    """The verification chart: a ring is a task, a check badge is the same task with its verifier. Wide drawing at 1:1 page pixels, plus a tall one for phones."""
    X0, Y0, W, H, vw, vh, fs = (28, 416, 366, 366, 400, 440, 12) if phone else (22, 336, 658, 324, 682, 360.6, 12)
    P = {k: (X0 + W * (x - 507.3) / 416.6, Y0 - H * (700.9 - y) / 354.8) for k, (x, y) in SLIDE13.items()}
    if phone:   # no room on the right: agentic coding keeps its place on the slide
        P["code"], P["tests"], P["essay"] = [(P[k][0] - W * d / 416.6, P[k][1]) for k, d in (("code", 22.9), ("tests", 22.9), ("essay", 9))]
        P["real"] = (X0 + W * .867, Y0 - H * .891); P["diet"] = (X0 + 76, P["diet"][1] - 13); P["essay"] = (P["essay"][0] - 16, P["math"][1] + 24)      # clear of the second line of our label
    ex, ey = P["end"]; line = lambda x: Y0 - (x - X0) * (Y0 - ey) / (ex - X0)
    P["site"] = (P["real"][0], P["site"][1]); P["lean"] = (P["math"][0], P["lean"][1])      # 1-2 px apart on the slide: arrows end on their badge
    ink, mut, grn, mag, pap, i = "var(--d-ink)", "var(--d-muted)", "var(--d-green2)", "var(--d-magenta)", "var(--bg)", "p" if phone else "w"
    bt, bm = "#87909b", "#5d6671"   # text and marks of the tasks that are not perception: background (Bryan, 2026-12-30)
    lh, R = fs * 1.22, 4.6 if phone else 5.2
    def t(x, y, lines, c=ink, a="start", w=500, k=1.):
        return "".join(f'<text x="{x:.1f}" y="{y + j * lh:.1f}" fill="{c}" font-size="{fs * k:.1f}" font-weight="{w}" text-anchor="{a}">{q}</text>' for j, q in enumerate(lines))
    at = lambda n, dx, dy, lines, *r, **kw: t(P[n][0] + dx, P[n][1] + dy, lines, *r, **kw)
    ring = lambda n, c=mut, r=1., sw=2: f'<circle cx="{P[n][0]:.1f}" cy="{P[n][1]:.1f}" r="{R * r:.1f}" fill="{pap}" stroke="{c}" stroke-width="{sw}"/>'
    dot = lambda n, c=mut, r=.8: f'<circle cx="{P[n][0]:.1f}" cy="{P[n][1]:.1f}" r="{R * r:.1f}" fill="{c}"/>'
    def check(n, c=mut, r=1.6):
        x, y = P[n]; q = R * r
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{q:.1f}" fill="{c}"/><path d="M{x - q * .45:.1f},{y + q * .03:.1f} l{q * .32:.1f},{q * .34:.1f} l{q * .56:.1f},{-q * .68:.1f}" fill="none" stroke="{pap}" stroke-width="{q * .24:.1f}" stroke-linecap="round" stroke-linejoin="round"/>'
    def drop(p, q, c=mut, w=1.6, m="g", gap=1.6):
        x, y1, y2 = P[p][0], P[p][1] + R + 3, P[q][1] - R * gap - 4
        return f'<line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="{w}" stroke-linecap="round" marker-end="url(#v{m}-{i})"/>'
    mark = lambda n, w, c: f'<marker id="v{n}-{i}" viewBox="0 0 10 10" refX="8" refY="5" markerUnits="userSpaceOnUse" markerWidth="{w}" markerHeight="{w}" orient="auto"><path d="M1,1.5 L8.5,5 L1,8.5" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>'
    rx, ry = P["real"]; sx, sy = P["site"]; pw, py = (94, 212) if phone else (130, 150)
    rot = lambda y, q, a: f'<text transform="translate({X0 - 11} {y:.1f}) rotate(-90)" fill="{mut}" font-size="{fs}" font-weight="600" text-anchor="{a}">{q}</text>'
    ang = math.degrees(math.atan2(ey - Y0, ex - X0)); mx = X0 + W * (.505 if not phone else .485)
    body = [
        f'<defs>{mark("g", 9, bm)}{mark("n", 13, grn)}<radialGradient id="vz-{i}" gradientUnits="userSpaceOnUse" cx="{X0 + W}" cy="{Y0}" r="{W * .8 if not phone else H * .8:.0f}"><stop offset="0" stop-color="{grn}" stop-opacity=".26"/><stop offset=".55" stop-color="{grn}" stop-opacity=".10"/><stop offset="1" stop-color="{grn}" stop-opacity="0"/></radialGradient></defs>',
        f'<path d="M{X0},{Y0} L{ex:.1f},{ey:.1f} L{X0 + W},{ey:.1f} L{X0 + W},{Y0} z" fill="url(#vz-{i})"/>',
        f'<path d="M{X0},{ey - 1:.1f} V{Y0} H{X0 + W}" fill="none" stroke="{mut}" stroke-opacity=".55" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>',
        f'<line x1="{X0 + 3}" y1="{line(X0 + 3):.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{mag}" stroke-width="2.2" stroke-dasharray=".1 6.5" stroke-linecap="round"/>',
        f'<text transform="translate({mx:.1f} {line(mx) + (25 if phone else 22):.1f}) rotate({ang:.2f})" fill="{mag}" font-size="{fs * .96:.1f}" font-weight="600" text-anchor="middle"><tspan x="0">Equally Hard to</tspan><tspan x="0" dy="{fs * 1.2:.1f}">Generate and Verify</tspan></text>',
        rot(Y0, "Easy to Verify", "start"), rot(ey + 1, "Hard to Verify", "end"),
        t(X0, Y0 + 20, ["Easy to Generate"], mut, w=600), t(X0 + W, Y0 + 20, ["Hard to Generate"], mut, "end", 600),
        drop("code", "tests", bm), drop("math", "lean", bm), drop("real", "site", grn, 3.4, "n", 2.5),
        dot("diet", bm), dot("essay", bm), ring("code", bm), ring("math", bm), check("tests", bm), check("lean", bm), f'<circle cx="{P["percep"][0]:.1f}" cy="{P["percep"][1]:.1f}" r="{R * 2.05:.1f}" fill="{pap}"/>', dot("percep", grn, 1.45),
        f'<circle cx="{rx:.1f}" cy="{ry:.1f}" r="{R * 2.3:.1f}" fill="{grn}" fill-opacity=".2"/>', ring("real", grn, 1.35, 3.2),
        f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{R * 3.2:.1f}" fill="{grn}" fill-opacity=".2"/>', check("site", grn, 2.3),
        f'<rect x="{rx - pw / 2:.1f}" y="{py - (28 if phone else 21)}" width="{pw}" height="{57 if phone else 42}" rx="10" fill="{pap}" stroke="{grn}" stroke-width="1.4"/>', t(rx, py - (10.5 if phone else 4), ["Privileged", "On-Site", "Physical Access"] if phone else ["Privileged On-Site", "Physical Access"], grn, "middle", 600, .84 if phone else .94)]
    if phone:
        body += [at("diet", -9, 4, ["Best Diet"], bt, "end"), at("essay", 9, 4, ["Book Worth Reading"], bt), at("math", -10, 4, ["Research Mathematics"], bt, "end"), at("code", -10, 4, ["Agentic Coding"], bt, "end"),
                 t(X0 + 6, P["percep"][1] - 84 - lh, ["Existing", "Perception Tasks", "VQA, Grounding, etc."], w=700, k=.88),
                 at("tests", 0, 26, ["Software", "Test Case (TB4.1)"], bt, "middle", k=.95), at("lean", 0, 26, ["Lean", "Verification"], bt, "middle", k=.95),
                 at("real", -14, -17, ["Precise Complex Scene", "Reconstruction from Real Video"], a="end", w=700), at("site", 0, 26, ["Sparse Precise", "Measurement", "Test Cases"], grn, "middle", 700, .94)]
    else:
        body += [at("diet", -11, 4, ["Best Diet"], bt, "end"), at("essay", -11, 4, ["Book Worth Reading"], bt, "end"),
                 at("math", -13, 4, ["Research Mathematics"], bt, "end"), at("code", -13, 4, ["Agentic Coding"], bt, "end"),
                 t(X0 + 9, P["percep"][1] - 34.5, ["Existing Perception Tasks"], w=700, k=.95), t(X0 + 9, P["percep"][1] - 19, ["VQA, Grounding, etc."], w=700, k=.95),
                 at("tests", 0, 31, ["Software", "Test Case (TB4.1)"], bt, "middle"), at("lean", 0, 31, ["Lean", "Verification"], bt, "middle"),
                 at("real", -19, -18, ["Precise Complex Scene", "Reconstruction from Real Video"], a="end", w=700, k=1.12), at("site", 0, 31, ["Sparse Precise", "Measurement Test Cases"], grn, "middle", 700, 1.04)]
    return (f'<svg viewBox="0 {36 if phone else 0} {vw} {vh - (36 if phone else 0)}" class="mdraw native-svg {"vphone" if phone else "vwide"}" role="img" aria-label="Asymmetry of verification chart, how hard a task is to generate against how hard it is to verify. '
            'Existing perception tasks and real-scene reconstruction from video sit on the diagonal; agentic coding and research mathematics sit above it. Test cases, Lean verification and precise '
            'measurement test cases, made with privileged on-site physical access, drop these tasks into the easy-to-verify zone">' + "".join(body) + "</svg>")


def beat_verify():
    return f"""<details class="sub mbeat vchart" id="mot-verify" open><summary>Leveraging Generation-Verification Asymmetry to Scale Perception Task Difficulty</summary>
  <div class="vfig">{_verify_svg()}{_verify_svg(True)}</div>
</details>"""


def beat_holistic():
    return """<details class="sub mbeat" id="mot-consistency" open><summary>Precise Scene Reconstruction Requires Exact Global Consistency Among All Objects</summary>
  <figure class="mfig msolo">
    <video src="media/mot-coupled.mp4" poster="media/mot-coupled.jpg" muted loop playsinline preload="none"></video>
  </figure>
</details>"""


# ------------------------------------------------------------------ Beat 4: all perception tasks in one (Bryan, 2026-12-21)
def beat_tasks():
    # Sixteen perception tasks (12 of deck slide 14 plus surface normals, amodal completion, optical flow, novel views). The
    # clip (bench-src/build/tasks16) shows the input for 2 s, then each skill for 2.6 s;
    # script.js keeps the tiles and the clip in step.
    names = ["Camera intrinsics", "Camera pose", "Depth", "Surface normals",
             "Object detection", "Segmentation", "Amodal completion", "Counting",
             "Metric size", "6-DoF object pose", "Materials", "Contact and support",
             "Optical flow", "Object tracking", "State over time", "Novel views"]
    out = "<ol>" + "".join(
        f'<li><button type="button" data-t="{2 + i * 2.6:g}"><img src="media/mt-{i + 1:02d}.jpg" alt="" width="480" height="320" loading="lazy"><b>{k}</b></button></li>'
        for i, k in enumerate(names)) + "</ol>"
    return f"""<details class="sub mbeat" id="mot-skills" open><summary>All Perception Skills are Required in One Precise Reconstruction Task</summary>
  <div class="mtasks">
    <figure class="mfig">
      <video src="media/mot-tasks.mp4" poster="media/mot-tasks.jpg" muted loop playsinline preload="none"></video>
    </figure>
    <div class="mlist">{out}</div>
  </div>
</details>"""


# The longer Motivation text, shown under More examples since 2026-12-22 (Bryan: far too much text in the section itself)
FULL_TEXT = [
    ('Precise Perception Capability Bottlenecks both Visual Coding and Agentic Robotics',
     ['Coding agents already write and debug 3,000+-part scenes in Blender, OpenUSD, and MuJoCo, yet misjudge metric scale, counts, clearances, and contact — both when reading the video and when inspecting their own renders. The same bottleneck gates agentic robotics, where 10–40% dimensional errors break Real2Sim policy transfer and trigger unrecoverable test-time failures.']),
    ('Leveraging Generation-Verification Asymmetry to Scale Perception Task Difficulty',
     ['Benchmarks that drive frontier hill-climbing are hard to solve from inputs yet fast and deterministic to verify — like container tests for software or Lean for research mathematics.', 'Pixel-only perception sits stuck on the symmetric diagonal because human labeling costs as much as solving, while text-to-CAD (Blueprint-Bench, BenchCAD) verifies easily only on simpler synthetic inputs. Physical access to the real scene breaks this symmetry: ~$10 on-site tools verify in seconds what is very hard to infer from monocular video.']),
    ('Precise Scene Reconstruction Requires Exact Global Consistency Among All Objects',
     ['Reconstructing a video into one executable scene subsumes isolated perception tasks — requiring every capability below simultaneously — while locking all answers into one shared geometry. Unlike single-query VQA, an agent cannot optimize one measurement in isolation without breaking surrounding clearances (even at 90% accuracy per check, independent errors pass a 5-check object 59% of the time and a 25-check scene 7%).']),
    ('All Perception Skills are Required in One Precise Reconstruction Task',
     ['Today each perception skill has its own benchmark, and a model can do well on one while failing the rest. Here a single submitted scene answers all sixteen, and the answers must agree with each other and with every frame of the video.']),
]


def full_text_html():
    return "\n".join(f"<h4>{h}</h4>\n" + "\n".join(f'<p class="mp">{t}</p>' for t in ps) for h, ps in FULL_TEXT)


def build_html(img_dir):
    global _img
    _img = Path(img_dir)
    return "\n".join((beat_verify(), beat_bottleneck(), beat_holistic(), beat_tasks()))
