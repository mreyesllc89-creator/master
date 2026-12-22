# AMVI on BTCUSDT 5m, 10m, 15m, 30m, 1h and 4h with limit-order entries

Date: 2026-12-22. A second calibration of four charts, after `IMPROVEMENT.md` showed that
entering by limit order lowers the commission of the average setting a lot: first 5m and 10m
(the charts you trade), then 15m and 30m, then 1h and 4h. Same Python copy of the script, same Binance data
and second-by-second order walk, same selection rules and verdicts as `REPORT.md` (section 3);
only the entry changed:

- **Entry by limit order** at the signal candle's close, valid one candle. It fills only when
  price trades through it by a tick, at its own price, and pays the maker fee (0.02%). A target
  is a limit order too: it also needs a tick beyond its price and pays 0.02%. Stops, time
  stops and reversals stay market orders at 0.05% and 1 tick. Stressed costs double both fees
  and use 3 ticks of slippage.
- Each search used the same settings as `REPORT.md` (the same random draw: 12,000 on 5m and
  10m, 16,000 on 15m, 30m, 1h and 4h).
- 2021-01 to 2023-10 graded these picks too: a second look at that period, which also graded
  the market-order picks. Nothing ran on TradingView.

## Short version

1. **30m gets a file for the first time: `presets/AMVI_FGF_BTCUSDT_30m.pine` (in this
   folder), USABLE** (grade 2 of 5: test with alerts first; small size at most). On
   2021-2023, which it was not chosen on, it made +37.6R in 171 trades (+18.8% at 0.5% risk),
   +29.3R at stressed costs (double commission, 3 ticks), positive in 99% of resamples of its
   weeks and in each of the three years (+9.1R, +10.4R, +18.1R). In the last three years,
   where it was chosen, +47.1R in 172 trades. With market orders the 30m chart got no file
   (DO NOT TRADE). As shipped it has no time stop: 9 of its 343 trades lasted more than a day,
   up to 44 hours, beyond your lab's holding limit; "What I would do" says how to cap them.
2. **But a tie chose it, so expect much less than +37.6R.** The neighbour test, which picks
   the file among the candidates, rated three settings equally, and its tie-break took this
   one. On 2021-2023 the three made +37.6R, +19.0R and +4.6R; the last is the setting the
   market-order calibration chose for 30m, which failed. And 1 in 10 random settings that
   trade with the filter did as well there: on 30m in 2021-2023 trading with the filter did
   well in general. The test that asks whether the candidates beat random settings with the
   same trade directions fails on 30m (it passes on 5m, 10m and 15m): the choice adds nothing
   measurable beyond the direction. In the 50 new days (2026-11-01 to 2026-12-20) it made
   +1.0R in 8 trades: too few to tell.
3. **Its results do not depend on the cheaper fee, but its selection did.** With a market
   entry at the next open and 0.05% on every fill the same setting made +32.8R on 2021-2023
   and +41.9R in the last three years; with the limit entry but 0.05% on every fill, +30.2R
   and +38.3R. That matters because a live limit order can end up paying the taker fee (see
   "Live orders" below). But with market-order costs in the search the same rule chose a
   different setting (7053, +4.6R on 2021-2023), and the 30m chart got no file.
4. **15m: the same setting as the market-order file, and no better.** With limit entries it
   made +16.5R on 2021-2023 (+19.7R with market orders) and +1.9R in 13 trades in the 50 new
   days (+2.5R in 14). Keep the market-order 15m file; the limit one here is only the record.
5. **5m and 10m: no file**, as with market orders (below).
7. **1h and 4h: the same settings as with market orders, nothing new.** 1h stays NOT
   RECOMMENDED (+8.4R on 2021-2023, positive in only 88% of resamples; +7.5R with market
   orders). 4h stays USABLE with almost the same result (+21.3R on 2021-2023 against +21.4R),
   and its trades still last up to 8 days, beyond your lab's limit. Keep the market-order 4h
   file out of the lab, as `IMPROVEMENT.md` says; the limit one here is only the record.
