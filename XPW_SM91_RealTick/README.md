# XPW_SM91 real tick EA (v2.00)

Same signals as `XPW_SM91_Strategy.mq5` v1.10, with the TradingView broker model removed. Entries, exits, trailing, size
and profit all come from the real MT5 account.

**It trades correctly. It is not profitable: no settings tested below made money reliably.** Use a demo account.

## What changed from v1.10

| v1.10 | v2.00 |
|---|---|
| Real orders sent only when a candle closes | Entries and exits checked on every tick |
| No stop loss at the broker by default | Stop loss and target on every order; the trailing stop is moved at the broker, too |
| Size from an imaginary $10,000 | Size from the account's equity and the symbol's tick value, never rounded up |
| Open trade forgotten after a restart | Open trade picked up again |
| Candles missed during a lost connection were skipped | Caught up, without opening late trades |
| Costs ignored when deciding | Trade skipped when spread + commission exceed 15% of the stop (`InpMaxCostPct`) |
| $1 trailing stop | Trail starts only once it covers the costs (`InpTrailCostMult`) |

New defaults: ATR exits (stop 3 x ATR, target 5R, trail 3 / 3), 0.25% risk. The old points presets still load, but nearly all
their trades are skipped as too expensive; the log says so.

The EA itself watches the "predict" stop entries, so MT5 must be running for new entries. If a trade closes while MT5 is
off, no loss reversal follows it. Use one chart per symbol, or a different `InpMagic` on each.

## Tested

`test/` runs the EA code against a small simulated broker on real ticks (Binance BTC and gold, Oct-Nov 2026) with spread,
delay, up to 30% rejected orders, a minimum stop distance and restarts every few hours. In every run: at most one open
position, never a position without a stop, profit equal to the broker's.

`XPW_SM91_RealTick.ex5` was compiled with MetaEditor: 0 errors, 0 warnings.

Not tested: MT5's own Strategy Tester, Vantage's prices.

## Trailing presets

`presets/` has four `.set` files. Load them in MT5 with Inputs > Load, on the chart and timeframe named in the file. Each sets
all 87 inputs and lists its results and the balance it needs. They were checked against the simulated broker, not loaded in
MT5. **Demo only**: only 3 of 28 finalists passed the later check, and `BTC_H8...FAILED` did not.

`calibration/trailing/`: about 111,000 trailing settings (ATR and dollar trails), run with the v2.00 EA's own rules.
`RULE.md` is the selection rule, written before the results; `finalists.txt` lists every finalist, failures included.

## Calibration

Costs: BTC $10 spread, gold $0.15 spread, 0.01% commission per side, 0.25% risk. Engine: `trailing/cal3.cpp`, with this EA's
own rules. BTC was chosen on 2021-23 and checked on 2024 and 2025 to Nov 2026; gold (liquid contract) was chosen on Jan-Jul 2026 and
checked on Aug-Nov 2026.

| Best 1,000 of 40,000 random combinations | BTC | Gold |
|---|---|---|
| Still made money in the last period | 468 | 503 |
| Median profit factor when chosen | 1.37 | 1.48 |
| Median profit factor in the last period | 0.98 | 1.01 |

- `all_80000_combinations.csv.gz`, `btc_best_1000_checked_later.csv`, `gold_contract_best_1000_checked_later.csv`
- `single_input_sweep.csv`: BTC, each input changed on its own. 164 of 1,479 ATR-exit settings with 30+ trades per period made
  money in all three periods, many of them near copies.
- `trailing/`: every trailing setting. In most setups a trail under 2 ATR did worse than no trailing.

These replace earlier files made with `cal.cpp`, which filled stops at the worst price of each minute and so showed worse results.
An earlier gold run on the PAXG token was dropped: its thin, bouncing price made fast settings look excellent when they were not.

The later periods had already been looked at once, so only data after November 2026, or a demo account, is a clean test. Not every
possible combination was run. Sizing inputs were not calibrated: they scale a result but do not create an edge.
