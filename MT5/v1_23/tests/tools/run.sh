#!/bin/bash
# runs a script in one of the two MetaTrader copies. usage: run.sh <a|b> <script under MQL5\Scripts, no ext> <preset or -> <done file in MQL5/Files> [timeout s]
S=${FGF_WORK:?set FGF_WORK to the working folder with mt5env.sh and v123/}; I=$1; [ $I = b ] && source $S/v123/env_b.sh || source $S/mt5env.sh
SCRIPT="$2"; PRESET="$3"; DONE="$4"; TMO="${5:-180}"; CFG=fgf_startup_$I.ini
{ printf '[StartUp]\r\nScript=%s\r\nSymbol=EURUSD\r\nPeriod=H1\r\nShutdownTerminal=1\r\n' "$SCRIPT"; [ "$PRESET" != "-" ] && printf 'ScriptParameters=%s\r\n' "$PRESET"; } > $WINEPREFIX/drive_c/$CFG
rm -f "$MT/MQL5/Files/$DONE"; ( $S/v123/tidy2.sh $I 20 & ) >/dev/null 2>&1
( cd "$MT" && setsid nohup wine terminal64.exe /portable "/config:C:\\$CFG" >/dev/null 2>&1 & )
sleep 3; t=3; while pgrep -f "$CFG" >/dev/null && [ $t -lt $TMO ]; do sleep 1; t=$((t+1)); done
pgrep -f "$CFG" >/dev/null && { echo "TIMEOUT after ${t}s, stopping this terminal"; pkill -f "$CFG"; sleep 3; }
echo "[run $I $SCRIPT] ${t}s"; cat "$MT/MQL5/Files/$DONE" 2>/dev/null || echo "(no done file)"
