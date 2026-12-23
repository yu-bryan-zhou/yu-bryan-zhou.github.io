"""Shared tables: keyboard layout (mm) and books."""
KW, KD, GAP = 271.0, 107.0, 2.7                      # keyboard field, key gap
U = KW / 14.5; RP = KD / 6
_R = [[(1.5, "esc")] + [(1, f"F{i}") for i in range(1, 13)] + [(1, "")],
      [(1, k) for k in ("~`", "!1", "@2", "#3", "$4", "%5", "^6", "&7", "*8", "(9", ")0", "_-", "+=")] + [(1.5, "delete")],
      [(1.5, "tab")] + [(1, k) for k in "QWERTYUIOP"] + [(1, "{["), (1, "}]"), (1, "|\\")],
      [(1.75, "caps lock")] + [(1, k) for k in "ASDFGHJKL"] + [(1, ":;"), (1, "\"'"), (1.75, "return")],
      [(2.25, "shift")] + [(1, k) for k in "ZXCVBNM"] + [(1, "<,"), (1, ">."), (1, "?/"), (2.25, "shift")],
      [(1, "fn"), (1, "ctrl"), (1, "alt"), (1.25, "cmd"), (5, ""), (1.25, "cmd"), (1, "alt"), (1, "left"), (1, "ud"), (1, "right")]]
KEYS = []                                            # (cx, cy, w, h, label), origin at the centre of the field, +y towards the hinge
for r, row in enumerate(_R):
    x, cy = -KW / 2, KD / 2 - (r + .5) * RP
    for w, t in row:
        W, H, cx = w * U - GAP, RP - GAP, x + w * U / 2; x += w * U
        if t in ("left", "right", "ud"):
            h2 = (H - .9) / 2
            if t == "ud": KEYS += [(cx, cy + H / 2 - h2 / 2, W, h2, "up"), (cx, cy - H / 2 + h2 / 2, W, h2, "down")]
            else: KEYS.append((cx, cy - H / 2 + h2 / 2, W, h2, t))
        else: KEYS.append((cx, cy, W, H, t))
# t, h, d in mm (same sizes as the live clip); cloth, ink, kind, gap to the next book and yaw in degrees
BOOKS = [dict(t=38, h=235, d=160, cloth="#54302b", ink="#e6c582", foil=1, title="Projective Geometry", font="Garamond", yaw=.35, jit=0),
         dict(t=44, h=215, d=150, cloth="#27323f", ink="#e9e2d0", foil=0, title="Metric Spaces", font="Caslon", yaw=-.25, jit=5),
         dict(t=30, h=200, d=145, cloth="#d8cfbb", ink="#23262b", foil=0, title="Atlas", font="Josefin", yaw=.2, jit=2),
         dict(t=52, h=245, d=170, cloth="#3c4a43", ink="#e6c582", foil=1, title="Differential Geometry", font="Playfair", yaw=-.15, jit=-3),
         dict(t=36, h=210, d=150, cloth="#9a7646", ink="#2a2119", foil=0, title="Materials", font="Oswald", yaw=.45, jit=6),
         dict(t=46, h=225, d=165, cloth="#2b2d31", ink="#cfd3d8", foil=1, title="Optics", font="Garamond", yaw=-.3, jit=1)]
