"""Build the 'Yuan Guo Scenes' page: replay, per-question results, ground-truth checks, judge notes."""
import html
import json
import re
import subprocess
from pathlib import Path

BASE = Path("/local1/bryanzhou008/3d/all-data/round3-data/Yuan Guo")
S = Path(__file__).resolve().parent
PAGE = S / "page"
IMG = PAGE / "img"
FF = "/local1/bryanzhou008/3d/round2-runs/_bin/ffmpeg"
SCENES = ["s06", "s10", "s09", "s11"]
FOCUS = {"s06", "s10"}
esc = html.escape

MODELS = {  # prefix -> (label, slug, css var, marker)
    "claude-opus-5-5": ("Opus 5.5", "opus55", "--s1", "circle"),
    "gpt-6.2-sol": ("GPT-6.2 Sol", "sol62", "--s2", "square"),
    "claude-fable-5-2": ("Fable 5.2", "fable52", "--s3", "diamond"),
}
GLYPH = {"circle": "●", "square": "■", "diamond": "◆"}


def model_of(recon):
    name = recon.split("/")[-1]
    for k, v in MODELS.items():
        if name.startswith(k):
            parts = name.split("__")
            return dict(name=name, label=v[0], slug=v[1], var=v[2], marker=v[3], effort=parts[2], fmt={"blender": "Blender", "openusd": "OpenUSD"}.get(parts[3], parts[3]))
    raise KeyError(name)


def judge_label(j):
    return ("Opus judge" if j.startswith("claude-opus") else "Sol judge") + ("" if j.endswith("__1") else " (2nd run)")


SHORT = {
    "s06": {"q1": "Gap: saucepan wall to skillet rim", "q3": "Height: Dutch oven lid edge above skillet rim", "q7": "Gap: blue oil-bottle cap to gold cap",
            "q8": "Count: bottles, jars and shakers in the corner", "q9": "Height: cleanser can top above sink bottom", "q10": "Distance: bagel-seasoning jar to counter front edge",
            "q11": "Length: dish towel, longer side", "q12": "Length: dish towel, shorter side", "q13": "Distance: handle to handle, two blue mugs",
            "q15": "Height: plate top above countertop", "q16": "Height: raised ledge above countertop", "q17": "Distance: ledge front edge to glass centre",
            "q18": "Height: lowest cabinet shelf above countertop", "q19": "Distance: ledge front edge to broth carton", "q20": "Gap: tomato-paste tube to spaghetti pack",
            "q21": "Distance: coaster holder base to table edge", "q22": "Distance: dining table edge to kitchen wall", "q23": "Distance: loveseat base to side-table leg",
            "q24": "Length: wall beside the loveseat", "q25": "Height: mail stack on the dining table"},
    "s10": {"q2": "Distance: centres of two solar-light globes", "q3": "Height: top of the straight 'trunk' above the soil", "q5": "Height: bowl planter top above the brown ledge",
            "q7": "Distance: walkway edge to the coiled hose", "q9": "Distance: chair armrest end to patio-table edge", "q10": "Distance: cast-stone dish to table edge",
            "q11": "Distance: fence to grill side shelf", "q13": "Height: grey pot rim above the log", "q14": "Distance: teal pot base to walkway edge",
            "q15": "Distance: orange seat corner to wooden seat corner", "q16": "Distance: wooden seat corner to armchair corner", "q17": "Distance: wall to orange chair",
            "q18": "Distance: wall to wooden chair's top rail"},
    "s09": {"q1": "Distance: saucepan handle tip to skillet handle loop", "q4": "Gap: red pot base to skillet rim", "q5": "Distance: fridge side panel to skillet rim",
            "q7": "Spacing: two black-capped spice jars", "q8": "Distance: avocado-oil bottle to blue trim tiles", "q9": "Distance: sun-dried-tomato jar to blue trim tiles",
            "q10": "Gap: dark shaker to sun-dried-tomato lid", "q16": "Distance: ends of two black utensil handles", "q17": "Height: wooden handle top above sink bottom",
            "q18": "Height: cutting board top above countertop", "q21": "Gap: rims of two white bowls", "q22": "Distance: sandwich-bag box to plastic-wrap box",
            "q25": "Distance: upside-down pan rim to cabinet front", "q27": "Height: lower cabinet bottom above floor"},
    "s11": {"q2": "Distance: terracotta pot rim to end of stair base", "q3": "Depth: weathered bench top", "q6": "Height: bicycle grip above step",
            "q10": "Distance: wall to railing top rail (landing)", "q11": "Height: railing crossbar to top rail", "q12": "Gap: wall to trellis post",
            "q13": "Height: trellis top above highest step", "q14": "Height: wall lantern bottom (folding-chair set)", "q15": "Distance: paper cup on step (folding-chair set)",
            "q17": "Distance: handrail post top to bistro table", "q19": "Height: bistro table top above chair seat", "q20": "Distance: flowerpot base to table edge, across slats",
            "q21": "Distance: flowerpot base to slat end", "q23": "Distance: brick ring to edge of round paving", "q25": "Height: window-sill ledge above paving"},
}

