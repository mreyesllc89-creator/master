# GVLiveV2 FGF: one file per pair and timeframe

**Update 1 (2026-11-23).** Every file here now has the option "Inverted direction: opposite side at the same entries" (the last setting, off by default) and a title ending in `[Update 1]`. Off is exactly the previous version, so every result below still holds; nothing here was tested with the option on. See [UPDATES.md](../UPDATES.md).

**Update 2 (2026-12-16).** Every file here now carries the live-safe guard: the settings group "Live-safe guard (Update 2)" (the last group, both switches on by default: orders only at the candle close; stop if a past candle is calculated more than once) and a title ending in `[Update 2]`; no "Guard: ..." Data Window rows, the script is at TradingView's plot limit. The historical backtest is unchanged, so every result below still holds. These files recalculate after fills by design: keep Properties "On order fill" ticked, untick "On history bar tick". See [UPDATES.md](../UPDATES.md).

**Update 2.1 (2026-12-25).** Drawing fix only: the direction filter's level line is now placed by time, because the old way could stop the script on a live chart. These files were not at risk as delivered, because the filter is off by default. Titles end in `[Update 2.1]`. Orders, inputs and every result below are unchanged. Not compiled in TradingView. See [UPDATES.md](../UPDATES.md).

Same code as `GVLiveV2_Polymarket_PreCandle_Strategy_FGF.pine`; only the input defaults differ. Each file's header starts with a FRAGILITY block (what the result depends on), then the full record: data, costs, the rule, the hold-out in both directions, stressed costs, monthly spread and the sets it was compared with.

**Rule v3.1.** Per pair and timeframe, a setting is picked from the full input grid: among the settings positive in both halves of every dataset, the 40 best by worst half are scored by 0.5 x worst half + 0.5 x the mean worst half of their clone-free grid neighbours (at least 5 neighbours with a positive mean), and the best of them is the pick. It becomes the file's defaults only if choosing settings on one half and testing them on the other works in both directions: the 40 best beat 95% of random 40-setting draws from the same pool, also when counted as their distinct entry-overlap clusters; forward they are also at least 60% positive with a positive mean. The pick must also survive stressed costs. Otherwise a general set is used only if it passes its own robustness and plateau check, and the file says so in its title. Otherwise no file is published for that timeframe.

Costs: gold $0.30 spread per round trip; BTC 0.02% fee per side + $0.20 spread per round trip; no slippage. Stressed: gold $0.50 spread + 1 tick per side; BTC 0.035% per side + $0.20 + 1 tick per side. R = one stop distance. Results are in-sample; the hold-out columns are the out-of-sample guide.

**TradingView's own report** will differ: the strategy() properties have commission 0 and slippage 0, so TradingView shows the strategy with no costs at all.

## XAUUSD

