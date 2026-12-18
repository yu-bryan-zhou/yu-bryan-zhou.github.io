"""Turn shapes from Bryan's Dec 14 deck (proposal.pptx) into inline SVG, keeping the slide's own geometry,
colours and text. Coordinates are in points (1 pt = 12700 EMU); the slide is 1440 x 810 pt.

Supported: groups, rect, roundRect, round2SameRect, ellipse, arc, teardrop, rightArrow, line connectors
(dash, triangle ends), pictures (by file name), text boxes (insets, anchor, wrap, vert270, line spacing,
bold/italic/colour/size). That covers every shape on the slides this site uses.
"""
import math
import re
import zipfile
from html import escape
from xml.etree import ElementTree as ET

A = "http://schemas.openxmlformats.org/drawingml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS = {"a": A, "p": P, "r": R}
EMU = 12700.0
FONT = "'Helvetica Neue',Helvetica,Arial,'Nimbus Sans','Liberation Sans',sans-serif"


def q(el, path):
    return el.find(path, NS)


class Deck:
    def __init__(self, path):
        self.z = zipfile.ZipFile(path)
        pres = self.z.read("ppt/presentation.xml").decode()
        rels = self.z.read("ppt/_rels/presentation.xml.rels").decode()
        rid = {re.search(r'Id="([^"]+)"', m).group(1): re.search(r'Target="([^"]+)"', m).group(1)
               for m in re.findall(r"<Relationship [^>]*>", rels)}
        self.order = [rid[r] for r in re.findall(r'<p:sldId [^>]*r:id="(rId\d+)"', pres)]

    def slide(self, n):
        part = "ppt/" + self.order[n - 1]
        root = ET.fromstring(self.z.read(part))
        rels_part = part.replace("slides/", "slides/_rels/") + ".rels"
        rels = self.z.read(rels_part).decode()
        media = {re.search(r'Id="([^"]+)"', m).group(1): re.search(r'Target="([^"]+)"', m).group(1).split("/")[-1]
                 for m in re.findall(r"<Relationship [^>]*>", rels)}
        return root, media


# ------------------------------------------------------------------ colours and lines
COLORS = {}      # slide hex (upper case, no #) -> css colour, e.g. a theme variable; set by Converter.svg
SCALE = [1.0]    # text size factor, set by Converter.svg


def color(el):
    """(css colour, opacity) of a solidFill-like element, or None."""
    if el is None:
        return None
    c = q(el, "a:srgbClr")
    if c is None:
        return None
    alpha = q(c, "a:alpha")
    hx = c.get("val").upper()
    return COLORS.get(hx, "#" + hx), (int(alpha.get("val")) / 100000 if alpha is not None else 1.0)


def fill_of(sppr):
    if sppr is None or q(sppr, "a:noFill") is not None:
        return None
    return color(q(sppr, "a:solidFill"))


def line_of(sppr):
    ln = q(sppr, "a:ln") if sppr is not None else None
    if ln is None or q(ln, "a:noFill") is not None:
        return None
    c = color(q(ln, "a:solidFill"))
    if c is None:
        return None
    w = int(ln.get("w", "9525")) / EMU
    dash = q(ln, "a:prstDash")
    dash = dash.get("val") if dash is not None else "solid"
    ends = {}
    for k in ("headEnd", "tailEnd"):
        e = q(ln, "a:" + k)
        if e is not None and e.get("type", "none") != "none":
            ends[k] = (e.get("type"), e.get("w", "med"), e.get("len", "med"))
    return {"color": c[0], "op": c[1], "w": w, "dash": dash, "ends": ends}


DASH = {"solid": None, "dash": (4, 3), "sysDash": (3, 1), "sysDot": (1, 1), "lgDash": (8, 3), "dashDot": (4, 3, 1, 3)}
END = {"sm": 2.0, "med": 3.0, "lg": 5.0}


def stroke_css(ln):
    s = f'stroke:{ln["color"]};stroke-width:{ln["w"]:.2f}px'
    if ln["op"] < 1:
        s += f';stroke-opacity:{ln["op"]:.2f}'
    d = DASH.get(ln["dash"])
    if d:
        s += f';stroke-dasharray:{" ".join(f"{v * ln["w"]:.2f}" for v in d)}'
    return s


def fill_css(f):
    if f is None:
        return "fill:none"
    s = f"fill:{f[0]}"
    if f[1] < 1:
        s += f";fill-opacity:{f[1]:.2f}"
    return s


def paint(f, ln):
    """style attribute for a shape: colours are css (they may be theme variables)."""
    return f' style="{fill_css(f)}{";" + stroke_css(ln) if ln else ""}"'


