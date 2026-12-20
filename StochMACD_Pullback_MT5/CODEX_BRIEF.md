# Task for Codex: compile, test and finish an MT5 expert advisor (XAUUSD M1 pullback)

You are given a complete MQL5 expert advisor source below (version 0.11). It was written without
access to MetaEditor, so it has never been compiled. It has been reviewed line by line for compile
errors (none found), for trade-request errors and against these rules; version 0.11 already
contains the order-handling fixes from that review (spread limit in price units, checked closes
and orders, stop validation against the stop level, retry when data is not ready, no mid-bar entry
on attach). Keep those. Do the following, in order:

1. Save the source as `StochMACD_Pullback.mq5` under `MQL5/Experts/` and compile it with
   MetaEditor (`metaeditor64.exe /compile:"<path>\StochMACD_Pullback.mq5" /log`). Fix any
   compile errors or warnings with the smallest change that keeps the logic below intact.
   Report every line you changed and why.
2. Run it in the MT5 Strategy Tester: symbol XAUUSD, period M1, modelling "Every tick based
   on real ticks", at least 3 months of history, default inputs. Confirm orders are placed,
   that entries happen only on the first tick of a new M1 bar (a later tick of that bar only when
   the Journal shows the data was not ready), and that no runtime errors
   appear in the Journal (invalid stops, invalid volume, filling mode).
3. Do NOT change the entry rules. Stops and exits are deliberate placeholders.
4. Deliver: the compiled-clean `.mq5`, the compile log, the tester report summary (number of
   entries, i.e. signal groups, entries per day, number of trades, win rate with the placeholder
   exit), any Journal lines the EA printed ("signal skipped", "order failed", "close failed",
   "data not ready"),
   and three screenshots of entries from Visual mode.

## The strategy (what the code must keep doing)

Setup from a trader's MT5 gold M1 chart: MACD(12,26,1) histogram with Stochastic(7,1,7)
drawn over it (80 / 20 zones), a 20-period SMA on price (Bollinger 20/2 middle line),
RSI(12). All conditions evaluated on the last closed bar (shift 1); orders go out on the
first tick of the next bar (on a later tick of that bar only if the indicator data was not ready
yet). Right after the EA is attached or the terminal restarts, it waits for the next bar open.

SHORT entry, all six required:
1. Trend down: SMA(20) now < SMA(20) ten bars earlier (`InpSlopeBars`).
2. Pullback: within the last 5 bars (`InpPullbackBars`) a bar's high >= SMA(20)
   (or >= upper Bollinger band when `InpNeedBandTouch` is true).
3. Stochastic(7,1,7) main line was >= 80 on the previous bar and is < 80 on this bar.
4. MACD main line (signal period 1, so the histogram equals the MACD line) is lower than on
   the previous bar. `InpMacdZeroSide` additionally requires it < 0.
5. RSI(12) lower than on the previous bar (`InpUseRsi`); `InpRsiShortMin` adds a level, 0 = off.
6. No trend change: highest high of the last 5 bars < highest high of the 55 bars before them
   (`InpStructureBars` = 60). I.e. the pullback made a lower high.

LONG entry: exact mirror (SMA rising, low <= SMA or lower band, Stoch was <= 20 and is > 20,
MACD rising, RSI rising, pullback made a higher low).

