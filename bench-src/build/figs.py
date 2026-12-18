"""Motivation and task figures, drawn as inline SVG (rebuilt from the Dec 14 deck, slides 7, 13, 14, 15 and 44)."""
from html import escape as esc

DEFS = """<defs>
<marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="f-ahead"/></marker>
<marker id="ahacc" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="f-aheadacc"/></marker>
<marker id="ahy" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#ffd23f"/></marker>
</defs>"""


def svg(w, h, body, label, cls="fig"):
    return f'<svg viewBox="0 0 {w} {h}" class="{cls}" role="img" aria-label="{esc(label)}">{body}</svg>'


# ------------------------------------------------------------------ slide 7: the shortest stave caps the barrel
def stave():
    hs = [630, 690, 780, 660, 720, 590, 670, 620, 350]
    base, x0, w, g = 236, 70, 26, 7
    H = lambda h: h / 780 * 196
    xe = x0 + len(hs) * (w + g) - g
    out = []
    for i, h in enumerate(hs):
        x = x0 + i * (w + g)
        cls = "f-acc" if i == 2 else ("f-bad" if i == 8 else "f-gray")
        out.append(f'<rect x="{x}" y="{base - H(h):.1f}" width="{w}" height="{H(h):.1f}" rx="3" class="{cls}"/>')
    lvl = base - H(350)
    out.append(f'<rect x="{x0}" y="{lvl:.1f}" width="{xe - x0}" height="{base - lvl:.1f}" class="f-water"/>')
    out.append(f'<line x1="{x0 - 6}" x2="{xe + 6}" y1="{base}" y2="{base}" class="f-axis"/>')
    cx = lambda i: x0 + i * (w + g) + w / 2
    out.append(f'<text x="{cx(2)}" y="{base - H(780) - 8:.1f}" class="ft b" text-anchor="middle">Coding</text>')
    out.append(f'<text x="{cx(8)}" y="{lvl - 8:.1f}" class="ft b" text-anchor="middle">Perception</text>')
    out.append(f'<text x="{(x0 + xe) / 2:.1f}" y="{(lvl + base) / 2 + 5:.1f}" class="ft" text-anchor="middle">what the agent achieves</text>')
    top = base - H(780)
    out.append(f'<path d="M{x0 - 14},{top:.1f} h-6 V{lvl:.1f} h6" class="f-line"/>'
               f'<text x="{x0 - 26}" y="{(top + lvl) / 2:.1f}" class="ft" text-anchor="middle" transform="rotate(-90 {x0 - 26} {(top + lvl) / 2:.1f})">unused coding skill</text>')
    # the agent's loop
    lx, ly = 498, 58
    nodes = [("Write code", "f-node"), ("Render", "f-node"), ("Compare with video", "f-nodebad")]
    for k, (t, c) in enumerate(nodes):
        y = ly + k * 62
        out.append(f'<rect x="{lx - 66}" y="{y - 17}" width="132" height="30" rx="6" class="{c}"/><text x="{lx}" y="{y + 3}" class="ft" text-anchor="middle">{t}</text>')
        if k < 2:
            out.append(f'<line x1="{lx}" x2="{lx}" y1="{y + 14}" y2="{y + 42}" class="f-line" marker-end="url(#ah)"/>')
    out.append(f'<path d="M{lx + 66},{ly + 2 * 62 - 2} h18 V{ly - 2} h-16" class="f-line" fill="none" marker-end="url(#ah)"/>')
    out.append(f'<text x="{lx}" y="{ly + 2 * 62 + 42}" class="ft" text-anchor="middle">perception is the check</text>')
    return svg(600, 250, DEFS + "".join(out), "The shortest stave, perception, caps what a coding agent can build")


