#!/usr/bin/env python3
"""Loma for MetaTrader 5 in Python: eleven strategies in one program.

It connects to the MT5 that is open on this PC, reads the prices there, works out the signals with the rules of the EA
XAUUSD_Loma_TrendPullback v1.35 and sends the orders to that MT5. START_HERE.txt explains how to use it.

    loma_mt5.py check      looks at MT5, the account, the two markets and every strategy; sends nothing
    loma_mt5.py watch      runs and writes down what it would trade; sends nothing
    loma_mt5.py trade      runs and trades
    loma_mt5.py results    what every strategy has made so far on this account; sends nothing

It trades on demo accounts and on the ONE real cent account whose number is in settings.txt, on no other account.
The strategies are not proven. They can lose money.
"""
import hashlib, json, math, os, sys, time, traceback

VERSION = "1.0"
HERE = os.path.dirname(os.path.abspath(__file__))

# ---- strategies: written by build.py from the preset files, do not edit ----
#: inputs that are the same in all eleven preset files
SAME = {'AutoScalePoints': True,
 'Stoch_Slowing': 1,
 'HumpWarmupBars': 3000,
 'SkipBigPullback': True,
 'TP_Mode': 1,
 'ScaleWithPrice': True,
 'StochTurnBars': 5,
 'StochTurnHigh': 80.0,
 'StochTurnLow': 20.0,
 'MaxLotSize': 0.0,
 'SkipIfBelowMinLot': True,
 'CommissionPerLot': 0.0,
 'MaxEntryDelaySeconds': 0,
 'TrailStartR': 1.0,
 'TrailMode': 0,
 'UseTradingHours': False,
 'CloseBeforeWeekend': False,
 'MaxHoldMinutes': 0}

