# FlashGold Direction Strategy: results by timeframe

File tested: [`FlashGold_Direction_Strategy.pine`](../FlashGold_Direction_Strategy.pine). It trades the FlashGold Direction Filter's own decisions: by default it buys when a BUY ZONE starts and sells when a SELL ZONE starts, with a stop of 1 x ATR, a target of 3R, risk 0.5% of equity per trade on a 10,000 account.

## Normal vs inverted at the defaults

"Inverted" is the file's own input "Trade direction: Inverted", which it had before Update 1 (Update 1 only numbered the file). It takes the opposite side on the same candle with the same stop and target distances.

- **Data.** BTCUSD: Bitstamp, 2024-11-17 to 2026-11-17. XAUUSD: 2017-01-02 to 2018-06-19, complete prices (see the note on gold prices below).
- **The filter is always on.** This strategy trades the filter's zones, so with the filter off it takes no trade at all.
- **"As TradingView shows"** has no costs: the file's Properties are commission 0 and slippage 0. **"1-minute fills with our costs"** is the realistic figure: stop and target checked on 1-minute candles, gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20.
- **Trades** are counted on the 1-minute view; an account that can no longer size a trade stops trading there, so the counts can be lower than in TradingView's view.
- **How it was tested.** A new Python replica: two builds written independently agree on all 3.8 million trades of 1,760 test cases, and an audit against the Pine found no defect.

**Gold prices (recalculated in December 2026).** The gold results in this section use complete prices: the bid of the Dukascopy ticks, and for the hour 00:00 to 01:00 UTC, which that source lacks on every day, 1-minute candles of a second source. The earlier version of this page used the same ticks without that hour, and the ask instead of the bid. Old and new numbers side by side, how much a few cents matter, and the code: [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). Bitcoin results are unchanged.

### BTCUSD

| TF | Trades normal / inverted | As TradingView shows: normal / inverted | 1-minute fills with our costs: normal / inverted | Inverted, both halves (1-minute fills, our costs) | PF inverted (same) |
|---|---|---|---|---|---|
| 1m | 2,391 / 2,524 | +26,274% / +63,461% | -100.0% / **-100.0%** | -100.0% / -45.5% | 0.35 |
| 5m | 5,216 / 5,228 | +101.0% / +2,761% | -100.0% / **-100.0%** | -99.9% / -66.7% | 0.62 |
| 15m | 7,772 / 8,781 | -11.7% / +330.8% | -99.8% / **-99.7%** | -97.3% / -90.1% | 0.71 |
| 30m | 6,769 / 6,769 | -21.1% / +144.1% | -98.3% / **-95.3%** | -84.6% / -69.4% | 0.77 |
| 1h | 3,233 / 3,233 | -35.0% / +99.5% | -80.6% / **-44.4%** | -24.7% / -26.1% | 0.91 |
| 2h | 2,242 / 2,242 | -14.5% / +13.6% | -52.2% / **-36.6%** | -25.4% / -15.0% | 0.90 |
| 4h | 1,465 / 1,465 | +17.4% / +13.4% | -9.2% / **-12.0%** | -3.6% / -8.7% | 0.95 |

### XAUUSD

