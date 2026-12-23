"""Composites the viewport picture on the laptop screen: grey model render plus an orange selection outline around the box.
python3 -I clay6.py   (after: r.sh GPU clay $PWD/test/clay.png)  -> assets/gen/viewport.png; then tex6.py screen"""
import os
from PIL import Image, ImageFilter, ImageChops
H = os.path.dirname(os.path.abspath(__file__)); a = Image.open(f"{H}/test/clay.png").convert("RGB"); m = Image.open(f"{H}/test/clay_mask.png").convert("L").point(lambda v: 255 if v > 90 else 0)
o = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(7)), m).filter(ImageFilter.GaussianBlur(.7)); a.paste((255, 164, 60), mask=o); a.save(f"{H}/assets/gen/viewport.png")
