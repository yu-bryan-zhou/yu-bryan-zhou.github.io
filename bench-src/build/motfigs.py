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
    staves = [0.74, 0.82, 0.96, 0.78, 0.86, 0.71, 0.80, 0.73, 0.41]
    base_y = 276
    max_h = 250
    x0, sw, gap = 42, 21, 4.5
    total_w = len(staves) * (sw + gap) - gap
    xe = x0 + total_w
    perc_h = staves[-1] * max_h
    lvl_y = base_y - perc_h
    cod_top = base_y - staves[2] * max_h

    parts = [
        '<svg viewBox="0 0 286 286" class="mdraw native-svg" role="img" '
        'aria-label="Barrel diagram: coding is the tallest stave, perception is the shortest stave capping agent capability">'
    ]
    for i, frac in enumerate(staves):
        sh = frac * max_h
        x = x0 + i * (sw + gap)
        y = base_y - sh
        fill = "var(--d-tealf)" if i == 2 else ("var(--d-redf)" if i == 8 else "var(--d-stave)")
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{sw}" height="{sh:.1f}" rx="4.5" fill="{fill}"/>')

    water_w = total_w - sw - gap / 2
    parts.append(f'<rect x="{x0}" y="{lvl_y:.1f}" width="{water_w:.1f}" height="{perc_h:.1f}" fill="var(--fwater)"/>')
    for hy in (lvl_y + perc_h * 0.35, lvl_y + perc_h * 0.69):
        parts.append(
            f'<line x1="{x0}" x2="{x0 + water_w:.1f}" y1="{hy:.1f}" y2="{hy:.1f}" '
            'stroke="var(--d-blue)" stroke-opacity="0.55" stroke-width="2.8"/>'
        )
    parts.append(
        f'<line x1="{x0}" x2="{xe + 5:.1f}" y1="{lvl_y:.1f}" y2="{lvl_y:.1f}" '
        'stroke="var(--d-blue)" stroke-width="2" stroke-dasharray="4 3"/>'
    )
    for dx, dy, r in ((xe + 10, lvl_y + 14, 2.8), (xe + 14, lvl_y + 34, 3.1), (xe + 11, lvl_y + 56, 2.6)):
        parts.append(f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="{r}" fill="var(--d-blue)"/>')

    parts.append(f'<rect x="{x0 - 4}" y="{base_y - 2}" width="{total_w + 8:.1f}" height="6" rx="3" fill="var(--d-ink)"/>')

    cx_cod = x0 + 2 * (sw + gap) + sw / 2
    cx_per = x0 + 8 * (sw + gap) + sw / 2
    cy_cod = (cod_top + lvl_y) / 2
    parts.append(
        f'<text x="{cx_cod:.1f}" y="{cy_cod + 4.9:.1f}" fill="#ffffff" font-size="14" font-weight="700" '
        f'text-anchor="middle" transform="rotate(-90 {cx_cod:.1f} {cy_cod:.1f})">Coding</text>'
    )
    cy_per = lvl_y + perc_h / 2
    parts.append(
        f'<text x="{cx_per:.1f}" y="{cy_per + 4.7:.1f}" fill="#ffffff" font-size="13.5" font-weight="700" '
        f'text-anchor="middle" transform="rotate(-90 {cx_per:.1f} {cy_per:.1f})">Perception</text>'
    )
    parts.append(
        f'<text x="{x0 + 7}" y="{lvl_y + 22:.1f}" fill="var(--d-ink)" font-size="13.5" font-weight="600" '
        'font-style="italic">Achievable capability</text>'
    )

    bx = x0 - 9
    mid_unused = (cod_top + lvl_y) / 2
    parts.append(
        f'<path d="M{bx},{cod_top + 2:.1f} h-6 V{lvl_y - 2:.1f} h6" fill="none" stroke="var(--d-faint)" stroke-width="1.4"/>'
        f'<text x="{bx - 12}" y="{mid_unused:.1f}" fill="var(--d-muted)" font-size="13" font-style="italic" '
        f'text-anchor="middle" transform="rotate(-90 {bx - 12} {mid_unused:.1f})">Unused coding skill</text>'
    )
    parts.append("</svg>")
    return "".join(parts)


def _loop_svg():
    return """<svg viewBox="0 0 280 284" class="mdraw native-svg" role="img" aria-label="Visual coding loop: perceiving the input video and verifying renders against the video are the two perception bottlenecks">
  <defs>
    <marker id="pl-gray" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M0,1 L10,5 L0,9 z" fill="var(--d-muted)"/>
    </marker>
    <marker id="pl-red" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M0,1 L10,5 L0,9 z" fill="var(--d-red)"/>
    </marker>
  </defs>
  <rect x="74" y="6" width="132" height="34" rx="7" fill="var(--panel)" stroke="var(--d-faint)" stroke-width="1.3"/>
  <text x="140" y="28" fill="var(--d-ink)" font-size="14" font-weight="700" text-anchor="middle">Input video</text>

  <line x1="106" y1="40" x2="106" y2="82" stroke="var(--d-red)" stroke-width="1.9" marker-end="url(#pl-red)"/>
  <text x="115" y="59" fill="var(--d-red)" font-size="13" font-weight="700">1. Perceive scene</text>
  <text x="115" y="74" fill="var(--d-muted)" font-size="12">scale, counts, poses</text>

  <path d="M74,23 H12 V216 H26" fill="none" stroke="var(--d-faint)" stroke-width="1.3" stroke-dasharray="3 3" marker-end="url(#pl-gray)"/>

  <rect x="24" y="88" width="152" height="52" rx="9" fill="var(--d-tealf)"/>
  <text x="100" y="111" fill="#ffffff" font-size="14" font-weight="700" text-anchor="middle">Write scene code</text>
  <text x="100" y="128" fill="#e2f5f3" font-size="11.5" text-anchor="middle">3,000+ parts (strong)</text>

  <line x1="178" y1="114" x2="196" y2="114" stroke="var(--d-muted)" stroke-width="1.7" marker-end="url(#pl-gray)"/>

  <rect x="200" y="88" width="74" height="52" rx="9" fill="var(--d-stave)"/>
  <text x="237" y="119" fill="var(--d-ink)" font-size="14" font-weight="700" text-anchor="middle">Render</text>

  <path d="M237,140 V216 H228" fill="none" stroke="var(--d-muted)" stroke-width="1.7" marker-end="url(#pl-gray)"/>

  <rect x="28" y="190" width="198" height="52" rx="9" fill="var(--d-redf)"/>
  <text x="127" y="213" fill="#ffffff" font-size="14" font-weight="700" text-anchor="middle">2. Verify by perception</text>
  <text x="127" y="230" fill="#fde8e6" font-size="11.8" text-anchor="middle">compare render vs. video</text>

  <line x1="100" y1="190" x2="100" y2="144" stroke="var(--d-red)" stroke-width="1.9" marker-end="url(#pl-red)"/>
  <text x="109" y="171" fill="var(--d-muted)" font-size="12.2" font-style="italic">fix code &amp; repeat</text>

  <circle cx="34" cy="268" r="4.8" fill="var(--d-tealf)"/>
  <text x="45" y="272" fill="var(--d-muted)" font-size="12.2">Coding: strong</text>
  <circle cx="146" cy="268" r="4.8" fill="var(--d-redf)"/>
  <text x="157" y="272" fill="var(--d-muted)" font-size="12.2">Perception: gate</text>
</svg>"""


def beat_bottleneck():
    root, media = deck().slide(8)
    pics, heads = [], []
    for el in P.q(root, ".//p:spTree"):
        tag = el.tag.split("}")[1]
        if tag not in ("sp", "pic"):
            continue
        nm = el.find("./*/{%s}cNvPr" % P.P).get("name")
        off = P.q(el, "p:spPr/a:xfrm/a:off")
        y, x = int(off.get("y")), int(off.get("x"))
        if tag == "pic":
            pics.append((y, x, nm, el))
        elif nm == "Panel heading":
            heads.append((y, nm))
    heads.sort()
    split = heads[1][0]
    train_rows = sorted([p for p in pics if p[0] < split], key=lambda r: r[1])
    test_rows = sorted([p for p in pics if p[0] >= split], key=lambda r: r[1])

    def photo_grid(hy_key, rows, labels):
        tiles = []
        for k, ((_, _, nm, el), (lab, cls)) in enumerate(zip(rows, labels)):
            href, _ = pic(el, media, f"m8-{hy_key}-{k}.jpg")
            c_attr = f' class="{cls}"' if cls else ""
            tiles.append(f'<figure><img src="{href}" alt="{escape(nm)}" loading="lazy"><figcaption{c_attr}>{lab}</figcaption></figure>')
        return f'<div class="pg2">{"".join(tiles)}</div>'

    train_grid = photo_grid(
        heads[0][0] % 1000,
        train_rows,
        [("1. Real capture", ""), ("2. Real2Sim", "gate"), ("3. Parallel sim", ""), ("4. Real deployment", "")],
    )
    test_grid = photo_grid(
        heads[1][0] % 1000,
        test_rows,
        [("1. Workspace", ""), ("2. Test-time sim", "gate"), ("3. High-stakes act", ""), ("4. Irreversible", "gate")],
    )

    return f"""<div class="mbeat">
  <h3 class="mh">Perception Bottlenecks Visual Coding and Agentic Robotics</h3>
  <p class="mp">Coding agents write 3,000-part scenes, yet still misjudge scale, counts and contact.</p>
  <div class="b4grid">
    <div class="bcol"><div class="blab">Capability ceiling</div>{_barrel_svg()}</div>
    <div class="bcol"><div class="blab">Visual coding loop</div>{_loop_svg()}</div>
    <div class="bcol"><div class="blab">Robot training (Real2Sim2Real)</div>{train_grid}</div>
    <div class="bcol"><div class="blab">Robot test time (catastrophic failures)</div>{test_grid}</div>
  </div>
</div>"""


# ------------------------------------------------------------------ Beat 2: Asymmetric verification (prose left, chart right; its own drawing on phones)
# Point positions are read from Bryan's slide 13 (ppt points): axes origin (507.3, 700.9), 416.6 wide, 354.8 tall. The slide's
# "Data processing code" is Software & systems here and "Competition math" is Research mathematics, which Bryan wants above the line too (2026-12-22): without tests or Lean, both are
# harder to verify than to generate. Only "Construct scene from
# text" is not on the slide; it is placed on the diagonal. Factual essay is moved left and down from (720.3, 429.3) (Bryan, 2026-12-22).
SLIDE13 = dict(diet=(549.9, 391.8), essay=(686.4, 456.1), code=(655.2, 518.2), math=(772.9, 410.0), tests=(655.2, 656.4), lean=(774.2, 649.6),
               sudoku=(742.9, 673.3), percep=(576.9, 640.0), real=(875.7, 378.4), site=(876.8, 633.3), end=(917.6, 341.7))


def _verify_svg(phone=False):
    """The verification chart: a ring is a task, a check badge is the same task with its verifier. Wide drawing at 1:1 page pixels, plus a tall one for phones."""
    X0, Y0, W, H, vw, vh, fs = (28, 500, 366, 450, 400, 524, 12) if phone else (34, 394, 630, 364, 677, 420, 13)
    P = {k: (X0 + W * (x - 507.3) / 416.6, Y0 - H * (700.9 - y) / 354.8) for k, (x, y) in SLIDE13.items()}
    ex, ey = P["end"]; tx = X0 + W * (.25 if phone else .27); line = lambda x: Y0 - (x - X0) * (Y0 - ey) / (ex - X0)
    P["text"] = (tx, line(tx)); P["recon"] = (tx, P["tests"][1])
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
    rx, ry = P["real"]; sx, sy = P["site"]; pw, py = (94, 262) if phone else (122, 176)
    rot = lambda y, q, a: f'<text transform="translate({X0 - 11} {y:.1f}) rotate(-90)" fill="{mut}" font-size="{fs}" font-weight="600" text-anchor="{a}">{q}</text>'
    ang = math.degrees(math.atan2(ey - Y0, ex - X0)); mx = X0 + W * (.5 if not phone else .53)
    body = [
        f'<defs>{mark("g", 9, mut)}{mark("n", 13, grn)}<radialGradient id="vz-{i}" gradientUnits="userSpaceOnUse" cx="{X0 + W}" cy="{Y0}" r="{W * .8 if not phone else H * .8:.0f}"><stop offset="0" stop-color="{grn}" stop-opacity=".26"/><stop offset=".55" stop-color="{grn}" stop-opacity=".10"/><stop offset="1" stop-color="{grn}" stop-opacity="0"/></radialGradient></defs>',
        f'<path d="M{X0},{Y0} L{ex:.1f},{ey:.1f} L{X0 + W},{ey:.1f} L{X0 + W},{Y0} z" fill="url(#vz-{i})"/>',
        f'<path d="M{X0},{ey - 6:.1f} V{Y0} H{X0 + W}" fill="none" stroke="{mut}" stroke-opacity=".55" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>',
        f'<line x1="{X0 + 3}" y1="{line(X0 + 3):.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{mag}" stroke-width="2.2" stroke-dasharray=".1 6.5" stroke-linecap="round"/>',
        f'<text transform="translate({mx:.1f} {line(mx) + (24 if phone else 19):.1f}) rotate({ang:.2f})" fill="{mag}" font-size="{fs * .96:.1f}" font-weight="600" text-anchor="middle">Equally hard to verify</text>',
        rot(Y0, "Easy to verify", "start"), rot(ey - 6, "Hard to verify", "end"),
        t(X0, Y0 + 20, ["Easy to generate"], mut, w=600), t(X0 + W, Y0 + 20, ["Hard to generate"], mut, "end", 600),
        drop("text", "recon", gap=1.4), drop("code", "tests"), drop("math", "lean"), drop("real", "site", grn, 3.4, "n", 2.5),
        dot("diet"), dot("essay"), dot("sudoku"), ring("text"), ring("code"), ring("math"), check("recon", mut, 1.4), check("tests"), check("lean"), dot("percep", ink, 1.15),
        f'<circle cx="{rx:.1f}" cy="{ry:.1f}" r="{R * 2.3:.1f}" fill="{grn}" fill-opacity=".2"/>', ring("real", grn, 1.35, 3.2),
        f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{R * 3.2:.1f}" fill="{grn}" fill-opacity=".2"/>', check("site", grn, 2.3),
        f'<rect x="{rx - pw / 2:.1f}" y="{py - 21}" width="{pw}" height="{42}" rx="10" fill="{pap}" stroke="{grn}" stroke-width="1.4"/>', t(rx, py - 4, ["Privileged", "physical access"], grn, "middle", 600, .86 if phone else .94)]
    if phone:
        body += [at("diet", 9, 4, ["Best diet"], mut), at("essay", -9, 5, ["Factual essay"], mut, "end"), at("math", -10, 4, ["Research mathematics"], a="end"), at("code", -10, -4, ["Software &amp;", "systems"], a="end"),
                 at("text", -9, -43, ["Construct", "scene from", "text"], a="end"), at("percep", 11, -36, ["Existing", "perception"], a="end", w=700, k=.92), at("recon", -14, 21, ["Existing", "reconstruction"], a="middle", w=700, k=.92),
                 at("tests", 11, -1, ["Container", "tests"]), at("sudoku", 8, 9, ["Sudoku"], mut), at("lean", 11, 4, ["Lean"]),
                 at("real", -14, -17, ["Real-scene reconstruction", "from video"], a="end", w=700), at("site", -6, 26, ["On-site", "physical", "measurements"], grn, "middle", 700, .94)]
    else:
        body += [at("diet", 11, 4, ["Best diet"], mut), at("essay", -11, 4, ["Factual essay"], mut, "end"), at("sudoku", 10, 5, ["Sudoku"], mut),
                 at("math", -13, 4, ["Research mathematics"], a="end"), at("code", -13, 4, ["Software &amp; systems"], a="end"), at("text", -11, -28, ["Construct scene", "from text"], a="end"),
                 t(X0 + 9, P["percep"][1] - 31, ["Existing perception"], w=700, k=.95), t(X0 + 9, P["percep"][1] - 15.5, ["VQA, grounding"], mut, k=.95),
                 at("recon", 17, 22, ["Existing", "reconstruction"], a="end", w=700, k=.95), at("tests", 14, 1, ["Container tests"], w=600), at("tests", 14, 17, ["TerminalBench"], mut, k=.95), at("lean", 14, 4, ["Lean"], w=600),
                 at("real", -19, -18, ["Real-scene reconstruction", "from video"], a="end", w=700, k=1.12), at("site", 0, 32, ["On-site physical", "measurements"], grn, "middle", 700, 1.04)]
    return (f'<svg viewBox="0 0 {vw} {vh}" class="mdraw native-svg {"vphone" if phone else "vwide"}" role="img" aria-label="Asymmetry of verification chart, how hard a task is to generate against how hard it is to verify. '
            'Existing perception benchmarks and real-scene reconstruction from video sit on the diagonal; software and research mathematics sit above it. Container tests, Lean and on-site '
            'physical measurements drop these tasks into the easy-to-verify zone">' + "".join(body) + "</svg>")


def beat_verify():
    return f"""<div class="mbeat vsplit mwide vchart">
  <h3 class="mh">Leveraging Generation-Verification Asymmetry to Scale Task Difficulty</h3>
  <div class="vtxt">
    <p class="mp">Good benchmarks are hard to solve but easy to verify. On-site measurements do this for real scenes.</p>
  </div>
  <div class="vfig">{_verify_svg()}{_verify_svg(True)}</div>
</div>"""


# ------------------------------------------------------------------ Beat 3: Holistic world reconstruction (coupled-geometry video)
def beat_holistic():
    return """<div class="mbeat vsplit mwide">
  <h3 class="mh">Precise Scene Reconstruction Requires Global Consistency Among All Objects</h3>
  <div class="vtxt">
    <p class="mp">Every object shares one geometry, so fixing one measurement can break another.</p>
  </div>
  <figure class="mfig">
    <video src="media/mot-coupled.mp4" poster="media/mot-coupled.jpg" muted loop playsinline preload="metadata"></video>
  </figure>
</div>"""


# ------------------------------------------------------------------ Beat 4: all perception tasks in one (Bryan, 2026-12-21)
def beat_tasks():
    # Sixteen perception tasks (12 of deck slide 14 plus surface normals, amodal completion, optical flow, novel views) with a
    # benchmark that tests each one alone. The clip (bench-src/build/tasks16) shows the input for 2 s, then each task for 2 s;
    # script.js keeps the tiles and the clip in step.
    rows = [
        ("Camera and geometry", [("Camera intrinsics", "rarely benchmarked"), ("Camera pose", "KITTI odometry"), ("Depth", "NYUv2, KITTI"), ("Surface normals", "NYUv2")]),
        ("Objects", [("Object detection", "COCO"), ("Segmentation", "ADE20K"), ("Amodal completion", "KINS"), ("Counting", "TallyQA")]),
        ("Physical properties", [("Metric size", "Omni3D"), ("6-DoF object pose", "BOP"), ("Materials", "MINC"), ("Contact, support", "NYUv2 support")]),
        ("Motion and views", [("Optical flow", "Sintel, KITTI"), ("Object tracking", "MOT17, TAO"), ("State over time", "Ego4D"), ("Novel views", "RealEstate10K")]),
    ]
    out, i = "", 0
    for head, ts in rows:
        out += f"<h4>{head}</h4><ol>"
        for k, b in ts:
            out += f'<li><button type="button" data-t="{2 + i * 2}"><img src="media/mt-{i + 1:02d}.jpg" alt="" width="432" height="324" loading="lazy"><b>{k}</b><span>{b}</span></button></li>'; i += 1
        out += "</ol>"
    return f"""<div class="mbeat">
  <h3 class="mh">All Perception Skills are Required in One Reconstruction Task</h3>
  <p class="mp">One submitted scene answers all sixteen.</p>
  <div class="mtasks">
    <figure class="mfig">
      <video src="media/mot-tasks.mp4" poster="media/mot-tasks.jpg" muted loop playsinline preload="metadata"></video>
    </figure>
    <div class="mlist">{out}</div>
  </div>
</div>"""


# The longer Motivation text, shown under More examples since 2026-12-22 (Bryan: far too much text in the section itself)
FULL_TEXT = [
    ('Perception Bottlenecks Visual Coding and Agentic Robotics',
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
