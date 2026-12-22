S=/local1/bryanzhou008/3d/eval-sandbox/image/r2s-base.sif; O=/local1/bryanzhou008/3d/eval-sandbox/jobs/gpt63astra/IMG_2008-blender/artifacts/output; T=/local1/bryanzhou008/3d/bench-site/tasks12
X="apptainer exec --containall --no-home --net --network none --env HOME=/w/home -B $T:/w -B $O:/o:ro --pwd /w $S nice -n 12"
ex() { $X blender -b --factory-startup --disable-autoexec /o/scene.blend --python-exit-code 1 -P extract.py -- "$@"; }
