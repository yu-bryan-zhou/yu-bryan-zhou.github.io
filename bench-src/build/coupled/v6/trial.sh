# trial.sh NAME 'JSON layout' frames...   label the test stills with a trial layout -> test/tr_NAME.png (2 columns at page size)
cd /local1/bryanzhou008/3d/bench-site/coupled-video/v6; P=/local1/bryanzhou008/miniconda3/bin/python; n=$1; export LAB="$2"; shift 2; rm -f test/tr_$n/*.png; $P -I overlay6.py check plan6.json test/pj/proj.json
for f in "$@"; do $P -I overlay6.py draw plan6.json test/pj/proj.json test/fs test/tr_$n $f $f & done; wait
$P -I - $n "$@" <<'Q'
import sys
from PIL import Image
n,F=sys.argv[1],sys.argv[2:]; S=Image.new('RGB',(870*2+8,(512+8)*((len(F)+1)//2)))
for i,f in enumerate(F): S.paste(Image.open(f'test/tr_{n}/o{int(f):04d}.png').resize((870,512),Image.LANCZOS),((i%2)*878,(i//2)*520))
S.save(f'test/tr_{n}.png')
Q
