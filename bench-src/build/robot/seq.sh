# seq.sh GPU SAMPLES clip:from:to ... : render sequences to frames/<clip>/, restart after a crash, skip frames that exist
g=$1; sp=$2; shift 2
for j in "$@"; do IFS=: read c a b <<< "$j"; mkdir -p frames/$c
  for try in 1 2 3 4 5 6; do n=$(for f in $(seq $a $((b-1))); do [ -s frames/$c/$(printf %04d $f).png ] || echo $f; done | wc -l); [ $n -eq 0 ] && break; bash r3.sh $c $g $a:$b frames/$c 1200 900 $sp >> look/seq_$c.txt 2>&1; [ $try -gt 1 ] && sleep 20; done
  echo "$(date +%T) $c $a:$b left $(for f in $(seq $a $((b-1))); do [ -s frames/$c/$(printf %04d $f).png ] || echo $f; done | wc -l)" >> look/seq.txt
done
