# A wide search for better inputs (25 December 2026)

The ten best presets (`BEST10.md`) came from 1,600 random settings on the one-hour chart with one fixed exit. This search opens nearly every input of the EA, all 14 trailing systems included, on six charts.
**Sections 1 to 4 were written and committed before any result was looked at.** The ten stay as they are, whatever comes out here.

R is the amount one trade risks. PF (profit factor) is money won per 1.00 lost; this repository asks for 1.3. All results are after costs.

## 1. What is searched

5,000 random settings on each of six charts, 30,000 in all, the same ones on every market (`wide.py`, `draw()`). Every value below is drawn at random; "often" means drawn more often than the others.

| Part | Inputs of the EA | Values |
|---|---|---|
| Chart | `TriggerTimeframe` | M30, H1, H2, H3, H4, H6 |
| Big hump | `BigHumpMultiplier`, `BigHumpHistory`, `BigHumpMinBars` | 1 to 3; 10, 20, 40; 3, 5, 8, 12 |
| MACD, Stochastic | `MACD_Fast`/`MACD_Slow`, `RequireStochLevel`, `Stoch_K`, `StochLow`/`StochHigh` | 12/26, 8/17, 10/22, 16/35; on, off; 5, 7, 10, 14; 20/80, 25/75, 15/85 |
| Pullback and trend | `PullbackMinBars`, `PullbackMaxRatio`, `SkipBigPullback`, `TrendBreakRatio`, `MaxSignalsPerBigHump`, `TrendMaxBars` | 1 to 6; 0.25 to 1.5; on (often), off; 0.6 to 99; 1, 2, 3, 99; 40 to 100,000 |
| Trend filter | `UseHTFFilter`, `HTF_Timeframe`, `HTF_EMA_Period` | off, the next higher chart (H4, H6 or D1), one above it (D1 or W1); 20, 50, 100, 200 (weekly 20, 50) |
| Stochastic turn | `UseStochTurnFilter`, `StochTurnBars` | off (often), 3, 5, 10 bars |
| Direction, hours | `TradeDirection`, `UseTradingHours` | both (often), buys only, sells only; all day (often), 07:00 to 20:00, 12:00 to 20:00 server time |
| Stop | `SL_Buffer_Points`, `MinSL_Points` | 0.05 to 0.3 and 0.1 to 1 times the usual size of a bar (ATR), as a share of the price |
| Target | `TP_Mode`, `TP_RR`, `TP_Anticipation`, `MinRewardRisk` | none (often), 1.5R, 2R, 3R, 5R, the previous hump (often) |
| Trailing | `TrailMode`, `TrailStartR`, `TrailDistanceR`, `TrailParam` | none or one of the 14 systems with their start, distance and period; RISK, the EA's own, often. The higher-candle system only on M30, H1 and H2: the EA refuses it on the others |
| Time | `MaxHoldMinutes`, `CloseBeforeWeekend` | no limit (often), 12, 24, 48, 96 bars; off (often), on (Friday 23:00) |

Not searched: the news filter (no news history), `CloseAtEndOfDay` (it would cut nearly every trade on these charts) and charts slower than H6 (one or two trades a year). Charts faster than M30 were searched before and lost to costs.
The widest stop is 4.9% of the price up to H2 and 9.8% above. "No target" is a target of 20R (10R above H2), so that a sell's target stays above zero.

Rules and costs are those of `BEST10.md`, section 1: what is tested is what the EA does with the preset, one position at a time, minute by minute, the worse order inside a minute first. Bitcoin costs 2.86 hundredths of a percent a
trade and 20% a year overnight, gold 3 hundredths and 6%. The usual size of a bar is the middle value of 2023 to 2025 in every year, so the size of the distances (not which setting is picked) knows a little about later years.

**The new simulation was checked before the search**, on years before 2026: against the simulation of the ten (1,414,576 trades of the 1,600 settings, all identical), against the older simulation of all trailing systems
(60,698 trades, all identical) and against a slow second program written from the EA's rules, with costs, holding time and weekend close (4,811 trades, all identical).

## 2. How settings are picked

Only prices before 1 January 2026 are read. A setting counts if it made at least 6 trades a year and 30 in all. The rule is the one of the ten: a setting's own record (average trade divided by its uncertainty) and the record of
similar settings (how much each of its input values helped over all settings) are ranked, and the places are added. The five best of each market are taken; one that shares more than half of its trades with a better one (same
direction, opened in the same four hours) is skipped.

