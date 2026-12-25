# The direction filter's time settings, searched on every strategy (Stage A)

The FlashGold Direction Filter has "time" settings: the timeframe it reads, the timeframes of its parent and its zones, how long a permission lasts ("Permission lasts": until the next signal, a number of minutes or a number of candles) and when the price is checked ("Check price on"). The earlier calibration ([CALIBRATION_SUMMARY.md](CALIBRATION_SUMMARY.md)) never varied them on the strategies that carry the filter. This search did, on all ten strategies, for BTCUSD and XAUUSD at 15 minutes, 1 hour and 4 hours: 45,984 backtests over 60 strategy-cells, scored on 1-minute fills with costs, then the same fixed rule as before, a paired comparison with the filter switched off, the inverted direction as a null, two independent sceptics, and an out-of-time check on another exchange and year (Binance, 2023-24).

**Result: no time setting of the filter adds a dependable edge to any strategy, on any of these timeframes, in either direction.** One setting passed the selection rule (AMVI Full MTF on BTC 1h: filter at 15 minutes, zones off, permission for 1 candle, normal direction). It fails the rule's own nested check, and both sceptics refuted it: the hold-out evidence that let it pass comes from settings of the opposite direction, within its own direction the hold-outs fail, and out of time it made 44 trades for -0.41 % / +0.49 % in the two halves. Across the whole grid, the settings that beat "filter off" in both halves of the data are 4 % of the settings in the normal direction and 3 % in the inverted direction, and the time value that looks best changes from strategy to strategy and from cell to cell. No per-timeframe file was made, and there is no Stage B.

**Gold recalculated with complete prices (December 2026).** The first version of this page used gold prices without the hour 00:00 to 01:00 UTC (the tick source has no file for it on any day), and the ask instead of the bid. The 30 gold cells were run again with the same settings on the bid, with that hour filled from a second source. The answer is the same: no gold setting passes the rule. The best settings are not the same: of the 18 best gold settings of the first version, 3 are the best again and 10 still make money in both halves. Bitcoin rows are unchanged. Old and new side by side, and how the hour was filled: [GOLD_COMPLETE_PRICES.md](GOLD_COMPLETE_PRICES.md). A few figures pool Bitcoin and gold in a way that cannot be split without repeating the Bitcoin runs too; they are marked "first version".

Every number below comes from the outputs of the runs (`out/calib_fgft_*.parquet`, `out/fgft_summary.json`, `out/fgft_tables.md`) and from the sceptics' logs; the code is in [backtest_replicas/fgft](backtest_replicas/fgft/README.md).

## The question

The owner asked whether the direction filter's "times" had ever been searched. The filter's time inputs in the Pine ([FlashGold_Direction_Filter_v1_2.pine](FlashGold_Direction_Filter_v1_2.pine) and the fused `_FGF` files) are: the filter timeframe (file default 60 minutes), the parent timeframe (60) and the three zone timeframes (60 / 120 / 240), "Permission lasts" (default: until the next signal; or N minutes; or N candles) and "Check price on" (default: Tick; or Candle close; or Candle open).

## What had been searched before, and what had not

- The calibration of every strategy (2,756,881 backtests, [CALIBRATION_SUMMARY.md](CALIBRATION_SUMMARY.md)) varied the filter only as off / on / on without the blocked-signal close. Every strategy called the filter at its file defaults: timeframe 60, parent 60, zones 60 / 120 / 240, "Permission lasts" until the next signal, "Check price on" Tick, band 0.25 ATR, "against" on.
- Only the filter's own strategy (FlashGold Direction Strategy) had its filter timeframe swept, over {15, 60, 240} minutes, together with its burst, band, level and zone inputs.
- Never searched anywhere before this: "Permission lasts" (minutes or candles, and their lengths), "Check price on", the parent and zone timeframes apart from that one coupling, and any of these on the nine strategies that host the filter.

## What was searched now

**The grid.** For every strategy and cell, every combination of:

| Time setting | Values | Count |
|---|---|---|
| Filter timeframe | 5, 15, 30, 60, 120, 240 minutes, daily | 7 |
| Zones | follow (parent = the filter timeframe, zones at 1x / 2x / 4x it; for daily: daily / weekly / monthly); default (parent 60, zones 60 / 120 / 240 whatever the filter timeframe); off | 3 |
| Permission lasts | until the next signal; 60, 240, 1440 minutes; 1, 3, 10 candles | 7 |
| Check price on | Tick; Candle close | 2 |

7 x 3 x 7 x 2 = 294 filter settings, each run in the normal and in the inverted direction ("Inverted direction", Update 1), and with the blocked-signal close on and off where the strategy has that switch (XPW trailing TP, ApexForge, HRD), plus two control rows with the filter off (normal, inverted): 1,178 rows per cell for those three strategies, 590 for the other seven. Every other input of the filter stayed at its file default (band 0.25 ATR, "against" on, burst 0.5 ATR, level at the entry price), and every input of the strategy stayed at its file default, with the same sizing decisions as its calibration runner.

**Cells.** 10 strategies x {BTCUSD, XAUUSD} x {15m, 1h, 4h} = 60 cells.

**Backtests.** 45,984 rows (18 cells x 1,178 + 42 cells x 590), each one a full backtest on 1-minute fills with costs. Two caveats on that count. "Tick" and "Candle close" are the same thing on a closed historical candle (the Pine differs only inside a live candle), so each of the 22,932 "Candle close" rows repeats its "Tick" row exactly: 0 of 60 cells show any difference, and the search really covers 147 distinct filter settings, 23,052 distinct results. And several durations give the same trades when the filter timeframe is short: at a 15-minute filter, "240 minutes", "1440 minutes", "10 candles" and "until the next signal" are the same trade set (the AMVI BTC 1h rows are identical), and "follow" equals "default" at a 60-minute filter. The grid is smaller than it looks. "Candle open" was left out of this stage; the runner's notes record that it does give different permissions on history, so it could be searched later, but it was not searched here.

**Out-of-time and sceptics' backtests, on top of the grid.** 40 settings (the one pass and the best setting of every cell) re-run on Binance 2023-24, each on two fill paths and two cost models with its filter-off control: 556 runs recorded (404 distinct). The sceptics ran 26 more Binance backtests (twins and neighbours), 14 with the strategy's own inputs moved, and 141 in-sample re-runs of the 47 picks and bests on the TradingView path and with stressed costs, which reproduced all 47 rows exactly. These are the counts of the first version. With the complete gold prices the 30 gold cells were searched again (22,992 rows) and the 19 new gold bests were run on Binance in the same way; the sceptics did not look at them again.

**The run.** 59 cells in 7 minutes 45 seconds of wall time with 2 worker processes, plus one 4-second cell run earlier as a smoke test: 469 seconds of cell time in all, against an estimate of 525 seconds made before the run. No cell failed and nothing was thinned (the rule was to thin the grid if the whole stage exceeded 4 hours).

## The data and its limits

- **BTCUSD.** Bitstamp 1-minute candles, 2024-11-17 to 2026-11-17 (730 days), split into two halves at 2025-11-17. Chart candles in the window: 70,057 (15m), 17,517 (1h), 4,380 (4h).
- **XAUUSD.** 1-minute candles, 2017-01-02 to 2018-06-19 (533 days), halves split at 2017-09-25: the bid of the Dukascopy ticks, and for the hour 00:00 to 01:00 UTC, which that source lacks on every day, a second source ([GOLD_COMPLETE_PRICES.md](GOLD_COMPLETE_PRICES.md)). 34,431 / 8,612 / 2,246 candles (32,935 / 8,238 / 2,246 without the hour).
- **Out of time: "BTCB".** Binance BTCUSDT 5-minute candles ([crypto_lab/data/BTCUSDT_5m.parquet](crypto_lab/data/BTCUSDT_5m.parquet)), 2023-11-01 to 2024-11-17 (382 days, halves split at 2024-05-10): another exchange and the year before the Bitstamp window. The fill check steps through 5-minute candles instead of 1-minute ones ("5-minute magnifier"); 36,672 / 9,168 / 2,292 chart candles. The file has no history before the window, so every indicator warms up inside it. Two strategies could not run on the whole year: XPW S2 / S3 needs a finite ATR on every candle and ran from 2023-11-04; AMVI's daily value needs 219 days of warm-up, so it ran only on 2024-06-08 to 2024-11-17 (162 days), far too short for a verdict.
- **Scoring.** As in the calibration: 1-minute fills (Bar Magnifier path), our costs (gold $0.30 per ounce per round trip; BTC 0.02 % per side + $0.20), the two halves of the window scored separately, stressed costs as a check. FlashGold v5 is scored in R (multiples of its risk unit), as in its calibration.
- **Limits that matter for reading the tables.** The windows are short and the gold data is old. XPW trailing TP on BTC runs its file-default trailing distances in price units (2.0 / 1.0, a few thousandths of a percent of the BTC price), so its BTC rows measure 1-minute noise in the trail, not the filter's timing: they are counted and flagged. FlashGold Direction Strategy and AMVI take no trade at all with the filter off (the filter is their signal), so for them "beats filter off" only means "positive in both halves". GVLiveV2's file default is filter off. Triple RSI Pullback is long-only, so its "inverted" direction is shorts at the same entries, not a mirror image. Nothing was compiled or run in TradingView.

## The rule, fixed before looking

