"""Motivation section built in a clean, non-slide editorial layout:
1. Perception bottleneck: concise prose + unified 4-panel visual strip (stave barrel, coding loop, Real2Sim training, test-time safety).
2. Asymmetric verification: editorial two-column row (concise prose beside the spacious verification-asymmetry chart).
3. Holistic world reconstruction: concise prose + perception-task pills + two looping HD videos (coupled geometry & joint perception skills).
"""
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
        '<svg viewBox="0 0 276 286" class="mdraw native-svg" role="img" '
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
    parts.append(
        f'<text x="{cx_cod:.1f}" y="{cod_top + 42:.1f}" fill="#ffffff" font-size="14" font-weight="700" '
        f'text-anchor="middle" transform="rotate(-90 {cx_cod:.1f} {cod_top + 42:.1f})">Coding</text>'
    )
    cy_per = lvl_y + perc_h / 2
    parts.append(
        f'<text x="{cx_per:.1f}" y="{cy_per + 4:.1f}" fill="#ffffff" font-size="13.5" font-weight="700" '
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
        [("1. Real capture", ""), ("2. Metric Real2Sim", "gate"), ("3. Parallel sim", ""), ("4. Real deployment", "")],
    )
    test_grid = photo_grid(
        heads[1][0] % 1000,
        test_rows,
        [("1. Fragile workspace", ""), ("2. Test-time sim", "gate"), ("3. High-stakes act", ""), ("4. Irreversible drop", "gate")],
    )

    return f"""<div class="mbeat">
  <h3 class="mh">Perception Bottleneck in Visual Coding and Agentic Robotics</h3>
  <p class="mp">Coding agents already write and debug 3,000+-part scenes in Blender, OpenUSD, and MuJoCo, yet misjudge metric scale, counts, clearances, and contact — both when reading the video and when inspecting their own renders. The same bottleneck gates agentic robotics, where 10–40% dimensional errors break Real2Sim policy transfer and trigger unrecoverable test-time failures.</p>
  <div class="b4grid">
    <div class="bcol"><div class="blab">Capability ceiling</div>{_barrel_svg()}</div>
    <div class="bcol"><div class="blab">Visual coding loop</div>{_loop_svg()}</div>
    <div class="bcol"><div class="blab">Robot training (Real2Sim2Real)</div>{train_grid}</div>
    <div class="bcol"><div class="blab">Robot test time (world models)</div>{test_grid}</div>
  </div>
</div>"""


# ------------------------------------------------------------------ Beat 2: Asymmetric verification (editorial prose left, spacious chart right)
# Point positions are read from Bryan's slide 13 (ppt points): axes origin (507.3, 700.9), 416.6 wide, 354.8 tall. The slide's
# "Data processing code" is Software & systems here and "Competition math" is Research mathematics, which Bryan wants above the line too (2026-12-22): without tests or Lean, both are
# harder to verify than to generate. Only "Construct scene from
# text" is not on the slide; it is placed on the diagonal.
SLIDE13 = dict(diet=(549.9, 391.8), essay=(720.3, 429.3), code=(655.2, 518.2), math=(772.9, 410.0), tests=(655.2, 656.4), lean=(774.2, 649.6),
               sudoku=(742.9, 673.3), percep=(576.9, 640.0), real=(875.7, 378.4), site=(876.8, 633.3), end=(917.6, 341.7))