# My re-reading of every evidence photo for s06 and s10 (Dec 16). kind: ok | doubt | wording | note
CHECK = {
    "s06": {
        "q1": ("ok", "Tape reads 8 13/16 in at the skillet rim, as recorded."),
        "q3": ("ok", "Lid edge sits at about 2 3/4 to 2 7/8 in on the tape; recorded 2 3/4 in."),
        "q7": ("note", "Reading of 7 in is right, but the tape rests on the bottles from the blue cap down to the gold cap, so it is a slanted distance, not the horizontal one the question asks for. The difference is likely a few mm."),
        "q8": ("doubt", "Counting the same overhead photo I get 23 to 24 containers, not 22. The doubtful ones are a small clear glass ring and a clear grinder. An exact count is fragile here. Photos 1 and 2 of this question are the same as q7's."),
        "q9": ("ok", "Can top at about 13 in; recorded 13 1/16 in."),
        "q10": ("ok", "Counter edge at about 10 5/8 in, as recorded."),
        "q11": ("ok", "12 13/16 in along the towel's left side. The towel, with the knife on it, lies the same way in the video (10 s)."),
        "q12": ("doubt", "The towel is crumpled: its short side is 9 5/8 in (244 mm) across the top, where the tape is, but only about 8 in (204 mm) across the bottom. 'The shorter side' has no single length; the recorded value is the widest."),
        "q13": ("ok", "About 4 3/16 in between the handle middles, as recorded."),
        "q15": ("ok", "Plate top at about 10 1/8 to 10 3/16 in; recorded 10 3/16 in."),
        "q16": ("note", "I read about 7 15/16 in on the tilted tape, the record says 7 11/16 in (about 6 mm less)."),
        "q17": ("wording", "Reading checks out (about 10 1/2 in at the glass centre). Same open wording as q19: 'the front edge of the raised ledge'."),
        "q18": ("ok", "Shelf top at about 26 1/2 in, as recorded."),
        "q19": ("wording", "Tape is hooked on the ledge's overhanging top lip. In the photo the counter runs up into the ledge over the first ~3.5 in of tape (about 89 mm). Measured from the foot of the ledge instead of the lip, the answer would be about 156 - 89 = 67 mm; both models answered 74 to 81 mm. The question does not say which edge."),
        "q20": ("ok", "About 1 7/32 in between the closest edges, as recorded."),
        "q21": ("ok", "Table edge at about 11 5/16 in, as recorded."),
        "q22": ("note", "23 1/8 in at the table edge, but the hook seems to rest on the chair's backrest rather than on the wall; if so the true distance is a little longer."),
        "q23": ("ok", "Side-table leg at about 30 1/8 in, as recorded."),
        "q24": ("ok", "Outside corner at about 47 13/16 in, as recorded."),
        "q25": ("doubt", "The tape stands in front of the stack and the camera is above it: the stack's own base shows about 0.5 in above the tape's zero, so reading the top against the tape overstates the height by up to about 12 mm (true value about 110 to 124 mm). Both models (55, 68 mm) are wrong either way."),
    },
    "s10": {
        "q2": ("ok", "Centre to centre worked out from the two globe edges: about 16 1/4 in, as recorded."),
        "q3": ("wording", "Reading checks out (29 3/4 in at the top of the straight pole). But the 'straight brown tree trunk wrapped with green tape' is a support stake tied to the kumquat; the tree's own trunk is the twisted grey stem next to it. Both models answered 1.2 to 1.3 m."),
        "q5": ("ok", "Planter top at about 12 3/16 in, as recorded."),
        "q7": ("ok", "Near side of the hose at about 12 3/4 in, as recorded."),
        "q9": ("ok", "About 4 in to the outer edge of the table's metal frame, as recorded."),
        "q10": ("note", "About 4.3 in to the slate top's edge, 4.9 in to the outer edge of the metal frame; the recorded 4 5/8 in lies between. Both readings fall inside the 10% window, so scoring is not affected."),
        "q11": ("doubt", "The tape runs below the grill shelf and is hooked on the fence face, so shelf edge and fence are at different depths in the photo: the reading is uncertain by about 1 in (25 mm), more than the recorded +/-6.4 mm."),
        "q13": ("ok", "Rim top at about 10 3/4 in, as recorded."),
        "q14": ("ok", "Walkway edge at about 17 1/4 in, as recorded."),
        "q15": ("ok", "About 15 in between the two seat corners, as recorded."),
        "q16": ("note", "The tape lies on the lawn between two seat-height corners, which overstates the straight line by roughly 4% (about 60 mm)."),
        "q17": ("ok", "About 32 9/16 in, as recorded. The chairs stand the same way in the video (29-31 s)."),
        "q18": ("ok", "About 14 1/8 in, as recorded."),
    },
}
CHECK_WORD = {"ok": ("✓ checks out", "ok"), "doubt": ("? truth in doubt", "warn"), "wording": ("? wording allows another answer", "warn"), "note": ("✓ small note", "ok")}
TIMES = json.loads((S / "times.json").read_text())


