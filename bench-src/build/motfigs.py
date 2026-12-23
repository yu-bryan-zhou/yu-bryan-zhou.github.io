"""Motivation section built in a clean, non-slide editorial layout:
1. Perception bottleneck: concise prose + unified 4-panel visual strip (stave barrel, coding loop, Real2Sim training, test-time safety).
2. Asymmetric verification: editorial two-column row (prose left, verification-asymmetry chart right).
3. Holistic world reconstruction: concise prose + perception-task pills + two looping HD videos (coupled geometry & joint perception skills).
"""
import math
import io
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
    """Barrel at 1:1 page pixels: the shortest stave (perception) sets the water level and the rest spills over it."""
    staves, sw, gap, base, top = [.76, .84, 1., .80, .90, .73, .83, .75, .42], 31, 3, 367, 359
    n, X = len(staves), lambda k: 2 + k * (sw + gap)
    H = [round(v * top, 1) for v in staves]; lvl, xe = base - H[-1], X(n - 1) + sw
    clip = "".join(f'<rect x="{X(k)}" y="{base - h:.1f}" width="{sw}" height="{h + 8:.1f}" rx="7"/>' for k, h in enumerate(H))
    p = ['<svg viewBox="0 0 330 376" class="mdraw native-svg" role="img" aria-label="Barrel diagram: coding is the tallest stave; perception is the shortest and caps the achievable capability">'
         f'<defs><clipPath id="bs"><g>{clip}</g></clipPath><clipPath id="bb"><rect x="0" y="0" width="{xe}" height="{base}"/></clipPath>'
         '<linearGradient id="bw" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6ea6ee" stop-opacity=".62"/><stop offset="1" stop-color="#3f74bd" stop-opacity=".42"/></linearGradient>'
         '<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".10"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/></linearGradient>'
         '<linearGradient id="bf" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7fb1f2" stop-opacity=".95"/><stop offset="1" stop-color="#7fb1f2" stop-opacity=".15"/></linearGradient></defs>'
         '<g clip-path="url(#bb)">']
    p[0] = p[0].replace("<clipPath id=\"bs\"><g>", '<clipPath id="bs">').replace("</g></clipPath><clipPath id=\"bb\">", '</clipPath><clipPath id="bb">')
    for k, h in enumerate(H):
        fill = "var(--d-tealf)" if k == 2 else "var(--d-redf)" if k == n - 1 else "var(--d-stave)"
        for q in (fill, "url(#bg)"): p.append(f'<rect x="{X(k)}" y="{base - h:.1f}" width="{sw}" height="{h + 8:.1f}" rx="7" fill="{q}"/>')
    xw = X(n - 1) - gap / 2
    p.append(f'<g clip-path="url(#bs)"><rect x="0" y="{lvl:.1f}" width="{xw}" height="{H[-1]:.1f}" fill="url(#bw)"/></g></g>')
    # water surface, then the spill over the short stave
    p.append(f'<path d="M2,{lvl:.1f} H{xe - 6} C{xe + 9},{lvl:.1f} {xe + 15},{lvl + 14:.1f} {xe + 16},{lvl + 40:.1f}" fill="none" stroke="#7fb1f2" stroke-width="2.5" stroke-linecap="round"/>'
             f'<path d="M{xe + 14.75},{lvl + 38:.1f} h2.5 V{base - 34} h-2.5 z" fill="url(#bf)"/>'
             + "".join(f'<circle cx="{xe + x}" cy="{base - y}" r="{r}" fill="#7fb1f2" fill-opacity="{o}"/>' for x, y, r, o in ((16, 22, 2.6, .8), (12, 8, 1.9, .6), (21, 11, 2.1, .6))))
    p.append(f'<rect x="0" y="{base}" width="{xe + 2}" height="5" rx="2.5" fill="var(--d-ink)"/>')
    rot = lambda k, y, t, z: f'<text transform="translate({X(k) + sw / 2 + z * .35:.1f} {y:.1f}) rotate(-90)" fill="#fff" font-size="{z}" font-weight="700" text-anchor="middle">{t}</text>'
    p.append(rot(2, (base - H[2] + lvl) / 2, "Coding", 18.5)); p.append(rot(n - 1, base - H[-1] / 2 - 1, "Perception", 18.5))
    p.append(f'<text x="{(2 + xw) / 2:.1f}" y="{lvl + 31:.1f}" fill="#fff" font-size="18.5" font-weight="600" text-anchor="middle">Achievable capability</text></svg>')
    return "".join(p)


