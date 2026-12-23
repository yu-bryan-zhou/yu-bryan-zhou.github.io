# sx.sh CLIP GPU f0:f1 NWORKERS : surfacing
for k in $(seq 0 $(($4-1))); do CUDA_VISIBLE_DEVICES=$2 OMP_NUM_THREADS=2 nice /local1/bryanzhou008/miniconda3/envs/q0-preview-policy/bin/python surf3.py $1 $3 $k $4 & done; wait
