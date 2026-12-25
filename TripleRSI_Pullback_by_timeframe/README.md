# Triple RSI Pullback: results by timeframe

File tested: [`Triple_RSI_Pullback_Strategy_FGF.pine`](../Triple_RSI_Pullback_Strategy_FGF.pine) at its defaults, with the FlashGold Direction Filter on. The strategy buys when RSI(5) is below 30 after three falling RSI values in a row, with the RSI 3 candles earlier below 60 and the close above the 200 SMA. It sells when RSI rises above 50. Each trade uses 100% of equity on a 10,000 account, and orders fill at the signal candle's close. There is no stop and no target.

## Normal vs inverted at the defaults

"Inverted" is the Update 1 option "Inverted direction: opposite side at the same entries". Each buy the filter allows opens a short instead, on the same candle at the same price, and the same RSI rule closes it. So inverted trades are the same candles as normal ones, with the opposite result before costs.

- **Data.** BTCUSD: Bitstamp, 2024-11-17 to 2026-11-17 (2 years). XAUUSD: 2017-01-02 to 2018-06-19 (18 months), complete prices (see the note on gold prices below).
- **"As TradingView shows"** uses the file's own Properties: commission 0.01% per side, no slippage.
- **"Realistic"** uses our costs: gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20. This strategy has no stop, target or trailing, and every order fills at a candle's close. So 1-minute fills change nothing here, and the two views differ by costs only.
- **Halves** are the trades entered in each half of the window, each half from a fresh 10,000 start (realistic costs). **Bold** = profitable in both halves.
- **The last column** is the same strategy with "Enable filter" off. That is your original file's behaviour.
- **How it was tested.** A new Python replica: two builds written independently agree on all 705,998 trades of 560 test cases. A third implementation and a copy of your 26-line original agree with them too. An audit against the Pine found no defect.

**Gold prices (recalculated in December 2026).** The gold results in this section use complete prices: the bid of the Dukascopy ticks, and for the hour 00:00 to 01:00 UTC, which that source lacks on every day, 1-minute candles of a second source. The earlier version of this page used the same ticks without that hour, and the ask instead of the bid. Old and new numbers side by side, how much a few cents matter, and the code: [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). Bitcoin results are unchanged.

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

| TF | Trades | As TradingView shows: normal / inverted | Realistic: normal / inverted | Halves normal | Halves inverted | Win % normal / inverted | Max drawdown normal / inverted | Filter OFF, realistic: normal / inverted (trades) | Realistic, filter on, prices moved by about 10 cents at random, 24 runs: normal / inverted, lowest to highest |
|---|---|---|---|---|---|---|---|---|---|
| 1m | 1,884 | -27.0% / -31.8% | -31.9% / -35.8% | -18.7% / -16.2% | -20.6% / -19.2% | 21% / 15% | 31.9% / 36.0% | -56.6% / -65.1% (4,578) | -15.0 to -11.4 / -36.7 to -33.0 |
| 5m | 157 | -2.2% / -3.6% | -2.7% / -4.1% | -1.8% / -0.98% | -1.9% / -2.2% | 50% / 20% | 3.2% / 4.1% | -14.6% / -22.2% (940) | -3.3 to -0.15 / -6.0 to -2.7 |
| 15m | 103 | +0.06% / -3.9% | -0.27% / -4.2% | -1.4% / +1.1% | -0.78% / -3.4% | 65% / 19% | 2.1% / 5.0% | -3.7% / -9.3% (314) | -1.5 to +1.4 / -5.5 to -2.5 |
| 30m | 81 | +0.69% / -3.7% | +0.44% / -4.0% | +0.34% / +0.10% | -2.1% / -1.9% | 65% / 30% | 1.5% / 5.2% | -0.60% / -6.2% (161) | -3.5 to +2.7 / -5.8 to +0.36 |
| 1h | 48 | -0.77% / -1.1% | -0.93% / -1.2% | +0.13% / -1.1% | -1.5% / +0.27% | 56% / 42% | 2.9% / 3.0% | -3.2% / +0.02% (72) | -4.8 to -0.33 / -1.5 to +2.7 |
| 2h | 28 | -0.55% / -0.32% | -0.64% / -0.41% | +1.5% / -2.1% | -2.1% / +1.7% | 64% / 36% | 3.5% / 4.4% | -1.2% / -0.29% (40) | -3.9 to +0.79 / -1.7 to +2.5 |
| 4h | 18 | -1.7% / +0.83% | -1.8% / +0.77% | -1.5% / -0.23% | +0.79% / -0.03% | 56% / 39% | 3.9% / 3.8% | -1.2% / -0.07% (23) | -3.3 to +0.45 / -1.1 to +2.3 |

