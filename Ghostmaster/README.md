# Ghostmaster versions (2026-12-27)

All 30 strategies with **Ghostmaster Direction Permission v2.4 Auto Research** as the
direction filter. It replaces the FlashGold filter, and there is no Fresh Breaks switch.
The older files are unchanged.

**Not compiled in TradingView. Backtested only on Python copies (27 December 2026): most setups lost money after costs, see [simulations](simulations/README.md). Paper only.**

## What the filter does here

- **BUY ALLOWED:** the strategy may open buys. **SELL ALLOWED:** it may open sells.
  **NEUTRAL:** no new trade. It does not open or time trades itself.
- It is **on by default in every file**, including the market-specific files where the old
  filter was off. Turn it off with "Enable Ghostmaster filter".
- Permission is decided at the candle close. The candle that sets a new reference is always
  NEUTRAL in Auto (price is at the reference), so no entry opens on that candle.
- Auto uses the chart's own timeframe. The indicator's exact research profiles are
  VANTAGE:XAUUSD 5/10/15/20m and BITGET:BTCUSDT 5/10/15/20/30m. On any other symbol or
  timeframe the box says PROVISIONAL / UNTESTED.
- Needs standard time-based candles (no Heikin Ashi, Renko or tick charts).

## Things that differ from the older files

- The three AMVI XAUUSD 15m files now default to "Follow the filter". They were "Inverted",
  which would buy while Ghostmaster allows only sells.
- Waiting stop or limit entries (FlashGold v5, GVLiveV2 "Stop Next Candle", XPW limit mode)
  are cancelled at the candle close once the filter no longer allows their side. If price
  crosses inside a candle, the order can still fill before that close.
- FlashGold Direction Strategy: the "New signal" trigger is removed, as it ignored the
  permission. That strategy and AMVI open no trades with the filter off.
