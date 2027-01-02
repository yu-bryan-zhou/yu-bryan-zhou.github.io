"""Motivation section built in a clean, non-slide editorial layout:
1. Perception bottleneck: concise prose + unified 4-panel visual strip (stave barrel, coding loop, Real2Sim training, test-time safety).
2. Asymmetric verification: editorial two-column row (prose left, verification-asymmetry chart right).
3. Holistic world reconstruction: concise prose + perception-task pills + two looping HD videos (coupled geometry & joint perception skills).
"""
import io
import json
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


# Illustrative chart, no measured data (Bryan, 2026-12-29): error of a stronger and a weaker model; curves in src/strength.json, G1 to G8 = one run, H1 to H8 = median and range, S1 to S6 = steps with one dot per update, the weaker model stops improving.
# Source of the curves and all other options: bench-v2/illus. script.js plays it (.lpx).
STRENGTH = Path(__file__).resolve().parent.parent / "src" / "strength.json"
def _strength_svg(pick="S4"):
    d = json.loads(STRENGTH.read_text())[pick]
    marks = {}
    for k in "sw":                              # step curves: the value holds from one perception update to the next, one dot each
        if "p" in d[k]:
            marks[k] = d[k]["p"]
    W, HH, x0, x1, y0, y1 = 370, 182, 30, 364, 18, 158
    n = len(d["s"].get("l", " " * 301)) - 1; fx = lambda i: x0 + (.02 + .98 * i / n) * (x1 - x0); fy = lambda v: y1 - v * (y1 - y0); DOT = 2.2
    p = ['<g fill="var(--d-muted)" font-size="12"><text x="0" y="10" font-weight="500">Error (%)</text>']
    p += [f'<line x1="{x0}" x2="{x1}" y1="{fy(v / 100):.1f}" y2="{fy(v / 100):.1f}" stroke="var(--track)"/><text x="{x0 - 6}" y="{fy(v / 100) + 4.2:.1f}" text-anchor="end">{v}</text>' for v in (0, 25, 50, 75, 100)]
    p.append(f'<text x="{x1}" y="10" text-anchor="end">Illustrative</text><text x="{(x0 + x1) / 2}" y="{y1 + 18}" text-anchor="middle" font-weight="500">Time / Cost</text></g>'
             f'<path d="M{x0},{y0} V{y1} H{x1 + 2} M{x1 - 3},{y1 - 4} L{x1 + 3},{y1} L{x1 - 3},{y1 + 4}" fill="none" stroke="var(--axis)" stroke-width="1.2"/><clipPath id="lpc"><rect x="0" y="0" width="{W}" height="{HH}"/></clipPath>')
    heads = []
    for k, name, c, tc, w, dn, tw in (("w", "Weaker", "var(--m-weak,#e0a04a)", "var(--m-weak-t,#f0bd76)", 1.9, 0, 50), ("s", "Stronger", "var(--m-strong,#7fb2f0)", "var(--m-strong-t,#a9cdfb)", 2.3, 1, 56)):
        q = d[k]; pt = lambda a: "L".join(f"{fx(i):.1f},{fy(v):.1f}" for i, v in a)
        if k in marks:                          # x runs over the whole axis; corners stay square
            P = marks[k]; sx = lambda x: x0 + x * (x1 - x0); c2 = [P[0]] + [r for (x, v), (_, u) in zip(P[1:], P) for r in ((x, u), (x, v))] + [(1, P[-1][1])]
            p.append(f'<g class="ag" clip-path="url(#lpc)"><path d="M{"L".join(f"{sx(x):.1f},{fy(v):.1f}" for x, v in c2)}" fill="none" stroke="{c}" stroke-width="1.7" stroke-linejoin="round"/>'
                     f'<g fill="{c}">' + "".join(f'<circle cx="{sx(x):.1f}" cy="{fy(v):.1f}" r="{DOT}"/>' for x, v in P) + "</g></g>")
            Y = fy(P[-1][1]); fin = Y + 18 if dn else Y - 9
            heads.append(f'<g class="hd" data-y="{fin:.1f}"><circle cx="{x1}" cy="{Y:.1f}" r="{4 if dn else 3.6}" fill="{c}" stroke="var(--bg)" stroke-width="1.5"/><text x="{x1}" y="{fin:.1f}" text-anchor="end" fill="{tc}" stroke="var(--bg)" stroke-width="4" stroke-linejoin="round" paint-order="stroke" font-size="12.5" font-weight="600">{name}</text></g>')
            continue
        area = f'<polygon points="{pt(list(enumerate(q["a"])) + list(enumerate(q["b"]))[::-1]).replace("L", " ")}" fill="{c}" fill-opacity=".25"/>' if "a" in q else ""
        p.append(f'<g class="ag" clip-path="url(#lpc)">{area}<path d="M{pt(enumerate(q["l"]))}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/></g>')
        near = [fy(v) for a in (("a", "b") if "a" in q else ("l",)) for i, v in enumerate(q[a]) if fx(i) >= x1 - tw]
        Y, fin = fy(q["l"][-1]), (max(near) + 16 if dn else min(near) - 7)      # the name ends clear of the line, below the stronger model and above the weaker one
        heads.append(f'<g class="hd" data-y="{fin:.1f}"><circle cx="{x1}" cy="{Y:.1f}" r="{4.2 if dn else 3.6}" fill="{c}" stroke="var(--bg)" stroke-width="1.5"/><text x="{x1}" y="{fin:.1f}" text-anchor="end" fill="{tc}" stroke="var(--bg)" stroke-width="4" stroke-linejoin="round" paint-order="stroke" font-size="12.5" font-weight="600">{name}</text></g>')
    return (f'<svg viewBox="0 0 {W} {HH}" class="mdraw native-svg lpx" data-x="{x0},{x1}" data-run="9" role="img" aria-label="Illustrative chart of error against time or cost. The stronger model keeps lowering its error; the weaker model stops improving partway.">' + "".join(p + heads) + "</svg>")