def _loop_svg():
    """Flat three-step loop, as on slide 7 (Bryan, 2026-12-23)."""
    box = lambda x, w, fill, ink, t: (f'<rect x="{x}" y="1" width="{w}" height="31" rx="6" fill="{fill}"/>'
        f'<text x="{x + w / 2}" y="21.2" fill="{ink}" font-size="13.4" font-weight="700" text-anchor="middle">{t}</text>')
    return ('<svg viewBox="0 0 286 63" class="mdraw native-svg" role="img" aria-label="Visual coding loop: code, render, perceive, then update">'
        '<defs><marker id="pl-gray" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0,1 L10,5 L0,9 z" fill="var(--d-muted)"/></marker></defs>'
        + box(0, 70, "var(--d-tealf)", "#ffffff", "Code") + box(92, 81, "var(--d-stave)", "var(--d-ink)", "Render") + box(195, 91, "var(--d-redf)", "#ffffff", "Perceive")
        + '<g fill="none" stroke="var(--d-muted)" stroke-width="1.5"><path d="M72.5,16.5 H90" marker-end="url(#pl-gray)"/><path d="M175.5,16.5 H193" marker-end="url(#pl-gray)"/><path d="M240.5,33 V44 H35 V34" marker-end="url(#pl-gray)"/></g>'
        '<text x="137.75" y="58.5" fill="var(--d-muted)" font-size="13" font-style="italic" text-anchor="middle">update</text></svg>')


def beat_bottleneck():
    # Four simulated clips of one planned motion (Bryan, 2026-12-22): one wrong property each in clips 2 to 4.
    train_grid = '<div class="pg2 simset">' + "".join(
        f'<figure><video src="media/sim-{k}.mp4" poster="media/sim-{k}.jpg" muted playsinline preload="metadata" aria-label="{escape(alt)}"></video>'
        f'<figcaption{c}>{lab}</figcaption></figure>' for k, lab, c, alt in (
            ("ok", "Precise Reconstruction", "", "A robot arm lifts a blue mug of coffee by the handle, carries it past a wine glass and sets it down on a wooden coaster."),
            ("dist", "Distance off 80 mm", ' class="gate"', "The wine glass stands 80 mm closer to the path than in the reconstruction. The mug hits the glass, and the glass falls and breaks."),
            ("mass", "Mass off 222 g", ' class="gate"', "The filled mug weighs 812 g, not 590 g as in the reconstruction. It slips out of the gripper and breaks on the worktop, and the coffee spills."),
            ("size", "Width off 16 mm", ' class="gate"', "The mug is 98 mm wide, not 82 mm as in the reconstruction, and its handle is wider too. The fingers push against the handle, the mug tips over and the coffee spills."))) + "</div>"
    return f"""<div class="mbeat">
  <h3 class="mh">Precise Perception Capability Bottlenecks both Visual Coding and Agentic Robotics</h3>
  <div class="b4grid">
    <div class="bcol btwo"><div>{_loop_svg()}</div><div>{_barrel_svg()}</div></div>
    <div class="bcol">{train_grid}</div>
  </div>
</div>"""


# ------------------------------------------------------------------ Beat 2: Asymmetric verification (prose left, chart right; its own drawing on phones)
# Point positions are read from Bryan's slide 13 (ppt points): axes origin (507.3, 700.9), 416.6 wide, 354.8 tall. The slide's
# "Data processing code" is Software & systems here and "Competition math" is Research mathematics, which Bryan wants above the line too (2026-12-22): without tests or Lean, both are
# harder to verify than to generate. Only "Construct scene from
# text" is not on the slide; it is placed on the diagonal. Factual essay is moved left and down from (720.3, 429.3) (Bryan, 2026-12-22).
SLIDE13 = dict(diet=(549.9, 391.8), essay=(686.4, 456.1), code=(655.2, 518.2), math=(772.9, 410.0), tests=(655.2, 656.4), lean=(774.2, 649.6),
               percep=(576.9, 640.0), real=(875.7, 378.4), site=(876.8, 633.3), end=(923.9, 336.2))


