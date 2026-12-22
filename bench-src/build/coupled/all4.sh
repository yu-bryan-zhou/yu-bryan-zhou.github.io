. ./run4.sh
$BL render plan4.json proj4 0 449 1440 900 0 > proj4/log.txt 2>&1 &
for k in 0 1 2 3 4 5; do T=26; . ./run4.sh; ${BL/--env /--env PART=$k/6,} render plan4.json frames4 0 449 1440 900 96 > frames4/log$k.txt 2>&1 & done; wait
grep -h "Error" frames4/log*.txt | head -3; echo RENDERED