#: one row per preset file, with the inputs that differ
STRATEGIES = [{'key': 'bitcoin_1',
  'name': 'Bitcoin 1',
  'market': 'BTC',
  'on': True,
  'preset': 'Loma_BTC_H1_Best1_Both_AllDay_D1',
  'usual_stop': 1.56,
  'inputs': {'MagicNumber': 26122501,
             'TradeDirection': 0,
             'TriggerTimeframe': 16385,
             'MACD_Fast': 10,
             'MACD_Slow': 22,
             'Stoch_K': 5,
             'BigHumpHistory': 40,
             'BigHumpMultiplier': 1.25,
             'BigHumpMinBars': 3,
             'RequireStochLevel': True,
             'StochLow': 15.0,
             'StochHigh': 85.0,
             'TrendBreakRatio': 0.8,
             'MaxSignalsPerBigHump': 99,
             'TrendMaxBars': 120,
             'PullbackMinBars': 4,
             'PullbackMaxRatio': 0.25,
             'SL_Buffer_Points': 18276,
             'TP_Anticipation': 0.1,
             'TP_RR': 20.0,
             'MinRewardRisk': 1.0,
             'MinSL_Points': 30461,
             'MaxSL_Points': 490000,
             'ReferencePrice': 100000.0,
             'UseHTFFilter': True,
             'HTF_Timeframe': 16408,
             'HTF_EMA_Period': 200,
             'UseStochTurnFilter': False,
             'MaxSpread_Points': 3000,
             'MaxSlippage_Points': 1000,
             'TrailDistanceR': 1.0,
             'TrailStep_Points': 200,
             'UseNewsFilter': False,
             'CloseAtEndOfDay': False,
             'EndOfDayTime': '22:00'}},
 {'key': 'bitcoin_2',
  'name': 'Bitcoin 2',
  'market': 'BTC',
  'on': True,
  'preset': 'Loma_BTC_H1_Best2_Both_AllDay_D1',
  'usual_stop': 1.53,
  'inputs': {'MagicNumber': 26122502,
             'TradeDirection': 0,
             'TriggerTimeframe': 16385,
             'MACD_Fast': 10,
             'MACD_Slow': 22,
             'Stoch_K': 10,
             'BigHumpHistory': 10,
             'BigHumpMultiplier': 3.0,
             'BigHumpMinBars': 12,
             'RequireStochLevel': True,
             'StochLow': 15.0,
             'StochHigh': 85.0,
             'TrendBreakRatio': 0.8,
             'MaxSignalsPerBigHump': 3,
             'TrendMaxBars': 40,
             'PullbackMinBars': 3,
             'PullbackMaxRatio': 0.6,
             'SL_Buffer_Points': 6092,
             'TP_Anticipation': 0.1,
             'TP_RR': 20.0,
             'MinRewardRisk': 1.0,
             'MinSL_Points': 30461,
             'MaxSL_Points': 490000,
             'ReferencePrice': 100000.0,
             'UseHTFFilter': True,
             'HTF_Timeframe': 16408,
             'HTF_EMA_Period': 100,
             'UseStochTurnFilter': False,
             'MaxSpread_Points': 3000,
             'MaxSlippage_Points': 1000,
             'TrailDistanceR': 1.0,
             'TrailStep_Points': 200,
             'UseNewsFilter': False,
             'CloseAtEndOfDay': False,
             'EndOfDayTime': '22:00'}},
 {'key': 'bitcoin_3',
  'name': 'Bitcoin 3',
  'market': 'BTC',
  'on': True,
  'preset': 'Loma_BTC_H1_Best3_Both_AllDay_NoFilter',
  'usual_stop': 1.3,
  'inputs': {'MagicNumber': 26122503,
             'TradeDirection': 0,
             'TriggerTimeframe': 16385,
             'MACD_Fast': 8,
             'MACD_Slow': 17,
             'Stoch_K': 10,
             'BigHumpHistory': 20,
             'BigHumpMultiplier': 1.0,
             'BigHumpMinBars': 12,
             'RequireStochLevel': False,
             'StochLow': 20.0,
             'StochHigh': 80.0,
             'TrendBreakRatio': 1.0,
             'MaxSignalsPerBigHump': 2,
             'TrendMaxBars': 240,
             'PullbackMinBars': 4,
             'PullbackMaxRatio': 0.25,
             'SL_Buffer_Points': 18276,
             'TP_Anticipation': 0.1,
             'TP_RR': 20.0,
             'MinRewardRisk': 1.0,
             'MinSL_Points': 60922,
             'MaxSL_Points': 490000,
             'ReferencePrice': 100000.0,
             'UseHTFFilter': False,
             'HTF_Timeframe': 16388,
             'HTF_EMA_Period': 200,
             'UseStochTurnFilter': False,
             'MaxSpread_Points': 3000,
             'MaxSlippage_Points': 1000,
             'TrailDistanceR': 1.0,
             'TrailStep_Points': 200,
             'UseNewsFilter': False,
             'CloseAtEndOfDay': False,
             'EndOfDayTime': '22:00'}},
 {'key': 'bitcoin_4',
  'name': 'Bitcoin 4',
  'market': 'BTC',
  'on': True,
  'preset': 'Loma_BTC_H1_Best4_Both_AllDay_D1',
  'usual_stop': 1.82,
  'inputs': {'MagicNumber': 26122504,
             'TradeDirection': 0,
             'TriggerTimeframe': 16385,
             'MACD_Fast': 8,
             'MACD_Slow': 17,
             'Stoch_K': 10,
             'BigHumpHistory': 20,
             'BigHumpMultiplier': 3.0,
             'BigHumpMinBars': 12,
             'RequireStochLevel': True,
             'StochLow': 15.0,
             'StochHigh': 85.0,
             'TrendBreakRatio': 0.8,
             'MaxSignalsPerBigHump': 99,
             'TrendMaxBars': 120,
             'PullbackMinBars': 1,
             'PullbackMaxRatio': 1.5,
             'SL_Buffer_Points': 18276,
             'TP_Anticipation': 0.1,
             'TP_RR': 20.0,
             'MinRewardRisk': 1.0,
             'MinSL_Points': 18276,
             'MaxSL_Points': 490000,
             'ReferencePrice': 100000.0,
             'UseHTFFilter': True,
             'HTF_Timeframe': 16408,
             'HTF_EMA_Period': 100,
             'UseStochTurnFilter': False,
             'MaxSpread_Points': 3000,
             'MaxSlippage_Points': 1000,
             'TrailDistanceR': 1.0,
             'TrailStep_Points': 200,
             'UseNewsFilter': False,
             'CloseAtEndOfDay': False,
             'EndOfDayTime': '22:00'}},
 {'key': 'bitcoin_5',
  'name': 'Bitcoin 5',
  'market': 'BTC',
  'on': True,
  'preset': 'Loma_BTC_H1_Best5_Both_AllDay_H4',
  'usual_stop': 1.56,
  'inputs': {'MagicNumber': 26122505,
             'TradeDirection': 0,
             'TriggerTimeframe': 16385,
             'MACD_Fast': 10,
             'MACD_Slow': 22,
             'Stoch_K': 10,
             'BigHumpHistory': 10,
             'BigHumpMultiplier': 1.0,
             'BigHumpMinBars': 8,
             'RequireStochLevel': True,
             'StochLow': 25.0,
             'StochHigh': 75.0,
             'TrendBreakRatio': 1.5,
             'MaxSignalsPerBigHump': 1,
             'TrendMaxBars': 240,
             'PullbackMinBars': 6,
             'PullbackMaxRatio': 0.25,
             'SL_Buffer_Points': 6092,
             'TP_Anticipation': 0.1,
             'TP_RR': 20.0,
             'MinRewardRisk': 1.0,
             'MinSL_Points': 18276,
             'MaxSL_Points': 490000,
             'ReferencePrice': 100000.0,
             'UseHTFFilter': True,
             'HTF_Timeframe': 16388,
             'HTF_EMA_Period': 50,
             'UseStochTurnFilter': False,
             'MaxSpread_Points': 3000,
             'MaxSlippage_Points': 1000,
             'TrailDistanceR': 1.0,
             'TrailStep_Points': 200,
             'UseNewsFilter': False,
             'CloseAtEndOfDay': False,
             'EndOfDayTime': '22:00'}},
 {'key': 'bitcoin_30min',
  'name': 'Bitcoin 30min',
  'market': 'BTC',
  'on': True,
  'preset': 'Loma_WF_BTC_M30_xlzc_stoch_01_Buy_AllDay_NoFilter',
  'usual_stop': 0.92,
  'inputs': {'MagicNumber': 26113701,
             'TradeDirection': 2,
             'TriggerTimeframe': 30,
             'MACD_Fast': 12,
             'MACD_Slow': 26,
             'Stoch_K': 7,
             'BigHumpHistory': 20,
             'BigHumpMultiplier': 1.25,
             'BigHumpMinBars': 5,
             'RequireStochLevel': False,
             'StochLow': 20.0,
             'StochHigh': 80.0,
             'TrendBreakRatio': 1.0,
             'MaxSignalsPerBigHump': 99,
             'TrendMaxBars': 80,
             'PullbackMinBars': 1,
             'PullbackMaxRatio': 0.8,
             'SL_Buffer_Points': 2000,
             'TP_Anticipation': 0.2,
             'TP_RR': 3.0,
             'MinRewardRisk': 0.6,
             'MinSL_Points': 10000,
             'MaxSL_Points': 0,
             'ReferencePrice': 72408.79,
             'UseHTFFilter': False,
             'HTF_Timeframe': 16388,
             'HTF_EMA_Period': 100,
             'UseStochTurnFilter': True,
             'MaxSpread_Points': 3000,
             'MaxSlippage_Points': 1000,
             'TrailDistanceR': 0.5,
             'TrailStep_Points': 200,
             'UseNewsFilter': True,
             'CloseAtEndOfDay': True,
             'EndOfDayTime': '21:00'}},
 {'key': 'gold_1',
  'name': 'Gold 1',
  'market': 'XAU',
  'on': True,
  'preset': 'Loma_Gold_H1_Best1_Both_AllDay_D1',
  'usual_stop': 1.37,
  'inputs': {'MagicNumber': 26122506,
             'TradeDirection': 0,
             'TriggerTimeframe': 16385,
             'MACD_Fast': 12,
             'MACD_Slow': 26,
             'Stoch_K': 5,
             'BigHumpHistory': 20,
             'BigHumpMultiplier': 2.0,
             'BigHumpMinBars': 3,
             'RequireStochLevel': False,
             'StochLow': 15.0,
             'StochHigh': 85.0,
             'TrendBreakRatio': 0.6,
             'MaxSignalsPerBigHump': 99,
             'TrendMaxBars': 120,
             'PullbackMinBars': 6,
             'PullbackMaxRatio': 0.8,
             'SL_Buffer_Points': 97,
             'TP_Anticipation': 0.1,
             'TP_RR': 20.0,
             'MinRewardRisk': 1.0,
             'MinSL_Points': 97,
             'MaxSL_Points': 19600,
             'ReferencePrice': 4000.0,
             'UseHTFFilter': True,
             'HTF_Timeframe': 16408,
             'HTF_EMA_Period': 50,
             'UseStochTurnFilter': False,
             'MaxSpread_Points': 60,
             'MaxSlippage_Points': 20,
             'TrailDistanceR': 1.0,
             'TrailStep_Points': 10,
             'UseNewsFilter': False,
             'CloseAtEndOfDay': False,
             'EndOfDayTime': '22:00'}},
 {'key': 'gold_2',
  'name': 'Gold 2',
  'market': 'XAU',
  'on': False,
  'preset': 'Loma_Gold_H1_Best2_Both_AllDay_H4',
  'usual_stop': 1.83,
  'inputs': {'MagicNumber': 26122507,
             'TradeDirection': 0,
             'TriggerTimeframe': 16385,
             'MACD_Fast': 16,
             'MACD_Slow': 35,
             'Stoch_K': 7,
             'BigHumpHistory': 20,
             'BigHumpMultiplier': 2.0,
             'BigHumpMinBars': 12,
             'RequireStochLevel': True,
             'StochLow': 15.0,
             'StochHigh': 85.0,
             'TrendBreakRatio': 1.5,
             'MaxSignalsPerBigHump': 99,
             'TrendMaxBars': 100000,
             'PullbackMinBars': 6,
             'PullbackMaxRatio': 0.8,
             'SL_Buffer_Points': 194,
             'TP_Anticipation': 0.1,
             'TP_RR': 20.0,
             'MinRewardRisk': 1.0,
             'MinSL_Points': 291,
             'MaxSL_Points': 19600,
             'ReferencePrice': 4000.0,
             'UseHTFFilter': True,
             'HTF_Timeframe': 16388,
             'HTF_EMA_Period': 200,
             'UseStochTurnFilter': False,
             'MaxSpread_Points': 60,
             'MaxSlippage_Points': 20,
             'TrailDistanceR': 1.0,
             'TrailStep_Points': 10,
             'UseNewsFilter': False,
             'CloseAtEndOfDay': False,
             'EndOfDayTime': '22:00'}},
 {'key': 'gold_3',
  'name': 'Gold 3',
  'market': 'XAU',
  'on': True,
  'preset': 'Loma_Gold_H1_Best3_Both_AllDay_H4',
  'usual_stop': 1.43,
  'inputs': {'MagicNumber': 26122508,
             'TradeDirection': 0,
             'TriggerTimeframe': 16385,
             'MACD_Fast': 16,
             'MACD_Slow': 35,
             'Stoch_K': 10,
             'BigHumpHistory': 40,
             'BigHumpMultiplier': 1.0,
             'BigHumpMinBars': 3,
             'RequireStochLevel': True,
             'StochLow': 25.0,
             'StochHigh': 75.0,
             'TrendBreakRatio': 0.8,
             'MaxSignalsPerBigHump': 99,
             'TrendMaxBars': 100000,
             'PullbackMinBars': 3,
             'PullbackMaxRatio': 0.8,
             'SL_Buffer_Points': 48,
             'TP_Anticipation': 0.1,
             'TP_RR': 20.0,
             'MinRewardRisk': 1.0,
             'MinSL_Points': 970,
             'MaxSL_Points': 19600,
             'ReferencePrice': 4000.0,
             'UseHTFFilter': True,
             'HTF_Timeframe': 16388,
             'HTF_EMA_Period': 20,
             'UseStochTurnFilter': False,
             'MaxSpread_Points': 60,
             'MaxSlippage_Points': 20,
             'TrailDistanceR': 1.0,
             'TrailStep_Points': 10,
             'UseNewsFilter': False,
             'CloseAtEndOfDay': False,
             'EndOfDayTime': '22:00'}},
 {'key': 'gold_4',
  'name': 'Gold 4',
  'market': 'XAU',
  'on': True,
  'preset': 'Loma_Gold_H1_Best4_Both_AllDay_NoFilter',
  'usual_stop': 1.73,
  'inputs': {'MagicNumber': 26122509,
             'TradeDirection': 0,
             'TriggerTimeframe': 16385,
             'MACD_Fast': 12,
             'MACD_Slow': 26,
             'Stoch_K': 10,
             'BigHumpHistory': 10,
             'BigHumpMultiplier': 3.0,
             'BigHumpMinBars': 8,
             'RequireStochLevel': False,
             'StochLow': 25.0,
             'StochHigh': 75.0,
             'TrendBreakRatio': 1.5,
             'MaxSignalsPerBigHump': 1,
             'TrendMaxBars': 240,
             'PullbackMinBars': 6,
             'PullbackMaxRatio': 0.8,
             'SL_Buffer_Points': 97,
             'TP_Anticipation': 0.1,
             'TP_RR': 20.0,
             'MinRewardRisk': 1.0,
             'MinSL_Points': 485,
             'MaxSL_Points': 19600,
             'ReferencePrice': 4000.0,
             'UseHTFFilter': False,
             'HTF_Timeframe': 16388,
             'HTF_EMA_Period': 200,
             'UseStochTurnFilter': False,
             'MaxSpread_Points': 60,
             'MaxSlippage_Points': 20,
             'TrailDistanceR': 1.0,
             'TrailStep_Points': 10,
             'UseNewsFilter': False,
             'CloseAtEndOfDay': False,
             'EndOfDayTime': '22:00'}},
 {'key': 'gold_5',
  'name': 'Gold 5',
  'market': 'XAU',
  'on': True,
  'preset': 'Loma_Gold_H1_Best5_Both_AllDay_D1',
  'usual_stop': 1.3,
  'inputs': {'MagicNumber': 26122510,
             'TradeDirection': 0,
             'TriggerTimeframe': 16385,
             'MACD_Fast': 12,
             'MACD_Slow': 26,
             'Stoch_K': 10,
             'BigHumpHistory': 40,
             'BigHumpMultiplier': 2.0,
             'BigHumpMinBars': 5,
             'RequireStochLevel': False,
             'StochLow': 20.0,
             'StochHigh': 80.0,
             'TrendBreakRatio': 1.5,
             'MaxSignalsPerBigHump': 3,
             'TrendMaxBars': 240,
             'PullbackMinBars': 4,
             'PullbackMaxRatio': 0.25,
             'SL_Buffer_Points': 48,
             'TP_Anticipation': 0.1,
             'TP_RR': 20.0,
             'MinRewardRisk': 1.0,
             'MinSL_Points': 485,
             'MaxSL_Points': 19600,
             'ReferencePrice': 4000.0,
             'UseHTFFilter': True,
             'HTF_Timeframe': 16408,
             'HTF_EMA_Period': 50,
             'UseStochTurnFilter': False,
             'MaxSpread_Points': 60,
             'MaxSlippage_Points': 20,
             'TrailDistanceR': 1.0,
             'TrailStep_Points': 10,
             'UseNewsFilter': False,
             'CloseAtEndOfDay': False,
             'EndOfDayTime': '22:00'}}]
