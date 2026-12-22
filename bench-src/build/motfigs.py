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
def _verify_svg():
    return """<svg viewBox="0 0 660 340" class="mdraw native-svg" role="img" aria-label="Asymmetry of verification chart: Existing perception sits on the diagonal; Reconstruction from text drops to Existing reconstruction benchmarks (Blueprint-Bench, BenchCAD) at lower difficulty; Software &amp; systems, Research mathematics, and Real-scene reconstruction from video drop into the hard-to-generate, easy-to-verify frontier zone">
  <defs>
    <marker id="v-gray" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M0,1 L10,5 L0,9 z" fill="var(--d-muted)"/>
    </marker>
    <marker id="v-green" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
      <path d="M0,1 L10,5 L0,9 z" fill="var(--d-green2)"/>
    </marker>
  </defs>

  <rect x="312" y="168" width="326" height="126" rx="5" fill="var(--fzone)" opacity="0.82"/>

  <line x1="74" y1="16" x2="74" y2="294" stroke="var(--d-ink)" stroke-width="1.5"/>
  <line x1="74" y1="294" x2="642" y2="294" stroke="var(--d-ink)" stroke-width="1.5"/>
  <line x1="74" y1="294" x2="530" y2="39.4" stroke="var(--d-magenta)" stroke-width="2" stroke-dasharray="6 5"/>

  <text x="64" y="31" fill="var(--d-ink)" font-size="13" font-weight="600" text-anchor="end">Hard to</text>
  <text x="64" y="46" fill="var(--d-ink)" font-size="13" font-weight="600" text-anchor="end">verify</text>
  <text x="64" y="272" fill="var(--d-ink)" font-size="13" font-weight="600" text-anchor="end">Easy to</text>
  <text x="64" y="287" fill="var(--d-ink)" font-size="13" font-weight="600" text-anchor="end">verify</text>
  <text x="82" y="316" fill="var(--d-ink)" font-size="13" font-weight="600">Easy to generate</text>
  <text x="640" y="316" fill="var(--d-ink)" font-size="13" font-weight="600" text-anchor="end">Hard to generate</text>

  <circle cx="114" cy="46" r="4.5" fill="var(--d-dim)"/>
  <text x="114" y="32" fill="var(--d-dimtext)" font-size="12" text-anchor="middle">Best diet</text>

  <circle cx="188" cy="76" r="4.5" fill="var(--d-dim)"/>
  <text x="188" y="62" fill="var(--d-dimtext)" font-size="12" text-anchor="middle">Factual essay</text>

  <circle cx="122" cy="267.2" r="5" fill="var(--d-ink)"/>
  <line x1="122" y1="242" x2="122" y2="260" stroke="var(--d-ink)" stroke-width="1.2"/>
  <text x="82" y="223" fill="var(--d-ink)" font-size="11" font-weight="700">Existing perception</text>
  <text x="82" y="236" fill="var(--d-muted)" font-size="10.5">VQA, grounding</text>

  <circle cx="154" cy="282" r="3.8" fill="var(--d-dim)"/>
  <text x="146" y="286" fill="var(--d-dimtext)" font-size="11" text-anchor="end">Sudoku</text>

  <circle cx="236" cy="203.5" r="4.5" fill="var(--d-dim)"/>
  <text x="228" y="185" fill="var(--d-dimtext)" font-size="11" text-anchor="end">Reconstruction</text>
  <text x="228" y="198" fill="var(--d-dimtext)" font-size="11" text-anchor="end">from text</text>
  <line x1="236" y1="211" x2="236" y2="232" stroke="var(--d-dim)" stroke-width="1.5" stroke-dasharray="3 3" marker-end="url(#v-gray)"/>
  <circle cx="236" cy="242" r="4.8" fill="var(--d-ink)"/>
  <text x="236" y="259" fill="var(--d-ink)" font-size="10.8" font-weight="700" text-anchor="middle">Existing reconstruction</text>
  <text x="236" y="272" fill="var(--d-muted)" font-size="10.3" text-anchor="middle">Blueprint-Bench, BenchCAD</text>

  <circle cx="360" cy="134.3" r="4.5" fill="var(--d-dim)"/>
  <text x="352" y="116" fill="var(--d-dimtext)" font-size="11.2" text-anchor="end">Software &amp;</text>
  <text x="352" y="129" fill="var(--d-dimtext)" font-size="11.2" text-anchor="end">systems</text>
  <line x1="360" y1="142" x2="360" y2="232" stroke="var(--d-dim)" stroke-width="1.5" stroke-dasharray="3 3" marker-end="url(#v-gray)"/>
  <circle cx="360" cy="242" r="4.5" fill="var(--d-dim)"/>
  <text x="360" y="259" fill="var(--d-dimtext)" font-size="10.8" text-anchor="middle">Container tests</text>
  <text x="360" y="272" fill="var(--d-dimtext)" font-size="10.8" text-anchor="middle">(TerminalBench)</text>

  <circle cx="446" cy="86.3" r="4.5" fill="var(--d-dim)"/>
  <text x="438" y="68" fill="var(--d-dimtext)" font-size="11.2" text-anchor="end">Research</text>
  <text x="438" y="81" fill="var(--d-dimtext)" font-size="11.2" text-anchor="end">mathematics</text>
  <line x1="446" y1="94" x2="446" y2="232" stroke="var(--d-dim)" stroke-width="1.5" stroke-dasharray="3 3" marker-end="url(#v-gray)"/>
  <circle cx="446" cy="242" r="4.5" fill="var(--d-dim)"/>
  <text x="446" y="259" fill="var(--d-dimtext)" font-size="10.8" text-anchor="middle">Lean</text>
  <text x="446" y="272" fill="var(--d-dimtext)" font-size="10.8" text-anchor="middle">verification</text>

  <circle cx="536" cy="36" r="5.5" fill="var(--d-ink)"/>
  <text x="547" y="28" fill="var(--d-ink)" font-size="11.8" font-weight="700">Real-scene</text>
  <text x="547" y="42" fill="var(--d-ink)" font-size="11.8" font-weight="700">reconstruction</text>
  <text x="547" y="56" fill="var(--d-ink)" font-size="11.8" font-weight="700">from video</text>

  <line x1="536" y1="45" x2="536" y2="232" stroke="var(--d-green2)" stroke-width="2.5" stroke-dasharray="5 3" marker-end="url(#v-green)"/>
  <circle cx="536" cy="242" r="5.5" fill="var(--d-green2)"/>

  <text x="547" y="138" fill="var(--d-muted)" font-size="11" font-style="italic">Privileged</text>
  <text x="547" y="151" fill="var(--d-muted)" font-size="11" font-style="italic">physical access</text>

  <text x="536" y="259" fill="var(--d-green2)" font-size="11.2" font-weight="700" text-anchor="middle">On-site physical</text>
  <text x="536" y="272" fill="var(--d-green2)" font-size="11.2" font-weight="700" text-anchor="middle">measurements</text>
</svg>"""


