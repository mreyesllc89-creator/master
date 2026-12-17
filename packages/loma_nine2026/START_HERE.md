# Loma EA v1.35: the nine forward-tested combinations, start here

`XAUUSD_Loma_TrendPullback.mq5` v1.35 (the same file as in the other Loma zips) with 32 presets: every setup of the first nine combinations of the 2026 results page, from BTC M2 ATR at entry to BTC M2 Parabolic SAR, the combinations that were forward-tested on 14 Nov – 15 Dec 2026. 28 presets are for BTCUSD and 4 for XAUUSD (gold). **The file names say BTC or Gold: do not load BTC presets on gold or gold presets on BTC.**

> **One month of new data is not proof. Strategy Tester and demo first.**
> - Two choices came before the test: each setup was picked on 1 Jan 2025 – 15 May 2026, and the nine combinations were picked out on their results in 16 May – 13 Nov 2026. The forward test is the month after, 14 Nov – 15 Dec 2026: new data that played no part in any choice, but only one month.
> - BTC fell 35% in that month (68,409 to 44,306 USD) and gold 4.8%. At realistic costs the 183 sells made +45.4R (PF 2.01) and the 60 buys -2.0R (PF 0.91): a month that moves differently may not repeat this.
> - At a 20 USD spread the 70 BTC trades entered on weekends made +37.4R (PF 3.34) and the 141 on weekdays +0.0R (PF 1.00). On 16 May – 13 Nov 2026 it was the other way round (weekdays 1.50, weekends 1.14). The prices are Binance's; your broker's weekend BTC prices and spreads may differ.
> - At realistic costs, resampling the month's 31 days with trades gives a profit factor from 1.13 to 2.21 (90% of resamples); without the three best days it is 1.23. Many presets enter at the same moment: the 243 trades came from 150 distinct entries (same symbol, time and direction). In 42 of them several presets entered together (135 trades): every one won in 17, every one lost in 10, and the results were mixed in 15. These shared entries made +46.7R; the 108 entries of a single preset made -3.3R.
> - On the earlier data, which played no part in any choice, none of the nine held there (held = profit factor 1.3 or more in every earlier period). On the tick replay all 8 BTC combinations lost money in 2023 and 3 in 2024, and the gold combination lost money from 15 Jul to 31 Dec 2024 (PF 0.58; table below).
> - The BTC spread (20 USD) and the overnight charges (20% a year on BTC, 6% on gold) are assumptions: VT's own figures were not found. Check BTCUSD and XAUUSD in MT5's symbol specification (spread, swap, commission, contract size, minimum lot, stops level). The new month's BTC profit came from weekend entries (above), so also check that your broker quotes BTCUSD on Saturday and Sunday, with a spread no wider than the presets' $30 limit.
> - The presets assume a broker server clock of New York + 7 h (VT Markets). On another clock see *Server time* below.
> - These 32 presets are the same setups as `Loma_T15` presets of the BTC and gold zips (15 of them also as `Loma_BT` presets of the best-trailing zip), with other magic numbers. Run one copy of each setup, or every trade is taken twice.
> - The EA v1.35 has not been compiled or run in MetaTrader yet: its trailing systems were checked only in a simulated terminal. If the compiler reports anything, send the log.

## The nine in the forward month

Tick replay of every setup with the EA's rules on new data, 14 Nov – 15 Dec 2026 (BTC: Binance one-second prices; gold: Dukascopy ticks). Together at realistic costs: 243 trades, profit factor 1.63, net +43.3R (R = the amount risked on one trade). 7 of the 9 made money; BTC M5 SMA and BTC M3 candle lows / highs did not.

