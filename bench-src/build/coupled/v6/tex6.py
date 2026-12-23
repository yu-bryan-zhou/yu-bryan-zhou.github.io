"""Make the image textures. conda python tex6.py [names]   (Chromium for type, numpy for wood)"""
import sys, json, math, base64, re, numpy as np
from pathlib import Path
from PIL import Image, ImageFilter, ImageDraw
Image.MAX_IMAGE_PIXELS = None; H = Path(__file__).resolve().parent; A, G = H / "assets", H / "assets/gen"; sys.path.insert(0, str(H))
import layout6 as L
want = sys.argv[1:] or ["keys", "screen", "phone", "spines", "box"]
FACE = "".join(f"@font-face{{font-family:'{n}';src:url('file://{A}/fonts/{f}.ttf');font-weight:100 900}}" for n, f in
               dict(Inter="Inter", Mono="JetBrainsMono", Garamond="EBGaramond", Caslon="LibreCaslonDisplay", Josefin="JosefinSans", Playfair="PlayfairDisplay", Oswald="Oswald").items())
def shot(html, w, h, scale, out, transparent=False):
    from playwright.sync_api import sync_playwright
    p = G / "_t.html"; p.write_text(f"<!doctype html><meta charset=utf8><style>{FACE}*{{box-sizing:border-box;margin:0;padding:0}}body{{width:{w}px;height:{h}px;overflow:hidden}}</style>{html}")
    with sync_playwright() as pw:
        b = pw.chromium.launch(); g = b.new_page(viewport=dict(width=w, height=h), device_scale_factor=scale); g.goto(f"file://{p}"); g.evaluate("document.fonts.ready"); g.wait_for_timeout(250)
        g.screenshot(path=str(out), omit_background=transparent); b.close()
    p.unlink(); print(out.name, Image.open(out).size)

if "keys" in want:                                   # 10 css px = 1 mm
    K = 10; q = []
    for cx, cy, w, h, t in L.KEYS:
        x, y = (cx - w / 2 + L.KW / 2) * K, (L.KD / 2 - cy - h / 2) * K; c = ""
        if t in ("up", "down", "left", "right"): c = f"<svg width=20 height=20 viewBox='-10 -10 20 20' style='transform:rotate({dict(up=0,right=90,down=180,left=270)[t]}deg)'><path d='M0-7L7 6H-7Z' fill='#e4e6ea'/></svg>"; s = "display:flex;align-items:center;justify-content:center"
        elif re.fullmatch(r"F\d+", t): c = t; s = "display:flex;align-items:flex-end;justify-content:center;font-size:21px;font-weight:500;padding-bottom:20px"
        elif len(t) == 1: c = t; s = "display:flex;align-items:center;justify-content:center;font-size:44px;font-weight:400"
        elif len(t) == 2 and not t.isalpha(): c = "".join(f"<div>{k.replace('<','&lt;')}</div>" for k in t); s = "display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:35px;line-height:46px;font-weight:400"
        else:
            right = cx > 0 and t in ("delete", "return", "shift"); s = f"display:flex;align-items:flex-end;justify-content:{'flex-end' if right else 'flex-start'};font-size:25px;font-weight:450;padding:0 14px 12px"; c = t
        q.append(f"<div style='position:absolute;left:{x:.1f}px;top:{y:.1f}px;width:{w*K:.1f}px;height:{h*K:.1f}px;color:#e4e6ea;{s}'>{c}</div>")
    shot(f"<body style='background:#0f1012;font-family:Inter;letter-spacing:.2px'>{''.join(q)}", round(L.KW * K), round(L.KD * K), 2, G / "keys.png")

