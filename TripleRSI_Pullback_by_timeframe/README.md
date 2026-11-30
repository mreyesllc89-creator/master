# Triple RSI Pullback: results by timeframe

File tested: [`Triple_RSI_Pullback_Strategy_FGF.pine`](../Triple_RSI_Pullback_Strategy_FGF.pine) at its defaults, with the FlashGold Direction Filter on. The strategy buys when RSI(5) is below 30 after three falling RSI values in a row, with the RSI 3 candles earlier below 60 and the close above the 200 SMA. It sells when RSI rises above 50. Each trade uses 100% of equity on a 10,000 account, and orders fill at the signal candle's close. There is no stop and no target.

## Normal vs inverted at the defaults

"Inverted" is the Update 1 option "Inverted direction: opposite side at the same entries". Each buy the filter allows opens a short instead, on the same candle at the same price, and the same RSI rule closes it. So inverted trades are the same candles as normal ones, with the opposite result before costs.

- **Data.** BTCUSD: Bitstamp, 2024-11-17 to 2026-11-17 (2 years). XAUUSD: Dukascopy, 2017-01-02 to 2018-06-19 (18 months).
- **"As TradingView shows"** uses the file's own Properties: commission 0.01% per side, no slippage.
- **"Realistic"** uses our costs: gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20. This strategy has no stop, target or trailing, and every order fills at a candle's close. So 1-minute fills change nothing here, and the two views differ by costs only.
- **Halves** are the trades entered in each half of the window, each half from a fresh 10,000 start (realistic costs). **Bold** = profitable in both halves.
- **The last column** is the same strategy with "Enable filter" off. That is your original file's behaviour.
- **How it was tested.** A new Python replica: two builds written independently agree on all 705,998 trades of 560 test cases. A third implementation and a copy of your 26-line original agree with them too. An audit against the Pine found no defect.

### BTCUSD

| TF | Trades | As TradingView shows: normal / inverted | Realistic: normal / inverted | Halves normal | Halves inverted | Win % normal / inverted | Max drawdown normal / inverted | Filter OFF, realistic: normal / inverted (trades) |
|---|---|---|---|---|---|---|---|---|
| 1m | 4,025 | -46.6% / -62.9% | -76.4% / -83.6% | -49.2% / -53.4% | -62.1% / -56.6% | 42% / 22% | 76.5% / 83.8% | -97.7% / -98.3% (9,688) |
| 5m | 326 | -6.3% / -6.5% | -12.3% / -12.5% | -8.8% / -3.9% | -5.0% / -7.9% | 58% / 29% | 13.3% / 13.3% | -33.5% / -72.1% (2,072) |
| 15m | 187 | +2.2% / -9.8% | -1.6% / -13.1% | +4.1% / -5.5% | -11.6% / -1.7% | 65% / 27% | 9.2% / 18.9% | -15.3% / -33.3% (685) |
| 30m | 140 | -11.8% / +6.2% | -14.2% / +3.2% | -9.2% / -5.6% | +3.3% / -0.09% | 61% / 35% | 15.7% / 10.7% | -21.8% / -1.7% (301) |
| 1h | 85 | +6.6% / -10.6% | +4.8% / -12.1% | +9.3% / -4.1% | -13.4% / +1.5% | 61% / 34% | 8.7% / 21.3% | +2.6% / -13.8% (131) |
| 2h | 51 | +6.5% / -8.7% | **+5.4%** / -9.7% | +2.8% / +2.5% | -5.7% / -4.2% | 61% / 39% | 7.8% / 13.2% | **+8.7%** / -13.5% (66) |
| 4h | 27 | +5.9% / -7.2% | **+5.3%** / -7.7% | +0.48% / +4.8% | -2.1% / -5.8% | 63% / 33% | 9.6% / 15.3% | **+5.1%** / -7.9% (32) |

### XAUUSD

