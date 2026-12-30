Selection rule, written before any result of the corrected runs was seen (2026-12-30)
Engine: cal3 = rules of the v2.00 EA (InpMaxCostPct=15, InpTrailCostMult=0, stop from entry, bid/ask sides).
Choosing data: wide grid BTC 2021-23, gold Jan-Jul 2026 (1-minute). Tick grid (tight) and dollar grid Apr-Sep 2026 ticks.
Setup = market, timeframe, signal, stop, target. One cell per setup.
1. Cell: >=100 trades BTC, >=60 gold; profit > 0; different from trailing off; better t than trailing off.
2. Score = median t of the cell and its adjacent start/distance cells; >=5 distinct neighbour results, >=75% profitable.
3. Best cell per setup, top 5 setups per market and grid. List is frozen, failures are not replaced.
4. Checks, opened once: wide BTC 2024 and 2025-Nov 2026; wide gold Aug-Nov 2026; tight and dollar Oct-Nov 2026 ticks. Min 30 trades, else "too few trades".
5. Pass = profit > 0 in every check with enough trades, and better than trailing off there.
6. Null: 20 price series with whole minutes flipped at random, same reduced grid on real and scrambled.
7. Presets made from the frozen list even if nothing passes, labelled with the later results.
