# AMVI on BTCUSDT: what improves it

Date: 2026-12-22. Follows `REPORT.md` (the calibration of 2026-11-26). Same Python copy of the
script, same data source (Binance BTCUSDT perpetual, every stop and target walked second by
second), same costs unless a line says otherwise: 0.05% per side, 1 tick, funding (the lab's
rule). Nothing here ran on TradingView.

## Short version

1. **The 50 days since the report did not break anything.** From 2026-11-01 to 2026-12-20,
   data no step had seen: the 15m file made +2.5R in 14 trades, the 3m file +2.1R in 5, the
   4h file +5.0R in 11, the 1m file +17.0R in 2. That is far too few trades to show an edge;
   it shows that nothing stopped working.
2. **Running two files together is the improvement that holds.** The 15m and 3m files barely
   move together (correlation of their monthly results 0.03). Run both at 0.25% risk per
   trade each and you get about what one file makes with calmer months: on 2021-2023 +10.1%,
   worst month -0.9R against -1.6R and -1.9R for the files alone, 71% of months positive
   against 65% and 59%, and less than half the 15m file's drawdown. Run both at 0.5% each and
   you get about twice as much (+20.2% on 2021-2023) with about the 15m file's drawdown there
   (3.3% against 3.5%; in the last three years 2.5% against 1.8%). Both stay inside your lab's
   limits (0.5% per trade, hours to one day). This needs no new choice: it uses the two files
   as they are.
3. **Limit-order entries help the average setting a lot, the files hardly at all.** Entering
   with a limit order at the signal candle's close instead of a market order at the next open
   pays the maker fee (0.02%) instead of the taker fee (0.05%), and so does a target, which is
   a limit order anyway. For the same settings, only the order type changed, 93% to 100% of
   them did better on every chart, by a median of +22R on 5m and +6R on 10m over three years.
   But the files already trade rarely with wide stops and pay little commission (0.03R per
   trade on the 15m file, at most 0.10R on the others), and a limit order misses some of the
   best trades, those that run away at once. For the four files the change is +0.8R to +2.3R
   in the last three years and mixed on 2021-2023 (15m: +19.7R becomes +16.5R; 3m, 4h and 1m
   within 0.3R). The files keep their market entries.
4. **A volatility gate does not help reliably.** No new trade when the ATR is below the
   chart's median ATR% (commission in R then at most about half its usual size): a little
   better below 15m, worse on 4h. Not adopted.
5. **A new calibration with limit-order entries (`limit/REPORT.md`) gives 30m its first
   file, and nothing for 5m and 10m.** 30m: USABLE, +37.6R on 2021-2023, but a tie between
   three equally rated settings chose it (the three made +37.6R, +19.0R and +4.6R there), so
   expect much less. 15m: the same setting as the market-order file, and no better, so the
   market-order file stays. 5m and 10m: the same settings as with market orders, which still
   do not hold up on 2021-2023 (5m: -3.3R; 10m: +9.1R, positive in only 83% of resamples). The
   25 steadiest candidates make money there as a group, but 25 copies of the script are not
   practical. Your 5m and 10m charts still have nothing to load.

**What I would do.** Run the 15m and the 3m file side by side on alerts (each with its own
check from `REPORT.md`, section 9), at 0.25% risk per trade each when the money starts.
Keep the 4h file out of the lab: its trades last up to 8 days. The 30m file of
`limit/REPORT.md` can join them later, on alerts on its own first (that report says how).

**Why this could fail.** The two files' support comes from 2021-2023, the 3m file's mostly
from January to October 2023; a low correlation in the past does not promise a low one
later; and running two files means two sets of alerts to check.

## 1. The 50 new days

Every bar from 2026-11-01 to 2026-12-20 (the archive's last full day when this ran; funding
only to 2026-11-30, the archive lags a month). Base costs. The candidates are the same 25 (12
on 1m) as in `REPORT.md`; "as a group" is their average, i.e. trading all of them with 1/25 of
the risk each. The random settings are 400 per chart that trade with the filter.

| Chart | Verdict | Pick | Candidates as a group | Share of candidates positive | Random with-the-filter settings: median, share positive |
|---|---|---|---|---|---|
| 1m | PAPER-TRADE | +17.0R in 2 trades | +28.5R | 75% of 12 | -5.0R, 27% |
| 2m | NOT RECOMMENDED | +0.3R in 5 trades | +7.4R | 68% of 25 | -0.7R, 40% |
| 3m | USABLE | +2.1R in 5 trades | +1.2R | 56% of 25 | -0.3R, 45% |
| 5m | NOT RECOMMENDED | +0.0R in 0 trades | +6.5R | 68% of 25 | -0.6R, 44% |
| 10m | NOT RECOMMENDED | +2.3R in 6 trades | +3.8R | 64% of 25 | -0.5R, 43% |
| 15m | USABLE | +2.5R in 14 trades | +0.1R | 64% of 25 | -0.2R, 46% |
| 30m | DO NOT TRADE | +0.3R in 3 trades | +1.5R | 72% of 25 | +0.1R, 51% |
| 1h | NOT RECOMMENDED | +0.0R in 0 trades | +1.1R | 64% of 25 | +0.6R, 59% |
| 4h | USABLE | +5.0R in 11 trades | +3.9R | 80% of 25 | +1.2R, 71% |

