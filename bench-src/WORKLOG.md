# Work log for the benchmark page

One line per change, newest at the top. Claim before you start (status "in progress", pushed right away), and mark it done with the commit when you finish. Agents: `lab-server` (Claude Code on Bryan's H100 server), `laptop-codex`, `laptop-claude`.

| Date (PT) | Agent | Change | Files | Status |
|---|---|---|---|---|
| 2026-12-18 | lab-server | Evidence photos: 12 featured in Ground Truth, all 178 at the end (More examples); 5 patio photos with bystanders left out | bench-src/build/gt.py, build.py, src/evx*.json, bench/img/evx/* | done |
| 2026-12-18 | lab-server | Ground truth: size questions redrawn with dimension lines (ticked end marks) instead of circles; grid renamed "3D metrics", cut to 12 examples; captions show only the label; 18 examples with wrong marks removed | bench-src/build/gt.py, build.py, src/gtx/*, bench/img/gtx/* | done |
| 2026-12-18 | lab-server | Night courtyard tab: Gemini 4 Carbon tile from the s11 rerun (A6000) | bench-src/build/build.py, bench/media/courtyard-gemini4carbon.* | done |
| 2026-12-18 | lab-server | Ground Truth examples: one grid without kind headings (Bryan), order spaces out repeats of a scene and a kind; same for the end section | bench-src/build/gt.py, build.py, style.css | done |
| 2026-12-18 | lab-server | Biology lab tab: Opus 5.5 'Coming soon' tile captioned 'unbounded prompt' (CAPTION_NOTE); other IMG_1172 runs used the bench-top prompt | bench-src/build/build.py | done |
| 2026-12-18 | lab-server | Bathroom tab: GPT-6.3 Astra tile (A6000 batch, yiminwang-s04-astra63.tar); Carbon placeholder only | bench-src/build/build.py, bench/media/ym04-astra63.* | done |
| 2026-12-18 | lab-server | Ground Truth examples: 44 selected (every scene and kind) in mixed equal-height rows, portrait frames cropped 3:4 around the marks (3d/gt-illustrations/to_site.py); other 173 + old slide examples moved to a collapsed 'More examples' section at the end of the page | bench-src/build/gt.py, build.py, style.css, src/gtx/selected.json, bench/img/gtx/ | done |
| 2026-12-18 | lab-server | Ground Truth: 'Examples from our scenes' (217 illustrations, one per labelled question of 12 round-3 scenes, SAM 3 + yellow slide style; built by 3d/gt-illustrations/draw.py) for Bryan to subselect | bench-src/build/gt.py, build.py, style.css, script.js, src/gtx/index.json, bench/img/gtx/ | done |
| 2026-12-18 | lab-server | Pause/resume button on each video group (and click a video to toggle its group); viewer pauses stick when scrolling. Dorm room: GPT-6.3 Astra tile | bench-src/build/script.js, style.css, build.py, bench/media/xl02-astra63.* | done |
| 2026-12-18 | lab-server | Gym studio + Cubicle office: GPT-6.3 Astra tiles (A6000 batch runs) | bench-src/build/build.py, bench/media/xl06-astra63.*, xl04-astra63.* | done |
| 2026-12-18 | laptop-antigravity | Motivation: clearer titles and native SVG figures (barrel, loop, joint-consistency decay, and updated verification-asymmetry chart with Blueprint-Bench/BenchCAD, TerminalBench, and Lean verification); subtle minimum-floor tolerance note | bench-src/build/motfigs.py, build.py, gt.py, style.css | done |
| 2026-12-18 | lab-server | Living room: GPT-6.3 Astra tile (A6000 batch run). Xiao Liang tabs' placeholders now match the queued runs (Astra, Carbon, Sol; no Opus) | bench-src/build/build.py, bench/media/xl08-astra63.* | done |
| 2026-12-18 | lab-server | Barbecue area: Gemini 4 Carbon tile (A6000 run xiaoliang-s07-carbon4) replaces Coming soon | bench-src/build/build.py, bench/media/bbq-gemini4carbon.* | done |
| 2026-12-18 | lab-server | Parking garage: Gemini 4 Carbon tile (A6000 run xiaoliang-s03-carbon4) replaces Coming soon | bench-src/build/build.py, bench/media/garage-gemini4carbon.* | done |
| 2026-12-18 | lab-server | Results tables (study + cost): rows grouped by model family, GPT / Gemini / Claude, families by best score | bench-src/build/build.py | done |
| 2026-12-18 | lab-server | Cost table: GPT-6.3 Astra row and its 24 runs removed (Bryan), back to the six study agents | bench-src/build/build.py, src/costs/runs.csv | done |
| 2026-12-18 | lab-server | Parking garage tab: Claude Opus 5.5 and GPT-6.2 Sol tiles removed (input, Astra, Carbon soon) | bench-src/build/build.py | done |
| 2026-12-18 | lab-server | Task example: GPT-6.3 Astra (render + judged bench depth, GPT-6.2 Sol high), step 2 shows the output folder + run/sandbox facts, step 4 'Real-world metric'; Ground Truth tools: photos under one subtitle | bench-src/build/build.py, gt.py, style.css, src/judge/s11-astra63 | done |
| 2026-12-18 | lab-server | Tab rename: Office -> Cubicle office (Bryan) | bench-src/build/build.py | done |
| 2026-12-18 | lab-server | Rename Electronics bench -> Engineering lab (Bryan), top strip and scene grid | bench-src/build/build.py | done |
| 2026-12-18 | lab-server | Night courtyard tab: Carbon Coming soon tile (rerun on the A6000); portrait tabs with five tiles use five columns | bench-src/build/build.py, style.css | done |
| 2026-12-18 | lab-server | Tab rename: Office cubicle -> Office (Bryan) | bench-src/build/build.py | done |
| 2026-12-18 | lab-server | Top strip: Meal prep (sink) tab removed; Stovetop cooking -> Kitchen; Bathroom vanity -> Bathroom (Bryan). Scene grid's sink entry unchanged | bench-src/build/build.py | done |
| 2026-12-18 | lab-server | Rename Courtyard at night -> Night courtyard (Bryan), in the top strip, scene grid and scored-scene names | bench-src/build/build.py, STATUS.md | done |
| 2026-12-18 | lab-server | Tab rename: Dorm walk-through -> Dorm room (Bryan) | bench-src/build/build.py | done |
| 2026-12-18 | lab-server | Top strip: Cat corner tab gets GPT-6.3 Astra (A6000 run) | bench-src/build/build.py, bench/media | done |
| 2026-12-18 | lab-server | Cost-per-run table: GPT-6.3 Astra row (24 runs, same rule and pricing as the other rows) | bench-src/build/build.py, bench-src/src/costs/runs.csv | done |
| 2026-12-18 | lab-server | Top-strip tab names made distinct (Meal prep, Studio apartment, Stovetop cooking, Biology lab, Barbecue area, Robot arms, Office cubicle); scene grid sink/r6996 names kept in step | bench-src/build/build.py | done |
| 2026-12-18 | lab-server | Top strip: barbecue tab gets GPT-6.3 Astra (xiaoliang-s07, A6000 run) | bench-src/build/build.py, bench/media | done |
| 2026-12-18 | lab-server | Top strip: garage tab gets GPT-6.3 Astra (xiaoliang-s03, A6000 run); Carbon / barbecue Astra+Carbon as Coming soon tiles | bench-src/build/build.py, bench/media | done |
| 2026-12-17 | lab-server | Top strip: 10 more tabs (s11 Courtyard at night, IMG_6990, IMG_6996, cat corner, yuanyuan-s05, yiminwang-s04, xiaoliang-s08/s06/s04/s02), placeholder tiles for runs not done; IMG_6995 tab renamed Electronics bench and its grid media restored; phone tabs scroll sideways | bench-src/build/build.py, style.css, script.js, bench/media | done |
| 2026-12-17 | lab-server | Drag-to-seek progress bar under every video; in a synced group (top strip, pipeline, reconstruction rows) dragging any bar moves all its videos (mouse, touch, arrow keys). Ground Truth tools: the original product photos in both themes (no cut-outs, no dark-mode outline) | bench-src/build/script.js, style.css, gt.py | done, this commit |
| 2026-12-17 | lab-server | Top strip: Parts cabinet tab (IMG_6995: input, GPT-6.3 Astra GPU run, Gemini 4 Carbon, Gemini 4 Neon); no people | bench-src/build/build.py, bench/media | done, this commit |
| 2026-12-17 | lab-server | Top strip: two more tabs, Courtyard barbecue (xiaoliang-s07) and Parking garage (xiaoliang-s03): input, Opus 5.5, GPT-6.2 Sol, 16:9 three across (stacked on phones); no people, other cars' plates pre-blurred in the source; Astra + Carbon runs pending on the A6000 | bench-src/build/build.py, style.css, bench/media | done, this commit |
| 2026-12-17 | lab-server | Results: per-model table for the four scenes on this page removed | bench-src/build/build.py | done, this commit |
| 2026-12-17 | lab-server | Results: average cost per run for the six models, from our own 71 finished runs (bench-src/src/costs/runs.csv); top strip: fifth tab Biology lab bench (IMG_1172: Astra, Carbon, Sol; Opus 5.5 run in progress) | bench-src/build/build.py, bench-src/src/costs/ | done, this commit |
| 2026-12-17 | lab-server | Top strip: four scene options (Home kitchen, Apartment = yuanguo-s06, Lab automation cell = IMG_6989, Cooking = IMG_2008; two faces blurred in cook-input); GPT-6.2 Astra error distribution removed | bench-src/build/build.py, script.js, style.css, bench/media/ | done, this commit |
| 2026-12-17 | lab-server | Builder and all its inputs moved into `bench-src/` (trimmed deck, Yuan Guo data subset, lab photo pre-blurred); build writes straight into `bench/`; shared workflow in STATUS.md §2 | bench-src/** | done, this commit |
| 2026-12-17 | lab-server | Six-agent 20-scene results and error distribution; slide typos fixed; navigation bar removed | bench-src/build/build.py, style.css, script.js | done, d84a945 |
| 2026-12-17 | lab-server | Status guide | bench-src/STATUS.md | done, 41c1bd5, a8f24b9 |