The last column repeats the 1-minute result on 24 price sets in which every minute is moved by a random amount (normal distribution, standard deviation $0.10; the two real sources used here differ by 5 cents on average). It shows how much of a gold result hangs on a few cents. On 1m a move of that size is as large as the usual step from one close to the next. It adds small dips that are gone a minute later, which is just what this strategy buys, so on 1m the normal direction loses much less in the moved runs than on the unmoved prices. That is a property of the added noise, not of gold.

### What it shows

- **BTC 2h and 4h, normal direction, are the only BTC defaults profitable in both halves:** +5.4% (51 trades) and +5.3% (27 trades) over two years, with the filter on. They are also profitable with the filter off (+8.7% and +5.1%) and with stressed costs (+3.8% and +4.5%). That is roughly 13 to 26 trades a year, too few to separate an edge from luck. The calibration below found no setting that holds up.
- **BTC 1h normal is +4.8%, but only from the first half** (+9.3%, then -4.1%).
- **Gold 30m normal is the one gold default profitable in both halves:** +0.44% over 18 months, 81 trades, halves +0.34% / +0.10%. That is not a finding: the same setting lost 0.87% on the earlier prices of this page, and in the runs with moved prices it makes -3.5% to +2.7% and is positive in both halves in 6 of 24.
- **Inverted loses almost everywhere.** It trades the same candles with the opposite result, so it pays twice the costs on a result that is the normal one reversed. The exceptions are small and positive in one half only: BTC 30m (+3.2%) and gold 4h (+0.77%). (On the earlier prices gold 1h and 2h were slightly positive too; now they lose.)
- **1m and 5m lose in both directions on both pairs.** With the filter off, BTC 1m loses 97.7% of the account in 9,688 trades.
- **The filter mostly cuts losses.** It blocks most of the buy signals (BTC 1m: 4,025 trades instead of 9,688), which cuts the losses on the fast charts by half or more. On BTC 2h it costs a little (+5.4% with it, +8.7% without).
- **Gold figures are small** because gold moves little over the few candles a trade lasts (about 6 to 9 candles on average), and the 18-month window holds only 18 to 103 trades on 15m and above.

### Limits

- **Quantity rounding is assumed.** TradingView rounds a 100%-of-equity order down to the symbol's lot step. The replica uses 0.000001 BTC and whole ounces of gold (OANDA-style). If your gold symbol trades fractional ounces, gold results move a little (gold 1m with the filter off, as TradingView shows: -54.4% instead of -50.8%).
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

Complete prices (recalculated in December 2026). The first version of this table lacked the hour from 00:00 to 01:00 UTC on every day and used the ask instead of the bid; what changed is summed up in [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). The Bitcoin table is unchanged.

| TF | Different results | Positive in both halves: normal / inverted | Typical result: normal / inverted | Best normal (halves, trades) | Best inverted (halves, trades) | Forward hold-out | Reverse hold-out | Chosen on one half, result on the other: first to second / second to first | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 1m | 22,109 | 0 / 0 | -34.2% / -38.5% | -0.0% (-0.2% / +0.2%, 61 trades) | +0.3% (+0.9% / -0.6%, 71 trades) | -1.2% vs -17.3%, 2% positive: FAIL | -0.8% vs -19.6%, 0% positive: FAIL | none / none | no setting: no setting is positive in both halves with 30+ trades in each |
| 5m | 21,175 | 29 / 0 | -6.2% / -10.9% | +0.9% (+0.5% / +0.4%, 80 trades) | +0.0% (+0.0% / -0.0%, 86 trades) | -1.3% vs -4.1%, 5% positive: FAIL | -0.3% vs -4.3%, 60% positive: FAIL | -1.4% / none | no setting: none of the 29 best candidates sits on a plateau |
| 15m | 18,865 | 39 / 32 | -3.3% / -4.7% | +2.1% (+1.4% / +0.7%, 90 trades) | +2.8% (+1.4% / +1.4%, 69 trades) | -4.0% vs -1.8%, 0% positive: FAIL | -6.1% vs -1.8%, 0% positive: FAIL | -3.1% / -8.0% | no setting: none of the 40 best candidates sits on a plateau |
| 30m | 18,215 | 123 / 29 | -2.5% / -4.0% | +4.3% (+2.3% / +2.0%, 115 trades) | +2.9% (+1.1% / +1.8%, 71 trades) | -2.6% vs -1.3%, 12% positive: FAIL | -4.0% vs -1.4%, 5% positive: FAIL | -3.4% / -3.0% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 1h | 15,967 | 18 / 4 | -2.0% / -2.9% | +1.5% (+0.7% / +0.8%, 69 trades) | +0.8% (+0.3% / +0.5%, 81 trades) | -3.6% vs -0.2%, 0% positive: FAIL | -5.2% vs -0.7%, 0% positive: FAIL | -4.1% / -6.9% | no setting: none of the 22 best candidates sits on a plateau |
| 2h | 14,112 | 2 / 18 | -1.9% / -2.0% | +0.4% (+0.0% / +0.4%, 78 trades) | +3.1% (+1.4% / +1.7%, 68 trades) | -2.7% vs -0.2%, 0% positive: FAIL | -2.8% vs -0.6%, 8% positive: FAIL | -3.9% / +0.9% | no setting: stressed costs; forward hold-out failed; reverse hold-out failed; nested forward pick failed |
| 4h | 12,509 | 0 / 0 | n/a / n/a | none | none | too few settings with 30+ trades per half: FAIL | too few settings with 30+ trades per half: FAIL | +2.2% / none | no setting: no setting is positive in both halves with 30+ trades in each |

