# r3.sh CLIP GPU FRAMES OUTDIR W H SAMPLES
S=/local1/bryanzhou008/3d/eval-sandbox/image/r2s-base.sif; CUDA_VISIBLE_DEVICES=$2 nice apptainer exec --nv -B /local1,/data2 $S blender -b --factory-startup --python scene3.py -- $1 $2 $3 $4 $5 $6 $7 2>&1 | grep -E "^FRAME|^PROP|Error|Traceback|line " | tail -14
