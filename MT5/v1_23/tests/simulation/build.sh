#!/bin/bash
# Runs two versions of the indicator side by side in a simulated terminal and compares picture and buffers after every price.
# usage: build.sh <full path of source.mq5> <name>   -> name.so (and the program "host" if it is older than its sources)
#   ./build.sh /path/v1.22.mq5 orig; ./build.sh /path/v1.23.mq5 new
#   COPY=new ./host . m1.bin count            questions to the chart per price
#   COPY=new ./host . m1.bin fuzz 500 540     random set-ups 500 to 539 (resize=0.004 back=0.004: with changes of the window)
#   COPY=new ./host . m1.bin special delete   single situations (delete, stall, unload, switch, inputs, order, load, first, gap, late, negative)
# Questions a minute, random lives, wild sequences, random mixtures: see more/build.sh
# m1.bin: 1-minute bars of gold, 5 doubles each: time in seconds, open, high, low, close (not in this folder)
cd "$(dirname "$0")" || exit 1
python3 -I mq2cpp.py "$1" $2.cpp && g++ -std=c++20 -O2 -fno-gnu-unique -fPIC -w -shared -Wl,-Bsymbolic $2.cpp -o $2.so || exit 1
[ host -nt host.cpp ] && [ host -nt shim.hpp ] && [ host -nt tests.inc ] && [ host -nt special.inc ] && [ host -nt scenarios.inc ] || g++ -std=c++20 -O2 -w -rdynamic host.cpp -o host -ldl
