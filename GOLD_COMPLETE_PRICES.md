# Gold results repeated with complete prices

The gold (XAUUSD) backtests in this repository were first run on prices with a hole: the source has no file for the hour from 00:00 to 01:00 UTC, on any day. In December 2026 they were repeated with that hour filled, with the same scripts, settings, costs and period (2 January 2017 to 19 June 2018). Not affected are the Bitcoin results and the tables of the gold files that Danny Phantom, GVLiveV2 and AMVI have per timeframe: those were calibrated on TradingView exports.

No Pine script and no default setting was changed.

## What changed

**The answer stays the same: no gold setting tested here makes dependable money.** The single numbers behind it moved a lot.

| Gold | First prices | Complete prices |
|---|---|---|
| **Default settings**: gold results that make money | 15 of 136 | 11 of 136; 14 changed from profit to loss or back |
| **Calibrations**: gold cells with a setting that passes the rule | 0 of 70 | 0 of 70 |
| Best calibration settings that are still the best |  | 14 of 138 |
| Earlier bests, profitable in both halves | 100 | 57 of these 100 still are |
| **Trailing take profit sweeps**: gold rows with a setting that passes the rule | 1 of 42 (withdrawn after review) | 0 of 42 |
| Best trailing settings that are still the best |  | 10 of 42 |
| **Time settings of the direction filter**: gold cells with a setting that passes the rule | 0 of 30 | 0 of 30 |

- **With their default settings the strategies still lose on gold.** 125 of 136 results are losses (before: 121). 14 changed from profit to loss or back; the largest of these changes are GVLiveV2 4h normal +5.3% → -1.2%, GVLiveV2 2h normal +0.79% → -1.7% and HRD 2h inverted +1.2% → -0.97%.
- **The best settings are nearly all different ones.** In the calibrations 14 of 138 are still the best, in the trailing sweeps 10 of 42.
- **Which direction looks better can turn around.** XPW with the trailing take profit on the 5m chart is the clearest case. Before, 49 normal settings and no inverted one were profitable in both halves of the period. Now it is 190 inverted settings and no normal one.
- **A few cents are enough to change a result.** When every minute is moved by about 10 cents at random, 44 of the 136 default results come out as a profit in some runs and as a loss in others. None is a profit in all 24.
- **Two things were wrong with the first prices, not one.** The hour was missing, and the ask price had been used in place of the bid.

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

Net result in % of the account (FlashGold v5: in multiples of its stop, R), 1-minute fills with costs, filter as in the file (GVLiveV2 off, all others on). Each cell reads: **first prices → bid instead of ask → complete prices**. "(sign)" marks a change between profit and loss. The moved runs show the lowest and highest of 24 runs in which every minute's price is moved by about 10 cents at random.