# ------------------------------------------------------------------ slide 13: asymmetry of verification
def quadrant():
    x0, x1, y0, y1 = 96, 500, 18, 300
    P = lambda nx, ny: (x0 + nx * (x1 - x0), y0 + ny * (y1 - y0))
    out = [f'<rect x="{P(.5, .5)[0]:.1f}" y="{P(.5, .5)[1]:.1f}" width="{(x1 - x0) / 2:.1f}" height="{(y1 - y0) / 2:.1f}" class="f-zone"/>',
           f'<line x1="{x0}" y1="{y1}" x2="{x1}" y2="{y0}" class="f-diag"/>',
           f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y1}" class="f-axis"/><line x1="{x0}" y1="{y1}" x2="{x1}" y2="{y1}" class="f-axis"/>',
           f'<text x="{x0 - 8}" y="{y0 + 10}" class="ft" text-anchor="end">hard to</text><text x="{x0 - 8}" y="{y0 + 26}" class="ft" text-anchor="end">verify</text>',
           f'<text x="{x0 - 8}" y="{y1 - 18}" class="ft" text-anchor="end">easy to</text><text x="{x0 - 8}" y="{y1 - 2}" class="ft" text-anchor="end">verify</text>',
           f'<text x="{x0}" y="{y1 + 22}" class="ft">easy to generate</text><text x="{x1}" y="{y1 + 22}" class="ft" text-anchor="end">hard to generate</text>']

    def dot(nx, ny, cls="f-dotg"):
        x, y = P(nx, ny)
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" class="{cls}"/>'

    def lab(nx, ny, t, dx=9, dy=4, anchor="start", cls="ft"):
        x, y = P(nx, ny)
        return f'<text x="{x + dx:.1f}" y="{y + dy:.1f}" class="{cls}" text-anchor="{anchor}">{t}</text>'

    def arrow(a, b, cls="f-line", m="ah"):
        (xa, ya), (xb, yb) = P(*a), P(*b)
        return f'<line x1="{xa:.1f}" y1="{ya + 7:.1f}" x2="{xb:.1f}" y2="{yb - 8:.1f}" class="{cls}" marker-end="url(#{m})"/>'

    def lab2(nx, ny, a, b, dy=16, anchor="middle", dx=0, cls="ft"):
        x, y = P(nx, ny)
        return (f'<text x="{x + dx:.1f}" y="{y + dy:.1f}" class="{cls}" text-anchor="{anchor}">{a}</text>'
                f'<text x="{x + dx:.1f}" y="{y + dy + 14:.1f}" class="{cls}" text-anchor="{anchor}">{b}</text>')
    out += [dot(.10, .13), lab(.10, .13, "best diet"),
            dot(.51, .23), lab(.51, .23, "factual essay"),
            dot(.35, .47), lab(.35, .47, "data-processing code", anchor="end", dx=-9),
            arrow((.35, .47), (.35, .80)), dot(.35, .80, "f-dotk"), lab2(.35, .80, "with tests", "(SWE-bench)", dy=20),
            dot(.62, .42), lab(.62, .42, "competition math"),
            arrow((.62, .42), (.62, .80)), dot(.62, .80, "f-dotk"), lab2(.62, .80, "with answer key", "(AIME)", dy=20),
            dot(.12, .80), lab2(.12, .80, "existing perception", "benchmarks", dy=-30, anchor="start", dx=-14),
            dot(.88, .08, "f-dota"), lab(.88, .08, "3D scene from video", anchor="end", dx=-9, cls="ft b acc"),
            arrow((.88, .08), (.88, .80), "f-lineacc", "ahacc"), dot(.88, .80, "f-dota"),
            lab2(.88, .62, "with on-site", "measurements", dy=0, anchor="end", dx=-10, cls="ft b acc")]
    return svg(520, 330, DEFS + "".join(out), "Asymmetry of verification: tasks that are hard to generate but easy to verify")


# ------------------------------------------------------------------ slide 14: one program, every skill
SKILLS = [("cam.data.lens = 26.0", "camera intrinsics", "rarely benchmarked"),
          ("cam.matrix_world = pose[t]", "camera pose", "KITTI odometry"),
          ('table = add("side_table")', "object detection", "COCO"),
          ("table.mesh = top + shelf + 4 legs", "segmentation and shape", "ADE20K"),
          ('plates = add("plate", count=4)', "counting", "TallyQA"),
          ("table.dimensions = (0.90, 0.26, 0.45)", "metric size", "Omni3D"),
          ("table.location = (0.4, 1.9, 0.0)", "depth", "NYUv2, KITTI"),
          ("table.rotation_euler.z = 0.31", "object pose", "BOP"),
          ('table.material = "black wood"', "materials", "MINC"),
          ("bowl.parent = table", "contact and support", "NYUv2 support"),
          ("bowl.frames = range(0, 120)", "tracking", "MOT17, TAO"),
          ("blinds.slat_angle[t] = 75", "state over time", "Ego4D")]


def skills():
    rows = "".join(f'<div class="sk-c"><code>{esc(c)}</code></div><div>{esc(s)}</div><div>{esc(b)}</div>' for c, s, b in SKILLS)
    return f'<div class="skills"><div class="sk-h">scene program</div><div class="sk-h">perception skill</div><div class="sk-h">benchmark that tests it alone</div>{rows}</div>'