if "screen" in want:
    code = '''import numpy as np
from scene import Scene, Box, Laptop, Phone, Bottle, Lamp

def build(video):
    """Reconstruct the desk at metric scale."""
    cam = solve_camera(video, fps=30)
    desk = fit_plane(cam.points)
    s = Scene(desk, units="mm")

    s.add(Laptop(304, 212, open_deg=111), at=(-146, 20), yaw=11)
    s.add(Phone(74, 152, 7.8), at=(67, -150), yaw=-9)
    s.add(Bottle(radius=38, height=273), at=(62, 262))
    s.add(Lamp(base_radius=62), at=(452, 250))

    box = Box(width=200, depth=140, height=100)
    s.add(box, at=(208, 92), yaw=9)
    return s

def residuals(s, queries, tol=0.10):
    r = np.array([s.measure(q) / q.truth - 1 for q in queries])
    return r, np.abs(r) <= tol

if __name__ == "__main__":
    s = build("desk.mp4")
    r, ok = residuals(s, load_queries("desk.json"))
    print(f"{ok.sum()} of {ok.size} satisfied")'''.split("\n")
    KW = {"import", "from", "def", "return", "for", "in", "if", "as"}; rows = []
    for i, l in enumerate(code):
        o = ""
        for m in re.finditer(r'f?"[^"]*"+|\w+|\s+|.', l):
            t = m[0]; nx = l[m.end():m.end() + 1]
            c = "#c792ea" if t in KW else "#a5d6a7" if t.lstrip("f")[:1] == '"' else "#f2b482" if t[0].isdigit() else "#82b1ff" if re.match(r"\w+$", t) and nx == "(" else "#d5dae3"
            o += f"<span style='color:{c}'>{t.replace('<','&lt;').replace(' ','&nbsp;')}</span>"
        rows.append(f"<div style='height:27px;line-height:27px;white-space:nowrap;{'background:#2a2e37' if i == 14 else ''}'><span style='display:inline-block;width:44px;margin-right:18px;text-align:right;color:#5d6472'>{i+1}</span>{o}</div>")
    vals = [("box width", "200 mm"), ("to laptop", "107 mm"), ("to phone", "88 mm"), ("to notebook", "94 mm"), ("to pen", "165 mm"), ("to bottle", "84 mm"), ("to lamp base", "111 mm"), ("to books", "93 mm"), ("box volume", "2.80 L")]
    tab = "".join(f"<div style='display:flex;height:34px;align-items:center;border-bottom:1px solid #2b2f38'><span style='flex:1;color:#aeb5c2'>{a}</span><span style='color:#eef1f6;font-weight:600;width:110px;text-align:right'>{b}</span><span style='width:44px;text-align:right;color:#4fd08a'>&#10003;</span></div>" for a, b in vals)
    v = G / "viewport.png"; bg = f"url(file://{v}) center/cover" if v.exists() else "linear-gradient(#5a5f69,#33363d)"
    tree = "".join(f"<div style='height:28px;line-height:28px;padding-left:{16+14*d}px;color:{'#e8ecf3' if n=='scene.py' else '#98a0ae'};background:{'#2a2e37' if n=='scene.py' else 'none'}'>{n}</div>" for d, n in
                   ((0, "desk"), (1, "desk.json"), (1, "desk.mp4"), (0, "src"), (1, "camera.py"), (1, "measure.py"), (1, "objects.py"), (1, "scene.py"), (0, "renders"), (1, "front.png"), (1, "top.png"), (0, "tests"), (1, "test_box.py")))
    ico = "".join(f"<svg width=22 height=22 viewBox='0 0 24 24' style='margin:13px 0' fill=none stroke='{c}' stroke-width=1.7>{p}</svg>" for c, p in
                  (("#dfe4ec", "<path d='M8 3h9l4 4v11H8zM4 7v14h12'/>"), ("#7d8594", "<circle cx=10 cy=10 r=6 /><path d='M15 15l6 6'/>"), ("#7d8594", "<circle cx=6 cy=6 r=2.5 /><circle cx=6 cy=18 r=2.5 /><circle cx=18 cy=9 r=2.5 /><path d='M6 9v6M18 12c0 4-8 2-11 4'/>"), ("#7d8594", "<path d='M12 3l8 4.5v9L12 21l-8-4.5v-9zM4 7.5l8 4.5 8-4.5M12 12v9'/>")))
    shot(f"""<body style='background:#1d2026;font:17px Inter;color:#cdd3dd'><div style='display:flex;height:100%;flex-direction:column'>
<div style='height:38px;background:#15171c;display:flex;align-items:center;justify-content:center;font-size:15px;color:#8f97a5'>desk reconstruction</div>
<div style='flex:1;display:flex;min-height:0'><div style='width:52px;background:#181a20;display:flex;flex-direction:column;align-items:center;padding-top:4px'>{ico}</div>
<div style='width:176px;background:#1a1d23;font-size:16px;padding-top:12px'>{tree}</div>
<div style='flex:1;min-width:0;display:flex;flex-direction:column'><div style='height:40px;background:#181a20;display:flex;font-size:16px'><div style='background:#1d2026;border-top:2px solid #5b9dff;padding:0 22px;line-height:38px;color:#eceff5'>scene.py</div><div style='padding:0 22px;line-height:40px;color:#828a98'>measure.py</div></div>
<div style='font:17px Mono;padding-top:12px;overflow:hidden'>{''.join(rows)}</div></div>
<div style='width:500px;border-left:1px solid #101216;display:flex;flex-direction:column'><div style='height:398px;background:{bg}'></div>
<div style='flex:1;background:#191c22;padding:12px 24px;font-size:17px'>{tab}</div></div></div>
<div style='height:28px;background:#262b35;display:flex;align-items:center;padding:0 16px;font-size:14px;color:#9aa3b2'><span style='flex:1'>main</span><span>Ln 15, Col 22 &nbsp;&nbsp; Python 3.12</span></div></div>""", 1460, 935, 2, G / "ui.png")
    # whole glass sheet, 302.2 x 206.2 mm at 10 px/mm: black border, lens, display with rounded corners
    W, HH = 3022, 2062; im = Image.new("RGB", (W, HH), (0, 0, 0)); ui = Image.open(G / "ui.png").convert("RGB").resize((2920, 1870), Image.LANCZOS); mk = Image.new("L", ui.size, 0); ImageDraw.Draw(mk).rounded_rectangle((0, 0, 2919, 1869), 52, fill=255)
    im.paste(ui, (51, 74), mk); d = ImageDraw.Draw(im); im.save(G / "screen.png")

