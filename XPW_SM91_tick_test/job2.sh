IFS='|' read d tf s x <<< "$1"
echo "$d|$tf|$s|$x|$(./sim ../data/$d.bin $tf real realfill=1 InpSigMode=$s $x)"
