#!/bin/bash
# Stage A of the filter time-settings search (FGFT_SPEC.md): every cell of every host, sequentially, with
# 2 worker processes each (the machine is shared). Resumable: a cell whose output parquet exists (non-empty) is skipped.
# Logs: fgft/logs/<host>_<PAIR>_<TF>.log; progress: fgft/progress.txt ("DONE host PAIR TF seconds" per cell,
# "SKIP ..." for the cells found done, "FAIL host PAIR TF rc=.. after ..s: see <log>" for a failed cell).
# A failed cell does NOT stop the run: the next cells run; the exit code is 1 at the end when any cell failed
# ("ALL DONE ... with N FAILED cell(s): ..."); re-running the script skips the done cells and re-runs the failed ones.
# Usage: bash run_stage_a.sh [HOST ...]   (default: all ten hosts, in the order below)
#   FGFT_ONLY="host PAIR TF"   run that one cell only (smoke test / re-run of one cell); overrides the HOST arguments
#   FGFT_W=dir                 the work dir (default the real one; the tests point it at a mirror with a fake runner)
set -u
W="${FGFT_W:-/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt}"
HOSTS="${*:-xpw xpw23 apex hrd danny gvl fgds amvi fgv5 trsi}"
PAIRS="BTC XAU"
TFS="15 60 240"
if [ -n "${FGFT_ONLY:-}" ]; then
  # shellcheck disable=SC2086
  set -- $FGFT_ONLY
  if [ $# -ne 3 ]; then
    echo "FGFT_ONLY must be 'host PAIR TF' (got '$FGFT_ONLY')" >&2
    exit 2
  fi
  HOSTS=$1
  PAIRS=$2
  TFS=$3
fi
WORKERS=2
LOGS=$W/fgft/logs
PROG=$W/fgft/progress.txt
mkdir -p "$LOGS" "$W/out" "$W/fgft/perm_cache"
echo "START $(date -u +%Y-%m-%dT%H:%M:%SZ) hosts: $HOSTS pairs: $PAIRS tfs: $TFS workers: $WORKERS" >> "$PROG"
nfail=0
failed=""
for host in $HOSTS; do
  for pair in $PAIRS; do
    for tf in $TFS; do
      out="$W/out/calib_fgft_${host}_${pair}_${tf}.parquet"
      if [ -s "$out" ]; then
        echo "SKIP $host $pair $tf (output exists)" | tee -a "$PROG"
        continue
      fi
      log="$LOGS/${host}_${pair}_${tf}.log"
      t0=$(date +%s)
      echo "RUN $host $pair $tf $(date -u +%Y-%m-%dT%H:%M:%SZ) load $(cut -d' ' -f1 /proc/loadavg)" | tee -a "$PROG"
      python3 -I "$W/fgft/calib_fgft.py" "$host" "$pair" "$tf" --workers $WORKERS > "$log" 2>&1
      rc=$?
      t1=$(date +%s)
      if [ $rc -ne 0 ] || [ ! -s "$out" ]; then
        echo "FAIL $host $pair $tf rc=$rc after $((t1 - t0))s: see $log" | tee -a "$PROG"
        tail -5 "$log"
        nfail=$((nfail + 1))
        failed="$failed $host/$pair/$tf"
        continue
      fi
      echo "DONE $host $pair $tf $((t1 - t0))" | tee -a "$PROG"
    done
  done
done
if [ $nfail -ne 0 ]; then
  echo "ALL DONE $(date -u +%Y-%m-%dT%H:%M:%SZ) with $nfail FAILED cell(s):$failed (re-run this script: done cells are skipped)" | tee -a "$PROG"
  exit 1
fi
echo "ALL DONE $(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a "$PROG"
exit 0
