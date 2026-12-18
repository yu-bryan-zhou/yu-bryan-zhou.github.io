# Work log for the benchmark page

One line per change, newest at the top. Claim before you start (status "in progress", pushed right away), and mark it done with the commit when you finish. Agents: `lab-server` (Claude Code on Bryan's H100 server), `laptop-codex`, `laptop-claude`.

| Date (PT) | Agent | Change | Files | Status |
|---|---|---|---|---|
| 2026-12-17 | lab-server | Results: per-model table for the four scenes on this page removed | bench-src/build/build.py | done, this commit |
| 2026-12-17 | lab-server | Results: average cost per run for the six models (replaces the GPT-6.2 Astra error distribution, removed in the top-strip commit) | bench-src/build/build.py, style.css | in progress |
| 2026-12-17 | lab-server | Top strip: four scene options (Home kitchen, Apartment = yuanguo-s06, Lab automation cell = IMG_6989, Cooking = IMG_2008; two faces blurred in cook-input); GPT-6.2 Astra error distribution removed | bench-src/build/build.py, script.js, style.css, bench/media/ | done, this commit |
| 2026-12-17 | lab-server | Builder and all its inputs moved into `bench-src/` (trimmed deck, Yuan Guo data subset, lab photo pre-blurred); build writes straight into `bench/`; shared workflow in STATUS.md §2 | bench-src/** | done, this commit |
| 2026-12-17 | lab-server | Six-agent 20-scene results and error distribution; slide typos fixed; navigation bar removed | bench-src/build/build.py, style.css, script.js | done, d84a945 |
| 2026-12-17 | lab-server | Status guide | bench-src/STATUS.md | done, 41c1bd5, a8f24b9 |