# ---- end of strategies ----

#: Own magic number = the preset's number + this. So the EA and this program never touch each other's trades.
OWN = 10_000_000
#: What this program does not do. A strategy that asks for it is refused, never traded differently from its preset.
ONLY = dict(AutoScalePoints=True, Stoch_Slowing=1, HumpWarmupBars=3000, SkipBigPullback=True, TP_Mode=1, ScaleWithPrice=True, MaxLotSize=0,
            SkipIfBelowMinLot=True, MaxEntryDelaySeconds=0, TrailMode=0, UseTradingHours=False, CloseBeforeWeekend=False, MaxHoldMinutes=0)

M1, M30, H1, H4, D1 = 1, 30, 16385, 16388, 16408                                # MT5's own numbers for the charts
SECONDS = {M1: 60, M30: 1800, H1: 3600, H4: 14400, D1: 86400}
CHART = {M30: "30-minute", H1: "1-hour", H4: "4-hour", D1: "daily"}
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


def turned(side, high, low, close, x):
    """The EA's StochTurnCheck: the Stochastic (7, 1, 7) was at its extreme within the last bars and has turned."""
    k = stochastic(high, low, close, 7); last = k[-x["StochTurnBars"]:]; m = k[-1]
    if len(last) < x["StochTurnBars"] or None in last: return False
    line = sum(k[-7:]) / 7.0 if len(k) >= 7 and None not in k[-7:] else None
    if side < 0: return max(last) >= x["StochTurnHigh"] and ((line is not None and m < line) or m < x["StochTurnHigh"])
    return min(last) <= x["StochTurnLow"] and ((line is not None and m > line) or m > x["StochTurnLow"])


