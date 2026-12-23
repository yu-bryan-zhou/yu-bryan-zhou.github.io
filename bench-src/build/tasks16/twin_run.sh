#!/bin/bash
# twin_run.sh GPU script.py args...
G=$1; S=$2; shift 2; cd /local1/bryanzhou008/3d/bench-site/twin
SIF=/local1/bryanzhou008/3d/eval-sandbox/image/r2s-base.sif
CUDA_VISIBLE_DEVICES=$G CUDA_DEVICE_ORDER=PCI_BUS_ID nice apptainer exec --nv --cleanenv --env CUDA_VISIBLE_DEVICES=$G,CUDA_DEVICE_ORDER=PCI_BUS_ID,PYTHONNOUSERSITE=1${EXTRA:+,$EXTRA} -B /local1/bryanzhou008/3d $SIF blender -b --factory-startup --disable-autoexec -P $S -- "$@"
