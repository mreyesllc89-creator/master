#!/bin/bash
# Real mouse clicks on the timeframe buttons of MetaTrader; a script (Feeder.mq5) only delivers prices and never asks the chart anything.
# usage: mouse_clicks.sh <run number> <chart template> <seconds between clicks> <clicks>
S=${FGF_WORK:?set FGF_WORK to the working folder with mt5env.sh, tools/ and watch/}; source $S/mt5env.sh
K=$1; TPL=$2; GAP=$3; N=$4; P="$MT/MQL5/Presets"; F="$MT/MQL5/Files"; OUT=$S/watch/k$K; mkdir -p $OUT; rm -f $OUT/*.png "$F/fgf_k${K}_go.txt"
sed "s/XAUUSD_T1/XAUUSD_K$K/; s/fgf_mg_t1/fgf_mg_k$K/" "$P/mg_t1.set" > "$P/mg_k$K.set"
printf 'SymName=XAUUSD_K%d\r\nTicksFile=fgf_xau_ticks_s.bin\r\nTemplate=%s\r\nStartAfter=20\r\nSeconds=%d\r\nOutTag=fgf_k%d\r\n' $K $TPL $((34+GAP*N)) $K > "$P/k_$K.set"
$S/tools/run_script.sh 'FGF\MakeGold' mg_k$K.set fgf_mg_k$K.txt 120 | head -1
( $S/tools/tidy.sh 18 & ) >/dev/null 2>&1
( $S/tools/run_script.sh 'FGF\Feeder' k_$K.set fgf_k${K}_done.txt 240 > $OUT/run.txt 2>&1 & )
for i in $(seq 1 300); do [ -f "$F/fgf_k${K}_go.txt" ] && break; sleep 0.2; done
sleep 6; import -window root $OUT/00_before.png
names=(M1 M5 M30 H1 H4 D1 M15); xs=(1093 1122 1181 1209 1238 1267 1151)
for i in $(seq 1 $N); do
  j=$(((i-1)%7)); xdotool mousemove ${xs[$j]} 62 click 1; a=$(date +%s%N); sleep 1.2
  import -window root $OUT/$(printf %02d $i)_${names[$j]}_a.png; b=$(date +%s%N); sleep $(python3 -I -c "import sys; print(max(0.1,float(sys.argv[1])-1.0-(int(sys.argv[3])-int(sys.argv[2]))/1e9))" $GAP $a $b)
  import -window root $OUT/$(printf %02d $i)_${names[$j]}_b.png
done
sleep 15; import -window root $OUT/99_calm.png   # 15 seconds after the last photo, 20 after the last click
while pgrep -f terminal64.exe >/dev/null; do sleep 1; done; cat $OUT/run.txt
iconv -f UTF-16 -t UTF-8 "$MT/logs/$(date -u +%Y%m%d).log" | tr -d '\r' | grep "XAUUSD_K$K," | cut -f3- > $OUT/journal.txt; echo "journal: $(grep -c loaded $OUT/journal.txt) loaded, $(grep -c removed $OUT/journal.txt) removed"
