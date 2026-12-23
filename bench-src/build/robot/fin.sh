# fin.sh clip... : grade, encode (960 x 720, h264, yuv420p, faststart, no audio, no metadata, under 880 KB) and write the poster
FF=/local1/bryanzhou008/3d/tools/ytdlp-venv/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2; P=/local1/bryanzhou008/miniconda3/bin/python; mkdir -p media graded
declare -A PO=([ok_A]=120 [dist_A]=59 [mass_A]=62 [size_A]=54 [ok_B]=155 [dist_B]=54 [mass_B]=68 [size_B]=60)
for c in "$@"; do
  rm -f graded/$c/*.png; nice $P grade.py $c graded/$c; O=media/sim-$c.mp4; V="-an -c:v libx264 -preset veryslow -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -map_metadata -1 -fflags +bitexact -flags:v +bitexact -movflags +faststart"
  nice $FF -loglevel error -y -framerate 30 -i graded/$c/%04d.png $V -crf ${CRF:-18} $O; z=$(stat -c %s $O)
  if [ $z -gt 880000 ]; then for p in 1 2; do nice $FF -loglevel error -y -framerate 30 -i graded/$c/%04d.png $V -b:v 1300k -maxrate 2600k -bufsize 2600k -pass $p -passlogfile look/pass_$c $([ $p = 1 ] && echo "-f mp4 /dev/null" || echo $O); done; fi
  $P -c "
from PIL import Image; Image.open('graded/$c/%04d.png'%${PO[$c]}).convert('RGB').save('media/sim-$c.jpg',quality=88,optimize=True,progressive=True)"
  echo "$c $(stat -c %s $O) bytes, poster frame ${PO[$c]} $(stat -c %s media/sim-$c.jpg) bytes"
done
