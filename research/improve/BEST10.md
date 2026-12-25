# The ten best one-hour settings with the new exit (25 December 2026)

Five for Bitcoin and five for gold, taken from the 1,600 random settings of the improvement tests (`README.md`, `REPEAT.md`). **Sections 1 to 4 were written and committed before any single setting's 2026 result was
looked at.** The ten stay as they are, whatever 2026 shows.

R is the amount one trade risks. PF (profit factor) is money won per 1.00 lost; this repository asks for 1.3. All results are after costs.

## 1. What is tested is what the EA does

The improvement tests measured the stop buffer and the smallest stop in ATR (the usual size of a one-hour bar). The EA has no such input, only points. So every setting was first turned into a preset and run again as that
preset:

| Part | In the preset |
|---|---|
| Chart | `TriggerTimeframe` H1 |
| Exit | no real target (`TP_RR` 20; no trade before 2026 got further than 11.2R), and once a trade is 1R ahead the stop follows 1R behind (`TrailMode` RISK, `TrailStartR` 1, `TrailDistanceR` 1) |
| Stop buffer and smallest stop | points at a price of 100,000 (Bitcoin) and 4,000 (gold) that grow and shrink with the price (`ScaleWithPrice`). One ATR counts as 0.609% of the price on Bitcoin and 0.242% on gold, the middle value of 2023 to 2025 |
| Widest stop | 4.9% of the price (`MaxSL_Points`). With 20R a sell's target then stays above zero; a wider stop would make the broker refuse the order |
| Trading hours, news, weekend | no limits: entries at any hour and around news, and trades stay open over night and over the weekend |

Entries, the rule for breaks in trading and one position at a time follow the EA's code. Costs are those of the improvement tests: 2.86 hundredths of a percent per trade and 20% a year for holding over night on Bitcoin,
3 hundredths of a percent and 6% on gold. Prices: Binance BTCUSDT from August 2017, OANDA gold from March 2006, one-minute bars.

With these rules the average of all 1,600 settings before 2026 is +0.063R a trade on Bitcoin and +0.050R on gold. All of Bitcoin's comes from 2017 to 2020 (+0.189R); from 2021 to 2025 the average setting lost 0.012R
a trade. The size of one ATR is that of 2023 to 2025 in every year.

## 2. How the ten are picked

Only settings with at least 20 trades a year count (1,448 on Bitcoin, 1,184 on gold). Two things are ranked and the two places are added:

1. **Its own record**: the average trade divided by its uncertainty.
2. **The record of similar settings**: how much each input value helped over all settings together, added up for the setting's own values. A lucky setting with inputs that did badly elsewhere loses places here.

The five best of each market are taken from the top. A setting that shares more than half of its trades with a better one is skipped, so that the five are not copies of one another.

This way was chosen among six by trying them on the years before 2026: at the start of each year (Bitcoin 2020 to 2025, gold 2011 to 2025) five settings were picked with what was known then, and looked at in that year.
In `../results/best10/ways.txt`:

| Way to pick | Five picks against the average setting, the year after | Best 2% | Best 5% | Best 10% |
|---|---|---|---|---|
| Own record and similar settings (used) | +0.047R | +0.065R | +0.056R | +0.050R |
| Own record | +0.031R | +0.055R | +0.051R | +0.040R |
| Similar settings | +0.056R | +0.062R | +0.051R | +0.049R |
| Own record, last three years | +0.022R | +0.046R | +0.044R | +0.039R |
| Similar settings, last three years | +0.041R | +0.029R | +0.038R | +0.038R |
| Its worst third of the history | +0.016R | +0.078R | +0.061R | +0.048R |

The margins of error are 0.02R to 0.03R, so the six are not really different. The one used came first or second in all four columns.

**What to expect.** Picked this way in earlier years, five settings made +0.050R a trade (PF 1.10) on Bitcoin and +0.090R (PF 1.18) on gold in the year after. Before the pick the same settings had shown +0.401R and
+0.195R. So the record of a pick flatters it, two to eight times.

## 3. The ten

Trades, average and PF are from the years before 2026, **the years they were picked on: not a test result.**

