# Updates

Each numbered update is marked in the script itself, so versions can't be mixed up:

- the script's title ends with the update number, for example `[Update 1]`;
- the header at the top of the file starts with a block `UPDATE 1 (date)` saying what changed.

A script without a number in its title is older than Update 1, except the indicator (v1.2.1) and
Northstar v1 (v1.1).

## Update 1 (2026-11-23): Inverted direction

New option on every strategy that carries the FlashGold Direction Filter:
**"Inverted direction: opposite side at the same entries"**, in the settings group
"Inverted direction (Update 1)". It is off by default, and off means exactly the previous version.

With it on:

- **Entries.** Every entry the strategy would take is placed on the opposite side, on the same
  candle and at the same price. The filter keeps deciding in the normal direction: a buy it
  allows (BUY ZONE) is placed as a sell, a sell it allows (SELL ZONE) as a buy, and an entry it
  blocks stays blocked.
- **Exits.** Stops, targets and trailing keep their distances, mirrored to the new side.
- **Long only / Short only** settings mean the orders really placed.
- **Existing reverse options stay** ("Reverse every label" in XPW, "Reverse Trading" in HRD,
  "Signal direction" in DannyPhantomFX). They flip the signal before the filter; this option
  flips the order after it. Each file's header says how the two differ.

**Three scripts already had this option and get no new setting.** AMVI Full MTF (direction
filter version), its XAUUSD 15m file and the FlashGold Direction Strategy trade the opposite
side through their existing setting "Trade direction: Follow the filter / Inverted". Update 1
changes no order in them: the title carries the number, the header explains the option, and a
few header sentences that were wrong with Inverted are corrected. Leave "Trade direction" as you
had it. The AMVI XAUUSD 15m file is calibrated with Inverted, so Inverted is its tested setting.

**After pasting an update into TradingView:** open the strategy's Settings once and check that
"Inverted direction" is off (it is the last setting, at the bottom of the Inputs tab) and that
your other settings are still as you left them. The new option is declared after every other
setting on purpose, so no existing setting changes its place.

There is no TradingView compiler in this workspace: every file was reviewed against the Pine v6
rules by two independent reviewers, but none was compiled. If TradingView reports an error when
you paste a file, send it over.

### Files at Update 1

| Strategy | File |
|---|---|
| HRD Full Divergence v1.03 | [HRD_Full_Divergence_Strategy_v1_03_FGF.pine](HRD_Full_Divergence_Strategy_v1_03_FGF.pine) |
| ApexForge Flow Resonance | [ApexForge_Flow_Resonance_Strategy_FGF.pine](ApexForge_Flow_Resonance_Strategy_FGF.pine) |
| XPW Orientation TDI v2.8, trailing TP | [xpw_orientation_tdi_v2.8_strategy_trailtp_FGF.pine](xpw_orientation_tdi_v2.8_strategy_trailtp_FGF.pine) |
| XPW Orientation TDI v2.8, S2 / S3 exits | [xpw_orientation_tdi_v2.8_strategy_FGF.pine](xpw_orientation_tdi_v2.8_strategy_FGF.pine) |
| FlashGold v5 Strategy (BTCUSD) | [FlashGold_v5_Strategy_BTCUSD_FGF.pine](FlashGold_v5_Strategy_BTCUSD_FGF.pine) |
| GVLiveV2 Pre-Candle | [GVLiveV2_Polymarket_PreCandle_Strategy_FGF.pine](GVLiveV2_Polymarket_PreCandle_Strategy_FGF.pine) and the 9 per-timeframe files in [GVLiveV2_by_timeframe/](GVLiveV2_by_timeframe/) |
| DannyPhantomFX V10.21.1 LiveSafe | [DannyPhantomFX_V10_21_1_LiveSafe_FGF.pine](DannyPhantomFX_V10_21_1_LiveSafe_FGF.pine) and the 7 per-timeframe files in [DannyPhantomFX_by_timeframe/](DannyPhantomFX_by_timeframe/) |
| AMVI Full MTF (already had "Trade direction: Inverted") | [AMVI_Full_MTF_Strategy_FGF.pine](AMVI_Full_MTF_Strategy_FGF.pine) and [AMVI_by_timeframe/AMVI_FGF_XAUUSD_15m.pine](AMVI_by_timeframe/AMVI_FGF_XAUUSD_15m.pine) |
| FlashGold Direction Strategy (already had "Trade direction: Inverted") | [FlashGold_Direction_Strategy.pine](FlashGold_Direction_Strategy.pine) |
| Triple RSI Pullback (added 2026-11-30, with Update 1 built in) | [Triple_RSI_Pullback_Strategy_FGF.pine](Triple_RSI_Pullback_Strategy_FGF.pine) |