Log: `results/fresh_check.txt` (`tools/fresh_check.py`).

## 2. Two files together

The trade lists of `results/` combined, each trade at the risk shown (R in units of 0.5% of
the account). Drawdown trade by trade; months by the month a trade was opened.

| Period | Combination | Total | Largest drawdown | Months positive | Worst month | Mean / spread of the months |
|---|---|---|---|---|---|---|
| 2021-01 to 2023-10 | 15m alone, 0.5% per trade | +19.7R (+9.8%) | 7.0R (3.5%) | 65% | -1.6R | 0.40 |
| | 3m alone, 0.5% | +20.6R (+10.3%) | 2.9R (1.4%) | 59% | -1.9R | 0.43 |
| | **15m + 3m, 0.25% each** | **+20.2R (+10.1%)** | **3.3R (1.7%)** | **71%** | **-0.9R** | **0.58** |
| | 15m + 3m, 0.5% each | +40.3R (+20.2%) | 6.7R (3.3%) | 71% | -1.8R | 0.58 |
| | 15m + 3m + 4h, 0.5% each | +61.7R (+30.8%) | 8.7R (4.4%) | 65% | -3.4R | 0.55 |
| 2023-11 to 2026-10 (chosen here) | 15m alone, 0.5% | +21.1R (+10.6%) | 3.7R (1.8%) | 67% | -2.1R | 0.40 |
| | 3m alone, 0.5% | +23.4R (+11.7%) | 2.9R (1.4%) | 53% | -2.1R | 0.43 |
| | **15m + 3m, 0.25% each** | **+22.2R (+11.1%)** | **2.5R (1.2%)** | **72%** | **-1.2R** | **0.58** |
| | 15m + 3m, 0.5% each | +44.5R (+22.2%) | 4.9R (2.5%) | 72% | -2.4R | 0.58 |
| | 15m + 3m + 4h, 0.5% each | +79.7R (+39.9%) | 6.2R (3.1%) | 67% | -3.4R | 0.66 |

Correlation of the monthly results, 2021-2023: 15m and 3m 0.03, 15m and 4h 0.29, 3m and 4h
0.23 (the last three years: 0.03, 0.33, 0.17). In the 50 new days both the 15m and the 3m file
made money.

## 3. Limit-order entries and the volatility gate

**The study** (`tools/exec_study.py`, `results/exec_<minutes>m.txt`) chooses nothing: a random
sample of the search's settings that trade with the filter (at least 30 trades in each half),
each backtested over the search window with only the execution changed. "Limit entry": a limit
order at the signal candle's close, valid one candle; it fills only when price trades through
it by a tick (found second by second), at its own price, maker fee; targets at the maker fee;
stops and time stops at market, taker fee. The last column charges the same limit orders the
taker fee: what the order type does without the fee saving.

| Chart | Settings | Positive in both halves: market / limit entry | Net result above zero: market / limit entry | Same setting with a limit entry: better / median change | Limit orders filled | The limit order with the taker fee: median change |
|---|---|---|---|---|---|---|
| 1m | 200 | 2.5% / 3.5% | 5.5% / 8.0% | 99% / +77.1R | 91% | +2.6R |
| 2m | 200 | 3.5% / 6.5% | 7.5% / 12.5% | 98% / +16.1R | 95% | -0.6R |
| 3m | 200 | 6.5% / 9.5% | 11.0% / 15.5% | 100% / +14.6R | 96% | -1.2R |
| 5m | 200 | 5.0% / 9.0% | 11.5% / 19.0% | 98% / +21.8R | 96% | -2.2R |
| 10m | 300 | 11.7% / 16.0% | 22.0% / 30.7% | 93% / +5.9R | 97% | -1.3R |
| 15m | 300 | 9.7% / 14.0% | 24.7% / 30.0% | 95% / +6.6R | 98% | -1.5R |
| 30m | 300 | 14.0% / 21.3% | 31.7% / 42.3% | 95% / +5.9R | 98% | -1.2R |
| 1h | 300 | 14.7% / 20.0% | 35.0% / 47.0% | 95% / +4.7R | 99% | -0.7R |
| 4h | 300 | 32.3% / 37.7% | 57.7% / 64.7% | 93% / +1.5R | 99% | +0.0R |