# ------------------------------------------------------------------ geometry (local box 0..w, 0..h)
def adj(geom, name, default):
    for gd in geom.findall("a:avLst/a:gd", NS):
        if gd.get("name") == name:
            return int(gd.get("fmla").split()[1])
    return default


def ell_pt(cx, cy, rx, ry, ang):
    t = math.atan2(rx * math.sin(ang), ry * math.cos(ang))
    return cx + rx * math.cos(t), cy + ry * math.sin(t)


def geom_path(prst, geom, w, h):
    ss = min(w, h)
    if prst == "rect":
        return f"M0 0H{w:.2f}V{h:.2f}H0Z"
    if prst == "roundRect":
        r = ss * adj(geom, "adj", 16667) / 100000
        return (f"M{r:.2f} 0H{w - r:.2f}A{r:.2f} {r:.2f} 0 0 1 {w:.2f} {r:.2f}V{h - r:.2f}A{r:.2f} {r:.2f} 0 0 1 {w - r:.2f} {h:.2f}"
                f"H{r:.2f}A{r:.2f} {r:.2f} 0 0 1 0 {h - r:.2f}V{r:.2f}A{r:.2f} {r:.2f} 0 0 1 {r:.2f} 0Z")
    if prst == "round2SameRect":
        r1 = ss * adj(geom, "adj1", 16667) / 100000
        r2 = ss * adj(geom, "adj2", 0) / 100000
        return (f"M{r1:.2f} 0H{w - r1:.2f}A{r1:.2f} {r1:.2f} 0 0 1 {w:.2f} {r1:.2f}V{h - r2:.2f}"
                + (f"A{r2:.2f} {r2:.2f} 0 0 1 {w - r2:.2f} {h:.2f}" if r2 else "")
                + f"H{r2:.2f}" + (f"A{r2:.2f} {r2:.2f} 0 0 1 0 {h - r2:.2f}" if r2 else "")
                + f"V{r1:.2f}A{r1:.2f} {r1:.2f} 0 0 1 {r1:.2f} 0Z")
    if prst == "ellipse":
        return (f"M0 {h / 2:.2f}A{w / 2:.2f} {h / 2:.2f} 0 1 1 {w:.2f} {h / 2:.2f}"
                f"A{w / 2:.2f} {h / 2:.2f} 0 1 1 0 {h / 2:.2f}Z")
    if prst == "arc":
        st = math.radians(adj(geom, "adj1", 16200000) / 60000)
        en = math.radians(adj(geom, "adj2", 0) / 60000)
        sw = (en - st) % (2 * math.pi)
        x0, y0 = ell_pt(w / 2, h / 2, w / 2, h / 2, st)
        x1, y1 = ell_pt(w / 2, h / 2, w / 2, h / 2, en)
        return f"M{x0:.2f} {y0:.2f}A{w / 2:.2f} {h / 2:.2f} 0 {1 if sw > math.pi else 0} 1 {x1:.2f} {y1:.2f}"
    if prst == "teardrop":
        a = adj(geom, "adj", 100000) / 100000
        dx = w / 2 * a
        dy = h / 2 * a
        x2, y2 = w / 2 + dx, h / 2 - dy
        x1, y1 = (w / 2 + x2) / 2, (h / 2 + y2) / 2
        return (f"M0 {h / 2:.2f}A{w / 2:.2f} {h / 2:.2f} 0 0 1 {w / 2:.2f} 0Q{x1:.2f} 0 {x2:.2f} {y2:.2f}"
                f"Q{w:.2f} {y1:.2f} {w:.2f} {h / 2:.2f}A{w / 2:.2f} {h / 2:.2f} 0 0 1 {w / 2:.2f} {h:.2f}"
                f"A{w / 2:.2f} {h / 2:.2f} 0 0 1 0 {h / 2:.2f}Z")
    if prst == "rightArrow":
        a1 = adj(geom, "adj1", 50000) / 100000
        a2 = adj(geom, "adj2", 50000) / 100000
        y0, y1 = h / 2 - h * a1 / 2, h / 2 + h * a1 / 2
        xh = w - ss * a2
        return f"M0 {y0:.2f}H{xh:.2f}V0L{w:.2f} {h / 2:.2f}L{xh:.2f} {h:.2f}V{y1:.2f}H0Z"
    if prst in ("upArrow", "downArrow", "leftArrow"):
        a1 = adj(geom, "adj1", 50000) / 100000
        a2 = adj(geom, "adj2", 50000) / 100000
        if prst == "leftArrow":
            y0, y1 = h / 2 - h * a1 / 2, h / 2 + h * a1 / 2
            xh = ss * a2
            return f"M{w:.2f} {y0:.2f}H{xh:.2f}V0L0 {h / 2:.2f}L{xh:.2f} {h:.2f}V{y1:.2f}H{w:.2f}Z"
        x0, x1 = w / 2 - w * a1 / 2, w / 2 + w * a1 / 2
        yh = ss * a2
        if prst == "upArrow":
            return f"M{x0:.2f} {h:.2f}V{yh:.2f}H0L{w / 2:.2f} 0L{w:.2f} {yh:.2f}H{x1:.2f}V{h:.2f}Z"
        return f"M{x0:.2f} 0V{h - yh:.2f}H0L{w / 2:.2f} {h:.2f}L{w:.2f} {h - yh:.2f}H{x1:.2f}V0Z"
    raise ValueError("unsupported shape " + prst)


