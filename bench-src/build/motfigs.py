"""Motivation figures, rebuilt as page content from Bryan's slides 7, 13, 44, 15 and 14 (proposal.pptx, Dec 14).

Same elements, wording and colours as the slides, but laid out for the page: running text is HTML at page sizes,
only the drawings (barrel, loop, verification chart, annotated frames) are SVG drawn from the slide's own shapes.
Colours are theme variables (style.css, --d-*) so every figure works in light and dark mode."""
import io
import os
import re
from html import escape
from pathlib import Path

from PIL import Image

import pptx2svg as P

# the Dec 14 deck from the Dec 17 handoff packet; set R2S_PPTX on another machine
PPTX = Path(os.environ.get("R2S_PPTX", "/local1/bryanzhou008/3d/all-data/real2simbench-handoff-2026-12-17/extracted/"
                                       "Real2SimBench-agent-handoff-expanded/presentation/proposal.pptx"))

# slide colour -> theme variable, for text in HTML and for drawings on the page background
INK = {"30363D": "var(--d-ink)", "63717C": "var(--d-muted)", "9AA5AD": "var(--d-faint)", "237F78": "var(--d-teal)",
       "B03A2E": "var(--d-red)", "1D7A4A": "var(--d-green)", "C47F2A": "var(--d-orange)", "3F6FB5": "var(--d-indigo)",
       "C9D0D4": "var(--d-stave)", "6FA3DC": "var(--d-blue)"}
# slide 13 was drawn light-on-dark: its whites are the ink, its dark greys the dim marks
CHART = {"FFFFFF": "var(--d-ink)", "D9D9D9": "var(--d-hi)", "5A5A5A": "var(--d-dim)", "808080": "var(--d-dimtext)",
         "ED33F9": "var(--d-magenta)", "58A65D": "var(--d-green2)"}
# fills behind white labels keep enough contrast in dark mode
FILLS = {**INK, "237F78": "var(--d-tealf)", "B03A2E": "var(--d-redf)", "30363D": "var(--d-ink)"}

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
    """The shape's text as a list of HTML paragraphs: bold, italic and colour kept, sizes left to the page."""
    out = []
    for p in el.findall("p:txBody/a:p", P.NS):
        parts = []
        for r in p:
            tag = r.tag.split("}")[1]
            if tag == "br":
                parts.append("<br>")
            if tag != "r":
                continue
            t = escape(P.q(r, "a:t").text or "")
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
    return "".join(t.text or "" for t in el.iter("{%s}t" % P.A))


def media_href(name):
    dst = _img / ("slide-" + name)
    if not dst.exists():
        im = Image.open(io.BytesIO(deck().z.read("ppt/media/" + name)))
        im.thumbnail((1600, 1600))
        if name.lower().endswith(".png"):
            im.save(dst, optimize=True)                   # re-encoded: no metadata carried over
        else:
            im.convert("RGB").save(dst, quality=86, optimize=True, progressive=True)
    return "img/" + dst.name


def pic(el, media, out_name):
    """The picture exactly as the slide crops it (srcRect), saved for the page; returns (href, w/h)."""
    name = media[P.q(el, "p:blipFill/a:blip").get("{%s}embed" % P.R)]
    im = Image.open(io.BytesIO(deck().z.read("ppt/media/" + name)))
    src = P.q(el, "p:blipFill/a:srcRect")
    l, t, r, b = ((int(src.get(k, "0")) / 100000 for k in "ltrb") if src is not None else (0, 0, 0, 0))
    W, H = im.size
    im = im.crop((round(l * W), round(t * H), round(W - r * W), round(H - b * H)))
    ext = P.q(el, "p:spPr/a:xfrm/a:ext")
    ar = int(ext.get("cx")) / int(ext.get("cy"))
    im = im.resize((min(900, im.width), round(min(900, im.width) / ar)))   # the slide stretches the crop to its frame
    dst = _img / out_name
    if out_name.endswith(".png"):
        im.save(dst, optimize=True)
    else:
        im.convert("RGB").save(dst, quality=86, optimize=True, progressive=True)
    return "img/" + out_name, ar