SIM=dict(ok='sim7',dist='sim7',mass='sim7crack',size='sim7')  # file name prefix per robot clip: a changed video gets a new name
def beat_bottleneck():
    # Four simulated clips of one planned motion (Bryan, 2026-12-22): one wrong property each in clips 2 to 4.
    train_grid = '<div class="pg2 simset f4r">' + "".join(
        f'<figure><video src="media/{SIM[k]}-{k}.mp4" poster="media/{SIM[k]}-{k}.jpg" muted playsinline preload="auto" aria-label="{escape(alt)}"></video>'
        f'<figcaption{c}>{lab}</figcaption></figure>' for k, lab, c, alt in (
            ("ok", "Baseline", "", "A robot arm lifts a blue mug of coffee by the handle, carries it past a wine glass and sets it down on a wooden coaster."),
            ("dist", "Distance off 80 mm", ' class="gate"', "The wine glass stands 80 mm closer to the path than in the baseline. With the same robot motion, the mug hits the glass, and the glass falls and breaks."),
            ("mass", "Mass off 222 g", ' class="gate"', "The filled mug weighs 812 g, not 590 g as in the baseline. With the same robot motion, it tips over in the gripper, pours out its coffee, falls on the worktop and cracks."),
            ("size", "Width off 16 mm", ' class="gate"', "The mug is 98 mm wide, not 82 mm as in the baseline, and its handle is wider too. With the same robot motion, the fingers push against the handle, the mug tips over and the coffee spills."))) + "</div>"
    # Two rows since 2027-01-01 (Bryan): why.js draws the loop, the bucket, the corrections and the error chart; why.css lays them out.
    return f"""<details class="sub mbeat" id="mot-why" open><summary>Precise Perception (through Vision and Code) Directly Improves Visual Programming, Computer Use, and Robotics</summary>
  <h4 class="f4h">Visual Programming</h4>
  <div class="f41">
    <div class="f4c"><div class="f4l" id="f4lb" role="img" aria-label="Loop: code, render, perceive, update"></div><div class="f4d" id="f4b" role="img" aria-label="Bucket: coding is the tallest stave, perception the shortest, and the shortest stave caps the achievable capability. As perception rises, the achievable capability rises with it"></div></div>
    <div class="f4c mid"><div class="f4p" id="f4p"><figure><img src="media/fix-la1-f.webp" alt="Real scene" width="640" height="640" loading="lazy"><svg viewBox="0 0 480 640" aria-hidden="true"></svg><figcaption>Real Scene</figcaption></figure><figure><img src="media/fix-la1-b.webp" alt="Reconstruction before the update" width="640" height="640" loading="lazy"><img class="a" src="media/fix-la1-a.webp" alt="Reconstruction after the update" width="640" height="640" loading="lazy"><svg viewBox="0 0 480 640" aria-hidden="true"></svg><figcaption>Reconstruction</figcaption></figure></div></div>
    <div class="f4c"><div class="f4d" id="f4e" role="img" aria-label="Illustrative chart of reconstruction error against time or cost: stronger perception keeps lowering the error, weaker perception stops improving"></div></div>
  </div>
  <h4 class="f4h">Robotics Simulation</h4>
  {train_grid}
</details>"""


