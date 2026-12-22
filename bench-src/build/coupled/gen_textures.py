"""Book-spine and laptop-screen textures (PIL). Generic titles only."""
import json, random, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
FT = "/usr/share/fonts/truetype/dejavu/"
BOOKS = json.load(open(sys.argv[2]))
for i, b in enumerate(BOOKS):
    k = 6; W, H = int(b["t"] * k), int(b["h"] * k)
    im = Image.new("RGB", (W, H), tuple(b["rgb"])); d = ImageDraw.Draw(im)
    rnd = random.Random(i)
    for _ in range(W * H // 6):                         # cloth grain
        x, y = rnd.randrange(W), rnd.randrange(H); c = tuple(max(0, min(255, v + rnd.randint(-14, 14))) for v in b["rgb"]); d.point((x, y), c)
    ink = tuple(b["ink"])
    for yy in (int(H * 0.08), int(H * 0.11), int(H * 0.89), int(H * 0.92)):
        d.rectangle((int(W * 0.12), yy, int(W * 0.88), yy + 3), fill=ink)
    # vertical title (rotated text)
    f = ImageFont.truetype(FT + ("DejaVuSerif-Bold.ttf" if i % 2 else "DejaVuSans-Bold.ttf"), int(W * 0.42))
    tw = int(d.textlength(b["title"], font=f)) + 20; th = int(W * 0.6)
    t = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); ImageDraw.Draw(t).text((10, th // 2), b["title"], font=f, fill=ink + (255,), anchor="lm")
    t = t.rotate(-90, expand=True)
    if t.height > H * 0.62:
        t = t.resize((t.width, int(H * 0.62)))
    im.paste(t, ((W - t.width) // 2, int(H * 0.17)), t)
    im.save(OUT / f"spine{i}.png")
# laptop screen: a dark code editor (generic)
W, H = 1600, 1000
im = Image.new("RGB", (W, H), (30, 32, 38)); d = ImageDraw.Draw(im)
d.rectangle((0, 0, W, 34), fill=(44, 47, 55)); d.rectangle((0, 34, 260, H), fill=(37, 40, 47))
for j, c in enumerate([(237, 106, 94), (245, 191, 79), (97, 197, 84)]):
    d.ellipse((14 + j * 22, 11, 26 + j * 22, 23), fill=c)
fm = ImageFont.truetype(FT + "DejaVuSansMono.ttf", 19)
rnd = random.Random(7)
for j in range(26):
    d.text((24 + (j % 3) * 14, 56 + j * 30), ["scene.py", "measure.py", "geometry", "render.py", "camera.json", "notes.md"][j % 6], font=fm, fill=(150, 156, 168))
pal = [(198, 120, 221), (97, 175, 239), (152, 195, 121), (229, 192, 123), (224, 108, 117), (171, 178, 191)]
y = 56
for ln in range(30):
    d.text((280, y), f"{ln + 1:>3}", font=fm, fill=(85, 90, 102)); x = 340 + rnd.choice([0, 0, 28, 56, 84])
    for _ in range(rnd.randint(1, 6)):
        w = rnd.randint(40, 190); d.rounded_rectangle((x, y + 5, x + w, y + 19), radius=4, fill=rnd.choice(pal)); x += w + 12
        if x > W - 120: break
    y += 31
im.save(OUT / "screen.png")
print("textures ok", len(BOOKS))
