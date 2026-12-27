# The best 30: fifteen one-hour settings for Bitcoin and fifteen for gold (27 December 2026)

The list of `BEST10.md`, made longer. Places 1 to 5 of each market are the ten presets, unchanged. Places 6 to 15 are new. **Sections 1 to 3 were written and committed before the 2026 result of any single one of the twenty new settings was looked at**
(one joint figure was known, see the end of section 4). All thirty stay on the list, whatever 2026 shows.

R is the amount one trade risks. PF (profit factor) is money won per 1.00 lost; this repository asks for 1.3.

## 1. How they are picked

As in `BEST10.md`: 1,600 random one-hour settings per market, all with the same exit (once a trade is 1R ahead, the stop follows 1R behind). Only the years before 2026 count, and only settings with at least 20 trades a year (1,448 on
Bitcoin, 1,184 on gold). They are ranked by their own record and by the record of similar settings.

**One thing had to change.** For the first five, a setting that shares more than half of its trades with a better one is skipped, so that the five differ. If this goes on to place 15, the list runs out of good settings: it ends at place 899
of 1,448 on Bitcoin and 963 of 1,184 on gold, which is below the average setting. There are no thirty settings here that are both good and different. So from place 6 on the limit is three quarters of the trades. The twenty new ones then
come from the first 47 places on Bitcoin and the first 35 on gold.

Seven limits were tried on the years before 2026 (`../results/best30/limits.txt`): picked at the start of each year, looked at in that year. From 0.7 on they hardly differ (PF 1.04 to 1.10 on Bitcoin, 1.17 to 1.23 on gold). Three quarters is
not the best of them.

## 2. What to expect

Picked this way at the start of each year, and looked at in that year:

| Market | Years | Places | Trades | Average | PF | Years with a profit | Settings with a profit in their year |
|---|---|---|---|---|---|---|---|
| Bitcoin | 2020 to 2025 | 1 to 5 | 1,184 | +0.050R | 1.10 | 4 of 6 | 19 of 30 |
| Bitcoin | 2020 to 2025 | 6 to 15 | 2,700 | +0.025R | 1.05 | 4 of 6 | 34 of 60 |
| Gold | 2011 to 2025 | 1 to 5 | 1,956 | +0.090R | 1.18 | 13 of 15 | 49 of 75 |
| Gold | 2011 to 2025 | 6 to 15 | 4,209 | +0.090R | 1.18 | 9 of 15 | 93 of 150 |

So about six of ten made money in their year, and no group reached the mark of 1.3.

**Thirty are not thirty chances.** In those years the fifteen Bitcoin settings took 3,884 trades, but only 1,225 different ones (same hour, same direction). On gold it was 6,165 and 1,941. Each signal was taken by about three of the
fifteen at once. All thirty on one account risk far more at a time than the ten do.

## 3. How 2026 will be read

