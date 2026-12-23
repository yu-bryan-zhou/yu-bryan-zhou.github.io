# join6.sh GPU...   more cards join a running seq6.sh and take parts from the same list
cd /local1/bryanzhou008/3d/bench-site/coupled-video/v6; O=$PWD/frames6; N=${N:-16}; SPP=${SPP:-256}
for g in "$@"; do (for p in $(seq 0 $((N-1))); do mkdir $O/.q/$p 2>/dev/null || continue; echo "$(date +%T) gpu $g part $p"; PART=$p/$N TAIL=2 ./r.sh $g render $PWD/plan6.json $O 1740 1024 $SPP < /dev/null; done) & done; wait