| Row | Combination | Presets | Trades | PF realistic | Net R realistic | PF base costs | PF stressed | PF wide spread | 16 May – 13 Nov (the months the nine were picked on): PF base costs (trades) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | BTC M2 ATR at entry | 3 | 16 | no losses | +6.1 | no losses | no losses | 5.28 | 1.97 (121) |
| 2 | BTC M10 EMA | 2 | 18 | 1.85 | +4.0 | 1.89 | 2.04 | 3.20 | 1.90 (102) |
| 3 | BTC M5 candle lows / highs | 3 | 28 | 1.18 | +1.8 | 1.52 | 1.32 | 1.16 | 1.81 (156) |
| 4 | BTC M5 higher-timeframe candle | 4 | 30 | 1.98 | +10.8 | 2.12 | 1.90 | 1.93 | 1.69 (166) |
| 5 | Gold M10 ATR at entry | 4 | 32 | 1.59 | +5.9 | 1.60 | 1.72 | 1.45 | 1.57 (203) |
| 6 | BTC M10 swing pivots | 4 | 39 | 3.97 | +15.9 | 4.21 | 4.61 | 3.79 | 1.49 (129) |
| 7 | BTC M5 SMA | 6 | 36 | 0.98 | -0.2 | 1.07 | 1.21 | 0.87 | 1.44 (205) |
| 8 | BTC M3 candle lows / highs | 3 | 27 | 0.84 | -1.5 | 0.90 | 0.88 | 0.81 | 1.41 (140) |
| 9 | BTC M2 Parabolic SAR | 3 | 17 | 1.06 | +0.4 | 1.11 | 0.68 | 0.74 | 1.37 (109) |
| | **All nine** | **32** | **243** | **1.63** | **+43.3** | **1.77** | **1.69** | **1.57** | **1.58 (1331)** |

- **Realistic:** BTC at a 20 USD spread with an assumed overnight charge of 20% a year on the position's value, both sides, every night held; gold at VT's costs (VT's 0.15 USD spread scaled by Dukascopy's own spread, 0.60 USD commission per ounce) with an assumed 6% a year, three nights on Wednesdays. Few positions were open at a server midnight (0 BTC trades and 2 of the 32 gold trades in the new month), so the overnight-charge assumption barely changes these figures.
- **Base costs:** BTC at a 10 USD spread, gold at VT's costs without overnight charges: the costs of the 2026 results page.
- **Stressed:** BTC at a 20 USD spread, every entry one minute late, 3 USD worse fills and 2 USD commission per BTC; gold one minute late, 0.10 USD worse fills and 0.67 USD commission per ounce. In the new month the one-minute delay happened to help (all nine: stressed PF 1.69 against 1.63 realistic). On 16 May – 13 Nov 2026 the stressed PF was 1.29, against 1.42 realistic and 1.58 at the base costs.
- **Wide spread:** BTC at a 30 USD spread; gold at Dukascopy's own spreads, where the gold presets' $0.60 spread limit skips more entries (see *Gold* below).
- Each cost case has its own trades: a late entry or a wider spread can remove a trade or let in another (row 5 wide spread: 31 trades; row 9 stressed: 16 trades; all nine stressed: 242 trades; all nine wide spread: 242 trades). The counts are in `NINE_COMBINATIONS.csv`.
- *no losses* = no losing trade in the month. Each preset's own figures are in its header and in `NINE_PRESETS.csv`.

Earlier data, before the months the setups and the nine were picked on: tick replay at the base costs, as on the 2026 results page. The study's one-minute backtest of the same trades gave similar or slightly higher figures (gold's study figure, PF 0.70, is at FTMO spreads without commission) and the same conclusion: none held.