def fmt(v, unit):
    if v is None:
        return "not found"
    if unit == "count":
        return f"{v:g}"
    return f"{v:,.1f}".rstrip("0").rstrip(".") if abs(v) < 100 else f"{v:,.0f}"


def bound_pct(b):
    m = re.match(r"([\d.]+)%", b)
    return float(m.group(1)) if m else 0.0


def group_time(scene, q):
    for g in scene["groups"]:
        if q["query_id"] in g["query_ids"]:
            m = re.search(r"seen at about (\d+)(?:-(\d+))? s", g["title"])
            if m:
                a = int(m.group(1)); b = int(m.group(2) or a)
                return round((a + b) / 2, 1)
    return 0.0


def thumb(src, dst, size=1000):
    if dst.exists():
        return
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB"); im.thumbnail((size, size)); im.save(dst, quality=82)


def triptych(s, q, t, models):
    out = IMG / f"{s}-{q}-tri.jpg"
    if out.exists():
        return out
    srcs = [S / "norm" / f"{s}-input.mp4"] + [PAGE / "media" / f"{s}-{m['slug']}.mp4" for m in models]
    ins = []
    for p in srcs:
        ins += ["-ss", str(t), "-i", str(p)]
    n = len(srcs)
    fc = ";".join(f"[{i}:v]scale=360:640,setsar=1[v{i}]" for i in range(n)) + ";" + "".join(f"[v{i}]" for i in range(n)) + f"hstack={n}"
    subprocess.run([FF, "-nostdin", "-v", "error", "-y", *ins, "-filter_complex", fc, "-frames:v", "1", "-q:v", "4", str(out)], check=True)
    return out


def lost(j):
    return j["listed"] == "ok" and j["status"] in ("ambiguous", "approximate")


