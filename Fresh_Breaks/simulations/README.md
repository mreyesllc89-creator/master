# Simulations: fresh breaks on and off

The wider search over input settings, with gold and all charts from 1m to 4h, is in [all_inputs](all_inputs/README.md).

Result: no strategy is ready to trade, with the switch on or off.

Python copies of the strategies, default settings, "With the break", BTC / ETH / SOL futures, 2024-01-01 to
2026-11-11, 0.05% fee per side, 5-minute prices inside each candle. No funding cost. Not TradingView.

1. **Monte Carlo.** 10,000 simulated years per setup, each made of 52 random weeks from that setup's own trades,
   every trade the size of the starting account, no compounding. Setups under 20 trades are skipped. No setup reached a 90% chance
   of a profitable year. Over 50%: 20 of 100 with the switch on, 13 of 114 with it off. Median chance:
   21% on, 16% off (it loses less mainly because it trades less).
2. **Random filter.** The switch against 4,000 random picks of the same number of trades. It beat 95% of them
   in 5 of 92 setups (about 5 expected by luck) and was worse than 95% of them in 9.
3. **Three coins.** The switch improved the average trade in 152 of 300 comparisons (includes inverted and option variants).
   Only ApexForge 30m and GVLiveV2 4h stayed above 50% on all three coins with it on. Pooled, their
   t-values are 1.1 and 0.7: not distinguishable from luck, and they are the best of 45 setups.

Left out: Danny Phantom on SOL and FlashGold v5 on ETH / SOL (their fixed price distances do not fit those prices),
XPW v2.4, the XPW trailing build, the per-timeframe presets, gold.

## Chance of a profitable year, switch off / on

| Strategy | Chart | BTC | ETH | SOL |
|---|---|---|---|---|
| AMVI | 15m | 1% / 15% | 12% / 35% | 8% / 16% |
| AMVI | 30m | 7% / 7% | 1% / 3% | 2% / 6% |
| AMVI | 60m | 32% / 44% | 4% / 18% | 44% / 24% |
| AMVI | 120m | 56% / 47% | 26% / 67% | 55% / 25% |
| AMVI | 240m | 37% / 61% | 24% / 79% | 6% / 15% |
| ApexForge | 15m | 49% / 55% | 43% / 49% | 76% / 81% |
| ApexForge | 30m | 59% / 63% | 77% / 80% | 45% / 51% |
| ApexForge | 60m | 24% / 22% | 26% / 26% | 46% / 45% |
| ApexForge | 120m | 9% / 11% | - / - | - / - |
| ApexForge | 240m | - / - | - / - | - / - |
| Danny Phantom | 15m | 0% / 1% | 1% / 19% | - / - |
| Danny Phantom | 30m | 2% / 15% | 9% / 29% | - / - |
| Danny Phantom | 60m | 6% / 11% | 18% / 22% | - / - |
| Danny Phantom | 120m | 53% / 14% | 34% / 37% | - / - |
| Danny Phantom | 240m | 20% / 25% | 17% / 60% | - / - |
| FlashGold Direction | 15m | 0% / 0% | 0% / 0% | 0% / 0% |
| FlashGold Direction | 30m | 0% / 0% | 0% / 0% | 0% / 0% |
| FlashGold Direction | 60m | 0% / 0% | 0% / 0% | 1% / 0% |
| FlashGold Direction | 120m | 0% / 0% | 0% / 3% | 2% / 6% |
| FlashGold Direction | 240m | 0% / 2% | 10% / 21% | 21% / 35% |
| FlashGold v5 | 15m | 0% / 0% | - / - | - / - |
| FlashGold v5 | 30m | 0% / 0% | - / - | - / - |
| FlashGold v5 | 120m | 0% / 0% | - / - | - / - |
| FlashGold v5 | 240m | 29% / 4% | - / - | - / - |
| GVLiveV2 | 15m | 1% / 2% | 1% / 0% | 3% / 5% |
| GVLiveV2 | 30m | 3% / 17% | 53% / 29% | 24% / 24% |
| GVLiveV2 | 60m | 12% / 21% | 7% / 12% | 39% / 59% |
| GVLiveV2 | 120m | 47% / 36% | 31% / 16% | 64% / 84% |
| GVLiveV2 | 240m | 49% / 51% | 49% / 57% | 48% / 62% |
| HRD | 15m | 0% / 6% | 1% / 21% | 1% / 18% |
| HRD | 30m | 0% / 1% | 0% / 4% | 7% / 1% |
| HRD | 60m | 24% / 36% | 35% / 37% | 18% / 49% |
| HRD | 120m | 20% / 20% | 48% / 36% | 13% / 24% |
| HRD | 240m | 19% / - | 44% / 53% | 33% / 48% |
| Triple RSI | 15m | 34% / - | 4% / - | 65% / 47% |
| Triple RSI | 30m | 15% / - | 1% / - | 38% / 77% |
| Triple RSI | 60m | 46% / - | 28% / - | 85% / - |
| Triple RSI | 120m | 77% / - | 31% / - | 40% / - |
| Triple RSI | 240m | 59% / - | 29% / - | 47% / - |
| XPW v2.8 | 15m | 0% / 2% | 0% / 1% | 0% / 0% |
| XPW v2.8 | 30m | 0% / 3% | 6% / 8% | 7% / 15% |
| XPW v2.8 | 60m | 2% / 13% | 14% / 35% | 34% / 32% |
| XPW v2.8 | 120m | 12% / 23% | 36% / 66% | 52% / 57% |
| XPW v2.8 | 240m | 13% / 33% | 40% / 60% | 29% / 61% |

All figures (median, 5% / 95% year, drawdowns): `monte_carlo.csv`.
