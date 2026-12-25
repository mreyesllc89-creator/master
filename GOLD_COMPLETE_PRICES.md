# Gold results repeated with complete prices

The gold (XAUUSD) backtests in this repository were first run on prices with a hole: the source has no file for the hour from 00:00 to 01:00 UTC, on any day. In December 2026 they were repeated with that hour filled, with the same scripts, settings, costs and period (2 January 2017 to 19 June 2018). Bitcoin results are not affected.

No Pine script and no default setting was changed.

## What changed

**Still in progress.** The time search page is updated. The calibrations and the trailing sweeps are still running; the pages of the single strategies and PERFORMANCE_BY_TIMEFRAME.md follow with them and still show the first version.

- **The overall answer is the same: with their default settings the strategies lose on gold.** 125 of 136 results are losses (before: 121).
- **Single results moved a lot.** 14 of the 136 changed from profit to loss or back.

## What was wrong with the first prices

**The missing hour.** Over the tested period it is missing 374 times, 22,440 minutes in all. In winter it is the second hour of the gold trading day, in summer the third.

| Chart | Candles before | Candles now |
|---|---|---|
| 1m | 493,819 | 516,259 |
| 5m | 98,787 | 103,275 |
| 15m | 32,935 | 34,431 |
| 30m | 16,471 | 17,219 |
| 1h | 8,238 | 8,612 |
| 2h | 4,493 | 4,493 |
| 4h | 2,246 | 2,246 |

On 2h and 4h the number is the same, because no candle lies completely inside the hole. The candles around it were built from the minutes that were left.

**Ask instead of bid.** While the old numbers were being reproduced, a second difference turned up. The tick files hold two prices, and the old script took the higher one for the bid. It is the ask: in all 211.7 million ticks from 2011 to 2018 it is above the other. Charts are drawn from the bid, so the new results use the bid. Both steps are shown separately below.

## The prices used now