- **Prices and costs.** The finest prices: Bitcoin by the second (Binance, 20 USD spread, 20% a year for holding over night), gold tick by tick (Dukascopy, VT Markets' 0.15 USD spread and 0.60 USD commission per ounce, 6% a year). From
  1 January to 26 December 2026.
- **Main figure.** Places 6 to 15 of a market together: trades, average, PF. Next to it the first five, and the average of all 1,600 settings on one-minute prices (gold's end on 11 December).
- **Words.** As in `BEST10.md`: *held up* with a PF of 1.3 or more, *a small profit* from 1.0 to 1.3, *lost* below 1.0.
- **Each of the thirty.** Its profit alone on $10,000 at 0.5% risk a trade, its largest drop, and how many of the seven tests of `WHICH_BEST.md` it passes (six on gold). The order by 2026 is known only afterwards: it does not say which one
  will be best next year.
- **2026 is no blind test for the twenty.** The ten did well in 2026, and that was known when this list was made longer. The twenty share many trades with them, so a good 2026 for the twenty is mostly the same good 2026 once more.

## 4. Result (written afterwards, 27 December 2026)

![The thirty in 2026](../results/best30/best30.png)

**25 of the 30 made money in 2026:** 14 of 15 on Bitcoin and 11 of 15 on gold. Among the twenty new ones it was 9 of 10 and 7 of 10. But 2026 was a good year for most settings: of thirty drawn at random about 18 would have made money too.

| Market, 1 January to 26 December 2026 | Trades | Average | PF | Made money |
|---|---|---|---|---|
| Bitcoin, places 1 to 5 | 150 | +0.316R | 1.66 | 5 of 5 |
| **Bitcoin, places 6 to 15** | 414 | +0.231R | **1.47** | 9 of 10 |
| Bitcoin, average of all 1,600 settings (one-minute prices) | 64,306 | +0.118R | 1.23 | 76 of 100 |
| Gold, places 1 to 5 | 107 | +0.190R | 1.38 | 4 of 5 |
| **Gold, places 6 to 15** | 266 | +0.079R | **1.14** | 7 of 10 |
| Gold, average of all 1,600 settings (one-minute prices to 11 December) | 46,312 | -0.024R | 0.96 | 46 of 100 |

In the words of section 3: on Bitcoin the new ten **held up**, on gold they made **a small profit**. Per trade both did better than the average setting and worse than the first five. In money the new Bitcoin settings were level with the first five
(+$438 each on average, against +$413), the new gold settings made half (+$98 against +$197).

### It rests on a few days

- **Bitcoin, one afternoon.** On Wednesday 19 August nine of the fifteen bought at 15:00 or 16:00 (MT5 time) and were out within three and a half hours. That made +46.8R of the +143.1R of all fifteen, and +42.1R of the +95.7R of the new ten.
  Without it the new ten come to PF 1.26, which would be "a small profit". So "held up" hangs on one afternoon.
- **Bitcoin, weekends.** The trades opened on a weekend made +119.6R. The trades of all other days, without 19 August, lost 23.2R (PF 0.90). This looks like luck: from 2020 to 2025 the weekend trades of settings picked this way lost 145.4R
  (PF 0.80), and their weekday trades made +272.5R (PF 1.22). At a broker that shows no Bitcoin prices on weekends, places 1 to 5 would have lost (PF 0.94) and places 6 to 15 come to PF 1.24, or 1.06 without 19 August.
- **Gold, one night.** The 14 buys of 19 January made +78.9R; the other 359 trades lost 37.4R (PF 0.81). Without that night only four of the fifteen made money: Gold 1, 5, 7 and 12.

Leaving out the best day always looks bad. Here it shows how little the result rests on.

### Most of it is the same good 2026 once more

254 of the 414 new Bitcoin trades and 188 of the 266 new gold trades are the same signal (same hour, same direction) as a trade of the ten. The others opened at another hour:

- On Bitcoin 160 trades with PF 1.25. 60 of them were open at the same time as a trade of the first five, in the same direction, so they are partly the same move. The 112 that began more than three hours away from any such trade, while none was
  open, made nothing: +1.3R, PF 1.02.
- On gold 78 trades with **PF 0.40**; 40 of them ran beside a trade of the first five. The 52 counted the same way as on Bitcoin lost 8.6R (PF 0.67).

### Passing the tests says less than it seems

Twelve of the thirty passed every test of `WHICH_BEST.md`: Bitcoin 1, 4, 6, 8, 10, 11, 12 and 13, and Gold 1, 5, 7 and 12. But six of the seven tests (five of six on gold) look only at 2026, the year whose profit stands beside them, and the
last one looks at the years the settings were picked on. One good year passes them together: of all the settings with enough trades, picked or not, **one in seven passes every test on Bitcoin** (204 of 1,448) and one in 26 on gold (45 of 1,184;
one-minute prices). Without their best trade five of the twelve fall below a PF of 1.3: Bitcoin 4 (1.18), 6 (1.02), 10 (1.26) and 13 (1.04), and Gold 7 (1.26). All four gold settings made more than half of their profit with the one buy of
19 January.

### Thirty together are not better than ten

| One account of $10,000 | Risk per trade | Result | Largest drop | Trades open at once |
|---|---|---|---|---|
| **2026** | | | | |
| the ten | 0.5% | +34.9% | 13.2% | up to 8 |
| all thirty, about the same risk in total | 0.17% | +28.9% | 15.9% | up to 25 |
| all thirty | 0.5% | +97.9% | **43.9%** | up to 25 |
| **2020 to 2025, picked at the start of each year** (closed trades only) | | | | |
| ten | 0.5% | +127.6% | 26.9% | up to 10 |
| thirty, the same risk in total | 0.167% | +97.8% | 31.2% | up to 30 |
| thirty | 0.5% | +302.3% | **72.5%** | up to 30 |

With the same money at risk, thirty made less than ten and fell deeper, in 2026 and in the six years before taken together. In those six years the lead of the ten in profit comes from 2020 alone: from 2021 to 2025 both made about the same
(+34.8% and +34.0%), and the thirty still fell deeper. So thirty bring neither more profit nor more safety. They add more of the same trades. At 0.5% each, the account would have lost almost three quarters of its value from the top in June
2021 to the low in November 2023, and had not made that good by the end of 2025.

Lots are rounded down to 0.01, so at 0.17% risk 47 Bitcoin signals of 2026 were too small to trade. Without the rounding it is +33.0% for the thirty (largest drop 18.1%) and +36.8% for the ten (13.7%).

### What to expect

**On Bitcoin expect less than section 2 shows.** Two years decide it: in 2020 the fifteen settings picked at the start of the year made +187.4R, in 2023 they lost 181.9R. The years 2021 to 2025 added up lost 60.3R (3,076 trades, PF 0.96),
although 2021, 2022 and 2024 each made a profit. Places 1 to 5 lost 20.5R of it (PF 0.95), places 6 to 15 lost 39.7R (PF 0.97). On gold both groups made money in those five years added up (PF 1.33 and 1.31), more than in the ten years before.
None of these years is a blind test: the way of picking was chosen by looking at them (`BEST10.md`).

### The thirty one by one

Profit and drop: alone on $10,000 at 0.5% risk a trade. Lots are rounded down to 0.01, so on Bitcoin the same R does not always bring the same dollars. Tests: the seven of `WHICH_BEST.md` (six on gold). "Same signal": trades that one of the
ten took as well. The last column is the record they were picked on, so it is not a test.

| Setting | Place in the ranking | Trades in 2026 | Result | PF | Profit | Largest drop | Tests passed | Same signal as the ten | PF before 2026 |
|---|---|---|---|---|---|---|---|---|---|
| Bitcoin 1 | 1 | 24 | +15.9R | 2.88 | +$738 | 1.6% | 7 of 7 |  | 1.77 |
| Bitcoin 2 | 24 | 21 | +11.4R | 2.08 | +$549 | 2.6% | 6 of 7 |  | 1.70 |
| Bitcoin 3 | 32 | 37 | +4.0R | 1.20 | +$158 | 3.5% | 3 of 7 |  | 1.44 |
| Bitcoin 4 | 67 | 41 | +8.2R | 1.39 | +$273 | 3.9% | 7 of 7 |  | 1.44 |
| Bitcoin 5 | 99 | 27 | +8.0R | 1.67 | +$347 | 1.9% | 6 of 7 |  | 1.39 |
| Bitcoin 6 | 3 | 26 | +10.3R | 1.79 | +$507 | 2.8% | 7 of 7 | 23 | 1.62 |
| Bitcoin 7 | 6 | 36 | +9.0R | 1.45 | +$503 | 3.1% | 6 of 7 | 21 | 1.51 |
| Bitcoin 8 | 12 | 32 | +16.1R | 2.17 | +$762 | 3.2% | 7 of 7 | 18 | 1.58 |
| Bitcoin 9 | 13 | 31 | +2.6R | 1.15 | +$47 | 3.0% | 2 of 7 | 22 | 1.55 |
| Bitcoin 10 | 14 | 45 | +9.8R | 1.44 | +$360 | 4.0% | 7 of 7 | 25 | 1.32 |
| Bitcoin 11 | 17 | 34 | +20.1R | 2.59 | +$930 | 2.0% | 7 of 7 | 21 | 1.44 |
| Bitcoin 12 | 41 | 42 | +16.5R | 1.85 | +$777 | 2.2% | 7 of 7 | 29 | 1.34 |
| Bitcoin 13 | 44 | 36 | +8.5R | 1.45 | +$439 | 2.9% | 7 of 7 | 28 | 1.48 |
| Bitcoin 14 | 45 | 47 | +5.4R | 1.24 | +$225 | 4.4% | 3 of 7 | 30 | 1.30 |
| Bitcoin 15 | 47 | 85 | -2.6R | 0.94 | -$174 | 5.7% | 2 of 7 | 37 | 1.23 |
| Gold 1 | 1 | 23 | +9.4R | 2.02 | +$460 | 2.5% | 6 of 6 |  | 1.49 |
| Gold 2 | 30 | 19 | -3.6R | 0.71 | -$181 | 6.2% | 1 of 6 |  | 1.31 |
| Gold 3 | 32 | 28 | +3.8R | 1.26 | +$174 | 3.8% | 1 of 6 |  | 1.37 |
| Gold 4 | 42 | 21 | +2.2R | 1.18 | +$106 | 3.5% | 3 of 6 |  | 1.43 |
| Gold 5 | 85 | 16 | +8.6R | 2.67 | +$426 | 1.4% | 6 of 6 |  | 1.32 |
| Gold 6 | 2 | 30 | +2.5R | 1.16 | +$114 | 4.8% | 2 of 6 | 22 | 1.45 |
| Gold 7 | 3 | 28 | +8.9R | 1.71 | +$434 | 2.5% | 6 of 6 | 20 | 1.41 |
| Gold 8 | 5 | 24 | -7.7R | 0.58 | -$378 | 5.9% | 1 of 6 | 18 | 1.47 |
| Gold 9 | 8 | 27 | -2.2R | 0.88 | -$109 | 4.0% | 2 of 6 | 19 | 1.57 |
| Gold 10 | 10 | 20 | +3.9R | 1.38 | +$181 | 3.5% | 5 of 6 | 14 | 1.35 |
| Gold 11 | 11 | 25 | -0.9R | 0.94 | -$51 | 3.8% | 3 of 6 | 15 | 1.41 |
| Gold 12 | 18 | 27 | +10.2R | 1.91 | +$501 | 3.6% | 6 of 6 | 19 | 1.46 |
| Gold 13 | 24 | 26 | +1.9R | 1.12 | +$81 | 5.5% | 2 of 6 | 18 | 1.38 |
| Gold 14 | 31 | 26 | +2.5R | 1.20 | +$117 | 3.0% | 1 of 6 | 20 | 1.30 |
| Gold 15 | 35 | 33 | +2.0R | 1.11 | +$86 | 4.7% | 2 of 6 | 23 | 1.34 |

Most money in 2026 on Bitcoin: 11, 12, 8 and 1. On gold: 12, 1, 7 and 5. That order is known only afterwards. By the rule of `WHICH_BEST.md` (most tests passed, then the higher place in the ranking) **Bitcoin 1 and Gold 1 stay first**, among the
thirty too.

### Small print

- One joint figure was known before the list was made: `BEST10.md` had shown on 25 December that the plain first five places of each ranking did well in 2026 (PF 1.67 and 1.33). Bitcoin 6 and Gold 6, 7 and 8 were among them.
- Two trades count as shared (section 1) when they start on the same bar in the same direction. The share is taken of the shorter of the two lists.
- One Bitcoin buy of 26 December, taken by Bitcoin 5, 6, 12 and 15, was still open at the end. It counts at the last price: -1.3R for the four together.
- The gold spread is usually 0.15 USD and widens when Dukascopy's does. When it is above 0.60 USD at the first price of the hour, the EA does not enter. That left out twelve trades of places 6 to 15, at the reopening in the night of 1 July
  and of 17 September, and each would have lost about 1R. With a spread of always 0.15 USD places 6 to 15 come to PF 1.06 instead of 1.14, and 24 of the thirty made money instead of 25.
- Bitcoin's costs are assumed: 20 USD spread, no commission, 1 Bitcoin per lot. Above a spread of 30 USD the Bitcoin settings take no trade at all.
- Checked by three independent recalculations with their own code: the picks, all 937 trades, every figure of the account runs and of the tables. Everything came out the same, except the last digit of a few cells, now corrected. Three more checks then went through every remark; they are worked in.

**So:** the longer list is no improvement on the ten. It is for the Strategy Tester and a demo account only: none of the thirty is a proven edge, one year is no proof, and none of this was traded in MetaTrader.

## 5. Files

- `best30.py` picks, tests and adds up; `best30_chart.py` draws the picture. They use the code of `best10.py`, `best10_ticks.py`, `best_of.py` and `account_best10.py`.
- `../results/best30/picks.json`: the thirty with all their inputs. `BEST30.csv`: the table above. `ticks_2026_*.csv`: every trade. `account.json`, `facts.json`: the account runs and the groups of section 4 (`account.json` also holds a run of
  the thirty with at most ten trades open at once: at 0.5% risk +107.0%, with a largest drop of just under 40%). `minutes_*.json`: the tests on one-minute prices. `yardstick_*.json`: how many of all settings pass them.
- There are no preset files for places 6 to 15 yet.