| TF | File | Defaults | Result on the data | Without the 10 biggest trades | Stressed costs | Forward hold-out | Reverse hold-out |
|---|---|---|---|---|---|---|---|
| 10m | **no file** | no defensible setting (see below) | | | | 55% positive, +2.6R vs -3.5R; 27 clusters +1.2R vs -2.9R: FAIL | -5.2R vs -5.7R; 20 clusters -7.9R vs -3.8R: FAIL |
| 15m | **no file** | no defensible setting (see below) | | | | 12% positive, -30.6R vs -6.1R; 11 clusters -12.4R vs -2.3R: FAIL | +13.1R vs +4.0R; 8 clusters +15.5R vs +9.8R: pass |
| 30m | [GVLiveV2_FGF_XAUUSD_30m.pine](GVLiveV2_FGF_XAUUSD_30m.pine) | fallback: all-timeframe profile: EMA 5 / 13, trend EMA 200, RSI filter on, pre-candle Stop Next Candle, radar Chart, min vol score 0, vol rise 1, close location 0.65, trend direction on, SL 1.5 x ATR(14), TP 5R, no trail, no time stop, no $ daily lock, max 3 losing trades per day (Pine default, kept), direction filter off | VANTAGE XAUUSD +99.2R, 590 trades, PF 1.2, DD 36.0R | +49.1R | +89.6R | 88% positive, +23.5R vs -0.5R; 11 clusters +19.9R vs +4.1R: pass | -3.2R vs +9.1R; 8 clusters -20.7R vs +16.3R: FAIL |
| 45m | **no file** | no defensible setting (see below) | | | | 78% positive, +30.4R vs +18.0R; 17 clusters +38.8R vs +21.6R: pass | -23.1R vs -15.0R; 8 clusters -47.8R vs -7.9R: FAIL |
| 60m | [GVLiveV2_FGF_XAUUSD_60m.pine](GVLiveV2_FGF_XAUUSD_60m.pine) | **calibrated for this timeframe**: EMA 5 / 13, trend EMA 200, RSI filter off, pre-candle Market Next Candle, radar Chart, min vol score 35, vol rise 1, close location 0.75, trend direction off, SL 1 x ATR(14), TP 5R, no trail, no time stop, no $ daily lock, max 3 losing trades per day (Pine default, kept), direction filter off | OANDA XAUUSD +75.9R, 194 trades, PF 1.5, DD 16.5R; VANTAGE XAUUSD +132.3R, 490 trades, PF 1.33, DD 17.7R | +22.2R; +82.3R | +74.1R; +124.4R | 93% positive, +52.8R vs +0.7R; 16 clusters +40.3R vs +4.2R: pass | +11.8R vs +3.6R; 9 clusters +29.7R vs +11.2R: pass |
| 120m | [GVLiveV2_FGF_XAUUSD_120m.pine](GVLiveV2_FGF_XAUUSD_120m.pine) | fallback: master-file hourly defaults: EMA 8 / 21, trend EMA 100, RSI filter on, pre-candle Market Next Candle, radar Chart, min vol score 35, vol rise 1, close location 0.65, trend direction on, SL 1 x ATR(14), TP 5R, no trail, no time stop, no $ daily lock, max 3 losing trades per day (Pine default, kept), direction filter off | OANDA XAUUSD +36.8R, 82 trades, PF 1.57, DD 17.0R; VANTAGE XAUUSD +45.6R, 209 trades, PF 1.27, DD 21.7R | -14.2R; -4.3R | +36.2R; +43.2R | 55% positive, +1.1R vs +6.7R; 9 clusters +22.4R vs +11.3R: FAIL | +54.9R vs +5.4R; 10 clusters +43.9R vs +9.6R: pass |
| 240m | [GVLiveV2_FGF_XAUUSD_240m.pine](GVLiveV2_FGF_XAUUSD_240m.pine) | **calibrated for this timeframe**: EMA 5 / 13, trend EMA 100, RSI filter on, pre-candle Market Next Candle, radar Chart, min vol score 0, vol rise 0, close location 0.75, trend direction off, SL 0.5 x ATR(14), no target, trail: activate at 4 ATR of profit, distance 0.2 ATR, no time stop, no $ daily lock, max 3 losing trades per day (Pine default, kept), direction filter off | OANDA XAUUSD +86.2R, 219 trades, PF 1.46, DD 20.9R; VANTAGE XAUUSD +109.7R, 340 trades, PF 1.37, DD 30.2R | +10.3R; +33.8R | +83.3R; +104.2R | 65% positive, +18.7R vs +8.9R; 7 clusters +34.4R vs +14.6R: pass | +40.1R vs +10.9R; 5 clusters +44.7R vs +19.8R: pass |

## BTCUSD

