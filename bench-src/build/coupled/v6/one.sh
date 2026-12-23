# one.sh frames...   label the test stills in test/st -> test/so
cd /local1/bryanzhou008/3d/bench-site/coupled-video/v6; P=/local1/bryanzhou008/miniconda3/bin/python; mkdir -p test/so test/fs
$P -I - "$@" <<'Q'
import json,sys,os
pl=json.load(open('plan6.json'))['frames']; first={}; S=[first.setdefault(tuple(round(v,6) for v in f['box'].values()),i) for i,f in enumerate(pl)]
for a in sys.argv[1:]:
    i=int(a); t=f'test/fs/f{S[i]:04d}.png'
    if os.path.lexists(t): os.remove(t)
    os.symlink(os.path.abspath(f'test/st/f{i:04d}.png'),t)
Q
for f in "$@"; do $P -I overlay6.py draw plan6.json test/pj/proj.json test/fs test/so $f $f & done; wait