| | Setting | MACD | Big hump | Pullback hump | Trend filter | Trades | Average | PF |
|---|---|---|---|---|---|---|---|---|
| Bitcoin 1 | draw 1, no. 171 | 10/22 | 1.25x of 40, 3+ bars, Stochastic 5 at 15/85 | 4+ bars, up to 0.25x | D1 EMA 200 | 219 | +0.317R | 1.77 |
| Bitcoin 2 | draw 1, no. 12 | 10/22 | 3.0x of 10, 12+ bars, Stochastic 10 at 15/85 | 3+ bars, up to 0.6x | D1 EMA 100 | 167 | +0.306R | 1.70 |
| Bitcoin 3 | draw 1, no. 391 | 8/17 | 1.0x of 20, 12+ bars | 4+ bars, up to 0.25x | off | 387 | +0.192R | 1.44 |
| Bitcoin 4 | draw 1, no. 349 | 8/17 | 3.0x of 20, 12+ bars, Stochastic 10 at 15/85 | 1+ bars, up to 1.5x | D1 EMA 100 | 405 | +0.198R | 1.44 |
| Bitcoin 5 | draw 3, no. 183 | 10/22 | 1.0x of 10, 8+ bars, Stochastic 10 at 25/75 | 6+ bars, up to 0.25x | H4 EMA 50 | 218 | +0.184R | 1.39 |
| Gold 1 | draw 3, no. 185 | 12/26 | 2.0x of 20, 3+ bars | 6+ bars, up to 0.8x | D1 EMA 50 | 430 | +0.222R | 1.49 |
| Gold 2 | draw 4, no. 15 | 16/35 | 2.0x of 20, 12+ bars, Stochastic 7 at 15/85 | 6+ bars, up to 0.8x | H4 EMA 200 | 488 | +0.143R | 1.31 |
| Gold 3 | draw 2, no. 353 | 16/35 | 1.0x of 40, 3+ bars, Stochastic 10 at 25/75 | 3+ bars, up to 0.8x | H4 EMA 20 | 553 | +0.172R | 1.37 |
| Gold 4 | draw 4, no. 69 | 12/26 | 3.0x of 10, 8+ bars | 6+ bars, up to 0.8x | off | 413 | +0.200R | 1.43 |
| Gold 5 | draw 3, no. 115 | 12/26 | 2.0x of 40, 5+ bars | 4+ bars, up to 0.25x | D1 EMA 50 | 399 | +0.153R | 1.32 |

Every input: `../results/best10/picks.json`.

## 4. How 2026 will be read

- **Period.** Trades entered from 1 January 2026 (broker server time) to the end of the prices (Bitcoin 16 December, gold 11 December), starting without a position. A trade still open at the end counts at the last price.
- **Main figure.** The five together, per market, with the costs above: number of trades, average, PF. Next to it the average of all 1,600 settings in the same months, because a good or bad year for all of them says
  nothing about the pick.
- **Words.** The five of a market *held up* with a PF of 1.3 or more, made *a small profit* from 1.0 to 1.3, and *lost* below 1.0.
- **Check with finer prices.** The same ten are replayed on one-second Bitcoin prices and on real gold ticks (Dukascopy) with the EA's order handling, at a 20 USD spread on Bitcoin and VT Markets' costs on gold. If that
  changes the picture, both are reported.
- **How new 2026 is.** New for the choice of these ten. Not new for the chart and the exit: the average of this pool in 2026 was already known (+0.120R on Bitcoin, 0.000R on gold, `REPEAT.md`), and it was part of the
  years that led to H1 and the exit.

## 5. Result: 2026

**By the words of section 4 Bitcoin held up. Gold stands right at the mark: it held up in the main test (PF 1.32) and made a small profit on real ticks (1.28). Neither result is safe.** January and November made
+65.1R of the +64.6R; the other ten months together made -0.5R. Gold's profit is one single move, and 86% of Bitcoin's comes from three moves that began on a weekend.

![The five presets of each market in 2026](../results/best10/best10_2026.png)

