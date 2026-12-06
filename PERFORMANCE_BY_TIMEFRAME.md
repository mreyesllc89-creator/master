# Performance report by timeframe

Every strategy at its own default inputs, on every timeframe from 1m to 4h, **normal** against **inverted** (the Update 1 option "Inverted direction", or the file's own "Trade direction: Inverted").

- **Data.** BTCUSD: Bitstamp, 2024-11-17 to 2026-11-17 (2 years). XAUUSD: Dukascopy, 2017-01-02 to 2018-06-19 (18 months).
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
| [XPW Orientation TDI v2.8 (trailing TP)](XPW_by_timeframe/README.md#inverted-direction-update-1-results-by-timeframe) | -22.1% / -21.7% | -9.2% / -9.4% | -4.4% / -7.6% | -2.9% / -4.7% | -5.5% / -2.5% | -0.29% / -1.5% | -1.1% / -0.49% |
| [XPW Orientation TDI v2.8 (S2 / S3 exits)](XPW_by_timeframe/README.md#the-other-xpw-file-s2--s3-exits-normal-vs-inverted-by-timeframe) | -3.1% / -2.9% | -1.2% / -1.1% | -0.67% / -0.77% | -0.35% / -0.45% | -0.25% / -0.29% | -0.01% / -0.28% | **+0.07%** / -0.36% |
| [ApexForge Flow Resonance](ApexForge_HRD_by_timeframe/README.md#apexforge-normal-vs-inverted) | -0.79% / -0.22% | -0.07% / -0.22% | -0.17% / +0.05% | -0.08% / **+0.01%** | -0.08% / -0.04% | -0.03% / **+0.04%** | -0.04% / -0.04% |
| [HRD Full Divergence v1.03](ApexForge_HRD_by_timeframe/README.md#hrd-normal-vs-inverted) | -58.8% / -55.7% | -20.4% / -16.4% | -9.4% / -5.2% | -3.5% / -4.7% | -1.3% / -2.6% | -2.9% / +1.2% | -0.48% / -1.1% |
| [Danny Phantom FX V10.21.1 LiveSafe](DannyPhantomFX_by_timeframe/README.md#inverted-direction-update-1-results-by-timeframe-on-new-data) | -100.0% / -100.0% | no trades | -87.9% / -85.0% | -40.8% / -67.2% | -17.2% / -6.5% | -45.2% / +13.2% | -14.6% / -4.0% |
| [GVLiveV2 Polymarket Pre-Candle](GVLiveV2_by_timeframe/README.md#inverted-direction-update-1-results-by-timeframe-on-new-data) | -23.2% / -23.6% | -22.0% / -20.9% | -9.5% / -9.9% | -6.6% / +1.3% | -5.1% / -5.9% | +0.79% / -12.5% | +5.3% / -9.8% |
| [FlashGold Direction Strategy](FlashGold_Direction_Strategy_by_timeframe/README.md) | -100.0% / -100.0% | -100.0% / -100.0% | -99.8% / -99.4% | -96.3% / -92.1% | -60.0% / -59.7% | -50.6% / -24.5% | -28.3% / -2.7% |
| [AMVI Full MTF](AMVI_by_timeframe/README.md#results-by-timeframe-on-new-data-normal-vs-inverted) | -0.69% / -0.44% | -0.35% / -0.50% | -0.21% / -0.30% | -0.35% / -0.35% | -0.47% / -0.52% | -0.04% / -0.43% | -0.03% / -0.44% |
| [FlashGold v5 (BTCUSD)](FlashGold_v5_by_timeframe/README.md) | -24.3R / -17.9R | -22.0R / -7.6R | -14.9R / -2.7R | +1.3R / -10.3R | no trades | -1.1R / +0.1R | +1.7R / -3.7R |
| [Triple RSI Pullback](TripleRSI_Pullback_by_timeframe/README.md#normal-vs-inverted-at-the-defaults) | -27.7% / -35.4% | -2.1% / -3.0% | -0.25% / -3.3% | -0.87% / -2.4% | -2.0% / +0.30% | -1.7% / +0.47% | -0.95% / +0.04% |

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
| 1m | 10,795 / 10,795 | -22.1% / -21.7% | -11.4% / -12.0% | -12.1% / -10.9% | 0.46 / 0.47 | 31% / 31% | 22.1% / 21.8% | +0.41% / +0.92% |
| 5m | 4,268 / 4,268 | -9.2% / -9.4% | -5.3% / -4.1% | -4.0% / -5.6% | 0.63 / 0.63 | 44% / 40% | 9.4% / 9.5% | +1.0% / +0.64% |
| 15m | 2,213 / 2,213 | -4.4% / -7.6% | -3.2% / -1.2% | -4.2% / -3.6% | 0.75 / 0.62 | 57% / 49% | 5.0% / 7.7% | +2.4% / -1.8% |
| 30m | 1,312 / 1,312 | -2.9% / -4.7% | -2.8% / -0.15% | -1.3% / -3.4% | 0.78 / 0.68 | 66% / 57% | 3.7% / 4.8% | +1.7% / -0.27% |
| 1h | 811 / 811 | -5.5% / -2.5% | -3.5% / -2.1% | -0.01% / -2.5% | 0.58 / 0.76 | 71% / 68% | 6.3% / 2.9% | -1.5% / +1.8% |
| 2h | 398 / 398 | -0.29% / -1.5% | +0.23% / -0.52% | -0.54% / -0.92% | 0.94 / 0.75 | 81% / 76% | 1.5% / 1.9% | +2.5% / +1.6% |
| 4h | 247 / 247 | -1.1% / -0.49% | -0.68% / -0.38% | -0.13% / -0.36% | 0.73 / 0.85 | 81% / 79% | 1.6% / 0.9% | +1.6% / +1.9% |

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
| 1m | 10,795 / 10,795 | -3.1% / -2.9% | -1.5% / -1.6% | -1.5% / -1.4% | 0.22 / 0.24 | 27% / 27% | 3.1% / 2.9% | +0.11% / +0.38% |
| 5m | 4,268 / 4,268 | -1.2% / -1.1% | -0.65% / -0.58% | -0.46% / -0.60% | 0.52 / 0.58 | 54% / 54% | 1.2% / 1.1% | +0.18% / +0.34% |
| 15m | 2,213 / 2,213 | -0.67% / -0.77% | -0.37% / -0.30% | -0.34% / -0.43% | 0.68 / 0.66 | 70% / 65% | 0.7% / 0.8% | +0.13% / +0.06% |
| 30m | 1,312 / 1,312 | -0.35% / -0.45% | -0.35% / -0.00% | -0.11% / -0.34% | 0.80 / 0.76 | 73% / 67% | 0.5% / 0.5% | +0.13% / +0.06% |
| 1h | 811 / 811 | -0.25% / -0.29% | -0.18% / -0.07% | -0.08% / -0.21% | 0.83 / 0.81 | 73% / 67% | 0.4% / 0.3% | +0.10% / +0.13% |
| 2h | 398 / 398 | -0.01% / -0.28% | +0.06% / -0.07% | -0.14% / -0.13% | 0.99 / 0.74 | 76% / 69% | 0.2% / 0.3% | +0.20% / -0.07% |
| 4h | 247 / 247 | +0.07% / -0.36% | +0.04% / +0.03% | -0.13% / -0.24% | 1.09 / 0.64 | 74% / 62% | 0.2% / 0.4% | +0.22% / -0.23% |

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
| 1m | 2,164 / 2,164 | -0.79% / -0.22% | -0.36% / -0.42% | -0.12% / -0.10% | 0.58 / 0.85 | 29% / 50% | 0.8% / 0.2% | -2.0% / -1.4% |
| 5m | 606 / 604 | -0.07% / -0.22% | -0.02% / -0.05% | -0.11% / -0.11% | 0.92 / 0.75 | 38% / 51% | 0.1% / 0.3% | -0.41% / -0.56% |
| 15m | 229 / 223 | -0.17% / +0.05% | -0.13% / -0.05% | +0.06% / -0.01% | 0.74 / 1.11 | 39% / 57% | 0.2% / 0.1% | -0.30% / -0.07% |
| 30m | 138 / 137 | -0.08% / +0.01% | +0.00% / -0.09% | +0.01% / +0.00% | 0.82 / 1.02 | 39% / 58% | 0.1% / 0.1% | -0.16% / -0.07% |
| 1h | 40 / 39 | -0.08% / -0.04% | -0.03% / -0.05% | +0.00% / -0.05% | 0.63 / 0.79 | 35% / 49% | 0.1% / 0.1% | -0.10% / -0.06% |
| 2h | 17 / 17 | -0.03% / +0.04% | +0.01% / -0.04% | +0.01% / +0.03% | 0.74 / 1.37 | 47% / 53% | 0.1% / 0.1% | -0.03% / +0.03% |
| 4h | 2 / 2 | -0.04% / -0.04% | -0.04% / +0.00% | -0.04% / +0.00% | 0.00 / 0.00 | 0% / 0% | 0.0% / 0.1% | -0.04% / -0.04% |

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
| 1m | 7,237 / 7,237 | -58.8% / -55.7% | -36.1% / -35.5% | -34.4% / -32.5% | 0.21 / 0.22 | 20% / 23% | 58.8% / 55.7% | -3.6% / +3.6% |
| 5m | 1,731 / 1,731 | -20.4% / -16.4% | -8.9% / -12.6% | -10.7% / -6.4% | 0.44 / 0.50 | 33% / 37% | 20.5% / 16.6% | -2.4% / +2.4% |
| 15m | 646 / 646 | -9.4% / -5.2% | -4.3% / -5.3% | -3.4% / -1.8% | 0.60 / 0.75 | 39% / 45% | 9.5% / 6.0% | -2.2% / +2.3% |
| 30m | 357 / 357 | -3.5% / -4.7% | -0.78% / -2.7% | -3.9% / -0.86% | 0.79 / 0.73 | 47% / 42% | 4.1% / 5.5% | +0.65% / -0.59% |
| 1h | 165 / 165 | -1.3% / -2.6% | -0.69% / -0.58% | -1.5% / -1.1% | 0.87 / 0.76 | 45% / 48% | 2.6% / 3.5% | +0.67% / -0.65% |
| 2h | 74 / 74 | -2.9% / +1.2% | -0.08% / -2.9% | -1.0% / +2.2% | 0.63 / 1.21 | 43% / 54% | 3.7% / 1.2% | -2.1% / +2.1% |
| 4h | 38 / 38 | -0.48% / -1.1% | +0.23% / -0.71% | -0.57% / -0.51% | 0.92 / 0.83 | 53% / 45% | 3.4% / 2.4% | -0.04% / -0.63% |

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
| 1m | 1,299 / 1,347 | -100.0% / -100.0% | -100.0% / +0.00% | -100.0% / +0.00% | 0.40 / 0.44 | 20% / 19% | 100.0% / 100.0% | -100.0% / -100.0% |
| 5m | 0 / 0 | no trades | | | | | | |
| 15m | 1,013 / 987 | -87.9% / -85.0% | -73.7% / -54.0% | -69.8% / -50.5% | 0.70 / 0.75 | 25% / 25% | 91.2% / 86.9% | -100.0% / -100.0% |
| 30m | 633 / 551 | -40.8% / -67.2% | -26.6% / -19.3% | -49.2% / -35.5% | 0.89 / 0.75 | 24% / 17% | 56.1% / 70.2% | -99.5% / -99.3% |
| 1h | 416 / 317 | -17.2% / -6.5% | -22.7% / +7.1% | +15.0% / -18.7% | 0.93 / 0.97 | 25% / 21% | 40.4% / 31.8% | -84.5% / -77.5% |
| 2h | 235 / 191 | -45.2% / +13.2% | -35.9% / -14.5% | +44.1% / -21.5% | 0.63 / 1.07 | 20% / 21% | 50.6% / 29.6% | -74.7% / -39.5% |
| 4h | 125 / 99 | -14.6% / -4.0% | -20.8% / +7.8% | +9.0% / -11.9% | 0.80 / 0.95 | 25% / 19% | 27.9% / 17.4% | -34.9% / -17.6% |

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
| 1m | 1,649 / 1,642 | -23.2% / -23.6% | -11.1% / -13.6% | -11.8% / -13.3% | 0.32 / 0.31 | 18% / 18% | 23.4% / 23.8% | +1.6% / +1.0% |
| 5m | 1,482 / 1,471 | -22.0% / -20.9% | -10.8% / -12.6% | -9.1% / -13.0% | 0.59 / 0.61 | 17% / 17% | 22.1% / 21.2% | +0.25% / +0.71% |
| 15m | 993 / 1,000 | -9.5% / -9.9% | -6.1% / -3.6% | -7.9% / -2.1% | 0.85 / 0.85 | 19% / 18% | 10.3% / 17.2% | +4.4% / +5.2% |
| 30m | 603 / 584 | -6.6% / +1.3% | -2.8% / -3.9% | -1.9% / +3.2% | 0.88 / 1.02 | 18% / 20% | 8.2% / 5.9% | +2.5% / +10.0% |
| 1h | 329 / 325 | -5.1% / -5.9% | -0.68% / -4.4% | -0.18% / -5.7% | 0.87 / 0.86 | 16% / 17% | 6.9% / 9.6% | -0.06% / -1.1% |
| 2h | 193 / 188 | +0.79% / -12.5% | +8.1% / -6.7% | -7.7% / -5.1% | 1.03 / 0.63 | 19% / 13% | 7.9% / 13.1% | +3.7% / -9.6% |
| 4h | 84 / 88 | +5.3% / -9.8% | +8.2% / -2.7% | -5.9% / -4.1% | 1.29 / 0.56 | 23% / 11% | 4.8% / 10.7% | +6.5% / -8.4% |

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
| 1m | 2,586 / 2,776 | -100.0% / -100.0% | -100.0% / -17.4% | -100.0% / -17.0% | 0.31 / 0.16 | 19% / 20% | 100.0% / 100.0% | -82.0% / +148.6% |
| 5m | 4,650 / 5,442 | -100.0% / -100.0% | -100.0% / -96.5% | -99.9% / -98.8% | 0.51 / 0.35 | 20% / 38% | 100.0% / 100.0% | -73.6% / +108.2% |
| 15m | 4,257 / 4,257 | -99.8% / -99.4% | -96.0% / -95.2% | -91.6% / -92.3% | 0.60 / 0.53 | 22% / 47% | 99.8% / 99.4% | -47.0% / +55.8% |
| 30m | 2,995 / 2,995 | -96.3% / -92.1% | -86.0% / -73.7% | -72.4% / -71.5% | 0.61 / 0.60 | 24% / 50% | 96.4% / 92.4% | -46.4% / +15.4% |
| 1h | 1,473 / 1,473 | -60.0% / -59.7% | -44.8% / -27.6% | -37.0% / -36.1% | 0.76 / 0.73 | 29% / 47% | 62.3% / 60.2% | +2.0% / +2.8% |
| 2h | 1,041 / 1,041 | -50.6% / -24.5% | -30.6% / -28.8% | -14.1% / -12.2% | 0.73 / 0.88 | 36% / 45% | 51.8% / 25.2% | -19.6% / +20.3% |
| 4h | 703 / 703 | -28.3% / -2.7% | -21.4% / -8.9% | +8.7% / -10.5% | 0.77 / 0.98 | 43% / 45% | 29.5% / 14.6% | -10.4% / +22.1% |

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
| 1m | 323 / 327 | -0.69% / -0.44% | -0.19% / -0.50% | -0.32% / -0.12% | 0.69 / 0.79 | 33% / 37% | 0.9% / 0.4% | -2.5% / -2.3% |
| 5m | 265 / 266 | -0.35% / -0.50% | -0.04% / -0.32% | -0.42% / -0.08% | 0.88 / 0.83 | 37% / 37% | 0.5% / 0.7% | -1.9% / -2.0% |
| 15m | 214 / 216 | -0.21% / -0.30% | -0.14% / -0.07% | -0.43% / +0.13% | 0.92 / 0.89 | 41% / 39% | 0.6% / 0.8% | -1.4% / -1.5% |
| 30m | 127 / 128 | -0.35% / -0.35% | -0.28% / -0.07% | -0.01% / -0.34% | 0.82 / 0.82 | 43% / 38% | 0.8% / 0.5% | -1.1% / -1.2% |
| 1h | 91 / 90 | -0.47% / -0.52% | -0.04% / -0.43% | -0.27% / -0.25% | 0.72 / 0.69 | 38% / 37% | 0.9% / 0.7% | -0.99% / -1.0% |
| 2h | 61 / 61 | -0.04% / -0.43% | -0.07% / +0.03% | -0.08% / -0.36% | 0.97 / 0.69 | 41% / 43% | 0.6% / 0.5% | -0.39% / -0.79% |
| 4h | 49 / 51 | -0.03% / -0.44% | -0.00% / -0.03% | -0.32% / -0.12% | 0.98 / 0.67 | 43% / 45% | 0.5% / 0.6% | -0.31% / -0.74% |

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
| 1m | 2,109 / 2,109 | -24.3R / -17.9R | -15.0R / -9.3R | -6.5R / -11.4R | 0.77 / 0.82 | 39% / 56% | -46.2R / -32.8R |
| 5m | 1,479 / 1,479 | -22.0R / -7.6R | -14.3R / -7.8R | -0.9R / -6.7R | 0.75 / 0.90 | 41% / 53% | -37.4R / -18.0R |
| 15m | 883 / 883 | -14.9R / -2.7R | -10.2R / -4.7R | +1.3R / -4.0R | 0.77 / 0.95 | 39% / 54% | -24.1R / -9.0R |
| 30m | 475 / 480 | +1.3R / -10.3R | +2.0R / -0.8R | -6.4R / -3.9R | 1.03 / 0.79 | 43% / 52% | -3.7R / -13.7R |
| 1h | 0 / 0 | no trades | | | | | |
| 2h | 63 / 65 | -1.1R / +0.1R | -1.0R / -0.0R | +2.0R / -1.9R | 0.94 / 1.00 | 43% / 57% | -1.7R / -0.4R |
| 4h | 28 / 37 | +1.7R / -3.7R | +1.7R / -0.1R | -2.2R / -1.5R | 1.19 / 0.76 | 46% / 54% | +1.4R / -4.0R |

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
| 1m | 1,751 / 1,751 | -27.7% / -35.4% | -15.6% / -14.4% | -20.8% / -18.5% | 0.18 / 0.22 | 24% / 14% | 27.8% / 35.6% | -23.5% / -31.9% |
| 5m | 117 / 117 | -2.1% / -3.0% | -0.95% / -1.1% | -2.0% / -1.0% | 0.46 / 0.44 | 48% / 20% | 2.3% / 3.3% | -1.7% / -2.6% |
| 15m | 81 / 81 | -0.25% / -3.3% | -1.1% / +0.80% | -0.53% / -2.7% | 0.93 / 0.47 | 68% / 21% | 1.8% / 4.2% | -0.00% / -3.0% |
| 30m | 74 / 74 | -0.87% / -2.4% | -0.83% / -0.04% | -0.86% / -1.5% | 0.86 / 0.69 | 64% / 31% | 2.5% / 4.1% | -0.64% / -2.1% |
| 1h | 43 / 43 | -2.0% / +0.30% | +0.75% / -2.8% | -1.9% / +2.3% | 0.69 / 1.05 | 56% / 37% | 4.3% / 3.4% | -1.9% / +0.44% |
| 2h | 28 / 28 | -1.7% / +0.47% | +0.34% / -2.0% | -1.1% / +1.6% | 0.72 / 1.09 | 61% / 39% | 3.5% / 4.5% | -1.6% / +0.56% |
| 4h | 18 / 18 | -0.95% / +0.04% | -0.74% / -0.21% | -0.00% / +0.04% | 0.77 / 1.01 | 67% / 33% | 3.0% / 3.4% | -0.89% / +0.10% |

