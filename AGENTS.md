# Loma EA for MetaTrader 5: hand-off for a coding agent

Prepared 19 December 2026 on top of commit `3a043d3`. Read this file first, then do the current assignment (section 1) unless the user tells you something else.

## 0. Rules

- **Branch.** Work from `claude/xauusd-m1-liquidity-ea-va5g23`. The default branch `main` has no EA and no `AGENTS.md`. Put any commit on your own branch made from this one (for example `codex/<topic>`). Never push to `main` and never force-push. Do not open a pull request unless the user asks.
- **Public repository.** Never commit secrets, account numbers, passwords, raw price data or personal details. A Windows user name inside a log path counts as a personal detail.
- **Do not edit the EA.** Do not edit, reformat or rename `XAUUSD_Loma_TrendPullback.mq5` or `EVK.mqh`. Their hashes in section 2 must stay equal. If the compiler prints an error or a warning, stop and give the user the log text. Do not edit the EA to silence it.
- **Compile only, unless asked.** Do not start the user's MT5 terminal, log in to an account, attach the EA to a chart, load a preset on a chart or turn on Algo Trading. The user's terminal may be connected to a live account, the EA's default `RiskPercent` is 0.75, and the EA has no demo-only guard. The only exception: the user asks for it in this session and says the account is a demo (a Strategy Tester run also follows section 4). The Wine copy of MT5 in a Linux sandbox has no account (section 3.2).
- **Leave the user's files alone.** Never overwrite, move or delete a file in the user's MT5 folders, or in a clone you did not make. Never stop or restart a program you did not start. Compiling in place can replace a program that a running terminal has on a chart (not tested). Never discard changes you did not make.
- **If a step is blocked** (network, a folder you may not write to, running MetaEditor), say what was blocked and ask the user. Do not work around it, except by a fallback this file names.
- **Report plainly.** Say what failed, what you skipped and what you could not check. Never show numbers from the data a setup was chosen on as test results.
- **Do not recommend live trading.** `README.md` says "not recommended for live trading", and nothing in this repository is a proven edge.

## 1. Current assignment

1. Compile the EA (section 3): on the user's Windows PC if you run there (WSL counts), otherwise in Linux with Wine. Done when (a) the last non-empty line of the log starts with `Result: 0 errors, 0 warnings` (MetaEditor adds timing text after it), (b) the `.ex5` exists and (c) on Windows, the log shows that the EA and `EVK.mqh` were read from your scratch tree (section 3.1, step 6). On any error or warning, or if no log appears, stop and show the user the log. If the log is not in English or has no `Result:` line, show it and do not decide.
2. If you have a clone and Python with pandas, run `python3 -I research/check_package.py 1.35 dist` from the repository root (`py -3 -I` on Windows). On 19 December it printed `package check passed`. It checks only the XAUUSD and BTCUSD zips. If it prints PROBLEM lines, quote them and go on. If pandas is missing, skip this step and say so; do not install anything on the user's PC without asking.
3. Report to the user: the Result line, MetaEditor's version (a build other than 6411 is normal: just say which), where the `.ex5` is, and the sha256 of the EA and the include before and after the compile. They must equal section 2. If they do not, say so: you compiled something else. Also report anything in this file that turned out wrong.
4. Stop. If the compile failed, was skipped or the hashes differed, report that and go no further. Otherwise give the four options of section 5 in one plain line each (what it needs; write "duration not measured" where you do not know it) and ask which to do. Do not start one unasked. Option 1 needs the precautions of section 4: ask which demo account may be used and confirm `CommissionPerLot`.

## 2. Files