Four ways are compared:

1. **As the ten**: the 1,600 one-hour settings with the fixed exit.
2. **One-hour chart, all inputs.**
3. **All charts, all inputs.**
4. **All charts, all inputs, related markets**: as 3, and the same two places are also taken from the setting's trades on related markets: Ethereum, BNB, XRP and Solana for Bitcoin; silver, oil, EURUSD, GBPUSD, USDJPY and the
   Nasdaq, S&P 500 and DAX for gold.

## 3. Which way is used

Each way is tried year by year: at the start of each year (Bitcoin 2020 to 2025, gold 2011 to 2025) it picks with what was known then, and its picks are looked at in that year. The measure is the **ratio**: the average month divided
by the usual swing of a month, per year. It is fair to settings that trade often and to settings that trade rarely. It is taken for the five picks and, because five settings are few, also for the 50 best-placed settings.

A new way replaces the old one only if it is better **with the five and with the 50**, on the average of Bitcoin and gold. If several are, the one with the best 50 is used. If none is, no new presets are made and the answer is that
nothing better was found.

Two things to keep in mind. The old way has a head start: its exit was chosen in tests that already knew these years. And the ratio of a way is uncertain by about 0.4 on Bitcoin's six years and 0.3 on gold's fifteen, so a small
lead means little.

## 4. 2026: one look

The way that is used then picks five settings for each market from everything before 2026. They are committed first. After that 2026 is opened once for them: minute by minute, then on finer prices (one-second prices for Bitcoin,
ticks for gold). Shown next to them: the average of all settings in 2026 and the ten.

Preset files are made for a market only if its five picks together end 2026 above zero after costs, also on the finer prices. 2026 is not used to choose between these picks and the ten, or to drop single picks: that would be tuning
on 2026. One year is not proof, and nothing here has run in MetaTrader.

---

*Everything below was written after the first run; the rule of the second trial (section 6) before that trial.*

**Answer: no better way to pick settings was found, so there are no new presets. The ten stay as they are, still for the Strategy Tester and a demo account only (`BEST10.md`).** With more inputs and more charts to choose from, the picks
were not clearly better on Bitcoin and gold (a close call), and on twelve other markets they were worse on average. 2026 was not opened.

## 5. First trial: no new way passed the rule

None of the three new ways beat the old one in both tests of section 3 (the five picks and the 50 best-placed settings, on the average of Bitcoin and gold). So no new way is used.

| Way | Ratio, five picks: Bitcoin, gold, **average** | Ratio, best 50: Bitcoin, gold, **average** | PF, five picks: Bitcoin, gold | One preset per year, five picks: Bitcoin, gold |
|---|---|---|---|---|
| As the ten | 0.37, 0.47, **0.42** | 0.29, 0.42, **0.36** | 1.10, 1.18 | +2.0R, +2.3R |
| One-hour chart, all inputs | 0.21, 0.01, **0.11** | 0.40, 0.19, **0.30** | 1.05, 1.00 | +1.2R, +0.1R |
| All charts, all inputs | 0.32, 0.17, **0.24** | 0.33, 0.37, **0.35** | 1.10, 1.10 | +1.3R, +0.4R |
| All charts, all inputs, related markets | 0.56, 0.13, **0.35** | 0.55, 0.41, **0.48** | 1.16, 1.08 | +2.9R, +0.3R |

Every year's picks were made without seeing that year; a trade counts with its whole result in the month it was opened. All figures: `../results/wide/ways.txt`; the picks of every year: `ways.json`.

- **It was a close call, and it hangs on a detail.** The new ways needed 6 trades a year, the old way kept the 20 of `BEST10.md`. With 20 for all, the way with related markets would have passed: 0.49 against 0.42 with the five and 0.47 against
  0.36 with the best 50. The rule was not changed after that was known.
- **These two markets cannot settle it.** With the months drawn again 20,000 times, the lead of the way with related markets runs from -0.45 to +0.29 with the five picks and from -0.17 to +0.42 with the best 50 (9 of 10 draws). Only the
  one-hour way with all inputs looks worse than the old one: -0.66 to +0.04 with the five, and -0.87 to -0.07 on gold alone.