| The five together | Trades | Average | Total | PF | Won | 95% margin of the average | Largest drop, closed trades | All 1,600 settings in the same months |
|---|---|---|---|---|---|---|---|---|
| Bitcoin, 1 January to 16 December | 147 | +0.323R | +47.4R | 1.69 | 54% | -0.11R to +0.76R | 13.7R | +0.129R, PF 1.25, 78% of the settings above zero |
| Gold, 2 January to 11 December | 100 | +0.171R | +17.1R | 1.32 | 45% | -0.42R to +1.05R | 17.0R | -0.024R, PF 0.96, 46% of the settings above zero |

No trade was still open at the end and none reached the 20R target. Each preset on its own has 16 to 41 trades, far too few to rank them:

| | Trades | Average | Total | PF | Won | Largest drop, closed trades | Better than |
|---|---|---|---|---|---|---|---|
| Bitcoin 1 | 24 | +0.690R | +16.5R | 3.01 | 67% | 3.0R | 99% of the 1,600 |
| Bitcoin 2 | 21 | +0.538R | +11.3R | 2.10 | 52% | 4.1R | 96% of the 1,600 |
| Bitcoin 3 | 36 | +0.028R | +1.0R | 1.05 | 44% | 6.4R | 28% of the 1,600 |
| Bitcoin 4 | 41 | +0.215R | +8.8R | 1.43 | 51% | 6.4R | 69% of the 1,600 |
| Bitcoin 5 | 25 | +0.390R | +9.8R | 1.94 | 60% | 3.1R | 90% of the 1,600 |
| Gold 1 | 18 | +0.553R | +10.0R | 2.41 | 56% | 3.7R | 99% of the 1,600 |
| Gold 2 | 17 | -0.277R | -4.7R | 0.61 | 29% | 11.5R | 12% of the 1,600 |
| Gold 3 | 28 | +0.067R | +1.9R | 1.12 | 43% | 6.6R | 66% of the 1,600 |
| Gold 4 | 21 | +0.163R | +3.4R | 1.28 | 43% | 5.1R | 82% of the 1,600 |
| Gold 5 | 16 | +0.413R | +6.6R | 2.08 | 56% | 2.0R | 97% of the 1,600 |

The five together by the month in which the trade was opened, in R:

| | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bitcoin | +6.7 | +1.0 | +5.3 | -9.3 | +16.4 | +2.9 | -4.8 | -2.1 | +4.7 | -3.9 | +31.1 | -0.5 |
| Gold | +32.3 | +1.8 | -2.3 | -1.4 | -11.2 | +1.6 | +6.0 | +5.7 | -9.5 | +1.3 | -5.1 | -2.0 |

### What stands behind it

- **Gold's profit is one move.** All five bought in the night to 19 January at 4,674 to 4,676 USD, rode the rise to 5,602 and were stopped out on 29 January: +27.8R. The rest of the year: 95 trades, -10.7R, PF 0.80.
- **Bitcoin's profit is weekend trades, most of it three moves.** Opened on a Saturday or Sunday: 46 trades, +46.3R, PF 3.99. Opened on a weekday: 101 trades, +1.1R, PF 1.02. Three moves (sells from 30 May, buys from 20 September, sells from
  7 November; 12 trades, all opened on a weekend) made +40.6R. Without them the year gives 135 trades, +6.8R, PF 1.10. Before 2026 weekends were no better (all settings: -0.005R a trade on weekends, +0.094R on weekdays), so this
  looks like luck. With a broker that quotes no Bitcoin on weekends the same five make: 103 trades, -1.9R, PF 0.97.
- **Direction.** Bitcoin fell from 87,800 to 44,306 USD: sells +50.6R, buys -3.2R. Gold: buys +21.3R, sells -4.2R.
- **Fewer independent trades than it looks.** The five often hold the same move together. Counting trades of one direction that were open at the same time as one: 80 moves on Bitcoin, 40 of them with a profit, and 44 on gold,
  20 with a profit.
- **A few dollars decide a lot.** On finer prices Bitcoin 5 bought on 19 August and was stopped out at +0.7R. With a spread of 30 instead of 20 USD its stop follows a little wider, is just missed, and the same trade makes
  +10.7R.