- **Bid of the Dukascopy ticks** ([FX-Data/fx-data-xauusd-ds](https://github.com/FX-Data/fx-data-xauusd-ds)), as before.
- **For every hour without a tick: 1-minute candles of a second source** ([parshant65-lang, 2015-2019](https://github.com/parshant65-lang/gold-xauusd-1m-2015-2019-historical-data)), the same one that fills the hour in the yearly gold test. In the tested period that is only the hour after midnight UTC.
- **Volume of the filled hour.** The second source does have a volume column, but it counts differently. ApexForge, Danny Phantom and GVLiveV2 read volume; for them it was scaled to the ticks of the two hours before and the two hours after. On 3,620 hours where both sources are known, the total of an hour is then off by +0.7% in the middle case and by -24% to +33% for the middle 80% of the hours. The other strategies, HRD included, do not read volume.

Where both sources have a price for the same minute (487,895 minutes), they differ by 5 cents on average.

## First check: the old numbers with the old prices

Before anything was changed, published gold numbers were reproduced from the old prices, so that a difference comes from the prices and not from the scripts. All of these came out identical: the 623 gold values of [PERFORMANCE_BY_TIMEFRAME.md](PERFORMANCE_BY_TIMEFRAME.md), 126 rows of the by-timeframe tables, the trailing tables for 1h and 4h, and every 4h calibration setting of all ten strategies. The gold part of the time search came out the same too, apart from one estimate from random draws that differs by at most 0.02.

## Default settings

Net result in % of the account (FlashGold v5: in multiples of its stop, R), 1-minute fills with costs, filter as in the file (GVLiveV2 off, all others on). Each cell reads: **first prices → bid instead of ask → complete prices**. "(sign)" marks a change between profit and loss. The moved runs show the lowest and highest of 6 runs in which every minute's price is moved by about 10 cents at random.

| Strategy | Chart | Normal: first → bid → complete | Normal, moved runs | Inverted: first → bid → complete | Inverted, moved runs |
|---|---|---|---|---|---|
| XPW v2.8, trailing TP | 1m | -22.1 → -21.2 → **-22.6** | -24.8 to -23.8 | -21.7 → -22.4 → **-22.9** | -22.4 to -20.8 |
| XPW v2.8, trailing TP | 5m | -9.2 → -9.2 → **-10.5** | -13.8 to -10.2 | -9.4 → -8.6 → **-7.4** | -9.2 to -6.5 |
| XPW v2.8, trailing TP | 15m | -4.4 → -6.8 → **-6.9** | -8.8 to -4.4 | -7.6 → -4.3 → **-4.7** | -6.5 to -3.1 |
| XPW v2.8, trailing TP | 30m | -2.9 → -4.0 → **-3.4** | -5.1 to -2.9 | -4.7 → -1.8 → **-2.7** | -2.7 to -1.2 |
| XPW v2.8, trailing TP | 1h | -5.5 → -6.0 → **-6.0** | -7.8 to -3.7 | -2.5 → -1.3 → **-1.5** | -1.0 to +0.95 |
| XPW v2.8, trailing TP | 2h | -0.29 → -1.8 → **-1.1** | -2.8 to +0.02 | -1.5 → -0.17 → **-0.56** | -0.99 to +0.30 |
| XPW v2.8, trailing TP | 4h | -1.1 → -1.1 → **-1.2** | -3.4 to -0.06 | -0.49 → +0.09 → **-0.20** | -0.76 to +0.18 |
| XPW v2.8, S2 / S3 exits | 1m | -3.1 → -3.1 → **-3.2** | -3.6 to -3.5 | -2.9 → -2.9 → **-3.1** | -3.4 to -3.2 |
| XPW v2.8, S2 / S3 exits | 5m | -1.2 → -1.3 → **-1.4** | -1.9 to -1.6 | -1.1 → -0.96 → **-0.88** | -1.2 to -1.1 |
| XPW v2.8, S2 / S3 exits | 15m | -0.67 → -0.72 → **-0.87** | -1.1 to -0.79 | -0.77 → -0.48 → **-0.41** | -0.65 to -0.49 |
| XPW v2.8, S2 / S3 exits | 30m | -0.35 → -0.53 → **-0.62** | -0.80 to -0.61 | -0.45 → -0.18 → **-0.24** | -0.27 to -0.08 |
| XPW v2.8, S2 / S3 exits | 1h | -0.25 → -0.53 → **-0.52** | -0.62 to -0.45 | -0.29 → +0.03 → **+0.01** (sign) | -0.07 to +0.07 |
| XPW v2.8, S2 / S3 exits | 2h | -0.01 → -0.19 → **-0.18** | -0.34 to -0.14 | -0.28 → -0.04 → **+0.00** (sign) | -0.07 to +0.10 |
| XPW v2.8, S2 / S3 exits | 4h | +0.07 → -0.11 → **-0.15** (sign) | -0.25 to +0.04 | -0.36 → -0.01 → **-0.01** | -0.14 to +0.12 |
| ApexForge | 1m | -0.79 → -0.83 → **-0.80** | -0.83 to -0.77 | -0.22 → -0.19 → **-0.29** | -0.32 to -0.26 |
| ApexForge | 5m | -0.07 → -0.13 → **-0.13** | -0.10 to +0.07 | -0.22 → -0.16 → **-0.17** | -0.34 to -0.17 |
| ApexForge | 15m | -0.17 → -0.18 → **-0.17** | -0.23 to -0.01 | +0.05 → +0.06 → **+0.04** | -0.10 to +0.13 |
| ApexForge | 30m | -0.08 → -0.10 → **-0.10** | -0.11 to -0.05 | +0.01 → +0.01 → **+0.02** | -0.04 to +0.03 |
| ApexForge | 1h | -0.08 → -0.13 → **-0.11** | -0.13 to -0.02 | -0.04 → -0.03 → **-0.05** | -0.08 to -0.00 |
| ApexForge | 2h | -0.03 → -0.03 → **-0.06** | -0.07 to -0.03 | +0.04 → +0.04 → **-0.01** (sign) | -0.04 to +0.03 |
| ApexForge | 4h | -0.04 → -0.04 → **-0.02** | -0.05 to -0.02 | -0.04 → -0.04 → **-0.02** | -0.05 to -0.02 |
| HRD | 1m | -58.8 → -59.1 → **-60.5** | -70.0 to -68.7 | -55.7 → -56.1 → **-58.2** | -67.5 to -66.2 |
| HRD | 5m | -20.4 → -19.4 → **-20.7** | -22.6 to -19.7 | -16.4 → -17.3 → **-17.6** | -20.2 to -17.6 |
| HRD | 15m | -9.4 → -10.0 → **-9.2** | -9.9 to -7.3 | -5.2 → -4.4 → **-5.4** | -7.5 to -5.9 |
| HRD | 30m | -3.5 → -4.5 → **-5.2** | -6.6 to -4.4 | -4.7 → -3.9 → **-3.0** | -4.5 to -1.8 |
| HRD | 1h | -1.3 → -2.6 → **-0.73** | -2.0 to +1.3 | -2.6 → -1.3 → **-3.1** | -5.2 to -2.1 |
| HRD | 2h | -2.9 → -1.4 → **-0.52** | -0.47 to +1.9 | +1.2 → +0.00 → **-0.96** (sign) | -1.8 to -0.66 |
| HRD | 4h | -0.48 → -0.25 → **+1.3** (sign) | -0.28 to +2.8 | -1.1 → -1.3 → **-2.7** | -4.1 to -1.2 |
| Danny Phantom | 1m | -100.0 → -100.0 → **-100.0** | -100.0 | -100.0 → -100.0 → **-100.0** | -100.0 |
| Danny Phantom | 5m | no trades |  | no trades |  |
| Danny Phantom | 15m | -87.9 → -92.6 → **-92.2** | -91.8 to -77.4 | -85.0 → -87.2 → **-89.5** | -91.9 to -83.0 |
| Danny Phantom | 30m | -40.8 → -59.7 → **-72.1** | -79.9 to -40.7 | -67.2 → -42.9 → **-35.5** | -56.8 to -28.5 |
| Danny Phantom | 1h | -17.2 → -33.4 → **-37.0** | -45.0 to -10.7 | -6.5 → -10.3 → **-2.9** | -37.6 to -6.6 |
| Danny Phantom | 2h | -45.2 → -42.7 → **-49.3** | -51.8 to -25.0 | +13.2 → +22.7 → **+27.8** | -9.9 to +14.7 |
| Danny Phantom | 4h | -14.6 → -20.2 → **-18.3** | -21.5 to -14.2 | -4.0 → +1.2 → **-3.2** | -18.4 to -3.7 |
| GVLiveV2 | 1m | -23.2 → -22.9 → **-23.8** | -28.5 to -26.6 | -23.6 → -22.9 → **-22.7** | -26.7 to -25.4 |
| GVLiveV2 | 5m | -22.0 → -20.1 → **-22.2** | -26.9 to -20.8 | -20.9 → -21.3 → **-21.2** | -26.4 to -22.0 |
| GVLiveV2 | 15m | -9.5 → -7.6 → **-10.9** | -11.9 to -8.3 | -9.9 → -9.2 → **-16.6** | -17.6 to -9.9 |
| GVLiveV2 | 30m | -6.6 → -5.9 → **-7.2** | -12.8 to -5.8 | +1.3 → +2.3 → **+2.1** | -4.5 to +2.8 |
| GVLiveV2 | 1h | -5.1 → -3.3 → **-0.00** | -3.1 to +0.38 | -5.9 → -5.5 → **-11.0** | -13.1 to -7.7 |
| GVLiveV2 | 2h | +0.79 → -1.0 → **-1.7** (sign) | -3.6 to +0.32 | -12.5 → -7.6 → **-10.6** | -10.6 to -8.1 |
| GVLiveV2 | 4h | +5.3 → -0.42 → **-1.2** (sign) | -0.86 to +5.2 | -9.8 → -9.3 → **-8.8** | -10.4 to -6.0 |
| FlashGold Direction Strategy | 1m | -100.0 → -100.0 → **-100.0** | -100.0 | -100.0 → -100.0 → **-100.0** | -100.0 |
| FlashGold Direction Strategy | 5m | -100.0 → -100.0 → **-100.0** | -100.0 | -100.0 → -100.0 → **-100.0** | -100.0 |
| FlashGold Direction Strategy | 15m | -99.8 → -99.8 → **-99.9** | -99.8 to -99.6 | -99.4 → -99.5 → **-99.7** | -99.6 to -99.4 |
| FlashGold Direction Strategy | 30m | -96.3 → -95.1 → **-96.3** | -95.1 to -92.0 | -92.1 → -92.8 → **-93.8** | -94.3 to -91.9 |
| FlashGold Direction Strategy | 1h | -60.0 → -45.7 → **-50.4** | -58.0 to -37.2 | -59.7 → -66.3 → **-67.7** | -75.0 to -61.2 |
| FlashGold Direction Strategy | 2h | -50.6 → -42.1 → **-46.7** | -50.9 to -34.0 | -24.5 → -28.3 → **-25.8** | -38.7 to -26.2 |
| FlashGold Direction Strategy | 4h | -28.3 → -30.9 → **-33.4** | -34.5 to -27.5 | -2.7 → -0.45 → **-0.07** | -20.3 to -3.3 |
| AMVI | 1m | -0.69 → -0.64 → **-0.55** | -0.77 to -0.51 | -0.44 → -0.38 → **-0.39** | -0.58 to -0.19 |
| AMVI | 5m | -0.35 → -0.50 → **-0.63** | -0.56 to -0.32 | -0.50 → -0.25 → **-0.33** | -0.52 to -0.17 |
| AMVI | 15m | -0.21 → +0.11 → **-0.28** | -0.49 to -0.07 | -0.30 → -0.49 → **-0.32** | -0.72 to -0.29 |
| AMVI | 30m | -0.35 → -0.29 → **-0.27** | -0.55 to -0.18 | -0.35 → -0.64 → **-0.67** | -0.68 to -0.28 |
| AMVI | 1h | -0.47 → -0.52 → **-0.44** | -0.83 to -0.37 | -0.52 → -0.30 → **-0.34** | -0.51 to +0.02 |
| AMVI | 2h | -0.04 → -0.23 → **-0.19** | -0.27 to +0.10 | -0.43 → -0.23 → **-0.44** | -0.64 to -0.22 |
| AMVI | 4h | -0.03 → -0.39 → **+0.06** (sign) | +0.00 to +0.53 | -0.44 → -0.07 → **-0.51** | -0.82 to -0.46 |
| FlashGold v5 (in R) | 1m | -24.3 → -24.5 → **-27.0** | -38.8 to -28.2 | -17.9 → -17.7 → **-17.3** | -14.1 to -4.1 |
| FlashGold v5 (in R) | 5m | -22.0 → -20.9 → **-22.9** | -32.2 to -25.7 | -7.6 → -8.4 → **-8.0** | -3.8 to +2.4 |
| FlashGold v5 (in R) | 15m | -14.9 → -16.9 → **-17.5** | -20.3 to -12.4 | -2.7 → -0.72 → **-1.1** | -4.7 to +2.8 |
| FlashGold v5 (in R) | 30m | +1.3 → +0.51 → **-0.29** (sign) | -7.2 to +0.92 | -10.3 → -10.1 → **-10.3** | -10.9 to -3.6 |
| FlashGold v5 (in R) | 1h | no trades |  | no trades |  |
| FlashGold v5 (in R) | 2h | -1.1 → -2.8 → **-2.0** | -4.0 to +2.3 | +0.07 → +0.12 → **+0.34** | -2.5 to +2.3 |
| FlashGold v5 (in R) | 4h | +1.7 → -0.52 → **-0.55** (sign) | -0.03 to +5.0 | -3.7 → -5.4 → **-4.0** | -8.5 to -3.1 |
| Triple RSI | 1m | -27.7 → -30.7 → **-31.9** | -14.0 to -11.7 | -35.4 → -34.9 → **-35.8** | -36.7 to -34.9 |
| Triple RSI | 5m | -2.1 → -3.0 → **-2.7** | -3.3 to -0.15 | -3.0 → -3.0 → **-4.1** | -6.0 to -2.9 |
| Triple RSI | 15m | -0.25 → -0.71 → **-0.27** | -1.5 to +0.56 | -3.3 → -3.5 → **-4.2** | -5.4 to -2.7 |
| Triple RSI | 30m | -0.87 → -0.63 → **+0.44** (sign) | -0.37 to +0.80 | -2.4 → -2.9 → **-4.0** | -4.1 to -3.1 |
| Triple RSI | 1h | -2.0 → -0.92 → **-0.93** | -4.8 to -0.97 | +0.30 → -1.0 → **-1.2** (sign) | -1.2 to +2.7 |
| Triple RSI | 2h | -1.7 → -2.4 → **-0.64** | -3.9 to +0.79 | +0.47 → +1.2 → **-0.41** (sign) | -1.7 to +2.5 |
| Triple RSI | 4h | -0.95 → -1.5 → **-1.8** | -2.3 to +0.29 | +0.04 → +0.47 → **+0.77** | -1.1 to +1.4 |

- **14 of the 136 results changed sign.** Profitable before: 15. Now: 11.
- **Neither step stands out.** Taking the bid alone changes 9 signs, adding the hour then changes 11.
- **Profitable in both halves of the period**, filter on or off: 9 of 260 rows before, 6 now, 3 of them the same.
  - HRD 4h normal, filter on: +1.3%, positive in both halves in 3 of 6 moved runs.
  - GVLiveV2 30m inverted, filter off: +2.1%, positive in both halves in 1 of 6 moved runs.
  - GVLiveV2 1h normal, filter on: +4.9%, positive in both halves in 2 of 6 moved runs.
  - GVLiveV2 4h inverted, filter on: +3.9%, positive in both halves in 2 of 6 moved runs.
  - FlashGold v5 30m normal, filter off: +3.8R, positive in both halves in 1 of 6 moved runs.
  - Triple RSI 30m normal, filter on: +0.44%, positive in both halves in 2 of 6 moved runs.

Every result, with the halves, the filter on and off, and TradingView's own view: [`defaults_by_price_set.csv`](backtest_replicas/gold_complete_prices/results/defaults_by_price_set.csv). The moved runs: [`defaults_moved_prices.csv`](backtest_replicas/gold_complete_prices/results/defaults_moved_prices.csv).

## Calibrations

This part is still being repeated. Until then the gold tables of this kind on the strategy pages show the first version.

## Trailing take profit sweeps

This part is still being repeated. Until then the gold tables of this kind on the strategy pages show the first version.

## Time settings of the direction filter

This part is still being repeated. Until then the gold tables of this kind on the strategy pages show the first version.

## How much a few cents matter

Two price sources for gold never agree to the cent, and neither do two brokers. To see how much of a result hangs on that, every minute's price was moved at random (normal distribution, standard deviation 10 cents, the same move for the four prices of a minute), the candles were rebuilt and the tests repeated, 24 times.

- **10 cents is a fairly hard test.** The two real sources here differ by 5 cents on average, and half of all steps from one minute's close to the next are smaller than 10 cents.
- **On the 1-minute chart it adds noise that real prices do not have.** A strategy that buys small dips finds more of them. There the unmoved result can lie outside the range, so read the 1m ranges with care.
- **From 15m up the ranges are the honest error bar of a gold result on these pages.** If a range goes from loss to profit, the sign of the result is not known.

## What still shows the first version

- **Headers of three Pine files** ([`AMVI_FGF_XAUUSD_15m.pine`](AMVI_by_timeframe/AMVI_FGF_XAUUSD_15m.pine) and its two risk-sized copies) quote the loss of -0.72% from the first check; it is -0.69% now. They are Pine files, so they were left alone.
- **The log in [UPDATES.md](UPDATES.md)** describes past changes with the numbers of their time.
- **Working notes in `backtest_replicas/`** (SPEC, notes and reconcile files) keep the candle counts and test results of the first version.
- **Some pooled figures of the [time search](FGF_TIME_SEARCH.md)** that mix Bitcoin and gold could not be split; they are marked "first version" there.

## How to repeat it

The scripts, the order to run them in and the small result tables are in [`backtest_replicas/gold_complete_prices/`](backtest_replicas/gold_complete_prices/README.md).