def _verify_svg(phone=False):
    """The verification chart: a ring is a task, a check badge is the same task with its verifier. Wide drawing at 1:1 page pixels, plus a tall one for phones."""
    X0, Y0, W, H, vw, vh, fs = (28, 416, 366, 366, 400, 440, 12) if phone else (22, 336, 658, 324, 682, 360.6, 12)
    P = {k: (X0 + W * (x - 507.3) / 416.6, Y0 - H * (700.9 - y) / 354.8) for k, (x, y) in SLIDE13.items()}
    ex, ey = P["end"]; line = lambda x: Y0 - (x - X0) * (Y0 - ey) / (ex - X0)
    P["site"] = (P["real"][0], P["site"][1]); P["lean"] = (P["math"][0], P["lean"][1])      # 1-2 px apart on the slide: arrows end on their badge
    ink, mut, grn, mag, pap, i = "var(--d-ink)", "var(--d-muted)", "var(--d-green2)", "var(--d-magenta)", "var(--bg)", "p" if phone else "w"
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
        f'<defs>{mark("g", 9, mut)}{mark("n", 13, grn)}<radialGradient id="vz-{i}" gradientUnits="userSpaceOnUse" cx="{X0 + W}" cy="{Y0}" r="{W * .8 if not phone else H * .8:.0f}"><stop offset="0" stop-color="{grn}" stop-opacity=".26"/><stop offset=".55" stop-color="{grn}" stop-opacity=".10"/><stop offset="1" stop-color="{grn}" stop-opacity="0"/></radialGradient></defs>',
        f'<path d="M{X0},{Y0} L{ex:.1f},{ey:.1f} L{X0 + W},{ey:.1f} L{X0 + W},{Y0} z" fill="url(#vz-{i})"/>',
        f'<path d="M{X0},{ey - 1:.1f} V{Y0} H{X0 + W}" fill="none" stroke="{mut}" stroke-opacity=".55" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>',
        f'<line x1="{X0 + 3}" y1="{line(X0 + 3):.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{mag}" stroke-width="2.2" stroke-dasharray=".1 6.5" stroke-linecap="round"/>',
        f'<text transform="translate({mx:.1f} {line(mx) + (25 if phone else 22):.1f}) rotate({ang:.2f})" fill="{mag}" font-size="{fs * .96:.1f}" font-weight="600" text-anchor="middle"><tspan x="0">Equally Hard to</tspan><tspan x="0" dy="{fs * 1.2:.1f}">Generate and Verify</tspan></text>',
        rot(Y0, "Easy to Verify", "start"), rot(ey + 1, "Hard to Verify", "end"),
        t(X0, Y0 + 20, ["Easy to Generate"], mut, w=600), t(X0 + W, Y0 + 20, ["Hard to Generate"], mut, "end", 600),
        drop("code", "tests"), drop("math", "lean"), drop("real", "site", grn, 3.4, "n", 2.5),
        dot("diet"), dot("essay"), ring("code"), ring("math"), check("tests"), check("lean"), dot("percep", ink, 1.15),
        f'<circle cx="{rx:.1f}" cy="{ry:.1f}" r="{R * 2.3:.1f}" fill="{grn}" fill-opacity=".2"/>', ring("real", grn, 1.35, 3.2),
        f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{R * 3.2:.1f}" fill="{grn}" fill-opacity=".2"/>', check("site", grn, 2.3),
        f'<rect x="{rx - pw / 2:.1f}" y="{py - (28 if phone else 21)}" width="{pw}" height="{57 if phone else 42}" rx="10" fill="{pap}" stroke="{grn}" stroke-width="1.4"/>', t(rx, py - (10.5 if phone else 4), ["Privileged", "On-Site", "Physical Access"] if phone else ["Privileged On-Site", "Physical Access"], grn, "middle", 600, .84 if phone else .94)]
    if phone:
        body += [at("diet", 9, 4, ["Best Diet"], mut), at("essay", -9, 5, ["Factual Essay"], mut, "end"), at("math", -10, 4, ["Research Mathematics"], a="end"), at("code", -10, -4, ["Agentic", "Programming"], a="end"),
                 t(X0 + 7, P["percep"][1] - 66, ["Existing Perception"], w=700, k=.95), t(X0 + 7, P["percep"][1] - 51, ["VQA, Grounding"], mut, k=.95),
                 at("tests", 11, 1, ["Test Cases"], w=600), at("tests", 11, 15, ["TerminalBench"], mut, k=.95), at("lean", -9, -26, ["Lean", "Verification"], a="end"),
                 at("real", -14, -17, ["Real-Scene Reconstruction", "from Video"], a="end", w=700), at("site", -6, 26, ["Precise", "Measurement", "Test Cases"], grn, "middle", 700, .94)]
    else:
        body += [at("diet", 11, 4, ["Best Diet"], mut), at("essay", -11, 4, ["Factual Essay"], mut, "end"),
                 at("math", -13, 4, ["Research Mathematics"], a="end"), at("code", -13, 4, ["Agentic Programming"], a="end"),
                 t(X0 + 9, P["percep"][1] - 31, ["Existing Perception"], w=700, k=.95), t(X0 + 9, P["percep"][1] - 15.5, ["VQA, Grounding"], mut, k=.95),
                 at("tests", 14, 1, ["Test Cases"], w=600), at("tests", 14, 17, ["TerminalBench"], mut, k=.95), at("lean", -11, -26, ["Lean", "Verification"], a="end", w=600),
                 at("real", -19, -18, ["Real-Scene Reconstruction", "from Video"], a="end", w=700, k=1.12), at("site", 0, 32, ["Precise Measurement", "Test Cases"], grn, "middle", 700, 1.04)]
    return (f'<svg viewBox="0 {36 if phone else 0} {vw} {vh - (36 if phone else 0)}" class="mdraw native-svg {"vphone" if phone else "vwide"}" role="img" aria-label="Asymmetry of verification chart, how hard a task is to generate against how hard it is to verify. '
            'Existing perception benchmarks and real-scene reconstruction from video sit on the diagonal; agentic programming and research mathematics sit above it. Test cases, Lean verification and precise '
            'measurement test cases, made with privileged on-site physical access, drop these tasks into the easy-to-verify zone">' + "".join(body) + "</svg>")


