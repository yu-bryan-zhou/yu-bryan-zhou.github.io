"""Motivation figures built from Bryan's Dec 14 deck (slides 7, 8, 13, 14, 15, 44).

Preserves all real slide photography and annotated frames while rendering schematic diagrams
(stave barrel, verification asymmetry chart, visual-coding loop, and joint-consistency decay)
as crisp, non-overlapping inline SVG/HTML that adapts cleanly to desktop, mobile, light, and dark modes.
"""
import io
import os
from html import escape
from pathlib import Path

from PIL import Image

import pptx2svg as P

PPTX = Path(os.environ.get("R2S_PPTX", Path(__file__).resolve().parent.parent / "src" / "deck-slides.pptx"))

INK = {
    "30363D": "var(--d-ink)",
    "63717C": "var(--d-muted)",
    "9AA5AD": "var(--d-faint)",
    "237F78": "var(--d-teal)",
    "B03A2E": "var(--d-red)",
    "1D7A4A": "var(--d-green)",
    "C47F2A": "var(--d-orange)",
    "3F6FB5": "var(--d-indigo)",
    "C9D0D4": "var(--d-stave)",
    "6FA3DC": "var(--d-blue)",
}

_deck = None
_img = None


def deck():
    global _deck
    if _deck is None:
        _deck = P.Deck(PPTX)
    return _deck


def shapes(n):
    """name -> element for every shape on slide n (groups flattened)."""
    root, media = deck().slide(n)
    out = {}

    def walk(t):
        for el in t:
            tag = el.tag.split("}")[1]
            if tag == "grpSp":
                walk(el)
            elif tag in ("sp", "pic", "cxnSp"):
                out[el.find("./*/{%s}cNvPr" % P.P).get("name")] = el

    walk(P.q(root, ".//p:spTree"))
    return out, media


def paras(el):
    """The shape's text as HTML paragraphs with bold, italic, and theme-mapped colors."""
    out = []
    for p in el.findall("p:txBody/a:p", P.NS):
        parts = []
        for r in p:
            tag = r.tag.split("}")[1]
            if tag == "br":
                parts.append("<br>")
            if tag != "r":
                continue
            raw = (P.q(r, "a:t").text or "").replace("·", "—")
            t = escape(raw)
            rpr = P.q(r, "a:rPr")
            if rpr is not None:
                c = P.q(rpr, "a:solidFill/a:srgbClr")
                if c is not None and c.get("val").upper() in INK and c.get("val").upper() != "30363D":
                    t = f'<span style="color:{INK[c.get("val").upper()]}">{t}</span>'
                if rpr.get("i") == "1":
                    t = f"<i>{t}</i>"
                if rpr.get("b") == "1":
                    t = f"<b>{t}</b>"
            parts.append(t)
        if parts:
            out.append("".join(parts))
    return out


def text(el):
    return "".join(t.text or "" for t in el.iter("{%s}t" % P.A)).replace("·", "—")


def media_href(name):
    dst = _img / ("slide-" + name)
    if not dst.exists():
        im = Image.open(io.BytesIO(deck().z.read("ppt/media/" + name)))
        im.thumbnail((1600, 1600))
        if name.lower().endswith(".png"):
            im.save(dst, optimize=True)
        else:
            im.convert("RGB").save(dst, quality=86, optimize=True, progressive=True)
    return "img/" + dst.name


def pic(el, media, out_name):
    """Crop picture exactly as on the slide (srcRect) and strip metadata."""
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


def drawing(n, view, title, keep, colors, scale, cls="mdraw"):
    return P.Converter(deck(), n, media_href, keep=keep, prefix=f"d{n}{abs(hash(title)) % 997}").svg(
        view, title, cls=cls, colors=colors, scale=scale
    )


