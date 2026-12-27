# Where can the Loma EA still improve? (23 December 2026)

The question came after the inputs, 23 trailing systems, the timeframes M1 to H1 and 58 entry conditions had been tested without a setup that lasts (`../../README.md`).
Those tests looked for the best setup. These ask something else: which changes make the *average* setup better? Nothing here was picked because its result was good.

**How to read the numbers.** R is the amount one trade risks. Results are averages per trade after costs unless the text says otherwise. PF (profit factor) is money won per 1.00 lost; this repository asks
for 1.3. Brackets hold the 95% interval: the true average is very likely in that range. Most figures are averages over 400 random settings of the EA, each with one position at a time. The learning filter
and tests D and T take every signal of those settings once, with one standard exit (stop behind the pullback, target 2R).

**When a change counts as confirmed.** Its gain is above zero with the whole interval and most years are better in years that the tests before had not used: Bitcoin and Ethereum 2017 to 2019, and gold 2006 to
2018. One exception: gold's H1 result for those years was already known from test A; the faster charts and all the changes were new there.

## Answer

**Five changes help, each a little. The best combinations lift the average setting from a clear loss to about break-even. None gives a proven profit.**

*Run again on 25 December 2026:* every test was repeated three times, each with a fresh draw of 400 random settings on the same prices. This answer held each time. One cell of the table changed (the learning
filter on gold in the later years). Section 9 has the outcome. The figures in this report are those of the first run.

*The ten best settings:* `BEST10.md` picks five for Bitcoin and five for gold, on H1 with the new exit, from the years before 2026, and tests them in 2026. Bitcoin's five came to PF 1.69 and gold's to 1.32 (1.28 on real ticks), but a few
large moves made all of it. The preset files are in `../../presets/best10_h1/`.

*A wider search:* `WIDE.md` opens nearly every input on charts from M30 to H6 and looks at 14 markets. No new way of picking passed the rules
fixed beforehand, neither on Bitcoin and gold nor on twelve other markets, so no presets came out of it. It also shows which input values did better or worse on average; that is no reason to change single inputs of a preset.

*Which time frame:* `CHARTS.md` runs the same 1,600 settings on all 19 time frames from M1 to D1 and ranks them. H2, H3 and H4 are in the first four places on both markets, too close to separate. What is faster than H1 lost on average
before 2026 (Bitcoin M30 about broke even). It is a ranking of time frames, not of presets, and the lead over H1 did not repeat on twelve other markets.

*Which setup is the best:* `WHICH_BEST.md` compares the ten presets with all older ones, only on times they were not picked on, and puts the best through seven tests, with prices to 26 December 2026. Bitcoin 1 and Gold 1 came first and passed
every test. It is close: Gold 5 is level with Gold 1, and a 30-minute Bitcoin preset from November passed every test too but made less than half as much in 2026. None of it is a proven edge.

*The best 30:* `BEST30.md` makes the list of the ten longer, to fifteen settings per market. 25 of the 30 made money in 2026, about 18 of 30 random ones did too. The longer list is no improvement: the new settings mostly take the same trades,
and at the same total risk thirty made less than ten and fell deeper.

| Change | What it takes | Gain per trade, Bitcoin 2020 to 2026 | Gain, gold 2019 to 2026 | Gain, Bitcoin and Ethereum 2017 to 2019 | Gain, gold 2006 to 2018 | Confirmed? |
|---|---|---|---|---|---|---|
| Slower chart: H1 instead of M5 | Inputs | +0.082R [+0.025 +0.140] | +0.122R [+0.056 +0.190] | +0.153R [+0.060 +0.247] | +0.145R [+0.090 +0.200] | Yes |
| New exit: no target, and once a trade is 1R ahead the stop follows 1R behind (M5 to H1 together) | Inputs | +0.023R [+0.012 +0.033] | +0.033R [+0.017 +0.049] | +0.040R [+0.023 +0.057] | +0.028R [+0.014 +0.041] | Yes, but see below for Bitcoin on H1 and gold on M5 |
| A learning filter that skips weak signals | A new EA version | +0.062R [+0.018 +0.102] (2022 to 2026) | +0.054R [-0.010 +0.121] (2022 to 2026) | +0.100R [+0.053 +0.147] | +0.063R [+0.027 +0.099] | Yes; on gold in the later years it depends on the draw of settings (section 9) |
| Skip a signal when costs take more than 10% of the stop | Inputs: `MinSL_Points` at about ten times the round-trip cost | +0.013R [+0.007 +0.019] | +0.081R [+0.059 +0.104] | +0.009R [-0.001 +0.018] | +0.045R [+0.027 +0.062] | On gold only |
| The EA's own higher-timeframe filter | Inputs, already on in 28 of the 32 presets | +0.020R [+0.009 +0.031] | +0.010R [-0.005 +0.024] | +0.031R [+0.017 +0.047] | +0.008R [-0.003 +0.018] | On Bitcoin and Ethereum only |