# ---------------- load everything ----------------
DATA = {}
for s in SCENES:
    root = BASE / f"yuanguo-{s}"
    sc = json.loads((root / "scene.json").read_text()); res = json.loads((root / "results.json").read_text())
    models = [model_of(r) for r in res["reconstructions"]]
    for m, r in zip(models, res["reconstructions"]):
        run = json.loads((root / r / "run.json").read_text())
        from datetime import datetime
        m["hours"] = (datetime.fromisoformat(run["ended"]) - datetime.fromisoformat(run["started"])).total_seconds() / 3600
        man = json.loads((root / r / "output" / "manifest.json").read_text())
        ents = man.get("entities") or man.get("objects") or []
        m["n_obj"] = len(ents)
    removed = []
    for r in res["reconstructions"]:
        for j in res["judges"]:
            p = root / r / "judge" / j / "run.json"
            if p.exists():
                note = json.loads(p.read_text()).get("notes", "")
                removed = re.findall(rf"yuanguo-{s}-(q\d+)", note.split("were later removed")[0].split("(")[-1] if "were later removed" in note else "") or removed
    Q = {q["query_id"]: q for q in sc["queries"]}
    rows = []
    for meas in res["measurements"]:
        q = Q[meas["query_id"]]; qid = meas["query_id"].split("-")[-1]
        t = TIMES.get(s, {}).get(qid) or group_time(sc, q)
        reads = []
        for m, rd, r in zip(models, meas["readings"], res["reconstructions"]):
            js = []
            for j, jv, st in zip(res["judges"], rd["judge_values"], rd["judge_statuses"]):
                if st == "not_run":
                    continue
                p = root / r / "judge" / j / "logs" / f"{meas['query_id']}.result.json"
                d = json.loads(p.read_text()) if p.exists() else {}
                js.append(dict(judge=j, label=judge_label(j), value=jv, status=d.get("status", st), listed=st, entities=d.get("entities", []), method=d.get("method", ""), notes=d.get("notes", "")))
            v = rd["value"]; gt = meas["gt_value"]
            err = None if v is None else (v - gt) / gt * 100
            reads.append(dict(model=m, value=v, err=err, correct=rd["correct"], judges=js, agree=rd["judges_agree"]))
        ev = []
        listed = [root / e for e in q.get("evidence", [])]
        extra = sorted((root / "evidence").glob(f"yuanguo-{s}-{qid}_*.jpg"))
        for src in listed + [x for x in extra if x not in listed]:
            name = src.name; e = src.relative_to(root)
            (IMG / "ev").mkdir(parents=True, exist_ok=True)
            thumb(root / e, IMG / "ev" / name)
            ev.append(f"img/ev/{name}")
        tri = triptych(s, qid, t, models)
        rows.append(dict(qid=qid, q=q, gt=meas["gt_value"], unit=meas["gt_unit"], bound=meas["error_bound"], t=t, reads=reads, ev=ev, tri=f"img/{tri.name}"))
    DATA[s] = dict(sc=sc, res=res, models=models, rows=rows, removed=removed)

# numbers for the text, computed here
stat = {}
for s, d in DATA.items():
    n = len(d["rows"])
    stat[s] = dict(n=n, written=n + len(d["removed"]), removed=len(d["removed"]),
                   score={m["label"]: sum(r["reads"][i]["correct"] for r in d["rows"]) for i, m in enumerate(d["models"])},
                   nf={m["label"]: sum(r["reads"][i]["value"] is None for r in d["rows"]) for i, m in enumerate(d["models"])})
    gaps = []
    for r in d["rows"]:
        for rd in r["reads"]:
            vals = [j["value"] for j in rd["judges"] if j["value"] is not None]
            if len(vals) == 2 and r["gt"]:
                gaps.append(abs(vals[0] - vals[1]) / r["gt"] * 100)
    stat[s]["judge_gap_max"] = max(gaps) if gaps else 0
    stat[s]["judge_pairs"] = len(gaps)
n_lost = sum(lost(j) for d in DATA.values() for r in d["rows"] for rd in r["reads"] for j in rd["judges"])
n_lost_focus = sum(lost(j) for s in FOCUS for r in DATA[s]["rows"] for rd in r["reads"] for j in rd["judges"])
n_judged = sum(1 for d in DATA.values() for r in d["rows"] for rd in r["reads"] for j in rd["judges"] if j["listed"] != "not_run")
tot_written = sum(v["written"] for v in stat.values()); tot_removed = sum(v["removed"] for v in stat.values())
n_checked = sum(len(CHECK[s]) for s in CHECK)
n_ok = sum(1 for s in CHECK for k, (kind, _) in CHECK[s].items() if kind in ("ok", "note"))
print(json.dumps(stat, indent=1), tot_written, tot_removed, n_checked, n_ok)


