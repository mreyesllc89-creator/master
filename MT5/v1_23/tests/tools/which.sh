#!/bin/bash
# which.sh <a|b>: which copy of the indicator is loaded by its plain file name? Puts copies in different places, one after the other, and takes them away again.
I=$1; S=${FGF_WORK:?set FGF_WORK to the working folder with mt5env.sh and v123/}; [ $I = b ] && source $S/v123/env_b.sh || source $S/mt5env.sh
F=FlashGold_Direction_Filter_v1_2.ex5; ROOT="$MT/MQL5/Indicators/$F"; OWN="$MT/MQL5/Scripts/FGF/$F"; NEW="$(cd "$(dirname "$0")/../.." && pwd)/$F"; OLD="$MT/MQL5/Indicators/FGF/FGF_120.ex5"
[ -e "$ROOT" ] && { echo "there is already a file in the Indicators folder, stopping"; exit 1; }; [ -e "$OWN" ] && { echo "there is already a file beside the script, stopping"; exit 1; }
go(){ printf '%s: ' "$1"; $S/v123/run.sh $I 'FGF\WhichCopy' - fgf_which_done.txt 90 | tr -d '\r' | tail -1; }
go "only in the subfolder Indicators\\FGF"
cp "$NEW" "$ROOT"; go "1.23 directly in Indicators"
cp "$OLD" "$OWN"; go "1.23 directly in Indicators and 1.20 beside the program"
rm "$ROOT"; go "1.20 beside the program only"
cp "$OLD" "$ROOT"; cp "$NEW" "$OWN"; go "1.20 directly in Indicators and 1.23 beside the program"
rm "$ROOT"; rm "$OWN"; ls "$MT/MQL5/Indicators"
