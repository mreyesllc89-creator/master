#!/usr/bin/env python3
"""Mirador for MetaTrader 5: 48 rows of strategies (market, time frame, trailing system) in one program, and eleven slower ones that are off.

It connects to the MT5 that is open on this PC, reads the prices there and works out the signals with the rules of the EA
XAUUSD_Loma_TrendPullback v1.35. START_HERE.txt explains how to use it.

    mirador.py check      looks at MT5, the account, the two markets and every strategy; sends nothing
    mirador.py shadow     trades on paper only, at the live prices, and keeps the score; sends nothing
    mirador.py trade      runs and sends the orders to MT5
    mirador.py results    what every strategy has made so far, on paper and on this account; sends nothing

It trades on demo accounts and on the ONE real cent account whose number is in settings.txt, on no other account.
The strategies are not proven. They can lose money.
"""
import glob, hashlib, json, math, os, sys, time, traceback
from types import SimpleNamespace

VERSION = "2.0"
HERE = os.path.dirname(os.path.abspath(__file__))

# ---- strategies: written by build.py from the preset files, do not edit ----
#: the 48 rows: name in settings.txt, market, time frame, trailing system (TrailMode), and what the list says: profit factor and trades of 16 May to 13 November 2026
LIST = [
    ('gold_m2_stepped', 'Gold', 'M2', 'Stepped (4)', 1.06, 105),
    ('gold_m5_hump', 'Gold', 'M5', 'Hump structure (13)', 1.27, 141),
    ('gold_m5_chandelier', 'Gold', 'M5', 'Chandelier (5)', 1.19, 157),
    ('gold_m5_bollinger', 'Gold', 'M5', 'Bollinger band (10)', 1.13, 73),
    ('gold_m5_htf_candle', 'Gold', 'M5', 'Higher-timeframe candle (11)', 1.08, 58),
    ('gold_m5_profit_lock', 'Gold', 'M5', 'Profit lock (3)', 1.07, 102),
    ('gold_m10_atr', 'Gold', 'M10', 'ATR at entry (1)', 1.57, 203),
    ('gold_m10_percent', 'Gold', 'M10', 'Percent of price (2)', 1.25, 182),
    ('gold_m10_bollinger', 'Gold', 'M10', 'Bollinger band (10)', 1.15, 180),
    ('gold_m10_pivots', 'Gold', 'M10', 'Swing pivots (12)', 1.08, 150),
    ('gold_m15_percent', 'Gold', 'M15', 'Percent of price (2)', 1.41, 25),
    ('gold_m30_pivots', 'Gold', 'M30', 'Swing pivots (12)', 1.06, 68),
    ('btc_m2_atr', 'BTC', 'M2', 'ATR at entry (1)', 1.97, 121),
    ('btc_m2_percent', 'BTC', 'M2', 'Percent of price (2)', 1.72, 32),
    ('btc_m2_stepped', 'BTC', 'M2', 'Stepped (4)', 1.61, 22),
    ('btc_m2_sar', 'BTC', 'M2', 'Parabolic SAR (9)', 1.37, 109),
    ('btc_m2_chandelier', 'BTC', 'M2', 'Chandelier (5)', 1.22, 36),
    ('btc_m3_percent', 'BTC', 'M3', 'Percent of price (2)', 2.59, 23),
    ('btc_m3_pivots', 'BTC', 'M3', 'Swing pivots (12)', 2.25, 90),
    ('btc_m3_sma', 'BTC', 'M3', 'SMA (8)', 2.11, 83),
    ('btc_m3_sar', 'BTC', 'M3', 'Parabolic SAR (9)', 1.63, 67),
    ('btc_m3_candles', 'BTC', 'M3', 'Candle lows / highs (6)', 1.41, 140),
    ('btc_m3_chandelier', 'BTC', 'M3', 'Chandelier (5)', 1.36, 43),
    ('btc_m3_risk', 'BTC', 'M3', 'Risk multiples (0)', 1.31, 37),
    ('btc_m3_atr', 'BTC', 'M3', 'ATR at entry (1)', 1.3, 64),
    ('btc_m3_bollinger', 'BTC', 'M3', 'Bollinger band (10)', 1.16, 56),
    ('btc_m5_chandelier', 'BTC', 'M5', 'Chandelier (5)', 1.93, 25),
    ('btc_m5_ema', 'BTC', 'M5', 'EMA (7)', 1.92, 31),
    ('btc_m5_risk', 'BTC', 'M5', 'Risk multiples (0)', 1.86, 52),
    ('btc_m5_candles', 'BTC', 'M5', 'Candle lows / highs (6)', 1.81, 156),
    ('btc_m5_htf_candle', 'BTC', 'M5', 'Higher-timeframe candle (11)', 1.69, 166),
    ('btc_m5_percent', 'BTC', 'M5', 'Percent of price (2)', 1.54, 70),
    ('btc_m5_sma', 'BTC', 'M5', 'SMA (8)', 1.44, 205),
    ('btc_m5_atr', 'BTC', 'M5', 'ATR at entry (1)', 1.41, 30),
    ('btc_m5_bollinger', 'BTC', 'M5', 'Bollinger band (10)', 1.33, 112),
    ('btc_m5_hump', 'BTC', 'M5', 'Hump structure (13)', 1.3, 124),
    ('btc_m5_profit_lock', 'BTC', 'M5', 'Profit lock (3)', 1.28, 214),
    ('btc_m5_sar', 'BTC', 'M5', 'Parabolic SAR (9)', 1.14, 97),
    ('btc_m5_stepped', 'BTC', 'M5', 'Stepped (4)', 1.1, 101),
    ('btc_m10_ema', 'BTC', 'M10', 'EMA (7)', 1.9, 102),
    ('btc_m10_pivots', 'BTC', 'M10', 'Swing pivots (12)', 1.49, 129),
    ('btc_m10_sma', 'BTC', 'M10', 'SMA (8)', 1.49, 48),
    ('btc_m10_hump', 'BTC', 'M10', 'Hump structure (13)', 1.42, 66),
    ('btc_m10_stepped', 'BTC', 'M10', 'Stepped (4)', 1.32, 161),
    ('btc_m10_htf_candle', 'BTC', 'M10', 'Higher-timeframe candle (11)', 1.25, 162),
    ('btc_m10_risk', 'BTC', 'M10', 'Risk multiples (0)', 1.08, 192),
    ('btc_m15_ema', 'BTC', 'M15', 'EMA (7)', 1.34, 34),
    ('btc_m30_atr', 'BTC', 'M30', 'ATR at entry (1)', 1.06, 100),
]

#: inputs that are the same in all preset files
SAME = {'AutoScalePoints': True,
 'Stoch_Slowing': 1,
 'HumpWarmupBars': 3000,
 'SkipBigPullback': True,
 'StochTurnBars': 5,
 'StochTurnHigh': 80.0,
 'StochTurnLow': 20.0,
 'MaxLotSize': 0.0,
 'SkipIfBelowMinLot': True,
 'CommissionPerLot': 0.0,
 'MaxEntryDelaySeconds': 0,
 'WeekendCloseTime': '23:00'}

#: the other inputs, and one line per preset file with their values
NAMES = ('MagicNumber', 'TradeDirection', 'TriggerTimeframe', 'MACD_Fast', 'MACD_Slow', 'Stoch_K', 'BigHumpHistory', 'BigHumpMultiplier', 'BigHumpMinBars',
 'RequireStochLevel', 'StochLow', 'StochHigh', 'TrendBreakRatio', 'MaxSignalsPerBigHump', 'TrendMaxBars', 'PullbackMinBars', 'PullbackMaxRatio',
 'SL_Buffer_Points', 'TP_Mode', 'TP_Anticipation', 'TP_RR', 'MinRewardRisk', 'MinSL_Points', 'MaxSL_Points', 'ScaleWithPrice', 'ReferencePrice',
 'UseHTFFilter', 'HTF_Timeframe', 'HTF_EMA_Period', 'UseStochTurnFilter', 'MaxSpread_Points', 'MaxSlippage_Points', 'TrailStartR', 'TrailDistanceR',
 'TrailStep_Points', 'TrailMode', 'TrailParam', 'UseTradingHours', 'TradingHoursStart', 'TradingHoursEnd', 'CloseBeforeWeekend', 'UseNewsFilter',
 'MaxHoldMinutes', 'CloseAtEndOfDay', 'EndOfDayTime')