# ------------------------------------------------------------------ Slide 7: Stave barrel & Visual-coding loop
def fig_barrel():
    """Crisp native SVG redraw of Slide 7's Liebig stave barrel: zero clipped vertical text, sharp on desktop & phone."""
    staves = [0.74, 0.82, 0.96, 0.78, 0.86, 0.71, 0.80, 0.73, 0.41]
    base_y = 312
    max_h = 276
    x0, sw, gap = 68, 34, 6
    total_w = len(staves) * (sw + gap) - gap
    xe = x0 + total_w
    perc_h = staves[-1] * max_h
    lvl_y = base_y - perc_h
    cod_top = base_y - staves[2] * max_h

    parts = [
        '<svg viewBox="0 0 460 340" class="mdraw native-svg" role="img" '
        'aria-label="Barrel diagram: coding is the tallest stave, perception is the shortest stave capping agent capability">'
    ]
    for i, frac in enumerate(staves):
        sh = frac * max_h
        x = x0 + i * (sw + gap)
        y = base_y - sh
        if i == 2:
            fill = "var(--d-tealf)"
        elif i == 8:
            fill = "var(--d-redf)"
        else:
            fill = "var(--d-stave)"
        parts.append(f'<rect x="{x}" y="{y:.1f}" width="{sw}" height="{sh:.1f}" rx="6" fill="{fill}"/>')

    water_w = total_w - sw - gap / 2
    parts.append(
        f'<rect x="{x0}" y="{lvl_y:.1f}" width="{water_w:.1f}" height="{perc_h:.1f}" fill="var(--fwater)"/>'
    )
    for hy in (lvl_y + perc_h * 0.34, lvl_y + perc_h * 0.68):
        parts.append(
            f'<line x1="{x0}" x2="{x0 + water_w:.1f}" y1="{hy:.1f}" y2="{hy:.1f}" '
            'stroke="var(--d-blue)" stroke-opacity="0.55" stroke-width="3.5"/>'
        )
    parts.append(
        f'<line x1="{x0}" x2="{xe + 6}" y1="{lvl_y:.1f}" y2="{lvl_y:.1f}" '
        'stroke="var(--d-blue)" stroke-width="2.2" stroke-dasharray="5 3"/>'
    )
    for dx, dy, r in ((xe + 13, lvl_y + 16, 3.3), (xe + 18, lvl_y + 38, 3.8), (xe + 15, lvl_y + 64, 3.2)):
        parts.append(f'<circle cx="{dx}" cy="{dy:.1f}" r="{r}" fill="var(--d-blue)"/>')

    parts.append(
        f'<rect x="{x0 - 6}" y="{base_y - 3}" width="{total_w + 12}" height="7" rx="3" fill="var(--d-ink)"/>'
    )

    cx_cod = x0 + 2 * (sw + gap) + sw / 2
    cx_per = x0 + 8 * (sw + gap) + sw / 2
    parts.append(
        f'<text x="{cx_cod:.1f}" y="{cod_top + 44:.1f}" fill="#ffffff" font-size="14.5" font-weight="700" '
        f'text-anchor="middle" transform="rotate(-90 {cx_cod:.1f} {cod_top + 44:.1f})">Coding</text>'
    )
    cy_per = lvl_y + perc_h / 2
    parts.append(
        f'<text x="{cx_per:.1f}" y="{cy_per + 4:.1f}" fill="#ffffff" font-size="14" font-weight="700" '
        f'text-anchor="middle" transform="rotate(-90 {cx_per:.1f} {cy_per:.1f})">Perception</text>'
    )

    parts.append(
        f'<text x="{x0 + 10}" y="{lvl_y + 22:.1f}" fill="var(--d-ink)" font-size="13.5" font-weight="600" '
        'font-style="italic">What the agent can actually do</text>'
    )

    bx = x0 - 14
    mid_unused = (cod_top + lvl_y) / 2
    parts.append(
        f'<path d="M{bx},{cod_top + 2:.1f} h-8 V{lvl_y - 2:.1f} h8" fill="none" '
        'stroke="var(--d-faint)" stroke-width="1.6"/>'
    )
    parts.append(
        f'<text x="{bx - 16}" y="{mid_unused:.1f}" fill="var(--d-muted)" font-size="13" font-style="italic" '
        f'text-anchor="middle" transform="rotate(-90 {bx - 16} {mid_unused:.1f})">Unused coding skill</text>'
    )
    parts.append("</svg>")
    return f'<div class="m7l">{"".join(parts)}</div>'


