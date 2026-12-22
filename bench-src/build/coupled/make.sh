#!/bin/bash
# Rebuild bench/media/mot-coupled.{mp4,jpg}: exact-geometry desk scene, one box moved / resized.
# Needs the r2s-base sif (Blender 4.5, PIL, ffmpeg). CPU render: ~20 min with 3 x 48 threads.
set -euo pipefail
S=${SIF:-/local1/bryanzhou008/3d/eval-sandbox/image/r2s-base.sif}; W=${WORK:-$PWD/_work}; D=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$W/frames" "$W/proj" "$W/out" "$W/home"; cp "$D"/plan.py "$D"/render_blend.py "$D"/overlay.py "$W/"; cd "$W"
X="apptainer exec --containall --no-home --env RDEV=CPU,RTHREADS=48,HOME=/w/home -B $W:/w --pwd /w $S"
$X python3 -I plan.py
$X blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P render_blend.py -- plan.json proj 0 449 1440 900 0
for r in "0 149" "150 299" "300 449"; do set -- $r; $X blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P render_blend.py -- plan.json frames $1 $2 1440 900 64 > "frames/log_$1.txt" 2>&1 & done; wait
$X python3 -I overlay.py plan.json proj/proj_0000_0449.json frames out
$X ffmpeg -v error -y -framerate 30 -i out/o%04d.png -an -map_metadata -1 -vf format=yuv420p -c:v libx264 -preset slow -crf 26 -profile:v high -movflags +faststart mot-coupled.mp4
$X ffmpeg -v error -y -i out/o0125.png -q:v 3 mot-coupled.jpg
echo "built $W/mot-coupled.mp4 and $W/mot-coupled.jpg"
