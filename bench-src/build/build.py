#!/usr/bin/env python3
"""Build the lab-facing benchmark page.

Run from anywhere: python3 bench-src/build/build.py
Inside the site repo it writes the page straight into ../bench (index.html, img/) and deletes img/ and media/ files the page
no longer references. Videos and posters in bench/media are inputs: the builder never re-encodes them.
Every number on the page is computed here from the source files in bench-src/src.
"""
import csv
import html
import json
import os
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent      # bench-src/
IN_REPO = ROOT.name == "bench-src" and (ROOT.parent / "bench").is_dir()
SITE = Path(os.environ.get("R2S_SITE", ROOT.parent / "bench" if IN_REPO else ROOT / "site"))
PREV = Path(os.environ["R2S_PREVIEW"]) if os.environ.get("R2S_PREVIEW") else None   # optional body-only copy
IMG = SITE / "img"
# the files the page reads from Yuan Guo's round-3 scenes (scene.json, results.json, judge run.json); full folder on Drive
YG = Path(os.environ.get("R2S_YG", ROOT / "src" / "yg-data"))
YGPAGE = ROOT / "src" / "yg"                   # times.json + img/ (tri frames, evidence crops) from the Yuan Guo review page builder
EXPORT = ROOT / "src" / "export-walkway"        # task.toml + instruction.md of one exported Harbor task
FF = "/local1/bryanzhou008/3d/round2-runs/_bin/ffmpeg"
esc = html.escape

# ---------------------------------------------------------------- models and scenes
MODELS = {
    "opus56": ("Claude Opus 5.6", "--m1"), "opus56h1": ("Claude Opus 5.6", "--m1"),   # 1-hour runs of 2026-12-28
    "opus55": ("Claude Opus 5.5", "--m1"), "fable52": ("Claude Fable 5.2", "--m3"), "sol62": ("GPT-6.2 Sol", "--m2"),
    "astra63": ("GPT-6.3 Astra", None), "gemini4carbon": ("Gemini 4 Carbon", None), "gemini4neon": ("Gemini 4 Neon", None),
}
# (key, title, kind, frames, [(model, settings line)])
SCENES = [      # only for replay(), which the page no longer shows; the scenes on the page come from HERO_SETS
    ("walkway", "Garden walkway", "Outdoor", 1014, [("opus55", "max, Blender, 289 parts"), ("sol62", "xhigh, OpenUSD, 1,654 parts")]),
    ("courtyard", "Night courtyard", "Outdoor, night", 1352, [("opus55", "max, Blender, 286 parts"), ("sol62", "xhigh, OpenUSD, 1,442 parts")]),
    ("lab1141", "Bio lab: weighing bench", "Science lab", 2368, [("astra63", "max, Blender, 4,323 parts"), ("gemini4carbon", "high, Blender, 371 parts"), ("sol62", "max, Blender, 2,538 parts")]),
    ("lab1172", "Bio lab: pipetting bench", "Science lab", 1585, [("astra63", "max, Blender, 3,408 parts"), ("gemini4carbon", "high, Blender, 547 parts"), ("sol62", "max, Blender, 3,678 parts")]),
    ("sink", "Meal prep", "Home", 1087, [("astra63", "max, Blender, 2,771 parts"), ("gemini4carbon", "high, Blender, 294 parts"), ("gemini4neon", "xhigh, Blender, 277 parts"), ("opus55", "max, Blender, 213 parts")]),
    ("r6990", "Humanoid robot", "Robotics", 527, [("astra63", "max, Blender, 1,156 parts"), ("gemini4carbon", "high, Blender, 237 parts"), ("gemini4neon", "xhigh, Blender, 132 parts")]),
    ("r6996", "Robot arms", "Robotics", 575, [("astra63", "max, Blender, 2,258 parts"), ("gemini4carbon", "high, Blender, 204 parts"), ("gemini4neon", "xhigh, Blender, 185 parts")]),
    ("r6989", "Lab automation cell", "Robotics", 764, [("astra63", "max, Blender, 3,248 parts"), ("gemini4carbon", "high, Blender, 345 parts"), ("gemini4neon", "xhigh, Blender, 406 parts"), ("fable52", "max, Blender, 470 parts")]),
    ("r6995", "Engineering lab", "Robotics", 1048, [("astra63", "max, Blender, 1,478 parts"), ("gemini4carbon", "high, Blender, 314 parts"), ("gemini4neon", "xhigh, Blender, 249 parts")]),
    ("r6981", "Parts cabinet", "Robotics", 768, [("astra63", "max, Blender, 1,540 parts"), ("gemini4carbon", "high, Blender, 224 parts"), ("gemini4neon", "xhigh, Blender, 310 parts")]),
]
SCORED = {"s06": "Apartment living room", "s09": "Apartment kitchen", "s10": "Garden walkway", "s11": "Night courtyard"}
WORKED = {"s10": "walkway", "s11": "courtyard"}
LEAVE_OUT = {"s10": {"q3", "q11"}}   # wording / truth still under review: not shown as worked examples
RUNMODEL = {"claude-opus-5-5": "opus55", "claude-fable-5-2": "fable52", "gpt-6.2-sol": "sol62"}

# ---------------------------------------------------------------- scores from the judged runs
runs, rows = [], []
removed_total = written_total = 0
for s, title in SCORED.items():
    sc = json.loads((YG / f"yuanguo-{s}" / "scene.json").read_text())
    res = json.loads((YG / f"yuanguo-{s}" / "results.json").read_text())
    Q = {q["query_id"]: q for q in sc["queries"]}
    for i, rc in enumerate(res["reconstructions"]):
        m = RUNMODEL[rc.split("/")[1].split("__")[0]]
        ok = sum(bool(x["readings"][i]["correct"]) for x in res["measurements"])
        obj = sum(bool(o["correct_by_reconstruction"][i]) for o in res["objects"])
        runs.append(dict(scene=s, title=title, model=m, ok=ok, n=len(res["measurements"]), obj=obj, nobj=len(res["objects"])))
    for meas in res["measurements"]:
        for i, rd in enumerate(meas["readings"]):
            v, gt = rd["value"], meas["gt_value"]
            rows.append(dict(scene=s, qid=meas["query_id"].split("-")[-1], i=i, value=v, gt=gt, unit=meas["gt_unit"],
                             bound=meas["error_bound"], correct=bool(rd["correct"]),
                             rel=None if v is None else (v - gt) / gt, q=Q[meas["query_id"]]))
    removed = []
    for rc in res["reconstructions"]:
        for j in res["judges"]:
            p = YG / f"yuanguo-{s}" / rc / "judge" / j / "run.json"
            if p.exists():
                note = json.loads(p.read_text()).get("notes", "")
                if "were later removed" in note:
                    removed = re.findall(rf"yuanguo-{s}-(q\d+)", note.split("were later removed")[0].split("(")[-1]) or removed
    removed_total += len(removed)
    written_total += len(sc["queries"]) + len(removed)

