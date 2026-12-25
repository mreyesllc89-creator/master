# A wide search for better inputs (25 December 2026)

The ten best presets (`BEST10.md`) came from 1,600 random settings on the one-hour chart with one fixed exit. This search opens nearly every input of the EA, all 14 trailing systems included, on six charts.
**Sections 1 to 4 were written and committed before any result was looked at.** The ten stay as they are, whatever comes out here.

R is the amount one trade risks. PF (profit factor) is money won per 1.00 lost; this repository asks for 1.3. All results are after costs.

## 1. What is searched

5,000 random settings on each of six charts, 30,000 in all, the same ones on every market (`wide.py`, `draw()`). Every value below is drawn at random; "often" means drawn more often than the others.

| Part | Inputs of the EA | Values |
|---|---|---|
| Chart | `TriggerTimeframe` | M30, H1, H2, H3, H4, H6 |
| Big hump | `BigHumpMultiplier`, `BigHumpHistory`, `BigHumpMinBars` | 1 to 3; 10, 20, 40; 3, 5, 8, 12 |
| MACD, Stochastic | `MACD_Fast`/`MACD_Slow`, `RequireStochLevel`, `Stoch_K`, `StochLow`/`StochHigh` | 12/26, 8/17, 10/22, 16/35; on, off; 5, 7, 10, 14; 20/80, 25/75, 15/85 |
| Pullback and trend | `PullbackMinBars`, `PullbackMaxRatio`, `SkipBigPullback`, `TrendBreakRatio`, `MaxSignalsPerBigHump`, `TrendMaxBars` | 1 to 6; 0.25 to 1.5; on (often), off; 0.6 to 99; 1, 2, 3, 99; 40 to 100,000 |
| Trend filter | `UseHTFFilter`, `HTF_Timeframe`, `HTF_EMA_Period` | off, the next higher chart (H4, H6 or D1), one above it (D1 or W1); 20, 50, 100, 200 (weekly 20, 50) |
| Stochastic turn | `UseStochTurnFilter`, `StochTurnBars` | off (often), 3, 5, 10 bars |
| Direction, hours | `TradeDirection`, `UseTradingHours` | both (often), buys only, sells only; all day (often), 07:00 to 20:00, 12:00 to 20:00 server time |
| Stop | `SL_Buffer_Points`, `MinSL_Points` | 0.05 to 0.3 and 0.1 to 1 times the usual size of a bar (ATR), as a share of the price |
| Target | `TP_Mode`, `TP_RR`, `TP_Anticipation`, `MinRewardRisk` | none (often), 1.5R, 2R, 3R, 5R, the previous hump (often) |
| Trailing | `TrailMode`, `TrailStartR`, `TrailDistanceR`, `TrailParam` | none or one of the 14 systems with their start, distance and period; RISK, the EA's own, often. The higher-candle system only on M30, H1 and H2: the EA refuses it on the others |
| Time | `MaxHoldMinutes`, `CloseBeforeWeekend` | no limit (often), 12, 24, 48, 96 bars; off (often), on (Friday 23:00) |

Not searched: the news filter (no news history), `CloseAtEndOfDay` (it would cut nearly every trade on these charts) and charts slower than H6 (one or two trades a year). Charts faster than M30 were searched before and lost to costs.
The widest stop is 4.9% of the price up to H2 and 9.8% above. "No target" is a target of 20R (10R above H2), so that a sell's target stays above zero.

Rules and costs are those of `BEST10.md`, section 1: what is tested is what the EA does with the preset, one position at a time, minute by minute, the worse order inside a minute first. Bitcoin costs 2.86 hundredths of a percent a
trade and 20% a year overnight, gold 3 hundredths and 6%. The usual size of a bar is the middle value of 2023 to 2025 in every year, so the size of the distances (not which setting is picked) knows a little about later years.

**The new simulation was checked before the search**, on years before 2026: against the simulation of the ten (1,414,576 trades of the 1,600 settings, all identical), against the older simulation of all trailing systems
(60,698 trades, all identical) and against a slow second program written from the EA's rules, with costs, holding time and weekend close (4,811 trades, all identical).

## 2. How settings are picked

Only prices before 1 January 2026 are read. A setting counts if it made at least 6 trades a year and 30 in all. The rule is the one of the ten: a setting's own record (average trade divided by its uncertainty) and the record of
similar settings (how much each of its input values helped over all settings) are ranked, and the places are added. The five best of each market are taken; one that shares more than half of its trades with a better one (same
direction, opened in the same four hours) is skipped.

Four ways are compared:

1. **As the ten**: the 1,600 one-hour settings with the fixed exit.
2. **One-hour chart, all inputs.**
3. **All charts, all inputs.**
4. **All charts, all inputs, related markets**: as 3, and the same two places are also taken from the setting's trades on related markets: Ethereum, BNB, XRP and Solana for Bitcoin; silver, oil, EURUSD, GBPUSD, USDJPY and the
   Nasdaq, S&P 500 and DAX for gold.

## 3. Which way is used

Each way is tried year by year: at the start of each year (Bitcoin 2020 to 2025, gold 2011 to 2025) it picks with what was known then, and its picks are looked at in that year. The measure is the **ratio**: the average month divided
by the usual swing of a month, per year. It is fair to settings that trade often and to settings that trade rarely. It is taken for the five picks and, because five settings are few, also for the 50 best-placed settings.

A new way replaces the old one only if it is better **with the five and with the 50**, on the average of Bitcoin and gold. If several are, the one with the best 50 is used. If none is, no new presets are made and the answer is that
nothing better was found.

Two things to keep in mind. The old way has a head start: its exit was chosen in tests that already knew these years. And the ratio of a way is uncertain by about 0.4 on Bitcoin's six years and 0.3 on gold's fifteen, so a small
lead means little.

## 4. 2026: one look

The way that is used then picks five settings for each market from everything before 2026. They are committed first. After that 2026 is opened once for them: minute by minute, then on finer prices (one-second prices for Bitcoin,
ticks for gold). Shown next to them: the average of all settings in 2026 and the ten.

Preset files are made for a market only if its five picks together end 2026 above zero after costs, also on the finer prices. 2026 is not used to choose between these picks and the ten, or to drop single picks: that would be tuning
on 2026. One year is not proof, and nothing here has run in MetaTrader.