# ------------------------------------------------------------------ text
def run_css(rpr, default_sz=18.0):
    css = []
    sz = default_sz
    if rpr is not None:
        if rpr.get("sz"):
            sz = int(rpr.get("sz")) / 100
        if rpr.get("b") == "1":
            css.append("font-weight:700")
        if rpr.get("i") == "1":
            css.append("font-style:italic")
        c = color(q(rpr, "a:solidFill"))
        if c:
            css.append(f"color:{c[0]}")
        lat = q(rpr, "a:latin")
        if lat is not None and lat.get("typeface") in ("Menlo", "Courier New", "Consolas", "Monaco", "Courier"):
            css.append("font-family:Menlo,Consolas,'Courier New',monospace")
    css.append(f"font-size:{sz * SCALE[0]:.2f}px")
    return ";".join(css), sz


def text_html(txbody, override=None):
    paras = []
    for p in txbody.findall("a:p", NS):
        ppr = q(p, "a:pPr")
        algn = (ppr.get("algn") if ppr is not None else None) or "l"
        css = [f"text-align:{ {'l': 'left', 'ctr': 'center', 'r': 'right', 'just': 'justify'}.get(algn, 'left') }"]
        lh = None
        if ppr is not None:
            ls = q(ppr, "a:lnSpc/a:spcPts")
            lp = q(ppr, "a:lnSpc/a:spcPct")
            if ls is not None:
                lh = f"{int(ls.get('val')) / 100 * SCALE[0]:.2f}px"
            elif lp is not None:
                lh = f"{1.2 * int(lp.get('val')) / 100000:.3f}"
            for k, prop in (("spcBef", "margin-top"), ("spcAft", "margin-bottom")):
                sp = q(ppr, f"a:{k}/a:spcPts")
                if sp is not None and int(sp.get("val")):
                    css.append(f"{prop}:{int(sp.get('val')) / 100 * SCALE[0]:.2f}px")
        css.append(f"line-height:{lh or '1.2'}")
        runs, sizes = [], []
        for r in p:
            tag = r.tag.split("}")[1]
            if tag == "r":
                rc, sz = run_css(q(r, "a:rPr"))
                sizes.append(sz)
                runs.append(f'<span style="{rc}">{escape(q(r, "a:t").text or "")}</span>')
            elif tag == "br":
                runs.append("<br>")
        if not runs:
            rc, sz = run_css(q(p, "a:endParaRPr"))
            runs.append(f'<span style="{rc}">&#8203;</span>')
        paras.append((css, "".join(runs)))
    if override is not None:
        paras = override(paras)
    return paras