STRATEGIES = [dict(key=key, name=name, row=row, market=market, on=on, preset=preset, usual_stop=stop, inputs=dict(zip(NAMES, values))) for key, name, row, market, on, preset, stop, values in [
    ('gold_m2_stepped_1', 'Gold M2 Stepped 1', 'gold_m2_stepped', 'XAU', True, 'Loma_BT_Gold_M2_Step_1of2_Sell_0700-2000_M30', 0.24, (26118101, 1, 2, 12, 26, 10, 10, 1.25, 5, True, 20.0, 80.0, 99.0, 99, 100000, 6, 0.25, 150, 1, 0.1, 2.0, 0.6, 30, 0, False, 0.0, True, 30, 100, False, 60, 20, 1.5, 0.5, 10, 4, 0, True, '07:00', '20:00', True, True, 0, True, '23:00')),
    ('gold_m2_stepped_2', 'Gold M2 Stepped 2', 'gold_m2_stepped', 'XAU', True, 'Loma_BT_Gold_M2_Step_2of2_Sell_1200-2000_M30', 0.25, (26118102, 1, 2, 12, 26, 14, 10, 1.25, 8, False, 25.0, 75.0, 0.6, 1, 120, 4, 0.8, 100, 1, 0.1, 1.5, 0.8, 50, 0, False, 0.0, True, 30, 50, False, 60, 20, 1.5, 0.5, 10, 4, 0, True, '12:00', '20:00', True, True, 240, True, '22:00')),
    ('gold_m5_hump_1', 'Gold M5 Hump 1', 'gold_m5_hump', 'XAU', True, 'Loma_T15_Gold_M5_Hump_1of4_Both_0700-1200_NoFilter', 0.3, (26113501, 0, 5, 10, 22, 14, 20, 3.0, 8, False, 20.0, 80.0, 1.5, 1, 120, 1, 0.4, 150, 1, 0.1, 2.0, 0.3, 30, 0, False, 0.0, False, 16388, 20, False, 60, 20, 0.5, 0.5, 10, 13, 0, True, '07:00', '12:00', True, True, 240, True, '21:00')),
    ('gold_m5_hump_2', 'Gold M5 Hump 2', 'gold_m5_hump', 'XAU', True, 'Loma_T15_Gold_M5_Hump_2of4_Sell_0700-1200_NoFilter', 0.33, (26113502, 1, 5, 12, 26, 14, 10, 3.0, 12, True, 25.0, 75.0, 0.6, 99, 100000, 2, 1.0, 100, 1, 0.1, 3.0, 0.6, 100, 0, False, 0.0, False, 16388, 100, False, 60, 20, 0.5, 0.5, 10, 13, 0, True, '07:00', '12:00', True, True, 240, False, '22:00')),
    ('gold_m5_hump_3', 'Gold M5 Hump 3', 'gold_m5_hump', 'XAU', True, 'Loma_T15_Gold_M5_Hump_3of4_Both_1200-2000_H4', 0.31, (26113503, 0, 5, 10, 22, 10, 20, 3.0, 5, True, 25.0, 75.0, 0.6, 3, 240, 6, 0.25, 60, 1, 0.0, 3.0, 0.8, 30, 0, False, 0.0, True, 16388, 100, False, 60, 20, 1.0, 0.5, 10, 13, 0, True, '12:00', '20:00', True, True, 240, True, '23:00')),
    ('gold_m5_hump_4', 'Gold M5 Hump 4', 'gold_m5_hump', 'XAU', True, 'Loma_T15_Gold_M5_Hump_4of4_Sell_0700-2000_M15', 0.26, (26113504, 1, 5, 8, 17, 14, 40, 1.0, 8, False, 15.0, 85.0, 1.5, 2, 100000, 6, 1.5, 100, 1, 0.2, 3.0, 0.8, 50, 0, False, 0.0, True, 15, 100, False, 60, 20, 0.5, 0.5, 10, 13, 0, True, '07:00', '20:00', True, True, 0, True, '23:00')),
    ('gold_m5_chandelier_1', 'Gold M5 Chandelier 1', 'gold_m5_chandelier', 'XAU', True, 'Loma_T15_Gold_M5_Chandelier_1of4_Sell_1200-2000_M15', 0.31, (26113505, 1, 5, 10, 22, 14, 10, 1.25, 12, False, 15.0, 85.0, 1.0, 3, 40, 3, 0.6, 60, 1, 0.0, 2.0, 1.0, 100, 0, False, 0.0, True, 15, 200, False, 60, 20, 1.0, 3.0, 10, 5, 0, True, '12:00', '20:00', True, True, 480, True, '23:00')),
    ('gold_m5_chandelier_2', 'Gold M5 Chandelier 2', 'gold_m5_chandelier', 'XAU', True, 'Loma_T15_Gold_M5_Chandelier_2of4_Sell_1200-2000_M30', 0.33, (26113506, 1, 5, 10, 22, 14, 40, 1.5, 3, True, 20.0, 80.0, 1.0, 3, 80, 6, 1.5, 60, 1, 0.0, 3.0, 1.0, 50, 0, False, 0.0, True, 30, 100, False, 60, 20, 1.0, 2.0, 10, 5, 0, True, '12:00', '20:00', True, True, 480, True, '23:00')),
    ('gold_m5_chandelier_3', 'Gold M5 Chandelier 3', 'gold_m5_chandelier', 'XAU', True, 'Loma_T15_Gold_M5_Chandelier_3of4_Sell_0700-2000_NoFilter', 0.34, (26113507, 1, 5, 16, 35, 14, 40, 1.0, 3, False, 20.0, 80.0, 0.6, 1, 100000, 2, 0.25, 150, 1, 0.0, 1.5, 0.3, 50, 0, False, 0.0, False, 16388, 200, False, 60, 20, 1.0, 1.5, 10, 5, 0, True, '07:00', '20:00', True, True, 240, True, '21:00')),
    ('gold_m5_chandelier_4', 'Gold M5 Chandelier 4', 'gold_m5_chandelier', 'XAU', True, 'Loma_T15_Gold_M5_Chandelier_4of4_Both_0700-1200_NoFilter', 0.31, (26113508, 0, 5, 12, 26, 5, 10, 2.5, 5, True, 25.0, 75.0, 0.6, 2, 240, 4, 0.25, 150, 1, 0.35, 3.0, 0.3, 100, 0, False, 0.0, False, 16388, 50, False, 60, 20, 1.0, 3.0, 10, 5, 0, True, '07:00', '12:00', True, True, 1440, False, '22:00')),
    ('gold_m5_bollinger_1', 'Gold M5 Bollinger 1', 'gold_m5_bollinger', 'XAU', True, 'Loma_S48_Gold_M5_Bollinger_1of2_Sell_0700-1200_M30', 0.32, (26122801, 1, 5, 8, 17, 14, 20, 2.0, 12, False, 15.0, 85.0, 0.8, 99, 80, 3, 1.5, 100, 1, 0.35, 2.0, 0.3, 100, 0, False, 0.0, True, 30, 50, False, 60, 20, 0.0, 0.5, 10, 10, 1, True, '07:00', '12:00', True, True, 240, True, '21:00')),
    ('gold_m5_bollinger_2', 'Gold M5 Bollinger 2', 'gold_m5_bollinger', 'XAU', True, 'Loma_S48_Gold_M5_Bollinger_2of2_Sell_AllDay_M15', 0.19, (26122802, 1, 5, 10, 22, 14, 40, 1.25, 5, False, 15.0, 85.0, 1.0, 1, 240, 1, 0.4, 30, 0, 0.2, 1.0, 1.0, 50, 0, False, 0.0, True, 15, 200, False, 60, 20, 1.0, 0.5, 10, 10, 1, False, '07:00', '20:00', True, True, 240, True, '22:00')),
    ('gold_m5_htf_candle_1', 'Gold M5 HTF candle 1', 'gold_m5_htf_candle', 'XAU', True, 'Loma_S48_Gold_M5_HTFcandle_1of1_Sell_0700-2000_M30', 0.29, (26122803, 1, 5, 10, 22, 14, 10, 1.25, 3, True, 20.0, 80.0, 99.0, 2, 120, 2, 0.8, 60, 0, 0.2, 2.0, 0.3, 100, 0, False, 0.0, True, 30, 200, False, 60, 20, 1.0, 0.5, 10, 11, 30, True, '07:00', '20:00', True, True, 0, True, '22:00')),
    ('gold_m5_profit_lock_1', 'Gold M5 Profit lock 1', 'gold_m5_profit_lock', 'XAU', True, 'Loma_S48_Gold_M5_ProfitLock_1of2_Sell_0700-2000_M30', 0.28, (26122804, 1, 5, 10, 22, 10, 10, 1.5, 5, False, 25.0, 75.0, 1.5, 2, 120, 2, 0.4, 10, 1, 0.1, 1.5, 0.6, 50, 0, False, 0.0, True, 30, 200, False, 60, 20, 1.5, 0.3, 10, 3, 0, True, '07:00', '20:00', True, True, 120, False, '22:00')),
    ('gold_m5_profit_lock_2', 'Gold M5 Profit lock 2', 'gold_m5_profit_lock', 'XAU', True, 'Loma_S48_Gold_M5_ProfitLock_2of2_Both_0700-1200_NoFilter', 0.25, (26122805, 0, 5, 10, 22, 14, 20, 2.0, 3, True, 20.0, 80.0, 1.0, 2, 40, 1, 1.0, 100, 0, 0.0, 1.5, 0.6, 50, 0, False, 0.0, False, 16388, 20, False, 60, 20, 1.5, 0.5, 10, 3, 0, True, '07:00', '12:00', True, True, 1440, True, '23:00')),
    ('gold_m10_atr_1', 'Gold M10 ATR 1', 'gold_m10_atr', 'XAU', True, 'Loma_T15_Gold_M10_ATRentry_1of4_Both_1200-2000_M30', 0.4, (26113513, 0, 10, 10, 22, 10, 20, 1.5, 12, True, 25.0, 75.0, 0.8, 3, 80, 2, 0.4, 60, 1, 0.1, 1.5, 1.0, 200, 0, False, 0.0, True, 30, 200, False, 60, 20, 1.0, 1.5, 10, 1, 0, True, '12:00', '20:00', True, True, 1440, True, '23:00')),
    ('gold_m10_atr_2', 'Gold M10 ATR 2', 'gold_m10_atr', 'XAU', True, 'Loma_T15_Gold_M10_ATRentry_2of4_Both_0700-2000_M30', 0.44, (26113514, 0, 10, 10, 22, 10, 10, 1.0, 8, True, 25.0, 75.0, 1.5, 99, 120, 4, 1.0, 150, 1, 0.2, 3.0, 0.6, 200, 0, False, 0.0, True, 30, 200, False, 60, 20, 0.5, 1.5, 10, 1, 0, True, '07:00', '20:00', True, True, 240, False, '22:00')),
    ('gold_m10_atr_3', 'Gold M10 ATR 3', 'gold_m10_atr', 'XAU', True, 'Loma_T15_Gold_M10_ATRentry_3of4_Sell_AllDay_H4', 0.32, (26113515, 1, 10, 8, 17, 14, 40, 2.0, 12, False, 15.0, 85.0, 99.0, 3, 120, 2, 0.25, 10, 1, 0.35, 1.5, 0.3, 50, 0, False, 0.0, True, 16388, 20, False, 60, 20, 2.0, 2.5, 10, 1, 0, False, '07:00', '20:00', True, True, 480, True, '23:00')),
    ('gold_m10_atr_4', 'Gold M10 ATR 4', 'gold_m10_atr', 'XAU', True, 'Loma_T15_Gold_M10_ATRentry_4of4_Sell_AllDay_H1', 0.39, (26113516, 1, 10, 10, 22, 14, 20, 1.0, 8, False, 15.0, 85.0, 99.0, 2, 240, 4, 0.4, 10, 1, 0.35, 2.0, 0.3, 50, 0, False, 0.0, True, 16385, 100, False, 60, 20, 0.5, 1.5, 10, 1, 0, False, '07:00', '20:00', True, True, 120, True, '23:00')),
    ('gold_m10_percent_1', 'Gold M10 Percent 1', 'gold_m10_percent', 'XAU', True, 'Loma_T15_Gold_M10_Percent_1of4_Both_1200-2000_M30', 0.48, (26113509, 0, 10, 12, 26, 5, 10, 3.0, 8, False, 20.0, 80.0, 1.0, 99, 120, 1, 1.5, 10, 1, 0.0, 2.0, 1.5, 50, 0, False, 0.0, True, 30, 100, False, 60, 20, 0.1, 0.2, 10, 2, 0, True, '12:00', '20:00', True, True, 1440, True, '21:00')),
    ('gold_m10_percent_2', 'Gold M10 Percent 2', 'gold_m10_percent', 'XAU', True, 'Loma_T15_Gold_M10_Percent_2of4_Buy_1200-1630_NoFilter', 0.4, (26113510, 2, 10, 12, 26, 10, 40, 2.0, 5, True, 20.0, 80.0, 1.5, 99, 240, 4, 1.5, 30, 1, 0.2, 2.0, 0.6, 100, 0, False, 0.0, False, 16388, 50, False, 60, 20, 0.4, 0.1, 10, 2, 0, True, '12:00', '16:30', True, True, 240, True, '23:00')),
    ('gold_m10_percent_3', 'Gold M10 Percent 3', 'gold_m10_percent', 'XAU', True, 'Loma_T15_Gold_M10_Percent_3of4_Both_0700-2000_H1', 0.38, (26113511, 0, 10, 10, 22, 14, 20, 1.5, 5, False, 20.0, 80.0, 1.0, 2, 120, 2, 0.25, 100, 1, 0.1, 2.0, 0.6, 50, 0, False, 0.0, True, 16385, 100, False, 60, 20, 0.2, 0.2, 10, 2, 0, True, '07:00', '20:00', True, True, 120, True, '21:00')),
    ('gold_m10_percent_4', 'Gold M10 Percent 4', 'gold_m10_percent', 'XAU', True, 'Loma_T15_Gold_M10_Percent_4of4_Sell_AllDay_H1', 0.34, (26113512, 1, 10, 8, 17, 7, 10, 1.5, 3, False, 15.0, 85.0, 0.8, 2, 120, 4, 0.8, 10, 1, 0.1, 2.0, 0.6, 50, 0, False, 0.0, True, 16385, 200, False, 60, 20, 0.2, 0.2, 10, 2, 0, False, '07:00', '20:00', True, True, 480, True, '21:00')),
    ('gold_m10_bollinger_1', 'Gold M10 Bollinger 1', 'gold_m10_bollinger', 'XAU', True, 'Loma_S48_Gold_M10_Bollinger_1of5_Both_0700-2000_H4', 0.53, (26122806, 0, 10, 12, 26, 5, 40, 3.0, 3, False, 25.0, 75.0, 0.6, 2, 100000, 4, 0.8, 10, 1, 0.35, 3.0, 0.6, 30, 0, False, 0.0, True, 16388, 200, False, 60, 20, 0.5, 0.5, 10, 10, 1, True, '07:00', '20:00', True, True, 480, True, '23:00')),
    ('gold_m10_bollinger_2', 'Gold M10 Bollinger 2', 'gold_m10_bollinger', 'XAU', True, 'Loma_S48_Gold_M10_Bollinger_2of5_Buy_AllDay_H4', 0.49, (26122807, 2, 10, 10, 22, 10, 10, 2.5, 5, False, 15.0, 85.0, 99.0, 2, 80, 4, 1.0, 30, 1, 0.0, 3.0, 1.5, 200, 0, False, 0.0, True, 16388, 200, False, 60, 20, 1.0, 0.5, 10, 10, 0, False, '07:00', '20:00', True, True, 1440, False, '22:00')),
    ('gold_m10_bollinger_3', 'Gold M10 Bollinger 3', 'gold_m10_bollinger', 'XAU', True, 'Loma_S48_Gold_M10_Bollinger_3of5_Both_1200-2000_NoFilter', 0.33, (26122808, 0, 10, 8, 17, 7, 20, 2.0, 12, False, 20.0, 80.0, 1.5, 99, 40, 2, 0.25, 30, 1, 0.35, 1.5, 0.6, 100, 0, False, 0.0, False, 16388, 100, False, 60, 20, 0.5, 0.5, 10, 10, 1, True, '12:00', '20:00', True, True, 240, False, '22:00')),
    ('gold_m10_bollinger_4', 'Gold M10 Bollinger 4', 'gold_m10_bollinger', 'XAU', True, 'Loma_S48_Gold_M10_Bollinger_4of5_Both_1200-1630_M30', 0.49, (26122809, 0, 10, 10, 22, 14, 20, 2.0, 5, False, 20.0, 80.0, 0.8, 2, 240, 3, 0.8, 150, 1, 0.1, 3.0, 1.5, 50, 0, False, 0.0, True, 30, 200, False, 60, 20, 0.0, 0.5, 10, 10, 1, True, '12:00', '16:30', True, True, 240, False, '22:00')),
    ('gold_m10_bollinger_5', 'Gold M10 Bollinger 5', 'gold_m10_bollinger', 'XAU', True, 'Loma_S48_Gold_M10_Bollinger_5of5_Both_0700-2000_D1', 0.48, (26122810, 0, 10, 10, 22, 14, 20, 2.5, 3, True, 20.0, 80.0, 99.0, 99, 120, 4, 1.0, 150, 1, 0.1, 3.0, 0.8, 100, 0, False, 0.0, True, 16408, 20, False, 60, 20, 1.0, 0.5, 10, 10, 1, True, '07:00', '20:00', True, True, 0, False, '22:00')),
    ('gold_m10_pivots_1', 'Gold M10 Pivots 1', 'gold_m10_pivots', 'XAU', True, 'Loma_S48_Gold_M10_Pivots_1of3_Both_0700-1200_NoFilter', 0.35, (26122811, 0, 10, 10, 22, 10, 20, 1.0, 3, True, 15.0, 85.0, 1.0, 99, 80, 4, 1.0, 10, 1, 0.0, 3.0, 0.6, 30, 0, False, 0.0, False, 16388, 200, False, 60, 20, 1.0, 0.5, 10, 12, 5, True, '07:00', '12:00', True, True, 240, True, '23:00')),
    ('gold_m10_pivots_2', 'Gold M10 Pivots 2', 'gold_m10_pivots', 'XAU', True, 'Loma_S48_Gold_M10_Pivots_2of3_Both_0700-2000_H1', 0.48, (26122812, 0, 10, 12, 26, 5, 10, 2.5, 12, True, 25.0, 75.0, 1.0, 3, 120, 2, 1.0, 10, 1, 0.1, 3.0, 0.8, 50, 0, False, 0.0, True, 16385, 20, False, 60, 20, 1.0, 0.5, 10, 12, 2, True, '07:00', '20:00', True, True, 60, False, '22:00')),
    ('gold_m10_pivots_3', 'Gold M10 Pivots 3', 'gold_m10_pivots', 'XAU', True, 'Loma_S48_Gold_M10_Pivots_3of3_Both_AllDay_NoFilter', 0.31, (26122813, 0, 10, 8, 17, 10, 40, 2.5, 8, True, 25.0, 75.0, 1.0, 99, 80, 4, 0.6, 10, 0, 0.0, 3.0, 1.5, 30, 0, False, 0.0, False, 16388, 200, False, 60, 20, 0.5, 0.5, 10, 12, 2, False, '07:00', '20:00', True, True, 240, True, '22:00')),
    ('gold_m15_percent_1', 'Gold M15 Percent 1', 'gold_m15_percent', 'XAU', True, 'Loma_S48_Gold_M15_Percent_1of1_Both_1200-2000_H1', 0.47, (26122814, 0, 15, 8, 17, 14, 10, 2.0, 12, False, 25.0, 75.0, 0.6, 99, 120, 1, 0.25, 150, 1, 0.1, 2.0, 0.3, 200, 0, False, 0.0, True, 16385, 50, False, 60, 20, 0.4, 0.2, 10, 2, 0, True, '12:00', '20:00', True, True, 1440, True, '22:00')),
    ('gold_m30_pivots_1', 'Gold M30 Pivots 1', 'gold_m30_pivots', 'XAU', True, 'Loma_BT_Gold_M30_Pivots_1of2_Buy_0700-2000_NoFilter', 0.74, (26118119, 2, 30, 8, 17, 14, 20, 2.0, 12, False, 15.0, 85.0, 0.8, 99, 120, 1, 1.5, 60, 1, 0.1, 3.0, 0.8, 50, 0, False, 0.0, False, 16388, 50, False, 60, 20, 0.0, 0.5, 10, 12, 3, True, '07:00', '20:00', True, True, 120, True, '23:00')),
    ('gold_m30_pivots_2', 'Gold M30 Pivots 2', 'gold_m30_pivots', 'XAU', True, 'Loma_BT_Gold_M30_Pivots_2of2_Both_AllDay_H4', 0.62, (26118120, 0, 30, 8, 17, 10, 20, 2.5, 12, False, 25.0, 75.0, 1.5, 2, 240, 1, 0.4, 30, 1, 0.0, 3.0, 0.6, 30, 0, False, 0.0, True, 16388, 20, False, 60, 20, 1.0, 0.5, 10, 12, 2, False, '07:00', '20:00', True, True, 1440, True, '22:00')),
    ('btc_m2_atr_1', 'BTC M2 ATR 1', 'btc_m2_atr', 'BTC', True, 'Loma_T15_BTC_M2_ATRentry_1of3_Both_1200-1630_D1', 0.35, (26113604, 0, 2, 16, 35, 10, 10, 3.0, 3, False, 25.0, 75.0, 1.0, 99, 80, 4, 1.0, 5000, 1, 0.2, 1.5, 0.3, 7000, 0, False, 0.0, True, 16408, 200, False, 3000, 1000, 3.0, 1.5, 200, 1, 0, True, '12:00', '16:30', False, True, 480, True, '22:00')),
    ('btc_m2_atr_2', 'BTC M2 ATR 2', 'btc_m2_atr', 'BTC', True, 'Loma_T15_BTC_M2_ATRentry_2of3_Sell_1200-1630_H4', 0.32, (26113605, 1, 2, 16, 35, 5, 10, 2.5, 8, True, 25.0, 75.0, 1.0, 99, 100000, 3, 0.4, 5000, 1, 0.35, 2.0, 1.0, 3500, 0, False, 0.0, True, 16388, 50, False, 3000, 1000, 1.0, 0.5, 200, 1, 0, True, '12:00', '16:30', False, True, 240, False, '22:00')),
    ('btc_m2_atr_3', 'BTC M2 ATR 3', 'btc_m2_atr', 'BTC', True, 'Loma_T15_BTC_M2_ATRentry_3of3_Sell_1200-1630_D1', 0.36, (26113606, 1, 2, 16, 35, 5, 10, 3.0, 12, True, 20.0, 80.0, 99.0, 99, 240, 1, 0.6, 5000, 1, 0.2, 1.0, 0.8, 1000, 0, False, 0.0, True, 16408, 20, False, 3000, 1000, 3.0, 0.5, 200, 1, 0, True, '12:00', '16:30', False, True, 120, True, '22:00')),
    ('btc_m2_percent_1', 'BTC M2 Percent 1', 'btc_m2_percent', 'BTC', True, 'Loma_S48_BTC_M2_Percent_1of1_Buy_0700-1200_H1', 0.19, (26122815, 2, 2, 8, 17, 5, 40, 3.0, 5, True, 20.0, 80.0, 0.6, 99, 80, 4, 1.0, 500, 1, 0.1, 3.0, 1.5, 3500, 0, False, 0.0, True, 16385, 200, False, 3000, 1000, 0.1, 0.2, 200, 2, 0, True, '07:00', '12:00', False, True, 0, True, '21:00')),
    ('btc_m2_stepped_1', 'BTC M2 Stepped 1', 'btc_m2_stepped', 'BTC', True, 'Loma_S48_BTC_M2_Step_1of1_Buy_0700-1200_H4', 0.25, (26122816, 2, 2, 16, 35, 10, 10, 2.0, 8, False, 25.0, 75.0, 1.5, 3, 240, 2, 0.25, 5000, 1, 0.2, 3.0, 1.0, 7000, 0, False, 0.0, True, 16388, 50, False, 3000, 1000, 1.0, 0.5, 200, 4, 0, True, '07:00', '12:00', False, True, 0, True, '23:00')),
    ('btc_m2_sar_1', 'BTC M2 SAR 1', 'btc_m2_sar', 'BTC', True, 'Loma_T15_BTC_M2_PSAR_1of3_Both_1200-1630_H4', 0.26, (26113601, 0, 2, 16, 35, 10, 10, 3.0, 3, True, 20.0, 80.0, 0.6, 2, 120, 2, 0.25, 2000, 1, 0.35, 3.0, 0.3, 1000, 0, False, 0.0, True, 16388, 50, False, 3000, 1000, 0.5, 0.5, 200, 9, 1, True, '12:00', '16:30', False, True, 120, False, '22:00')),
    ('btc_m2_sar_2', 'BTC M2 SAR 2', 'btc_m2_sar', 'BTC', True, 'Loma_T15_BTC_M2_PSAR_2of3_Buy_0700-1200_M30', 0.2, (26113602, 2, 2, 10, 22, 14, 10, 2.5, 8, False, 25.0, 75.0, 1.0, 99, 120, 3, 0.25, 3500, 1, 0.0, 3.0, 0.3, 1000, 0, False, 0.0, True, 30, 20, False, 3000, 1000, 1.0, 0.5, 200, 9, 2, True, '07:00', '12:00', False, True, 480, False, '22:00')),
    ('btc_m2_sar_3', 'BTC M2 SAR 3', 'btc_m2_sar', 'BTC', True, 'Loma_T15_BTC_M2_PSAR_3of3_Sell_1200-1630_H1', 0.27, (26113603, 1, 2, 16, 35, 14, 10, 3.0, 8, True, 20.0, 80.0, 1.5, 2, 240, 4, 0.8, 1000, 1, 0.2, 2.0, 1.5, 2000, 0, False, 0.0, True, 16385, 50, False, 3000, 1000, 1.0, 0.5, 200, 9, 0, True, '12:00', '16:30', False, True, 1440, True, '22:00')),
    ('btc_m2_chandelier_1', 'BTC M2 Chandelier 1', 'btc_m2_chandelier', 'BTC', True, 'Loma_S48_BTC_M2_Chandelier_1of1_Buy_0700-1200_M30', 0.18, (26122817, 2, 2, 8, 17, 5, 20, 1.5, 8, True, 25.0, 75.0, 1.5, 1, 120, 3, 0.25, 500, 1, 0.0, 3.0, 1.5, 3500, 0, False, 0.0, True, 30, 200, False, 3000, 1000, 0.5, 1.5, 200, 5, 0, True, '07:00', '12:00', False, True, 0, False, '22:00')),
    ('btc_m3_percent_1', 'BTC M3 Percent 1', 'btc_m3_percent', 'BTC', True, 'Loma_S48_BTC_M3_Percent_1of1_Buy_0700-1200_M30', 0.35, (26122818, 2, 3, 16, 35, 7, 20, 1.5, 5, True, 20.0, 80.0, 99.0, 2, 40, 3, 1.0, 3500, 1, 0.0, 3.0, 0.8, 1000, 0, False, 0.0, True, 30, 100, False, 3000, 1000, 0.1, 0.1, 200, 2, 0, True, '07:00', '12:00', False, True, 480, True, '21:00')),
    ('btc_m3_pivots_1', 'BTC M3 Pivots 1', 'btc_m3_pivots', 'BTC', True, 'Loma_S48_BTC_M3_Pivots_1of3_Buy_0700-1200_M30', 0.29, (26122819, 2, 3, 16, 35, 14, 40, 1.5, 12, True, 20.0, 80.0, 1.0, 3, 100000, 3, 1.5, 500, 1, 0.0, 2.0, 1.0, 3500, 0, False, 0.0, True, 30, 200, False, 3000, 1000, 0.0, 0.5, 200, 12, 3, True, '07:00', '12:00', False, True, 1440, True, '22:00')),
    ('btc_m3_pivots_2', 'BTC M3 Pivots 2', 'btc_m3_pivots', 'BTC', True, 'Loma_S48_BTC_M3_Pivots_2of3_Buy_0700-1200_NoFilter', 0.47, (26122820, 2, 3, 16, 35, 5, 40, 3.0, 5, False, 15.0, 85.0, 0.6, 2, 100000, 4, 1.5, 5000, 1, 0.0, 3.0, 1.0, 1000, 0, False, 0.0, False, 16388, 200, False, 3000, 1000, 0.5, 0.5, 200, 12, 2, True, '07:00', '12:00', False, True, 240, True, '21:00')),
    ('btc_m3_pivots_3', 'BTC M3 Pivots 3', 'btc_m3_pivots', 'BTC', True, 'Loma_S48_BTC_M3_Pivots_3of3_Buy_0700-1200_H4', 0.35, (26122821, 2, 3, 16, 35, 5, 10, 1.5, 3, True, 15.0, 85.0, 99.0, 99, 240, 3, 1.0, 3500, 1, 0.1, 3.0, 0.3, 1000, 0, False, 0.0, True, 16388, 50, False, 3000, 1000, 0.0, 0.5, 200, 12, 3, True, '07:00', '12:00', False, True, 240, False, '22:00')),
    ('btc_m3_sma_1', 'BTC M3 SMA 1', 'btc_m3_sma', 'BTC', True, 'Loma_S48_BTC_M3_SMA_1of3_Buy_0700-1200_M15', 0.29, (26122822, 2, 3, 16, 35, 10, 40, 1.5, 3, False, 25.0, 75.0, 0.6, 2, 240, 1, 0.4, 500, 1, 0.1, 3.0, 0.6, 1000, 0, False, 0.0, True, 15, 100, False, 3000, 1000, 0.0, 0.5, 200, 8, 50, True, '07:00', '12:00', False, True, 240, False, '22:00')),
    ('btc_m3_sma_2', 'BTC M3 SMA 2', 'btc_m3_sma', 'BTC', True, 'Loma_S48_BTC_M3_SMA_2of3_Buy_0700-1200_M30', 0.39, (26122823, 2, 3, 16, 35, 5, 10, 2.0, 5, False, 15.0, 85.0, 0.8, 99, 80, 2, 0.6, 5000, 1, 0.35, 3.0, 0.3, 2000, 0, False, 0.0, True, 30, 50, False, 3000, 1000, 0.0, 0.5, 200, 8, 20, True, '07:00', '12:00', False, True, 60, True, '22:00')),
    ('btc_m3_sma_3', 'BTC M3 SMA 3', 'btc_m3_sma', 'BTC', True, 'Loma_S48_BTC_M3_SMA_3of3_Buy_0700-1200_H4', 0.32, (26122824, 2, 3, 16, 35, 10, 40, 1.25, 12, True, 20.0, 80.0, 99.0, 99, 40, 3, 1.0, 1000, 1, 0.0, 2.0, 0.6, 2000, 0, False, 0.0, True, 16388, 20, False, 3000, 1000, 0.5, 0.5, 200, 8, 10, True, '07:00', '12:00', False, True, 0, True, '23:00')),
    ('btc_m3_sar_1', 'BTC M3 SAR 1', 'btc_m3_sar', 'BTC', True, 'Loma_S48_BTC_M3_PSAR_1of2_Sell_1200-1630_H1', 0.37, (26122825, 1, 3, 16, 35, 10, 20, 2.5, 3, True, 20.0, 80.0, 99.0, 3, 100000, 3, 0.8, 3500, 1, 0.1, 3.0, 0.3, 3500, 0, False, 0.0, True, 16385, 50, False, 3000, 1000, 0.5, 0.5, 200, 9, 1, True, '12:00', '16:30', False, True, 480, True, '21:00')),
    ('btc_m3_sar_2', 'BTC M3 SAR 2', 'btc_m3_sar', 'BTC', True, 'Loma_S48_BTC_M3_PSAR_2of2_Buy_0700-1200_NoFilter', 0.32, (26122826, 2, 3, 16, 35, 10, 20, 1.5, 12, True, 20.0, 80.0, 0.8, 1, 80, 1, 0.25, 3500, 1, 0.35, 2.0, 1.5, 2000, 0, False, 0.0, False, 16388, 20, False, 3000, 1000, 0.0, 0.5, 200, 9, 0, True, '07:00', '12:00', False, True, 0, True, '23:00')),
    ('btc_m3_candles_1', 'BTC M3 Candles 1', 'btc_m3_candles', 'BTC', True, 'Loma_T15_BTC_M3_Candles_1of3_Sell_1200-2000_H1', 0.36, (26113607, 1, 3, 16, 35, 7, 20, 3.0, 3, False, 20.0, 80.0, 99.0, 3, 120, 2, 0.8, 500, 1, 0.35, 1.0, 0.3, 7000, 0, False, 0.0, True, 16385, 50, False, 3000, 1000, 0.5, 0.5, 200, 6, 2, True, '12:00', '20:00', False, True, 120, True, '21:00')),
    ('btc_m3_candles_2', 'BTC M3 Candles 2', 'btc_m3_candles', 'BTC', True, 'Loma_T15_BTC_M3_Candles_2of3_Buy_0700-1200_M15', 0.24, (26113608, 2, 3, 8, 17, 10, 20, 3.0, 8, False, 25.0, 75.0, 1.0, 3, 40, 1, 0.4, 3500, 1, 0.35, 2.0, 0.6, 7000, 0, False, 0.0, True, 15, 200, False, 3000, 1000, 0.0, 0.5, 200, 6, 13, True, '07:00', '12:00', False, True, 0, True, '21:00')),
    ('btc_m3_candles_3', 'BTC M3 Candles 3', 'btc_m3_candles', 'BTC', True, 'Loma_T15_BTC_M3_Candles_3of3_Buy_0700-1200_NoFilter', 0.29, (26113609, 2, 3, 16, 35, 14, 20, 1.5, 8, True, 25.0, 75.0, 99.0, 3, 120, 1, 0.6, 1000, 1, 0.2, 2.0, 1.0, 3500, 0, False, 0.0, False, 16388, 100, False, 3000, 1000, 0.0, 0.5, 200, 6, 5, True, '07:00', '12:00', False, True, 60, True, '21:00')),
    ('btc_m3_chandelier_1', 'BTC M3 Chandelier 1', 'btc_m3_chandelier', 'BTC', True, 'Loma_S48_BTC_M3_Chandelier_1of2_Buy_0700-1200_M15', 0.31, (26122827, 2, 3, 16, 35, 7, 40, 1.25, 8, False, 25.0, 75.0, 0.8, 1, 40, 4, 0.8, 1000, 1, 0.1, 3.0, 0.6, 1000, 0, False, 0.0, True, 15, 200, False, 3000, 1000, 0.0, 3.0, 200, 5, 0, True, '07:00', '12:00', False, True, 120, True, '23:00')),
    ('btc_m3_chandelier_2', 'BTC M3 Chandelier 2', 'btc_m3_chandelier', 'BTC', True, 'Loma_S48_BTC_M3_Chandelier_2of2_Both_0700-1200_D1', 0.31, (26122828, 0, 3, 16, 35, 7, 20, 2.0, 5, False, 15.0, 85.0, 1.0, 1, 100000, 1, 0.25, 2000, 1, 0.1, 2.0, 1.5, 3500, 0, False, 0.0, True, 16408, 20, False, 3000, 1000, 1.0, 1.5, 200, 5, 0, True, '07:00', '12:00', False, True, 480, True, '21:00')),
    ('btc_m3_risk_1', 'BTC M3 Risk 1', 'btc_m3_risk', 'BTC', True, 'Loma_S48_BTC_M3_Risk_1of1_Buy_0700-1200_M30', 0.28, (26122829, 2, 3, 16, 35, 7, 20, 1.0, 5, True, 20.0, 80.0, 0.6, 3, 240, 2, 1.5, 3500, 1, 0.1, 2.0, 0.3, 3500, 0, False, 0.0, True, 30, 50, False, 3000, 1000, 2.0, 1.0, 200, 0, 0, True, '07:00', '12:00', False, True, 60, False, '22:00')),
    ('btc_m3_atr_1', 'BTC M3 ATR 1', 'btc_m3_atr', 'BTC', True, 'Loma_S48_BTC_M3_ATRentry_1of1_Buy_0700-2000_H4', 0.37, (26122830, 2, 3, 16, 35, 14, 10, 2.0, 5, True, 25.0, 75.0, 0.8, 2, 80, 3, 1.5, 3500, 1, 0.0, 3.0, 0.8, 3500, 0, False, 0.0, True, 16388, 20, False, 3000, 1000, 1.0, 1.0, 200, 1, 0, True, '07:00', '20:00', False, True, 60, False, '22:00')),
    ('btc_m3_bollinger_1', 'BTC M3 Bollinger 1', 'btc_m3_bollinger', 'BTC', True, 'Loma_S48_BTC_M3_Bollinger_1of2_Buy_0700-1200_M30', 0.34, (26122831, 2, 3, 16, 35, 10, 40, 1.5, 12, True, 15.0, 85.0, 0.6, 3, 40, 1, 1.0, 1000, 1, 0.1, 1.5, 0.6, 2000, 0, False, 0.0, True, 30, 100, False, 3000, 1000, 0.5, 0.5, 200, 10, 1, True, '07:00', '12:00', False, True, 480, True, '23:00')),
    ('btc_m3_bollinger_2', 'BTC M3 Bollinger 2', 'btc_m3_bollinger', 'BTC', True, 'Loma_S48_BTC_M3_Bollinger_2of2_Both_0700-1200_H1', 0.38, (26122832, 0, 3, 16, 35, 5, 40, 2.0, 12, False, 15.0, 85.0, 99.0, 1, 80, 4, 0.4, 5000, 1, 0.0, 3.0, 0.8, 1000, 0, False, 0.0, True, 16385, 200, False, 3000, 1000, 1.0, 0.5, 200, 10, 1, True, '07:00', '12:00', False, True, 0, False, '22:00')),
    ('btc_m5_chandelier_1', 'BTC M5 Chandelier 1', 'btc_m5_chandelier', 'BTC', True, 'Loma_S48_BTC_M5_Chandelier_1of1_Buy_0700-1200_H4', 0.35, (26122833, 2, 5, 10, 22, 5, 20, 2.5, 8, False, 15.0, 85.0, 0.6, 3, 80, 1, 1.5, 1000, 1, 0.0, 2.0, 1.0, 3500, 0, False, 0.0, True, 16388, 20, False, 3000, 1000, 0.5, 3.0, 200, 5, 0, True, '07:00', '12:00', False, True, 60, False, '22:00')),
    ('btc_m5_ema_1', 'BTC M5 EMA 1', 'btc_m5_ema', 'BTC', True, 'Loma_S48_BTC_M5_EMA_1of1_Sell_1200-2000_M15', 0.58, (26122834, 1, 5, 16, 35, 7, 20, 2.5, 3, True, 15.0, 85.0, 1.0, 99, 80, 2, 1.0, 5000, 1, 0.0, 1.5, 0.6, 2000, 0, False, 0.0, True, 15, 100, False, 3000, 1000, 0.5, 0.5, 200, 7, 34, True, '12:00', '20:00', False, True, 1440, True, '21:00')),
    ('btc_m5_risk_1', 'BTC M5 Risk 1', 'btc_m5_risk', 'BTC', True, 'Loma_S48_BTC_M5_Risk_1of2_Both_0700-1200_NoFilter', 0.32, (26122835, 0, 5, 10, 22, 5, 20, 2.0, 5, True, 25.0, 75.0, 99.0, 1, 100000, 1, 1.5, 3500, 0, 0.1, 3.0, 1.0, 1000, 0, False, 0.0, False, 16388, 100, False, 3000, 1000, 2.0, 1.5, 200, 0, 0, True, '07:00', '12:00', False, True, 1440, True, '23:00')),
    ('btc_m5_risk_2', 'BTC M5 Risk 2', 'btc_m5_risk', 'BTC', True, 'Loma_S48_BTC_M5_Risk_2of2_Buy_0700-1200_H1', 0.32, (26122836, 2, 5, 10, 22, 10, 10, 1.5, 3, False, 25.0, 75.0, 1.0, 3, 40, 1, 0.8, 1000, 1, 0.2, 2.0, 0.8, 3500, 0, False, 0.0, True, 16385, 100, False, 3000, 1000, 2.0, 1.5, 200, 0, 0, True, '07:00', '12:00', False, True, 240, True, '22:00')),
    ('btc_m5_candles_1', 'BTC M5 Candles 1', 'btc_m5_candles', 'BTC', True, 'Loma_T15_BTC_M5_Candles_1of3_Sell_0700-2000_H1', 0.41, (26113610, 1, 5, 12, 26, 14, 40, 3.0, 8, False, 25.0, 75.0, 1.0, 99, 120, 2, 1.5, 500, 1, 0.2, 2.0, 0.6, 3500, 0, False, 0.0, True, 16385, 200, False, 3000, 1000, 0.5, 0.5, 200, 6, 1, True, '07:00', '20:00', False, True, 240, True, '23:00')),
    ('btc_m5_candles_2', 'BTC M5 Candles 2', 'btc_m5_candles', 'BTC', True, 'Loma_T15_BTC_M5_Candles_2of3_Both_0700-2000_D1', 0.63, (26113611, 0, 5, 16, 35, 7, 40, 2.5, 3, False, 20.0, 80.0, 1.5, 2, 40, 4, 1.0, 3500, 1, 0.2, 1.5, 0.6, 3500, 0, False, 0.0, True, 16408, 50, False, 3000, 1000, 0.0, 0.5, 200, 6, 8, True, '07:00', '20:00', False, True, 0, True, '22:00')),
    ('btc_m5_candles_3', 'BTC M5 Candles 3', 'btc_m5_candles', 'BTC', True, 'Loma_T15_BTC_M5_Candles_3of3_Both_0700-1200_M15', 0.34, (26113612, 0, 5, 12, 26, 5, 40, 3.0, 8, False, 15.0, 85.0, 1.0, 99, 120, 2, 0.25, 1000, 1, 0.0, 2.0, 0.6, 1000, 0, False, 0.0, True, 15, 100, False, 3000, 1000, 0.5, 0.5, 200, 6, 5, True, '07:00', '12:00', False, True, 1440, False, '22:00')),
    ('btc_m5_htf_candle_1', 'BTC M5 HTF candle 1', 'btc_m5_htf_candle', 'BTC', True, 'Loma_T15_BTC_M5_HTFcandle_1of4_Both_1200-2000_H1', 0.59, (26113626, 0, 5, 16, 35, 7, 10, 1.5, 8, True, 25.0, 75.0, 99.0, 3, 40, 2, 0.6, 3500, 1, 0.2, 2.0, 1.5, 3500, 0, False, 0.0, True, 16385, 200, False, 3000, 1000, 1.0, 0.5, 200, 11, 15, True, '12:00', '20:00', False, True, 1440, True, '21:00')),
    ('btc_m5_htf_candle_2', 'BTC M5 HTF candle 2', 'btc_m5_htf_candle', 'BTC', True, 'Loma_T15_BTC_M5_HTFcandle_2of4_Sell_0700-2000_M15', 0.37, (26113627, 1, 5, 16, 35, 14, 10, 1.5, 3, False, 20.0, 80.0, 1.5, 99, 80, 2, 0.25, 2000, 1, 0.1, 2.0, 1.5, 3500, 0, False, 0.0, True, 15, 200, False, 3000, 1000, 0.0, 0.5, 200, 11, 60, True, '07:00', '20:00', False, True, 0, True, '23:00')),
    ('btc_m5_htf_candle_3', 'BTC M5 HTF candle 3', 'btc_m5_htf_candle', 'BTC', True, 'Loma_T15_BTC_M5_HTFcandle_3of4_Sell_0700-2000_NoFilter', 0.47, (26113628, 1, 5, 16, 35, 14, 20, 2.5, 3, True, 20.0, 80.0, 0.6, 2, 80, 1, 0.4, 1000, 1, 0.0, 2.0, 0.8, 7000, 0, False, 0.0, False, 16388, 50, False, 3000, 1000, 0.5, 0.5, 200, 11, 60, True, '07:00', '20:00', False, True, 480, True, '23:00')),
    ('btc_m5_htf_candle_4', 'BTC M5 HTF candle 4', 'btc_m5_htf_candle', 'BTC', True, 'Loma_T15_BTC_M5_HTFcandle_4of4_Buy_0700-1200_M15', 0.36, (26113629, 2, 5, 12, 26, 10, 40, 2.5, 8, True, 25.0, 75.0, 1.0, 99, 120, 1, 0.6, 1000, 1, 0.2, 1.0, 0.3, 7000, 0, False, 0.0, True, 15, 200, False, 3000, 1000, 0.0, 0.5, 200, 11, 30, True, '07:00', '12:00', False, True, 120, True, '21:00')),
    ('btc_m5_percent_1', 'BTC M5 Percent 1', 'btc_m5_percent', 'BTC', True, 'Loma_S48_BTC_M5_Percent_1of2_Both_0700-1200_H4', 0.32, (26122837, 0, 5, 10, 22, 14, 10, 1.0, 12, False, 15.0, 85.0, 99.0, 2, 100000, 3, 0.25, 5000, 1, 0.35, 3.0, 0.8, 7000, 0, False, 0.0, True, 16388, 100, False, 3000, 1000, 0.2, 0.03, 200, 2, 0, True, '07:00', '12:00', False, True, 1440, False, '22:00')),
    ('btc_m5_percent_2', 'BTC M5 Percent 2', 'btc_m5_percent', 'BTC', True, 'Loma_S48_BTC_M5_Percent_2of2_Both_0700-1200_M30', 0.44, (26122838, 0, 5, 10, 22, 7, 20, 2.5, 5, True, 25.0, 75.0, 0.8, 1, 120, 4, 1.0, 5000, 1, 0.35, 2.0, 0.3, 7000, 0, False, 0.0, True, 30, 50, False, 3000, 1000, 0.05, 0.1, 200, 2, 0, True, '07:00', '12:00', False, True, 240, True, '22:00')),
    ('btc_m5_sma_1', 'BTC M5 SMA 1', 'btc_m5_sma', 'BTC', True, 'Loma_T15_BTC_M5_SMA_1of6_Sell_1200-2000_M30', 0.62, (26113613, 1, 5, 16, 35, 5, 10, 2.5, 3, False, 20.0, 80.0, 1.0, 3, 80, 1, 0.6, 1000, 1, 0.0, 2.0, 0.6, 7000, 0, False, 0.0, True, 30, 100, False, 3000, 1000, 0.5, 0.5, 200, 8, 10, True, '12:00', '20:00', False, True, 1440, True, '21:00')),
    ('btc_m5_sma_2', 'BTC M5 SMA 2', 'btc_m5_sma', 'BTC', True, 'Loma_T15_BTC_M5_SMA_2of6_Buy_0700-1200_M30', 0.34, (26113614, 2, 5, 12, 26, 10, 10, 3.0, 8, True, 25.0, 75.0, 0.8, 99, 240, 1, 0.4, 2000, 1, 0.1, 2.0, 1.0, 1000, 0, False, 0.0, True, 30, 100, False, 3000, 1000, 0.0, 0.5, 200, 8, 50, True, '07:00', '12:00', False, True, 240, True, '21:00')),
    ('btc_m5_sma_3', 'BTC M5 SMA 3', 'btc_m5_sma', 'BTC', True, 'Loma_T15_BTC_M5_SMA_3of6_Buy_0700-1200_M15', 0.37, (26113615, 2, 5, 8, 17, 14, 10, 2.0, 3, True, 25.0, 75.0, 0.8, 3, 80, 4, 1.0, 5000, 1, 0.1, 3.0, 0.3, 7000, 0, False, 0.0, True, 15, 20, False, 3000, 1000, 0.5, 0.5, 200, 8, 50, True, '07:00', '12:00', False, True, 240, True, '22:00')),
    ('btc_m5_sma_4', 'BTC M5 SMA 4', 'btc_m5_sma', 'BTC', True, 'Loma_T15_BTC_M5_SMA_4of6_Both_0700-1200_M30', 0.3, (26113616, 0, 5, 12, 26, 14, 20, 1.25, 3, True, 25.0, 75.0, 0.8, 3, 100000, 4, 0.25, 2000, 1, 0.1, 3.0, 1.0, 7000, 0, False, 0.0, True, 30, 20, False, 3000, 1000, 0.5, 0.5, 200, 8, 50, True, '07:00', '12:00', False, True, 0, True, '21:00')),
    ('btc_m5_sma_5', 'BTC M5 SMA 5', 'btc_m5_sma', 'BTC', True, 'Loma_T15_BTC_M5_SMA_5of6_Sell_1200-2000_H4', 0.51, (26113617, 1, 5, 16, 35, 7, 10, 1.5, 3, True, 15.0, 85.0, 1.0, 99, 80, 3, 1.5, 1000, 1, 0.1, 1.0, 0.95, 1000, 0, False, 0.0, True, 16388, 200, False, 3000, 1000, 0.0, 0.5, 200, 8, 50, True, '12:00', '20:00', False, True, 240, True, '21:00')),
    ('btc_m5_sma_6', 'BTC M5 SMA 6', 'btc_m5_sma', 'BTC', True, 'Loma_T15_BTC_M5_SMA_6of6_Both_1200-2000_D1', 0.29, (26113618, 0, 5, 8, 17, 5, 20, 1.0, 3, True, 15.0, 85.0, 0.6, 99, 120, 6, 0.4, 2000, 1, 0.0, 3.0, 0.6, 2000, 0, False, 0.0, True, 16408, 100, False, 3000, 1000, 0.5, 0.5, 200, 8, 50, True, '12:00', '20:00', False, True, 0, True, '21:00')),
    ('btc_m5_atr_1', 'BTC M5 ATR 1', 'btc_m5_atr', 'BTC', True, 'Loma_S48_BTC_M5_ATRentry_1of1_Both_0700-1200_D1', 0.4, (26122839, 0, 5, 10, 22, 10, 20, 2.5, 12, True, 20.0, 80.0, 0.6, 1, 240, 2, 1.5, 1000, 1, 0.1, 1.5, 0.3, 1000, 0, False, 0.0, True, 16408, 100, False, 3000, 1000, 0.5, 2.5, 200, 1, 0, True, '07:00', '12:00', False, True, 240, True, '23:00')),
    ('btc_m5_bollinger_1', 'BTC M5 Bollinger 1', 'btc_m5_bollinger', 'BTC', True, 'Loma_T15_BTC_M5_Bollinger_1of3_Buy_0700-1200_M15', 0.39, (26113623, 2, 5, 12, 26, 5, 10, 2.5, 8, True, 20.0, 80.0, 0.6, 99, 100000, 1, 0.4, 5000, 1, 0.1, 3.0, 1.5, 2000, 0, False, 0.0, True, 15, 200, False, 3000, 1000, 0.0, 0.5, 200, 10, 0, True, '07:00', '12:00', False, True, 1440, True, '21:00')),
    ('btc_m5_bollinger_2', 'BTC M5 Bollinger 2', 'btc_m5_bollinger', 'BTC', True, 'Loma_T15_BTC_M5_Bollinger_2of3_Sell_0700-1200_NoFilter', 0.33, (26113624, 1, 5, 8, 17, 10, 20, 1.25, 3, False, 20.0, 80.0, 99.0, 1, 120, 1, 0.4, 5000, 1, 0.2, 3.0, 1.5, 1000, 0, False, 0.0, False, 16388, 100, False, 3000, 1000, 0.5, 0.5, 200, 10, 0, True, '07:00', '12:00', False, True, 1440, True, '22:00')),
    ('btc_m5_bollinger_3', 'BTC M5 Bollinger 3', 'btc_m5_bollinger', 'BTC', True, 'Loma_T15_BTC_M5_Bollinger_3of3_Sell_0700-2000_M30', 0.48, (26113625, 1, 5, 16, 35, 5, 20, 3.0, 12, True, 20.0, 80.0, 0.8, 2, 80, 3, 1.0, 500, 1, 0.35, 1.5, 1.0, 1000, 0, False, 0.0, True, 30, 100, False, 3000, 1000, 0.5, 0.5, 200, 10, 0, True, '07:00', '20:00', False, True, 1440, False, '22:00')),
    ('btc_m5_hump_1', 'BTC M5 Hump 1', 'btc_m5_hump', 'BTC', True, 'Loma_S48_BTC_M5_Hump_1of4_Sell_0700-2000_NoFilter', 0.5, (26122840, 1, 5, 16, 35, 7, 20, 3.0, 3, False, 15.0, 85.0, 0.8, 2, 80, 3, 0.4, 3500, 1, 0.1, 1.5, 1.0, 1000, 0, False, 0.0, False, 16388, 100, False, 3000, 1000, 0.0, 0.5, 200, 13, 0, True, '07:00', '20:00', False, True, 1440, True, '23:00')),
    ('btc_m5_hump_2', 'BTC M5 Hump 2', 'btc_m5_hump', 'BTC', True, 'Loma_S48_BTC_M5_Hump_2of4_Both_0700-1200_H4', 0.32, (26122841, 0, 5, 10, 22, 5, 20, 2.5, 8, False, 15.0, 85.0, 0.8, 3, 240, 4, 0.4, 3500, 0, 0.0, 1.0, 0.8, 7000, 0, False, 0.0, True, 16388, 20, False, 3000, 1000, 1.0, 0.5, 200, 13, 0, True, '07:00', '12:00', False, True, 0, True, '23:00')),
    ('btc_m5_hump_3', 'BTC M5 Hump 3', 'btc_m5_hump', 'BTC', True, 'Loma_S48_BTC_M5_Hump_3of4_Buy_0700-1200_NoFilter', 0.39, (26122842, 2, 5, 8, 17, 7, 20, 2.5, 8, True, 20.0, 80.0, 1.5, 99, 40, 4, 0.6, 5000, 1, 0.35, 3.0, 0.8, 7000, 0, False, 0.0, False, 16388, 20, False, 3000, 1000, 1.0, 0.5, 200, 13, 0, True, '07:00', '12:00', False, True, 480, True, '22:00')),
    ('btc_m5_hump_4', 'BTC M5 Hump 4', 'btc_m5_hump', 'BTC', True, 'Loma_S48_BTC_M5_Hump_4of4_Buy_0700-1200_M15', 0.38, (26122843, 2, 5, 8, 17, 7, 10, 3.0, 12, False, 20.0, 80.0, 0.8, 99, 120, 6, 1.0, 3500, 1, 0.2, 1.5, 1.0, 3500, 0, False, 0.0, True, 15, 20, False, 3000, 1000, 0.0, 0.5, 200, 13, 0, True, '07:00', '12:00', False, True, 120, False, '22:00')),
    ('btc_m5_profit_lock_1', 'BTC M5 Profit lock 1', 'btc_m5_profit_lock', 'BTC', True, 'Loma_T15_BTC_M5_ProfitLock_1of4_Sell_0700-2000_M15', 0.29, (26113619, 1, 5, 10, 22, 14, 40, 2.5, 8, False, 20.0, 80.0, 0.8, 2, 240, 4, 0.25, 1000, 1, 0.35, 3.0, 0.3, 3500, 0, False, 0.0, True, 15, 200, False, 3000, 1000, 0.5, 0.5, 200, 3, 0, True, '07:00', '20:00', False, True, 1440, False, '22:00')),
    ('btc_m5_profit_lock_2', 'BTC M5 Profit lock 2', 'btc_m5_profit_lock', 'BTC', True, 'Loma_T15_BTC_M5_ProfitLock_2of4_Sell_1200-1630_M15', 0.34, (26113620, 1, 5, 10, 22, 14, 40, 3.0, 12, False, 15.0, 85.0, 1.0, 99, 120, 2, 1.0, 2000, 1, 0.1, 2.0, 0.8, 3500, 0, False, 0.0, True, 15, 200, False, 3000, 1000, 1.5, 0.5, 200, 3, 0, True, '12:00', '16:30', False, True, 240, True, '22:00')),
    ('btc_m5_profit_lock_3', 'BTC M5 Profit lock 3', 'btc_m5_profit_lock', 'BTC', True, 'Loma_T15_BTC_M5_ProfitLock_3of4_Both_0700-1200_M30', 0.38, (26113621, 0, 5, 12, 26, 10, 10, 3.0, 8, False, 25.0, 75.0, 1.5, 99, 240, 2, 1.5, 1000, 1, 0.1, 3.0, 0.6, 7000, 0, False, 0.0, True, 30, 20, False, 3000, 1000, 0.5, 0.3, 200, 3, 0, True, '07:00', '12:00', False, True, 240, True, '21:00')),
    ('btc_m5_profit_lock_4', 'BTC M5 Profit lock 4', 'btc_m5_profit_lock', 'BTC', True, 'Loma_T15_BTC_M5_ProfitLock_4of4_Both_0700-1200_H4', 0.33, (26113622, 0, 5, 12, 26, 5, 10, 1.0, 8, False, 25.0, 75.0, 1.0, 1, 240, 3, 1.0, 500, 1, 0.1, 1.5, 0.3, 3500, 0, False, 0.0, True, 16388, 200, False, 3000, 1000, 0.5, 0.7, 200, 3, 0, True, '07:00', '12:00', False, True, 120, True, '23:00')),
    ('btc_m5_sar_1', 'BTC M5 SAR 1', 'btc_m5_sar', 'BTC', True, 'Loma_S48_BTC_M5_PSAR_1of3_Buy_0700-1200_M15', 0.3, (26122844, 2, 5, 8, 17, 10, 40, 1.25, 12, True, 15.0, 85.0, 99.0, 2, 240, 6, 1.0, 500, 1, 0.2, 1.5, 0.3, 1000, 0, False, 0.0, True, 15, 200, False, 3000, 1000, 0.0, 0.5, 200, 9, 0, True, '07:00', '12:00', False, True, 60, True, '22:00')),
    ('btc_m5_sar_2', 'BTC M5 SAR 2', 'btc_m5_sar', 'BTC', True, 'Loma_S48_BTC_M5_PSAR_2of3_Both_0700-1200_M30', 0.33, (26122845, 0, 5, 8, 17, 10, 20, 2.5, 8, True, 15.0, 85.0, 0.8, 1, 80, 6, 1.5, 500, 1, 0.1, 3.0, 0.6, 7000, 0, False, 0.0, True, 30, 200, False, 3000, 1000, 0.5, 0.5, 200, 9, 1, True, '07:00', '12:00', False, True, 480, False, '22:00')),
    ('btc_m5_sar_3', 'BTC M5 SAR 3', 'btc_m5_sar', 'BTC', True, 'Loma_S48_BTC_M5_PSAR_3of3_Sell_0700-1200_NoFilter', 0.38, (26122846, 1, 5, 16, 35, 7, 20, 1.0, 5, False, 15.0, 85.0, 0.6, 2, 80, 3, 1.0, 2000, 1, 0.0, 1.0, 0.95, 7000, 0, False, 0.0, False, 16388, 200, False, 3000, 1000, 1.0, 0.5, 200, 9, 2, True, '07:00', '12:00', False, True, 480, True, '23:00')),
    ('btc_m5_stepped_1', 'BTC M5 Stepped 1', 'btc_m5_stepped', 'BTC', True, 'Loma_S48_BTC_M5_Step_1of3_Sell_0700-2000_H1', 0.53, (26122847, 1, 5, 16, 35, 10, 40, 3.0, 5, True, 20.0, 80.0, 0.8, 3, 80, 2, 1.0, 500, 1, 0.0, 2.0, 1.5, 2000, 0, False, 0.0, True, 16385, 50, False, 3000, 1000, 1.0, 0.5, 200, 4, 0, True, '07:00', '20:00', False, True, 120, True, '21:00')),
    ('btc_m5_stepped_2', 'BTC M5 Stepped 2', 'btc_m5_stepped', 'BTC', True, 'Loma_S48_BTC_M5_Step_2of3_Buy_1200-1630_M15', 0.29, (26122848, 2, 5, 8, 17, 5, 10, 1.5, 8, True, 25.0, 75.0, 0.6, 1, 120, 3, 0.6, 2000, 1, 0.0, 3.0, 0.3, 3500, 0, False, 0.0, True, 15, 100, False, 3000, 1000, 1.5, 0.5, 200, 4, 0, True, '12:00', '16:30', False, True, 120, True, '21:00')),
    ('btc_m5_stepped_3', 'BTC M5 Stepped 3', 'btc_m5_stepped', 'BTC', True, 'Loma_S48_BTC_M5_Step_3of3_Both_0700-1200_H4', 0.39, (26122849, 0, 5, 16, 35, 14, 10, 1.5, 12, False, 25.0, 75.0, 1.5, 99, 120, 2, 0.8, 1000, 1, 0.1, 1.5, 1.45, 2000, 0, False, 0.0, True, 16388, 50, False, 3000, 1000, 1.0, 0.5, 200, 4, 0, True, '07:00', '12:00', False, True, 240, True, '21:00')),
    ('btc_m10_ema_1', 'BTC M10 EMA 1', 'btc_m10_ema', 'BTC', True, 'Loma_T15_BTC_M10_EMA_1of2_Sell_AllDay_H4', 0.58, (26113630, 1, 10, 12, 26, 10, 10, 3.0, 3, True, 20.0, 80.0, 1.0, 1, 100000, 1, 1.0, 1000, 1, 0.2, 2.0, 1.0, 3500, 0, False, 0.0, True, 16388, 100, False, 3000, 1000, 0.5, 0.5, 200, 7, 34, False, '07:00', '20:00', False, True, 1440, True, '23:00')),
    ('btc_m10_ema_2', 'BTC M10 EMA 2', 'btc_m10_ema', 'BTC', True, 'Loma_T15_BTC_M10_EMA_2of2_Sell_AllDay_NoFilter', 0.53, (26113631, 1, 10, 12, 26, 5, 20, 2.0, 8, True, 25.0, 75.0, 99.0, 3, 40, 6, 0.4, 500, 1, 0.35, 2.0, 0.8, 1000, 0, False, 0.0, False, 16388, 50, False, 3000, 1000, 0.5, 0.5, 200, 7, 8, False, '07:00', '20:00', False, True, 1440, True, '23:00')),
    ('btc_m10_pivots_1', 'BTC M10 Pivots 1', 'btc_m10_pivots', 'BTC', True, 'Loma_T15_BTC_M10_Pivots_1of4_Both_0700-1200_D1', 0.45, (26113635, 0, 10, 10, 22, 5, 20, 1.5, 3, True, 20.0, 80.0, 1.0, 99, 80, 3, 0.6, 2000, 1, 0.0, 3.0, 1.5, 3500, 0, False, 0.0, True, 16408, 50, False, 3000, 1000, 0.0, 0.5, 200, 12, 3, True, '07:00', '12:00', False, True, 480, True, '23:00')),
    ('btc_m10_pivots_2', 'BTC M10 Pivots 2', 'btc_m10_pivots', 'BTC', True, 'Loma_T15_BTC_M10_Pivots_2of4_Sell_1200-2000_NoFilter', 0.61, (26113636, 1, 10, 12, 26, 7, 20, 3.0, 8, False, 25.0, 75.0, 99.0, 3, 240, 3, 1.5, 5000, 1, 0.2, 2.0, 0.3, 3500, 0, False, 0.0, False, 16388, 200, False, 3000, 1000, 0.0, 0.5, 200, 12, 2, True, '12:00', '20:00', False, True, 0, True, '22:00')),
    ('btc_m10_pivots_3', 'BTC M10 Pivots 3', 'btc_m10_pivots', 'BTC', True, 'Loma_T15_BTC_M10_Pivots_3of4_Sell_0700-2000_H4', 0.48, (26113637, 1, 10, 10, 22, 5, 10, 1.25, 8, True, 15.0, 85.0, 0.8, 3, 120, 2, 0.6, 1000, 1, 0.1, 3.0, 1.0, 1000, 0, False, 0.0, True, 16388, 100, False, 3000, 1000, 0.5, 0.5, 200, 12, 3, True, '07:00', '20:00', False, True, 60, True, '22:00')),
    ('btc_m10_pivots_4', 'BTC M10 Pivots 4', 'btc_m10_pivots', 'BTC', True, 'Loma_T15_BTC_M10_Pivots_4of4_Sell_AllDay_D1', 0.51, (26113638, 1, 10, 12, 26, 10, 40, 1.5, 3, False, 15.0, 85.0, 1.5, 1, 80, 4, 0.25, 500, 1, 0.35, 1.5, 0.8, 2000, 0, False, 0.0, True, 16408, 100, False, 3000, 1000, 0.5, 0.5, 200, 12, 3, False, '07:00', '20:00', False, True, 60, True, '22:00')),
    ('btc_m10_sma_1', 'BTC M10 SMA 1', 'btc_m10_sma', 'BTC', True, 'Loma_S48_BTC_M10_SMA_1of1_Sell_0700-2000_NoFilter', 0.49, (26122850, 1, 10, 12, 26, 7, 10, 1.0, 8, True, 15.0, 85.0, 0.6, 1, 240, 2, 0.6, 500, 1, 0.1, 3.0, 0.8, 7000, 0, False, 0.0, False, 16388, 100, False, 3000, 1000, 0.0, 0.5, 200, 8, 20, True, '07:00', '20:00', False, True, 480, True, '23:00')),
    ('btc_m10_hump_1', 'BTC M10 Hump 1', 'btc_m10_hump', 'BTC', True, 'Loma_S48_BTC_M10_Hump_1of2_Both_0700-2000_D1', 0.73, (26122851, 0, 10, 12, 26, 7, 20, 1.5, 12, False, 15.0, 85.0, 0.6, 1, 120, 4, 0.4, 5000, 1, 0.0, 3.0, 1.5, 3500, 0, False, 0.0, True, 16408, 20, False, 3000, 1000, 1.0, 0.5, 200, 13, 0, True, '07:00', '20:00', False, True, 60, True, '22:00')),
    ('btc_m10_hump_2', 'BTC M10 Hump 2', 'btc_m10_hump', 'BTC', True, 'Loma_S48_BTC_M10_Hump_2of2_Both_0700-2000_H4', 0.63, (26122852, 0, 10, 12, 26, 7, 10, 1.0, 5, False, 25.0, 75.0, 0.8, 1, 100000, 6, 1.5, 3500, 1, 0.0, 1.0, 0.3, 3500, 0, False, 0.0, True, 16388, 100, False, 3000, 1000, 0.0, 0.5, 200, 13, 0, True, '07:00', '20:00', False, True, 0, True, '22:00')),
    ('btc_m10_stepped_1', 'BTC M10 Stepped 1', 'btc_m10_stepped', 'BTC', True, 'Loma_T15_BTC_M10_Step_1of3_Sell_AllDay_H4', 0.51, (26113632, 1, 10, 12, 26, 5, 20, 1.0, 12, True, 15.0, 85.0, 1.0, 2, 120, 1, 1.0, 2000, 1, 0.0, 3.0, 1.0, 7000, 0, False, 0.0, True, 16388, 50, False, 3000, 1000, 0.5, 0.5, 200, 4, 0, False, '07:00', '20:00', False, True, 0, False, '22:00')),
    ('btc_m10_stepped_2', 'BTC M10 Stepped 2', 'btc_m10_stepped', 'BTC', True, 'Loma_T15_BTC_M10_Step_2of3_Sell_0700-2000_D1', 0.5, (26113633, 1, 10, 10, 22, 10, 20, 1.25, 3, True, 20.0, 80.0, 1.0, 2, 80, 3, 0.6, 500, 1, 0.1, 2.0, 0.6, 1000, 0, False, 0.0, True, 16408, 20, False, 3000, 1000, 1.5, 0.5, 200, 4, 0, True, '07:00', '20:00', False, True, 0, False, '22:00')),
    ('btc_m10_stepped_3', 'BTC M10 Stepped 3', 'btc_m10_stepped', 'BTC', True, 'Loma_T15_BTC_M10_Step_3of3_Both_0700-2000_H4', 0.52, (26113634, 0, 10, 8, 17, 10, 20, 2.0, 3, False, 25.0, 75.0, 99.0, 3, 40, 1, 0.6, 5000, 1, 0.2, 2.0, 0.3, 1000, 0, False, 0.0, True, 16388, 100, False, 3000, 1000, 1.5, 0.5, 200, 4, 0, True, '07:00', '20:00', False, True, 0, True, '21:00')),
    ('btc_m10_htf_candle_1', 'BTC M10 HTF candle 1', 'btc_m10_htf_candle', 'BTC', True, 'Loma_S48_BTC_M10_HTFcandle_1of4_Sell_1200-2000_NoFilter', 0.58, (26122853, 1, 10, 12, 26, 14, 40, 1.25, 3, False, 25.0, 75.0, 1.0, 3, 120, 6, 1.5, 5000, 1, 0.0, 2.0, 1.0, 2000, 0, False, 0.0, False, 16388, 20, False, 3000, 1000, 0.0, 0.5, 200, 11, 30, True, '12:00', '20:00', False, True, 0, True, '21:00')),
    ('btc_m10_htf_candle_2', 'BTC M10 HTF candle 2', 'btc_m10_htf_candle', 'BTC', True, 'Loma_S48_BTC_M10_HTFcandle_2of4_Sell_0700-2000_NoFilter', 0.54, (26122854, 1, 10, 12, 26, 7, 40, 1.0, 8, False, 25.0, 75.0, 1.0, 3, 240, 4, 0.6, 5000, 1, 0.2, 3.0, 0.6, 1000, 0, False, 0.0, False, 16388, 200, False, 3000, 1000, 0.0, 0.5, 200, 11, 240, True, '07:00', '20:00', False, True, 480, True, '23:00')),
    ('btc_m10_htf_candle_3', 'BTC M10 HTF candle 3', 'btc_m10_htf_candle', 'BTC', True, 'Loma_S48_BTC_M10_HTFcandle_3of4_Sell_0700-2000_M30', 0.52, (26122855, 1, 10, 12, 26, 5, 40, 1.5, 8, True, 25.0, 75.0, 1.5, 1, 120, 2, 0.4, 2000, 1, 0.2, 1.5, 0.3, 1000, 0, False, 0.0, True, 30, 50, False, 3000, 1000, 0.0, 0.5, 200, 11, 30, True, '07:00', '20:00', False, True, 240, True, '21:00')),
    ('btc_m10_htf_candle_4', 'BTC M10 HTF candle 4', 'btc_m10_htf_candle', 'BTC', True, 'Loma_S48_BTC_M10_HTFcandle_4of4_Both_1200-2000_H4', 0.64, (26122856, 0, 10, 8, 17, 5, 10, 2.5, 12, True, 20.0, 80.0, 1.5, 1, 40, 1, 1.0, 2000, 1, 0.2, 2.0, 0.6, 2000, 0, False, 0.0, True, 16388, 20, False, 3000, 1000, 0.0, 0.5, 200, 11, 60, True, '12:00', '20:00', False, True, 240, True, '22:00')),
    ('btc_m10_risk_1', 'BTC M10 Risk 1', 'btc_m10_risk', 'BTC', True, 'Loma_S48_BTC_M10_Risk_1of4_Both_AllDay_D1', 0.67, (26122857, 0, 10, 16, 35, 5, 10, 1.5, 12, True, 25.0, 75.0, 1.0, 1, 40, 6, 1.5, 5000, 1, 0.2, 3.0, 1.5, 1000, 0, False, 0.0, True, 16408, 50, False, 3000, 1000, 1.0, 1.5, 200, 0, 0, False, '07:00', '20:00', False, True, 1440, True, '23:00')),
    ('btc_m10_risk_2', 'BTC M10 Risk 2', 'btc_m10_risk', 'BTC', True, 'Loma_S48_BTC_M10_Risk_2of4_Sell_0700-2000_M30', 0.49, (26122858, 1, 10, 10, 22, 5, 20, 2.5, 5, True, 20.0, 80.0, 99.0, 2, 100000, 4, 0.4, 5000, 1, 0.0, 1.5, 1.0, 3500, 0, False, 0.0, True, 30, 20, False, 3000, 1000, 1.5, 0.3, 200, 0, 0, True, '07:00', '20:00', False, True, 0, True, '21:00')),
    ('btc_m10_risk_3', 'BTC M10 Risk 3', 'btc_m10_risk', 'BTC', True, 'Loma_S48_BTC_M10_Risk_3of4_Both_0700-1200_NoFilter', 0.46, (26122859, 0, 10, 10, 22, 7, 40, 1.5, 12, False, 15.0, 85.0, 99.0, 3, 40, 3, 0.6, 3500, 1, 0.1, 1.5, 0.8, 7000, 0, False, 0.0, False, 16388, 100, False, 3000, 1000, 0.5, 1.5, 200, 0, 0, True, '07:00', '12:00', False, True, 240, True, '23:00')),
    ('btc_m10_risk_4', 'BTC M10 Risk 4', 'btc_m10_risk', 'BTC', True, 'Loma_S48_BTC_M10_Risk_4of4_Sell_0700-2000_NoFilter', 0.53, (26122860, 1, 10, 12, 26, 10, 10, 1.5, 3, False, 20.0, 80.0, 0.6, 2, 80, 4, 0.8, 1000, 1, 0.0, 2.0, 0.6, 2000, 0, False, 0.0, False, 16388, 200, False, 3000, 1000, 2.0, 1.0, 200, 0, 0, True, '07:00', '20:00', False, True, 480, True, '21:00')),
    ('btc_m15_ema_1', 'BTC M15 EMA 1', 'btc_m15_ema', 'BTC', True, 'Loma_S48_BTC_M15_EMA_1of1_Sell_1200-2000_M30', 0.55, (26122861, 1, 15, 8, 17, 14, 20, 1.0, 3, True, 25.0, 75.0, 0.6, 2, 80, 2, 1.5, 5000, 1, 0.35, 1.0, 0.95, 7000, 0, False, 0.0, True, 30, 20, False, 3000, 1000, 0.0, 0.5, 200, 7, 34, True, '12:00', '20:00', False, True, 60, True, '23:00')),
    ('btc_m30_atr_1', 'BTC M30 ATR 1', 'btc_m30_atr', 'BTC', True, 'Loma_BT_BTC_M30_ATRentry_1of3_Buy_AllDay_NoFilter', 0.94, (26118217, 2, 30, 12, 26, 14, 10, 1.25, 3, False, 20.0, 80.0, 1.5, 2, 40, 6, 0.8, 5000, 1, 0.1, 1.5, 0.8, 7000, 0, False, 0.0, False, 16388, 100, False, 3000, 1000, 3.0, 2.5, 200, 1, 0, False, '07:00', '20:00', False, True, 120, False, '22:00')),
    ('btc_m30_atr_2', 'BTC M30 ATR 2', 'btc_m30_atr', 'BTC', True, 'Loma_BT_BTC_M30_ATRentry_2of3_Both_0700-2000_H4', 0.91, (26118218, 0, 30, 10, 22, 14, 10, 3.0, 8, True, 25.0, 75.0, 1.5, 99, 80, 3, 0.8, 2000, 1, 0.1, 2.0, 1.0, 7000, 0, False, 0.0, True, 16388, 200, False, 3000, 1000, 2.0, 1.0, 200, 1, 0, True, '07:00', '20:00', False, True, 240, True, '23:00')),
    ('btc_m30_atr_3', 'BTC M30 ATR 3', 'btc_m30_atr', 'BTC', True, 'Loma_BT_BTC_M30_ATRentry_3of3_Both_0700-2000_NoFilter', 0.8, (26118219, 0, 30, 10, 22, 14, 10, 3.0, 12, False, 15.0, 85.0, 99.0, 99, 240, 1, 0.25, 500, 1, 0.0, 1.5, 0.6, 7000, 0, False, 0.0, False, 16388, 50, False, 3000, 1000, 3.0, 1.0, 200, 1, 0, True, '07:00', '20:00', False, True, 1440, False, '22:00')),
    ('bitcoin_1', 'Bitcoin 1', 'bitcoin_1', 'BTC', False, 'Loma_BTC_H1_Best1_Both_AllDay_D1', 1.56, (26122501, 0, 16385, 10, 22, 5, 40, 1.25, 3, True, 15.0, 85.0, 0.8, 99, 120, 4, 0.25, 18276, 1, 0.1, 20.0, 1.0, 30461, 490000, True, 100000.0, True, 16408, 200, False, 3000, 1000, 1.0, 1.0, 200, 0, 0, False, '07:00', '20:00', False, False, 0, False, '22:00')),
    ('bitcoin_2', 'Bitcoin 2', 'bitcoin_2', 'BTC', False, 'Loma_BTC_H1_Best2_Both_AllDay_D1', 1.53, (26122502, 0, 16385, 10, 22, 10, 10, 3.0, 12, True, 15.0, 85.0, 0.8, 3, 40, 3, 0.6, 6092, 1, 0.1, 20.0, 1.0, 30461, 490000, True, 100000.0, True, 16408, 100, False, 3000, 1000, 1.0, 1.0, 200, 0, 0, False, '07:00', '20:00', False, False, 0, False, '22:00')),
    ('bitcoin_3', 'Bitcoin 3', 'bitcoin_3', 'BTC', False, 'Loma_BTC_H1_Best3_Both_AllDay_NoFilter', 1.3, (26122503, 0, 16385, 8, 17, 10, 20, 1.0, 12, False, 20.0, 80.0, 1.0, 2, 240, 4, 0.25, 18276, 1, 0.1, 20.0, 1.0, 60922, 490000, True, 100000.0, False, 16388, 200, False, 3000, 1000, 1.0, 1.0, 200, 0, 0, False, '07:00', '20:00', False, False, 0, False, '22:00')),
    ('bitcoin_4', 'Bitcoin 4', 'bitcoin_4', 'BTC', False, 'Loma_BTC_H1_Best4_Both_AllDay_D1', 1.82, (26122504, 0, 16385, 8, 17, 10, 20, 3.0, 12, True, 15.0, 85.0, 0.8, 99, 120, 1, 1.5, 18276, 1, 0.1, 20.0, 1.0, 18276, 490000, True, 100000.0, True, 16408, 100, False, 3000, 1000, 1.0, 1.0, 200, 0, 0, False, '07:00', '20:00', False, False, 0, False, '22:00')),
    ('bitcoin_5', 'Bitcoin 5', 'bitcoin_5', 'BTC', False, 'Loma_BTC_H1_Best5_Both_AllDay_H4', 1.56, (26122505, 0, 16385, 10, 22, 10, 10, 1.0, 8, True, 25.0, 75.0, 1.5, 1, 240, 6, 0.25, 6092, 1, 0.1, 20.0, 1.0, 18276, 490000, True, 100000.0, True, 16388, 50, False, 3000, 1000, 1.0, 1.0, 200, 0, 0, False, '07:00', '20:00', False, False, 0, False, '22:00')),
    ('bitcoin_30min', 'Bitcoin 30min', 'bitcoin_30min', 'BTC', False, 'Loma_WF_BTC_M30_xlzc_stoch_01_Buy_AllDay_NoFilter', 0.92, (26113701, 2, 30, 12, 26, 7, 20, 1.25, 5, False, 20.0, 80.0, 1.0, 99, 80, 1, 0.8, 2000, 1, 0.2, 3.0, 0.6, 10000, 0, True, 72408.79, False, 16388, 100, True, 3000, 1000, 1.0, 0.5, 200, 0, 0, False, '07:00', '20:00', False, True, 0, True, '21:00')),
    ('gold_1', 'Gold 1', 'gold_1', 'XAU', False, 'Loma_Gold_H1_Best1_Both_AllDay_D1', 1.37, (26122506, 0, 16385, 12, 26, 5, 20, 2.0, 3, False, 15.0, 85.0, 0.6, 99, 120, 6, 0.8, 97, 1, 0.1, 20.0, 1.0, 97, 19600, True, 4000.0, True, 16408, 50, False, 60, 20, 1.0, 1.0, 10, 0, 0, False, '07:00', '20:00', False, False, 0, False, '22:00')),
    ('gold_2', 'Gold 2', 'gold_2', 'XAU', False, 'Loma_Gold_H1_Best2_Both_AllDay_H4', 1.83, (26122507, 0, 16385, 16, 35, 7, 20, 2.0, 12, True, 15.0, 85.0, 1.5, 99, 100000, 6, 0.8, 194, 1, 0.1, 20.0, 1.0, 291, 19600, True, 4000.0, True, 16388, 200, False, 60, 20, 1.0, 1.0, 10, 0, 0, False, '07:00', '20:00', False, False, 0, False, '22:00')),
    ('gold_3', 'Gold 3', 'gold_3', 'XAU', False, 'Loma_Gold_H1_Best3_Both_AllDay_H4', 1.43, (26122508, 0, 16385, 16, 35, 10, 40, 1.0, 3, True, 25.0, 75.0, 0.8, 99, 100000, 3, 0.8, 48, 1, 0.1, 20.0, 1.0, 970, 19600, True, 4000.0, True, 16388, 20, False, 60, 20, 1.0, 1.0, 10, 0, 0, False, '07:00', '20:00', False, False, 0, False, '22:00')),
    ('gold_4', 'Gold 4', 'gold_4', 'XAU', False, 'Loma_Gold_H1_Best4_Both_AllDay_NoFilter', 1.73, (26122509, 0, 16385, 12, 26, 10, 10, 3.0, 8, False, 25.0, 75.0, 1.5, 1, 240, 6, 0.8, 97, 1, 0.1, 20.0, 1.0, 485, 19600, True, 4000.0, False, 16388, 200, False, 60, 20, 1.0, 1.0, 10, 0, 0, False, '07:00', '20:00', False, False, 0, False, '22:00')),
    ('gold_5', 'Gold 5', 'gold_5', 'XAU', False, 'Loma_Gold_H1_Best5_Both_AllDay_D1', 1.3, (26122510, 0, 16385, 12, 26, 10, 40, 2.0, 5, False, 20.0, 80.0, 1.5, 3, 240, 4, 0.25, 48, 1, 0.1, 20.0, 1.0, 485, 19600, True, 4000.0, True, 16408, 50, False, 60, 20, 1.0, 1.0, 10, 0, 0, False, '07:00', '20:00', False, False, 0, False, '22:00')),
]]
# ---- end of strategies ----

