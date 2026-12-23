# HRD gold paper test

**Paper or demo only. This setup is not shown to be profitable.** The test exists to find out.

[HRD_Gold_Paper_Test.pine](HRD_Gold_Paper_Test.pine) runs HRD on spot gold with the settings that did best on the 2h and 4h charts in the
[all-inputs search](../../Fresh_Breaks/simulations/all_inputs/README.md). They are written into the script and cannot be changed by accident.

| | 2h chart | 4h chart |
|---|---|---|
| Pivot strength | 8 | 5 |
| Divergence lookback | 60 candles | 30 candles |
| Divergences traded | hidden only | regular only |
| Stop | 1% | 1% |
| Target | 4% | none |
| Trailing stop | none | starts at +2%, follows 1% behind |
| Time exit | 100 candles | 100 candles |

Both also trade breakouts of the previous day, week and month range. Direction filter, fresh-break switch and hybrid exit are off.
Risk is 1% of the account per trade.

## Set it up in TradingView

Do this before 24 December 2026. If you start later, first set "Paper test starts" to the time you create the alert, once, and write it down.

1. Open `XAUUSD` from the broker you would trade with, on normal candles, on a **2h** chart. Set the chart's time zone to New York and check
   that candles start at 18:00, 20:00, 22:00 and so on (18:00, 22:00, 02:00 on 4h). If they do not, use a feed where they do.
2. Pine Editor: paste the whole script, save, Add to chart.
3. Settings > Properties: under Script execution tick only "On bar close". Leave Commission at 0.02%, or enter your own cost per side if it is
   higher. Tick Bar Magnifier if your plan has it. Leave everything else as it is.
4. Then create an alert on the strategy for order fills. The message fills itself in. The alert keeps a copy of the script and settings as they
   are now. Changing any of them needs a new alert, and that starts a new test.
5. Do the same on a second chart set to **4h**. The two charts are two separate tests.

If your plan makes alerts expire, renew them before the date. An expired alert looks just like a quiet market, so check weekly that both are
active, and save the alert log once a month. It is your live record.

The chart shows no trades before 24 December, and the box updates only when a candle closes. Reloading the page recalculates the box from
history, so small differences from the alerts are normal. On the first closed trade, check that the box's R is close to the Net P&L in the
List of trades divided by 1% of the entry value.

The strategy's own report is simulated. Nothing is sent to a broker or to TradingView's paper account.

### Copying trades to a demo account (optional)

- **Size:** `contracts` in the alert is ounces on most XAUUSD feeds, not lots: 28 means 0.28 of a 100 oz lot. Check your broker's contract size.
- **Reversals:** `contracts` then includes closing the old trade. Your account should end up holding what `position` and `position_size` say.
- **Stop:** place it at once. The entry alert's `comment` gives the stop as "loss exit" and the 2h target as "profit exit". On 4h, the trailing stop starts once price is
  2% in profit from the entry and follows 1% behind the best price.
- Each position is worth about 100% of the account, so use a separate demo account for each chart.

Compare the fills with [forward_check](../../forward_check/README.md).

## Rules, fixed before the start (24 December 2026)

Results are in R. 1R is the planned loss at the 1% stop. The box checks these for you, per chart.

| Closed trades | 2h | 4h |
|---|---|---|
| 10 | stop below -5.9R | stop below -4.7R |
| 20 | stop below -6.0R | stop below -4.5R |
| 30 | stop below -5.0R | stop below -3.5R |
| 40 | stop below -2.7R | stop below -1.7R |
| 60 | pass at +29.9R or more | pass at +23.0R or more |

- **Stop:** if the March to November 2026 results were the truth, the test would fall below each line about 1 time in 20, and below at least one
  of the four about 1 time in 8. A setup with no edge would be stopped a bit more than half the time.
- **Pass:** a setup with no edge would reach the pass line about 1 time in 20.
- **Longs must also be above zero at 60 trades.** In the past test nearly all of the profit came from shorts while gold fell 33%.
- **The script does not stop itself.** When the box says STOP, or at 60 trades, delete that chart's alert.
- **A pass is not proof.** It means the setup has earned a closer look before any real money.

Expect about 4 trades a month on each chart, so 60 trades takes **about 14 months**. Even if the past results were real, a chart would pass only
about 46% of the time on 2h and about 1 time in 3 on 4h.

The score includes commission but not overnight swap or slippage, so check it against the demo account before trusting a pass.

## What the past looked like

Spot gold, March to November 2026, 0.02% cost per side, Python copy of the strategy. These months were already used to notice this setup, so they are not proof.

| | 2h | 4h |
|---|---|---|
| Trades | 40 (13 long, 27 short) | 37 (18 long, 19 short) |
| Total | +20.7R | +15.2R |
| From longs / shorts | +5.6R / +15.2R | -0.5R / +15.7R |
| Profit factor, counted in R | 1.73 | 1.71 |
| 1 to 19 December 2026 | 3 trades, -3.1R | 1 trade, -1.2R |

## Checks

- **Not compiled or run in TradingView.** If it shows an error there, that needs fixing before the test starts.
- A separate Python rebuild, written from this script alone, made the same trades as the Python copy used in the search: all 77 on spot gold
  (March to November 2026) and all 329 on the gold token (January 2024 to November 2026).
- No trade opened before the start time in 142 trial start dates.
- To compare with the original HRD v1.03, set its Properties to margin 10% long and short, commission 0.02% and initial capital 100,000.