| TF | Trades normal / inverted | As TradingView shows: normal / inverted | 1-minute fills with our costs: normal / inverted | Inverted, both halves (1-minute fills, our costs) | PF inverted (same) | Same fills and costs, prices moved by about 10 cents at random, 24 runs: normal / inverted, lowest to highest |
|---|---|---|---|---|---|---|
| 1m | 2,611 / 2,753 | -76.5% / +144.5% | -100.0% / **-100.0%** | -100.0% / -21.0% | 0.15 | -100.0 / -100.0 |
| 5m | 4,701 / 5,274 | -74.4% / +116.3% | -100.0% / **-100.0%** | -100.0% / -98.0% | 0.34 | -100.0 / -100.0 |
| 15m | 4,488 / 4,488 | -40.0% / +28.6% | -99.9% / **-99.7%** | -94.3% / -94.1% | 0.50 | -99.8 to -99.5 / -99.7 to -99.4 |
| 30m | 3,135 / 3,135 | -36.3% / +8.1% | -96.3% / **-93.8%** | -76.1% / -74.1% | 0.58 | -95.4 to -92.0 / -94.5 to -91.9 |
| 1h | 1,539 / 1,539 | +30.6% / -12.9% | -50.4% / **-67.7%** | -47.2% / -38.8% | 0.68 | -61.8 to -35.3 / -75.0 to -61.2 |
| 2h | 1,075 / 1,075 | -12.4% / +19.4% | -46.7% / **-25.8%** | -18.7% / -8.7% | 0.87 | -50.9 to -24.7 / -46.7 to -21.4 |
| 4h | 723 / 723 | -16.4% / +25.4% | -33.4% / **-0.1%** | +6.3% / -6.0% | 1.00 | -35.7 to -22.9 / -23.3 to +5.6 |

The last column repeats the 1-minute result on 24 price sets in which every minute is moved by a random amount (normal distribution, standard deviation $0.10; the two real sources used here differ by 5 cents on average). It shows how much of a gold result hangs on a few cents. On 1m a move of that size is as large as the usual step from one close to the next, so there the moved runs are a noisier market, and the result on the unmoved prices can lie outside their range.

### What it shows

- **Every default setting loses with realistic costs, in both directions, on every timeframe of both pairs.** The least bad are gold 4h inverted (-0.1%; -23.3% to +5.6% in the runs with moved prices, and -2.7% on the earlier prices), BTC 4h normal (-9.2%) and BTC 4h inverted (-12.0%).
- **1m to 15m: the account is wiped out** in both directions on both pairs.
- **TradingView's own view favours inverted almost everywhere** (BTC 1h: -35.0% normal, +99.5% inverted, no costs). Most of that disappears with costs: the strategy trades often, and the costs are larger than the edge.
- **BTC 1m and 5m "as TradingView shows" are not results.** Without costs, both directions grow the account many times over by stacking the file's 50-unit maximum on a tiny stop; with costs the same settings lose everything.

### Limits

- **TradingView's report stops at about 9,000 trades**, and BTC 1m, 5m and 15m and gold 1m take more than that at the defaults.
- **Margin** (the file sets 1%) is not modelled: refused orders are only counted, and they matter only on BTC 1m.
- **Not reproduced:** rounding of prices to the tick, TradingView's own Bar Magnifier feed (the 1-minute view uses this data's 1-minute candles), seconds charts, anything live.
- Short windows and old gold data. Nothing here was compiled or run in TradingView.

## Calibration by timeframe, with the direction as an input

The file's inputs were searched per pair and timeframe, with "Trade direction: Inverted" as one of them: 302,400 backtests.

### What was searched

21,600 settings on every timeframe from 1m to 4h of BTCUSD and XAUUSD:

| | Values |
|---|---|
| Filter | filter timeframe 15, 60 or 240 (its parent and zone timeframes move with it); burst threshold 0.25, 0.5, 1.0 x ATR; no-trade band 0, 0.25, 0.75 x ATR; level at the entry price or the signal close; TDI trade-zone check on or off |
| Entry trigger | "Zone start", "Signal confirmed", or "New signal" (the last one ignores the band and the level) |
| Direction | normal ("Follow the filter") or inverted |
| Exits | "Exit when the zone ends" on or off; reverse on an opposite trigger on or off; stop 0.5, 1, 2 x ATR; exit: 3R target, 1.5R target, no target, or an ATR trailing stop |

- **The filter is on in every setting.** This strategy trades the filter's own zones; with the filter off it takes no trade.
- **Scoring.** 1-minute fills with costs (gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20), on the two halves of the window separately.
- **Sizing.** Risk 0.5% of equity per trade as in the file, but without the file's 50-unit cap; a chosen setting is re-run with the file's own sizing before it counts.

### The rule

