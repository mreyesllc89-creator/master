# Fresh Breaks: every repo strategy with the fresh-break switch

30 new files. Making them did not change the files they were made from.

**Read this first: it is a test filter, not an improvement.** On 34 months of BTC, turning it
on made the average trade better in 55 of 113 comparisons, about a coin flip. No strategy was
reliably profitable after fees, with the switch on or off. None of these files has been compiled or
run in TradingView yet; if one shows an error, send the message.

**Update 3.1 (2026-12-25).** Drawing fix only: the direction filter's level line is now placed by time,
because the old way could stop the script on a live chart. Titles end in `[Update 3.1]`; trades and
results are unchanged. See [UPDATES.md](../UPDATES.md).

**Update 3.2 (2026-12-25), the two risk-sized AMVI files only.** Properties margin is now 0.2% (was 1%).
The notes say that commission comes on top of the 1% risk, and estimate what this size would have lost on
the 2017-2018 gold data: roughly 40% of the account, about three quarters with the file's own commission.
With the default settings no trade changes on 15m gold. Titles end in `[Update 3.2]`. See [UPDATES.md](../UPDATES.md).

## What the switch does

Settings > last group, **"Fresh breaks (Update 3)"**:

- **Fresh breaks only** (off by default). Off: the same entries and exits as the previous version.
  On: a buy also needs its candle to go above the highest price reached since the last FlashGold
  signal, a sell below the lowest. The signal's level counts as reached; its own candle never counts.
  Buy and sell mean the signal before any Inverted setting. The three gold AMVI files are
  Inverted by default, so there a new high opens a short.
- **Break side**: "With the break" (above), or "Against the break" (a new low allows buys, a new
  high allows sells).

Stops, targets and trailing are never held back. A reversal is an entry, so holding one back can
leave the open trade running (AMVI, Danny, FlashGold v5, XPW v2.8). The status box shows a
"Fresh break" row while the switch is on.

## Per strategy

- **Triple RSI**: do not use it with the switch on. It buys pullbacks, which are not fresh breaks:
  0 to 2 trades in 34 months on 15m to 4h.
- **FlashGold Direction Strategy**: each entry trigger waits for the first break and enters there,
  once. The wait ends with the zone. Its exits stay on the original candles.
- **ApexForge, HRD, XPW v2.8 trailing, XPW v2.4**: a signal the switch holds back can still close
  an opposite trade. In the first three that follows the existing "blocked signal closes" setting.
- **XPW v2.4**: it had no FlashGold filter, so that block was added. It is off by default too.
- **GVLiveV2 and the Danny per-timeframe files**: the FlashGold direction filter is off by default;
  the fresh-break switch works without it.
- **AMVI and FlashGold Direction Strategy**: need the direction filter on, as before.
- **Charts slower than the filter (2h, 4h with the 1H filter)**: the whole candle in which the signal
  came counts towards the high / low, because the part after the signal can not be separated.

## Results: BTCUSDT futures, 2024-01-01 to 2026-11-11

Trades / average per trade after 0.05% fees per side (0.10% round trip). Default settings.
A Python copy of each strategy, not TradingView.

| Strategy | Chart | Switch off | With the break | Against the break |
|---|---|---|---|---|
| Danny Phantom FX | 15m | 2082 / -0.13% | 445 / -0.15% | 41 / -0.40% |
| Danny Phantom FX | 1h | 1183 / -0.11% | 214 / -0.18% | 47 / -0.20% |
| Danny Phantom FX | 4h | 318 / -0.20% | 20 / -0.52% | 8 / -0.04% |
| FlashGold Direction Strategy | 15m | 13266 / -0.11% | 8265 / -0.11% | 1832 / -0.10% |
| FlashGold Direction Strategy | 1h | 4484 / -0.12% | 2983 / -0.13% | 1460 / -0.13% |
| FlashGold Direction Strategy | 4h | 2056 / -0.13% | 830 / -0.14% | 524 / -0.23% |
| FlashGold v5 | 15m | 8144 / -0.06% | 5206 / -0.05% | 455 / -0.01% |
| FlashGold v5 | 1h | 0 | 0 | 0 |
| FlashGold v5 | 4h | 224 / -0.02% | 115 / -0.08% | 42 / -0.11% |
| GVLiveV2 | 15m | 2914 / -0.07% | 1979 / -0.08% | 825 / -0.11% |
| GVLiveV2 | 1h | 1004 / -0.10% | 399 / -0.12% | 258 / -0.20% |
| GVLiveV2 | 4h | 234 / -0.00% | 58 / +0.06% | 36 / -0.13% |
| HRD Divergence | 15m | 1353 / -0.09% | 500 / -0.10% | 30 / +0.09% |
| HRD Divergence | 1h | 376 / -0.07% | 161 / -0.05% | 17 / -0.39% |
| HRD Divergence | 4h | 71 / -0.28% | 18 / -0.10% | 8 / -1.09% |
| ApexForge | 15m | 757 / +0.00% | 633 / +0.02% | 57 / +0.07% |
| ApexForge | 1h | 99 / -0.39% | 96 / -0.43% | 20 / -0.55% |
| ApexForge | 4h | 9 / -2.97% | 5 / -4.06% | 2 / -3.85% |
| AMVI | 15m | 812 / -0.12% | 440 / -0.08% | 100 / -0.19% |
| AMVI | 1h | 545 / -0.04% | 310 / -0.02% | 147 / -0.17% |
| AMVI | 4h | 235 / -0.08% | 82 / +0.12% | 55 / -0.08% |
| Triple RSI | 15m | 253 / -0.03% | 0 | 1 / +0.01% |
| Triple RSI | 1h | 117 / -0.01% | 0 | 0 |
| Triple RSI | 4h | 37 / +0.08% | 1 / +0.98% | 0 |
| XPW v2.8 | 15m | 6351 / -0.09% | 2101 / -0.07% | 182 / -0.08% |
| XPW v2.8 | 1h | 2551 / -0.14% | 1126 / -0.09% | 413 / -0.19% |
| XPW v2.8 | 4h | 701 / -0.21% | 114 / -0.19% | 88 / +0.08% |

- Tested: 15m, 30m, 1h, 2h, 4h; normal and inverted; the direction filter on and off
  where it is off by default or optional, and all three Direction Strategy triggers. Of the 113 "With the break" cells
  with at least 30 trades, none passed even a basic check for being better than zero (t > 2). The cells
  share the same price history, so they are not 113 independent tests. On 4h a small edge could be missed.
- Prices inside a candle come from 5-minute bars. FlashGold v5 (a 30-point stop) is
  too tight to judge on that data. With a cruder inside-candle price path it looked like a clear
  winner; on 5-minute prices that disappeared. Expect the same trap in TradingView without Bar Magnifier.
- AMVI was tested from 2024-07-15 (its daily input needs the history). FlashGold v5 made no
  trades on 1h even with the switch off.
- **Not tested**: XPW v2.4 (no Python copy), the XPW v2.8 trailing build (its 2-dollar trail can
  not be judged on BTC with 5-minute data), the per-timeframe presets, and anything on gold (no
  gold data here).

## How to compare in TradingView

1. Paste a file into the Pine Editor, save, add to chart.
2. Properties: set commission to your real fee. Turn Bar Magnifier on if your plan has it.
3. Note the result with the switch off, turn it on, compare. The change in trade count matters as
   much as the profit: a better result on 20 trades means little.
