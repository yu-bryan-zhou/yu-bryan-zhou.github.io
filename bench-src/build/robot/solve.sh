# solve.sh GPU h [clip t0]... : the spills one after another on one GPU
g=$1; h=$2; shift 2; [ $# -eq 0 ] && set -- size_A .55 mass_A 1.30 mass_B 1.45 size_B .55
while [ $# -gt 0 ]; do rm -rf out/$1_fl; HMM=$h bash wpx.sh $g coffee.py $1 $2 5.17 > look/solve_$1.txt 2>&1; shift 2; done
