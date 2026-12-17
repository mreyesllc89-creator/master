# StochMACD Pullback (MT5) — entry-only build, v0.1

An MT5 expert advisor for the gold M1 setup seen in the chart screenshots:
MACD(12,26,1) histogram with Stochastic(7,1,7) drawn on top of it (80 / 20 zones),
a 20-period moving average on price (the Bollinger middle line), RSI(12) below.

**This version implements the entry only.** Stops and exits are placeholders exposed
as inputs so the entry can be watched and agreed first; they are to be refined next.

Files:

| File | What it is |
|---|---|
| `StochMACD_Pullback.mq5` | The expert advisor. Copy to `MQL5/Experts/`, compile in MetaEditor, attach to XAUUSD M1. |
| `python/entry_check.py` | Python replica of the entry, run on 1-minute gold bars to count signals and measure what price does after them. |

## The entry, as read from the screenshots

Every trade marked on the screenshots was a short taken on a pullback inside a downtrend.
The long is the mirror image (confirmed by the user). All conditions are evaluated on the
last **closed** bar; orders go out on the first tick of the next bar.

Short:

1. **Trend down.** The 20 MA is lower than it was `InpSlopeBars` (10) bars ago.
2. **Pullback.** Within the last `InpPullbackBars` (5) bars a high reached the 20 MA
   (or the upper Bollinger band with `InpNeedBandTouch`).
3. **Stochastic turns down out of the overbought zone.** Stoch(7,1,7) was at or above
   `InpOverbought` (80) on the previous bar and is below it on this bar.
4. **MACD rolls over.** MACD(12,26,1) is lower than on the previous bar
   (`InpMacdZeroSide` additionally requires it to be below zero).
5. **RSI(12) falling** (`InpUseRsi`). A level can be added with `InpRsiShortMin`; default 0 = direction only.
6. **No trend change.** The pullback's highest high is below the highest high of the
   `InpStructureBars` (60) bars before it, i.e. the pullback made a lower high. This is
   the "skip when there is a risk of a trend change" rule from the WhatsApp note.

Long: the mirror (MA rising, low reached the MA / lower band, Stoch crosses up through 20,
MACD rising, RSI rising, pullback made a higher low).

What the screenshots' hand-drawn objects became: the descending trendlines and blue
supply rectangles are approximated by rule 6 (lower high) and rule 2 (MA / band touch).
Red horizontal support lines are not modelled yet; they belong to the exit discussion.

## Placeholders (to be replaced once the entry is agreed)

- `InpOrders` (2) market orders of `InpLots` (0.1) per signal, like the stacked arrows on the charts.
- Stop: `STOP_SWING` = beyond the pullback's extreme + `InpStopBuffer` (0.50); or fixed; or none.
- Exit: close all when the Stochastic reaches the opposite zone (`InpExitOnStoch`), or on an
  opposite entry signal (`InpExitOnOpposite`). No take-profit, no trailing, no time stop.
- One position group at a time; no entry while a position is open.

## Indicator math (MT5 conventions, replicated in Python)

- MA: SMA(20) of close. Bollinger: SMA(20) ± 2 × population standard deviation.
- Stochastic(7,1,7): MT5 "slowing" = sum of (close − lowest low 7) over 7 bars divided by
  the sum of (highest high 7 − lowest low 7) over 7 bars, × 100. %D period 1 = the main line.
- MACD(12,26,1): EMA(12) − EMA(26); signal period 1 makes the histogram the MACD line itself.
- RSI(12): Wilder smoothing.

## Entry check on real 1-minute gold (Dukascopy bid/ask, 2018-01-01 to 2018-06-19)

Entry at next bar open, spread paid (sell at bid, cover at ask). Gold was ~$1,320 then, so
price moves are roughly a third of today's at ~$4,000; frequencies carry over, dollar sizes do not.

| Variant | Signals / day | Placeholder-exit win rate | Mean per trade | Jan–Mar / Apr–Jun total |
|---|---|---|---|---|
| **Defaults (RSI direction only)** | 4.8 | 71% | +$0.18 | +58.6 / +67.4 |
| RSI level 45/55 as well | 2.6 | 73% | +$0.20 | +32.1 / +41.2 |
| RSI level 50 as well | 0.8 | 70% | +$0.13 | — |
| MACD past zero required | 2.9 | 69% | +$0.16 | +28.4 / +38.9 |
| Bollinger band touch required | 0.4 | 68% | +$0.01 | — |
| Stoch 90/10 instead of 80/20 | 0.2 | 62% | −$0.16 | — |

Median excursion in the 30 bars after a default signal: +$0.81 in favour, −$0.41 against.

Same defaults over the full 18 months available (2017-01-02 to 2018-06-19, 454 trading days):
2,059 signals, 4.5 per day, 1,064 short and 995 long. Placeholder-exit win rate 72% short, 74% long;
mean +$0.26 short, +$0.18 long per trade. By quarter:

| Quarter | Trades | Win rate | Total (placeholder exit, no stop) |
|---|---|---|---|
| 2017 Q1 | 307 | 66% | +59.1 |
| 2017 Q2 | 348 | 76% | +91.5 |
| 2017 Q3 | 357 | 73% | +70.4 |
| 2017 Q4 | 346 | 77% | +105.9 |
| 2018 Q1 | 371 | 70% | +58.6 |
| 2018 Q2 | 330 | 73% | +67.4 |

Signals are spread evenly across the 24 UTC hours (roughly 80 to 110 per hour over the period).

Read this as a check that the entry fires where it should and leans the right way, not
as a performance claim: there is no stop, the exit is a placeholder, and no parameter
was chosen on a hold-out. Both halves of the window are positive with the defaults.

To reproduce: build 1-minute bars with `backtest_replicas/ticks_to_1m.py` from the
Dukascopy tick branches, then

```bash
python3 -I StochMACD_Pullback_MT5/python/entry_check.py xau_1m_2018.parquet
```

## Open items

1. Stop loss rule (swing, fixed, none).
2. Exit rule: Stochastic opposite zone only, or the next support / resistance level with
   the Stochastic as confirmation. The red horizontal lines on the charts need a computable
   definition (recent swing lows / highs, session levels).
3. Whether the stacked orders scale out separately.
4. Validation in the MT5 Strategy Tester on the broker's own XAUUSD feed; this EA has not
   been compiled here (no MetaEditor on this machine), so the first compile may need small fixes.
