# seq6.sh   renders every box state of the clip once; the cards in GPUS take parts from a shared list. Finished frames are skipped, so it can be restarted.
cd /local1/bryanzhou008/3d/bench-site/coupled-video/v6; O=$PWD/frames6; N=${N:-16}; SPP=${SPP:-256}; mkdir -p $O; rm -rf $O/.q; mkdir $O/.q
for g in ${GPUS:-2 4}; do (for p in $(seq 0 $((N-1))); do mkdir $O/.q/$p 2>/dev/null || continue; echo "$(date +%T) gpu $g part $p"; PART=$p/$N TAIL=2 ./r.sh $g render $PWD/plan6.json $O 1740 1024 $SPP < /dev/null; done) & done; wait; ls $O/f*.png | wc -l
