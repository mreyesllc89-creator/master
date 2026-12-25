#!/bin/bash
# Three more programs for the simulated terminal of the folder above. Independent reviewers wrote them; they made these sections of
# results/simulation.txt: questions a minute, random lives, wild sequences, random mixtures, single situations.
# usage: build.sh <new folder>   -> the programs events, situations and lives in that folder
# Put in there, too: orig.so (1.22) and new.so (1.23), both made by ../build.sh, and m1.bin (see ../build.sh). Then, in that folder:
#   export COPY=new NEWSO=new
#   ./events . m1.bin mine rate                                      questions a minute in a calm market
#   ./events . m1.bin my rates                                       questions a minute while events come in
#   ./events . m1.bin mine still                                     the chart is scrolled, with and without timer events and prices
#   ./events . m1.bin chaos 700000 703000 secs=90 raw calm=660 more=1500 -delone -deltype -apply -delmark n=12      wild sequences
#   ./situations . m1.bin mix 1 100000 secs=60 off=17                random mixtures, one to several copies
#   ./situations . m1.bin mix 400000 500000 secs=60 off=17 cop=2     random mixtures, two copies
#   ./situations . m1.bin timers                                     single situations (sizemute deadother dead badname min size timers noprice)
#   timeout 100 ./lives . m1.bin f 1000 1400                         random lives
H=$(cd "$(dirname "$0")" && pwd); mkdir -p "${1:?usage: build.sh <new folder>}" && cd "$1" || exit 1
for p in events situations lives; do
  mkdir -p src_$p; cp "$H"/../{count,scenarios,special,tests}.inc "$H"/../shim.hpp "$H"/events/{chaos,direct}.inc src_$p/; cp "$H"/$p/* src_$p/
done
g++ -std=c++20 -O2 -w -rdynamic src_events/host_my.cpp -o events -ldl && g++ -std=c++20 -O2 -w -rdynamic src_situations/my.cpp -o situations -ldl &&
  g++ -std=c++20 -O2 -w -rdynamic src_lives/life.cpp -o lives -ldl && ls -la events situations lives
