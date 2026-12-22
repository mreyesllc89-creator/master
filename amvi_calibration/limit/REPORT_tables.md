## Verdicts at a glance

| Chart | Verdict | What it means for you | On 2021-2023, which it was not chosen on | Last three years, where it was chosen | File |
|---|---|---|---|---|---|
| [5m](#5m-not-recommended) | NOT RECOMMENDED | nothing to load | -3.3R in 67 trades | +19.3R in 67 trades | none |
| [10m](#10m-not-recommended) | NOT RECOMMENDED | nothing to load | +9.1R in 63 trades, positive in 83% of resamples; all of it in 2023 (the other years together lost) | +18.4R in 83 trades | none |
| [15m](#15m-usable) | USABLE | test with alerts first; small size at most | +16.5R in 225 trades; 81% of it in 2021 | +22.6R in 282 trades | `AMVI_FGF_BTCUSDT_15m.pine` |
| [30m](#30m-usable) | USABLE | test with alerts first; small size at most | +37.6R in 171 trades | +47.1R in 172 trades | `AMVI_FGF_BTCUSDT_30m.pine` |
| [1h](#1h-not-recommended) | NOT RECOMMENDED | nothing to load | +8.4R in 96 trades, positive in 88% of resamples | +23.4R in 99 trades | none |
| [4h](#4h-usable) | USABLE | test with alerts first; small size at most | +21.3R in 68 trades; 87% of it in 2023 | +37.5R in 100 trades | `AMVI_FGF_BTCUSDT_4h.pine` |

## Results by timeframe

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

## What the search itself says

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

## The two trade directions on data the search never saw

400 random settings of the search per timeframe (at least 30 trades in each half of the search window), run over the untouched
period and split by trade direction; then the same split on the search window for all settings of the search with at least 30
trades in each half (0 of the 88,000).
"Positive" = net result above zero over the whole period after 0.05% commission on market and stop fills, 0.02% on limit fills (the entry and a target), 1 tick and funding. The last two columns:
positive in both halves of the search window, after costs / before costs.

| Chart | Untouched: with the filter positive | Median | Untouched: inverted positive | Median | Search window: with the filter positive | Median | Inverted positive | Median | Both halves, with the filter | Both halves, inverted |
|---|---|---|---|---|---|---|---|---|---|---|
| 5m | 27% of 187 | -18.3R | 8% of 213 | -35.3R | 0% | +0.0R | 0% | +0.0R | 0.0% / 0.0% | 0.0% / 0.0% |
| 10m | 41% of 191 | -4.1R | 13% of 209 | -17.0R | 0% | +0.0R | 0% | +0.0R | 0.0% / 0.0% | 0.0% / 0.0% |
| 15m | 52% of 208 | +0.2R | 14% of 192 | -21.9R | 0% | +0.0R | 0% | +0.0R | 0.0% / 0.0% | 0.0% / 0.0% |
| 30m | 56% of 197 | +1.6R | 14% of 203 | -23.4R | 0% | +0.0R | 0% | +0.0R | 0.0% / 0.0% | 0.0% / 0.0% |
| 1h | 66% of 205 | +6.6R | 9% of 195 | -18.3R | 0% | +0.0R | 0% | +0.0R | 0.0% / 0.0% | 0.0% / 0.0% |
| 4h | 85% of 194 | +10.3R | 11% of 206 | -11.1R | 0% | +0.0R | 0% | +0.0R | 0.0% / 0.0% | 0.0% / 0.0% |

## Is there more here than luck?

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

## The shipped inputs on BTCUSDT

The inputs of AMVI_FGF_Inverted_XAUUSD_15m.pine unchanged (calibrated for gold on 15m: 60m filter, trade direction Inverted), run on
each BTC chart timeframe. On the 2m and 10m charts the 15m AMVI does not line up with the chart's candles; the numbers there are what
a reloaded chart shows.

| Chart | Search window (2023-11 to 2026-10) | Stressed costs | Untouched 2021-01 to 2023-10 |
|---|---|---|---|
| 5m | -204.4R, 730 trades, PF 0.76, DD 296.4R | -407.9R | -291.1R, 675 trades, PF 0.62 |
| 10m | -156.6R, 554 trades, PF 0.74, DD 236.6R | -271.1R | -78.6R, 515 trades, PF 0.85 |
| 15m | -134.3R, 589 trades, PF 0.78, DD 196.1R | -237.0R | -75.6R, 532 trades, PF 0.86 |
| 30m | -119.0R, 525 trades, PF 0.77, DD 161.7R | -189.8R | -52.9R, 467 trades, PF 0.88 |
| 1h | -65.3R, 900 trades, PF 0.91, DD 112.2R | -159.3R | -206.3R, 810 trades, PF 0.71 |
| 4h | -82.5R, 667 trades, PF 0.83, DD 100.6R | -118.8R | -45.5R, 574 trades, PF 0.89 |

## What one trade costs

Commission of a round trip at 0.05% per side, in R, when the stop is 1 x ATR(14) of the chart (a 2 x ATR stop halves it). The market
moved more per candle on the untouched period, so the same commission was a smaller share of the risk then.

| Chart | Search window: median ATR(14) as % of price | Round-trip commission in R | Untouched period: median ATR(14) | Round-trip commission in R |
|---|---|---|---|---|
| 5m | 0.155% | 0.65R | 0.229% | 0.44R |
| 10m | 0.231% | 0.43R | 0.334% | 0.30R |
| 15m | 0.295% | 0.34R | 0.419% | 0.24R |
| 30m | 0.433% | 0.23R | 0.607% | 0.16R |
| 1h | 0.630% | 0.16R | 0.883% | 0.11R |
| 4h | 1.305% | 0.08R | 1.859% | 0.05R |

## Settings per timeframe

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