def fig_loop():
    """Visual-coding agent loop + bullets from Slide 7, rendered natively so text stays crisp on every screen."""
    loop_svg = """<svg viewBox="0 0 460 86" class="mdraw native-svg loop-svg" role="img" aria-label="Generate code, render, verify by perception, fix the code and repeat">
  <defs>
    <marker id="loop-ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M0,1 L10,5 L0,9 z" fill="var(--d-muted)"/>
    </marker>
  </defs>
  <rect x="4" y="8" width="128" height="36" rx="18" fill="var(--d-tealf)"/>
  <text x="68" y="31" fill="#ffffff" font-size="13.5" font-weight="700" text-anchor="middle">Generate code</text>
  <line x1="136" y1="26" x2="158" y2="26" stroke="var(--d-muted)" stroke-width="1.6" marker-end="url(#loop-ah)"/>
  <rect x="164" y="8" width="90" height="36" rx="18" fill="var(--d-stave)"/>
  <text x="209" y="31" fill="var(--d-ink)" font-size="13.5" font-weight="700" text-anchor="middle">Render</text>
  <line x1="258" y1="26" x2="280" y2="26" stroke="var(--d-muted)" stroke-width="1.6" marker-end="url(#loop-ah)"/>
  <rect x="286" y="8" width="170" height="36" rx="18" fill="var(--d-redf)"/>
  <text x="371" y="31" fill="#ffffff" font-size="13.5" font-weight="700" text-anchor="middle">Verify by perception</text>
  <path d="M371,46 V64 H68 V48" fill="none" stroke="var(--d-muted)" stroke-width="1.5" marker-end="url(#loop-ah)"/>
  <text x="220" y="79" fill="var(--d-muted)" font-size="12.5" font-style="italic" text-anchor="middle">fix the code and repeat</text>
</svg>"""
    body = (
        '<div class="m7b">'
        "<p><b>Coding is the longest stave:</b> agents already write, run, and debug 3,000+-part 3D programs in Blender, OpenUSD, and MuJoCo.</p>"
        "<p><b>Perception is the shortest:</b> models still misjudge metric scale, object counts, clearances, and contact from video — both when writing code and when inspecting their own renders.</p>"
        "</div>"
        '<p class="m7c"><b>Perception sets the ceiling.</b> <span style="color:var(--d-teal)"><b>A visual-coding task is a perception test in disguise.</b></span></p>'
    )
    return f'<div class="m7r">{loop_svg}{body}</div>'


