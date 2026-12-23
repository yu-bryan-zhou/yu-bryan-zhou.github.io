"""Fetch CC0 Poly Haven assets, md5-checked, each into its own folder.
python3 -I fetch6.py OUT kind:id[:res] ...   kind = tex | model | hdri"""
import hashlib, json, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
OUT = Path(sys.argv[1]); UA = {"User-Agent": "asset-fetch/1.0"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=50).read()
def save(e, p):
    if p.exists(): return
    b = get(e["url"]); assert hashlib.md5(b).hexdigest() == e["md5"], p; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b)
def one(spec):
    kind, i, *r = spec.split(":"); r = r[0] if r else "4k"; j = json.loads(get(f"https://api.polyhaven.com/files/{i}")); d = OUT / i
    if kind == "hdri": save(j["hdri"][r]["hdr"], d / f"{i}_{r}.hdr")
    elif kind == "tex":
        for k, n in (("Diffuse", "diff"), ("Rough", "rough"), ("nor_gl", "nor"), ("Displacement", "disp"), ("AO", "ao")):
            if k in j: f = "jpg" if "jpg" in j[k][r] else "png"; save(j[k][r][f], d / f"{n}_{r}.{f}")
    else:
        g = j["gltf"][r]["gltf"]; save(g, d / f"{i}.gltf")
        for n, e in g["include"].items():
            p = (d / n).resolve(); assert d.resolve() in p.parents, n; save(e, p)
    return spec, sum(p.stat().st_size for p in d.rglob("*") if p.is_file()) // 1024
with ThreadPoolExecutor(8) as ex:
    for s in ex.map(one, sys.argv[2:]): print(*s)
