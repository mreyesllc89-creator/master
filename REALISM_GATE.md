# The realism gate

A written procedure to follow every time a strategy is to go from a backtest
to a forward test, and from a forward test to money. It uses two tools of this
repository: [lookahead_check](lookahead_check/README.md) (is the backtest
honest?) and [forward_check](forward_check/README.md) (does live trading repeat
it?). Nothing in it needs programming: each step is a few TradingView
settings, an export, and one command whose report says what to do next.

## Why this exists

The backtests did not match live trading, and the reasons were in the
backtests, not in the market. TradingView's Properties let the script run
inside past candles on prices it invents (four assumed prices per candle), so
fills landed on exact highs and lows that no live order gets; values a stop
needed were set in one of those runs and thrown away, so stops were never
placed; and more than once an old file was still on the chart while a newer
one was being judged. Update 2 ([UPDATES.md](UPDATES.md), "Update 2") closed
the first two holes inside every strategy: orders go out only at the candle
close, the script stops with an error when a past candle is calculated twice,
and every strategy writes "Guard: ..." rows that
[lookahead_check](lookahead_check/README.md) reads from a chart export to
prove it. What Update 2 cannot do is make a forward test measurable. That is
this gate: an honest backtest, a written expectation before the test, a record
of what the strategy decided while live, a record of what the exchange did,
and one reconciliation that says where the two parted.

Be clear about the likely outcome before starting. The repository's own
calibration of every strategy on this data, 2,756,881 backtests
([CALIBRATION_SUMMARY.md](CALIBRATION_SUMMARY.md)), found **no setting that
survived**: three passed the selection rule and independent reviews refuted
all three. Expect most systems to fail this gate. Passing it is the exception,
and the gate is cheap compared with finding out with money.

## Step 1 - Make the backtest honest

Settings in TradingView, with the Update 2 file of the strategy on the chart
(the title ends with `[Update 2]` or a later number, such as `[Update 2.1]`):

| Where | Setting | Value |
| --- | --- | --- |
| Settings > Inputs, group "Live-safe guard (Update 2)" | "Send orders only at the candle close" | on |
| same group | "Stop if a past candle is calculated more than once" | on |
| Settings > Properties > Script execution (older: Recalculate) | "On bar close" | ticked |
| same | "On order fill" (older: "After order is filled") | **off**, except DannyPhantomFX and GVLiveV2, which keep it ticked (they recalculate after fills by design; the guard allows it) |
| same | "On history bar tick" / "On every tick" | off everywhere |
| Settings > Properties | Commission | **your exchange's taker fee per side**, in percent. Yours to fill in: Bitget futures ____ %, Binance futures ____ % - look up your own fee tier, not the headline number |
| Settings > Properties | Slippage | at least 2 ticks (the same figure `reconcile` later uses as its budget: `--slip-budget-ticks`, default 2) |
| Settings > Properties | Bar Magnifier (Bar detalization) | on, when your plan has it |
| Settings > Properties | Date range | long enough to hold at least two different market regimes (a trending stretch and a flat one, a rise and a fall) |
| Chart | Time frame | not below the strategy's design (a 1-minute chart under a strategy built for 15 minutes is a different strategy) |

Write down the chart's time zone (bottom of the chart) and the exact
Commission and Slippage you set: `reconcile` and `expect` ask for them
(`--backtest-tz`, `--backtest-fee-pct`).

Then export two things and run the detector:

1. The chart: layout menu (arrow next to the layout name, top right) >
   *Export chart data*, ISO time format. The Guard rows are in it.
2. The list of trades: Strategy Tester > *List of trades* > export (CSV or
   XLSX).

```
python3 lookahead_check/lookahead_check.py --chart chart.csv --trades trades.csv \
    --pine THE_STRATEGY.pine --slip-ticks <the Slippage you set> --out lookahead.md --json lookahead.json
```

**It must not FAIL.** What a FAIL means for the next steps:

- `GUARD_MULTI_CALC`: the strategy's own counter saw past candles calculated
  more than once. Properties are wrong (untick "On history bar tick" / "On
  order fill"), re-run the backtest, export again. Nothing from this backtest
  can be used.
- `FILLS_AT_EXTREMES` / `PROFIT_FROM_SUSPECT_FILLS`: many entries at the exact
  low or high, and the profit sits in them. The backtest ran on invented
  in-candle prices; live you cannot buy the low. Fix Properties, re-run; if
  it stays, the strategy's profit is not real and the gate ends here.
- `REPAINT_COMPARE`: values shown live changed after a reload. The script
  repaints; its backtest describes signals that did not exist when you could
  have acted on them. Fix the script before any forward test.
- `PINE_LOOKAHEAD_NO_OFFSET`: the code reads a higher-timeframe candle before
  it has finished. Same: fix the code first.

A WARN is a thing to look at, not a stop; the detector's README says what
each one means. A PASS means these checks found nothing, not that the
strategy is profitable.

## Step 2 - Know what to expect

Before the first live order, turn the honest backtest into numbers you can
be measured against:

```
python3 forward_check/forward_check.py expect --backtest trades.csv \
    --slippage-ticks 2 --tick <the symbol's tick> \
    --fee-pct <your taker fee per side> --backtest-fee-pct <the Commission you set> \
    --out expect.md --json expect.json
```

`--slippage-ticks 2` is the same budget as Properties Slippage above; use
your measured figure once `reconcile` has given you one. `--forward-days`
is 30 by default; `--forward-trades N` sets the horizon in trades instead.
The default 10000 resamples take a few seconds.

How to read the report:

- **The band** ("What to expect in the next N trades"): if the backtest is
  right, 9 forward tests in 10 end with a total P&L between the p5 and the
  p95 columns; the median is the typical result. The same table gives the
  max drawdown, the lowest point of the path, the win rate and the longest
  losing streak you should be ready for. When a haircut was asked for, a
  second table shows the raw figures at the backtest's own costs: the
  distance between the two tables is what slippage and fees cost.
- **The tripwire**: for a quarter, a half, three quarters and the whole of N,
  the cumulative P&L below which the backtest is no longer describing live
  (1 false alarm in 20 when you check once; checking often raises that).
  Write these four numbers down; they are the exit rule of the forward test.
  The ruin line is how low the path may dip if everything is as the backtest
  says: a live path below it is outside what the backtest predicts.
- **Minimum trades**: how many trades until a positive result means more
  than luck (the first number of trades at which the chance of a loss falls
  to 5% or less and stays there), and how many days that is at the
  backtest's trade rate. This is the length of the forward test. "Never
  within 5000" means the edge is too small to prove by testing; a forward
  test of that setting answers nothing.

The decision rule, from the verdict line:

| Verdict | Means | Do |
| --- | --- | --- |
| `NO EDGE` (exit 2) | the expectancy is not positive, raw or after the haircut (the report names which) | stop here. A forward test cannot make a losing system win; change the strategy or the setting, or lower the costs, and run `expect` again |
| `WEAK` (exit 1) | an edge, but fragile: fewer than 100 trades, more than 500 trades needed, the profit in a few trades, or the haircut eats most of it (the verdict line lists the warnings) | testnet only, never money; fix what the warnings name (longer date range, two regimes, look at the best trades on the chart) |
| `USABLE` (exit 0) | positive expectancy and no warning | testnet first, then the smallest size the exchange allows, and only to the horizon and tripwire written down above |

`expect` is only as good as its input: it assumes the next trades look like
the backtest's, that the backtest passed Step 1, and that the costs are as
you gave them. It is the floor of the uncertainty, not the ceiling.

## Step 3 - Capture the live decisions

The forward test needs a record of what the strategy decided while it was
live, independent of the exchange. Two ways; A is better.

**Option A - the webhook log (needs a server).** A small always-on machine
(the cheapest virtual server will do) runs
`forward_check/webhook_log.py`; TradingView posts every order fill of the
live strategy to it; the script appends one line per alert to a file. Steps,
with the full text of each in [forward_check/README.md](forward_check/README.md)
("Capturing the live decisions"):

1. Copy the repository to the server. Make the secret **on the server**:
   `python3 -c "import secrets; print(secrets.token_urlsafe(24))"`. Never
   paste it into a chat or a message.
2. Run the logger on port 80 as root under systemd (the unit file is in the
   README), or behind caddy / nginx on 443. TradingView posts only to ports
   80 and 443. Open the port in the firewall.
3. In TradingView, create an alert on the strategy: condition the strategy
   with *Order fills and alert() function calls*; Notifications > Webhook URL
   = `http://SERVER/tv/SECRET`; Message = the one line of
   [forward_check/alert_message.json](forward_check/alert_message.json),
   exactly; Expiration open-ended where the plan allows (otherwise write the
   expiry date into the checklist: an expired alert looks like a strategy
   that stopped deciding).
4. Check once: the journal shows `listening on ...`, and the first live order
   fill writes a line into the file.

**Option B - the Guard rows only (no server).** Leave the chart with the
Update 2 strategy open and live for the whole window and, **at the end of
the window and before any reload**, export the chart data. The live candles
carry `Guard: calculated live (1 = yes)` = 1 and the Guard entry / exit price
and position-size rows; `reconcile --chart` reads the live decisions from
them. Limits: candle precision only (no latency), a reload or a closed tab
loses every live candle, a changed setting restarts the live part, GVLiveV2
writes no Guard rows at all (plot limit), and the AMVI variants with fewer
rows give incomplete decisions (the README lists them).

**The exchange.** Testnet, or the smallest size the exchange allows. Trade
the **same symbol on the same exchange as the chart's data feed**: a
`BITGET:BTCUSDT.P` chart traded on Binance is already a feed mismatch. What a
mismatch does to the reconciliation: the two exchanges print different prices
on every candle, so the strategy on the chart's feed decides on candles the
traded exchange never had (decisions the backtest does not show, and backtest
orders nobody sent), and the "slippage" measured is mostly the price
difference between the two venues, not your execution. If a mismatch cannot
be avoided, say so in the checklist and read `FWD_DECISIONS` and
`FWD_SLIPPAGE` as "feed plus execution", never as execution alone.

Write down, before the first order: the window's start (UTC), the symbol and
exchange, the size, the fee tier, where the webhook log is, the tripwire
numbers and the minimum trades from Step 2.

## Step 4 - Run until N trades, not until a date

The test is over when the number of trades from Step 2 is reached, not on a
calendar date. A quiet month proves nothing either way.

Every week:

1. Export the exchange's fill history for the whole window so far (Binance
   Futures: Orders > Trade History > export; Bitget: the order / fill history
   export). Keep every export; the newest one covers everything.