#: Own magic number = the preset's number + this. So the EA and this program never touch each other's trades.
OWN = 10_000_000
#: What this program does not do. A strategy that asks for it is refused, never traded differently from its preset.
ONLY = dict(AutoScalePoints=True, Stoch_Slowing=1, HumpWarmupBars=3000, SkipBigPullback=True, MaxLotSize=0, SkipIfBelowMinLot=True, MaxEntryDelaySeconds=0)

M1, M2, M3, M5, M10, M15, M30, H1, H4, D1 = 1, 2, 3, 5, 10, 15, 30, 16385, 16388, 16408          # MT5's own numbers for the charts
SECONDS = {M1: 60, M2: 120, M3: 180, M5: 300, M10: 600, M15: 900, M30: 1800, H1: 3600, H4: 14400, D1: 86400}
CHART = {**{m: f"{m}-minute" for m in (M2, M3, M5, M10, M15, M30)}, H1: "1-hour", H4: "4-hour", D1: "daily"}
#: The EA's trailing systems (TrailMode). RISK and STEP look at every price, the others once a minute.
RISK, ATR_ENTRY, PERCENT, PROFIT_LOCK, STEP, CHANDELIER, CANDLES, EMA, SMA, PSAR, BOLLINGER, HTF_CANDLE, PIVOTS, HUMP = range(14)
BARS = 3000              # HumpWarmupBars: the rules are run over this many closed bars every time
WARM = 600               # bars before those, so that the averages have settled
LOOK = 0.5               # seconds between two looks at the market
LATE = 120               # a signal is traded within this many seconds after trading began in the new bar, or not at all
MOVE, JUMP = 30, 0.05    # a stop is moved again after 30 seconds, or after PAUSE when it gets 0.05R better: thousands of changes a day could annoy a broker
PAUSE = 5                # least seconds between two requests for the same open trade; after a refusal 5, 10, 20, 40, then 60, and never again at the same price
SETTLE = 20              # seconds after a new connection in which MT5 may still be loading bars, trades and history: nothing new is decided in them
CENT = ("USC", "EUC", "GBC")                                                    # currencies of cent accounts
DEMO, REAL, HEDGING = 0, 2, 2                                                   # ACCOUNT_TRADE_MODE_*, ACCOUNT_MARGIN_MODE_RETAIL_HEDGING
BUY, SELL = 0, 1

