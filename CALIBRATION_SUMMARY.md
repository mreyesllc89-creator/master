# Calibration of every strategy, with the direction as an input

Every strategy that carries the FlashGold Direction Filter was searched per pair (BTCUSD, XAUUSD) and per timeframe (1m to 4h). The search covered the strategy's own inputs, the filter, and the Update 1 option "Inverted direction" (or the file's own "Trade direction: Inverted"): 2,756,881 backtests in all.

**Result: no strategy has a setting that survives on any timeframe, in either direction.** Three settings passed the selection rule (ApexForge BTC 5m inverted and BTC 4h, Triple RSI BTC 2h normal), and independent reviews refuted all three. No per-timeframe file was made from this search.

**Gold recalculated with complete prices (December 2026).** The first version of this search used gold prices without the hour from 00:00 to 01:00 UTC, which the source lacks on every day, and the ask instead of the bid. All 70 gold cells (ten strategies, seven timeframes; 1,378,441 of the backtests) were run again. No gold setting passes the rule, as before. The settings on top are nearly all different ones: of the 138 best settings (one per timeframe and direction), 14 are still the best. In 14 of 53 cells the other direction now has more profitable settings. Old and new side by side: [GOLD_COMPLETE_PRICES.md](GOLD_COMPLETE_PRICES.md). The Bitcoin results are unchanged.