| TF | File | Defaults | Result on the data | Without the 10 biggest trades | Stressed costs | Forward hold-out | Reverse hold-out |
|---|---|---|---|---|---|---|---|
| 1m | **no file** | no defensible setting (see below) | | | | 68% positive, +29.5R vs +40.5R; 14 clusters +23.3R vs +53.9R: FAIL | +63.1R vs +30.2R; 18 clusters +52.3R vs +39.1R: pass |
| 5m | [GVLiveV2_FGF_BTCUSD_5m.pine](GVLiveV2_FGF_BTCUSD_5m.pine) | **calibrated for this timeframe**: EMA 5 / 13, trend EMA 100, RSI filter on, pre-candle Stop Next Candle, radar Chart, min vol score 35, vol rise 0, close location 0.75, trend direction off, SL 2 x ATR(14), TP 5R, no trail, no time stop, no $ daily lock, max 3 losing trades per day (Pine default, kept), direction filter off | Bitfinex BTCUSD +509.6R, 2255 trades, PF 1.25, DD 68.6R | +459.8R | +190.8R | 97% positive, +186.1R vs +62.4R; 18 clusters +159.9R vs +71.7R: pass | +86.6R vs +22.9R; 7 clusters +99.1R vs +39.1R: pass |
| 15m | **no file** | no defensible setting (see below) | | | | 57% positive, +36.1R vs +6.7R; 6 clusters +43.6R vs +21.9R: FAIL | -8.9R vs +14.9R; 10 clusters -44.9R vs +23.4R: FAIL |
| 30m | [GVLiveV2_FGF_BTCUSD_30m.pine](GVLiveV2_FGF_BTCUSD_30m.pine) | **calibrated for this timeframe**: EMA 8 / 21, trend EMA 50, RSI filter on, pre-candle Market Next Candle, radar Chart, min vol score 40, vol rise 0, close location 0.65, trend direction on, SL 1 x ATR(14), TP 5R, no trail, no time stop, no $ daily lock, max 3 losing trades per day (Pine default, kept), direction filter off | Bitfinex BTCUSD +316.8R, 1134 trades, PF 1.33, DD 36.3R | +267.0R | +231.3R | 95% positive, +91.7R vs +17.0R; 9 clusters +75.9R vs +25.4R: pass | +39.8R vs +16.6R; 4 clusters +56.1R vs +28.9R: pass |
| 60m | [GVLiveV2_FGF_BTCUSD_60m.pine](GVLiveV2_FGF_BTCUSD_60m.pine) | **calibrated for this timeframe**: EMA 3 / 8, trend EMA 100, RSI filter on, pre-candle Market Next Candle, radar Chart, min vol score 35, vol rise 0, close location 0.65, trend direction on, SL 1 x ATR(14), no target, no trail, time stop 4 bars, no $ daily lock, max 3 losing trades per day (Pine default, kept), direction filter off | Bitfinex BTCUSD +250.0R, 1067 trades, PF 1.48, DD 20.7R | +63.0R | +190.7R | 100% positive, +64.1R vs +16.3R; 2 clusters +43.4R vs +35.3R: pass | +21.9R vs +8.3R; 7 clusters +21.8R vs +15.3R: pass |
| 120m | [GVLiveV2_FGF_BTCUSD_120m.pine](GVLiveV2_FGF_BTCUSD_120m.pine) | fallback: master-file hourly defaults: EMA 8 / 21, trend EMA 100, RSI filter on, pre-candle Market Next Candle, radar Chart, min vol score 35, vol rise 1, close location 0.65, trend direction on, SL 1 x ATR(14), TP 5R, no trail, no time stop, no $ daily lock, max 3 losing trades per day (Pine default, kept), direction filter off | Bitfinex BTCUSD +124.7R, 279 trades, PF 1.57, DD 29.1R | +74.9R | +116.8R | 95% positive, +65.6R vs +13.2R; 11 clusters +56.3R vs +16.7R: pass | -0.5R vs +6.9R; 5 clusters +8.2R vs +12.3R: FAIL |
| 240m | [GVLiveV2_FGF_BTCUSD_240m.pine](GVLiveV2_FGF_BTCUSD_240m.pine) | **calibrated for this timeframe**: EMA 8 / 21, trend EMA 50, RSI filter off, pre-candle Market Next Candle, radar Chart, min vol score 0, vol rise 1, close location 0.75, trend direction off, SL 0.5 x ATR(14), no target, no trail, time stop 4 bars, no $ daily lock, max 3 losing trades per day (Pine default, kept), direction filter off | Bitfinex BTCUSD +224.9R, 423 trades, PF 1.8, DD 15.3R | +54.1R | +207.9R | 100% positive, +125.6R vs +8.4R; 3 clusters +113.5R vs +17.9R: pass | +88.9R vs +8.8R; 3 clusters +83.3R vs +16.2R: pass |

## Timeframes without a file

- **XAUUSD 10m**: forward hold-out failed: only 55% positive (60% needed); reverse hold-out failed: cluster representatives -7.9R not above -3.8R (20 clusters); the general set (all-timeframe profile) failed its check: VANTAGE XAUUSD PF 1.09 (1.10 needed); not on a plateau (12 clone-free neighbours, mean worst half -5.8R).
- **XAUUSD 15m**: forward hold-out failed: only 12% positive (60% needed), mean not positive, mean -30.6R not above the random 95th percentile -6.1R, cluster representatives -12.4R not above -2.3R (11 clusters); the general set (all-timeframe profile) failed its check: VANTAGE XAUUSD PF 1.06 (1.10 needed).
- **XAUUSD 45m**: reverse hold-out failed: mean -23.1R not above -15.0R, cluster representatives -47.8R not above -7.9R (8 clusters); the general set (all-timeframe profile) failed its check: not on a plateau (12 clone-free neighbours, mean worst half -1.9R).
- **BTCUSD 1m**: forward hold-out failed: mean +29.5R not above the random 95th percentile +40.5R, cluster representatives +23.3R not above +53.9R (14 clusters); the general set (all-timeframe profile) failed its check: Bitfinex BTCUSD halves -499.2 / -709.5; Bitfinex BTCUSD PF 0.75 (1.10 needed); Bitfinex BTCUSD stressed -4280.5R; not in this timeframe's grid, so its plateau cannot be checked.
- **BTCUSD 15m**: forward hold-out failed: only 57% positive (60% needed); reverse hold-out failed: mean -8.9R not above +14.9R, cluster representatives -44.9R not above +23.4R (10 clusters); the general set (all-timeframe profile) failed its check: Bitfinex BTCUSD PF 1.05 (1.10 needed); Bitfinex BTCUSD stressed -71.1R.

## Revision history

