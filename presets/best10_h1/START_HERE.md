# The ten best 1-hour presets for the Loma EA v1.35: start here

Ten preset files for `XAUUSD_Loma_TrendPullback.mq5` v1.35, five for Bitcoin (BTCUSD) and five for gold (XAUUSD). All use the 1-hour chart and the new exit: no profit target, and once a trade is 1R ahead the stop follows 1R behind the best price. R is the amount you risk on one trade. The EA itself is unchanged.

They were picked from 1,600 random settings, using only the years before 2026. Then 2026 was opened as the test. That year is new only for this choice: the 1-hour chart and the new exit come from earlier tests that already included 2026.

> **Strategy Tester and demo account only. These are not a proven edge.**
> - **Two months made all the profit.** The ten made +64.6R in 2026: +65.1R in January and November, and -0.5R in the other ten months together.
> - **Gold's profit is one move.** All five bought on 19 January and were stopped out on 29 January: +27.8R. The other 95 gold trades lost 10.7R.
> - **Bitcoin's profit came from trades opened on Saturdays and Sundays:** 46 trades, +46.3R. Twelve of them, in three moves, made +40.6R. The 101 weekday trades made +1.1R. In the years before, weekends were not better, so this looks like luck. If your broker has no Bitcoin prices on weekends, the five come out at -1.9R.
> - **Expect less.** Picked the same way in earlier years, five presets made +0.05R a trade on Bitcoin and +0.09R on gold in the year after. On Bitcoin all of that came in 2020: from 2021 to 2025 such picks lost 0.02R a trade. In 2026 it was +0.32R and +0.17R.
> - **They do not pass this project's full rule.** It asks for two new years without a loss. This is one year, and in earlier years the same way of picking also had losing ones.
> - **They have never run in MetaTrader.** All figures come from a backtest in Python.

## The ten in 2026

After costs. Bitcoin 1 January to 16 December, gold 2 January to 11 December 2026.

| Preset | Trades | Result | Profit factor | Won | Largest drop (closed trades) |
|---|---|---|---|---|---|
| `Loma_BTC_H1_Best1_Both_AllDay_D1` | 24 | +16.5R | 3.01 | 67% | 3.0R |
| `Loma_BTC_H1_Best2_Both_AllDay_D1` | 21 | +11.3R | 2.10 | 52% | 4.1R |
| `Loma_BTC_H1_Best3_Both_AllDay_NoFilter` | 36 | +1.0R | 1.05 | 44% | 6.4R |
| `Loma_BTC_H1_Best4_Both_AllDay_D1` | 41 | +8.8R | 1.43 | 51% | 6.4R |
| `Loma_BTC_H1_Best5_Both_AllDay_H4` | 25 | +9.8R | 1.94 | 60% | 3.1R |
| **Bitcoin, all five** | **147** | **+47.4R** | **1.69** | **54%** | **13.7R** |
| `Loma_Gold_H1_Best1_Both_AllDay_D1` | 18 | +10.0R | 2.41 | 56% | 3.7R |
| `Loma_Gold_H1_Best2_Both_AllDay_H4` | 17 | -4.7R | 0.61 | 29% | 11.5R |
| `Loma_Gold_H1_Best3_Both_AllDay_H4` | 28 | +1.9R | 1.12 | 43% | 6.6R |
| `Loma_Gold_H1_Best4_Both_AllDay_NoFilter` | 21 | +3.4R | 1.28 | 43% | 5.1R |
| `Loma_Gold_H1_Best5_Both_AllDay_D1` | 16 | +6.6R | 2.08 | 56% | 2.0R |
| **Gold, all five** | **100** | **+17.1R** | **1.32** | **45%** | **17.0R** |

The number in the name is the order in which they were picked. It is not the place among all settings, because settings that mostly take the same trades as one already picked were skipped: before 2026 the five stood at places 1, 24, 32, 67 and 99 on Bitcoin (of 1,448) and 1, 30, 32, 42 and 85 on gold (of 1,184).

The average of all 1,600 settings in 2026 was profit factor 1.25 on Bitcoin and 0.96 on gold. Keep the ten as they are: dropping the weak ones now would be picking by 2026, and the test would be worth nothing.

**On other prices Bitcoin stays about the same and gold gets a little weaker.** Bitcoin: profit factor 1.64 second by second at a 20 USD spread, and 1.61 on Binance's futures prices. Gold: 1.28 on real ticks from a second source at VT Markets' costs. That is just under the 1.3 this project asks for. Your broker's prices will differ a little as well.

## Before you run them

