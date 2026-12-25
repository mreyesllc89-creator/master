#!/bin/bash
# usage: compile.sh <source.mq5> <Indicators|Scripts|Experts> <folder> [name]   -> compiles with MetaEditor and shows the result
S=${FGF_WORK:?set FGF_WORK to the working folder with mt5env.sh and v123/}; source $S/mt5env.sh; N=${4:-$(basename $1 .mq5)}
mkdir -p "$MT/MQL5/$2/$3"; cp "$1" "$MT/MQL5/$2/$3/$N.mq5"; L=/opt/wine-mt5/drive_c/fgf_$N.log; rm -f $L; [ -e /opt/wine-mt5/drive_c/MT5 ] || echo "no C:\\MT5 link"
( cd "$MT" && timeout 90 wine MetaEditor64.exe /portable "/compile:C:\\MT5\\MQL5\\$2\\$3\\$N.mq5" "/log:C:\\fgf_$N.log" >/dev/null 2>&1 ); iconv -f UTF-16 -t UTF-8 $L | tr -d '\r' | grep "Result\|error\|warning" | head -${5:-12}
