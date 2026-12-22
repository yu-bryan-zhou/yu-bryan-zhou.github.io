# Benchmark site: status and handoff, December 17, 2026

From the Claude Code session on the H100 lab server. It is for Bryan's Codex and Claude agents on his laptop, so they can work on the public site with the same context.

Live page: https://yu-bryan-zhou.github.io/bench/ (commit 482457f). Source: the `bench/` folder of the repo `yu-bryan-zhou/yu-bryan-zhou.github.io`, branch `master`.

The Dec 17 handoff packet (the zip Bryan sent) is the primary source on the benchmark. Read its `project-brief.md`, `presentation/all-slides.md` and `paper/paper.pdf` first. This file adds what the packet lacks: the site's code and state, Bryan's instructions for it, my view of the problem, and what is still unresolved.

## 0. Where everything is

| What | Where |
|---|---|
| Live page | https://yu-bryan-zhou.github.io/bench/ |
| Live page source | `git@github.com:yu-bryan-zhou/yu-bryan-zhou.github.io.git`, branch `master`: `bench/` is the built page, `bench-src/` the builder and this file |
| Builder inputs | `bench-src/src/` in this repository: `deck-slides.pptx` (slides 7, 8, 13, 14, 15, 44 of the Dec 14 deck), `deck/`, `evidence/`, `yg/`, `yg-data/` (the scene, result and judge files the page reads), `export-walkway/`, `tools/` |
| Work log | `bench-src/WORKLOG.md`: who is changing what right now |
| My project notes, unjudged runs, older copy of this guide | Bryan's Drive, the folder that holds the Dec 17 packet: `bench-site-handoff-2026-12-17.zip`, 1.37 GB, sha256 `9925280003ccc9a8bed878b86a981895e4bc2039bb53345c8bf307da6e6f66c0`. It also contains this file as `HANDOFF.md`. |
| Benchmark background | the Dec 17 packet zip in the same Drive folder: `project-brief.md`, `presentation/all-slides.md` (deck text and speaker notes), `presentation/proposal.pptx`, `paper/paper.pdf` |
| Scored scenes with ground truth | Drive `Round-3-Data-Collection` / `Yuan Guo`: `yuanguo-s06`, `s09`, `s10`, `s11`, each with `scene.json`, `results.json`, `evidence/`, `input/`, `recon/` |
| Collection instructions | https://docs.google.com/document/d/1h9hMLmVN8xMtsix-oo-ytwE4E9NiBv7Z_g95LX5k95o |
| Evaluation kit (public) | https://github.com/perception-last-exam/eval-infra-kit (Harbor guide: `harbor/README.md`; image `ghcr.io/perception-last-exam/r2s-base:0.3.2`) |
| Paper source (private) | `bryanzhou008/real2simbench_apple_review_icml27` |
| Pages on claude.ai (Bryan's account) | Eval Harness Guide, the source of the Protocol numbers: https://claude.ai/artifact/Kyo8rAyVPVyrZTegGcpnMH. Yuan Guo Scenes, per-question results for s06/s09/s10/s11: https://claude.ai/artifact/LEqTLB1yvP8FEL2qGMUiA5. Frontier reconstruction gallery: https://claude.ai/artifact/4LahnkMr64CQN27XPpZ2Y2. Index of every page: https://claude.ai/artifact/6eQq5gHhkSG19NKSCoX64z |

Drive folder IDs are left out of this public file because those folders are shared as "anyone with the link can edit". Ask Bryan for them. To build, unpack the zip's `bench-site/` and use its `build/`, `src/` and `site/media/`.

## 1. What is in the Drive zip (not needed to build)

| Path | What it is |
|---|---|
| `HANDOFF.md` | This file. |
| `bench-site/build/` | An older copy of the site builder (the current one is `bench-src/build/` in the site repo): `build.py` (page), `motfigs.py` (Motivation figures), `gt.py` (Ground Truth, tool cut-outs), `pptx2svg.py` (deck shapes to SVG), `style.css`, `script.js`, `posters.sh`. Files named `*.vN.*` are earlier versions kept for rollback. `deckfigs.py`, `figs.py` are no longer used. |
| `bench-site/src/` | Builder inputs: `deck/` (images taken from the pptx), `evidence/` (Bryan's measurement photos), `yg/` (frames and evidence crops from the Yuan Guo review page), `export-walkway/` (one exported Harbor task), `tools/` (screenshot and check scripts, and the Yuan Guo review page builder). |
| `bench-site/site/` | The built page exactly as it is live: `index.html`, `img/`, `media/` (all videos and posters). The builder does not re-encode videos, so keep `site/media/`. |
| `memory/` | My saved project notes from all sessions, one fact per file. `MEMORY.md` is the index. The ones that matter most here: `project-lab-pitch.md`, `feedback-bench-site-direction.md`, `feedback-html-page-style.md`, `feedback-reports-examples-failures.md`, `project-real2simbench.md`, `project-yuanguo-scenes.md`, `project-no-reconstruction-bound.md`. |
| `runs/` | GPT-6.3 Astra (max) and Gemini 4 Carbon (high) Harbor runs on Yuan's four scored scenes s06, s09, s10, s11, run overnight on the A6000. Only Harbor's format check has run on them; nobody has judged them yet. Each tar has a `SHA256SUMS` line. I scanned them for credentials: 22 pattern matches, all inside base64 image data or encrypted reasoning blobs in the Codex rollouts, so no real tokens. |

## 2. How to build, publish and work together

Everything needed to build is in this repository. Three agents push here: the Claude Code session on Bryan's lab server, and Codex and Claude Code on his laptop. Bryan also pushes (homepage, CV).

```
git pull --rebase
# read bench-src/WORKLOG.md; add a line for what you are about to change; commit and push that line first
python3 bench-src/build/build.py      # Python 3 + Pillow. Writes bench/index.html and bench/img/,
                                      # deletes img/ and media/ files the page no longer uses
# check desktop (1280), phone (390), light and dark: bench-src/src/tools/screens/ has Playwright scripts
git add -A bench bench-src
git commit -m "bench: <what changed>"
git pull --rebase                     # if bench-src changed upstream: rebuild, commit, then push
git push
```

Rules:
1. **`bench-src/` is the source; `bench/` is generated.** Never hand-edit `bench/index.html` or `bench/img/`. On a conflict in `bench/`, resolve `bench-src/` first, rebuild, and commit the rebuilt output.
2. **Claim before you change.** Add a dated line to `bench-src/WORKLOG.md` (who, what, which files) and push it before starting. Mark it done with the commit hash when you finish. Read the log before you start, and do not edit what someone else has claimed.
3. **Small commits, pushed often.** No force-push, ever.
4. **Commits:** author `bryanzhou008` only. No Co-Authored-By, session or "Generated with" lines.
5. **Videos** live in `bench/media/` (H.264, no audio, no metadata). The builder never re-encodes them, and fails if one it needs is missing. Check new photos and videos for faces, people and location stickers.
6. **Never post Drive folder IDs or links.** The project folders are editable by anyone with the link.
7. Pages serves with `max-age=600`. Check the live page with a cache-busting query, e.g. `?v=<commit>`.

## 3. The benchmark, in my words

A coding agent gets one phone video of a real scene and a sentence saying how much of it to rebuild. It writes code, in Blender, OpenUSD or glTF, that builds the scene at true scale. The output is geometry, a manifest with every object's mass, a camera for every frame and a render synced to the video. The agent can render and compare with the video as often as it likes. It never sees what will be measured.

Afterwards the team asks one question at a time, for example "gap between the peach and the nearer apple", "mass of the onion" or "how many eggs". A judge agent reads each answer from the submitted geometry, without the video or the reference. The reference was measured on site with tape, caliper, laser, scales, jugs and a probe thermometer, at about $10 per tool. A measurement passes within 10% (5% for some, exact for counts). An object passes when all its measurements pass, and a scene when all its measurements pass. 2D checks (pixel gaps, visible area, colour) compare rendered frames with real ones through the agent's own cameras.

Why it matters, as Bryan argues it in the deck:
1. **Perception is the binding constraint on visual coding.** Agents already write, render and debug detailed 3D scenes; some runs have over 4,000 parts. What they get wrong is perceptual: sizes, counts, gaps, contact, a missing handle, two nested bowls built as one. "A visual-coding task is a perception test in disguise." The same limit applies to agentic robotics, both for Real2Sim training data and for test-time "recreate, simulate, act".
2. **Asymmetry of verification.** Benchmarks that labs can hill-climb past human level are hard to generate and easy to verify (AIME answer keys, SWE-bench tests). Perception benchmarks have sat on the diagonal, because a human must label each answer at the same cost as producing it. Physical access to the scene is privileged information. A tape measure verifies in seconds what is very hard to infer from video, so hard tasks can keep being added cheaply.
3. **One scene couples every answer.** Single-question benchmarks (VSI-Bench and others) let a model get one number right by recall or by tuning it, with nothing checking the answers against each other. Here, enlarging an onion to fix its size shrinks its gap to the plate. The agent commits to one scene before it knows the questions, and nothing is rescaled. Object and scene scores expose inconsistency: at 90% per measurement, independent errors would still pass an object only 59% of the time (five checks) and a scene 7% (25 checks).
4. **Every perception skill at once.** Intrinsics, pose, detection, segmentation, counting, metric size, depth, object pose, materials, contact, tracking and state change all have to agree in one program. The weakest skill caps the score.

Where it stands (sources in the packet):
- **Paper (ICML review draft, 20 scenes, six agents):** best GPT-6.2 Astra at 21.3% of measurements and 3.7% of objects. No agent passes a whole scene, and 34.5% of Astra's measurements are off by more than half. The packet says these rates have not been reproduced from a frozen set of trials.
- **Deck slide 27 (25 scenes):** a GPT-6.3 Astra row whose speaker notes describe the 20-scene table. The packet says to keep the two sets apart.
- **Collection:** 572 recorded measurements in 41 scenes, from eight contributors. Only 367 are explicitly marked measured; 175 kitchen values are tentative.
- **The live site's Results table:** 8 judged runs on Yuan's s06, s09, s10 and s11, with Opus 5.5, Fable 5.2 and Sol 6.2. Totals: 20 of 124 measurements (16%), 0 of 38 objects, 0 of 8 scenes. I chose this small, fully traceable set over the paper's table because of the packet's caveats. Bryan has not ruled on it.

## 4. My assessment of the live page

Bryan's verdict on my work (verbatim): "your understanding of the whole problem and benchmark has really been quite limited by tunnel vision, you are overly fixiated on small details and missing the bigger picture ... we are trying to convince the fonrtier labs people to use our benchmark". He is right. I spent the day reproducing individual slides and moving figures between rows. Nobody worked on the argument the page should make.

A frontier-lab researcher gives the page about a minute and asks:
1. What does it measure, and is that a capability we care about?
2. Is it hard and far from saturated?
3. Is it real, and can I trust the ground truth and the judging?
4. Can I run it cheaply and reproducibly, and will the test set leak?
5. How do current models compare?

How the current page answers them:
- **No thesis or headline at the top.** The opening strip shows four good-looking kitchen videos (input, Astra 6.3, Carbon, Opus 5.5). Without a measurement next to them they suggest that agents already do this well, the opposite of the point. The "looks right, measures wrong" moment (bench depth built 460 mm, real 973 mm) is buried in Task step 4.
- **Motivation is a slide deck pasted into a page.** It has seven figures under slide-speak headings, and the slide typos are visible ("Mujuco", "privledged", "precice", "unrecoverabel", "GPT-6 Astra"). The four arguments in §3 are all there, but the reader has to find them.
- **The Results table was the weakest part.** It had three models on four scenes, with entries like "0.0% (0/1)", and GPT-6.3 Astra and Gemini 4 Carbon appeared in the videos but not in the table. Since Dec 17 evening it leads with the six-agent, 20-scene study.
- **The scenes overstate what is scored.** Ten scenes are shown, with synced reconstructions. Of these, only Garden walkway (s10) and Night courtyard (s11) are scored scenes, and the page shows just two of their reference values: bench depth 973.1 mm and wall to trellis post 69.8 mm. The other two scored scenes, s06 and s09, are not shown at all. The two bio-lab scenes have no questions drafted. As far as I know the home kitchen (IMG_2007) and the five robotics videos have no measurements usable on the page; check before relying on this. None of the ten reconstruction sets shows a verdict, so the failures that make the benchmark interesting cannot be seen there.
- **Ground Truth has the strongest quality evidence, at too much length.** It has 8 tools, 4 galleries of measurement kinds, 2D checks, evidence photos and 5 bullets.
- **Protocol is in good shape.** It is a compact table with the Harbor format, input, output, 6 h on one H100 80 GB, a pinned public image, central judging, held-out answers and tolerances.
- **Visual design.** Bryan's newest instruction: "I don't want a complete banner on top like [Task Motivation Scenes Results Ground Truth Protocol Expand all Collapse all], I want the page to be clean and easy to read, looking very professional, sharp and sleek, no cheap looking stuff ... or AI slop". The sticky nav bar, the Expand all / Collapse all buttons and the collapsible arrows all fall under this. So do the slide-drawn figures, whose type differs from the page's type.

## 5. What I would build next (my proposal; not yet approved by Bryan)

One argument, top to bottom, each part answering one of the questions in §4:
1. **Opening.** Name, one sentence, and one figure that carries the claim: the real frame, a frontier model's rebuild that looks right, and the hidden tape measurement with its verdict. Then one sentence of results. No nav banner.
2. **Task.** What goes in, what comes out, what stays hidden, how it is scored at three levels. The current Task pipeline figure is a good base.
3. **Why this benchmark.** The four arguments in §3, each as a short claim with one figure: the barrel and loop, the verification chart, coupled measurements, and the skills a scene program must get right. Robotics relevance (slides 8 and 44) supports claim 1. Use Bryan's slide figures, with headings written for the page rather than slide titles.
4. **Results.** A leaderboard at three levels, an error-size distribution (slide 28 style), then every failure with its picture and exact cause. Bryan's global rule: every failure shown individually, visually.
5. **Data and ground truth.** Domains and difficulty (night, glass, clutter, objects nobody can look up), the tools, evidence photos, and the reliability numbers: uncertainty at most a quarter of the tolerance, judge agreement, two-judge filtering.
6. **Run it.** The Harbor table, the command, what a lab returns, and that answers never leave the team.

## 6. Decisions

Made by Bryan on Dec 17, evening ("everything public on my website, fix typos yes", "quit being over cautious"):
- **Numbers:** everything public. Results now leads with the six-agent study on 20 scenes and GPT-6.2 Astra's error distribution, followed by the four-scene table.
- **Scenes and reference values:** everything public.
- **Typos:** fixed on the page ("MuJoCo", "Real2Sim", "precise", "unrecoverable", "privileged"). "GPT-6 Astra" is kept: it is a real, older model (the October pilot), not a typo.
- **Sections:** keep the collapsible sections for now ("yes for now").
- **Banner:** the navigation bar and the Expand all / Collapse all buttons are gone. A small theme switch sits in the header.

Still open:
1. **The benchmark's name.** The page uses the title "Precise Real-World Scene Reconstruction from Video" (Bryan, 2026-12-22). The packet's `background/naming/` lists the options.
2. **Who edits.** The laptop agents and the lab-server session both push to this repo. Agree on who owns the restructure in §5 before starting.
3. **Judging the overnight runs.** Judge the Astra 6.3 and Carbon runs in `runs/` so the four-scene table covers five models.

## 7. What I am struggling with

- **Losing the argument to the details.** See §4. Recovering it is the main job.
- **Reading short layout requests.** Several one-line requests had more than one reading, and I guessed wrong twice: which figures share a row, and where the robotics slide goes. When a request is ambiguous, ask with a concrete layout sketch.
- **No defensible headline number.** The strong numbers (paper, slide 27) carry caveats from the packet itself. The defensible ones are small. Judging the overnight Astra and Carbon runs would help most.
- **Figure fidelity.** LibreOffice rendering of the deck was refused on the lab server, so the Motivation drawings come from my own pptx-to-SVG converter (`pptx2svg.py`). It supports groups, rectangles, rounded rectangles, ellipses, arcs, arrows, connectors, pictures and text, and fails on anything else. The deck uses Helvetica Neue; the page falls back to Helvetica or Arial. Re-drawing the key figures natively in the page's own style would look sharper.
- **Repository weight.** The videos live as plain files in Bryan's personal site repo, about 100 MB so far; every replaced video adds to its history. Git LFS is not an option because Pages serves LFS pointers, not files.
- **Quality claims I have not re-traced.** The Ground Truth bullets "126 of 127 readings matched an exact geometry script within 0.1%" and "29 of 91 queries dropped because two judges disagreed" come from earlier sessions' checks of Yuan's scenes. Re-verify them before the page leans on them.

## 8. Bryan's rules that apply to this work (verbatim where quoted)

- Site goals: "1. the diversity of our dataset", "2. difficulty", "3. quality ... our data collection procedures guarentee quality", "4. ease of use ... follows tb4.1 and other benchmark conventions, standardized running procedures".
- Style: "very very clean and technical, no claude style business type of stuff like x3 parllel big numbers, or childish and non technical tiltes lik Why this benchmark and subtexts, defensive texts, texts that talk about details, and middle dots"; "also no title break into two lines"; "check the style of the webpage for https://yu-bryan-zhou.github.io/"; "make if very clear, professional, easy to read, no stupid things or redundant text"; "reduce text significantly"; "the Protocol secton has wway too much detail, nobody has time for that"; plus the no-banner and no-AI-slop instruction in §4.
- On figures: "I think the visuals you generated on the webpage are of much lower quality actually than my original images in the slides. you should use those real images when you can"; his slide figures are "a lower floor"; "make it less slide like, remove boarders around figures and unify the background color so we support both dark and light versions for all figures"; "adjust the text size and figure size so everything naturally fits into the webpage, not like a slide deck".
- Layout he asked for today: the barrel and the asymmetry-of-verification chart on the same row. The loop is not inside the barrel figure. The robotics training/test-time figure is in the same row as visual coding. The barrel heading reads "Visual coding and agentic robotics are both bottlenecked by precise perception". In the top strip, Claude Opus 5.5 replaced Gemini 4 Neon ("Claude 5.2 fable or 5.5 opus if you have"). The Fable 5.2 run on that kitchen stopped before producing a scene.
- Reports and pages in general (`~/.claude/CLAUDE.md`): "ample examples and explicitly show all failures visually ... concise text and much more visual examples".
- Privacy: no personal emails on pages; check photos for faces, people, location stickers and EXIF. Internal handoff media stays internal unless cleared. Never link the HF dataset `shirman/exploitgym-answers`.
- Commits: author `bryanzhou008` only, no AI attribution lines anywhere, including PR text.
- Model naming in our own text: "GPT-6.2 Astra", not "GPT-6 Astra".

## 9. Site history today

| Commit | Change |
|---|---|
| c904652 | First page at `/bench`: synced kitchen strip, Task pipeline, Motivation, Scenes with synced reconstructions, Results, Ground Truth, Protocol. |
| bdb8013 | Ground Truth tools, kinds of measurement, evidence photos; "what makes them hard" and failure galleries; Protocol key numbers. |
| 668ea5a | Tools shown with the deck's slide 26 photos. |
| 28b9c2c, 52b156a | Motivation figures taken from slides 7, 13, 44, 15 and 14, then redrawn exactly as in the deck. |
| 545e4e0 | Motivation rebuilt as page content, light and dark colours, tool cut-outs. |
| a14a6ac to 482457f | Barrel and chart on one row; robotics slide 8 added; loop moved out of the barrel figure; top strip now uses Opus 5.5. The current state is a 2×2 grid (barrel and chart, then the visual-coding loop and robotics). |
