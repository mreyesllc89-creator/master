# Which time frame? The same settings on all 19, gold and Bitcoin (26 December 2026)

The question: what are the ten best time frames for each market? The same 1,600 random settings of the Loma EA were run on every time frame from M1 to D1, in a Python backtest. **This ranks time frames, not presets: no preset comes out
of it. Nothing here has run in MetaTrader.**

**Answer: H2, H3 and H4 did best on both markets.** They are in the first four places of both lists, too close to separate. Gold: H4, H2, H3, H1, M30, M20, M15, M12, M10, M6. Bitcoin: H6, H3, H4, H2, H1, M30, M12, M20, M15, M10. Before
2026 the ranked ones from H1 up made money. Everything faster lost, except Bitcoin M30, which about broke even (1.03).

![The ten best time frames for gold and Bitcoin](../results/charts/ranking.png)

## Rule

Rank by what all settings together won per 1.00 lost (PF), after costs, on the trades opened before 2026. A time frame on which the average setting trades fewer than 6 times a year (the minimum of `WIDE.md`) is not ranked: H6, H8, H12
and D1 on gold, H8, H12 and D1 on Bitcoin. 2026 stands next to it and does not change the order.

- **Settings:** the 1,600 the ten presets were picked from (`BEST10.md`), four draws of 400. Stop buffer and smallest stop are multiples of the usual bar of each time frame, so the same setting has a wider stop on a slower chart.
- **Exit:** that of the ten. No target; from a profit of 1R (R = the amount risked) the stop follows 1R behind the best price. Unlike in the presets, no stop is too wide.
- **Trend filter:** off, a higher time frame or one above it, as in the earlier tests; the time frames that were new here take the steps of their neighbours (`charts.py`, `W.HTF`).
- **Prices and costs:** one-minute prices, gold from March 2006 to 11 December 2026, Bitcoin from August 2017 to 16 December 2026, weekends included. Gold costs 3 hundredths of a percent a trade and 6% a year overnight, Bitcoin 2.86
  hundredths and 20%. Slippage is left out.

The rule was written into `charts.py` before any result was seen (the minimum of 6 trades while the first run was going), but not committed before it. That run took 400 settings. Third and fourth place on Bitcoin hung on the draw, so
the ranking now takes all 1,600. The order describes the years before 2026; it is not a test on unseen prices.

## Result

PF of all 1,600 settings together, after costs. In brackets: the range that holds 9 of 10 draws when the calendar quarters are drawn again. Halves: gold 2006 to 2015 and 2016 to 2025, Bitcoin 2017 to 2021 and 2022 to 2025.

| Place | Gold | Before 2026 | In 2026 | Trades a year | Halves | Bitcoin | Before 2026 | In 2026 | Trades a year | Halves |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | H4 | 1.31 (1.10 to 1.55) | 2.23 | 6.3 | 1.30, 1.31 | H6 | 1.31 (0.99 to 1.75) | 1.07 | 6.5 | 1.71, 1.07 |
| 2 | H2 | 1.27 (1.10 to 1.47) | 1.45 | 14 | 1.36, 1.20 | H3 | 1.25 (0.99 to 1.56) | 1.43 | 13 | 1.59, 0.99 |
| 3 | H3 | 1.26 (1.07 to 1.47) | 2.22 | 9.1 | 1.35, 1.18 | H4 | 1.19 (0.89 to 1.58) | 1.32 | 9.4 | 1.53, 0.96 |
| 4 | H1 | 1.10 (0.99 to 1.21) | 0.96 | 28 | 1.16, 1.03 | H2 | 1.19 (1.01 to 1.40) | 1.28 | 20 | 1.31, 1.07 |
| 5 | M30 | 0.95 (0.88 to 1.03) | 0.98 | 56 | 0.99, 0.91 | H1 | 1.09 (0.97 to 1.22) | 1.25 | 43 | 1.27, 0.91 |
| 6 | M20 | 0.91 (0.86 to 0.97) | 0.97 | 85 | 0.94, 0.88 | M30 | 1.03 (0.96 to 1.11) | 0.92 | 84 | 1.08, 0.99 |
| 7 | M15 | 0.88 (0.83 to 0.93) | 0.98 | 112 | 0.93, 0.83 | M12 | 0.96 (0.91 to 1.03) | 1.29 | 228 | 1.01, 0.92 |
| 8 | M12 | 0.84 (0.79 to 0.88) | 1.03 | 149 | 0.87, 0.80 | M20 | 0.96 (0.90 to 1.04) | 1.01 | 124 | 0.98, 0.94 |
| 9 | M10 | 0.82 (0.78 to 0.86) | 1.00 | 173 | 0.85, 0.78 | M15 | 0.96 (0.90 to 1.03) | 1.12 | 167 | 1.00, 0.91 |
| 10 | M6 | 0.77 (0.74 to 0.80) | 1.01 | 266 | 0.78, 0.76 | M10 | 0.94 (0.88 to 0.99) | 1.31 | 268 | 0.97, 0.90 |

`../results/charts/ranking.csv` has all 19 time frames, `charts.txt` the same as text.

