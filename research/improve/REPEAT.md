# The improvement tests, run again (25 December 2026)

The user asked to run the tests of `README.md` one more time. This file says what is run and how the result is judged. It was committed before the repeats with new settings were run. Their results
are added below afterwards.

## What a repeat can show, and what it cannot

The tests use random settings of the EA: 400 of them, drawn by the computer. A repeat draws a fresh 400 and runs every test again **on the same prices**. So it can show two things: that the scripts give
the same numbers when run again, and that the first result was not luck of the draw of settings. It cannot show that a change will work on new prices: only new days can do that. The intervals do not get
narrower either, also not with all draws together, because they come from the months of prices, and those stay the same.

400 settings already average out most of the draw, so the main statements are expected to hold. If one failed, the first suspect would be an error, not the market.

## What is run

- **The first run again.** The same 400 settings, the same prices, the scripts as published. Every number has to come out equal to the published one (run times, the order of the entries in one file and
  the print format of one log aside). This was done before this file was committed: all 35 result files and the 5 text results were equal in every number.
- **Repeats 2, 3 and 4.** Three fresh draws of 400 settings from the same table of values (`GRID` in `core.py`). A draw is fixed by a seed: a word that decides which random settings the computer picks; the
  same word always gives the same settings. The seeds are `loma-improve-repeat-2`, `loma-improve-repeat-3` and `loma-improve-repeat-4` (variable `LOMA_SEED`). Nothing else changes: prices (no new days),
  costs, years, scripts, and the seeds of everything else that is random (the resampling behind the intervals, the random moments of test A, the model of the learning filter). Every test that uses the
  settings is run again. Test H (textbook strategies) uses no settings, so it cannot change.
- **All four draws together** (1,600 settings) for the table of changes and for the new exit on H1 (parts N and P of `PLAN.md`), by adding up the monthly sums. The learning filter stays one result per
  draw, because the draws share many signals.
- One run at a time, started by `run_all.sh`. `repeat.py` judges the statements below from the result files.

Three repeats and not one: if a single repeat disagreed with the first run, it would not say which of the two was the odd one.

## What counts as the same result

"Clear" means above zero with the whole 95% interval, as in `README.md`. (`README.md` also asks for most years better before it calls a change confirmed. The years are reported here but are not part
of the rule.) The first run meets all twelve statements.

**Statements 1 to 7 are the rule: the result counts as the same if all three repeats meet all seven.**

| | Statement of the first run | Holds in a repeat if |
|---|---|---|
| 1 | H1 is better than M5 per trade | the gain is clear in all four: Bitcoin 2020 to 2026, gold 2019 to 2026, Bitcoin and Ethereum 2017 to 2019, gold 2006 to 2018 |
| 2 | The new exit is better than the settings' own exits, M5 to H1 together | the gain is clear in the same four |
| 3 | The learning filter picks better trades | the gain is clear on Bitcoin 2022 to 2026 (spread 20 USD), on Bitcoin and Ethereum 2017 to 2019, and on gold 2006 to 2018 |
| 4 | The cost rule helps on gold | the gain is clear on gold in both periods |
| 5 | The higher-timeframe filter helps on the coins | the gain is clear on Bitcoin 2020 to 2026 and on Bitcoin and Ethereum 2017 to 2019 |
| 6 | The best combinations end at about break-even, not at a proven profit | the interval of the average trade includes zero and the PF is below 1.3: for H1 with the new exit on Bitcoin 2020 to 2026 and on gold 2019 to 2026, and for the trades the learning filter keeps on Bitcoin 2022 to 2026 |
| 7 | On Bitcoin H1 the new exit is not confirmed | its gain over the settings' own exits (Bitcoin 2020 to 2026, H1) is not clear |

**Statements 8 to 10 are the cells of the answer table that say "not confirmed".** One of them sits on the line.