# ---------------- chart ----------------
def chart(s, d):
    rows = d["rows"]; models = d["models"]
    W, top, H0, lw = 1000, 18, 210, 48
    n = len(rows); cw = (W - lw - 8) / n
    y0 = top + H0 / 2
    Y = lambda e: y0 - max(-100, min(100, e)) / 100 * (H0 / 2)
    nf_y = top + H0 + 30
    out = [f'<svg class="chart" viewBox="0 0 {W} {top + H0 + 74}" role="img" aria-label="Signed error of every answer in {s}">']
    for e in (-100, -50, 0, 50, 100):
        out.append(f'<line x1="{lw}" x2="{W - 4}" y1="{Y(e):.1f}" y2="{Y(e):.1f}" class="{"axis0" if e == 0 else "grid"}"/>')
        out.append(f'<text x="{lw - 6}" y="{Y(e) + 4:.1f}" text-anchor="end" class="tick">{e:+d}%</text>' if e else f'<text x="{lw - 6}" y="{Y(e) + 4:.1f}" text-anchor="end" class="tick">0</text>')
    out.append(f'<text x="{lw - 6}" y="{nf_y + 4}" text-anchor="end" class="tick">none</text>')
    for i, r in enumerate(rows):
        cx = lw + cw * (i + 0.5); b = bound_pct(r["bound"])
        hb = max(b, 0.6)
        out.append(f'<rect x="{cx - cw * 0.42:.1f}" y="{Y(hb):.1f}" width="{cw * 0.84:.1f}" height="{Y(-hb) - Y(hb):.1f}" class="band"><title>{esc(r["qid"])}: pass band ±{esc(r["bound"])}</title></rect>')
        out.append(f'<a href="#{s}-{r["qid"]}"><text x="{cx:.1f}" y="{top + H0 + 58}" text-anchor="middle" class="qlab">{esc(r["qid"])}</text></a>')
        for k, rd in enumerate(r["reads"]):
            m = rd["model"]; x = cx + (k - (len(r["reads"]) - 1) / 2) * min(14, cw * 0.3)
            tip = f'{r["qid"]} · {m["label"]}: {fmt(rd["value"], r["unit"])} {r["unit"] if rd["value"] is not None else ""} vs truth {fmt(r["gt"], r["unit"])} {r["unit"]}' + ("" if rd["err"] is None else f' ({rd["err"]:+.0f}%)') + (" · correct" if rd["correct"] else " · wrong")
            y = nf_y if rd["err"] is None else Y(rd["err"])
            clip = rd["err"] is not None and abs(rd["err"]) > 100
            fill = f"var({m['var']})" if rd["correct"] else "var(--bg)"
            st = f'stroke="var({m["var"]})" stroke-width="2.2" fill="{fill}"'
            if m["marker"] == "circle":
                shape = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5.2" {st}/>'
            elif m["marker"] == "square":
                shape = f'<rect x="{x - 4.6:.1f}" y="{y - 4.6:.1f}" width="9.2" height="9.2" {st}/>'
            else:
                shape = f'<path d="M{x:.1f},{y - 6.2:.1f} L{x + 6.2:.1f},{y:.1f} L{x:.1f},{y + 6.2:.1f} L{x - 6.2:.1f},{y:.1f} Z" {st}/>'
            out.append(f'<g class="pt"><title>{esc(tip)}</title>{shape}' + (f'<text x="{x:.1f}" y="{y + (16 if rd["err"] < 0 else -9):.1f}" text-anchor="middle" class="clip">{rd["err"]:+.0f}%</text>' if clip else "") + '</g>')
    out.append("</svg>")
    leg = " ".join(f'<span class="leg"><span style="color:var({m["var"]})">{GLYPH[m["marker"]]}</span> {esc(m["label"])}</span>' for m in models)
    return f'<div class="legend">{leg} <span class="leg"><span class="bandkey"></span> pass band (error bound)</span> <span class="leg">filled = correct, hollow = wrong; beyond ±100% the mark sits on the edge with its value</span></div><div class="scroll">{"".join(out)}</div>'


