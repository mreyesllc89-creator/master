# StochMACD Pullback (MT5) — entry-only build, v0.11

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
| `python/plot_examples.py` | Draws real signals in the layout of the screenshots (candles + MA + Bollinger, Stochastic over MACD, RSI). |
| `examples/*.png` | Six such signals from 2018 (three short, three long), entry arrow and placeholder exit arrow. |

## The entry, as read from the screenshots

Every trade marked on the screenshots was a short taken on a pullback inside a downtrend.
The long is the mirror image (confirmed by the user). All conditions are evaluated on the
last **closed** bar; orders go out on the first tick of the next bar (or a later tick of that bar if
the indicator data was not ready yet).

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
- Spread limit `InpMaxSpread` in price units, off by default (0). 0.50 means 50 cents on gold on a
  2- or 3-digit symbol alike.

## Version 0.11: order handling (entry rules unchanged)

A line-by-line review found no compile errors and confirmed the entry rules match this README and
`python/entry_check.py`. It found order-handling gaps, fixed in 0.11:

- The spread limit was in points (50), which is $0.05 on a 3-digit gold symbol and would have
  blocked every trade. It is now in price units and off by default.
- A failed close no longer lets the EA open the opposite trade; the close is retried on each new
  bar and no new entry is taken until flat.
- A stop on the wrong side of the price, or inside the broker's stop level, would be rejected; the
  EA now skips that signal and says why in the Journal.
- Every order and close result is checked; failures are printed to the Journal.
- If indicator data is not ready on the first tick of a bar, the bar is retried on the next tick
  instead of being skipped.
- No entry in the middle of a bar right after the EA is attached or the terminal restarts: the
  first tick only arms the EA, and the first evaluation is at the next bar open.
- A "Signal skipped" line for the spread limit is printed only when there was a signal to skip.
- If the symbol allows neither FOK nor IOC filling, Return filling is used.

`python/entry_check.py` now gives the Stochastic 100 on a zero-range window, as MT5 does. The
statistics below were produced before that change and were not re-run; such windows are rare on
gold M1.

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

## Testing the entry in MT5

MetaTrader cannot run on the machine this was written on (Wine's server fails in its
sandbox), so the EA has **not been compiled**. Steps on your own MT5:

1. In MT5: File > Open Data Folder, then put `StochMACD_Pullback.mq5` in `MQL5\Experts\`.
2. Open MetaEditor (F4), open the file, press F7 to compile. Send me any error line; the
   fix will be small (the code uses only standard `iMA`, `iBands`, `iStochastic`, `iMACD`,
   `iRSI` and `CTrade`). MetaEditor cannot run in the cloud sandbox either: its installer stops
   with "A debugger has been found running in your system", so the compile has to happen on a
   Windows machine with MT5.
3. To watch entries without risking anything: View > Strategy Tester (Ctrl+R), expert
   `StochMACD_Pullback`, symbol XAUUSD, period M1, modelling "Every tick based on real
   ticks", tick "Visual mode", then Start. The arrows it places should match the
   screenshots' red-down / blue-up pairs. The Journal tab shows every order.
4. On a live chart use a demo account first. The EA acts once per bar, on the first tick
   of a new M1 bar, so an entry appears at most one minute after the signal bar closes.

Trend-rule note: `InpSlopeBars` = 10 (MA lower than 10 bars ago) is the default. On
2017-2018 a longer window lets in more signals with the same quality (20 bars: 7.3 per
day, 74% placeholder-exit win rate, all six quarters positive; 10 bars: 4.5 per day, 73%).
A 10-bar slope can also read "down" inside a larger up-move (see `examples/short_1_*.png`),
so a longer MA for the trend is a candidate for the next version.

## Open items

1. Stop loss rule (swing, fixed, none).
2. Exit rule: Stochastic opposite zone only, or the next support / resistance level with
   the Stochastic as confirmation. The red horizontal lines on the charts need a computable
   definition (recent swing lows / highs, session levels).
3. Whether the stacked orders scale out separately.
4. Validation in the MT5 Strategy Tester on the broker's own XAUUSD feed; this EA has not
   been compiled yet (MetaEditor does not run where it was written), so the first compile may
   still need small fixes.
