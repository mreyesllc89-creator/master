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
6. **The searches find more, but mostly through the cheaper fee.** On all four charts more
   settings make money in both halves of the last three years, and there are about twice as
   many candidates. But the luck-only worlds, where no setting has an edge, rise with the
   cheaper fee too: on every chart the real share still lies inside the range luck produces
   (generated tables, "Is there more here than luck?"). What stands out from luck, as with
   market orders, is the trade direction: with the filter does better than inverted. And every
   hold-out test fails: a setting that does best in one part of the period still does not
   carry over to another.
7. **1h and 4h: the same settings as with market orders, nothing new.** 1h stays NOT
   RECOMMENDED (+8.4R on 2021-2023, positive in only 88% of resamples; +7.5R with market
   orders). 4h stays USABLE with almost the same result (+21.3R on 2021-2023 against +21.4R),
   and its trades still last up to 8 days, beyond your lab's limit. Keep the market-order 4h
   file out of the lab, as `IMPROVEMENT.md` says; the limit one here is only the record.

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

| Chart | Entry | Basket | Last three years (chosen there) | 2021-2023: result, stressed, drawdown, resamples, members positive | 50 new days |
|---|---|---|---|---|---|
| 5m | market | 5 steadiest | +79.8R | +34.0R, +18.6R, 12.2R, 94%, 100% | -2.0R |
| 5m | market | 10 steadiest | +89.3R | +23.8R, +8.0R, 8.7R, 93%, 80% | +9.4R |
| 5m | market | 25 steadiest | +63.6R | +27.0R, +14.7R, 5.7R, 98%, 76% | +6.5R |
| 5m | limit | 5 steadiest | +74.4R | +25.3R, +12.9R, 9.9R, 89%, 100% | -2.9R |
| 5m | limit | 10 steadiest | +49.6R | +19.5R, +10.7R, 6.3R, 95%, 80% | -0.9R |
| 5m | limit | 25 steadiest | +56.8R | +19.3R, +11.5R, 3.6R, 98%, 76% | +1.3R |
| 10m | market | 5 steadiest | +44.0R | -4.0R, -8.9R, 8.3R, 31%, 40% | +4.6R |
| 10m | market | 10 steadiest | +54.8R | +8.9R, +1.8R, 3.8R, 81%, 70% | +3.8R |
| 10m | market | 25 steadiest | +58.1R | +25.3R, +17.7R, 5.9R, 99%, 80% | +3.8R |
| 10m | limit | 5 steadiest | +26.9R | -3.7R, -6.9R, 5.3R, 19%, 40% | +1.3R |
| 10m | limit | 10 steadiest | +41.1R | +10.0R, +7.1R, 3.4R, 90%, 70% | +1.5R |
| 10m | limit | 25 steadiest | +47.8R | +16.4R, +11.8R, 3.0R, 99%, 76% | +0.0R |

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