| Path | What |
|---|---|
| `XAUUSD_Loma_TrendPullback.mq5` | The EA, v1.35 final (last changed in commit `9b0dddf`, 15 Nov 2026). 2,892 lines, 127,460 bytes, LF line endings. sha256 `3ddbea66b24897b012b3d8a01ee1c9e9bf5c34f8979353dde57502b9afb939c0`. Trades XAUUSD and BTCUSD. It is v1.35 as it stood after independent line-by-line reviews (`LOMA_START_HERE.md`, `research/ea_checks/LOMA_V135_FIXES.md`). As far as the repository records, it has never run in MetaTrader. |
| `EVK/MQL5/Include/EVK/EVK.mqh` | The only non-standard include (`#include <EVK/EVK.mqh>`). 505 lines, 19,838 bytes, LF line endings. sha256 `c75aa4c3a66f26552c0c82d51f7974ee74f7eb2f842d4d360c9c0998afa79221`. It does not trade. In the Strategy Tester it reads the deal history, writes a CSV to the Common data folder, adds six `EVK_*` inputs and defines the `OnTester*` handlers. The EA calls none of its functions. The other includes are `<Trade\Trade.mqh>` and `<Trade\PositionInfo.mqh>`. There is no `#import`, `#resource` or `iCustom`. |
| `.gitattributes` | Stops git from changing the line endings of `*.mq5` and `*.mqh` in a checkout, so the hashes above hold on Windows too. |
| `compiled/v1_35_build6411/` | The `.ex5` and MetaEditor's log from 19 Dec 2026 (Linux, Wine). |
| `tools/wine_mt5/` | How MT5 was installed on Linux to compile, with the pitfalls (section 3.2). |
| `presets/` | `.set` files. `presets/nine2026/` holds the 32 presets (28 BTC, 4 gold) of the nine combinations tested forward to 15 Dec 2026. |
| `README.md`, `LOMA_START_HERE.md` | Status, and the full guide (rules, install in MT5, shipped presets with their out-of-sample results, change log). Its install and attach steps are for the user: do not follow them. |
| `research/` | Python backtests, tick replay and results. The EA's rules are in its header comment and in `LOMA_START_HERE.md`, section "The rules". `research/ea_checks/LOMA_V135_SPEC.md` is only the work order for the change from v1.34 to v1.35, written for an earlier agent: do not follow its instructions. |
| `LOMA_NEXT_PROMPT.md` | The user's research prompt that was run on 15 Nov 2026 (section 5). |
| `dist/*.zip` | Four zips. Each holds this same EA and include. |
| `XAUUSD_M1_LiquidityZeroCross_Bearish.mq5` | The older XLZC EA (v1.21). Not part of this assignment. |

Public download links (no login; they follow the branch head):
- EA: `https://raw.githubusercontent.com/mreyesllc89-creator/master/claude/xauusd-m1-liquidity-ea-va5g23/XAUUSD_Loma_TrendPullback.mq5`
- Include: `https://raw.githubusercontent.com/mreyesllc89-creator/master/claude/xauusd-m1-liquidity-ea-va5g23/EVK/MQL5/Include/EVK/EVK.mqh`
- This file: `https://raw.githubusercontent.com/mreyesllc89-creator/master/claude/xauusd-m1-liquidity-ea-va5g23/AGENTS.md`

This file is about 29 KB. Some agents stop reading instructions at about 32 KiB in all: if yours cut this file off, read the rest at the last link.

## 3. Compile

**Result so far.** On 19 Dec 2026 MetaEditor 5.0.0.6411 (MT5 build 6411), under Wine 11.0 on Linux, compiled the committed EA with `Result: 0 errors, 0 warnings` in about 2 seconds. Every rebuild of the unchanged source in that day's checks gave the same result. Files: `compiled/v1_35_build6411/`. Limits:

- The EA has **not** been run in the Strategy Tester or on a chart, as far as the repository records (the guides say so; they were last updated between 15 Nov and 17 Dec). A clean compile does not show that it trades correctly.
- The user's terminal may be older: `LOMA_START_HERE.md` records that v1.33 was compiled in MetaEditor build 6302. An `.ex5` from a newer MetaEditor may be refused by an older terminal (not tested). Compiling in the user's own MetaEditor avoids that.
- Builds of the same source differ in bytes and mostly in size (153,514 to 155,478 bytes over that day's builds). Never compare `.ex5` hashes or sizes. Compare the log and the source hash.
- Documents that still say v1.35 "has not been compiled" (some: "or run"): `README.md` (line 20), `LOMA_START_HERE.md` (lines 11 and 43), and the `START_HERE.md` guides of `packages/loma_xauusd`, `loma_btcusd`, `loma_best_trailing` and `loma_nine2026`, with their copies in the four zips of `dist/`. The "compiled" half is out of date; the "run" half is still true, so never describe the EA as run. They were left unchanged for now.
- `research/check_package.py` requires the `START_HERE.md` in `dist/Loma_XAUUSD_v1_35.zip` and `dist/Loma_BTCUSD_v1_35.zip` to equal the one in `packages/loma_xauusd` and `packages/loma_btcusd`, so a guide and its zip change together (`research/package_loma.py` builds those two; `make_best_trailing.py` and `make_nine_zip.py` build the others). It does not read `README.md` or `LOMA_START_HERE.md`. Change these documents only if the user asks.

### 3.1 On the user's Windows PC with MT5 (the usual case for this user)

Not run by the author of this file; nothing here has been tried on Windows. It follows the repository's own compile prompt (`packages/loma_xauusd/START_HERE.md`, "Asking Codex to compile without changing anything"), which compiles files the user has already installed. Here you bring the sources yourself, so you compile a copy in a scratch folder and leave the user's MT5 folders untouched. The scratch folder, the discovery step, the PowerShell form and the checks of the log are additions. Put every path in single quotes.

1. **Find MT5 without starting it.** Read only. The program folder holds `metaeditor64.exe`: look in `Program Files`, `Program Files (x86)` and other drives, and at running MetaTrader processes (`Get-CimInstance Win32_Process -Filter "Name='terminal64.exe' OR Name='metaeditor64.exe'" | Select-Object Name,ProcessId,ExecutablePath`). A normal install keeps its data in `%APPDATA%\MetaQuotes\Terminal\<hash>`, and the `origin.txt` there (UTF-16) names the program folder; a portable install keeps its data in the program folder. Open nothing else in a data folder (`config\*.ini` and `bases` can hold account and server details). Do not use File > Open Data Folder: it needs the running terminal. If you find several terminals or none, list them and ask the user which is the VT Markets one (its folder name usually says so). If `%APPDATA%` looks empty or belongs to another account, ask for the paths. Call the data folder `<DATA>` and the program folder `<MT5>`.
2. **Make a scratch tree.** Create a new empty folder `<SCRATCH>` with no space, quote or apostrophe anywhere in its path (for example `C:\loma_compile`; a space broke MetaEditor under Wine, not tested on Windows, and an apostrophe would break the single-quoted commands below). If the name is taken, pick another: never delete or empty a folder you did not create. If you cannot create it, ask the user to create a space-free folder or to approve the write. A folder in your workspace is allowed only outside any git work tree and with the same path rule. Create `<SCRATCH>\MQL5\Experts` and `<SCRATCH>\MQL5\Include` first: `Copy-Item` onto a folder that does not exist yet fails in PowerShell 7 (and may build a wrong tree in Windows PowerShell 5.1), and so does `Invoke-WebRequest -OutFile` into a missing folder. Then copy the terminal's standard library: `Copy-Item '<DATA>\MQL5\Include\*' '<SCRATCH>\MQL5\Include' -Recurse` (about 16 MB). Under Wine MetaEditor read the standard library only from the folder named in `/include:` (a scratch tree without it gave `error 106 ... Trade\Trade.mqh not found`), so the scratch tree must hold `Trade\Trade.mqh`, `Trade\PositionInfo.mqh` and what they include.
3. **Get the two sources byte for byte** into `<SCRATCH>\MQL5\Experts\XAUUSD_Loma_TrendPullback.mq5` and `<SCRATCH>\MQL5\Include\EVK\EVK.mqh`. Do this after step 2, and create the `EVK` folder if it is missing (`New-Item -ItemType Directory -Force`): this copy replaces any `EVK.mqh` that step 2 brought from the user's Include folder. Download from the links in section 2: `Invoke-WebRequest -UseBasicParsing -Uri '<link>' -OutFile '<path>'`. Do not pipe `.Content` through `Set-Content`, `Out-File` or `>`: that changes the bytes. Or copy them from a clone of this branch whose files hash to section 2 (`git clone -c core.autocrlf=false --depth 1 --single-branch --branch claude/xauusd-m1-liquidity-ea-va5g23 https://github.com/mreyesllc89-creator/master.git <new folder outside any other clone>`; a plain clone checks out `main`, which has no EA; the history alone is about 300 MB).
4. **Hash both files** before you compile: `Get-FileHash '<path>' -Algorithm SHA256`, which prints upper-case hex, so compare without regard to case. They must equal section 2. If they do not, download once more; if they still differ, do not compile and report both hashes of each file. If they came from a clone, leave that clone alone (it may hold CRLF copies) and download from the links instead.
5. **Compile.** MetaEditor is a GUI program, so PowerShell returns before it finishes. First check that no `metaeditor64.exe` is running; if one is, ask the user to close it. This is the repository prompt's command in PowerShell form:

   ```
   $p = Start-Process -PassThru -FilePath '<MT5>\metaeditor64.exe' -ArgumentList '/compile:"<SCRATCH>\MQL5\Experts\XAUUSD_Loma_TrendPullback.mq5"','/include:"<SCRATCH>\MQL5"','/log'
   if (-not $p.WaitForExit(120000)) { Stop-Process -Id $p.Id }   # only the process you started
   ```

   `XAUUSD_Loma_TrendPullback.ex5` and `XAUUSD_Loma_TrendPullback.log` appear next to the `.mq5`. If you had to stop the process after 120 s, say so. Ignore its exit code: it is not a success signal, the log is. If neither a log nor an `.ex5` appears, run it once more without the double quotes inside the arguments (`'/compile:<SCRATCH>\MQL5\Experts\XAUUSD_Loma_TrendPullback.mq5','/include:<SCRATCH>\MQL5','/log'`; allowed because `<SCRATCH>` has no space; under Wine only this form compiled). If there is still nothing, do not improvise further: show the user what happened.
6. **Check the result.** The log is UTF-16 and may hold blank lines; a byte-order mark on its first line does not matter.

   ```
   $log = Get-Content -Encoding Unicode '<SCRATCH>\MQL5\Experts\XAUUSD_Loma_TrendPullback.log'
   $log | Where-Object { $_.Trim() } | Select-Object -Last 1   # must start with: Result: 0 errors, 0 warnings
   $log | Select-String 'information: including (.+)$' | ForEach-Object { $_.Matches[0].Groups[1].Value.Trim() } | Where-Object { -not $_.StartsWith('<SCRATCH>\MQL5\Include\', 'OrdinalIgnoreCase') }   # must print nothing
   ```

   - The first command prints the last non-empty line: it must start with `Result: 0 errors, 0 warnings`; do not compare the rest of it.
   - The second must print nothing. It lists every included file that is not under your scratch tree. (An `including` line starts with the path of the file that does the including, so a test on the whole line proves nothing.) A path in `<DATA>` or `<MT5>` means the compiler read the user's files: stop and report it.
   - Look at the log yourself too: it must hold an `including` line for `EVK.mqh`, and its `compiling` line must end with the path of your scratch `.mq5`.
   - The `.ex5` must exist: the folder held only the `.mq5` before, so a log and an `.ex5` there are new.
   - Hash the two sources again; they must still equal section 2.

   On any error or warning, or if no log appears, stop and show the user the log, or say that none appeared. Do not edit anything and do not retry with changes.
7. **Report** (assignment step 3). Get MetaEditor's version with `(Get-Item '<MT5>\metaeditor64.exe').VersionInfo.FileVersion`. Say that the `.ex5` is in `<SCRATCH>` and that you wrote nothing in `<DATA>` yourself (MetaEditor may have written its own log or settings there or under `%APPDATA%\MetaQuotes`). Keep the compiled copy (scratch) and the installed copy (the user's) apart in the report. Read only, give the size, last-write time and sha256 of any `XAUUSD_Loma_TrendPullback.mq5` already in `<DATA>\MQL5\Experts\` and of `<DATA>\MQL5\Include\EVK\EVK.mqh`, and only the size and last-write time of any `.ex5` there (`.ex5` files differ per build: do not hash them). The user may have an older version, or a copy that differs from section 2 only in line endings (a CRLF copy has 130,352 bytes for the EA and 20,343 for the include): say which you can show. Offer to copy the `.ex5` to `<DATA>\MQL5\Experts\` and `EVK.mqh` to `<DATA>\MQL5\Include\EVK\` if the user wants them installed, never overwriting a file there. Do not commit the `.ex5` or the log: a Windows log can hold the user name in its paths.

### 3.2 In a Linux sandbox with Wine

Use this only in a Linux sandbox that is not the user's PC. In WSL on the user's PC, follow 3.1 with the Windows MetaEditor (through `powershell.exe`) and never run the Wine installer there. `tools/wine_mt5/README.md` has the steps, the install script and every pitfall found. The install script is destructive and made for a throw-away Ubuntu 24.04 machine run as root: read its warnings and ask the user first. It starts a terminal once, in the sandbox's own Wine copy, which has no account. With MT5 already installed (`test -f /opt/wine-mt5/drive_c/MT5/MetaEditor64.exe`):

```
mkdir -p /opt/wine-mt5/drive_c/MT5/MQL5/Include/EVK
cp EVK/MQL5/Include/EVK/EVK.mqh /opt/wine-mt5/drive_c/MT5/MQL5/Include/EVK/
mqlc XAUUSD_Loma_TrendPullback.mq5
```

Run it from the repository root. `mqlc` exits 0 even when there are warnings, so read the Result line. It leaves `XAUUSD_Loma_TrendPullback.ex5` and `.log` in the repository root, where git does not ignore them. Move or delete both before you commit.

If the compile is clean and no folder for that MetaEditor build exists yet in `compiled/`, copy the `.ex5` and a UTF-8 copy of the log there (a new folder `compiled/v1_35_build<N>/`, with a `README.md` like the existing one), check that the log holds no user name or personal path, and commit them on your own branch (push only if the user asks). Never overwrite `compiled/v1_35_build6411/`: a rebuild has other bytes, and its README gives the hash and size of the committed file. MetaEditor's build number is the last number of its `FileVersion`.

### 3.3 Neither is possible

Say so and do not claim a build. The committed `.ex5` (build 6411, compiled under Wine) can be offered only for a Strategy Tester run or a demo, with the limits above: it cannot be checked against the source by hash, and a compile in the user's own MetaEditor is better.

## 4. Strategy Tester and research: what each environment can do

- **The user's PC (MT5 with VT Markets history)** can run the Strategy Tester, and Codex has done it before. `research/results/mt5_vt_2026/results.json` holds six gold runs, one for each of the Top presets 01 to 05 and 07, each on its preset's timeframe (M2, M3, M5 or M10): XAUUSD-ECNc, "100% real ticks", 1 Mar to 6 Nov 2026, $10,000, 1:100. Its "Original" entries took no trades; the "TesterFix" entries (the fix that became v1.33) hold 373 trades, PF 0.33 to 0.55.
- That run charged $6 per lot, ten times the $0.60 per lot that the user reported for VT (`LOMA_START_HERE.md`), so its profit factors are not comparable with backtests at $0.60. In a new run set the EA's `CommissionPerLot` to the round-trip commission per lot in the account's currency (0.6 on a USD account, 60 on a USC cent account, doubled if the $0.60 is per side). Check the symbol's contract size first and the tester's deal list after a short run. Make the tester's own commission match, as the guide says; if you cannot, say so, record what it charged, compare profit before commission, and do not edit terminal data or create custom symbols without asking.
- Setup (`packages/loma_xauusd/START_HERE.md`, the "Strategy Tester" bullet): model "Every tick based on real ticks", the broker's own XAUUSD symbol, a deposit currency equal to the account's, load the preset on the Inputs tab (the Load dialog opens in `MQL5\Profiles\Tester`; the presets are in `MQL5\Presets`), test the periods separately.
- Run it only when the user asks, in the tester only, never on a chart, and only on a demo account that the user names. Starting a terminal reconnects the last account and restores its charts, profile and Algo Trading, so the user's other EAs could resume trading. So use a separate portable copy of MT5 (copy the program folder to a new space-free folder and start `terminal64.exe /portable` there: a new data folder with no saved profile; not tested), never the user's regular install. Put the EA, the include and the presets into that copy's own `MQL5` folders, and have the user log in to the demo account there themselves. Never request, store or write a password. If you cannot do this, give the user the settings and ask them to run the tester. For every run record the EA hash, the preset file and its hash, symbol, period, model, deposit, leverage and commission, and keep the HTML report.
- **A Linux sandbox** has no broker history and cannot do that.
- **`research/` is Python, not MT5.** It last ran on Python 3.13, numpy 2.5, pandas 3.0 and numba 0.68 (matplotlib 3.11 only for the chart of `account_nine.py`). There is no requirements file. The BTC replay needs about 3 GB of RAM per worker, gold about 1.5 GB.
- Many scripts default to folders of earlier sessions that no longer exist: `LOMA_SCRATCH` (`tick_data.py`, `hump_tick.py`), `HUMP_GOLD_M1` (`hump_wf.py`), `HUMP_DATA` (`hump_engine.py`). `dp_stress.py`, `hump_stress.py` and `loma_compare_mt5.py` expect the clone at `/workspace/master`. Read the docstring and the top of each script first, point its variables at writable folders, and set `NUMBA_CACHE_DIR` and `PYTHONDONTWRITEBYTECODE=1`.
- **Price data is not in the repository.** A sandbox needs access to these hosts.
  - Gold: Dukascopy (`datafeed.dukascopy.com`: `duk_download2.py` for one-minute bars, `tick_download.py duk` for ticks). The walk-forward and re-calibration scripts also read FTMO one-minute gold bars (Jan 2025 to 15 May 2026) from the folder in `HUMP_DATA`; no script downloads those.
  - EURUSD and US500: Dukascopy one-minute BID and ASK candles. `duk_download2.py` fetches them (`DUK_INSTRUMENT=EURUSD` or `USA500IDXUSD`) and `hump_wf.py build` reads that folder. They do not use `HUMP_DATA`.
  - BTC: Binance (`data.binance.vision`). `BTC_REF_ZIPS` is the folder of Binance one-minute zip files (for example `.../data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-YYYY-MM.zip`) that `fwd_test_9.py` and `account_nine.py` require; `tick_download.py bin` fetches one-second klines; `HUMP_BTC_DATA` is a folder with `BTCUSD_m1.csv` (`hump_tf_recal.py`).
- **A fresh clone cannot re-run the forward replay of the nine.** It lacks the downloaded data, the stored candidate sets of the re-calibration and the replay's `<sym>_picks.json`. What rebuilding them costs has not been checked.
- Do not use scripts whose header says SUPERSEDED: `btc_oos_check.py`, `btc_pretest.py` and `make_loma_btc_presets.py` (a BTC series with a clock error).

## 5. What has been tested, and what is open

Terms. A setup is one set of EA input values; a preset is a saved setup. Profit factor (PF) is gross profit divided by gross loss. A cell is one timeframe with one entry condition. Calibration data is the data a setup was chosen on; unseen data is data it was not chosen on.

Done. Do not repeat it. The first two are described in `README.md` and `research/reports/loma_oos_review.html` (sections 5 and 6), the third in `README.md` and `packages/loma_best_trailing/START_HERE.md`, the fourth in `packages/loma_nine2026/START_HERE.md` and `research/results/tick/forward2026/`.

- Every timeframe from M1 to H1 was re-calibrated with 23 trailing systems (69,000 setups per timeframe) and tested on the months after. Gold: no timeframe reached a PF of 1.3 there (0.67 to 1.08). Four single timeframe-and-trailing combinations did, at FTMO's spread without commission, and none of them held on the earlier data (0.70 to 0.80). BTC M5 passed the 2026 months (1.42 on 133 trades with the EA's own trailing; 1.48 on 377 with the 10 best setups of the 23-system search) but did not hold on earlier data: 0.79 in 2024 and 0.83 in 2023 with the EA's own trailing (1.00 and 0.69 with the 23-system picks).
- Year by year (15 Nov 2026): set up on three years, traded on the next, rolling forward, 58 entry conditions tried one at a time. Gold: nothing passed. BTC M30 with the Stochastic turn rule met the pass rule, but about 1.2 such passes are expected by chance in 472 cells, and in the kept-back 2026 months it gave 1.26 on 267 trades, under 1.3. EURUSD: nothing passed. US500: one cell met the pass rule, failed the chance check, and no setup qualified for 2026. This is what `LOMA_NEXT_PROMPT.md` asked for in its steps 1, 2, 3 and 5. The blanks of its step 4 are still empty in the file.
- Tick replay of the EA's 14 trailing systems (18 Nov): the best set of each timeframe did not hold on the earlier data.
- The nine best combinations of 2026 (32 presets) were tested forward from 14 Nov to 15 Dec 2026 with assumed costs (BTC spread 20 USD and an assumed overnight charge, gold at VT's costs; VT's own BTC figures were not found), and in an account simulation at 0.5% and 1% risk. They were picked on 16 May to 13 Nov 2026, so the month after was unseen when they were chosen. It has been looked at since. One month is not proof.

Open. Ask the user which one. Each needs a decision, data or hours of compute.

1. **A Strategy Tester run of v1.35 on the user's PC.** v1.35 has never run in MetaTrader, as far as the repository records. The first useful test is a short run of a few presets on VT Markets real ticks, comparing the trades with the Python replay, as was done for v1.33 (240 of 247 trades matched, `LOMA_START_HERE.md`). `research/results/tick/forward2026/account_nine/positions_forward.csv` lists every position the simulation took in the forward month (243: 211 BTCUSD, 32 XAUUSD; its times are server time, New York + 7 h). Lot sizes differ; compare entry times, directions and exits. A concrete start: the four gold presets of the nine (`presets/nine2026/gold/`, M10 with ATR-at-entry trailing) on VT's XAUUSD-ECNc, 14 Nov to 15 Dec 2026, against the 32 XAUUSD rows. For BTC first read VT's BTCUSD symbol specification (spread, swap, commission, contract size, minimum lot, stops level): the guide says VT's own figures were not found. `research/make_loma_report_data.py` built the 240-of-247 figure from the tester reports (June to 6 Nov); `research/loma_compare_mt5.py` compared only 1 Mar to 15 May. Both point to folders of an earlier session, so read and adapt them instead of running them. Needs the user's go-ahead and the precautions of section 4.
2. **The user's own rules**: step 4 of `LOMA_NEXT_PROMPT.md` ("I take a Loma trade by eye only when ...", "I skip it when ..."). Ask for the two sentences and for the period of charts they were formed on. Treat that period as calibration data and test the rules only on later data, as one more entry condition in `research/hump_wf.py` (`conditions()` there), under the pass rule below.
3. **More entry conditions** than the 58 tried (listed in `research/results/wf/*_wf_summary.json`, defined in `research/hump_wf.py`), one at a time, same protocol.
4. **A forward check of the nine** on days after 15 Dec 2026. Only data after that date is untouched, and only while the 32 presets stay exactly as they are: do not drop, add or re-tune any preset after looking at new days. In the guide's "realistic" cost scenario (BTC at a 20 USD spread with an assumed overnight charge) 2 of the 9 combinations lost money in the forward month. The 2026 months to 13 Nov were the one-off final check of the year-by-year test, and 14 Nov to 15 Dec is the nine's forward month, so do not call either of them untouched. If there is too little new data, say "passed the walk-forward, not confirmed". It needs the inputs of section 4 rebuilt. Ask first.

Pass rule (defined in `research/hump_wf.py`; `LOMA_NEXT_PROMPT.md` states a looser version without the 100-trade and two-year minimums). Choose on calibration data only. Over all unseen years together: PF of 1.3 or more on at least 100 trades; 1.1 or more with stressed costs; no unseen year with 50 or more trades below 1.0; at least two unseen years with 50 or more trades. Setups whose usual stop is under 8 times the round-trip cost are dropped. Then the chance check (`research/results/wf/chance_check.json`). Costs: gold at VT Markets (spread 0.15 USD, which is 1.5 pips, plus 0.60 USD per lot; on VT's XAUUSD-ECNc 1 lot = 1 ounce, as the user reported it); BTC with a 10 USD spread (the forward test of the nine used 20 USD). Independent checks of the simulator and of every number. If nothing passes, say so plainly.

## 6. Work hygiene

- Put new scripts and results under `research/`. Keep large data out of git.
- Commit small, with messages that say what and why. Stage files by name, never with `git add -A`: the repository root may hold a loose `.ex5` or `.log`. Change the status text in `README.md` only with verified numbers, and only if the user asks.
- Before you finish, `git status` shows nothing that you created and did not mean to keep: no `.ex5` or `.log` left in the repository root. In a clone that is not yours, never clean, reset or stash to get there; use a fresh clone or a plain download instead.
- Commit on your own branch. Push it only if the user asks (never `main`), and only if the sandbox allows it. If you cannot push, or have nothing to commit, say so in the report. That is not a failure.