# ------------------------------------------------------------------ Slide 13: Asymmetry of verification
def fig_verify():
    """Crisp native SVG of the verification-asymmetry chart with both existing perception and existing reconstruction benchmarks on the diagonal."""
    svg = """<svg viewBox="0 0 644 348" class="mdraw native-svg" role="img" aria-label="Asymmetry of verification chart showing existing perception and reconstruction benchmarks (Blueprint-Bench, BenchCAD) on the diagonal, contrasted with TerminalBench, Lean verification, and 3D reconstruction from video verified via on-site physical measurements">
  <defs>
    <marker id="v-gray" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M0,1 L10,5 L0,9 z" fill="var(--d-muted)"/>
    </marker>
    <marker id="v-green" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
      <path d="M0,1 L10,5 L0,9 z" fill="var(--d-green2)"/>
    </marker>
  </defs>

  <!-- Frontier sweet-spot lower-right quadrant tint (hard to generate, easy to verify) -->
  <rect x="286" y="170" width="340" height="128" rx="4" fill="var(--fzone)" opacity="0.78"/>

  <!-- Axes -->
  <line x1="74" y1="18" x2="74" y2="298" stroke="var(--d-ink)" stroke-width="1.5"/>
  <line x1="74" y1="298" x2="628" y2="298" stroke="var(--d-ink)" stroke-width="1.5"/>

  <!-- Diagonal: generation cost = verification cost (y = 298 - 0.5909 * (x - 74)) -->
  <line x1="74" y1="298" x2="508" y2="41.5" stroke="var(--d-magenta)" stroke-width="2" stroke-dasharray="6 5"/>

  <!-- Axis labels -->
  <text x="64" y="34" fill="var(--d-ink)" font-size="13" font-weight="600" text-anchor="end">Hard to</text>
  <text x="64" y="49" fill="var(--d-ink)" font-size="13" font-weight="600" text-anchor="end">verify</text>
  <text x="64" y="276" fill="var(--d-ink)" font-size="13" font-weight="600" text-anchor="end">Easy to</text>
  <text x="64" y="291" fill="var(--d-ink)" font-size="13" font-weight="600" text-anchor="end">verify</text>
  <text x="82" y="320" fill="var(--d-ink)" font-size="13" font-weight="600">Easy to generate</text>
  <text x="626" y="320" fill="var(--d-ink)" font-size="13" font-weight="600" text-anchor="end">Hard to generate</text>

  <!-- Upper-left: easy/moderate to generate, hard to verify -->
  <circle cx="114" cy="50" r="4.5" fill="var(--d-dim)"/>
  <text x="114" y="36" fill="var(--d-dimtext)" font-size="12" text-anchor="middle">Best diet</text>

  <circle cx="186" cy="82" r="4.5" fill="var(--d-dim)"/>
  <text x="186" y="55" fill="var(--d-dimtext)" font-size="12" text-anchor="middle">Writing a</text>
  <text x="186" y="69" fill="var(--d-dimtext)" font-size="12" text-anchor="middle">factual essay</text>

  <!-- Point 1 on the diagonal: Existing perception benchmarks -->
  <circle cx="130" cy="264.9" r="5" fill="var(--d-ink)"/>
  <line x1="130" y1="231" x2="130" y2="257" stroke="var(--d-ink)" stroke-width="1.2"/>
  <text x="84" y="198" fill="var(--d-ink)" font-size="11.5" font-weight="700">Existing perception</text>
  <text x="84" y="211" fill="var(--d-ink)" font-size="11.5" font-weight="700">benchmarks:</text>
  <text x="84" y="224" fill="var(--d-muted)" font-size="11">grounding, VQA</text>

  <!-- Point 2 on the diagonal: Existing reconstruction benchmarks (2D plans / single CAD parts) -->
  <circle cx="234" cy="203.5" r="5" fill="var(--d-ink)"/>
  <line x1="234" y1="168" x2="234" y2="196" stroke="var(--d-ink)" stroke-width="1.2"/>
  <text x="216" y="135" fill="var(--d-ink)" font-size="11.5" font-weight="700" text-anchor="middle">Existing reconstruction</text>
  <text x="216" y="148" fill="var(--d-ink)" font-size="11.5" font-weight="700" text-anchor="middle">benchmarks:</text>
  <text x="216" y="161" fill="var(--d-muted)" font-size="11" text-anchor="middle">Blueprint-Bench, BenchCAD</text>

  <!-- Simple asymmetric puzzle -->
  <circle cx="192" cy="284" r="4" fill="var(--d-dim)"/>
  <text x="201" y="288" fill="var(--d-dimtext)" font-size="11.5">Sudoku</text>

  <!-- Pillar 1: Systems & software engineering -> Container tests (TerminalBench) -->
  <circle cx="338" cy="118" r="4.5" fill="var(--d-dim)"/>
  <text x="338" y="91" fill="var(--d-dimtext)" font-size="11.5" text-anchor="middle">Systems &amp; software</text>
  <text x="338" y="104" fill="var(--d-dimtext)" font-size="11.5" text-anchor="middle">engineering</text>
  <line x1="338" y1="126" x2="338" y2="236" stroke="var(--d-dim)" stroke-width="1.5" stroke-dasharray="3 3" marker-end="url(#v-gray)"/>
  <circle cx="338" cy="246" r="4.5" fill="var(--d-dim)"/>
  <text x="338" y="264" fill="var(--d-dimtext)" font-size="11" text-anchor="middle">Container tests</text>
  <text x="338" y="277" fill="var(--d-dimtext)" font-size="11" text-anchor="middle">(TerminalBench)</text>

  <!-- Pillar 2: Research mathematics -> Lean verification -->
  <circle cx="424" cy="72" r="4.5" fill="var(--d-dim)"/>
  <text x="424" y="45" fill="var(--d-dimtext)" font-size="11.5" text-anchor="middle">Research</text>
  <text x="424" y="58" fill="var(--d-dimtext)" font-size="11.5" text-anchor="middle">mathematics</text>
  <line x1="424" y1="80" x2="424" y2="236" stroke="var(--d-dim)" stroke-width="1.5" stroke-dasharray="3 3" marker-end="url(#v-gray)"/>
  <circle cx="424" cy="246" r="4.5" fill="var(--d-dim)"/>
  <text x="424" y="264" fill="var(--d-dimtext)" font-size="11" text-anchor="middle">Lean</text>
  <text x="424" y="277" fill="var(--d-dimtext)" font-size="11" text-anchor="middle">verification</text>

  <!-- Pillar 3 (Ours): 3D scene reconstruction from video -> On-site physical measurements -->
  <circle cx="514" cy="38" r="5.5" fill="var(--d-ink)"/>
  <text x="525" y="33" fill="var(--d-ink)" font-size="12" font-weight="700">3D reconstruction</text>
  <text x="525" y="47" fill="var(--d-ink)" font-size="12" font-weight="700">of real scenes</text>
  <text x="525" y="61" fill="var(--d-ink)" font-size="12" font-weight="700">from video</text>

  <line x1="514" y1="47" x2="514" y2="236" stroke="var(--d-green2)" stroke-width="2.5" stroke-dasharray="5 3" marker-end="url(#v-green)"/>
  <circle cx="514" cy="246" r="5.5" fill="var(--d-green2)"/>

  <text x="525" y="142" fill="var(--d-muted)" font-size="11" font-style="italic">Privileged</text>
  <text x="525" y="155" fill="var(--d-muted)" font-size="11" font-style="italic">real-world access</text>

  <text x="514" y="264" fill="var(--d-green2)" font-size="11.5" font-weight="700" text-anchor="middle">On-site physical</text>
  <text x="514" y="277" fill="var(--d-green2)" font-size="11.5" font-weight="700" text-anchor="middle">measurements</text>
</svg>"""
    return f'<div class="m13">{svg}</div>'