def drawing(n, view, title, keep, colors, scale, cls="mdraw"):
    return P.Converter(deck(), n, media_href, keep=keep, prefix=f"d{n}{abs(hash(title)) % 997}").svg(
        view, title, cls=cls, colors=colors, scale=scale)   # Arial/Helvetica widths: the labels were sized for them


# ------------------------------------------------------------------ slide 7
def fig7():
    """Slide 7 split in two: the barrel alone, and the visual-coding loop with the bullets and conclusion."""
    sh, _ = shapes(7)
    right = {"Title", "Bullets", "Conclusion"} | {k for k in sh if k.startswith("Loop")}
    barrel = drawing(7, (50, 160, 720, 590), "Barrel: coding is the longest stave, perception the shortest",
                     lambda nm: nm not in right, {**FILLS, "FFFFFF": "#fff"}, 1.12)
    # the loop's own heading becomes the figure heading, so the drawing starts at the pills
    loop = drawing(7, (810, 200, 584, 126), "SoTA visual coding agents work in a loop",
                   lambda nm: nm.startswith("Loop") and nm != "Loop heading", {**FILLS, "FFFFFF": "#fff"}, 1.0)
    bullets = "".join(f"<p>{x}</p>" for x in paras(sh["Bullets"]))
    concl = "<br>".join(paras(sh["Conclusion"]))
    return (f'<div class="m7l">{barrel}</div>',
            f'<div class="m7r">{loop}<div class="m7b">{bullets}</div><p class="m7c">{concl}</p></div>',
            text(sh["Loop heading"]))


# ------------------------------------------------------------------ slide 13
def fig13():
    sh, _ = shapes(13)
    chart = drawing(13, (330, 282, 872, 492), text(sh["Figure title"]),
                    lambda nm: nm not in ("Figure background", "Figure title", "TextBox 3"), CHART, 1.15)
    return f'<div class="m13"><div class="mcap">{escape(text(sh["Figure title"]))}</div>{chart}</div>'


# ------------------------------------------------------------------ slide 44
def fig44():
    sh, media = shapes(44)
    cards = [("TextBox 3", ("Picture 4", "Picture 5"), "TextBox 6", [("TextBox 7", "TextBox 8"), ("TextBox 9", "TextBox 10"), ("TextBox 11", "TextBox 12")], "TextBox 14"),
             ("TextBox 16", ("Picture 17", "Picture 18"), "TextBox 19", [("TextBox 20", "TextBox 21"), ("TextBox 22", "TextBox 23")], "TextBox 25"),
             ("TextBox 27", ("Picture 28", "Picture 29"), "TextBox 30", [("TextBox 31", "TextBox 32"), ("TextBox 33", "TextBox 34")], "TextBox 36")]
    out = []
    for i, (head, pics, model, rows, take) in enumerate(cards):
        imgs = []
        for j, pn in enumerate(pics):
            href, ar = pic(sh[pn], media, f"m44-{i}{'ab'[j]}.jpg")
            imgs.append(f'<img src="{href}" alt="{escape(text(sh[head]))}, {"photo" if j == 0 else "rebuilt model"}" '
                        f'style="aspect-ratio:{ar:.4f}" loading="lazy">')
        rws = "".join(f'<div class="r"><span>{paras(sh[a])[0]}</span><span>{paras(sh[b])[0]}</span></div>' for a, b in rows)
        out.append(f'<div class="c"><div class="h">{paras(sh[head])[0]}</div><div class="ims">{"".join(imgs)}</div>'
                   f'<div class="mod">{paras(sh[model])[0]}</div>{rws}<div class="t">{paras(sh[take])[0]}</div></div>')
    return f'<div class="m44">{"".join(out)}</div>'