| Chart | Verdict | What it means for you | On 2021-2023, which it was not chosen on | Last three years, where it was chosen | File |
|---|---|---|---|---|---|
| [5m](#5m-not-recommended) | NOT RECOMMENDED | nothing to load | -3.3R in 67 trades | +19.3R in 67 trades | none |
| [10m](#10m-not-recommended) | NOT RECOMMENDED | nothing to load | +9.1R in 63 trades, positive in 83% of resamples; all of it in 2023 (the other years together lost) | +18.4R in 83 trades | none |
| [15m](#15m-usable) | USABLE | test with alerts first; small size at most | +16.5R in 225 trades; 81% of it in 2021 | +22.6R in 282 trades | `AMVI_FGF_BTCUSDT_15m.pine` |
| [30m](#30m-usable) | USABLE | test with alerts first; small size at most | +37.6R in 171 trades | +47.1R in 172 trades | `AMVI_FGF_BTCUSDT_30m.pine` |
| [1h](#1h-not-recommended) | NOT RECOMMENDED | nothing to load | +8.4R in 96 trades, positive in 88% of resamples | +23.4R in 99 trades | none |
| [4h](#4h-usable) | USABLE | test with alerts first; small size at most | +21.3R in 68 trades; 87% of it in 2023 | +37.5R in 100 trades | `AMVI_FGF_BTCUSDT_4h.pine` |

### Results by timeframe

Net of 0.05% commission on market and stop fills, 0.02% on limit fills (the entry and a target), 1 tick slippage and funding. R = amount risked per trade; PF = profit factor (gross profit / gross loss);
DD = largest drawdown. The untouched period comes first because the pick was not chosen on it; the search-window figure is the best
of thousands of settings and is flattered by that choice.

| Chart | Verdict | Untouched 2021-01 to 2023-10 (not chosen on it) | Stressed costs | Positive in resamples of its weeks | Search window 2023-11 to 2026-10 (chosen here) | Halves | File |
|---|---|---|---|---|---|---|---|
| 5m | NOT RECOMMENDED | -3.3R, 67 trades, PF 0.92, DD 7.5R | -5.3R | 36% | +19.3R, 67 trades, PF 1.64, DD 5.0R | +9.0 / +10.3R | none |
| 10m | NOT RECOMMENDED | +9.1R, 63 trades, PF 1.34, DD 6.8R | +7.4R | 83% | +18.4R, 83 trades, PF 1.61, DD 4.1R | +8.1 / +10.2R | none |
| 15m | USABLE | +16.5R, 225 trades, PF 1.34, DD 8.3R | +13.6R | 97% | +22.6R, 282 trades, PF 1.38, DD 3.6R | +11.4 / +11.2R | `presets/AMVI_FGF_BTCUSDT_15m.pine` |
| 30m | USABLE | +37.6R, 171 trades, PF 1.45, DD 9.8R | +29.3R | 99% | +47.1R, 172 trades, PF 1.59, DD 5.4R | +29.6 / +17.5R | `presets/AMVI_FGF_BTCUSDT_30m.pine` |
| 1h | NOT RECOMMENDED | +8.4R, 96 trades, PF 1.33, DD 5.8R | +6.8R | 88% | +23.4R, 99 trades, PF 2.42, DD 3.1R | +12.1 / +11.3R | none |
| 4h | USABLE | +21.3R, 68 trades, PF 1.71, DD 8.1R | +20.0R | 98% | +37.5R, 100 trades, PF 1.91, DD 5.5R | +23.5 / +14.0R | `presets/AMVI_FGF_BTCUSDT_4h.pine` |

### What the search itself says

Best 40 = the 40 steadiest settings of one part of the search window, scored on another part. A test passes when their mean is
positive, above 95% of random groups of 40, and stays positive in 95% of resamples of the months. The last column is the same test
for the 25 steadiest candidates (12 on 1m), chosen on the whole search window and scored on the untouched period.
The three "Positive" columns are shares of the settings with at least 30 trades in each half and a trade in at least 60% of its
months: 46,705 of the 88,000 tried. "Beaten" in the last column: the candidates' mean is above 95% of random groups with
their own trade directions (results/untouched_check.txt prints this comparison with the 95% resample condition included, so its
line for 30m reads "fail").

| Chart | Settings tried | Positive before costs | Positive after costs | Positive in both halves | First half -> second (best 40) | Second -> first | Walk-forward (two years -> the third) | Search window -> untouched period (25 steadiest candidates) |
|---|---|---|---|---|---|---|---|---|
| 5m | 12,000 | 43% | 11% | 5.4% | -6.5R, 40% positive, 4% of resamples (fail) | +5.6R, 57% positive, 92% of resamples (fail) | -0.4R, 50% positive, 47% of resamples (fail) | +19.3R, 76% positive, 99.2% of resamples (pass); random settings of the same directions -55.3R (beaten) |
| 10m | 12,000 | 46% | 19% | 8.8% | -2.5R, 42% positive, 12% of resamples (fail) | +0.7R, 52% positive, 66% of resamples (fail) | +0.5R, 55% positive, 57% of resamples (fail) | +16.4R, 76% positive, 99.8% of resamples (pass); random settings of the same directions -12.0R (beaten) |
| 15m | 16,000 | 45% | 20% | 9.8% | -2.8R, 40% positive, 27% of resamples (fail) | -2.9R, 45% positive, 11% of resamples (fail) | +0.0R, 48% positive, 50% of resamples (fail) | +10.1R, 76% positive, 99.5% of resamples (pass); random settings of the same directions -4.1R (beaten) |
| 30m | 16,000 | 46% | 25% | 12.1% | -1.7R, 42% positive, 38% of resamples (fail) | +2.3R, 62% positive, 88% of resamples (fail) | -4.2R, 45% positive, 24% of resamples (fail) | +12.9R, 92% positive, 99.4% of resamples (pass); random settings of the same directions -1.2R (not beaten) |
| 1h | 16,000 | 48% | 29% | 13.1% | -0.2R, 48% positive, 49% of resamples (fail) | +1.6R, 62% positive, 90% of resamples (fail) | -2.3R, 40% positive, 30% of resamples (fail) | +10.7R, 88% positive, 99.9% of resamples (pass); random settings of the same directions +8.1R (not beaten) |
| 4h | 16,000 | 49% | 37% | 18.3% | +0.5R, 48% positive, 55% of resamples (fail) | -0.0R, 50% positive, 49% of resamples (fail) | -1.0R, 42% positive, 43% of resamples (fail) | +12.1R, 72% positive, 96.9% of resamples (pass); random settings of the same directions +13.0R (not beaten) |

### Is there more here than luck?

To see what luck alone produces, the search results were scrambled 1,000 times per chart: months were drawn at random and, in
each month, the before-cost results of all settings were flipped together by one coin toss. No setting has an edge after that,
but fees, trade counts and the similarity between settings stay as they are. These are the luck-only worlds. A real count inside
the luck-only range is no evidence of an edge.

| Chart | Positive in both halves: real | Luck alone (5% to 95% of worlds) | Worlds with at least as many | Candidates: real | Luck alone | Worlds with at least as many | With the filter minus inverted: real | Luck alone | Worlds with a gap this large |
|---|---|---|---|---|---|---|---|---|---|
| 5m | 5.4% | 3.4% (1.9 to 5.5%) | 6% | 152 | 78 (37 to 156) | 6% | +7.9 points | -3.8 to +4.7 | 1% |
| 10m | 8.8% | 7.2% (4.3 to 11.2%) | 23% | 216 | 148 (74 to 273) | 15% | +11.3 points | -9.0 to +9.9 | 5% |
| 15m | 9.8% | 7.3% (4.5 to 11.1%) | 13% | 406 | 250 (133 to 445) | 9% | +14.9 points | -9.4 to +9.6 | 2% |
| 30m | 12.1% | 8.8% (5.6 to 13.1%) | 10% | 537 | 346 (192 to 587) | 10% | +17.7 points | -11.9 to +12.1 | 1% |
| 1h | 13.1% | 10.8% (6.7 to 16.3%) | 23% | 688 | 501 (270 to 874) | 18% | +18.2 points | -15.6 to +16.9 | 7% |
| 4h | 18.3% | 15.4% (9.8 to 23.7%) | 25% | 1102 | 874 (494 to 1524) | 24% | +27.9 points | -28.1 to +30.6 | 12% |

What a pick is worth when nothing is there: the steadiest candidate of each luck-only world, on the months it was chosen on and
on further months it was not chosen on, and how often luck alone meets the conditions of each verdict (the neighbour test of
section 3 taken as passed, months standing in for weeks).

| Chart | Luck's pick where it was chosen (median, 95th percentile) | Luck's pick on months it was not chosen on | Positive there | Positive there at base and stressed costs with 50+ trades | Luck passes at least one of the four tests | Luck earns PAPER-TRADE or better | USABLE or better | RECOMMENDED |
|---|---|---|---|---|---|---|---|---|
| 5m | +31.0R, +140.5R | -4.9R | 32% | 19% | 4.2% | 5.5% | 0.3% | 0.0% |
| 10m | +28.3R, +117.1R | -3.6R | 36% | 25% | 5.1% | 7.0% | 0.3% | 0.0% |
| 15m | +27.9R, +95.7R | -3.3R | 35% | 24% | 5.4% | 5.5% | 0.3% | 0.0% |
| 30m | +28.1R, +90.9R | -3.3R | 37% | 26% | 4.6% | 6.0% | 0.4% | 0.0% |
| 1h | +27.3R, +86.5R | -2.9R | 38% | 26% | 6.9% | 5.9% | 0.3% | 0.0% |
| 4h | +25.9R, +87.0R | -2.1R | 40% | 32% | 9.5% | 7.1% | 0.8% | 0.0% |

### Settings per timeframe

### 5m: NOT RECOMMENDED

NOT RECOMMENDED because it does not hold up on 2021-2023 (it lost there), although the 25 steadiest candidates passed the test there as a group. No file was written. The inputs below are listed only so that the result can be reproduced; they are not a setup to trade.

- On data it was not chosen on (untouched 2021-01 to 2023-10): 67 trades (43L/24S), -3.3R, PF 0.92, 43% winners, max DD 7.5R, longest losing streak 5, 19 of 34 months positive; stressed costs -5.3R; positive in 36% of resamples of its weeks.
- Where it was chosen (search window): 67 trades (37L/30S), +19.3R, PF 1.64, 57% winners, max DD 5.0R, longest losing streak 3, 20 of 36 months positive; halves +9.0 / +10.3R. The best month (2024-02) made +5.2R of it. In luck-only worlds, where no setting has an edge, a pick chosen the same way still shows about +31R here (95th percentile +141R) and -5R on months it was not chosen on.
- Holding time: 22 hours on average and 8.5 days at most in the search window (23 hours and 7.9 days on the untouched period): longer than your lab's holding limit (hours to one day).
- With 0.5% of equity at risk per trade and the position capped at 5x equity (the calibrated files' sizing), the search-window result is about +9.7% in three years with a worst drawdown of about 2.5% (no compounding), and the untouched period about -1.6% with a worst drawdown of 3.7%. The stop is 1.80% of price on average, so 0.5% risk asks for about 0.3x leverage.
- Costs (search window): Bitget 0.06% taker, 0.02% maker +19.1R; no costs +21.7R; stressed +17.0R; break-even commission 0.459% per side (the taker level, with the maker fee scaled alike). Fees took 2.4R and funding -0.0R.
- Price path (search window): second by second +19.3R; on 1-minute bars +19.3R; on the chart's candles +19.3R.
- On TradingView (chart candles, 0.06% commission, no funding) the Strategy Tester should show about 67 trades, 57% profitable, profit factor about 1.5, net profit about +8% for 2023-11-01 to 2026-10-31.
- The selection method on this timeframe, search window -> untouched period: the 25 steadiest candidates made +19.3R on average (76% of them made money; positive in 99.2% of resamples of the months): pass. Random groups with the candidates' trade directions (3 of 25 inverted) made -55.3R on average; the candidates beat 95% of such groups, so the choice adds something beyond the direction.
- Not fragile: 100% of 28 neighbouring settings positive in both halves.
- Concentration (search window): 10 biggest trades +13.2R, all others +6.1R; positive in 98.0% of resamples of its weeks.
- Same inputs, other trade direction: -24.0R.

| Input | Shipped | This pick |
|---|---|---|
| Slow ATR Period (`slowATRPeriod`) | 100 | 200 |
| Candle Range Period (`candleRangePeriod`) | 20 | 30 |
| Normalization Period (`normalizationPeriod`) | 200 | 400 |
| AATR Weight (`aatrWeight`) | 0.35 | 0.2 |
| VR Weight (`vrWeight`) | 0.25 | 0.5 |
| NSD Weight (`nsdWeight`) | 0.25 | 0.15 |
| Trade direction (`amviTradeDir`) | "Inverted" | "Follow the filter" |
| Candles to wait after an entry (0 = off) (`amviWait`) | 0 | 10 |
| Exit ATR Length (`exitAtrLen`) | 14 | 21 |
| Stop Loss (x ATR, 0 = off) (`slMult`) | 1.0 | 6.0 |
| Take Profit (x ATR, 0 = off) (`tpMult`) | 0.0 | 8.0 |
| Filter timeframe (`fgfTf`) | "60" | "240" |
| Level (`fgfLvMode`) | "Signal close" | "Entry price" |
| Check price on (`fgfCheckIn`) | "Tick" | "Level at candle open" |
| No-trade band, ATR mult (`fgfBandAtr`) | 0.5 | 1.5 |
| Allow trading against the signal (`fgfAgainst`) | true | false |
| Entry distance, ATR mult (ATR unit) (`fgfEntryDistAtr`) | 0.25 | 0.1 |
| Require burst gate (`fgfUseBurst`) | false | true |
| Allow any combo (`fgfAnyCombo`) | true | false |
| Parent obedience timeframe (`fgfParentTf`) | "60" | "240" |
| Entry order (`amviEntryOrder`) | "Market (next open)" | "Limit at the signal close" |
| 5m (`en5`) | false | true |
| 15m (`en15`) | true | false |
| 1h (`en60`) | true | false |
| 4h (`en240`) | true | false |

| Year | Trades | Net R | Winners | Max DD |
|---|---|---|---|---|
| 2021 (untouched) | 19 | +1.2 | 47% | 5.5 |
| 2022 (untouched) | 23 | -2.9 | 39% | 6.7 |
| 2023 (Jan-Oct, untouched) | 25 | -1.5 | 44% | 5.8 |
| 2023 (Nov-Dec) | 3 | -0.8 | 33% | 2.1 |
| 2024 | 22 | +10.0 | 64% | 3.1 |
| 2025 | 23 | +1.8 | 48% | 5.0 |
| 2026 (Jan-Oct) | 19 | +8.3 | 63% | 2.1 |

| Exit (search window) | Trades | Net R | Average |
|---|---|---|---|
| stop loss | 29 | -30.2 | -1.04 |
| take profit | 38 | +49.6 | +1.30 |

### 10m: NOT RECOMMENDED

NOT RECOMMENDED because it does not hold up on 2021-2023 (its gain there stays positive in only 83% of resamples of its weeks, so a few good weeks carry it), although the 25 steadiest candidates passed the test there as a group. No file was written. The inputs below are listed only so that the result can be reproduced; they are not a setup to trade.

- On data it was not chosen on (untouched 2021-01 to 2023-10): 63 trades (36L/27S), +9.1R, PF 1.34, 59% winners, max DD 6.8R, longest losing streak 6, 13 of 34 months positive; stressed costs +7.4R; positive in 83% of resamples of its weeks. All of that result came in 2023; the other years together lost.
- Where it was chosen (search window): 83 trades (44L/39S), +18.4R, PF 1.61, 64% winners, max DD 4.1R, longest losing streak 3, 19 of 36 months positive; halves +8.1 / +10.2R. The best month (2025-11) made +3.9R of it. In luck-only worlds, where no setting has an edge, a pick chosen the same way still shows about +28R here (95th percentile +117R) and -4R on months it was not chosen on.
- Holding time: 17 hours on average and 6.8 days at most in the search window (23 hours and 6.8 days on the untouched period): longer than your lab's holding limit (hours to one day).
- With 0.5% of equity at risk per trade and the position capped at 5x equity (the calibrated files' sizing), the search-window result is about +9.2% in three years with a worst drawdown of about 2.1% (no compounding), and the untouched period about +4.6% with a worst drawdown of 3.4%. The stop is 2.14% of price on average, so 0.5% risk asks for about 0.2x leverage.
- Costs (search window): Bitget 0.06% taker, 0.02% maker +18.0R; no costs +21.3R; stressed +15.5R; break-even commission 0.368% per side (the taker level, with the maker fee scaled alike). Fees took 2.9R and funding +0.1R.
- Price path (search window): second by second +18.4R; on 1-minute bars +18.4R; on the chart's candles +20.6R.
- On TradingView (chart candles, 0.06% commission, no funding) the Strategy Tester should show about 83 trades, 64% profitable, profit factor about 1.6, net profit about +9% for 2023-11-01 to 2026-10-31.
- The selection method on this timeframe, search window -> untouched period: the 25 steadiest candidates made +16.4R on average (76% of them made money; positive in 99.8% of resamples of the months): pass. Random groups with the candidates' trade directions (4 of 25 inverted) made -12.0R on average; the candidates beat 95% of such groups, so the choice adds something beyond the direction.
- Not fragile: 94% of 31 neighbouring settings positive in both halves; sensitive to: Candle Range Period; Time Stop.
- Concentration (search window): 10 biggest trades +14.7R, all others +3.7R; positive in 98.3% of resamples of its weeks.
- Same inputs, other trade direction: -26.2R.
- Trailing stop restarted at every candle close (if TradingView does that): search window +17.9R, untouched +9.2R.

| Input | Shipped | This pick |
|---|---|---|
| Fast ATR Period (`fastATRPeriod`) | 7 | 10 |
| StdDev Period (`stdDevPeriod`) | 20 | 30 |
| Normalization Period (`normalizationPeriod`) | 200 | 400 |
| AATR Weight (`aatrWeight`) | 0.35 | 0.2 |
| VR Weight (`vrWeight`) | 0.25 | 0.15 |
| NSD Weight (`nsdWeight`) | 0.25 | 0.5 |
| High Vol Threshold (`highVolThreshold`) | 60.0 | 80.0 |
| Trade direction (`amviTradeDir`) | "Inverted" | "Follow the filter" |
| Candles to wait after an entry (0 = off) (`amviWait`) | 0 | 1 |
| Stop Loss (x ATR, 0 = off) (`slMult`) | 1.0 | 4.0 |
| Take Profit (x ATR, 0 = off) (`tpMult`) | 0.0 | 6.0 |
| Use ATR Trailing Stop (`useTrail`) | false | true |
| Trail Activation (x ATR) (`trailActMul`) | 1.5 | 4.0 |
| Trail Offset (x ATR) (`trailOffMul`) | 1.0 | 1.5 |
| Filter timeframe (`fgfTf`) | "60" | "240" |
| Allow trading against the signal (`fgfAgainst`) | true | false |
| Prior drift bars (`fgfDriftBars`) | 60 | 120 |
| Use prior drift filter (`fgfUseDrift`) | false | true |
| Parent obedience timeframe (`fgfParentTf`) | "60" | "240" |
| Entry order (`amviEntryOrder`) | "Market (next open)" | "Limit at the signal close" |
| 15m (`en15`) | true | false |
| 30m (`en30`) | false | true |
| 4h (`en240`) | true | false |

| Year | Trades | Net R | Winners | Max DD |
|---|---|---|---|---|
| 2021 (untouched) | 16 | -2.4 | 44% | 6.8 |
| 2022 (untouched) | 19 | -1.4 | 53% | 4.8 |
| 2023 (Jan-Oct, untouched) | 28 | +12.9 | 71% | 2.1 |
| 2023 (Nov-Dec) | 8 | -0.1 | 50% | 2.1 |
| 2024 | 23 | +6.0 | 65% | 3.0 |
| 2025 | 27 | +9.4 | 70% | 3.2 |
| 2026 (Jan-Oct) | 25 | +3.1 | 60% | 4.1 |

| Exit (search window) | Trades | Net R | Average |
|---|---|---|---|
| stop loss | 29 | -30.0 | -1.04 |
| take profit | 10 | +14.7 | +1.47 |
| trailing stop | 43 | +34.0 | +0.79 |
| open at the end | 1 | -0.3 | -0.28 |

### 15m: USABLE

USABLE because it made money on 2021-2023, which it was not chosen on, at base and stressed costs and in 97% of resamples of its weeks; the 25 steadiest candidates did too as a group; the three hold-out tests inside the last three years fail. File: `presets/AMVI_FGF_BTCUSDT_15m.pine` (test with alerts first; small size at most).

- On data it was not chosen on (untouched 2021-01 to 2023-10): 225 trades (109L/116S), +16.5R, PF 1.34, 56% winners, max DD 8.3R, longest losing streak 9, 21 of 34 months positive; stressed costs +13.6R; positive in 97% of resamples of its weeks. 81% of that result came in 2021.
- Where it was chosen (search window): 282 trades (133L/149S), +22.6R, PF 1.38, 53% winners, max DD 3.6R, longest losing streak 5, 24 of 36 months positive; halves +11.4 / +11.2R. The best month (2026-06) made +3.9R of it. In luck-only worlds, where no setting has an edge, a pick chosen the same way still shows about +28R here (95th percentile +96R) and -3R on months it was not chosen on.
- Holding time: 19 hours on average and 24 hours at most in the search window (18 hours and 24 hours on the untouched period): inside your lab's holding limit (hours to one day).
- With 0.5% of equity at risk per trade and the position capped at 5x equity (the calibrated files' sizing), the search-window result is about +11.3% in three years with a worst drawdown of about 1.8% (no compounding), and the untouched period about +8.2% with a worst drawdown of 4.1%. The stop is 4.27% of price on average, so 0.5% risk asks for about 0.1x leverage.
- Costs (search window): Bitget 0.06% taker, 0.02% maker +22.1R; no costs +27.1R; stressed +18.1R; break-even commission 0.304% per side (the taker level, with the maker fee scaled alike). Fees took 4.5R and funding +0.1R.
- Price path (search window): second by second +22.6R; on 1-minute bars +22.6R; on the chart's candles +22.0R.
- On TradingView (chart candles, 0.06% commission, no funding) the Strategy Tester should show about 282 trades, 53% profitable, profit factor about 1.3, net profit about +9% for 2023-11-01 to 2026-10-31.
- The selection method on this timeframe, search window -> untouched period: the 25 steadiest candidates made +10.1R on average (76% of them made money; positive in 99.5% of resamples of the months): pass. Random groups with the candidates' trade directions (2 of 25 inverted) made -4.1R on average; the candidates beat 95% of such groups, so the choice adds something beyond the direction.
- Not fragile: 100% of 23 neighbouring settings positive in both halves.
- Concentration (search window): 10 biggest trades +7.5R, all others +15.1R; positive in 99.1% of resamples of its weeks.
- Same inputs, other trade direction: -30.0R.

| Input | Shipped | This file |
|---|---|---|
| Slow ATR Period (`slowATRPeriod`) | 100 | 50 |
| Candle Range Period (`candleRangePeriod`) | 20 | 10 |
| Normalization Period (`normalizationPeriod`) | 200 | 400 |
| AATR Weight (`aatrWeight`) | 0.35 | 0.55 |
| VR Weight (`vrWeight`) | 0.25 | 0.15 |
| NSD Weight (`nsdWeight`) | 0.25 | 0.15 |
| High Vol Threshold (`highVolThreshold`) | 60.0 | 70.0 |
| Trade direction (`amviTradeDir`) | "Inverted" | "Follow the filter" |
| Stop Loss (x ATR, 0 = off) (`slMult`) | 1.0 | 8.0 |
| Take Profit (x ATR, 0 = off) (`tpMult`) | 0.0 | 6.0 |
| Time Stop (bars, 0 = off) (`maxBars`) | 0 | 96 |
| Filter timeframe (`fgfTf`) | "60" | "D" |
| Parent obedience timeframe (`fgfParentTf`) | "60" | "D" |
| Entry order (`amviEntryOrder`) | "Market (next open)" | "Limit at the signal close" |
| 1h (`en60`) | true | false |
| 4h (`en240`) | true | false |

| Year | Trades | Net R | Winners | Max DD |
|---|---|---|---|---|
| 2021 (untouched) | 74 | +13.3 | 64% | 1.9 |
| 2022 (untouched) | 74 | +1.3 | 54% | 3.7 |
| 2023 (Jan-Oct, untouched) | 77 | +1.9 | 49% | 8.3 |
| 2023 (Nov-Dec) | 15 | -0.1 | 47% | 1.5 |
| 2024 | 104 | +11.0 | 55% | 3.5 |
| 2025 | 97 | +4.1 | 51% | 3.3 |
| 2026 (Jan-Oct) | 66 | +7.6 | 56% | 2.7 |

| Exit (search window) | Trades | Net R | Average |
|---|---|---|---|
| stop loss | 25 | -25.5 | -1.02 |
| take profit | 91 | +67.2 | +0.74 |
| reversal | 6 | -3.4 | -0.56 |
| time stop | 160 | -15.8 | -0.10 |

### 30m: USABLE

USABLE because it made money on 2021-2023, which it was not chosen on, at base and stressed costs and in 99% of resamples of its weeks; the 25 steadiest candidates did too as a group; the three hold-out tests inside the last three years fail. File: `presets/AMVI_FGF_BTCUSDT_30m.pine` (test with alerts first; small size at most).

- On data it was not chosen on (untouched 2021-01 to 2023-10): 171 trades (79L/92S), +37.6R, PF 1.45, 54% winners, max DD 9.8R, longest losing streak 6, 23 of 34 months positive; stressed costs +29.3R; positive in 99% of resamples of its weeks.
- Where it was chosen (search window): 172 trades (75L/97S), +47.1R, PF 1.59, 57% winners, max DD 5.4R, longest losing streak 5, 27 of 36 months positive; halves +29.6 / +17.5R. The best month (2024-01) made +7.8R of it. In luck-only worlds, where no setting has an edge, a pick chosen the same way still shows about +28R here (95th percentile +91R) and -3R on months it was not chosen on.
- Holding time: 4 hours on average and 44 hours at most in the search window (4 hours and 40 hours on the untouched period): longer than your lab's holding limit (hours to one day).
- With 0.5% of equity at risk per trade and the position capped at 5x equity (the calibrated files' sizing), the search-window result is about +23.6% in three years with a worst drawdown of about 2.7% (no compounding), and the untouched period about +18.8% with a worst drawdown of 4.9%. The stop is 1.05% of price on average, so 0.5% risk asks for about 0.5x leverage.
- Costs (search window): Bitget 0.06% taker, 0.02% maker +46.3R; no costs +56.7R; stressed +37.2R; break-even commission 0.289% per side (the taker level, with the maker fee scaled alike). Fees took 9.9R and funding -0.3R.
- Price path (search window): second by second +47.1R; on 1-minute bars +47.1R; on the chart's candles +58.8R.
- On TradingView (chart candles, 0.06% commission, no funding) the Strategy Tester should show about 172 trades, 59% profitable, profit factor about 1.5, net profit about +23% for 2023-11-01 to 2026-10-31; on plans up to Premium TradingView can replay this file only from about 2024-02-14 (as of 2026-12-22; a day later every day): from then about 151 trades, 56% profitable, net profit about +15%.
- The selection method on this timeframe, search window -> untouched period: the 25 steadiest candidates made +12.9R on average (92% of them made money; positive in 99.4% of resamples of the months): pass. Random groups with the candidates' trade directions (1 of 25 inverted) made -1.2R on average; the candidates do not beat 95% of such groups, so the choice adds nothing measurable beyond the direction.
- Not fragile: 100% of 25 neighbouring settings positive in both halves.
- Concentration (search window): 10 biggest trades +13.2R, all others +33.9R; positive in 99.7% of resamples of its weeks.
- Same inputs, other trade direction: -65.8R.
- This setting reads 15m candles from a 30m chart. TradingView keeps about 100,000 candles of a lower timeframe per request on plans up to Premium (Ultimate is documented with 200,000; not checked), so on those plans its tester can replay it only back to about 2024-02-14 as of 2026-12-22, a day later for every later day (the day you check minus about 1,042 days); earlier trades of this record cannot be checked there.

| Input | Shipped | This file |
|---|---|---|
| Fast ATR Period (`fastATRPeriod`) | 7 | 10 |
| StdDev Period (`stdDevPeriod`) | 20 | 10 |
| Normalization Period (`normalizationPeriod`) | 200 | 400 |
| AATR Weight (`aatrWeight`) | 0.35 | 0.25 |
| ACR Weight (`acrWeight`) | 0.15 | 0.25 |
| High Vol Threshold (`highVolThreshold`) | 60.0 | 80.0 |
| Trade direction (`amviTradeDir`) | "Inverted" | "Follow the filter" |
| Stop Loss (x ATR, 0 = off) (`slMult`) | 1.0 | 1.5 |
| Take Profit (x ATR, 0 = off) (`tpMult`) | 0.0 | 2.0 |
| Filter timeframe (`fgfTf`) | "60" | "30" |
| No-trade band, ATR mult (`fgfBandAtr`) | 0.5 | 2.0 |
| Prior drift bars (`fgfDriftBars`) | 60 | 120 |
| Use prior drift filter (`fgfUseDrift`) | false | true |
| Entry order (`amviEntryOrder`) | "Market (next open)" | "Limit at the signal close" |
| 1h (`en60`) | true | false |
| 4h (`en240`) | true | false |

| Year | Trades | Net R | Winners | Max DD |
|---|---|---|---|---|
| 2021 (untouched) | 50 | +9.1 | 52% | 3.5 |
| 2022 (untouched) | 59 | +10.4 | 53% | 9.8 |
| 2023 (Jan-Oct, untouched) | 62 | +18.1 | 58% | 6.2 |
| 2023 (Nov-Dec) | 11 | +4.7 | 64% | 2.2 |
| 2024 | 65 | +18.4 | 57% | 5.4 |
| 2025 | 59 | +21.4 | 61% | 3.3 |
| 2026 (Jan-Oct) | 37 | +2.6 | 49% | 3.2 |

| Exit (search window) | Trades | Net R | Average |
|---|---|---|---|
| stop loss | 74 | -79.4 | -1.07 |
| take profit | 98 | +126.5 | +1.29 |

### 1h: NOT RECOMMENDED

NOT RECOMMENDED because it does not hold up on 2021-2023 (its gain there stays positive in only 88% of resamples of its weeks, so a few good weeks carry it), although the 25 steadiest candidates passed the test there as a group. No file was written. The inputs below are listed only so that the result can be reproduced; they are not a setup to trade.

- On data it was not chosen on (untouched 2021-01 to 2023-10): 96 trades (96L/0S), +8.4R, PF 1.33, 74% winners, max DD 5.8R, longest losing streak 3, 18 of 34 months positive; stressed costs +6.8R; positive in 88% of resamples of its weeks.
- Where it was chosen (search window): 99 trades (99L/0S), +23.4R, PF 2.42, 84% winners, max DD 3.1R, longest losing streak 3, 25 of 36 months positive; halves +12.1 / +11.3R. The best month (2026-08) made +2.4R of it. In luck-only worlds, where no setting has an edge, a pick chosen the same way still shows about +27R here (95th percentile +87R) and -3R on months it was not chosen on.
- Holding time: 13 hours on average and 5.8 days at most in the search window (8 hours and 3.2 days on the untouched period): longer than your lab's holding limit (hours to one day).
- With 0.5% of equity at risk per trade and the position capped at 5x equity (the calibrated files' sizing), the search-window result is about +11.7% in three years with a worst drawdown of about 1.6% (no compounding), and the untouched period about +4.2% with a worst drawdown of 2.9%. The stop is 2.64% of price on average, so 0.5% risk asks for about 0.2x leverage.
- Costs (search window): Bitget 0.06% taker, 0.02% maker +23.3R; no costs +25.5R; stressed +21.6R; break-even commission 0.694% per side (the taker level, with the maker fee scaled alike). Fees took 1.8R and funding +0.3R.
- Price path (search window): second by second +23.4R; on 1-minute bars +23.4R; on the chart's candles +28.6R.
- On TradingView (chart candles, 0.06% commission, no funding) the Strategy Tester should show about 99 trades, 84% profitable, profit factor about 2.5, net profit about +13% for 2023-11-01 to 2026-10-31.
- The selection method on this timeframe, search window -> untouched period: the 25 steadiest candidates made +10.7R on average (88% of them made money; positive in 99.9% of resamples of the months): pass. Random groups with the candidates' trade directions (1 of 25 inverted) made +8.1R on average; the candidates do not beat 95% of such groups, so the choice adds nothing measurable beyond the direction.
- Not fragile: 100% of 22 neighbouring settings positive in both halves.
- Concentration (search window): 10 biggest trades +4.9R, all others +18.5R; positive in 100.0% of resamples of its weeks.
- Same inputs, other trade direction: -21.5R.

| Input | Shipped | This pick |
|---|---|---|
| Fast ATR Period (`fastATRPeriod`) | 7 | 10 |
| Slow ATR Period (`slowATRPeriod`) | 100 | 200 |
| StdDev Period (`stdDevPeriod`) | 20 | 10 |
| Candle Range Period (`candleRangePeriod`) | 20 | 30 |
| Normalization Period (`normalizationPeriod`) | 200 | 100 |
| High Vol Threshold (`highVolThreshold`) | 60.0 | 70.0 |
| Trade direction (`amviTradeDir`) | "Inverted" | "Follow the filter" |
| Candles to wait after an entry (0 = off) (`amviWait`) | 0 | 5 |
| Exit ATR Length (`exitAtrLen`) | 14 | 30 |
| Stop Loss (x ATR, 0 = off) (`slMult`) | 1.0 | 4.0 |
| Take Profit (x ATR, 0 = off) (`tpMult`) | 0.0 | 2.0 |
| No-trade band, ATR mult (`fgfBandAtr`) | 0.5 | 2.0 |
| Allow sells (`fgfAllowSell`) | true | false |
| Parent obedience timeframe (`fgfParentTf`) | "60" | "240" |
| TDI RSI length (`fgfRsiLen`) | 14 | 7 |
| Entry order (`amviEntryOrder`) | "Market (next open)" | "Limit at the signal close" |
| 15m (`en15`) | true | false |
| 30m (`en30`) | false | true |
| 4h (`en240`) | true | false |
| 1D (`enD`) | false | true |

| Year | Trades | Net R | Winners | Max DD |
|---|---|---|---|---|
| 2021 (untouched) | 26 | +1.9 | 73% | 2.6 |
| 2022 (untouched) | 36 | +3.9 | 75% | 2.1 |
| 2023 (Jan-Oct, untouched) | 34 | +2.6 | 74% | 5.8 |
| 2023 (Nov-Dec) | 5 | +0.9 | 80% | 1.0 |
| 2024 | 34 | +10.3 | 88% | 1.6 |
| 2025 | 31 | +2.8 | 74% | 3.1 |
| 2026 (Jan-Oct) | 29 | +9.4 | 90% | 1.0 |

| Exit (search window) | Trades | Net R | Average |
|---|---|---|---|
| stop loss | 16 | -16.5 | -1.03 |
| take profit | 83 | +39.9 | +0.48 |

### 4h: USABLE

USABLE because it made money on 2021-2023, which it was not chosen on, at base and stressed costs and in 98% of resamples of its weeks; the 25 steadiest candidates did too as a group; the three hold-out tests inside the last three years fail. File: `presets/AMVI_FGF_BTCUSDT_4h.pine` (test with alerts first; small size at most).

- On data it was not chosen on (untouched 2021-01 to 2023-10): 68 trades (40L/28S), +21.3R, PF 1.71, 57% winners, max DD 8.1R, longest losing streak 6, 19 of 34 months positive; stressed costs +20.0R; positive in 98% of resamples of its weeks. 87% of that result came in 2023.
- Where it was chosen (search window): 100 trades (46L/54S), +37.5R, PF 1.91, 60% winners, max DD 5.5R, longest losing streak 5, 24 of 36 months positive; halves +23.5 / +14.0R. The best month (2025-04) made +5.2R of it. In luck-only worlds, where no setting has an edge, a pick chosen the same way still shows about +26R here (95th percentile +87R) and -2R on months it was not chosen on.
- Holding time: 28 hours on average and 8.4 days at most in the search window (35 hours and 4.9 days on the untouched period): longer than your lab's holding limit (hours to one day).
- With 0.5% of equity at risk per trade and the position capped at 5x equity (the calibrated files' sizing), the search-window result is about +18.8% in three years with a worst drawdown of about 2.8% (no compounding), and the untouched period about +10.6% with a worst drawdown of 4.0%. The stop is 2.33% of price on average, so 0.5% risk asks for about 0.2x leverage.
- Costs (search window): Bitget 0.06% taker, 0.02% maker +37.3R; no costs +40.0R; stressed +35.1R; break-even commission 0.812% per side (the taker level, with the maker fee scaled alike). Fees took 2.5R and funding +0.0R.
- Price path (search window): second by second +37.5R; on 1-minute bars +37.5R; on the chart's candles +37.2R.
- On TradingView (chart candles, 0.06% commission, no funding) the Strategy Tester should show about 100 trades, 60% profitable, profit factor about 1.8, net profit about +17% for 2023-11-01 to 2026-10-31; on plans up to Premium TradingView can replay this file only from about 2024-02-14 (as of 2026-12-22; a day later every day): from then about 91 trades, 62% profitable, net profit about +17%.
- The selection method on this timeframe, search window -> untouched period: the 25 steadiest candidates made +12.1R on average (72% of them made money; positive in 96.9% of resamples of the months): pass. Random groups with the candidates' trade directions (3 of 25 inverted) made +13.0R on average; the candidates do not beat 95% of such groups, so the choice adds nothing measurable beyond the direction.
- Not fragile: 100% of 30 neighbouring settings positive in both halves.
- Concentration (search window): 10 biggest trades +13.4R, all others +24.1R; positive in 99.9% of resamples of its weeks.
- Same inputs, other trade direction: -28.1R.
- This setting reads 15m candles from a 4h chart. TradingView keeps about 100,000 candles of a lower timeframe per request on plans up to Premium (Ultimate is documented with 200,000; not checked), so on those plans its tester can replay it only back to about 2024-02-14 as of 2026-12-22, a day later for every later day (the day you check minus about 1,042 days); earlier trades of this record cannot be checked there.

| Input | Shipped | This file |
|---|---|---|
| Fast ATR Period (`fastATRPeriod`) | 7 | 10 |
| Candle Range Period (`candleRangePeriod`) | 20 | 10 |
| Normalization Period (`normalizationPeriod`) | 200 | 400 |
| AATR Weight (`aatrWeight`) | 0.35 | 0.2 |
| VR Weight (`vrWeight`) | 0.25 | 0.5 |
| NSD Weight (`nsdWeight`) | 0.25 | 0.15 |
| High Vol Threshold (`highVolThreshold`) | 60.0 | 65.0 |
| Trade direction (`amviTradeDir`) | "Inverted" | "Follow the filter" |
| Stop Loss (x ATR, 0 = off) (`slMult`) | 1.0 | 1.5 |
| Take Profit (x ATR, 0 = off) (`tpMult`) | 0.0 | 2.0 |
| Filter timeframe (`fgfTf`) | "60" | "D" |
| Check price on (`fgfCheckIn`) | "Tick" | "Level at candle open" |
| No-trade band, ATR mult (`fgfBandAtr`) | 0.5 | 1.5 |
| Burst threshold, ATR mult (ATR unit) (`fgfBurstAtr`) | 0.5 | 0.25 |
| Require burst gate (`fgfUseBurst`) | false | true |
| Allow any combo (`fgfAnyCombo`) | true | false |
| Prior drift bars (`fgfDriftBars`) | 60 | 120 |
| Use prior drift filter (`fgfUseDrift`) | false | true |
| Parent obedience timeframe (`fgfParentTf`) | "60" | "D" |
| Minimum child zones aligned (`fgfMinAligned`) | 0 | 2 |
| Entry order (`amviEntryOrder`) | "Market (next open)" | "Limit at the signal close" |
| 1h (`en60`) | true | false |
| 4h (`en240`) | true | false |

| Year | Trades | Net R | Winners | Max DD |
|---|---|---|---|---|
| 2021 (untouched) | 27 | +5.1 | 52% | 3.1 |
| 2022 (untouched) | 16 | -2.4 | 38% | 6.9 |
| 2023 (Jan-Oct, untouched) | 25 | +18.6 | 76% | 2.1 |
| 2023 (Nov-Dec) | 4 | +0.5 | 50% | 2.1 |
| 2024 | 33 | +15.2 | 64% | 5.5 |
| 2025 | 31 | +12.7 | 61% | 2.1 |
| 2026 (Jan-Oct) | 32 | +9.1 | 56% | 3.1 |

| Exit (search window) | Trades | Net R | Average |
|---|---|---|---|
| stop loss | 40 | -41.2 | -1.03 |
| take profit | 60 | +78.8 | +1.31 |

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
