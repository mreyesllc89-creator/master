# Ghostmaster simulations (27 December 2026)

Backtests of the Ghostmaster versions on past prices, with trading costs. They come from Python copies of the scripts, **not from TradingView**, and nothing here is live or paper trading.

## Result

- **308 strategy / market / chart setups** had at least 20 trades (323 were run). **79 made money after costs, 229 lost.**
- Median chance of a profitable year: **18%**.
- On the 248 setups that can be compared three ways, the median chance is **18% with Ghostmaster, 15% with the FlashGold filter, 6% with no filter**; 62, 52 and 36 of them made money.
- Much of the gain over no filter is from trading less, so paying less in costs. The average trade beat no filter in 137 of 248 setups and the FlashGold filter in 137 of 248, close to a coin flip.
- Luck test: 34 of 308 setups beat 95% of randomly time-shifted filters; about 15 would by chance alone. So there may be a small real effect, but no single setup is proven by it.

## The setups that held up best

Profitable in both halves and better than 95% of shifted filters. These were picked after looking at 308 results, so expect them to do worse from here.

| Setup | trades | net | 1st / 2nd half | worst drop | profitable-year chance | no filter | FlashGold filter | luck test |
|---|---|---|---|---|---|---|---|---|
| GVLiveV2, Spot gold, 240m | 27 | 38.3% | 17.8% / 20.6% | 2.9% | 100% | 92% | - | 0.010 |
| Danny Phantom, Spot gold, 60m | 34 | 15.5% | 10.6% / 4.8% | 4.1% | 99% | 30% | 10% | 0.005 |
| Danny Phantom, Spot gold, 5m | 217 | 6.8% | 5.3% / 1.4% | 3.5% | 96% | 0% | 9% | 0.005 |
| AMVI, Bitcoin, 240m | 139 | 59.2% | 27.3% / 31.9% | 13.1% | 90% | - | 36% | 0.015 |
| FlashGold v5, Gold token (PAXG), 120m | 175 | 51.8% | 13.2% / 38.7% | 12.4% | 86% | 34% | 76% | 0.045 |
| HRD Divergence, Bitcoin, 120m | 263 | 48.3% | 27.2% / 21.0% | 10.6% | 85% | 51% | 19% | 0.045 |
| AMVI, Ethereum, 60m | 284 | 48.2% | 20.5% / 27.7% | 28.9% | 78% | - | 3% | 0.015 |
| ApexForge, Ethereum, 30m | 108 | 50.3% | 12.8% / 37.5% | 23.9% | 76% | 49% | 78% | 0.015 |
| XPW v2.8, Solana, 120m | 721 | 106.1% | 78.0% / 28.0% | 62.1% | 70% | 24% | 42% | 0.050 |

The spot gold rows cover nine months only (2 March to 30 November 2026), and some have about 30 trades.

## The market files at their own market and chart

| File | trades | net | 1st / 2nd half | worst drop | profitable-year chance | no filter | FlashGold filter | luck test |
|---|---|---|---|---|---|---|---|---|
| AMVI_XAUUSD_15m | 150 | 27.4% | 12.8% / 14.5% | 11.8% | 96% | - | 100% | 0.169 |
| DannyPhantomFX_BTCUSD_15m | 2900 | -199.5% | -100.6% / -99.0% | 214.0% | 1% | 0% | 1% | 0.040 |
| DannyPhantomFX_BTCUSD_30m | 2246 | -200.8% | -102.4% / -98.3% | 225.0% | 1% | 0% | 1% | 0.567 |
| DannyPhantomFX_BTCUSD_60m | 1058 | -173.1% | -113.0% / -60.1% | 192.2% | 2% | 2% | 6% | 0.761 |
| DannyPhantomFX_BTCUSD_120m | 623 | -49.9% | -62.8% / 13.0% | 89.6% | 29% | 28% | 34% | 0.512 |
| DannyPhantomFX_BTCUSD_240m | 279 | 9.9% | 2.1% / 7.8% | 38.9% | 53% | 60% | 71% | 0.637 |
| DannyPhantomFX_XAUUSD_30m | 437 | 5.0% | 5.7% / -0.7% | 13.9% | 62% | 83% | 75% | 0.682 |
| DannyPhantomFX_XAUUSD_45m | 247 | 6.8% | -2.1% / 8.8% | 12.0% | 68% | 78% | 91% | 0.781 |
| GVLiveV2_BTCUSD_5m | 3007 | -193.4% | -80.3% / -113.1% | 224.6% | 3% | 0% | 0% | 0.199 |
| GVLiveV2_BTCUSD_30m | 1435 | -80.6% | -6.1% / -74.5% | 105.1% | 15% | 6% | 23% | 0.313 |
| GVLiveV2_BTCUSD_60m | 1491 | -199.4% | -119.4% / -80.0% | 202.8% | 0% | 0% | 1% | 0.766 |
| GVLiveV2_BTCUSD_120m | 426 | 11.4% | -8.6% / 20.0% | 29.0% | 55% | 56% | 61% | 0.607 |
| GVLiveV2_BTCUSD_240m | 477 | -38.4% | -23.0% / -15.4% | 56.8% | 25% | 14% | 45% | 0.338 |
| GVLiveV2_XAUUSD_30m | 236 | 10.7% | 8.7% / 2.0% | 20.5% | 74% | 79% | 85% | 0.443 |
| GVLiveV2_XAUUSD_60m | 148 | 14.4% | 3.1% / 11.3% | 11.1% | 88% | 92% | 23% | 0.408 |
| GVLiveV2_XAUUSD_120m | 67 | 7.7% | -2.3% / 10.0% | 11.5% | 75% | 32% | 25% | 0.323 |
| GVLiveV2_XAUUSD_240m | 97 | 9.7% | -5.1% / 14.8% | 8.9% | 81% | 6% | 1% | 0.353 |

