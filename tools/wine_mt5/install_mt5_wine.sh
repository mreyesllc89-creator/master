#!/bin/bash
# WARNING: destructive. For a throw-away Ubuntu 24.04 machine only, run as root. It adds apt sources, upgrades about 100
# system packages, installs two Wine versions (about 5 GB of new disk space in all), removes Ubuntu's wine metapackage, kills
# every wineserver, terminal64 and mt5setup process on the machine, and runs `rm -rf /opt/wine-mt5` whether or not the
# downloads before it worked. It uses the WineHQ key, the WineHQ source list and mt5setup.exe as served (no hash check) and
# overwrites /usr/local/bin/mqlc. It always exits 0. Run as root it prints nothing; as a non-root user it prints one
# 'Permission denied' line and does nothing else.
# Provenance: transcribed from the setup script of the cloud environment in which XAUUSD_Loma_TrendPullback.mq5 (v1.35) was
# compiled on 19 December 2026 (0 errors, 0 warnings). Every command matches the trace of that run (/var/log/mql5-setup.log),
# and the mqlc helper written at the end is identical to the one that was installed there. It was not tried anywhere else.
# The xdotool proxy branch never ran (no proxy was set), and with `set -x` a proxy URL would be written to the log in clear text.
# Read tools/wine_mt5/README.md before using it.
# Installs MetaTrader 5 under Wine so MQL5 can be compiled with `mqlc File.mq5`. Never fails the session.
# The MT5 installer only runs on Ubuntu's Wine 9; MetaEditor itself only runs on WineHQ's Wine 11.
(
set -x
export DEBIAN_FRONTEND=noninteractive WINEPREFIX=/opt/wine-mt5 WINEARCH=win64 WINEDEBUG=-all
export DISPLAY=:78 W9=/usr/lib/wine/wine64
# Wine 9's wineserver aborts with "free(): invalid pointer" unless the runtime dir exists.
export XDG_RUNTIME_DIR=/run/user/0; mkdir -p $XDG_RUNTIME_DIR; chmod 700 $XDG_RUNTIME_DIR
M="$WINEPREFIX/drive_c/Program Files/MetaTrader 5"
W=https://dl.winehq.org/wine-builds
dpkg --add-architecture i386
mkdir -p /etc/apt/keyrings /opt/mt5dl
curl -fsS --retry 3 -o /etc/apt/keyrings/winehq-archive.key $W/winehq.key
curl -fsS --retry 3 -o /etc/apt/sources.list.d/winehq-noble.sources $W/ubuntu/dists/noble/winehq-noble.sources
apt-get update -qq
apt-get install -y -qq wine64 xvfb xdotool
apt-get install -y -qq --install-recommends winehq-stable
curl -fsSL --retry 3 -o /opt/mt5dl/mt5setup.exe \
  https://download.mql5.com/cdn/web/metaquotes.software.corp/mt5/mt5setup.exe
(Xvfb :78 -screen 0 1280x900x24 >/dev/null 2>&1 &); sleep 2
rm -rf "$WINEPREFIX"
timeout 180 $W9 wineboot -i; sleep 5
# The installer ignores proxy env vars and asks for the proxy in a dialog; fill it in when it shows.
P=${HTTPS_PROXY:-$https_proxy}; P=${P#http://}
cd /opt/mt5dl; ($W9 mt5setup.exe /auto >/dev/null 2>&1 &)
for i in $(seq 1 45); do
  sleep 10
  [ -f "$M/MetaEditor64.exe" ] && [ -f "$M/terminal64.exe" ] && break
  [ -n "$P" ] && xdotool search --name 'Proxy Server' >/dev/null 2>&1 || continue
  xdotool mousemove 300 201 click 1 key ctrl+a type --delay 40 "$P"
  sleep 1; xdotool mousemove 242 275 click 1
done
sleep 20; pkill -f mt5setup; pkill -f terminal64; pkill -f wineserver; sleep 5
export WINEDLLOVERRIDES="mscoree,mshtml="
timeout 300 wineboot -u; timeout 60 wineserver -w
# First launch of the terminal unpacks the MQL5 standard library.
cd "$M" && (wine terminal64.exe /portable >/dev/null 2>&1 &)
n=0
for i in $(seq 1 24); do
  sleep 10; c=$(find "$M/MQL5" -type f 2>/dev/null | wc -l)
  [ "$c" -gt 500 ] && [ "$c" = "$n" ] && break; n=$c
done
pkill -f terminal64; wineserver -k; timeout 30 wineserver -w; pkill -f 'Xvfb :78'
ln -sfn "$M" "$WINEPREFIX/drive_c/MT5"
cat > /usr/local/bin/mqlc <<'EOS'
#!/bin/bash
# Usage: mqlc File.mq5 [more files...] - compiles with MetaEditor under Wine and prints the log.
export WINEPREFIX=/opt/wine-mt5 WINEARCH=win64 WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml="
export XDG_RUNTIME_DIR=/run/user/0; mkdir -p $XDG_RUNTIME_DIR; chmod 700 $XDG_RUNTIME_DIR
if [ -z "$DISPLAY" ]; then
  pgrep -f 'Xvfb :77' >/dev/null || (Xvfb :77 -screen 0 1024x768x24 >/dev/null 2>&1 &)
  sleep 1; export DISPLAY=:77
fi
w() { echo "Z:${1//\//\\}"; }
rc=0
for src in "$@"; do
  abs=$(readlink -f "$src"); log="${abs%.*}.log"; rm -f "$log"
  timeout 300 wine 'C:\MT5\MetaEditor64.exe' /portable "/compile:$(w "$abs")" \
    '/include:C:\MT5\MQL5' "/log:$(w "$log")" >/dev/null 2>&1
  if [ ! -f "$log" ]; then echo "mqlc: no log produced for $src"; rc=2; continue; fi
  out=$(iconv -f UTF-16LE -t UTF-8 "$log" | tr -d '\r' | sed '1s/^\xEF\xBB\xBF//' | grep -v '^$')
  echo "$out" | grep -v 'generating code'
  echo "$out" | grep -q 'Result: 0 errors' || rc=1
done
exit $rc
EOS
chmod +x /usr/local/bin/mqlc
) > /var/log/mql5-setup.log 2>&1 || true
exit 0
