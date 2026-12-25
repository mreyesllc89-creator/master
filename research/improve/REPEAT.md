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