| TF | Trades | As TradingView shows: normal / inverted | Realistic: normal / inverted | Halves normal | Halves inverted | Win % normal / inverted | Max drawdown normal / inverted | Filter OFF, realistic: normal / inverted (trades) |
|---|---|---|---|---|---|---|---|---|
| 1m | 1,751 | -23.5% / -31.9% | -27.7% / -35.4% | -15.6% / -14.4% | -20.8% / -18.5% | 24% / 14% | 27.8% / 35.6% | -54.8% / -63.2% (4,286) |
| 5m | 117 | -1.7% / -2.6% | -2.1% / -3.0% | -0.95% / -1.1% | -2.0% / -1.0% | 48% / 20% | 2.3% / 3.3% | -14.8% / -20.1% (879) |
| 15m | 81 | -0.00% / -3.0% | -0.25% / -3.3% | -1.1% / +0.80% | -0.53% / -2.7% | 68% / 21% | 1.8% / 4.2% | -2.1% / -10.5% (303) |
| 30m | 74 | -0.64% / -2.1% | -0.87% / -2.4% | -0.83% / -0.04% | -0.86% / -1.5% | 64% / 31% | 2.5% / 4.1% | -2.1% / -4.5% (152) |
| 1h | 43 | -1.9% / +0.44% | -2.0% / +0.30% | +0.75% / -2.8% | -1.9% / +2.3% | 56% / 37% | 4.3% / 3.4% | -2.6% / -0.29% (69) |
| 2h | 28 | -1.6% / +0.56% | -1.7% / +0.47% | +0.34% / -2.0% | -1.1% / +1.6% | 61% / 39% | 3.5% / 4.5% | -2.8% / +1.1% (38) |
| 4h | 18 | -0.89% / +0.10% | -0.95% / +0.04% | -0.74% / -0.21% | -0.00% / +0.04% | 67% / 33% | 3.0% / 3.4% | -0.67% / -0.43% (23) |

### What it shows

- **BTC 2h and 4h, normal direction, are the only defaults profitable in both halves:** +5.4% (51 trades) and +5.3% (27 trades) over two years, with the filter on. They are also profitable with the filter off (+8.7% and +5.1%) and with stressed costs (+3.8% and +4.5%). That is roughly 13 to 26 trades a year, too few to separate an edge from luck. The calibration below found no setting that holds up.
- **BTC 1h normal is +4.8%, but only from the first half** (+9.3%, then -4.1%).
- **Inverted loses almost everywhere.** It trades the same candles with the opposite result, so it pays twice the costs on a result that is the normal one reversed. The exceptions are small and positive in one half only: BTC 30m (+3.2%) and gold 1h / 2h / 4h (+0.30%, +0.47%, +0.04%).
- **1m and 5m lose in both directions on both pairs.** With the filter off, BTC 1m loses 97.7% of the account in 9,688 trades.
- **The filter mostly cuts losses.** It blocks most of the buy signals (BTC 1m: 4,025 trades instead of 9,688), which cuts the losses on the fast charts by half or more. On BTC 2h it costs a little (+5.4% with it, +8.7% without).
- **Gold figures are small** because gold moves little over the few candles a trade lasts (about 6 to 10 candles on average), and the 18-month window holds only 18 to 81 trades on 15m and above.

### Limits

- **Quantity rounding is assumed.** TradingView rounds a 100%-of-equity order down to the symbol's lot step. The replica uses 0.000001 BTC and whole ounces of gold (OANDA-style). If your gold symbol trades fractional ounces, gold results move a little (gold 1m with the filter off, as TradingView shows: -52.1% instead of -49.0%).
- **TradingView's report stops at about 9,000 trades**, and a 1-minute chart does not load two years without Deep Backtesting. BTC 1m with the filter off (9,688 trades) cannot be shown in full there.
- **Window edges.** The replica starts flat at the window start. A trade still open at the end is closed at the last close (one on BTC 5m and one on BTC 15m with the filter off); TradingView would leave it open.
- **RSI ties.** On a few candles the RSI comparison is a tie at the 14th decimal, which TradingView may round the other way (BTC 1m: 333 of 19,972 signal candles; BTC 2h: 2 of 126; none on 4h). It can change a handful of trades, mostly on 1m and 5m.
- Short windows and old gold data. Nothing here was compiled or run in TradingView.