| Strategy | Chart | Normal: first → bid → complete | Normal, moved runs | Inverted: first → bid → complete | Inverted, moved runs |
|---|---|---|---|---|---|
| XPW v2.8, trailing TP | 1m | -22.1 → -21.2 → **-22.6** | -25.8 to -23.3 | -21.7 → -22.4 → **-22.9** | -23.0 to -20.3 |
| XPW v2.8, trailing TP | 5m | -9.2 → -9.2 → **-10.5** | -13.8 to -9.5 | -9.4 → -8.6 → **-7.4** | -10.8 to -6.5 |
| XPW v2.8, trailing TP | 15m | -4.4 → -6.8 → **-6.9** | -8.8 to -4.4 | -7.6 → -4.3 → **-4.7** | -6.7 to -3.1 |
| XPW v2.8, trailing TP | 30m | -2.9 → -4.0 → **-3.4** | -6.0 to -2.7 | -4.7 → -1.8 → **-2.7** | -2.9 to -0.67 |
| XPW v2.8, trailing TP | 1h | -5.5 → -6.0 → **-6.0** | -7.8 to -3.4 | -2.6 → -1.3 → **-1.5** | -1.6 to +0.95 |
| XPW v2.8, trailing TP | 2h | -0.29 → -1.8 → **-1.1** | -3.4 to +0.39 | -1.5 → -0.17 → **-0.56** | -1.4 to +0.70 |
| XPW v2.8, trailing TP | 4h | -1.1 → -1.1 → **-1.2** | -3.4 to +0.01 | -0.49 → +0.09 → **-0.20** | -1.1 to +0.28 |
| XPW v2.8, S2 / S3 exits | 1m | -3.1 → -3.1 → **-3.2** | -3.7 to -3.5 | -2.9 → -2.9 → **-3.1** | -3.4 to -3.2 |
| XPW v2.8, S2 / S3 exits | 5m | -1.2 → -1.3 → **-1.4** | -1.9 to -1.6 | -1.1 → -0.96 → **-0.88** | -1.3 to -1.1 |
| XPW v2.8, S2 / S3 exits | 15m | -0.67 → -0.72 → **-0.87** | -1.1 to -0.79 | -0.77 → -0.48 → **-0.41** | -0.76 to -0.34 |
| XPW v2.8, S2 / S3 exits | 30m | -0.35 → -0.53 → **-0.62** | -0.85 to -0.56 | -0.45 → -0.18 → **-0.24** | -0.39 to -0.06 |
| XPW v2.8, S2 / S3 exits | 1h | -0.25 → -0.53 → **-0.52** | -0.69 to -0.42 | -0.29 → +0.03 → **+0.01** (sign) | -0.16 to +0.19 |
| XPW v2.8, S2 / S3 exits | 2h | -0.01 → -0.19 → **-0.18** | -0.35 to -0.07 | -0.28 → -0.04 → **+0.00** (sign) | -0.16 to +0.11 |
| XPW v2.8, S2 / S3 exits | 4h | +0.07 → -0.11 → **-0.15** (sign) | -0.25 to +0.12 | -0.36 → -0.01 → **-0.01** | -0.30 to +0.12 |
| ApexForge | 1m | -0.79 → -0.83 → **-0.80** | -0.84 to -0.74 | -0.22 → -0.19 → **-0.29** | -0.35 to -0.24 |
| ApexForge | 5m | -0.07 → -0.13 → **-0.13** | -0.10 to +0.07 | -0.22 → -0.16 → **-0.17** | -0.34 to -0.16 |
| ApexForge | 15m | -0.17 → -0.18 → **-0.17** | -0.23 to -0.01 | +0.05 → +0.06 → **+0.04** | -0.10 to +0.13 |
| ApexForge | 30m | -0.08 → -0.10 → **-0.10** | -0.18 to -0.00 | +0.01 → +0.01 → **+0.02** | -0.08 to +0.10 |
| ApexForge | 1h | -0.08 → -0.13 → **-0.11** | -0.16 to -0.02 | -0.04 → -0.03 → **-0.05** | -0.10 to +0.05 |
| ApexForge | 2h | -0.03 → -0.03 → **-0.06** | -0.08 to +0.04 | +0.04 → +0.04 → **-0.01** (sign) | -0.06 to +0.06 |
| ApexForge | 4h | -0.04 → -0.04 → **-0.02** | -0.05 to -0.02 | -0.04 → -0.04 → **-0.02** | -0.05 to -0.02 |
| HRD | 1m | -58.8 → -59.1 → **-60.5** | -70.2 to -67.4 | -55.7 → -56.1 → **-58.2** | -69.2 to -66.2 |
| HRD | 5m | -20.4 → -19.4 → **-20.7** | -22.6 to -19.1 | -16.4 → -17.3 → **-17.6** | -21.6 to -17.6 |
| HRD | 15m | -9.4 → -10.0 → **-9.2** | -11.1 to -7.3 | -5.2 → -4.4 → **-5.4** | -7.5 to -4.1 |
| HRD | 30m | -3.5 → -4.5 → **-5.2** | -7.8 to -3.1 | -4.7 → -3.9 → **-3.0** | -5.1 to -0.91 |
| HRD | 1h | -1.3 → -2.6 → **-0.73** | -2.5 to +1.3 | -2.6 → -1.3 → **-3.1** | -5.2 to -1.6 |
| HRD | 2h | -2.9 → -1.4 → **-0.52** | -2.4 to +1.9 | +1.2 → +0.00 → **-0.97** (sign) | -2.4 to +0.90 |
| HRD | 4h | -0.48 → -0.25 → **+1.3** (sign) | -0.49 to +2.8 | -1.1 → -1.3 → **-2.7** | -4.1 to -0.18 |
| Danny Phantom | 1m | -100.0 → -100.0 → **-100.0** | -100.0 | -100.0 → -100.0 → **-100.0** | -100.0 |
| Danny Phantom | 5m | no trades |  | no trades |  |
| Danny Phantom | 15m | -87.9 → -92.6 → **-92.2** | -91.8 to -76.9 | -85.0 → -87.2 → **-89.5** | -92.7 to -80.7 |
| Danny Phantom | 30m | -40.8 → -59.7 → **-72.1** | -82.6 to -40.7 | -67.2 → -42.9 → **-35.5** | -56.8 to -12.9 |
| Danny Phantom | 1h | -17.2 → -33.4 → **-37.0** | -45.0 to -5.4 | -6.5 → -10.3 → **-2.9** | -39.4 to +3.3 |
| Danny Phantom | 2h | -45.2 → -42.7 → **-49.3** | -51.8 to -25.0 | +13.2 → +22.7 → **+27.8** | -18.8 to +25.1 |
| Danny Phantom | 4h | -14.6 → -20.2 → **-18.3** | -28.8 to -7.4 | -4.0 → +1.2 → **-3.2** | -18.4 to +7.6 |
| GVLiveV2 | 1m | -23.2 → -22.9 → **-23.8** | -28.5 to -26.6 | -23.6 → -22.9 → **-22.7** | -27.6 to -24.9 |
| GVLiveV2 | 5m | -22.0 → -20.1 → **-22.2** | -30.1 to -18.4 | -20.9 → -21.3 → **-21.2** | -27.8 to -19.2 |
| GVLiveV2 | 15m | -9.5 → -7.6 → **-10.9** | -14.8 to -8.0 | -9.9 → -9.2 → **-16.6** | -20.0 to -9.9 |
| GVLiveV2 | 30m | -6.6 → -5.9 → **-7.2** | -12.8 to -5.8 | +1.3 → +2.3 → **+2.1** | -4.5 to +5.4 |
| GVLiveV2 | 1h | -5.1 → -3.3 → **-0.00** | -3.9 to +2.1 | -5.9 → -5.5 → **-11.0** | -13.1 to -4.6 |
| GVLiveV2 | 2h | +0.79 → -1.0 → **-1.7** (sign) | -3.6 to +0.96 | -12.5 → -7.6 → **-10.6** | -11.0 to -7.0 |
| GVLiveV2 | 4h | +5.3 → -0.42 → **-1.2** (sign) | -2.8 to +5.4 | -9.8 → -9.3 → **-8.8** | -12.7 to -4.9 |
| FlashGold Direction Strategy | 1m | -100.0 → -100.0 → **-100.0** | -100.0 | -100.0 → -100.0 → **-100.0** | -100.0 |
| FlashGold Direction Strategy | 5m | -100.0 → -100.0 → **-100.0** | -100.0 | -100.0 → -100.0 → **-100.0** | -100.0 |
| FlashGold Direction Strategy | 15m | -99.8 → -99.8 → **-99.9** | -99.8 to -99.5 | -99.4 → -99.5 → **-99.7** | -99.7 to -99.4 |
| FlashGold Direction Strategy | 30m | -96.3 → -95.1 → **-96.3** | -95.4 to -92.0 | -92.1 → -92.8 → **-93.8** | -94.5 to -91.9 |
| FlashGold Direction Strategy | 1h | -60.0 → -45.7 → **-50.4** | -61.8 to -35.3 | -59.7 → -66.3 → **-67.7** | -75.0 to -61.2 |
| FlashGold Direction Strategy | 2h | -50.6 → -42.1 → **-46.7** | -50.9 to -24.7 | -24.5 → -28.3 → **-25.8** | -46.7 to -21.4 |
| FlashGold Direction Strategy | 4h | -28.3 → -30.9 → **-33.4** | -35.7 to -22.9 | -2.7 → -0.45 → **-0.07** | -23.3 to +5.6 |
| AMVI | 1m | -0.69 → -0.64 → **-0.55** | -0.86 to -0.47 | -0.44 → -0.38 → **-0.39** | -0.58 to -0.19 |
| AMVI | 5m | -0.35 → -0.50 → **-0.63** | -0.89 to -0.25 | -0.50 → -0.25 → **-0.33** | -0.63 to -0.09 |
| AMVI | 15m | -0.21 → +0.11 → **-0.28** | -0.52 to -0.05 | -0.30 → -0.49 → **-0.32** | -0.72 to -0.14 |
| AMVI | 30m | -0.35 → -0.29 → **-0.27** | -0.55 to -0.15 | -0.35 → -0.64 → **-0.67** | -0.85 to -0.06 |
| AMVI | 1h | -0.47 → -0.52 → **-0.44** | -0.83 to -0.28 | -0.52 → -0.30 → **-0.34** | -0.51 to +0.02 |
| AMVI | 2h | -0.04 → -0.23 → **-0.19** | -0.30 to +0.19 | -0.43 → -0.23 → **-0.44** | -0.78 to -0.21 |
| AMVI | 4h | -0.03 → -0.39 → **+0.06** (sign) | -0.40 to +0.63 | -0.44 → -0.07 → **-0.51** | -0.98 to -0.15 |
| FlashGold v5 (in R) | 1m | -24.3 → -24.5 → **-27.0** | -38.8 to -26.4 | -17.9 → -17.7 → **-17.3** | -15.9 to -4.1 |
| FlashGold v5 (in R) | 5m | -22.0 → -20.9 → **-22.9** | -34.3 to -22.4 | -7.6 → -8.4 → **-8.0** | -7.5 to +4.8 |
| FlashGold v5 (in R) | 15m | -14.9 → -16.9 → **-17.5** | -24.3 to -12.1 | -2.7 → -0.72 → **-1.1** | -4.7 to +6.8 |
| FlashGold v5 (in R) | 30m | +1.3 → +0.51 → **-0.29** (sign) | -7.2 to +4.4 | -10.3 → -10.1 → **-10.3** | -13.4 to -3.6 |
| FlashGold v5 (in R) | 1h | no trades |  | no trades |  |
| FlashGold v5 (in R) | 2h | -1.1 → -2.8 → **-2.0** | -6.4 to +3.0 | +0.07 → +0.12 → **+0.34** | -3.9 to +6.7 |
| FlashGold v5 (in R) | 4h | +1.7 → -0.52 → **-0.55** (sign) | -3.0 to +9.3 | -3.7 → -5.4 → **-4.0** | -11.9 to -1.3 |
| Triple RSI | 1m | -27.7 → -30.7 → **-31.9** | -15.0 to -11.4 | -35.4 → -34.9 → **-35.8** | -36.7 to -33.0 |
| Triple RSI | 5m | -2.1 → -3.0 → **-2.7** | -3.3 to -0.15 | -3.0 → -3.0 → **-4.1** | -6.0 to -2.7 |
| Triple RSI | 15m | -0.25 → -0.71 → **-0.27** | -1.5 to +1.4 | -3.3 → -3.5 → **-4.2** | -5.5 to -2.5 |
| Triple RSI | 30m | -0.87 → -0.63 → **+0.44** (sign) | -3.5 to +2.7 | -2.4 → -2.9 → **-4.0** | -5.8 to +0.36 |
| Triple RSI | 1h | -2.0 → -0.92 → **-0.93** | -4.8 to -0.33 | +0.30 → -1.0 → **-1.2** (sign) | -1.5 to +2.7 |
| Triple RSI | 2h | -1.7 → -2.4 → **-0.64** | -3.9 to +0.79 | +0.47 → +1.2 → **-0.41** (sign) | -1.7 to +2.5 |
| Triple RSI | 4h | -0.95 → -1.5 → **-1.8** | -3.3 to +0.45 | +0.04 → +0.47 → **+0.77** | -1.1 to +2.3 |