- **Two pullback limits never apply.** The EA ends the trend as soon as the pullback reaches `TrendBreakRatio` times the big hump: 0.8x for Bitcoin 4 and 0.6x for Gold 1. The 1.5x and 0.8x in the table of section 3 are never reached.

### Was it the pick?

Five settings drawn at random (out of those with enough trades) did worse per trade in the same months than these five in 99 of 100 draws, on Bitcoin and on gold; by total R in 91 and 95. The gain over the average
setting is +0.19R a trade on Bitcoin (95% margin -0.05R to +0.38R) and +0.20R on gold (-0.23R to +0.74R).

Much of that is the luck described above. All five gold settings made the buy of 19 January, against 723 of the 1,600; without it both the five and the average setting lost 0.11R a trade. On Bitcoin without weekend
prices the five made -0.02R a trade and the average setting +0.03R.

In the years before, picking this way was worth +0.047R a trade and beat the average setting in 12 of 21 market years. Nearly all of that is gold: +0.064R, better in 10 of 15 years. On Bitcoin it was +0.006R, better in 2
of 6 years and in none since 2022, and the whole profit of the Bitcoin picks in section 2 came in 2020 (327 trades, +80.0R). From 2021 to 2025 they lost 0.024R a trade (857 trades, PF 0.95). So on
Bitcoin 2026 was an unusually good year for this way of picking. On gold it was a good one too, but 2023 and 2025 were better. On gold the smaller figure is the one to expect, on Bitcoin no gain at all.

The ten are not the first five places of each market. 94 settings on Bitcoin and 80 on gold were passed over because they share more than half of their trades with one already picked. The places of the ten are 1, 24, 32, 67 and 99 of
1,448 and 1, 30, 32, 42 and 85 of 1,184. The plain first five would have made PF 1.67 and 1.33 in 2026.

Section 2 speaks of six ways to pick. A seventh was looked at before the choice too: a quarter own record, three quarters similar settings. It did about as well as the one used (best 2%, 5% and 10%: +0.058R, +0.056R
and +0.050R).

### Finer prices, and a second price source

| The five together | Prices and costs | Trades | Average | Total | PF |
|---|---|---|---|---|---|
| Bitcoin | **main test:** one minute, Binance spot, costs of section 1 | 147 | +0.323R | +47.4R | 1.69 |
| Bitcoin | one second, Binance spot, 20 USD spread | 147 | +0.305R | +44.8R | 1.64 |
| Bitcoin | one second, Binance spot, 30 USD spread | 147 | +0.356R | +52.3R | 1.74 |
| Bitcoin | one minute, Binance futures, costs of section 1 | 153 | +0.276R | +42.2R | 1.61 |
| Gold | **main test:** one minute, OANDA, costs of section 1 | 100 | +0.171R | +17.1R | 1.32 |
| Gold | ticks, Dukascopy, VT Markets' costs (0.15 USD spread and 0.60 USD commission per ounce) | 100 | +0.152R | +15.2R | 1.28 |
| Gold | one minute, Dukascopy, costs of section 1 | 104 | +0.138R | +14.3R | 1.26 |

**Bitcoin stays about the same. Gold falls just under 1.3.** The two gold sources are usually less than 0.20 USD apart, and that is enough to change some signals: 91 of the 100 trades of the main test are there again on the ticks, 9 are only in the main test (-3.7R)
and 9 only on the ticks (-4.7R). Another broker's prices will change some trades too.

- The tick replay applies the EA's spread limit (0.60 USD on gold, checked at the first tick of the hour); the one-minute test does not. It stopped four of the listed gold trades, all opened between 01:00 and 03:00 server time: Gold 3 on
  17, 23 and 28 September and Gold 5 on 1 July, together -0.4R.
- The gold replay runs to 15 December, four days longer than the one-minute prices (two more trades).
- On 25 December Dukascopy's server gave out only part of the ticks of January to March. These three months come from a public copy (`CarlosSilva1/xauusd-ticks` on Hugging Face). It is the same tick for tick in all 863 hours, 14.8 million
  ticks, that could be compared. A first run with those months partly filled from one-minute prices had given PF 1.34.