That is every strategy in this repository that carries the direction filter. The originals you pasted (the files without `_FGF` in the name) are untouched.

## Update 2 (2026-12-16): Live-safe guard

Every strategy in this repository, the originals you pasted included, now protects itself so that
live trading behaves like the backtest. Three things changed in every file:

- **Orders only at the candle close.** Every entry, exit, close and cancel order is sent only when
  the candle is closing (`barstate.isconfirmed`), exactly as on history, whatever Properties >
  Script execution says. The values a stop needs (entry ATR, entry price, the "sent this candle"
  flags) are set in that same closing calculation, so a run inside the candle that TradingView
  later discards can never leave a position without its stop, and can never mark an entry as done
  while no order was sent.
- **Stop if a past candle is calculated more than once.** A counter (`varip`) counts the
  calculations of each candle. When a past candle is calculated twice, which is what Properties
  "On history bar tick" or "On order fill" make TradingView do (it runs the script inside past
  candles on 4 simulated prices, so fills land on exact highs and lows), the script stops with an
  error instead of producing a backtest that live trading cannot repeat. If TradingView does not
  let `varip` see those runs, the check never fires; the Data Window row "Guard: calculations of
  this candle" shows what it saw.
- **Data Window rows for the look-ahead detector.** Rows named "Guard: ..." that
  [lookahead_check/lookahead_check.py](lookahead_check/lookahead_check.py) now reads from a chart
  export (see its README): it finds the live split by itself, checks that no past candle was
  calculated twice, that trades opened live fill like the trades on history, and that equity moves
  as the fills say.

### The two settings

Both are in a new group **"Live-safe guard (Update 2)"**, declared after every other setting, so it
is the last group of the Inputs tab and no existing setting changes its place ("Inverted direction"
from Update 1 is no longer the last setting). Both are on by default.

| Setting | Default | On | Off |
|---|---|---|---|
| "Send orders only at the candle close" | on | every entry, exit, close and cancel is sent only when the candle is closing, as on history | the previous behaviour |
| "Stop if a past candle is calculated more than once" | on | a past candle calculated twice stops the script with an error that names the Properties option to untick | no check |

DannyPhantomFX and GVLiveV2 recalculate after each fill by design (`calc_on_order_fills=true` in
their `strategy()` line). In them a past candle with a fill may be calculated more than once and is
allowed; only candles without a fill are checked, and the tooltip and the error say so.

### Data Window rows

The titles are exact; the detector matches them.

| Row | Note |
|---|---|
| "Guard: calculated live (1 = yes)" | 1 on candles calculated live, 0 on history |
| "Guard: calculations of this candle" | DannyPhantomFX: "Guard: calculations of this candle (recalculates after fills by design)" |
| "Guard: entry price of the last trade opened this candle" | where orders are processed on the close (DannyPhantomFX, XPW v2.8, Triple RSI): "... (fills at the signal close by design)" |
| "Guard: exit price of the last trade closed this candle" | |
| "Guard: position size" | |
| "Guard: equity" | |

TradingView allows 64 plot counts per script. The rows were added from the top of this list only
while two counts stayed spare, so some files have fewer: **GVLiveV2 (all 11 files) has no rows**, it
is at the plot limit already; AMVI FGF and AMVI XAUUSD 15m have the first four; the AMVI risk-sized
file the first two; the AMVI 1 trade per candle file none. Every other file has all six. The
detector reports a row it cannot find as "not checked", nothing else changes.

### What live does differently, per family

Nothing changes on history (see below). Live, with the default Properties ("On bar close" only),
most files already decided once per candle, at the close; the guard matters where TradingView runs
the script inside a candle. In one line each:

- **AMVI** (Full MTF, FGF, XAUUSD 15m, risk-sized): a trigger seen mid-candle no longer enters on that
  tick; the entry ATR and the stop / target are set at the close.
- **AMVI 1 trade per candle v3**: nothing. Its own 1/C checks already send orders only at the close,
  set the entry ATR there and stop on a historical candle calculated twice, always on, so this file
  has no on/off switches; it got the `[Update 2]` title and a header note only.
- **ApexForge**: a resonance seen on a forming candle no longer sends an order; entries, stop / target
  exits and the blocked-signal closes wait for the close.
- **DannyPhantomFX**: the extra calculation after a fill and the per-tick runs that "On every tick"
  switches on can no longer send the next entry, reversal or close early or mark the one-per-bar
  locks; the bracket, trailing and breakeven follow the close.
- **FlashGold Direction Strategy**: with the default Properties nothing changes (one calculation per
  candle already); the entries with their stop / target / trailing orders and the closes stay at the
  close even with "On every tick" ticked.
- **FlashGold v5**: the same as FlashGold Direction Strategy (entry orders with locked SL / TP /
  trail distances, the stale-entry cancel, the closes and the time stop at the close).
- **GVLiveV2**: it calculates on every tick by design; the EMA-cross signal entries, the unfilled
  pre-stop cancel and the max-bars / time-stop / daily-lock / session-flat closes used to go out
  inside a candle and now wait for the close. The pre-candle arms already required the closing
  tick: unchanged.
- **HRD**: the original file ran on every tick live (`calc_on_every_tick=true`); its entries with the
  SL / TP bracket, the "Close after X Candles" exit and the hybrid decay-slip exit are now sent at
  the close, as on history. The FGF file already ran once per candle, so nothing changes there.
- **Triple RSI**: with "On every tick" ticked a buy or an exit could be sent on an RSI value that
  still changed by the close; now they wait for the close. No stop or target in this script.
- **XPW v2.8** (all four files): in "Signal tick" mode the entry used to go in on the first live tick
  a label appeared on; it is now judged at the close, where history judges it, and `tickPx` equals
  the close as on history. A label that flickered inside the candle and was gone at the close enters
  nothing. **XPW v2.4**: nothing with the default Properties.

**The historical backtest is unchanged.** On history TradingView already calculates once per candle,
at the close, so `barstate.isconfirmed` is always true there and the gate is always open; the guard
error cannot fire there unless Properties make TradingView recalculate; the Data Window rows change
no logic. No input default changed. Every file was checked for this line by line (only the intended
lines differ from the previous version), but none was compiled: there is no TradingView compiler in
this workspace. If TradingView reports an error when you paste a file, send it over.

**After pasting an update into TradingView:** open the strategy's Settings once and check that the
group "Live-safe guard (Update 2)" is the last group of the Inputs tab, that both of its switches are
on, and that your other settings are still as you left them. Then open Properties > Script execution
(older TradingView: Recalculate): only **"On bar close"** should be ticked. The exceptions are
**DannyPhantomFX and GVLiveV2, which keep "On order fill"** ticked (they recalculate after each fill
by design; the guard allows it). "On history bar tick" off everywhere: with it ticked the script
stops with the guard's error, on purpose.

### Files at Update 2

Every strategy in the repository, 39 files. The title of each ends with `[Update 2]` (it replaces
`[Update 1]`; the originals you pasted, which had no number, now carry one too), the short title
ends with `U2` where it ended with `U1`, and the header starts with a block `UPDATE 2 (2026-12-16)`.
The indicator `FlashGold_Direction_Filter_v1_2.pine` places no orders and is unchanged.

