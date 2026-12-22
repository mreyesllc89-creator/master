## Verdicts at a glance

| Chart | Verdict | What it means for you | On 2021-2023, which it was not chosen on | Last three years, where it was chosen | File |
|---|---|---|---|---|---|
| [5m](#5m-not-recommended) | NOT RECOMMENDED | nothing to load | -3.3R in 67 trades | +19.3R in 67 trades | none |
| [10m](#10m-not-recommended) | NOT RECOMMENDED | nothing to load | +9.1R in 63 trades, positive in 83% of resamples; all of it in 2023 (the other years together lost) | +18.4R in 83 trades | none |

## Results by timeframe

Net of 0.05% commission on market and stop fills, 0.02% on limit fills (the entry and a target), 1 tick slippage and funding. R = amount risked per trade; PF = profit factor (gross profit / gross loss);
DD = largest drawdown. The untouched period comes first because the pick was not chosen on it; the search-window figure is the best
of thousands of settings and is flattered by that choice.

| Chart | Verdict | Untouched 2021-01 to 2023-10 (not chosen on it) | Stressed costs | Positive in resamples of its weeks | Search window 2023-11 to 2026-10 (chosen here) | Halves | File |
|---|---|---|---|---|---|---|---|
| 5m | NOT RECOMMENDED | -3.3R, 67 trades, PF 0.92, DD 7.5R | -5.3R | 36% | +19.3R, 67 trades, PF 1.64, DD 5.0R | +9.0 / +10.3R | none |
| 10m | NOT RECOMMENDED | +9.1R, 63 trades, PF 1.34, DD 6.8R | +7.4R | 83% | +18.4R, 83 trades, PF 1.61, DD 4.1R | +8.1 / +10.2R | none |

## What the search itself says

Best 40 = the 40 steadiest settings of one part of the search window, scored on another part. A test passes when their mean is
positive, above 95% of random groups of 40, and stays positive in 95% of resamples of the months. The last column is the same test
for the 25 steadiest candidates (12 on 1m), chosen on the whole search window and scored on the untouched period.
The three "Positive" columns are shares of the settings with at least 30 trades in each half and a trade in at least 60% of its
months: 12,019 of the 24,000 tried. "Beaten" in the last column: the candidates' mean is above 95% of random groups with
their own trade directions (results/untouched_check.txt prints this comparison with the 95% resample condition included, so its
line for 30m reads "fail").

| Chart | Settings tried | Positive before costs | Positive after costs | Positive in both halves | First half -> second (best 40) | Second -> first | Walk-forward (two years -> the third) | Search window -> untouched period (25 steadiest candidates) |
|---|---|---|---|---|---|---|---|---|
| 5m | 12,000 | 43% | 11% | 5.4% | -6.5R, 40% positive, 4% of resamples (fail) | +5.6R, 57% positive, 92% of resamples (fail) | -0.4R, 50% positive, 47% of resamples (fail) | +19.3R, 76% positive, 99.2% of resamples (pass); random settings of the same directions -55.3R (beaten) |
| 10m | 12,000 | 46% | 19% | 8.8% | -2.5R, 42% positive, 12% of resamples (fail) | +0.7R, 52% positive, 66% of resamples (fail) | +0.5R, 55% positive, 57% of resamples (fail) | +16.4R, 76% positive, 99.8% of resamples (pass); random settings of the same directions -12.0R (beaten) |

## The two trade directions on data the search never saw

400 random settings of the search per timeframe (at least 30 trades in each half of the search window), run over the untouched
period and split by trade direction; then the same split on the search window for all settings of the search with at least 30
trades in each half (0 of the 24,000).
"Positive" = net result above zero over the whole period after 0.05% commission on market and stop fills, 0.02% on limit fills (the entry and a target), 1 tick and funding. The last two columns:
positive in both halves of the search window, after costs / before costs.

| Chart | Untouched: with the filter positive | Median | Untouched: inverted positive | Median | Search window: with the filter positive | Median | Inverted positive | Median | Both halves, with the filter | Both halves, inverted |
|---|---|---|---|---|---|---|---|---|---|---|
| 5m | 27% of 187 | -18.3R | 8% of 213 | -35.3R | 0% | +0.0R | 0% | +0.0R | 0.0% / 0.0% | 0.0% / 0.0% |
| 10m | 41% of 191 | -4.1R | 13% of 209 | -17.0R | 0% | +0.0R | 0% | +0.0R | 0.0% / 0.0% | 0.0% / 0.0% |

## Is there more here than luck?

To see what luck alone produces, the search results were scrambled 1,000 times per chart: months were drawn at random and, in
each month, the before-cost results of all settings were flipped together by one coin toss. No setting has an edge after that,
but fees, trade counts and the similarity between settings stay as they are. These are the luck-only worlds. A real count inside
the luck-only range is no evidence of an edge.

| Chart | Positive in both halves: real | Luck alone (5% to 95% of worlds) | Worlds with at least as many | Candidates: real | Luck alone | Worlds with at least as many | With the filter minus inverted: real | Luck alone | Worlds with a gap this large |
|---|---|---|---|---|---|---|---|---|---|
| 5m | 5.4% | 3.4% (1.9 to 5.5%) | 6% | 152 | 78 (37 to 156) | 6% | +7.9 points | -3.8 to +4.7 | 1% |
| 10m | 8.8% | 7.2% (4.3 to 11.2%) | 23% | 216 | 148 (74 to 273) | 15% | +11.3 points | -9.0 to +9.9 | 5% |

What a pick is worth when nothing is there: the steadiest candidate of each luck-only world, on the months it was chosen on and
on further months it was not chosen on, and how often luck alone meets the conditions of each verdict (the neighbour test of
section 3 taken as passed, months standing in for weeks).

| Chart | Luck's pick where it was chosen (median, 95th percentile) | Luck's pick on months it was not chosen on | Positive there | Positive there at base and stressed costs with 50+ trades | Luck passes at least one of the four tests | Luck earns PAPER-TRADE or better | USABLE or better | RECOMMENDED |
|---|---|---|---|---|---|---|---|---|
| 5m | +31.0R, +140.5R | -4.9R | 32% | 19% | 4.2% | 5.5% | 0.3% | 0.0% |
| 10m | +28.3R, +117.1R | -3.6R | 36% | 25% | 5.1% | 7.0% | 0.3% | 0.0% |

## The shipped inputs on BTCUSDT

The inputs of AMVI_FGF_Inverted_XAUUSD_15m.pine unchanged (calibrated for gold on 15m: 60m filter, trade direction Inverted), run on
each BTC chart timeframe. On the 2m and 10m charts the 15m AMVI does not line up with the chart's candles; the numbers there are what
a reloaded chart shows.

| Chart | Search window (2023-11 to 2026-10) | Stressed costs | Untouched 2021-01 to 2023-10 |
|---|---|---|---|
| 5m | -204.4R, 730 trades, PF 0.76, DD 296.4R | -407.9R | -291.1R, 675 trades, PF 0.62 |
| 10m | -156.6R, 554 trades, PF 0.74, DD 236.6R | -271.1R | -78.6R, 515 trades, PF 0.85 |

## What one trade costs

Commission of a round trip at 0.05% per side, in R, when the stop is 1 x ATR(14) of the chart (a 2 x ATR stop halves it). The market
moved more per candle on the untouched period, so the same commission was a smaller share of the risk then.

| Chart | Search window: median ATR(14) as % of price | Round-trip commission in R | Untouched period: median ATR(14) | Round-trip commission in R |
|---|---|---|---|---|
| 5m | 0.155% | 0.65R | 0.229% | 0.44R |
| 10m | 0.231% | 0.43R | 0.334% | 0.30R |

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
