# Compiling the Loma EA on Linux with Wine

Use this only when you work in a Linux sandbox and the user's own MetaEditor on Windows is not available (`AGENTS.md`, section 3).

On 19 December 2026 this setup compiled `XAUUSD_Loma_TrendPullback.mq5` (v1.35) with MetaEditor 5.0.0.6411 under Wine 11.0: `Result: 0 errors, 0 warnings`. Everything below was seen in that one environment. Nothing was tried on another machine.

## 1. Install MT5 and Wine (once per machine)

Skip this if `test -f /opt/wine-mt5/drive_c/MT5/MetaEditor64.exe` succeeds. Finding `mqlc` is not enough: the script writes it even when the MT5 install failed.

Otherwise ask the user first, then run `bash tools/wine_mt5/install_mt5_wine.sh` as root on a throw-away Ubuntu 24.04 machine with internet. It needs `dl.winehq.org`, `download.mql5.com` and the Ubuntu mirrors. Read the script before you run it. It:

- adds the i386 architecture and the WineHQ apt source, installs several hundred packages, upgrades about 100 system packages (libc6, systemd and others), and installs two Wine versions (Ubuntu's Wine 9 for the MT5 installer, WineHQ's Wine 11 for MetaEditor, per the script's own comment). That is about 5 GB of new disk space in all, 3.5 GB of it under `/opt`. Its apt step also removes Ubuntu's `wine` metapackage.
- uses what it downloads as served: the WineHQ key, the WineHQ source list and `mt5setup.exe` are not checked against a hash or a signature, and `winehq-stable` is not pinned, so a later run may give another Wine or MT5 build. `/opt/mt5dl/mt5setup.exe` stays behind.
- downloads the current MT5 installer from `download.mql5.com`, deletes `/opt/wine-mt5`, then installs MT5 there (`mt5setup.exe /auto`), starts the terminal once in that Wine copy (it has no account) so that it unpacks the MQL5 standard library, links the install as `C:\MT5` and writes the helper `/usr/local/bin/mqlc`, replacing any file of that name. The delete runs even if the downloads before it failed.
- kills every `wineserver`, `terminal64` and `mt5setup` process on the machine, which would stop a running MT5 or a running compile.
- always exits 0 and, run as root, prints nothing. Its log is `/var/log/mql5-setup.log`. Do not post that log: with a proxy set it would contain the proxy URL. As a non-root user it prints one `Permission denied` line, does nothing else and still exits 0 (seen with a stub of the script, not with the real install).

In its one known run it took about 4 minutes, with no proxy set. It waits in fixed loops (up to 7.5 minutes for the installer and 4 minutes for the unpacking) and then goes on whether they worked or not, so a slow download can leave a half-installed MT5. Give the tool that runs it a timeout of at least 10 minutes, and when it returns run the `test -f` above to see whether it worked. Not checked: other Ubuntu releases, running it twice, and which MT5 build a later download gives.

## 2. Put the include next to the standard ones

Do this after every fresh install, from the repository root. The install script does not copy the include, and running it again deletes it.

```
mkdir -p /opt/wine-mt5/drive_c/MT5/MQL5/Include/EVK
cp EVK/MQL5/Include/EVK/EVK.mqh /opt/wine-mt5/drive_c/MT5/MQL5/Include/EVK/
cmp EVK/MQL5/Include/EVK/EVK.mqh /opt/wine-mt5/drive_c/MT5/MQL5/Include/EVK/EVK.mqh && echo include ok
```

## 3. Compile

From the repository root: `mqlc XAUUSD_Loma_TrendPullback.mq5`

- `mqlc` starts its own virtual display (`Xvfb :77`) when `DISPLAY` is empty, runs MetaEditor and prints the log without the progress lines. It writes `XAUUSD_Loma_TrendPullback.ex5` and `XAUUSD_Loma_TrendPullback.log` (UTF-16) next to the source. In the repository root git does not ignore them: move or delete both before you commit, and never use `git add -A`.
- Done when the last line of the log starts with `Result: 0 errors, 0 warnings`. MetaEditor continues that line with `, <n> ms elapsed, cpu='X64 Regular'`.
- `mqlc` exits 0 when the log says `Result: 0 errors`, even if there are warnings. It exits 1 on errors, and 2 when MetaEditor wrote no log (usually a space in a path). Read the Result line, not only the exit status.
- MetaEditor's version: `strings -e l /opt/wine-mt5/drive_c/MT5/MetaEditor64.exe | grep -A1 '^FileVersion$'` prints `FileVersion` and then `5.0.0.6411` (needs binutils). The last number is the MT5 build used in the `compiled/` folder name.
- To read a log yourself: `iconv -f UTF-16LE -t UTF-8 FILE.log | tr -d '\r' | sed '1s/^\xEF\xBB\xBF//'`

What `mqlc` runs, for reference (a path of your own instead of `/workspace/master`):

```
export WINEPREFIX=/opt/wine-mt5 WINEARCH=win64 WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml="
export XDG_RUNTIME_DIR=/run/user/0
wine 'C:\MT5\MetaEditor64.exe' /portable '/compile:Z:\workspace\master\XAUUSD_Loma_TrendPullback.mq5' '/include:C:\MT5\MQL5' '/log:Z:\workspace\master\XAUUSD_Loma_TrendPullback.log'
```

The raw `wine` exit status is 1 whenever an `.ex5` was written (also with warnings) and 0 otherwise (also on errors). Do not use it.

## 4. Pitfalls (seen on 19 Dec with Wine 11.0 and MetaEditor 6411)

- **No spaces in paths.** A space in the `/compile:` path or in the source's file name makes MetaEditor exit at once with no log, and an old `.ex5` stays. A space in the `/log:` path does not stop the compile: the `.ex5` is written, but the log goes to a file named after the path cut at the first space. A space in `/include:` cuts the path at the space (`C:\Program Files\...` became `error 106: file 'C:\Program\Include\Trade\Trade.mqh' not found`), which is why the install links `C:\MT5`. Quoting did not help under Wine.
- **Name the source as `Z:\...`** (`Z:` is `/`). A Linux-style `/compile:/tmp/x.mq5` fails with `error 106 ... not found` because MetaEditor drops the leading slash. A Linux-style `/log:` path works. A relative `/compile:` path works when the current folder is the source's folder.
- `error 106: file 'Include\EVK\EVK.mqh' not found` means step 2 was skipped. That is the text with `mqlc`; when `/include:` is spelled differently from MetaEditor's own MQL5 folder, the path is printed as spelled there (for example `Z:\...`).
- A compile that starts and fails deletes the `.ex5` of that source. Judge by the log, not by the folder.
- **A scratch tree for `/include:`** (to compile a copy without touching the install, as `AGENTS.md` section 3.1 does on Windows) must hold the standard library. Without `Trade`, MetaEditor stopped with `error 106: file '<tree>\Include\Trade\Trade.mqh' not found`. A tree with only `Trade\`, `Object.mqh` and `StdLibErr.mqh` (about 0.2 MB) plus the two sources compiled the EA with 0 errors and 0 warnings, and every `including` line of the log named a file inside that tree.
- A display was not needed with Wine 11.0: a compile took about 3 s with and without one when it was re-checked (an earlier run had seemed slower without one, which did not repeat). Wine may print `error: XDG_RUNTIME_DIR is invalid or not set in the environment.`. `mqlc` sets both up itself.
- All four combinations of `/portable` and `/include:` compiled here, because the MQL5 folder sits next to `MetaEditor64.exe`. The command above keeps both.
- **Builds of the same source differ.** In 24 consecutive builds of the unchanged EA on 19 Dec every `.ex5` had another hash and there were 23 different sizes; over all builds of that day the sizes ran from 153,514 to 155,478 bytes. So never compare `.ex5` hashes or sizes. Compare the log and the hash of the source.
