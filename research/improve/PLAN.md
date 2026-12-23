# Where can the Loma model still improve? The plan, step by step (23 Dec 2026). Each step was written before it was run; only the last one (N, T) was committed before its run
Fixed before any result of these tests was seen. Nothing is chosen: every figure is the average of 400 random settings (seeded), so all years may be used. A change counts as an improvement only
if the average setting gets better by it, over all years together with a 95% interval above zero (months resampled), and in most of the years.
Costs: spread in proportion to the price (Bitcoin 20 USD at 70,000 = 2.86 basis points), overnight charge 20% a year for coins, 6% metals, energy
and indices, 3% currencies. Buffer and smallest stop in ATR(14) of the chart, so that one setting means the same on every market and chart.
A  Entry: R per trade before costs, against the same trade opened at a random time of the whole history (same side, stop in ATR, target, trailing).
B  Slower charts and more markets: H4 and D1 on 27 markets (fixed list: 19 CFDs of OANDA, 8 coins of Binance), hourly prices 2010-2026 (coins from 2017 or later).
   Bitcoin 2020-2026 and gold 2019-2026 from M5 to D1 on one-minute prices. (Source changed from Dukascopy to OANDA before any result: Dukascopy was throttled.)
C  Limit entry: wait for a price 0.1 / 0.25 / 0.5 of the risk better, for 3 or 10 bars; the rest unchanged.
D  Agreement: does a trade that many settings take at once do better than one that few take?
E  Pause after losses: does the sum of a setting's last 10 trades say anything about its next trade?
F  A second market as a filter: gold trades only with the dollar (EURUSD), Bitcoin only with the Nasdaq. H4 trend, EMA 50.

Added after A and B were read (the entry showed no edge over a random time), before C to H were run:
D, G use every signal once: the settings' signals of one chart merged by bar and side; stop at the pullback's extreme and 0.1 ATR, target 2R, no trailing, no
   one-position rule. "Agreement" = how many of the 400 settings give the signal.
