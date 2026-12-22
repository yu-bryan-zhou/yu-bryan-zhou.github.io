"""Multilayer ZIP scanline EXR (Blender) -> npz with z (float16-safe float32) and id (uint16). exr2npz.py DIR LO HI ; waits for files, deletes each EXR after converting."""
import numpy as np, struct, sys, os, time, zlib, glob
def read(p):
    b = open(p, "rb").read(); i = 8; H = {}
    while b[i]:
        j = b.index(0, i); n = b[i:j].decode(); i = j + 1; j = b.index(0, i); i = j + 1; sz = struct.unpack_from("<i", b, i)[0]; i += 4; H[n] = b[i:i + sz]; i += sz
    i += 1; ch = []; c = H["channels"]; k = 0
    while c[k]:
        j = c.index(0, k); ch.append((c[k:j].decode(), struct.unpack_from("<i", c, j + 1)[0])); k = j + 17
    x0, y0, x1, y1 = struct.unpack("<4i", H["dataWindow"]); W, Hh = x1 - x0 + 1, y1 - y0 + 1; bl = {0: 1, 2: 1, 3: 16}[H["compression"][0]]
    size = [2 if t == 1 else 4 for _, t in ch]; stride = sum(size) * W; out = np.zeros((Hh, stride), np.uint8)
    for o in struct.unpack_from(f"<{(Hh + bl - 1) // bl}Q", b, i):
        y, n = struct.unpack_from("<ii", b, o); d = b[o + 8:o + 8 + n]; L = min(bl, y1 - y + 1)
        if n < L * stride:
            a = np.frombuffer(zlib.decompress(d), np.uint8).astype(np.int64); a = (np.cumsum(a) - 128 * np.arange(len(a))) % 256; h = (len(a) + 1) // 2; r = np.empty(len(a), np.uint8); r[0::2] = a[:h]; r[1::2] = a[h:]; d = r.tobytes()
        out[y - y0:y - y0 + L] = np.frombuffer(d, np.uint8).reshape(L, stride)
    res, off = {}, 0
    for (n, t), s in zip(ch, size): res[n] = np.ascontiguousarray(out[:, off:off + s * W]).view({0: "<u4", 1: "<f2", 2: "<f4"}[t]); off += s * W
    return res
if __name__ == "__main__":
    D, lo, hi = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    import json; NEED = set(json.load(open("need.json")))
    for f in range(lo, hi):
        if f not in NEED or os.path.exists(f"{D}/p{f:05d}.npz"): continue
        p = f"{D}/p{f:05d}.exr"
        while not (os.path.exists(p) and time.time() - os.path.getmtime(p) > 6): time.sleep(0.3)
        r = read(p); z = next(v for k, v in r.items() if k.endswith("Depth.Z") or k.endswith("Depth.V") or k.endswith(".Z")); i = next(v for k, v in r.items() if "IndexOB" in k or "Object Index" in k)
        np.savez_compressed(f"{D}/p{f:05d}.npz", z=z.astype(np.float32), id=np.rint(i).astype(np.uint16), n=np.stack([np.clip(np.rint(next(v for k, v in r.items() if k.endswith("Normal." + a)) * 127), -127, 127).astype(np.int8) for a in "XYZ"], -1)); os.remove(p)
