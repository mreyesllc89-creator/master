#!/bin/bash
# Step 5. A work folder for one price set: a copy of the replicas whose path lines point at the folder itself, and all
# candles built from FOLDER/raw. One folder and separate processes per price set: fgf.py and fgds.py remember candles
# between runs of one process, so two price sets must never share a process.
# usage: work_folder.sh FOLDER REPLICAS_DIR PYTHON
set -e
W="$(cd "$1" && pwd)"; R="$2"; PY="$3"
mkdir -p "$W/data" "$W/out" "$W/log"
cp "$R"/*.py "$W/"; mkdir -p "$W/fgft"; cp -r "$R/fgft/." "$W/fgft/"
grep -rlE "/scratchpad/xpwbt" "$W" --include=*.py --include=*.sh | xargs sed -i -E "s#/[A-Za-z0-9._/-]*/scratchpad/xpwbt#$W#g"
cd "$W"
"$PY" -I build_bars.py XAU
sed "s/for pair in ('BTC', 'XAU'):/for pair in ('XAU',):/" build_vol.py > build_vol_xau.py
"$PY" -I build_vol_xau.py