- v1 (commit 18f2f62): 14 files, one per pair and timeframe, per-timeframe picks with a single first-half hold-out.
- v3 (commit 19384f7), after the first adversarial review: the replica booked trail exits beyond the target when the trail activation lay at or beyond it (the Pine fills the target first); the engine was fixed and those settings dropped (they had inflated the v1 XAUUSD 10m/15m/30m and BTCUSD 30m files by 34-73%). Random baselines became fair permutation tests, the hold-out had to pass both ways and the pick had to survive stressed costs. XAUUSD 10m/15m and BTCUSD 1m/15m were withdrawn; XAUUSD 30m/45m/120m and BTCUSD 120m became fallback files (10 files).
- v3.1 (this version), after the second review: the permutation test also counts the top 40 as distinct entry-overlap clusters, plateaus ignore clones, fallback sets must sit on a plateau (XAUUSD 45m withdrawn, 9 files), headers open with the fragility facts, the OANDA/VANTAGE overlap dates in the gold 60m/120m/240m files were corrected, and the live one-bar-early time stop and TradingView's zero-cost report are stated.

## Inverted direction (Update 1): results by timeframe on new data

This section is separate from everything above. The files and tables above were calibrated in October on TradingView exports (OANDA / VANTAGE gold, Bitfinex BTC 2018-2019) that are no longer available here. Below, the **master file** [`GVLiveV2_Polymarket_PreCandle_Strategy_FGF.pine`](../GVLiveV2_Polymarket_PreCandle_Strategy_FGF.pine) is run at its own defaults on the data used for the other strategies, with the new option off ("normal") and on ("inverted").

- **Data.** BTCUSD: Bitstamp, 2024-11-17 to 2026-11-17. XAUUSD: 2017-01-02 to 2018-06-19, complete prices (see the note on gold prices below).
- **Defaults.** EMA 8 / 21, trend EMA 100, pre-candle arm on with "Market Next Candle", stop 1 x ATR, target 5R, no trailing, at most 3 losing trades per New York day. In this file the direction filter is off by default; both states are shown.
- **Sizing** is the file's own: risk 1% of equity on a 100,000 account, at most 50 units. On gold every trade hits the 50-ounce cap, so the real risk is 0.01% to 0.25% of the account and the percentages are small. On BTC the 1% risk compounds, and -100% means the account could no longer size a trade.
- **"As TradingView shows"** has no costs at all: the file's Properties are commission 0 and slippage 0. **"1-minute fills with our costs"** is the realistic figure: stop and target checked on 1-minute candles, gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20.
- **How it was tested.** A new Python replica: two builds written independently agree on all 2.0 million trades of 1,440 test cases, and an auditor's own reference written from the Pine alone agrees on another 1.35 million trades and on every figure below. No defect was found. (The auditor's check of the gold figures was made on the earlier prices; the code is the same.)

**Gold prices (recalculated in December 2026).** The gold results in this section use complete prices: the bid of the Dukascopy ticks, and for the hour 00:00 to 01:00 UTC, which that source lacks on every day, 1-minute candles of a second source. The earlier version of this page used the same ticks without that hour, and the ask instead of the bid. Old and new numbers side by side, how much a few cents matter, and the code: [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). Bitcoin results are unchanged. The second source has its own volume count; for the filled hour it was scaled to the ticks of the hours around it, so the volume of that hour is an estimate.

### BTCUSD

| TF | Filter | Trades normal / inverted | As TradingView shows: normal / inverted | 1-minute fills with our costs: normal / inverted | Inverted, both halves (1-minute fills, our costs) | PF inverted (same) |
|---|---|---|---|---|---|---|
| 1m | off | 915 / 1,000 | +740.7% / +810.3% | -100.0% / **-100.0%** | -100.0% / -41.6% | 0.51 |
| 1m | on | 939 / 1,023 | +665.2% / +1,010.4% | -100.0% / **-100.0%** | -100.0% / -43.2% | 0.60 |
| 5m | off | 2,688 / 2,530 | +872.6% / +235.6% | -100.0% / **-100.0%** | -99.4% / -99.2% | 0.71 |
| 5m | on | 2,612 / 2,621 | +676.4% / +496.5% | -100.0% / **-100.0%** | -98.5% / -98.4% | 0.69 |
| 15m | off | 2,107 / 1,985 | +298.3% / +220.8% | -91.1% / **-90.1%** | -90.5% / +4.0% | 0.84 |
| 15m | on | 1,654 / 1,599 | +332.4% / +150.8% | -71.4% / **-82.9%** | -82.4% / -2.7% | 0.89 |
| 30m | off | 1,275 / 1,228 | +82.5% / +16.6% | -55.4% / **-67.7%** | -69.6% / +6.1% | 0.90 |
| 30m | on | 896 / 883 | +328.8% / +61.7% | +66.5% / **-35.4%** | -69.9% / +114.5% | 0.93 |
| 1h | off | 741 / 663 | -52.2% / +6.3% | -71.9% / **-32.3%** | +16.3% / -41.8% | 0.95 |
| 1h | on | 279 / 249 | -32.4% / -3.1% | -45.0% / **-19.2%** | -7.0% / -13.2% | 0.91 |
| 2h | off | 359 / 373 | +48.1% / +11.2% | +25.2% / **-6.6%** | +17.6% / -20.6% | 0.98 |
| 2h | on | 129 / 121 | -5.9% / +8.1% | -11.5% / **+2.1%** | +9.1% / -6.4% | 1.02 |
| 4h | off | 155 / 170 | +42.0% / -24.7% | +35.2% / **-28.5%** | +1.1% / -29.3% | 0.80 |
| 4h | on | 52 / 52 | +43.3% / -10.5% | +41.0% / **-11.9%** | -5.3% / -7.0% | 0.73 |

