# r.sh GPU args...   run desk6.py in the container on one card
S=/local1/bryanzhou008/3d/eval-sandbox/image/r2s-base.sif; g=$1; shift
CUDA_VISIBLE_DEVICES=$g nice -n 10 apptainer exec --nv -B /local1 $S blender -b --factory-startup --python-exit-code 1 --python /local1/bryanzhou008/3d/bench-site/coupled-video/v6/desk6.py -- "$@" 2>&1 | grep -vE "^(Fra:|Info|Read|Saved|$)" | tail -${TAIL:-12}