- **14 of the 136 results changed sign.** Profitable before: 15. Now: 11.
- **Neither step stands out.** Taking the bid alone changes 9 signs, adding the hour then changes 11.
- **Profitable in both halves of the period**, filter on or off: 9 of 260 rows before, 6 now, 3 of them the same.
  - HRD 4h normal, filter on: +1.3%, positive in both halves in 13 of 24 moved runs.
  - GVLiveV2 30m inverted, filter off: +2.1%, positive in both halves in 2 of 24 moved runs.
  - GVLiveV2 1h normal, filter on: +4.9%, positive in both halves in 12 of 24 moved runs.
  - GVLiveV2 4h inverted, filter on: +3.9%, positive in both halves in 12 of 24 moved runs.
  - FlashGold v5 30m normal, filter off: +3.8R, positive in both halves in 5 of 24 moved runs.
  - Triple RSI 30m normal, filter on: +0.44%, positive in both halves in 6 of 24 moved runs.

Every result, with the halves, the filter on and off, and TradingView's own view: [`defaults_by_price_set.csv`](backtest_replicas/gold_complete_prices/results/defaults_by_price_set.csv). The moved runs: [`defaults_moved_prices.csv`](backtest_replicas/gold_complete_prices/results/defaults_moved_prices.csv).