- **Right market.** Load the BTC files only on BTCUSD and the Gold files only on XAUUSD.
- **Weekend prices.** In MT5: Market Watch, right-click BTCUSD, **Specification**, look at the trading sessions of Saturday and Sunday.
- **Spread.** Above 30 USD on Bitcoin or 0.60 USD on gold the EA takes no trade (`MaxSpread_Points`). The trade lists ignore this limit. On the ticks it stopped 4 of the 100 gold trades, all opened between 01:00 and 03:00 server time, when gold's spread is widest.
- **Account size.** At 0.5% risk, $10,000 is enough for every trade if one gold lot is 1 ounce (VT's XAUUSD-ECNc, as you reported it) and one Bitcoin lot is 1 BTC. Where a gold lot is 100 ounces, 78 of the 100 gold trades would need less than the smallest lot, and the EA skips them.
- **Commission.** Set `CommissionPerLot` to your round-trip commission per lot in the account's currency.
- **Several at once.** In 2026 up to 8 of the ten had a trade open at the same time: 4% of the account at 0.5% each. The largest drop of all ten together was 20.6R in closed trades, and 26.5R with open trades counted: about 13% of the account. In the years they were picked on, the ten once fell 42.5R in closed trades, about 21%.
- **Server clock.** Tested on New York + 7 hours, the clock of VT Markets.
- **On a demo account.** One chart per preset on a hedging account, Algo Trading on, and MT5 running day and night, on weekends too for Bitcoin. The EA moves the stop itself: while MT5 is closed, the stop stays where it was. The target you see, 20R away, is out of reach on purpose.

## Test one in the Strategy Tester

1. Use an MT5 that holds only a demo account, not the one that trades live, and do not switch the live one to a demo login. If you have no second MT5, let Codex set one up (below). Choose **File > Open Data Folder** and copy the zip's `MQL5` folder over the `MQL5` folder there.
2. In MetaEditor open `MQL5/Experts/XAUUSD_Loma_TrendPullback.mq5` and press **F7**. It must say 0 errors, 0 warnings.
3. In MT5 press **Ctrl+R**. Choose the EA, your broker's BTCUSD or XAUUSD, **H1**, 1 January to 16 December 2026, **Every tick based on real ticks**, deposit 10000 USD (on a cent account 1000000 USC).
4. On the **Inputs** tab right-click and choose **Load**. The window opens in `MQL5\Profiles\Tester`: go up two folders, open `Presets` and pick one of the ten files.
5. Press **Start**, then compare the trades with the lists in `expected_trades`. The column `preset` is the number in the file name, and the times are server time. The lists end on 11 December (gold) and 16 December (Bitcoin).

Single trades can differ a lot, because a few dollars decide whether a stop is hit. One example: Bitcoin 5's buy of 19 August ended at +0.7R in the test with a 20 USD spread and at +10.7R with 30 USD.

## Or let Codex do it

Paste this into Codex on the Windows PC that has your MetaTrader 5:

```
Test ten 1-hour presets of my Loma EA v1.35 in the MetaTrader 5 Strategy Tester on this Windows PC and compare the trades with the expected ones.

This is my go-ahead for a Strategy Tester run under section 4 of AGENTS.md. It replaces the assignment in section 1. Simulated tests only: place no order, attach nothing to a chart, leave Algo Trading off. If you are not running on my Windows PC, stop and say so.

Repository (public): https://github.com/mreyesllc89-creator/master
Branch: claude/xauusd-m1-liquidity-ea-va5g23 (not main)
<RAW> = https://raw.githubusercontent.com/mreyesllc89-creator/master/claude/xauusd-m1-liquidity-ea-va5g23

1. RULES. Read <RAW>/AGENTS.md to its last line, "END OF AGENTS.md". Sections 0 and 4 apply to this job. For the test folder <TEST> below, this prompt wins where they differ. If something is blocked, tell me what to allow. Do not work around it.
   My regular MT5 may be trading live. Never start, stop, change or log in to it. Handle a MetaTrader process only if its full path is in <TEST>, never by its name alone. Use no MetaTrader connector (MCP).

2. TEST MT5. It is a separate one that holds only a demo account, in C:\MT5_LomaTest (= <TEST>). If that folder exists already, ask me whether it is my test MT5 (from an earlier run of this test or of the nine combinations). If it is, skip a, and skip c if the title of its window says Demo Account. If it is not, ask me for another folder name, without spaces or apostrophes in its path.
   a. Find the program folder of my regular MT5 as in AGENTS.md 3.1 step 1 (read only; if there are several, ask me which one is VT Markets). Make <TEST> and copy only terminal64.exe, metaeditor64.exe and metatester64.exe into it. Do not run an installer: it could take over the desktop icon of my regular MT5.
   b. Start <TEST>\terminal64.exe with /portable; it fills the folder by itself. Do this, the compile and every look at processes or %APPDATA% outside your sandbox, as my own Windows user (ask me to approve that).
   c. Have me cancel the first dialog and check that File > Open Data Folder in the new window opens <TEST>. Only then I log in there to my VT Markets demo account (best in USD, same account type as my real one), with "Save password" ticked. If VT Markets is not listed or I have no demo account yet, guide me through File > Open an Account.
   d. I tell you the account's currency (USD or USC), the exact symbol names of gold and Bitcoin and, from Market Watch > right-click > Specification, their contract size, minimum volume, stops level, commission, swap and trading sessions (above all: is Bitcoin quoted on Saturday and Sunday?). Then I close that window (its title must say Demo Account).
   e. The journal in <TEST>\logs must name only VT Markets' demo server. If not, stop. Never ask for my password or account number, and never repeat the number from the journal.

3. FILES. You may create and overwrite files in <TEST>, nowhere else.
   - If <TEST> was used before, move old results away first: rename <TEST>\loma10 to loma10_old_<date and time>, and delete XAUUSD_Loma_TrendPullback.ex5 and XAUUSD_Loma_TrendPullback.log in <TEST>\MQL5\Experts.
   - Make the folder <TEST>\loma10 and download into it <RAW>/presets/best10_h1/Loma_Best10_H1_v1_35.zip
   - Copy the zip's MQL5 folder over <TEST>\MQL5. It brings the EA, the include and the ten presets. The zip's expected_trades folder holds the lists for step 7.
   - Compile <TEST>\MQL5\Experts\XAUUSD_Loma_TrendPullback.mq5 with <TEST>\metaeditor64.exe, as in AGENTS.md 3.1 steps 5 and 6 with <TEST> for both <MT5> and <SCRATCH>. Go on only if the log says "Result: 0 errors, 0 warnings" and both sources have the hashes of AGENTS.md section 2.
   - Do not edit the EA, the include or the files in <TEST>\MQL5\Presets.

4. ONE RUN PER PRESET, one at a time. <RUN> = the preset's file name without .set.
   a. Copy the preset to <TEST>\MQL5\Profiles\Tester\XAUUSD_Loma_TrendPullback.set (exactly this name, plain ASCII, written again before every run). In this copy only, set CommissionPerLot (step 6) and add the line EVK_RunName=<RUN>.
   b. Write <TEST>\loma10\run.ini in plain ASCII:
      [Tester]
      Expert=XAUUSD_Loma_TrendPullback
      ExpertParameters=XAUUSD_Loma_TrendPullback.set
      Symbol=<exact symbol name>
      Period=H1
      Model=4
      ExecutionMode=0
      Optimization=0
      FromDate=2026.01.01
      ToDate=2026.12.17
      ForwardMode=0
      Deposit=10000
      Currency=USD
      Leverage=1:100
      Visual=0
      Report=loma10\<RUN>.htm
      ReplaceReport=1
      ShutdownTerminal=1
      (On a cent account: Currency=USC and Deposit=1000000. If one gold lot is 100 ounces, use ten times the deposit for the gold runs and tell me: otherwise the EA skips most trades as too small.)
   c. Start it as in 2b, with '/portable','/config:<TEST>\loma10\run.ini'. It closes by itself, even when the test could not start. Wait until no terminal64.exe from <TEST> runs (an update can restart it). If there is no report then, read the journal and start it once more. The first run of each market downloads a year of ticks and can take long: look at the logs every minute. If nothing changes for 15 minutes, ask me what the window shows.
   d. Check every run before you use it. The logs (UTF-16) are <TEST>\logs\<date>.log, <TEST>\Tester\logs\<date>.log and <TEST>\Tester\Agent-*\logs\<date>.log. Each holds all runs of the day, so read only what this run added.
      - There is no "tester didn't start" and no "start time changed to ...". If the start was changed, tell me the new date and leave out the expected trades before it.
      - The report has the right symbol, H1 and the dates above. Note its history quality and share of real ticks. Below 90% ask me.
      - The inputs in the report equal all 68 lines of the preset, except CommissionPerLot. Compare numbers as numbers. This matters: MetaTrader can use the EA's defaults without a warning, and then the run is worthless. In that case try once without the ExpertParameters line, then once with all inputs in a section [TesterInputs] of run.ini (MetaTrader's own format: Name=value||value||0||value||N, text without ||). If they still differ, stop and tell me.
      - If there are no trades, tell me the reason from the EA's "[LOMA]" lines. Do not turn on Algo Trading.

5. ORDER. Go on by yourself while the checks pass.
   a. First only Loma_Gold_H1_Best3_Both_AllDay_H4 (28 expected trades).
   b. Then the other four gold presets. Expected for Best1 to Best5: 18, 17, 28, 21 and 16 trades.
   c. If fewer than 80% of these 100 (or of those left after a changed start) have a match, stop, look for the cause and tell me. (On a second price source 91 of the 100 were found again.)
   d. Then the five Bitcoin presets. Expected for Best1 to Best5: 24, 21, 36, 41 and 25 trades, 147 in all. 46 of them were opened on a Saturday or Sunday. If the tester has no Bitcoin prices on weekends, that list does not hold: run them anyway, do not match single trades, and report the tester's Bitcoin results on their own (without weekend prices the backtest made 103 trades and -1.9 R after costs).

6. COSTS. CommissionPerLot changes only the lot size. For XAUUSD-ECNc (1 lot = 1 ounce) use 0.6 in a USD account, 60 in a cent account. For any other symbol use the round-trip commission per lot from its specification, in the account's currency (an amount in USD x 100 on a cent account), 0 if there is none, and tell me what you used. The tester may charge something else: leave that as it is and read the real charge from the report's deal list.

7. COMPARE with expected_trades\trades_2026_XAUUSD.csv and trades_2026_BTCUSD.csv. The column preset is the number in the preset's name (Best1 to Best5). Times are broker server time. The gold list ends on 11 December 20:07 and the Bitcoin list on 16 December 01:59: list tester trades opened later separately and leave them out of the comparison and the totals.
   - The tester's trades are in the newest %APPDATA%\MetaQuotes\Terminal\Common\Files\EVK\<RUN>_*.csv. It must have been written during this run; if not, treat the run as failed. Its magic column must equal the preset's MagicNumber (one empty row = no trades). open_time and close_time there are seconds. Leave other files there alone.
   - A trade matches when the direction is the same and the entries are in the same or a neighbouring hour. Use each trade once. If all times are off by whole hours, it is the server clock: tell me.
   - For matched trades compare the exit time and R before commission and swap. Tester: (exit - entry) / (entry - sl). Expected: (exit_price - entry_price) / (entry_price - first_stop). Both work for buys and sells.
   - Check your reading of the expected lists first: in these terms gold has 100 trades, +19.9 R and profit factor 1.38; Bitcoin has 147 trades, +52.6 R and 1.78. The gold list's prices contain the commission too (0.03% of the price for spread and commission together). On equal prices a gold trade that ends on the trailing stop usually comes out 0.02 to 0.13 R better in the tester, and one stopped at its first stop stays at -1 R. A few end earlier because the smaller spread moves the stop, so the gold total can still be lower: the backtest repeated with only a 0.15 USD spread gave +17.6 R and profit factor 1.33.
   - Expect some large differences: the stop follows the price, and a few dollars decide whether a trade is stopped or runs on. Bitcoin Best5's buy of 19 August 15:00 can end near +0.7 R or near +10.7 R.
   - Explain every trade that is on one side only. For a missing one, quote the EA's "[LOMA] No trade: ..." line of that hour, from this preset's run only. If there is none, write "no signal on VT's prices". Usual reasons: spread over 0.60 USD on gold or 30 USD on Bitcoin, market closed, or prices that differ from the data of the list (OANDA for gold, Binance for Bitcoin). The gold list has no prices from 30 November 10:28 to 1 December 02:00, so its trades of 1 December can differ.

8. REPORT in plain words.
   - One table row per preset: tester trades, expected trades, matched trades, then total R and profit factor before commission and swap (winning R / losing R), tester and expected side by side, and the tester's net result in USD. Then totals for gold and for Bitcoin, and Bitcoin once more split into trades opened on weekdays and on weekends.
   - MT5 build, history quality, spread, commission and swap in the tester, the records AGENTS.md section 4 asks for, every mismatch with its reason, and all that failed or was skipped.
   - 2026 has been looked at already. A good match shows that the EA trades like its backtest, not that the settings will make money. Do not change, drop or re-tune a preset because of it, and do not recommend live trading.
   - Keep reports, logs and tables in <TEST>\loma10. Commit and upload nothing. At the end, ask me whether to put the tables, without account number, names or Windows paths, on your own branch codex/mt5-tester.
```

## What is in the zip

| File | What |
|---|---|
| `MQL5/Experts/XAUUSD_Loma_TrendPullback.mq5` | The EA v1.35, the same file as in your other Loma zips. |
| `MQL5/Include/EVK/EVK.mqh` | Records trades in the Strategy Tester. The EA needs it to compile. |
| `MQL5/Presets/` | The ten presets. |
| `BEST10_PRESETS.csv` | The settings and the 2026 result of each preset. |
| `expected_trades/` | Every trade of the ten in 2026 in the backtest: entry, first stop, exit, result after costs. |

The full report, with how they were picked and every check: `research/improve/BEST10.md` in the repository.