2. Run `reconcile` as in Step 5 on the whole window, not only the last week.
   `reconcile` says `EARLY` until 20 orders have been matched to fills (the
   tool's fixed sample floor, `FWD_SAMPLE`); before that, read the findings
   but do not act on the verdict.
3. **The tripwire check.** Count the closed live trades so far (k) and take
   the cumulative live P&L from the P&L table of the report (or from the
   exchange). Compare it with the tripwire at that k: the four written-down
   points, or the full curve in `expect.json` under `tripwire.curve`. Below
   the tripwire: stop the test and go to Step 5 to see why - the backtest is
   not describing live. Below the ruin line at any time: the same, at once.

Do not change a setting during the window. If something must change (the
exchange's minimum size, a broken alert), note the time: `--window` lets you
reconcile the two halves separately.

## Step 5 - Reconcile and decide

The command, with every input:

```
python3 forward_check/forward_check.py reconcile \
    --backtest trades_after_window.csv \        # Strategy Tester list of trades, exported AFTER the window, same chart and settings
    --live-log tv_webhooks.jsonl \              # option A; or --chart chart_end_of_window.csv for option B (both allowed)
    --fills exchange_fills.csv \                # the exchange's fill history
    --backtest-fee-pct <the Commission you set> \
    --full-backtest trades_full.csv \           # the full backtest: re-estimated with the measured slippage and fees
    --out reconcile.md --json reconcile.json
```

Add when needed: `--backtest-tz` (the chart's zone, when the automatic
search is not sure), `--fills-tz` (when the fills file's times are not UTC),
`--symbol` (several instruments in one file), `--fee-pct` (when the fills
file has no fee column), `--fills-map` (unusual headers), `--tf`, `--tick`,
`--window`. The first finding, `FWD_INPUTS`, shows how every file was read;
check it before anything else.

**Reading the verdict line:**

- `TRACKS`: in what was measured, the live window behaved like the backtest.
  Keep going to the horizon; compare the live P&L with the tripwire at the
  same trade count. `TRACKS with warnings: ...` names what is WARN
  (decisions, execution or P&L): read that finding.
- `EARLY: ...`: fewer than 20 matched orders. Wait; the percentiles mean
  little yet.
- `DIVERGES: ...`: at least one FAIL, and the verdict names the cause(s):
  `decisions`, `execution`, `fills no decision explains`, `P&L (biggest
  cause: ...)`. Stop sizing up until the cause is fixed and a new window
  tracks.

**Reading the P&L table.** The first table: the backtest's net P&L for the
trades it closed in the window, the account's realized P&L (gross, fees,
net), and the gap. The second table splits the gap into slippage, fees beyond
the backtest's assumption, decisions not executed, a trade still open live at
the window's end, a trade open at the window's end in both views (its entry
fee and slippage are paid, its result is in neither P&L yet), fills no
decision explains, and the residual, each with
its share of the gap. The biggest row is the thing to fix first. A large
residual with a "live size over backtest size" far from 1 means the sizes
differ: compare in percent or trade the backtest's size.

**The decision table (cause > action):**

| Finding / cause | What it means | Action |
| --- | --- | --- |
| `FWD_DECISIONS` WARN or FAIL (DIVERGES: decisions) | the live script did not decide what the recalculated backtest shows: repaint, calculation inside the candle, a different feed, an alert created later than the window, a changed setting | run `lookahead_check` with `--pine` on the chart export; check the alert was made from the Update 2 file with the backtest's settings; check the feed (Step 3); if the finding says the decisions sit one bar off at the same price, run again with the `--fill-mode` it names. No size increase until a new window is INFO |
| `FWD_EXECUTION` WARN or FAIL (DIVERGES: execution) | decisions that never became a fill: webhook not delivered, bridge down, minimum order size, margin, reduce-only rejection | fix the plumbing (the webhook log shows whether the alert arrived; the exchange's log shows the rejection). The strategy is not judged yet |
| `FWD_SLIPPAGE` WARN or FAIL (DIVERGES: execution) | fills land worse than the budget (`--slip-budget-ticks`, default 2): market orders on a thin book, stops in fast moves, latency | run `expect` on the full backtest with the measured `--slippage-ticks` (the report prints the exact command, and `--full-backtest` does it for you); NO EDGE there ends the test. Otherwise a higher time frame, limit orders, a quieter instrument |
| `FWD_LATENCY` WARN | alert-to-fill time above half a bar: fills far from the decided price | a bridge closer to the exchange, a faster webhook path; on fast charts consider a slower one |
| `FWD_UNEXPLAINED_FILLS` WARN or FAIL (DIVERGES: fills no decision explains) | fills nobody decided: manual trades, another strategy or alert on the account, an alert that fired twice | a separate account or sub-account for the test; one alert per strategy; check the webhook log for duplicates |
| `FWD_FEES` WARN | you pay more than the backtest's Commission assumed (or the backtest assumed none) | set Commission in Properties to the rate paid, re-run the backtest and `expect`; the edge may not survive |
| `FWD_PNL` WARN or FAIL (DIVERGES: P&L) | the account's P&L is far from the backtest's; the biggest row is named | fix that row's cause first (rows above); residual: sizes, partial exits, funding, an open position; "fees unknown": give `--fee-pct` or `--backtest-fee-pct` and run again |
| `FWD_SAMPLE` below 20 (EARLY) | too few matched orders | keep running |
| `TRACKS` at the horizon, P&L above the tripwire | the backtest described live for N trades | the smallest real size, a new window, the same procedure; never a jump in size |
| live P&L below the tripwire while `TRACKS` | the decisions and fills match, the P&L does not: the backtest's edge is not there live (regime, or luck in the backtest) | stop; run `expect` with the measured costs; extend the backtest's range; treat the setting as unproven |

## What no test closes

- **Regime change.** `expect` draws from the backtest's own trades; a market
  that behaves differently is outside the band, and `reconcile` only says
  whether live matched the backtest over the window it was given.
- **Size and liquidity.** A testnet or a minimum size never meets the order
  book your real size would. Slippage measured at 0.01 contracts says little
  about 1 contract.
- **Funding payments** of perpetual contracts, liquidation fees, and the
  exchange's maintenance: in no input the tools read. Add them from the
  exchange statement.
- **Exchange outages and TradingView alert delays.** An alert that arrives
  late is inside the latency number; one that never fires is a decision the
  log never saw and the backtest shows.
- **Data-feed differences** between the chart's exchange and the traded
  exchange (Step 3).
- **Whether the edge exists at all.** The calibration of every strategy in
  this repository on two years of BTC and eighteen months of gold
  ([CALIBRATION_SUMMARY.md](CALIBRATION_SUMMARY.md)) found no setting that
  survived, and its selection rule still passed 2% to 19% of settings per
  cell on data with no edge in it. A setting that passes this gate on a
  testnet has cleared a lower bar than that. Expect most systems to fail the
  gate; passing it is the exception; the gate costs a server and a few weeks,
  which is cheap next to the alternative.

Nothing in this gate was run in TradingView while it was written; the
settings and the alert steps follow TradingView's documentation and the
repository's own findings. If TradingView shows different wording, look for
the closest; if it rejects the alert message, send the message over.

## Checklist

Copy this into your notes for every strategy and setting; tick as you go.

**Step 1 - honest backtest**
- [ ] Update 2 file on the chart (title ends with `[Update 2]` or a later number, such as `[Update 2.1]`); both switches of "Live-safe guard (Update 2)" on
- [ ] Properties > Script execution: only "On bar close" (DannyPhantomFX / GVLiveV2: plus "On order fill"); "On history bar tick" off
- [ ] Commission = my taker fee per side: ____ % (exchange ____, tier ____)
- [ ] Slippage = ____ ticks (at least 2 = `--slip-budget-ticks` default)
- [ ] Bar Magnifier on (if the plan has it); date range covers two regimes; chart time frame not below the design
- [ ] Chart's time zone written down: ____
- [ ] Chart export (ISO) and list of trades exported
- [ ] `lookahead_check --chart --trades --pine --slip-ticks` run: no FAIL (verdict ____)

**Step 2 - expectation**
- [ ] `expect` run with `--slippage-ticks`, `--tick`, `--fee-pct`, `--backtest-fee-pct`: verdict ____ (NO EDGE = stop)
- [ ] Horizon N = ____ trades; minimum trades = ____ (about ____ days)
- [ ] Tripwire written down: after ____ trades below ____; ____ / ____; ____ / ____; ____ / ____. Ruin line ____
- [ ] Band for N trades: total between ____ and ____, max drawdown up to ____ (p95), longest losing streak up to ____ (p95)

**Step 3 - capture**
- [ ] Option A: server up, secret made on the server (never pasted anywhere), logger running under systemd, port open, first line seen in the log
- [ ] Alert created: strategy, "Order fills and alert() function calls", webhook URL, the template pasted unchanged, expiration ____
- [ ] Option B instead: chart left open and live; export planned at the end of the window before any reload
- [ ] Exchange ____, symbol ____, same as the chart's feed (yes / no - if no, noted as a feed mismatch); testnet or smallest size ____
- [ ] Window start (UTC) ____

**Step 4 - running**
- [ ] Weekly: fills exported for the whole window; `reconcile` run; `EARLY` until 20 matched orders
- [ ] Weekly: live cumulative P&L at k = ____ trades compared with the tripwire at k: above / below
- [ ] No setting changed during the window (or the change time noted: ____)

**Step 5 - decision**
- [ ] List of trades exported AFTER the window, same chart and settings
- [ ] `reconcile --backtest --live-log/--chart --fills --backtest-fee-pct --full-backtest` run; `FWD_INPUTS` checked (columns, tick, time frame, fill mode, clocks)
- [ ] Verdict ____; FAIL causes ____; biggest P&L row ____
- [ ] Re-estimate with the measured costs (end of the report): verdict ____
- [ ] Decision: stop / fix ____ and run a new window / smallest real size with the same procedure