The same rule as for ApexForge and HRD ([how it works and what its audit found](../ApexForge_HRD_by_timeframe/README.md#the-rule-rule-c)), plus the step added after that audit: the selection is repeated on one half only, and the setting it picks must be profitable on the other half and beat its direction-flipped twin there, both ways. A pass is a reason to review a setting, never a reason to trade it.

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
| 1m | 14,952 | 8 / 0 | -100.00% / -100.00% | +319.77% (+116.74% / +93.67%, 608 trades) | -18.25% (-10.22% / -8.94%, 910 trades) | -23.10% vs -76.02%, 22% positive: FAIL | -23.94% vs -92.75%, 20% positive: FAIL | none / +8.54% | no setting: none of the 8 best candidates sits on a plateau |
| 5m | 16,719 | 27 / 10 | -100.00% / -99.99% | +660.72% (+171.77% / +179.91%, 586 trades) | +114.40% (+34.93% / +58.89%, 1635 trades) | -7.53% vs -73.17%, 28% positive: FAIL | -18.63% vs -80.65%, 18% positive: FAIL | -4.24% / -10.24% | no setting: none of the 37 best candidates sits on a plateau |
| 15m | 16,677 | 93 / 49 | -95.13% / -90.49% | +260.49% (+66.27% / +116.81%, 321 trades) | +177.18% (+67.54% / +65.44%, 1079 trades) | -14.29% vs -53.95%, 35% positive: FAIL | -23.03% vs -55.24%, 15% positive: FAIL | -56.95% / -57.17% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 30m | 17,130 | 209 / 169 | -73.94% / -68.19% | +310.74% (+93.49% / +112.28%, 465 trades) | +407.06% (+203.24% / +67.22%, 1207 trades) | +3.46% vs -38.28%, 42% positive: FAIL | -19.05% vs -37.63%, 18% positive: FAIL | +64.85% / -45.76% | no setting: the direction-flipped twin does as well in a half; forward hold-out failed; reverse hold-out failed; nested reverse pick failed |
| 1h | 16,815 | 246 / 165 | -42.52% / -39.01% | +156.43% (+47.01% / +74.44%, 845 trades) | +67.02% (+26.45% / +32.09%, 769 trades) | -18.25% vs -21.08%, 18% positive: FAIL | -26.32% vs -21.30%, 10% positive: FAIL | -48.24% / -27.61% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 2h | 16,549 | 251 / 416 | -24.33% / -16.10% | +47.67% (+23.09% / +19.97%, 161 trades) | +70.66% (+26.49% / +34.93%, 511 trades) | -16.24% vs -10.29%, 12% positive: FAIL | -13.85% vs -10.58%, 28% positive: FAIL | +2.94% / +1.15% | no setting: none of the 40 best candidates sits on a plateau |
| 4h | 15,329 | 308 / 533 | -11.60% / -10.32% | +32.51% (+15.90% / +14.33%, 595 trades) | +165.25% (+57.10% / +68.84%, 433 trades) | +7.68% vs -4.46%, 50% positive: FAIL | +2.21% vs -5.03%, 42% positive: FAIL | -21.48% / -4.60% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |

#### XAUUSD

Complete prices (recalculated in December 2026). The first version of this table lacked the hour from 00:00 to 01:00 UTC on every day and used the ask instead of the bid; what changed is summed up in [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). The Bitcoin table is unchanged.

| TF | Different results | Positive in both halves: normal / inverted | Typical result: normal / inverted | Best normal (halves, trades) | Best inverted (halves, trades) | Forward hold-out | Reverse hold-out | Chosen on one half, result on the other: first to second / second to first | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 1m | 12,956 | 0 / 3 | -100.00% / -100.00% | -32.98% (-19.24% / -17.01%, 155 trades) | +17.82% (+7.39% / +9.71%, 295 trades) | -25.72% vs -81.67%, 15% positive: FAIL | -31.53% vs -91.42%, 15% positive: FAIL | none / none | no setting: none of the 3 best candidates sits on a plateau |
| 5m | 16,579 | 7 / 10 | -99.95% / -99.84% | +30.98% (+21.87% / +7.48%, 326 trades) | +28.03% (+11.72% / +14.60%, 166 trades) | -16.77% vs -73.26%, 22% positive: FAIL | -28.05% vs -76.89%, 5% positive: FAIL | none / -14.86% | no setting: none of the 17 best candidates sits on a plateau |
| 15m | 16,492 | 42 / 20 | -90.21% / -88.20% | +58.93% (+25.01% / +27.13%, 500 trades) | +41.95% (+18.91% / +19.38%, 170 trades) | -18.80% vs -53.55%, 20% positive: FAIL | -23.69% vs -52.47%, 15% positive: FAIL | -3.29% / -14.40% | no setting: none of the 40 best candidates sits on a plateau |
| 30m | 16,994 | 141 / 39 | -64.64% / -66.69% | +41.55% (+18.78% / +19.17%, 141 trades) | +68.06% (+14.29% / +47.05%, 184 trades) | -13.11% vs -37.72%, 10% positive: FAIL | -14.51% vs -36.63%, 12% positive: FAIL | -1.43% / -19.68% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 1h | 16,636 | 204 / 50 | -37.72% / -41.27% | +46.31% (+26.33% / +15.82%, 90 trades) | +37.06% (+15.96% / +18.19%, 243 trades) | -13.92% vs -23.36%, 25% positive: FAIL | -16.18% vs -21.13%, 8% positive: FAIL | +0.59% / -35.36% | no setting: forward hold-out failed; reverse hold-out failed; nested reverse pick failed |
| 2h | 16,851 | 419 / 102 | -18.06% / -26.55% | +35.96% (+16.14% / +17.07%, 187 trades) | +31.60% (+13.39% / +16.05%, 314 trades) | -5.75% vs -12.50%, 30% positive: FAIL | -1.83% vs -11.86%, 48% positive: FAIL | -4.50% / +13.49% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed |
| 4h | 15,656 | 721 / 213 | -7.32% / -14.74% | +61.85% (+22.45% / +32.17%, 190 trades) | +34.19% (+12.20% / +19.59%, 133 trades) | -2.32% vs -5.55%, 38% positive: FAIL | +6.15% vs -4.87%, 70% positive: pass | -20.57% / +8.63% | no setting: forward hold-out failed; nested forward pick failed |

**How firm are the best gold settings?** Each was run again on 24 price sets in which every minute is moved by about 10 cents at random. The last two columns show the best setting of the first version of this page (prices without the hour from 00:00 to 01:00 UTC, ask instead of bid) and what the same setting makes with complete prices.

| TF | Direction | Best setting with complete prices: net (halves) | Same setting, 24 moved runs: net, lowest to highest | Positive in both halves in | Best setting of the first version: halves then | The same setting with complete prices |
|---|---|---|---|---|---|---|
| 1m | normal | -32.98% (-19.24% / -17.01%) | -36.28% to -29.05% | 0 of 24 | -19.56% / -20.49% | the same setting is best |
| 1m | inverted | +17.82% (+7.39% / +9.71%) | -36.84% to +70.68% | 4 of 24 | -12.40% / -13.36% | the same setting is best |
| 5m | normal | +30.98% (+21.87% / +7.48%) | -8.62% to +63.41% | 14 of 24 | +33.87% / +13.08% | +12.51% / -15.96% |
| 5m | inverted | +28.03% (+11.72% / +14.60%) | -16.20% to +23.96% | 7 of 24 | +10.73% / +16.27% | +3.07% / +14.05% |
| 15m | normal | +58.93% (+25.01% / +27.13%) | +19.35% to +59.22% | 24 of 24 | +74.22% / +129.04% | -18.38% / -10.89% |
| 15m | inverted | +41.95% (+18.91% / +19.38%) | +7.08% to +47.34% | 18 of 24 | +23.16% / +33.38% | -5.88% / -15.10% |
| 30m | normal | +41.55% (+18.78% / +19.17%) | -17.10% to +80.72% | 9 of 24 | +24.09% / +31.77% | +0.16% / +13.17% |
| 30m | inverted | +68.06% (+14.29% / +47.05%) | +13.35% to +62.15% | 11 of 24 | +18.26% / +13.82% | +5.74% / +15.70% |
| 1h | normal | +46.31% (+26.33% / +15.82%) | +15.97% to +59.28% | 23 of 24 | +31.24% / +17.24% | +7.80% / -2.73% |
| 1h | inverted | +37.06% (+15.96% / +18.19%) | +6.40% to +46.69% | 23 of 24 | +11.78% / +11.73% | +6.47% / +11.04% |
| 2h | normal | +35.96% (+16.14% / +17.07%) | +20.68% to +42.43% | 24 of 24 | +25.13% / +26.46% | +11.92% / +14.70% |
| 2h | inverted | +31.60% (+13.39% / +16.05%) | -40.73% to +3.04% | 1 of 24 | +9.89% / +7.16% | +2.86% / +2.22% |
| 4h | normal | +61.85% (+22.45% / +32.17%) | -8.87% to +40.54% | 15 of 24 | +29.91% / +43.06% | +29.16% / +20.16% |
| 4h | inverted | +34.19% (+12.20% / +19.59%) | -17.17% to +18.99% | 8 of 24 | +13.23% / +17.98% | +18.03% / +8.02% |

With complete prices another setting is best in 12 of the 14 cases. 12 of the earlier bests were profitable in both halves; with complete prices 8 of them still are. 13 new bests are profitable in both halves. In the moved runs 2 of them stay so every time, and 6 of them do so in fewer than half of the runs.

### What it shows

- **No setting passes on any timeframe of either pair, in either direction.**
- **The typical setting loses on every timeframe, in both directions.** On 1m and 5m most settings lose the whole account.
- **Gold 1m, inverted: a profit that a few cents take away.** With complete prices 3 settings are now profitable in both halves there. The best makes +18%. In the runs with moved prices it makes anything from -37% to +71%, a profit in 7 of 24. With stressed costs ($0.50 + 1 tick per side) it loses 18%. In four earlier periods of the same length, starting in January 2012, 2013, 2014 and 2015, it makes +80%, +28%, -14% and -22%. It cannot be relied on.
- **The best settings look very large only in-sample** (BTC 5m normal +661%, BTC 30m inverted +407%, at 0.5% risk per trade compounding). Settings chosen on one half do not carry over: of the 40 best of one half, at most 50% are profitable on the other (one exception, gold 4h, see below), and of the 24 single settings chosen on one half, 7 were profitable on the other.
- **Closest: gold 4h, which passes one of the two hold-outs.** The 40 best of the second half average +6.2% on the first, and 70% of them are profitable. The other way round it fails: -2.3%, and only 38% profitable. The single settings chosen on one half made -20.6% and +8.6% on the other. On the first gold prices this cell passed neither.
- **Also near: BTC 4h and BTC 2h.** On BTC 4h the 40 best of the first half average +7.7% on the second, but only 50% of them are profitable (60% needed). On BTC 2h the settings chosen on one half were profitable on the other in both directions (+2.9% and +1.1%), but no setting has enough profitable neighbours and both hold-outs fail.
- **Direction.** On gold, normal has more profitable settings than inverted on 15m, 30m, 1h, 2h and 4h (4h: 721 against 213), and inverted on 1m and 5m. On BTC it goes both ways: normal on 5m to 1h, inverted on 2h and 4h. Neither carries from one half to the other.

### Data

Every setting of every timeframe, with its inputs, trades, net result, profit factor, drawdown and both halves: [`calibration_fgds.csv.gz`](calibration_fgds.csv.gz) (302,400 rows).

### Limits

- The same limits as the by-timeframe section above: margin is not modelled, TradingView's report stops at about 9,000 trades, the windows are short and the gold data is old.
- Nothing here was compiled or run in TradingView.