- Exits are unchanged, except where a strategy already closed on the filter's say: XPW closes
  the opposite trade when a signal is held back (v2.8 trailing: setting "Blocked entry still
  closes the other side"), and FlashGold Direction closes when the zone ends.
- "Inverted direction", where a strategy has it, still flips the order after the filter.
  Leave it off to trade the way the filter allows.
- The other settings are the ones chosen with the older filter setup. They were not re-tested.
- FlashGold v5 is Pine v5, so its filter requests the possible RSI settings side by side and
  picks the active one. This is meant to give the same answer.

## Files

### Main
- [AMVI_Full_MTF_Strategy_GM](AMVI_Full_MTF_Strategy_GM.pine)
- [ApexForge_Flow_Resonance_Strategy_GM](ApexForge_Flow_Resonance_Strategy_GM.pine)
- [DannyPhantomFX_V10_21_1_LiveSafe_GM](DannyPhantomFX_V10_21_1_LiveSafe_GM.pine)
- [FlashGold_Direction_Strategy_GM](FlashGold_Direction_Strategy_GM.pine)
- [FlashGold_v5_Strategy_BTCUSD_GM](FlashGold_v5_Strategy_BTCUSD_GM.pine)
- [GVLiveV2_Polymarket_PreCandle_Strategy_GM](GVLiveV2_Polymarket_PreCandle_Strategy_GM.pine)
- [HRD_Full_Divergence_Strategy_v1_03_GM](HRD_Full_Divergence_Strategy_v1_03_GM.pine)
- [Triple_RSI_Pullback_Strategy_GM](Triple_RSI_Pullback_Strategy_GM.pine)
- [xpw_orientation_tdi_v2.4_strategy_GM](xpw_orientation_tdi_v2.4_strategy_GM.pine)
- [xpw_orientation_tdi_v2.8_strategy_GM](xpw_orientation_tdi_v2.8_strategy_GM.pine)
- [xpw_orientation_tdi_v2.8_strategy_trailtp_GM](xpw_orientation_tdi_v2.8_strategy_trailtp_GM.pine)

### Set up for one market and chart
- [AMVI_XAUUSD_15m_GM](AMVI_by_timeframe/AMVI_XAUUSD_15m_GM.pine)
- [AMVI_XAUUSD_15m_risk_sized_1trade_per_candle_GM](AMVI_by_timeframe/AMVI_XAUUSD_15m_risk_sized_1trade_per_candle_GM.pine)
- [AMVI_XAUUSD_15m_risk_sized_GM](AMVI_by_timeframe/AMVI_XAUUSD_15m_risk_sized_GM.pine)
- [DannyPhantomFX_BTCUSD_120m_GM](DannyPhantomFX_by_timeframe/DannyPhantomFX_BTCUSD_120m_GM.pine)
- [DannyPhantomFX_BTCUSD_15m_GM](DannyPhantomFX_by_timeframe/DannyPhantomFX_BTCUSD_15m_GM.pine)
- [DannyPhantomFX_BTCUSD_240m_GM](DannyPhantomFX_by_timeframe/DannyPhantomFX_BTCUSD_240m_GM.pine)
- [DannyPhantomFX_BTCUSD_30m_GM](DannyPhantomFX_by_timeframe/DannyPhantomFX_BTCUSD_30m_GM.pine)
- [DannyPhantomFX_BTCUSD_60m_GM](DannyPhantomFX_by_timeframe/DannyPhantomFX_BTCUSD_60m_GM.pine)
- [DannyPhantomFX_XAUUSD_30m_GM](DannyPhantomFX_by_timeframe/DannyPhantomFX_XAUUSD_30m_GM.pine)
- [DannyPhantomFX_XAUUSD_45m_GM](DannyPhantomFX_by_timeframe/DannyPhantomFX_XAUUSD_45m_GM.pine)
- [GVLiveV2_BTCUSD_120m_GM](GVLiveV2_by_timeframe/GVLiveV2_BTCUSD_120m_GM.pine)
- [GVLiveV2_BTCUSD_240m_GM](GVLiveV2_by_timeframe/GVLiveV2_BTCUSD_240m_GM.pine)
- [GVLiveV2_BTCUSD_30m_GM](GVLiveV2_by_timeframe/GVLiveV2_BTCUSD_30m_GM.pine)
- [GVLiveV2_BTCUSD_5m_GM](GVLiveV2_by_timeframe/GVLiveV2_BTCUSD_5m_GM.pine)
- [GVLiveV2_BTCUSD_60m_GM](GVLiveV2_by_timeframe/GVLiveV2_BTCUSD_60m_GM.pine)
- [GVLiveV2_XAUUSD_120m_GM](GVLiveV2_by_timeframe/GVLiveV2_XAUUSD_120m_GM.pine)
- [GVLiveV2_XAUUSD_240m_GM](GVLiveV2_by_timeframe/GVLiveV2_XAUUSD_240m_GM.pine)
- [GVLiveV2_XAUUSD_30m_GM](GVLiveV2_by_timeframe/GVLiveV2_XAUUSD_30m_GM.pine)
- [GVLiveV2_XAUUSD_60m_GM](GVLiveV2_by_timeframe/GVLiveV2_XAUUSD_60m_GM.pine)

## Names in TradingView

Every name here starts with "GM", so it cannot be mistaken for the older versions. File names are unchanged.

| Name on the chart | File |
|---|---|
| GM AMVI | [AMVI_Full_MTF_Strategy_GM.pine](AMVI_Full_MTF_Strategy_GM.pine) |
| GM AMVI Gold 15m | [AMVI_XAUUSD_15m_GM.pine](AMVI_by_timeframe/AMVI_XAUUSD_15m_GM.pine) |
| GM AMVI Gold 15m Risk 1/C | [AMVI_XAUUSD_15m_risk_sized_1trade_per_candle_GM.pine](AMVI_by_timeframe/AMVI_XAUUSD_15m_risk_sized_1trade_per_candle_GM.pine) |
| GM AMVI Gold 15m Risk | [AMVI_XAUUSD_15m_risk_sized_GM.pine](AMVI_by_timeframe/AMVI_XAUUSD_15m_risk_sized_GM.pine) |
| GM ApexForge | [ApexForge_Flow_Resonance_Strategy_GM.pine](ApexForge_Flow_Resonance_Strategy_GM.pine) |
| GM Danny | [DannyPhantomFX_V10_21_1_LiveSafe_GM.pine](DannyPhantomFX_V10_21_1_LiveSafe_GM.pine) |
| GM Danny BTC 2h | [DannyPhantomFX_BTCUSD_120m_GM.pine](DannyPhantomFX_by_timeframe/DannyPhantomFX_BTCUSD_120m_GM.pine) |
| GM Danny BTC 15m | [DannyPhantomFX_BTCUSD_15m_GM.pine](DannyPhantomFX_by_timeframe/DannyPhantomFX_BTCUSD_15m_GM.pine) |
| GM Danny BTC 4h | [DannyPhantomFX_BTCUSD_240m_GM.pine](DannyPhantomFX_by_timeframe/DannyPhantomFX_BTCUSD_240m_GM.pine) |
| GM Danny BTC 30m | [DannyPhantomFX_BTCUSD_30m_GM.pine](DannyPhantomFX_by_timeframe/DannyPhantomFX_BTCUSD_30m_GM.pine) |
| GM Danny BTC 1h | [DannyPhantomFX_BTCUSD_60m_GM.pine](DannyPhantomFX_by_timeframe/DannyPhantomFX_BTCUSD_60m_GM.pine) |
| GM Danny Gold 30m | [DannyPhantomFX_XAUUSD_30m_GM.pine](DannyPhantomFX_by_timeframe/DannyPhantomFX_XAUUSD_30m_GM.pine) |
| GM Danny Gold 45m | [DannyPhantomFX_XAUUSD_45m_GM.pine](DannyPhantomFX_by_timeframe/DannyPhantomFX_XAUUSD_45m_GM.pine) |
| GM FG Direction | [FlashGold_Direction_Strategy_GM.pine](FlashGold_Direction_Strategy_GM.pine) |
| GM FG v5 BTC | [FlashGold_v5_Strategy_BTCUSD_GM.pine](FlashGold_v5_Strategy_BTCUSD_GM.pine) |
| GM GVLive | [GVLiveV2_Polymarket_PreCandle_Strategy_GM.pine](GVLiveV2_Polymarket_PreCandle_Strategy_GM.pine) |
| GM GVLive BTC 2h | [GVLiveV2_BTCUSD_120m_GM.pine](GVLiveV2_by_timeframe/GVLiveV2_BTCUSD_120m_GM.pine) |
| GM GVLive BTC 4h | [GVLiveV2_BTCUSD_240m_GM.pine](GVLiveV2_by_timeframe/GVLiveV2_BTCUSD_240m_GM.pine) |
| GM GVLive BTC 30m | [GVLiveV2_BTCUSD_30m_GM.pine](GVLiveV2_by_timeframe/GVLiveV2_BTCUSD_30m_GM.pine) |
| GM GVLive BTC 5m | [GVLiveV2_BTCUSD_5m_GM.pine](GVLiveV2_by_timeframe/GVLiveV2_BTCUSD_5m_GM.pine) |
| GM GVLive BTC 1h | [GVLiveV2_BTCUSD_60m_GM.pine](GVLiveV2_by_timeframe/GVLiveV2_BTCUSD_60m_GM.pine) |
| GM GVLive Gold 2h | [GVLiveV2_XAUUSD_120m_GM.pine](GVLiveV2_by_timeframe/GVLiveV2_XAUUSD_120m_GM.pine) |
| GM GVLive Gold 4h | [GVLiveV2_XAUUSD_240m_GM.pine](GVLiveV2_by_timeframe/GVLiveV2_XAUUSD_240m_GM.pine) |
| GM GVLive Gold 30m | [GVLiveV2_XAUUSD_30m_GM.pine](GVLiveV2_by_timeframe/GVLiveV2_XAUUSD_30m_GM.pine) |
| GM GVLive Gold 1h | [GVLiveV2_XAUUSD_60m_GM.pine](GVLiveV2_by_timeframe/GVLiveV2_XAUUSD_60m_GM.pine) |
| GM HRD | [HRD_Full_Divergence_Strategy_v1_03_GM.pine](HRD_Full_Divergence_Strategy_v1_03_GM.pine) |
| GM Triple RSI | [Triple_RSI_Pullback_Strategy_GM.pine](Triple_RSI_Pullback_Strategy_GM.pine) |
| GM XPW 2.4 | [xpw_orientation_tdi_v2.4_strategy_GM.pine](xpw_orientation_tdi_v2.4_strategy_GM.pine) |
| GM XPW 2.8 ATR | [xpw_orientation_tdi_v2.8_strategy_GM.pine](xpw_orientation_tdi_v2.8_strategy_GM.pine) |
| GM XPW 2.8 Trail | [xpw_orientation_tdi_v2.8_strategy_trailtp_GM.pine](xpw_orientation_tdi_v2.8_strategy_trailtp_GM.pine) |
| GM PAPER AMVI 4h | [AMVI_BTC_4h_Paper_Test.pine](../Paper_Tests/Ghostmaster_BTC/AMVI_BTC_4h_Paper_Test.pine) |
| GM PAPER HRD 2h | [HRD_BTC_2h_Paper_Test.pine](../Paper_Tests/Ghostmaster_BTC/HRD_BTC_2h_Paper_Test.pine) |