- The largest drops are bigger on the finer prices, counted in closed trades: gold 21.1R on the ticks instead of 17.0R, Bitcoin 14.1R on one-second prices (20 USD spread) instead of 13.7R, and all ten together 23.4R instead of 20.6R.
- The run on Binance's futures was not planned in section 4. It was added afterwards, so that both markets are checked on a second source.

### All ten on one account

247 trades, +64.6R, PF 1.53, up to 8 trades open at once. At 0.5% risk per trade that is about +32% on the starting balance, without compounding.

| Largest drop | Bitcoin | Gold | All ten | All ten at 0.5% risk per trade |
|---|---|---|---|---|
| 2026, closed trades | 13.7R | 17.0R | 20.6R | about 10% |
| 2026, open trades valued every minute | 16.8R | 20.0R | 26.5R (30 March to 21 May) | about 13% |
| The years they were picked on, closed trades | | | 42.5R (March 2021 to February 2022) | about 21% |

In the years they were picked on there were also moments with all ten open at once.

### On a $10,000 account

A calculation on past prices, not a run in MetaTrader. All ten on one hedging account from 1 January, with the prices and costs of "Finer prices" above (Bitcoin second by second at a 20 USD spread, gold on ticks at VT Markets' costs):
247 trades, +60.0R. Lots as the EA sizes them, open trades valued every minute, results compounded.

![The account in 2026](../results/best10/account/account_2026.png)

| | 0.5% risk per trade (as in the preset files) | 1% risk per trade |
|---|---|---|
| $10,000 become | **$13,009** (+30.1%) | **$16,366** (+63.7%) |
| Largest drop on the way | 13.2%, 30 March to 21 May, made good on 17 November | 25.3%, same dates, made good on 19 November |
| Worst day | -2.4% | -4.8% |
| From Bitcoin, from gold | +$2,369, +$640 | +$5,234, +$1,132 |

Month by month at 0.5% risk, open trades included. (The month table further up counts a trade in the month it was opened, so May is positive there: three Bitcoin sells of 30 and 31 May brought their $563 in June.)

| | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Result in USD | +2,035 | +134 | -2 | -713 | -415 | +887 | -136 | +337 | -84 | -277 | +1,391 | -146 |
| Account at the end | 12,035 | 12,168 | 12,166 | 11,453 | 11,038 | 11,925 | 11,788 | 12,126 | 12,041 | 11,764 | 13,155 | 13,009 |

All at 0.5% risk unless 1% is named:

- **January and November made +$3,426, the other ten months together -$417.** From the end of January to the end of October the account went from $12,035 to $11,764.
- **Most years were much weaker than 2026.** Ten presets picked by the same rule at the start of each year would have made +69% in 2020, -7% in 2021, +10% in 2022, +5% in 2023, +2% in 2024
  and +23% in 2025 (one-minute prices, closed trades; the ten in 2026, counted the same way: +35%).
- **Expect deeper drops too.** Counted in closed trades the account fell 11% in 2026 (21% at 1% risk). With the presets picked before each year it fell 27% from June 2021 to February 2022
  and had made it good only in April 2024 (48% to June 2022 at 1% risk, made good in May 2024). In 2024 and in 2025 it fell about 20%.
- **These years are no blind test either.** The rule was chosen among six by looking at them (section 2), and the chart and the exit come from tests that included them. For 2021 to 2025 together this rule gives +35%, the five others +5% to +47%.
- **The start date decides a lot.** Started on 1 February the same account makes +6.5% by 16 December, on 1 March +5.5%, on 1 April +5.9%, on 1 November +10.3%, on 1 December -1.0%. The largest drop from 1 February on is 13.5%.
- **With a broker that quotes no Bitcoin on weekends** $10,486 are left (+4.9%), all of it from January: started on 1 February the account loses 5.7% (15.7% at 1% risk). The largest drop is
  17.5% (33.4% at 1% risk) and was not made good by 16 December.
- **A weekend spread above 30 USD does nearly the same.** The Bitcoin presets then take no trade (`MaxSpread_Points` is 3000 = 30 USD). $10,516 are left (+5.2%, largest drop 14.8%), at 1% risk $10,792 (+7.9%, drop 28.9%). Started
  on 1 February the account loses 6.1% (15.8% at 1% risk). The 46 Bitcoin trades opened on a weekend made +$2,369, the 101 others +$1. With a spread above 30 USD at all hours only gold is traded: $10,654 (+6.5%).
- On the prices and costs of the main test it ends at $13,260 (+32.6%, largest drop 11.9%).
- **Small accounts.** With $10,000 and with $5,000 no trade is too small for the smallest lot. With $2,000 only 103 Bitcoin trades are made instead of 147, with $1,000 only 26; gold keeps its 100. Where a gold lot is 100 ounces, only
  41 gold trades are made instead of 100, even with $10,000, and none of the five buys of 19 January that made gold's profit (+$1,436). The account then ends at $12,291 (+22.9%), at 1% risk at $13,381 (+33.8%).
- **Margin.** Up to 4.2 times the account was in the market at once (8.6 times at 1% risk). The margin is enough at a leverage of 1:100, and for Bitcoin down to 1:5 (1:10 at 1% risk).
- **Assumed, because VT's own Bitcoin figures are not known:** the 20 USD spread, no commission, 1 BTC per lot. Assumed for both markets: a smallest lot of 0.01 and the overnight charges (20% a year on Bitcoin, 6% on gold), which cost
  $428. One gold lot is 1 ounce, as on XAUUSD-ECNc. Compare all this with *Specification* in MT5. Slippage is left out.

### Monte Carlo: the same account with other luck

`montecarlo_best10.py` cuts the account above (open trades valued every minute) into days and puts 50,000 new years together from them: pieces of 28 days in a row, each from a random day on, drawn with repeats. Whole pieces, because the
presets often hold the same move together and trades stay open for days. Every year starts with $10,000 and has 349 days, like 1 January to 16 December.
The years 2020 to 2025 come from other accounts: ten presets picked before each year, on one-minute prices with the costs of section 1, a share of the price (on Bitcoin about 3 USD a trade in 2020, 30 USD in 2025).

![The range of the account over the year](../results/best10/account/montecarlo_2026.png)

| Years drawn from | Risk per trade | Middle result | 9 of 10 years end between | Years with a loss | Largest drop, middle | Largest drop, 1 year in 20 is over |
|---|---|---|---|---|---|---|
| 2026, the ten | 0.5% | $12,877 | $9,509 and $18,624 | 9% | 12% | 20% |
| 2026, the ten | 1% | $16,067 | $8,728 and $33,351 | 11% | 23% | 38% |
| 2026, without its two best moves | 0.5% | $10,495 | $8,659 and $12,689 | 34% | 12% | 22% |
| 2026, without its two best moves | 1% | $11,117 | $7,433 and $16,462 | 33% | 24% | 40% |
| 2026, no Bitcoin trades opened on weekends (spread above 30 USD) | 0.5% | $10,448 | $8,209 and $13,844 | 39% | 14% | 24% |
| 2026, no Bitcoin trades opened on weekends (spread above 30 USD) | 1% | $10,675 | $6,592 and $18,496 | 42% | 26% | 44% |
| 2020 to 2025, ten picked by the same rule before each year | 0.5% | $11,293 | $8,698 and $15,282 | 23% | 14% | 24% |
| 2020 to 2025, ten picked by the same rule before each year | 1% | $12,370 | $7,311 and $22,617 | 26% | 27% | 43% |
| 2020 to 2025, no Bitcoin trades opened on weekends | 0.5% | $11,618 | $9,124 and $15,640 | 16% | 12% | 20% |
| 2020 to 2025, no Bitcoin trades opened on weekends | 1% | $13,181 | $8,120 and $23,658 | 18% | 23% | 37% |
| 2021 to 2025, the same without 2020 | 0.5% | $10,548 | $8,316 and $13,942 | 37% | 14% | 24% |
| 2021 to 2025, the same without 2020 | 1% | $10,772 | $6,634 and $18,874 | 41% | 28% | 45% |

- **The rows of 2026 take it for a normal year. It was better than most, and ten trades decide them.** Without the five gold buys of 19 January and the five Bitcoin sells of 7 and 8 November the middle result is $10,495, and 34 instead of 9 of 100 years lose money (1% risk: $11,117, 33 instead of 11).
  Leaving out only the best trades always looks bad. It shows how little the 9 of 100 rests on.
- **The rows of 2020 to 2025 say more about a year still to come, but they are probably still too kind.** They are no blind test (see above). 2020 alone made +69%; without it 37 of 100 years lose money (41 at 1% risk). And they hold gold's three best years of the 15 in section 2 (2020, 2023 and 2025):
  its picks made +0.17R a trade from 2020 to 2025, but +0.04R from 2011 to 2019. Section 2 expects +0.09R.
- **The weekend trades that carried 2026 had lost money before.** From 2020 to 2025 the 422 Bitcoin trades opened on a weekend made -35.1R, the 762 others +94.5R. Without the weekend trades that account ends at $27,313 instead of $22,554, and 16 instead of 23 of 100 years lose
  money (1% risk: 18 instead of 26). That is not certain enough to call weekends bad, but it is no reason to expect a profit from them.
- **The drop of 2026 was not a lucky one.** With the pieces of 2026 used once each in a random order the year always ends at $13,009, and the largest drop is 9% to 16% in 9 of 10 shuffles. The real one was 13.2%; 69% of the shuffles had a smaller one.
- **1% risk doubles the drops.** Drawn from 2026, 19 of 100 years fall more than 30% on the way; drawn from 2020 to 2025, 35 of 100 do (at 0.5% risk 0.1 and 0.5 of 100). The account is below $8,000 at some moment in 16 and 30 of 100 years (at 0.5% risk in 1 and 4).
- **Drawing the 247 trades one by one would look far too safe:** 1% of the years with a loss and a middle drop of 6%, because it tears apart trades that win and lose together. The length of the pieces matters little: with 1, 7, 14 or 56 days 8% to 10% of the years drawn from 2026 lose money,
  and 23% to 25% of those drawn from 2020 to 2025.
- **What it cannot show:** whether the average result itself was luck, moves larger than those of the years used, other costs or spreads, slippage, or markets that change.

## 6. What it means

- The ten are worth a run in the Strategy Tester and on a demo account. They are not a proven edge, and nothing here is a reason to trade them live.
- **They do not pass this repository's own rule** (`AGENTS.md`, section 5), which also asks for at least two unseen years with 50 or more trades and none of those below 1.0. With 2026 added, this way of picking made PF 1.16 on Bitcoin (2020 to
  2026, losing years 2023 and 2025) and 1.19 on gold (2011 to 2026, losing years 2018 and 2021).