6. **The searches find more, but mostly through the cheaper fee.** On all four charts more
   settings make money in both halves of the last three years, and there are about twice as
   many candidates. But the luck-only worlds, where no setting has an edge, rise with the
   cheaper fee too: on every chart the real share still lies inside the range luck produces
   (generated tables, "Is there more here than luck?"). What stands out from luck, as with
   market orders, is the trade direction: with the filter does better than inverted. And every
   hold-out test fails: a setting that does best in one part of the period still does not
   carry over to another.

**What I would do.** Keep the plan of `IMPROVEMENT.md`: the 15m and 3m files (market orders)
on alerts. Put the 30m file on alerts beside them, on its own first: check its trade list on
TradingView ("TradingView check" below) and watch about 20 alerts. Give it money only after
that, only after your lab's "go live", and at most at the same 0.25% per trade as the others.
Its monthly results barely move with theirs (correlation +0.01 with the 15m file and +0.28
with the 3m file on 2021-2023), so it would spread the risk; at 0.25% each the three made
+19.5% on 2021-2023 with a largest drawdown of 2.9%, but about half of that (+9.4%, its
+37.6R at half the risk) comes from the 30m file, which point 2 says not to count on; the 15m
and 3m files alone made +10.1%. To keep it inside your lab's holding limit (hours to one day),
set its input "Time Stop (bars, 0 = off)" to 48, after the TradingView check: its 9 trades of
more than a day (of 343) then end after 24 hours. That made +35.6R on 2021-2023 and +49.0R
in the last three years; it was not part of the selection, and the trade list was made
without it.

**Why this could fail.** The 30m file's +37.6R is the best of three equally rated settings,
graded on 2021-2023 for the second time, so it is flattered. Live fills can be worse than the
model's: the model lets every limit entry wait in the order book at 0.02%; an alert's order
can execute at once at the taker fee, or, sent as post-only, be refused and miss the trade.
The limit-order code has not been compiled on TradingView yet. And 8 trades in the 50 new
days say nothing yet.

## 30m in detail

### The tie

The neighbour test (`REPORT.md`, section 3) changes each input of a candidate one step and
asks how many of those neighbours stay positive in both halves of the last three years. With
limit entries three candidates scored 100%; the tie-break, fixed with the rule before any of
this ran, takes the one whose neighbours are steadiest in their weaker half (the highest
median t-value).

| Setting (row of the search) | Neighbours positive in both halves | Tie-break value | 2021-2023, limit entry | 2021-2023, market entry |
|---|---|---|---|---|
| 15962 (the file) | 100% | 1.55 | +37.6R, 171 trades | +32.8R, 175 trades |
| 7053 (the market-order calibration's 30m pick) | 100% | 1.33 | +4.6R, 66 trades | +4.8R, 68 trades |
| 11394 | 100% | 0.89 | +19.0R, 87 trades | +17.7R, 88 trades |

With market orders setting 15962 was a candidate too (the 7th steadiest of 25), but fewer of
its neighbours stayed positive in both halves, so 7053 came first. The three together average
+20.4R on 2021-2023: a fairer guess than +37.6R of what the rule finds on this chart, before
the flattering of a second look.

### Against random settings

Of the 400 random settings of the group test (limit entries, 2021-2023; median -7.6R), 5.8%
made +37.6R or more. Of the 197 among them that trade with the filter, 10.7% did (their
median +1.6R, their 90th percentile +37.8R). The 25 candidates made +12.9R on average and 92%
of them made money, but random groups of settings with the same trade directions reach that
too (their 95th percentile: +15.5R). In 1,000 luck-only worlds, where no setting has an edge,
the same selection gave a USABLE verdict in 0.4% of them: the result is not luck of the
search alone, but most of it may be the filter direction, which on 2021-2023 worked for most
30m settings. Logs: `results/untouched_check.txt`, `results/checks/tie_30m.txt`.

### What the order type and the fee do

The file's setting, only the execution changed (base costs otherwise;
`results/checks/exec_30m_pick.txt`):