# ------------------------------------------------------------------ slide 15
def fig15():
    sh, media = shapes(15)
    left = "".join(f"<p>{x}</p>" for x in paras(sh["TextBox 3"]))
    panels = []
    for k in (1, 2):
        href, ar = pic(sh[f"Panel {k} image"], media, f"m15-{k}.jpg")
        panels.append(f'<figure><div class="lab">{paras(sh[f"Panel {k} label"])[0]}</div>'
                      f'<img src="{href}" alt="{escape(text(sh[f"Panel {k} label"]))}" style="aspect-ratio:{ar:.4f}" loading="lazy"></figure>')
    return f'<div class="m15"><div class="txt">{left}</div><div class="pan">{"".join(panels)}</div></div>'


# ------------------------------------------------------------------ slide 14
def fig14():
    sh, _ = shapes(14)
    frames = "".join(
        drawing(14, (48.24, 205.2 + 169.92 * k, 288, 162), f"Video frame {k + 1} with object boxes",
                lambda nm, k=k: nm == f"Video frame {k + 1}" or nm.startswith(f"Frame {k + 1} "), {}, 1.0, cls="mframe")
        for k in range(3))
    skills = [k[len("Skill: "):] for k in sh if k.startswith("Skill: ")]
    rows = []
    for i, s in enumerate(skills):
        edge = " first" if i == 0 else (" last" if i == len(skills) - 1 else "")
        bar = P.color(P.q(sh["Bar: " + s], "p:spPr/a:solidFill"))[0].lstrip("#").upper()
        col = INK.get(bar, "var(--d-teal)")
        rows.append(f'<div class="code{edge}" style="--bar:{col}"><code>{escape(text(sh["Code: " + s]))}</code></div>'
                    f'<div class="link m14-x" style="--bar:{col}"></div><div class="sk">{paras(sh["Skill: " + s])[0]}</div>')
    n = len(skills)
    return (f'<div class="m14"><div class="hd m14-in">{paras(sh["Input heading"])[0]}</div><div class="m14-x"></div>'
            f'<div class="hd">{paras(sh["Output heading"])[0]}</div><div class="m14-x"></div>'
            f'<div class="hd">{paras(sh["Skills heading"])[0]}</div>'
            f'<div class="m14-frames" style="grid-row:2/span {n}">{frames}</div>'
            f'<div class="m14-arr m14-x" style="grid-row:2/span {n}" aria-hidden="true">&#8594;</div>{"".join(rows)}</div>'
            f'<p class="m14t">{"".join(paras(sh["Takeaway"]))}</p>')


# ------------------------------------------------------------------ slide 8
def fig8():
    """Training time and test time, as on the slide: a heading, four photos, one sentence each."""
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
    split = sorted(y for y, _ in heads)[1]                 # photos above the second heading belong to the first
    out = []
    for (hy, head), cap, rows in ((heads[0], caps["Real2Sim precision"], [p for p in pics if p[0] < split]),
                                  (heads[1], caps["Closed-loop control"], [p for p in pics if p[0] >= split])):
        imgs = []
        for k, (_, _, nm, el) in enumerate(sorted(rows, key=lambda r: r[1])):
            href, ar = pic(el, media, f"m8-{hy % 1000}-{k}.jpg")
            imgs.append(f'<img src="{href}" alt="{escape(nm)}" style="aspect-ratio:{ar:.4f}" loading="lazy">')
        out.append(f'<div class="h8">{head}</div><div class="g8">{"".join(imgs)}</div><p>{cap}</p>')
    return f'<div class="m8">{"".join(out)}</div>'


def build(img_dir):
    """{key: (heading, html)} for the motivation figures; each heading is the slide's own title."""
    global _img
    _img = Path(img_dir)
    barrel, loop, loop_head = fig7()
    out = {"barrel": ("Visual coding and agentic robotics are both bottlenecked by precise perception", barrel),  # Bryan, 2026-12-17
           "coding": (loop_head, loop)}
    figs = {"robotics": (8, "Title", fig8), "verify": (13, "TextBox 3", fig13),
            "dims": (44, "Title", fig44), "coupled": (15, "Title", fig15), "skills": (14, "Title", fig14)}
    for key, (n, title_shape, f) in figs.items():
        sh, _ = shapes(n)
        out[key] = (text(sh[title_shape]), f())
    return out
