#!/bin/bash
# Rebuild bench/media/mot-coupled.{mp4,jpg} (v2): realistic desk scene, walnut box moved / resized,
# 5 exact distances + box volume (mesh) + box mass. Needs the r2s-base sif (Blender 4.5, PIL, ffmpeg) and network
# for the CC0 Poly Haven textures/HDRI (md5-checked). CPU render: ~45 min with 3 x 48 threads.
set -euo pipefail
S=${SIF:-/local1/bryanzhou008/3d/eval-sandbox/image/r2s-base.sif}; W=${WORK:-$PWD/_work}; D=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$W/frames" "$W/proj" "$W/out" "$W/home"
cp "$D"/plan2.py "$D"/render2.py "$D"/overlay2.py "$D"/gen_textures.py "$D"/fetch_assets.py "$D"/books.json "$W/"; cd "$W"
python3 -I fetch_assets.py assets studio_small_09,fine_grained_wood,oak_veneer_01
X="apptainer exec --containall --no-home --env RDEV=CPU,RTHREADS=48,HOME=/w/home -B $W:/w --pwd /w $S"
B="blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P render2.py --"
$X python3 -I gen_textures.py assets/gen books.json
$X $B props                                     # exact box volume (evaluated mesh) + mass -> props.json
$X python3 -I plan2.py
$X $B render plan2.json proj 0 449 1440 900 0   # projections + visibility only
for r in "0 149" "150 299" "300 449"; do set -- $r; $X nice -n 15 $B render plan2.json frames $1 $2 1440 900 128 > "frames/log_$1.txt" 2>&1 & done; wait
$X python3 -I overlay2.py plan2.json proj/proj_0000_0449.json frames out
$X ffmpeg -v error -y -framerate 30 -i out/o%04d.png -an -map_metadata -1 -vf format=yuv420p -c:v libx264 -preset slow -crf 24 -profile:v high -movflags +faststart mot-coupled.mp4
$X ffmpeg -v error -y -i out/o0125.png -q:v 3 mot-coupled.jpg
echo "built $W/mot-coupled.mp4 and $W/mot-coupled.jpg"