Placeholders (keep as inputs): `InpOrders` (2) market orders of `InpLots` (0.1) per signal;
stop = beyond the pullback extreme + `InpStopBuffer` (0.50) by default, or fixed, or none;
close all when the Stochastic reaches the opposite zone (`InpExitOnStoch`) or on an opposite
signal (`InpExitOnOpposite`). One position group at a time. Spread limit `InpMaxSpread` in price
units (0 = off, the default; e.g. 0.50 = 50 cents on gold whatever the symbol's digits).

Verified elsewhere: a Python replica of these exact entry conditions on Dukascopy 1-minute
XAUUSD, Jan 2017 to Jun 2018, gives about 4.5 signals per day, half short half long, and a
72-74% win rate with the placeholder exit, spread included. Use that as a sanity check for
the tester: if the EA fires an order of magnitude more or fewer signals per day, something
in the indicator wiring is wrong (buffer index, shift, or the Stochastic parameter order).
Compare like with like: the Python figure counts every signal bar, while the EA enters only when
flat, so expect somewhat fewer EA entries than 4.5 per day; and the tester's trade count is about
`InpOrders` (2) times the number of entries on a hedging account, and about equal to it on a
netting account (the orders merge into one position). Run this check with `InpMaxSpread` = 0 (the Python
count has no spread filter). Zero trades with signals in the data usually means a spread limit or
a stop-level skip: the EA prints the reason in the Journal.

MT5 indicator wiring that must stay as is:
- `iBands(..., 20, 0, 2.0, PRICE_CLOSE)`: buffer 1 = upper, 2 = lower.
- `iStochastic(..., 7, 1, 7, MODE_SMA, STO_LOWHIGH)`: %K 7, %D 1, slowing 7; buffer 0 = main.
- `iMACD(..., 12, 26, 1, PRICE_CLOSE)`: buffer 0 = main.
- `iMA(..., 20, 0, MODE_SMA, PRICE_CLOSE)`, `iRSI(..., 12, PRICE_CLOSE)`.
- All arrays are set as series; index 0 = shift 1 (the last closed bar), index 1 = shift 2.

## Source: StochMACD_Pullback.mq5

```mql5
//+------------------------------------------------------------------+
//|                                        StochMACD_Pullback.mq5    |
//|  Gold M1 pullback entry read from the chart screenshots:         |
//|    price pulls back to the 20 MA / Bollinger band inside a trend,|
//|    Stochastic(7,1,7) turns back out of the 80 / 20 zone,         |
//|    MACD(12,26,1) rolls over, RSI(12) confirms.                   |
//|  Version 0.1: ENTRY ONLY. Stops and exits are simple placeholders|
//|  (inputs) to be refined once the entry is agreed.                |
//|  0.11: order handling only (entry rules unchanged): spread limit |
//|  in price units, checked closes and orders, stop validation,     |
//|  data-not-ready retry, no mid-bar entry on attach.               |
//+------------------------------------------------------------------+
#property version   "0.11"
#property description "Stoch(7,1,7) + MACD(12,26,1) pullback entry on the 20 MA. Entry-only build."

#include <Trade/Trade.mqh>

enum ENUM_STOP_MODE
  {
   STOP_NONE  = 0,   // No stop loss
   STOP_SWING = 1,   // Beyond the pullback swing + buffer
   STOP_FIXED = 2    // Fixed distance in price units
  };

//--- Indicators, as they appear on the chart
input group "Indicators (chart settings)"
input int              InpMaPeriod     = 20;          // MA period (purple line / Bollinger middle)
input ENUM_MA_METHOD   InpMaMethod     = MODE_SMA;    // MA method
input int              InpBbPeriod     = 20;          // Bollinger period
input double           InpBbDev        = 2.0;         // Bollinger deviation
input int              InpStochK       = 7;           // Stochastic %K
input int              InpStochD       = 1;           // Stochastic %D
input int              InpStochSlow    = 7;           // Stochastic slowing
input ENUM_MA_METHOD   InpStochMethod  = MODE_SMA;    // Stochastic method
input ENUM_STO_PRICE   InpStochPrice   = STO_LOWHIGH; // Stochastic price field
input int              InpMacdFast     = 12;          // MACD fast EMA
input int              InpMacdSlow     = 26;          // MACD slow EMA
input int              InpMacdSignal   = 1;           // MACD signal
input int              InpRsiPeriod    = 12;          // RSI period

//--- Entry
input group "Entry"
input bool             InpTradeShorts  = true;        // Take shorts
input bool             InpTradeLongs   = true;        // Take longs (mirror)
input double           InpOverbought   = 80.0;        // Stochastic overbought (SOBRE COMPRA)
input double           InpOversold     = 20.0;        // Stochastic oversold (SOBRE VENTA)
input int              InpPullbackBars = 5;           // Bars in which price must have touched the MA / band
input bool             InpNeedBandTouch= false;       // Require Bollinger band touch (else the MA is enough)
input int              InpSlopeBars    = 10;          // MA slope lookback (trend direction)
input bool             InpUseStructure = true;        // Skip when the pullback breaks the prior swing (trend change)
input int              InpStructureBars= 60;          // Lookback for the prior swing high / low
input bool             InpMacdZeroSide = false;       // Require MACD already past zero at entry
input bool             InpUseRsi       = true;        // Require RSI confirmation
input double           InpRsiShortMin  = 0.0;         // Short: RSI falling, and at least this level (0 = no level)
input double           InpRsiLongMax   = 100.0;       // Long: RSI rising, and at most this level (100 = no level)

//--- Orders (placeholders until the exit rules are defined)
input group "Orders (placeholders)"
input int              InpOrders       = 2;           // Orders per signal (stacked)
input double           InpLots         = 0.1;         // Lot size per order
input ENUM_STOP_MODE   InpStopMode     = STOP_SWING;  // Stop loss mode
input double           InpStopBuffer   = 0.50;        // Swing stop buffer (price units)
input double           InpStopFixed    = 5.0;         // Fixed stop distance (price units)
input bool             InpExitOnStoch  = true;        // Close when Stochastic reaches the opposite zone
input bool             InpExitOnOpposite= true;       // Close on an opposite entry signal
input double           InpMaxSpread    = 0.0;         // Max spread in price units, e.g. 0.50 (0 = ignore)
input ulong            InpMagic        = 71717;       // Magic number
input string           InpComment      = "StochMACD";  // Order comment

//--- Handles and state
int      hMA = INVALID_HANDLE, hBB = INVALID_HANDLE, hSto = INVALID_HANDLE, hMacd = INVALID_HANDLE, hRsi = INVALID_HANDLE;
CTrade   trade;
datetime lastBar = 0;
int      need = 0;   // bars to copy
bool     closePending = false;   // a close failed: retry it on every new bar until flat
datetime loadWarned = 0;        // bar for which "data not ready" was already printed

//--- Buffers (index 0 = shift 1, the last closed bar)
double ma[], bbUp[], bbLo[], sto[], macd[], rsi[], hi[], lo[], cl[];

//+------------------------------------------------------------------+
int OnInit()
  {
   hMA   = iMA(_Symbol, _Period, InpMaPeriod, 0, InpMaMethod, PRICE_CLOSE);
   hBB   = iBands(_Symbol, _Period, InpBbPeriod, 0, InpBbDev, PRICE_CLOSE);
   hSto  = iStochastic(_Symbol, _Period, InpStochK, InpStochD, InpStochSlow, InpStochMethod, InpStochPrice);
   hMacd = iMACD(_Symbol, _Period, InpMacdFast, InpMacdSlow, InpMacdSignal, PRICE_CLOSE);
   hRsi  = iRSI(_Symbol, _Period, InpRsiPeriod, PRICE_CLOSE);
   if(hMA == INVALID_HANDLE || hBB == INVALID_HANDLE || hSto == INVALID_HANDLE || hMacd == INVALID_HANDLE || hRsi == INVALID_HANDLE)
     {
      Print("Indicator handle failed: ", GetLastError());
      return INIT_FAILED;
     }
   need = (int)MathMax(InpStructureBars, MathMax(InpPullbackBars, InpSlopeBars)) + 3;
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(20);
   if(!trade.SetTypeFillingBySymbol(_Symbol))      // neither FOK nor IOC allowed: Return is the remaining policy
      trade.SetTypeFilling(ORDER_FILLING_RETURN);
   lastBar = 0;                                    // armed on the first tick, so the first evaluation is at the next bar open
   ArraySetAsSeries(ma, true);   ArraySetAsSeries(bbUp, true); ArraySetAsSeries(bbLo, true);
   ArraySetAsSeries(sto, true);  ArraySetAsSeries(macd, true); ArraySetAsSeries(rsi, true);
   ArraySetAsSeries(hi, true);   ArraySetAsSeries(lo, true);   ArraySetAsSeries(cl, true);
   return INIT_SUCCEEDED;
  }

//+------------------------------------------------------------------+
void OnDeinit(const int reason)
  {
   if(hMA   != INVALID_HANDLE) IndicatorRelease(hMA);
   if(hBB   != INVALID_HANDLE) IndicatorRelease(hBB);
   if(hSto  != INVALID_HANDLE) IndicatorRelease(hSto);
   if(hMacd != INVALID_HANDLE) IndicatorRelease(hMacd);
   if(hRsi  != INVALID_HANDLE) IndicatorRelease(hRsi);
  }

//+------------------------------------------------------------------+
//| Copy everything from shift 1 (last closed bar) backwards          |
//+------------------------------------------------------------------+
bool LoadData()
  {
   if(CopyBuffer(hMA,   0, 1, need, ma)   < need) return false;
   if(CopyBuffer(hBB,   1, 1, need, bbUp) < need) return false;   // 1 = upper band
   if(CopyBuffer(hBB,   2, 1, need, bbLo) < need) return false;   // 2 = lower band
   if(CopyBuffer(hSto,  0, 1, need, sto)  < need) return false;   // MAIN line
   if(CopyBuffer(hMacd, 0, 1, need, macd) < need) return false;   // MAIN line (signal 1 = same)
   if(CopyBuffer(hRsi,  0, 1, need, rsi)  < need) return false;
   if(CopyHigh(_Symbol, _Period, 1, need, hi)  < need) return false;
   if(CopyLow(_Symbol, _Period, 1, need, lo)   < need) return false;
   if(CopyClose(_Symbol, _Period, 1, need, cl) < need) return false;
   return true;
  }

//+------------------------------------------------------------------+
//| Highest high / lowest low over buffer indexes [from, to]          |
//+------------------------------------------------------------------+
double HighestHigh(int from, int to) { double v = -DBL_MAX; for(int i = from; i <= to; i++) v = MathMax(v, hi[i]); return v; }
double LowestLow(int from, int to)   { double v =  DBL_MAX; for(int i = from; i <= to; i++) v = MathMin(v, lo[i]); return v; }

//+------------------------------------------------------------------+
//| SHORT entry on the last closed bar                                |
//+------------------------------------------------------------------+
bool ShortSignal()
  {
   // 1. Downtrend: the MA is falling
   if(!(ma[0] < ma[InpSlopeBars])) return false;
   // 2. Pullback: within the last N bars price reached the MA (or the upper band)
   bool touched = false;
   for(int i = 0; i < InpPullbackBars && !touched; i++)
      touched = InpNeedBandTouch ? (hi[i] >= bbUp[i]) : (hi[i] >= ma[i]);
   if(!touched) return false;
   // 3. Stochastic came back down out of the overbought zone on this bar
   if(!(sto[1] >= InpOverbought && sto[0] < InpOverbought)) return false;
   // 4. MACD rolled over
   if(!(macd[0] < macd[1])) return false;
   if(InpMacdZeroSide && !(macd[0] < 0)) return false;
   // 5. RSI elevated and falling
   if(InpUseRsi && !(rsi[0] >= InpRsiShortMin && rsi[0] < rsi[1])) return false;
   // 6. Structure: the pullback made a lower high (no trend change)
   if(InpUseStructure)
     {
      double pullHigh  = HighestHigh(0, InpPullbackBars - 1);
      double priorHigh = HighestHigh(InpPullbackBars, InpStructureBars - 1);
      if(!(pullHigh < priorHigh)) return false;
     }
   return true;
  }

//+------------------------------------------------------------------+
//| LONG entry: the mirror image                                      |
//+------------------------------------------------------------------+
bool LongSignal()
  {
   if(!(ma[0] > ma[InpSlopeBars])) return false;
   bool touched = false;
   for(int i = 0; i < InpPullbackBars && !touched; i++)
      touched = InpNeedBandTouch ? (lo[i] <= bbLo[i]) : (lo[i] <= ma[i]);
   if(!touched) return false;
   if(!(sto[1] <= InpOversold && sto[0] > InpOversold)) return false;
   if(!(macd[0] > macd[1])) return false;
   if(InpMacdZeroSide && !(macd[0] > 0)) return false;
   if(InpUseRsi && !(rsi[0] <= InpRsiLongMax && rsi[0] > rsi[1])) return false;
   if(InpUseStructure)
     {
      double pullLow  = LowestLow(0, InpPullbackBars - 1);
      double priorLow = LowestLow(InpPullbackBars, InpStructureBars - 1);
      if(!(pullLow > priorLow)) return false;
     }
   return true;
  }

//+------------------------------------------------------------------+
//| Positions of this EA on this symbol: +n longs, -n shorts          |
//+------------------------------------------------------------------+
int NetPositions()
  {
   int n = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      if(PositionGetInteger(POSITION_MAGIC) != (long)InpMagic) continue;
      n += (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
     }
   return n;
  }

//--- Close every position of this EA on this symbol. Returns true only if every close was done.
bool CloseAll()
  {
   bool ok = true;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      if(PositionGetInteger(POSITION_MAGIC) != (long)InpMagic) continue;
      if(!trade.PositionClose(ticket) || trade.ResultRetcode() != TRADE_RETCODE_DONE)
        {
         ok = false;
         PrintFormat("Close of position %I64u failed: %u %s", ticket, trade.ResultRetcode(), trade.ResultRetcodeDescription());
        }
     }
   closePending = !ok;
   return ok;
  }

//--- Stop price for a new order: 0 = no stop, -1 = the stop would be rejected, so skip the trade.
double StopFor(bool isShort, double price)
  {
   if(InpStopMode == STOP_NONE) return 0.0;
   double sl;
   if(InpStopMode == STOP_FIXED)
      sl = isShort ? price + InpStopFixed : price - InpStopFixed;
   else
      sl = isShort ? HighestHigh(0, InpPullbackBars - 1) + InpStopBuffer
                   : LowestLow(0, InpPullbackBars - 1)   - InpStopBuffer;
   sl = NormalizeDouble(sl, _Digits);
   // The stop must be beyond the closing price by more than the broker's stop level
   // (a short closes at the ask, a long at the bid).
   double gap = (double)(SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) + 1) * _Point;
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(isShort ? (sl < ask + gap) : (sl > bid - gap))
     {
      PrintFormat("%s signal skipped: stop %s is too close to the price (bid %s, ask %s, stop level %I64d points)",
                  isShort ? "Short" : "Long", DoubleToString(sl, _Digits), DoubleToString(bid, _Digits), DoubleToString(ask, _Digits),
                  SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL));
      return -1.0;
     }
   return sl;
  }

//--- Spread limit in price units, so it means the same on 2- and 3-digit gold symbols.
bool SpreadOk()
  {
   if(InpMaxSpread <= 0) return true;
   double spread = SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(spread <= InpMaxSpread + _Point * 0.5) return true;
   PrintFormat("Signal skipped: spread %s is above the limit %s", DoubleToString(spread, _Digits), DoubleToString(InpMaxSpread, _Digits));
   return false;
  }

//--- Send one market order and report a failure in the Journal.
void Send(bool isShort, double sl)
  {
   bool sent = isShort ? trade.Sell(InpLots, _Symbol, 0.0, sl, 0.0, InpComment)
                       : trade.Buy(InpLots, _Symbol, 0.0, sl, 0.0, InpComment);
   uint rc = trade.ResultRetcode();
   if(sent && rc == TRADE_RETCODE_DONE_PARTIAL)
      PrintFormat("%s order only partly filled: %u %s", isShort ? "Sell" : "Buy", rc, trade.ResultRetcodeDescription());
   else if(!sent || (rc != TRADE_RETCODE_DONE && rc != TRADE_RETCODE_PLACED))
      PrintFormat("%s order failed: %u %s", isShort ? "Sell" : "Buy", rc, trade.ResultRetcodeDescription());
  }

//+------------------------------------------------------------------+
void OnTick()
  {
   datetime t0 = iTime(_Symbol, _Period, 0);
   if(t0 == 0 || t0 == lastBar) return;   // act once per bar, on the first tick of the new bar
   if(lastBar == 0) { lastBar = t0; return; }   // first tick after attach or restart: wait for the next bar open
   if(!LoadData())                        // data not ready yet: try again on the next tick of this bar
     {
      if(loadWarned != t0) { Print("Indicator or price data not ready yet; retrying on the next tick of this bar"); loadWarned = t0; }
      return;
     }
   lastBar = t0;

   //--- A close that failed earlier is retried on every new bar; no new entries until flat
   if(closePending && !CloseAll()) return;

   int net = NetPositions();
   bool shortSig = InpTradeShorts && ShortSignal();
   bool longSig  = InpTradeLongs  && LongSignal();

   //--- Exits (placeholders)
   if(net < 0)
     {
      bool stochExit = InpExitOnStoch && (sto[1] > InpOversold && sto[0] <= InpOversold);
      if(stochExit || (InpExitOnOpposite && longSig)) { if(!CloseAll()) return; net = 0; }
     }
   else if(net > 0)
     {
      bool stochExit = InpExitOnStoch && (sto[1] < InpOverbought && sto[0] >= InpOverbought);
      if(stochExit || (InpExitOnOpposite && shortSig)) { if(!CloseAll()) return; net = 0; }
     }

   //--- Entries: only when flat
   if(net != 0 || shortSig == longSig || !SpreadOk()) return;   // flat, exactly one signal, spread acceptable
   if(shortSig && !longSig)
     {
      double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
      double sl  = StopFor(true, bid);
      if(sl < 0) return;
      for(int k = 0; k < InpOrders; k++)
         Send(true, sl);
     }
   else if(longSig && !shortSig)
     {
      double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      double sl  = StopFor(false, ask);
      if(sl < 0) return;
      for(int k = 0; k < InpOrders; k++)
         Send(false, sl);
     }
  }
//+------------------------------------------------------------------+
```