The same rule C as the calibration (the full text and its audit are on the [ApexForge / HRD page](ApexForge_HRD_by_timeframe/README.md#the-rule-rule-c)): a setting must be profitable in both halves with at least 30 trades in each; it must sit on a plateau (at least 5 neighbouring settings whose worst half is positive on average); the 40 best settings of one half must hold up on the other half, both ways, beating 95 % of random draws; it must beat the same setting with the direction flipped; it must survive stressed costs; and (C2) a setting chosen on one half alone must be profitable on the other half, both ways. The hold-outs need at least 80 eligible settings in a cell; a cell with fewer fails them by construction, and the grid marks those cells.

With no edge in the data this rule still passes 2 % to 19 % of the time per cell (the audit's figure). Two more measures were added for this search, read from the whole grid rather than from one lucky cell: a setting is **"consistent"** when it beats the filter-off control of the same direction in both halves, is itself positive in both halves, and has 30 or more trades in each; and the **inverted-direction runs serve as the null**: a time value that is "consistent" as often with the orders flipped as with them normal is not evidence of timing.

## Results per strategy and cell

The verdict of rule C in every cell. "no candidate" = no setting positive in both halves with 30+ trades in each; "no plateau" = no candidate with 5+ neighbours of positive mean worst half; "hold-outs" = the 40 best settings of one half do not hold on the other (either way); "stressed costs" = the pick loses under stressed costs. "Eligible" = settings with 30+ trades in each half after identical results are counted once; "(a)" = fewer than 80 eligible, so the hold-outs fail by construction. "Candidates" = normal / inverted direction.

| Strategy | BTC 15m | BTC 1h | BTC 4h | gold 15m | gold 1h | gold 4h |
|---|---|---|---|---|---|---|
| XPW v2.8 trailing TP | no: no plateau, hold-outs<br>497 eligible; 20 / 13 candidates | no: no plateau, hold-outs<br>448 eligible; 10 / 15 candidates | no: stressed costs, hold-outs<br>365 eligible; 8 / 68 candidates | no: no plateau, hold-outs<br>522 eligible; 10 / 6 candidates | no: no plateau, hold-outs<br>478 eligible; 4 / 13 candidates | no: no plateau, hold-outs<br>414 eligible; 21 / 5 candidates |
| XPW v2.8 S2 / S3 exits | no: no plateau, hold-outs<br>250 eligible; 5 / 11 candidates | no: no plateau, hold-outs<br>226 eligible; 9 / 22 candidates | no: hold-outs<br>214 eligible; 8 / 24 candidates | no: no plateau, hold-outs<br>262 eligible; 0 / 2 candidates | no: no plateau, hold-outs<br>240 eligible; 2 / 2 candidates | no: no plateau, hold-outs<br>208 eligible; 4 / 7 candidates |
| ApexForge Flow Resonance | no: hold-outs<br>372 eligible; 53 / 7 candidates | no: no plateau, hold-outs<br>104 eligible; 6 / 0 candidates | no: no candidate, hold-outs<br>0 eligible (a); 0 / 0 candidates | no: hold-outs<br>304 eligible; 5 / 23 candidates | no: no candidate, hold-outs<br>4 eligible (a); 0 / 0 candidates | no: no candidate, hold-outs<br>0 eligible (a); 0 / 0 candidates |
| HRD Full Divergence v1.03 | no: no plateau, hold-outs<br>426 eligible; 6 / 5 candidates | no: no plateau, hold-outs<br>322 eligible; 14 / 14 candidates | no: no plateau, hold-outs<br>67 eligible (a); 8 / 4 candidates | no: no plateau, hold-outs<br>450 eligible; 0 / 2 candidates | no: hold-outs<br>306 eligible; 39 / 0 candidates | no: no plateau, hold-outs<br>6 eligible (a); 0 / 2 candidates |
| DannyPhantomFX V10.21.1 | no: no plateau, hold-outs<br>232 eligible; 0 / 3 candidates | no: no plateau, hold-outs<br>209 eligible; 2 / 10 candidates | no: no plateau, hold-outs<br>172 eligible; 17 / 13 candidates | no: no candidate, hold-outs<br>243 eligible; 0 / 0 candidates | no: no plateau, hold-outs<br>214 eligible; 1 / 9 candidates | no: no plateau, hold-outs<br>173 eligible; 0 / 2 candidates |
| GVLiveV2 | no: no plateau, hold-outs<br>205 eligible; 8 / 2 candidates | no: no plateau, hold-outs<br>172 eligible; 1 / 3 candidates | no: hold-outs<br>40 eligible (a); 6 / 0 candidates | no: no plateau, hold-outs<br>219 eligible; 0 / 1 candidates | no: no plateau, hold-outs<br>135 eligible; 5 / 0 candidates | no: no candidate, hold-outs<br>6 eligible (a); 0 / 0 candidates |
| FlashGold Direction Strategy | no: no candidate, hold-outs<br>260 eligible; 0 / 0 candidates | no: no candidate, hold-outs<br>238 eligible; 0 / 0 candidates | no: hold-outs<br>226 eligible; 2 / 10 candidates | no: no candidate, hold-outs<br>266 eligible; 0 / 0 candidates | no: no plateau, hold-outs<br>248 eligible; 1 / 0 candidates | no: no plateau, hold-outs<br>237 eligible; 4 / 6 candidates |
| AMVI Full MTF | no: no plateau, hold-outs<br>213 eligible; 0 / 2 candidates | **pass** (C2 fails)<br>194 eligible; 18 / 33 candidates | no: hold-outs<br>133 eligible; 7 / 31 candidates | no: hold-outs<br>186 eligible; 12 / 16 candidates | no: no plateau, hold-outs<br>143 eligible; 2 / 0 candidates | no: no candidate, hold-outs<br>0 eligible (a); 0 / 0 candidates |
| FlashGold v5 (BTCUSD) | no: no candidate, hold-outs<br>206 eligible; 0 / 0 candidates | no: no plateau, hold-outs<br>178 eligible; 3 / 0 candidates | no: no plateau, hold-outs<br>114 eligible; 6 / 0 candidates | no: no plateau, hold-outs<br>187 eligible; 4 / 6 candidates | no: no plateau, hold-outs<br>134 eligible; 12 / 5 candidates | no: no candidate, hold-outs<br>6 eligible (a); 0 / 0 candidates |
| Triple RSI Pullback | no: no plateau, hold-outs<br>140 eligible; 22 / 0 candidates | no: no candidate, hold-outs<br>52 eligible (a); 0 / 0 candidates | no: no candidate, hold-outs<br>0 eligible (a); 0 / 0 candidates | no: no plateau, hold-outs<br>116 eligible; 12 / 0 candidates | no: no candidate, hold-outs<br>0 eligible (a); 0 / 0 candidates | no: no candidate, hold-outs<br>0 eligible (a); 0 / 0 candidates |

Totals: 47 of the 60 cells had enough eligible settings for the hold-outs; 45 had at least one candidate; 10 had a pick (steps 1-3 passed); 1 passed rule C; 0 passed C2. The forward hold-out passed in 1 of the 47 cells and the reverse hold-out in 2, none of them gold; a 5 % test on 47 cells expects 2.35 passes (the chance of at least 1 forward pass is 0.91, of at least 2 reverse passes 0.69). With the audit's no-edge pass rate of 2 % to 19 % per cell, the chance of at least one rule-C pass in 47 cells is 0.61 at 2 % and 0.91 at 5 %. The whole grid is what no edge predicts.

## Value added over "filter off"

Consistent settings per cell (beat the filter-off control of the same direction in both halves, positive in both halves, 30+ trades in each), normal / inverted, out of the 147 distinct filter settings (294 for the three strategies with the blocked-close switch, counted with it on and off). FlashGold Direction Strategy and AMVI have no filter-off trades, so their counts mean "positive in both halves".

| Strategy | BTC 15m | BTC 1h | BTC 4h | gold 15m | gold 1h | gold 4h |
|---|---|---|---|---|---|---|
| XPW v2.8 trailing TP | 22 / 13 of 294 | 13 / 24 of 294 | 14 / 6 of 294 | 10 / 6 of 294 | 5 / 15 of 294 | 20 / 6 of 294 |
| XPW v2.8 S2 / S3 exits | 5 / 11 of 147 | 10 / 27 of 147 | 8 / 7 of 147 | 0 / 2 of 147 | 2 / 2 of 147 | 1 / 6 of 147 |
| ApexForge Flow Resonance | 60 / 11 of 294 | 8 / 0 of 294 | 0 / 0 of 294 | 5 / 27 of 294 | 0 / 0 of 294 | 0 / 0 of 294 |
| HRD Full Divergence v1.03 | 6 / 5 of 294 | 12 / 14 of 294 | 5 / 0 of 294 | 0 / 2 of 294 | 45 / 0 of 294 | 0 / 0 of 294 |
| DannyPhantomFX V10.21.1 | 0 / 3 of 147 | 2 / 0 of 147 | 17 / 10 of 147 | 0 / 0 of 147 | 1 / 11 of 147 | 0 / 0 of 147 |
| GVLiveV2 | 9 / 2 of 147 | 1 / 5 of 147 | 0 / 0 of 147 | 0 / 1 of 147 | 10 / 0 of 147 | 0 / 0 of 147 |
| FlashGold Direction Strategy | 0 / 0 of 147 | 0 / 0 of 147 | 2 / 10 of 147 | 0 / 0 of 147 | 1 / 0 of 147 | 4 / 8 of 147 |
| AMVI Full MTF | 0 / 2 of 147 | 26 / 43 of 147 | 10 / 45 of 147 | 16 / 19 of 147 | 3 / 0 of 147 | 0 / 0 of 147 |
| FlashGold v5 (BTCUSD) | 0 / 0 of 147 | 3 / 0 of 147 | 7 / 0 of 147 | 4 / 7 of 147 | 12 / 5 of 147 | 0 / 0 of 147 |
| Triple RSI Pullback | 41 / 0 of 147 | 0 / 0 of 147 | 0 / 0 of 147 | 13 / 0 of 147 | 0 / 0 of 147 | 0 / 0 of 147 |

Over the whole grid: 433 consistent settings in the normal direction and 355 in the inverted direction, of 11,466 setting-rows per direction (4 % and 3 %); 37 cells have at least one in the normal direction, 31 in the inverted. Of the 11,466 pairs of twins (same setting, normal against inverted), 411 are consistent only normal, 333 only inverted, 22 both ways and 10,700 neither. The surplus of the normal direction is mostly Triple RSI (54 normal, 0 inverted, because its inverted side is shorts): without it the count is 357 against 333 (z 0.91, P 0.36, with rows treated as independent, which they are not). The two directions produce "consistent" settings about equally often.

## Which times help? The marginal tables and their nulls

How often each value of each time setting is "consistent", over all 10 strategies and 60 cells (11,466 setting-rows per direction); "cells where top" = the number of cells with any consistent setting in which that value has the strictly highest consistent share, of 37 (normal) or 31 (inverted). A value that helped would top many cells, not a few. The counts and the mean gains use the complete gold prices; the medians cannot be split by market and are those of the first version.

**Filter timeframe**

| Filter timeframe | rows (per dir) | consistent normal | share normal | median gain normal (mixed units, first version) | cells where top (normal) of 37 | consistent inverted | share inverted | median gain inverted (mixed units, first version) | cells where top (inverted) of 31 |
|---|---|---|---|---|---|---|---|---|---|
| 5 | 1638 | 62 | 4% | 0.54 | 2 | 41 | 3% | 0.41 | 2 |
| 15 | 1638 | 92 | 6% | 0.96 | 5 | 54 | 3% | 0.19 | 3 |
| 30 | 1638 | 109 | 7% | 0.88 | 8 | 41 | 3% | 0.43 | 4 |
| 60 | 1638 | 33 | 2% | 1.16 | 3 | 52 | 3% | 0.56 | 2 |
| 120 | 1638 | 41 | 3% | 0.69 | 4 | 51 | 3% | 0.61 | 3 |
| 240 | 1638 | 48 | 3% | 1.02 | 3 | 75 | 5% | 0.79 | 7 |
| D | 1638 | 48 | 3% | 1.13 | 9 | 41 | 3% | 0.67 | 4 |

**Zones**

| Zones | rows (per dir) | consistent normal | share normal | median gain normal (mixed units, first version) | cells where top (normal) of 37 | consistent inverted | share inverted | median gain inverted (mixed units, first version) | cells where top (inverted) of 31 |
|---|---|---|---|---|---|---|---|---|---|
| follow | 3822 | 176 | 5% | 0.90 | 12 | 134 | 4% | 0.53 | 6 |
| default | 3822 | 126 | 3% | 0.87 | 13 | 115 | 3% | 0.47 | 6 |
| off | 3822 | 131 | 3% | 0.92 | 9 | 106 | 3% | 0.50 | 9 |

**Permission lasts**

| Permission lasts | rows (per dir) | consistent normal | share normal | median gain normal (mixed units, first version) | cells where top (normal) of 37 | consistent inverted | share inverted | median gain inverted (mixed units, first version) | cells where top (inverted) of 31 |
|---|---|---|---|---|---|---|---|---|---|
| Until next signal | 1638 | 58 | 4% | 0.70 | 1 | 50 | 3% | 0.32 | 0 |
| Minutes 60 | 1638 | 54 | 3% | 1.03 | 1 | 42 | 3% | 0.55 | 1 |
| Minutes 240 | 1638 | 62 | 4% | 0.81 | 1 | 53 | 3% | 0.50 | 2 |
| Minutes 1440 | 1638 | 66 | 4% | 0.73 | 2 | 57 | 3% | 0.47 | 4 |
| Candles 1 | 1638 | 63 | 4% | 1.20 | 5 | 44 | 3% | 0.69 | 5 |
| Candles 3 | 1638 | 66 | 4% | 1.03 | 7 | 65 | 4% | 0.58 | 5 |
| Candles 10 | 1638 | 64 | 4% | 0.79 | 4 | 44 | 3% | 0.45 | 1 |

The same, for the seven strategies with a real filter-off control (XPW both files, ApexForge, HRD, DannyPhantomFX, GVLiveV2, Triple RSI; 8,820 rows per direction), with the mean and median gain over the filter-off control in percent:

**Filter timeframe**

| Filter timeframe | rows (per dir) | consistent normal | share normal | mean gain normal | median gain normal (first version) | consistent inverted | share inverted | mean gain inverted | median gain inverted (first version) |
|---|---|---|---|---|---|---|---|---|---|
| 5 | 1260 | 49 | 4% | 7.19 | 0.86 | 22 | 2% | 6.11 | 0.63 |
| 15 | 1260 | 68 | 5% | 8.23 | 1.34 | 43 | 3% | 6.01 | 0.63 |
| 30 | 1260 | 87 | 7% | 7.71 | 1.44 | 12 | 1% | 5.92 | 0.81 |
| 60 | 1260 | 30 | 2% | 6.80 | 1.58 | 26 | 2% | 7.80 | 0.79 |
| 120 | 1260 | 39 | 3% | 7.57 | 1.12 | 39 | 3% | 8.52 | 1.25 |
| 240 | 1260 | 37 | 3% | 8.92 | 1.64 | 53 | 4% | 7.93 | 1.09 |
| D | 1260 | 35 | 3% | 10.58 | 2.17 | 21 | 2% | 9.53 | 1.24 |

**Zones**

| Zones | rows (per dir) | consistent normal | share normal | mean gain normal | median gain normal (first version) | consistent inverted | share inverted | mean gain inverted | median gain inverted (first version) |
|---|---|---|---|---|---|---|---|---|---|
| follow | 2940 | 141 | 5% | 8.15 | 1.32 | 87 | 3% | 7.55 | 0.88 |
| default | 2940 | 100 | 3% | 8.52 | 1.30 | 74 | 3% | 7.30 | 0.84 |
| off | 2940 | 104 | 4% | 7.77 | 1.35 | 55 | 2% | 7.36 | 0.85 |

**Permission lasts**

| Permission lasts | rows (per dir) | consistent normal | share normal | mean gain normal | median gain normal (first version) | consistent inverted | share inverted | mean gain inverted | median gain inverted (first version) |
|---|---|---|---|---|---|---|---|---|---|
| Until next signal | 1260 | 43 | 3% | 6.18 | 1.09 | 22 | 2% | 5.68 | 0.70 |
| Minutes 60 | 1260 | 48 | 4% | 9.76 | 1.40 | 34 | 3% | 8.49 | 0.88 |
| Minutes 240 | 1260 | 50 | 4% | 8.19 | 1.29 | 37 | 3% | 7.45 | 0.85 |
| Minutes 1440 | 1260 | 46 | 4% | 6.81 | 1.15 | 32 | 3% | 6.50 | 0.79 |
| Candles 1 | 1260 | 57 | 5% | 10.80 | 1.82 | 39 | 3% | 9.66 | 1.03 |
| Candles 3 | 1260 | 51 | 4% | 8.61 | 1.40 | 36 | 3% | 7.92 | 0.99 |
| Candles 10 | 1260 | 50 | 4% | 6.66 | 1.20 | 16 | 1% | 6.10 | 0.77 |

**Nulls and what they say.**

- *Inverted direction.* Every value is "consistent" about as often with the orders flipped as normal (3 % against 4 %), and the mean gain over the control is alike (8.1 % normal, 7.4 % inverted in the percent-units table). The filter timeframe that tops most cells in the normal direction is daily (9 of 37) and 30 minutes (8 of 37); in the inverted direction it is 240 minutes (7 of 31). If the tops were spread by chance over 7 values, the most-topped value would reach 9 or more of 37 cells 41 % of the time and 8 or more 68 % of the time.
- *Label permutation (added, labelled; not the spec's day-flip null, which would have needed every trade of all 45,984 rows).* Within each strategy x cell x blocked-close block, the values of one dimension are shuffled among its rows; the spread of consistent shares across the values of that dimension is compared with the shuffled spread (first version, Bitcoin and gold together):

| dimension | normal: observed range | null median | null q95 | P(null >= obs) | inverted: observed range | null q95 | P(null >= obs) | reps |
|---|---|---|---|---|---|---|---|---|
| Filter timeframe | 0.040 | 0.012 | 0.018 | 0.000 | 0.036 | 0.017 | 0.000 | 2000 |
| Zones | 0.013 | 0.004 | 0.010 | 0.004 | 0.008 | 0.009 | 0.098 | 2000 |
| Permission lasts (duration) | 0.010 | 0.012 | 0.018 | 0.723 | 0.014 | 0.017 | 0.155 | 2000 |
| Permission kind (until / minutes / candles) | 0.005 | 0.005 | 0.011 | 0.468 | 0.003 | 0.010 | 0.803 | 2000 |
| Permission length | 0.010 | 0.010 | 0.018 | 0.639 | 0.014 | 0.016 | 0.117 | 2000 |

The filter-timeframe spread is real but structural, and it is just as large in the inverted direction: changing the filter timeframe changes how many candles are permitted and therefore which settings reach 30 trades per half at all. The zone and duration dimensions are flat. Rows inside a cell are correlated, so this reference understates the null spread; the "cells where top" counts are the honest breadth measure. On gold alone with the complete prices less is left: in the normal direction the spread over the filter timeframes is what shuffling gives (0.020, P 0.15), in the inverted direction it is larger (0.023, P 0.007), and zones and durations are flat in both.
- *"Daily helps" is "trades least where the strategy loses".* The daily filter permits about 13 % of the candles on Bitcoin and 16 % on gold, against 28 % for the other values, and takes about 205 trades against 514 on average. Its advantage over the other values is strongly tied to how badly the strategy does with the filter off (correlation -0.77 across the 120 blocks with a control in the first version, -0.87 across the 60 gold blocks with the complete prices): where the filter-off control loses, daily is ahead by about +3.3 points on average (88 of 105 blocks); where the control wins, daily is behind by about -2.0 (ahead in 2 of 15 blocks). A setting that mostly trades less is ahead wherever the strategy loses, and that is not timing.
- *The per-strategy tables show no common value.* The consistent share by filter timeframe, normal (inverted in brackets), first version, Bitcoin and gold together:

| Strategy | consistent / rows | filter 5 | filter 15 | filter 30 | filter 60 | filter 120 | filter 240 | filter D |
|---|---|---|---|---|---|---|---|---|
| XPW v2.8 trailing TP | 79 / 1764 | 3% (1%) | 1% (2%) | 4% (1%) | 2% (1%) | 5% (2%) | 6% (13%) | 10% (2%) |
| XPW v2.8 S2 / S3 exits | 29 / 882 | 2% (7%) | 2% (14%) | 6% (2%) | 0% (1%) | 7% (6%) | 3% (3%) | 3% (3%) |
| ApexForge Flow Resonance | 75 / 1764 | 5% (4%) | 3% (3%) | 11% (0%) | 3% (4%) | 2% (1%) | 3% (1%) | 3% (0%) |
| HRD Full Divergence v1.03 | 46 / 1764 | 2% (2%) | 4% (2%) | 9% (0%) | 2% (0%) | 0% (4%) | 2% (3%) | 0% (1%) |
| DannyPhantomFX V10.21.1 | 19 / 882 | 5% (4%) | 0% (4%) | 2% (0%) | 6% (3%) | 0% (3%) | 0% (4%) | 2% (2%) |
| GVLiveV2 | 20 / 882 | 3% (4%) | 5% (1%) | 1% (0%) | 5% (0%) | 2% (1%) | 0% (2%) | 1% (1%) |
| FlashGold Direction Strategy | 6 / 882 | 0% (0%) | 0% (0%) | 0% (0%) | 0% (2%) | 2% (3%) | 0% (7%) | 3% (8%) |
| AMVI Full MTF | 40 / 882 | 3% (15%) | 15% (3%) | 6% (16%) | 1% (16%) | 0% (4%) | 3% (16%) | 3% (7%) |
| FlashGold v5 (BTCUSD) | 33 / 882 | 6% (0%) | 0% (2%) | 10% (2%) | 2% (3%) | 0% (5%) | 2% (2%) | 6% (0%) |
| Triple RSI Pullback | 53 / 882 | 8% (0%) | 17% (0%) | 6% (0%) | 3% (0%) | 5% (0%) | 2% (0%) | 2% (0%) |

The same for gold alone, with the complete prices:

| Strategy | consistent / rows | filter 5 | filter 15 | filter 30 | filter 60 | filter 120 | filter 240 | filter D |
|---|---|---|---|---|---|---|---|---|
| XPW v2.8 trailing TP | 35 / 882 | 1% (0%) | 0% (2%) | 0% (2%) | 0% (0%) | 13% (6%) | 2% (10%) | 13% (3%) |
| XPW v2.8 S2 / S3 exits | 3 / 441 | 0% (0%) | 0% (0%) | 0% (2%) | 0% (0%) | 2% (0%) | 0% (10%) | 3% (5%) |
| ApexForge Flow Resonance | 5 / 882 | 0% (2%) | 1% (6%) | 2% (3%) | 0% (9%) | 0% (0%) | 2% (1%) | 0% (0%) |
| HRD Full Divergence v1.03 | 45 / 882 | 0% (0%) | 18% (0%) | 16% (2%) | 0% (0%) | 0% (0%) | 0% (0%) | 2% (0%) |
| DannyPhantomFX V10.21.1 | 1 / 441 | 0% (2%) | 0% (0%) | 0% (0%) | 0% (0%) | 0% (11%) | 0% (5%) | 2% (0%) |
| GVLiveV2 | 10 / 441 | 10% (0%) | 0% (0%) | 0% (0%) | 6% (0%) | 0% (2%) | 0% (0%) | 0% (0%) |
| FlashGold Direction Strategy | 5 / 441 | 0% (0%) | 2% (0%) | 2% (0%) | 0% (6%) | 0% (6%) | 0% (0%) | 5% (0%) |
| AMVI Full MTF | 19 / 441 | 10% (0%) | 0% (11%) | 0% (19%) | 3% (0%) | 0% (0%) | 17% (0%) | 0% (0%) |
| FlashGold v5 (BTCUSD) | 16 / 441 | 5% (2%) | 6% (5%) | 10% (0%) | 0% (3%) | 0% (5%) | 0% (3%) | 5% (2%) |
| Triple RSI Pullback | 13 / 441 | 5% (0%) | 0% (0%) | 0% (0%) | 11% (0%) | 5% (0%) | 0% (0%) | 0% (0%) |

and by cell (pair x chart timeframe, all strategies; gold with the complete prices):

| Cell | filter 5 | filter 15 | filter 30 | filter 60 | filter 120 | filter 240 | filter D |
|---|---|---|---|---|---|---|---|
| BTC 15m | 8% (1%) | 13% (0%) | 12% (1%) | 4% (3%) | 4% (4%) | 7% (4%) | 4% (4%) |
| BTC 1h | 2% (9%) | 7% (9%) | 9% (2%) | 0% (5%) | 2% (5%) | 4% (11%) | 3% (0%) |
| BTC 4h | 5% (4%) | 3% (4%) | 9% (4%) | 3% (5%) | 1% (1%) | 2% (3%) | 0% (7%) |
| gold 15m | 4% (1%) | 0% (6%) | 1% (7%) | 3% (5%) | 1% (2%) | 5% (0%) | 3% (3%) |
| gold 1h | 3% (0%) | 10% (1%) | 9% (1%) | 2% (0%) | 1% (5%) | 0% (4%) | 4% (0%) |
| gold 4h | 0% (0%) | 0% (0%) | 0% (0%) | 0% (1%) | 5% (1%) | 0% (4%) | 3% (0%) |

The "Check price on" setting carries no information at all in this search (Tick and Candle close are the same code path on closed candles, see above), so its marginal table is identical by construction and is not shown.

## The one pass, and what the sceptics found

**AMVI Full MTF, BTC 1h: filter timeframe 15 minutes, zones off, permission lasts 1 candle, check on Tick, normal direction.** In sample: +2.56 % / +2.24 % in the two halves, 151 trades (78 / 73), net +4.86 %, profit factor 1.55; 7 neighbours with a mean worst half of +0.82 % and 57 % positive; it beats its flipped twin (-0.73 % / -2.15 %); stressed costs +2.32 % / +2.01 %; TradingView's own path and costs +2.25 % / +1.94 %; both hold-outs passed. C2 fails: the setting chosen on the first half alone (filter 60 minutes, zones off, 60 minutes) makes +3.71 % there and -0.63 % on the second half. AMVI takes no trade with the filter off, so "value added" is the setting's own result.

What the statistics sceptic found:

- The pass is a 1-in-47 event at a 5 % gate (above). In its own cell it is the best worst-half of 194 eligible settings (rank 1, z 2.21 against the pool); the permutation null of that block puts the best worst-half at 2.79 % at its 95th percentile, above the observed 2.24 % (P 0.42). The best of 147 noisy settings in a cell where 45 % of normal settings are positive in the first half looks exactly like this.
- The forward hold-out passed with 24 of 40 settings positive = 0.600, exactly the threshold: removing any one positive setting fails it (23 of 39 = 0.59). 16 of those 24 are inverted-direction settings. Restricting the pool to the pick's own (normal) direction, 97 settings, both hold-outs FAIL (forward: 45 % positive, mean +0.05 %; reverse: 57.5 % positive); restricted to the inverted direction, both PASS. The evidence that carried the pick belongs to the opposite direction.
- In the same cell the file-default filter setting is -2.16 % / -2.65 % normal and +1.81 % / +1.80 % inverted; there are 43 inverted consistent settings against 26 normal; by filter timeframe the normal direction is consistent only at 15 minutes (16 of 21 settings) and the inverted direction at 5, 60 and 240 minutes (12, 10 and 13 of 21). Two contradictory "edges" in one cell. Along the searched dimension the pick is a spike: its filter-timeframe neighbours at 1 candle are 5 minutes -0.03 % / +1.91 % and 30 minutes +2.33 % / -0.16 % (mean worst half -0.06 %, none positive); the positive neighbours are the zone and duration variants of the same 15-minute filter.
- Per trade: mean +0.032 %, standard deviation 0.179 %, t 2.17 on 151 trades; 19 of 25 months positive, the best month 19 % of the net.
- The same filter family (15 minutes, zones off, 1 candle) makes money on gold 15m in the INVERTED direction only (+0.09 % / +0.21 %; the normal twin there -0.43 % / -0.09 %), wins inverted on BTC 4h (+0.53 % / +1.57 %) and loses both ways on BTC 15m (-3.08 % / -4.03 % normal, -2.60 % / +2.34 % inverted).
- Out of time (Binance, 162-day window because of AMVI's warm-up): 44 trades, -0.41 % / +0.49 %, t 0.06; the flipped twin +1.23 % / -1.20 %; 6 neighbours with a mean worst half of -0.22 % (2 of 6 positive). The power of that test to confirm the in-sample effect is 0.32; 198 trades would be needed for 80 %.

What the mechanics sceptic found:

- A permission of "1 candle" at a 15-minute filter on a 1-hour chart is open only when the filter's burst fired in the LAST 15-minute candle of the hour: 6,664 of the 29,576 filter signals in the window (22.5 %) are ever visible at a 1-hour close; 14,310 are superseded inside the hour. The Pine maps its answer onto the chart this way too (this is faithful, not a replica bug), but it means that which quarter of the hour the burst happened in decides the trade. That has no economic content.
- The strategy side is not the weak point: with the strategy's own inputs moved one step (high-volume threshold 60 or 80, confluence 2, stop multiple 1.0 or 2.5, volume exit off) 5 of 6 variants still hold both halves (threshold 80 does not: +0.04 % / -0.09 % on 26 / 19 trades).
- Both sceptics' verdict: **refuted.** What would change their mind: both hold-outs passing within the normal direction, and an out-of-time run of 200+ trades with both halves positive and above its twin.

## The best setting of every cell

For every cell with at least one consistent setting, the consistent setting with the best worst half, in either direction, reported even though it failed rule C. "Neighbours" = the settings one step away in one dimension (count, mean worst half, share positive in both halves): a best whose neighbours lose is a spike. "Binance 2023-24" = the same setting on the out-of-time year, with the filter-off control of the same strategy and direction beside it. "P_best" = the chance, under the statistics sceptic's within-block permutation null, that the best worst-half of the block is at least as good as the observed one (that null understates the spread, so a small value is not evidence for, but a large value is decisive against). Units percent; FlashGold v5 in R.

| Strategy | Cell | Setting | Halves % | Trades (h1 / h2) | Neighbours: n, mean worst half, share positive | Stressed costs halves | Binance 2023-24 halves (trades) | Filter off on Binance | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| XPW v2.8 trailing TP | BTC 15m | filter 5 min, zones follow, 1 candle, normal, blocked close off | +0.31 / +0.37 | 682 / 591 | 7, -2.14, 0% | -1.73 / -1.39 | +2.76 / +1.39 (498) | +19.88 / +15.02 (5107) | best in sample, failed rule C; P_best 0.29 |
| XPW v2.8 trailing TP | BTC 1h | filter 2 h, zones follow, 240 minutes, inverted, blocked close off | +0.35 / +0.34 | 398 / 327 | 9, -0.74, 11% | -0.85 / -0.65 | +1.21 / +1.53 (384) | +8.22 / +5.57 (1957) | best in sample, failed rule C; P_best 0.05 |
| XPW v2.8 trailing TP | BTC 4h | filter daily, zones default, until next signal, inverted, blocked close off | +0.14 / +0.28 | 190 / 204 | 9, -0.01, 33% | -0.43 / -0.34 | +0.95 / +0.48 (211) | +2.48 / +1.57 (584) | best in sample, failed rule C; P_best 0.79 |
| XPW v2.8 trailing TP | gold 15m | filter daily, zones default, 3 candles, normal, blocked close off | +1.42 / +2.44 | 323 / 192 | 8, -3.28, 25% | +0.84 / +2.11 | +2.59 / +2.06 (486) | +19.88 / +15.02 (5107) | best in sample, failed rule C; P_best 0.12 |
| XPW v2.8 trailing TP | gold 1h | filter daily, zones default, 3 candles, normal, blocked close off | +1.40 / +0.89 | 130 / 67 | 8, -1.66, 25% | +1.17 / +0.78 | +1.06 / +1.24 (227) | +7.19 / +5.85 (1957) | best in sample, failed rule C; P_best 0.18 |
| XPW v2.8 trailing TP | gold 4h | filter daily, zones follow, 10 candles, normal, blocked close off | +0.50 / +0.58 | 87 / 88 | 7, -0.57, 43% | +0.34 / +0.43 | +0.41 / +0.45 (86) | +2.24 / +2.01 (584) | best in sample, failed rule C; P_best 0.13 |
| XPW v2.8 S2 / S3 exits | BTC 15m | filter daily, zones off, 1440 minutes, inverted | +11.47 / +11.38 | 547 / 508 | 6, -54.14, 33% | -5.45 / -0.07 | -9.97 / -10.81 (523) (from 2023-11-04) | -24.43 / -56.93 (5055) | best in sample, failed rule C; P_best 0.07 |
| XPW v2.8 S2 / S3 exits | BTC 1h | filter 15 min, zones off, until next signal, inverted | +27.89 / +16.90 | 781 / 725 | 9, -8.15, 44% | +3.85 / +0.31 | +2.68 / -11.49 (674) (from 2023-11-04) | -0.21 / +5.41 (1937) | best in sample, failed rule C; P_best 0.97 |
| XPW v2.8 S2 / S3 exits | BTC 4h | filter 5 min, zones follow, 60 minutes, inverted | +49.65 / +50.83 | 241 / 248 | 5, +3.45, 60% | +42.30 / +45.23 | -6.65 / -16.95 (203) (from 2023-11-04) | -12.59 / -20.92 (581) | best in sample, failed rule C; P_best 0.02 |
| XPW v2.8 S2 / S3 exits | gold 15m | filter daily, zones off, 240 minutes, inverted | +0.03 / +0.03 | 67 / 61 | 7, -0.18, 14% | +0.01 / +0.01 | -1.30 / -7.01 (139) (from 2023-11-04) | -24.43 / -56.93 (5055) | best in sample, failed rule C; P_best 0.01 |
| XPW v2.8 S2 / S3 exits | gold 1h | filter daily, zones default, 1440 minutes, normal | +0.02 / +0.04 | 68 / 41 | 6, -0.19, 0% | +0.01 / +0.03 | +7.72 / -24.64 (131) (from 2023-11-04) | -25.42 / -87.73 (1937) | best in sample, failed rule C; P_best 0.17 |
| XPW v2.8 S2 / S3 exits | gold 4h | filter 4 h, zones follow, until next signal, inverted | +0.10 / +0.05 | 140 / 122 | 10, -0.06, 20% | +0.07 / +0.02 | -3.65 / +13.32 (267) (from 2023-11-04) | -12.59 / -20.92 (581) | best in sample, failed rule C; P_best 0.46 |
| ApexForge Flow Resonance | BTC 15m | filter 1 h, zones follow, 60 minutes, inverted, blocked close off | +0.27 / +0.43 | 142 / 118 | 7, -0.10, 29% | +0.23 / +0.40 | +0.06 / +0.31 (50) | -0.29 / +0.06 (269) | best in sample, failed rule C; P_best 0.33 |
| ApexForge Flow Resonance | BTC 1h | filter 15 min, zones default, 10 candles, normal, blocked close off | +0.09 / +0.07 | 37 / 33 | 8, -0.07, 25% | +0.08 / +0.06 | +0.07 / -0.29 (29) | +0.01 / -0.32 (52) | best in sample, failed rule C; P_best 0.05 |
| ApexForge Flow Resonance | gold 15m | filter 4 h, zones follow, 1440 minutes, normal, blocked close off | +0.13 / +0.06 | 45 / 56 | 8, -0.07, 0% | +0.13 / +0.05 | +0.49 / +0.02 (77) | +0.60 / -0.16 (273) | best in sample, failed rule C; P_best 0.14 |
| HRD Full Divergence v1.03 | BTC 15m | filter 4 h, zones follow, 1440 minutes, normal, blocked close on | +2.43 / +1.67 | 298 / 312 | 8, -5.85, 12% | -2.05 / -2.98 | +5.73 / +8.13 (289) | -11.68 / -5.68 (1172) | best in sample, failed rule C; P_best 0.40 |
| HRD Full Divergence v1.03 | BTC 1h | filter 15 min, zones off, 3 candles, inverted, blocked close on | +3.29 / +3.14 | 83 / 71 | 9, -2.19, 33% | +2.01 / +2.04 | -9.09 / -5.40 (83) | -14.79 / -4.45 (357) | best in sample, failed rule C; P_best 0.28 |
| HRD Full Divergence v1.03 | BTC 4h | filter 15 min, zones follow, 10 candles, normal, blocked close off | +5.13 / +6.23 | 39 / 31 | 8, -2.81, 25% | +4.52 / +5.74 | +1.86 / -1.86 (45) | -1.63 / +1.14 (114) | best in sample, failed rule C; P_best 0.19 |
| HRD Full Divergence v1.03 | gold 15m | filter 30 min, zones off, 1 candle, inverted, blocked close on | +0.36 / +0.11 | 49 / 49 | 8, -1.82, 12% | -0.08 / -0.30 | -1.75 / -7.17 (64) | -10.86 / -16.09 (1171) | best in sample, failed rule C; P_best 0.44 |
| HRD Full Divergence v1.03 | gold 1h | filter 30 min, zones off, until next signal, normal, blocked close on | +2.39 / +1.75 | 62 / 58 | 11, +0.32, 73% | +1.83 / +1.25 | +4.26 / -1.79 (114) | +7.51 / -2.87 (355) | best in sample, failed rule C; P_best 0.29 |
| DannyPhantomFX V10.21.1 | BTC 15m | filter daily, zones default, 1440 minutes, inverted | +10.59 / +3.03 | 89 / 43 | 6, -12.82, 17% | +1.46 / -0.48 | -12.58 / +8.51 (89) | +113.60 / +41.00 (1376) | best in sample, failed rule C; P_best 0.53 |
| DannyPhantomFX V10.21.1 | BTC 1h | filter daily, zones follow, until next signal, normal | +15.55 / +5.90 | 145 / 159 | 9, -18.13, 11% | +8.99 / -0.85 | -11.74 / +16.47 (105) | -44.73 / -43.42 (653) | best in sample, failed rule C; P_best 0.04 |
| DannyPhantomFX V10.21.1 | BTC 4h | filter 5 min, zones default, 3 candles, normal | +23.74 / +9.45 | 72 / 55 | 7, -4.42, 29% | +21.93 / +8.13 | -4.65 / -5.63 (66) | -5.10 / -6.65 (179) | best in sample, failed rule C; P_best 0.74 |
| DannyPhantomFX V10.21.1 | gold 1h | filter 2 h, zones follow, 10 candles, inverted | +13.67 / +12.57 | 123 / 147 | 7, -11.63, 29% | +4.02 / +0.45 | -6.00 / -4.70 (275) | +29.27 / +34.94 (490) | best in sample, failed rule C; P_best 0.94 |
| GVLiveV2 | BTC 15m | filter 5 min, zones default, 10 candles, normal | +85.38 / +14.65 | 513 / 463 | 6, -30.86, 0% | -2.17 / -39.32 | -26.51 / +76.08 (434) | +17.25 / +104.30 (1075) | best in sample, failed rule C; P_best 0.65 |
| GVLiveV2 | BTC 1h | filter 5 min, zones follow, 10 candles, inverted | +24.73 / +10.06 | 94 / 90 | 6, -14.96, 17% | +18.39 / +5.34 | -3.72 / -14.62 (82) | +0.72 / -19.58 (359) | best in sample, failed rule C; P_best 0.65 |
| GVLiveV2 | gold 15m | filter 2 h, zones off, 60 minutes, inverted | +1.50 / +7.55 | 95 / 85 | 7, -40.58, 0% | -12.83 / -6.52 | -36.73 / -1.59 (203) | -67.01 / -46.55 (998) | best in sample, failed rule C; P_best 0.16 |
| GVLiveV2 | gold 1h | filter 1 h, zones follow, until next signal, normal | +20.11 / +9.09 | 68 / 55 | 9, -5.60, 44% | +13.36 / +3.91 | -21.33 / +24.02 (130) | -16.38 / +51.08 (350) | best in sample, failed rule C; P_best 0.96 |
| FlashGold Direction Strategy | BTC 4h | filter daily, zones off, until next signal, inverted | +5.01 / +4.41 | 366 / 353 | 8, +0.83, 62% | +0.35 / +0.05 | -9.62 / +1.06 (361) | +0.00 / +0.00 (0) | best in sample, failed rule C; P_best 0.26 |
| FlashGold Direction Strategy | gold 1h | filter daily, zones default, 1440 minutes, normal | +1.52 / +1.12 | 88 / 48 | 6, -13.12, 0% | -2.24 / -0.94 | +8.11 / -0.58 (178) | +0.00 / +0.00 (0) | best in sample, failed rule C; P_best 0.01 |
| FlashGold Direction Strategy | gold 4h | filter 2 h, zones off, 1440 minutes, inverted | +4.69 / +6.71 | 389 / 397 | 7, -1.72, 29% | -4.17 / -2.72 | -12.56 / -11.47 (774) | +0.00 / +0.00 (0) | best in sample, failed rule C; P_best 0.54 |
| AMVI Full MTF | BTC 15m | filter 30 min, zones default, 1 candle, inverted | +0.72 / +0.72 | 74 / 79 | 7, -1.03, 14% | +0.50 / +0.48 | +0.15 / -0.15 (24) (162-day window) | +0.00 / +0.00 (0) | best in sample, failed rule C; P_best 0.30 |
| AMVI Full MTF | BTC 1h | filter 15 min, zones off, 1 candle, normal | +2.56 / +2.24 | 78 / 73 | 7, +0.82, 57% | +2.32 / +2.01 | -0.41 / +0.49 (44) (162-day window) | +0.00 / +0.00 (0) | passes rule C; P_best 0.42 |
| AMVI Full MTF | BTC 4h | filter daily, zones default, 10 candles, inverted | +3.42 / +2.63 | 67 / 44 | 6, +1.04, 67% | +3.21 / +2.49 | +0.03 / -0.85 (31) (162-day window) | +0.00 / +0.00 (0) | best in sample, failed rule C; P_best 0.57 |
| AMVI Full MTF | gold 15m | filter 30 min, zones off, 3 candles, inverted | +0.21 / +0.19 | 89 / 111 | 7, +0.02, 57% | +0.05 / +0.01 | -0.16 / +0.11 (142) (162-day window) | +0.00 / +0.00 (0) | best in sample, failed rule C; P_best 0.64 |
| AMVI Full MTF | gold 1h | filter 4 h, zones follow, 1440 minutes, normal | +0.62 / +0.06 | 40 / 40 | 7, -0.07, 0% | +0.55 / -0.00 | +0.13 / -0.56 (87) (162-day window) | +0.00 / +0.00 (0) | best in sample, failed rule C; P_best 0.85 |
| FlashGold v5 (BTCUSD) | BTC 1h | filter daily, zones default, 1440 minutes, normal | +40.99 / +57.40 (R) | 158 / 94 | 6, -225.89, 0% | -124.14 / -13.54 | +23.51 / +208.99 (161) | +261.55 / -7.92 (1281) | best in sample, failed rule C; P_best 0.65 |
| FlashGold v5 (BTCUSD) | BTC 4h | filter 30 min, zones follow, until next signal, normal | +86.82 / +104.04 (R) | 51 / 47 | 10, -36.84, 30% | +35.78 / +68.34 | +18.41 / -18.59 (56) | +143.26 / -5.35 (344) | best in sample, failed rule C; P_best 0.75 |
| FlashGold v5 (BTCUSD) | gold 15m | filter 2 h, zones off, 3 candles, inverted | +2.39 / +1.56 (R) | 284 / 287 | 8, -3.69, 0% | +0.31 / -0.55 | -566.83 / -760.06 (1752) | -2110.38 / -2843.70 (6090) | best in sample, failed rule C; P_best 0.55 |
| FlashGold v5 (BTCUSD) | gold 1h | filter 5 min, zones default, 10 candles, normal | +2.59 / +2.55 (R) | 56 / 50 | 6, -4.59, 17% | +2.18 / +2.18 | +94.56 / +18.04 (244) | +261.55 / -7.92 (1281) | best in sample, failed rule C; P_best 0.12 |
| Triple RSI Pullback | BTC 15m | filter 5 min, zones off, 1 candle, normal | +4.58 / +5.76 | 207 / 172 | 6, -3.30, 33% | -1.72 / +0.44 | +8.30 / +3.83 (178) | +13.10 / +8.28 (350) | best in sample, failed rule C; P_best 0.95 |
| Triple RSI Pullback | gold 15m | filter 1 h, zones off, 60 minutes, normal | +0.47 / +0.69 | 45 / 61 | 6, -0.56, 67% | -0.23 / -0.23 | +6.92 / +9.17 (103) | +13.10 / +8.28 (350) | best in sample, failed rule C; P_best 0.97 |

42 cells have a best; 20 of the 42 are in the inverted direction; in 36 of 42 the neighbours' mean worst half is negative (spikes). Only HRD gold 1h (+0.32), AMVI gold 15m (+0.02), XPW S2 / S3 BTC 4h (+3.45), FlashGold Direction BTC 4h (+0.83), AMVI BTC 1h (+0.82, the pass) and AMVI BTC 4h (+1.04) sit on a positive plateau; every one of those but the pass fails the hold-outs, and the pass fails C2. In the first version the two sceptics went through all 41 bests (and the 10 failed picks) one by one, with the nested picks, the TradingView path, stressed costs, every neighbour, the flipped twin and the Binance year: **every one refuted.** Their logs are listed in the code folder's README. The 19 gold rows above are new and did not get that review; every gold cell fails both hold-outs, 7 of the 19 lose at least one half under stressed costs, and none is "consistent" on the Binance year (positive and above its filter-off control in both halves).

**How much a few cents matter.** The 19 gold bests were run again on 24 price sets in which every minute is moved by a random amount (normal distribution, standard deviation $0.10; the two real sources used here differ by 5 cents on average). The settings were chosen on the unmoved prices, so some loss is expected; a real effect would still be there.

| Strategy | Cell | Halves % (as above) | First half, lowest to highest run | Second half, lowest to highest run | Both halves positive |
|---|---|---|---|---|---|
| XPW v2.8 trailing TP | gold 15m | +1.42 / +2.44 | -1.46 to +1.83 | +0.38 to +2.33 | 15 of 24 |
| XPW v2.8 trailing TP | gold 1h | +1.40 / +0.89 | +0.60 to +1.32 | -0.32 to +0.93 | 20 of 24 |
| XPW v2.8 trailing TP | gold 4h | +0.50 / +0.58 | +0.08 to +0.90 | -0.50 to +0.97 | 20 of 24 |
| XPW v2.8 S2 / S3 exits | gold 15m | +0.03 / +0.03 | -0.01 to +0.04 | -0.01 to +0.04 | 20 of 24 |
| XPW v2.8 S2 / S3 exits | gold 1h | +0.02 / +0.04 | -0.04 to +0.05 | +0.00 to +0.06 | 13 of 24 |
| XPW v2.8 S2 / S3 exits | gold 4h | +0.10 / +0.05 | -0.01 to +0.19 | -0.14 to +0.05 | 7 of 24 |
| ApexForge Flow Resonance | gold 15m | +0.13 / +0.06 | +0.02 to +0.20 | -0.02 to +0.12 | 23 of 24 |
| HRD Full Divergence v1.03 | gold 15m | +0.36 / +0.11 | -0.02 to +0.93 | -0.50 to +0.97 | 10 of 24 |
| HRD Full Divergence v1.03 | gold 1h | +2.39 / +1.75 | -0.58 to +2.64 | -0.64 to +2.64 | 19 of 24 |
| DannyPhantomFX V10.21.1 | gold 1h | +13.67 / +12.57 | -9.46 to +27.89 | -20.80 to +23.70 | 7 of 24 |
| GVLiveV2 | gold 15m | +1.50 / +7.55 | -28.05 to +9.05 | -19.25 to +36.54 | 0 of 24 |
| GVLiveV2 | gold 1h | +20.11 / +9.09 | -0.90 to +34.95 | -11.38 to +19.05 | 12 of 24 |
| FlashGold Direction Strategy | gold 1h | +1.52 / +1.12 | -4.18 to +2.66 | -1.89 to +2.94 | 4 of 24 |
| FlashGold Direction Strategy | gold 4h | +4.69 / +6.71 | -1.19 to +11.95 | -2.36 to +13.09 | 20 of 24 |
| AMVI Full MTF | gold 15m | +0.21 / +0.19 | -0.16 to +0.27 | -0.03 to +0.55 | 14 of 24 |
| AMVI Full MTF | gold 1h | +0.62 / +0.06 | +0.50 to +0.79 | -0.24 to +0.09 | 13 of 24 |
| FlashGold v5 (BTCUSD) | gold 15m | +2.39 / +1.56 (R) | -5.64 to +2.48 | -5.74 to +2.90 | 7 of 24 |
| FlashGold v5 (BTCUSD) | gold 1h | +2.59 / +2.55 (R) | -5.83 to +5.11 | -4.05 to +5.29 | 9 of 24 |
| Triple RSI Pullback | gold 15m | +0.47 / +0.69 | -1.37 to +1.38 | -0.58 to +2.14 | 16 of 24 |

None of the 19 stays positive in both halves in every run; 7 do so in fewer than half of the runs. Of the 18 gold bests of the first version, chosen on the prices without the hour, 10 do so in fewer than half of them.

Three settings of the first version deserve a word, because the Binance year looked good for a moment:

- **HRD BTC 15m** (filter 4 h, zones follow, 1440 minutes, normal, blocked close on) was positive in both Binance halves and above its filter-off control: +5.73 % / +8.13 % on 289 trades (the "consistent out of time" column). In sample it is a spike: +2.43 % / +1.67 % on 610 trades with a per-trade t of 0.51, its 5 largest trades are 1.91 times the whole net, its 8 neighbours average a worst half of -5.85 % (12 % positive), and it fails stressed costs in sample (-2.05 % / -2.98 %). On Binance it is 1 of 42 settings tried (the chance that the best of 42 reaches its t of 1.97 is 0.65; 13 of the 42 were positive in both halves against 10.5 expected from coin flips, P 0.23); "above the control" is automatic because HRD with the filter off loses -11.68 % / -5.68 % there; its Binance neighbours average a worst half of -0.93 % (4 of 8 positive), and its flipped twin makes -10.22 % / -10.25 %.
- **AMVI gold 15m** (filter 15 min, zones off, 1 candle, inverted) made +0.43 % / +0.44 % on 112 Binance trades (BTC, 162-day window): t 0.63, 41 % winning trades, median trade -0.05 %; the filter-off control takes no trade, so the comparison is empty; its neighbours average -0.18 %; its twin -1.37 % / -0.47 %. 1,771 trades would be needed for 80 % power. With the complete gold prices it is no longer the best of its cell: +0.09 % / +0.21 % there, and the new best (filter 30 min, zones off, 3 candles, inverted) made -0.16 % / +0.11 % on Binance.
- **FlashGold v5 gold 15m** (daily filter, zones follow, until the next signal) shows +204 R / +210 R on 1,579 Binance trades, but -85 R / -530 R under stressed costs and far below its own filter-off control (+393 R / -621 R): its trades are 5-minute noise around a stop smaller than a candle, as its calibration page already said. With the complete gold prices it makes nothing on gold either (-0.12 R / +0.05 R), and the new best of the cell loses -567 R / -760 R on Binance.

## Rule-C picks that failed

The cells where a pick existed (steps 1-3 passed) and then failed. Every one fails the hold-outs; XPW trailing TP BTC 4h also fails stressed costs.

| Strategy | Cell | Pick | Halves % | Trades | Neighbours n / mean worst half | Stressed halves | Failing steps |
|---|---|---|---|---|---|---|---|
| XPW v2.8 trailing TP | BTC 4h | filter 4 h, zones default, 3 candles, inverted, blocked close on | +0.20 / +0.16 | 337 | 8 / +0.08 | -0.33 / -0.32 | step 6 (stressed costs), step 4 (forward hold-out), step 4 (reverse hold-out) |
| XPW v2.8 S2 / S3 exits | BTC 4h | filter 5 min, zones follow, until next signal, inverted | +49.64 / +48.81 | 494 | 8 / +8.74 | +42.26 / +43.11 | step 4 (forward hold-out), step 4 (reverse hold-out) |
| ApexForge Flow Resonance | BTC 15m | filter 30 min, zones off, 10 candles, normal, blocked close off | +0.25 / +0.37 | 696 | 8 / +0.09 | +0.13 / +0.28 | step 4 (forward hold-out), step 4 (reverse hold-out) |
| ApexForge Flow Resonance | gold 15m | filter 15 min, zones follow, until next signal, inverted, blocked close off | +0.15 / +0.03 | 90 | 12 / +0.00 | +0.15 / +0.03 | step 4 (forward hold-out), step 4 (reverse hold-out) |
| HRD Full Divergence v1.03 | gold 1h | filter 30 min, zones off, until next signal, normal, blocked close on | +2.39 / +1.75 | 120 | 11 / +0.32 | +1.83 / +1.25 | step 4 (forward hold-out), step 4 (reverse hold-out) |
| GVLiveV2 | BTC 4h | filter 15 min, zones off, until next signal, normal | +4.34 / +7.57 | 70 | 8 / +1.10 | +3.63 / +6.53 | step 4 (forward hold-out), step 4 (reverse hold-out) |
| FlashGold Direction Strategy | BTC 4h | filter daily, zones off, until next signal, inverted | +5.01 / +4.41 | 719 | 8 / +0.83 | +0.35 / +0.05 | step 4 (forward hold-out), step 4 (reverse hold-out) |
| AMVI Full MTF | BTC 4h | filter daily, zones off, 10 candles, inverted | +2.35 / +3.25 | 126 | 6 / +1.59 | +2.14 / +3.07 | step 4 (forward hold-out), step 4 (reverse hold-out) |
| AMVI Full MTF | gold 15m | filter 30 min, zones off, 3 candles, inverted | +0.21 / +0.19 | 200 | 7 / +0.02 | +0.05 / +0.01 | step 4 (forward hold-out), step 4 (reverse hold-out) |

The XPW S2 / S3 BTC 4h pick (+49.64 % / +48.81 %, and its "60 minutes" variant +49.65 % / +50.83 %) is the largest number in this search and deserves a word: the whole inverted block of that cell is in the +50 % class, the filter-off control of the same direction makes +0.96 % in one half and +45.90 % in the other (the best setting's gain over it is +48.69 / +4.93 points), and the flipped twin of the best setting makes -70.42 % / -59.56 %; out of time the variant loses -6.65 % / -16.95 % on 203 trades against a control of -12.59 % / -20.92 %, and the pick fails both hold-outs. FlashGold Direction BTC 4h (+5.01 % / +4.41 % on 719 trades) survives stressed costs by +0.35 % / +0.05 % only and loses -9.62 % / +1.06 % out of time.

## Out of time: Binance 2023-24

The one pass and the best setting of every cell (42 distinct settings) were re-run on the Binance year at their own chart timeframe, on the 5-minute magnifier and on TradingView's path, with our costs and with stressed costs, each beside the filter-off control of the same strategy and direction. 32 of the 42 reached 30 trades in each half; 13 were positive in both halves on the 5-minute magnifier with our costs (11 also under stressed costs; 16 on TradingView's path); 1 was "consistent out of time" (positive in both halves, above the control in both, 30+ trades in each): HRD BTC 15m, discussed above. With 42 settings and a 5 % rate, the chance of 1 or more such results is 0.88. The full table (both paths, both cost models, the controls) is in the appendix below.

## What the sceptics found about the mechanics of these settings

- **A permission shorter than the chart candle is a clock-position sub-sample.** The filter's answer is mapped onto chart candles by the last filter candle that closed at or before the chart close (as the Pine does). "1 candle" at a 5-minute filter on a 15-minute chart sees only the signals that fired in the last 5 minutes of the quarter hour: Triple RSI BTC 15m 29,695 of 98,304 signals (30.2 %), gold 32.0 %; XPW BTC 15m 30.0 %; HRD BTC 1h at 3 candles 46.2 %, BTC 4h at 10 candles 24.2 %; DannyPhantomFX BTC 4h at a 5-minute filter and 3 candles 1,515 of 36,264 (4.2 %); GVLiveV2 BTC 1h 30.1 %; XPW S2 / S3 BTC 4h at "60 minutes" 4,301 of 56,203 (7.65 %: only the last hour of the 4-hour candle). Permissions that span the candle see most signals (ApexForge BTC 1h 72.6 %, HRD gold 1h 80.4 %). Which minute of the candle a burst happened in has no economic content.
- **The daily filter on gold is a weekday selection.** Every daily gold candle closes at 17:00 New York time (376 of 376 in the window). A "1440 minutes" permission runs on the wall clock across the weekend: on gold 1h, the 10 Friday signals of 57 are open for exactly 1 candle each, the signals of each other weekday for 207 to 343 candles together, so 18 % of the signals are dead. At a 4-hour filter with "240 minutes" on gold 15m, the 46 Friday-afternoon signals of 804 get 9.8 open candles against 15.0 for the others. Faithful to the Pine; not a duration.
- **Many "different" settings are the same trade set** (Tick = Candle close everywhere; "240 minutes" = "1440 minutes" = "10 candles" = "until the next signal" at a 15-minute filter; "1440 minutes" = "1 candle" at a daily filter on BTC; "follow" = "default" at 60 minutes). Rule C counts identical results once, so they do not inflate the neighbour counts.
- **A filter timeframe above the chart timeframe** reads the higher-timeframe candle only on the chart candle that closes at the same instant, never earlier, and zones above the filter timeframe use the previous closed candle: history and live agree by design in the replica and in the Pine (the Update 2 guard orders only at the confirmed close). Not verified on live data here.
- **TradingView's path against 1-minute fills.** For seven strategies the two paths give the same result to the cent, in sample and on Binance, because their exits are candle-close exits (HRD BTC 15m: 554 of 610 exits are time exits), so the coarser 5-minute magnifier on Binance changes nothing for them. It changes everything for XPW trailing TP (BTC 15m best +0.31 % / +0.37 % on 1-minute fills, +7.05 % / +6.02 % on TradingView's path: 1,265 of 1,273 exits are trail exits, the trail is 1-minute noise) and for FlashGold v5 (BTC 1h best +41 R / +57 R against +602 R / +267 R).

## Conclusion

The filter's time settings were never searched before on the strategies that carry it; now they have been, in every way the brief asked for. Nothing survives. Across 60 strategy-cells and 23,052 distinct results, one setting passed the fixed rule, about what chance predicts (0.9 passes expected at the audit's lowest no-edge rate of 2 %), and it fell to the first independent look: its pass rested on settings of the opposite direction, and it did nothing out of time. The settings that beat "filter off" in both halves are 4 % of the grid with the orders placed normally and 3 % with the orders flipped. No filter timeframe, zone setting or permission duration helps across strategies or across cells; the daily filter looks best most often only because it trades least, which is a gain wherever the strategy loses. The short permissions that look good in single cells trade a slice of the clock (which quarter of the hour a burst fired in), not a market condition. The one setting that passed the out-of-time check is one draw in 42. On gold, complete prices (the missing hour, and the bid instead of the ask) replaced 15 of the 18 best settings: that is what happens to a search that finds noise. The honest reading is the same as the calibration's: the direction filter's timing is not an edge on these strategies, and no setting from this search should be traded.

## Stage B

The brief's Stage B (sweep the filter's other knobs, band, "against", level mode and burst, around any surviving time setting, and add the 30-minute and 2-hour charts) was conditional on something surviving Stage A: a rule-C pass that the sceptics did not refute, or a time value that adds value consistently across the grid. Neither exists, so there is no Stage B. If the search were ever taken further, the two things worth doing first are not Stage B: replace "Candle close" (identical to Tick on history) by "Candle open", which does differ, and build the day-flip null the earlier audit used (it needs every trade of every row stored, which Stage A did not do). Both would be tests of the same hypothesis that has now failed on 60 cells, not a reason to expect a different answer.

## Where the code and the numbers are

- The code (runner, wrappers, tests, analysis, the Binance build script, the sceptics' scripts) with the run commands and the sha256 of the filter and strategy modules that produced the rows: [backtest_replicas/fgft/README.md](backtest_replicas/fgft/README.md); every interpretation and decision: [backtest_replicas/fgft/notes.md](backtest_replicas/fgft/notes.md).
- The strategy replicas and the selection rule: [backtest_replicas](backtest_replicas/README.md); the earlier calibration: [CALIBRATION_SUMMARY.md](CALIBRATION_SUMMARY.md); the results at the file defaults: [PERFORMANCE_BY_TIMEFRAME.md](PERFORMANCE_BY_TIMEFRAME.md).
- The gold recalculation, old and new prices side by side: [GOLD_COMPLETE_PRICES.md](GOLD_COMPLETE_PRICES.md).
- The outputs themselves (60 parquet files of rows, `fgft_summary.json`, `fgft_tables.md`, the rule-C JSON per strategy, the Binance run cache and the sceptics' logs) are in the work directory of the session, not in this repository (no data is kept here).

## Appendix: the Binance 2023-24 runs, every view

Every re-run on the out-of-time year: the 5-minute magnifier with our costs and with stressed costs, TradingView's own path with our costs, and the filter-off control of the same strategy, chart and direction. "Full year" = 2023-11-01 to 2024-11-17, halves split at 2024-05-10; the two shortened windows are explained under "The data". Units percent; FlashGold v5 in R.

| Strategy | Chart | Setting | From cell | Window | Trades | 5-min magnifier, our costs h1 / h2 | stressed costs h1 / h2 | TradingView path, our costs h1 / h2 | Filter off (magnifier, our costs) h1 / h2 (trades) |
|---|---|---|---|---|---|---|---|---|---|
| AMVI Full MTF | 1h | filter 15 min, zones off, 1 candle, normal | BTC 1h | 2024-06-08 to 2024-11-17 (162 days) | 44 | -0.41 / +0.49 | -0.49 / +0.43 | -0.41 / +0.49 | +0.00 / +0.00 (0) |
| XPW v2.8 trailing TP | 15m | filter 5 min, zones follow, 1 candle, normal, blocked close off | BTC 15m | full year | 498 | +2.76 / +1.39 | +2.04 / +0.59 | +4.64 / +3.37 | +19.88 / +15.02 (5107) |
| XPW v2.8 trailing TP | 1h | filter 2 h, zones follow, 240 minutes, inverted, blocked close off | BTC 1h | full year | 384 | +1.21 / +1.53 | +0.59 / +0.99 | +8.58 / +7.15 | +8.22 / +5.57 (1957) |
| XPW v2.8 trailing TP | 4h | filter daily, zones default, until next signal, inverted, blocked close off | BTC 4h | full year | 211 | +0.95 / +0.48 | +0.65 / +0.14 | +7.57 / +8.65 | +2.48 / +1.57 (584) |
| XPW v2.8 trailing TP | 15m | filter daily, zones default, 3 candles, normal, blocked close off | gold 15m | full year | 486 | +2.59 / +2.06 | +1.85 / +1.31 | +4.92 / +4.00 | +19.88 / +15.02 (5107) |
| XPW v2.8 trailing TP | 1h | filter daily, zones default, 3 candles, normal, blocked close off | gold 1h | full year | 227 | +1.06 / +1.24 | +0.75 / +0.86 | +4.72 / +5.50 | +7.19 / +5.85 (1957) |
| XPW v2.8 trailing TP | 4h | filter daily, zones follow, 10 candles, normal, blocked close off | gold 4h | full year | 86 | +0.41 / +0.45 | +0.33 / +0.28 | +3.61 / +4.94 | +2.24 / +2.01 (584) |
| XPW v2.8 S2 / S3 exits | 15m | filter daily, zones off, 1440 minutes, inverted | BTC 15m | 2023-11-04 to 2024-11-17 | 523 | -9.97 / -10.81 | -14.20 / -16.12 | -10.68 / -8.99 | -24.43 / -56.93 (5055) |
| XPW v2.8 S2 / S3 exits | 1h | filter 15 min, zones off, until next signal, inverted | BTC 1h | 2023-11-04 to 2024-11-17 | 674 | +2.68 / -11.49 | -2.34 / -18.24 | +15.23 / +4.49 | -0.21 / +5.41 (1937) |
| XPW v2.8 S2 / S3 exits | 4h | filter 5 min, zones follow, 60 minutes, inverted | BTC 4h | 2023-11-04 to 2024-11-17 | 203 | -6.65 / -16.95 | -8.22 / -18.87 | +0.17 / -7.71 | -12.59 / -20.92 (581) |
| XPW v2.8 S2 / S3 exits | 15m | filter daily, zones off, 240 minutes, inverted | gold 15m | 2023-11-04 to 2024-11-17 | 139 | -1.30 / -7.01 | -2.22 / -8.69 | -1.49 / -6.16 | -24.43 / -56.93 (5055) |
| XPW v2.8 S2 / S3 exits | 1h | filter daily, zones default, 1440 minutes, normal | gold 1h | 2023-11-04 to 2024-11-17 | 131 | +7.72 / -24.64 | +6.76 / -26.12 | +9.32 / -22.33 | -25.42 / -87.73 (1937) |
| XPW v2.8 S2 / S3 exits | 4h | filter 4 h, zones follow, until next signal, inverted | gold 4h | 2023-11-04 to 2024-11-17 | 267 | -3.65 / +13.32 | -5.57 / +10.63 | +13.79 / +28.12 | -12.59 / -20.92 (581) |
| ApexForge Flow Resonance | 15m | filter 1 h, zones follow, 60 minutes, inverted, blocked close off | BTC 15m | full year | 50 | +0.06 / +0.31 | +0.05 / +0.31 | +0.06 / +0.31 | -0.29 / +0.06 (269) |
| ApexForge Flow Resonance | 1h | filter 15 min, zones default, 10 candles, normal, blocked close off | BTC 1h | full year | 29 | +0.07 / -0.29 | +0.07 / -0.29 | +0.07 / -0.29 | +0.01 / -0.32 (52) |
| ApexForge Flow Resonance | 15m | filter 4 h, zones follow, 1440 minutes, normal, blocked close off | gold 15m | full year | 77 | +0.49 / +0.02 | +0.49 / +0.01 | +0.49 / +0.02 | +0.60 / -0.16 (273) |
| HRD Full Divergence v1.03 | 15m | filter 4 h, zones follow, 1440 minutes, normal, blocked close on | BTC 15m | full year | 289 | +5.73 / +8.13 | +3.56 / +5.71 | +5.73 / +8.13 | -11.68 / -5.68 (1172) |
| HRD Full Divergence v1.03 | 1h | filter 15 min, zones off, 3 candles, inverted, blocked close on | BTC 1h | full year | 83 | -9.09 / -5.40 | -9.60 / -6.04 | -9.09 / -5.40 | -14.79 / -4.45 (357) |
| HRD Full Divergence v1.03 | 4h | filter 15 min, zones follow, 10 candles, normal, blocked close off | BTC 4h | full year | 45 | +1.86 / -1.86 | +1.48 / -2.16 | +1.86 / -1.86 | -1.63 / +1.14 (114) |
| HRD Full Divergence v1.03 | 15m | filter 30 min, zones off, 1 candle, inverted, blocked close on | gold 15m | full year | 64 | -1.75 / -7.17 | -2.10 / -7.73 | -1.75 / -7.17 | -10.86 / -16.09 (1171) |
| HRD Full Divergence v1.03 | 1h | filter 30 min, zones off, until next signal, normal, blocked close on | gold 1h | full year | 114 | +4.26 / -1.79 | +3.45 / -2.70 | +4.26 / -1.79 | +7.51 / -2.87 (355) |
| DannyPhantomFX V10.21.1 | 15m | filter daily, zones default, 1440 minutes, inverted | BTC 15m | full year | 89 | -12.58 / +8.51 | -14.73 / +5.04 | -12.58 / +8.51 | +113.60 / +41.00 (1376) |
| DannyPhantomFX V10.21.1 | 1h | filter daily, zones follow, until next signal, normal | BTC 1h | full year | 105 | -11.74 / +16.47 | -12.36 / +14.60 | -11.74 / +16.47 | -44.73 / -43.42 (653) |
| DannyPhantomFX V10.21.1 | 4h | filter 5 min, zones default, 3 candles, normal | BTC 4h | full year | 66 | -4.65 / -5.63 | -5.12 / -6.20 | -4.65 / -5.63 | -5.10 / -6.65 (179) |
| DannyPhantomFX V10.21.1 | 1h | filter 2 h, zones follow, 10 candles, inverted | gold 1h | full year | 275 | -6.00 / -4.70 | -7.96 / -9.15 | -6.00 / -4.70 | +29.27 / +34.94 (490) |
| GVLiveV2 | 15m | filter 5 min, zones default, 10 candles, normal | BTC 15m | full year | 434 | -26.51 / +76.08 | -40.20 / +39.98 | -26.51 / +76.08 | +17.25 / +104.30 (1075) |
| GVLiveV2 | 1h | filter 5 min, zones follow, 10 candles, inverted | BTC 1h | full year | 82 | -3.72 / -14.62 | -5.08 / -16.18 | -3.72 / -14.62 | +0.72 / -19.58 (359) |
| GVLiveV2 | 15m | filter 2 h, zones off, 60 minutes, inverted | gold 15m | full year | 203 | -36.73 / -1.59 | -40.89 / -9.17 | -36.73 / -1.59 | -67.01 / -46.55 (998) |
| GVLiveV2 | 1h | filter 1 h, zones follow, until next signal, normal | gold 1h | full year | 130 | -21.33 / +24.02 | -23.07 / +20.26 | -21.33 / +24.02 | -16.38 / +51.08 (350) |
| FlashGold Direction Strategy | 4h | filter daily, zones off, until next signal, inverted | BTC 4h | full year | 361 | -9.62 / +1.06 | -11.10 / -0.80 | -9.62 / +1.06 | +0.00 / +0.00 (0) |
| FlashGold Direction Strategy | 1h | filter daily, zones default, 1440 minutes, normal | gold 1h | full year | 178 | +8.11 / -0.58 | +6.72 / -2.51 | +8.11 / -0.58 | +0.00 / +0.00 (0) |
| FlashGold Direction Strategy | 4h | filter 2 h, zones off, 1440 minutes, inverted | gold 4h | full year | 774 | -12.56 / -11.47 | -15.79 / -15.11 | -12.56 / -11.47 | +0.00 / +0.00 (0) |
| AMVI Full MTF | 15m | filter 30 min, zones default, 1 candle, inverted | BTC 15m | 2024-06-08 to 2024-11-17 (162 days) | 24 | +0.15 / -0.15 | +0.11 / -0.18 | +0.15 / -0.15 | +0.00 / +0.00 (0) |
| AMVI Full MTF | 4h | filter daily, zones default, 10 candles, inverted | BTC 4h | 2024-06-08 to 2024-11-17 (162 days) | 31 | +0.03 / -0.85 | -0.01 / -0.91 | +0.03 / -0.85 | +0.00 / +0.00 (0) |
| AMVI Full MTF | 15m | filter 30 min, zones off, 3 candles, inverted | gold 15m | 2024-06-08 to 2024-11-17 (162 days) | 142 | -0.16 / +0.11 | -0.37 / -0.11 | -0.16 / +0.11 | +0.00 / +0.00 (0) |
| AMVI Full MTF | 1h | filter 4 h, zones follow, 1440 minutes, normal | gold 1h | 2024-06-08 to 2024-11-17 (162 days) | 87 | +0.13 / -0.56 | -0.01 / -0.69 | +0.13 / -0.56 | +0.00 / +0.00 (0) |
| FlashGold v5 (BTCUSD) | 1h | filter daily, zones default, 1440 minutes, normal | BTC 1h | full year | 161 | +23.51 / +208.99 (R) | -18.02 / +152.00 | +330.39 / +484.99 | +261.55 / -7.92 (1281) |
| FlashGold v5 (BTCUSD) | 4h | filter 30 min, zones follow, until next signal, normal | BTC 4h | full year | 56 | +18.41 / -18.59 (R) | +6.34 / -41.39 | +166.92 / +268.38 | +143.26 / -5.35 (344) |
| FlashGold v5 (BTCUSD) | 15m | filter 2 h, zones off, 3 candles, inverted | gold 15m | full year | 1752 | -566.83 / -760.06 (R) | -996.38 / -1349.29 | -593.83 / -785.25 | -2110.38 / -2843.70 (6090) |
| FlashGold v5 (BTCUSD) | 1h | filter 5 min, zones default, 10 candles, normal | gold 1h | full year | 244 | +94.56 / +18.04 (R) | +35.96 / -66.90 | +339.13 / +432.86 | +261.55 / -7.92 (1281) |
| Triple RSI Pullback | 15m | filter 5 min, zones off, 1 candle, normal | BTC 15m | full year | 178 | +8.30 / +3.83 | +5.29 / +1.24 | +8.30 / +3.83 | +13.10 / +8.28 (350) |
| Triple RSI Pullback | 15m | filter 1 h, zones off, 60 minutes, normal | gold 15m | full year | 103 | +6.92 / +9.17 | +5.17 / +7.61 | +6.92 / +9.17 | +13.10 / +8.28 (350) |