# ------------------------------------------------------------------ Slide 44: 10% size errors break robot plans
def fig44():
    sh, media = shapes(44)
    cards = [
        ("TextBox 3", ("Picture 4", "Picture 5"), "TextBox 6", [("TextBox 7", "TextBox 8"), ("TextBox 9", "TextBox 10"), ("TextBox 11", "TextBox 12")], "TextBox 14"),
        ("TextBox 16", ("Picture 17", "Picture 18"), "TextBox 19", [("TextBox 20", "TextBox 21"), ("TextBox 22", "TextBox 23")], "TextBox 25"),
        ("TextBox 27", ("Picture 28", "Picture 29"), "TextBox 30", [("TextBox 31", "TextBox 32"), ("TextBox 33", "TextBox 34")], "TextBox 36"),
    ]
    out = []
    for i, (head, pics, model, rows, take) in enumerate(cards):
        imgs = []
        for j, pn in enumerate(pics):
            href, ar = pic(sh[pn], media, f"m44-{i}{'ab'[j]}.jpg")
            imgs.append(
                f'<img src="{href}" alt="{escape(text(sh[head]))}, {"photo" if j == 0 else "rebuilt model"}" '
                f'style="aspect-ratio:{ar:.4f}" loading="lazy">'
            )
        rws = "".join(f'<div class="r"><span>{paras(sh[a])[0]}</span><span>{paras(sh[b])[0]}</span></div>' for a, b in rows)
        out.append(
            f'<div class="c"><div class="h">{paras(sh[head])[0]}</div><div class="ims">{"".join(imgs)}</div>'
            f'<div class="mod">{paras(sh[model])[0]}</div><div class="rws">{rws}</div><div class="t">{paras(sh[take])[0]}</div></div>'
        )
    return f'<div class="m44">{"".join(out)}</div>'


