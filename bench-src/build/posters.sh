#!/bin/bash
# Poster frames: one moment per scene (40% of the way in), the same for the real video and every render.
cd "$(dirname "$0")/../site/media" || exit 1
FF=/local1/bryanzhou008/3d/round2-runs/_bin/ffmpeg
for inp in *-input.mp4; do
  k=${inp%-input.mp4}
  n=$(/local1/bryanzhou008/3d/round2-runs/_bin/ffprobe -v error -select_streams v:0 -count_packets -show_entries stream=nb_read_packets -of csv=p=0 "$inp" | tr -d ,)
  t=$(python3 -c "print(round($n*0.4/30,2))")
  for v in "$k"-*.mp4; do "$FF" -v error -y -ss "$t" -i "$v" -frames:v 1 -q:v 4 "${v%.mp4}.jpg"; done
done