| Row | Combination | Earlier data (tick replay at the base costs) |
|---|---|---|
| 1 | BTC M2 ATR at entry | 2024: PF 1.05 (214 trades); 2023 (from 15 Jan): PF 0.56 (187 trades) |
| 2 | BTC M10 EMA | 2024: PF 1.02 (156 trades); 2023 (from 15 Jan): PF 0.96 (201 trades) |
| 3 | BTC M5 candle lows / highs | 2024: PF 0.97 (306 trades); 2023 (from 15 Jan): PF 0.90 (320 trades) |
| 4 | BTC M5 higher-timeframe candle | 2024: PF 1.12 (321 trades); 2023 (from 15 Jan): PF 0.70 (337 trades) |
| 5 | Gold M10 ATR at entry | 15 Jul – 31 Dec 2024: PF 0.58 (154 trades) |
| 6 | BTC M10 swing pivots | 2024: PF 1.08 (283 trades); 2023 (from 15 Jan): PF 0.72 (269 trades) |
| 7 | BTC M5 SMA | 2024: PF 1.07 (462 trades); 2023 (from 15 Jan): PF 0.70 (425 trades) |
| 8 | BTC M3 candle lows / highs | 2024: PF 0.82 (271 trades); 2023 (from 15 Jan): PF 0.84 (242 trades) |
| 9 | BTC M2 Parabolic SAR | 2024: PF 0.74 (227 trades); 2023 (from 15 Jan): PF 0.67 (204 trades) |

## One account running all 32