DONE = (10008, 10009, 10010)                                                    # placed, done, partly done
AGAIN = (10004, 10020, 10021, 10024)                                            # new price, price changed, no price, too many requests: surely not carried out
UNSURE = (10011, 10012, 10031, "unsure")                                        # error, no answer in time, no connection: it may have been carried out
CLOSED, WRONG_FILLING, NO_CHANGE = 10018, 10030, 10025
WHY = {10004: "the price moved too fast", 10020: "the price moved too fast", 10021: "the broker gave no price", 10024: "the broker says: too many requests", 10006: "the broker rejected it", 10014: "the broker does not accept this lot size", 10016: "the broker does not accept the stop or the target",
       10017: "trading is switched off for this account or market", 10018: "the market is closed", 10019: "not enough free money (margin)",
       10026: "the broker does not allow automatic trading", 10027: "the Algo Trading button in MT5 is off", 10033: "too many orders",
       10034: "too much volume in this market", 10040: "too many open trades", 10044: "the broker only allows closing in this market"}


class Stop(Exception):
    """The program has to end. The text tells the user why."""


class NotReady(Exception):
    """MT5 or its data is not there at the moment. The program waits and tries again."""


# ------------------------------------------------------------------------------------------------ the rules of the EA
def ema(values, period):
    a = 2.0 / (period + 1.0); e = values[0]; out = []
    for v in values:
        e += a * (v - e); out.append(e)
    return out


def macd_line(close, fast, slow):
    return [f - s for f, s in zip(ema(close, fast), ema(close, slow))]


def stochastic(high, low, close, k):
    out = [None] * min(k - 1, len(close))
    for i in range(k - 1, len(close)):
        top, bottom = max(high[i - k + 1:i + 1]), min(low[i - k + 1:i + 1])
        out.append(100.0 * (close[i] - bottom) / (top - bottom) if top > bottom else 100.0)
    return out


def median(values):
    v = sorted(values); n = len(v)
    return v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2])


def last_signal(high, low, macd, stoch, x):
    """The EA's ProcessBar over all the bars given. Returns (side, stop reference) when the LAST bar is a signal, else None."""
    if len(macd) < 2 or macd[-1] is None or macd[-2] is None or (macd[-1] >= 0) == (macd[-2] >= 0): return None      # a signal needs a change of sign on the last bar
    history, times, min_bars = x["BigHumpHistory"], x["BigHumpMultiplier"], x["BigHumpMinBars"]
    need_stoch, stoch_low, stoch_high = x["RequireStochLevel"], x["StochLow"], x["StochHigh"]
    break_ratio, max_signals, max_age = x["TrendBreakRatio"], x["MaxSignalsPerBigHump"], x["TrendMaxBars"]
    pull_bars, pull_ratio, sides = x["PullbackMinBars"], x["PullbackMaxRatio"], x["TradeDirection"]
    may_sell, may_buy = sides in (0, 1), sides in (0, 2)
    inf = float("inf"); peaks = []; sign = 0; n = 0; peak = 0.0; hi = -inf; lo = inf; smin = 101.0; smax = -1.0
    seen_low = seen_high = False; trend = 0; anchor = 0.0; anchor_bar = -1; used = 0; signal = None
    for i, v in enumerate(macd):
        if v is None: continue
        signal = None; s = 1 if v >= 0 else -1
        if sign == 0: sign = s
        if s != sign:                                                           # the hump of this sign ended on the bar before
            big = len(peaks) >= 5 and peak >= times * median(peaks[-history:]) and n >= min_bars
            if big and need_stoch: big = smin <= stoch_low if sign < 0 else smax >= stoch_high
            alive = trend != 0 and used < max_signals and i - anchor_bar <= max_age and not big
            if alive and n >= pull_bars and peak <= pull_ratio * anchor:
                if trend < 0 and sign > 0 and may_sell and seen_low: signal = (-1, max(hi, high[i])); used += 1
                elif trend > 0 and sign < 0 and may_buy and seen_high: signal = (1, min(lo, low[i])); used += 1
            if big: trend = sign; anchor = peak; anchor_bar = i - 1; used = 0
            elif trend != 0 and sign == -trend and peak >= break_ratio * anchor: trend = 0
            if sign < 0: seen_low = True
            else: seen_high = True
            peaks.append(peak); sign = s; n = 0; peak = 0.0; hi = -inf; lo = inf; smin = 101.0; smax = -1.0
        n += 1; peak = max(peak, abs(v)); hi = max(hi, high[i]); lo = min(lo, low[i])
        if stoch[i] is not None: smin = min(smin, stoch[i]); smax = max(smax, stoch[i])
        if trend != 0 and sign == -trend and peak >= break_ratio * anchor: trend = 0
    return signal


def hump_levels(high, low, macd):
    """The low of the last finished hump below zero and the high of the last finished one above it (the EA's g_lastNegLo and g_lastPosHi). None: there was none."""
    found = {}; n = len(macd); end = n                                          # from the newest bar back; the running hump is not finished
    while end and len(found) < 2 and macd[end - 1] is not None:
        sign = macd[end - 1] >= 0; start = end - 1
        while start and macd[start - 1] is not None and (macd[start - 1] >= 0) == sign: start -= 1
        if end < n and sign not in found: found[sign] = max(high[start:end]) if sign else min(low[start:end])
        end = start
    return found.get(False), found.get(True)


def average_range(high, low, close):
    """Wilder's ATR(14) at the last of these bars, as the EA makes it."""
    atr = 0.0
    for k in range(1, len(close)):
        true = max(high[k] - low[k], abs(high[k] - close[k - 1]), abs(low[k] - close[k - 1])); atr = true if k == 1 else atr + (true - atr) / 14
    return atr


def parabolic(high, low, step, most):
    """The Parabolic SAR for the next bar: (price, True when it lies below the market)."""
    up = high[1] >= high[0]; far = high[1] if up else low[1]; sar = min(low[0], low[1]) if up else max(high[0], high[1]); speed = step
    for k in range(2, len(high)):
        if up and low[k] < sar: up, sar, far, speed = False, far, low[k], step
        elif not up and high[k] > sar: up, sar, far, speed = True, far, high[k], step
        elif up and high[k] > far: far = high[k]; speed = min(speed + step, most)
        elif not up and low[k] < far: far = low[k]; speed = min(speed + step, most)
        sar += speed * (far - sar); sar = min(sar, low[k], low[k - 1]) if up else max(sar, high[k], high[k - 1])
    return sar, up


def trail_level(mode, n, side, high, low, close):
    """The EA's TrailLevel: the price behind which a level system keeps the stop, from closed bars (the newest last). None: no level now, or too few bars."""
    edge, pick = (low, min) if side > 0 else (high, max)
    if mode == CANDLES: return pick(edge[-n:]) if len(edge) >= n else None
    if mode == EMA: k = max(500, 10 * n); return ema(close[-k:], n)[-1] if len(close) >= k else None
    if mode in (SMA, BOLLINGER):
        k = n if mode == SMA else 20
        if len(close) < k: return None
        c = close[-k:]; mean = sum(c) / k
        return mean if mode == SMA else mean - side * (2.0 if n else 1.0) * math.sqrt(sum((v - mean) ** 2 for v in c) / k)
    if mode == PSAR:
        if len(close) < 1000: return None
        sar, below = parabolic(high[-1000:], low[-1000:], *((0.02, 0.2), (0.01, 0.1), (0.04, 0.2))[n]); return sar if below == (side > 0) else None
    if mode == PIVOTS:                                                          # the last bar that stands out beyond n bars on each side of it
        first = max(0, len(edge) - 1000)
        for j in range(len(edge) - 1 - n, first + n - 1, -1):
            if all((edge[q] - edge[j]) * side > 0 for q in range(j - n, j + n + 1) if q != j): return edge[j]
    return None


def turned(side, high, low, close, x):
    """The EA's StochTurnCheck: the Stochastic (7, 1, 7) was at its extreme within the last bars and has turned."""
    k = stochastic(high, low, close, 7); last = k[-x["StochTurnBars"]:]; m = k[-1]
    if len(last) < x["StochTurnBars"] or None in last: return False
    line = sum(k[-7:]) / 7.0 if len(k) >= 7 and None not in k[-7:] else None
    if side < 0: return max(last) >= x["StochTurnHigh"] and ((line is not None and m < line) or m < x["StochTurnHigh"])
    return min(last) <= x["StochTurnLow"] and ((line is not None and m > line) or m > x["StochTurnLow"])


def price_of(tick): return tick.time_msc, tick.bid, tick.ask


def loose(price, grid, digits, up):
    """A stop on the broker's price grid, rounded away from the price, as the EA's TrailStopPrice."""
    q = price / grid; return round((math.floor(q + 1e-7) if up > 0 else math.ceil(q - 1e-7)) * grid, digits)


def on_grid(price, grid, digits):
    return round(math.floor(price / grid + 0.5) * grid, digits)


def scaled(x, price): return price / x["ReferencePrice"] if x["ScaleWithPrice"] else 1.0


def make_plan(side, ref, bid, ask, x, grid, digits, room, goal=None):
    """Entry, stop and target as the EA's BuildTradePlan makes them (points of 0.01). A text instead when the EA would not trade."""
    scale = scaled(x, bid); hump = x["TP_Mode"] == 0; near_goal = x["TP_Anticipation"]; buffer = x["SL_Buffer_Points"] * 0.01 * scale
    if side < 0:
        entry = bid; stop = on_grid(ref + buffer + max(0.0, ask - bid), grid, digits); risk = stop - entry
        if risk <= 0: return "the stop would not be above the price"
        target = on_grid(goal + near_goal * (entry - goal) + max(0.0, ask - bid) if hump else entry - x["TP_RR"] * risk, grid, digits); reward = entry - target; near = min(stop - ask, ask - target)
    else:
        entry = ask; stop = on_grid(ref - buffer, grid, digits); risk = entry - stop
        if risk <= 0: return "the stop would not be below the price"
        target = on_grid(goal - near_goal * (goal - entry) if hump else entry + x["TP_RR"] * risk, grid, digits); reward = target - entry; near = min(bid - stop, target - bid)
    if reward <= 0: return "the price is already past the target"
    if near <= room: return "the stop or the target is closer to the price than the broker allows"
    if risk / 0.01 < x["MinSL_Points"] * scale: return f"the stop is too close ({risk:.2f} away, the least is {x['MinSL_Points'] * 0.01 * scale:.2f})"
    if x["MaxSL_Points"] > 0 and risk / 0.01 > x["MaxSL_Points"] * scale: return f"the stop is too far ({risk:.2f} away, the most is {x['MaxSL_Points'] * 0.01 * scale:.2f})"
    if reward <= 0 or reward < x["MinRewardRisk"] * risk: return "the target is too close for this risk"
    return entry, stop, target


def minutes_of(text): return int(text[:2]) * 60 + int(text[3:])