Lower costs help too: half the Bitcoin spread is worth 0.02R to 0.03R per trade. The gains do not simply add up, because several of them save the same costs.

**Where that ends up.** On M5 the average trade loses 0.083R on Bitcoin and 0.163R on gold. On H1 it makes -0.001R and -0.041R, and on H1 with the new exit +0.005R and +0.026R. That is break-even, not an
income. H1 with the cost rule and the higher-timeframe filter ends at +0.012R on Bitcoin and -0.033R on gold. All changes at once were not tested: every further combination tried on the same years makes the
best one look better than it is.

A setting also trades about ten times less on H1 (Bitcoin 34 trades a year instead of 373, gold 21 instead of 215). So its yearly loss shrinks far more than the loss per trade: the middle setting went from
-26R to -0.1R a year on Bitcoin and from -31R to -0.2R on gold, but nine tenths of that is simply fewer trades.

**For the 32 presets of the nine.** They all run on M2 to M10. In the forward month costs took about 6% of their stop on Bitcoin (20 USD spread), about as much as for the average setting on M5, and 5% on
gold, far less than for the average setting. So on gold H1 would bring them less than the first row says. Do not switch their charts: they were picked for the charts they run on.

## 1. The slower chart

Average R per trade after costs, in brackets before costs, then the share of the stop that costs take.

| Market | M2 | M3 | M5 | M10 | M15 | M30 | H1 |
|---|---|---|---|---|---|---|---|
| Bitcoin 2020 to 2026 | -0.100 (+0.006) 12% | -0.088 (+0.002) 9% | -0.083 (-0.008) 7% | -0.044 (+0.012) 5% | -0.057 (-0.005) 4% | -0.036 (+0.012) 3% | -0.001 (+0.044) 2% |
| Gold 2019 to 2026 | -0.214 (+0.012) 29% | -0.186 (+0.010) 24% | -0.163 (+0.010) 19% | -0.141 (-0.014) 14% | -0.116 (-0.011) 11% | -0.071 (+0.010) 7% | -0.041 (+0.028) 5% |
| Bitcoin 2017 to 2019 | -0.062 (+0.024) 9% | -0.057 (+0.018) 7% | -0.044 (+0.021) 6% | -0.028 (+0.022) 4% | -0.013 (+0.031) 3% | +0.021 (+0.058) 2% | +0.071 (+0.105) 2% |
| Ethereum 2017 to 2019 | -0.080 (+0.045) 14% | -0.064 (+0.043) 12% | -0.045 (+0.042) 9% | -0.030 (+0.033) 6% | -0.037 (+0.013) 5% | -0.033 (+0.007) 3% | +0.146 (+0.178) 2% |
| Gold 2006 to 2018 | -0.223 (+0.004) 30% | -0.198 (+0.003) 25% | -0.165 (+0.005) 19% | -0.120 (+0.007) 14% | -0.090 (+0.013) 11% | -0.079 (+0.002) 7% | -0.020 (+0.050) 5% |

- On gold most of H1's gain is saved cost: the stop is wider, so the same spread takes a smaller part of it. On Bitcoin only about a third of it is. The rest was there before costs, for a reason these tests
  did not find, and since 2020 that part is not certain.