def _verify_svg():
    X0, Y0, W, H = 74, 334, 568, 318
    P = {k: (X0 + W * (x - 507.3) / 416.6, Y0 - H * (700.9 - y) / 354.8) for k, (x, y) in SLIDE13.items()}
    ex, ey = P["end"]; P["text"] = (222, Y0 - (222 - X0) * (Y0 - ey) / (ex - X0)); P["recon"] = (222, P["tests"][1])
    dot = lambda k, r=4.6, c="var(--d-dim)": f'<circle cx="{P[k][0]:.1f}" cy="{P[k][1]:.1f}" r="{r}" fill="{c}"/>'
    def t(x, y, s, size=11.2, c="var(--d-dimtext)", a="start", w=400, it=False):
        return f'<text x="{x:.1f}" y="{y:.1f}" fill="{c}" font-size="{size}" font-weight="{w}" text-anchor="{a}"{" font-style=" + chr(34) + "italic" + chr(34) if it else ""}>{s}</text>'
    def drop(a, b, c="var(--d-dim)", w=1.5, m="v-gray", d="3 3"):
        return f'<line x1="{P[a][0]:.1f}" y1="{P[a][1] + 8:.1f}" x2="{P[a][0]:.1f}" y2="{P[b][1] - 9:.1f}" stroke="{c}" stroke-width="{w}" stroke-dasharray="{d}" marker-end="url(#{m})"/>'
    ink, mut, grn = "var(--d-ink)", "var(--d-muted)", "var(--d-green2)"
    ax = dict(size=13, c=ink, w=600)
    mark = lambda i, w, c: f'<marker id="{i}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="{w}" markerHeight="{w}" orient="auto"><path d="M0,1 L10,5 L0,9 z" fill="{c}"/></marker>'
    code, math_, real, site, per = P["code"], P["math"], P["real"], P["site"], P["percep"]
    body = [
        f'<defs>{mark("v-gray", 6, mut)}{mark("v-green", 7, grn)}</defs>',
        '<rect x="262" y="234" width="378" height="96" rx="5" fill="var(--fzone)" opacity="0.82"/>',
        f'<line x1="74" y1="12" x2="74" y2="334" stroke="{ink}" stroke-width="1.5"/><line x1="74" y1="334" x2="642" y2="334" stroke="{ink}" stroke-width="1.5"/>',
        f'<line x1="74" y1="334" x2="{ex:.1f}" y2="{ey:.1f}" stroke="var(--d-magenta)" stroke-width="2" stroke-dasharray="6 5"/>',
        t(64, 30, "Hard to", a="end", **ax), t(64, 45, "verify", a="end", **ax), t(64, 312, "Easy to", a="end", **ax), t(64, 327, "verify", a="end", **ax),
        t(82, 356, "Easy to generate", **ax), t(640, 356, "Hard to generate", a="end", **ax),
        dot("diet"), t(P["diet"][0], P["diet"][1] - 13, "Best diet", 12, a="middle"), dot("essay"), t(P["essay"][0], P["essay"][1] - 13, "Factual essay", 12, a="middle"),
        dot("sudoku", 4), t(P["sudoku"][0] + 9, P["sudoku"][1] + 8, "Sudoku", 11),
        f'<line x1="{per[0]:.1f}" y1="{per[1] - 27:.1f}" x2="{per[0]:.1f}" y2="{per[1] - 8:.1f}" stroke="{ink}" stroke-width="1.2"/>', dot("percep", 5, ink),
        t(84, per[1] - 47, "Existing perception", 11, ink, w=700), t(84, per[1] - 34, "VQA, grounding", 10.5, mut),
        dot("text"), t(214, P["text"][1] - 48, "Construct scene", 11, a="end"), t(214, P["text"][1] - 35, "from text", 11, a="end"), drop("text", "recon"), dot("recon", 4.8, ink),
        t(256, P["recon"][1] + 23, "Existing reconstruction", 10.8, ink, "end", 700), t(256, P["recon"][1] + 35, "Blueprint-Bench, BenchCAD", 10.3, mut, "end"),
        dot("code"), t(code[0], code[1] - 13, "Software &amp; systems", 11.4, a="middle"), drop("code", "tests"), dot("tests"),
        t(code[0] + 10, P["tests"][1] + 1, "Container tests", 10.8), t(code[0] + 10, P["tests"][1] + 14, "(TerminalBench)", 10.8),
        dot("math"), t(math_[0] + 4, math_[1] - 13, "Research mathematics", 11.4, a="middle"), drop("math", "lean"), dot("lean"),
        t(math_[0] + 11, P["lean"][1] + 1, "Lean", 10.8), t(math_[0] + 11, P["lean"][1] + 14, "verification", 10.8),
        dot("real", 5.5, ink), t(real[0] - 13, 22, "Real-scene reconstruction", 11.8, ink, "end", 700), t(real[0] - 13, 37, "from video", 11.8, ink, "end", 700),
        drop("real", "site", grn, 2.5, "v-green", "5 3"), dot("site", 5.5, grn),
        t(real[0] - 10, 203, "Privileged", 11, mut, "end", it=True), t(real[0] - 10, 216, "physical access", 11, mut, "end", it=True),
        t(site[0], site[1] + 19, "On-site physical", 11.2, grn, "middle", 700), t(site[0], site[1] + 32, "measurements", 11.2, grn, "middle", 700),
    ]
    return ('<svg viewBox="0 0 660 366" class="mdraw native-svg" role="img" aria-label="Asymmetry of verification chart, how hard a task is to generate against how hard it is to verify. '
            'Existing perception benchmarks and real-scene reconstruction from video sit on the diagonal; software and research mathematics sit above it. Container tests, Lean and on-site '
            'physical measurements drop these tasks into the easy-to-verify zone">' + "".join(body) + "</svg>")