def price_of(tick): return tick.time_msc, tick.bid, tick.ask


def on_grid(price, grid, digits):
    return round(math.floor(price / grid + 0.5) * grid, digits)


def make_plan(side, ref, bid, ask, x, grid, digits, room):
    """Entry, stop and target as the EA's BuildTradePlan makes them (points of 0.01). A text instead when the EA would not trade."""
    scale = bid / x["ReferencePrice"]; buffer = x["SL_Buffer_Points"] * 0.01 * scale
    if side < 0:
        entry = bid; stop = on_grid(ref + buffer + max(0.0, ask - bid), grid, digits); risk = stop - entry
        if risk <= 0: return "the stop would not be above the price"
        target = on_grid(entry - x["TP_RR"] * risk, grid, digits); reward = entry - target; near = min(stop - ask, ask - target)
    else:
        entry = ask; stop = on_grid(ref - buffer, grid, digits); risk = entry - stop
        if risk <= 0: return "the stop would not be below the price"
        target = on_grid(entry + x["TP_RR"] * risk, grid, digits); reward = target - entry; near = min(bid - stop, target - bid)
    if near <= room: return "the stop or the target is closer to the price than the broker allows"
    if risk / 0.01 < x["MinSL_Points"] * scale: return f"the stop is too close ({risk:.2f} away, the least is {x['MinSL_Points'] * 0.01 * scale:.2f})"
    if x["MaxSL_Points"] > 0 and risk / 0.01 > x["MaxSL_Points"] * scale: return f"the stop is too far ({risk:.2f} away, the most is {x['MaxSL_Points'] * 0.01 * scale:.2f})"
    if reward <= 0 or reward < x["MinRewardRisk"] * risk: return "the target is too close for this risk"
    return entry, stop, target


def day_end(opened, minutes):
    """The first closing time (minutes after midnight, MT5 time) after a trade was opened."""
    t = opened - opened % 86400 + minutes * 60
    return t if t > opened else t + 86400


# ------------------------------------------------------------------------------------------------ settings, notes, log
class Strategy:
    def __init__(self, row):
        x = self.x = dict(SAME, **row["inputs"]); self.key, self.name, self.kind, self.usual_stop = row["key"], row["name"], row["market"], row["usual_stop"]
        for k, v in ONLY.items():
            if x[k] != v: raise Stop(f"{self.name}: this program cannot do {k} = {x[k]}")
        self.magic = x["MagicNumber"] + OWN; self.chart = x["TriggerTimeframe"]; self.higher = x["HTF_Timeframe"] if x["UseHTFFilter"] else None; self.no_entry_bar = None
        self.closes = int(x["EndOfDayTime"][:2]) * 60 + int(x["EndOfDayTime"][3:]) if x["CloseAtEndOfDay"] else None


DEFAULTS = dict(risk_percent=0.5, real_cent_account="", gold_symbol="auto", bitcoin_symbol="auto", stop_after_loss_percent=20.0, mt5_path="auto")


def read_settings(path):
    """settings.txt: name = value, one per line; everything after ; is a remark. Unknown names and odd values end the program."""
    values = dict(DEFAULTS, **{r["key"]: r["on"] for r in STRATEGIES}); given = set()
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
        if isinstance(values[name], bool):
            if v.lower() not in ("yes", "no"): raise Stop(f"settings.txt, line {number}: write yes or no after {name}.")
            values[name] = v.lower() == "yes"
        elif isinstance(values[name], float):
            try: values[name] = float(v.replace(",", ".").rstrip("% "))
            except ValueError: raise Stop(f"settings.txt, line {number}: write a number after {name}.")
        else: values[name] = os.path.expandvars(v) if name == "mt5_path" and v else v or DEFAULTS[name]
    lost = [r["key"] for r in STRATEGIES if r["key"] not in given]
    if lost: raise Stop(f"settings.txt: the line of {lost[0]} is missing. Write \"{lost[0]} = no\" to switch it off, or \"{lost[0]} = yes\".")
    if not 0.01 <= values["risk_percent"] <= 2.0: raise Stop("settings.txt: risk_percent must be between 0.01 and 2.")
    if not 0 <= values["stop_after_loss_percent"] <= 90: raise Stop("settings.txt: stop_after_loss_percent must be between 0 and 90.")
    if values["real_cent_account"] and not values["real_cent_account"].isdigit(): raise Stop("settings.txt: real_cent_account must be only the digits of the account number.")
    return values


class Memory:
    """What has to survive a restart: one small file per account. The account number is not in it, nor in its name."""

    def __init__(self, folder, account, keep):
        self.keep = keep; self.path = os.path.join(folder, f"memory_{account}.json"); self.d = dict(decided={}, sent={}, open={}, symbols={}, begin=None, level=1.0, best=1.0, last=None, size=None, deals=0, gap=[], unclear=None, braked=False); self.broken = False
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
        raise Stop("I cannot read my own notes: another program holds the file memory_... in my folder. Start again in a minute.")

    def save(self):
        if not self.keep: return True                                           # only the trading program writes: a check beside it must not disturb it
        for n in range(5):
            try:
                with open(self.path + ".new", "w", encoding="utf-8") as f: json.dump(self.d, f, indent=1)
                os.replace(self.path + ".new", self.path); return True
            except OSError: time.sleep(0.1)                                     # a virus scanner may hold the file for a moment
        return False