- H1 was better than M5 in 7 of 7 years on Bitcoin and in 6 of 8 on gold since 2019, and in 13 of 13 on gold before. It is less certain on Ethereum since 2020 (+0.045R [-0.015 +0.104]).
- Charts slower than H1 are mixed. Gold did better on H2 (+0.079R since 2019, +0.035R before), Bitcoin did not (+0.008R on H2, -0.066R on H4), and 27 markets together lose 0.046R on H4 and 0.138R on D1.

## 2. The new exit on H1

This pair (H1 and the exit "no target, stop 1R behind from +1R") looked best on the earlier years. Its test on the later years and on other markets was written down and committed before its results were looked
at (part P of `PLAN.md`; the runs for the first three rows had just finished, the others came after).

| Market, H1 | Settings' own exits | New exit | Gain | Years better |
|---|---|---|---|---|
| Bitcoin 2020 to 2026 | -0.001, PF 1.00 | +0.005 [-0.071 +0.082], PF 1.01 | +0.006 [-0.036 +0.048] | 4 of 7 |
| Ethereum 2020 to 2026 | -0.042, PF 0.92 | +0.049 [-0.045 +0.152], PF 1.10 | +0.091 [+0.038 +0.151] | 7 of 7 |
| Gold 2019 to 2026 | -0.041, PF 0.92 | +0.026 [-0.080 +0.135], PF 1.05 | +0.067 [+0.011 +0.127] | 7 of 8 |
| BNB, XRP and SOL 2020 to 2026 | -0.030, PF 0.94 | +0.023 [-0.036 +0.081], PF 1.05 | +0.053 [+0.026 +0.080] | 7 of 7 |
| Eight other markets 2010 to 2026 | -0.051, PF 0.90 | -0.029 [-0.059 +0.001], PF 0.95 | +0.023 [+0.009 +0.038] | 12 of 17 |
| Bitcoin 2017 to 2019 | +0.071, PF 1.15 | +0.171 [+0.025 +0.320], PF 1.36 | +0.100 [+0.029 +0.173] | 3 of 3 |
| Ethereum 2017 to 2019 | +0.146, PF 1.34 | +0.335 [+0.150 +0.540], PF 1.78 | +0.189 [+0.090 +0.308] | 3 of 3 |
| Gold 2006 to 2018 | -0.020, PF 0.96 | +0.062 [-0.022 +0.145], PF 1.12 | +0.082 [+0.041 +0.124] | 12 of 13 |

- By the plan this pair is **not confirmed**, because Bitcoin since 2020 gained nothing. It did gain on every other group of markets. The result is above zero with its whole interval only for the two coins
  from 2017 to 2019.
- On gold since 2019 all of its profit came from buys (+0.110R; sells -0.084R) while the price rose from 1,283 to 3,723 USD.
- The exit closes trades sooner, so a setting trades more. On fast gold charts that makes the yearly loss bigger although each trade is a little better: M5 from -31R to -40R a year. From M15 up gold also gained per year.
- The minute bars do not flatter it: on 5,819 Bitcoin signals of four months one-second prices give the same gain as one-minute prices (-0.005R and -0.004R). Only 201 of those signals were on H1; there the exit did
  0.067R worse on both.
- For information: gold on H2 with this exit made +0.120R [+0.036 +0.209], PF 1.25, over 2006 to 2026. Treat it as a guess. It is one of many rows, and since 2019 it came from buys only (+0.347R; sells -0.083R).
- In the EA: `TriggerTimeframe` H1, `TP_Mode` TP_FIXED_RR, `TP_RR` 20 (no trade of these tests got that far), `TrailMode` TRAIL_RISK, `TrailStartR` 1, `TrailDistanceR` 1. For a Bitcoin sell with a stop of 5% of the
  price or more, a target of 20R lies below zero and the broker will probably refuse the order. That is 4% of the trades since 2020; without them the average is +0.018R instead of +0.005R. None of this has been run in
  MetaTrader.

## 3. The learning filter

Gradient boosting (300 small trees) on about 50 facts known at the signal: trend, volatility, place in the day's range, hour, candle, moves of other markets. It is trained on all years before the test year
and keeps a signal if its forecast is as good as the best 30% of the training years. One position at a time per chart, M5 to H1, 2022 to December 2026.

