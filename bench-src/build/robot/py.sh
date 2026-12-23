# run a python script in the container (no GPU)
OMP_NUM_THREADS=1 nice apptainer exec -B /local1,/data2 /local1/bryanzhou008/3d/eval-sandbox/image/r2s-base.sif python3 "$@"