if "phone" in want:                                  # glass sheet 71.4 x 149.4 mm at 12 px/mm, display inset 1.9 mm
    w, h = 676, 1456; bg = "url(file://%s) center/cover" % (G / "wall.jpg") if (G / "wall.jpg").exists() else "linear-gradient(#31507a,#b98b72)"
    shot(f"""<body style='background:{bg};font-family:Inter;color:#fff'><div style='position:absolute;inset:0;background:linear-gradient(rgba(8,16,34,.72),rgba(10,18,36,.38) 42%,rgba(10,14,24,.38))'></div>
<div style='position:absolute;top:26px;left:52px;font-size:25px;font-weight:600'>10:24</div><div style='position:absolute;top:30px;right:48px;display:flex;gap:9px;align-items:flex-end'><i style='width:6px;height:10px;background:#fff'></i><i style='width:6px;height:15px;background:#fff'></i><i style='width:6px;height:20px;background:#fff'></i><i style='width:40px;height:20px;border:2.5px solid #fff;border-radius:6px;padding:2px;margin-left:8px'><b style='display:block;width:72%;height:100%;background:#fff;border-radius:2px'></b></i></div>
<div style='position:absolute;top:172px;width:100%;text-align:center;font-size:33px;font-weight:500'>Wednesday 23 December</div><div style='position:absolute;top:208px;width:100%;text-align:center;font-size:182px;font-weight:600;letter-spacing:-6px;line-height:200px'>10:24</div>
{''.join(f"<div style='position:absolute;bottom:92px;{s}:64px;width:92px;height:92px;border-radius:50%;background:rgba(20,24,34,.45)'><div style='margin:30px;width:32px;height:32px;border:4px solid #fff;border-radius:{r}'></div></div>" for s, r in (('left','4px'),('right','50%')))}
<div style='position:absolute;bottom:18px;left:50%;margin-left:-118px;width:236px;height:8px;border-radius:4px;background:#fff'></div>""", w, h, 1.2, G / "_p.png")
    im = Image.new("RGB", (857, 1793), (0, 0, 0)); p = Image.open(G / "_p.png").convert("RGB").resize((811, 1747), Image.LANCZOS); mk = Image.new("L", (811 * 2, 1747 * 2), 0); ImageDraw.Draw(mk).rounded_rectangle((0, 0, 1621, 3493), 186, fill=255); mk = mk.resize((811, 1747), Image.LANCZOS)
    im.paste(p, (23, 23), mk); d = ImageDraw.Draw(im); d.ellipse((428 - 23, 76 - 23, 428 + 23, 76 + 23), fill=(0, 0, 0)); d.ellipse((428 - 8, 76 - 8, 428 + 8, 76 + 8), fill=(10, 14, 26)); im.save(G / "phone.png"); (G / "_p.png").unlink()

