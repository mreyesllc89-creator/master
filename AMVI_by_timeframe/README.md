# AMVI Full MTF Strategy: results by pair and timeframe

Two versions were backtested and swept: the original (`AMVI_Full_MTF_Strategy.pine`, direction from EMA / candle / Donchian) and the direction filter version (`AMVI_Full_MTF_Strategy_FGF.pine`, direction from the FlashGold Direction Filter, with Trade direction Follow the filter or Inverted).

**Update 2 (2026-12-16).** The three `.pine` files in this folder carry the live-safe guard (settings group "Live-safe guard (Update 2)", last group, both switches on by default; title ending in `[Update 2]`): the 15m file has the first four "Guard: ..." Data Window rows, the risk-sized file the first two (plot limit), and the 1 trade per candle file none and no switches, because its own 1/C checks already send orders only at the close and stop on a past candle calculated twice. The historical backtest is unchanged, so every result below still holds. See [UPDATES.md](../UPDATES.md).

**Update 2.1 (2026-12-25).** Drawing fix only: the direction filter's level line is now placed by time, because the old way could stop the script on a live chart, with these files on 15-minute charts too. Titles end in `[Update 2.1]`. Orders, inputs and every result below are unchanged. Not compiled in TradingView. See [UPDATES.md](../UPDATES.md).

**Update 2.2 (2026-12-25), the two risk-sized files only.** The sizing rule, its settings and their defaults are unchanged. Properties margin is now 0.2% (was 1%), as in Danny Phantom FX. The notes now say that commission comes on top of the 1% risk, and estimate the 2017-2018 loss at this size: roughly 40% of the account, about three quarters with the file's own commission. With the default settings no trade changes on 15m gold. Titles end in `[Update 2.2]`. Not compiled in TradingView. See [UPDATES.md](../UPDATES.md).

Python replica of both files (reviewed twice; no lookahead). Costs: gold $0.30 spread per round trip, BTC 0.02% per side + $0.20; the files' own properties (0.04% per side + 1 tick) are shown as 'file costs'. R = the stop distance. Seconds timeframes (1s-45s) were off in every run (no seconds data). Gold 45m uses the 45m chart from 2025-01-01, where 30m data exists. BTC is Bitfinex 2018-2019 only.

Rule v3.1 with nested hold-outs: a setting becomes a file only if the settings chosen on one half beat random settings on the other half, in both directions, on searches that never saw the scored half, and the pick survives stressed costs.

**Result: one file. XAUUSD 15m, direction filter version, Trade direction = Inverted.** Every other timeframe has no file in either version.

## XAUUSD