G  A learning filter: gradient boosting (depth 3, 300 trees, rate 0.03, at least 200 trades in a leaf) and a ridge regression on about 40 facts known at the signal
   (trend, volatility, place in the day's range, hour, weekday, candle, agreement, moves of the dollar, Nasdaq, gold and Bitcoin), trained on all years before, used on
   the next year. Kept: the trades above the 70% point of the training forecasts. Improvement = kept trades above zero after costs, interval above zero.
H  Yardstick: five textbook entries with their usual numbers, no search, on the same 27 markets, H4 and D1, same costs: breakout of 20 bars (exit 10 bars), breakout of 55 bars
   (exit 20 bars), EMA 50/200 cross, 12-month momentum held for a month (D1), RSI(2) pullback with the 200-bar trend. First stop 3 ATR (breakouts 2 ATR); R = that stop.
   Ten results, so 99.5% intervals.

Added after A to F and H were read. Exploratory lead: gold on H2 (+0.079 R after costs) and H4 (+0.135 R) since 2019. Check fixed before it was run: the same 400 settings on gold
one-minute prices from March 2006 to December 2018. It counts only if the average after costs is above zero there too, with its 95% interval above zero.

Added after G was read (Bitcoin: kept trades +0.039 R after costs [-0.007 +0.084], just short of the bar; gold: not above zero). Checks of the filter, fixed before they were run:
G1 Four coins that no test here has used (ETH, BNB, XRP, SOL; one-minute prices 2020-2026): the filter trained on Bitcoin only, and one trained on the coin itself. The question is skill:
   kept minus rest, before costs, interval above zero.
G2 Placebo: the same procedure on random moments instead of Loma signals. If it gains as much, the skill is in the facts and not in the signal.
G3 Scrambled labels (results shuffled inside each month of the training years): the gain has to disappear.
G4 Six other settings of the model (depth 2, 4, 6; 150 and 600 trees; leaf 1000) and three seeds: all shown, none chosen.
G5 Facts taken away in groups: which ones carry the skill.

Added after G1 to G5 were read. I: the same signals (each once, Bitcoin and the four coins, M5 to H1, all years) with other exits and other costs. Base rates, nothing chosen.
J: which facts the filter uses, and in which direction (tables by fifths of a fact, per year). Exploratory: only a description.

Added after I and J were read. K, fixed before it was run: the filter exactly as planned in G (Bitcoin, 2022-2026, nothing re-tuned) under real conditions: one position at a time on each chart,
spread 20, 10 and 5 USD at 70,000 (the filter stays trained on 20). All shown. The same with no filter, and with the plain rule "price on the trade's side of the EMA 50 on H1 and H4".
L: what the EA's own higher-timeframe input does (average of the random settings by its value).

Added after K and L were read. M, fixed before it was run: the two leads together (the filter, and slower charts, where costs weigh less). Same signals (each once, standard exit), same model settings as G,
the chart's own facts only (no other market), kept = above the 70% point of the training forecasts, one position at a time per market and chart, costs as set at the start.
M1 27 markets, H2 and H4, hourly prices: one model for all markets, trained on all years before, tested on each year from 2013 to 2026.
M2 Gold alone, H1, H2 and H4, one-minute prices 2006-2026: trained on gold's years before, tested on each year from 2010 to 2026.
An improvement only if the kept trades are above zero after costs and better than the rest, both with the 95% interval above zero. No further variant will be run.

Added after A to M had been checked by two reviewers. They recomputed the results (all right) and found that by the rule at the top slower charts (H1 instead of M5), the EA's higher-timeframe input and
one exit are improvements too; the first report had judged them by another question (above zero?). They also found that sim() stopped at the first trade still open at the end of the prices and so
lost later signals that had closed. That is corrected, and D, G, I, K and M are run again.
N, written down and committed before it was run: does each change also help in years that no test has used?
   Years: Bitcoin and Ethereum one-minute prices from 17 August 2017 to 31 December 2019 (Binance); gold one-minute prices from March 2006 to December 2018 (OANDA; A and M2 used its H1, H2 and H4
   charts, the faster ones were never used). The same 400 settings, costs as set at the start, one position at a time per setting, charts M2, M3, M5, M10, M15, M30 and H1.
   Gain = average trade after costs with the change minus the average trade without it, the same months drawn for both.
N1 H1 instead of M5 (all seven charts are shown).
N2 Skip a signal when the round-trip cost is more than 10% of the distance to the stop. M5 to H1 together.
N3 The EA's higher-timeframe filter on (its two steps, averaged) instead of off. M5 to H1 together.
N4 No target, the stop trailing 1R behind from +1R, instead of the setting's own exit. M5 to H1 together.
N5 N1, N2 and N3 together (H1 with the cost rule and the higher-timeframe filter) against M5 without them.
N6 The learning filter, M5 to H1, one position at a time per chart. Bitcoin and Ethereum: trained on Bitcoin 2020 to 2026 as in G. Gold: trained on gold 2019 to 2026 with the chart's own facts only
   (the other markets' prices start later). It learns from later years here, so this tests its skill; it is not a forecast.
   Confirmed = the 95% interval of the gain is above zero and most years are better, for Bitcoin and Ethereum together and for gold separately. A profit = the average trade after costs is above zero
   with its interval.
T  The exit of N4 inside the minute: every Bitcoin signal of March 2023, 2024, 2025 and 2026 once, with the standard exit and with that exit, on one-second and on one-minute prices.
K  is also run for BNB, XRP and SOL, the three coins of G1 that the first report left out.

Added after N1 to N5 were read on the new years only (the runs for the used years were going, their H1 results had not been looked at). On the new years the trailing exit of N4 did most on H1, which was not
planned as a test: Bitcoin and Ethereum 2017 to 2019 from +0.109 to +0.253R, gold 2006 to 2018 from -0.020 to +0.062R. So this is a lead, and it needs its own test.
P, written down and committed before it was looked at: H1, no target, the stop trailing 1R behind from +1R (the EA can do this with its present inputs), against the settings' own exits on H1.
   The same 400 settings and costs, one position at a time per setting.
P1 The later years: Bitcoin and Ethereum 2020 to 15 December 2026, gold 2019 to 11 December 2026.
P2 Other coins on one-minute prices 2020 to 2026: BNB, XRP, SOL (the coins of G1).
P3 Eight other markets on one-minute prices from 2010 (silver, WTI oil, EURUSD, GBPUSD, USDJPY, Nasdaq 100, S&P 500, DAX), if the prices can be had. Never used here on H1 or on minutes.
   Confirmed = the gain over the own exits has its 95% interval above zero and most years are better, in P1 for each of the three markets. A profit = the average trade after costs above zero with its
   interval. H2 and H4 are shown next to H1 for information only. No other exit, chart or filter will be tried on top.