# ---------------- question card ----------------
def card(s, r, models):
    q = r["q"]; qid = r["qid"]
    head = [f'<span class="qid">{esc(qid)}</span> <span class="qname">{esc(SHORT[s].get(qid, q["kind"]))}</span>',
            f'<span class="truth">truth {esc(fmt(r["gt"], r["unit"]))} {esc(r["unit"])} · bound {esc(r["bound"])}</span>']
    for rd in r["reads"]:
        m = rd["model"]
        mark = '<b class="good">✓</b>' if rd["correct"] else '<b class="bad">✗</b>'
        val = "not found" if rd["value"] is None else f'{fmt(rd["value"], r["unit"])}' + ("" if rd["err"] is None else f' ({rd["err"]:+.0f}%)')
        head.append(f'<span class="res"><span style="color:var({m["var"]})">{GLYPH[m["marker"]]}</span> {esc(m["label"])} {esc(val)} {mark}</span>')
    chk = CHECK.get(s, {}).get(qid)
    if chk:
        w, cls = CHECK_WORD[chk[0]]
        head.append(f'<span class="chk {cls}">photo: {esc(w)}</span>')
    pics = "".join(f'<figure class="ev"><img src="{esc(p)}" alt="Evidence photo {i + 1} for {esc(qid)}" loading="lazy"><figcaption>Evidence photo{"" if len(r["ev"]) == 1 else f" {i + 1}"}</figcaption></figure>' for i, p in enumerate(r["ev"]))
    cap = " · ".join(["Real video"] + [m["label"] for m in models])
    approx = "" if s in FOCUS else " (from the group's time range)"
    pics += f'<figure class="tri"><img src="{esc(r["tri"])}" alt="Real frame and model renders for {esc(qid)}" loading="lazy"><figcaption>{esc(cap)} at {r["t"]:.1f} s{approx} <button type="button" class="seek" data-scene="{s}" data-t="{r["t"]}">Play from here</button></figcaption></figure>'
    body = [f'<p class="def">{esc(q["definition"])}</p>', f'<div class="pics">{pics}</div>',
            f'<p class="small"><b>How it was measured:</b> {esc(q.get("how_measured", ""))} Reading uncertainty ±{q.get("gt_uncertainty", "?")} mm.</p>']
    if chk:
        body.append(f'<p class="small"><b>My check of the photo:</b> <span class="{CHECK_WORD[chk[0]][1]}">{esc(CHECK_WORD[chk[0]][0])}.</span> {esc(chk[1])}</p>')
    li = []
    for rd in r["reads"]:
        m = rd["model"]
        verdict = '<b class="good">correct</b>' if rd["correct"] else '<b class="bad">wrong</b>'
        val = "not found" if rd["value"] is None else f'{fmt(rd["value"], r["unit"])} {r["unit"]}' + ("" if rd["err"] is None else f' ({rd["err"]:+.1f}%)')
        jv = "; ".join(f'{j["label"]} {fmt(j["value"], r["unit"])} ({j["status"]}' + (f', listed as {j["listed"]} in results.json' if lost(j) else '') + ')' for j in rd["judges"])
        j0 = rd["judges"][0] if rd["judges"] else {}
        ents = ", ".join(f"<code>{esc(e)}</code>" for e in j0.get("entities", []))
        txt = f'<li><span style="color:var({m["var"]})">{GLYPH[m["marker"]]}</span> <b>{esc(m["label"])}</b>: {esc(val)}, {verdict}. Judges: {esc(jv)}.'
        if j0.get("method") or j0.get("notes"):
            txt += f'<br><span class="small"><b>{esc(j0["label"])} measured</b> {ents or "nothing"}. {esc(j0.get("method", ""))} {esc(j0.get("notes", ""))}</span>'
        for j in rd["judges"][1:]:
            if j.get("method") or j.get("notes"):
                e2 = ", ".join(f"<code>{esc(e)}</code>" for e in j.get("entities", []))
                txt += f'<details class="other"><summary>{esc(j["label"])}\'s notes</summary><p class="small">Measured {e2 or "nothing"}. {esc(j.get("method", ""))} {esc(j.get("notes", ""))}</p></details>'
        li.append(txt + "</li>")
    body.append(f'<ul class="mres">{"".join(li)}</ul>')
    return f'<details class="q" id="{s}-{qid}"><summary>{" ".join(head)}</summary><div class="qbody">{"".join(body)}</div></details>'


# ---------------- findings, per scene ----------------
def fig(src, cap, cls="f"):
    return f'<figure class="{cls}"><img src="{esc(src)}" alt="{esc(cap)}" loading="lazy"><figcaption>{cap}</figcaption></figure>'