## Calibration by timeframe, with the direction as an input

The file's inputs were searched per pair and timeframe, with "Inverted direction" as one of them: 322,560 backtests.

### What was searched

23,040 settings on every timeframe from 1m to 4h of BTCUSD and XAUUSD:

| Input | Values (default in bold) |
|---|---|
| RSI length | 2, 3, **5**, 8 |
| Trend MA length | 50, 100, **200**, 400 |
| Use EMA for the trend | **off (SMA)**, on |
| Buy when RSI below | 20, **30**, 40, 50 |
| RSI 3 candles ago below | **60**, 75, 90 |
| Sell when RSI above | 40, **50**, 60 |
| Direction filter | off, or on with "Filter timeframe" 15m, **1h** or 4h and "No-trade band" 0, **0.25** or 0.75 ATR. The parent and zone timeframes move with it (filter timeframe T: parent T, zones T / 2T / 4T, as the file's defaults are for 1h) |
| Inverted direction | **off**, on |

Your file's defaults are one of these settings, and so is your original file (the same settings with the filter off). Every setting was scored with realistic costs, on the two halves of the window separately. The rule that decides whether a setting passes is the same as for every other strategy, fixed before looking at the results: see the [ApexForge / HRD page](../ApexForge_HRD_by_timeframe/README.md#the-rule-rule-c). In short: profitable in both halves with 30+ trades in each, good neighbours, the 40 best settings of one half must hold up on the other half (both ways), the setting must beat its own inverted twin and survive stressed costs, and a setting chosen on one half alone must be profitable on the other half (both ways).

### Results

#### BTCUSD

| TF | Different results | Positive in both halves: normal / inverted | Typical result: normal / inverted | Best normal (halves, trades) | Best inverted (halves, trades) | Forward hold-out | Reverse hold-out | Chosen on one half, result on the other: first to second / second to first | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 1m | 22,645 | 0 / 0 | -81.4% / -82.7% | -0.6% (-0.2% / -0.4%, 70 trades) | -0.6% (-0.3% / -0.3%, 96 trades) | -2.3% vs -48.8%, 2% positive: FAIL | -2.0% vs -48.4%, 0% positive: FAIL | none / none | no setting: no setting is positive in both halves with 30+ trades in each |
| 5m | 21,367 | 100 / 11 | -20.1% / -35.7% | +7.5% (+3.0% / +4.4%, 168 trades) | +3.7% (+2.0% / +1.7%, 93 trades) | -2.7% vs -13.7%, 30% positive: FAIL | -1.9% vs -14.2%, 22% positive: FAIL | -5.2% / -0.1% | no setting: none of the 40 best candidates sits on a plateau |
| 15m | 19,313 | 1,421 / 35 | -2.7% / -21.7% | +17.3% (+7.9% / +8.7%, 183 trades) | +14.2% (+5.4% / +8.4%, 107 trades) | -9.1% vs -5.2%, 18% positive: FAIL | -4.7% vs -5.2%, 42% positive: FAIL | -7.0% / -10.7% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 30m | 18,741 | 261 / 201 | -9.0% / -7.9% | +19.3% (+8.2% / +10.3%, 181 trades) | +13.1% (+6.7% / +6.0%, 89 trades) | -5.4% vs -3.2%, 5% positive: FAIL | -2.3% vs -3.6%, 42% positive: FAIL | -3.4% / -5.6% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 1h | 17,717 | 297 / 45 | -3.8% / -8.5% | +23.0% (+14.2% / +7.6%, 110 trades) | +21.8% (+12.7% / +8.0%, 72 trades) | -13.4% vs -1.2%, 2% positive: FAIL | -15.9% vs -1.7%, 2% positive: FAIL | -16.2% / -15.3% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 2h | 15,859 | 1,280 / 6 | +6.6% / -14.5% | +31.1% (+15.1% / +13.9%, 82 trades) | +2.7% (+1.1% / +1.6%, 92 trades) | +0.2% vs -0.7%, 60% positive: pass | +5.0% vs +1.4%, 80% positive: pass | +3.4% / +1.0% | **rule passed**: rsiLen=8, maLen=200, useEma=True, entryLvl=50, priorLvl=75, fgfOn=True, fgfTf=15, fgfBandAtr=0, inv=False, exitLvl=60 |
| 4h | 14,747 | 11 / 0 | -3.6% / -4.8% | +23.7% (+10.2% / +12.2%, 67 trades) | +4.3% (-0.6% / +4.9%, 70 trades) | -3.8% vs +0.1%, 22% positive: FAIL | -5.7% vs -0.3%, 8% positive: FAIL | -11.5% / -1.9% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |

#### XAUUSD

| TF | Different results | Positive in both halves: normal / inverted | Typical result: normal / inverted | Best normal (halves, trades) | Best inverted (halves, trades) | Forward hold-out | Reverse hold-out | Chosen on one half, result on the other: first to second / second to first | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 1m | 22,062 | 0 / 0 | -32.0% / -37.1% | -0.4% (-0.2% / -0.2%, 65 trades) | -1.4% (-0.6% / -0.7%, 67 trades) | -0.7% vs -16.8%, 0% positive: FAIL | -0.5% vs -18.1%, 0% positive: FAIL | none / none | no setting: no setting is positive in both halves with 30+ trades in each |
| 5m | 20,117 | 4 / 1 | -6.2% / -10.0% | +2.0% (+1.0% / +1.0%, 69 trades) | +0.4% (+0.0% / +0.4%, 106 trades) | -3.1% vs -3.8%, 0% positive: FAIL | -2.1% vs -4.2%, 5% positive: FAIL | -6.1% / -1.8% | no setting: none of the 5 best candidates sits on a plateau |
| 15m | 18,705 | 42 / 77 | -3.2% / -4.7% | +1.5% (+0.7% / +0.8%, 163 trades) | +3.3% (+1.7% / +1.5%, 87 trades) | -2.8% vs -1.7%, 5% positive: FAIL | -4.5% vs -1.8%, 10% positive: FAIL | -3.2% / -6.5% | no setting: none of the 40 best candidates sits on a plateau |
| 30m | 17,951 | 133 / 69 | -2.6% / -3.7% | +3.6% (+1.7% / +1.9%, 118 trades) | +5.6% (+1.7% / +3.8%, 76 trades) | -4.4% vs -1.1%, 0% positive: FAIL | -4.5% vs -1.2%, 5% positive: FAIL | -3.4% / -7.8% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 1h | 15,379 | 0 / 1 | -2.9% / -2.0% | -0.2% (+0.5% / -0.7%, 78 trades) | +3.3% (+0.1% / +3.2%, 91 trades) | -7.6% vs +0.2%, 0% positive: FAIL | -5.5% vs -0.7%, 0% positive: FAIL | -5.0% / -5.7% | no setting: none of the 1 best candidates sits on a plateau |
| 2h | 14,165 | 0 / 4 | -3.0% / -0.6% | -0.3% (+0.2% / -0.5%, 70 trades) | +3.7% (+1.0% / +2.7%, 88 trades) | -2.5% vs -0.2%, 5% positive: FAIL | -2.0% vs -0.8%, 2% positive: FAIL | -3.0% / -1.0% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 4h | 12,249 | 0 / 0 | n/a / n/a | none | none | too few settings with 30+ trades per half: FAIL | too few settings with 30+ trades per half: FAIL | -0.6% / none | no setting: no setting is positive in both halves with 30+ trades in each |

### The one setting that passed: BTC 2h, refuted

BTC 2h passed the rule with: RSI length **8**, trend MA **200**, **EMA**, buy when RSI below **50**, RSI 3 candles ago below **75**, sell when RSI above **60**, filter on with "Filter timeframe" **15** (parent 15, zones 15 / 30 / 60) and band **0**, normal direction. On BTC 2h it made 93 trades (all long), **+32.3%** with realistic costs over two years (+12.9% and +17.2% in the two halves), win rate 71%, profit factor 1.54, worst drawdown 13.6%. A setting chosen on one half alone made +3.4% and +1.0% on the other half.

A pass is only a reason for independent reviewers to attack a setting. Two reviewers did, and **both refuted it**:

- **The numbers are right.** Both reproduced every figure exactly, one with an independent copy of the strategy. Costs and fills are not the problem.
- **No-edge data passes the rule just as easily.** The reviewers broke the link between the signals and price on this very grid 2,000 times and re-ran the rule each time. It passed 15.6% to 17.6% of the time, and the no-edge picks it chose were usually larger than this one (median +35% to +44%). Over the roughly 140 cells calibrated across all strategies, several chance passes are expected, so one pass is what no edge looks like.
- **It does not hold up on BTC's earlier years.** The exact setting on the earlier two-year windows of the same Bitstamp data: 2022-24 +49.9%, 2020-22 -21.8%, 2018-20 +70.3%, 2016-18 -20.2%, 2014-16 -34.6%. Run straight through 2014-11 to 2024-11 it made +4.2% in ten years, with a 48% drawdown.
- **It does not carry to other timeframes or gold.** The same inputs: BTC 1h -1.7%, BTC 30m -30.1%, BTC 15m -16.0%, BTC 4h +1.5% (36 trades), gold 1h -5.4%, gold 2h +2.1% (second half negative).
- **It depends on where the 2h candles start.** With the candles cut 30 minutes later the same setting makes +5.5% with a losing first half. Across the possible 15-minute offsets it ranges from +5.5% to +45.2%.
- **About ten trades carry it.** Without its 10 best trades it is -1.4%; without its 10 best entry days, -3.9%. The average trade is +0.32% after costs, and it is not statistically different from zero (t = 1.66).
- **Random entries do as well about 14% of the time.** Random long entries with the same holding times, on candles above the EMA 200 and allowed by the filter, beat it 14% of the time.
- **It is not just BTC rising.** BTC fell 28.5% over this window. Most normal settings on BTC 2h are profitable (82%), more than chance would give, but almost all of it is in the first year (Nov 2024 to Nov 2025), and it is absent on BTC 1h and 30m. That is a feature of this period, not of this setting.
- **The filter adds nothing here.** With the filter off the same inputs make +31.0%.
- **Costs.** At 0.15% per side, a typical retail fee, the first half turns negative; at 0.25% per side the whole result is -13.7%.

Verdict: **do not trade this setting.** The honest estimate of what the rule's choice earns on unseen data is its nested result, +1% to +3% per year, and even that is within chance.

### What it shows

- **No setting survives on any timeframe of either pair, in either direction.** Only BTC 2h passed the rule, and it was refuted above.
- **Inverted is rarely better.** On BTC 5m to 2h (30m aside), far fewer inverted settings are profitable in both halves than normal ones (BTC 2h: 6 against 1,280). Gold 15m, 1h and 2h lean inverted and gold 30m normal, but none of it holds up on the other half.
- **1m loses everywhere.** Not one of the 23,040 settings is profitable in both halves on BTC 1m or gold 1m.
- **Gold 4h has too few trades.** No setting reaches 30 trades in each half of the 18-month window.

### Data

Every setting of every timeframe, with its inputs, trades, net result, profit factor, drawdown and both halves: [`calibration_trsi.csv.gz`](calibration_trsi.csv.gz) (322,560 rows).

### Limits

- The windows are short: 2 years of BTC (2024-11 to 2026-11), 18 months of gold (2017-01 to 2018-06). The gold data is old.
- The search covers the six strategy inputs, the filter's timeframe and band, and the direction. The filter's other inputs stay at the file's defaults.
- Gold quantities are rounded down to whole ounces (see the limits above).
- Nothing here was compiled or run in TradingView.

