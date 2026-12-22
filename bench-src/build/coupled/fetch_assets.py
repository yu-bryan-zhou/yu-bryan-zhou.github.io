"""Fetch CC0 Poly Haven assets (2k) into assets/, md5-checked."""
import hashlib, json, sys, urllib.request
from pathlib import Path
OUT = Path(sys.argv[1]); OUT.mkdir(exist_ok=True)
UA = {"User-Agent": "asset-fetch/1.0"}
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
def fetch(entry, name):
    p = OUT / name
    if not p.exists():
        b = get(entry["url"]); assert hashlib.md5(b).hexdigest() == entry["md5"], name; p.write_bytes(b)
    print(name, p.stat().st_size)
for hid in sys.argv[2].split(","):
    j = json.loads(get(f"https://api.polyhaven.com/files/{hid}"))
    if "hdri" in j:
        fetch(j["hdri"]["2k"]["hdr"], f"{hid}_2k.hdr")
    else:
        for k, tag in (("Diffuse", "diff"), ("Rough", "rough"), ("nor_gl", "nor")):
            if k in j:
                fetch(j[k]["2k"]["jpg"], f"{hid}_{tag}_2k.jpg")