**How firm are the best gold settings?** Each was run again on 24 price sets in which every minute is moved by about 10 cents at random. The last two columns show the best setting of the first version of this page (prices without the hour from 00:00 to 01:00 UTC, ask instead of bid) and what the same setting makes with complete prices.

| TF | Direction | Best setting with complete prices: net (halves) | Same setting, 24 moved runs: net, lowest to highest | Positive in both halves in | Best setting of the first version: halves then | The same setting with complete prices |
|---|---|---|---|---|---|---|
| 1m | normal | -0.0% (-0.2% / +0.2%) | +0.1% to +1.1% | 18 of 24 | -0.2% / -0.2% | -0.4% / -0.2% |
| 1m | inverted | +0.3% (+0.9% / -0.6%) | -1.1% to +1.2% | 1 of 24 | -0.6% / -0.7% | -0.4% / -0.8% |
| 5m | normal | +0.9% (+0.5% / +0.4%) | -1.1% to +1.6% | 13 of 24 | +1.0% / +1.0% | +1.6% / +0.1% |
| 5m | inverted | +0.0% (+0.0% / -0.0%) | -2.8% to +0.6% | 1 of 24 | +0.0% / +0.4% | -0.5% / -0.4% |
| 15m | normal | +2.1% (+1.4% / +0.7%) | -0.4% to +2.6% | 17 of 24 | +0.7% / +0.8% | +2.3% / -0.5% |
| 15m | inverted | +2.8% (+1.4% / +1.4%) | -0.9% to +5.6% | 15 of 24 | +1.7% / +1.5% | +1.0% / +1.0% |
| 30m | normal | +4.3% (+2.3% / +2.0%) | +1.5% to +5.5% | 23 of 24 | +1.7% / +1.9% | +1.4% / +0.6% |
| 30m | inverted | +2.9% (+1.1% / +1.8%) | -0.9% to +4.9% | 16 of 24 | +1.7% / +3.8% | +0.1% / +3.9% |
| 1h | normal | +1.5% (+0.7% / +0.8%) | -2.8% to +3.0% | 1 of 24 | +0.5% / -0.7% | +0.3% / +0.5% |
| 1h | inverted | +0.8% (+0.3% / +0.5%) | -3.8% to +1.8% | 1 of 24 | +0.1% / +3.2% | -1.3% / +2.5% |
| 2h | normal | +0.4% (+0.0% / +0.4%) | -1.0% to +3.8% | 3 of 24 | +0.2% / -0.5% | the same setting is best |
| 2h | inverted | +3.1% (+1.4% / +1.7%) | -0.3% to +5.0% | 18 of 24 | +1.0% / +2.7% | -1.3% / -0.2% |
| 4h | normal | none with 30+ trades in each half | | | | |
| 4h | inverted | none with 30+ trades in each half | | | | |

With complete prices another setting is best in 11 of the 12 cases. 8 of the earlier bests were profitable in both halves; with complete prices 4 of them still are. 9 new bests are profitable in both halves. In the moved runs none of them stays so every time, and 3 of them do so in fewer than half of the runs.

### The one setting that passed: BTC 2h, refuted

