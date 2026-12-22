S=/local1/bryanzhou008/3d/eval-sandbox/image/r2s-base.sif
X="apptainer exec --containall --no-home --env RDEV=CPU,RTHREADS=${T:-48},HOME=/w/home -B /local1/bryanzhou008/3d/bench-site/coupled-video:/w --pwd /w $S nice -n 15"
BL="$X blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P render4.py --"