def weekend_close(now, minutes):
    """The last Friday closing time at or before this moment."""
    day = now - now % 86400; t = day - (now // 86400 + 6) % 7 * 86400 + minutes * 60          # 1 January 1970 was a Thursday
    return t if t <= now else t - 7 * 86400


def day_end(opened, minutes):
    """The first closing time (minutes after midnight, MT5 time) after a trade was opened."""
    t = opened - opened % 86400 + minutes * 60
    return t if t > opened else t + 86400


# ------------------------------------------------------------------------------------------------ settings, notes, log
class Strategy:
    def __init__(self, row):
        x = self.x = dict(SAME, **row["inputs"]); self.key, self.name, self.kind, self.usual_stop, self.row = row["key"], row["name"], row["market"], row["usual_stop"], row["row"]
        for k, v in ONLY.items():
            if x[k] != v: raise Stop(f"{self.name}: this program cannot do {k} = {x[k]}")
        self.magic = x["MagicNumber"] + OWN; self.chart = x["TriggerTimeframe"]; self.higher = x["HTF_Timeframe"] if x["UseHTFFilter"] else None; self.no_entry_bar = None
        self.closes = minutes_of(x["EndOfDayTime"]) if x["CloseAtEndOfDay"] else None
        self.friday = minutes_of(x["WeekendCloseTime"]) if x["CloseBeforeWeekend"] else None; self.hours = (minutes_of(x["TradingHoursStart"]), minutes_of(x["TradingHoursEnd"])) if x["UseTradingHours"] else None; self.hold = x["MaxHoldMinutes"]

    def closed_now(self, t):
        """Why this strategy opens nothing at this time (MT5 time), or None."""
        m = t % 86400 // 60
        if self.hours:
            a, b = self.hours
            if not (a <= m < b if a <= b else m >= a or m < b): return f"it trades only from {a // 60:02d}:{a % 60:02d} to {b // 60:02d}:{b % 60:02d} MT5 time"
        if self.friday is not None and (t // 86400 + 4) % 7 == 5 and m >= self.friday: return "the weekend is near"


ROWS = list(dict.fromkeys(r["row"] for r in STRATEGIES))                         # the lines of settings.txt that switch strategies: one line is one row of the list, with one to six strategies
WORDS = ("no", "shadow", "trade")                                               # off, only on paper, on paper and in 4_TRADE
DEFAULTS = dict(trading=False, risk_percent=0.5, real_cent_account="", gold_symbol="auto", bitcoin_symbol="auto", stop_after_loss_percent=20.0, mt5_path="auto")


def read_settings(path):
    """settings.txt: name = value, one per line; everything after ; is a remark. Unknown names and odd values end the program."""
    values = dict(DEFAULTS, **{k: "no" for k in ROWS}); given = set()
    try:
        with open(path, "rb") as f: raw = f.read()
    except OSError: raise Stop("settings.txt is missing. It must be in the same folder as the program.")
    text = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig", errors="replace")
    for number, line in enumerate(text.splitlines(), 1):
        line = line.split(";")[0].strip()
        if not line: continue
        name, sep, v = line.partition("="); name, v = name.strip().lower(), v.strip().strip('"')
        if not sep or name not in values: raise Stop(f"settings.txt, line {number}: I do not understand this line. It must be a name from the original file, then = and a value. Remarks begin with ;")       # never repeat it: it may be a number or a password
        if name in given: raise Stop(f"settings.txt, line {number}: {name} is there twice.")
        given.add(name)
        if name in ROWS:
            if v.lower() not in WORDS: raise Stop(f"settings.txt, line {number}: write no, shadow or trade after {name}.")
            values[name] = v.lower()
        elif isinstance(values[name], bool):
            if v.lower() not in ("yes", "no"): raise Stop(f"settings.txt, line {number}: write yes or no after {name}.")
            values[name] = v.lower() == "yes"
        elif isinstance(values[name], float):
            try: values[name] = float(v.replace(",", ".").rstrip("% "))
            except ValueError: raise Stop(f"settings.txt, line {number}: write a number after {name}.")
        else: values[name] = os.path.expandvars(v) if name == "mt5_path" and v else v or DEFAULTS[name]
    lost = [k for k in ROWS if k not in given]
    if lost: raise Stop(f"settings.txt: the line of {lost[0]} is missing. Write \"{lost[0]} = no\" to switch it off, or \"{lost[0]} = shadow\".")
    if not 0.01 <= values["risk_percent"] <= 2.0: raise Stop("settings.txt: risk_percent must be between 0.01 and 2.")
    if not 0 <= values["stop_after_loss_percent"] <= 90: raise Stop("settings.txt: stop_after_loss_percent must be between 0 and 90.")
    if values["real_cent_account"] and not values["real_cent_account"].isdigit(): raise Stop("settings.txt: real_cent_account must be only the digits of the account number.")
    return values


class Memory:
    """What has to survive a restart: one small file per account. The account number is not in it, nor in its name."""

    def __init__(self, path, keep, blank):
        self.keep = keep; self.path = path; self.d = blank; self.broken = False
        for n in range(30):
            try:
                with open(self.path, encoding="utf-8") as f: self.d.update(json.load(f))
                return
            except FileNotFoundError: return
            except ValueError:
                self.broken = True
                try: keep and os.replace(self.path, self.path + ".broken"); return
                except OSError:                                                 # another program holds the file: after three seconds go on, save() below says whether that matters
                    if n == 29: return
                    time.sleep(0.1)
            except OSError: time.sleep(0.1)                                     # a virus scanner or a backup may hold the file for a moment
        raise Stop("I cannot read my own notes: another program holds a file with .json at the end of its name in my folder. Start again in a minute.")

    def save(self):
        if not self.keep: return True                                           # only the trading program writes: a check beside it must not disturb it
        for n in range(5):
            try:
                with open(self.path + ".new", "w", encoding="utf-8") as f: json.dump(self.d, f, indent=1); f.flush(); os.fsync(f.fileno())          # really on the disk: a power cut must not leave an empty file
                os.replace(self.path + ".new", self.path); return True
            except OSError: time.sleep(0.1)                                     # a virus scanner may hold the file for a moment
        return False


class Diary:
    """Prints a line and adds it to the log of the day. Never writes the account number, name or password."""

    def __init__(self, folder, clock=time, name="mirador"):
        self.folder = os.path.join(folder, "logs"); self.clock = clock; self.name = name          # shadow mode has a log of its own: it can run beside 4_TRADE

    def __call__(self, text):
        now = self.clock.localtime(); line = f"{time.strftime('%Y-%m-%d %H:%M:%S', now)}  {'SHADOW  ' if self.name == 'shadow' else ''}{text}"; print(line, flush=True)
        try:
            os.makedirs(self.folder, exist_ok=True)
            with open(os.path.join(self.folder, f"{self.name}_{time.strftime('%Y-%m-%d', now)}.txt"), "a", encoding="utf-8") as f: f.write(line.replace(os.path.expanduser("~"), "%USERPROFILE%") + "\n")          # no Windows user name in the log
        except OSError: pass


def hhmm(t): return time.strftime("%H:%M", time.gmtime(t))
def day_hhmm(t): return time.strftime("%Y-%m-%d %H:%M", time.gmtime(t))


# ------------------------------------------------------------------------------------------------ Windows
def open_terminals():
    """(path, portable) of every MT5 that is open on this PC. The program only joins an open MT5, it never starts one:
    a terminal that starts would also start whatever else is on its charts."""
    import ctypes
    from ctypes import wintypes as w
    k = ctypes.WinDLL("kernel32", use_last_error=True); ps = ctypes.WinDLL("psapi"); nt = ctypes.WinDLL("ntdll"); P = ctypes.POINTER
    k.OpenProcess.restype = w.HANDLE; k.OpenProcess.argtypes = (w.DWORD, w.BOOL, w.DWORD); k.CloseHandle.argtypes = (w.HANDLE,)
    k.QueryFullProcessImageNameW.argtypes = (w.HANDLE, w.DWORD, w.LPWSTR, P(w.DWORD)); nt.NtQueryInformationProcess.argtypes = (w.HANDLE, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong, P(ctypes.c_ulong))
    ids = (w.DWORD * 8192)(); used = w.DWORD(); ps.EnumProcesses(ids, ctypes.sizeof(ids), ctypes.byref(used)); found = {}
    for pid in ids[:used.value // 4]:
        h = k.OpenProcess(0x1000, False, pid)                                   # PROCESS_QUERY_LIMITED_INFORMATION
        if not h: continue
        name = ctypes.create_unicode_buffer(2048); n = w.DWORD(2048)
        if k.QueryFullProcessImageNameW(h, 0, name, ctypes.byref(n)) and name.value.lower().endswith("\\terminal64.exe"):
            line = ctypes.create_string_buffer(65536); got = ctypes.c_ulong()  # the command line, only to see whether MT5 runs in portable mode; it is never shown
            ok = nt.NtQueryInformationProcess(h, 60, line, 65536, ctypes.byref(got)) == 0
            found[name.value] = ok and "/portable" in line.raw[16:got.value].decode("utf-16-le", errors="ignore").lower()
        k.CloseHandle(h)
    return sorted(found.items())


def python_link(path):
    """False when this MT5 surely has no link for Python at the moment: it is just starting or closing, or the link is switched off.
    This must be asked first, because MetaTrader5.initialize() STARTS terminal64.exe when it finds no link. Same name and same calls as in that package (5.0.6231)."""
    if os.name != "nt": return True
    import ctypes
    from ctypes import wintypes as w
    k = ctypes.WinDLL("kernel32", use_last_error=True); u = ctypes.WinDLL("user32"); k.CreateFileW.restype = w.HANDLE; k.CreateFileW.argtypes = (w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE)
    k.GetFinalPathNameByHandleW.argtypes = (w.HANDLE, w.LPWSTR, w.DWORD, w.DWORD); k.CloseHandle.argtypes = (w.HANDLE,); k.WaitNamedPipeW.argtypes = (w.LPCWSTR, w.DWORD); u.CharLowerW.argtypes = (w.LPWSTR,); u.CharLowerW.restype = ctypes.c_void_p
    name = ctypes.create_unicode_buffer(2048); h = k.CreateFileW(path, 0, 7, None, 3, 0, None)
    if not k.GetFinalPathNameByHandleW(h, name, 2048, 0): name.value = "\\\\?\\" + path
    k.CloseHandle(h); u.CharLowerW(name); pipe = "\\\\.\\pipe\\MT5.Terminal." + hashlib.sha256(name.value.encode("utf-16-le")).hexdigest().upper()
    return bool(k.WaitNamedPipeW(pipe, 1)) or ctypes.get_last_error() != 2     # ERROR_FILE_NOT_FOUND


def code_of(a): return hashlib.sha256(f"{a.server}|{a.login}".encode()).hexdigest()[:10]          # stands for the account in the names of files


def only_copy(account, shadow=False):
    """False when this program already runs for this account on this PC, in the same mode. The lock ends with the program. Its name for trading is that of the first version: old and new never trade side by side."""
    if os.name != "nt": return True
    import ctypes
    k = ctypes.WinDLL("kernel32", use_last_error=True); k.CreateMutexW.restype = ctypes.c_void_p
    only_copy.lock = k.CreateMutexW(None, False, f"Local\\{'Mirador_shadow' if shadow else 'Loma_MT5_Python'}_{account}")
    return bool(only_copy.lock) and ctypes.get_last_error() != 183             # ERROR_ALREADY_EXISTS; no handle at all: the other copy runs "as administrator"


def prepare_window():
    """Keeps the PC awake while the program runs, and stops a click into the window from freezing it."""
    try: sys.stdout.reconfigure(errors="replace")
    except AttributeError: pass
    if os.name != "nt": return
    import ctypes
    from ctypes import wintypes as w
    k = ctypes.WinDLL("kernel32"); k.SetThreadExecutionState(0x80000001)        # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
    k.GetStdHandle.restype = w.HANDLE; k.GetConsoleMode.argtypes = (w.HANDLE, ctypes.POINTER(w.DWORD)); k.SetConsoleMode.argtypes = (w.HANDLE, w.DWORD)
    h = k.GetStdHandle(w.DWORD(-10 & 0xFFFFFFFF)); mode = w.DWORD()
    if k.GetConsoleMode(h, ctypes.byref(mode)): k.SetConsoleMode(h, (mode.value & ~0x0040) | 0x0080)       # quick edit off


# ------------------------------------------------------------------------------------------------ the program
class Group:
    """The strategies that read the same bars: one market, one chart."""

    def __init__(self, symbol, chart, strategies):
        self.symbol, self.chart, self.strategies, self.seconds, self.done, self.missing_since = symbol, chart, strategies, SECONDS[chart], None, None


class Bot:
    def __init__(self, mt5, settings, mode, say, clock=time, folder=HERE, terminals=open_terminals, python_link=python_link):
        self.m, self.set, self.mode, self.say, self.clock, self.folder, self.terminals, self.python_link = mt5, settings, mode, say, clock, folder, terminals, python_link
        self.all = [Strategy(r) for r in STRATEGIES]; self.on = [s for s in self.all if settings[s.row] == "trade" or settings[s.row] == "shadow" and mode != "trade"]; self.by_magic = {s.magic: s for s in self.all}
        self.linked = False; self.login = None; self.path = None; self.mem = None; self.trouble = None; self.blocked = None; self.waiting = []; self.pause = {}; self.moved = {}; self.said = set(); self.infos = {}; self.missing = {}; self.groups = []; self.ready = False; self.fill = {}; self.refused = {}; self.asked = {}; self.stood = {}; self.since = self.looked = 0.0; self.new = False; self.here = {}; self.away = {}; self.back = {}; self.failed = {}; self.told = {}; self.fresh = False; self.judged = {}; self.bests = {}; self.held = {}; self.closed = {}; self.count = [None, 0, 0]
        self.live = mode in ("shadow", "trade")                                 # it runs until the window is closed, and keeps notes

    # ---- the connection
    def link(self):
        paths = self.terminals(); want = self.path or self.set["mt5_path"]     # after the first time only the same MT5 again, even when others are open
        if want.lower() != "auto": paths = [p for p in paths if os.path.normcase(p[0]) == os.path.normcase(want)]
        if not paths: raise NotReady("MT5 is not open" + (" at the place that settings.txt names" if want.lower() != "auto" and not self.path else "") + ". Open MT5 and log in to your account.")
        if len(paths) > 1: raise Stop("More than one MT5 is open. Put the line of the right one in place of \"mt5_path = auto\" in settings.txt (you can copy it from today's file in the folder logs):\n" + "\n".join(f"   mt5_path = {p[0]}" for p in paths) + "\nOr close the others, but not one whose EAs look after open trades.")
        path, portable = paths[0]
        if not self.python_link(path): raise NotReady("MT5 is just starting or closing. If this line stays for more than a minute: open MT5 the normal way (not \"as administrator\"), tick \"Python integration\" at Tools > Options > Community if your MT5 has it, then close MT5 and open it again.")
        if not (self.m.initialize(path, timeout=20000, portable=True) if portable else self.m.initialize(path, timeout=20000)):
            error = self.m.last_error(); self.m.shutdown()
            raise NotReady(f"MT5 is open but does not answer ({error[1]}). Log in to your account in MT5. If you are logged in: close MT5 and open it again, the normal way (not \"as administrator\").")
        self.linked = True
        t, a = self.status(); reason = self.not_allowed(a)
        if reason and self.live: raise (Stop if self.login is None else NotReady)(reason)
        if self.login is None:
            shadow = self.mode == "shadow"; account = code_of(a)
            if self.live and not only_copy(account, shadow): raise Stop("This program is already running for this account, in another window.")
            self.mem = Memory(os.path.join(self.folder, f"memory_{'shadow_' if shadow else ''}{account}.json"), self.live, dict(decided={}, sent={}, open={}, symbols={}, begin=None, level=1.0, best=1.0, last=None, size=None, deals=0, gap=[], unclear=None, braked=False))
            self.login, self.path = (a.login, a.server), path; self.brake_file = os.path.join(self.folder, BRAKE.format(account)); self.shown = a.trade_mode
            if self.mem.broken and self.live: self.say("My notes were damaged. I make new ones from what " + ("my list of shadow trades" if shadow else "MT5") + " shows.")
            if not self.mem.save(): raise Stop("I cannot write into my own folder. Is the disk full? If not, start again in a minute. If that does not help, unpack the zip into a normal folder, for example your Documents.")
        self.missing.clear()                                                    # the ten minutes of finished() count only while MT5 is there
        if self.ready:
            for name in {g.symbol for g in self.groups}: self.guarded(("select", name), name, self.m.symbol_select, name, True)          # connected again: the markets are known. Nothing here may end the program or hold it up, trades may be open
        else:
            self.markets(); self.ready = True
            if self.live:
                risk = f"Risk per trade {self.set['risk_percent']:g}%. {self.which()}"
                self.say(f"Account: {'play money' if self.mode == 'shadow' else 'demo' if a.trade_mode == DEMO else 'REAL CENT ACCOUNT'}, {a.equity:,.2f} {a.currency}. {risk}")
                if self.mode == "shadow": self.m.book.d["about"] = f"{risk} Markets: {', '.join(sorted({g.symbol for g in self.groups})) or 'none'}."; self.say(f"The score is in {' and '.join(shadow_files(self.m.book.d['file']))}, in the folder of this program.")
                if self.mode == "trade" and os.path.exists(self.brake_file): self.say(f"NO NEW TRADES: the loss limit was reached. To let it trade again, delete the file {os.path.basename(self.brake_file)}.")
        self.since = self.clock.monotonic(); self.new = True

    def which(self):
        """The strategies that are on, in one line: their names, or how many there are."""
        n = len(self.on)
        if n <= 12: return f"Strategies: {', '.join(s.name for s in self.on) or 'none, I only look after open trades'}."
        return f"{len({s.row for s in self.on})} lines of settings.txt are on, with {n} strategies. Each has one trade at a time: at most {n} trades, {n * self.set['risk_percent']:g}% at risk."

    def unlink(self):
        if self.linked:
            self.linked = False
            try: self.m.shutdown()
            except Exception: pass                                              # it only says good-bye: nothing may end the program here

    def status(self):
        t, a = self.m.terminal_info(), self.m.account_info()
        if t is None or a is None: raise NotReady("MT5 does not answer. Is it still open?")
        if not a.login: raise NotReady("MT5 is not logged in to an account.")
        if self.login is not None and (a.login, a.server) != self.login: raise NotReady("MT5 is now logged in to another account. I do nothing until it is back on the first one. To trade on the other account, close this window and start again.")
        if not t.connected: raise NotReady("MT5 has no connection to the broker at the moment.")
        if not a.currency: raise NotReady("MT5 is still loading the account.")
        return t, a

    def not_allowed(self, a):
        """Why this program does not trade on this account, or None. A real account needs its number in settings.txt AND a cent currency."""
        if a.trade_mode != DEMO:
            mine = self.set["real_cent_account"]
            if a.trade_mode != REAL: return "This is a contest account. The program trades on demo accounts and on your real cent account only."
            if not mine: return "This is a REAL account. The program does not trade on it, because settings.txt names no real cent account."
            if str(a.login) != mine: return "This is a REAL account, and not the one that settings.txt names. The program does not trade on it."
            if a.currency.upper() not in CENT: return f"This real account is in {a.currency}, which is not a cent account (they show USC). The program does not trade on it."
        if a.margin_mode != HEDGING: return "This account keeps only one position per market (\"netting\"). The strategies need a \"hedging\" account. Ask the broker for one."
        return None

    def markets(self):
        """The broker's name for each market, and the groups of strategies that read the same bars."""
        symbols = {}
        for kind, setting in (("XAU", "gold_symbol"), ("BTC", "bitcoin_symbol")):
            if any(s.kind == kind for s in self.on): symbols[kind] = self.symbol(kind, setting)
        if self.mem.d["symbols"] != symbols: self.mem.d["symbols"] = symbols; self.mem.save()
        for s in self.on:
            s.symbol = symbols[s.kind]
            if not any((g.symbol, g.chart) == (s.symbol, s.chart) for g in self.groups): self.groups.append(Group(s.symbol, s.chart, [z for z in self.on if z.kind == s.kind and z.chart == s.chart]))

    def symbol(self, kind, setting):
        word, stem, least, most = ("gold", "XAUUSD", 800, 20000) if kind == "XAU" else ("Bitcoin", "BTCUSD", 10000, 1000000)
        name = self.set[setting]; before = self.mem.d["symbols"].get(kind)
        if name.lower() == "auto":
            for n in range(10):                                                 # an MT5 that was just opened may still be loading its list of markets
                every = self.ask("symbols_get", group=f"*{stem}*"); found = [i for i in every or () if i.name.upper().startswith(stem) and (i.trade_mode != 0 or i.name == before)]
                if found: break
                self.clock.sleep(1)
            if every is None: raise NotReady("MT5 does not give out its list of markets at the moment.")
            if len(found) > 1: found = [i for i in found if i.trade_mode == 4 or i.name == before] or found          # not one in which the broker allows only closing
            if len(found) > 1: found = [i for i in found if i.visible] or found
            if len(found) > 1: found = [i for i in found if i.name == before] or found
            if not found:
                text = f"Your broker shows no {word} market with a name like {stem}. If MT5 has one under another name, write that name into settings.txt at {setting}. If this account has none, write no at every line that begins with {'gold_' if kind == 'XAU' else 'btc_ or bitcoin_'}."
                if not before: raise Stop(text)
                self.said.add(("away", before)); self.say(f"{text} Until {before} is back I go on without it."); return before          # it was there before: the other market may have open trades
            if len(found) > 1: raise Stop(f"There is more than one {word} market: {', '.join(i.name for i in found)}. Write the right one into settings.txt at {setting}.")
            name = found[0].name
        for n in range(10):
            if self.m.symbol_select(name, True): break
            if name == before: return name
            if not self.m.terminal_info(): raise NotReady("MT5 does not answer. Is it still open?")
            self.clock.sleep(1)
        else:
            if self.m.symbol_info(name): raise NotReady(f"MT5 does not give out {name} at the moment.")
            raise Stop(f"MT5 does not know the {word} market \"{name}\". Check {setting} in settings.txt (big and small letters count).")
        tick = self.m.symbol_info_tick(name)
        if tick is not None and tick.bid > 0 and not least <= tick.bid <= most: raise Stop(f"The price of {name} is {tick.bid}. That does not look like {word} in US dollars. Check {setting} in settings.txt.")
        return name

    def info(self, symbol):
        """Contract facts of a market, read again every minute."""
        now = self.clock.monotonic(); got = self.infos.get(symbol)
        if got is None or now - got[0] > 60:
            i = self.m.symbol_info(symbol)
            if i is None or i.point <= 0: raise NotReady(f"MT5 has no data for {symbol} yet.")
            if not i.select and self.m.symbol_select(symbol, True): self.once(("hidden", symbol), f"{symbol} was hidden in the Market Watch of MT5. I put it back, because I need it there.")
            got = self.infos[symbol] = (now, i)
        return got[1]

    def ask(self, what, *a, **k):
        """A list from MT5 (open trades, history), or None when it could not answer. Nothing to list is not an error."""
        r = getattr(self.m, what)(*a, **k)
        return () if r is None and self.m.last_error()[0] == 1 else r

    def once(self, key, text):
        if key not in self.said: self.said.add(key); self.say(text)

    def error(self, key, e, then):
        """An error of the program itself: written down, but the same one only once an hour."""
        now = self.clock.monotonic(); same = key, str(e)
        if now - self.told.get(same, -3600) >= 3600: self.told[same] = now; self.say(f"ERROR ({then}): " + traceback.format_exc(limit=-4).strip().replace(HERE, "..."))

    def guarded(self, key, what, work, *a):
        """One piece of the work. After an error in it only this piece rests for a while: the other trades and markets do not wait for it."""
        n, until = self.failed.get(key, (0, 0.0))
        if self.clock.monotonic() < until: return FAILED
        try: r = work(*a)
        except (NotReady, Stop): raise
        except Exception as e:
            n += 1; wait = min(60, 5 * n); self.failed[key] = n, self.clock.monotonic() + wait; self.fresh |= n % 10 == 3; self.error(key, e, f"{what}: again in {wait} seconds, everything else goes on"); return FAILED
        self.failed.pop(key, None); return r

    # ---- one look at the market
    def look(self):
        if not self.linked: self.link()
        t, a = self.status(); positions = self.ask("positions_get"); reason = self.not_allowed(a); now = self.clock.monotonic()
        if reason: raise NotReady(reason)                                       # asked at every look: MT5 may show it only some seconds after the login
        if a.trade_mode != self.shown: self.shown = a.trade_mode; self.say(f"MT5 now shows that this is {'a demo account' if a.trade_mode == DEMO else 'the REAL CENT ACCOUNT'}.")
        if positions is None: raise NotReady("MT5 does not answer. Is it still open?")
        if now - self.looked > 120: self.since = now; self.new = True           # the PC was asleep, or MT5 did not react: the same as a new connection
        self.looked = now
        if self.trouble: self.trouble = None; self.say("Connected again.")
        blocked = None
        if not t.trade_allowed: blocked = "the Algo Trading button in MT5 is off. It also lets every EA on your open charts trade: first remove those that must not. Then press it, it must be green"
        elif t.tradeapi_disabled: blocked = "MT5 blocks trading by Python: Tools > Options > Expert Advisors, take away the tick at \"Disable algorithmic trading via external Python API\""
        elif not a.trade_allowed: blocked = "this login cannot trade (is it the investor password?)"
        elif not a.trade_expert: blocked = "the broker does not allow automatic trading on this account"
        if blocked != self.blocked:
            if blocked: self.say(f"CANNOT TRADE NOW: {blocked}.")
            else: self.say("Trading is possible again.")
            self.blocked = blocked
        own = [p for p in positions if p.magic in self.by_magic]; ticks = {}
        for name in {g.symbol for g in self.groups} | {p.symbol for p in own}:
            tick = self.guarded(("price", name), name, self.price, name)
            if tick is None or tick is FAILED:                                  # the trades of the other market must not wait for it
                self.infos.pop(name, None)                                      # ask again at the next look, not only after a minute
                if now - self.away.setdefault(name, now) > 60: self.once(("away", name), f"MT5 shows no price of {name}. I go on without this market until it is back.")
                continue
            ticks[name] = tick
            if now - self.away.pop(name, now) > 2: self.here.pop(name, None)    # it was away: the same as a new connection, for this market only
            if ("away", name) in self.said: self.said.discard(("away", name)); self.say(f"{name} is back.")
        self.look_after(own, ticks); settled = self.settle(ticks); self.new_bars(own, settled)
        for w in list(self.waiting):
            if w["s"].symbol in ticks and w["s"].symbol not in settled: continue
            done = self.guarded(("signal", w["s"].key), w["s"].name, self.enter, w)
            if done is True: self.waiting.remove(w)
            elif done is FAILED: w["why"] = "there was an error, see above"
        if self.fresh and self.clock.monotonic() - self.since > 600: self.unlink()          # the same error three times: perhaps a new connection helps, but at most one in ten minutes
        self.fresh = False

    def price(self, name):
        try: self.info(name)
        except NotReady: return None
        tick = self.m.symbol_info_tick(name)
        return tick if tick is not None and tick.bid > 0 and tick.ask > 0 else None

    def settle(self, ticks):
        """After a new connection MT5 fetches old trades and missing bars only when somebody asks for them. So ask at once, and judge a market only 20 seconds later. Returns the markets that can be judged now."""
        if self.new:
            self.guarded("history", "the history of trades", self.m.history_deals_get, EVER, int(self.clock.time()) + 370 * 86400)
            self.new = False; self.here = {}; self.since = self.clock.monotonic()          # from here on, not from the connection: the look before can take longer than 20 seconds when the broker is slow
        for name in [n for n in ticks if n not in self.here]:
            for g in self.groups:
                if g.symbol == name: self.guarded(("bars", name, g.chart), f"{name}, {CHART[g.chart]} chart", self.fetch, g)
            self.here[name] = self.clock.monotonic()
        now = self.clock.monotonic(); settled = {n: tick for n, tick in ticks.items() if now - self.here[n] >= SETTLE}
        self.back.update({n: tick.time for n, tick in ticks.items() if n not in settled}); return settled

    def run(self):
        self.say(f"Mirador {VERSION}. " + ("SHADOW MODE: it sends no orders. It trades on paper only, at the live prices, and keeps the score. " if self.mode == "shadow" else "It trades. ") + "Keep this window and MT5 open."); errors = 0
        while True:
            wait = LOOK
            try: self.look(); errors = 0
            except (NotReady, Stop) as e:
                if isinstance(e, Stop) and not self.ready: raise                # only the start may end the program: later there may be open trades to look after
                if str(e) != self.trouble: self.trouble = str(e); self.say(f"WAITING: {e}")
                self.unlink(); wait = 5
            except Exception as e:                                              # an error of the program itself: write it down, start afresh; open trades keep their stop at the broker
                errors += 1; wait = min(60, 5 * errors); self.unlink(); self.error("look", e, f"I go on in {wait} seconds")
            self.clock.sleep(wait)

    # ---- open trades
    def note(self, p):
        """The distance of the first stop (1R) of an open trade: from the order that opened it, else from this program's own note."""
        ident = str(p.identifier); n = self.mem.d["open"].get(ident)
        if n or self.clock.monotonic() - self.since < SETTLE: return n
        s = self.by_magic[p.magic]; stop = 0.0; wrong = 1 if p.type == BUY else -1                                    # a first stop is below a buy and above a sell
        sent = self.mem.d["sent"].get(s.key); mine = sent["stop"] if sent and p.time >= sent["bar"] else 0.0
        try: orders = self.ask("history_orders_get", position=p.identifier) or ()
        except Exception:
            if not mine and self.failed.get(("trade", p.ticket), (0, 0))[0] < 3: raise
            orders = ()                                                         # an error there must not leave the trade alone: the own note is as good, and after three errors the stop as it is now
        for o in orders:
            if o.type == p.type and o.sl > 0: stop = o.sl; break
        if stop <= 0: stop = mine
        if stop <= 0 and p.sl > 0 and (p.price_open - p.sl) * wrong > 0: stop = p.sl
        if (p.price_open - stop) * wrong <= 0 or stop <= 0:
            self.once(("no stop", ident), f"{s.name}: I cannot find the first stop of this trade, so its stop stays where it is."); return None
        try: money = self.m.order_calc_profit(p.type, p.symbol, float(p.volume), float(p.price_open), float(stop))
        except Exception: money = None                                          # it is only for the text at the end of the trade
        n = self.mem.d["open"][ident] = dict(key=s.key, side=p.type, R=abs(p.price_open - stop), stop=stop, money=abs(money or 0.0)); self.mem.save()
        return n

    def look_after(self, own, ticks):
        here = {str(p.identifier) for p in own}; [self.missing.pop(i, None) for i in here]
        for p in own: self.guarded(("trade", p.ticket), self.by_magic[p.magic].name, self.one_trade, p, ticks.get(p.symbol))
        for ident in [i for i in self.mem.d["open"] if i not in here]: self.guarded(("finished", ident), "a trade that is over", self.finished, ident)
        now = self.clock.monotonic(); self.pause = {k: v for k, v in self.pause.items() if v > now}; self.moved = {k: v for k, v in self.moved.items() if v > now}; tickets = {p.ticket for p in own} | {int(i) for i in self.mem.d["open"]}; self.refused = {k: v for k, v in self.refused.items() if k in tickets}; self.asked = {k: v for k, v in self.asked.items() if k in tickets}; self.stood, self.judged, self.bests, self.held = ({k: v for k, v in d.items() if k in tickets} for d in (self.stood, self.judged, self.bests, self.held))

    def one_trade(self, p, tick):
        s = self.by_magic[p.magic]
        if tick is not None and not self.blocked:
            why = self.over_time(p, s, tick.time)
            if why: s.no_entry_bar = tick.time - tick.time % SECONDS[s.chart]; return self.close(p, s, tick, why)
        n = self.note(p)
        if n and tick is not None and not self.blocked: self.follow(p, s, n, tick)

    def over_time(self, p, s, now):
        """The EA's weekend close and time exits: why this trade must be closed now, or None."""
        if s.friday is not None and p.time < (weekend_close(now, s.friday) // 86400 + 1) * 86400: return "before the weekend"
        end = day_end(p.time, s.closes) if s.closes is not None else None
        today = now - now % 86400
        if end is not None and p.time < today + s.closes * 60 <= now: return f"it is past {s.closes // 60:02d}:{s.closes % 60:02d} MT5 time"
        long = s.hold and now - p.time >= s.hold * 60; late = end is not None and now >= end
        if not long and not late: return None
        minute = now // 60; had = self.held.get(p.ticket)
        if had is None or had[0] != minute:                                     # counted once a minute: the EA counts minutes with prices, not the clock
            first = p.time - p.time % 60; r = self.m.copy_rates_from_pos(p.symbol, M1, 0, min(90000, (now - first) // 60 + 2)); why = None
            times = r["time"][r["time"] >= first] if r is not None else (); traded = len(times) - 1
            if long and (traded >= s.hold or traded < 0 and now - p.time >= s.hold * 60 + 14400): why = f"it has been open for {s.hold} minutes"
            elif late:
                if any(t >= end and t % 86400 >= s.closes * 60 for t in times if t < today): why = f"{s.closes // 60:02d}:{s.closes % 60:02d} MT5 time of an earlier day has passed"
            had = minute, why
            if r is not None and len(r) and r["time"][-1] >= minute * 60: self.held[p.ticket] = had          # not while MT5 does not show the running minute yet
        return had[1]

    def best(self, p, minute):
        """The best price of the finished minutes since the trade was opened (the first one counts whole): the highest bid for a buy, the lowest ask for a sell. None: MT5 does not have them yet."""
        had = self.bests.get(p.ticket)
        if had and had[0] == minute: return had[1]
        first = p.time - p.time % 60; r = self.m.copy_rates_from_pos(p.symbol, M1, 0, min(90000, (minute - first) // 60 + 2))
        if r is None or not len(r) or r["time"][-1] < minute: return None
        r = r[(r["time"] >= first) & (r["time"] < minute)]
        if not len(r): return None
        if p.type == BUY: v = float(r["high"].max())
        else:
            tick = self.m.symbol_info_tick(p.symbol)
            if tick is None: return None
            wide = r["spread"] * self.info(p.symbol).point; wide[r["spread"] <= 0] = max(0.0, tick.ask - tick.bid); v = float((r["low"] + wide).min())
        self.bests[p.ticket] = minute, v; return v

    def closed_bars(self, symbol, chart, minute):
        """High, low, close and time of the closed bars of a chart at this minute. None: MT5 does not have the running bar yet. Kept until the next bar."""
        bar = minute - minute % SECONDS[chart]; had = self.closed.get((symbol, chart))
        if had is None or had[0] != bar:
            r = self.rates(symbol, chart, BARS + WARM + 1)
            if r is None or r["time"][-1] != bar: return None
            had = self.closed[symbol, chart] = bar, [r[c][:-1].tolist() for c in ("high", "low", "close", "time")], {}
        return had

    def level(self, p, s, minute):
        """The level of a level system for this minute: (price or None, True), or (None, False) while MT5's bars are not there."""
        x = s.x; mode = x["TrailMode"]; side = 1 if p.type == BUY else -1; had = self.closed_bars(p.symbol, s.chart, minute)
        if had is None: return None, False
        high, low, close, times = had[1]
        if mode == HTF_CANDLE:
            chart = {15: M15, 30: M30, 60: H1, 240: H4}[x["TrailParam"]]; bars = self.closed_bars(p.symbol, chart, minute)
            if bars is None: return None, False
            latest = times[-1] + SECONDS[s.chart] - SECONDS[chart]; k = next((k for k in range(len(bars[1][3]) - 1, -1, -1) if bars[1][3][k] <= latest), None)
            return None if k is None else bars[1][1 if side > 0 else 0][k], True
        key = (mode, x["TrailParam"], side) if mode != HUMP else (mode, x["MACD_Fast"], x["MACD_Slow"])
        if key not in had[2]:
            if mode == HUMP:
                line = macd_line(close, x["MACD_Fast"], x["MACD_Slow"]); start = max(0, len(line) - BARS)
                if start == 0: line[:60] = [None] * min(60, len(line))
                had[2][key] = hump_levels(high[start:], low[start:], line[start:])
            else: had[2][key] = trail_level(mode, x["TrailParam"], side, high, low, close)
        v = had[2][key]; return v[0 if side > 0 else 1] if mode == HUMP else v, True

    def entry_range(self, p, s, n):
        """The average range (ATR) at the bar of the signal, kept in the notes. 0: too few bars. None: MT5 does not have them yet."""
        if "atr" not in n:
            sec = SECONDS[s.chart]; r = self.rates(p.symbol, s.chart, min(90000, max(0, (self.looked_at - p.time) // sec) + 304))
            if r is None: return None
            e = int(r["time"].searchsorted(p.time, side="right")) - 1           # the bar in which the trade was opened
            if e < 0 or p.time >= r["time"][e] + sec: return None
            n["atr"] = average_range(*(r[c][e - 301:e].tolist() for c in ("high", "low", "close"))) if e >= 301 else 0.0; self.mem.save()
        return n["atr"]

    def wanted(self, p, s, n, tick, up, price):
        """Where the strategy's trailing system wants the stop now: (price or None, True), or (None, False) while MT5's bars are not there."""
        x = s.x; mode = x["TrailMode"]; start, gap = x["TrailStartR"], x["TrailDistanceR"]; entry = p.price_open; R = n["R"]; minute = tick.time - tick.time % 60; running = p.time - p.time % 60 >= minute          # still the minute of the entry
        if mode == RISK: return (price - up * gap * R if start > 0 and (price - entry) * up >= start * R else None), True
        steady = self.clock.monotonic() - self.here.get(p.symbol, self.clock.monotonic()) >= SETTLE          # just after a new connection bars may be missing
        if not steady: self.closed.clear(); self.bests.pop(p.ticket, None)
        if mode == STEP:
            gain = (price - entry) * up; best = self.best(p, minute) if steady and not running else None; gain = gain if best is None else max(gain, (best - entry) * up); a = start * R
            return (entry + up * (math.floor(gain / a) - 1) * a if gain >= a else None), True
        if running: return None, True
        if not steady: return None, False
        best = self.best(p, minute)
        if best is None: return None, False
        gain = (best - entry) * up
        if mode in (ATR_ENTRY, PERCENT):
            unit = 0.01 * entry if mode == PERCENT else self.entry_range(p, s, n)
            if unit is None: return None, False
            return (best - up * gap * unit if unit > 0 and gain >= start * unit else None), True
        if mode == PROFIT_LOCK: return (entry + up * gap * gain if gain >= start * R else None), True
        if start > 0 and gain < start * R: return None, True
        if mode == CHANDELIER:
            had = self.closed_bars(p.symbol, s.chart, minute)
            if had is None: return None, False
            if len(had[1][0]) < 301: return None, True
            if "atr" not in had[2]: had[2]["atr"] = average_range(*(v[-301:] for v in had[1][:3]))
            return (max(best, entry) if up > 0 else min(best, entry)) - up * gap * had[2]["atr"], True
        level, ready = self.level(p, s, minute)
        if level is None: return None, ready
        buffer = x["SL_Buffer_Points"] * 0.01 * scaled(x, entry); return level - buffer if up > 0 else level + buffer + max(0.0, tick.ask - tick.bid), True

    def follow(self, p, s, n, tick):
        """Moves the stop with the strategy's trailing system, as the EA does, but with risk multiples (system 0) not at every price: see MOVE and JUMP. It never moves back."""
        i = self.info(p.symbol); up = 1 if p.type == BUY else -1; price = tick.bid if up > 0 else tick.ask; room = max(i.trade_stops_level, i.trade_freeze_level) * i.point; mode = s.x["TrailMode"]; grid = i.trade_tick_size or i.point; minute = tick.time // 60; self.looked_at = tick.time
        last = n["last"] = max(n.get("last", n["stop"]), p.sl or n["stop"], key=lambda v: v * up)            # the best place that the stop has had
        if self.resting(p, tick): return
        if p.sl == 0 and (price - last) * up <= 0: return self.close(p, s, tick, "it has no stop, and the price is past the place where the stop belongs")
        if mode not in (RISK, STEP) and p.sl != 0 and self.judged.get(p.ticket) == minute: return          # these systems decide once a minute
        new, ready = self.wanted(p, s, n, tick, up, price)
        if new is not None: new = on_grid(new, grid, i.digits) if mode == RISK else loose(new, grid, i.digits, up)
        elif p.sl != 0:
            if ready: self.judged[p.ticket] = minute
            return
        else: new = last                                                        # a trade must never be without a stop: it goes back to where it was
        if p.sl == 0: new = max(new, last, key=lambda v: v * up)
        least = s.x["TrailStep_Points"] * 0.01 if mode in (RISK, STEP) else 0.0
        if p.sl != 0 and not ((new - p.sl) * up >= least and (new - p.sl) * up > 0.5 * i.point): self.judged[p.ticket] = minute; return
        if mode != RISK and (price - new) * up <= 0: s.no_entry_bar = tick.time - tick.time % SECONDS[s.chart]; return self.close(p, s, tick, "the price is already past the new stop")
        if (price - new) * up <= room: self.judged[p.ticket] = minute; return
        if mode == RISK and p.sl != 0 and (new - p.sl) * up < JUMP * n["R"] and self.clock.monotonic() < self.moved.get(p.ticket, 0): return
        code, text = self.send(dict(action=6, symbol=p.symbol, position=int(p.ticket), sl=float(new), tp=float(p.tp), magic=s.magic))         # TRADE_ACTION_SLTP
        stuck = self.asked.get(p.ticket) == p.sl; self.asked[p.ticket] = p.sl   # the last change was taken but never showed up: ask more and more seldom
        if code in DONE or code == NO_CHANGE:
            self.judged[p.ticket] = minute; n["last"] = max(last, new, key=lambda v: v * up); self.moved[p.ticket] = self.clock.monotonic() + MOVE; self.rest(p, tick, stuck); self.once(("follows", p.ticket), f"{s.name}: the stop is now at {new:.{i.digits}f}" + (" and follows the price." if new != n["stop"] else ", where it belongs."))
        else: self.rest(p, tick, True); self.once(("move", p.ticket, code), f"{s.name}: moving the stop was refused: {text}. I keep trying.")

    def close(self, p, s, tick, why):
        if self.resting(p, tick): return
        self.once(("close", p.ticket), f"{s.name}: closing the trade: {why}.")
        i = self.info(p.symbol); up = p.type == BUY
        code, text = self.send(dict(action=1, symbol=p.symbol, position=int(p.ticket), volume=float(p.volume), type=SELL if up else BUY, price=float(tick.bid if up else tick.ask),
                                    deviation=self.slip(s, i), magic=s.magic, comment="Mirador close", type_time=0, type_filling=self.filling(i)))
        stuck = self.asked.get(p.ticket) == ("close", p.volume); self.asked[p.ticket] = "close", p.volume; self.rest(p, tick, stuck or code not in DONE)          # taken, but the trade is still there: ask more and more seldom
        if code == WRONG_FILLING: self.fill[p.symbol] = self.fill.get(p.symbol, 0) + 1        # the broker announces one kind and takes another: the next try uses the next kind
        if code not in DONE: self.once(("closing", p.ticket, code), f"{s.name}: closing was refused: {text}. I keep trying.")

    def rest(self, p, tick, refused=False):
        """No further request for this trade for a while, and after a refusal none before the next price: in a closed market the price stands still."""
        n = self.refused[p.ticket] = self.refused.get(p.ticket, 0) + 1 if refused else 0; self.pause[p.ticket] = self.clock.monotonic() + min(60, PAUSE * 2 ** max(0, n - 1)); self.stood[p.ticket] = price_of(tick) if refused else None

    def resting(self, p, tick): return self.clock.monotonic() < self.pause.get(p.ticket, 0) or self.stood.get(p.ticket) == price_of(tick)

    def finished(self, ident):
        """A trade is no longer among the open ones. It counts as over only when MT5's history shows how it was closed."""
        n = self.mem.d["open"][ident]; name = next((s.name for s in self.all if s.key == n["key"]), n["key"]); deals = self.ask("history_deals_get", position=int(ident)) or ()
        out = [d for d in deals if d.entry in (1, 2, 3)]; first = self.missing.setdefault(ident, self.clock.monotonic())
        if out and sum(d.volume for d in out) > sum(d.volume for d in deals if d.entry == 0) - 1e-9:
            net = sum(d.profit + d.commission + d.swap + d.fee for d in deals); how = {3: "by this program", 4: "at the stop", 5: "at the target", 6: "by the broker, margin too low"}.get(out[-1].reason, "by hand")
            self.say(f"{name}: trade closed {how} at {out[-1].price:.2f}. Result {net:+.2f} {self.currency()}" + (f" = {net / n['money']:+.2f}R." if n["money"] else "."))
            if self.mode == "shadow": self.say(self.m.so_far())
        elif self.clock.monotonic() - first < 600: return                       # just after a new connection the list may be incomplete: ask again
        else: self.say(f"{name}: the trade is gone, but {'my list of shadow trades' if self.mode == 'shadow' else "MT5's history"} does not show how it ended.")
        del self.mem.d["open"][ident]; self.missing.pop(ident, None); self.mem.save()

    def currency(self):
        a = self.m.account_info(); return a.currency if a else ""

    # ---- new bars and signals
    def new_bars(self, own, ticks):
        for g in self.groups:
            tick = ticks.get(g.symbol)
            if tick is None: continue
            bar = tick.time - tick.time % g.seconds
            if bar == g.done: continue
            why = self.guarded(("bars", g.symbol, g.chart), f"{g.symbol}, {CHART[g.chart]} chart", self.evaluate, g, bar, tick, own)
            if why is FAILED: continue
            if why is None: g.done = bar; g.missing_since = None; continue
            now = self.clock.monotonic(); g.missing_since = g.missing_since or now
            if now - g.missing_since > 60: self.once(("data", g.symbol, g.chart, bar), f"{g.symbol}, {CHART[g.chart]} bar of {hhmm(bar)}: {why}. I keep asking.")

    def fetch(self, g):
        for chart, count in [(M1, 1500), (g.chart, BARS + WARM + 1)] + [(c, 3001) for c in {s.higher for s in g.strategies if s.higher}]: self.m.copy_rates_from_pos(g.symbol, chart, 0, count)

    def rates(self, symbol, chart, count):
        r = self.m.copy_rates_from_pos(symbol, chart, 0, count)
        return r if r is not None and len(r) > 2 else None

    def evaluate(self, g, bar, tick, own):
        """Looks at the bar that has just closed. Returns None when that is done, else what is missing."""
        minutes, r = self.m.copy_rates_from_pos(g.symbol, M1, 0, g.seconds // 60 + 1), self.rates(g.symbol, g.chart, BARS + WARM + 1)
        if minutes is None or r is None: return "MT5 has no prices yet"
        first = next((int(t) for t in minutes["time"] if t >= bar), None)       # the minute in which trading began in this bar
        if int(r["time"][-1]) != bar or first is None: return "MT5 has not made the new bar yet"
        back = self.back[g.symbol] = max(self.back.get(g.symbol, 0), tick.time - int(self.looked - self.here.get(g.symbol, self.looked)))          # MT5's time when this market came back, also when its price stood still at first
        if bar <= back <= first + 60 + SETTLE: first = bar                      # connected in just that minute: the minutes before it may still be missing, trading can have begun in them
        times, high, low, close = (r[c][:-1].tolist() for c in ("time", "high", "low", "close"))
        if tick.time - first > LATE and g.done is None and g.chart >= M30:
            self.say(f"{g.symbol}: the {CHART[g.chart]} bar of {hhmm(bar)} is already running. The first signals can come at {hhmm(bar + g.seconds)} MT5 time, or later if the market is closed then.")
        self.brake(tick.time); start = max(0, len(times) - BARS); macd, stoch, higher, found = {}, {}, {}, []
        for s in g.strategies:
            x = s.x; fast_slow = (x["MACD_Fast"], x["MACD_Slow"]); k = x["Stoch_K"]
            if fast_slow not in macd:
                line = macd_line(close, *fast_slow)
                if start == 0: line[:60] = [None] * min(60, len(line))          # the history is short: the first values have not settled
                macd[fast_slow] = line
            line = macd[fast_slow]
            if line[-1] is None or line[-2] is None or (line[-1] >= 0) == (line[-2] >= 0): continue
            if k not in stoch: stoch[k] = stochastic(high, low, close, k)
            signal = last_signal(high[start:], low[start:], line[start:], stoch[k][start:], x)
            if signal and s.higher and s.higher not in higher:                  # the bars of the trend filter, only when somebody needs them
                h = self.rates(g.symbol, s.higher, 3001)
                if h is None or not h["time"][-1] <= bar < h["time"][-1] + SECONDS[s.higher]: return f"the {CHART[s.higher]} bars are not up to date"
                higher[s.higher] = h["close"][:-1].tolist()
            if signal is None or bar - times[-1] > 2 * g.seconds: continue      # no signal, or the market was closed for too long after it
            side, ref = signal; found.append(s.name); word = "BUY" if side > 0 else "SELL"; why = None
            if s.higher:
                c = higher[s.higher]; period = x["HTF_EMA_Period"]
                if len(c) < 3 * period: why = f"MT5 has only {len(c)} {CHART[s.higher]} bars, the strategy needs {3 * period}"
                elif not (c[-1] - ema(c, period)[-1]) * side > 0: why = f"the {CHART[s.higher]} trend is against it"
            if why is None and x["UseStochTurnFilter"] and not turned(side, high, low, close, x): why = "the Stochastic has not turned"
            goal = hump_levels(high[start:], low[start:], line[start:])[0 if side < 0 else 1] if x["TP_Mode"] == 0 else None
            if why is None and len(times) < 1000: why = f"MT5 has only {len(times)} bars of history"
            if why: self.once(("signal", s.key, bar), f"{s.name}: {word} signal, not traded: {why}."); continue
            if self.mem.d["decided"].get(s.key) == bar: continue                # settled before a restart
            if any(w["s"] is s and w["bar"] == bar for w in self.waiting): continue
            self.waiting.append(dict(s=s, side=side, ref=ref, goal=goal, bar=bar, first=first, seen=self.clock.monotonic(), again=0.0, pause=2, stood=None, why="it was seen too late"))
        if min(v.chart for v in self.groups) < M30: self.tally(tick.time, len(found))
        elif not found: self.say(f"{g.symbol} {hhmm(bar)}: {CHART[g.chart]} bar checked, no signal.")
        return None

    def tally(self, now, signals):
        """The fast charts have a new bar every few minutes: one line an hour is enough to show that the program works."""
        hour = now - now % 3600; began, bars, had = self.count
        if began != hour:
            if bars: self.say(f"{hhmm(began)} to {hhmm(began + 3600)} MT5 time: {bars} bars checked, {had or 'no'} signal{'' if had == 1 else 's'}, {len(self.mem.d['open'])} trades open.")
            self.count = [hour, 0, 0]
        self.count[1] += 1; self.count[2] += signals

    # ---- entries
    def enter(self, w):
        """The EA's checks, then the order. True when the signal is settled (traded or dropped), False when it should be tried again."""
        s = w["s"]; word = "BUY" if w["side"] > 0 else "SELL"; tick = self.m.symbol_info_tick(s.symbol); now = self.clock.monotonic()
        def drop(why, lost=None):                                               # lost: not one of the strategy's own rules, so the list of shadow trades must say that a trade is missing
            if lost and self.mode == "shadow": self.m.leave(lost)
            self.mem.d["decided"][s.key] = w["bar"]; self.mem.save(); self.say(f"{s.name}: {word} signal, not traded: {why}."); return True
        if w.get("sent"):                                                       # an order went out and the program was interrupted before it saw the answer: never a second one
            self.say(f"{s.name}: {word} order sent, but something went wrong before I saw the answer. If the trade is there, I look after it."); return True
        if now - w["seen"] > LATE or tick is not None and tick.time - w["first"] > LATE: return drop(w["why"], w["why"])        # by the prices, and by the clock too: in a closed market the prices stand still
        if tick is None: w["why"] = NO_ANSWER; return False
        if tick.time >= w["bar"] + SECONDS[s.chart]: return drop(w["why"], w["why"])      # a signal holds only during the bar after it
        if now < w["again"] or price_of(tick) == w["stood"]: return False
        try: i = self.info(s.symbol)
        except NotReady: w["why"] = "MT5 gave no data for this market"; return False
        positions = self.ask("positions_get")
        if positions is None: w["why"] = NO_ANSWER; return False
        if any(p.magic == s.magic for p in positions): return drop("its last trade is still open")
        if any(n["key"] == s.key for n in self.mem.d["open"].values()): w["why"] = "MT5's history does not show yet how its last trade ended"; return False
        if s.no_entry_bar == w["bar"]: return drop("a trade was closed on this bar")
        deals = self.ask("history_deals_get", w["bar"] - 86400, tick.time + 7 * 86400)
        if deals is None: w["why"] = NO_ANSWER; return False
        if any(d.magic == s.magic and d.entry == 0 and d.time >= w["bar"] for d in deals): return drop("it was already traded on this bar")
        shut = s.closed_now(tick.time)
        if shut: return drop(shut)
        spread, most = round((tick.ask - tick.bid) / i.point) * i.point, s.x["MaxSpread_Points"] * 0.01
        if spread > most + 1e-9: return drop(f"the spread is {spread:.2f}, more than {most:.2f}", "the spread was over the limit")
        if self.mode == "trade" and (self.mem.d["braked"] or os.path.exists(self.brake_file)): return drop(f"the loss limit was reached, see the file {os.path.basename(self.brake_file)}")
        if self.blocked: w["why"] = self.blocked; return False
        if i.trade_mode not in ((4, 1) if w["side"] > 0 else (4, 2)): return drop(f"the broker does not allow a {word} in {s.symbol} now", "the broker did not allow it")
        return self.order(w, s, i, word, drop)

    def order(self, w, s, i, word, drop):
        tries = 0
        while True:
            tick = self.m.symbol_info_tick(s.symbol); tries += 1
            if tick is None or tick.bid <= 0 or tick.ask <= 0: w["why"] = "MT5 shows no price"; return False
            plan = make_plan(w["side"], w["ref"], tick.bid, tick.ask, s.x, i.trade_tick_size or i.point, i.digits, max(i.trade_stops_level, i.trade_freeze_level) * i.point, w["goal"])
            if isinstance(plan, str): return drop(plan)
            entry, stop, target = plan; kind = BUY if w["side"] > 0 else SELL; size = self.size(kind, s.symbol, i, entry, stop)
            if size is None or isinstance(size, str) and size.startswith(CANNOT): w["why"] = size or NO_ANSWER; return False          # one failed question: again until LATE
            if isinstance(size, str): return drop(size, "the size of the trade was not possible")
            lots, money, equity, currency = size
            self.mem.d["decided"][s.key] = w["bar"]; self.mem.d["sent"][s.key] = dict(bar=w["bar"], stop=stop); self.mem.save()          # before the order: a restart never sends it twice
            text = f"{word} {lots:g} lots {s.symbol} at {entry:.{i.digits}f}, stop {stop:.{i.digits}f}. Risk {money:.2f} {currency} ({100 * money / equity:.2f}%)"
            w["sent"] = True
            code, answer = self.send(dict(action=1, symbol=s.symbol, volume=lots, type=kind, price=float(entry), sl=float(stop), tp=float(target), deviation=self.slip(s, i),
                                          magic=s.magic, comment=f"Mirador {s.name}", type_time=0, type_filling=self.filling(i)))
            if code in DONE:
                p = self.arrived(s, 3); self.say(f"{s.name}: {text}." + (" The broker took the order, but the trade is not there yet." if p is None else f" Only {p.volume:g} lots were filled." if p.volume < lots - 1e-9 else "")); return True
            if code in UNSURE:                                                  # the order may be on its way: never send it a second time
                if self.arrived(s, 6): self.say(f"{s.name}: {text}. The answer came late, the trade is there."); return True
                return drop(f"no clear answer from the broker ({answer}). If the trade does appear, I look after it")
            w["sent"] = False                                                   # from here on the broker surely did nothing
            if code == NO_ANSWER: w["why"] = NO_ANSWER; return False
            if code == WRONG_FILLING and tries <= 3: self.fill[s.symbol] = self.fill.get(s.symbol, 0) + 1; continue
            if code == CLOSED:                                                  # the first seconds after a daily break: again until LATE, but only with a new price
                w.update(why="the market was still closed", again=self.clock.monotonic() + w["pause"], pause=min(10, 2 * w["pause"]), stood=price_of(tick)); return False
            if code not in AGAIN or tries >= 10: return drop(answer, "the order was refused")
            self.clock.sleep(0.3)

    def size(self, kind, symbol, i, entry, stop):
        """The EA's CalcLots: risk_percent of the equity, rounded down to the broker's lot step, never more than the free margin allows. A text: the reason for no trade; None: MT5 did not answer."""
        a = self.m.account_info()
        if a is None: return None
        want = a.equity * self.set["risk_percent"] / 100.0; loss = abs(self.m.order_calc_profit(kind, symbol, 1.0, float(entry), float(stop)) or 0.0); ticks = abs(entry - stop) / (i.trade_tick_size or i.point)
        other = ticks * (i.trade_tick_value_loss or i.trade_tick_value); contract = i.trade_contract_size * abs(entry - stop) * {("USD", "USD"): 1, ("USD", "USC"): 100, ("USC", "USC"): 1}.get((i.currency_profit, a.currency.upper()), 0)
        if loss <= 0: loss = other
        if loss <= 0: return f"{CANNOT} what this stop would cost"
        for check in (other, contract):                                         # a wrong value of one lot would make the trade far too big: two independent figures must agree with it
            if check > 0 and not 0.7 < loss / check < 1.4: return f"MT5 gives two different values for one lot ({loss:.2f} and {check:.2f} {a.currency}). So this strategy is not traded. Please report this line"
        step = i.volume_step or 0.01; lots = math.floor(want / loss / step + 1e-9) * step
        if lots < i.volume_min - 1e-9:
            why = f"the smallest lot ({i.volume_min:g}) would risk {100 * i.volume_min * loss / a.equity:.2f}%, you allow {self.set['risk_percent']:g}%" if a.equity > 0 else "there is no money on it"
            return f"{SMALL}: {why}. This needs {100 * i.volume_min * loss / self.set['risk_percent']:,.0f} {a.currency}"
        lots = min(lots, i.volume_max)
        while lots >= i.volume_min - 1e-9:
            margin = self.m.order_calc_margin(kind, symbol, round(lots, 8), float(entry))
            if margin is None: return f"{CANNOT} how much margin this trade needs"
            if margin <= 0.95 * a.margin_free: break
            lots = min(lots - step, math.floor(lots * 0.95 * max(0.0, a.margin_free) / margin / step + 1e-9) * step)
        if lots < i.volume_min - 1e-9: return NO_MARGIN
        lots = float(round(lots, max(0, math.ceil(-math.log10(step) - 1e-9))))
        return lots, lots * loss, a.equity, a.currency

    def send(self, request):
        try: a = self.m.account_info()                                          # somebody may have changed the account in MT5 half a second ago
        except Exception: a = None
        if a is None: return NO_ANSWER, NO_ANSWER                               # nothing was sent
        if (a.login, a.server) != self.login: return "other account", "MT5 is no longer connected to this account"
        r = self.m.order_send(request)
        if r is not None: return r.retcode, WHY.get(r.retcode, r.comment or "no reason given") + f" (code {r.retcode})"
        code, text = self.m.last_error()
        return "unsure" if code in (-1, -10000, -10002, -10005) else code, f"{text} (error {code})"

    def arrived(self, s, seconds):
        """The trade of this strategy, as soon as it is there, else None."""
        end = self.clock.monotonic() + seconds
        while True:
            mine = [p for p in self.ask("positions_get") or () if p.magic == s.magic]
            if mine: self.note(mine[0]); return mine[0]
            if self.clock.monotonic() >= end: return None
            self.clock.sleep(0.3)

    def filling(self, i): return ((0 if i.filling_mode & 1 else 1 if i.filling_mode & 2 else 2) + self.fill.get(i.name, 0)) % 3        # all or nothing, else what is there at once, else the broker's own way; the next one after a refusal

    @staticmethod
    def slip(s, i): return max(0, math.ceil(s.x["MaxSlippage_Points"] * 0.01 / i.point - 1e-6))

    # ---- the loss limit
    def earlier(self, now, a):
        """No notes yet. When this program has already traded on the account (a new folder, or the notes are gone), the loss limit is worked out again from MT5's history:
        going back from today's balance, every deal shows what the account held before it."""
        d = self.mem.d; deals = self.ask("history_deals_get", EVER, now + 7 * 86400)
        if deals is None: return False
        mine = {q.position_id for q in deals if q.entry == 0 and q.magic in self.by_magic}; held = a.balance + a.credit; steps = []; level = best = 1.0
        for q in sorted(deals, key=lambda q: (q.time_msc, q.ticket), reverse=True):
            made = q.profit + q.commission + q.swap + q.fee; held -= made
            if q.position_id in mine: steps.append((made, held))
        if abs(held) > 0.01 * len(deals) + 0.01 and now - (d["unclear"] or now) < 7200:          # before the first deposit there must be nothing. If not, MT5 is still loading the history (after two hours: on with what is there)
            d["unclear"] = d["unclear"] or now; self.mem.save(); self.once("no history", "MT5 does not show the whole history of this account yet, so the loss limit does not know of earlier trades. I ask again at every new bar."); return False
        for made, before in reversed(steps): level *= max(0.0, 1 + made / max(1e-9, before)); best = max(best, level)
        d.update(begin=EVER, level=level, best=best, last=sum(q[0] for q in steps), size=a.balance + a.credit, deals=len(steps), unclear=None)
        if mine: self.say(f"This program has made {len(mine)} trades on this account before, but I have no notes of them (a new folder?). The loss limit counts them.")
        return True

    def own_result(self, now):
        """What all trades of this program on this account have made, open ones included, also those that the history shows only later; the number of deals; and the trades that MT5 shows in only one of its two lists."""
        begin = self.mem.d["begin"]; deals = self.ask("history_deals_get", begin - 86400, max(now, begin) + 7 * 86400); still = self.ask("positions_get")
        if deals is None or still is None: return None
        mine = {d.position_id for d in deals if d.entry == 0 and d.magic in self.by_magic and d.time >= begin}; part = [d for d in deals if d.position_id in mine]; left = dict.fromkeys(mine, 0.0)
        for d in part: left[d.position_id] += d.volume if d.entry == 0 else -d.volume
        own = [p for p in still if p.magic in self.by_magic and p.time >= begin]
        return sum(d.profit + d.commission + d.swap + d.fee for d in part) + sum(p.profit + p.swap for p in own), len(part), sorted({i for i, v in left.items() if v > 1e-9} ^ {p.identifier for p in own})

    def brake(self, now):
        """At every new bar: once the program has lost stop_after_loss_percent from its best point, it opens no new trades until the user deletes the file LOSS_LIMIT_REACHED. (Not in shadow mode: there is nothing to protect, and the list should be complete.)
        Counted like the value of a fund: every change in percent of what the account held at the look before, so that money paid in or out does not matter."""
        d = self.mem.d; a = self.m.account_info(); limit = self.set["stop_after_loss_percent"]; name = os.path.basename(self.brake_file)
        if a is None or self.mode != "trade": return
        if os.path.exists(self.brake_file): d["braked"] = True; self.mem.save(); return
        if d["braked"] is True: d.update(begin=d["begin"] or EVER, level=1.0, best=1.0, last=None, braked=False); self.mem.save(); self.say("The loss limit was reset. New trades are possible again.")          # the user has deleted the file: this counts at once, whatever the history shows
        if d["begin"] is None and not self.earlier(now, a): return
        got = self.own_result(now)
        if got is None: return
        result, deals, gap = got
        if deals < d["deals"] or not set(gap) <= set(d["gap"]):                 # the history is still loading, or a trade was closed this second: look again at the next bar
            d["unclear"] = d["unclear"] or now
            if now - d["unclear"] < 86400: d["size"] = max(d["size"] or 0.0, a.equity); self.mem.save(); return          # money may have been paid in meanwhile
            d["last"] = None                                                    # it has not fitted for a whole day: go on from what is there
        if d["last"] is not None: d["level"] *= max(0.0, 1 + (result - d["last"]) / max(1e-9, d["size"]))
        d.update(last=result, size=a.equity, deals=deals, gap=gap, unclear=None)
        d["best"] = max(d["best"], d["level"]); lost = 100 * (1 - d["level"] / max(1e-9, d["best"]))
        if 0 < limit <= lost or d["braked"]:
            text = f"The trades of this program have lost {lost:.1f}% from their best point (your limit is {limit:g}%). No new trades are opened. Open trades are still looked after."
            if not d["braked"]: self.say(f"LOSS LIMIT: {text} To let it trade again, delete the file {name}.")
            d["braked"] = "no file yet"
            try:
                with open(self.brake_file, "w", encoding="utf-8") as f: f.write(text + "\n\nTo let it trade again, delete this file. It then counts from that moment on.\n")
                d["braked"] = True
            except OSError: pass                                                # the disk is full, for example: the limit holds all the same, the file comes at a later bar
        self.mem.save()


# ------------------------------------------------------------------------------------------------ shadow mode
PLAY = 100000.0                                                                 # play money of shadow mode, in the currency of the account; so many times as much where the unit is small:
UNITS = dict(USC=100, EUC=100, GBC=100, JPY=100, HUF=100, INR=100, THB=100, PHP=100, MXN=100, ZAR=100, TRY=100, CZK=100, TWD=100, RUB=100, HKD=10, SEK=10, NOK=10, DKK=10, CNY=10, PLN=10, KRW=1000, NGN=1000, IDR=10000, VND=10000)
KEEP = 60                                                                       # seconds between two copies of the notebook on the disk; every order on paper is written down at once
DELAY = 0.2                                                                     # seconds between an order and its price on paper: a real one is not filled at once either
HOW = dict(program=3, stop=4, target=5)                                         # MT5's own numbers for the reason of a deal


def play_money(currency): return PLAY * UNITS.get(currency.upper(), 1)


def changed(answer, **k):
    """A copy of one of MT5's answers with some fields changed."""
    return SimpleNamespace(**dict(answer._asdict(), **k))


class Shadow:
    """Stands between the program and MT5 in shadow mode. Questions about prices go through to MT5. Orders end here: they are filled on paper at the live price, every stop is checked against every price
    that MT5 has stored, and each night costs what MT5 says. The program above works as in 4_TRADE and does not know the difference."""
    READS = {"last_error", "symbols_get", "symbol_info", "symbol_select", "copy_rates_from_pos", "order_calc_profit", "order_calc_margin"}

    def __init__(self, mt5, folder, say, clock=time):
        self.m, self.folder, self.say, self.clock = mt5, folder, say, clock; self.owner = self.book = None; self.new = True; self.looked = self.saved = 0.0; self.said = set(); self.weekends = {}
        self.price = {}                                                         # of each market: the last price, and when it changed
        self.worth = {}                                                         # of each open trade: what it is worth now
        self.behind = {}                                                        # open trades with a time that nobody has looked at yet (the program was off, or MT5 did not have this market), and since when something about it has been missing
        self.asked = {}                                                         # of each market: when MT5 was asked for the prices of such a time
        self.due = {}                                                           # open trades whose end is known, but MT5 has not said yet what they are worth: when, price, how
        for name in ("order_send", "order_check"): setattr(mt5, name, self.never)          # in this process nothing can reach the broker any more, whatever goes wrong above

    def __getattr__(self, name):
        if name in Shadow.READS: return getattr(self.m, name)
        raise AttributeError(name)

    def never(self, *a, **k): raise RuntimeError("shadow mode sends no orders")

    def once(self, key, text):
        if key not in self.said: self.said.add(key); self.say(text)

    # ---- the connection and the account
    def initialize(self, *a, **k): self.new = True; self.price.clear(); return self.m.initialize(*a, **k)

    def shutdown(self):
        if self.book and self.looked > self.saved: self.save()                  # not at every try to connect again
        return self.m.shutdown()

    def terminal_info(self):
        t = self.m.terminal_info(); return None if t is None else changed(t, trade_allowed=True, tradeapi_disabled=False)          # on paper the button Algo Trading does not matter

    def account_info(self):
        a = self.m.account_info()
        if a is None or not a.login: return a
        if self.book is None:
            t = self.m.terminal_info()
            if t is None or not t.connected or not a.currency: return a                           # what MT5 says about the account may still be empty
            self.begin(a)
        if (a.login, a.server) != self.owner: return a                          # somebody has logged in to another account: the program above notices it and waits
        floating = sum(self.worth.get(q["no"], 0.0) + q["overnight"] for q in self.running()); balance = self.book.d["start"] + sum(q["profit"] + q["overnight"] for q in self.over())
        return changed(a, balance=balance, credit=0.0, equity=balance + floating, profit=floating, margin=0.0, margin_free=balance + floating, trade_mode=DEMO, margin_mode=HEDGING, trade_allowed=True, trade_expert=True)

    def begin(self, a):
        """The notebook of this account: the open paper trades and all that are over."""
        self.owner = a.login, a.server; self.book = Memory(os.path.join(self.folder, f"shadow_{code_of(a)}.json"), True, blank_book()); d = self.book.d
        if self.book.broken: self.say("My list of shadow trades was damaged. I keep it with .broken at the end of its name, and begin a new one.")
        if d["file"] is None:                                                   # a new notebook never writes over the lists of another one
            taken = {Memory(path, False, blank_book()).d["file"] for path in glob.glob(os.path.join(glob.escape(self.folder), "shadow_*.json"))}; n = 1          # also when somebody has moved the lists away
            while n in taken or any(os.path.exists(os.path.join(self.folder, f)) for f in shadow_files(n)): n += 1
            d.update(file=n, start=play_money(a.currency), currency=a.currency, broker=a.company)

    def running(self): return [q for q in self.book.d["trades"] if q["closed"] is None]
    def over(self): return [q for q in self.book.d["trades"] if q["closed"] is not None]

    def save(self, lists=True):
        """Writes the notebook, and the two files for the user when something in them has changed."""
        d = self.book.d; self.saved = self.clock.monotonic()
        if not self.book.save(): self.once("disk", "I cannot write my notes. Is the disk full? Without them the shadow trades are lost when this window is closed."); return
        self.said.discard("disk")
        for name, text in zip(shadow_files(d["file"]), (shadow_list(d), shadow_summary(d))) if lists else ():
            try:
                with open(os.path.join(self.folder, name), "w", encoding="utf-8", newline="\r\n") as f: f.write(text)
                self.said.discard(name)
            except OSError: self.once(name, f"I cannot write {name}. Is it open in another program, Excel for example? Nothing is lost: I try again within the hour.")

    # ---- prices
    def symbol_info_tick(self, name):
        tick = self.m.symbol_info_tick(name); old = self.price.get(name)
        if tick is None: self.price.pop(name, None)
        elif old is None or old[0] != price_of(tick): self.price[name] = price_of(tick), None if old is None else self.clock.monotonic()          # of the first price after a new connection nobody knows how old it is
        return tick

    def moving(self, name):
        """The price now, or None when the market is closed: the price must have changed within the last minute. A real broker would refuse the order then."""
        for n in range(11):
            tick = self.symbol_info_tick(name); since = self.price.get(name, (0, None))[1]
            if tick is None or tick.bid <= 0 or tick.ask <= 0: return None
            if since is not None: return tick if self.clock.monotonic() - since <= 60 else None
            self.clock.sleep(0.5)

    def stored(self, name, a, b):
        """Every price of a market from a to b (ms, MT5 time) that MT5 has stored: times, bids, asks. None when it does not answer."""
        r = self.m.copy_ticks_range(name, int(a // 1000), int(b // 1000) + 1, -1)          # COPY_TICKS_ALL; the function takes whole seconds
        if r is None: return None
        k = (r["time_msc"] >= a) & (r["time_msc"] <= b); return r["time_msc"][k], r["bid"][k], r["ask"][k]

    @staticmethod
    def reached(q, bid, ask):
        """What this price does to a trade: 'stop', 'target' or None. A buy is closed at the bid, a sell at the ask."""
        p, up = (bid, 1) if q["side"] > 0 else (ask, -1)
        return None if p <= 0 else "stop" if q["stop"] and (p - q["stop"]) * up <= 1e-6 else "target" if q["target"] and (p - q["target"]) * up >= -1e-6 else None

    def first(self, q, prices, after):
        """The first of the stored prices after this moment that reaches the stop or the target: (time, price, how). A broker closes at that price, not at the stop itself."""
        t, bid, ask = prices; p, up = (bid, 1) if q["side"] > 0 else (ask, -1); k = p < 0
        if q["stop"]: k = k | ((p - q["stop"]) * up <= 1e-6)
        if q["target"]: k = k | ((p - q["target"]) * up >= -1e-6)
        k = k & (p > 0) & (t > after)
        if not k.any(): return None
        n = int(k.argmax()); return int(t[n]), float(p[n]), self.reached(q, float(bid[n]), float(ask[n]))

    def look(self):
        """What the prices since the last look have done to the open paper trades."""
        now = self.clock.monotonic(); run = self.running(); names = {q["symbol"] for q in run}
        if self.new or now - self.looked > 120:                                 # a start, a new connection, or the PC was asleep
            self.new = False; self.behind = {q["no"]: {} for q in run}; self.due = {}; self.price.clear(); self.asked = {name: self.ask(name) for name in names}
            if run:
                self.clock.sleep(SETTLE); a = self.m.account_info()
                if a is None or (a.login, a.server) != self.owner: self.new = True; return          # another account meanwhile: its prices say nothing about these trades
        for name in names:
            tick = self.symbol_info_tick(name); mine = [q for q in run if q["symbol"] == name]
            if tick is None or tick.bid <= 0 or tick.ask <= 0: self.behind.update({q["no"]: {} for q in mine}); self.asked.pop(name, None); continue          # MT5 does not have this market now: when it is back, the same as after a new connection, for this market only
            if any(q["no"] in self.behind for q in mine):
                if name not in self.asked: self.asked[name] = self.ask(name)
                if self.clock.monotonic() - self.asked[name] < SETTLE: mine = [q for q in mine if q["no"] not in self.behind]
            here = [q["seen"] for q in mine if q["no"] not in self.behind and q["no"] not in self.due and q["seen"] <= tick.time_msc]; prices = self.stored(name, min(here), tick.time_msc + 1000) if here else None
            for q in mine:
                try: self.one(q, tick, prices)
                except Exception as e: self.once(("error", q["no"], str(e)), f"{q['name']}: ERROR (I try again, everything else goes on): " + traceback.format_exc(limit=-4).strip().replace(HERE, "..."))
        self.looked = self.clock.monotonic(); self.awake()

    def ask(self, name): self.m.copy_rates_from_pos(name, M1, 0, 1000); return self.clock.monotonic()          # MT5 fetches missing prices only when somebody asks for them: ask, then give it SETTLE seconds

    def one(self, q, tick, prices):
        no = q["no"]
        if no in self.due: self.finish(q, *self.due[no]); return
        if tick.time_msc < q["seen"]:                                           # MT5 still shows an older price, or its clock went back an hour in autumn: then only the present price counts
            how = self.reached(q, tick.bid, tick.ask) if q["seen"] - tick.time_msc > 600000 and self.price[q["symbol"]][1] is not None and no not in self.behind else None
            if how: self.finish(q, max(tick.time_msc, q["opened"]), float(tick.bid if q["side"] > 0 else tick.ask), how)
            return
        if no in self.behind:
            hit = self.meanwhile(q, tick, self.behind[no])
            if hit is None: return
            del self.behind[no]; upto = tick.time_msc
        elif prices is not None and len(prices[0]) and prices[0][-1] >= q["seen"]: hit = self.first(q, prices, q["seen"]); upto = int(prices[0][-1])
        else:                                                                   # the newest prices are not in the list yet. If that lasts, there is no list
            hit = None; late = tick.time_msc - q["seen"] > 10000; upto = tick.time_msc if late else q["seen"]
            if late: self.once("list", "MT5 gives no list of single prices. I look at the price twice a second instead.")
        how = None if hit else self.reached(q, tick.bid, tick.ask)
        if how: hit = tick.time_msc, float(tick.bid if q["side"] > 0 else tick.ask), how
        if hit:
            if not self.finish(q, *hit): self.due[no] = hit
            return
        if not self.nights(q, tick.time_msc, tick.bid): return
        q["seen"] = max(q["seen"], upto); money = self.m.order_calc_profit(BUY if q["side"] > 0 else SELL, q["symbol"], q["lots"], q["entry"], float(tick.bid if q["side"] > 0 else tick.ask)); self.worth[no] = self.worth.get(no, 0.0) if money is None else money

    def meanwhile(self, q, tick, since):
        """The program, the PC, the connection or this market was away. A real stop would have stood at the broker: was it reached? First the minutes, then the single prices of the minutes in question. (): no. None: MT5 has not loaded them yet."""
        name, a, up = q["symbol"], q["seen"], q["side"]; waited = lambda what: self.clock.monotonic() - since.setdefault(what, self.clock.monotonic())
        i = self.m.symbol_info(name); r = self.m.copy_rates_from_pos(name, M1, 0, min(90000, (tick.time_msc - a) // 60000 + 3)); minute = a // 60000 * 60
        if i is None or r is None or not len(r) or r["time"][-1] < tick.time - tick.time % 60 or r["time"][0] > minute:
            if waited("minutes") < 600: return None
            self.say(f"{q['name']}: MT5 does not show the prices of the time when I was away. I go on with this trade from the present price."); return ()
        r = r[r["time"] >= minute]; t = r["time"].tolist(); since.setdefault("back", tick.time); holes = [abs(v - since["back"]) <= 120 for u, v in zip(t, t[1:]) if v - u > 120]          # MT5 may show the old minutes and the new ones, and nothing in between
        if holes and waited("hole") < (600 if any(holes) else 120): return None
        if any(holes): self.say(f"{q['name']}: MT5 does not show all prices of the time when I was away. I looked at those that it has.")
        spread = r["spread"] * i.point; wide = 0.0 if up > 0 else spread + max(20 * (tick.ask - tick.bid), 0.001 * tick.bid)          # the bars are made of bid prices, and a sell is closed at the ask, which can run away for a moment: look into every minute that came near
        near = (r["low"] <= q["stop"] + 1e-6) | ((r["high"] >= q["target"] - 1e-6) & (q["target"] > 0)) if up > 0 else ((r["high"] + wide >= q["stop"] - 1e-6) & (q["stop"] > 0)) | (r["low"] <= q["target"] + 1e-6)
        for n in near.nonzero()[0]:
            start = int(r["time"][n]) * 1000; prices = self.stored(name, start, min(tick.time_msc, start + 59999)); some = prices is not None and len(prices[0]) > 0; hit = self.first(q, prices, a) if some else None
            whole = some and prices[1].min() <= r["low"][n] + 1e-6 and prices[1].max() >= r["high"][n] - 1e-6          # are all prices of this minute in the list?
            if not whole and waited("prices") < SETTLE: return None
            if hit: return hit
            if whole or start < a: continue                                     # MT5 has the minute, but not its single prices: at the stop, or at the first price when that was beyond it already
            more = 0.0 if up > 0 else float(spread[n]); first, worst, best = (round(float(r[c][n]) + more, i.digits) for c in (("open", "low", "high") if up > 0 else ("open", "high", "low")))
            if self.reached(q, worst, worst) == "stop": return start, min(first, q["stop"], key=lambda v: v * up), "stop"
            if self.reached(q, best, best) == "target": return start, q["target"], "target"
        return ()

    # ---- the broker on paper
    def order_send(self, r):
        self.clock.sleep(DELAY); name = r["symbol"]; reply = lambda code, why="on paper": SimpleNamespace(retcode=code, comment=why)
        if "position" in r: self.look()                                         # its stop may have been reached before the order arrives
        tick, i = self.moving(name), self.m.symbol_info(name)
        if tick is None or i is None: return reply(CLOSED)
        room = i.trade_stops_level * i.point; fits = lambda up, out: all(v == 0 or (out - v) * up * s > room for v, s in ((r["sl"], 1), (r["tp"], -1)))          # may the stop and the target stand there?
        if "position" in r:
            q = next((q for q in self.running() if q["no"] == r["position"]), None)
            if q is None: return reply(10036, "the trade is already over")
            if q["no"] in self.behind or q["no"] in self.due: return reply(1, "MT5 is still loading prices")
            up = q["side"]; out = float(tick.bid if up > 0 else tick.ask)
            if r["action"] == 1: return reply(10009 if self.finish(q, tick.time_msc, out, "program") else 10021)
            if (r["sl"], r["tp"]) == (q["stop"], q["target"]): return reply(NO_CHANGE)
            if not fits(up, out): return reply(10016)
            q.update(stop=r["sl"], target=r["tp"], seen=max(q["seen"], tick.time_msc)); self.save(False); return reply(10009)
        up = 1 if r["type"] == BUY else -1; entry, out = (float(v) for v in ((tick.ask, tick.bid) if up > 0 else (tick.bid, tick.ask)))
        if not r["sl"] or not fits(up, out): return reply(10016)
        money = self.m.order_calc_profit(r["type"], name, r["volume"], entry, r["sl"]); d = self.book.d
        if not money: return reply(10021)
        s = next(s for s in STRATEGIES if s["inputs"]["MagicNumber"] + OWN == r["magic"]); no = max([int(tick.time)] + [q["no"] + 1 for q in d["trades"]])          # its number: never one that was used before, also when the notes were lost
        d["trades"].append(dict(no=no, key=s["key"], name=s["name"], magic=r["magic"], symbol=name, side=up, lots=r["volume"], opened=int(tick.time_msc), entry=entry, first=r["sl"], stop=r["sl"], target=r["tp"], money=abs(money), spread=round(float(tick.ask - tick.bid), i.digits),
                                clock=round((tick.time - self.clock.time()) / 1800) / 2, seen=int(tick.time_msc), day=int(tick.time // 86400), nights=0, overnight=0.0, version=VERSION, closed=None, exit=None, how=None, profit=None)); self.save(); return reply(10009)

    def finish(self, q, at, price, how):
        """Closes a paper trade. False when MT5 cannot say what it is worth: then it is asked again at the next look."""
        profit = self.m.order_calc_profit(BUY if q["side"] > 0 else SELL, q["symbol"], q["lots"], q["entry"], price)
        if profit is None or not self.nights(q, at, price): return False
        q.update(closed=int(at), exit=price, how=how, profit=round(profit, 2), seen=int(at)); [d.pop(q["no"], None) for d in (self.behind, self.due, self.worth)]; self.save(); return True

    def nights(self, q, at, price):
        """Adds the overnight cost up to this moment. Seven nights a week: a market with prices on Saturday and Sunday pays each one, any other pays five times, and one of them counts three. False: MT5 does not say."""
        today = int(at // 86400000)
        if today <= q["day"]: return True
        name = q["symbol"]; i = self.m.symbol_info(name)
        if name not in self.weekends:
            r = self.m.copy_rates_from_pos(name, H1, 0, 400)
            if r is None or len(r) < 200: return False                          # too few to have seen a weekend: MT5 is still loading
            self.weekends[name] = has_weekends(r)
        cost = None if i is None else self.night(q, i, float(price))
        if cost is None: return False
        for day in range(q["day"], today):
            weekday = (day + 4) % 7; times = 1 if self.weekends[name] else 0 if weekday in (0, 6) else 3 if weekday == i.swap_rollover3days else 1          # 0 is Sunday, as in MT5
            q["overnight"] = round(q["overnight"] + times * cost, 2); q["nights"] += times
        q["day"] = today; return True

    def night(self, q, i, price):
        """What one night costs (below zero) or brings, in the currency of the account. MT5 states it in one of several ways: ENUM_SYMBOL_SWAP_MODE. None: MT5 does not answer."""
        rate = i.swap_long if q["side"] > 0 else i.swap_short; mode = i.swap_mode; lot = rate / i.trade_contract_size
        if not mode or not rate: return 0.0
        if mode == 4: return rate * q["lots"]                                   # money per lot, in the currency of the account
        move = {1: rate * i.point, 7: rate * i.point, 8: rate * i.point, 9: lot, 2: lot if i.currency_base == i.currency_profit else lot * price, 3: lot if i.currency_margin == i.currency_profit else lot * price, 5: price * rate / 36000, 6: q["entry"] * rate / 36000}.get(mode)          # as a change of the price
        if move is None: self.once(("night", i.name), f"MT5 states the overnight cost of {i.name} in a way that I do not know ({mode}). It is missing in the results."); return 0.0
        return self.m.order_calc_profit(BUY, q["symbol"], q["lots"], price, price + move)

    # ---- what the program above asks for
    def positions_get(self):
        self.look()
        return tuple(SimpleNamespace(ticket=q["no"], identifier=q["no"], magic=q["magic"], symbol=q["symbol"], type=BUY if q["side"] > 0 else SELL, time=q["opened"] // 1000, price_open=q["entry"], sl=q["stop"], tp=q["target"], volume=q["lots"],
                                     profit=self.worth.get(q["no"], 0.0), swap=q["overnight"]) for q in self.running())

    def history_orders_get(self, position): return tuple(SimpleNamespace(type=BUY if q["side"] > 0 else SELL, sl=q["first"]) for q in self.book.d["trades"] if q["no"] == position)

    def history_deals_get(self, a=0, b=1 << 40, position=None):
        out = []
        for q in self.book.d["trades"]:
            if position is not None and q["no"] != position: continue
            same = dict(position_id=q["no"], magic=q["magic"], symbol=q["symbol"], volume=q["lots"], commission=0.0, fee=0.0)
            out.append(SimpleNamespace(entry=0, time=q["opened"] // 1000, price=q["entry"], profit=0.0, swap=0.0, reason=3, **same))
            if q["closed"] is not None: out.append(SimpleNamespace(entry=1, time=q["closed"] // 1000, price=q["exit"], profit=q["profit"], swap=q["overnight"], reason=HOW[q["how"]], **same))
        return tuple(d for d in out if a <= d.time <= b)

    # ---- for the user
    def awake(self):
        """Notes when the program was running: trades of the other times are missing in the list. Written down once a minute, the files for the user once an hour."""
        d = self.book.d; now = int(self.clock.time()); last = d["last"] or 0; d["begin"] = d["begin"] or now; d["last"] = now
        if last and now - last > 120: d["off"].append([last, now])
        lists = now - last > 120 or now // 3600 != last // 3600
        if lists or self.clock.monotonic() - self.saved >= KEEP: self.save(lists)

    def leave(self, why): d = self.book.d["left"]; d[why] = d.get(why, 0) + 1

    def so_far(self): r = [result_R(q) for q in self.over()]; return f"So far {len(r)} closed shadow trade{'s' if len(r) != 1 else ''}: {sum(r):+.2f}R{won_per_lost(r)}."


def blank_book(): return dict(file=None, start=None, currency=None, broker=None, about=None, begin=None, last=None, off=[], left={}, trades=[])
def shadow_files(n): return [f"shadow_{word}{'' if n == 1 else f'_{n}'}.{end}" for word, end in (("trades", "csv"), ("summary", "txt"))]
def has_weekends(r): return any(g.tm_wday == 5 and g.tm_hour >= 12 or g.tm_wday == 6 and g.tm_hour < 12 for g in (time.gmtime(int(t)) for t in r["time"]))          # Saturday noon to Sunday noon: at some brokers gold ends or begins with an hour of the weekend
def result_R(q): return (q["profit"] + q["overnight"]) / q["money"]


def factor_of(r):
    """The profit factor: won for every 1.00 lost. None while nothing was lost."""
    lost = -sum(v for v in r if v < 0); return sum(v for v in r if v > 0) / lost if lost > 0 else None


def won_per_lost(r): f = factor_of(r); return "" if f is None else f", {f:.2f} won for every 1.00 lost"


def shadow_list(d):
    """All shadow trades as a table for Excel. The times are MT5 time; mt5_clock says how many hours that is ahead of UTC."""
    at = lambda ms: "" if ms is None else time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(ms // 1000)); rows = ["strategy,market,side,lots,opened,entry,first_stop,closed,exit,how,result_R,result,overnight,nights,currency,spread,mt5_clock,program"]
    for q in d["trades"]:
        over = q["closed"] is not None
        rows.append(",".join(str(v) for v in (q["key"], q["symbol"], "buy" if q["side"] > 0 else "sell", q["lots"], at(q["opened"]), q["entry"], q["first"], at(q["closed"]), q["exit"] if over else "", q["how"] or "still open", f"{result_R(q):.3f}" if over else "",
                                              f"{q['profit'] + q['overnight']:.2f}" if over else "", f"{q['overnight']:.2f}", q["nights"], d["currency"], q["spread"], f"UTC{q['clock']:+g}", f"Mirador {q.get('version', VERSION)}")))
    return "\n".join(rows) + "\n"


def shadow_summary(d):
    """The shadow trades in plain words: what each row of the list made, and when the program was not running."""
    when = lambda t: time.strftime("%Y-%m-%d %H:%M", time.gmtime(t)); begin, last = d["begin"] or 0, d["last"] or 0; off = sum(b - a for a, b in d["off"]); cur = d["currency"]; out = [f"MIRADOR {VERSION}, SHADOW MODE. Nothing was really traded.", ""]
    out += [f"First look {when(begin)} UTC, last look {when(last)} UTC. It was running {100 * (1 - off / max(1, last - begin)):.0f}% of that time.", f"Broker: {d['broker']}. Play money at the start: {d['start']:,.2f} {cur}."] + (["At the last start: " + d["about"]] if d["about"] else [])
    row_of = {s["key"]: s["row"] for s in STRATEGIES}; mine = {}; [mine.setdefault(row_of.get(q["key"], q["key"]), []).append(q) for q in d["trades"]]; factor = lambda v: "-" if v is None else f"{v:.2f}"
    def line(what, pf, trades): over = [result_R(q) for q in trades if q["closed"] is not None]; return f"{what}{pf:>8}{factor(factor_of(over)):>8}{len(over):>8}{sum(v > 0 for v in over):>6}{sum(over):>+9.2f}R{len(trades) - len(over):>6}"
    out += ["", f"{'':41}{'PF on':>8}{'PF in':>8}", f"{'Market TF   Trailing system':41}{'the list':>8}{'shadow':>8}{'trades':>8}{'won':>6}{'result':>10}{'open':>6}"]
    out += [line(f"{market:7}{tf:5}{system:29}", f"{pf:.2f}", mine.pop(row, [])) for row, market, tf, system, pf, _ in LIST]
    if mine: out += ["", "Strategies that are not on the list:"] + [line(f"{next(s['name'] for s in STRATEGIES if s['row'] == k) if k in row_of.values() else k:41}", "", v) for k, v in mine.items()]
    every = sorted((q for q in d["trades"] if q["closed"] is not None), key=lambda q: q["closed"]); r = [result_R(q) for q in every]; money = top = d["start"]; drop = 0.0
    for q in every: money += q["profit"] + q["overnight"]; top = max(top, money); drop = max(drop, 1 - money / top)
    out += ["", line(f"{'All together':41}", "", d["trades"]), f"In play money: {money - d['start']:+,.2f} {cur}. Largest fall from its highest point, counted after each closed trade: {100 * drop:.1f}%.", "",
            "PF (profit factor) is what was won for every 1.00 lost: above 1.00 is a profit. R is the amount that a trade risked.",
            "The PF on the list is from 16 May to 13 November 2026. The rows were chosen because of those months, so it is no test. This one is.",
            "A line of this table with fewer than 30 trades says very little. Strategies of one market often take the same move at the same time, so there are far fewer separate chances than trades.",
            "In these results: the real spread, and the overnight cost that MT5 states. Not in them: the broker's commission.",
            "The PF on the list counts other costs: for gold it includes a commission of 0.60 USD per ounce, so the same trades show 0.05 to 0.23 more in shadow. For Bitcoin it has no overnight cost.",
            "Play money does not count the margin of trades that are already open. A real account might have had to leave some trades out, so do not read it as what an account would have earned."]
    for q in d["trades"]:
        if q["closed"] is None and last and last - (q["seen"] // 1000 - 3600 * q["clock"]) > 4 * 86400: out += ["", f"{q['name']}: MT5 has shown no price of {q['symbol']} since {when(q['seen'] // 1000)} (MT5 time). Its open trade cannot end, and it opens no new one."]
    if d["left"]: out += ["", f"Signals that could not be traded: {sum(d['left'].values())} (" + ", ".join(f"{why}: {n}" for why, n in d["left"].items()) + ")."]
    if d["off"]: out += ["", "At these times (UTC) the program was not running, or MT5 had no connection. The trades that began then are missing:"] + [f"   {when(a)} to {when(b)}" for a, b in d["off"][-60:]] + ([f"   and {len(d['off']) - 60} times before that"] if len(d["off"]) > 60 else [])
    return "\n".join(out) + "\n"


BRAKE = "LOSS_LIMIT_REACHED_{}.txt"                                              # one for every account, with the same letters as in the name of its notes
SMALL = "the account is too small"
NO_ANSWER, CANNOT, NO_MARGIN = "MT5 did not answer", "MT5 cannot say", "there is not enough free money (margin)"
FAILED = object()                                                                # the answer of guarded() when an error came in between
EVER = 946684800                                                                 # the year 2000: older than every account


# ------------------------------------------------------------------------------------------------ check and results
LOCKED = "is locked: settings.txt says \"trading = no\""


def check(bot):
    """Looks at everything and says in plain words what is right and what is not, for shadow mode and, when it is unlocked, for trading. Returns the number of problems."""
    m, say, on, bad, trade, small, real = bot.m, bot.say, bot.set["trading"], [], [], [], [s for s in bot.on if bot.set[s.row] == "trade"]          # bad: problems for both modes; trade: only for 4_TRADE
    def line(what, text, problem=None):
        if problem is trade and not on: return
        say(f"{'ok' if problem is None else 'PROBLEM' if problem is bad else '4_TRADE':8}{what:14}{text}")
        if problem is not None: problem.append(what)
    say(f"CHECK, Mirador {VERSION}. Nothing is traded here." + (" A line that begins with 4_TRADE matters only for trading, not for 3_SHADOW." if on else ""))
    bot.link(); t, a = bot.status(); reason = bot.not_allowed(a); line("MT5", f"open and connected to {a.company}")
    line("Account", ("demo account" if a.trade_mode == DEMO else "contest account" if a.trade_mode != REAL else "real account" if reason else "REAL CENT ACCOUNT, the one in settings.txt") + (f", {a.equity:,.2f}" if on else ",") + f" {a.currency}, {'hedging' if a.margin_mode == HEDGING else 'netting'}")
    if reason: line("Account", reason, trade)
    try:
        with open(os.path.join(bot.folder, "test.tmp"), "w") as f: f.write("test")
        os.remove(os.path.join(bot.folder, "test.tmp"))
    except OSError: line("Folder", "I cannot write into my own folder. Is the disk full? If not, unpack the zip into a normal folder, for example your Documents", bad)
    if t.trade_allowed: line("Algo Trading", "is on, also for every EA on your open charts. 3_SHADOW does not need it" + ("" if on else ": switch it off, unless another EA needs it"))
    else: line("Algo Trading", "is off. That is right for 3_SHADOW")
    if not t.trade_allowed: line("Algo Trading", "must be on for 4_TRADE. It also lets every EA on your open charts trade: first remove those that must not. Then press the button \"Algo Trading\" at the top of MT5, it must be green", trade)
    elif t.tradeapi_disabled: line("Algo Trading", "is on, but MT5 blocks Python: Tools > Options > Expert Advisors, take away the tick at \"Disable algorithmic trading via external Python API\"", trade)
    elif not a.trade_allowed or not a.trade_expert: line("Algo Trading", "this login may not trade automatically (investor password, or the broker does not allow it)", trade)
    if os.path.exists(bot.brake_file): line("Loss limit", f"was reached: no new trades are opened. To let it trade again, delete the file {os.path.basename(bot.brake_file)}", trade)
    for kind, word in (("XAU", "Gold"), ("BTC", "Bitcoin")):
        mine = [s for s in bot.on if s.kind == kind]
        if not mine: continue
        name = mine[0].symbol; most = mine[0].x["MaxSpread_Points"] * 0.01
        for _ in range(10):                                                     # a market that was just added has no price for a moment
            i = m.symbol_info(name); tick = m.symbol_info_tick(name)
            if tick is not None and tick.bid > 0: break
            bot.clock.sleep(1)
        if i is None or tick is None or tick.bid <= 0: line(word, f"{name}: MT5 shows no price", bad); continue
        line(word, f"{name} at {tick.bid:.2f}, spread {tick.ask - tick.bid:.2f} (trades only up to {most:.2f}); 1 lot = {i.trade_contract_size:g}, smallest {i.volume_min:g}")
        if tick.ask - tick.bid > most + 1e-9: say(f"{'NOTE':22}the spread is over the limit now. While it is, {word} is not traded.")
        if i.trade_mode != 4: line(word, f"{name}: the broker allows {'only closing' if i.trade_mode == 3 else 'only one side' if i.trade_mode in (1, 2) else 'no trades'} in this market now. If MT5 has another {word.lower() if kind == 'XAU' else word} market, write its name into settings.txt at {'gold' if kind == 'XAU' else 'bitcoin'}_symbol", bad)
        for s in mine:
            stop = on_grid(tick.ask * (1 - s.usual_stop / 100), i.trade_tick_size or i.point, i.digits); loss = abs(m.order_calc_profit(BUY, name, i.volume_min, float(tick.ask), float(stop)) or 0.0)
            if loss > play_money(a.currency) * bot.set["risk_percent"] / 100: line(word, f"{name}: the smallest lot ({i.volume_min:g}) is too big even for the play money of 3_SHADOW", bad); break
        for _ in range(20):                                                     # MT5's clock can only be read from a price that arrives while we look
            new = m.symbol_info_tick(name); ahead = 0 if new is None or price_of(new) == price_of(tick) else new.time - bot.clock.time()
            if ahead or round((tick.time - bot.clock.time()) / 3600) in (2, 3): break
            bot.clock.sleep(0.5)
        if abs(ahead % 3600 - 1800) > 1500 and -12 <= round(ahead / 3600) <= 14 and ahead and round(ahead / 3600) not in (2, 3): say(f"{'NOTE':22}MT5's clock is {round(ahead / 3600):+d} hours from UTC. The strategies were tested with +2 (winter) and +3 (summer).")
        for chart in sorted({s.chart for s in mine} | {s.higher for s in mine if s.higher}):
            own = any(s.chart == chart for s in mine); need = max([BARS + 60 if own else 0] + [3 * s.x["HTF_EMA_Period"] for s in mine if s.higher == chart]); r = None
            for _ in range(15):                                                 # the first time, MT5 has to fetch old bars from the broker
                r = m.copy_rates_from_pos(name, chart, 0, need + 1)
                if r is not None and len(r) > need: break
                bot.clock.sleep(2)
            have = 0 if r is None else len(r) - 1
            if have < need:
                few = [s.name for s in mine if s.higher == chart and have < 3 * s.x["HTF_EMA_Period"]]
                if have < (1000 if own else 2) or len(few) == len(mine): line(word, f"only {have} {CHART[chart]} bars of history, {need} are needed. Open a {CHART[chart]} chart of {name}, hold the Home key for a while, then check again", bad)
                else: say(f"{'NOTE':22}only {have} {CHART[chart]} bars of history of {name}: " + (f"too few for {', '.join(few) if len(few) < 7 else f'{len(few)} strategies'}, the others trade" if few else f"enough to trade, {need} would be better") + f". For more, open its {CHART[chart]} chart and hold the Home key for a while.")
        if kind == "BTC":
            r = m.copy_rates_from_pos(name, H1, 0, 400)
            if r is not None and has_weekends(r): line(word, "your broker shows prices on weekends")
            else: say(f"{'NOTE':22}your broker shows NO prices on weekends. The strategies were tested with weekend prices: without them there are fewer trades, and the results will differ.")
    say(f"{'ok':8}{'Strategies':14}{bot.which()}")
    if on and bot.on and not real: line("Strategies", "no line of settings.txt says \"trade\", so 4_TRADE has nothing to trade", trade)
    if on and real: say(f"{'':22}For 4_TRADE: {len(real)} strateg{'y' if len(real) == 1 else 'ies'}. At most {len(real)} trade{'s' if len(real) > 1 else ''} at the same time, together {len(real) * bot.set['risk_percent']:g}% of the account at risk.")
    if on and real: say(""); say(f"What the usual trade of 4_TRADE would be on this account. (3_SHADOW uses play money: {play_money(a.currency):,.0f} {a.currency}.)"); say(f"{'Strategy':22}{'':6}{'usual trade':24}{'risk':>22}")
    for s in bot.all:
        if bot.set[s.row] == "no" or on and s not in real: continue
        i, tick = m.symbol_info(s.symbol), m.symbol_info_tick(s.symbol)
        if i is None or tick is None or tick.bid <= 0: continue
        stop = on_grid(tick.ask * (1 - s.usual_stop / 100), i.trade_tick_size or i.point, i.digits); size = bot.size(BUY, s.symbol, i, tick.ask, stop) or NO_ANSWER
        if isinstance(size, str):
            only = size.startswith(SMALL) or size == NO_MARGIN                  # this account is too small for it: play money is not
            if only and not on: continue
            say(f"{s.name:22}{'on':6}NOT POSSIBLE: {size}"); (small if size.startswith(SMALL) else trade if only else bad).append(s.name); continue
        if not on: continue
        say(f"{s.name:22}{'on':6}{size[0]:g} lots, stop {tick.ask - stop:.2f} away".ljust(52) + f"{size[1]:>14.2f} {size[3]} ({100 * size[1] / size[2]:.2f}%)")
        if t.trade_allowed and not reason and s is next(z for z in real if z.kind == s.kind):
            r = m.order_check(dict(action=1, symbol=s.symbol, volume=size[0], type=BUY, price=float(tick.ask), sl=float(stop), tp=float(on_grid(tick.ask * 1.2, i.trade_tick_size or i.point, i.digits)), deviation=bot.slip(s, i),
                                   magic=s.magic, comment="Mirador check", type_time=0, type_filling=bot.filling(i)))
            if r is None or r.retcode != 0: say(f"{'NOTE':22}MT5 would not take this order now: {m.last_error()[1] if r is None else WHY.get(r.retcode, r.comment)}")
    theirs = {s.x["MagicNumber"]: s.name for s in bot.all}; both = sorted({theirs[p.magic] for p in bot.ask("positions_get") or () if p.magic in theirs})
    if both and on: say(f"NOTE: the EA has open trades of {', '.join(both)} on this account. Do not run the EA and 4_TRADE with the same strategy: every trade would be made twice.")
    if small and len(small) == len(real): trade.append("the account is too small for every strategy")
    elif small: say(""); say(f"The account is too small for {', '.join(small)}: 4_TRADE leaves their trades out and makes the others. Do not raise risk_percent because of this: it makes the trades of all strategies bigger.")
    say("")
    if not bot.on: say("Every strategy is on \"no\" in settings.txt: nothing new is opened, only trades that are still open are looked after.")
    say("3_SHADOW: " + ("READY." if not bad else f"NOT READY: {', '.join(dict.fromkeys(bad))}."))
    say("4_TRADE:  " + (f"{LOCKED[3:]}. It opens nothing." if not on else "READY." if not bad + trade else f"NOT READY: {', '.join(dict.fromkeys(bad + trade))}."))
    return len(bad + trade)


def results(bot):
    """What every strategy has made so far: on paper, and on this account."""
    found = False
    for path in sorted(glob.glob(os.path.join(glob.escape(bot.folder), "shadow_*.json"))):
        d = Memory(path, False, blank_book()).d
        if d["begin"]: found = True; print(f"\n{shadow_files(d['file'])[1]}:\n\n" + shadow_summary(d))
    if not found: print("\n3_SHADOW: it has not run in this folder yet.")
    if not bot.set["trading"]: print(f"4_TRADE {LOCKED}. So its trades are not shown here.\n"); return 0
    print("\n4_TRADE, the trades on the account that MT5 shows now:"); bot.link(); deals, whole = (), False
    for _ in range(8):                                                          # MT5 fetches the history when somebody asks for it: the first answers can be empty or only a part
        bot.clock.sleep(2); a = bot.m.account_info(); deals = bot.ask("history_deals_get", EVER, int(bot.clock.time()) + 370 * 86400) or ()          # far ahead: the clock of the PC may be wrong
        whole = bool(a and deals) and abs(sum(d.profit + d.commission + d.swap + d.fee for d in deals) - a.balance - a.credit) <= 0.01 * len(deals) + 0.01          # all deals together make the balance of today
        if whole: break
    if not deals: raise NotReady("MT5 shows no history of this account. If you have traded on it, try again in a minute.")
    trades = {}
    for d in deals:
        if d.entry == 0 and d.magic in bot.by_magic: trades[d.position_id] = dict(s=bot.by_magic[d.magic], net=0.0, bought=0.0, sold=0.0)
    for d in deals:
        if d.position_id in trades: q = trades[d.position_id]; q["net"] += d.profit + d.commission + d.swap + d.fee; q["bought" if d.entry == 0 else "sold"] += d.volume
    cur = bot.currency(); print(f"\n{'Strategy':22}{'closed':>8}{'won':>6}{'result ' + cur:>18}{'still open':>12}"); total = 0.0; count = 0
    for s in bot.all:
        mine = [q for q in trades.values() if q["s"] is s]; over = [q["net"] for q in mine if q["sold"] >= q["bought"] - 1e-9]; total += sum(over); count += len(over)
        if mine or bot.set[s.row] == "trade": print(f"{s.name:22}{len(over):>8}{sum(v > 0 for v in over):>6}{sum(over):>18,.2f}{len(mine) - len(over):>12}")
    print(f"{'All':22}{count:>8}{'':6}{total:>18,.2f}\n")
    if not whole: print("NOTE: MT5 does not show the whole history of this account, so trades may be missing here. Try again in a minute.\n")
    return 0


def main(argv, mt5=None):
    mode = argv[1].lower() if len(argv) > 1 else "check"
    if mode not in ("check", "shadow", "trade", "results"): print(__doc__); return 2
    prepare_window(); say = Diary(HERE, name="shadow" if mode == "shadow" else "mirador"); bot = None
    try:
        settings = read_settings(os.path.join(HERE, "settings.txt"))
        if mode == "trade" and not settings["trading"]: raise Stop(f"4_TRADE {LOCKED}. It sends no orders until you write yes there. To try the strategies without orders, start 3_SHADOW.")
        if mt5 is None:
            try: import MetaTrader5 as mt5
            except ImportError as e: raise Stop(f"The MetaTrader5 package for Python does not load ({e}). Start 1_INSTALL.bat first. It works on Windows only. If the text in brackets speaks of an Application Control policy, Windows 11 blocks the file (Smart App Control).")
        bot = Bot(Shadow(mt5, HERE, say) if mode == "shadow" else mt5, settings, mode, say)
        if mode == "check": return 1 if check(bot) else 0
        if mode == "results": return results(bot)
        bot.run()
    except KeyboardInterrupt:
        say("Stopped by you. " + ("Start it again to go on: what the prices do meanwhile to the open shadow trades is worked out then. New signals of the time in between are missed." if mode == "shadow" else "" if mode != "trade" else "Open trades keep their stop at the broker, but the stop no longer follows the price.")); return 0
    except (Stop, NotReady) as e: say(f"STOP: {e}"); return 1
    finally:
        if bot: bot.unlink()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
