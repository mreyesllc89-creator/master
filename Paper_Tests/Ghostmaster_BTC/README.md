# Ghostmaster Bitcoin paper tests: AMVI 4h and HRD 2h

**Paper or demo only. Neither setup is shown to be profitable.** The tests exist to find out.

These are two of the setups that held up best in the [Ghostmaster simulations](../../Ghostmaster/simulations/README.md). They were picked from 308
after seeing the results, so expect them to do worse than their past. The settings are written into the scripts and cannot be changed by accident.

| | [AMVI 4h](AMVI_BTC_4h_Paper_Test.pine) | [HRD 2h](HRD_BTC_2h_Paper_Test.pine) |
|---|---|---|
| Buys or sells when | one of 7 AMVI readings (1m to 1D) crosses above 70 and at least 3 are above it | a divergence, or a break of the previous day / week / month range |
| Side | the one Ghostmaster allows | the signal's own side, only if Ghostmaster allows it |
| Stop | 1.5 ATR | 2% |
| Target | 3 ATR | 4% |
| Also closes | when average AMVI drops below 30, or on an entry the other way | after 5 candles, or on a signal the other way |

Every trade uses 10% of the account.

## Set it up in TradingView

Do this before 1 January 2027, 00:00 UTC. If you start later, first set "Paper test starts" to the time you create the alert, once, and write it down.

1. Open `BINANCE:BTCUSDT.P` (the perpetual future, **not** spot `BTCUSDT`; it is what was simulated) on normal candles: a **4h** chart for AMVI, a separate **2h** chart for HRD.
2. Pine Editor: paste the whole script, save, Add to chart. The box should say Chart: OK. For AMVI it should also say AMVI readings: 7 of 7;
   the script opens no trade without all seven.
3. Settings > Properties: under Script execution tick only "On bar close". Leave Commission at 0.05%, or enter your own cost per side if it is
   higher. Tick Bar Magnifier if your plan has it. Leave everything else as it is.
4. Create an alert on the strategy for order fills. The message fills itself in. The alert keeps a copy of the script and settings as they are
   now. Changing any of them needs a new alert, and that starts a new test.

If your plan makes alerts expire, renew them in time. An expired alert looks just like a quiet market, so check weekly that both are active,
and save the alert log once a month. It is your live record.

The charts show no trades before the start, and the box updates only when a candle closes. Reloading the page recalculates the box from history,
so small differences from the alerts are normal. The strategy report is simulated; nothing is sent to a broker or to TradingView's paper account.

## Rules, fixed before the start

Results add up each trade's % of its entry value, after commission. Each trade is 10% of the account, so +10% here is about +1% on the account.
The box checks these for you.

| AMVI 4h, closed trades | |
|---|---|
| 15 | stop below -9.5% |
| 30 | stop below -9.9% |
| 45 | stop below -9.0% |
| 60 | pass at +33.1% or more |

| HRD 2h, closed trades | |
|---|---|
| 20 | stop below -8.4% |
| 40 | stop below -9.8% |
| 60 | stop below -10.2% |
| 80 | stop below -9.9% |
| 100 | pass at +28.0% or more |

- **Stop:** if the past results were the truth, a test would still be stopped about 1 time in 10 (AMVI) or 1 in 8 (HRD). A setup with no edge
  would be stopped about 4 times in 10.
- **Pass:** a setup with no edge would pass about 1 time in 20. A setup as good as its past would pass only about 1 time in 3 (AMVI) or a bit
  more than 1 in 4 (HRD), so "not proven" does not mean useless.
- **The scripts do not stop themselves.** When a box says STOP, or at the last check, delete that chart's alert.
- **A pass is not proof.** It means the setup has earned a closer look before any real money.

Expect about 5 trades a month on AMVI and 7 to 8 on HRD, so each test takes **about 12 to 13 months**.

## What the past looked like

Binance Bitcoin perpetual future to 29 November 2026, 0.05% cost per side, Python copies of the strategies.

| | AMVI 4h (from July 2024) | HRD 2h (from January 2024) |
|---|---|---|
| Trades | 139 (60 long, 79 short) | 263 (142 long, 121 short) |
| Total | +59.2% | +48.3% |
| From longs / shorts | +18.4% / +40.8% | +19.7% / +28.6% |
| Profit factor | 1.56 | 1.33 |
| 2024 / 2025 / 2026 | +8.6% / +29.2% / +21.4% | +19.8% / +20.4% / +8.1% |

Not included: slippage and the funding payments of the perpetual future.

An earlier start date in TradingView will show far fewer AMVI trades than this, because TradingView loads only a limited amount of 1-minute history.

## What differs from the Ghostmaster files

- **AMVI reads 1m to 1h data the same way live and on past candles.** The original reads them differently live, so its live signals would not match
  its backtest. The paper test keeps the past-candle version, which is the one that was simulated.
- AMVI's seconds readings are off. They were not in the simulation because there was no seconds data.
- HRD's hybrid exit is left out. With a 5 candle time exit it never fired in the simulation.
- Trade size is a fixed 10% of the account in both.
- Commission is 0.05% per side, as simulated. The original AMVI has 0.04% plus 1 tick of slippage; the original HRD has none.

## Checks

- **Not compiled or run in TradingView.** If it shows an error there, that needs fixing before the test starts.
- A separate Python rebuild, written from these two scripts alone, made the same trades as the simulation: all 139 on AMVI and all 263 on HRD.
- No trade opened before the start in 100 trial start dates per script.
- The box's score equals the sum of the simulated results.
