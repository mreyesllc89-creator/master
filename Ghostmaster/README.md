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
