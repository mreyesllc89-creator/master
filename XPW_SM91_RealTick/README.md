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

The numbers below come from an earlier version of the calibrator that filled stops at the worst price of each minute, which
made results look worse than they were. Corrected runs are in progress.


Costs: BTC $10 spread, gold $0.15 spread, 0.01% commission per side, 0.25% risk. Chosen on 2021-23, checked on 2024, then
on 2025 to Nov 2026.

- `single_input_sweep.csv`: every signal, entry and exit input changed on its own (2,244 runs per market).
- `all_80000_combinations_2021_23.csv.gz`: 40,000 random combinations per market, 8 timeframes (5m to 1D).
- `best_1000_checked_on_later_years.csv`: the best 1,000 per market on the later years.

| | BTC | Gold token |
|---|---|---|
| Best 1,000 of 2021-23 | 1,000 | 1,000 |
| Also made money in 2024 | 520 | 650 |
| Of those with 15+ trades in 2024, still made money in 2025-26 | 205 of 507 | 197 of 635 |
| Their median profit factor in 2025-26 | 0.95 | 0.90 |

Gold prices before 2026 are from PAXG, a gold token. In 2021-24 it traded thinly and its price bounced, which made fast
"square" settings look excellent (profit factor 1.3 over thousands of trades). On the liquid gold contract in 2026 none of the
top 20 made money in April to September and one did in October and November.

So the same 40,000 combinations were run again on the liquid gold contract: chosen on January-July 2026, checked on
August-November. Of the best 1,000, 443 still made money, with a median profit factor of 0.95
(`gold_contract_best_1000_checked_later.csv`).

Not every possible combination was run; there are far too many. Sizing inputs were not calibrated: they scale a result up
or down but do not create an edge.
