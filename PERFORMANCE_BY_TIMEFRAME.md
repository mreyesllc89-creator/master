# Performance report by timeframe

Every strategy at its own default inputs, on every timeframe from 1m to 4h, **normal** against **inverted** (the Update 1 option "Inverted direction", or the file's own "Trade direction: Inverted").

- **Data.** BTCUSD: Bitstamp, 2024-11-17 to 2026-11-17 (2 years). XAUUSD: 2017-01-02 to 2018-06-19 (18 months), complete prices: the bid of the Dukascopy ticks, and for the hour 00:00 to 01:00 UTC, which that source lacks on every day, a second source.
- **Gold recalculated in December 2026.** The first version of this report used the same ticks without that hour, and the ask instead of the bid. The picture is the same (nearly everything loses), but many small figures moved and some changed sign. Old and new side by side: [GOLD_COMPLETE_PRICES.md](GOLD_COMPLETE_PRICES.md). Bitcoin is unchanged.
- **"Realistic"** = stop, target and trailing checked on 1-minute candles, with costs: gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20. This is the figure to trust.
- **"TradingView"** = what TradingView's Strategy Tester should show with the file's own Properties and no Bar Magnifier.
- **Halves** = the trades entered in each half of the window, each half from a fresh start. A real edge should be positive in both.
- **Calibration.** Each strategy's inputs were also searched per timeframe, with the direction as an input (2,756,881 backtests). No setting survived on any timeframe (two ApexForge settings and one Triple RSI setting passed the selection rule and were refuted by independent reviews). See [CALIBRATION_SUMMARY.md](CALIBRATION_SUMMARY.md).
- Nothing was compiled or run in TradingView. The results come from Python replicas of each Pine file (two independent builds each, audited; code in [backtest_replicas](backtest_replicas/README.md)).

## Overview: realistic net result, normal / inverted

Bold = profitable in both halves (a half shown as +0.00% is positive but under 0.005%). FlashGold v5 is in R; all others in % of the account.

"No trades": on gold 5m DannyPhantomFX switches to its built-in XAUUSD 5m preset, whose cost filter never passes on this data; on 1h with the filter on, FlashGold v5's own signal is the filter's 1h signal, and the filter blocks every one of them.

### BTCUSD

| Strategy | 1m | 5m | 15m | 30m | 1h | 2h | 4h |
|---|---|---|---|---|---|---|---|
| [XPW Orientation TDI v2.8 (trailing TP)](XPW_by_timeframe/README.md#inverted-direction-update-1-results-by-timeframe) | -38.6% / -38.0% | -17.3% / -13.9% | -7.8% / -6.3% | -5.6% / -3.9% | -5.5% / -2.1% | -3.0% / -0.58% | -1.2% / -0.22% |
| [XPW Orientation TDI v2.8 (S2 / S3 exits)](XPW_by_timeframe/README.md#the-other-xpw-file-s2--s3-exits-normal-vs-inverted-by-timeframe) | -618.4% / -569.6% | -245.8% / -199.5% | -160.2% / -62.8% | -14.7% / -40.4% | -68.8% / +31.1% | -47.1% / **+57.5%** | -98.3% / +25.3% |
| [ApexForge Flow Resonance](ApexForge_HRD_by_timeframe/README.md#apexforge-normal-vs-inverted) | -6.8% / -6.6% | -1.8% / -0.43% | -0.22% / -0.10% | **+0.16%** / -0.37% | -0.24% / -0.12% | -0.29% / -0.01% | -0.11% / +0.12% |
| [HRD Full Divergence v1.03](ApexForge_HRD_by_timeframe/README.md#hrd-normal-vs-inverted) | -88.6% / -85.7% | -40.0% / -34.9% | -18.9% / -14.2% | -17.0% / -10.3% | -0.44% / -8.2% | -8.5% / **+3.9%** | -7.0% / **+6.8%** |
| [Danny Phantom FX V10.21.1 LiveSafe](DannyPhantomFX_by_timeframe/README.md#inverted-direction-update-1-results-by-timeframe-on-new-data) | -100.0% / -100.0% | -99.2% / -97.8% | -93.1% / -55.6% | -54.3% / -48.8% | -60.6% / +5.3% | **+30.2%** / -0.93% | **+9.3%** / +9.8% |
| [GVLiveV2 Polymarket Pre-Candle](GVLiveV2_by_timeframe/README.md#inverted-direction-update-1-results-by-timeframe-on-new-data) | -100.0% / -100.0% | -100.0% / -100.0% | -91.1% / -90.1% | -55.4% / -67.7% | -71.9% / -32.3% | +25.2% / -6.6% | **+35.2%** / -28.5% |
| [FlashGold Direction Strategy](FlashGold_Direction_Strategy_by_timeframe/README.md) | -100.0% / -100.0% | -100.0% / -100.0% | -99.8% / -99.7% | -98.3% / -95.3% | -80.6% / -44.4% | -52.2% / -36.6% | -9.2% / -12.0% |
| [AMVI Full MTF](AMVI_by_timeframe/README.md#results-by-timeframe-on-new-data-normal-vs-inverted) | -3.3% / -4.9% | -1.1% / -1.1% | -4.2% / -3.3% | -4.5% / +3.4% | -4.8% / **+3.6%** | **+3.4%** / -2.1% | +1.3% / **+1.0%** |
| [FlashGold v5 (BTCUSD)](FlashGold_v5_by_timeframe/README.md) | -10,939R / -61,327R | -4,244R / -23,370R | -1,055R / -8,488R | -250R / -3,834R | no trades | -24.2R / -331R | +155R / -317R |
| [Triple RSI Pullback](TripleRSI_Pullback_by_timeframe/README.md#normal-vs-inverted-at-the-defaults) | -76.4% / -83.6% | -12.3% / -12.5% | -1.6% / -13.1% | -14.2% / +3.2% | +4.8% / -12.1% | **+5.4%** / -9.7% | **+5.3%** / -7.7% |

### XAUUSD

| Strategy | 1m | 5m | 15m | 30m | 1h | 2h | 4h |
|---|---|---|---|---|---|---|---|
| [XPW Orientation TDI v2.8 (trailing TP)](XPW_by_timeframe/README.md#inverted-direction-update-1-results-by-timeframe) | -22.6% / -22.9% | -10.5% / -7.4% | -6.9% / -4.7% | -3.4% / -2.7% | -6.0% / -1.5% | -1.1% / -0.56% | -1.2% / -0.20% |
| [XPW Orientation TDI v2.8 (S2 / S3 exits)](XPW_by_timeframe/README.md#the-other-xpw-file-s2--s3-exits-normal-vs-inverted-by-timeframe) | -3.2% / -3.1% | -1.4% / -0.88% | -0.87% / -0.41% | -0.62% / -0.24% | -0.52% / +0.01% | -0.18% / +0.00% | -0.15% / -0.01% |
| [ApexForge Flow Resonance](ApexForge_HRD_by_timeframe/README.md#apexforge-normal-vs-inverted) | -0.80% / -0.29% | -0.13% / -0.17% | -0.17% / +0.04% | -0.10% / +0.02% | -0.11% / -0.05% | -0.06% / -0.01% | -0.02% / -0.02% |
| [HRD Full Divergence v1.03](ApexForge_HRD_by_timeframe/README.md#hrd-normal-vs-inverted) | -60.5% / -58.2% | -20.7% / -17.6% | -9.2% / -5.4% | -5.2% / -3.0% | -0.73% / -3.1% | -0.52% / -0.97% | **+1.3%** / -2.7% |
| [Danny Phantom FX V10.21.1 LiveSafe](DannyPhantomFX_by_timeframe/README.md#inverted-direction-update-1-results-by-timeframe-on-new-data) | -100.0% / -100.0% | no trades | -92.2% / -89.5% | -72.1% / -35.5% | -37.0% / -2.9% | -49.3% / +27.8% | -18.3% / -3.2% |
| [GVLiveV2 Polymarket Pre-Candle](GVLiveV2_by_timeframe/README.md#inverted-direction-update-1-results-by-timeframe-on-new-data) | -23.8% / -22.7% | -22.2% / -21.2% | -10.9% / -16.6% | -7.2% / **+2.1%** | -0.00% / -11.0% | -1.7% / -10.6% | -1.2% / -8.8% |
| [FlashGold Direction Strategy](FlashGold_Direction_Strategy_by_timeframe/README.md) | -100.0% / -100.0% | -100.0% / -100.0% | -99.9% / -99.7% | -96.3% / -93.8% | -50.4% / -67.7% | -46.7% / -25.8% | -33.4% / -0.07% |
| [AMVI Full MTF](AMVI_by_timeframe/README.md#results-by-timeframe-on-new-data-normal-vs-inverted) | -0.55% / -0.39% | -0.63% / -0.33% | -0.28% / -0.32% | -0.27% / -0.67% | -0.44% / -0.34% | -0.19% / -0.44% | +0.06% / -0.51% |
| [FlashGold v5 (BTCUSD)](FlashGold_v5_by_timeframe/README.md) | -27.0R / -17.3R | -22.9R / -8.0R | -17.5R / -1.1R | -0.3R / -10.3R | no trades | -2.0R / +0.3R | -0.5R / -4.0R |
| [Triple RSI Pullback](TripleRSI_Pullback_by_timeframe/README.md#normal-vs-inverted-at-the-defaults) | -31.9% / -35.8% | -2.7% / -4.1% | -0.27% / -4.2% | **+0.44%** / -4.0% | -0.93% / -1.2% | -0.64% / -0.41% | -1.8% / +0.77% |

### XAUUSD: how much a few cents matter

Two sources never show exactly the same gold price; the two used here differ by 5 cents on average. So every gold test above was repeated 24 times, each time with every minute moved by a random amount (normal distribution, standard deviation $0.10). The tables show the lowest and the highest realistic net result of those runs, in % of the account (FlashGold v5 in R). In 44 of the 136 cells the runs do not even agree on whether the result is a gain or a loss; none is a gain in every run. Read a gold figure as "somewhere in this range", not as an exact number.

**Normal**

| Strategy | 1m | 5m | 15m | 30m | 1h | 2h | 4h |
|---|---|---|---|---|---|---|---|
| XPW Orientation TDI v2.8 (trailing TP) | -25.8 to -23.3 | -13.8 to -9.5 | -8.8 to -4.4 | -6.0 to -2.7 | -7.8 to -3.4 | -3.4 to +0.39 | -3.4 to +0.01 |
| XPW Orientation TDI v2.8 (S2 / S3 exits) | -3.7 to -3.5 | -1.9 to -1.6 | -1.1 to -0.79 | -0.85 to -0.56 | -0.69 to -0.42 | -0.35 to -0.07 | -0.25 to +0.12 |
| ApexForge Flow Resonance | -0.84 to -0.74 | -0.10 to +0.07 | -0.23 to -0.01 | -0.18 to -0.00 | -0.16 to -0.02 | -0.08 to +0.04 | -0.05 to -0.02 |
| HRD Full Divergence v1.03 | -70.2 to -67.4 | -22.6 to -19.1 | -11.1 to -7.3 | -7.8 to -3.1 | -2.5 to +1.3 | -2.4 to +1.9 | -0.49 to +2.8 |
| Danny Phantom FX V10.21.1 LiveSafe | -100.0 | no trades | -91.8 to -76.9 | -82.6 to -40.7 | -45.0 to -5.4 | -51.8 to -25.0 | -28.8 to -7.4 |
| GVLiveV2 Polymarket Pre-Candle | -28.5 to -26.6 | -30.1 to -18.4 | -14.8 to -8.0 | -12.8 to -5.8 | -3.9 to +2.1 | -3.6 to +0.96 | -2.8 to +5.4 |
| FlashGold Direction Strategy | -100.0 | -100.0 | -99.8 to -99.5 | -95.4 to -92.0 | -61.8 to -35.3 | -50.9 to -24.7 | -35.7 to -22.9 |
| AMVI Full MTF | -0.86 to -0.47 | -0.89 to -0.25 | -0.52 to -0.05 | -0.55 to -0.15 | -0.83 to -0.28 | -0.30 to +0.19 | -0.40 to +0.63 |
| FlashGold v5 (BTCUSD) (R) | -38.8 to -26.4 | -34.3 to -22.4 | -24.3 to -12.1 | -7.2 to +4.4 | no trades | -6.4 to +3.0 | -3.0 to +9.3 |
| Triple RSI Pullback | -15.0 to -11.4 | -3.3 to -0.15 | -1.5 to +1.4 | -3.5 to +2.7 | -4.8 to -0.33 | -3.9 to +0.79 | -3.3 to +0.45 |

**Inverted**

| Strategy | 1m | 5m | 15m | 30m | 1h | 2h | 4h |
|---|---|---|---|---|---|---|---|
| XPW Orientation TDI v2.8 (trailing TP) | -23.0 to -20.3 | -10.8 to -6.5 | -6.7 to -3.1 | -2.9 to -0.67 | -1.6 to +0.95 | -1.4 to +0.70 | -1.1 to +0.28 |
| XPW Orientation TDI v2.8 (S2 / S3 exits) | -3.4 to -3.2 | -1.3 to -1.1 | -0.76 to -0.34 | -0.39 to -0.06 | -0.16 to +0.19 | -0.16 to +0.11 | -0.30 to +0.12 |
| ApexForge Flow Resonance | -0.35 to -0.24 | -0.34 to -0.16 | -0.10 to +0.13 | -0.08 to +0.10 | -0.10 to +0.05 | -0.06 to +0.06 | -0.05 to -0.02 |
| HRD Full Divergence v1.03 | -69.2 to -66.2 | -21.6 to -17.6 | -7.5 to -4.1 | -5.1 to -0.91 | -5.2 to -1.6 | -2.4 to +0.90 | -4.1 to -0.18 |
| Danny Phantom FX V10.21.1 LiveSafe | -100.0 | no trades | -92.7 to -80.7 | -56.8 to -12.9 | -39.4 to +3.3 | -18.8 to +25.1 | -18.4 to +7.6 |
| GVLiveV2 Polymarket Pre-Candle | -27.6 to -24.9 | -27.8 to -19.2 | -20.0 to -9.9 | -4.5 to +5.4 | -13.1 to -4.6 | -11.0 to -7.0 | -12.7 to -4.9 |
| FlashGold Direction Strategy | -100.0 | -100.0 | -99.7 to -99.4 | -94.5 to -91.9 | -75.0 to -61.2 | -46.7 to -21.4 | -23.3 to +5.6 |
| AMVI Full MTF | -0.58 to -0.19 | -0.63 to -0.09 | -0.72 to -0.14 | -0.85 to -0.06 | -0.51 to +0.02 | -0.78 to -0.21 | -0.98 to -0.15 |
| FlashGold v5 (BTCUSD) (R) | -15.9 to -4.1 | -7.5 to +4.8 | -4.7 to +6.8 | -13.4 to -3.6 | no trades | -3.9 to +6.7 | -11.9 to -1.3 |
| Triple RSI Pullback | -36.7 to -33.0 | -6.0 to -2.7 | -5.5 to -2.5 | -5.8 to +0.36 | -1.5 to +2.7 | -1.7 to +2.5 | -1.1 to +2.3 |

## By strategy

### XPW Orientation TDI v2.8 (trailing TP)

File: [`xpw_orientation_tdi_v2.8_strategy_trailtp_FGF.pine`](xpw_orientation_tdi_v2.8_strategy_trailtp_FGF.pine). Defaults: 10% of equity per entry, up to 20 entries open, 10,000 account; trailing TP $2 / $1; filter on. Full page: [XPW_by_timeframe/README.md](XPW_by_timeframe/README.md#inverted-direction-update-1-results-by-timeframe).

#### BTCUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 22,169 / 22,169 | -38.6% / -38.0% | -22.8% / -20.4% | -22.7% / -19.7% | 0.42 / 0.42 | 31% / 31% | 38.6% / 38.0% | +49.9% / +51.4% |
| 5m | 8,831 / 8,831 | -17.3% / -13.9% | -9.4% / -8.7% | -7.8% / -6.7% | 0.45 / 0.50 | 33% / 35% | 17.3% / 14.0% | +59.5% / +65.3% |
| 15m | 4,728 / 4,728 | -7.8% / -6.3% | -3.6% / -4.3% | -4.2% / -2.2% | 0.52 / 0.58 | 36% / 38% | 7.9% / 6.4% | +66.0% / +69.4% |
| 30m | 2,943 / 2,943 | -5.6% / -3.9% | -1.9% / -3.8% | -2.3% / -1.6% | 0.52 / 0.61 | 37% / 38% | 5.6% / 4.3% | +58.7% / +59.0% |
| 1h | 1,807 / 1,807 | -5.5% / -2.1% | -1.4% / -4.1% | -1.3% / -0.84% | 0.40 / 0.65 | 38% / 39% | 5.6% / 2.4% | +50.6% / +57.8% |
| 2h | 849 / 849 | -3.0% / -0.58% | -0.57% / -2.5% | -0.34% / -0.24% | 0.36 / 0.74 | 40% / 40% | 3.1% / 0.8% | +33.5% / +36.0% |
| 4h | 486 / 486 | -1.2% / -0.22% | -0.61% / -0.56% | -0.16% / -0.06% | 0.46 / 0.81 | 43% / 40% | 1.2% / 0.4% | +25.7% / +29.5% |

#### XAUUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 11,300 / 11,300 | -22.6% / -22.9% | -11.2% / -12.8% | -13.1% / -11.3% | 0.46 / 0.45 | 31% / 31% | 22.6% / 22.9% | +0.93% / +0.54% |
| 5m | 4,402 / 4,402 | -10.5% / -7.4% | -6.0% / -4.8% | -3.3% / -4.3% | 0.58 / 0.68 | 42% / 41% | 10.8% / 7.8% | -0.44% / +3.3% |
| 15m | 2,265 / 2,265 | -6.9% / -4.7% | -4.6% / -2.4% | -2.2% / -2.5% | 0.64 / 0.74 | 54% / 50% | 7.4% / 4.9% | -0.21% / +1.8% |
| 30m | 1,394 / 1,394 | -3.4% / -2.7% | -3.2% / -0.16% | +0.40% / -3.0% | 0.76 / 0.80 | 65% / 59% | 3.8% / 3.6% | +1.5% / +2.2% |
| 1h | 866 / 866 | -6.0% / -1.5% | -3.9% / -2.2% | +0.25% / -1.8% | 0.56 / 0.85 | 70% / 70% | 6.3% / 2.1% | -2.1% / +3.0% |
| 2h | 422 / 422 | -1.1% / -0.56% | -0.74% / -0.34% | +1.0% / -1.6% | 0.82 / 0.90 | 80% / 80% | 1.8% / 1.9% | +1.8% / +2.8% |
| 4h | 248 / 248 | -1.2% / -0.20% | -0.90% / -0.28% | +0.37% / -0.57% | 0.71 / 0.93 | 82% / 83% | 1.6% / 1.1% | +1.4% / +2.4% |

### XPW Orientation TDI v2.8 (S2 / S3 exits)

File: [`xpw_orientation_tdi_v2.8_strategy_FGF.pine`](xpw_orientation_tdi_v2.8_strategy_FGF.pine). Defaults: 0.1 unit per entry on a 10,000 account (results in % of 10,000; on BTC below -100% means the account would be gone, margin is not modelled); stop 3 ATR, target 1R, ATR trail; filter on. Full page: [XPW_by_timeframe/README.md](XPW_by_timeframe/README.md#the-other-xpw-file-s2--s3-exits-normal-vs-inverted-by-timeframe).

#### BTCUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 22,169 / 22,169 | -618.4% / -569.6% | -367.8% / -250.6% | -334.3% / -235.3% | 0.51 / 0.54 | 44% / 44% | 619.3% / 567.4% | +178.3% / +227.1% |
| 5m | 8,831 / 8,831 | -245.8% / -199.5% | -169.4% / -76.4% | -105.7% / -93.8% | 0.77 / 0.80 | 65% / 65% | 236.8% / 203.7% | +110.0% / +160.9% |
| 15m | 4,728 / 4,728 | -160.2% / -62.8% | -90.6% / -69.7% | -45.6% / -17.2% | 0.84 / 0.93 | 71% / 70% | 158.6% / 73.7% | +56.6% / +173.0% |
| 30m | 2,943 / 2,943 | -14.7% / -40.4% | +30.4% / -45.0% | -50.6% / +10.2% | 0.98 / 0.95 | 74% / 69% | 43.5% / 85.2% | +134.2% / +137.4% |
| 1h | 1,807 / 1,807 | -68.8% / +31.1% | -6.8% / -62.0% | -31.3% / +62.4% | 0.91 / 1.05 | 72% / 70% | 87.8% / 74.7% | +47.9% / +189.1% |
| 2h | 849 / 849 | -47.1% / +57.5% | -2.6% / -44.5% | +47.9% / +9.6% | 0.91 / 1.13 | 69% / 72% | 72.1% / 30.6% | +19.9% / +134.9% |
| 4h | 486 / 486 | -98.3% / +25.3% | -70.1% / -28.2% | +33.7% / -8.4% | 0.78 / 1.07 | 67% / 68% | 122.0% / 27.7% | -62.0% / +75.2% |

#### XAUUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 11,300 / 11,300 | -3.2% / -3.1% | -1.5% / -1.7% | -1.6% / -1.5% | 0.22 / 0.22 | 26% / 27% | 3.2% / 3.1% | +0.19% / +0.29% |
| 5m | 4,402 / 4,402 | -1.4% / -0.88% | -0.75% / -0.70% | -0.38% / -0.50% | 0.46 / 0.62 | 53% / 56% | 1.5% / 0.9% | +0.01% / +0.58% |
| 15m | 2,265 / 2,265 | -0.87% / -0.41% | -0.48% / -0.39% | -0.14% / -0.27% | 0.61 / 0.79 | 68% / 69% | 0.9% / 0.5% | -0.02% / +0.45% |
| 30m | 1,394 / 1,394 | -0.62% / -0.24% | -0.53% / -0.09% | +0.09% / -0.33% | 0.69 / 0.86 | 71% / 70% | 0.7% / 0.4% | -0.07% / +0.31% |
| 1h | 866 / 866 | -0.52% / +0.01% | -0.30% / -0.22% | +0.12% / -0.12% | 0.70 / 1.00 | 70% / 71% | 0.6% / 0.2% | -0.13% / +0.42% |
| 2h | 422 / 422 | -0.18% / +0.00% | -0.09% / -0.09% | +0.15% / -0.14% | 0.83 / 1.01 | 73% / 72% | 0.3% / 0.2% | +0.04% / +0.25% |
| 4h | 248 / 248 | -0.15% / -0.01% | -0.11% / -0.05% | +0.10% / -0.11% | 0.83 / 0.99 | 70% / 69% | 0.3% / 0.2% | -0.01% / +0.11% |

### ApexForge Flow Resonance

File: [`ApexForge_Flow_Resonance_Strategy_FGF.pine`](ApexForge_Flow_Resonance_Strategy_FGF.pine). Defaults: 1% of equity per trade (so the figures are small); Reward:Risk 3; filter on. Full page: [ApexForge_HRD_by_timeframe/README.md](ApexForge_HRD_by_timeframe/README.md#apexforge-normal-vs-inverted).

#### BTCUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 17,221 / 17,197 | -6.8% / -6.6% | -3.1% / -3.8% | -3.3% / -3.3% | 0.65 / 0.64 | 29% / 46% | 6.8% / 6.6% | -13.0% / -12.7% |
| 5m | 3,076 / 3,020 | -1.8% / -0.43% | -0.85% / -0.92% | -0.16% / -0.26% | 0.78 / 0.94 | 36% / 52% | 1.9% / 0.7% | -3.0% / -1.6% |
| 15m | 861 / 823 | -0.22% / -0.10% | -0.12% / -0.10% | +0.01% / -0.11% | 0.95 / 0.98 | 42% / 48% | 0.7% / 0.3% | -0.56% / -0.43% |
| 30m | 274 / 261 | +0.16% / -0.37% | +0.00% / +0.16% | +0.25% / -0.62% | 1.08 / 0.83 | 41% / 39% | 0.3% / 0.8% | +0.05% / -0.47% |
| 1h | 76 / 75 | -0.24% / -0.12% | -0.19% / -0.05% | +0.07% / -0.19% | 0.75 / 0.86 | 33% / 35% | 0.3% / 0.4% | -0.27% / -0.15% |
| 2h | 26 / 26 | -0.29% / -0.01% | -0.20% / -0.09% | +0.19% / -0.20% | 0.36 / 0.97 | 19% / 27% | 0.3% / 0.2% | -0.30% / -0.02% |
| 4h | 10 / 10 | -0.11% / +0.12% | -0.03% / -0.08% | +0.18% / -0.05% | 0.49 / 1.94 | 30% / 40% | 0.2% / 0.1% | -0.12% / +0.12% |

#### XAUUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 2,328 / 2,328 | -0.80% / -0.29% | -0.37% / -0.44% | -0.17% / -0.12% | 0.59 / 0.82 | 28% / 49% | 0.8% / 0.3% | -2.1% / -1.6% |
| 5m | 620 / 618 | -0.13% / -0.17% | -0.10% / -0.03% | -0.05% / -0.12% | 0.85 / 0.81 | 37% / 52% | 0.2% / 0.3% | -0.48% / -0.51% |
| 15m | 256 / 250 | -0.17% / +0.04% | -0.11% / -0.06% | +0.04% / -0.00% | 0.77 / 1.06 | 39% / 58% | 0.2% / 0.1% | -0.31% / -0.11% |
| 30m | 136 / 136 | -0.10% / +0.02% | -0.10% / -0.01% | +0.10% / -0.08% | 0.77 / 1.05 | 38% / 57% | 0.1% / 0.2% | -0.18% / -0.05% |
| 1h | 42 / 43 | -0.11% / -0.05% | -0.05% / -0.06% | +0.00% / -0.05% | 0.55 / 0.77 | 33% / 47% | 0.2% / 0.1% | -0.13% / -0.07% |
| 2h | 17 / 14 | -0.06% / -0.01% | -0.02% / -0.03% | -0.03% / +0.02% | 0.54 / 0.90 | 41% / 43% | 0.1% / 0.1% | -0.06% / -0.02% |
| 4h | 1 / 1 | -0.02% / -0.02% | -0.02% / +0.00% | -0.02% / +0.00% | 0.00 / 0.00 | 0% / 0% | 0.0% / 0.1% | -0.02% / -0.02% |

### HRD Full Divergence v1.03

File: [`HRD_Full_Divergence_Strategy_v1_03_FGF.pine`](HRD_Full_Divergence_Strategy_v1_03_FGF.pine). Defaults: risk 1% of equity per trade; stop 2%, take profit 4%, close after 5 candles, hybrid exit; filter on. Full page: [ApexForge_HRD_by_timeframe/README.md](ApexForge_HRD_by_timeframe/README.md#hrd-normal-vs-inverted).

#### BTCUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 10,186 / 10,186 | -88.6% / -85.7% | -65.4% / -67.1% | -59.8% / -64.5% | 0.44 / 0.50 | 32% / 33% | 88.8% / 85.7% | -11.6% / +11.0% |
| 5m | 2,282 / 2,282 | -40.0% / -34.9% | -25.4% / -19.5% | -13.7% / -24.5% | 0.67 / 0.72 | 39% / 43% | 40.8% / 35.5% | -5.0% / +3.1% |
| 15m | 909 / 909 | -18.9% / -14.2% | -9.0% / -10.8% | -7.9% / -6.8% | 0.80 / 0.85 | 45% / 44% | 19.5% / 18.7% | -2.6% / +3.0% |
| 30m | 576 / 575 | -17.0% / -10.3% | -11.6% / -6.1% | -4.8% / -5.8% | 0.79 / 0.87 | 46% / 46% | 20.9% / 14.5% | -6.8% / +0.66% |
| 1h | 248 / 248 | -0.44% / -8.2% | +4.8% / -5.0% | -9.1% / +1.0% | 0.99 / 0.82 | 51% / 43% | 9.4% / 10.8% | +4.7% / -3.5% |
| 2h | 97 / 97 | -8.5% / +3.9% | -3.0% / -5.6% | +0.57% / +3.4% | 0.69 / 1.17 | 43% / 47% | 14.6% / 5.8% | -6.7% / +6.0% |
| 4h | 48 / 47 | -7.0% / +6.8% | -6.3% / -0.76% | +4.3% / +2.4% | 0.59 / 1.65 | 38% / 55% | 9.8% / 2.7% | -6.1% / +7.8% |

#### XAUUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 7,673 / 7,673 | -60.5% / -58.2% | -38.3% / -36.0% | -35.9% / -34.9% | 0.21 / 0.22 | 20% / 22% | 60.5% / 58.2% | -2.8% / +2.9% |
| 5m | 1,811 / 1,811 | -20.7% / -17.6% | -9.0% / -12.9% | -11.9% / -6.5% | 0.44 / 0.49 | 33% / 36% | 20.9% / 17.7% | -1.9% / +1.9% |
| 15m | 644 / 644 | -9.2% / -5.4% | -5.0% / -4.4% | -3.1% / -2.4% | 0.60 / 0.74 | 40% / 45% | 9.5% / 6.5% | -2.0% / +2.1% |
| 30m | 380 / 380 | -5.2% / -3.0% | -0.78% / -4.4% | -3.4% / +0.47% | 0.70 / 0.82 | 44% / 41% | 6.0% / 4.7% | -0.83% / +1.4% |
| 1h | 162 / 162 | -0.73% / -3.1% | -1.2% / +0.49% | -0.94% / -2.2% | 0.92 / 0.69 | 45% / 43% | 2.0% / 4.0% | +1.2% / -1.3% |
| 2h | 62 / 62 | -0.52% / -0.97% | -0.17% / -0.35% | -0.78% / -0.19% | 0.91 / 0.84 | 53% / 45% | 1.9% / 1.8% | +0.21% / -0.24% |
| 4h | 44 / 45 | +1.3% / -2.7% | +1.2% / +0.06% | -1.5% / -1.3% | 1.26 / 0.64 | 57% / 42% | 2.2% / 3.0% | +1.8% / -2.2% |

### Danny Phantom FX V10.21.1 LiveSafe

File: [`DannyPhantomFX_V10_21_1_LiveSafe_FGF.pine`](DannyPhantomFX_V10_21_1_LiveSafe_FGF.pine). Defaults: risk 1% of equity on a 2,000 account (-100% = the account could no longer size a trade); "Signal direction" at its default "Inverted (V10 design)"; filter on. Full page: [DannyPhantomFX_by_timeframe/README.md](DannyPhantomFX_by_timeframe/README.md#inverted-direction-update-1-results-by-timeframe-on-new-data).

#### BTCUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 1,208 / 1,233 | -100.0% / -100.0% | -99.9% / -44.1% | -99.9% / -33.1% | 0.47 / 0.59 | 19% / 21% | 100.0% / 100.0% | +227.1% / +1,245% |
| 5m | 2,495 / 2,598 | -99.2% / -97.8% | -94.3% / -85.5% | -87.1% / -82.9% | 0.73 / 0.84 | 21% / 22% | 99.3% / 98.5% | +25.4% / +489.5% |
| 15m | 1,389 / 1,334 | -93.1% / -55.6% | -81.9% / -61.9% | -23.8% / -41.7% | 0.74 / 0.92 | 25% / 25% | 94.3% / 66.7% | -72.8% / +81.1% |
| 30m | 1,030 / 904 | -54.3% / -48.8% | -5.4% / -51.7% | -33.8% / -22.6% | 0.91 / 0.88 | 33% / 27% | 68.7% / 67.1% | -3.7% / -5.0% |
| 1h | 779 / 631 | -60.6% / +5.3% | -22.6% / -49.1% | -3.8% / +9.4% | 0.84 / 1.02 | 35% / 33% | 67.4% / 27.8% | -42.4% / +47.7% |
| 2h | 425 / 345 | +30.2% / -0.93% | +10.0% / +18.4% | +17.3% / -15.5% | 1.11 / 1.00 | 38% / 30% | 16.2% / 18.9% | +51.5% / +11.9% |
| 4h | 216 / 176 | +9.3% / +9.8% | +7.8% / +1.4% | -2.2% / +12.3% | 1.07 / 1.09 | 36% / 30% | 18.3% / 14.2% | +15.2% / +14.8% |

#### XAUUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 1,295 / 1,328 | -100.0% / -100.0% | -100.0% / +0.00% | -100.0% / +0.00% | 0.38 / 0.47 | 19% / 19% | 100.0% / 100.0% | -100.0% / -100.0% |
| 5m | 0 / 0 | no trades | | | | | | |
| 15m | 1,044 / 1,032 | -92.2% / -89.5% | -79.8% / -61.6% | -68.6% / -66.4% | 0.65 / 0.75 | 25% / 24% | 94.0% / 90.5% | -100.0% / -100.0% |
| 30m | 684 / 569 | -72.1% / -35.5% | -64.4% / -21.6% | -18.3% / -21.0% | 0.73 / 0.91 | 21% / 20% | 77.1% / 48.8% | -99.6% / -99.1% |
| 1h | 426 / 331 | -37.0% / -2.9% | -42.4% / +9.4% | +18.0% / -17.7% | 0.82 / 0.99 | 25% / 22% | 59.4% / 39.0% | -88.9% / -82.8% |
| 2h | 230 / 194 | -49.3% / +27.8% | -39.4% / -16.3% | +45.4% / -12.1% | 0.59 / 1.14 | 20% / 23% | 50.9% / 27.7% | -71.4% / -37.6% |
| 4h | 121 / 98 | -18.3% / -3.2% | -24.7% / +8.5% | +16.2% / -16.7% | 0.75 / 0.96 | 24% / 19% | 29.1% / 21.9% | -42.4% / -32.3% |

### GVLiveV2 Polymarket Pre-Candle

File: [`GVLiveV2_Polymarket_PreCandle_Strategy_FGF.pine`](GVLiveV2_Polymarket_PreCandle_Strategy_FGF.pine). Defaults: risk 1% of equity on a 100,000 account, at most 50 units (gold is capped at 50 oz, so its percentages are small); filter OFF, as in the file. Full page: [GVLiveV2_by_timeframe/README.md](GVLiveV2_by_timeframe/README.md#inverted-direction-update-1-results-by-timeframe-on-new-data).

#### BTCUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 915 / 1,000 | -100.0% / -100.0% | -100.0% / -43.1% | -100.0% / -41.6% | 0.30 / 0.51 | 20% / 22% | 100.0% / 100.0% | +740.7% / +810.3% |
| 5m | 2,688 / 2,530 | -100.0% / -100.0% | -97.0% / -99.6% | -99.4% / -99.2% | 0.83 / 0.71 | 19% / 18% | 100.0% / 100.0% | +872.6% / +235.6% |
| 15m | 2,107 / 1,985 | -91.1% / -90.1% | -57.1% / -79.3% | -90.5% / +4.0% | 0.89 / 0.84 | 18% / 18% | 91.6% / 92.9% | +298.3% / +220.8% |
| 30m | 1,275 / 1,228 | -55.4% / -67.7% | +15.5% / -61.4% | -69.6% / +6.1% | 0.94 / 0.90 | 18% / 17% | 72.7% / 74.0% | +82.5% / +16.6% |
| 1h | 741 / 663 | -71.9% / -32.3% | -38.9% / -54.0% | +16.3% / -41.8% | 0.83 / 0.95 | 15% / 17% | 76.7% / 55.7% | -52.2% / +6.3% |
| 2h | 359 / 373 | +25.2% / -6.6% | +28.7% / -2.7% | +17.6% / -20.6% | 1.07 / 0.98 | 19% / 18% | 19.9% / 47.0% | +48.1% / +11.2% |
| 4h | 155 / 170 | +35.2% / -28.5% | +13.4% / +19.2% | +1.1% / -29.3% | 1.25 / 0.80 | 21% / 15% | 14.5% / 38.0% | +42.0% / -24.7% |

#### XAUUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 1,659 / 1,666 | -23.8% / -22.7% | -11.5% / -13.8% | -11.9% / -12.2% | 0.30 / 0.33 | 18% / 19% | 23.8% / 22.9% | +1.1% / +2.3% |
| 5m | 1,512 / 1,477 | -22.2% / -21.2% | -11.8% / -11.7% | -10.8% / -11.7% | 0.60 / 0.61 | 17% / 17% | 22.3% / 21.2% | +0.48% / +0.81% |
| 15m | 1,021 / 1,028 | -10.9% / -16.6% | -5.9% / -5.3% | -8.6% / -8.8% | 0.83 / 0.76 | 18% / 16% | 12.2% / 19.5% | +4.0% / -1.2% |
| 30m | 625 / 596 | -7.2% / +2.1% | -3.6% / -3.8% | +0.51% / +1.6% | 0.87 / 1.04 | 18% / 20% | 8.8% / 5.4% | +2.2% / +11.0% |
| 1h | 327 / 341 | -0.00% / -11.0% | +2.0% / -2.0% | -3.7% / -7.6% | 1.00 / 0.74 | 18% / 15% | 4.7% / 12.6% | +4.9% / -5.9% |
| 2h | 199 / 184 | -1.7% / -10.6% | +6.4% / -7.6% | -4.5% / -6.4% | 0.95 / 0.67 | 18% / 14% | 9.5% / 12.7% | +1.3% / -7.8% |
| 4h | 85 / 90 | -1.2% / -8.8% | +3.4% / -4.4% | -5.6% / -3.3% | 0.94 / 0.61 | 18% / 11% | 6.7% / 9.8% | +0.12% / -7.4% |

### FlashGold Direction Strategy

File: [`FlashGold_Direction_Strategy.pine`](FlashGold_Direction_Strategy.pine). Defaults: risk 0.5% of equity on a 10,000 account; trade at the start of each filter zone, stop 1 ATR, target 3R; the filter is always on. Full page: [FlashGold_Direction_Strategy_by_timeframe/README.md](FlashGold_Direction_Strategy_by_timeframe/README.md).

#### BTCUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 2,391 / 2,524 | -100.0% / -100.0% | -100.0% / -46.3% | -100.0% / -45.5% | 0.48 / 0.35 | 23% / 33% | 100.0% / 100.0% | +26,274% / +63,461% |
| 5m | 5,216 / 5,228 | -100.0% / -100.0% | -99.9% / -65.6% | -99.9% / -66.7% | 0.67 / 0.62 | 23% / 44% | 100.0% / 100.0% | +101.0% / +2,761% |
| 15m | 7,772 / 8,781 | -99.8% / -99.7% | -97.7% / -93.4% | -97.3% / -90.1% | 0.80 / 0.71 | 24% / 50% | 99.9% / 99.7% | -11.7% / +330.8% |
| 30m | 6,769 / 6,769 | -98.3% / -95.3% | -87.0% / -86.5% | -84.6% / -69.4% | 0.82 / 0.77 | 27% / 52% | 98.3% / 95.3% | -21.1% / +144.1% |
| 1h | 3,233 / 3,233 | -80.6% / -44.4% | -46.6% / -63.7% | -24.7% / -26.1% | 0.83 / 0.91 | 29% / 51% | 82.0% / 49.2% | -35.0% / +99.5% |
| 2h | 2,242 / 2,242 | -52.2% / -36.6% | -23.7% / -37.3% | -25.4% / -15.0% | 0.87 / 0.90 | 39% / 47% | 56.8% / 45.1% | -14.5% / +13.6% |
| 4h | 1,465 / 1,465 | -9.2% / -12.0% | -7.5% / -1.8% | -3.6% / -8.7% | 0.96 / 0.95 | 45% / 44% | 23.8% / 24.7% | +17.4% / +13.4% |

#### XAUUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 2,611 / 2,753 | -100.0% / -100.0% | -100.0% / -19.5% | -100.0% / -21.0% | 0.27 / 0.15 | 19% / 19% | 100.0% / 100.0% | -76.5% / +144.5% |
| 5m | 4,701 / 5,274 | -100.0% / -100.0% | -100.0% / -96.1% | -100.0% / -98.0% | 0.47 / 0.34 | 20% / 37% | 100.0% / 100.0% | -74.4% / +116.3% |
| 15m | 4,488 / 4,488 | -99.9% / -99.7% | -95.0% / -97.0% | -94.3% / -94.1% | 0.60 / 0.50 | 22% / 47% | 99.9% / 99.7% | -40.0% / +28.6% |
| 30m | 3,135 / 3,135 | -96.3% / -93.8% | -83.9% / -77.2% | -76.1% / -74.1% | 0.62 / 0.58 | 25% / 50% | 96.3% / 94.1% | -36.3% / +8.1% |
| 1h | 1,539 / 1,539 | -50.4% / -67.7% | -33.3% / -25.7% | -47.2% / -38.8% | 0.82 / 0.68 | 30% / 47% | 53.6% / 67.7% | +30.6% / -12.9% |
| 2h | 1,075 / 1,075 | -46.7% / -25.8% | -23.4% / -30.4% | -18.7% / -8.7% | 0.76 / 0.87 | 38% / 45% | 48.3% / 27.4% | -12.4% / +19.4% |
| 4h | 723 / 723 | -33.4% / -0.07% | -22.1% / -14.6% | +6.3% / -6.0% | 0.73 / 1.00 | 42% / 46% | 35.3% / 9.1% | -16.4% / +25.4% |

### AMVI Full MTF

File: [`AMVI_Full_MTF_Strategy_FGF.pine`](AMVI_Full_MTF_Strategy_FGF.pine). Defaults: 10% of equity per trade (so the figures are small); direction from the filter. Full page: [AMVI_by_timeframe/README.md](AMVI_by_timeframe/README.md#results-by-timeframe-on-new-data-normal-vs-inverted).

#### BTCUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 1,124 / 1,117 | -3.3% / -4.9% | -2.3% / -0.98% | -2.2% / -2.7% | 0.84 / 0.77 | 34% / 33% | 3.6% / 5.0% | -7.5% / -9.0% |
| 5m | 850 / 883 | -1.1% / -1.1% | -4.0% / +3.0% | +2.5% / -3.5% | 0.96 / 0.96 | 37% / 36% | 4.2% / 4.2% | -4.3% / -4.5% |
| 15m | 638 / 654 | -4.2% / -3.3% | -3.1% / -1.1% | -1.7% / -1.6% | 0.86 / 0.89 | 37% / 36% | 4.9% / 4.9% | -6.6% / -5.8% |
| 30m | 434 / 425 | -4.5% / +3.4% | -5.6% / +1.2% | +4.6% / -1.2% | 0.82 / 1.14 | 40% / 41% | 7.7% / 3.6% | -6.1% / +1.4% |
| 1h | 303 / 288 | -4.8% / +3.6% | -2.2% / -2.6% | +1.8% / +1.8% | 0.77 / 1.20 | 41% / 44% | 6.5% / 1.7% | -5.9% / +2.5% |
| 2h | 206 / 200 | +3.4% / -2.1% | +2.5% / +0.84% | -2.3% / +0.22% | 1.24 / 0.87 | 50% / 38% | 1.5% / 4.1% | +2.5% / -2.9% |
| 4h | 132 / 125 | +1.3% / +1.0% | +1.4% / -0.12% | +0.49% / +0.53% | 1.11 / 1.10 | 45% / 50% | 2.6% / 2.6% | +0.73% / +0.52% |

#### XAUUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 316 / 327 | -0.55% / -0.39% | -0.23% / -0.32% | -0.20% / -0.19% | 0.74 / 0.82 | 35% / 38% | 0.7% / 0.4% | -2.4% / -2.3% |
| 5m | 269 / 264 | -0.63% / -0.33% | -0.20% / -0.44% | -0.40% / +0.07% | 0.79 / 0.88 | 35% / 39% | 0.7% / 0.6% | -2.1% / -1.8% |
| 15m | 210 / 209 | -0.28% / -0.32% | -0.15% / -0.13% | -0.40% / +0.08% | 0.90 / 0.88 | 42% / 39% | 0.6% / 0.7% | -1.5% / -1.5% |
| 30m | 137 / 136 | -0.27% / -0.67% | -0.32% / +0.06% | -0.10% / -0.57% | 0.87 / 0.69 | 45% / 34% | 0.8% / 0.7% | -1.1% / -1.5% |
| 1h | 102 / 99 | -0.44% / -0.34% | +0.12% / -0.56% | -0.24% / -0.10% | 0.74 / 0.80 | 43% / 38% | 0.9% / 0.5% | -1.0% / -0.91% |
| 2h | 66 / 67 | -0.19% / -0.44% | -0.01% / -0.19% | -0.21% / -0.24% | 0.85 / 0.70 | 47% / 37% | 0.6% / 0.5% | -0.57% / -0.83% |
| 4h | 50 / 51 | +0.06% / -0.51% | +0.15% / -0.08% | -0.34% / -0.17% | 1.05 / 0.65 | 52% / 33% | 0.3% / 0.7% | -0.22% / -0.80% |

### FlashGold v5 (BTCUSD)

File: [`FlashGold_v5_Strategy_BTCUSD_FGF.pine`](FlashGold_v5_Strategy_BTCUSD_FGF.pine). Defaults: a fixed 10 units on a 100,000 account with no margin, so results are in R (1R = the $30 stop x 10 units = $300); filter on. Full page: [FlashGold_v5_by_timeframe/README.md](FlashGold_v5_by_timeframe/README.md).

#### BTCUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|
| 1m | 27,775 / 52,369 | -10,939R / -61,327R | -6,859R / -4,080R | -37,557R / -23,771R | 0.76 / 0.38 | 24% / 14% | -10,838R / -61,058R |
| 5m | 13,399 / 19,707 | -4,244R / -23,370R | -2,271R / -1,972R | -14,276R / -9,095R | 0.81 / 0.37 | 23% / 13% | +1,250R / -23,433R |
| 15m | 5,868 / 7,304 | -1,055R / -8,488R | -466R / -589R | -5,344R / -3,144R | 0.89 / 0.38 | 21% / 12% | +4,555R / -8,595R |
| 30m | 2,806 / 3,080 | -250R / -3,834R | -219R / -30.8R | -2,229R / -1,605R | 0.95 / 0.34 | 19% / 10% | +4,918R / -4,017R |
| 1h | 0 / 0 | no trades | | | | | |
| 2h | 241 / 243 | -24.2R / -331R | -63.1R / +38.9R | -163R / -168R | 0.94 / 0.31 | 12% / 5% | +1,401R / -319R |
| 4h | 163 / 164 | +155R / -317R | -90.2R / +245R | -197R / -121R | 1.59 / 0.04 | 13% / 4% | +1,277R / -347R |

#### XAUUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|
| 1m | 2,215 / 2,215 | -27.0R / -17.3R | -14.2R / -12.9R | -8.0R / -9.3R | 0.75 / 0.83 | 39% / 56% | -50.1R / -32.9R |
| 5m | 1,543 / 1,543 | -22.9R / -8.0R | -11.4R / -11.5R | -4.1R / -3.9R | 0.74 / 0.90 | 40% / 53% | -38.9R / -18.9R |
| 15m | 927 / 927 | -17.5R / -1.1R | -11.0R / -6.5R | +1.5R / -2.5R | 0.74 / 0.98 | 40% / 54% | -27.0R / -7.6R |
| 30m | 525 / 527 | -0.3R / -10.3R | -0.2R / -0.1R | -5.2R / -5.1R | 0.99 / 0.79 | 42% / 55% | -5.7R / -14.0R |
| 1h | 0 / 0 | no trades | | | | | |
| 2h | 71 / 76 | -2.0R / +0.3R | +0.0R / -2.0R | -0.1R / +0.4R | 0.89 / 1.02 | 45% / 58% | -2.7R / -0.2R |
| 4h | 25 / 31 | -0.5R / -4.0R | -0.4R / -0.2R | -3.1R / -1.0R | 0.94 / 0.71 | 40% / 52% | -0.8R / -4.3R |

### Triple RSI Pullback

File: [`Triple_RSI_Pullback_Strategy_FGF.pine`](Triple_RSI_Pullback_Strategy_FGF.pine). Defaults: 100% of equity per trade on a 10,000 account; buy when RSI(5) is below 30 after three falls, sell when RSI is above 50; no stop or target; filter on. Full page: [TripleRSI_Pullback_by_timeframe/README.md](TripleRSI_Pullback_by_timeframe/README.md#normal-vs-inverted-at-the-defaults).

#### BTCUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 4,025 / 4,025 | -76.4% / -83.6% | -49.2% / -53.4% | -62.1% / -56.6% | 0.43 / 0.40 | 42% / 22% | 76.5% / 83.8% | -46.6% / -62.9% |
| 5m | 326 / 326 | -12.3% / -12.5% | -8.8% / -3.9% | -5.0% / -7.9% | 0.60 / 0.65 | 58% / 29% | 13.3% / 13.3% | -6.3% / -6.5% |
| 15m | 187 / 187 | -1.6% / -13.1% | +4.1% / -5.5% | -11.6% / -1.7% | 0.95 / 0.62 | 65% / 27% | 9.2% / 18.9% | +2.2% / -9.8% |
| 30m | 140 / 140 | -14.2% / +3.2% | -9.2% / -5.6% | +3.3% / -0.09% | 0.64 / 1.09 | 61% / 35% | 15.7% / 10.7% | -11.8% / +6.2% |
| 1h | 85 / 85 | +4.8% / -12.1% | +9.3% / -4.1% | -13.4% / +1.5% | 1.17 / 0.64 | 61% / 34% | 8.7% / 21.3% | +6.6% / -10.6% |
| 2h | 51 / 51 | +5.4% / -9.7% | +2.8% / +2.5% | -5.7% / -4.2% | 1.23 / 0.67 | 61% / 39% | 7.8% / 13.2% | +6.5% / -8.7% |
| 4h | 27 / 27 | +5.3% / -7.7% | +0.48% / +4.8% | -2.1% / -5.8% | 1.35 / 0.64 | 63% / 33% | 9.6% / 15.3% | +5.9% / -7.2% |

#### XAUUSD

| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |
|---|---|---|---|---|---|---|---|---|
| 1m | 1,884 / 1,884 | -31.9% / -35.8% | -18.7% / -16.2% | -20.6% / -19.2% | 0.15 / 0.24 | 21% / 15% | 31.9% / 36.0% | -27.0% / -31.8% |
| 5m | 157 / 157 | -2.7% / -4.1% | -1.8% / -0.98% | -1.9% / -2.2% | 0.48 / 0.45 | 50% / 20% | 3.2% / 4.1% | -2.2% / -3.6% |
| 15m | 103 / 103 | -0.27% / -4.2% | -1.4% / +1.1% | -0.78% / -3.4% | 0.94 / 0.44 | 65% / 19% | 2.1% / 5.0% | +0.06% / -3.9% |
| 30m | 81 / 81 | +0.44% / -4.0% | +0.34% / +0.10% | -2.1% / -1.9% | 1.08 / 0.52 | 65% / 30% | 1.5% / 5.2% | +0.69% / -3.7% |
| 1h | 48 / 48 | -0.93% / -1.2% | +0.13% / -1.1% | -1.5% / +0.27% | 0.84 / 0.80 | 56% / 42% | 2.9% / 3.0% | -0.77% / -1.1% |
| 2h | 28 / 28 | -0.64% / -0.41% | +1.5% / -2.1% | -2.1% / +1.7% | 0.88 / 0.92 | 64% / 36% | 3.5% / 4.4% | -0.55% / -0.32% |
| 4h | 18 / 18 | -1.8% / +0.77% | -1.5% / -0.23% | +0.79% / -0.03% | 0.67 / 1.18 | 56% / 39% | 3.9% / 3.8% | -1.7% / +0.83% |

