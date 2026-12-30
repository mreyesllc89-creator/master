# Ghostmaster FlashGold v5 on gold: trailing and input calibration

**Use the 30m chart, or don't use it. The best setting is only modestly promising: expect a profit factor of about 1.1 to 1.2, not the 1.51 it scored.**

File: [`Ghostmaster_FlashGold_v5_XAUUSD_30m.pine`](Ghostmaster_FlashGold_v5_XAUUSD_30m.pine)

| Input | Old default | Calibrated |
|---|---|---|
| Chart | any | 30m |
| SL / TP / trail unit | Pips | ATR |
| Stop loss | 15 pips | 1.5 ATR |
| Take profit | 3R | 5R |
| Opposite signal may reverse | on | off |

Unchanged: 30% partial, 1.5 ATR runner trail, breakeven on, burst 0.5 ATR, entry distance 0.25 ATR, Ghostmaster filter off.

## Results (10 oz, two years, after the file's costs)

| Setting | Trades | Net | PF | Max drawdown | Jul-Dec 2026 |
|---|---|---|---|---|---|
| Old defaults, 5m | 26,650 | -$58,805 | 0.83 | $58,970 | -$15,720 |
| Old defaults, 15m | 10,126 | -$21,164 | 0.85 | $21,703 | -$5,538 |
| Old defaults, 30m | 5,487 | -$540 | 0.99 | $7,351 | +$2,306 |
| Old defaults, 60m | 2,956 | -$3,548 | 0.91 | $5,634 | -$3,437 |
| **Calibrated, 30m** | 615 | +$46,455 | 1.51 | $3,821 | +$9,673 |
| Calibrated, costs x3 | 626 | +$40,841 | 1.43 | $3,889 | +$8,752 |
| Same rule, 30m candles shifted 5-25 min (five runs) | 667-805 | +$3,698 to +$28,225 | 1.03-1.29 | $6,472-$13,030 | -$380 to +$3,685 |
| Same inputs, 15m | 1,393 | +$17,172 | 1.11 | $6,277 | +$9,186 |
| Same inputs, 60m | 340 | +$1,094 | 1.02 | $14,453 | -$2,778 |

## Why the 1.51 is flattering

- It ranks first of 768 neighbouring settings on the selection period. Their median PF is 1.09.
- Only 18% of those neighbours are profitable in all four half-years.
- The stop, target and trail were picked on January 2025 to June 2026. Turning reversal off was noticed after the last half-year had been seen, so that half is not a clean test of it.
- More than half of the profit came from January to June 2026.

## Trailing

- With the old 15-pip stop, runner trails from 20 to 800 pips all lose on 5m and 15m. The trail is not the problem; the stop is.
- With a stop of 1 ATR or more, trails from 0.5 to 8 ATR give similar results. Tight trails do not help.

## Ghostmaster filter

It helped on 5m and 15m, not enough to rely on. The 4H "Zone permission" gate can block both sides for more than 20 trading days in a row.

## Method and limits

- Dukascopy ticks 2025-2026 ([2025](https://github.com/Touhid-HZ/xauusd-tick-data-2025), [2026](https://github.com/Touhid-HZ/xauusd-tick-data-2026)) as 5-second mid-price candles; 20,000 random settings on 5m to 60m plus a full trailing grid.
- Two separately written order engines agree trade for trade in 8 test cases. The Ghostmaster filter code was not cross-checked that way.
- Costs: $0.13 per oz per side plus $0.05 slippage on stop fills. No overnight swap, which would cost roughly $3,400 at $0.50 per oz per night.
- Not run in TradingView. Another broker's candles will give different trades.
- The scripts in `code/` keep the original temporary paths.