# ------------------------------------------------------------------ Slide 15: Coupled measurements + joint decay
def _joint_decay_svg():
    """Compact inline SVG showing p^k decay across k coupled checks (1 -> 5 per object -> 25 per scene)."""
    W, H, l, r, top, base = 420, 178, 42, 18, 16, 138
    nmax = 25
    X = lambda k: l + (W - l - r) * (k - 1) / (nmax - 1)
    Y = lambda v: base - (base - top) * v
    out = [
        f'<svg viewBox="0 0 {W} {H}" class="mdraw native-svg decay-svg" role="img" '
        'aria-label="Joint pass probability p^k decays rapidly from 1 measurement to 5 per object and 25 per scene">',
        f'<line x1="{l}" x2="{W - r}" y1="{base}" y2="{base}" stroke="var(--axis)" stroke-width="1.2"/>',
        f'<line x1="{l}" x2="{l}" y1="{top}" y2="{base}" stroke="var(--axis)" stroke-width="1.2"/>',
    ]
    for tv in (0, 0.5, 1.0):
        out.append(
            f'<text x="{l - 6}" y="{Y(tv) + 4:.1f}" fill="var(--d-muted)" font-size="11.5" text-anchor="end">{int(tv * 100)}%</text>'
        )
    for k, lbl in ((1, "1"), (5, "5 (object)"), (15, "15"), (25, "25 (scene)")):
        xk = X(k)
        if k in (5, 25):
            out.append(
                f'<line x1="{xk:.1f}" x2="{xk:.1f}" y1="{top}" y2="{base}" stroke="var(--line)" stroke-width="1" stroke-dasharray="3 3"/>'
            )
        anchor = "start" if k == 1 else ("end" if k == 25 else "middle")
        dx = -2 if k == 1 else (4 if k == 25 else 0)
        out.append(
            f'<text x="{xk + dx:.1f}" y="{base + 17}" fill="var(--d-muted)" font-size="11.5" text-anchor="{anchor}">{lbl}</text>'
        )
    out.append(
        f'<text x="{(l + W - r) / 2:.0f}" y="{base + 34}" fill="var(--d-muted)" font-size="11.5" text-anchor="middle">'
        "coupled measurements required to pass together (k)</text>"
    )

    curves = [
        (0.90, "p = 90% per check", "var(--d-teal)", "2.2"),
        (0.50, "p = 50%", "var(--d-indigo)", "1.8"),
        (0.213, "p = 21.3% (GPT-6.2 Astra)", "var(--d-red)", "2.2"),
    ]
    for p, _, col, sw in curves:
        pts = " ".join(f"{X(k):.1f},{Y(p ** k):.1f}" for k in range(1, nmax + 1))
        out.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{sw}"/>')

    for k, txt, dy in ((5, "59%", -8), (25, "7%", -8)):
        val = 0.90 ** k
        out.append(f'<circle cx="{X(k):.1f}" cy="{Y(val):.1f}" r="3.8" fill="var(--d-teal)"/>')
        out.append(
            f'<text x="{X(k) - (4 if k == 25 else 0):.1f}" y="{Y(val) + dy:.1f}" fill="var(--d-teal)" '
            f'font-size="12" font-weight="700" text-anchor="{"end" if k == 25 else "start"}">{txt}</text>'
        )
    v_astra5 = 0.213 ** 5
    out.append(f'<circle cx="{X(5):.1f}" cy="{Y(v_astra5):.1f}" r="3.8" fill="var(--d-red)"/>')
    out.append(
        f'<text x="{X(5) + 6:.1f}" y="{Y(v_astra5) - 5:.1f}" fill="var(--d-red)" font-size="11.5" font-weight="700">0.04%</text>'
    )
    out.append("</svg>")
    leg = (
        '<div class="decay-leg">'
        '<span><i style="background:var(--d-teal)"></i>90% per check</span>'
        '<span><i style="background:var(--d-indigo)"></i>50% per check</span>'
        '<span><i style="background:var(--d-red)"></i>21.3% (current frontier)</span>'
        "</div>"
    )
    return f'<div class="decay-box">{leg}{"".join(out)}</div>'


def fig15():
    sh, media = shapes(15)
    panels = []
    for k in (1, 2):
        href, ar = pic(sh[f"Panel {k} image"], media, f"m15-{k}.jpg")
        panels.append(
            f'<figure><div class="lab">{paras(sh[f"Panel {k} label"])[0]}</div>'
            f'<img src="{href}" alt="{escape(text(sh[f"Panel {k} label"]))}" style="aspect-ratio:{ar:.4f}" loading="lazy"></figure>'
        )
    concise_left = (
        "<p>Single-query spatial benchmarks (VSI-Bench, PerceptionBench) ask one isolated question at a time. "
        "A model can guess or tune one distance without anything checking whether its answers can physically coexist.</p>"
        "<p>Here the agent commits to <b>one 3D scene</b> before seeing any query. Enlarging the onion to fix its diameter "
        "shrinks its clearance to the plate; shifting it alters its height below the ledge. "
        '<span style="color:var(--d-teal)"><b>Even at 90% accuracy per check, independent errors pass a 5-check object only 59% of the time and a 25-check scene only 7%.</b></span></p>'
        + _joint_decay_svg()
    )
    return f'<div class="m15"><div class="txt">{concise_left}</div><div class="pan">{"".join(panels)}</div></div>'


