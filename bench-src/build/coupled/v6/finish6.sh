# finish6.sh   labels, video, poster and contact sheet from frames6/ (run after seq6.sh)
cd /local1/bryanzhou008/3d/bench-site/coupled-video/v6; P=/local1/bryanzhou008/miniconda3/bin/python; F=/local1/bryanzhou008/3d/tools/ytdlp-venv/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2; CRF=${CRF:-19}
$P -I -c "
import json,glob
d={}; [d.update(json.load(open(p))) for p in sorted(glob.glob('frames6/proj[0-9]*.json'))]; json.dump(d,open('proj6.json','w')); print('box states',len(d))"
$P -I ride6.py plan6.json proj6.json | tail -1; $P -I overlay6.py check plan6.json proj6.json
rm -f out6/o*.png; for k in $(seq 0 29); do nice $P -I overlay6.py draw plan6.json proj6.json frames6 out6 $((k*15)) $((k*15+14)) & done; wait; ls out6/o*.png | wc -l
$F -v error -y -framerate 30 -i out6/o%04d.png -an -map_metadata -1 -fflags +bitexact -flags:v +bitexact -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset veryslow -crf $CRF -tune film -profile:v high -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart mot-coupled.mp4
$P -I - <<'Q'
from PIL import Image
Image.open('out6/o0000.png').convert('RGB').save('mot-coupled.jpg', quality=88, optimize=True, progressive=True)
F=(0,90,150,210,280,350,400,440); S=Image.new('RGB',(870*2+10,(512+10)*4-10),(20,20,22))
for i,f in enumerate(F): S.paste(Image.open(f'out6/o{f:04d}.png').resize((870,512),Image.LANCZOS),((i%2)*880,(i//2)*522))
S.save('sheet.png',optimize=True)
Q
ls -la mot-coupled.mp4 mot-coupled.jpg sheet.png; $F -i mot-coupled.mp4 2>&1 | grep -E "Stream|Duration"
