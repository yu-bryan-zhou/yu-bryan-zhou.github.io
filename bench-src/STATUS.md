# Benchmark page: guide for agents that work on it

Updated 2026-12-29. Replaces the guide of December 17. `WORKLOG.md` lists every change since.

- **Live page**: https://yu-bryan-zhou.github.io/bench/
- **Source**: `bench-src/` (edit this). **Built page**: `bench/` (generated, never edit by hand).
- This repository is public. No private notes, storage addresses, names of people who collected videos, or hidden test values in files, commits or commit messages.

## Build and publish

```
git pull --rebase                       # several agents and Bryan push to master
# add a line at the top of bench-src/WORKLOG.md: date, agent, change, files, status
cd bench-src/build && python3 build.py  # Python 3 with Pillow. Writes bench/index.html and bench/img/
git add -A bench bench-src && git commit -m "<what changed>"
git pull --rebase && git push           # if bench-src changed upstream, build again first
```

- `build.py` stops if a video it needs is missing. It deletes files in `bench/media` and `bench/img` that the page no longer uses. It never encodes videos.
- Conflict in `bench/`: settle `bench-src/`, then build again.
- Small commits, no force-push. Author `bryanzhou008`, no lines that name an AI tool.
- New figures, clips and sections go to a preview first and go live after Bryan agrees. Small changes that he asks for go live directly.

## Code

| File in `bench-src/build/` | Content |
|---|---|
| `build.py` | Page, results table (`STUDY`), scene tabs (`HERO_SETS`) |
| `../src/fm.json`, `bench/media/fm/` | Failure Modes: values and marks per example, one clip per row |
| `motfigs.py` | The four Motivation figures |
| `gt.py`, `figs.py`, `pptx2svg.py` | Ground truth section, scoring levels, drawings from slides |
| `style.css`, `theme.css`, `script.js` | Look (`theme.css` is loaded last and wins: colours, blocks, widths), video playback in step |
| `robot/`, `coupled/` | Scripts that render the robot clips and the desk clip |

## Look

- Dark only: background `#0e0f11`, text `#f4f4f2`, lines `#2e3237`, panels `#17191c`. Page width 1120 px, Motivation 920 px. Inter for text, Archivo for headings.
- No enlarged numbers, no small subtitles, no slogans, no navigation bar. Titles name the topic or finding.
- Check at 1280 px and 390 px width.
- Horizontal and vertical videos never share a row. A click pauses a video, nothing enlarges.

## Videos

- H.264, yuv420p, 30 frames per second, no sound, no metadata, faststart, with a `.jpg` still of the same name.
- GitHub Pages caches files for 10 minutes. A changed video gets a new name.
- Check frames spread over the whole clip for faces, reflections, names, number plates and addresses.
