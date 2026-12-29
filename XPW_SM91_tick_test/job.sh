IFS='|' read d s v x <<< "$1"; set -- $v; m=$1; shift
echo "$d sig=$s [$v] [$x] :: $(./sim ../data/$d.bin 300 $m InpSigMode=$s "$@" $x)"