| Strategy | File | Guard rows | Note |
|---|---|---|---|
| AMVI Full MTF (original) | [AMVI_Full_MTF_Strategy.pine](AMVI_Full_MTF_Strategy.pine) | 6 | |
| AMVI Full MTF, direction filter | [AMVI_Full_MTF_Strategy_FGF.pine](AMVI_Full_MTF_Strategy_FGF.pine) | 4 | position size and equity rows left out (plot limit) |
| AMVI XAUUSD 15m | [AMVI_by_timeframe/AMVI_FGF_XAUUSD_15m.pine](AMVI_by_timeframe/AMVI_FGF_XAUUSD_15m.pine) | 4 | position size and equity rows left out (plot limit) |
| AMVI XAUUSD 15m, risk-sized | [AMVI_by_timeframe/AMVI_FGF_XAUUSD_15m_risk_sized.pine](AMVI_by_timeframe/AMVI_FGF_XAUUSD_15m_risk_sized.pine) | 2 | only the live flag and the calculations row (plot limit) |
| AMVI XAUUSD 15m, risk-sized, 1 trade per candle v3 | [AMVI_by_timeframe/AMVI_FGF_XAUUSD_15m_risk_sized_1trade_per_candle.pine](AMVI_by_timeframe/AMVI_FGF_XAUUSD_15m_risk_sized_1trade_per_candle.pine) | none | title and header only: its 1/C checks already do what the guard does, always on, no switches; at the plot limit |
| ApexForge Flow Resonance (original) | [ApexForge_Flow_Resonance_Strategy.pine](ApexForge_Flow_Resonance_Strategy.pine) | 6 | the file's two `//@version` lines are left as they were |
| ApexForge Flow Resonance, direction filter | [ApexForge_Flow_Resonance_Strategy_FGF.pine](ApexForge_Flow_Resonance_Strategy_FGF.pine) | 6 | |
| DannyPhantomFX V10.21.1 LiveSafe (original) | [DannyPhantomFX_V10_21_1_LiveSafe.pine](DannyPhantomFX_V10_21_1_LiveSafe.pine) | 6 | recalculates after fills by design: keep "On order fill" ticked |
| DannyPhantomFX, direction filter | [DannyPhantomFX_V10_21_1_LiveSafe_FGF.pine](DannyPhantomFX_V10_21_1_LiveSafe_FGF.pine) | 6 | same |
| DannyPhantomFX BTCUSD 15m / 30m / 60m / 120m / 240m, XAUUSD 30m / 45m | the 7 files in [DannyPhantomFX_by_timeframe/](DannyPhantomFX_by_timeframe/) | 6 | same |
| FlashGold Direction Strategy | [FlashGold_Direction_Strategy.pine](FlashGold_Direction_Strategy.pine) | 6 | |
| FlashGold v5 Strategy BTCUSD (original, Pine v5) | [FlashGold_v5_Strategy_BTCUSD.pine](FlashGold_v5_Strategy_BTCUSD.pine) | 6 | |
| FlashGold v5 Strategy BTCUSD, direction filter (Pine v5) | [FlashGold_v5_Strategy_BTCUSD_FGF.pine](FlashGold_v5_Strategy_BTCUSD_FGF.pine) | 6 | |
| GVLiveV2 Pre-Candle (original) | [GVLiveV2_Polymarket_PreCandle_Strategy.pine](GVLiveV2_Polymarket_PreCandle_Strategy.pine) | none | at the plot limit; recalculates after fills by design: keep "On order fill" ticked |
| GVLiveV2 Pre-Candle, direction filter | [GVLiveV2_Polymarket_PreCandle_Strategy_FGF.pine](GVLiveV2_Polymarket_PreCandle_Strategy_FGF.pine) | none | same |
| GVLiveV2 BTCUSD 5m / 30m / 60m / 120m / 240m, XAUUSD 30m / 60m / 120m / 240m | the 9 files in [GVLiveV2_by_timeframe/](GVLiveV2_by_timeframe/) | none | same |
| HRD Full Divergence v1.03 (original) | [HRD_Full_Divergence_Strategy_v1_03.pine](HRD_Full_Divergence_Strategy_v1_03.pine) | 6 | ran on every tick live; now orders at the close |
| HRD Full Divergence v1.03, direction filter | [HRD_Full_Divergence_Strategy_v1_03_FGF.pine](HRD_Full_Divergence_Strategy_v1_03_FGF.pine) | 6 | |
| Triple RSI Pullback (original, Pine v5) | [Triple_RSI_Pullback_Strategy.pine](Triple_RSI_Pullback_Strategy.pine) | 6 | orders processed on the close: entry-price row title says so |
| Triple RSI Pullback, direction filter | [Triple_RSI_Pullback_Strategy_FGF.pine](Triple_RSI_Pullback_Strategy_FGF.pine) | 6 | same |
| XPW Orientation TDI v2.4 (original) | [xpw_orientation_tdi_v2.4_strategy.pine](xpw_orientation_tdi_v2.4_strategy.pine) | 6 | |
| XPW Orientation TDI v2.8, S2 / S3 exits (original) | [xpw_orientation_tdi_v2.8_strategy.pine](xpw_orientation_tdi_v2.8_strategy.pine) | 6 | orders processed on the close: entry-price row title says so; "Signal tick" entries now at the close |
| XPW Orientation TDI v2.8, S2 / S3 exits, direction filter | [xpw_orientation_tdi_v2.8_strategy_FGF.pine](xpw_orientation_tdi_v2.8_strategy_FGF.pine) | 6 | same |
| XPW Orientation TDI v2.8, trailing TP (original) | [xpw_orientation_tdi_v2.8_strategy_trailtp.pine](xpw_orientation_tdi_v2.8_strategy_trailtp.pine) | 6 | same |
| XPW Orientation TDI v2.8, trailing TP, direction filter | [xpw_orientation_tdi_v2.8_strategy_trailtp_FGF.pine](xpw_orientation_tdi_v2.8_strategy_trailtp_FGF.pine) | 6 | same |

