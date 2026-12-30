# New entry idea: test plan, written before any result (2026-12-30)

Ideas. All decide at a candle close and enter at the next price. Both directions, one position at a time, opposite signal reverses.
- donch: close breaks the highest/lowest price of the last N candles (trend following)
- mom: sign of the return over the last N candles changes (time-series momentum)
- squeeze: close leaves the 20-candle Bollinger band after a quiet spell (band width in its lowest quarter)
- pull: dip against the trend (2-candle RSI extreme while price is on the trend side of its 200-candle average)
- fade: close far outside the Bollinger band, trade back toward the average
- orb: break of the opening range of the London, New York or UTC day, closed at the end of that session
- sweep: candle pokes through the N-candle extreme and closes back inside (failed breakout), trade the reversal
- impulse: candle body larger than k ATR, follow it
- nr7: break of a narrow-range candle (narrowest of 7)
Filter: none, or only on the side of the 200-candle average. Stops 1.5 or 3 ATR. Exits: 2R target; 3 ATR trailing; none (stop or opposite signal).
Timeframes 15m, 30m, 1h, 2h, 4h, 8h, 1D (orb: 15m, 30m only).

Costs: spread BTC 3 bp, ETH 8 bp, gold 0.5 bp, silver 5 bp; commission 1 bp per side; overnight financing 10% a year on crypto and 6% on
metals, charged on both directions (assumption, Vantage's own swap was not available). Risk 0.25%.

Choose on: BTC 2021-23. Gold Jan-Jul 2026.
1. Group = idea + timeframe. Needs median trades >= 60, >= 70% of its settings profitable. Rank by the median t of the group, not its best setting.
2. Take the top 3 groups per market, different ideas or timeframes. In each, take the setting with the highest median t of itself and the
   settings that differ from it in one input.
3. Freeze. No replacements.
Checks, opened once:
- Clean (never used in this project): BTC Aug 2017-2020, ETH 2017-2026, BTC Dec 2026; gold Dec 2025 and Dec 2026, silver Dec 2025-Dec 2026.
- Seen before, but only with the old signals: BTC 2024 and 2025-Nov 2026; gold Aug-Nov 2026.
4. "Holds up" = profit in BTC 2017-20 and 2024 and 2025-26 and ETH, and t > 2 on all checks of its market together. Gold: profit in
   Aug-Nov and silver, and t > 2 together. Anything less is reported as not proven.
5. Luck test: same search on 20 scrambled price series.
