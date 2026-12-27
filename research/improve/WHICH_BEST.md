# Which setup is the best? (27 December 2026)

The question: of everything tested with the Loma EA so far, which setup is the best for gold and which for Bitcoin? **Section 1 was written and committed before the days after 15 December were looked at and before tests 3 and 5
were run.** The other figures were already known when it was written.

R is the amount one trade risks. PF (profit factor) is money won per 1.00 lost; this repository asks for 1.3. All results are after costs and come from Python, not from MetaTrader.

## The answer

**Gold: preset Gold 1. Bitcoin: preset Bitcoin 1, but only just.** Under the rule below both came first and passed every test. On Bitcoin a 30-minute preset from November passed every test too. It was added after the rule had been written,
and if the rule is applied to it as well, its family goes on by a hair (section 2). Bitcoin 1 is named first because it made much more in 2026. That is a judgement made after the results were known.

**For the Strategy Tester and a demo account only.** None of these presets is a proven edge: 23 to 29 trades in one year are few, and nothing here has run in MetaTrader.

| | Bitcoin 1 | Bitcoin, 30 minutes | Gold 1 |
|---|---|---|---|
| File in `../../presets/` | `best10_h1/btc/Loma_BTC_H1_Best1_Both_AllDay_D1.set` | `btc_wf/Loma_WF_BTC_M30_xlzc_stoch_01_Buy_AllDay_NoFilter.set` | `best10_h1/gold/Loma_Gold_H1_Best1_Both_AllDay_D1.set` |
| Chart | H1 | M30 | H1 |
| Alone on $10,000 at 0.5% risk, 1 January to 26 December 2026 | $10,738 (+$738) | $10,293 (+$293) | $10,460 (+$460) |
| Trades, share won | 24, 67% | 29, 66% | 23, 57% |
| PF, counted in R | 2.88 | 1.60 | 2.02 |
| Largest drop of the account | 1.6% | 2.0% | 2.5% |
| Tests passed | 7 of 7 | 7 of 7 | 6 of 6 |
| 2026 at a broker without weekend prices | +0.9R | +3.3R | no change |

Both winners on one account: $11,208 (+12.1%), 47 trades, largest drop 2.4%. All ten 1-hour presets on one account: $13,488 (+34.9%), 257 trades, largest drop 13.2%.

![What each preset alone made of $10,000 in 2026, and how many tests it passed](../results/best_of/best_of.png)

What to know before relying on it:

- **2026 was a good year. Expect less, and deeper drops.** The preset that this way of picking would have put first in each earlier year made about 1% a year on Bitcoin (2020 to 2025) and 2% a year on gold (2011 to 2025) at the same risk,
  with largest drops of 8.9% and 7.1%. On Bitcoin the five picks together lost a little from 2021 to 2025 (PF 0.95).
- **On Bitcoin the weekend decides.** Eight trades opened on a Saturday or Sunday brought +9.6R of Bitcoin 1's +15.9R. From 2020 to 2025, years it was picked on, its weekend trades made almost nothing (66 trades, +3.1R; on weekdays 110 trades,
  +38.4R), so this looks like luck. At a broker that shows no weekend prices only +0.9R is left (+0.6R and $67 second by second), and the 30-minute preset does better.
- **Bitcoin needs a spread of 30 USD or less.** Above it these presets refuse every trade (`MaxSpread_Points=3000`).
- **Gold 1 and Gold 5 are level.** Both passed 6 of 6 and ended $34 apart. Gold 1 wins only because it stood higher in the list of picks (place 1 against 85). The same buy of 19 January made most of the profit of both: +5.7R of +9.4R and of +8.6R.
- **Nearly all the tests look at 2026.** Six of the seven use only that year, so one lucky year passes them together.
- **No family reaches the PF of 1.3** that this repository asks for, counted over all the times it was not picked on: 1.16 and 1.18 on Bitcoin, 1.18 on gold.

## 1. The rule

**Who takes part.** The ten 1-hour presets (`BEST10.md`) and the nine older combinations on faster charts (M2 to M10, 32 presets, `../../packages/loma_nine2026/START_HERE.md`). No preset is changed, added or dropped, whatever comes out.

**First the two families, market by market.** Only trades from times a family was not picked on count:

- the nine combinations: Bitcoin in 2023 and 2024, gold from 15 July to the end of 2024, both from 14 November to 15 December 2026;
- the ten: 2026, and before it the five that the same way of picking would have taken at the start of each year, in that year (`BEST10.md`, section 2).

The family with the higher PF over all these trades goes on.

**Then the presets of that family.** One point for each test passed:

1. 2026 up to 26 December on the finest prices (Bitcoin second by second at a 20 USD spread, gold tick by tick at VT Markets' costs): PF 1.3 or more.
2. 2026 on a second price source (Bitcoin: Binance futures, gold: OANDA): PF 1.3 or more.
3. 2026 with twice the spread and commission and every entry one minute late: PF 1.3 or more.
4. 2026 without its best trade: still a profit.
5. One input changed: of all settings that differ from the preset in a single input, at least two thirds made a profit in 2026. The other values come from the menu of the random settings (`core.py`); a change that alters no trade is left out.
6. The years before 2026: a profit in at least two thirds of them. This is a weak test, because the ten were picked on these years.
7. Bitcoin only: with a broker that shows no prices on weekends, still a profit in 2026.

The most points win. With equal points the preset wins that stood higher in the list of picks: that list was fixed before 2026 was looked at and rests on about ten times as many trades as 2026.

**The new days.** 16 to 26 December count in tests 1 and 4, and for Bitcoin in all tests of 2026. They are also shown on their own. With one or two trades per preset they cannot decide anything alone. Gold's one-minute prices from OANDA
end on 11 December, so tests 2, 3 and 5 end there on gold.

**How sure is the order?** The months of 2026 are drawn 10,000 times with repeats. The share of draws in which the winner again has the highest total of its five says how sure the order is.

The nine combinations are not run on the days after 15 December here: that check is kept for its own decision (`AGENTS.md`, section 5).

## 2. Added after the rule: a third family for Bitcoin

This section was added on the same day, after the Bitcoin results had been seen. The rule compares two families. The repository holds more, so all the others were looked at the same way: only on times they were not picked on. All of them lost
there (PF 0.71 to 0.91; `../results/best_of/others.json`), except one: the ten Bitcoin presets on the 30-minute chart from November (`../../presets/btc_wf/`), the only older family that had passed a test on unseen years.

Its entry rule was chosen out of 472 combinations because it did well in 2023 to 2025; one or two such passes are expected by chance. Its files were picked on 2024 to 13 November 2026. So two times are fair for it: 2018 to 2022 for the ten
files, and 2026 for the ten settings that the same way had picked for 2026 from 2023 to 2025 alone. At the costs of the 1-hour presets:

| Bitcoin family | 2018 to 2022 | 2023 to 2025 | 2026 to 26 December, finest prices | All that counts |
|---|---|---|---|---|
| Five 1-hour presets, picked before each year | from 2020: 630 trades, PF 1.40, +112.0R | 554 trades, PF 0.83, -52.5R | 150 trades, PF 1.66, +47.4R | 1,334 trades, **PF 1.16**, +106.8R |
| Ten 30-minute presets | 871 trades, PF 1.20, +70.6R | *does not count:* 486 trades, PF 1.50, +77.7R | 290 trades, PF 1.13, +16.6R | 1,161 trades, **PF 1.18**, +87.2R |

By the letter of the rule the 30-minute family would go on, 1.18 against 1.16. **These figures do not separate the two.**

- *For the 1-hour presets:* in the years both have, 2020 to 2022 and 2026, they were ahead, PF 1.45 against 1.27. This was compared after all results were known. The ten settings for 2026 did worse in 2018 to 2022 than the ten files: PF 1.06,
  with 2026 together 1.07. And in the six weeks after 13 November 2026, which the files had not seen, they lost a little (18 trades, PF 0.84).
- *For the 30-minute presets:* they did best in 2023 to 2025, when the 1-hour presets lost. Those years do not count for them, because their entry rule was chosen for them. But the years before 2026 are no blind test for the 1-hour presets either:
  their way of picking was chosen among six by looking at these years, and their chart and exit come from tests that included them (`BEST10.md`, sections 2 and 5). Without 2020 their PF for 2020 to 2025 falls from 1.10 to 0.95.
- *The spread limit:* none of these figures holds the presets' limit of 30 USD. With it the assumed spread shuts out many trades of 2025, when Bitcoin was dearest, and the 1-hour presets come to PF 1.20: level again.

So both families took the seven tests. Only one setting of the 30-minute family is in both of its lists, the ten for 2026 and the ten files of November: file number 01. It is the one shown here. **Its tests of 2026 are no blind test**, because
November's list was picked on data up to 13 November 2026. The ten settings for 2026 made +1.7R each on average, file 01 made +6.1R.

## 3. The two families of the rule

| Market | Family | On times it was not picked on, to 15 December 2026 | Together |
|---|---|---|---|
| Bitcoin | Nine older combinations | 2023: PF 0.75; 2024: 0.99; 14 November to 15 December 2026: 1.64 | 4,636 trades, PF 0.89 |
| Bitcoin | 1-hour presets | 2020 to 2025: 1.10; 2026: 1.64 | 1,331 trades, **PF 1.16** |
| Gold | Nine older combinations (one is on gold) | 15 July to 31 December 2024: 0.58; 14 November to 15 December 2026: 1.59 | 186 trades, PF 0.74 |
| Gold | 1-hour presets | 2011 to 2025: 1.18; 2026: 1.28 | 2,056 trades, **PF 1.18** |

The 1-hour presets go on, on both markets. The older combinations had a good last month: per preset, M10 with the swing-point trailing on Bitcoin and M10 with the ATR trailing on gold made a little more in it than the best 1-hour preset did
(`../results/best_of/families.json`). In the older years every one of the nine lost over its whole time. Bitcoin's 2023 and 2024 are at the lower costs of the November study (10 USD spread, nothing for nights); at the costs of the 1-hour
presets the nine come to 0.79 instead of 0.89.

## 4. The seven tests

PF unless the unit says R. **Bold: not passed.** The dollars are each preset alone on $10,000 at 0.5% risk.

| Preset | Trades | 1: finest prices | 2: second source | 3: twice the costs, late | 4: without the best trade | 5: one input changed, in profit | 6: years before in profit | 7: no weekend prices | Passed | Profit | Largest drop |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Bitcoin 1** | 24 | 2.88 (+15.9R) | 3.40 | 2.85 | +11.8R | 33 of 33 | 8 of 9 | +0.9R | **7 of 7** | +$738 | 1.6% |
| Bitcoin 4 | 41 | 1.39 (+8.2R) | 1.37 | 1.31 | +3.8R | 34 of 35 | 8 of 9 | +1.8R | 7 of 7 | +$273 | 3.9% |
| Bitcoin 2 | 21 | 2.08 (+11.4R) | 1.71 | 2.00 | +4.4R | 42 of 42 | 6 of 9 | **-4.3R** | 6 of 7 | +$549 | 2.6% |
| Bitcoin 5 | 27 | 1.67 (+8.0R) | 1.80 | 1.68 | +3.6R | 37 of 37 | 6 of 9 | **-1.7R** | 6 of 7 | +$347 | 1.9% |
| Bitcoin 3 | 37 | **1.20 (+4.0R)** | **1.14** | **1.19** | **-0.4R** | 28 of 35 | 7 of 9 | +1.4R | 3 of 7 | +$158 | 3.5% |
| Bitcoin, 30 minutes, file 01 | 29 | 1.60 (+6.1R) | 1.57 | 1.87 | +3.1R | 29 of 30 | 8 of 8 | +3.3R | 7 of 7 | +$293 | 2.0% |
| **Gold 1** | 23 | 2.02 (+9.4R) | 2.41 | 2.43 | +3.7R | 33 of 33 | 15 of 20 | | **6 of 6** | +$460 | 2.5% |
| Gold 5 | 16 | 2.67 (+8.6R) | 2.08 | 1.56 | +2.9R | 31 of 33 | 17 of 20 | | 6 of 6 | +$426 | 1.4% |
| Gold 4 | 21 | **1.18 (+2.2R)** | **1.28** | 1.41 | **-3.5R** | 27 of 31 | 14 of 20 | | 3 of 6 | +$106 | 3.5% |
| Gold 2 | 19 | **0.71 (-3.6R)** | **0.61** | **0.61** | **-9.1R** | **5 of 30** | 15 of 20 | | 1 of 6 | -$181 | 6.2% |
| Gold 3 | 28 | **1.26 (+3.8R)** | **1.12** | **1.03** | **-1.8R** | **21 of 34** | 15 of 20 | | 1 of 6 | +$174 | 3.8% |

**Test 3** gives Bitcoin a spread of about 40 USD. The presets' own limit of 30 USD is lifted for it; with the limit the EA would refuse nearly all of these trades. **Test 5** tries every other value of the menu for the 1-hour presets, but leaves target
and trailing alone. For the 30-minute preset it mostly tries the next value up or down, target and trailing included. Tried the other way round in an independent check, Bitcoin 1, Gold 1, Gold 5 and the 30-minute preset still pass.

**Ties.** Three Bitcoin presets passed everything. Bitcoin 1 stood at place 1 of its list, Bitcoin 4 at 67, so the rule takes Bitcoin 1. For the 30-minute preset, which comes from another list, the rule has no answer. Bitcoin 1 stays ahead
because it made more in 2026, +15.9R against +6.1R, and nearly all of that lead is its eight weekend trades.

**The 30-minute preset.** In 2018 to 2022, years it was not picked on, it made +14.3R in 87 trades with a profit in each year, though a tiny one in 2021 (+0.6R). The years after that were good as well, but it was picked on them. In 2026 one
trade made half of its profit (+3.0R of +6.1R). It only buys. Its file says `RiskPercent=0.1`, because the ten files are meant to run together; 0.5 is for running it alone. Its news filter is on, the tests had none. Of the other nine
settings picked for 2026 one more passed 7 of 7, but it is not among the files, and the other eight passed five or fewer (`../results/best_of/seven_m30.json`).

**The weak spots of the tests.** Six of the seven rest on 2026 alone, four of them on the same trades. A preset that had luck in 2026 passes them together. Test 6 rests on the years the presets were picked on; for the 30-minute preset
that is three of the eight years.

## 5. The new days, 16 to 26 December

| Market | Trades of the five | Result | The winner |
|---|---|---|---|
| Bitcoin | 3 (Bitcoin 5 twice, Bitcoin 3 once) | +2.6R, one still open | Bitcoin 1: no trade |
| Gold | 7, all in profit | +5.2R | Gold 1: 2 trades, +1.9R (+$96) |

The seven gold trades are really two falls of the price, sold by several presets at once on 16 and 18 December. The 30-minute preset had no trade. Gold did not trade after 24 December, 20:44 server time. So the new days say next to nothing
about the winners.

## 6. How sure is the order?

Drawing the months of 2026 again 10,000 times, the winner has the highest total of its five in these shares of the draws: Bitcoin 1 in 55%, before Bitcoin 2 with 28%; Gold 1 in 47%, before Gold 5 with 35%. So the first places are far from
certain: about an even chance on Bitcoin, less than that on gold.

What the list of picks was worth before 2026, with five picks before each year (looked at after the rule, decides nothing, and no blind test, see section 2):

| Market | Years | The first pick was the best of the five | First pick in profit | Average trade, first pick | Average trade, picks 2 to 5 | First pick alone at 0.5% risk | Its largest drop |
|---|---|---|---|---|---|---|---|
| Bitcoin | 2020 to 2025 | 1 of 6 | 5 of 6 | +0.06R | +0.05R | +5.9% in six years | 8.9%, from June 2021, not made good before 2026 |
| Gold | 2011 to 2025 | 6 of 15 | 12 of 15 | +0.14R | +0.08R | +32% in 15 years | 7.1%, December 2017 to October 2019 |

On Bitcoin the first place shows no clear advantage, on gold a small one.

## 7. What was not tested

- The nine older combinations were not run on the days after 15 December (section 1). The figures of the other older families end there too.
- Charts slower than one hour rank higher for random settings (`CHARTS.md`), but there are no tested presets for them. The best new way of the wide search over charts and inputs made PF 1.16 on Bitcoin and 1.08 on gold in earlier years
  (`WIDE.md`), but it did not pass its rule, so no presets came out of it.
- Binance's futures prices were at hand to 25 December only, so test 2 ends there on Bitcoin.
- On one-second Bitcoin prices the older programs book a stop at the worst and a target at the best price of that second. For the 30-minute family the targets are corrected here, for the nine older combinations they are not.
- MetaTrader itself: no slippage, no news filter and no requotes are in these figures, and VT Markets' real Bitcoin spread is not known here.

## 8. Run it again

`best_of.py` (families, minutes, first, points), `best_of_others.py` (cells, m30, seven, two) and `best_of_chart.py`, in this order; `best10_ticks.py SYMBOL until=2026-12-27` before `points`, for Bitcoin also with `weekdays` (no weekend prices).
The texts at their top say what they need. Results: `../results/best_of/`, trade lists: `../results/best10/ticks_2026_*_until_2026-12-27.csv`.

**Checks.** Bitcoin's one-second prices equal the one-minute bars in all 518,460 minutes of 2026. The gold ticks of 15 December came out of the new download exactly as stored before. All published trades of the ten came out again. The ten picks of
the 30-minute family gave the trades and results of the November study at its costs.

Three independent checks went over the first version of this page on 27 December. One wrote its own simulation from the EA's source and found the same trades of 2026 for the three presets at the top: 24, 29 and 23, none more and none less, with the same results.
One recomputed every figure. One read the text against the data. None of them found another winner. What they found wrong or too kind is corrected above; the largest points were how close the two Bitcoin families are, and one count of
test 6 (Bitcoin 5 passes it).