| TF | Defaults: original | Defaults: filter Follow / Inverted | Original calibrated | Filter version calibrated | File |
|---|---|---|---|---|---|
| 10m | XAUV10 -3.5R (22 tr) | XAUV10 -0.2R / -2.4R | in-sample XAUV10 +51.4R; fwd -2.3 vs +0.9; rev -2.6 vs +1.3: **no file** (forward fail; reverse fail) | in-sample XAUV10 +104.3R; fwd -20.3 vs +0.7; rev +20.1 vs +4.5: **no file** (forward fail) | none |
| 15m | XAUV15 +12.1R (48 tr) | XAUV15 +6.6R / -4.1R | in-sample XAUV15 +109.9R; fwd -8.9 vs +2.8; rev +2.4 vs +6.0: **no file** (forward fail; reverse fail) | in-sample XAUV15 +226.9R; fwd +39.3 vs +7.3; rev +34.7 vs +13.0: **file** (pick passes forward, reverse and stress; sceptic's few-days refutation not confirmed (forward edge survives week resampling and a pool-chose) | [AMVI_FGF_XAUUSD_15m.pine](AMVI_FGF_XAUUSD_15m.pine) |
| 30m | XAUV30 +2.6R (36 tr) | XAUV30 +2.7R / +5.4R | in-sample XAUV30 +202.9R; fwd -3.3 vs +6.8; rev +34.6 vs +13.0: **no file** (forward fail) | in-sample XAUV30 +180.3R; fwd +0.4 vs +1.4; rev +47.7 vs +12.3: **no file** (forward fail) | none |
| 45m | XAUV45T +12.4R (33 tr) | XAUV45T +3.8R / +6.5R | in-sample XAUV45T +216.4R; fwd -0.4 vs +11.6; rev +72.4 vs +19.5: **no file** (forward fail) | in-sample XAUV45T +190.7R; fwd +5.0 vs +2.5; rev +37.5 vs +16.2: **no file** (forward fail) | none |
| 60m | XAU60 +0.0R (0 tr); XAUV60 +14.1R (32 tr) | XAU60 +0.0R / +0.0R; XAUV60 +3.9R / +4.7R | in-sample XAU60 +56.4R; XAUV60 +82.1R; fwd +52.9 vs +28.8; rev +16.0 vs +14.0: **no file** (sweep 'file' overturned: the stored hold-out passes rest on calendar overlap (XAU60 lies inside XAUV60's second half); the rule's reverse te) | in-sample no pick; fwd +26.9 vs +14.7; rev +9.7 vs +11.2: **no file** (no pick (no plateau among the top 40 (clone-free neighbour mean <= 0 or < 5 neighbours): no pick); reverse fail) | none |
| 120m | XAU120 +0.0R (0 tr); XAUV120 +3.8R (27 tr) | XAU120 +0.0R / +0.0R; XAUV120 -0.4R / -4.1R | in-sample XAU120 +35.8R; XAUV120 +41.1R; fwd -6.0 vs +14.7; rev +34.4 vs +17.5: **no file** (forward fail) | in-sample XAU120 +21.1R; XAUV120 +30.4R; fwd -1.1 vs +6.5; rev +2.3 vs +9.2: **no file** (forward fail; reverse fail) | none |
| 240m | XAU240 +0.0R (0 tr); XAUV240 +9.8R (23 tr) | XAU240 +0.0R / +0.0R; XAUV240 +7.4R / +5.8R | in-sample XAU240 +32.8R; XAUV240 +43.6R; fwd +13.1 vs +8.8; rev +17.2 vs +18.3: **no file** (reverse fail) | in-sample XAU240 +25.1R; XAUV240 +17.3R; fwd +3.3 vs +2.7; rev +9.2 vs +6.2: **no file** (forward fail) | none |

## BTCUSD

| TF | Defaults: original | Defaults: filter Follow / Inverted | Original calibrated | Filter version calibrated | File |
|---|---|---|---|---|---|
| 1m | BTC1 -129.1R (805 tr) | BTC1 -116.2R / -65.2R | in-sample BTC1 +4917.5R; fwd +294.9 vs +252.1; rev +521.5 vs +157.2: **no file** (forward fail) | in-sample BTC1 +3417.6R; fwd +0.0 vs +89.1; rev -454.6 vs -63.4: **no file** (forward fail; reverse fail) | none |
| 5m | BTC5 +19.9R (605 tr) | BTC5 -39.6R / -83.1R | in-sample no pick; fwd +508.6 vs +230.2; rev +778.0 vs +102.5: **no file** (no pick (no plateau among the top 40 (clone-free neighbour mean <= 0 or < 5 neighbours): no pick); forward fail) | in-sample BTC5 +1555.0R; fwd +40.4 vs +102.6; rev -287.6 vs -13.2: **no file** (forward fail; reverse fail) | none |
| 15m | BTC15 +75.6R (411 tr) | BTC15 -16.0R / -22.0R | in-sample no pick; fwd +509.0 vs +121.3; rev -107.5 vs +66.1: **no file** (no pick (no plateau among the top 40 (clone-free neighbour mean <= 0 or < 5 neighbours): no pick); reverse fail) | in-sample BTC15 +1171.5R; fwd +501.8 vs +92.6; rev -135.3 vs +17.4: **no file** (reverse fail) | none |
| 30m | BTC30 +55.4R (273 tr) | BTC30 -51.4R / +54.1R | in-sample no pick; fwd +349.9 vs +98.3; rev +170.7 vs +60.7: **no file** (no pick (no plateau among the top 40 (clone-free neighbour mean <= 0 or < 5 neighbours): no pick)) | in-sample BTC30 +474.6R; fwd +74.7 vs +37.8; rev -80.7 vs +10.8: **no file** (reverse fail) | none |
| 60m | BTC60 +18.9R (187 tr) | BTC60 -0.4R / -4.8R | in-sample no pick; fwd +246.6 vs +78.0; rev +124.1 vs +42.6: **no file** (no pick (no plateau among the top 40 (clone-free neighbour mean <= 0 or < 5 neighbours): no pick)) | in-sample BTC60 +397.1R; fwd -13.7 vs +15.9; rev -24.6 vs +3.4: **no file** (forward fail; reverse fail) | none |
| 120m | BTC120 +10.8R (122 tr) | BTC120 -16.4R / +3.7R | in-sample no pick; fwd +90.9 vs +42.1; rev +68.5 vs +29.7: **no file** (no pick (no plateau among the top 40 (clone-free neighbour mean <= 0 or < 5 neighbours): no pick)) | in-sample BTC120 +273.8R; fwd +51.2 vs +20.9; rev -7.7 vs +10.1: **no file** (reverse fail) | none |
| 240m | BTC240 +9.3R (76 tr) | BTC240 -9.4R / +3.9R | in-sample no pick; fwd +64.9 vs +21.9; rev +56.1 vs +13.1: **no file** (no pick (no plateau among the top 40 (clone-free neighbour mean <= 0 or < 5 neighbours): no pick)) | in-sample BTC240 +149.6R; fwd +9.4 vs +3.5; rev -17.6 vs +7.8: **no file** (forward fail; reverse fail) | none |

## Results by timeframe on new data, normal vs inverted

This section is separate from everything above, which was calibrated earlier on TradingView exports (VANTAGE gold, Bitfinex BTC 2018-2019) that are no longer available here. Below, the **master file** [`AMVI_Full_MTF_Strategy_FGF.pine`](../AMVI_Full_MTF_Strategy_FGF.pine) is run at its own defaults on the data used for the other strategies, and the published gold 15m file is checked on that data too.

- **Data.** BTCUSD: Bitstamp, 2024-11-17 to 2026-11-17. XAUUSD: 2017-01-02 to 2018-06-19, complete prices (see the note on gold prices below).
- **"Direction from".** "filter" is the master file (direction from the FlashGold Direction Filter). "original (EMA)" is your unfused file, which takes its direction from the 50-period EMA. In the master file, turning the filter off means no trades at all, so the unfused original is the meaningful comparison.
- **Normal / inverted** is the file's own input "Trade direction: Follow the filter / Inverted", which it had before Update 1.
- **Sizing** is the file's own: 10% of equity per trade on a 10,000 account, so the percentages are small.
- **"As TradingView shows"** uses the file's own Properties: 0.04% commission per side and 1 tick of slippage. **"1-minute fills with our costs"**: stop, target and trailing checked on 1-minute candles, gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20.
- **Seconds timeframes** (1s to 45s) cannot be reproduced here (no data below 1 minute); these results equal the file with them switched off.
- **How it was tested.** A new Python replica: two builds written independently agree on all 513,859 trades of 952 test cases, and an audit against the Pine found no defect.

**Gold prices (recalculated in December 2026).** The gold results in this section use complete prices: the bid of the Dukascopy ticks, and for the hour 00:00 to 01:00 UTC, which that source lacks on every day, 1-minute candles of a second source. The earlier version of this page used the same ticks without that hour, and the ask instead of the bid. Old and new numbers side by side, how much a few cents matter, and the code: [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). Bitcoin results are unchanged.

### BTCUSD

| TF | Direction from | Trades normal / inverted | As TradingView shows: normal / inverted | 1-minute fills with our costs: normal / inverted | Inverted, both halves (1-minute fills, our costs) | PF inverted (same) |
|---|---|---|---|---|---|---|
| 1m | original (EMA) | 1,332 / 1,353 | -8.18% / -11.20% | -3.19% / **-6.29%** | -2.90% / -3.49% | 0.75 |
| 1m | filter | 1,124 / 1,117 | -7.49% / -9.00% | -3.27% / **-4.87%** | -2.20% / -2.73% | 0.77 |
| 5m | original (EMA) | 959 / 1,000 | -3.82% / -7.61% | -0.10% / **-3.86%** | -2.28% / -1.61% | 0.89 |
| 5m | filter | 850 / 883 | -4.35% / -4.49% | -1.07% / **-1.08%** | +2.49% / -3.48% | 0.96 |
| 15m | original (EMA) | 666 / 709 | -6.06% / -7.07% | -3.55% / **-4.41%** | -3.51% / -0.94% | 0.87 |
| 15m | filter | 638 / 654 | -6.58% / -5.78% | -4.18% / **-3.30%** | -1.71% / -1.62% | 0.89 |
| 30m | original (EMA) | 437 / 466 | -4.02% / -3.38% | -2.34% / **-1.58%** | -0.56% / -1.02% | 0.94 |
| 30m | filter | 434 / 425 | -6.13% / +1.36% | -4.49% / **+3.36%** | +4.59% / -1.18% | 1.14 |
| 1h | original (EMA) | 313 / 342 | -4.35% / -1.51% | -3.15% / **-0.15%** | -0.17% / +0.01% | 0.99 |
| 1h | filter | 303 / 288 | -5.90% / +2.46% | -4.76% / **+3.64%** | +1.81% / +1.80% | 1.20 |
| 2h | original (EMA) | 208 / 223 | -3.04% / +1.69% | -2.23% / **+2.60%** | +3.42% / -0.79% | 1.16 |
| 2h | filter | 206 / 200 | +2.51% / -2.86% | +3.35% / **-2.08%** | -2.30% / +0.22% | 0.87 |
| 4h | original (EMA) | 136 / 149 | +1.02% / +1.16% | +1.56% / **+1.76%** | +1.66% / +0.10% | 1.13 |
| 4h | filter | 132 / 125 | +0.73% / +0.52% | +1.26% / **+1.02%** | +0.49% / +0.53% | 1.10 |

### XAUUSD

| TF | Direction from | Trades normal / inverted | As TradingView shows: normal / inverted | 1-minute fills with our costs: normal / inverted | Inverted, both halves (1-minute fills, our costs) | PF inverted (same) | Same fills and costs, prices moved by about 10 cents at random, 24 runs: normal / inverted, lowest to highest |
|---|---|---|---|---|---|---|---|
| 1m | original (EMA) | 372 / 374 | -3.03% / -2.51% | -0.90% / **-0.39%** | -0.25% / -0.14% | 0.84 | -1.12 to -0.71 / -0.55 to -0.16 |
| 1m | filter | 316 / 327 | -2.37% / -2.25% | -0.55% / **-0.39%** | -0.20% / -0.19% | 0.82 | -0.86 to -0.47 / -0.58 to -0.19 |
| 5m | original (EMA) | 279 / 287 | -1.97% / -2.43% | -0.38% / **-0.83%** | -0.73% / -0.10% | 0.75 | -0.53 to -0.11 / -1.21 to -0.51 |
| 5m | filter | 269 / 264 | -2.14% / -1.83% | -0.63% / **-0.33%** | -0.40% / +0.07% | 0.88 | -0.89 to -0.25 / -0.63 to -0.09 |
| 15m | original (EMA) | 207 / 213 | -1.06% / -1.84% | +0.14% / **-0.69%** | -0.79% / +0.10% | 0.77 | -0.36 to +0.11 / -0.86 to -0.28 |
| 15m | filter | 210 / 209 | -1.48% / -1.47% | -0.28% / **-0.32%** | -0.40% / +0.08% | 0.88 | -0.52 to -0.05 / -0.72 to -0.14 |
| 30m | original (EMA) | 147 / 151 | -1.29% / -1.44% | -0.36% / **-0.61%** | -0.47% / -0.14% | 0.74 | -0.72 to -0.23 / -0.81 to -0.38 |
| 30m | filter | 137 / 136 | -1.05% / -1.46% | -0.27% / **-0.67%** | -0.10% / -0.57% | 0.69 | -0.55 to -0.15 / -0.85 to -0.06 |
| 1h | original (EMA) | 110 / 113 | -1.33% / -0.92% | -0.70% / **-0.28%** | -0.40% / +0.12% | 0.85 | -0.92 to -0.45 / -0.47 to -0.08 |
| 1h | filter | 102 / 99 | -1.03% / -0.91% | -0.44% / **-0.34%** | -0.24% / -0.10% | 0.80 | -0.83 to -0.28 / -0.51 to +0.02 |
| 2h | original (EMA) | 77 / 77 | -1.03% / -0.62% | -0.59% / **-0.18%** | -0.31% / +0.13% | 0.88 | -0.78 to -0.28 / -0.42 to +0.13 |
| 2h | filter | 66 / 67 | -0.57% / -0.83% | -0.19% / **-0.44%** | -0.21% / -0.24% | 0.70 | -0.30 to +0.19 / -0.78 to -0.21 |
| 4h | original (EMA) | 55 / 53 | -0.67% / -0.40% | -0.36% / **-0.10%** | -0.04% / -0.06% | 0.92 | -0.55 to -0.27 / -0.32 to +0.22 |
| 4h | filter | 50 / 51 | -0.22% / -0.80% | +0.06% / **-0.51%** | -0.34% / -0.17% | 0.65 | -0.40 to +0.63 / -0.98 to -0.15 |

The last column repeats the 1-minute result on 24 price sets in which every minute is moved by a random amount (normal distribution, standard deviation $0.10; the two real sources used here differ by 5 cents on average). It shows how much of a gold result hangs on a few cents. On 1m a move of that size is as large as the usual step from one close to the next, so there the moved runs are a noisier market, and the result on the unmoved prices can lie outside their range.

### The published gold 15m file on the new data

[`AMVI_FGF_XAUUSD_15m.pine`](AMVI_FGF_XAUUSD_15m.pine) (Inverted, calibrated on VANTAGE gold) run with its own inputs on gold 2017-01 to 2018-06, complete prices:

| | Trades | 1-minute fills, our costs | Halves | As TradingView shows | Stressed costs |
|---|---|---|---|---|---|
| As published (Inverted) | 204 | **-0.69%** | -0.57% / -0.12% | -1.85% | -1.04% |
| Same inputs, Follow the filter | 180 | -0.49% | -0.22% / -0.28% | -1.52% | -0.80% |

**It loses on this data, in both halves.** This is a different feed and an older period than the one it was calibrated on, so it is a genuine out-of-sample test, and the file did not pass it. The same inputs in the normal direction lose in both halves too; on the earlier prices of this page (without the hour after midnight UTC) they had shown +0.33%. With every minute moved by about 10 cents at random, the published file made between -0.88% and +0.46% in 24 runs, and the normal direction between -0.78% and -0.07%. Treat the published file's record with caution until it is checked on recent gold data. The file's header carries a warning saying so (comment lines only; no code, input or default changed). It still quotes the figures of the first check: 206 trades, -0.72%.

### Risk-sized copy and the one-trade-per-candle copy (2026-12-06)

- [`AMVI_FGF_XAUUSD_15m_risk_sized.pine`](AMVI_FGF_XAUUSD_15m_risk_sized.pine): the risk-sized version you pasted, with Updates 2, 2.1 and 2.2 added. Same inputs and trades as the 15m file above; each trade risks 1% of equity at the 1-ATR stop (up to 50 oz), so it trades far larger than 10% of equity. On the 2017-2018 data and a 10,000 account it starts at about 50 oz instead of 0.78 oz: the -0.69% loss above would have been roughly 40% of the account, and about three quarters of it with the file's own commission (estimates, not a backtest: simulated trades that match the two totals above). The size comes from the "S3. Sizing" settings, the same rule and defaults as in Danny Phantom FX. The file's commission (0.04% per side) comes on top of the 1%: about 0.28R per trade on the calibration record, so a stop-out costs about 1.3% of equity.
- [`AMVI_FGF_XAUUSD_15m_risk_sized_1trade_per_candle.pine`](AMVI_FGF_XAUUSD_15m_risk_sized_1trade_per_candle.pine): the same file with at most one new trade per candle. Entries are decided only on the candle's closing calculation and at most one entry order is sent per candle; the order fills at the next candle's open. With TradingView's default Properties the backtest is unchanged (on history the script already ran once per candle at its close). Live with "Recalculate: On every tick" on, entries no longer fire mid-candle and a trade stopped out mid-candle is not re-entered on that candle. Keep "Recalculate: After order is filled" off. A Data Window row, "Most entries on one candle", should never exceed 1. The changes are listed in its header; no input or default changed. Neither file was compiled or run in TradingView.
- **v2 of the one-trade-per-candle file (2026-12-13)**, short title "AMVI XAU15 INV 1/C v2": a forward test makes the same decisions as the backtest. The stop, target, trail, Vol Collapse and Time Stop orders are also sent only on the candle's closing calculation. The script stops with an error message for settings under which a live run could not repeat the backtest: "After order is filled" ("On order fill") or "On history bar tick" on (several calculations of one historical candle); the filter's Parent obedience timeframe above its Filter timeframe; a child zone above the Filter timeframe read from its forming candle; "Non-Repainting MTF Values" off. With the default Properties and inputs the backtest is unchanged. Still different live: fill prices, above all for trailing stops, and AMVI timeframes below the chart timeframe. Why the change: a user's 5m BTC forward test showed up to 6 entries on one candle. The chart was running the file without 1/C, and a recalculation setting made it re-enter after each trail or stop exit inside a live candle.
- **v3 of the one-trade-per-candle file (2026-12-13)**, short title "AMVI XAU15 INV 1/C v3": a Filter timeframe at or below the chart timeframe can trade. In v2 such a filter (for example 1m on a 5m chart) allowed no trade with this file's filter inputs: the filter signals on nearly every filter candle, one closes together with each chart candle, and "Signal close" puts the level on the closing price, so at the close price sat inside the no-trade band. v3 judges a closed candle one millisecond before its close (as a live tick just before the close saw it), against the level left by the filter candles that closed before the last one. Entries are still decided and sent only at the close, at most one per candle. Live, the request also carries the filter candle two back, so a realtime close reads the same filter candle as the backtest even if TradingView has already moved one filter candle on; a Data Window row ("1/C v3 check") shows which case a live candle hit (-1 to 1 = the backtest's decision). Unchanged: Filter timeframes above the chart timeframe and "Candle open"; with the default inputs the backtest is unchanged on charts below 1 hour. Keep Parent obedience timeframe equal to the Filter timeframe. Replica results, BTC 5m (Bitstamp BTC/USD, 2024-11 to 2026-11, file costs, R = one stop-loss of risk): default inputs unchanged (524 trades, -175R; last 60 days 43 trades, -49R); 1m filter with the file's other inputs 0 trades in v2, 553 trades and -86R in v3 (last 60 days 44 trades, -14R); 5m filter 572 trades, -22R (last 60 days 50, -39R); a 1m filter with a trailing stop and AMVI 1m-4h on, 5,571 trades and -3,160R (last 60 days 505, -326R). No setting tested was profitable in both years and in the last 60 days; every run had at most one entry per candle. Checked by reading and in three independent Python builds of the filter and three of the strategy (identical results), plus a simulation of the live request states. Not compiled or run in TradingView.

### What it shows

- **Four rows are profitable in both halves with realistic costs, all on BTC:** 1h inverted with the filter (+3.6%, 288 trades), 2h normal with the filter (+3.4%, 206 trades), 4h inverted with the filter (+1.0%, 125 trades) and 4h inverted from the EMA (+1.8%, 149 trades, second half +0.1%). All are single default runs, small and not hold-out tested. No gold row is: 4h inverted from the EMA, which was on the earlier prices (+0.33%), now makes -0.10%, and -0.32% to +0.22% in the moved runs.
- **The three filter rows depend on how TradingView reads lower timeframes on history** (see Limits). Under the other reading, BTC 1h inverted becomes -0.1%, 2h normal -0.9% and 4h inverted -3.8%. The EMA rows were not run under the other reading.
- **1m to 30m lose on both pairs in both directions**, apart from BTC 30m inverted with the filter (+3.4%) and gold 15m normal from the EMA (+0.1%), each with one losing half.
- **Normal vs inverted has no consistent sign** across timeframes or pairs.

### Limits

- **Lower-timeframe requests on history.** With "Non-Repainting" on, the file reads every timeframe one bar back with lookahead. For timeframes below the chart's, the replica takes the last lower-timeframe bar closed before the chart bar opens, which is how the Pine manual describes it; the other reading moves up to a third of the triggers. Both were run for the filter rows; the BTC 1h, 2h and 4h results above change sign between them.
- **TradingView keeps only limited lower-timeframe history** on long charts, so its own report can differ further on old data.
- **No lot rounding:** 10% of 10,000 is about 0.78 ounce of gold, which a symbol with a 1-unit minimum would not trade.
- Short windows and old gold data. Nothing here was compiled or run in TradingView.

## Calibration by timeframe on the new data, with the direction as an input

The inputs were searched per pair and timeframe on the new data (Bitstamp BTC 2024-2026, gold 2017-2018 with complete prices), with "Trade direction: Inverted" as one of them: 266,112 backtests.

### What was searched

24,192 settings on the 5m, 15m, 30m and 1h charts and 12,096 on 1m, 2h and 4h, the full product of:

| | Values |
|---|---|
| Trigger | "High Vol Threshold" 50, 60, 70, 80; "Min TFs Above High Vol" 1, 2, 3; timeframes: all seven, or only those at or above the chart's (5m to 1h charts only) |
| Direction source | your unfused file's direction ("Trend (EMA)", "Candle" or "Breakout (Donchian)"), or the FlashGold Direction Filter with filter timeframe 15, 60 or 240, no-trade band 0, 0.25 or 0.75 x ATR and level at the entry price or the signal close |
| Direction | normal ("Follow the filter") or inverted |
| Exits | stop 1, 1.5, 2.5 x ATR; exit: 3 x ATR target, 1.5 x ATR target, no target, or the ATR trailing stop; "Vol Collapse" exit on or off |

- **Scoring.** 1-minute fills with costs (gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20), 10% of equity per trade as in the file, on the two halves of the window separately.
- **Seconds timeframes** are off throughout (no data below 1 minute).

### The rule

The same rule as for ApexForge and HRD ([how it works and what its audit found](../ApexForge_HRD_by_timeframe/README.md#the-rule-rule-c)), plus the step added after that audit: the selection is repeated on one half only, and the setting it picks must be profitable on the other half and beat its direction-flipped twin there, both ways. A pick must also stay profitable in both halves under the other reading of lower-timeframe requests (see Limits above). A pass is a reason to review a setting, never a reason to trade it.

### Results

How to read the table:

- **Different results**: settings with the same trades count once.
- **Positive in both halves**: how many of those are profitable in both halves with 30+ trades in each, per direction.
- **Typical result**: the median over settings with 30+ trades per half.
- **Best normal / inverted**: the setting with the best worst half, as net result (first half / second half, trades). In-sample: the best of thousands always looks good.
- **Hold-outs**: what the 40 best of one half made on the other half, against the 95th percentile of random draws.
- **Chosen on one half**: what the single setting picked on one half made on the other.

#### BTCUSD

| TF | Different results | Positive in both halves: normal / inverted | Typical result: normal / inverted | Best normal (halves, trades) | Best inverted (halves, trades) | Forward hold-out | Reverse hold-out | Chosen on one half, result on the other: first to second / second to first | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 1m | 9,397 | 53 / 81 | -11.18% / -12.53% | +9.56% (+4.26% / +5.09%, 2686 trades) | +6.22% (+2.41% / +3.72%, 2184 trades) | -0.33% vs -5.83%, 48% positive: FAIL | -0.81% vs -6.52%, 30% positive: FAIL | -0.14% / -2.27% | no setting: none of the 40 best candidates sits on a plateau |
| 5m | 20,068 | 297 / 374 | -4.38% / -5.00% | +8.30% (+3.92% / +4.21%, 1566 trades) | +8.17% (+4.21% / +3.80%, 1242 trades) | -1.83% vs -2.23%, 20% positive: FAIL | -1.10% vs -2.78%, 35% positive: FAIL | -1.16% / -2.08% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 15m | 21,696 | 696 / 493 | -1.95% / -3.11% | +8.17% (+4.20% / +3.81%, 197 trades) | +11.95% (+7.23% / +4.39%, 136 trades) | +0.15% vs -1.19%, 65% positive: pass | -2.56% vs -1.41%, 12% positive: FAIL | +1.13% / -3.96% | no setting: reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 30m | 21,735 | 451 / 1,216 | -2.91% / -1.34% | +7.68% (+3.99% / +3.55%, 201 trades) | +9.13% (+4.64% / +4.29%, 65 trades) | -2.00% vs -0.91%, 18% positive: FAIL | -1.76% vs -0.75%, 20% positive: FAIL | -3.01% / -2.06% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 1h | 21,246 | 489 / 1,373 | -3.00% / -1.01% | +9.09% (+3.64% / +5.26%, 622 trades) | +12.99% (+5.42% / +7.18%, 1039 trades) | -1.15% vs -0.67%, 30% positive: FAIL | -0.41% vs -0.61%, 52% positive: FAIL | -1.05% / +2.27% | no setting: with the other lower-timeframe reading; forward hold-out failed; reverse hold-out failed; nested forward pick failed |
| 2h | 12,090 | 948 / 1,210 | -1.57% / -0.83% | +12.29% (+5.24% / +6.70%, 627 trades) | +14.16% (+7.54% / +6.16%, 749 trades) | -2.44% vs -0.10%, 2% positive: FAIL | -0.15% vs +0.06%, 48% positive: FAIL | -0.48% / -0.75% | no setting: with the other lower-timeframe reading; forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 4h | 12,076 | 482 / 856 | -1.56% / -0.81% | +12.97% (+7.23% / +5.35%, 300 trades) | +11.42% (+5.65% / +5.46%, 787 trades) | -2.74% vs -0.03%, 22% positive: FAIL | -3.97% vs +0.13%, 12% positive: FAIL | -3.45% / -1.87% | no setting: with the other lower-timeframe reading; forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |

#### XAUUSD

Complete prices (recalculated in December 2026). The first version of this table lacked the hour from 00:00 to 01:00 UTC on every day and used the ask instead of the bid; what changed is summed up in [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). The Bitcoin table is unchanged.

| TF | Different results | Positive in both halves: normal / inverted | Typical result: normal / inverted | Best normal (halves, trades) | Best inverted (halves, trades) | Forward hold-out | Reverse hold-out | Chosen on one half, result on the other: first to second / second to first | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 1m | 10,154 | 92 / 11 | -3.63% / -3.28% | +1.62% (+0.94% / +0.67%, 258 trades) | +0.32% (+0.17% / +0.15%, 85 trades) | -0.21% vs -1.86%, 35% positive: FAIL | -0.36% vs -1.86%, 38% positive: FAIL | -0.34% / +0.94% | no setting: none of the 40 best candidates sits on a plateau |
| 5m | 21,741 | 251 / 66 | -1.41% / -1.48% | +1.30% (+0.57% / +0.72%, 115 trades) | +2.43% (+1.63% / +0.79%, 162 trades) | -0.47% vs -0.80%, 12% positive: FAIL | -0.83% vs -0.83%, 10% positive: FAIL | -0.65% / -1.18% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 15m | 22,256 | 295 / 141 | -0.70% / -1.05% | +3.06% (+1.55% / +1.48%, 103 trades) | +1.94% (+0.91% / +1.02%, 88 trades) | -0.59% vs -0.49%, 12% positive: FAIL | +0.06% vs -0.46%, 57% positive: FAIL | -0.73% / +0.17% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 30m | 22,192 | 226 / 289 | -0.76% / -1.01% | +3.51% (+2.21% / +1.27%, 106 trades) | +3.52% (+2.05% / +1.44%, 97 trades) | -0.34% vs -0.42%, 22% positive: FAIL | +0.30% vs -0.41%, 68% positive: pass | +1.27% / +0.39% | no setting: forward hold-out failed |
| 1h | 19,166 | 304 / 280 | -0.67% / -0.92% | +3.98% (+2.01% / +1.93%, 76 trades) | +1.73% (+0.89% / +0.84%, 77 trades) | -0.50% vs -0.35%, 15% positive: FAIL | +0.17% vs -0.28%, 52% positive: FAIL | +0.93% / +0.73% | no setting: forward hold-out failed; reverse hold-out failed |
| 2h | 11,973 | 174 / 366 | -0.76% / -0.66% | +1.81% (+1.29% / +0.51%, 101 trades) | +1.84% (+0.95% / +0.88%, 94 trades) | -0.52% vs -0.25%, 18% positive: FAIL | -0.86% vs -0.21%, 18% positive: FAIL | -0.71% / +0.24% | no setting: with the other lower-timeframe reading; forward hold-out failed; reverse hold-out failed; nested forward pick failed |
| 4h | 11,797 | 323 / 230 | -0.50% / -0.64% | +2.74% (+1.22% / +1.50%, 237 trades) | +1.87% (+1.13% / +0.73%, 205 trades) | -0.81% vs -0.11%, 25% positive: FAIL | -0.87% vs -0.15%, 10% positive: FAIL | -1.36% / -1.46% | no setting: with the other lower-timeframe reading; forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |

**How firm are the best gold settings?** Each was run again on 24 price sets in which every minute is moved by about 10 cents at random. The last two columns show the best setting of the first version of this page (prices without the hour from 00:00 to 01:00 UTC, ask instead of bid) and what the same setting makes with complete prices.

| TF | Direction | Best setting with complete prices: net (halves) | Same setting, 24 moved runs: net, lowest to highest | Positive in both halves in | Best setting of the first version: halves then | The same setting with complete prices |
|---|---|---|---|---|---|---|
| 1m | normal | +1.62% (+0.94% / +0.67%) | +0.46% to +1.79% | 22 of 24 | +0.93% / +0.44% | the same setting is best |
| 1m | inverted | +0.32% (+0.17% / +0.15%) | -0.36% to +0.46% | 2 of 24 | +0.14% / +0.21% | +0.14% / +0.21% |
| 5m | normal | +1.30% (+0.57% / +0.72%) | -0.13% to +1.47% | 15 of 24 | +0.93% / +0.72% | +0.74% / +0.18% |
| 5m | inverted | +2.43% (+1.63% / +0.79%) | -0.66% to +2.56% | 14 of 24 | +0.68% / +0.65% | +0.83% / +0.55% |
| 15m | normal | +3.06% (+1.55% / +1.48%) | +2.19% to +3.76% | 24 of 24 | +1.03% / +1.14% | the same setting is best |
| 15m | inverted | +1.94% (+0.91% / +1.02%) | +1.06% to +2.39% | 24 of 24 | +0.51% / +0.49% | +0.74% / +0.64% |
| 30m | normal | +3.51% (+2.21% / +1.27%) | +3.50% to +4.57% | 24 of 24 | +1.70% / +1.16% | +1.92% / +0.92% |
| 30m | inverted | +3.52% (+2.05% / +1.44%) | +1.15% to +3.83% | 24 of 24 | +1.02% / +1.22% | +0.42% / +1.69% |
| 1h | normal | +3.98% (+2.01% / +1.93%) | +3.12% to +5.08% | 24 of 24 | +1.41% / +1.56% | +1.53% / +0.88% |
| 1h | inverted | +1.73% (+0.89% / +0.84%) | +0.45% to +2.83% | 23 of 24 | +1.12% / +0.85% | +0.83% / +0.55% |
| 2h | normal | +1.81% (+1.29% / +0.51%) | +0.79% to +3.14% | 24 of 24 | +1.13% / +0.86% | -0.24% / +1.33% |
| 2h | inverted | +1.84% (+0.95% / +0.88%) | +0.32% to +2.84% | 21 of 24 | +2.00% / +1.19% | +0.91% / +0.32% |
| 4h | normal | +2.74% (+1.22% / +1.50%) | +0.36% to +3.03% | 22 of 24 | +1.22% / +1.36% | +0.25% / +0.87% |
| 4h | inverted | +1.87% (+1.13% / +0.73%) | +0.04% to +2.20% | 22 of 24 | +1.04% / +0.84% | +0.26% / +0.56% |

With complete prices another setting is best in 12 of the 14 cases. 14 of the earlier bests were profitable in both halves; with complete prices 13 of them still are. 14 new bests are profitable in both halves. In the moved runs 6 of them stay so every time, and one of them does so in fewer than half of the runs.

### What it shows

- **No setting passes on any timeframe of either pair, in either direction.**
- **The typical setting loses on every timeframe, in both directions.** Results are small because the file puts 10% of equity in each trade: the best in-sample settings make +7% to +14% over two years on BTC and +2% to +4% over 18 months on gold.
- **Settings chosen on one half do not carry over:** of the 28 single settings chosen on one half, 9 were profitable on the other.
- **Closest: BTC 15m and gold 30m, each passing one of the two hold-outs.** On BTC 15m the 40 best of the first half are 65% profitable on the second, but only 13% the other way round. On gold 30m it is the reverse (68% from the second half to the first, 22% from the first to the second). The single settings chosen on one half were profitable on the other both ways there (+1.27% and +0.39%). On the first gold prices it was gold 1h, which now fails both.
- **Direction.** On BTC from 30m to 4h, inverted has more profitable settings (BTC 1h: 1,373 against 489). On gold, normal has more on 1m, 5m, 15m, 1h and 4h, inverted on 30m and 2h. Neither carries from one half to the other.
- **Gold 15m, where the published file sits:** 295 normal against 141 inverted profitable settings, and none passes. That agrees with the check of the published file above, which loses on this data.

### Data

Every setting of every timeframe, with its inputs, trades, net result, profit factor, drawdown and both halves: [`calibration_amvi_newdata.csv.gz`](calibration_amvi_newdata.csv.gz) (266,112 rows; `floor_ok` false marks trailing settings under the 1-minute noise floor, which were not counted).

### Limits

- The same limits as the by-timeframe section above: the reading of lower-timeframe requests, TradingView's limited intrabar history, no lot rounding, the short windows and the old gold data.
- Nothing here was compiled or run in TradingView.