Valid three candles instead of one, or placed 0.1 ATR better than the close, changes little
(the logs have them). The gain is the fee saving: without it the limit order is slightly worse
than the market order on every chart below 4h, because it misses some trades that run away.

**The gate**: no new trade when the exit ATR is below the chart's median ATR(14) as % of price
over the search window.

| Chart | Gate: positive in both halves (market) | Gate: median change | Limit entry and gate: median change |
|---|---|---|---|
| 1m | 2.5% (without: 2.5%) | +34.9R | +94.3R |
| 2m | 3.5% (without: 3.5%) | +3.8R | +18.7R |
| 3m | 7.0% (without: 6.5%) | +3.0R | +16.1R |
| 5m | 4.0% (without: 5.0%) | +7.6R | +25.1R |
| 10m | 13.3% (without: 11.7%) | +1.5R | +6.8R |
| 15m | 8.3% (without: 9.7%) | +1.4R | +5.8R |
| 30m | 11.0% (without: 14.0%) | +1.0R | +4.9R |
| 1h | 13.3% (without: 14.7%) | +1.8R | +4.6R |
| 4h | 24.3% (without: 32.3%) | -2.4R | -1.7R |

**The existing picks and their candidates, with the limit entry** (`tools/exec_picks.py`,
`results/exec_picks.txt`; 2021-2023 is a second look, the fresh weeks a first one):

| Chart | Verdict | Pick, search window: market -> limit | Pick, 2021-2023 | Pick, fresh 2026-11-01 to 12-20 | Candidates as a group, 2021-2023 | Group, fresh |
|---|---|---|---|---|---|---|
| 1m | PAPER-TRADE | +107.1 -> +108.6R | +54.8 -> +55.1R | +17.0 -> +17.1R (2 trades) | +60.3 -> +68.9R | +28.5 -> +28.8R |
| 2m | NOT RECOMMENDED | +12.0 -> +13.1R | +1.3 -> +2.7R | +0.3 -> +0.4R (5 trades) | +54.0 -> +55.2R | +7.4 -> +7.6R |
| 3m | USABLE | +23.4 -> +24.2R | +20.6 -> +20.7R | +2.1 -> +2.2R (5 trades) | +18.6 -> +20.5R | +1.2 -> +1.3R |
| 5m | NOT RECOMMENDED | +16.1 -> +19.3R | -1.0 -> -3.3R | +0.0 -> +0.0R (0 trades) | +27.0 -> +31.0R | +6.5 -> +2.5R |
| 10m | NOT RECOMMENDED | +14.6 -> +18.4R | +8.7 -> +9.1R | +2.3 -> +2.4R (6 trades) | +25.3 -> +28.6R | +3.8 -> +2.3R |
| 15m | USABLE | +21.1 -> +22.6R | +19.7 -> +16.5R | +2.5 -> +1.9R (14 trades) | +14.7 -> +15.6R | +0.1 -> +0.2R |
| 30m | DO NOT TRADE | +20.2 -> +20.9R | +4.8 -> +4.6R | +0.3 -> +0.3R (3 trades) | +12.1 -> +12.9R | +1.5 -> +1.7R |
| 1h | NOT RECOMMENDED | +22.0 -> +23.4R | +7.5 -> +8.4R | +0.0 -> +0.0R (0 trades) | +17.1 -> +18.3R | +1.1 -> +1.1R |
| 4h | USABLE | +35.2 -> +37.5R | +21.4 -> +21.3R | +5.0 -> +5.2R (11 trades) | +12.5 -> +13.4R | +3.9 -> +3.9R |

## 4. How the limit entry was checked

`tools/amvi_exec.py` is a copy of the engine's order simulation with the two options; the
engine itself is unchanged. With market entries it gives exactly the engine's trades for 100
of 100 random settings on 3m, 15m, 1h and 4h, second by second, and 7 hand-computed limit and
gate cases pass (`tools/test_exec.py`). The Pine files do not have the limit entry.

## 5. Files

| Path | What it is |
|---|---|
| `tools/amvi_exec.py`, `tools/test_exec.py` | the order simulation with limit entries and the gate; its checks |
| `tools/exec_study.py`, `results/exec_<minutes>m.json` / `.txt` | the execution study, per chart |
| `tools/exec_picks.py`, `results/exec_picks.json` / `.txt` | the picks and candidates with limit entries, three periods |
| `tools/fresh_check.py`, `results/fresh_check.json` / `.txt` | the 50 new days |
