. ./run.sh; FF=/local1/bryanzhou008/3d/tools/ytdlp-venv/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2
rm -rf p rgb inp; mkdir -p p rgb inp to out
$FF -v error -y -ss 106 -i $O/render.mp4 -frames:v 900 -vf "crop=1080:1080:0:430" -q:v 2 -start_number 3180 rgb/%05d.jpg &
$FF -v error -y -ss 106 -i ../homesite/bench/media/cook-input.mp4 -frames:v 900 -vf "crop=540:540:0:215,scale=1080:1080:flags=lanczos" -q:v 2 -start_number 3180 inp/%05d.jpg &
for k in 0 1 2 3 4 5 6 7 8; do a=$((3180+k*100)); b=$((a+100)); ex p $a $b 1 > p/log$k.txt 2>&1 & $X python3 -I exr2npz.py p $a $b > p/conv$k.txt 2>&1 & done; wait
ls p/*.npz | wc -l
for k in 0 1 2 3 4 5 6 7 8 9 10 11 12; do $X python3 -I draw.py to test $k 2>&1 | grep -v WARN | tail -3 & done; wait
/local1/bryanzhou008/miniconda3/bin/python -I sheet.py to; echo READY