# ------------------------------------------------------------------ Slide 14: All perception skills in one program
def fig14():
    sh, _ = shapes(14)
    frames = "".join(
        drawing(
            14,
            (48.24, 205.2 + 169.92 * k, 288, 162),
            f"Video frame {k + 1} with object boxes",
            lambda nm, k=k: nm == f"Video frame {k + 1}" or nm.startswith(f"Frame {k + 1} "),
            {},
            1.0,
            cls="mframe",
        )
        for k in range(3)
    )
    skills = [k[len("Skill: ") :] for k in sh if k.startswith("Skill: ")]
    rows = []
    for i, s in enumerate(skills):
        edge = " first" if i == 0 else (" last" if i == len(skills) - 1 else "")
        bar = P.color(P.q(sh["Bar: " + s], "p:spPr/a:solidFill"))[0].lstrip("#").upper()
        col = INK.get(bar, "var(--d-teal)")
        rows.append(
            f'<div class="code{edge}" style="--bar:{col}"><code>{escape(text(sh["Code: " + s]))}</code></div>'
            f'<div class="link m14-x" style="--bar:{col}"></div><div class="sk">{paras(sh["Skill: " + s])[0]}</div>'
        )
    n = len(skills)
    hd_skills = paras(sh["Skills heading"])[0].replace("·", "—")
    return (
        f'<div class="m14"><div class="hd m14-in">{paras(sh["Input heading"])[0]}</div><div class="m14-x"></div>'
        f'<div class="hd m14-out">{paras(sh["Output heading"])[0]}</div><div class="m14-x"></div>'
        f'<div class="hd m14-skh">{hd_skills}</div>'
        f'<div class="m14-frames" style="grid-row:2/span {n}">{frames}</div>'
        f'<div class="m14-arr m14-x" style="grid-row:2/span {n}" aria-hidden="true">&#8594;</div>{"".join(rows)}</div>'
        f'<p class="m14t">{"".join(paras(sh["Takeaway"]))}</p>'
    )


# ------------------------------------------------------------------ Slide 8: Robotics training & test-time
def fig8():
    root, media = deck().slide(8)
    pics, heads, caps = [], [], {}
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
            heads.append((y, paras(el)[0]))
        elif nm in ("Real2Sim precision", "Closed-loop control"):
            caps[nm] = paras(el)[0]
    heads.sort()
    pics.sort()
    split = sorted(y for y, _ in heads)[1]
    out = []
    for (hy, head), cap, rows in (
        (heads[0], caps["Real2Sim precision"], [p for p in pics if p[0] < split]),
        (heads[1], caps["Closed-loop control"], [p for p in pics if p[0] >= split]),
    ):
        imgs = []
        for k, (_, _, nm, el) in enumerate(sorted(rows, key=lambda r: r[1])):
            href, ar = pic(el, media, f"m8-{hy % 1000}-{k}.jpg")
            imgs.append(f'<img src="{href}" alt="{escape(nm)}" style="aspect-ratio:{ar:.4f}" loading="lazy">')
        out.append(f'<div class="h8">{head}</div><div class="g8">{"".join(imgs)}</div><p>{cap}</p>')
    return f'<div class="m8">{"".join(out)}</div>'


def build(img_dir):
    """Return {key: (heading, html)} for all Motivation figures."""
    global _img
    _img = Path(img_dir)
    out = {
        "barrel": ("Visual coding and agentic robotics are both bottlenecked by precise perception", fig_barrel()),
        "verify": ("Privileged physical access enables asymmetric verification for perception", fig_verify()),
        "coding": ("Visual coding agents iterate in a perception-gated loop", fig_loop()),
        "robotics": ("Scaling agentic robotics requires physically faithful perception", fig8()),
        "dims": ("10% dimensional errors break downstream robot plans", fig44()),
        "coupled": ("One scene couples every answer, preventing single-query shortcuts", fig15()),
        "skills": ("One scene program jointly evaluates all perception skills", fig14()),
    }
    return out