### XAUUSD

| TF | Filter | Trades normal / inverted | As TradingView shows: normal / inverted | 1-minute fills with our costs: normal / inverted | Inverted, both halves (1-minute fills, our costs) | PF inverted (same) | Same fills and costs, prices moved by about 10 cents at random, 24 runs: normal / inverted, lowest to highest |
|---|---|---|---|---|---|---|---|
| 1m | off | 1,659 / 1,666 | +1.1% / +2.3% | -23.8% / **-22.7%** | -11.9% / -12.2% | 0.33 | -28.5 to -26.6 / -27.6 to -24.9 |
| 1m | on | 1,602 / 1,609 | -0.6% / +1.8% | -24.6% / **-22.3%** | -11.7% / -12.0% | 0.37 | -28.3 to -25.8 / -27.1 to -22.3 |
| 5m | off | 1,512 / 1,477 | +0.5% / +0.8% | -22.2% / **-21.2%** | -10.8% / -11.7% | 0.61 | -30.1 to -18.4 / -27.8 to -19.2 |
| 5m | on | 1,378 / 1,369 | +0.8% / +2.1% | -19.9% / **-17.9%** | -9.5% / -9.3% | 0.67 | -26.2 to -17.3 / -30.1 to -19.7 |
| 15m | off | 1,021 / 1,028 | +4.0% / -1.2% | -10.9% / **-16.6%** | -8.6% / -8.8% | 0.76 | -14.8 to -8.0 / -20.0 to -9.9 |
| 15m | on | 773 / 808 | +0.9% / +1.2% | -10.4% / **-10.9%** | -8.8% / -2.3% | 0.80 | -15.6 to -6.8 / -18.4 to -10.3 |
| 30m | off | 625 / 596 | +2.2% / +11.0% | -7.2% / **+2.1%** | +0.5% / +1.6% | 1.04 | -12.8 to -5.8 / -4.5 to +5.4 |
| 30m | on | 420 / 419 | +7.7% / +5.4% | +1.4% / **-0.9%** | -3.8% / +3.0% | 0.98 | -4.0 to +1.9 / -5.8 to +2.9 |
| 1h | off | 327 / 341 | +4.9% / -5.9% | -0.0% / **-11.0%** | -3.7% / -7.6% | 0.74 | -3.9 to +2.1 / -13.1 to -4.6 |
| 1h | on | 123 / 133 | +6.7% / -0.7% | +4.9% / **-2.7%** | -1.7% / -1.0% | 0.84 | +1.1 to +6.1 / -3.8 to +1.7 |
| 2h | off | 199 / 184 | +1.3% / -7.8% | -1.7% / **-10.6%** | -4.5% / -6.4% | 0.67 | -3.6 to +1.0 / -11.0 to -7.0 |
| 2h | on | 78 / 73 | +1.3% / +2.2% | +0.2% / **+1.1%** | +2.6% / -1.5% | 1.09 | -1.9 to +2.1 / -0.4 to +4.8 |
| 4h | off | 85 / 90 | +0.1% / -7.4% | -1.2% / **-8.8%** | -5.6% / -3.3% | 0.61 | -2.8 to +5.4 / -12.7 to -4.9 |
| 4h | on | 36 / 36 | -2.6% / +4.5% | -3.1% / **+3.9%** | +0.9% / +3.0% | 1.51 | -2.7 to +6.0 / +0.2 to +5.0 |

The last column repeats the 1-minute result on 24 price sets in which every minute is moved by a random amount (normal distribution, standard deviation $0.10; the two real sources used here differ by 5 cents on average). It shows how much of a gold result hangs on a few cents. On 1m a move of that size is as large as the usual step from one close to the next, so there the moved runs are a noisier market, and the result on the unmoved prices can lie outside their range.

### What it shows