## Calibrations

The search for better inputs, with the direction as one of them, was repeated for all 70 gold cells: ten strategies on seven timeframes, 1,378,441 settings, the same grids and the same rule.

- **The answer is the same: no gold setting passes the rule.**
- **The best settings are nearly all different ones.** Of the 138 bests (one per timeframe and direction), 14 are still the best. 100 of the earlier bests were profitable in both halves of the period; with complete prices 57 of those same settings still are.
- **The new bests are no firmer.** 103 of them are profitable in both halves. When every minute is moved by about 10 cents, 14 stay so in all 24 runs, and 42 in fewer than 12.
- **Which direction looks better can change as well.** It did in 14 of the 53 cells where one direction has more profitable settings than the other.
- **Why a few cents can do that.** XPW with the trailing take profit on the 5m chart is the clearest example. Before, 49 normal settings and no inverted one were profitable in both halves; now it is 190 inverted settings and no normal one. Taking the bid instead of the ask already changes about three in ten entries (ten settings compared trade by trade): a signal often just appears or just fails to. And all settings of a chart share a few sets of signals, so they turn together.
- **A new profit can be as empty as an old one.** FlashGold Direction Strategy on the 1m chart now has three inverted settings that are profitable in both halves; before, it had none. The best makes +18%. In the moved runs it makes -37% to +71%.
- **The best result is partly luck with the exact prices.** Of the 103 new bests that are profitable in both halves, 97 make more on the real prices than in the middle one of their 24 moved runs, and 21 make more than in any of the 24.
- **Firm against a few cents is not yet an edge.** 19 settings (bests, or picks of the rule) stay profitable in both halves in all 24 moved runs. They were run on earlier complete prices as well, which had no part in choosing them: four periods of the same length, starting in January 2012, 2013, 2014 and 2015 (without 2012 for AMVI, which needs more history). One of the 19 made money in every period: AMVI on the 30m chart, normal (+0.9%, +0.5% and +3.0%). Among 19 settings, pure luck gives one or two of those. The rule turns that setting down too: of the 40 best AMVI settings of the first half on that chart, only 22% made money on the second.