- They have never run in MetaTrader. Bitcoin's result also needs a broker that quotes Bitcoin on weekends with a spread of 30 USD or less.
- The ten stay as they are. None is dropped, added or tuned because of 2026. The next fair test is the time after 16 December 2026.

## 7. Files

| What | Where |
|---|---|
| The ten presets, their table, a guide and a zip of it all | `../../presets/best10_h1/` |
| Scripts | `best10.py` (the 1,600 settings, ways to pick, the pick, 2026, what stands behind it, Bitcoin's second source), `best10_ticks.py` (finer prices, gold's second source), `make_best10.py` (presets and zip), `best10_chart.py` (the first picture), `account_best10.py` (the account), `montecarlo_best10.py` (the Monte Carlo) |
| Every input of the ten, fixed before 2026 was opened | `../results/best10/picks.json` (commit `5e3b2cf`) |
| Results of 2026 | `../results/best10/check_*.json`, `facts_2026.json`, `ticks_*.json`, `second_*.json` |
| Every trade of 2026 | `../results/best10/trades_2026_*.csv` (one minute), `ticks_2026_*.csv` (finer prices; `_weekdays`: Bitcoin without weekend prices) |
| The account simulation | `../results/best10/account/`: `results.json`, every trade with its lots (`positions_*.csv`), the picture |
| The Monte Carlo | `../results/best10/account/`: `montecarlo.json`, `montecarlo.csv` (the end that 1 to 99 of 100 years stay below, and the largest drop that as many years exceed), `montecarlo_2026.png` |
| In one picture | `../results/best10/account/`: `results_simple.png` (three columns), `results_chart.png` (account, months, Monte Carlo), both drawn by `results_chart.py` |