# ------------------------------------------------------------------ slide 15: measurements are coupled through one scene
def coupled(img):
    Y = "#ffd23f"

    def pill(x, y, t, anchor="middle"):
        wpx = 15.5 * len(t) + 26
        x0 = x - wpx / 2 if anchor == "middle" else (x if anchor == "start" else x - wpx)
        return (f'<rect x="{x0:.0f}" y="{y - 27}" width="{wpx:.0f}" height="38" rx="8" fill="{Y}"/>'
                f'<text x="{x0 + wpx / 2:.0f}" y="{y + 1}" class="fpill" text-anchor="middle">{t}</text>')

    base = f'<image href="{img}" x="0" y="0" width="720" height="540"/>'
    a = base + f'<line x1="244" y1="400" x2="342" y2="400" stroke="{Y}" stroke-width="5"/><line x1="244" y1="386" x2="244" y2="414" stroke="{Y}" stroke-width="5"/><line x1="342" y1="386" x2="342" y2="414" stroke="{Y}" stroke-width="5"/>' + pill(293, 350, "how far?")
    b = (base + f'<circle cx="174" cy="400" r="70" fill="none" stroke="{Y}" stroke-width="6"/>'
         f'<circle cx="650" cy="88" r="64" fill="none" stroke="{Y}" stroke-width="6"/>'
         f'<line x1="220" y1="345" x2="598" y2="122" stroke="{Y}" stroke-width="5" stroke-dasharray="14 10"/>'
         f'<line x1="247" y1="400" x2="342" y2="400" stroke="{Y}" stroke-width="5"/><line x1="342" y1="386" x2="342" y2="414" stroke="{Y}" stroke-width="5"/>'
         + pill(300, 450, "gap") + pill(470, 200, "height") + pill(176, 520, "size, mass, volume"))
    return (f'<div class="pair"><figure>{svg(720, 540, a, "One question about the onion", "fig ph")}<figcaption>Existing benchmarks: one question at a time</figcaption></figure>'
            f'<figure>{svg(720, 540, b, "Five coupled measurements of the onion", "fig ph")}<figcaption>Ours: every measurement read from one scene</figcaption></figure></div>')


