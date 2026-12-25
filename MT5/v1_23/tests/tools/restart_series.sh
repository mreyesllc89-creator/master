#!/bin/bash
# usage: restart_series.sh <a|b> <rounds: symbol:template ...>   opens 3 charts, clicks through timeframes, closes MetaTrader, starts it again; which charts are saved and which come back?
S=${FGF_WORK:?set FGF_WORK to the working folder with mt5env.sh and v123/}; cd $S/v123; I=$1; shift; [ $I = b ] && source $S/v123/env_b.sh || source $S/mt5env.sh
P="$MT/MQL5/Profiles/Charts/Default"
show(){ for f in "$P"/chart*.chr; do iconv -f UTF-16 -t UTF-8 "$f" 2>/dev/null | tr -d '\r' | awk -F= '/^symbol=/{s=$2} /^period_type=/{t=$2} /^period_size=/{print s" "(t==0?"M":t==1?"H":"D")$2; exit}'; done | paste -sd, ; }
for r in "$@"; do SY=${r%%:*}; T=${r##*:}
  printf 'SymName=%s\r\nTemplate=%s\r\nCharts=3\r\nClicks=5\r\nGapMs=1200\r\nCalm=4\r\nOutTag=fgf_rs%s\r\n' $SY $T $I > "$MT/MQL5/Presets/rs_$I.set"
  ./run.sh $I 'FGF\Prepare' rs_$I.set fgf_rs${I}_done.txt 80 | tr -d '\r' | sed "s/^/$SY $T: /"; echo "   saved at closing: $(show)"
  ./run.sh $I 'FGF\Sets' s1.set fgf_s1_done.txt 60 | tr -d '\r' | grep "^8 s" | cut -c1-150 | sed 's/^/   /'; echo "   saved again:      $(show)"
done