- **The old way is flattered.** Its exit, its chart and the way of picking itself were chosen in tests that included these years (`BEST10.md`, sections 2 and 5).
- **No way reached a PF of 1.3** on either market, the one of the ten included.
- **Other settings do not avoid the bad years.** The five picks of all four ways lost on Bitcoin in 2023 and, by less, in 2025, and on gold in 2018 and 2021.

Three details of the trial that section 2 does not say. The old way also kept its own test for shared trades (the same one-hour bar); by the rule of section 2 it would get about 0.40 and 0.36, and the verdict stays the same. Shared
trades are counted against the setting with fewer trades of the two. And the related markets have shorter histories (gold's from 2010; BNB, XRP and Solana from 2020), so for Bitcoin's 2020 only Ethereum counted, and a setting also needed
30 trades on them.

## 6. Second trial, on twelve other markets: again no new way passed

**The rule, written and committed before this trial was run.** Two markets cannot tell the four ways apart, so the same trial is run on the twelve related markets of section 2. Nobody has looked at how the ways do there. What is
known: the exit of the ten was chosen on Bitcoin, gold and Ethereum's years before 2020 and did better than others when it was tried on these markets afterwards (`README.md`, section 2), and section 7 shows what single inputs did there.

- **The same trial.** At the start of each year each way picks with what was known then, and its picks are looked at in that year. The 30,000 settings are the same ones. The old way runs its 1,600 settings with the fixed exit on each
  market. For the way with related markets, these are the other markets of the group: the five coins, or gold and its eight.
- **Years**: the first year with two years of prices before it. Silver, oil, the currencies and the indices 2012 to 2025, Ethereum 2020 to 2025, BNB and XRP 2022 to 2025, Solana 2023 to 2025.
- **Twice**: once with at least 6 trades a year for the new ways and once with 20. The old way keeps its 20.
- **A new way is used after all if**, on the average of the twelve markets and with both minimums, (1) its ratio is better with the five picks, (2) its ratio is better with the best 50, also at the lower end of the range that holds
  9 of 10 draws (the calendar months drawn again, the same ones for all markets), and (3) its average trade is better with the best 50. If several pass, the one with the best ratio of the best 50 at 6 trades a year.
- **Then** section 4 applies: with the rule of section 2 it picks five settings for Bitcoin and five for gold, they are committed, and only after that 2026 is opened for them, once. The ten stay as they are.
- **If none passes, the search ends here**: no new presets and no third trial on these prices.

On made-up trades the rule stayed silent in three of three draws of pure chance and found a planted advantage. The old way's simulation on the other markets is the one of the ten: on Bitcoin and gold it gives the same 1,414,576 trades.

**The result, written after the run: none passes.** Averages of the twelve markets:

| Way | At least 6 trades a year, ratio: five, best 50 | At least 6, average trade: five, best 50 | At least 20 trades a year, ratio: five, best 50 | At least 20, average trade: five, best 50 |
|---|---|---|---|---|
| As the ten (always 20) | -0.01, -0.03 | -0.001R, -0.007R | the same | the same |
| One-hour chart, all inputs | -0.14, -0.17 | -0.022R, -0.022R | -0.02, -0.16 | +0.001R, -0.017R |
| All charts, all inputs | -0.21, -0.28 | -0.030R, -0.031R | -0.13, -0.31 | -0.014R, -0.032R |
| All charts, all inputs, related markets | -0.09, -0.13 | -0.014R, -0.018R | 0.00, -0.09 | +0.006R, -0.009R |

All figures: `../results/wide/more.txt`; market by market and year by year: `more.json`.

- **On the average of the twelve markets the old way had the better ratio in 11 of 12 comparisons** (three new ways, five picks and best 50, two minimums). The exception is the way with related markets, five picks, 20 trades a year: 0.00
  against -0.01. That is weaker than it sounds: all twelve use the same old picks, and market by market the old way was ahead in only 88 of 144 cases, against the way with related markets in 26 of 48.
- **More charts and more inputs did not help.** With the best 50, the way with all charts was behind the old one by 0.09 to 0.41, and by 0.13 to 0.45 with 20 trades a year (9 of 10 draws). The main reason is not the picking but what there was to
  pick from: in these years the average setting lost 0.047R a trade on all charts (0.060R on M30) and 0.028R on the one-hour chart with all inputs, the average of the ten's 1,600 only 0.014R. The picks from all charts beat their own average by
  more than the old way's did (best 50: 0.016R against 0.007R), but not by enough.
- **Looking at related markets helped the way with all charts, but not enough**: with the best 50 its lead over the old way runs from -0.28 to +0.06, and from -0.22 to +0.07 with 20 trades a year. The close call of the first trial did not
  repeat itself.
- **The old way had a head start here too.** Its exit had already done better than others on these markets in the same years (`README.md`, section 2). So the trial shows that no new way beat it, not that more inputs can never help.
- **The way of the ten at best broke even here**: -0.001R a trade with the five picks, above zero on 6 of 12 markets, and -0.007R with the best 50. On Bitcoin and gold the five picks made +0.050R and +0.090R in the first trial, but the exit, the chart
  and the way of picking were chosen with these two (the exit also with Ethereum's years before 2020). So the ten may well do worse than their past, and there is no reason to run them on other markets.

The costs on the twelve markets are assumptions (`core.py`, `COST`), the same for all ways. A round trip costs 0.06% of the price on Ethereum, 0.12% on BNB and Solana, 0.15% on XRP, 0.10% on silver, 0.05% on oil and 0.01% to 0.015% on the
currencies and indices; overnight it is 20% a year on coins, 6% on silver, oil and indices and 3% on currencies. As in the first trial, the old way kept its own test for shared trades. With the one of the new ways its five picks
would get -0.02 (-0.022 instead of -0.007), and it would be ahead in 10 of 12; the best 50 and the verdict stay the same.

So the search ends here, as the rule says: no new presets and no third trial on these prices.

## 7. What each input did

The change in the average trade on 14 markets before 2026, against the average of all settings that traded often enough (section 2: 7,900 to 11,500 of the 30,000 on each market, two thirds of them on M30 and H1). That average
setting lost 0.021R a trade after costs (Bitcoin +0.064R, gold +0.007R). `../results/wide/inputs.csv` has all 220 input values, counted three ways: every setting once, every trade once (all 30,000 settings), and all inputs side by side
in one regression. A value *holds* if all three ways agree: the same side on at least 10 of the 14 markets, and 0.005R or more. This test was made after a first look at the table; it plays no part in the two trials.

Apart from the charts, 15 of 214 values hold. Six of them are only parts of the previous-hump target (`TP_Anticipation`, `MinRewardRisk`). That leaves nine: the seven in this table (M30 is a chart) and two rare ones.

| Input | Value | Change | Better on (Bitcoin and gold included) | Bitcoin | Gold |
|---|---|---|---|---|---|
| `TP_RR` (`TP_Mode` 1) | no target (20, above H2 10) | +0.015R | 13 of 14 | +0.036R | +0.020R |
| | 5 | +0.012R | 13 of 14 | +0.015R | +0.017R |
| `MACD_Fast`/`MACD_Slow` | 16/35 | +0.012R | 11 of 14 | +0.010R | -0.006R |
| `MaxSignalsPerBigHump` | 1 | -0.009R | 0 of 14 | -0.017R | -0.012R |
| `TriggerTimeframe` | M30 | -0.025R | 1 of 14 | -0.025R | -0.065R |
| `TP_Mode` | 0, the previous hump | -0.053R | 0 of 14 | -0.071R | -0.083R |
| `TradeDirection` | 2, buys only | +0.015R | 12 of 14 | +0.036R | +0.020R |
| | 1, sells only | -0.024R | 3 of 14 | -0.051R | -0.048R |

![Which inputs did better and which did worse](../results/wide/inputs_simple.png)

- **How much of this is luck?** With the values dealt out at random, about one would hold (24 tries: 1.1 on average, 3 at most). That leaves out the luck of the years. With each history cut in half, six hold in both halves: no target, 5R, the
  previous hump, MACD 16/35, one signal per big hump and sells only.
- **The target at the previous hump did the most harm.** It was worse than average on every market, and the worst of the six targets on 13 of 14 (on the S&P 500 that was no target).
- **No target looks better here than it is**, because the damage of the previous hump is in the average. Against the targets of 1.5R to 5R it was better on only 8 of 14 markets (+0.013R; Bitcoin +0.040R, gold +0.015R). With nothing but a
  trailing stop, as in the ten, it was better than average on 9 of 14 (+0.021R): the coins, gold, silver, oil and USDJPY, but not EURUSD, GBPUSD and the three stock indices.
- **On gold the chart mattered more than the target**: M30 -0.065R, H1 +0.015R, H2 +0.073R, H3 +0.065R. Over the 14 markets H2 and H6 (both +0.022R, 11 of 14) stood above H1 (+0.012R, 10 of 14), but H2 beat H1 directly on only 7 of 14, and none of the three
  holds side by side with the other inputs. With all inputs open, gold's picks from all charts, mostly H2 and H3, did better than its one-hour picks, but not better than the old way (section 5).
- **Which trailing system is used matters little on average**: all 14 lie between -0.008R (`HTF_CANDLE`) and +0.007R (`HUMP`). On Bitcoin alone they run from -0.026R (`PERCENT`) to +0.028R (`HUMP`), on gold from -0.025R (`HTF_CANDLE`) to +0.016R
  (`HUMP`). On these two, tight trailing did worse: the tightest distance, step or period was behind the widest in all ten systems on Bitcoin (by 0.014R to 0.042R) and in nine of ten on gold. Over the 14 markets it is an even split.
- **Buys did better than sells**, but 11 of these 14 markets rose over the years tested. That says little about the next years.
- **Two rare choices hold too**, but luck alone gives about one such rare value: trailing behind swing points from the start (+0.012R, on gold -0.012R) and the H6 trend filter with an EMA of 200 on H3 (+0.029R, half of it from the H3 chart).
  Each was in only 1 to 2 of 100 settings.

Even with no target the average setting stays below zero on the average of the 14 markets. And 13 of 14 is weaker than it sounds: five of the markets are coins and three are stock indices, and those move together. **This table is
no reason to change single inputs of the ten or of any other preset.** It shows averages over thousands of settings, not what a change does to one preset. Two of the ten (Bitcoin 5 and Gold 4) take only one signal per big hump; that
alone is no reason to change them.

## 8. Checks

- The simulation was compared again after its last change: with the simulation of the ten (1,414,576 trades), with the older one of all trailing systems (60,699) and with a slow second program for the course of a trade (7,200 on Bitcoin
  and gold, 9,621 on six of the related markets). All identical. An AI reviewer also wrote signals, filters and trailing levels a second time from the EA (49,868 signals, 6,103 whole trades) and got the same trades.
- AI reviewers wrote both trials a second time, with the same tables and the same verdicts. For the second trial another one worked out the course of all 6,815,930 trades of the ten's settings on the twelve markets with a program of its own,
  from the same signals. All identical.
- The program of the first trial was also run on made-up trades, to see whether it finds what is there. With pure chance the ratios scatter around zero. With an advantage of 0.25R a trade hidden in 476 of the 30,000 settings, nearly every pick
  had it (ten draws): 231 of 250 on the one-hour chart, 249 of 250 on all charts, 250 of 250 with related markets.
- No price of 2026 was used: every table is cut at 1 January 2026 before anything is calculated.
- **Inside a minute** the adverse price counts first, with one exception: the EA's own trailing and the step trailing (the exit of the ten and a quarter of the 30,000 settings). There a stop raised within a minute is tested only against
  that minute's close. If the price always fell back after the high, the old way would look worse. In the first trial it would get 0.38 and 0.26, the way with related markets 0.49 and 0.46, and the rule of section 3 would have taken that way.
  In the second trial still none would pass, but the old way would make -0.017R a trade with the five picks, be ahead in only 7 of 12 comparisons and be 0.03 to 0.06 behind the way with related markets in all four of theirs. Finer prices were
  at hand for Bitcoin only, and they speak against that order: with one-second prices of March 2023, 2024 and 2025 the averages stay within 0.01R of the minute result. For the twelve markets there is only an indirect hint: bars of 5 minutes
  instead of 1 move the average trade of every fourth of the ten's 1,600 settings by 0.001R with the reading used here, by 0.013R with the other one.
- **Sells that MetaTrader would refuse.** On the related markets the widest stop is scaled with the size of their bars (on H1 from 2.3% of the price on EURUSD to 10% on oil). A sell with a stop wider than 5% then has its far target below zero.
  The simulation opens it, a broker would not (`BEST10.md`, section 1). That is 16.5% of the trades of the ten's 1,600 settings on Solana, 7% on XRP, 5% on Ethereum and under 2% on the others; there are none on Bitcoin and gold. Without these
  sells the old way is ahead in all 12 comparisons of the second trial, and again no new way passes.
