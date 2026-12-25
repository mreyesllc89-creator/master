#!/bin/bash
# item 1: rule C through the unchanged calib_analyze.py, one host at a time (1 process; its --one subprocesses run while the parent waits)
W=/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt
P=$W/fgft/analysis/rulec_progress.txt
echo "START $(date -u +%FT%TZ)" >> $P
for h in xpw xpw23 apex hrd danny gvl fgds amvi fgv5 trsi; do
  t0=$(date +%s)
  echo "RUN $h $(date -u +%FT%TZ)" >> $P
  (cd $W && python3 -I $W/calib_analyze.py fgft_$h > $W/fgft/analysis/logs/rulec_$h.log 2>&1)
  rc=$?
  echo "DONE $h rc=$rc $(( $(date +%s) - t0 ))s" >> $P
done
echo "ALL DONE $(date -u +%FT%TZ)" >> $P