| Strategy | Normal settings profitable in both halves: first → complete | Inverted: first → complete | Best settings that stay the best | Earlier bests profitable in both halves: then → with complete prices | New bests profitable in both halves | … in all 24 moved runs | … in fewer than 12 |
|---|---|---|---|---|---|---|---|
| [XPW v2.8, trailing TP](XPW_by_timeframe/README.md) | 2,573 → **745** | 2,114 → **3,705** | 0 of 14 | 11 → 6 | 11 | 2 | 4 |
| [XPW v2.8, S2 / S3 exits](XPW_by_timeframe/README.md) | 2,188 → **197** | 42 → **628** | 1 of 14 | 6 → 2 | 8 | 0 | 6 |
| [ApexForge](ApexForge_HRD_by_timeframe/README.md) | 156 → **265** | 735 → **793** | 3 of 14 | 11 → 7 | 11 | 2 | 2 |
| [HRD](ApexForge_HRD_by_timeframe/README.md) | 424 → **462** | 833 → **623** | 1 of 14 | 11 → 2 | 9 | 1 | 4 |
| [Danny Phantom](DannyPhantomFX_by_timeframe/README.md) | 517 → **486** | 357 → **870** | 2 of 14 | 8 → 2 | 8 | 0 | 6 |
| [GVLiveV2](GVLiveV2_by_timeframe/README.md) | 1,973 → **1,945** | 450 → **475** | 1 of 14 | 9 → 7 | 10 | 1 | 6 |
| [FlashGold Direction Strategy](FlashGold_Direction_Strategy_by_timeframe/README.md) | 1,994 → **1,534** | 299 → **437** | 2 of 14 | 12 → 8 | 13 | 2 | 6 |
| [AMVI](AMVI_by_timeframe/README.md) | 1,632 → **1,665** | 1,168 → **1,383** | 2 of 14 | 14 → 13 | 14 | 6 | 1 |
| [FlashGold v5](FlashGold_v5_by_timeframe/README.md) | 2,933 → **2,142** | 359 → **632** | 1 of 14 | 10 → 6 | 10 | 0 | 4 |
| [Triple RSI](TripleRSI_Pullback_by_timeframe/README.md) | 179 → **211** | 152 → **83** | 1 of 12 | 8 → 4 | 9 | 0 | 3 |