| Market and costs | No filter | Trend rule (EMA 50 on H1 and H4) | Learning filter | Gain | Years better |
|---|---|---|---|---|---|
| Bitcoin, spread 20 USD | -0.057, PF 0.92 | -0.044, PF 0.94 | +0.005 [-0.039 +0.049], PF 1.01 | +0.062 [+0.018 +0.102] | 5 of 5 |
| Bitcoin, spread 10 USD | -0.035, PF 0.95 | -0.019, PF 0.97 | +0.030 [-0.011 +0.072], PF 1.05 | +0.066 [+0.023 +0.105] | 5 of 5 |
| Bitcoin, no costs | +0.015, PF 1.02 | +0.033, PF 1.05 | +0.078 [+0.035 +0.121], PF 1.12 | +0.063 [+0.020 +0.102] | 5 of 5 |
| Ethereum, learned on Bitcoin | -0.056, PF 0.92 | -0.061, PF 0.91 | +0.008 [-0.031 +0.049], PF 1.01 | +0.064 [+0.018 +0.108] | 5 of 5 |
| BNB, learned on Bitcoin | -0.161, PF 0.78 | -0.177, PF 0.76 | -0.138 [-0.192 -0.082], PF 0.81 | +0.023 [-0.036 +0.080] | 4 of 5 |
| XRP, learned on Bitcoin | -0.122, PF 0.83 | -0.130, PF 0.82 | -0.083 [-0.137 -0.026], PF 0.88 | +0.039 [-0.015 +0.093] | 4 of 5 |
| SOL, learned on Bitcoin | -0.053, PF 0.92 | -0.040, PF 0.94 | -0.011 [-0.056 +0.036], PF 0.98 | +0.042 [-0.005 +0.088] | 5 of 5 |
| Gold | -0.112, PF 0.84 | -0.099, PF 0.86 | -0.058 [-0.131 +0.014], PF 0.92 | +0.054 [-0.010 +0.121] | 2 of 5 |

- **The plan asked for more:** kept trades above zero after costs with the whole interval. The filter missed that bar on every market in these years. It picks better trades; it does not make a profit.
- In 2026 alone it changed almost nothing on Bitcoin: -0.007R with it, -0.009R without it. With other draws of settings it was worse in 2026 in two cases and better in one (section 9).
- The largest fall on Bitcoin (all five charts added up, 20 USD spread) shrinks from 722R to 120R, partly because it takes a third fewer trades.
- On the earlier years (trained on the later years, so a test of skill, not a forecast): Bitcoin and Ethereum from -0.020R to +0.080R [+0.030 +0.129], PF 1.12; gold from -0.129R to -0.066R [-0.109 -0.025], PF 0.91.
- On slow charts it is not certain: gold on H1 to H4 from -0.019R to +0.035R [-0.068 +0.137] (2010 to 2026), 27 markets on H2 and H4 from -0.049R to -0.030R [-0.068 +0.009] (2013 to 2026).
- It keeps signals that go with the last days' move and with the H1 and H4 trend, and that cost little. Most of its skill is in the state of the market: it also finds better ones among random moments.

## 4. What did not help

| | Idea | Result |
|---|---|---|
| A | Is the entry better than a random moment (same side, stop, target)? | Before costs, M5 to H1: Bitcoin -0.013 to +0.040R, gold -0.021 to +0.014R better, no interval above zero. Exception: gold since 2019 on H2 (+0.130R) and H4 (+0.182R). After costs those two were not clearly above zero from 2006 to 2018 (+0.035R and +0.001R) |
| B | More markets, on H4 and D1 | 5 of 27 markets above zero after costs on each chart |
| C | Limit order at a better price | 0.1 of the risk better, 10 bars: Bitcoin -0.064R against -0.061R, gold -0.156R against -0.137R; deeper limits are worse |
| D | Only signals on which many settings agree | Bitcoin -0.015 to +0.058R, gold -0.013 to +0.057R better than the rest, no interval above zero |
| E | Pause after losses | After three losses in a row the next trade did no worse than the others (Bitcoin -0.006 to +0.096R better, gold -0.015 to +0.052R) |
| F | A second market as a filter (Nasdaq for Bitcoin, EURUSD for gold) | Bitcoin +0.004 to +0.090R, gold -0.048 to -0.013R better, no interval above zero |
| H | Five textbook strategies instead of Loma, 27 markets on H4 and D1 | None above zero after costs with its whole 99.5% interval |