# ------------------------------------------------------------------ Beat 2: Asymmetric verification: moving chart (gv.js) beside five photos of complex scenes
# Chart colors and photos chosen by Bryan on 2026-12-30. Photo files, crop positions and credits: src/scenes.json.
SCENE_PHOTOS = json.loads((Path(__file__).resolve().parent.parent / "src" / "scenes.json").read_text())


def beat_verify():
    ph = "".join(f'<img src="img/scenes/{p["file"]}" alt="{p["name"]}" loading="lazy" style="object-position:{p["pos"]}">' for p in SCENE_PHOTOS)
    return f"""<details class="sub mbeat vchart" id="mot-verify" open><summary>Leveraging Generation-Verification Asymmetry to Scale Perception Task Difficulty</summary>
  <div class="vrow"><div class="gv"></div><div class="vph">{ph}</div></div>
</details>"""


def photo_credits():
    e = escape
    return '<details class="pcr"><summary>Photo credits</summary><p>' + "<br>".join(
        f'{p["name"]}: <a href="{e(p["source"])}">{e(p["author"])}</a>, <a href="{e(p["licence_url"])}">{e(p["licence"])}</a>' for p in SCENE_PHOTOS) + "<br>All cropped, with reduced color and brightness.</p></details>"


def beat_holistic():
    return """<details class="sub mbeat" id="mot-consistency" open><summary>Precise Scene Reconstruction Requires Exact Global Consistency Among All Objects</summary>
  <figure class="mfig msolo">
    <video src="media/mot-desk5.mp4" poster="media/mot-desk5.jpg" muted loop playsinline preload="none"></video>
  </figure>
</details>"""


# ------------------------------------------------------------------ Beat 4: all perception skills in one (Bryan, 2026-12-21; 20 skills since 2027-01-01)
def beat_tasks():
    # Twenty perception skills, five per row (Bryan chose Proposal 1, 2027-01-01). The clip (3d/bench-site/skills/clip20)
    # shows the input for 3 s, then each skill for 116 frames at 30 fps (3.87 s), Tracking for 212 and Spatial Reasoning for 252;
    # script.js keeps the tiles and the clip in step.
    names = ["Camera Calibration", "Depth and Normals", "Metric Scale", "3D Grounding", "Novel Views",
             "Detection", "Segmentation", "Parts and Articulation", "Tracking", "Amodal Perception",
             "Light Sources", "Reflection and Shadow", "Refraction / Transparency", "Materials", "Patterns and Text",
             "Mass and Volume", "Dynamics", "Deformation", "State Changes", "Spatial Reasoning"]
    frames = [{"Tracking": 212, "Spatial Reasoning": 252}.get(k, 116) for k in names]
    out = "<ol>" + "".join(
        f'<li><button type="button" data-t="{3 + sum(frames[:i]) / 30:.3f}"><img src="media/sk-{i + 1:02d}{"b" if k in ("Tracking", "Spatial Reasoning") else ""}.jpg" alt="" width="480" height="320" loading="lazy"><b>{k}</b></button></li>'
        for i, k in enumerate(names)) + "</ol>"
    return f"""<details class="sub mbeat" id="mot-skills" open><summary>All Perception Skills are Required in One Precise Scene Reconstruction Task</summary>
  <div class="mtasks">
    <figure class="mfig">
      <video src="media/mot-skills2.mp4" poster="media/mot-skills2.jpg" muted loop playsinline preload="none"></video>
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
    ('All Perception Skills are Required in One Precise Scene Reconstruction Task',
     ['Today each perception skill has its own benchmark, and a model can do well on one while failing the rest. Here a single submitted scene answers all sixteen, and the answers must agree with each other and with every frame of the video.']),
]


def full_text_html():
    return "\n".join(f"<h4>{h}</h4>\n" + "\n".join(f'<p class="mp">{t}</p>' for t in ps) for h, ps in FULL_TEXT)


def build_html(img_dir):
    global _img
    _img = Path(img_dir)
    return "\n".join((beat_verify(), beat_holistic(), beat_tasks(), beat_bottleneck()))