The results pages (`*_by_timeframe/README.md`, `PERFORMANCE_BY_TIMEFRAME.md`, `CALIBRATION_SUMMARY.md`)
still hold: the guard changes no historical result.

## Update 2.1 and 3.1 (2026-12-25): level line fix

A drawing fix in every script that carries the FlashGold Direction Filter: 62 files, the indicator
and 61 strategies. No signal, zone, order, input or backtest changes.

**What was wrong.** The filter draws its level line and the two dashed band lines from the candle of
the last signal to the current candle, and redraws them on every candle. It placed them by bar
number. For that TradingView looks up the time of the old candle, and on a live chart it only keeps a
limited number of past candles ready: it sizes that store while the chart loads and does not enlarge
it live. Once the signal in force was older than the store, the script could stop with *"The requested
historical offset (X) is beyond the historical buffer's limit (Y)"*
([RE10143](https://www.tradingview.com/pine-script-docs/errors/RE10143/)). A strategy or an alert that
stops this way does nothing more until it is started again.

**Who was at risk.** Charts much faster than the filter timeframe, left running live for hours or
days, with the direction filter on:

- With the default 1-hour filter: 1 to 3 minute charts. 5-minute charts were borderline. At 15 minutes
  and higher no signal got old enough.
- The eight AMVI files, on slower charts too, such as 15 minutes: they do not ask TradingView for a
  minimum store, so it could be smaller there.
- Not at risk as delivered, because the direction filter is off by default: GVLiveV2, the
  DannyPhantomFX files per timeframe, and XPW v2.4 in Fresh_Breaks.

This comes from TradingView's documentation and from measuring how old the signals get. Nobody
reported the error, and neither the error nor the fix has been seen on a live chart yet.

**The fix.** The level line, the band lines and the signal's label are now placed by time
(`xloc.bar_time`), so no old candle should have to be looked up. TradingView's documentation gives
this way for points far back, and the author of
[another published script](https://www.tradingview.com/script/aagow1P4-Premarket-High-Low-Prior-Day-High-Low-Opening-Price/)
reports that it cured the same error on 1 and 2 minute charts. TradingView's page on the error
suggests a larger store instead; that only moves the limit. The lines sit where they sat before. The
only visible difference: a line may now start more than 9,000 candles back, where it used to be cut.

**What was checked.** Old and new versions ran side by side offline, in three third-party Pine engines
on Binance BTC candles from June to December 2026. All 61 strategies made the same trades. The
indicator gave the same signals, with its lines and labels on the same candles. On gold, the
FlashGold Direction Strategy made the same 390 trades. Nothing was compiled in TradingView: if it
reports an error when you paste a file, send it over.

**Telling the versions apart.** The number in the title gets ".1", and so does the number in the short
title:

| Files | Title before | Title now |
|---|---|---|
| Strategies with the direction filter, Northstar v2 included | `[Update 2]` | `[Update 2.1]` |
| Everything in [Fresh_Breaks/](Fresh_Breaks/README.md) (Update 3 = the fresh-break switch) | `[Update 3]` | `[Update 3.1]` |
| [FlashGold_Direction_Filter_v1_2.pine](FlashGold_Direction_Filter_v1_2.pine), the indicator | FlashGold Direction Filter | FlashGold Direction Filter v1.2.1 |
| [Northstar_Fresh_Breaks_v1.pine](Northstar/Northstar_Fresh_Breaks_v1.pine) | Northstar \| Fresh Breaks v1 | Northstar \| Fresh Breaks v1.1 |

Three scripts have no number in the short title and look the same on the chart as before:
`AMVI XAU15 INV`, `AMVI XAU15 INV 1/C v3` and `Northstar`. For those, check the title in the code.

File names are unchanged. The strategies without the direction filter do not have this code and stay
at `[Update 2]`. The MetaTrader version of the filter does not have this error.

**After updating in TradingView:**

- Paste the new code over the old code in the same saved script. Your inputs then stay as they are,
  because none was added, moved or changed. Open Settings once and check inputs, Properties
  (commission, slippage, order size) and Style. Added as a new script, it starts with all defaults.
- Alerts keep running the version they were created with, so delete and create again the alerts of any
  script you update. For a strategy, do that while it has no open trade: the new alert calculates its
  position again from past candles, and that can differ from the trade really open.

## Update 2.2 and 3.2 (2026-12-25): risk sizing, margin and costs

Only the four AMVI files that have the "S3. Sizing" settings:

| File | Title now |
|---|---|
| [AMVI_FGF_XAUUSD_15m_risk_sized.pine](AMVI_by_timeframe/AMVI_FGF_XAUUSD_15m_risk_sized.pine) | `[Update 2.2]` |
| [AMVI_FGF_XAUUSD_15m_risk_sized_1trade_per_candle.pine](AMVI_by_timeframe/AMVI_FGF_XAUUSD_15m_risk_sized_1trade_per_candle.pine) | `[Update 2.2]` |
| [AMVI_FGF_XAUUSD_15m_risk_sized_Fresh.pine](Fresh_Breaks/AMVI_by_timeframe/AMVI_FGF_XAUUSD_15m_risk_sized_Fresh.pine) | `[Update 3.2]` |
| [AMVI_FGF_XAUUSD_15m_risk_sized_1trade_per_candle_Fresh.pine](Fresh_Breaks/AMVI_by_timeframe/AMVI_FGF_XAUUSD_15m_risk_sized_1trade_per_candle_Fresh.pine) | `[Update 3.2]` |

**Unchanged.** The sizing rule is Danny Phantom FX's, and so are the settings and their defaults: Quantity
"Risk %", Fixed quantity 10, Risk 1%, Max quantity 50, Quantity step 0.001, "Cap quantity to available
margin" on, Margin % 1. With these defaults no trade changes on 15m gold.

**Before you trade the 1% size.** On other gold data (2017-2018) this setting lost money: 0.72% of the account
at 10% of equity per trade, with costs of $0.30 per ounce per round trip. Sized at Risk 1% on a 10,000
account, the same trades would have lost roughly 40% of the account at those costs, and about three quarters
of it with the file's own commission. Both figures are estimates from the published totals, not a backtest.
The warning in all four files now says so. The two files without "1 trade per candle" had no warning at all.

**Margin.** The default margin in Properties is now 0.2% (was 1%), as in Danny Phantom FX. At 1%, the same as
the "Margin %" setting, an entry sized by the margin cap needed the whole account as margin, so the
commission or the first tick against it could trigger a margin call. This matters only when that cap sets
the quantity: at Risk 1%, when the stop is closer than 0.01% of the price. The label of "Margin %" says to
match Properties, as in Danny Phantom FX; its new tooltip says not to.

**Costs.** "Risk 1%" is the loss at the stop before costs and gaps. The 0.04% per side commission is charged
on the whole position, and the position is large because the stop is close: about 3.5 times the account on
the calibration record. That adds about 0.28% of equity to every trade, so a stop-out costs about 1.3% of
equity, and eight in a row, the longest losing streak on that record, about 10%. That streak was short for
a setting that wins 24% of its trades: 12 or 13 losses in a row, about 15% of equity, is normal over the
record's 106 trades. When gold is calm the commission takes a bigger share: half of the amount risked or more on
the 2017-2018 data. The script headers and the tooltip of "Risk %" now say that commission comes on top.

**Two older notes corrected**, as in the plain 15m file. With Trade direction = Inverted (the default), the
filter's "Allow buys" alone trades shorts only, and "Allow sells" alone longs only. And a trigger in the
opposite zone reverses the position: that has no on / off setting.

**After updating in TradingView:** paste the new code over the old code in the same saved script. Then open
Settings > Properties and check that Long leverage and Short leverage both read 500 (0.2% margin). If they
read 100 (the old 1%), change both to 500. If your TradingView still shows margin in %, both should read
0.2. Nothing was compiled in TradingView: if it reports an error when you paste a file, send it over.

## Update 4 (2026-12-25): GVLiveV2 entry alert is valid JSON

A fix to the webhook text of GVLiveV2 Pre-Candle, in 11 files: the original you pasted
([GVLiveV2_Polymarket_PreCandle_Strategy.pine](GVLiveV2_Polymarket_PreCandle_Strategy.pine)), the
direction filter version
([GVLiveV2_Polymarket_PreCandle_Strategy_FGF.pine](GVLiveV2_Polymarket_PreCandle_Strategy_FGF.pine))
and its 9 files in [GVLiveV2_by_timeframe/](GVLiveV2_by_timeframe/). Only one alert's text changes.

**What was wrong.** With "Collect Entry Training Data" and "Include Training Data In Entry Alerts"
both on (the default), the entry alert carries a `"training"` object. Its text ended in `}}}}` where
the JSON needs `}}}`: `f_training_json` closed `"context"`, `"training"` and the whole message, and
`f_alert_message` then closed the message a second time. A strict reader such as Python's
`json.loads` rejects that text ("Extra data").

**The fix.** `f_training_json` now closes only `"context"` and `"training"`; `f_alert_message` closes
the message, as it always did. One closing brace less, nothing else.

**What does not change.** Exit and close alerts, and entry alerts with the training data off, are the
same text as before. Orders, fills, the backtest, plots, inputs and the results pages are unchanged,
with Inverted direction off or on.

**If your alert receiver works around the brace** (it removes the last `}` or reads the text
leniently), make it stop before you load Update 4, or it will now cut a brace the JSON needs.

**What was checked.** The alert text was rebuilt offline from each file's Pine code, for every alert
call (22 in each direction filter file, 20 in the original), with the training data on and off and
Inverted direction on and off. Every entry alert with training data failed `json.loads` before and
parses now, and is the old text with one brace less; every other alert is the same text, character
for character. Nothing was compiled in TradingView: if it reports an error when you paste a file,
send it over.

**Telling the versions apart.** Number 4 because 3 is taken by the Fresh_Breaks fresh-break switch;
these files do not have Update 3.

| Files | Title before | Title now |
|---|---|---|
| The direction filter version and the 9 files in [GVLiveV2_by_timeframe/](GVLiveV2_by_timeframe/) | `[Update 2.1]`, short title ending in `U2.1` | `[Update 4]`, short title ending in `U4` |
| The original, [GVLiveV2_Polymarket_PreCandle_Strategy.pine](GVLiveV2_Polymarket_PreCandle_Strategy.pine) | `[Update 2]` | `[Update 4]`; its short title `GVLiveV2 Poly PreArm` has no number and stays as it is |

**Not changed: the GVLiveV2 files in Fresh_Breaks.** The 10 files
`Fresh_Breaks/GVLiveV2_Polymarket_PreCandle_Strategy_FGF_Fresh.pine` and
`Fresh_Breaks/GVLiveV2_by_timeframe/*_Fresh.pine` build the same alert and still end it with the extra
brace. They stay at `[Update 3.1]`.

**After updating in TradingView:** paste the new code over the old code in the same saved script;
no input was added, moved or changed. Alerts keep running the version they were created with, so
delete and create again the alerts of the script, while it has no open trade.
