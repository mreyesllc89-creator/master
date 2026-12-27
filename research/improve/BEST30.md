# The best 30: fifteen one-hour settings for Bitcoin and fifteen for gold (27 December 2026)

The list of `BEST10.md`, made longer. Places 1 to 5 of each market are the ten presets, unchanged. Places 6 to 15 are new. **Sections 1 to 3 were written and committed before the 2026 result of any of the twenty new settings was looked at.**
All thirty stay on the list, whatever 2026 shows.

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