def beat_verify():
    return f"""<div class="mbeat vsplit">
  <h3 class="mh">Leveraging Generation-Verification Asymmetry to Scale Task Difficulty</h3>
  <div class="vtxt">
    <p class="mp">Benchmarks that drive frontier hill-climbing are hard to solve from inputs yet fast and deterministic to verify — like container tests for software or Lean for research mathematics.</p>
    <p class="mp">Pixel-only perception sits stuck on the symmetric diagonal because human labeling costs as much as solving, while text-to-CAD verifies easily only on simpler synthetic inputs. Physical access to the real scene breaks this symmetry: ~$10 on-site tools verify in seconds what is very hard to infer from monocular video.</p>
  </div>
  <div class="vfig">{_verify_svg()}</div>
</div>"""


# ------------------------------------------------------------------ Beat 3: Holistic world reconstruction (coupled-geometry video)
def beat_holistic():
    return """<div class="mbeat vsplit mwide">
  <h3 class="mh">Precise Scene Reconstruction Requires Global Consistency Among All Objects</h3>
  <div class="vtxt">
    <p class="mp">Reconstructing a video into one executable scene subsumes isolated perception tasks — requiring every capability below simultaneously — while locking all answers into one shared geometry. Unlike single-query VQA, an agent cannot optimize one measurement in isolation without breaking surrounding clearances (even at 90% accuracy per check, independent errors pass a 5-check object 59% of the time and a 25-check scene 7%).</p>
  </div>
  <figure class="mfig">
    <video src="media/mot-coupled.mp4" poster="media/mot-coupled.jpg" muted loop playsinline preload="metadata"></video>
    <figcaption><b>Coupled geometry in one committed scene.</b> Scaling or shifting one object to fit a single query immediately alters or collides with surrounding clearances.</figcaption>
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
  <h3 class="mh">Unifying All Perception Tasks in One Reconstruction</h3>
  <p class="mp">Today each perception skill has its own benchmark, and a model can do well on one while failing the rest. Here a single submitted scene answers all sixteen, and the answers must agree with each other and with every frame of the video.</p>
  <div class="mtasks">
    <figure class="mfig">
      <video src="media/mot-tasks.mp4" poster="media/mot-tasks.jpg" muted loop playsinline preload="metadata"></video>
      <figcaption><b>One video, one scene, sixteen readouts.</b> Every view is computed from the scene GPT-6.3 Astra rebuilt from this kitchen video. Under each task: a benchmark that tests it alone.</figcaption>
    </figure>
    <div class="mlist">{out}</div>
  </div>
</div>"""


def build_html(img_dir):
    global _img
    _img = Path(img_dir)
    return "\n".join((beat_bottleneck(), beat_verify(), beat_holistic(), beat_tasks()))
