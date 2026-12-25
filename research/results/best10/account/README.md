# The ten 1-hour presets on a $10,000 account: simulation and Monte Carlo

25 December 2026. Five Bitcoin and five gold presets of the Loma EA, all on one account, from 1 January to 16 December 2026. **This is a calculation on past prices, not a run in MetaTrader.** The ten were picked from the years before 2026. But 2026 is new only for that choice: the one-hour chart and the exit come from earlier tests that already included 2026.

## The result

| | 0.5% risk per trade (as in the preset files) | 1% risk per trade |
|---|---|---|
| $10,000 became | **$13,009** (+30.1%) | **$16,366** (+63.7%) |
| Biggest drop on the way | 13.2% (30 March to 21 May) | 25.3% (same dates) |
| Back at the old high on | 17 November | 19 November |
| Worst day | -2.4% | -4.8% |
| From Bitcoin | +$2,369 | +$5,234 |
| From gold | +$640 | +$1,132 |
| Trades | 247 | 247 |

![The account in 2026](account_2026.png)

## Read this before you trust it (figures at 0.5% risk)

- **Two months made all of it.** January and November made +$3,426, the other ten months together -$417. Started on 1 February, the same account makes +6.5%. January was mostly one move: five gold buys of 19 January made +$1,436. The other 95 gold trades of the year lost $797.
- **Check Bitcoin's spread on a Saturday in MT5.** The Bitcoin presets take no trade while the spread is above 30 USD, and weekend trades made all of Bitcoin's profit in 2026. With a wider weekend spread the account ends at $10,516 instead of $13,009, with no Bitcoin prices on weekends at $10,486. This looks like luck of 2026: from 2020 to 2025 Bitcoin's weekend trades lost money.
- **Most years were weaker.** Ten presets picked the same way before each year, mostly not the ones you have: 2020 +69%, 2021 -7%, 2022 +10%, 2023 +5%, 2024 +2%, 2025 +23% (2026 counted the same way: +35%). On one account from 2020 to 2025 the biggest drop was 28% (50% at 1% risk), from June 2021 to July 2022. It was back at the old high only in April 2024.
- **It is not a proven edge.** The next step is the Strategy Tester and a demo account, not real money.

## Monte Carlo: the same account with other luck

50,000 random years. Each starts with $10,000 and is put together from four-week pieces of the backtest, taken at random from the years in the first column. *Middle*: half of the years are higher, half are lower.

| Years like | Risk per trade | Middle result | 9 of 10 years end at | Losing years | Biggest drop, middle | Biggest drop, 1 year in 20 |
|---|---|---|---|---|---|---|
| 2026 | 0.5% | $12,877 | $9,509 to $18,624 | 9 of 100 | 12% | over 20% |
| 2026 | 1% | $16,067 | $8,728 to $33,351 | 11 of 100 | 23% | over 38% |
| 2020 to 2025 (ten picked the same way before each year) | 0.5% | $11,293 | $8,698 to $15,282 | 23 of 100 | 14% | over 24% |
| 2020 to 2025 (ten picked the same way before each year) | 1% | $12,370 | $7,311 to $22,617 | 26 of 100 | 27% | over 43% |
| 2021 to 2025 (the same without 2020) | 0.5% | $10,548 | $8,316 to $13,942 | 37 of 100 | 14% | over 24% |
| 2021 to 2025 (the same without 2020) | 1% | $10,772 | $6,634 to $18,874 | 41 of 100 | 28% | over 45% |

![The range of the account over the year](montecarlo_2026.png)

- **Ten trades decide the rows of 2026.** Without the five gold buys of 19 January and the five Bitcoin sells of 7 and 8 November, 34 instead of 9 of 100 years lose money (0.5% risk).
- **So look at the other rows first.** Even they are probably too kind: the way of picking was chosen by looking at these years, and 2020 alone made +69%.
- **Weekends:** without Bitcoin's weekend trades 39 instead of 9 of 100 years like 2026 lose money, but only 16 instead of 23 of 100 years like 2020 to 2025.
- **1% risk doubles the drops.**
- **What it cannot show:** it only shuffles what happened in the backtest. It cannot tell whether the profit itself was luck, and it knows no larger move, no other costs and no market that changes.

## Files

| File | What is in it |
|---|---|
| `results_simple.png` | the shortest version: profit or loss in 2026, in a normal and in a bad year |
| `results_chart.png` | the account, its months and the Monte Carlo in one picture |
| `account_2026.png`, `montecarlo_2026.png` | the two pictures above |
| `positions_0.5pct.csv`, `positions_1pct.csv` | every trade with its lots, one row each |
| `results.json` | all figures of the simulation: months, start dates, other deposits, weekends, earlier years |
| `montecarlo.json`, `montecarlo.csv` | all figures of the Monte Carlo. In the CSV the line that begins with 5 means: 5 of 100 years end below this amount, and 5 of 100 have a bigger drop than this one (only about half of them are the same years) |
| `account_best10.py`, `montecarlo_best10.py`, `results_chart.py` | the scripts. They run only inside the repository (`research/improve/`), with its other scripts and with price files that are not included |

Columns of the trade tables: preset, time of entry (broker server time, New York + 7 hours), buy or sell, lots, entry price, first stop, time of exit, exit price, result in R and in USD, both after all costs (1R = the amount risked), account just before the entry with open trades included.

The lists of expected trades in the presets' zip use another source of gold prices and ignore the EA's spread limit, so 9 of the 100 gold trades there are different ones.

## How it was calculated

- **Prices:** 2026: Bitcoin second by second (Binance), gold tick by tick (Dukascopy). 2020 to 2025, and the +35% for 2026: one-minute prices (Binance, OANDA). Open trades are valued every minute.
- **Costs:** 2026: Bitcoin 20 USD spread and no commission, gold 0.15 USD spread and 0.60 USD commission per ounce. 2020 to 2025: 0.0286% of the price per Bitcoin trade (20 USD at a price of 70,000) and 0.03% per gold trade. In all years overnight charges of 20% (Bitcoin) and 6% (gold) a year. Bitcoin's costs and the overnight charges are assumptions. Slippage is left out.
- **Lots:** as the EA sizes them, smallest lot 0.01, 1 Bitcoin and 1 ounce of gold per lot, leverage 1:100. Compare this with *Specification* in MT5.
- **More:** `research/improve/BEST10.md` in the repository, sections "On a $10,000 account" and "Monte Carlo".
