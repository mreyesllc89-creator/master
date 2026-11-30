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

- **BTC 2h and 4h, normal direction, are the only defaults profitable in both halves:** +5.4% (51 trades) and +5.3% (27 trades) over two years, with the filter on. They are also profitable with the filter off (+8.7% and +5.1%) and with stressed costs (+3.8% and +4.5%). That is roughly 13 to 26 trades a year, too few to separate an edge from luck. The calibration below tests whether this holds up.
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

Running now (23,040 settings per timeframe and pair, about 322,000 backtests). This section will be filled in when it is done.