# ------------------------------------------------------------------ slide 44: 10% errors break robot plans
def dims():
    # TV bench, front view (cm): real 178 wide, built 162, both 55 tall
    s = 1.3; cx = 150; floor = 170
    tw, bw, h = 178 * s, 162 * s, 55 * s
    a = [f'<rect x="{cx - bw / 2:.1f}" y="{floor - h:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="2" class="f-built"/>',
         f'<rect x="{cx - tw / 2:.1f}" y="{floor - h:.1f}" width="{tw:.1f}" height="{h:.1f}" class="f-real"/>',
         f'<line x1="10" x2="290" y1="{floor}" y2="{floor}" class="f-axis"/>',
         f'<line x1="{cx - tw / 2:.1f}" x2="{cx + tw / 2:.1f}" y1="{floor - h - 16:.1f}" y2="{floor - h - 16:.1f}" class="f-line" marker-start="url(#ah)" marker-end="url(#ah)"/>',
         f'<text x="{cx}" y="{floor - h - 24:.1f}" class="ft" text-anchor="middle">real 178 cm</text>',
         f'<text x="{cx}" y="{floor - h / 2 + 5:.1f}" class="ft b" text-anchor="middle">built 162 cm</text>',
         f'<text x="{cx - tw / 2 + 5:.1f}" y="{floor + 18}" class="ft bad" text-anchor="middle">8 cm</text><text x="{cx + tw / 2 - 5:.1f}" y="{floor + 18}" class="ft bad" text-anchor="middle">8 cm</text>']
    # round coffee table, side view: real 35 cm tall, built 48 cm
    s2 = 2.2; floor2 = 186; tw2 = 88 * 1.9
    hr, hb = 35 * s2, 48 * s2

    def table(hh, cls):
        top = floor2 - hh
        return (f'<rect x="{cx - tw2 / 2:.1f}" y="{top:.1f}" width="{tw2:.1f}" height="7" class="{cls}"/>'
                f'<rect x="{cx - tw2 / 2 + 12:.1f}" y="{top + 7:.1f}" width="5" height="{hh - 7:.1f}" class="{cls}"/>'
                f'<rect x="{cx + tw2 / 2 - 17:.1f}" y="{top + 7:.1f}" width="5" height="{hh - 7:.1f}" class="{cls}"/>')
    b = [table(hb, "f-built"), table(hr, "f-real"),
         f'<rect x="{cx - 10}" y="{floor2 - hb - 26:.1f}" width="22" height="26" rx="3" class="f-built"/>',
         f'<line x1="10" x2="290" y1="{floor2}" y2="{floor2}" class="f-axis"/>',
         f'<line x1="{cx + tw2 / 2 + 12:.1f}" x2="{cx + tw2 / 2 + 12:.1f}" y1="{floor2 - hb + 1:.1f}" y2="{floor2 - hr - 1:.1f}" class="f-linebad" marker-start="url(#ah)" marker-end="url(#ah)"/>',
         f'<text x="{cx + tw2 / 2 + 18:.1f}" y="{floor2 - (hb + hr) / 2 + 5:.1f}" class="ft bad">13 cm</text>',
         f'<text x="{cx - tw2 / 2 - 6:.1f}" y="{floor2 - hb + 6:.1f}" class="ft" text-anchor="end">built 48</text>',
         f'<text x="{cx - tw2 / 2 - 6:.1f}" y="{floor2 - hr + 10:.1f}" class="ft" text-anchor="end">real 35</text>']
    # yogurt cup, side view, with a gripper opened to the built width: real 6.8 cm, built 9.8 cm
    s3 = 13; floor3 = 178

    def cup(d, hh, cls):
        top, bot = d * s3 / 2, d * s3 * 0.78 / 2
        return f'<path d="M{cx - top:.1f},{floor3 - hh * s3:.1f} L{cx + top:.1f},{floor3 - hh * s3:.1f} L{cx + bot:.1f},{floor3} L{cx - bot:.1f},{floor3} Z" class="{cls}"/>'
    gx = 9.8 * s3 / 2 + 6
    c = [cup(9.8, 7.2, "f-built"), cup(6.8, 5.4, "f-real"),
         f'<line x1="10" x2="290" y1="{floor3}" y2="{floor3}" class="f-axis"/>',
         f'<rect x="{cx - gx - 8:.1f}" y="{floor3 - 96}" width="8" height="66" rx="2" class="f-grip"/><rect x="{cx + gx:.1f}" y="{floor3 - 96}" width="8" height="66" rx="2" class="f-grip"/>',
         f'<path d="M{cx - gx - 4:.1f},{floor3 - 96} V{floor3 - 118} H{cx + gx + 4:.1f} V{floor3 - 96}" class="f-gripline"/>',
         f'<text x="{cx}" y="{floor3 - 126}" class="ft" text-anchor="middle">gripper opened for 9.8 cm</text>',
         f'<text x="{cx}" y="{floor3 + 18}" class="ft" text-anchor="middle">real 6.8 cm, built 9.8 cm</text>']
    panels = [("TV bench", "Claude Opus 5.5", "width −9%: collision checks pass in sim, hit in reality", a),
              ("Coffee table", "GPT-6.2 Astra", "height +37%: placed objects float 13 cm above the real top", b),
              ("Toy yogurt cup", "Claude Opus 5.5", "diameter +44%: the grasp opens to the wrong width", c)]
    figs = "".join(f'<figure>{svg(300, 164, '<g transform="translate(0,-36)">' + DEFS + "".join(p) + "</g>", t)}<figcaption><b>{esc(t)}</b>, {esc(m)}<br>{esc(note)}</figcaption></figure>'
                   for t, m, note, p in panels)
    key = ('<div class="dkey"><span><svg width="26" height="12" aria-hidden="true"><rect x="1" y="1" width="24" height="10" class="f-real"/></svg>real object</span>'
           '<span><svg width="26" height="12" aria-hidden="true"><rect x="1" y="1" width="24" height="10" class="f-built"/></svg>agent\'s reconstruction</span></div>')
    return key + f'<div class="dims">{figs}</div>'


# ------------------------------------------------------------------ scoring levels: measurement, object, scene
def levels():
    objs = [("bench", [1, 0, 1]), ("pot", [1, 1, 1]), ("railing", [0, 1, 0, 1])]
    out, x = [], 18
    for name, ms in objs:
        w = 34 * len(ms) + 18
        ok = all(ms)
        out.append(f'<rect x="{x}" y="34" width="{w}" height="62" rx="8" class="{"f-objok" if ok else "f-objbad"}"/>'
                   f'<text x="{x + w / 2}" y="54" class="ft" text-anchor="middle">{name}</text>')
        for k, m in enumerate(ms):
            cx = x + 26 + 34 * k
            out.append(f'<circle cx="{cx}" cy="76" r="10" class="{"f-mok" if m else "f-mbad"}"/>'
                       f'<text x="{cx}" y="81" class="fmark" text-anchor="middle">{"✓" if m else "✗"}</text>')
        x += w + 14
    out.insert(0, f'<rect x="6" y="6" width="{x - 2}" height="104" rx="10" class="f-scene"/><text x="16" y="24" class="ft b">scene: correct only if every object is</text>')
    W = x + 10
    leg = (f'<text x="{W + 6}" y="40" class="ft"><tspan class="b">measurement</tspan> within ±5% or ±10%</text>'
           f'<text x="{W + 6}" y="66" class="ft"><tspan class="b">object</tspan> all its measurements</text>'
           f'<text x="{W + 6}" y="92" class="ft"><tspan class="b">scene</tspan> all its objects</text>')
    return svg(W + 280, 116, "".join(out) + leg, "Scoring at three levels: measurement, object, scene", "fig lv")
