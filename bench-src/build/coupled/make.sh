#!/bin/bash
# Rebuild bench/media/mot-coupled.{mp4,jpg} (v4): ordinary desk, laptop as main object, one walnut box moved / resized, 8 exact lengths + box volume.
# Needs the r2s-base sif (Blender 4.5, PIL, ffmpeg) and network for the CC0 Poly Haven textures/HDRI (md5-checked).
set -euo pipefail
S=${SIF:-/local1/bryanzhou008/3d/eval-sandbox/image/r2s-base.sif}; W=${WORK:-$PWD/_work}; D=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$W"/{frames,proj,out,home}; cp "$D"/*.py "$D"/*.json "$W/"; cd "$W"
python3 -I fetch_assets.py assets studio_small_09,fine_grained_wood,oak_veneer_01
run() { apptainer exec --containall --no-home --env RDEV=CPU,RTHREADS=36,HOME=/w/home,PART=${PART:-0/1} -B "$W:/w" --pwd /w "$S" nice -n 15 "$@"; }
bl() { run blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P render4.py -- "$@"; }
run python3 -I gen_textures.py assets/gen books.json; run python3 -I gen_textures3.py assets/gen
bl props; run python3 -I plan4.py                     # exact box volume from the mesh, then layout + gaps
bl render plan4.json proj 0 449 1440 900 0            # projections + line visibility
for k in 0 1 2 3; do PART=$k/4 bl render plan4.json frames 0 449 1440 900 96 > "frames/log$k.txt" 2>&1 & done; wait
run python3 -I overlay4.py plan4.json proj/proj_0000_0449.json frames out 0 449
run ffmpeg -v error -y -framerate 30 -i out/o%04d.png -an -map_metadata -1 -vf format=yuv420p -c:v libx264 -preset slow -crf 23 -profile:v high -movflags +faststart mot-coupled.mp4
run ffmpeg -v error -y -i out/o0125.png -q:v 3 mot-coupled.jpg