| Execution | Last three years | 2021-2023 | 50 new days |
|---|---|---|---|
| Market entry at the next open, 0.05% on every fill (your lab's rule) | +41.9R, 175 trades | +32.8R, 175 trades | +0.7R, 8 trades |
| Market entry, targets at 0.02% | +45.2R | +35.6R | +0.8R |
| Limit entry, 0.05% on every fill | +38.3R, 172 trades (98% of the limit orders filled) | +30.2R, 171 trades (98%) | +0.7R, 8 trades |
| Limit entry, 0.02% on the entry and the target (the file) | +47.1R | +37.6R | +1.0R |

The limit order alone costs about 3R (2.6R on 2021-2023, 3.6R in the last three years): some
winners run away before it fills. The cheaper fee gains 7 to 9R (7.4R and 8.8R).

### Live orders

The model, like TradingView's tester, lets the limit order wait in the order book from the
candle's close. A live order sent by an alert arrives a moment later. If price has moved past
it in your favour by then (for a long, the market below the limit price), the order executes
at once: at the market price, a little better than the limit, but at the taker fee (0.06% on
Bitget). Sent as post-only, the exchange refuses it instead, and the trade is missed. How often
either happens depends on how fast your orders arrive; the data here cannot tell. The table
above bounds it: with the taker fee on every fill the setting still made +38.3R and +30.2R.

### Holding time

Trades last 4 hours on average. 3 of 172 in the last three years and 6 of 171 on 2021-2023
lasted more than a day (the longest 44 hours): the file has no time stop. With its input
"Time Stop (bars, 0 = off)" at 48 (one day), for information only
(`results/checks/timestop_30m.txt`):

| Time stop | Last three years | 2021-2023 | 50 new days |
|---|---|---|---|
| off (the file) | +47.1R (stressed +37.2R) | +37.6R (stressed +29.3R) | +1.0R |
| 48 candles | +49.0R (stressed +39.1R) | +35.6R (stressed +27.2R) | +1.0R |

### With the 15m and 3m files

The trade lists combined as in `IMPROVEMENT.md`, section 2: R in units of 0.5% of the
account; drawdown trade by trade; months by the month a trade was opened
(`results/checks/combine_30m.txt`).

| Period | Combination | Total | Largest drawdown | Months positive | Worst month |
|---|---|---|---|---|---|
| 2021-01 to 2023-10 | 30m alone, 0.5% per trade | +37.6R (+18.8%) | 9.8R (4.9%) | 68% | -4.9R |
| | 15m + 3m, 0.25% each (`IMPROVEMENT.md`) | +20.2R (+10.1%) | 3.3R (1.7%) | 71% | -0.9R |
| | 15m + 3m + 30m, 0.25% each | +39.0R (+19.5%) | 5.7R (2.9%) | 76% | -3.1R |
| | 15m + 3m + 30m, 0.167% each | +26.0R (+13.0%) | 3.8R (1.9%) | 76% | -2.1R |
| 2023-11 to 2026-10 (chosen here) | 30m alone, 0.5% | +47.1R (+23.6%) | 5.4R (2.7%) | 75% | -4.3R |
| | 15m + 3m, 0.25% each | +22.2R (+11.1%) | 2.5R (1.2%) | 72% | -1.2R |
| | 15m + 3m + 30m, 0.25% each | +45.8R (+22.9%) | 4.0R (2.0%) | 69% | -2.0R |
| | 15m + 3m + 30m, 0.167% each | +30.5R (+15.3%) | 2.7R (1.3%) | 69% | -1.4R |

Correlation of the monthly results with the 30m file: 15m +0.01, 3m +0.28, 4h +0.32 on
2021-2023; +0.16, +0.16 and -0.31 in the last three years.

## 15m

The rule chose the same setting as with market orders. With limit entries: +22.6R in 282
trades in the last three years (+21.1R in 284 with market orders), +16.5R in 225 trades on
2021-2023 (+19.7R in 232), 81% of it in 2021, and +1.9R in 13 trades in the 50 new days
(+2.5R in 14). The file passes as USABLE again, but the limit entry does not improve it: keep
the market-order file of `REPORT.md`. Its search found more candidates (406 against 221) and
more settings positive in both halves (9.8% against 7.1%).

## 1h and 4h

The rule chose the same setting as with market orders on both charts (records:
`results/final_60m.json`, `final_240m.json`).

| Chart | Verdict | 2021-2023, limit / market entry | Stressed | Resamples positive | Last three years, limit / market | 50 new days (limit) |
|---|---|---|---|---|---|---|
| 1h | NOT RECOMMENDED | +8.4R / +7.5R (96 / 98 trades) | +6.8R | 88% | +23.4R / +22.0R | 0 trades |
| 4h | USABLE | +21.3R / +21.4R (68 / 69 trades) | +20.0R | 98% | +37.5R / +35.2R | +5.2R in 11 trades |

On both charts the candidates as a group made money on 2021-2023 (1h +10.7R, 4h +12.1R on
average) but did not beat random groups with the same trade directions. Both keep trades up to
6 (1h) and 8 (4h) days.

## 5m and 10m

1. **No file for 5m or 10m.** Both charts are NOT RECOMMENDED again. The rule chose the same
   setting as with market orders on both charts, and it still does not hold up on 2021-2023.
   On 5m it lost there (-3.3R; -1.0R with market orders). On 10m it made +9.1R (+8.7R with
   market orders), but positive in only 83% of resamples of its weeks where 90% is needed: a
   few good weeks carry it.
2. **The search itself improves.** More settings make money in both halves of the last three
   years (5m: 5.4% against 3.2%; 10m: 8.8% against 6.3%) and there are about twice as many
   candidates (152 against 79 on 5m, 216 against 115 on 10m). Every hold-out test fails.
3. **The group holds up, the single pick does not.** The 25 steadiest candidates made money
   on 2021-2023 as a group on both charts (5m +19.3R on average, 10m +16.4R; 76% of them
   positive). But only a group that large holds up: the 5 steadiest lost there on 10m
   (-3.7R), and on 5m they lost in the 50 new days. Running 25 copies of the script is not
   practical on TradingView.

### The baskets

The k steadiest candidates of each search (in the order of their steadiness in the search
window, the order the selection uses), each traded with 1/k of the risk; the result is their
average. Base costs; "stressed" = double commission and 3 ticks. Resamples: weeks drawn again
at random, as in `REPORT.md`.

<<include results/baskets.md>>

## The 50 new days

2026-11-01 to 2026-12-20 with limit entries, base costs (`results/fresh_check.txt`). The
candidates are the same 25 per chart as above; "as a group" is their average. The random
settings are 400 per chart that trade with the filter.

| Chart | Verdict | Pick | Candidates as a group | Share of candidates positive | Random with-the-filter settings: median, share positive |
|---|---|---|---|---|---|
| 5m | NOT RECOMMENDED | +0.0R in 0 trades | +1.3R | 64% | -0.4R, 45% |
| 10m | NOT RECOMMENDED | +2.4R in 6 trades | +0.0R | 52% | -0.4R, 39% |
| 15m | USABLE | +1.9R in 13 trades | +0.4R | 68% | +0.2R, 52% |
| 30m | USABLE | +1.0R in 8 trades | +1.4R | 64% | +0.0R, 49% |

## TradingView check

For the two files here; everything in `REPORT.md`, section 9 ("How to load and check a file
on TradingView") applies, with these differences.

1. **Load** `presets/AMVI_FGF_BTCUSDT_30m.pine` on BINANCE:BTCUSDT.P, 30m, time zone UTC. It
   is your script with one more input group, "Entry order", already set to "Limit at the
   signal close", offset 0, valid 1 candle. Nothing here can compile Pine: two independent
   reviews read the new code against the Python model, and one fix came from them (stop and
   target are measured from the limit price, see point 3). If the Pine Editor shows an error,
   send it to me.
2. **Compare entries with `results/trades_BTCUSDT_30m.csv`**: the same candles and sides, up
   to 2026-10-31. A limit entry fills inside its candle: the list gives the second of the
   fill, TradingView's List of Trades the candle.
3. **Entry prices** can differ by a few ticks: the list has the limit price, but where a
   candle opens beyond it TradingView fills at the open, a little better. Stop and target do
   not move with it: the file measures them from the limit price, as the list does.
4. **Exits** differ more than on the market-order files: stop and target (1.5 and 2 ATR) often
   lie inside one candle, and the tester then assumes the path open, nearer extreme, other
   extreme, where the list walks the seconds. In my simulation of the tester 36 of the 172
   list trades of the last three years exit differently (50 of 171 on 2021-2023), and the
   record walked that way is +58.8R instead of +47.1R. Compare entries first.
5. **Missing or extra trades**: a limit entry that price does not trade through by a tick in
   its candle is cancelled, in the list and in the tester alike. A tick of difference between
   TradingView's candles and the archive can turn a fill into a miss or the other way round,
   so one missing or extra trade proves nothing; a trade on the other side does.
6. **Where to start comparing.** The file reads 15m candles, of which the tester keeps about
   100,000 on plans up to Premium: on 2026-12-22 from about 2024-02-14, a day later every day.
   With Deep Backtesting (the tester's period from 2023-05-01, "Limit Backtest Date Range"
   2023-11-01 to 2026-10-31) compare from one week after that start; in my simulation every
   one of the 151 list trades from that start on matches. On an ordinary chart compare from
   one week after the chart's first candle: in the simulation every difference came within 5
   days of it, on every plan size, whether or not TradingView loads the filter's history from
   before the chart starts. On 2026-12-22 the list has, from the chart's first candle on, 10
   trades on 5,000 candles (Basic), 20 on 10,000 (Essential, Plus), 47 on 20,000 (Premium),
   67 on 25,000 (Expert) and 112 on 40,000 (Ultimate). Log: `results/checks/tester_view.txt`.
7. **Commission**: the file charges 0.06% on every fill, because TradingView has one
   commission per script. Bitget charges 0.02% on a limit order that waited in the book, so
   the tester shows less than such fills would earn. The header's TESTER line gives what the
   tester should show.
8. **A reversal** (a signal against an open trade) closes the trade at the next open and
   places the new limit entry; the new trade should have the quantity "S3 quantity" shows in
   the Data Window on the signal candle. The 30m list has no reversal, so this is unchecked.

The 15m file here: the same, with `results/trades_BTCUSDT_15m.csv`, compared as the 15m
file in `REPORT.md`, section 9 (its list has 9 reversals); but use the market-order 15m file.

## Generated tables

<<Verdicts at a glance>>

### Results by timeframe

<<Results by timeframe>>

### What the search itself says

<<What the search itself says>>

### Is there more here than luck?

<<Is there more here than luck?>>

### Settings per timeframe

<<Settings per timeframe>>

## Files

| Path | What it is |
|---|---|
| `presets/AMVI_FGF_BTCUSDT_30m.pine`, `presets/AMVI_FGF_BTCUSDT_15m.pine` | the two files, with limit-order entries; the verdict is in the title and at the top of each |
| `results/` | the search, hold-out, neighbour, group-test, luck and final records of the four charts (same layout as `../results/`) |
| `results/trades_BTCUSDT_<chart>.csv` | every trade of the four picks with limit entries, to compare with TradingView's List of Trades |
| `results/baskets.py`, `baskets.json`, `baskets.md`, `baskets.txt` | the baskets of 5m and 10m, and the script that made them |
| `results/fresh_check.txt` | the 50 new days |
| `results/checks/` | the output check, the tester simulation (`tester_view.txt`), the 30m tie and random settings (`tie_30m.txt`), the time stop (`timestop_30m.txt`), the order type and the fee (`exec_30m_pick.txt`) and the combination with the 15m and 3m files (`combine_30m.txt`); each with the script that made it (`.py`) |
| `AMVI_FGF_limit_template.pine` | your script with the limit-order entry added (group "Entry order") and `backtest_fill_limits_assumption=1`; the two files are built from it |
| `../tools/amvi_exec.py` | the order simulation with limit entries; the pipeline uses it with `AMVI_EXEC=limit` |

Rebuild: `AMVI_EXEC=limit` in front of `sweep.py`, `holdout.py`, `plateau.py`,
`untouched_check.py`, `luck.py`, `report.py`, `tester_view.py` and `fresh_check.py`, with
`../limit/results` as the results folder (and `AMVI_RECORD_DATE=2026-12-22` for `report.py`
and `tester_view.py`).
