# Which setup is the best? (27 December 2026)

The question: of everything tested with the Loma EA so far, which setup is the best for gold and which for Bitcoin? **Section 1 was written and committed before the days after 15 December were looked at and before tests 3 and 5
were run.** The other figures were already known when it was written.

R is the amount one trade risks. PF (profit factor) is money won per 1.00 lost; this repository asks for 1.3. All results are after costs and come from Python, not from MetaTrader.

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