"Profitable in both halves" counts settings with 30 or more trades in each half; settings with the same trades count once. Every setting is in the `.csv.gz` files next to the strategy pages, the moved runs in [`calibration_bests_moved_prices.csv`](backtest_replicas/gold_complete_prices/results/calibration_bests_moved_prices.csv).

## Trailing take profit sweeps

Every activation and offset of a trailing take profit was tried again for XPW v2.8, ApexForge and HRD: 42 gold rows (seven timeframes, direction filter off and on).

- **XPW: only the 2h chart still has a profitable area.** On 4h, 60% of all settings made money with the direction filter off and 48% with it on. With complete prices it is 7% and next to none (3 settings). On 2h it is 44% and 43% (before: 55% and 64%). The 4h setting that had passed the hold-out test, and was then refuted in a review, now loses 1.0%.
- **HRD: more settings make money on the slow charts with the filter on**, 52% on 4h (before: 8%) and 28% on 2h (before: 0%). The gains are small: the best makes +2.6% on 4h and +1.7% on 2h.
- **No trailing setting passes the rule on gold.** It finds a candidate in only one row (ApexForge 1h with the filter off, +0.06%), and that one fails both hold-outs.
- **The best trailing setting is still the best in 10 of the 42 rows.** It makes money in 18 rows (before: 18). When every minute is moved by about 10 cents, it does so in all 24 runs in 4 rows.