The two risk-sized AMVI gold files share the entries and exits of `AMVI_XAUUSD_15m`; only the position size differs, so they were not run separately.

## By market, chart and strategy (setups with 20+ trades)

| Market | setups | made money | profitable-year chance | no filter | FlashGold filter |
|---|---|---|---|---|---|
| Bitcoin | 74 | 10 | 2% | 0% | 1% |
| Ethereum | 58 | 11 | 15% | 3% | 5% |
| Gold token (PAXG) | 65 | 17 | 15% | 1% | 3% |
| Solana | 51 | 10 | 19% | 25% | 20% |
| Spot gold | 60 | 31 | 52% | 33% | 42% |

| Chart | setups | made money | profitable-year chance | no filter | FlashGold filter |
|---|---|---|---|---|---|
| 5m | 52 | 3 | 0% | 0% | 0% |
| 15m | 53 | 10 | 5% | 0% | 2% |
| 30m | 55 | 11 | 11% | 4% | 7% |
| 45m | 1 | 1 | 68% | 78% | 91% |
| 60m | 52 | 8 | 20% | 10% | 19% |
| 120m | 50 | 26 | 51% | 30% | 32% |
| 240m | 45 | 20 | 46% | 27% | 30% |

| Strategy | setups | made money | profitable-year chance | no filter | FlashGold filter |
|---|---|---|---|---|---|
| AMVI | 25 | 12 | 43% | - | 20% |
| ApexForge | 21 | 9 | 38% | 30% | 45% |
| Danny Phantom | 30 | 9 | 24% | 4% | 9% |
| FlashGold Direction | 30 | 2 | 1% | - | 0% |
| FlashGold v5 | 18 | 8 | 42% | 5% | 15% |
| GVLiveV2 | 39 | 14 | 25% | 25% | 25% |
| HRD Divergence | 30 | 7 | 15% | 6% | 7% |
| Triple RSI | 25 | 5 | 24% | 28% | 40% |
| XPW v2.8 | 30 | 6 | 9% | 0% | 4% |
| XPW v2.4 | 30 | 2 | 7% | 1% | 6% |
| XPW v2.8 trailing TP | 30 | 5 | 2% | 0% | 3% |

Every setup is in [results.csv](results.csv).

## How it was done

- Main files at default settings on 5, 15, 30, 60, 120 and 240 minute charts; market files on their own chart. Filter in its automatic mode.
- Prices: Binance perpetual futures for Bitcoin, Ethereum and Solana (funding payments not included), Binance spot for PAXG, January 2024 to November 2026 (AMVI from July 2024); spot gold March to November 2026. Exits are followed minute by minute.
- Costs per side: 0.05% crypto; 0.01% spot gold; PAXG 0.03% until 2025 and 0.01% in 2026.
- "Net" adds up each trade's % result without compounding. XPW v2.8 can hold several trades at once, so its net is not an account return.
- Profitable-year chance: 10,000 made-up years, each 52 random weeks from that setup's own history.
- Luck test: the share of 200 random time shifts of the filter whose average trade was at least as good. Lower is better.

## Limits

- The filter's tuned settings were made for BITGET Bitcoin and VANTAGE gold. Those settings were used here on other price feeds. Other markets use its general settings. The dates the filter was tuned on are unknown and may overlap this test.
- Not run: AMVI's main file on spot gold (it needs more daily history than was available); 10 and 20 minute charts; Danny Phantom on Solana and FlashGold v5 on Ethereum and Solana (their fixed price distances do not suit those prices).
- XPW v2.4 was run through the v2.8 engine set to v2.4's rules, entering at the signal candle's close instead of the next open. XPW v2.4 and trailing TP use a $2 / $1 trail, which on Bitcoin is smaller than one-minute noise, so those results are rough.
- The setups overlap (same prices, shared entries), so they are not independent tests.

## Checks

- 87,255 entries (all spot gold setups except the 45m one, plus every other setup at 60m and above) were compared with a second, separately written filter: none was taken against it.
- Triple RSI was rebuilt from its rules on five setups: four matched trade for trade; the fifth had 179 against 181 trades, traced to rounding ties while the gold token traded in whole dollars.
- A separate review of the code found that some 5 to 30 minute test accounts ran out of money and stopped trading, which hid later losses. That was fixed and everything was rerun; the numbers above are from the rerun.

`code/` holds the scripts for reference. They need the price data and working copies of the replicas, which are not in the repository.