FIND = {
    "s06": f"""
<h4>Ground truth in doubt: q8, q12, q25</h4>
<div class="pair">
{fig("img/ann/s06-q12-towel.jpg", "q12: the crumpled towel's short side is 244 mm at the top (recorded) but about 204 mm at the bottom.")}
{fig("img/ann/s06-q25-parallax.jpg", "q25: the stack sits behind the tape; its base shows ~0.5 in above the tape's zero, so 4 7/8 in may overstate the height by up to ~12 mm.")}
{fig("img/ev/yuanguo-s06-q8.jpg", "q8: I count 23 to 24 containers in this photo; the record says 22 (exact match required).")}
</div>
<h4>Wording that allows another answer: q17, q19</h4>
<div class="pair">
{fig("img/ev/yuanguo-s06-q19.jpg", "q19: tape hooked on the ledge's overhanging lip. From the ledge's foot it would be about 67 mm; both models said 74 to 81 mm against 156 mm. q17 uses the same 'front edge of the raised ledge'.")}
</div>
<h4>Reconstruction errors</h4>
<div class="pair">
{fig("img/s06-q17-tri.jpg", "q17: Opus 5.5 placed the glass 69 mm from the ledge (truth 267 mm).")}
{fig("img/s06-q8-tri.jpg", "q8: Fable 5.2 (middle) painted its meshes with frames from the video, so labels stay readable; Opus 5.5 (right) used flat colours. Both miscount the containers: 18 and 16 against 22.")}
</div>""",
    "s10": f"""
<h4>Ground truth in doubt: q11</h4>
<div class="pair">
{fig("img/ev/yuanguo-s10-q11.jpg", "q11: tape below the grill shelf and hooked on the fence face; reading uncertain by about 1 in.")}
</div>
<h4>Wording that allows another answer: q3</h4>
<div class="pair">
{fig("img/ann/s10-q3-stake.jpg", "q3: the 'straight brown tree trunk with green tape' is a support stake. Both models answered 1.2 to 1.3 m against 756 mm.")}
</div>
<h4>Reconstruction errors</h4>
<div class="pair">
{fig("img/s10-q17-tri.jpg", "q17/q18: GPT-6.2 Sol put both chairs flush against the wall (right): 0 and 17.5 mm instead of 827 and 359 mm. Opus 5.5 (middle) put them too far out: 1,086 and 724 mm.")}
{fig("img/s10-q13-tri.jpg", "q13: neither model built the grey pot by the log at the back of the lawn: both 'not found'.")}
{fig("img/s10-q5-tri.jpg", "q5: Opus 5.5's bowl planter top is 19 mm above the ledge (truth 310 mm).")}
{fig("img/sol-drift.jpg", "Real video (top) vs GPT-6.2 Sol's render (bottom) at 3, 10, 16, 20, 24 and 30 s: Sol's camera follows the walk but is far off around 24 s.")}
</div>""",
}


# ---------------- scene section ----------------
def scene_section(s, d):
    sc = d["sc"]; models = d["models"]; st = stat[s]
    vids = [f'<figure><figcaption><b>Real video</b></figcaption><video src="media/{s}-input.mp4" poster="media/{s}-input.jpg" muted playsinline preload="metadata" controls></video></figure>']
    for m in models:
        vids.append(f'<figure><figcaption><span style="color:var({m["var"]})">{GLYPH[m["marker"]]}</span> <b>{esc(m["label"])}</b> ({esc(m["effort"])}), {esc(m["fmt"])} <span class="small">{m["n_obj"]:,} objects · solver {m["hours"]:.1f} h</span></figcaption><video src="media/{s}-{m["slug"]}.mp4" poster="media/{s}-{m["slug"]}.jpg" muted playsinline preload="metadata" controls></video></figure>')
    score = " · ".join(f'<span style="color:var({m["var"]})">{GLYPH[m["marker"]]}</span> {esc(m["label"])} <b>{st["score"][m["label"]]} of {st["n"]}</b> correct' + (f' ({st["nf"][m["label"]]} not found)' if st["nf"][m["label"]] else "") for m in models)
    removed = ", ".join(d["removed"])
    find = f'<details class="sub"><summary class="h3">What I found in {s}</summary>{FIND[s]}</details>' if s in FIND else ""
    return f"""<details class="scene" id="{s}" open><summary class="h2">{s.upper()} <span class="meta">{esc(sc["environment"])} · {sc["duration_s"]:.0f} s · {score}</span></summary>
<div class="body">
<h3 id="{s}-replay">Replay: real video and both models, in sync</h3>
<div class="ctl"><button type="button" class="play">Play all</button><button type="button" class="restart">Back to start</button><label>Speed <select class="rate"><option value="0.5">0.5×</option><option value="1" selected>1×</option><option value="2">2×</option></select></label><span class="small">The real video leads; drag its bar and the renders follow.</span></div>
<div class="trio" style="--n:{len(vids)}">{"".join(vids)}</div>
<details class="sub"><summary class="h3">About this scene</summary><p class="small">{esc(sc["summary"])} {st["n"]} questions kept of {st["written"]} written; removed because the two judges disagreed: {esc(removed)}.</p></details>
<details class="sub"><summary class="h3">Every answer at a glance</summary>{chart(s, d)}</details>
{find}
<details class="sub" id="{s}-questions"><summary class="h3">Questions ({st["n"]}) <span class="small">(click a question in the chart to jump to it; "Play from here" replays that moment above)</span></summary>
{"".join(card(s, r, models) for r in d["rows"])}
</details>
</div></details>"""