def beat_verify():
    return f"""<div class="mbeat vchart">
  <h3 class="mh">Leveraging Generation-Verification Asymmetry to Scale Task Difficulty</h3>
  <div class="vfig">{_verify_svg()}{_verify_svg(True)}</div>
</div>"""


def beat_holistic():
    return """<div class="mbeat">
  <h3 class="mh">Precise Scene Reconstruction Requires Global Consistency Among All Objects</h3>
  <figure class="mfig msolo">
    <video src="media/mot-coupled.mp4" poster="media/mot-coupled.jpg" muted loop playsinline preload="metadata"></video>
  </figure>
</div>"""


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
    return f"""<div class="mbeat">
  <h3 class="mh">All Perception Skills are Required in One Reconstruction Task</h3>
  <div class="mtasks">
    <figure class="mfig">
      <video src="media/mot-tasks.mp4" poster="media/mot-tasks.jpg" muted loop playsinline preload="metadata"></video>
    </figure>
    <div class="mlist">{out}</div>
  </div>
</div>"""


# The longer Motivation text, shown under More examples since 2026-12-22 (Bryan: far too much text in the section itself)
FULL_TEXT = [
    ('Precise Perception Capability Bottlenecks both Visual Coding and Agentic Robotics',
     ['Coding agents already write and debug 3,000+-part scenes in Blender, OpenUSD, and MuJoCo, yet misjudge metric scale, counts, clearances, and contact — both when reading the video and when inspecting their own renders. The same bottleneck gates agentic robotics, where 10–40% dimensional errors break Real2Sim policy transfer and trigger unrecoverable test-time failures.']),
    ('Leveraging Generation-Verification Asymmetry to Scale Task Difficulty',
     ['Benchmarks that drive frontier hill-climbing are hard to solve from inputs yet fast and deterministic to verify — like container tests for software or Lean for research mathematics.', 'Pixel-only perception sits stuck on the symmetric diagonal because human labeling costs as much as solving, while text-to-CAD (Blueprint-Bench, BenchCAD) verifies easily only on simpler synthetic inputs. Physical access to the real scene breaks this symmetry: ~$10 on-site tools verify in seconds what is very hard to infer from monocular video.']),
    ('Precise Scene Reconstruction Requires Global Consistency Among All Objects',
     ['Reconstructing a video into one executable scene subsumes isolated perception tasks — requiring every capability below simultaneously — while locking all answers into one shared geometry. Unlike single-query VQA, an agent cannot optimize one measurement in isolation without breaking surrounding clearances (even at 90% accuracy per check, independent errors pass a 5-check object 59% of the time and a 25-check scene 7%).']),
    ('All Perception Skills are Required in One Reconstruction Task',
     ['Today each perception skill has its own benchmark, and a model can do well on one while failing the rest. Here a single submitted scene answers all sixteen, and the answers must agree with each other and with every frame of the video.']),
]


def full_text_html():
    return "\n".join(f"<h4>{h}</h4>\n" + "\n".join(f'<p class="mp">{t}</p>' for t in ps) for h, ps in FULL_TEXT)


def build_html(img_dir):
    global _img
    _img = Path(img_dir)
    return "\n".join((beat_bottleneck(), beat_verify(), beat_holistic(), beat_tasks()))