A simulated $10,000 hedging account with every preset as its own EA, sized as the EA sizes trades (lots from the equity and `RiskPercent`, cut to fit 95% of the free margin, skipped under 0.01 lot), at realistic costs, BTC and gold at leverage 1:100, 1 BTC per lot (assumed) and 1 ounce of gold per lot (VT's XAUUSD-ECNc, as you reported it). Check the contract sizes, minimum lots and leverage in MT5's symbol specification.

| Period | Risk per preset | End balance | Return | Biggest equity drop | Trades | Skipped |
|---|---|---|---|---|---|---|
| 14 Nov – 15 Dec 2026 (the new month) | 0.5% | $12,245 | +22.4% | 4.4% | 243 | 0 |
| 14 Nov – 15 Dec 2026 (the new month) | 0.1% | $10,422 | +4.2% | 0.85% | 225 | 18 |
| 16 May – 15 Dec 2026 (mostly the months the nine were picked on) | 0.5% | $27,532 | +175.3% | 11.3% | 1573 | 0 |
| 16 May – 15 Dec 2026 (mostly the months the nine were picked on) | 0.1% | $12,111 | +21.1% | 2.2% | 1547 | 26 |

- The 16 May – 15 Dec rows are mostly the months the nine were picked on: they are flattered by that choice and are not an estimate of future returns. Figures with skipped trades are approximate: a live preset could take a later signal instead.
- At leverage 1:2 on BTC and 1:20 on gold (the EU and Australian retail limits) the new month at 0.5% made +12.9%: the margin limit skipped 35 trades and cut the size of 38 others. From 16 May it made +69.4% instead of +175.3% (302 skipped, 464 cut), and the margin level, measured at each entry, fell to 100%, where brokers usually call margin.
- At leverage 1:20 on BTC (gold at 1:100) the returns were almost the same as at 1:100 (+175.3% from 16 May, +22.4% in the new month), but from 16 May the margin level, measured at each entry, fell to 101% (2 trades cut to fit the margin). In the new month its lowest was 151%.
- At 0.1% risk, 18 BTC trades were skipped in the new month (26 from 16 May). A trade is skipped when 0.01 lot risks more than `RiskPercent` of the equity: at 0.1% of about $10,000 that is a stop wider than about $1,000 per BTC. Since 16 May the widest BTC stop was $2,170 per BTC, so taking every BTC trade needs about $4,341 of equity at 0.5% and $21,705 at 0.1%.
- On a broker where a gold lot is 100 ounces (0.01 lot = 1 ounce), 0.01 lot risks the whole stop in dollars, plus the commission once `CommissionPerLot` is set: gold stops were $7.88 to $36.69 per ounce in the new month (median $15.08). At 0.1% of about $10,000 ($10) a trade is skipped when its stop is over $9.40 with $0.60 commission per ounce (over $10 without): 28 (27) of the 32 gold trades in the new month and 205 (199) of 235 from 16 May. At 0.5% ($50): none in the new month and 2 from 16 May.
- The most positions open at once were 11 in the new month (at most 11 on BTC and 4 on gold, not at the same time) and 13 from 16 May: with `RiskPercent=0.5` that is up to 5.5% and 6.5% of the account at risk at once if every stop fills at its price. All 32 presets could hold 16% at once. At 1:100 the open positions reached about 13 times the equity in value in the new month (20 times from 16 May): a price gap through the stops costs more than the risk.

## Test before trading live

1. **Strategy Tester** (after the install steps at the end): "Every tick based on real ticks" on your broker's symbol, 14 Nov – 15 Dec 2026, one preset at a time, with a deposit and currency like your account's; compare each run with its preset's header or `NINE_PRESETS.csv`. Your broker's prices and spreads are not Binance's or Dukascopy's: expect some other trades and figures. In the tester the Load dialog usually opens in `MQL5\Profiles\Tester`; browse to `MQL5\Presets`.
   The tester may charge another commission than your account: the earlier VT Markets tester run charged $6 per lot on XAUUSD-ECNc, ten times the $0.60 the account pays. At $6 per ounce the gold row would have made PF 0.66 instead of 1.60 in the new month (0.49 instead of 1.57 on 16 May – 13 Nov), at VT's costs otherwise. Compare each run's profit before commission, its commission and its swap separately: the tester report's list of deals shows them.
2. **Then demo.** A tester run that matches shows that the EA trades its backtest, not that the edge is real.

## How to run the presets

- **One chart per preset:** 28 BTCUSD charts and 4 XAUUSD charts, on a **hedging** account (on a netting account the presets on one symbol share one position). The chart's timeframe does not matter: each preset sets its own (`TriggerTimeframe`). Your broker's symbol may have a suffix (VT's gold is XAUUSD-ECNc): the EA trades the chart's symbol.
- **Keep MT5 running 24/7** (a VPS), weekends included for BTC: the EA sends the entries, the trailing moves, the trailing closes at market (when the price is already through the new stop), the end-of-day close, the maximum-hold close and gold's Friday close. With the terminal off only the last stop and target stay on the server.
- **Time exits** (each preset's `Exits:` header line): the maximum hold counts one-minute bars with prices, so minutes without prices (a daily break, a weekend) do not count. The end-of-day close closes the positions opened before that day's close time. In the 5 presets without a session limit a position opened at or after that time is not closed by that day's close: in 2 of them the next day's close closes it at the latest, in the other 3 its maximum hold, hours before the next day's close.
- **Risk:** every preset has `RiskPercent=0.5`, the setting of the account simulation. For a first month on a live account a lower setting such as 0.1 is safer, at the price of the skipped trades above. Lower it on every preset, not on some.
- **BTC:** points are 0.01 USD (`AutoScalePoints=true`); `MaxSpread_Points=3000` ($30): when the spread is wider the EA skips the entry (the tests had no spread limit; at the tested 10 to 30 USD spreads it removes no entry); `TrailStep_Points=200` is in the presets but not used by their trailing systems (only TrailMode 0 and 4 read it); no weekend close. The BTC figures assume no commission (2 USD per BTC only in the stressed case): if your broker charges commission on BTCUSD, set `CommissionPerLot` on the 28 BTC presets too, and expect lower results.
- **Gold:** set `CommissionPerLot` to your round-trip commission per lot in the account currency (0.6 on a USD account with $0.60 per ounce and 1 ounce per lot, 60 on a USC cent account, doubled if your broker quotes it per side), so a stop-out costs `RiskPercent` including commission; the simulation sized lots without it, and the figures include $0.60 per ounce. `MaxSpread_Points=60`: when the spread is over $0.60 the EA skips the entry. Dukascopy's own gold spreads (the wide-spread case) were often over $0.60 from May to September 2026, and there the limit skipped 98 of the 203 gold entries of 16 May – 13 Nov (1 of 32 in the new month). Check that your gold spread is well under $0.60. Positions close on Friday at 23:00 server time (4 presets).
- **Stops level:** the tests assumed a stops level and freeze level of 0. With a larger level the EA does not open a trade whose stop or target would be that close to the price (the signal is dropped), and keeps the previous stop when a trailing move would land that close. A trade is never opened without a stop. Check both levels in the symbol specification.
- **Server time:** every preset assumes a broker server clock of New York + 7 h (GMT+2 in the US winter, GMT+3 in the US summer), the clock of VT Markets. The sessions (27 presets), the end-of-day close (27), gold's Friday close (4) and the D1 and H4 trend filters (12) depend on it. On a broker with another clock, shift `TradingHoursStart`, `TradingHoursEnd`, `EndOfDayTime` and `WeekendCloseTime` by the difference in every preset, and check the difference again when daylight saving time changes; the D1 and H4 trend filters will still see other bars, so the results will differ. A New York + 7 h broker is the closer match.
- **News filter:** `UseNewsFilter` is on: on demo or live the EA skips entries within 30 minutes of high-impact USD news (BTC too), which the tests did not do. It does nothing in the Strategy Tester. Set it to false to trade exactly what was tested.

## What is in the zip

| File | What it is |
|---|---|
| `MQL5/Experts/XAUUSD_Loma_TrendPullback.mq5` | The EA, v1.35. |
| `MQL5/Include/EVK/EVK.mqh` | Records trades in the Strategy Tester only (EA Validation Kit). The EA needs it to compile. |
| `MQL5/Presets/Loma_N9_*_BTC_*.set` | 28 BTC presets. The number after `N9_` is the combination's row in the table above. |
| `MQL5/Presets/Loma_N9_*_Gold_*.set` | 4 gold presets (row 5). |
| `NINE_PRESETS.csv` | Every preset: settings in words (time exits included; empty = none), magic number, and its figures: `setup_pick_trades` and `setup_pick_pf` = 1 Jan 2025 – 15 May 2026 (one-minute backtest at the study's costs: BTC 10 USD spread, gold FTMO spreads without commission; the setup's own pick), `setup_pick_score` = the lowest PF over its three in-sample blocks (2025 H1, 2025 H2, 1 Jan – 15 May 2026) at these costs and at the study's stressed costs (every entry one minute late, worse fills and commission: 3 + 2 USD per BTC, 0.10 + 0.07 USD per ounce of gold; a stop moved within a minute counted as hit if that minute reached it); `may_nov_2026_*` = 16 May – 13 Nov 2026 (tick replay, the months the nine were picked out on; gold within 0.02R of the results page, from a slightly different November spread); `forward_*` = 14 Nov – 15 Dec 2026 at each cost (`inf` = no losing trade). |
| `NINE_COMBINATIONS.csv` | The nine combinations: the table above with net R at every cost, and the earlier data. |

## Install

1. In MT5 choose **File > Open Data Folder**.
2. Copy the zip's `MQL5` folder over the data folder's `MQL5` folder.
3. In MetaEditor open `MQL5/Experts/XAUUSD_Loma_TrendPullback.mq5` and press **F7** (compile). If the compiler reports anything, send the log rather than editing the file.
4. **On a demo account first**, attach the EA to your broker's BTCUSD or XAUUSD chart. In **Inputs** click **Load** and pick a preset of that symbol.
5. Still in **Inputs**: set `CommissionPerLot` on the 4 gold presets (and on the BTC presets if your broker charges commission on BTCUSD; see *Gold* and *BTC* above), choose `UseNewsFilter` (see *News filter*), and on a live account consider a lower `RiskPercent` on every preset (see *Risk*). In the **Common** tab tick **Allow Algo Trading**.
6. Enable **Algo Trading** on the toolbar.
7. With 32 charts open, save them as a profile (**File > Profiles > Save As**) so they come back after a restart.
