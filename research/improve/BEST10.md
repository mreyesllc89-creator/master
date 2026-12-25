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