- **The first places are too close to separate.** On gold H4, H2 and H3, on Bitcoin H6, H3, H4 and H2 lie within each other's ranges.
- **The two first places are the shakiest.** Gold H4 and Bitcoin H6 only just reach the 6 trades a year. With a minimum of 7 the lists would start H2, H3, H1 and H3, H4, H2. On gold H12, D1 and H8 had higher figures (1.75, 1.53, 1.37),
  but on only one to three trades a year. On Bitcoin H12 lost (0.87).
- **H2 was the steadiest of the ranked ones.** Measured against the ups and downs of its months its gain was the largest on both markets, before H3 (yearly ratio 0.62 and 0.51 on gold, 0.61 and 0.57 on Bitcoin). It is also the only one
  ranked on both markets that stayed above 1.00 on both in each half of the history and in 2026.
- **By total gain H2 and H1 lead,** because they trade more often. For one setting and year: gold H2 1.8R, H1 1.4R, H3 1.1R, H4 0.9R; Bitcoin H1 1.9R, H2 1.8R, H3 1.6R, H6 and H4 0.9R.
- **2026 is little evidence on the slow ones.** The ranked ones from H2 up made 6 to 19 trades per setting. Without the trades opened on 19 January gold H2 falls from 1.43 to 0.97 and H3 from 2.25 to 1.71 (400 settings, `sides.txt`).
- **Bitcoin was much better before 2022.** From 2022 to 2025 only H2 and H6 stayed above 1.00 (1.07 each). That slow beats fast is clear on gold in both halves, on Bitcoin only from the years before 2022.
- **On the fast ones costs decide.** Without costs every time frame from M1 to M30 would have come out at 1.04 to 1.15 (gold M1 and M3 of 2026 only at about 1.00 on real ticks, see the second program below).
- **Most of the profit came from buys.** On gold H2 buys won 1.47 per 1.00 lost and sells 1.06, on Bitcoin H2 1.49 and 0.92, and both prices rose over these years. In 2026 Bitcoin's profit on H2 to H6 came from sells.

## Does the order depend on the choices made here?

The checks below take the first 400 settings (`sides.txt`, `others.txt`), except the first two.

- **Other settings:** in all four draws gold starts H4, H2, H3, H1 and Bitcoin H6, H3. Third on Bitcoin is H4 in three draws and H2 in one.
- **The settings' own targets and trailing stops** (targets of 1R to 3R or the previous hump): lower figures. Gold H3 and H4 1.15, H2 1.13. On Bitcoin another order: H1 1.04, H2 1.01, H6 1.00, H3 0.99, M30 0.97, H4 0.95.
- **No weekend prices:** Bitcoin then starts H3 1.28, H4 1.19, H1 1.14, H2 1.13. H6 falls to 1.08 on 4.4 trades a year and would not be ranked. Whether the user's broker quotes BTCUSD on Saturday and Sunday is not known here.
- **Stop and target limits the EA can hold** (those of `WIDE.md`): gold does not change. Bitcoin H6 falls to 5.9 trades a year, just under the minimum, and the list starts H2 1.29, H3 1.24, H4 1.18, H1 1.14.
- **The strictest reading of a minute** (once the best price of a minute has moved the stop, the worst price of the same minute may hit it): the same order from H1 up, with gold H2 and H3 level at 1.25. From M10 to M30 the figures are
  0.04 to 0.08 lower, Bitcoin M30 0.95.
- **Gold at VT Markets' cost** (0.75 USD an ounce): H4 1.27, H3 1.23, H2 1.21, H1 1.03, everything faster below 1.00. In 2026 alone M10 to M30 came out at 1.00 to 1.07.
- **Twelve other markets** (those of `WIDE.md`): no slower time frame beat H1 on average (H1 1.00, H6 0.99, H2 0.98, H3 and H4 0.96, M30 0.94). H2 was better than H1 on 5 of the 12, H3 on 4, H4 on 6.
- **A second program**, written from the EA's code for a check and not kept in the repository, gave the same ranking for the first 400 settings. On Bitcoin's one-second prices of 2025 and 2026 the PF moved by 0.01 at most. On gold's
  ticks of 2026 it was 0.01 to 0.02 lower on H1 to H6 and 0.03 to 0.06 lower on M15 to M30.

## What it is good for

It says where an average setting did well, not what a preset will do. The ten presets stay on H1: their stops and filters were chosen for that chart, and changing `TriggerTimeframe` alone gives an untested preset. The lead of H2 to H4
over H1 did not repeat on the twelve other markets. `WIDE.md` already looked for better picks from M30 to H6, found no better way to pick than that of the ten, and ended the search on these prices. A preset for H2, H3 or H4 would need
new days to prove itself. All settings share the same large moves, so 1,600 settings are far from 1,600 independent tests. 2026 has been looked at many times in this repository. Strategy Tester and demo account only.

## Commands

`charts.py test` (its H1 trades with the limits of the ten equal those stored by `best10.py`), `run 1` to `run 4`, `table`, `picture`, `sides`, `others`.