## 5. How it was checked

- The trade simulation gives the same result as `../hump_engine.py` on 29,443 trades (`checks.py`). Hourly and one-minute prices give nearly the same averages.
- Nothing from the future: 45 signals were rebuilt from prices cut off at the entry; all facts were the same (`cut.py`).
- The filter finds nothing in shuffled results (-0.035 to +0.013R before costs, against +0.116R). A reviewer's twenty further shuffles reached +0.072R at most (that file is not in the repository). Other settings of
  the model give the same picture (+0.026 to +0.050R for the kept signals, every signal counted).
- Two AI reviewers recomputed parts A to M with their own code. They found that the first version of this report judged the changes by two different yardsticks and so missed the slower charts, and a bug that lost
  a few hundred trades. Both are corrected and every test was run again. No average over all years moved by more than 0.008R through the bug, and no conclusion changed because of it.
- Two more AI reviewers checked N, T, P and this text. One wrote a new trade simulation and got the same averages trade for trade. Their corrections to the wording are included.

## 6. What differs from the plan

- N and T were committed before they were run, P before its results were looked at. The parts before them were written down first, but no earlier copy shows it. The title line of `PLAN.md` is older than part P.
- The exit of N4 and P had been seen on the later years in part I, all charts together.
- The filter test K was planned for Bitcoin; the other coins and gold were added later. Its three extra random seeds were run only after the review (same result).
- E looks at three losses in a row besides the last ten trades; the difference between a good and a bad last ten is +0.002R on Bitcoin and +0.017R on gold.
- G also planned a simpler model (ridge regression): kept signals after costs +0.021R [-0.017 +0.060] on Bitcoin, -0.054R [-0.115 +0.011] on gold.
- H has nine results, not ten: the 12-month rule exists on D1 only.

## 7. Limits

- Costs are assumptions: Bitcoin a spread of 20 USD at a price of 70,000 (in proportion at other prices) and 20% a year overnight; Ethereum 0.06% per round trip; gold 0.03% and 6% a year. VT Markets' own
  figures for Bitcoin are not known. A Strategy Tester report should show its spread and overnight charge; the commission has to be checked separately.
- The settings are random, not the 32 presets. In the tests the stop buffer and the smallest stop are shares of the chart's usual range (ATR). The EA takes fixed points, so a preset can only come close.
- Stops are filled at their price, or at the next open when the price jumped over them. A fill 0.01% of the price worse at every stop would cost about 0.015R per Bitcoin trade, 0.005R on H1.
- On gold H1 a signal is dropped when the next price comes more than an hour later (Fridays, some daily breaks). Entering at the next open instead would lower the result since 2019 by about 0.005R.
- About fifteen ideas were tested, so the best ones look a little better than they are. All prices up to December 2026 have now been used; only later days are untouched.
- Prices: Binance spot and OANDA, not VT Markets. The gold prices end on 11 December 2026.
- The EA and the presets were not changed. Nothing here supports live trading.

## 8. Files

`PLAN.md` holds the plan. The scripts need `LOMA_IMPROVE`, a working folder outside the repository, and Python with numpy, pandas, numba, pyarrow and scikit-learn.
`get_data.py` downloads the prices, `core.py` holds the signals, costs and trade simulation, `checks.py` compares it with `hump_engine.py`. A, B: `run_ab.py`, `sum_ab.py`, `run_gold2006.py`. C to F and the
signals for G: `run_ce.py`. G and its checks: `run_g.py`, `sig.py`, `filt.py`, `cut.py`. `run_h.py`, `run_i.py`, `run_j.py`, `run_k.py`, `run_l.py`, `run_m.py` are named after their part. N, T, P: `run_n.py`,
`run_n6.py`, `run_t.py`, `sum_n.py`, `sum_p.py`, `sides.py`, `far.py`; `slip.py` for the fill of the stops. `python3 tables.py` prints the tables of the answer and of sections 1 to 3 from `../results/improve/`.
The repeats: `REPEAT.md` holds their plan and their result. `run_all.sh` runs every test in a working folder of its own (`LOMA_SEED` picks another draw of settings), `pool_n.py` adds draws up, `repeat.py` judges
them, `sweep.py` compares every interval of the result files, `overlap.py` counts the signals the draws share, `years.py` gives every year. Their results are in `../results/improve/repeat/`.