class Converter:
    def __init__(self, deck, slide_no, media_href, skip=(), text_override=None, move=None, nowrap=(), prefix=None, keep=None):
        self.root, self.media = deck.slide(slide_no)
        self.prefix = prefix or f"s{slide_no}"
        self.move = move or {}                # shape name -> (dx, dy) in points
        self.nowrap = set(nowrap)             # shape names whose text must stay on one line
        self.media_href = media_href          # file name in the pptx -> href on the page
        self.skip = set(skip)
        self.keep = keep                      # optional test on a shape name: draw only the shapes it accepts
        self.text_override = text_override or {}
        self.markers = {}
        self.out = []

    # ---------------------------------------------------------------- markers
    def marker(self, kind, w, ln, col):
        key = (kind, w, ln, col)
        if key not in self.markers:
            mid = f"{self.prefix}m{len(self.markers)}"
            mw, ml = END[w], END[ln]
            self.markers[key] = (mid, f'<marker id="{mid}" viewBox="0 0 {ml} {mw}" refX="{ml}" refY="{mw / 2}" '
                                      f'markerWidth="{ml}" markerHeight="{mw}" orient="auto-start-reverse" markerUnits="strokeWidth">'
                                      f'<path d="M0 0L{ml} {mw / 2}L0 {mw}Z" style="fill:{col}"/></marker>')
        return self.markers[key][0]

    # ---------------------------------------------------------------- shapes
    def xform(self, xf):
        off, ext = q(xf, "a:off"), q(xf, "a:ext")
        x, y = int(off.get("x")) / EMU, int(off.get("y")) / EMU
        w, h = int(ext.get("cx")) / EMU, int(ext.get("cy")) / EMU
        t = f"translate({x:.2f} {y:.2f})"
        rot = int(xf.get("rot", "0")) / 60000
        if rot:
            t += f" rotate({rot:.2f} {w / 2:.2f} {h / 2:.2f})"
        if xf.get("flipH") == "1":
            t += f" translate({w:.2f} 0) scale(-1 1)"
        if xf.get("flipV") == "1":
            t += f" translate(0 {h:.2f}) scale(1 -1)"
        return t, w, h, rot, xf.get("flipH") == "1", xf.get("flipV") == "1"

    def name(self, el):
        return q(el, "./*/p:cNvPr").get("name")

    def walk(self, tree):
        for el in tree:
            tag = el.tag.split("}")[1]
            if tag not in ("sp", "cxnSp", "pic", "grpSp"):
                continue
            nm = self.name(el)
            if nm in self.skip or (self.keep and tag != "grpSp" and not self.keep(nm)):
                continue
            if nm in self.move:
                self.out.append(f'<g transform="translate({self.move[nm][0]} {self.move[nm][1]})">')
            getattr(self, "do_" + tag)(el)
            if nm in self.move:
                self.out.append("</g>")

    def do_grpSp(self, el):
        xf = q(el, "p:grpSpPr/a:xfrm")
        off, ext, co, ce = q(xf, "a:off"), q(xf, "a:ext"), q(xf, "a:chOff"), q(xf, "a:chExt")
        sx = int(ext.get("cx")) / int(ce.get("cx"))
        sy = int(ext.get("cy")) / int(ce.get("cy"))
        self.out.append(f'<g transform="translate({int(off.get("x")) / EMU:.2f} {int(off.get("y")) / EMU:.2f}) scale({sx:.5f} {sy:.5f}) '
                        f'translate({-int(co.get("x")) / EMU:.2f} {-int(co.get("y")) / EMU:.2f})">')
        self.walk(el)
        self.out.append("</g>")

    def do_pic(self, el):
        t, w, h, *_ = self.xform(q(el, "p:spPr/a:xfrm"))
        rid = q(el, "p:blipFill/a:blip").get(f"{{{R}}}embed")
        href = self.media_href(self.media[rid])
        src = q(el, "p:blipFill/a:srcRect")
        if src is not None and any(src.get(k) for k in "ltrb"):
            # srcRect crops the picture; show the cropped part stretched to the frame
            l, tp, r, b = (int(src.get(k, "0")) / 100000 for k in "ltrb")
            fw, fh = w / (1 - l - r), h / (1 - tp - b)
            cid = f"{self.prefix}c{len(self.out)}"
            self.out.append(f'<g transform="{t}"><clipPath id="{cid}"><rect width="{w:.2f}" height="{h:.2f}"/></clipPath>'
                            f'<image href="{href}" x="{-l * fw:.2f}" y="{-tp * fh:.2f}" width="{fw:.2f}" height="{fh:.2f}" '
                            f'preserveAspectRatio="none" clip-path="url(#{cid})"/></g>')
            return
        self.out.append(f'<image transform="{t}" href="{href}" width="{w:.2f}" height="{h:.2f}" preserveAspectRatio="none"/>')
        ln = line_of(q(el, "p:spPr"))
        if ln:
            self.out.append(f'<rect transform="{t}" width="{w:.2f}" height="{h:.2f}"{paint(None, ln)}/>')

    def do_cxnSp(self, el):
        sppr = q(el, "p:spPr")
        t, w, h, *_ = self.xform(q(sppr, "a:xfrm"))
        ln = line_of(sppr)
        if not ln:
            return
        x0, y0, x1, y1 = 0.0, 0.0, w, h
        L = math.hypot(w, h) or 1
        ux, uy = w / L, h / L
        marks = ""
        # PowerPoint ends the line under the arrowhead; shorten it so its butt end does not show past the tip
        if "headEnd" in ln["ends"]:
            k, ww, ll = ln["ends"]["headEnd"]
            x0, y0 = ux * END[ll] * ln["w"] * 0.8, uy * END[ll] * ln["w"] * 0.8
            marks += f' marker-start="url(#{self.marker(k, ww, ll, ln["color"])})"'
        if "tailEnd" in ln["ends"]:
            k, ww, ll = ln["ends"]["tailEnd"]
            x1, y1 = w - ux * END[ll] * ln["w"] * 0.8, h - uy * END[ll] * ln["w"] * 0.8
            marks += f' marker-end="url(#{self.marker(k, ww, ll, ln["color"])})"'
        self.out.append(f'<path transform="{t}" d="M{x0:.2f} {y0:.2f}L{x1:.2f} {y1:.2f}"{paint(None, ln)}/>')
        if marks:
            self.out.append(f'<path transform="{t}" d="M0 0L{w:.2f} {h:.2f}" style="fill:none;stroke:none;stroke-width:{ln["w"]:.2f}px"{marks}/>')

    def do_sp(self, el):
        sppr = q(el, "p:spPr")
        xf = q(sppr, "a:xfrm")
        if xf is None:
            return
        t, w, h, rot, fh, fv = self.xform(xf)
        geom = q(sppr, "a:prstGeom")
        prst = geom.get("prst") if geom is not None else "rect"
        f, ln = fill_of(sppr), line_of(sppr)
        if f or ln:
            self.out.append(f'<path transform="{t}" d="{geom_path(prst, geom, w, h)}"{paint(f, ln)}/>')
        tb = q(el, "p:txBody")
        if tb is None:
            return
        if not "".join((x.text or "") for x in tb.iter(f"{{{A}}}t")).strip():
            return
        self.text(el, tb, w, h, xf)

    def text(self, el, tb, w, h, xf):
        bp = q(tb, "a:bodyPr")
        ins = [int(bp.get(k, d)) / EMU for k, d in (("lIns", "91440"), ("tIns", "45720"), ("rIns", "91440"), ("bIns", "45720"))]
        anchor = {"t": "flex-start", "ctr": "center", "b": "flex-end"}[bp.get("anchor", "t")]
        nowrap = bp.get("wrap") == "none" or self.name(el) in self.nowrap
        vert = bp.get("vert") in ("vert270", "vert")
        name = self.name(el)
        paras = text_html(tb, self.text_override.get(name))
        bw, bh = (h, w) if vert else (w, h)
        items = []
        for css, inner in paras:
            st = ";".join(css)
            if nowrap:
                al = {"left": "flex-start", "center": "center", "right": "flex-end"}.get(re.search(r"text-align:(\w+)", st).group(1), "flex-start")
                st += f";white-space:nowrap;width:max-content;align-self:{al}"
            items.append(f'<div style="{st}">{inner}</div>')
        off = q(xf, "a:off")
        x, y = int(off.get("x")) / EMU, int(off.get("y")) / EMU
        tr = f"translate({x:.2f} {y:.2f})"
        if int(xf.get("rot", "0")):
            tr += f" rotate({int(xf.get('rot')) / 60000:.2f} {w / 2:.2f} {h / 2:.2f})"
        if vert:
            ang = -90 if bp.get("vert") == "vert270" else 90
            tr += f" translate({w / 2:.2f} {h / 2:.2f}) rotate({ang}) translate({-bw / 2:.2f} {-bh / 2:.2f})"
        self.out.append(
            f'<foreignObject transform="{tr}" width="{bw:.2f}" height="{bh:.2f}" overflow="visible">'
            f'<div xmlns="http://www.w3.org/1999/xhtml" class="ppt-t" style="box-sizing:border-box;width:{bw:.2f}px;height:{bh:.2f}px;'
            f'padding:{ins[1]:.2f}px {ins[2]:.2f}px {ins[3]:.2f}px {ins[0]:.2f}px;display:flex;flex-direction:column;justify-content:{anchor}">'
            + "".join(items) + "</div></foreignObject>")

    def svg(self, view, title, cls="deckfig", colors=None, scale=1.0, width=None, font=FONT):
        COLORS.clear()
        COLORS.update(colors or {})
        SCALE[0] = scale
        tree = q(self.root, ".//p:spTree")
        self.walk(tree)
        COLORS.clear()
        SCALE[0] = 1.0
        x, y, w, h = view
        defs = "".join(m[1] for m in self.markers.values())
        size = f'width="{width}" ' if width else ""
        return (f'<svg class="{cls}" {size}viewBox="{x} {y} {w} {h}" role="img" aria-label="{escape(title)}" '
                f'style="font-family:{font}"><defs>{defs}</defs>{"".join(self.out)}</svg>')
