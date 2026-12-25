#!/bin/bash
# run the commands of a file, N at a time, inside a work folder; one log per command
# usage: jobs.sh WORKDIR N JOBFILE   (each line: name|command)
W="$1"; N="$2"; F="$3"
cd "$W" || exit 1; mkdir -p log
export NUMBA_CACHE_DIR="$W/numba" PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
run() { IFS='|' read -r n c <<< "$1"; s=$(date +%s); if bash -c "$c" > "log/$n.log" 2>&1; then r=ok; else r=FAILED; fi; echo "$r $n $(( $(date +%s) - s ))s"; }
export -f run
grep -v '^\s*$' "$F" | xargs -d '\n' -P "$N" -I{} bash -c 'run "$1"' _ {}
echo "JOBS DONE $(date -u +%H:%M:%S)"