## 9. Run again on 25 December 2026

The user asked for one more run. What would be run, and the rule for "the same result", were committed before the repeats were run (`REPEAT.md`).

- **The first run again**, with the same settings: every number of the result files came out equal.
- **Three repeats**, each with a fresh draw of 400 settings on the same prices. All seven statements of the rule held in each of them: H1 is better than M5; the new exit is better than the settings' own exits;
  the learning filter picks better trades; the cost rule helps on gold; the higher-timeframe filter helps on the coins; the best combinations end at about break-even, with a PF below 1.3; on Bitcoin H1 the
  new exit is not confirmed. In section 4 no comparison of tests A and C to F came out differently.
- **How much such a repeat tests.** A fresh draw finds nearly the same signals: 92% to 96% of the first run's are in each repeat, and 99.6% or more when each signal is counted by the settings that take it. So the
  repeats show that the main answer does not hinge on which 400 settings are drawn. They are not new samples of the market. The learning filter changes more from draw to draw than the other tests: only 56% or 57%
  of the trades it keeps are also in a repeat.
- **Where it ends up**, first run and then repeats 2, 3 and 4. Bitcoin on M5 -0.083R, then -0.079R, -0.083R, -0.083R; on H1 -0.001R, then +0.002R, -0.002R, -0.002R; on H1 with the new exit +0.005R, then +0.004R,
  +0.004R, +0.002R. Gold on M5 -0.163R, then -0.161R, -0.163R, -0.164R; on H1 -0.041R, then -0.037R, -0.042R, -0.045R; on H1 with the new exit +0.026R, then +0.030R, +0.026R, +0.017R.
- **Changed: the learning filter on gold 2022 to 2026.** Its gain is above zero with the whole interval in two of the four draws (+0.065R [+0.002 +0.130] and +0.063R [+0.006 +0.123]) and not in the other two
  (+0.054R [-0.010 +0.121] and +0.044R [-0.022 +0.107]). So that cell depends on the draw. It is a narrow call: +0.002R sits on the line. The trades the filter keeps on gold lose in every draw (-0.058R to -0.071R,
  PF 0.90 to 0.92).
- **Reads differently in a repeat.** The filter's single years: on Bitcoin it was better in 5, 4, 3 and 5 of 5 years, and in 2026 alone it was worse in two draws (-0.040R against -0.011R, -0.052R against -0.013R)
  and better in one (-0.010R against -0.028R). At half the Bitcoin spread the trades it keeps were above zero with the whole interval in one draw of four with the model as planned (+0.047R [+0.003 +0.089], PF
  1.07). On the 27 markets (H2 and H4) it gained nothing in one draw. In the check with shuffled results (section 5) none of twelve shuffled filters showed skill before costs; after costs two of them did (+0.069R
  and +0.086R; before costs +0.039R and +0.052R, not clear), partly because even a shuffled filter keeps signals that cost less. `REPEAT.md` has the full list and the figures of every draw.
- **2026 alone** (looked up afterwards, all four draws together, January to the middle of December). Bitcoin: M5 -0.029R, H1 +0.038R, H1 with the new exit +0.120R. Gold: M5 -0.075R, H1 -0.127R, H1 with the new exit
  0.000R. So on gold the slower chart did worse in 2026 with the settings' own exits, in every draw. Twelve months are too few to judge: the interval of every H1 figure includes zero.
- **What a repeat cannot show.** The prices were the same. The first run again shows that the scripts give the same numbers; the three repeats show that the main answer did not hinge on which 400 settings were
  drawn. They cannot find an error that is in the scripts every time, they do not show that a change works on new days, and the intervals are as wide as before.