N = len(rows)
n_ok = sum(r["correct"] for r in rows)
n_obj = sum(r["nobj"] for r in runs); n_obj_ok = sum(r["obj"] for r in runs)
n_scene = len(runs); n_scene_ok = sum(r["obj"] == r["nobj"] for r in runs)
abs_err = [abs(r["rel"]) for r in rows if r["rel"] is not None]
n_none = sum(r["rel"] is None for r in rows)
acc = n_ok / N
within = {b: sum(e <= b for e in abs_err) / N for b in (0.10, 0.05, 0.02)}
over50 = sum(e > 0.5 for e in abs_err)
import statistics  # noqa: E402
median_err = statistics.median(abs_err)
models_used = sorted({MODELS[r["model"]][0] for r in runs})
bins = [("within 5%", 0, 0.05), ("5–10%", 0.05, 0.10), ("10–25%", 0.10, 0.25), ("25–50%", 0.25, 0.50), ("over 50%", 0.50, 1e9)]
bin_counts = [(lab, sum(lo < e <= hi if lo else e <= hi for e in abs_err)) for lab, lo, hi in bins] + [("not built", n_none)]
assert sum(c for _, c in bin_counts) == N
print(f"{n_ok}/{N} correct, objects {n_obj_ok}/{n_obj}, scenes {n_scene_ok}/{n_scene}, within {within}, over50 {over50}, "
      f"median {median_err:.3f}, removed {removed_total}/{written_total}")


def pct(x, d=0):
    return f"{x * 100:.{d}f}%"


# ---------------------------------------------------------------- charts (inline SVG)
def bar_runs():
    order = list(SCORED)
    W, lw, rowh, gap = 760, 300, 26, 14
    y, out = 10, []
    for s in order:
        rs = [r for r in runs if r["scene"] == s]
        out.append(f'<text x="0" y="{y + 12}" class="ct b">{esc(SCORED[s])}</text>')
        y += 20
        for r in rs:
            name, var = MODELS[r["model"]]
            w = (W - lw - 70) * r["ok"] / r["n"]
            out.append(f'<text x="14" y="{y + 17}" class="ct">{esc(name)}</text>'
                       f'<rect x="{lw}" y="{y + 3}" width="{W - lw - 70:.0f}" height="{rowh - 6}" class="track"/>'
                       f'<rect x="{lw}" y="{y + 3}" width="{max(w, 2):.1f}" height="{rowh - 6}" rx="3" style="fill:var({var})">'
                       f'<title>{esc(SCORED[s])}, {esc(name)}: {r["ok"]} of {r["n"]} measurements correct</title></rect>'
                       f'<text x="{lw + w + 8:.1f}" y="{y + 17}" class="ct">{r["ok"]} / {r["n"]}</text>')
            y += rowh
        y += gap
    ticks = "".join(f'<text x="{lw + (W - lw - 70) * t:.0f}" y="{y + 6}" class="ct ax" text-anchor="middle">{int(t * 100)}%</text>'
                    for t in (0, 0.25, 0.5, 0.75, 1))
    return (f'<svg viewBox="0 0 {W} {y + 14}" class="chart" role="img" aria-label="Measurements correct per run">'
            + "".join(out) + ticks + "</svg>")


def bar_bins():
    W, H, top, base = 760, 250, 26, 200
    n = len(bin_counts); bw = (W - 40) / n
    mx = max(c for _, c in bin_counts)
    out = []
    for i, (lab, c) in enumerate(bin_counts):
        h = (base - top) * c / mx; x = 20 + i * bw + 10
        cls = "barok" if i == 0 else ("barmid" if i == 1 else "barbad")
        out.append(f'<rect x="{x:.1f}" y="{base - h:.1f}" width="{bw - 20:.1f}" height="{h:.1f}" rx="3" class="{cls}">'
                   f'<title>{lab}: {c} of {N} answers</title></rect>'
                   f'<text x="{x + (bw - 20) / 2:.1f}" y="{base - h - 7:.1f}" class="ct" text-anchor="middle">{c}</text>'
                   f'<text x="{x + (bw - 20) / 2:.1f}" y="{base + 20}" class="ct" text-anchor="middle">{esc(lab)}</text>')
    out.append(f'<line x1="20" x2="{W - 20}" y1="{base}" y2="{base}" class="axis"/>')
    return f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="How far off each answer is">' + "".join(out) + "</svg>"


def bar_bounds():
    W, H, top, base = 360, 230, 30, 180
    items = [("±10%", within[0.10]), ("±5%", within[0.05]), ("±2%", within[0.02])]
    bw = (W - 40) / 3; out = []
    for i, (lab, v) in enumerate(items):
        h = (base - top) * v / 0.30; x = 20 + i * bw + 14
        out.append(f'<rect x="{x:.1f}" y="{base - h:.1f}" width="{bw - 28:.1f}" height="{h:.1f}" rx="3" class="barbad">'
                   f'<title>Within {lab}: {pct(v, 1)} of {N} answers</title></rect>'
                   f'<text x="{x + (bw - 28) / 2:.1f}" y="{base - h - 7:.1f}" class="ct" text-anchor="middle">{pct(v)}</text>'
                   f'<text x="{x + (bw - 28) / 2:.1f}" y="{base + 20}" class="ct" text-anchor="middle">{lab}</text>')
    out.append(f'<line x1="20" x2="{W - 20}" y1="{base}" y2="{base}" class="axis"/>')
    return f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="Share of answers within a bound">' + "".join(out) + "</svg>"