- **Normal is positive in both halves on four cells:** BTC 30m with the filter on (+66.5%, halves +53.3% / +8.6%, 896 trades), BTC 4h with the filter off (+35.2%, 155 trades) and on (+41.0%, 52 trades), and gold 1h with the filter on (+4.9%, 123 trades; +1.1% to +6.1% in the runs with moved prices, positive in both halves in 12 of 24).
- **Inverted is positive in both halves on two cells, both gold:** 4h with the filter on (+3.9%, 36 trades; +0.2% to +5.0% in the runs with moved prices, positive in both halves in 12 of 24) and 30m with the filter off (+2.1%, 596 trades; -4.5% to +5.4%, 2 of 24). On BTC from 30m up, inverted is mostly worse than normal.
- **Two gold gains of the first version are gone.** At the defaults (filter off), normal made +5.3% on 4h and +0.8% on 2h with the earlier prices; with complete prices it loses 1.2% and 1.7%.
- **These are single default runs,** several of them on few trades, and none has been through a hold-out test. The calibration with the direction as an input is a separate run.
- **1m and 5m lose in both directions.** On BTC the costs wipe the account; on gold they cost 18% to 25%.
- **BTC 1m to 15m "as TradingView shows" are not results.** Both directions show several hundred percent there with no costs, which no signal can explain: on those charts the stop is about the size of one candle and the backtest books it exactly at its level.

### Limits

- **Margin.** The file sets no margin, so TradingView's default of 100% applies, and on BTC most default positions below the 4h chart are larger than the account and would be refused. These results assume Properties > Margin is set low (about 1%), as the file's own sizing input assumes. Gold is not affected.
- **One TradingView behaviour could not be checked here, and it moves its own report.** After a stop or target, the file can enter again on the same candle. The replica fills that entry at the next candle's open, which is what happens live. TradingView's backtest may fill it inside the exit candle at an extreme price, and would then show more profit than the figures above, most of all for inverted.
- **The daily limit shapes the fast charts.** "3 losing trades per day" counts New York calendar days and is in force on about two thirds of the 5-minute candles, so the 1m and 5m results are mostly the hours after New York midnight.
- Short windows and old gold data, as for the other strategies. Nothing here was compiled or run in TradingView.

## Calibration by timeframe on the new data, with the direction as an input

The master file's inputs were searched per pair and timeframe on the new data (Bitstamp BTC 2024-2026, gold 2017-2018 with complete prices), with the Update 1 option "Inverted direction" as one of them: 290,304 backtests.

### What was searched

20,736 settings on every timeframe from 1m to 4h of BTCUSD and XAUUSD, the full product of:

| | Values |
|---|---|
| Signals | EMA pair 5 / 13 or 8 / 21; trend EMA 50, 100, 200; min vol score 0 or 35; min vol rise 0 or 1; close location 0.55, 0.65, 0.75; trend direction on or off |
| Filter and direction | filter off or on; normal or inverted |
| Entry and exits | pre-candle mode "Market Next Candle" or "Stop Next Candle"; stop 0.5, 1, 2 x ATR; exit: 5R target, a 4-candle time stop with no target, or an ATR trailing stop with no target; "3 losing trades per day" lock on or off |

- **Scoring.** 1-minute fills with costs (gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20), on the two halves of the window separately.
- **Sizing.** Risk 1% of equity per trade as in the file, but without the file's 50-unit cap, so that gold is not stuck at 50 ounces and the cap does not decide which setting looks best. A setting chosen this way is re-run with the file's own sizing before it counts. Margin is assumed low (about 1%), as the file's own sizing input assumes.

### The rule