| | Statement of the first run | Holds in a repeat if |
|---|---|---|
| 8 | The cost rule is not confirmed on the coins | its gain on Bitcoin and Ethereum 2017 to 2019 is not clear. First run: +0.009R [-0.001 +0.018]. The lower end is so close to zero that a fresh draw can tip it: roughly one draw in ten, so about one chance in four over three repeats (a rough estimate from resampling the first run's settings) |
| 9 | The higher-timeframe filter is not confirmed on gold | its gain on gold 2006 to 2018 is not clear |
| 10 | The learning filter is not certain on gold in the later years | its gain on gold 2022 to 2026 is not clear |

If one of these three comes out differently in a repeat, the cell is decided by all four draws together. For statement 10, which cannot be added up, the majority of the four draws decides, and two against
two is reported as "depends on the draw". `README.md` is corrected where that differs from what it says now.

**Statements 11 and 12 are the tests that did not help.** Each is made of many single comparisons, and with so many one can cross the line by chance. The report gives the number that came out differently
and names them. They are not part of the rule.

| | Statement of the first run | Holds in a repeat if |
|---|---|---|
| 11 | The entry is not clearly better than a random moment, before costs (test A) | on none of the charts M5 to H1 of Bitcoin and of gold is "signal minus random moment" clear (10 comparisons) |
| 12 | Limit orders, agreement between settings, a pause after losses and a second market do not help (tests C to F) | Bitcoin and gold, M5 to H1. Limit order (0.1 of the risk better, 10 bars): over all five charts together, each trade counted once, its average is not better than the market order's. This comparison has no interval; on Bitcoin the first run's difference is only 0.002R, and chart by chart the limit order was ahead on 6 of 10, so it can tip. On no chart is the gain of "most agreed" or of "with the second market" clear, and on no chart is the trade after three losses clearly worse than the others (32 comparisons in all) |

Also reported, without a rule: the figures of the answer for each draw side by side, the new exit on H1 for every group of markets, and how far the main averages move from draw to draw.

If a statement of the rule fails in a repeat, the report says so first, the cause is looked for, and `README.md` gets a correction.

## Result (added 25 December 2026, after the repeats)

**The result is the same.** All seven statements of the rule hold in each of the three repeats. Of the three "not confirmed" cells, two hold in every draw and one depends on the draw: the learning filter on
gold in the later years. In the tests that did not help, none of the 42 single comparisons came out differently.

**How different is a fresh draw? Not very.** No two draws share a setting, but all come from the same table of values, so together they find nearly the same signals. Between 92% and 96% of the first run's signals
(same bar, same side) are also in each repeat. The missing ones are rare signals: 82% to 87% of them were found by only one or two settings. Counted by the settings that take them, 99.6% to 99.8% of the signals are
in each repeat. So the tests that average over the settings see almost the same trades again. The repeats show that the main answer does not hinge on which 400 settings are drawn. They are not new samples of the
market.

The learning filter changes more from draw to draw than the other tests, because it takes every signal once, the rare ones too. Of the first run's trades without the filter 79% to 83% are also in a repeat, of the
trades it keeps only 56% or 57%. Its gains move by 0.021R to 0.028R between the draws, those of the changes of inputs by 0.014R at most. Source of the shares: `overlap.py`,
`../results/improve/repeat/overlap.txt`.

The repeats ran one after the other with the scripts of commit `b19f7b1` (the commit of this plan) and the three seeds above. No step failed. Each took 15 to 17 minutes on 4 cores. The first run again had been
started by an earlier copy of `run_all.sh` with the same steps; the draw file and the time limit were added before the commit.

| Statement | first run | repeat 2 | repeat 3 | repeat 4 | all four together |
|---|---|---|---|---|---|
| 1 | holds | holds | holds | holds | holds |
| 2 | holds | holds | holds | holds | holds |
| 3 | holds | holds | holds | holds | - |
| 4 | holds | holds | holds | holds | holds |
| 5 | holds | holds | holds | holds | holds |
| 6 | holds | holds | holds | holds | holds |
| 7 | holds | holds | holds | holds | holds |
| 8 | holds | holds | holds | holds | holds |
| 9 | holds | holds | holds | holds | holds |
| 10 | holds | does not | does not | holds | - |
| 11 | holds | holds | holds | holds | - |
| 12 | holds | holds | holds | holds | - |

"-": not added up. For statement 6, "all four together" covers H1 with the new exit only; the trades the filter keeps are one result per draw.

### The figures of the answer in each draw

Average trade after costs, in R.

| | first run | repeat 2 | repeat 3 | repeat 4 | all four together |
|---|---|---|---|---|---|
| Bitcoin 2020 to 2026, M5 | -0.083 | -0.079 | -0.083 | -0.083 | -0.082 |
| Bitcoin 2020 to 2026, H1 | -0.001 | +0.002 | -0.002 | -0.002 | -0.001 |
| Bitcoin 2020 to 2026, H1 with the new exit | +0.005 | +0.004 | +0.004 | +0.002 | +0.004 |
| Gold 2019 to 2026, M5 | -0.163 | -0.161 | -0.163 | -0.164 | -0.163 |
| Gold 2019 to 2026, H1 | -0.041 | -0.037 | -0.042 | -0.045 | -0.041 |
| Gold 2019 to 2026, H1 with the new exit | +0.026 | +0.030 | +0.026 | +0.017 | +0.025 |
| Bitcoin 2017 to 2019, M5 | -0.044 | -0.040 | -0.040 | -0.042 | -0.042 |
| Bitcoin 2017 to 2019, H1 | +0.071 | +0.066 | +0.065 | +0.065 | +0.067 |
| Bitcoin 2017 to 2019, H1 with the new exit | +0.171 | +0.154 | +0.159 | +0.164 | +0.162 |
| Gold 2006 to 2018, M5 | -0.165 | -0.164 | -0.168 | -0.167 | -0.166 |
| Gold 2006 to 2018, H1 | -0.020 | -0.023 | -0.020 | -0.026 | -0.022 |
| Gold 2006 to 2018, H1 with the new exit | +0.062 | +0.058 | +0.062 | +0.058 | +0.060 |
| Bitcoin 2020 to 2026, H1 with the cost rule and the higher-timeframe filter | +0.012 | +0.015 | +0.012 | +0.011 | +0.012 |
| Gold 2019 to 2026, H1 with the cost rule and the higher-timeframe filter | -0.033 | -0.025 | -0.034 | -0.036 | -0.032 |

Gain per trade with its 95% interval, then the years in which the change was better.

| | first run | repeat 2 | repeat 3 | repeat 4 | all four together |
|---|---|---|---|---|---|
| H1 instead of M5, Bitcoin 2020 to 2026 | +0.082 [+0.025 +0.140], 7/7 | +0.082 [+0.027 +0.140], 7/7 | +0.081 [+0.026 +0.138], 7/7 | +0.081 [+0.026 +0.138], 7/7 | +0.081 [+0.026 +0.138], 7/7 |
| H1 instead of M5, gold 2019 to 2026 | +0.122 [+0.056 +0.190], 6/8 | +0.125 [+0.060 +0.193], 6/8 | +0.121 [+0.058 +0.188], 7/8 | +0.119 [+0.056 +0.184], 7/8 | +0.122 [+0.058 +0.188], 7/8 |
| H1 instead of M5, Bitcoin and Ethereum 2017 to 2019 | +0.153 [+0.060 +0.247], 2/3 | +0.141 [+0.051 +0.227], 2/3 | +0.140 [+0.051 +0.226], 2/3 | +0.141 [+0.052 +0.227], 2/3 | +0.144 [+0.054 +0.232], 2/3 |
| H1 instead of M5, gold 2006 to 2018 | +0.145 [+0.090 +0.200], 13/13 | +0.141 [+0.087 +0.193], 13/13 | +0.148 [+0.095 +0.201], 13/13 | +0.141 [+0.089 +0.193], 13/13 | +0.144 [+0.091 +0.196], 13/13 |
| New exit (M5 to H1), Bitcoin 2020 to 2026 | +0.023 [+0.012 +0.033], 7/7 | +0.020 [+0.009 +0.030], 7/7 | +0.023 [+0.012 +0.033], 7/7 | +0.023 [+0.012 +0.034], 7/7 | +0.022 [+0.011 +0.032], 7/7 |
| New exit (M5 to H1), gold 2019 to 2026 | +0.033 [+0.017 +0.049], 7/8 | +0.032 [+0.017 +0.049], 7/8 | +0.032 [+0.016 +0.049], 6/8 | +0.033 [+0.017 +0.050], 6/8 | +0.033 [+0.017 +0.049], 6/8 |
| New exit (M5 to H1), Bitcoin and Ethereum 2017 to 2019 | +0.040 [+0.023 +0.057], 2/3 | +0.039 [+0.021 +0.055], 2/3 | +0.040 [+0.022 +0.056], 2/3 | +0.041 [+0.023 +0.057], 2/3 | +0.040 [+0.022 +0.056], 2/3 |
| New exit (M5 to H1), gold 2006 to 2018 | +0.028 [+0.014 +0.041], 11/13 | +0.027 [+0.014 +0.041], 11/13 | +0.027 [+0.014 +0.041], 11/13 | +0.028 [+0.015 +0.042], 11/13 | +0.028 [+0.014 +0.041], 11/13 |
| Cost rule, Bitcoin 2020 to 2026 | +0.013 [+0.007 +0.019], 7/7 | +0.013 [+0.008 +0.019], 7/7 | +0.014 [+0.008 +0.019], 7/7 | +0.014 [+0.008 +0.019], 7/7 | +0.013 [+0.007 +0.019], 7/7 |
| Cost rule, gold 2019 to 2026 | +0.081 [+0.059 +0.104], 8/8 | +0.080 [+0.058 +0.103], 8/8 | +0.080 [+0.058 +0.103], 8/8 | +0.080 [+0.058 +0.103], 8/8 | +0.081 [+0.058 +0.103], 8/8 |
| Cost rule, Bitcoin and Ethereum 2017 to 2019 | +0.009 [-0.001 +0.018], 2/3 | +0.007 [-0.002 +0.017], 2/3 | +0.008 [-0.002 +0.017], 2/3 | +0.007 [-0.002 +0.017], 2/3 | +0.008 [-0.002 +0.017], 2/3 |
| Cost rule, gold 2006 to 2018 | +0.045 [+0.027 +0.062], 10/13 | +0.044 [+0.026 +0.061], 10/13 | +0.047 [+0.029 +0.064], 10/13 | +0.044 [+0.026 +0.061], 10/13 | +0.045 [+0.027 +0.062], 10/13 |
| Higher-timeframe filter, Bitcoin 2020 to 2026 | +0.020 [+0.009 +0.031], 7/7 | +0.022 [+0.011 +0.033], 7/7 | +0.019 [+0.009 +0.030], 7/7 | +0.021 [+0.010 +0.032], 7/7 | +0.020 [+0.010 +0.031], 7/7 |
| Higher-timeframe filter, gold 2019 to 2026 | +0.010 [-0.005 +0.024], 6/8 | +0.011 [-0.003 +0.025], 6/8 | +0.009 [-0.004 +0.023], 6/8 | +0.009 [-0.005 +0.023], 5/8 | +0.010 [-0.004 +0.024], 6/8 |
| Higher-timeframe filter, Bitcoin and Ethereum 2017 to 2019 | +0.031 [+0.017 +0.047], 3/3 | +0.031 [+0.016 +0.047], 3/3 | +0.029 [+0.014 +0.044], 3/3 | +0.031 [+0.016 +0.047], 3/3 | +0.031 [+0.016 +0.046], 3/3 |
| Higher-timeframe filter, gold 2006 to 2018 | +0.008 [-0.003 +0.018], 10/13 | +0.007 [-0.003 +0.018], 9/13 | +0.007 [-0.003 +0.017], 9/13 | +0.006 [-0.004 +0.017], 9/13 | +0.007 [-0.003 +0.017], 9/13 |
| Learning filter, Bitcoin 2022 to 2026 | +0.062 [+0.018 +0.102], 5/5 | +0.051 [+0.005 +0.096], 4/5 | +0.064 [+0.015 +0.111], 3/5 | +0.078 [+0.028 +0.125], 5/5 | - |
| Learning filter, gold 2022 to 2026 | +0.054 [-0.010 +0.121], 2/5 | +0.065 [+0.002 +0.130], 4/5 | +0.063 [+0.006 +0.123], 4/5 | +0.044 [-0.022 +0.107], 3/5 | - |
| Learning filter, Bitcoin and Ethereum 2017 to 2019 | +0.100 [+0.053 +0.147], 3/3 | +0.114 [+0.074 +0.158], 3/3 | +0.090 [+0.045 +0.137], 3/3 | +0.087 [+0.039 +0.138], 3/3 | - |
| Learning filter, gold 2006 to 2018 | +0.063 [+0.027 +0.099], 10/13 | +0.050 [+0.016 +0.085], 9/13 | +0.073 [+0.037 +0.109], 11/13 | +0.065 [+0.027 +0.102], 9/13 | - |

Of these 20 gains, 16 are clear in all four draws and 3 are clear in none. One changes with the draw: the learning filter on gold 2022 to 2026. The second condition of
`README.md`, most years better, is met in every draw by every change it calls confirmed.

### The three "not confirmed" cells (statements 8 to 10)

- **8, the cost rule on the coins 2017 to 2019.** Not clear in any draw. The lower end is -0.001R in the first run and -0.002R in each repeat and in all four together. It sat on the line and did not tip. The cell
  stays "not confirmed".
- **9, the higher-timeframe filter on gold 2006 to 2018.** Not clear in any draw. The cell stays.
- **10, the learning filter on gold 2022 to 2026.** Its gain is clear in repeats 2 and 3 and not clear in the first run and in repeat 4 (the row above). That is two against two, so by the rule above the cell now
  reads "depends on the draw", and `README.md` is corrected. It is a narrow call: in repeat 2 the lower end is only +0.002R. The interval itself comes from random resampling of the months; with other random numbers
  there this lower end falls below zero in about one case in eight. It would then be one draw against three, and the cell would have stayed as it was. Without costs the gain is clear in one draw of four. What does
  not depend on the draw: the trades the filter keeps on gold still lose, -0.058R to -0.071R, PF 0.90 to 0.92.

### The learning filter, 2022 to 2026, in each draw

| | first run | repeat 2 | repeat 3 | repeat 4 |
|---|---|---|---|---|
| Bitcoin, spread 20 USD: no filter | -0.057, PF 0.92 | -0.061, PF 0.91 | -0.060, PF 0.91 | -0.063, PF 0.91 |
| Bitcoin, spread 20 USD: trades the filter keeps | +0.005 [-0.039 +0.049], PF 1.01 | -0.010 [-0.052 +0.030], PF 0.99 | +0.004 [-0.041 +0.048], PF 1.01 | +0.016 [-0.028 +0.058], PF 1.02 |
| Bitcoin, spread 20 USD: years better | 5 of 5 | 4 of 5 | 3 of 5 | 5 of 5 |
| Bitcoin, spread 20 USD: 2026 alone, with the filter and without | -0.007 and -0.009 | -0.040 and -0.011 | -0.052 and -0.013 | -0.010 and -0.028 |
| Bitcoin, spread 10 USD: trades the filter keeps | +0.030 [-0.011 +0.072], PF 1.05 | +0.016 [-0.024 +0.055], PF 1.02 | +0.033 [-0.011 +0.076], PF 1.05 | +0.047 [+0.003 +0.089], PF 1.07 |
| Gold: no filter | -0.112, PF 0.84 | -0.124, PF 0.83 | -0.134, PF 0.81 | -0.108, PF 0.85 |
| Gold: trades the filter keeps | -0.058 [-0.131 +0.014], PF 0.92 | -0.059 [-0.127 +0.008], PF 0.91 | -0.071 [-0.131 -0.008], PF 0.90 | -0.064 [-0.135 +0.008], PF 0.91 |
| Gold: years better | 2 of 5 | 4 of 5 | 4 of 5 | 3 of 5 |
| Gold: 2026 alone, with the filter and without | -0.085 and -0.060 | -0.006 and -0.065 | -0.082 and -0.087 | -0.065 and -0.058 |

Over the five years the verdict on Bitcoin is the same in every draw: the gain is clear, and the trades the filter keeps are not clearly above zero. The size of the gain moves by up to 0.027R. A single year is not
steady: in 2026 alone the trades it kept were between 0.039R worse and 0.018R better than all trades on Bitcoin, and between 0.025R worse and 0.058R better on gold.

### The new exit on H1 in each draw

| | first run | repeat 2 | repeat 3 | repeat 4 | all four together |
|---|---|---|---|---|---|
| Bitcoin 2020 to 2026: average trade | +0.005 [-0.071 +0.082], PF 1.01 | +0.004 [-0.068 +0.078], PF 1.01 | +0.004 [-0.069 +0.081], PF 1.01 | +0.002 [-0.071 +0.077], PF 1.00 | +0.004 [-0.070 +0.079], PF 1.01 |
| Bitcoin 2020 to 2026: gain over the settings' own exits | +0.006 [-0.036 +0.048], 4/7 | +0.002 [-0.038 +0.043], 4/7 | +0.006 [-0.036 +0.048], 3/7 | +0.004 [-0.037 +0.046], 3/7 | +0.004 [-0.037 +0.046], 4/7 |
| Gold 2019 to 2026: average trade | +0.026 [-0.080 +0.135], PF 1.05 | +0.030 [-0.076 +0.135], PF 1.06 | +0.026 [-0.078 +0.133], PF 1.05 | +0.017 [-0.085 +0.122], PF 1.03 | +0.025 [-0.080 +0.130], PF 1.05 |
| Gold 2019 to 2026: gain over the settings' own exits | +0.067 [+0.011 +0.127], 7/8 | +0.066 [+0.011 +0.125], 7/8 | +0.068 [+0.012 +0.127], 7/8 | +0.063 [+0.007 +0.122], 7/8 | +0.066 [+0.010 +0.124], 7/8 |

As in the first run, the new exit gained on every group of markets except Bitcoin since 2020, in every draw, and its average trade is above zero with the whole interval only for the two coins from 2017 to
2019. All groups: `../results/improve/repeat/repeat.txt`.

### 2026 alone

Looked up after the repeats; not part of the plan and no statement of the rule. These months belong to the years that sections 1 and 2 of `README.md` already use, so this is a closer look at the same data, not a new
test. Average trade after costs in R, January to the middle of December 2026. The interval and the PF are those of all four draws together.

| | first run | repeat 2 | repeat 3 | repeat 4 | all four together |
|---|---|---|---|---|---|
| Bitcoin, M5 | -0.028 | -0.026 | -0.036 | -0.028 | -0.029 [-0.086 +0.026], PF 0.94 |
| Bitcoin, H1 | +0.045 | +0.044 | +0.033 | +0.030 | +0.038 [-0.183 +0.257], PF 1.08 |
| Bitcoin, H1 with the new exit | +0.130 | +0.111 | +0.125 | +0.113 | +0.120 [-0.146 +0.430], PF 1.23 |
| Gold, M5 | -0.077 | -0.071 | -0.076 | -0.076 | -0.075 [-0.129 -0.019], PF 0.86 |
| Gold, H1 | -0.112 | -0.124 | -0.131 | -0.142 | -0.127 [-0.273 +0.038], PF 0.77 |
| Gold, H1 with the new exit | +0.017 | -0.006 | -0.000 | -0.012 | -0.000 [-0.328 +0.410], PF 1.00 |

In every draw H1 did better than M5 on Bitcoin and worse than M5 on gold, and the new exit did better than the settings' own exits on H1 on both. Twelve months are too few to
judge, though: the interval of every H1 figure and of every difference includes zero, in every draw. Single years swing widely. In 2023 Bitcoin lost 0.132R a trade on H1 and 0.238R with the new exit, while gold made
0.136R and 0.293R. Every year and every draw: `../results/improve/repeat/years.txt` (`years.py`).

### Statements 11 and 12

In each repeat none of the 10 comparisons of test A and none of the 32 of tests C to F came out differently from the first run. Limit order against market order over all five charts, first run and then
repeats 2, 3, 4: Bitcoin -0.064R against -0.061R, then -0.061R against -0.058R, -0.063R against -0.061R, -0.065R against -0.062R; gold -0.156R against -0.137R, then -0.155R against -0.135R, -0.156R against
-0.138R, -0.158R against -0.139R. Test H uses no settings and gave the same file each time.

### What in `README.md` comes out differently in a repeat

Listed are the judgements, the counts of years and markets, and the intervals that change side. Figures that only move a little are not. Order: first run, repeat 2, repeat 3, repeat 4. Where a figure of
`README.md` is quoted first, the three figures after it are repeats 2, 3 and 4. Only the first point changes a statement of the answer table.

- **Answer table, learning filter on gold in the later years:** "not in the later years" becomes "depends on the draw" (statement 10).
- **Answer, the middle setting on H1:** Bitcoin -0.1R, +0.1R, 0.0R, -0.1R a year; gold -0.2R, -0.2R, -0.4R, -0.4R.
- **Section 1:** H1 better than M5 on gold since 2019 in 6, 6, 7, 7 of 8 years.
- **Section 2, "Years better":** Bitcoin since 2020 in 4, 4, 3, 3 of 7; the eight other markets in 12, 13, 14, 14 of 17; Ethereum 2017 to 2019 in 3, 2, 3, 3 of 3. On the eight other markets the average trade with the
  new exit is just below zero with its whole interval in repeat 4 (-0.030R [-0.060 -0.000]).
- **Section 3, "Years better", each of 5:** Bitcoin at 20 USD 5, 4, 3, 5; at 10 USD 5, 4, 4, 5; without costs 5, 3, 4, 5; Ethereum 5, 5, 5, 4; BNB 4, 4, 4, 5; XRP 4, 3, 4, 4; SOL 5, 5, 4, 5; gold 2, 4, 4, 3.
- **Section 3, "In 2026 alone it changed almost nothing on Bitcoin":** true for the first draw only. With the filter -0.007R, -0.040R, -0.052R, -0.010R; without it -0.009R, -0.011R, -0.013R, -0.028R.
- **Section 3, "The filter missed that bar on every market":** true in every draw at the costs of the report. At half the Bitcoin spread (10 USD) the trades it keeps were above zero with the whole interval in
  repeat 4 (+0.047R [+0.003 +0.089], PF 1.07). With two of the three extra seeds of the model the same happened in repeat 3 (+0.047R [+0.004 +0.089] and +0.058R [+0.011 +0.106]).
- **Section 3, gold, trades the filter keeps:** in repeat 3 below zero with the whole interval (-0.071R [-0.131 -0.008]).
- **Section 3, earlier years, Bitcoin and Ethereum with the filter "+0.080R [+0.030 +0.129]":** +0.075R [+0.028 +0.121], +0.057R [+0.002 +0.112], +0.060R [-0.001 +0.124]. In repeat 4 the interval just reaches zero.
- **Section 3, 27 markets on H2 and H4 with the filter "-0.030R [-0.068 +0.009]":** -0.026R [-0.065 +0.015], -0.050R [-0.086 -0.011], -0.036R [-0.073 +0.002]; without the filter, all four draws: -0.049R, -0.051R,
  -0.048R, -0.051R. In repeat 3 the filter gained nothing there. `README.md` already calls this one not certain.
- **Section 3, "it also finds better ones among random moments":** before costs +0.078R [+0.029 +0.127], +0.041R [-0.007 +0.085], +0.057R [+0.010 +0.102], +0.088R [+0.032 +0.144]. Not clear in repeat 2.
- **Section 4, test B, "5 of 27 markets above zero on each chart":** H4 5, 6, 7, 5; D1 5, 4, 5, 5.
- **Section 5, shuffled results:** before costs none of the nine new shuffles is clear (-0.042R to +0.052R; the real filter +0.100R to +0.111R), as in the first run. After costs two of the twelve shuffles are clear
  (+0.069R and +0.086R; the real filter +0.117R to +0.131R). In all twelve the figure after costs is higher than before costs, by 0.005R to 0.035R, so even a shuffled filter keeps signals that cost less. The likely
  reason: the shuffle mixes the results only inside each month, and some months are cheaper to trade. The figure before costs is therefore the better test of skill. Without any costs the filter's gain on Bitcoin is
  clear in every draw (+0.063R, +0.052R, +0.069R, +0.091R). On gold 2022 to 2026 it is clear in repeat 3 only (+0.048R [-0.016 +0.115], +0.063R [-0.003 +0.129], +0.062R [+0.007 +0.119], +0.025R [-0.044 +0.092]).
- **Section 5, "on 29,443 trades":** 27,295, 28,285 and 28,777 trades in the repeats, largest difference 0R each time; 45 signals rebuilt from cut-off prices, all facts the same each time.

The other sentences of the answer and of sections 1 to 7 were looked at for each draw too, and what they say stays the same. Not checked again, because no result file holds them: the reviewers' own checks in section 5,
the 0.005R for a later entry on gold H1 in section 7, and the cost share of the 32 presets in the answer. Two more sentences have no result file and were recomputed from the working folders; both hold in every
draw: "since 2020 that part is not certain" (section 1) and "that cost little" (section 3).

### Every interval of the result files (`sweep.py`, written after the repeats)

The 35 result files of a draw hold 1,255 intervals that are a number in all four draws. 1,169 of them are on the same side of zero in all four (above, below, or including zero). 86 change side in at least one
draw; in a single repeat 40 to 46 differ from the first run. Most of the 86 are close to the line: for 55 the end nearest to zero is within 0.02R of it in every draw, and the furthest is 0.059R away. 56 of them
come from the tests of the learning filter (other spreads, other model settings, the shuffles; 8 of the 56 are the rows it is compared with). The list is in `../results/improve/repeat/sweep.txt`.

The main averages hardly move. For the 65 main averages (fixed in `repeat.py`, which was committed with the plan: every chart's average trade, and the gains of the changes of inputs) the largest difference between
two draws is 0.020R (Ethereum 2017 to 2019 on H1) and the middle one 0.004R. Over all 1,255 intervals the middle one is 0.007R, and nine in ten are below 0.025R.

### What the repeats found in the scripts

In each repeat 8 to 10 side figures "before costs" are missing (written as NaN, which strict JSON readers refuse and Python reads): four for XRP in `filter.json`, three in `m_M1.json` and one to three in `n6.json`. The
cause: 4 to 6 of about 1.1 million signals per draw (1 in the first run) open just beyond their stop, by less than the spread. With costs the entry and the stop each move by half a spread, which leaves a tiny
risk, and the trade is stopped at once (-1R). Without costs there is no risk, so there is no trade and no result, and an average over every signal then has none either. In the first run the one such signal lay in a
year that is only used for training. No statement above and no figure of `README.md` uses these numbers, none of the values that `repeat.py` judges is missing, and one trade among tens of thousands does not move an
after-cost average. A reviewer recomputed the missing figures of `n6.json` without these signals: all are clear. The scripts were left as they are.

### What this does not show

The first run again shows that the scripts give the same numbers. The three repeats used the same prices and found nearly the same signals: they show that the main answer does not hinge on which 400 settings are
drawn. They cannot find an error that the scripts make every time, they do not show that any change will work on new days, and the intervals are as wide as before. The answer of `README.md` stands as it was: the
changes lift the average setting to about break-even, and none gives a proven profit. Nothing here supports live trading.

### Files

`../results/improve/repeat/repeat2`, `repeat3`, `repeat4`: the result files of each repeat, as in `../results/improve/` for the first run, with `draw.json` (seed and fingerprint of the settings).
`all4`: tables N and P and the yearly sums of the settings for all four draws together. `repeat.txt` and `repeat.json`: the output of `repeat.py`. `sweep.txt` and `sweep.json`: the output of `sweep.py`.
`overlap.txt` and `years.txt`: the output of `overlap.py` and `years.py`, which need the working folders of the runs (they are not in the repository).

To run a repeat: `LOMA_PRICES=<folder with the prices> LOMA_IMPROVE=<new empty folder> LOMA_SEED=loma-improve-repeat-2 ./run_all.sh`. Its results are in the subfolder `res`.
To judge the repeats: `python3 -I repeat.py ../results/improve <folder 2>/res <folder 3>/res <folder 4>/res [<pooled folder>/res]`.
The pooled folder: set `LOMA_IMPROVE` to another new folder and run `pool_n.py <folder of the first draw> <folder 2> <folder 3> <folder 4>`, then `sum_n.py` and `sum_p.py`.
`overlap.py` and `years.py` take the four working folders themselves, without `/res`.