if "spines" in want:                                 # white print on black, 16 px/mm; red = ink or foil, green = pasted label
    for i, b in enumerate(L.BOOKS):
        t, h = b["t"] * 8, b["h"] * 8; f = b["font"]; big = {"Garamond": 13.2, "Caslon": 14.5, "Josefin": 12.5, "Playfair": 13.5, "Oswald": 13}[f] * 8 * min(1, b["t"] / 40); up = f in ("Josefin", "Oswald")
        long_ = len(b["title"]) > 14; big *= .78 if long_ else 1; line = lambda y, k=2, m=5: f"<i style='position:absolute;left:{m*8}px;right:{m*8}px;top:{y*8}px;height:{k*2.2}px;background:#f00'></i>"
        orn = line(14) + line(16.2, 1) + line(b["h"] - 17.2, 1) + line(b["h"] - 15) if f in ("Garamond", "Playfair") else line(20, 3, 9) if f == "Caslon" else ""
        mark = {"Garamond": "<circle cx=20 cy=20 r=13 /><path d='M20 7v26M7 20h26'/>", "Caslon": "<path d='M20 6l13 23H7z'/><circle cx=20 cy=21 r=5 />", "Josefin": "<path d='M8 32V8h24v24z'/>", "Playfair": "<circle cx=20 cy=20 r=13 /><circle cx=20 cy=20 r=6 />", "Oswald": "<path d='M6 30l9-20 9 20 9-20'/>"}[f]
        shot(f"""<body style='background:#000;color:#f00'>{orn}<div style='position:absolute;left:0;top:{(27 if orn else 20)*8}px;width:{t}px;height:{h - 80*8}px;display:flex;align-items:center;justify-content:flex-start;writing-mode:vertical-rl;font-family:{f};font-size:{big:.0f}px;font-weight:{ {'Garamond': 600, 'Playfair': 700}.get(f, 500)};letter-spacing:{'.14em' if up else '.02em'};line-height:{t}px;{'text-transform:uppercase' if up else ''};white-space:nowrap'>{b['title']}</div>
<svg style='position:absolute;left:{t/2-44}px;top:{h - (33 if orn and f != "Caslon" else 26)*8}px' width=88 height=88 viewBox='0 0 40 40' fill=none stroke='#f00' stroke-width=2.2>{mark}</svg>""", t, h, 2, G / f"spine{i}.png")

