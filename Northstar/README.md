# Northstar Fresh Breaks

Danny Phantom FX V10.21.1 LiveSafe + the FlashGold Direction Filter + a "fresh break" rule: an entry needs a new high (or low) since the filter's last signal.

| File | What it is |
|---|---|
| [Northstar_Fresh_Breaks_v2_TEST.pine](Northstar_Fresh_Breaks_v2_TEST.pine) | **Use this one**, on paper / demo only |
| [Northstar_Fresh_Breaks_v1.pine](Northstar_Fresh_Breaks_v1.pine) | The original. With its default settings it can never open a trade |

Since 2026-12-25 both draw the filter's level line by time, because the old way could stop the script on a live
chart. The titles now say `[Update 2.1]` (v2) and v1.1 (v1); nothing else changed. See [UPDATES.md](../UPDATES.md).

Neither file was compiled or run in TradingView from here.

## What v2 changes

1. **Fresh breaks by the wick.** In "Tick" mode the candle's high or low makes the break; the close must still be in the allowed zone. v1 needed the close to be exactly the high (long) or low (short), while the default "Inverted" direction buys on red candles and sells on green ones: impossible together.
2. **Break memory is `var`, not `varip`.** A second calculation of the same candle, after a stop or target fills, can no longer invent or use up a break.
3. **Live-safe guard (Update 2).** Orders only at the candle close, an error if a past candle without a fill is calculated twice, and the `Guard: ...` rows [lookahead_check](../lookahead_check/README.md) reads.
4. **Commission 0.05 % per fill** instead of 0.001 %. An assumed crypto futures taker fee.
5. **Audit box** (bottom left): same-candle re-entries, and a warning for settings that can never trade.

Entry signals, exits, sizing and alert texts are unchanged.

## Results with the default settings

Python replica, BTCUSDT futures, 2024-01-01 to 2026-11-11, risk 1 %, fresh-break rule checked once per candle, no funding.

| Chart | Trades | Average per trade | Net at 0.05 % per side | Net at v1's cost settings (0.01 tick) |
|---|---|---|---|---|
| 5m | 464 | -0.401R | -85.2 % | -1.6 % |
| 15m | 445 | -0.380R | -82.0 % | -47.3 % |
| 30m | 317 | -0.119R | -33.4 % | +14.0 % |
| 1h | 214 | -0.266R | -43.7 % | -27.6 % |
| 2h | 103 | -0.224R | -20.9 % | -13.4 % |
| 4h | 34 | -0.082R | -2.7 % | -0.9 % |

The 0.05 % column charges $0.10 per BTC per fill and no other slippage; v2 as shipped also keeps 75 ticks of slippage, so TradingView will differ. Over all 24 combinations of chart, signal direction and "Reverse fresh breaks", 21 lost at 0.05 % per side; the other three cannot be told apart from luck (t at most 1.03). There is no evidence of an edge. Gold was not tested with this rule.

## Setting it up in TradingView

1. Pine Editor: paste the whole v2 file, save, Add to chart.
2. Settings > Properties > **Commission**: your real fee per side. On a gold, silver or index CFD with no percentage commission set it to **0** (0.05 % of the price would be far too much).
3. Properties > **Slippage**: 75 ticks is $0.75 per fill at a 0.01 tick but $7.50 at a 0.1 tick. Set it to what you really get.
4. Properties > Script execution: "On order fill" **ticked**, "On history bar tick" and "On every tick" **unticked**.
5. If the MT4 alerts trade gold on a chart other than the 5m preset: "Contract Size Override" = your broker's contract size (usually 100) and your real MT4 balance. Left at 0, the lots come out up to 100 times too large (capped by "Max Lot Clamp").
6. Audit box: "Settings" should say OK. "Same-candle re-entries" should stay close to 0; on past candles those entries have seen the finished candle, so do not trust their profit.

Then follow [REALISM_GATE.md](../REALISM_GATE.md) for the forward test.
