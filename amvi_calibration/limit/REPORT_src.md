# AMVI on BTCUSDT 5m and 10m with limit-order entries

Date: 2026-12-22. A second calibration of the two charts you trade, after `IMPROVEMENT.md`
showed that entering by limit order lowers the commission of the average setting a lot. Same
Python copy of the script, same Binance data and second-by-second order walk, same selection
rules and verdicts as `REPORT.md` (section 3); only the entry changed:

- **Entry by limit order** at the signal candle's close, valid one candle. It fills only when
  price trades through it by a tick, at its own price, and pays the maker fee (0.02%). A target
  is a limit order too: it also needs a tick beyond its price and pays 0.02%. Stops, time
  stops and reversals stay market orders at 0.05% and 1 tick. Stressed costs double both fees.
- The search used the same 12,000 settings per chart as `REPORT.md` (the same random draw).
- 2021-01 to 2023-10 graded these picks too: a second look at that period, which also graded
  the market-order picks. Nothing ran on TradingView.

## Short version

1. **No file for 5m or 10m.** Both charts are NOT RECOMMENDED again. The selection rule chose
   the same setting as with market orders on both charts, and it still does not hold up on
   2021-2023. On 5m it lost there (-3.3R; -1.0R with market orders). On 10m it made +9.1R
   (+8.7R with market orders), but positive in only 83% of resamples of its weeks where 90% is
   needed: a few good weeks carry it.
2. **The search itself does improve.** With limit entries more settings make money in both
   halves of the last three years (5m: 5.4% against 3.2%; 10m: 8.8% against 6.3%) and there are
   about twice as many candidates (152 against 79 on 5m, 216 against 115 on 10m). But fine-tuning
   still does not carry over from one part of the period to another: every hold-out test fails,
   as with market orders.
3. **As before, the group holds up and the single pick does not.** The 25 steadiest candidates
   made money on 2021-2023 as a group on both charts (5m +19.3R on average, 10m +16.4R; 76% of
   them positive). But a group only works when it is large: the 5 steadiest lost there on 10m
   (-3.7R), and on 5m they lost in the 50 new days. Running 25 copies of the script is not
   practical on TradingView.
4. **What to do on your 5m and 10m charts:** still nothing to load. Use the 15m and 3m files as
   `IMPROVEMENT.md` describes; you can keep watching your 5m and 10m charts while their alerts
   come from the 15m and 3m charts.

**Why this could fail.** This rests on the same data and the same rules as `REPORT.md`, and the
second look at 2021-2023 makes it weaker than a first look. A different way of choosing (for
example a group of settings) might work on these charts, but that would be a new rule, judged
after seeing these results, and only new data could test it.

## The baskets

The k steadiest candidates of each search (in the order of their steadiness in the search
window, the order the selection uses), each traded with 1/k of the risk; the result is their
average. Base costs; "stressed" = double commission and 3 ticks. Resamples: weeks drawn again
at random, as in `REPORT.md`.

<<include results/baskets.md>>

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
| `limit/results/` | the search, hold-out, plateau, group-test, luck and final records of the two charts (same layout as `results/`) |
| `limit/results/trades_BTCUSDT_<chart>.csv` | every trade of the two picks with limit entries |
| `limit/results/baskets.json`, `baskets.txt` | the baskets |
| `limit/AMVI_FGF_limit_template.pine` | your script with the limit-order entry added (group "Entry order") and `backtest_fill_limits_assumption=1`; not used for a file, not compiled on TradingView |
| `tools/amvi_exec.py` | the order simulation with limit entries; the pipeline uses it with `AMVI_EXEC=limit` |

Rebuild: `AMVI_EXEC=limit` in front of `sweep.py`, `holdout.py`, `plateau.py`,
`untouched_check.py`, `luck.py` and `report.py`, with `../limit/results` as the results folder
(and `AMVI_RECORD_DATE=2026-12-22` for `report.py`).
