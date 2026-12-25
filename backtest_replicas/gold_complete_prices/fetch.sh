#!/bin/bash
# Step 1. Fetch the public price repositories, each as a bare repository without history (about 1.6 GB in all).
# usage: fetch.sh FOLDER
set -u
DL="$1"; mkdir -p "$DL"
get() {  # folder, repository, branch
  local d="$DL/$1"
  [ -f "$d/.done" ] && { echo "have $1"; return; }
  mkdir -p "$d"; git init -q --bare "$d"
  for i in 1 2 3 4; do
    if GIT_LFS_SKIP_SMUDGE=1 GIT_TERMINAL_PROMPT=0 git -c credential.helper= -C "$d" fetch -q --depth 1 "https://github.com/$2" "+$3:refs/heads/data"; then
      touch "$d/.done"; echo "done $1"; return
    fi
    echo "retry $1 ($i)"; sleep $((5 * i))
  done
  echo "FAILED $1"
}
get arc_2010_2014 parshant65-lang/gold-xauusd-1m-2010-2014-historical-data HEAD
get arc_2015_2019 parshant65-lang/gold-xauusd-1m-2015-2019-historical-data HEAD
for y in 2011 2012 2013 2014 2015 2016 2017 2018; do get ticks_$y FX-Data/fx-data-xauusd-ds XAUUSD-$y; done