The same rule as for ApexForge and HRD ([how it works and what its audit found](../ApexForge_HRD_by_timeframe/README.md#the-rule-rule-c)), plus the step added after that audit: the selection is repeated on one half only, and the setting it picks must be profitable on the other half and beat its direction-flipped twin there, both ways. A pick must also stay profitable in both halves with the file's own sizing. A pass is a reason to review a setting, never a reason to trade it.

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
| 1m | 20,723 | 0 / 0 | -100.00% / -100.00% | -99.89% (-97.38% / -95.90%, 2699 trades) | -100.00% (-99.53% / -99.52%, 2598 trades) | -98.09% vs -84.71%, 0% positive: FAIL | -100.00% vs -99.88%, 0% positive: FAIL | none / none | no setting: no setting is positive in both halves with 30+ trades in each |
| 5m | 20,736 | 0 / 0 | -100.00% / -100.00% | +8.12% (-2.96% / +11.42%, 2257 trades) | -60.57% (-38.72% / -35.65%, 2753 trades) | -53.50% vs -84.70%, 5% positive: FAIL | -81.40% vs -93.13%, 0% positive: FAIL | none / none | no setting: no setting is positive in both halves with 30+ trades in each |
| 15m | 20,733 | 218 / 118 | -94.19% / -99.58% | +383.19% (+169.08% / +79.57%, 2128 trades) | +204.46% (+61.43% / +88.60%, 805 trades) | +1.60% vs -60.21%, 55% positive: FAIL | -27.16% vs -65.79%, 22% positive: FAIL | +61.73% / +27.19% | no setting: stressed costs; forward hold-out failed; reverse hold-out failed |
| 30m | 20,718 | 778 / 186 | -54.36% / -80.25% | +216.97% (+61.26% / +96.56%, 1694 trades) | +149.02% (+58.34% / +57.27%, 402 trades) | -17.05% vs -35.04%, 25% positive: FAIL | -51.30% vs -26.52%, 2% positive: FAIL | +19.62% / -46.69% | no setting: stressed costs; forward hold-out failed; reverse hold-out failed; nested reverse pick failed |
| 1h | 19,185 | 1,892 / 165 | -18.96% / -45.66% | +269.22% (+91.26% / +93.05%, 472 trades) | +107.38% (+46.64% / +41.42%, 923 trades) | -13.24% vs -9.78%, 30% positive: FAIL | -26.73% vs -9.86%, 25% positive: FAIL | -53.53% / -61.22% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 2h | 15,388 | 1,308 / 328 | -8.95% / -32.15% | +147.54% (+57.15% / +57.52%, 502 trades) | +82.79% (+20.11% / +52.19%, 428 trades) | -9.54% vs -9.57%, 35% positive: FAIL | -2.06% vs -2.31%, 55% positive: FAIL | -6.37% / +45.05% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed |
| 4h | 12,580 | 1,159 / 349 | -7.43% / -16.44% | +166.31% (+51.69% / +75.57%, 203 trades) | +29.66% (+13.76% / +13.98%, 111 trades) | +6.03% vs -3.33%, 45% positive: FAIL | +28.07% vs -4.44%, 92% positive: pass | -34.80% / +51.66% | no setting: forward hold-out failed; nested forward pick failed |

#### XAUUSD

Complete prices (recalculated in December 2026). The first version of this table lacked the hour from 00:00 to 01:00 UTC on every day and used the ask instead of the bid; what changed is summed up in [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). The Bitcoin table is unchanged.

| TF | Different results | Positive in both halves: normal / inverted | Typical result: normal / inverted | Best normal (halves, trades) | Best inverted (halves, trades) | Forward hold-out | Reverse hold-out | Chosen on one half, result on the other: first to second / second to first | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 1m | 14,913 | 0 / 0 | -100.00% / -100.00% | -99.98% (-98.48% / -98.63%, 1532 trades) | -99.99% (-98.65% / -99.33%, 1540 trades) | -99.66% vs -96.75%, 0% positive: FAIL | -100.00% vs -99.86%, 0% positive: FAIL | none / none | no setting: no setting is positive in both halves with 30+ trades in each |
| 5m | 20,094 | 0 / 0 | -100.00% / -100.00% | -48.54% (-28.19% / -28.33%, 1368 trades) | -86.81% (-66.87% / -60.18%, 1018 trades) | -65.69% vs -89.66%, 0% positive: FAIL | -72.28% vs -90.67%, 0% positive: FAIL | none / none | no setting: no setting is positive in both halves with 30+ trades in each |
| 15m | 20,712 | 64 / 10 | -96.99% / -98.59% | +166.90% (+58.08% / +68.84%, 444 trades) | +101.65% (+25.49% / +60.69%, 504 trades) | +1.20% vs -66.50%, 45% positive: FAIL | -27.56% vs -69.17%, 18% positive: FAIL | +38.28% / -42.00% | no setting: none of the 40 best candidates sits on a plateau |
| 30m | 20,530 | 274 / 42 | -66.60% / -82.14% | +53.81% (+24.55% / +23.49%, 246 trades) | +75.24% (+34.32% / +30.46%, 325 trades) | -11.13% vs -41.44%, 25% positive: FAIL | -15.86% vs -43.11%, 28% positive: FAIL | +2.14% / -1.93% | no setting: none of the 40 best candidates sits on a plateau |
| 1h | 17,619 | 530 / 32 | -22.00% / -49.87% | +124.53% (+45.58% / +54.24%, 569 trades) | +45.72% (+21.81% / +19.63%, 170 trades) | -6.37% vs -19.21%, 28% positive: FAIL | -1.66% vs -13.62%, 45% positive: FAIL | +0.27% / -20.64% | no setting: forward hold-out failed; reverse hold-out failed; nested reverse pick failed |
| 2h | 14,103 | 389 / 202 | -17.69% / -29.54% | +83.73% (+41.03% / +30.28%, 258 trades) | +36.08% (+15.21% / +18.12%, 125 trades) | -9.01% vs -14.29%, 28% positive: FAIL | -8.68% vs -6.42%, 28% positive: FAIL | -6.09% / -13.93% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 4h | 11,143 | 688 / 189 | -3.26% / -18.59% | +83.80% (+42.39% / +29.08%, 204 trades) | +44.38% (+19.69% / +20.63%, 96 trades) | -24.96% vs -5.56%, 0% positive: FAIL | +6.27% vs +1.88%, 72% positive: pass | -16.90% / +0.18% | no setting: forward hold-out failed; nested forward pick failed; nested reverse pick failed |

**How firm are the best gold settings?** Each was run again on 24 price sets in which every minute is moved by about 10 cents at random. The last two columns show the best setting of the first version of this page (prices without the hour from 00:00 to 01:00 UTC, ask instead of bid) and what the same setting makes with complete prices.

| TF | Direction | Best setting with complete prices: net (halves) | Same setting, 24 moved runs: net, lowest to highest | Positive in both halves in | Best setting of the first version: halves then | The same setting with complete prices |
|---|---|---|---|---|---|---|
| 1m | normal | -99.98% (-98.48% / -98.63%) | -100.00% to -99.99% | 0 of 24 | -98.86% / -98.89% | -99.08% / -99.48% |
| 1m | inverted | -99.99% (-98.65% / -99.33%) | -100.00% to -99.97% | 0 of 24 | -98.70% / -99.16% | -97.69% / -99.51% |
| 5m | normal | -48.54% (-28.19% / -28.33%) | -92.73% to -50.37% | 0 of 24 | -34.80% / -26.64% | -49.50% / -50.97% |
| 5m | inverted | -86.81% (-66.87% / -60.18%) | -93.11% to -60.98% | 0 of 24 | -51.84% / -50.64% | -66.36% / -83.97% |
| 15m | normal | +166.90% (+58.08% / +68.84%) | -43.15% to +49.24% | 1 of 24 | +41.23% / +74.15% | +87.48% / +38.28% |
| 15m | inverted | +101.65% (+25.49% / +60.69%) | -68.39% to +74.71% | 0 of 24 | +18.56% / -3.56% | -30.35% / +51.26% |
| 30m | normal | +53.81% (+24.55% / +23.49%) | -29.39% to +69.72% | 5 of 24 | +68.56% / +47.01% | +36.06% / +9.16% |
| 30m | inverted | +75.24% (+34.32% / +30.46%) | -34.65% to +53.09% | 9 of 24 | +23.50% / +51.24% | +3.80% / +22.68% |
| 1h | normal | +124.53% (+45.58% / +54.24%) | -48.40% to +19.54% | 4 of 24 | +36.39% / +37.91% | +22.04% / +25.57% |
| 1h | inverted | +45.72% (+21.81% / +19.63%) | -12.53% to +55.67% | 11 of 24 | +21.75% / +16.73% | +5.67% / +19.83% |
| 2h | normal | +83.73% (+41.03% / +30.28%) | +0.89% to +148.27% | 23 of 24 | +35.99% / +33.67% | +17.66% / +32.52% |
| 2h | inverted | +36.08% (+15.21% / +18.12%) | +5.23% to +46.25% | 18 of 24 | +22.20% / +18.10% | +29.79% / -8.98% |
| 4h | normal | +83.80% (+42.39% / +29.08%) | +20.46% to +106.98% | 23 of 24 | +32.20% / +28.04% | the same setting is best |
| 4h | inverted | +44.38% (+19.69% / +20.63%) | +6.61% to +62.33% | 24 of 24 | +14.83% / +23.58% | -2.88% / -9.05% |

With complete prices another setting is best in 13 of the 14 cases. 9 of the earlier bests were profitable in both halves; with complete prices 7 of them still are. 10 new bests are profitable in both halves. In the moved runs one of them stays so every time, and 6 of them do so in fewer than half of the runs.

### What it shows

- **No setting passes on any timeframe of either pair, in either direction.**
- **1m and 5m: not one setting with 30+ trades per half is profitable in both halves,** on either pair. The typical setting there loses the whole account.
- **The best settings look very large only in-sample** (BTC 15m normal +383%, BTC 1h normal +269%, at 1% risk per trade compounding). Settings chosen on one half mostly do not carry over: of the 20 single settings chosen on one half, 9 were profitable on the other.
- **Closest: BTC 4h, normal.** From the second half to the first the 40 best average +28% and 93% of them are profitable. From the first half to the second they average +6.0%, but only 45% are profitable (60% needed), and the setting chosen on the first half alone lost 35% on the second.
- **Gold 4h also passes one of the two hold-outs** (it passed neither on the first gold prices). From the second half to the first the 40 best average +6.3% and 72% of them are profitable. From the first half to the second they average -25%, and not one of them is profitable.
- **BTC 15m:** the settings chosen on one half were profitable on the other in both directions (+62% and +27%), but both hold-outs fail and the setting the rule would pick loses with stressed costs.
- **Normal is clearly ahead of inverted** from 15m up on both pairs (BTC 1h: 1,892 normal against 165 inverted profitable settings; gold 1h: 530 against 32). It still does not carry from one half to the other.

### Data

Every setting of every timeframe, with its inputs, trades, net result, profit factor, drawdown and both halves: [`calibration_gvl_newdata.csv.gz`](calibration_gvl_newdata.csv.gz) (290,304 rows).

### Limits

- The same limits as the by-timeframe section above: margin, the same-candle re-entry TradingView may fill differently, the daily limit on New York days, the short windows and the old gold data.
- This search does not replace the October files above. Those were calibrated on other data and were not re-tested here.
- Nothing here was compiled or run in TradingView.