| Strategy | Trailing settings that make money: first → complete | Rows where the best setting stays the best | Rows whose best setting makes money: first → complete | … in all 24 moved runs | … in both halves in all 24 |
|---|---|---|---|---|---|
| [XPW v2.8, trailing TP](XPW_by_timeframe/README.md) | 3,639 → **1,291** of 19,306 | 3 of 14 | 5 → **4** | 0 | 0 |
| [ApexForge](ApexForge_HRD_by_timeframe/README.md) | 674 → **716** of 5,488 | 2 of 14 | 9 → **9** | 3 | 0 |
| [HRD](ApexForge_HRD_by_timeframe/README.md) | 216 → **781** of 16,464 | 5 of 14 | 4 → **5** | 1 | 0 |

The full grids are in the `trailing_sweep_all.csv.gz` files next to the strategy pages, the moved runs in [`trailing_bests_moved_prices.csv`](backtest_replicas/gold_complete_prices/results/trailing_bests_moved_prices.csv).

## Time settings of the direction filter

The 30 gold cells of the time search (ten strategies on 15m, 1h and 4h) were run again.

- **The answer is the same.** No gold setting passes the rule.
- **The best settings are mostly different ones.** Only 3 of the 18 earlier gold bests are best again: XPW S2 / S3 1h, GVLiveV2 1h and FlashGold Direction 1h. 10 of the 18 are still profitable in both halves of the period.
- **None of them is firm.** Of the 19 new bests, none stays profitable in both halves in all 24 moved runs, and 7 do so in fewer than half of them.

Tables and details: [FGF_TIME_SEARCH.md](FGF_TIME_SEARCH.md). The moved runs: [`time_search_moved_prices.csv`](backtest_replicas/gold_complete_prices/results/time_search_moved_prices.csv).

## How much a few cents matter

Two price sources for gold never agree to the cent, and neither do two brokers. To see how much of a result hangs on that, every minute's price was moved at random (normal distribution, standard deviation 10 cents, the same move for the four prices of a minute), the candles were rebuilt and the tests repeated, 24 times.

- **10 cents is a fairly hard test.** The two real sources here differ by 5 cents on average, and half of all steps from one minute's close to the next are smaller than 10 cents.
- **On the 1-minute chart it adds noise that real prices do not have.** A strategy that buys small dips finds more of them. There the unmoved result can lie outside the range, so read the 1m ranges with care.
- **From 15m up, read the ranges as the error bar of a gold result.** If a range goes from loss to profit, the data does not say whether the setting wins or loses.

## What still shows the first version

- **Headers of six Pine files:** [`AMVI_FGF_XAUUSD_15m.pine`](AMVI_by_timeframe/AMVI_FGF_XAUUSD_15m.pine), its two risk-sized copies, and the same three in `Fresh_Breaks/AMVI_by_timeframe/`. They quote the loss of -0.72% from the first check; it is -0.69% now. They are Pine files, so they were left alone.
- **The separate Danny Phantom calibration in [`danny_phantom_calibration/`](danny_phantom_calibration/REPORT.md)** (October 2026, gold from 2011 to 2018). Its price file has the same hole: in the 2017 file not one of 337,395 minutes lies between 00:00 and 01:00 UTC. None of its 1,091 listed 1h gold trades from 2011 to 2018 starts in that hour, against 180 in the hour before and 223 in the hour after. It has its own test engine and was not repeated here.
- **The log in [UPDATES.md](UPDATES.md)** describes past changes with the numbers of their time.
- **Working notes in `backtest_replicas/`** (SPEC, notes and reconcile files) keep the candle counts and test results of the first version.
- **Some pooled figures of the [time search](FGF_TIME_SEARCH.md)** that mix Bitcoin and gold could not be split; they are marked "first version" there.

## How to repeat it

The scripts, the order to run them in and the small result tables are in [`backtest_replicas/gold_complete_prices/`](backtest_replicas/gold_complete_prices/README.md).