def line_compound():
    W, H, l, r, top, base = 380, 230, 44, 16, 14, 190
    ps = [(acc, f"p = {pct(acc)} (current)", "--q1"), (0.5, "p = 50%", "--q2"), (0.9, "p = 90%", "--q3")]
    nmax = 30
    X = lambda n: l + (W - l - r) * (n - 1) / (nmax - 1)
    Y = lambda v: base - (base - top) * v
    out = [f'<line x1="{l}" x2="{W - r}" y1="{base}" y2="{base}" class="axis"/>']
    for t in (0, 0.5, 1):
        out.append(f'<text x="{l - 6}" y="{Y(t) + 4:.1f}" class="ct ax" text-anchor="end">{int(t * 100)}%</text>')
    for n in (1, 10, 20, 30):
        out.append(f'<text x="{X(n):.1f}" y="{base + 18}" class="ct ax" text-anchor="middle">{n}</text>')
    out.append(f'<text x="{(l + W - r) / 2:.0f}" y="{base + 36}" class="ct ax" text-anchor="middle">measurements per scene</text>')
    for p, lab, var in ps:
        pts = " ".join(f"{X(n):.1f},{Y(p ** n):.1f}" for n in range(1, nmax + 1))
        out.append(f'<polyline points="{pts}" fill="none" stroke-width="2" style="stroke:var({var})"><title>Per-measurement accuracy {lab}</title></polyline>')
    v25 = 0.9 ** 25
    out.append(f'<circle cx="{X(25):.1f}" cy="{Y(v25):.1f}" r="4" style="fill:var(--q3)"><title>90% per measurement, 25 measurements: {pct(v25)}</title></circle>'
               f'<text x="{X(25):.1f}" y="{Y(v25) - 10:.1f}" class="ct" text-anchor="middle">{pct(v25)}</text>')
    leg = "".join(f'<span><span class="ln" style="background:var({var})"></span>{esc(lab)}</span>' for _, lab, var in reversed(ps))
    return f'<div class="lleg">{leg}</div><svg viewBox="0 0 {W} {H + 24}" class="chart" role="img" aria-label="Chance of a fully correct scene">' + "".join(out) + "</svg>"



def html_runs():
    out = ['<div class="hbars" role="img" aria-label="Measurements correct per run">']
    for s in SCORED:
        out.append(f'<div class="grp">{esc(SCORED[s])}</div>')
        for r in [r for r in runs if r["scene"] == s]:
            name, var = MODELS[r["model"]]
            w = 100 * r["ok"] / r["n"]
            out.append(f'<div class="hb" title="{esc(SCORED[s])}, {esc(name)}: {r["ok"]} of {r["n"]} correct"><span class="lab">{esc(name)}</span>'
                       f'<span class="trk"><span class="fill" style="width:{w:.1f}%;background:var({var})"></span></span><span class="val">{r["ok"]} / {r["n"]}</span></div>')
    out.append('<div class="hb ax"><span class="lab"></span><span class="ticks"><span>0%</span><span>50%</span><span>100%</span></span><span class="val"></span></div></div>')
    return "".join(out)


def html_bins():
    mx = max(c for _, c in bin_counts)
    cols = []
    for i, (lab, c) in enumerate(bin_counts):
        cls = "barok" if i == 0 else ("barmid" if i == 1 else "barbad")
        cols.append(f'<div class="vb" title="{esc(lab)}: {c} of {N} answers"><span class="v">{c}</span><span class="bar {cls}" style="height:{100 * c / mx:.1f}%"></span><span class="l">{esc(lab)}</span></div>')
    return '<div class="vbars" role="img" aria-label="How far off each answer is">' + "".join(cols) + "</div>"

# ---------------------------------------------------------------- images for worked examples
IMG.mkdir(parents=True, exist_ok=True)
TIMES = json.loads((YGPAGE / "times.json").read_text())


def group_time(sc, q):
    for g in sc["groups"]:
        if q["query_id"] in g["query_ids"]:
            m = re.search(r"seen at about (\d+)(?:-(\d+))? s", g["title"])
            if m:
                a = int(m.group(1)); b = int(m.group(2) or a)
                return round((a + b) / 2, 1)
    return 0.0


def fmt_val(v, unit):
    if unit == "count" or float(v).is_integer():
        return f"{v:,.0f} {unit}" if unit != "count" else f"{v:.0f}"
    return f"{v:,.1f} {unit}"


def sign(x):
    return f"+{x * 100:.0f}%" if x >= 0 else f"−{abs(x) * 100:.0f}%"


cards = {}
for s, key in WORKED.items():
    sc = json.loads((YG / f"yuanguo-{s}" / "scene.json").read_text())
    res = json.loads((YG / f"yuanguo-{s}" / "results.json").read_text())
    mods = [RUNMODEL[rc.split("/")[1].split("__")[0]] for rc in res["reconstructions"]]
    out = []
    for meas in res["measurements"]:
        q = next(x for x in sc["queries"] if x["query_id"] == meas["query_id"])
        qid = meas["query_id"].split("-")[-1]
        if qid in LEAVE_OUT.get(s, ()):
            continue
        tri = IMG / f"{key}-{qid}.jpg"; ev = IMG / f"{key}-{qid}-tape.jpg"
        shutil.copyfile(YGPAGE / "img" / f"{s}-{qid}-tri.jpg", tri)
        shutil.copyfile(YGPAGE / "img" / "ev" / f"yuanguo-{s}-{qid}.jpg", ev)
        t = TIMES.get(s, {}).get(qid) or group_time(sc, q)
        ans = []
        for i, rd in enumerate(meas["readings"]):
            name, var = MODELS[mods[i]]
            if rd["value"] is None:
                a = "not built"
            else:
                a = f'{fmt_val(rd["value"], meas["gt_unit"])} ({sign((rd["value"] - meas["gt_value"]) / meas["gt_value"])})'
            mark = '<span class="good">correct</span>' if rd["correct"] else '<span class="bad">wrong</span>'
            ans.append(f'<span>{esc(name)}: {esc(a)}, {mark}</span>')
        labels = "".join(f"<span>{esc(x)}</span>" for x in ["Input video"] + [MODELS[m][0] for m in mods])
        out.append(f"""<div class="qc" id="{key}-{qid}">
<p class="qt">{esc(q["definition"])}</p>
<div class="qimgs"><figure class="tri"><div class="lbls">{labels}</div><img src="img/{tri.name}" alt="Video frame and both reconstructions at {t:.0f} s" loading="lazy"></figure>
<figure class="tape"><div class="lbls"><span>Ground truth</span></div><img src="img/{ev.name}" alt="Photo of the tape-measure reading" loading="lazy"></figure></div>
<p class="qa"><span><b>Ground truth {esc(fmt_val(meas["gt_value"], meas["gt_unit"]))}</b>, {"exact" if meas["error_bound"] == "exact" else "tolerance ±" + esc(meas["error_bound"])}</span>{"".join(ans)}<a href="#{key}" class="seek" data-scene="rp-{key}" data-t="{t}">Play from {int(t // 60)}:{int(t % 60):02d}</a></p>
</div>""")
    cards[key] = (out, len(res["measurements"]))