| Strategy | Results by timeframe and calibration | Backtests | Verdict | Closest cell |
|---|---|---|---|---|
| ApexForge Flow Resonance | [ApexForge_HRD_by_timeframe](ApexForge_HRD_by_timeframe/README.md#calibration-by-timeframe-with-the-direction-as-an-input) | 172,368 | none: BTC 5m (inverted) and BTC 4h passed the rule but were refuted by four independent reviews | BTC 5m inverted |
| HRD Full Divergence v1.03 | [ApexForge_HRD_by_timeframe](ApexForge_HRD_by_timeframe/README.md#calibration-by-timeframe-with-the-direction-as-an-input) | 326,592 | none | BTC 1h |
| XPW v2.8 trailing TP | [XPW_by_timeframe](XPW_by_timeframe/README.md#calibration-by-timeframe-with-the-direction-as-an-input) | 381,024 | none | gold 30m |
| XPW v2.8 S2 / S3 exits | [XPW_by_timeframe](XPW_by_timeframe/README.md#the-other-xpw-file-s2--s3-exits-calibration-by-timeframe-with-the-direction-as-an-input) | 226,800 | none | BTC 4h normal (fails one condition) |
| DannyPhantomFX V10.21.1 | [DannyPhantomFX_by_timeframe](DannyPhantomFX_by_timeframe/README.md#calibration-by-timeframe-on-the-new-data-with-the-direction-as-an-input) | 244,945 | none | BTC 4h |
| FlashGold Direction Strategy | [FlashGold_Direction_Strategy_by_timeframe](FlashGold_Direction_Strategy_by_timeframe/README.md#calibration-by-timeframe-with-the-direction-as-an-input) | 302,400 | none | gold 4h |
| GVLiveV2 | [GVLiveV2_by_timeframe](GVLiveV2_by_timeframe/README.md#calibration-by-timeframe-on-the-new-data-with-the-direction-as-an-input) | 290,304 | none | BTC 4h normal |
| AMVI Full MTF | [AMVI_by_timeframe](AMVI_by_timeframe/README.md#calibration-by-timeframe-on-the-new-data-with-the-direction-as-an-input) | 266,112 | none; the published gold 15m file also loses on this data | BTC 15m, gold 30m |
| FlashGold v5 (BTCUSD) | [FlashGold_v5_by_timeframe](FlashGold_v5_by_timeframe/README.md#calibration-by-timeframe-with-the-direction-as-an-input) | 223,776 | none | gold 30m normal |
| Triple RSI Pullback | [TripleRSI_Pullback_by_timeframe](TripleRSI_Pullback_by_timeframe/README.md#calibration-by-timeframe-with-the-direction-as-an-input) | 322,560 | none: BTC 2h (normal) passed the rule but was refuted by two independent reviews (no better than chance, losing in earlier BTC years) | BTC 2h normal |

Each page also has the results by timeframe at the file's own defaults, normal against inverted, both as TradingView shows them and with fills checked on 1-minute candles and realistic costs. All of those default results are collected in one report: [PERFORMANCE_BY_TIMEFRAME.md](PERFORMANCE_BY_TIMEFRAME.md).

## How it was done

- **Data.** BTCUSD: Bitstamp 1-minute candles, 2024-11-17 to 2026-11-17. XAUUSD: 2017-01-02 to 2018-06-19, 1-minute candles from the bid of the Dukascopy ticks, with the hour from 00:00 to 01:00 UTC, which that source lacks, filled from a second source. Every timeframe is built from these.
- **Replicas.** TradingView cannot be run here, so each Pine file was rebuilt in Python twice, independently. The two builds were compared trade by trade until they agreed, and then an auditor checked them against the Pine line by line. The code is in [backtest_replicas](backtest_replicas/README.md).
- **Scoring.** Every setting was scored on 1-minute fills with costs (gold $0.30 per ounce per round trip; BTC 0.02% per side + $0.20), on the two halves of the window separately.
- **The rule, fixed before looking.** A setting must be profitable in both halves and sit among good neighbours. The 40 best settings of one half must also hold up on the other half, in both directions. The setting must beat the same setting with the direction flipped, and survive stressed costs. Last, a setting chosen on one half alone must be profitable on the other. The full rule and its independent audit are on the [ApexForge / HRD page](ApexForge_HRD_by_timeframe/README.md#the-rule-rule-c).
- **What a pass would have meant.** With no edge in the data, the rule still passes 2% to 19% of the time per cell. So a pass is only a reason for independent reviewers to attack a setting, never a reason to trade it. The three settings that passed (two ApexForge, one Triple RSI) were refuted that way.

## What it means

- **The direction is not an edge by itself.** On many cells one direction has far more profitable settings than the other, but which one changes from strategy to strategy and from timeframe to timeframe, and the preference does not carry from one half of the data to the other.
- **The fast charts (1m, 5m) lose almost everywhere** once costs are counted and exits are checked on 1-minute candles.
- **TradingView's own report can be far more flattering** than the 1-minute view, above all for strategies with stops or trails smaller than a candle (XPW trailing TP, FlashGold v5 on BTC).
- **Limits.** The windows are short (2 years of BTC, 18 months of gold), the gold data is old, and each strategy has readings of TradingView's engine that cannot be checked here; each page lists its own. Nothing was compiled or run in TradingView.

## Filter time settings (Stage A)

The filter's own "time" settings (the timeframe it reads, the zone timeframes, how long a permission lasts, when the price is checked) had never been varied on the strategies that carry it: the calibration above ran the filter at its file defaults. They were searched on all ten strategies, BTC and gold at 15m / 1h / 4h: 294 filter settings x normal / inverted (x blocked-close where the strategy has it), 45,984 backtests over 60 strategy-cells, scored on 1-minute fills with costs, with the same rule C, a paired comparison against the filter switched off, the inverted direction as the null, two independent sceptics and an out-of-time year on Binance (2023-24).

**Result: none of the filter's time settings adds a dependable edge to any strategy.** One setting passed rule C (AMVI Full MTF, BTC 1h: filter 15 min, zones off, permission 1 candle, normal) and was refuted: it fails the rule's nested check, the hold-out evidence that let it pass comes from settings of the opposite direction, and out of time it made 44 trades for -0.41 % / +0.49 %. The settings that beat "filter off" in both halves are 4 % of the grid in the normal direction and 3 % in the inverted, and no time value is the best in more than 9 of 37 cells (chance gives 9 or more 41 % of the time). The gold cells were run again with complete prices; no gold setting passes. "Tick" and "Candle close" are the same thing on historical candles. The full report with every table: [FGF_TIME_SEARCH.md](FGF_TIME_SEARCH.md); the code: [backtest_replicas/fgft](backtest_replicas/fgft/README.md). There is no Stage B.