if "box" in want:                                    # walnut keepsake box: box-jointed boards, end grain, inlaid top. 12 px/mm
    S = 12; T = 10; N = 9; FH = 100 / N; rg = np.random.default_rng(5)
    src = np.asarray(Image.open(A / "walnut_veneer_02/diff_4k.jpg").convert("RGB").resize((8192, 8192), Image.BICUBIC), np.float32) / 255; px = 8.192
    def grain(w, h, x0, y0, flip=False):             # w along the grain, mm
        c = src[int(y0 * px):int((y0 + h) * px) + 1, int(x0 * px):int((x0 + w) * px) + 1]; c = np.asarray(Image.fromarray((c * 255).astype(np.uint8)).resize((round(w * S), round(h * S)), Image.BICUBIC), np.float32) / 255
        return c[:, ::-1] if flip else c
    lum = lambda c: c @ np.array([.3, .59, .11], np.float32)
    def walnut(c, k=1.0):                            # oiled walnut: deepen the veneer photo, keep its figure
        l = lum(c); m = src[::16, ::16].mean((0, 1)) @ np.array([.3, .59, .11]); g = np.clip(l / m, .45, 1.5) ** 1.75; base = np.array([.345, .222, .148], np.float32) * k; warm = np.array([1.0, .97, .92], np.float32)
        return np.clip(base * g[..., None] * (1 + (warm - 1) * (g[..., None] - 1)), 0, 1)
    def blur(a, r): return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
    def endgrain(w, h):                              # dark, porous, faint growth rings
        W, HH = round(w * S), round(h * S); y, x = np.mgrid[0:HH, 0:W] / S; cx, cy = rg.uniform(-30, 30), rg.uniform(-60, -25); r = np.hypot(x - cx, y - cy); ph = rg.uniform(0, 6)
        rings = .5 + .5 * np.sin(r * 3.4 + ph + .6 * np.sin(r * .9)); por = blur((rg.random((HH, W)) > .93).astype(np.float32), 1.0) * 2.2; g = .60 + .17 * rings - .30 * np.clip(por, 0, 1) + .05 * blur(rg.random((HH, W)).astype(np.float32), 3)
        return np.clip(np.array([.30, .188, .122], np.float32) * g[..., None] * 1.12, 0, 1)
    def face(board, own_even, ends=(1, 1)):          # board: long-grain picture; rows of parity own_even belong to it
        HH, W = board.shape[:2]; c = board.copy(); j = np.zeros((HH, W), np.float32)
        for k in range(N):
            z0, z1 = HH - round((k + 1) * FH * S), HH - round(k * FH * S)
            if (k % 2 == 0) == own_even:
                for x in ((T * S), W - T * S): pass
                continue
            for e, (a, b_) in enumerate(((0, T * S), (W - T * S, W))):
                c[z0:z1, a:b_] = endgrain(T, (z1 - z0) / S)[:z1 - z0, :b_ - a] * rg.uniform(.92, 1.08); xx = b_ if e == 0 else a
                j[max(z0 - 1, 0):z1 + 1, xx - 1:xx + 1] = 1; j[max(z0 - 1, 0):z0 + 1, a:b_] = 1; j[max(z1 - 1, 0):z1 + 1, a:b_] = 1
        return c, j
    def out(name, c, j):
        s = blur(j, .8); d = np.clip(s * 1.3, 0, 1) * .62 + blur(j, 5) * .16; c = c * (1 - d[..., None]); Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(G / f"{name}.png"); Image.fromarray((np.clip(1 - s, 0, 1) * 255).astype(np.uint8)).save(G / f"{name}_h.png"); print(name, c.shape)
    out("box_front", *face(walnut(grain(200, 100, 60, 640)), True)); out("box_left", *face(walnut(grain(140, 100, 420, 120), .97), False)); out("box_right", *face(walnut(grain(140, 100, 700, 430, True), .97), False)); out("box_back", *face(walnut(grain(200, 100, 500, 760)), True))
    W, HH = 200 * S, 140 * S; c = np.zeros((HH, W, 3), np.float32); j = np.zeros((HH, W), np.float32); t = T * S      # top: edges of the four boards, stringing, panel
    c[-t:] = walnut(grain(200, T, 60, 628)); c[:t] = walnut(grain(200, T, 500, 745)); c[t:-t, :t] = np.rot90(walnut(grain(120, T, 420, 108), .97)); c[t:-t, -t:] = np.rot90(walnut(grain(120, T, 700, 418), .97))
    p = walnut(grain(180, 120, 330, 236), 1.06); c[t:-t, t:-t] = p; q = round(1.5 * S); y, x = np.mgrid[0:HH, 0:W]; ins = np.minimum.reduce([x, y, W - 1 - x, HH - 1 - y]) - t
    st = (ins >= 0) & (ins < q); mp = np.array([.80, .66, .47], np.float32); lng = lum(src[2000:2000 + HH, 1000:1000 + W]); c[st] = (mp * (.86 + .3 * (lng / lng.mean() - .5))[..., None])[st]
    for a in (0, q): j[(ins >= a - 1) & (ins < a + 1)] = 1
    for sy in (t, HH - t): j[sy - 1:sy + 1, :t] = 1; j[sy - 1:sy + 1, -t:] = 1
    out("box_top", c, j)