s06, s10 = stat["s06"], stat["s10"]
sc_line = lambda s: " · ".join(f'{esc(m["label"])} <b>{stat[s]["score"][m["label"]]}/{stat[s]["n"]}</b>' for m in DATA[s]["models"])
n_doubt = sum(1 for s in CHECK for k, (kind, _) in CHECK[s].items() if kind == "doubt")
n_word = sum(1 for s in CHECK for k, (kind, _) in CHECK[s].items() if kind == "wording")
main = f"""
<details class="main"><summary class="lbl">Main findings</summary>
<ul>
<li><b>Scores are low.</b> s06: {sc_line("s06")} · s10: {sc_line("s10")} · s09: {sc_line("s09")} · s11: {sc_line("s11")}. No object group and no scene is fully correct.</li>
<li><b>The ground truth mostly holds.</b> I re-read the tape in all {n_checked} s06 and s10 questions: {n_ok} check out, {n_doubt} have a doubtful truth value and {n_word} have wording that allows another answer (pictures in each scene's "What I found").</li>
<li><b>The two judges agree</b> on every question that was kept (largest gap {max(s06["judge_gap_max"], s10["judge_gap_max"]):.1f}% of the truth in s06 and s10). But Yuan had already removed {tot_removed} of {tot_written} questions ({tot_removed / tot_written * 100:.0f}%) across the four scenes because the judges disagreed on them.</li>
<li><b>results.json hides the Opus judge's doubts.</b> In {n_lost} of {n_judged} judge readings ({n_lost_focus} in s06 and s10) the Opus judge marked its own answer "ambiguous" or "approximate"; results.json lists all of them as "ok". The question cards show the judge's own status.</li>
<li><b>Most wrong answers are reconstruction errors</b>: objects missing, chairs and pots in the wrong place, or the camera path drifting.</li>
</ul></details>"""

# --------------- page ---------------
CSS = (S / "style.css").read_text()
JS = (S / "script.js").read_text()
jump = " · ".join(f'<a href="#{s}-replay">{s}</a>' for s in SCENES)
page = f"""<title>Yuan Guo Scenes</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=Space+Grotesk:wght@500;700&display=swap">
<meta name="claude:viewport-fit-sides" content="cover">
<style>{CSS}</style>
<div class="wrap">
<h1>Yuan Guo Scenes</h1>
<p class="lead">Four scenes from the Round-3 Drive folder "Yuan Guo", each reconstructed by two models and measured by two judges. s06 and s10 are checked in detail.</p>
<div class="btns"><button type="button" onclick="tog(true)">Expand all</button><button type="button" onclick="tog(false)">Collapse all</button><span class="jump">Video replay: {jump}</span></div>
{main}
{"".join(scene_section(s, DATA[s]) for s in SCENES)}
<p class="small foot">Source: Drive folder "Yuan Guo" (2,373 files, downloaded Dec 16; MD5 identical). Inputs tone-mapped to SDR with the kit's normalize_video.py; renders as delivered. Truth, bounds, judge values and verdicts are from each scene's scene.json and results.json; judge notes from judge/*/logs/*.result.json.</p>
</div>
<div id="lb" hidden><img alt=""></div>
<script>{JS}</script>
"""
(PAGE / "index.html").write_text(page)
print("wrote", len(page), "bytes")