class Diary:
    """Prints a line and adds it to the log of the day. Never writes the account number, name or password."""

    def __init__(self, folder, clock=time):
        self.folder = os.path.join(folder, "logs"); self.clock = clock

    def __call__(self, text):
        now = self.clock.localtime(); line = f"{time.strftime('%Y-%m-%d %H:%M:%S', now)}  {text}"; print(line, flush=True)
        try:
            os.makedirs(self.folder, exist_ok=True)
            with open(os.path.join(self.folder, f"loma_{time.strftime('%Y-%m-%d', now)}.txt"), "a", encoding="utf-8") as f: f.write(line.replace(os.path.expanduser("~"), "%USERPROFILE%") + "\n")          # no Windows user name in the log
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


def only_copy(account):
    """False when this program already runs for this account on this PC. The lock ends with the program."""
    if os.name != "nt": return True
    import ctypes
    k = ctypes.WinDLL("kernel32", use_last_error=True); k.CreateMutexW.restype = ctypes.c_void_p
    only_copy.lock = k.CreateMutexW(None, False, f"Local\\Loma_MT5_Python_{account}")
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
        self.all = [Strategy(r) for r in STRATEGIES]; self.on = [s for s in self.all if settings[s.key]]; self.by_magic = {s.magic: s for s in self.all}
        self.linked = False; self.login = None; self.path = None; self.mem = None; self.trouble = None; self.blocked = None; self.waiting = []; self.pause = {}; self.moved = {}; self.said = set(); self.infos = {}; self.missing = {}; self.groups = []; self.ready = False; self.fill = {}; self.refused = {}; self.asked = {}; self.stood = {}; self.since = self.looked = 0.0; self.new = False; self.here = {}; self.away = {}; self.back = {}; self.failed = {}; self.told = {}; self.fresh = False

    # ---- the connection
    def link(self):
        paths = self.terminals(); want = self.path or self.set["mt5_path"]     # after the first time only the same MT5 again, even when others are open
        if want.lower() != "auto": paths = [p for p in paths if os.path.normcase(p[0]) == os.path.normcase(want)]
        if not paths: raise NotReady("MT5 is not open" + (" at the place that settings.txt names" if want.lower() != "auto" and not self.path else "") + ". Open MT5 and log in to your account.")
        if len(paths) > 1: raise Stop("More than one MT5 is open. Close the others, or put the line of the right one in place of \"mt5_path = auto\" in settings.txt (you can copy it from today's file in the folder logs):\n" + "\n".join(f"   mt5_path = {p[0]}" for p in paths))
        path, portable = paths[0]
        if not self.python_link(path): raise NotReady("MT5 is just starting or closing. If this line stays for more than a minute: open MT5 the normal way (not \"as administrator\"), tick \"Python integration\" at Tools > Options > Community if your MT5 has it, then close MT5 and open it again.")
        if not (self.m.initialize(path, timeout=20000, portable=True) if portable else self.m.initialize(path, timeout=20000)):
            error = self.m.last_error(); self.m.shutdown()
            raise NotReady(f"MT5 is open but does not answer ({error[1]}). Log in to your account in MT5. If you are logged in: close MT5 and open it again, the normal way (not \"as administrator\").")
        self.linked = True
        t, a = self.status(); reason = self.not_allowed(a)
        if reason: raise (Stop if self.login is None else NotReady)(reason)
        account = hashlib.sha256(f"{a.server}|{a.login}".encode()).hexdigest()[:10]
        if self.login is None:
            if self.mode in ("watch", "trade") and not only_copy(account): raise Stop("This program is already running for this account, in another window.")
            self.mem = Memory(self.folder, account, self.mode == "trade"); self.login, self.path = (a.login, a.server), path; self.brake_file = os.path.join(self.folder, BRAKE.format(account)); self.shown = a.trade_mode
            if self.mem.broken and self.mode == "trade": self.say("My notes were damaged. I make new ones from what MT5 shows.")
            if not self.mem.save(): raise Stop("I cannot write into my own folder. Is the disk full? If not, start again in a minute. If that does not help, unpack the zip into a normal folder, for example your Documents.")
        self.missing.clear()                                                    # the ten minutes of finished() count only while MT5 is there
        if self.ready:
            for name in {g.symbol for g in self.groups}: self.guarded(("select", name), name, self.m.symbol_select, name, True)          # connected again: the markets are known. Nothing here may end the program or hold it up, trades may be open
        else:
            self.markets(); self.ready = True
            if self.mode in ("watch", "trade"):
                self.say(f"Account: {'demo' if a.trade_mode == DEMO else 'REAL CENT ACCOUNT'}, {a.equity:,.2f} {a.currency}. Risk per trade {self.set['risk_percent']:g}%. Strategies: {', '.join(s.name for s in self.on) or 'none, I only look after open trades'}.")
                if self.mode == "trade" and os.path.exists(self.brake_file): self.say(f"NO NEW TRADES: the loss limit was reached. To let it trade again, delete the file {os.path.basename(self.brake_file)}.")
        self.since = self.clock.monotonic(); self.new = True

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
            if len(found) > 1: found = [i for i in found if i.visible] or found
            if len(found) > 1: found = [i for i in found if i.name == before] or found
            if not found:
                text = f"Your broker shows no {word} market with a name like {stem}. If MT5 has one under another name, write that name into settings.txt at {setting}. If this account has none, write no at every line that begins with {'gold_' if kind == 'XAU' else 'bitcoin_'} and has yes."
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
        if self.mode == "watch": blocked = "watching only"
        elif not t.trade_allowed: blocked = "the Algo Trading button in MT5 is off. It also lets every EA on your open charts trade: first remove those that must not. Then press it, it must be green"
        elif t.tradeapi_disabled: blocked = "MT5 blocks trading by Python: Tools > Options > Expert Advisors, take away the tick at \"Disable algorithmic trading via external Python API\""
        elif not a.trade_allowed: blocked = "this login cannot trade (is it the investor password?)"
        elif not a.trade_expert: blocked = "the broker does not allow automatic trading on this account"
        if blocked != self.blocked:
            if blocked and self.mode != "watch": self.say(f"CANNOT TRADE NOW: {blocked}.")
            elif self.blocked: self.say("Trading is possible again.")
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
        self.say(f"Loma in Python {VERSION}. " + ("It only watches: it sends no orders." if self.mode == "watch" else "It trades. Keep this window and MT5 open.")); errors = 0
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
        now = self.clock.monotonic(); self.pause = {k: v for k, v in self.pause.items() if v > now}; self.moved = {k: v for k, v in self.moved.items() if v > now}; tickets = {p.ticket for p in own} | {int(i) for i in self.mem.d["open"]}; self.refused = {k: v for k, v in self.refused.items() if k in tickets}; self.asked = {k: v for k, v in self.asked.items() if k in tickets}; self.stood = {k: v for k, v in self.stood.items() if k in tickets}

    def one_trade(self, p, tick):
        s = self.by_magic[p.magic]
        if tick is not None and not self.blocked and s.closes is not None and tick.time >= day_end(p.time, s.closes): s.no_entry_bar = tick.time - tick.time % SECONDS[s.chart]; return self.close(p, s, tick, f"it is past {s.closes // 60:02d}:{s.closes % 60:02d} MT5 time")
        n = self.note(p)
        if n and tick is not None and not self.blocked: self.follow(p, s, n, tick)

    def follow(self, p, s, n, tick):
        """The EA's TRAIL_RISK: from TrailStartR on, the stop follows TrailDistanceR behind the price. It never moves back."""
        i = self.info(p.symbol); up = 1 if p.type == BUY else -1; price = tick.bid if up > 0 else tick.ask; room = max(i.trade_stops_level, i.trade_freeze_level) * i.point
        last = n["last"] = max(n.get("last", n["stop"]), p.sl or n["stop"], key=lambda v: v * up)            # the best place that the stop has had
        if self.resting(p, tick): return
        if p.sl == 0 and (price - last) * up <= 0: return self.close(p, s, tick, "it has no stop, and the price is past the place where the stop belongs")
        if (price - p.price_open) * up >= s.x["TrailStartR"] * n["R"]: new = on_grid(price - up * s.x["TrailDistanceR"] * n["R"], i.trade_tick_size or i.point, i.digits)
        elif p.sl != 0: return
        else: new = last                                                        # a trade must never be without a stop: it goes back to where it was
        if p.sl == 0: new = max(new, last, key=lambda v: v * up)
        if p.sl != 0 and not ((new - p.sl) * up >= s.x["TrailStep_Points"] * 0.01 and (new - p.sl) * up > 0.5 * i.point): return
        if (price - new) * up <= room or p.sl != 0 and (new - p.sl) * up < JUMP * n["R"] and self.clock.monotonic() < self.moved.get(p.ticket, 0): return
        code, text = self.send(dict(action=6, symbol=p.symbol, position=int(p.ticket), sl=float(new), tp=float(p.tp), magic=s.magic))         # TRADE_ACTION_SLTP
        stuck = self.asked.get(p.ticket) == p.sl; self.asked[p.ticket] = p.sl   # the last change was taken but never showed up: ask more and more seldom
        if code in DONE or code == NO_CHANGE:
            n["last"] = max(last, new, key=lambda v: v * up); self.moved[p.ticket] = self.clock.monotonic() + MOVE; self.rest(p, tick, stuck); self.once(("follows", p.ticket), f"{s.name}: the stop is now at {new:.{i.digits}f}" + (" and follows the price." if new != n["stop"] else ", where it belongs."))
        else: self.rest(p, tick, True); self.once(("move", p.ticket, code), f"{s.name}: moving the stop was refused: {text}. I keep trying.")

    def close(self, p, s, tick, why):
        if self.resting(p, tick): return
        self.once(("close", p.ticket), f"{s.name}: closing the trade: {why}.")
        i = self.info(p.symbol); up = p.type == BUY
        code, text = self.send(dict(action=1, symbol=p.symbol, position=int(p.ticket), volume=float(p.volume), type=SELL if up else BUY, price=float(tick.bid if up else tick.ask),
                                    deviation=self.slip(s, i), magic=s.magic, comment="Loma PY close", type_time=0, type_filling=self.filling(i)))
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
        elif self.clock.monotonic() - first < 600: return                       # just after a new connection the list may be incomplete: ask again
        else: self.say(f"{name}: the trade is gone, but MT5's history does not show how it ended.")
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
        for chart, count in [(M1, 61), (g.chart, BARS + WARM + 1)] + [(c, 3001) for c in {s.higher for s in g.strategies if s.higher}]: self.m.copy_rates_from_pos(g.symbol, chart, 0, count)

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
        higher = {}
        for chart in {s.higher for s in g.strategies if s.higher}:
            h = self.rates(g.symbol, chart, 3001)
            if h is None or not h["time"][-1] <= bar < h["time"][-1] + SECONDS[chart]: return f"the {CHART[chart]} bars are not up to date"
            higher[chart] = h["close"][:-1].tolist()
        if tick.time - first > LATE and g.done is None:
            self.say(f"{g.symbol}: the {CHART[g.chart]} bar of {hhmm(bar)} is already running. The first signals can come at {hhmm(bar + g.seconds)} MT5 time, or later if the market is closed then.")
        self.brake(tick.time); start = max(0, len(times) - BARS); macd, stoch, found = {}, {}, []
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
            if signal is None or bar - times[-1] > 2 * g.seconds: continue      # no signal, or the market was closed for too long after it
            side, ref = signal; found.append(s.name); word = "BUY" if side > 0 else "SELL"; why = None
            if s.higher:
                c = higher[s.higher]; period = x["HTF_EMA_Period"]
                if len(c) < 3 * period: why = f"MT5 has only {len(c)} {CHART[s.higher]} bars, the strategy needs {3 * period}"
                elif not (c[-1] - ema(c, period)[-1]) * side > 0: why = f"the {CHART[s.higher]} trend is against it"
            if why is None and x["UseStochTurnFilter"] and not turned(side, high, low, close, x): why = "the Stochastic has not turned"
            if why is None and len(times) < 1000: why = f"MT5 has only {len(times)} bars of history"
            if why: self.once(("signal", s.key, bar), f"{s.name}: {word} signal, not traded: {why}."); continue
            if self.mem.d["decided"].get(s.key) == bar: continue                # settled before a restart
            if any(w["s"] is s and w["bar"] == bar for w in self.waiting): continue
            self.waiting.append(dict(s=s, side=side, ref=ref, bar=bar, first=first, seen=self.clock.monotonic(), again=0.0, pause=2, stood=None, why="it was seen too late"))
        if not found: self.say(f"{g.symbol} {hhmm(bar)}: {CHART[g.chart]} bar checked, no signal.")
        return None

    # ---- entries
    def enter(self, w):
        """The EA's checks, then the order. True when the signal is settled (traded or dropped), False when it should be tried again."""
        s = w["s"]; word = "BUY" if w["side"] > 0 else "SELL"; tick = self.m.symbol_info_tick(s.symbol); now = self.clock.monotonic()
        def drop(why): self.mem.d["decided"][s.key] = w["bar"]; self.mem.save(); self.say(f"{s.name}: {word} signal, not traded: {why}."); return True
        if w.get("sent"):                                                       # an order went out and the program was interrupted before it saw the answer: never a second one
            self.say(f"{s.name}: {word} order sent, but something went wrong before I saw the answer. If the trade is there, I look after it."); return True
        if now - w["seen"] > LATE or tick is not None and tick.time - w["first"] > LATE: return drop(w["why"])        # by the prices, and by the clock too: in a closed market the prices stand still
        if tick is None: w["why"] = NO_ANSWER; return False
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
        spread, most = round((tick.ask - tick.bid) / i.point) * i.point, s.x["MaxSpread_Points"] * 0.01
        if spread > most + 1e-9: return drop(f"the spread is {spread:.2f}, more than {most:.2f}")
        if self.mem.d["braked"] or os.path.exists(self.brake_file): return drop(f"the loss limit was reached, see the file {os.path.basename(self.brake_file)}")
        if self.blocked and self.mode != "watch": w["why"] = self.blocked; return False
        if i.trade_mode not in ((4, 1) if w["side"] > 0 else (4, 2)): return drop(f"the broker does not allow a {word} in {s.symbol} now")
        return self.order(w, s, i, word, drop)

    def order(self, w, s, i, word, drop):
        tries = 0
        while True:
            tick = self.m.symbol_info_tick(s.symbol); tries += 1
            if tick is None or tick.bid <= 0 or tick.ask <= 0: w["why"] = "MT5 shows no price"; return False
            plan = make_plan(w["side"], w["ref"], tick.bid, tick.ask, s.x, i.trade_tick_size or i.point, i.digits, max(i.trade_stops_level, i.trade_freeze_level) * i.point)
            if isinstance(plan, str): return drop(plan)
            entry, stop, target = plan; kind = BUY if w["side"] > 0 else SELL; size = self.size(kind, s.symbol, i, entry, stop)
            if size is None or isinstance(size, str) and size.startswith(CANNOT): w["why"] = size or NO_ANSWER; return False          # one failed question: again until LATE
            if isinstance(size, str): return drop(size)
            lots, money, equity, currency = size
            self.mem.d["decided"][s.key] = w["bar"]; self.mem.d["sent"][s.key] = dict(bar=w["bar"], stop=stop); self.mem.save()          # before the order: a restart never sends it twice
            text = f"{word} {lots:g} lots {s.symbol} at {entry:.{i.digits}f}, stop {stop:.{i.digits}f}. Risk {money:.2f} {currency} ({100 * money / equity:.2f}%)"
            if self.mode == "watch": self.say(f"{s.name}: WOULD {text}."); return True
            w["sent"] = True
            code, answer = self.send(dict(action=1, symbol=s.symbol, volume=lots, type=kind, price=float(entry), sl=float(stop), tp=float(target), deviation=self.slip(s, i),
                                          magic=s.magic, comment=f"Loma PY {s.name}", type_time=0, type_filling=self.filling(i)))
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
            if code not in AGAIN or tries >= 10: return drop(answer)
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
            if check > 0 and not 0.7 < loss / check < 1.4: return f"MT5 gives two different values for one lot ({loss:.2f} and {check:.2f} {a.currency}). Show this line to Claude"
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
        if lots < i.volume_min - 1e-9: return "there is not enough free money (margin)"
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
        """At every new bar: once the program has lost stop_after_loss_percent from its best point, it opens no new trades until the user deletes the file LOSS_LIMIT_REACHED.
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


BRAKE = "LOSS_LIMIT_REACHED_{}.txt"                                              # one for every account, with the same letters as in the name of its notes
SMALL = "the account is too small"
NO_ANSWER, CANNOT = "MT5 did not answer", "MT5 cannot say"
FAILED = object()                                                                # the answer of guarded() when an error came in between
EVER = 946684800                                                                 # the year 2000: older than every account


# ------------------------------------------------------------------------------------------------ check and results
def check(bot):
    """Looks at everything and says in plain words what is right and what is not. Returns the number of problems."""
    m, say, bad, small = bot.m, bot.say, [], []
    def line(what, text, problem=False): say(f"{'PROBLEM' if problem else 'ok':8}{what:14}{text}"); bad.extend([what] if problem else [])
    say("CHECK. Nothing is traded here.")
    bot.link(); t, a = bot.status(); line("MT5", f"open and connected to {a.company}")
    line("Account", ("demo account" if a.trade_mode == DEMO else "REAL CENT ACCOUNT, the one in settings.txt") + f", {a.equity:,.2f} {a.currency}, hedging")
    try:
        with open(os.path.join(bot.folder, "test.tmp"), "w") as f: f.write("test")
        os.remove(os.path.join(bot.folder, "test.tmp"))
    except OSError: line("Folder", "I cannot write into my own folder. Is the disk full? If not, unpack the zip into a normal folder, for example your Documents", True)
    if not t.trade_allowed: line("Algo Trading", "is off. It also lets every EA on your open charts trade: first remove those that must not. Then press the button \"Algo Trading\" at the top of MT5, it must be green", True)
    elif t.tradeapi_disabled: line("Algo Trading", "is on, but MT5 blocks Python: Tools > Options > Expert Advisors, take away the tick at \"Disable algorithmic trading via external Python API\"", True)
    elif not a.trade_allowed or not a.trade_expert: line("Algo Trading", "this login may not trade automatically (investor password, or the broker does not allow it)", True)
    else: line("Algo Trading", "is on, also for every EA on your open charts")
    if os.path.exists(bot.brake_file): line("Loss limit", f"was reached: no new trades are opened. To let it trade again, delete the file {os.path.basename(bot.brake_file)}", True)
    for kind, word in (("XAU", "Gold"), ("BTC", "Bitcoin")):
        mine = [s for s in bot.on if s.kind == kind]
        if not mine: continue
        name = mine[0].symbol; most = mine[0].x["MaxSpread_Points"] * 0.01
        for _ in range(10):                                                     # a market that was just added has no price for a moment
            i = m.symbol_info(name); tick = m.symbol_info_tick(name)
            if tick is not None and tick.bid > 0: break
            bot.clock.sleep(1)
        if i is None or tick is None or tick.bid <= 0: line(word, f"{name}: MT5 shows no price", True); continue
        line(word, f"{name} at {tick.bid:.2f}, spread {tick.ask - tick.bid:.2f} (trades only up to {most:.2f}); 1 lot = {i.trade_contract_size:g}, smallest {i.volume_min:g}")
        if tick.ask - tick.bid > most + 1e-9: say(f"{'NOTE':22}the spread is over the limit now. While it is, {word} is not traded.")
        ahead = tick.time - bot.clock.time()
        if abs(ahead % 3600 - 1800) > 1500 and 0 <= round(ahead / 3600) <= 12 and round(ahead / 3600) not in (2, 3): say(f"{'NOTE':22}MT5's clock is {round(ahead / 3600):+d} hours from UTC. The strategies were tested with +2 (winter) and +3 (summer).")
        for chart in sorted({s.chart for s in mine} | {s.higher for s in mine if s.higher}):
            need = BARS + 60 if chart in (M30, H1) else 3 * max(s.x["HTF_EMA_Period"] for s in mine if s.higher == chart); r = None
            for _ in range(15):                                                 # the first time, MT5 has to fetch old bars from the broker
                r = m.copy_rates_from_pos(name, chart, 0, need + 1)
                if r is not None and len(r) > need: break
                bot.clock.sleep(2)
            have = 0 if r is None else len(r) - 1
            if have < need:
                few = [s.name for s in mine if s.higher == chart and have < 3 * s.x["HTF_EMA_Period"]]
                if have < (1000 if chart in (M30, H1) else 2) or len(few) == len(mine): line(word, f"only {have} {CHART[chart]} bars of history, {need} are needed. Open a {CHART[chart]} chart of {name}, hold the Home key for a while, then check again", True)
                else: say(f"{'NOTE':22}only {have} {CHART[chart]} bars of history of {name}: " + (f"too few for {', '.join(few)}, the others trade" if few else f"enough to trade, {need} would be better") + f". For more, open its {CHART[chart]} chart and hold the Home key for a while.")
        if kind == "BTC":
            r = m.copy_rates_from_pos(name, H1, 0, 400); weekend = r is not None and any(time.gmtime(int(q)).tm_wday >= 5 for q in r["time"])
            if weekend: line(word, "your broker shows prices on weekends")
            else: say(f"{'NOTE':22}your broker shows NO prices on weekends. Without them Bitcoin 1 to 5 together lost money in the test of 2026. To leave them out, write no at bitcoin_1 to bitcoin_5 in settings.txt.")
    say(""); say(f"{'Strategy':16}{'':6}{'usual trade':24}{'risk':>22}")
    for s in bot.all:
        if not bot.set[s.key]: say(f"{s.name:16}{'off':6}"); continue
        i, tick = m.symbol_info(s.symbol), m.symbol_info_tick(s.symbol)
        if i is None or tick is None or tick.bid <= 0: continue
        stop = on_grid(tick.ask * (1 - s.usual_stop / 100), i.trade_tick_size or i.point, i.digits); size = bot.size(BUY, s.symbol, i, tick.ask, stop) or NO_ANSWER
        if isinstance(size, str): say(f"{s.name:16}{'on':6}NOT POSSIBLE: {size}"); (small if size.startswith(SMALL) else bad).append(s.name); continue
        say(f"{s.name:16}{'on':6}{size[0]:g} lots, stop {tick.ask - stop:.2f} away".ljust(46) + f"{size[1]:>14.2f} {size[3]} ({100 * size[1] / size[2]:.2f}%)")
        if t.trade_allowed and s.key in ("bitcoin_1", "gold_1"):
            r = m.order_check(dict(action=1, symbol=s.symbol, volume=size[0], type=BUY, price=float(tick.ask), sl=float(stop), tp=float(on_grid(tick.ask * 1.2, i.trade_tick_size or i.point, i.digits)), deviation=bot.slip(s, i),
                                   magic=s.magic, comment="Loma PY check", type_time=0, type_filling=bot.filling(i)))
            if r is None or r.retcode != 0: say(f"{'NOTE':22}MT5 would not take this order now: {m.last_error()[1] if r is None else WHY.get(r.retcode, r.comment)}")
    theirs = {s.x["MagicNumber"]: s.name for s in bot.all}; both = sorted({theirs[p.magic] for p in bot.ask("positions_get") or () if p.magic in theirs})
    if both: say(f"NOTE: the EA has open trades of {', '.join(both)} on this account. Do not run the EA and this program with the same strategy: every trade would be made twice.")
    if not bot.on: say(""); say("Every strategy is on \"no\": 4_TRADE opens nothing and only looks after trades that are still open.")
    if small and len(small) == len(bot.on): bad.append("the account is too small for every strategy")
    elif small: say(""); say(f"The account is too small for {', '.join(small)}: their trades are left out, the others are made. Do not raise risk_percent because of this: it makes the trades of all strategies bigger.")
    say(""); say("READY. Nothing was traded." if not bad else f"NOT READY: {', '.join(dict.fromkeys(bad))}. Nothing was traded.")
    return len(bad)


def results(bot):
    """What every strategy has made on this account so far."""
    bot.link(); deals, whole = (), False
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
    cur = bot.currency(); print(f"\n{'Strategy':16}{'closed':>8}{'won':>6}{'result ' + cur:>18}{'still open':>12}"); total = 0.0; count = 0
    for s in bot.all:
        mine = [q for q in trades.values() if q["s"] is s]; over = [q["net"] for q in mine if q["sold"] >= q["bought"] - 1e-9]; total += sum(over); count += len(over)
        if mine or bot.set[s.key]: print(f"{s.name:16}{len(over):>8}{sum(v > 0 for v in over):>6}{sum(over):>18,.2f}{len(mine) - len(over):>12}")
    print(f"{'All':16}{count:>8}{'':6}{total:>18,.2f}\n")
    if not whole: print("NOTE: MT5 does not show the whole history of this account, so trades may be missing here. Try again in a minute.\n")
    return 0


def main(argv, mt5=None):
    mode = argv[1].lower() if len(argv) > 1 else "check"
    if mode not in ("check", "watch", "trade", "results"): print(__doc__); return 2
    prepare_window(); say = Diary(HERE); bot = None
    try:
        settings = read_settings(os.path.join(HERE, "settings.txt"))
        if mt5 is None:
            try: import MetaTrader5 as mt5
            except ImportError as e: raise Stop(f"The MetaTrader5 package for Python does not load ({e}). Start 1_INSTALL.bat first. It works on Windows only. If the text in brackets speaks of an Application Control policy, Windows 11 blocks the file (Smart App Control).")
        bot = Bot(mt5, settings, mode, say)
        if mode == "check": return 1 if check(bot) else 0
        if mode == "results": return results(bot)
        bot.run()
    except KeyboardInterrupt: say("Stopped by you. Open trades keep their stop at the broker, but the stop no longer follows the price."); return 0
    except (Stop, NotReady) as e: say(f"STOP: {e}"); return 1
    finally:
        if bot: bot.unlink()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
