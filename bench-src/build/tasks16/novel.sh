. ./run.sh; until grep -q READY prep16.log; do sleep 2; done
NV() { $X blender -b --factory-startup --disable-autoexec /o/scene.blend --python-exit-code 1 -P novel.py -- "$@"; }
NV nv0 40 4165:0:1 > nv0.txt 2>&1 &
for k in 0 1 2 3 4 5 6 7; do L=$(python3 -I -c "
for f in range(4140+$k,4200,8):
    t=min(1,max(0,(f-4140-6)/46)); t=t*t*(3-2*t); print(f'{f}:{46*t:.4f}:{1+.2*t:.4f}',end=' ')"); NV nv 40 $L > nv$k.txt 2>&1 & done; wait
ls nv/*.png | wc -l; echo NVREADY
