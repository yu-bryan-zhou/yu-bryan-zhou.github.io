"""v3 laptop screen (real code + 3-D viewport), key legends, phone lock screen."""
import sys
from PIL import Image, ImageDraw, ImageFont
O = sys.argv[1]; T = "/usr/share/fonts/truetype/dejavu/"; F = lambda n, s: ImageFont.truetype(T + n + ".ttf", s)
W, H = 2400, 1600; im = Image.new("RGB", (W, H), (27, 29, 35)); d = ImageDraw.Draw(im); m = F("DejaVuSansMono", 27); u = F("DejaVuSans", 25)
d.rectangle((0, 0, W, 58), fill=(41, 44, 52)); d.text((W / 2, 29), "scene.py - workspace", font=u, fill=(165, 170, 182), anchor="mm")
for j, c in enumerate([(237, 106, 94), (245, 191, 79), (97, 197, 84)]): d.ellipse((24 + j * 38, 18, 46 + j * 38, 40), fill=c)
d.rectangle((0, 58, 330, H), fill=(34, 37, 44))
for j, n in enumerate(["v scene", "   camera.json", "   scene.py", "   objects.py", "   materials.py", "v measure", "   distance.py", "   volume.py", "v render", "   frames", "   render.py", "   notes.md"]):
    if n.endswith("scene.py"): d.rectangle((0, 92 + j * 46, 330, 136 + j * 46), fill=(52, 57, 69))
    d.text((28, 98 + j * 46), n, font=u, fill=(172, 178, 190))
code = '''import numpy as np
from objects import Box, Laptop, Bottle

def build_scene(video):
    """One scene, every measurement."""
    cam = solve_camera(video)
    desk = fit_plane(cam.points)
    box = Box(width=0.200, depth=0.140)
    box.height = 0.100
    box.place(desk, x=0.0, y=0.0)

    laptop = Laptop(open_angle=110)
    laptop.place(desk, x=-0.345, y=0.080)
    bottle = Bottle(radius=0.038)
    bottle.place(desk, x=0.195, y=-0.055)

    return Scene(cam, desk, [box, laptop, bottle])

def check(scene, queries):
    errors = []
    for q in queries:
        value = scene.measure(q.a, q.b)
        errors.append(abs(value - q.truth))
    return np.array(errors)

if __name__ == "__main__":
    scene = build_scene("desk.mp4")
    print(scene.volume("box"))
    print(check(scene, load_queries()))'''.split("\n")
import re
KW = {"import", "from", "def", "return", "for", "in", "if", "as"}
for i, l in enumerate(code):
    y = 92 + i * 45; d.text((400, y), str(i + 1), font=m, fill=(90, 96, 110), anchor="ra"); x = 430
    for t in re.findall(r'"[^"]*"+|\w+|\s+|.', l):
        c = (198, 120, 221) if t in KW else (152, 195, 121) if t[0] == '"' else (209, 154, 102) if t[0].isdigit() else (97, 175, 239) if re.match(r"\w+$", t) and l[l.find(t) + len(t):][:1] == "(" else (190, 196, 208)
        d.text((x, y), t, font=m, fill=c); x += d.textlength(t, font=m)
vx = 1360; d.rectangle((vx, 58, W, 980), fill=(57, 60, 67)); d.rectangle((vx, 980, W, H), fill=(22, 24, 29))
for k in range(-14, 15):
    d.line((vx + 520 + k * 60, 420, vx + 520 + k * 190, 980), fill=(76, 80, 88), width=2)
for k in range(9): y = 420 + k * k * 9; d.line((vx, y, W, y), fill=(76, 80, 88), width=2)
a, b, c_, e, f, g, h = [(vx + p, q) for p, q in ((300, 520), (640, 600), (860, 480), (540, 415), (315, 730), (640, 830), (835, 675))]
d.polygon((a, b, c_, e), fill=(150, 106, 74)); d.polygon((a, b, g, f), fill=(112, 76, 52)); d.polygon((b, c_, h, g), fill=(88, 59, 41))
d.line((a, b, c_, e, a, f, g, h, c_), fill=(245, 166, 35), width=5); d.line((b, g), fill=(245, 166, 35), width=5)
for i, l in enumerate(["$ python scene.py", "camera solved: 450 frames", "objects placed: 8", "box volume 0.00280 m3", "all checks within tolerance", "$ _"]):
    d.text((vx + 34, 1012 + i * 46), l, font=m, fill=(152, 195, 121) if i == 4 else (190, 196, 208))
d.rectangle((0, H - 44, W, H), fill=(48, 92, 148)); im.save(O + "/screen3.png")
# key legends: same row table as render3.py
ROWS = [[1.0] * 14, [1.0] * 13 + [1.5], [1.5] + [1.0] * 13, [1.75] + [1.0] * 11 + [1.75], [2.25] + [1.0] * 10 + [2.25], [1, 1, 1, 1.25, 5.5, 1.25, 1, 1, 1, 1]]
LEG = [["esc"] + [f"F{i}" for i in range(1, 13)] + [""], list("`1234567890-=") + ["delete"], ["tab"] + list("QWERTYUIOP[]\\"), ["caps"] + list("ASDFGHJKL;'") + ["return"],
       ["shift"] + list("ZXCVBNM,./") + ["shift"], ["fn", "ctrl", "opt", "cmd", "", "cmd", "opt", "<", "^", ">"]]
K = Image.new("RGB", (2600, 1020), (26, 27, 31)); d = ImageDraw.Draw(K)
for r, (ws, ls) in enumerate(zip(ROWS, LEG)):
    x = 0; S = 2600 / sum(ws)
    for w_, t in zip(ws, ls):
        d.text((x + w_ * S / 2, (r + .5) * 170), t, font=F("DejaVuSans", 62 if len(t) == 1 else 32), fill=(222, 225, 230), anchor="mm"); x += w_ * S
K.save(O + "/keys3.png")
P = Image.new("RGB", (720, 1500)); d = ImageDraw.Draw(P)
for y in range(1500): t = y / 1500; d.line((0, y, 720, y), fill=(int(18 + 40 * t), int(34 + 50 * t), int(64 + 62 * t)))
d.text((360, 300), "9:30", font=F("DejaVuSans", 170), fill=(240, 243, 248), anchor="mm"); d.text((360, 170), "Monday, December 21", font=F("DejaVuSans", 40), fill=(225, 230, 238), anchor="mm")
d.rounded_rectangle((250, 1462, 470, 1472), 5, fill=(230, 230, 235)); P.save(O + "/phone3.png")
