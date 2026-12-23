# stills.sh SPP frames...   render single plan frames on the free cards and label them -> test/st
cd /local1/bryanzhou008/3d/bench-site/coupled-video/v6; spp=$1; shift; mkdir -p test/st; i=0; G=(${GPUS:-3 2 4}); for f in "$@"; do g=${G[$((i % ${#G[@]}))]}; echo "$g $f"; i=$((i+1)); done > test/st/list
for g in "${G[@]}"; do (grep "^$g " test/st/list | while read _ f; do ./r.sh $g look $PWD/test/st/f$(printf %04d $f).png full 1740 1024 $spp $f < /dev/null | grep -iE "error|line [0-9]"; done) & done; wait