def beat_verify():
    return f"""<div class="mbeat vsplit">
  <div class="vtxt">
    <h3 class="mh">Leveraging Generation-Verification Asymmetry to Scale Task Difficulty</h3>
    <p class="mp">Benchmarks that drive frontier hill-climbing are hard to solve from inputs yet fast and deterministic to verify — like container tests for software or Lean for research mathematics.</p>
    <p class="mp">Pixel-only perception sits stuck on the symmetric diagonal because human labeling costs as much as solving, while text-to-CAD verifies easily only on simpler synthetic inputs. Physical access to the real scene breaks this symmetry: ~$10 on-site tools verify in seconds what is very hard to infer from monocular video.</p>
  </div>
  <div class="vfig">{_verify_svg()}</div>
</div>"""


# ------------------------------------------------------------------ Beat 3: Holistic world reconstruction (coupled-geometry video)
def beat_holistic():
    return """<div class="mbeat vsplit mwide">
  <div class="vtxt">
    <h3 class="mh">Holistic World Reconstruction under Coupled Geometric Constraints</h3>
    <p class="mp">Reconstructing a video into one executable scene subsumes isolated perception tasks — requiring every capability below simultaneously — while locking all answers into one shared geometry. Unlike single-query VQA, an agent cannot optimize one measurement in isolation without breaking surrounding clearances (even at 90% accuracy per check, independent errors pass a 5-check object 59% of the time and a 25-check scene 7%).</p>
  </div>
  <figure class="mfig">
    <video src="media/mot-coupled.mp4" poster="media/mot-coupled.jpg" muted loop playsinline preload="metadata"></video>
    <figcaption><b>Coupled geometry in one committed scene.</b> Scaling or shifting one object to fit a single query immediately alters or collides with surrounding clearances.</figcaption>
  </figure>
</div>"""


# ------------------------------------------------------------------ Beat 4: all perception tasks in one (Bryan, 2026-12-21)
def beat_tasks():
    # The 12 perception tasks of deck slide 14 with the benchmarks that test each one alone. The clip (bench-src/build/tasks12)
    # shows the input for 2 s, then each task for 7/3 s; script.js keeps the list and the clip in step.
    skills = [
        ("Camera intrinsics", "rarely benchmarked"), ("Camera pose", "KITTI odometry"), ("Object detection", "COCO"), ("Segmentation", "ADE20K"),
        ("Counting", "TallyQA"), ("Metric size", "Omni3D"), ("Depth", "NYUv2, KITTI"), ("6-DoF object pose", "BOP"),
        ("Materials", "MINC"), ("Contact and support", "NYUv2 support"), ("Object tracking", "MOT17, TAO"), ("State over time", "Ego4D state change"),
    ]
    items = "".join(f'<li><button type="button" data-t="{2 + i * 7 / 3:.3f}"><b>{k}</b><span>{b}</span></button></li>' for i, (k, b) in enumerate(skills))
    return f"""<div class="mbeat">
  <h3 class="mh">Unifying All Perception Tasks in One Reconstruction</h3>
  <p class="mp">Today each perception skill has its own benchmark, and a model can do well on one while failing the rest. Here a single submitted scene answers all twelve, and the answers must agree with each other and with every frame of the video.</p>
  <div class="mtasks">
    <figure class="mfig">
      <video src="media/mot-tasks.mp4" poster="media/mot-tasks.jpg" muted loop playsinline preload="metadata"></video>
      <figcaption><b>One video, one scene, twelve readouts.</b> Every view is computed from the scene GPT-6.3 Astra rebuilt from this kitchen video.</figcaption>
    </figure>
    <div class="mlist">
      <p><span>Perception task</span><span>Usual benchmark</span></p>
      <ol>{items}</ol>
    </div>
  </div>
</div>"""


def build_html(img_dir):
    global _img
    _img = Path(img_dir)
    return "\n".join((beat_bottleneck(), beat_verify(), beat_holistic(), beat_tasks()))
