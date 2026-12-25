# All-inputs search on gold, BTC, ETH and SOL

Result: nothing here is ready to trade. On crypto, the best past settings mostly lost money in 2026.
Gold did better, mostly because its trading cost was set five times lower. HRD-X scored best on spot gold,
but its profit came from short trades while gold fell, and it could be luck.

Every literal input combination would be billions of runs. This is the repo's own settings grid for each strategy:
7,413,984 backtests over 10 strategies, 4 markets and 7 charts (1m, 5m, 15m, 30m, 1h, 2h, 4h).
Settings were chosen on 2024 and 2025 only: the winner has the best weaker year, with 30+ trades in each.
In 81 of 638 groups no setting made money in both halves, so the winner there is only the least bad one.
Each winner was then run once on January to November 2026, beside up to 30 random settings that also had 30+ trades in each half.
Gold winners were also run on spot gold for March to November 2026.

## 2026 results

| Market | Winners that made money | Random settings that did | Typical winner profit factor |
|---|---|---|---|
| BTC | 55 of 161 (34%) | 16% | 0.89 |
| ETH | 55 of 159 (35%) | 20% | 0.89 |
| SOL | 53 of 159 (33%) | 20% | 0.88 |
| Gold token (PAXG) | 94 of 159 (59%) | 38% | 1.10 |
| Spot gold (Mar-Nov 2026) | 83 of 133 (62%) | 36% | 1.07 |

Profit factor is money won divided by money lost: under 1 loses. 0.05% fee per side on crypto, 0.01% on gold.

- **Part of the gain over random is just trading less.** Against random settings with a similar number of trades, the
  crypto gap is about 35% to 25%, and the gold gap about 57% to 46% (token) and 63% to 42% (spot).
- **Cost explains most of the gold gap.** With crypto's 0.05% fee, 40% of gold token winners made money, not 59%, and
  random gold settings did no better than random crypto ones (15%).
- **Gold rose 114% in 2024-25, and spot gold fell 33% from March to November 2026.** Token and spot gold are the same price, so they are one test, not two.
- **1m charts failed:** 1 of 40 winners made money in 2026.
- **Winning on all four markets:** 8 of 157 strategy, chart and switch combinations. About 4 to 6 would by luck if the markets were
  unrelated. They are not, so 8 is not strong evidence.

## By strategy, chart and switch

Winners that made money in 2026, with the random-settings share in brackets. 1m charts left out.

| Strategy | Crypto | Gold token | Spot gold |
|---|---|---|---|
| AMVI 2.0 | 20 of 48 (26%) | 10 of 16 (44%) | - |
| Apex | 10 of 34 (29%) | 5 of 12 (45%) | 6 of 12 (44%) |
| Danny Phantom | 18 of 48 (22%) | 9 of 16 (41%) | 7 of 16 (39%) |
| FlashGold Direction | 21 of 48 (9%) | 13 of 16 (24%) | 12 of 16 (26%) |
| FlashGold V5 | 16 of 48 (15%) | 9 of 16 (41%) | 11 of 16 (34%) |
| GVL Smart FVG | 15 of 48 (14%) | 9 of 16 (37%) | 9 of 16 (39%) |
| HRD-X | 11 of 42 (22%) | 10 of 14 (38%) | 13 of 14 (40%) |
| Triple RSI | 8 of 37 (18%) | 6 of 11 (38%) | 4 of 11 (30%) |
| XPW trailing | 25 of 48 (23%) | 8 of 16 (46%) | 12 of 16 (39%) |
| XPW v2.8 | 18 of 48 (24%) | 15 of 16 (47%) | 9 of 16 (33%) |

| Chart (minutes) | Crypto | Gold token | Spot gold |
|---|---|---|---|
| 5 | 5 of 30 (3%) | 7 of 10 (6%) | 5 of 9 (9%) |
| 15 | 27 of 90 (11%) | 13 of 30 (29%) | 15 of 27 (24%) |
| 30 | 28 of 90 (14%) | 21 of 30 (38%) | 11 of 27 (34%) |
| 60 | 34 of 88 (21%) | 20 of 28 (41%) | 17 of 25 (38%) |
| 120 | 34 of 81 (29%) | 19 of 27 (53%) | 21 of 24 (46%) |
| 240 | 34 of 70 (34%) | 14 of 24 (55%) | 14 of 21 (51%) |

| Fresh-break switch | Crypto | Gold token | Spot gold |
|---|---|---|---|
| off | 55 of 178 (16%) | 39 of 60 (36%) | 30 of 54 (31%) |
| trade against fresh breaks | 61 of 134 (24%) | 26 of 44 (43%) | 30 of 39 (41%) |
| trade with fresh breaks | 46 of 137 (22%) | 29 of 45 (42%) | 23 of 40 (37%) |