BTC 2h passed the rule with: RSI length **8**, trend MA **200**, **EMA**, buy when RSI below **50**, RSI 3 candles ago below **75**, sell when RSI above **60**, filter on with "Filter timeframe" **15** (parent 15, zones 15 / 30 / 60) and band **0**, normal direction. On BTC 2h it made 93 trades (all long), **+32.3%** with realistic costs over two years (+12.9% and +17.2% in the two halves), win rate 71%, profit factor 1.54, worst drawdown 13.6%. A setting chosen on one half alone made +3.4% and +1.0% on the other half.

A pass is only a reason for independent reviewers to attack a setting. Two reviewers did, and **both refuted it**:

- **The numbers are right.** Both reproduced every figure exactly, one with an independent copy of the strategy. Costs and fills are not the problem.
- **No-edge data passes the rule just as easily.** The reviewers broke the link between the signals and price on this very grid 2,000 times and re-ran the rule each time. It passed 15.6% to 17.6% of the time, and the no-edge picks it chose were usually larger than this one (median +35% to +44%). Over the roughly 140 cells calibrated across all strategies, several chance passes are expected, so one pass is what no edge looks like.
- **It does not hold up on BTC's earlier years.** The exact setting on the earlier two-year windows of the same Bitstamp data: 2022-24 +49.9%, 2020-22 -21.8%, 2018-20 +70.3%, 2016-18 -20.2%, 2014-16 -34.6%. Run straight through 2014-11 to 2024-11 it made +4.2% in ten years, with a 48% drawdown.
- **It does not carry to other timeframes or gold.** The same inputs: BTC 1h -1.7%, BTC 30m -30.1%, BTC 15m -16.0%, BTC 4h +1.5% (36 trades), gold 1h -5.0%, gold 2h -1.6% (gold with complete prices).
- **It depends on where the 2h candles start.** With the candles cut 30 minutes later the same setting makes +5.5% with a losing first half. Across the possible 15-minute offsets it ranges from +5.5% to +45.2%.
- **About ten trades carry it.** Without its 10 best trades it is -1.4%; without its 10 best entry days, -3.9%. The average trade is +0.32% after costs, and it is not statistically different from zero (t = 1.66).
- **Random entries do as well about 14% of the time.** Random long entries with the same holding times, on candles above the EMA 200 and allowed by the filter, beat it 14% of the time.
- **It is not just BTC rising.** BTC fell 28.5% over this window. Most normal settings on BTC 2h are profitable (82%), more than chance would give, but almost all of it is in the first year (Nov 2024 to Nov 2025), and it is absent on BTC 1h and 30m. That is a feature of this period, not of this setting.
- **The filter adds nothing here.** With the filter off the same inputs make +31.0%.
- **Costs.** At 0.15% per side, a typical retail fee, the first half turns negative; at 0.25% per side the whole result is -13.7%.

Verdict: **do not trade this setting.** The honest estimate of what the rule's choice earns on unseen data is its nested result, +1% to +3% per year, and even that is within chance.

### What it shows

- **No setting survives on any timeframe of either pair, in either direction.** Only BTC 2h passed the rule, and it was refuted above.
- **Inverted is rarely better.** On BTC 5m to 2h (30m aside), far fewer inverted settings are profitable in both halves than normal ones (BTC 2h: 6 against 1,280). Gold leans normal from 5m to 1h and inverted on 2h (on the earlier prices 15m and 1h leaned inverted too), but none of it holds up on the other half.
- **Firm against a few cents, and still no edge: gold 30m, normal.** The best setting there makes +4.3% and stays profitable in both halves in 23 of 24 runs with moved prices. But the settings chosen on one half of the period lose on the other, both ways.
- **1m loses everywhere.** Not one of the 23,040 settings is profitable in both halves on BTC 1m or gold 1m.
- **Gold 4h has too few trades.** No setting reaches 30 trades in each half of the 18-month window.

### Data

Every setting of every timeframe, with its inputs, trades, net result, profit factor, drawdown and both halves: [`calibration_trsi.csv.gz`](calibration_trsi.csv.gz) (322,560 rows).

### Limits

- The windows are short: 2 years of BTC (2024-11 to 2026-11), 18 months of gold (2017-01 to 2018-06). The gold data is old.
- The search covers the six strategy inputs, the filter's timeframe and band, and the direction. The filter's other inputs stay at the file's defaults.
- Gold quantities are rounded down to whole ounces (see the limits above).
- Nothing here was compiled or run in TradingView.