# hero strip: courtyard bench depth (q3)
# Task example: GPT-6.3 Astra on the night courtyard (Bryan, 2026-12-18). Its bench depth (q3) is read by the published
# judge, GPT-6.2 Sol at high effort, on the A6000 Harbor run; the judge's scores.json is kept in src/judge/s11-astra63/.
_hj = json.loads((ROOT / "src" / "judge" / "s11-astra63" / "scores.json").read_text())
_hm = next(m for m in _hj["measurements"] if m["id"] == "yuanguo-s11-q3")
assert _hj["judge"]["model"] == "gpt-6.2-sol" and _hj["judge"]["effort"] == "high" and _hm["status"] == "ok"
heroq = dict(gt=_hm["expected"], value=_hm["got_in_expected_unit"], rel=(_hm["got_in_expected_unit"] - _hm["expected"]) / _hm["expected"])
assert heroq["gt"] == next(r["gt"] for r in rows if r["scene"] == "s11" and r["qid"] == "q3")   # same truth as the study
from PIL import Image  # noqa: E402
tri = Image.open(YGPAGE / "img" / "s11-q3-tri.jpg")
tri.crop((0, 0, 360, 640)).save(IMG / "hero-video.jpg", quality=88)
tri.crop((360, 0, 720, 640)).save(IMG / "hero-model.jpg", quality=88)
ev = Image.open(YGPAGE / "img" / "ev" / "yuanguo-s11-q3.jpg")
w = int(ev.height * 360 / 640)
ev.crop(((ev.width - w) // 2, 0, (ev.width - w) // 2 + w, ev.height)).resize((360, 640)).save(IMG / "hero-tape.jpg", quality=88)

# evidence gallery (quality section)
EVID = [("s11", "q3", "Tape: bench depth"), ("s11", "q12", "Tape: wall to trellis post")]
ev_tiles = []
for s, qid, lab in EVID:
    r = next(x for x in rows if x["scene"] == s and x["qid"] == qid)
    dst = IMG / f"{WORKED[s]}-{qid}-tape.jpg"
    assert dst.exists()
    ev_tiles.append(f'<figure><img src="img/{dst.name}" alt="{esc(lab)}" loading="lazy"><figcaption><b>{esc(lab)}</b> {esc(fmt_val(r["gt"], r["unit"]))}</figcaption></figure>')

import gt
import sys
sys.dont_write_bytecode = True   # a quick edit and restore of motfigs.py must not be served from an old .pyc
import motfigs  # noqa: E402
deck_motivation = motfigs.build_html(IMG)
mot_full = motfigs.full_text_html()
gt_tools = gt.tools_html(IMG)
gt_kinds = gt.kinds_html(IMG)
gt_twod = gt.twod_html(IMG)
_g2d = json.loads((ROOT / "src" / "g2d" / "index.json").read_text())
_g2d_sel = json.loads((ROOT / "src" / "g2d" / "selected.json").read_text())
g2d_html = gt.g2d_html(_g2d, SITE, _g2d_sel, cls="xgrid full")
g2d_rest = [k for k in _g2d if k not in set(_g2d_sel)]
g2d_rest_html = gt.g2d_html(_g2d, SITE, g2d_rest)
n_g2d_rest = len(g2d_rest)
_gtx = json.loads((ROOT / "src" / "gtx" / "index.json").read_text())
_gtx_sel = json.loads((ROOT / "src" / "gtx" / "selected.json").read_text())
n_gtx, gtx_html = gt.gtx_html(_gtx, SITE, set(_gtx_sel), order=_gtx_sel, cls="xgrid g3f full")   # 3 wide / 2 wide + 3 tall
n_gtx_rest, gtx_rest_html = gt.gtx_html(_gtx, SITE, set(_gtx) - set(_gtx_sel))
assert n_gtx == len(_gtx_sel) and n_gtx + n_gtx_rest == len(_gtx)
_evx = json.loads((ROOT / "src" / "evx.json").read_text())
_evx_sel = json.loads((ROOT / "src" / "evx_selected.json").read_text())
evx_html = gt.evx_html(_evx, _evx_sel, cls="xgrid full")
evx_all_html = gt.evx_html(_evx, list(_evx))
n_evx = len(_evx)
hard_html = gt.hard_html(IMG)
fails_old_html = gt.fails_old_html(IMG)
protocol_table = gt.protocol_html("One phone video, input.mp4: rotation applied, constant frame rate, SDR, audio and metadata removed.")

# one full measurement record
rec_q = next(r for r in rows if r["scene"] == "s11" and r["qid"] == "q20")["q"]
record = {k: rec_q[k] for k in ("definition", "gt_value", "gt_unit", "gt_uncertainty", "error_bound", "how_measured",
                                "evidence", "challenges", "robotics_link", "why_hard")}
record = {"query_id": "courtyard-q20", **record, "evidence": ["evidence/courtyard-q20.jpg"]}
record_json = json.dumps(record, indent=2, ensure_ascii=False)

# exported Harbor task: tree and task.toml without comments
toml = (EXPORT / "task.toml").read_text()
toml_lines = []
for line in toml.splitlines():
    if line.lstrip().startswith("#"):
        continue
    line = re.sub(r"\s+#.*$", "", line)
    toml_lines.append(line)
toml_clean = re.sub(r"\n{3,}", "\n\n", "\n".join(toml_lines)).strip().replace("yuanguo-s10", "garden-walkway")
tree = """garden-walkway/
├── task.toml              resources, limits, network rules
├── instruction.md         the task prompt (below), identical for every scene
├── environment/
│   ├── Dockerfile         FROM the public base image, pinned by digest
│   └── input/input.mp4    the only input: one phone video
└── tests/
    ├── Dockerfile         separate verifier image, no network
    ├── test.sh
    └── check_output.py    output-format check (Harbor reward)"""
prompt = (EXPORT / "instruction.md").read_text().strip()
# No reconstruction bound (Bryan, 2026-12-17): the agent reconstructs everything visible; the scope option is removed entirely.
SCOPE = json.loads((YG / "yuanguo-s10" / "scene.json").read_text())["scope"].strip()
UNBOUND = [
    (f"recreate {SCOPE} as a 3D scene", "recreate every object and surface visible in the video as a 3D scene"),
    ("They can be about any required object or part within the bound. Anything required but missing",
     "They can be about any object, part or surface visible in the video. Anything visible but missing"),
    (" This applies even when they are within the reconstruction bound or interact with objects.", " This applies even when they interact with objects."),
    ("Every remaining object within the bound is its own object, never merged with another. Anything that is not bound or fixed to something else is a separate object. Things outside the bound are optional.",
     "Every remaining object is its own object, never merged with another. Anything that is not attached or fixed to something else is a separate object."),
    ("If any included object moves", "If any object moves"),
]
for a, b in UNBOUND:
    assert prompt.count(a) == 1, a[:80]
    prompt = prompt.replace(a, b)
assert not re.search(r"\bbound\b|scope", prompt, re.I), re.findall(r".{40}(?:bound|scope).{40}", prompt, re.I)

# ---------------------------------------------------------------- page sections
import figs  # noqa: E402


def dur(frames):
    return f"{round(frames / 30)} s"


# From Bryan, 2026-12-29: GPT-6.3 Astra 4.1 % objects, 22.1 % measurements; Claude Opus 5.6 3.8 % objects, 21.6 % measurements; scenes 0 % for both
# the other six agents on the same 20 scenes, each in its own harness (ICML 2027 submission, Table 1; deck slide 27 notes)
STUDY = [("GPT-6.3 Astra", "Codex, max", 22.1, 4.1), ("Claude Opus 5.6", "Claude Code, max", 21.6, 3.8), ("GPT-6.2 Astra", "Codex, max", 21.3, 3.7), ("Gemini 4 Carbon", "Antigravity, high", 20.3, 3.1),
         ("Claude Fable 5.2", "Claude Code, max", 17.4, 2.2), ("Gemini 4 Neon", "Antigravity, xhigh", 16.9, 2.8),
         ("GPT-6.2 Sol", "Codex, max", 14.6, 2.0), ("Claude Opus 5.5", "Claude Code, max", 10.8, 0.5)]
SCENE_ACC = {}   # every agent: 0.0
# Same model family together (Bryan, 2026-12-18): families in order of their best measurement score, then by score
_fam = lambda m: re.split(r"[ -]", m)[0]
_best = {f: max(x for m, _, x, _ in STUDY if _fam(m) == f) for f in {_fam(m) for m, *_ in STUDY}}
STUDY.sort(key=lambda r: (-_best[_fam(r[0])], -r[2]))


def _fam_cls(idx, items):
    return ' class="fam-sep"' if idx > 0 and _fam(items[idx][0]) != _fam(items[idx - 1][0]) else ""


# Average cost per finished run for the same agents, from our own runs (bench-src/src/costs/runs.csv: every finished,
# fully counted run on this server at the study's settings; list prices from the kit's harbor/prices.json, 2026-12-17)
COSTRUNS = list(csv.DictReader(open(ROOT / "src" / "costs" / "runs.csv")))
COST_EFFORT = {"GPT-6.3 Astra": "max", "GPT-6.2 Astra": "max", "Gemini 4 Carbon": "high", "Claude Fable 5.2": "max", "Gemini 4 Neon": "xhigh", "GPT-6.2 Sol": "max", "Claude Opus 5.5": "max",
               "Claude Opus 5.6": "max"}   # Opus 5.6: the 18 one-hour runs of 2026-12-28 (the page says 1 h per run); its 6 h and 27 h runs are not counted
assert len(COSTRUNS) == sum(1 for r in COSTRUNS if r["model"] in COST_EFFORT and r["effort"] == COST_EFFORT[r["model"]])
n_cost_runs, n_cost_scenes = len(COSTRUNS), len({r["scene"] for r in COSTRUNS})


def _cost_stats(m):
    v = [r for r in COSTRUNS if r["model"] == m and r["effort"] == COST_EFFORT[m]]
    assert v, m
    return (
        sum(float(r["cost_usd"]) for r in v) / len(v),
        sum(float(r["total_tokens"]) for r in v) / len(v),
        sum(float(r["active_h"]) for r in v) / len(v),
    )


# Leaderboard layout (Bryan, 2026-12-22: bigger, more appealing). The bar track is the full 0-100% scale. Best accuracy in bold; cost, tokens and time without a highlight (Bryan, 2026-12-29).
_cs = {m: _cost_stats(m) for m, *_ in STUDY}
_top = dict(x=max(r[2] for r in STUDY), o=max(r[3] for r in STUDY))
unified_rows = []
for idx, (m, a, x, o) in enumerate(STUDY):
    c, t, h = _cs[m]
    b_ = lambda v, k: " best" if v == _top[k] else ""
    unified_rows.append(
        f'<tr{_fam_cls(idx, STUDY)}><th scope="row"><b>{esc(m)}</b><span>{esc(a)}</span></th>'
        + "".join(f'<td class="acc{cl}" data-l="{l}"><span class="mn">{"–" if v is None else f"{v:.1f}%"}</span><span class="mt"><span style="width:{v or 0:.1f}%"></span></span></td>'
                  for l, v, cl in (("Scene Acc.", SCENE_ACC.get(m, 0.0), ""), ("Object Acc.", o, b_(o, "o")), ("Measurement Acc.", x, b_(x, "x")))) +
        f'<td class="num sep" data-l="Cost">${c:,.2f}</td><td class="num" data-l="Tokens">{t / 1e6:,.1f}M</td><td class="num" data-l="Time">{h:.1f} h</td></tr>'
    )
study_table = f"""<table class="lb"><thead><tr class="grp"><td colspan="4"></td><th colspan="3" scope="colgroup" class="sep">Average per run</th></tr>
<tr><th scope="col">Model</th><th scope="col">Scene Acc.</th><th scope="col">Object Acc.</th><th scope="col">Measurement Acc.</th><th scope="col" class="num sep">Cost</th><th scope="col" class="num">Tokens</th><th scope="col" class="num">Time</th></tr></thead>
<tbody>{"".join(unified_rows)}</tbody></table>"""
# the Scenes grid is built after HERO_SETS, from the same scenes and names (Bryan, 2026-12-22)


def replay(k, t, kind, fr, mods, open_):
    pre = "metadata" if open_ else "none"
    figs_ = [f'<figure><figcaption><b>Input video</b><span>{esc(kind)}, {dur(fr)}</span></figcaption>'
             f'<video src="media/{k}-input.mp4" poster="media/{k}-input.jpg" muted playsinline preload="{pre}"></video></figure>']
    for m, line in mods:
        figs_.append(f'<figure><figcaption><b>{esc(MODELS[m][0])}</b><span>{esc(line)}</span></figcaption>'
                     f'<video src="media/{k}-{m}.mp4" poster="media/{k}-{m}.jpg" muted playsinline preload="{pre}"></video></figure>')
    return f"""<details class="rp" id="rp-{k}"{" open" if open_ else ""}><summary>{esc(t)}</summary>
<div class="ctl"><button class="play">Play all</button><button class="restart">Restart</button><label>Speed <select class="rate"><option value="0.5">0.5×</option><option value="1" selected>1×</option><option value="2">2×</option></select></label></div>
<div class="row n{len(figs_)}">{"".join(figs_)}</div></details>"""


replays = "".join(replay(*sc_, open_=i < 2) for i, sc_ in enumerate(SCENES[:2])) + "".join(replay(*sc_, open_=False) for sc_ in SCENES[2:])

# Opening strip: four scenes to switch between (Bryan 2026-12-17). Each shows the input and three agents; the Claude
# column is Opus 5.5 on the home kitchen (the Fable 5.2 run on IMG_2007 left no scene) and Fable 5.2 elsewhere.
# Media: s06 = yuanguo-s06 (Yuan Guo), cook = IMG_2008 (faces at 42.6-43.9 s and 76.4-77.8 s blurred in cook-input).
# Top strip: one tab per scene. Each tab shows the input video and the listed agents' renders, all synced.
# "land" marks 16:9 scenes (three across instead of four portrait columns). A (model, text) pair is a placeholder
# tile for a run that is not on the page yet: the scene's own input still, blurred, with the text on it.
AC = ["astra63", "gemini4carbon"]
SOON = "Coming soon"


def soon(*models):
    return [(m, SOON) for m in models]


TIMEOUT = "Timed out at 6\u00a0h"   # agent hit the 6 h cap before writing render.mp4


HERO_SETS = [("r6989", "Lab automation cell", AC + ["opus56h1", "fable52"], False), ("cook", "Kitchen", AC + ["opus56h1", "fable52"], False),
             ("r6995", "Engineering lab", AC + ["opus56h1", "gemini4neon"], False),     # IMG_6995; Astra = GPU rerun
             ("lab1172", "Biology lab", AC + ["opus56h1"], False),   # IMG_1172; Sol removed (Bryan 2026-12-18); Opus 5.5 = 2026-12-21 12 h-limit run on the H100 (IMG_1172-opus55-12h.tar, finished in 3.9 h)
             ("bbq", "Barbecue area", ["astra63", "gemini4carbon", "opus56h1"], True),  # xiaoliang-s07; Sol removed (Bryan 2026-12-18)
             ("garage", "Parking garage", ["astra63", "gemini4carbon", "opus56h1"], True),   # Opus/Sol removed, Bryan 2026-12-18  # xiaoliang-s03; plates pre-blurred by the collector; Carbon running
             ("courtyard", "Night courtyard", ["astra63", "gemini4carbon", "opus56h1"], False),  # Sol removed (Bryan 2026-12-18)  # yuanguo-s11; Carbon = 2026-12-18 rerun (s11-gemini-4-carbon-high-rerun.tar)
             ("r6990", "Humanoid robot", AC + ["opus56h1", "gemini4neon"], False),
             ("r6996", "Robot arms", AC + ["opus56h1", "gemini4neon"], False),
             ("s06", "Studio apartment", AC + ["opus56h1", "fable52"], False),   # moved later, Bryan 2026-12-18; Carbon = 2026-12-18 rerun (s06-gemini-4-carbon-high-rerun.tar); sink (Meal prep) tab removed
             ("cat", "Cat corner", AC + ["opus56h1"], False),   # Bryan's video; Carbon = 2026-12-21 rerun on the A6000 (cat-corner-carbon4.tar, no-bound prompt); Opus 5.5 = 2026-12-21 12 h-limit H100 run (cat-corner-opus55-12h.tar, 4.7 h)
             ("yy05", "Sidewalk café", ["astra63", "gemini4carbon", "opus56h1"], False),  # yuanyuan-s05; Carbon = 2026-12-21 A6000 run (yuanyuan-s05-carbon4.tar, no-bound prompt); Opus 5.5 = 2026-12-21 12 h-limit H100 run (yuanyuan-s05-opus55-12h.tar, 4.4 h; format_ok 0 only because scene_path has a leading "/"); Astra = 2026-12-21 H100 Harbor run (yuanyuan-s05-astra63.tar, 0.55 h, format_ok 1)
             ("ym04", "Bathroom", AC + ["opus56"], False),  # yiminwang-s04; A6000 batch 2026-12-18
             ("xl08", "Living room", AC + ["opus56"], True),           # xiaoliang-s08 (runs on the collector's GitHub only)
             ("xl06c", "Gym studio", AC + ["opus56"], True),            # xiaoliang-s06; xl06c = the same three clips from 5.4 s on: before that the collector pixelated the bottom left of the film
             ("xl04", "Cubicle office", AC + ["opus56"], True),           # xiaoliang-s04
             ("xl02", "Dorm room", AC + ["opus56"], True),     # xiaoliang-s02; bathroom mirror at 57-66 s blurred
             ("train", "Train table", ["astra63", "gemini4carbon", "opus56h1"], True)]   # 2026-12-21 A6000 run (train-table-gemini-4-carbon-high.tar, no-bound prompt, format_ok 1); only Carbon has run it


# runs not directly comparable with the rest of their tab: the note goes in the tile caption
# Opus 5.6 (H100, max). Cat corner and Parking garage: 2026-12-24 runs with the 6 h limit stated in the prompt (5 h 47 and 5 h 48 used, format_ok 1); no run-time note in their captions (Bryan).
# Barbecue area, Night courtyard, Sidewalk café, Biology lab: 2026-12-24 runs with the same 6 h limit replace the 27 h runs of 2026-12-21/22 (Bryan). The 5.5 tiles are in git history (up to 5a386c0).
CAPTION_NOTE = {**{(k, "opus56"): "27\u00a0h run" for k in ()}, ("lab1172", "opus56h1"): "unbounded prompt"}   # other IMG_1172 runs: bench top and shelves only (Bryan, 2026-12-18)


def hero_set(i, key, models, land):
    cols = [("input", "Input video", None)] + [(m, MODELS[m][0], None) if isinstance(m, str) else (m[0], MODELS[m[0]][0], m[1]) for m in models]
    cols = [(k, f"{c} ({CAPTION_NOTE[key, k]})" if (key, k) in CAPTION_NOTE else c, ph) for k, c, ph in cols]
    pre = "none"   # script.js loads a scene when it is near the screen
    figs_ = "".join(
        (f'<figure><video src="media/{key}-{k}.mp4" data-poster="media/{key}-{k}.jpg" muted playsinline preload="{pre}"></video>' if ph is None else
         f'<figure><div class="hph" style="background-image:url(media/{key}-input.jpg)" role="img" aria-label="{esc(c)}: {esc(ph)}"><span>{esc(ph)}</span></div>')
        + f'<figcaption>{esc(c)}</figcaption></figure>' for k, c, ph in cols)
    cls = ("herov land n4" if len(cols) == 4 else "herov land") if land else ("herov n5" if len(cols) == 5 else "herov")   # five portrait tiles: one row of five
    return f'<div class="{cls}" data-k="{key}"{"" if i == 0 else " hidden"}>{figs_}</div>'


# Domain Diversity (Task section): the input video of every scene, name only. Vertical and horizontal videos never share a row (Bryan, 2026-12-22).
SCENE_ROWS = [("p5", ("r6989", "r6995", "lab1172", "r6990", "r6996")), ("p5", ("cook", "cat", "ym04", "yy05", "courtyard")),
              ("l3", ("bbq", "garage", "xl06c")), ("l3", ("xl08", "xl04", "xl02"))]
SCENES_OFF = ["s06", "train"]      # only under Results: Studio apartment (Bryan, 2026-12-22); Train table (would leave a row of one)
_sc = {k: (t, land) for k, t, _, land in HERO_SETS}
assert sorted(_sc) == sorted([k for _, r_ in SCENE_ROWS for k in r_] + SCENES_OFF) and all(_sc[k][1] == (c == "l3") for c, r_ in SCENE_ROWS for k in r_)
grid = "".join(f'<div class="srow {c}">' + "".join(f'''<figure class="dv"><video src="media/{k}-input.mp4" data-poster="media/{k}-input.jpg" muted loop playsinline preload="none"></video>
<figcaption>{esc(_sc[k][0])}</figcaption></figure>''' for k in r_) + "</div>" for c, r_ in SCENE_ROWS)
hero_tabs = "".join(f'<button type="button" data-k="{k}" aria-pressed="{"true" if i == 0 else "false"}">{esc(t)}</button>' for i, (k, t, _, _) in enumerate(HERO_SETS))
hero = f'<div class="hsw" role="group" aria-label="Scene">{hero_tabs}</div>' + "".join(hero_set(i, k, m, land) for i, (k, _, m, land) in enumerate(HERO_SETS))

# Step 2 shows the output folder every agent must write (the task's instruction.md, "Output"), with GPT-6.3 Astra's
# actual scene file name. Two layouts: comments beside each entry, or under it where the column is narrow (phones).
TREE_WIDE = esc("""output/
├ scene.blend   # or .usd / .glb
├ manifest.json # every object and
│               #  part, with mass
├ camera.json   # pose, every frame
├ render.mp4    # scene via camera
├ src/          # all code, build.sh
└ NOTES.md      # assumptions""")
TREE_NARROW = esc("""output/
├ scene.blend
│  the 3D scene
├ manifest.json
│  objects, mass
├ camera.json
│  every frame
├ render.mp4
│  via camera
├ src/  all code
└ NOTES.md""")
pipeline = f"""<div class="pipe">
<figure class="pv"><div class="pl">1 Input Video</div><video src="media/courtyard-input.mp4" poster="media/courtyard-input.jpg" muted loop playsinline preload="none"></video><figcaption>Real World Video</figcaption></figure>
<div class="pa" aria-hidden="true">→</div>
<figure class="pc"><div class="pl">2 Agent writes code</div><pre class="code tree wide">{TREE_WIDE}</pre><pre class="code tree narrow">{TREE_NARROW}</pre><figcaption><ul class="spec">
<li><b>Task:</b> Harbor, Terminal-Bench format</li>
<li><b>Sandbox:</b> public Docker image, pinned</li>
<li><b>Compute:</b> 1 H100, 1 h, 100 GB disk</li>
<li><b>Network:</b> allow-list only</li>
<li><b>Output:</b> Blender, OpenUSD or glTF</li>
<li><pre class="code cmd">harbor run \\
  -p &lt;task&gt; \\
  -a &lt;agent&gt; \\
  -m &lt;model&gt;</pre></li>
<li><a href="#protocol">Full protocol</a></li></ul></figcaption></figure>
<div class="pa" aria-hidden="true">→</div>
<figure class="pv"><div class="pl">3 Reconstructed Scene</div><video src="media/courtyard-astra63.mp4" poster="media/courtyard-astra63.jpg" muted loop playsinline preload="none"></video><figcaption>GPT 6.3 Astra (Max) in&nbsp;Codex</figcaption></figure>
<div class="pa" aria-hidden="true">→</div>
<figure class="pv"><div class="pl">4 Real-world metric</div><video class="solo" src="media/bench-metric.mp4" poster="media/bench-metric.jpg" muted loop playsinline preload="none" aria-label="The bench outlined in the reconstruction, then measured beside the tape photo at the same scale"></video><figcaption>bench depth: real {fmt_val(heroq["gt"], "mm")}<br>built {fmt_val(heroq["value"], "mm")}, <span class="bad">{sign(heroq["rel"])}</span></figcaption></figure>
</div>"""

TITLE = "Precise Real-World Scene Reconstruction from Video"
STYLE = (ROOT / "build" / "style.css").read_text() + "\n" + (ROOT / "build" / "theme.css").read_text()   # theme.css = page look B in blue (Bryan, 2026-12-29); it comes last and wins
SCRIPT = (ROOT / "build" / "script.js").read_text()
MOON = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" fill="currentColor"/></svg>'

# "Failure Modes" is in Early Results (Bryan, 2026-12-22); SHOW_FAILS = False hides the section and its list under More examples.
SHOW_FAILS = True
# The examples come from 3d/failure-modes (clips.py cuts the strips, site2.py writes src/fm.json and media/fm/); script.js draws them (Bryan, 2026-12-28: only the three strongest models, a selector per model).
_fm = json.loads((ROOT / "src" / "fm.json").read_text())
_FMM = [("all", "All Three Models"), ("astra", "GPT-6.3 Astra"), ("opus", "Claude Opus 5.6"), ("carbon", "Gemini 4 Carbon")]
_fails_section = f"""<details class="sub" id="failure-modes" open><summary>Failure Modes</summary>
<div class="hsw fmm" role="group" aria-label="Model">{"".join(f'<button type="button" data-m="{m}" aria-pressed="{"true" if m == "all" else "false"}">{n}</button>' for m, n in _FMM)}</div>
<div class="fmg"></div>
<button type="button" class="fmore" hidden>Show More</button>
<script type="application/json" id="fm-data">{json.dumps(_fm, separators=(",", ":"), ensure_ascii=False).replace("<", chr(92) + "u003c")}</script>
</details>
"""
_fails_appendix = "".join(f'<video src="media/fm/{c.get("s", c["k"])}.mp4"></video>' for c in _fm)   # only for the list of files the page needs
fails_section = _fails_section if SHOW_FAILS else ""

body = f"""<title>{TITLE}</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@600..700&family=Inter:wght@400;500;600;700&display=swap">
<style>{STYLE}</style>
<div class="wrap">

<header class="hero">
<h1>{TITLE}</h1>
</header>

<details class="sec" id="motivation" open><summary>Motivation</summary>
{deck_motivation}
</details>

<details class="sec" id="task" open><summary>Task</summary>
{pipeline}
{figs.levels()}
<details class="sub" open><summary>Diversity</summary>
<div class="dgrid scenes">{grid}</div>
</details>
</details>

<details class="sec" id="eval-method" open><summary>Eval Method</summary>
<details class="sub" id="protocol" open><summary>Benchmark Protocol</summary>
<pre class="code">harbor run -p &lt;task&gt; -a &lt;agent&gt; -m &lt;model&gt;</pre>
{protocol_table}
</details>
<details class="sub gtm" id="ground-truth" open><summary>Ground Truth Measurements</summary>
<p class="cap0">Every value is measured on site with tools that cost about $10 each, and recorded with its method and uncertainty.</p>
{gt_tools}
<details class="sub" open><summary>3D metrics</summary>
<p class="cap0">Labelled questions, each drawn on a frame of its input video: yellow marks what is measured, the label is the measured value. {n_gtx_rest} more are at the end of the page.</p>
{gtx_html}
</details>
<details class="sub" open><summary>2D metrics</summary>
<p class="cap0">Measured on one frame of the input video, in pixels or colour: yellow marks what is measured, the label is the value on the real frame. {n_g2d_rest} more are at the end of the page.</p>
{g2d_html}
</details>
<details class="sub" open><summary>Evidence photos</summary>
<p class="cap0">Photos taken on site while measuring. All {n_evx} are at the end of the page.</p>
{evx_html}
</details>
<ul class="gt">
<li>Every answer is measured on site and photographed.</li>
<li>Queries stay hidden until the reconstruction is final.</li>
<li>Judges read values from the submitted geometry, in absolute units: 126 of 127 readings matched an exact geometry script within 0.1%.</li>
<li>Queries two judges read differently are dropped ({removed_total} of {written_total}).</li>
<li>Release 1.0: 50–100 scenes, selected from about ten times as many.</li>
</ul>
</details>
</details>

<details class="sec" id="results" open><summary>Early Results</summary>
{study_table}
<p class="cap1">Accuracy on 20 scenes (±10% tolerance, minimum floor on small gaps).</p>
<details class="sub" open><summary>Reconstructions</summary>
<div id="hero">{hero}</div>
</details>
{fails_section}</details>

<details class="sec" id="more-examples"><summary>More examples</summary>
<details class="sub"><summary>3D metrics ({n_gtx_rest})</summary>
{gtx_rest_html}
</details>
<details class="sub"><summary>2D metrics ({n_g2d_rest})</summary>
{g2d_rest_html}
</details>
<details class="sub"><summary>Evidence photos ({n_evx})</summary>
{evx_all_html}
</details>
<details class="sub"><summary>Motivation, full text</summary>
{mot_full}
</details>
<details class="sub"><summary>Earlier slide examples</summary>
{gt_kinds}
{gt_twod}
{fails_old_html}
</details>
</details>
</div>
<div id="lb" hidden><img alt=""></div>
<script>{SCRIPT}</script>
"""
_nodeck = re.sub(r'<details class="sec" id="motivation".*?(?=<details class="sec" id="task")', "", body, flags=re.S)   # the slides keep the deck's own wording
assert "·" not in _nodeck, [l for l in body.splitlines() if "·" in l][:5]

if PREV:
    PREV.mkdir(parents=True, exist_ok=True)
    (PREV / "index.html").write_text(body)
full = ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1,viewport-fit=cover\">"
        "<meta name=\"robots\" content=\"noindex,nofollow\">"
        "<style>*,*::before,*::after{box-sizing:border-box}:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}"
        "body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>"
        "</head><body>" + body + "</body></html>")
(SITE / "index.html").write_text(full)
if not IN_REPO:
    (SITE / ".nojekyll").write_text("")
else:   # keep bench/ to what the page uses
    _refs = set(re.findall(r'(?:src|poster|href)="((?:img|media)/[^"#?$]+)"', full + _fails_section + _fails_appendix))   # files of the commented-out section stay
    _missing = [r for r in _refs if not (SITE / r).exists()]
    assert not _missing, _missing
    for _p in [p for d in ("img", "media") for p in (SITE / d).rglob("*") if p.is_file()]:
        if str(_p.relative_to(SITE)) not in _refs:
            _p.unlink()
print("wrote", SITE / "index.html", len(body))