## HRD-X on spot gold

13 of 14 winners made money on spot gold, and 10 of 14 on the gold token. Reasons not to trust it yet:

- **Taken together, all of the profit came from shorts while gold fell 33%.** Profit factor was 0.95 for long trades and 1.64 for shorts.
- **A few trades made it.** Without each setting's 3 best trades, 4 of 14 still made money. Three weeks made almost 90% of the combined profit.
- **It was picked after the fact.** Against the same signals at shifted times, a score of 13 of 14 has about a 2% chance, or about 14% after
  allowing for choosing the best of 9 strategies. The 14 winners overlap and are worth about 4 separate results.
- **Other periods were mixed:** 8 of 14 made money on the gold token in March to December 2023 (thin data), 10 of 14 on spot gold in February 2026,
  and 4 of 14 on 1 to 20 December 2026.
- **Higher cost hurts:** 11 of 14 made money at 0.02% per side and 10 of 14 at 0.03%.

The 2h and 4h charts with the switch off held up best to higher cost and to losing their best trades. That was also noticed after the fact.

| Chart | Switch | Trades | Result % | From longs % | From shorts % | Without 3 best trades % |
|---|---|---|---|---|---|---|
| 5m | off | 341 | 1.4 | -2.1 | 3.5 | -0.9 |
| 15m | off | 64 | 9.1 | 1.8 | 7.3 | -2.4 |
| 15m | with fresh breaks | 73 | 2.5 | -5.5 | 8.0 | -7.9 |
| 15m | against fresh breaks | 59 | 3.4 | -3.6 | 6.9 | -3.4 |
| 30m | off | 47 | -1.2 | -8.0 | 6.8 | -11.0 |
| 30m | with fresh breaks | 46 | 14.8 | 2.7 | 12.1 | 1.6 |
| 30m | against fresh breaks | 70 | 5.5 | 0.2 | 5.3 | -4.1 |
| 60m | off | 96 | 1.9 | -1.6 | 3.5 | -0.8 |
| 60m | with fresh breaks | 84 | 5.0 | 2.8 | 2.2 | -0.5 |
| 60m | against fresh breaks | 50 | 4.4 | -2.8 | 7.2 | -0.9 |
| 120m | off | 40 | 22.6 | 5.7 | 16.9 | 8.5 |
| 120m | with fresh breaks | 23 | 11.8 | -0.8 | 12.6 | 1.9 |
| 120m | against fresh breaks | 27 | 5.7 | 2.6 | 3.1 | -4.6 |
| 240m | off | 37 | 16.6 | 0.1 | 16.5 | 4.3 |

The 5m winner had already lost money in one half of 2024-25.

## Limits

- Python copies of the strategies, not TradingView. XPW v2.4 is not included (no Python copy).
- Fresh-break settings are a sample of each grid: about 25%, 33% for FlashGold V5 and XPW v2.8, and all of Apex. With the switch on,
  FlashGold Direction winners come only from settings with reverse on. 1m charts are a 5% to 33% sample (all of Apex), chosen on
  July to December 2025 only, with the switch off.
- 5m charts were run with the switch off only.
- No funding cost on crypto and no overnight cost on spot gold.
- Gold token costs assume 0.01% per side in 2026 (0.03% in 2024-25), about a tight spot-gold spread. The token itself usually costs more to trade.
- AMVI was not run on spot gold: that price file starts too late for it.
- XPW had no monthly trend on the gold token and SOL in 2024-25. On spot gold it had no monthly data, and weekly signals only from
  August 2026, so its spot gold results are not quite the strategy that was chosen.
- XPW trailing 2h and 4h with the switch off are the same trades on the token, SOL and spot gold.
- On 15m and higher charts, most strategies were chosen with 5-minute steps inside each candle and tested on 2026 with 1-minute steps.
- Do not compare result % between strategies: they size trades differently. FlashGold V5 results are in R, and its winners are counted by
  total R. Its profit factor and drawdown are in money at a fixed size, so they can disagree, and its drawdown % is not usable.

## The CSV

`winners_2026.csv` lists every winner with its settings. `half1` and `half2` are 2024 and 2025 (July to September and
October to December 2025 on 1m charts). The 2026 halves split in mid-June, or mid-July on spot gold; they are measured separately and do not
add up to the total. `settings_tested` leaves out rows that were not allowed to win. `code/` holds the scripts
(`fee_test.py` does not change the fee for Apex and XPW trailing, which have it fixed inside their own files; those two were rerun with it changed); they need the raw price files, which are not in this repo.
