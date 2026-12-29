//+------------------------------------------------------------------+
//|  XPW_SM91_Strategy.mq5                                         |
//|  MT5 port of "XPW Shape Map v0.9.1 STRATEGY" (Pine v6)        |
//|                                                                  |
//|  The four entry signals of the Pine strategy are selectable in  |
//|  InpSigMode:                                                   |
//|     0 = BOT/TOP square   1 = Turn (up/down)                    |
//|     2 = BOT/TOP tick     3 = CONT (up/down)                    |
//|                                                                  |
//|  Everything else mirrors the Pine script:                       |
//|   - RSI(close, rsiLen) with Wilder's RMA, Fast = SMA(r, 2),     |
//|     Slow = SMA(r, 7), ATR = RMA(TR, len), predicted cross price |
//|   - BOT/TOP wedges, Turn arming, wick Ticks, CONT state machines |
//|   - Predict stop orders + catch-up cross entries                 |
//|   - SL / TP / trailing stop (Points or ATR), fail exit, time stop|
//|   - Risk % or fixed sizing, max quantity, margin cap             |
//|   - Loss reversal (incl. tiny profit)                            |
//|   - Opposite signal handling: Reverse / Close only / Ignore      |
//|                                                                  |
//|  EXECUTION MODEL (same as TradingView's historical broker       |
//|  emulator, "4 ticks per bar"):                                  |
//|   - Signals are evaluated once per closed bar.                   |
//|   - Each bar is walked along open -> nearer extreme -> farther    |
//|     extreme -> close; pending stop orders, SL, TP and trailing   |
//|     stops are checked on that path.                              |
//|   - market / stop-order fills at the signal bar close follow     |
//|     process_orders_on_close semantics.                            |
//|  The virtual position is mirrored to real MT5 orders at each     |
//|  bar close (InpMirrorToMT5) so the EA can trade live and the     |
//|  tester shows the mirrored account.                              |
//+------------------------------------------------------------------+
#property copyright "XPW Shape Map v0.9.1 Strategy - MT5 EA"
#property version   "1.10"
#property description "XPW Shape Map v0.9.1 Strategy (BOT/TOP square, Turn, BOT/TOP tick, CONT) - TradingView bar model"

#include <Trade/Trade.mqh>

//====================================================================
// Enums
//====================================================================
enum ENUM_SIG_MODE
{
   SIG_SQUARE = 0,   // BOT/TOP square
   SIG_TURN   = 1,   // Turn up/down
   SIG_TICK   = 2,   // BOT/TOP tick
   SIG_CONT   = 3    // CONT up/down
};

enum ENUM_TRADE_DIR
{
   TD_BOTH  = 0,     // Both
   TD_LONG  = 1,     // Long only
   TD_SHORT = 2      // Short only
};

enum ENUM_TURN_ENTRY
{
   TE_PREDICT = 0,   // Predict (stop at cross price)
   TE_AT_CROSS = 1,  // At the cross
   TE_AFTER_HOLD = 2 // After hold (when mark confirms)
};

enum ENUM_OPP_MODE
{
   OM_REVERSE = 0,   // Reverse
   OM_CLOSE_ONLY = 1,// Close only
   OM_IGNORE = 2     // Ignore
};

enum ENUM_ARM_MODE
{
   AM_SQUARES = 0,   // Squares (BOT/TOP)
   AM_EVERY_CROSS = 1// Every cross
};

enum ENUM_CONT_ENTRY
{
   CE_CLOSE = 0,     // At signal close
   CE_STOP = 1       // Stop past signal candle
};

enum ENUM_EXIT_UNIT
{
   EU_POINTS = 0,    // Points
   EU_ATR = 1        // ATR
};

enum ENUM_QTY_MODE
{
   QM_FIXED = 0,     // Fixed
   QM_RISK = 1       // Risk %
};

enum ENUM_REV_WHAT
{
   RW_ANY = 0,       // Any losing exit
   RW_SL_TRAIL = 1   // Stop loss / trail only
};

enum ENUM_ACT_KIND
{
   ACT_MARKET = 0,
   ACT_STOP = 1,
   ACT_CANCEL = 2,
   ACT_CLOSE = 3
};

//====================================================================
// Inputs (names and defaults mirror the Pine inputs)
//====================================================================
input group "S1. Entry"
input ENUM_SIG_MODE    InpSigMode       = SIG_TURN;        // Entry signal (one only)
input ENUM_TRADE_DIR   InpTradeDir      = TD_BOTH;         // Trade direction
input bool              InpEnterTick    = true;            // Enter on tick (Pine live mode; history uses closed bars)
input ENUM_TURN_ENTRY  InpTurnEntry     = TE_PREDICT;      // Turn entry timing
input bool              InpFailExit     = false;           // Turn: exit if the cross fails to hold
input ENUM_OPP_MODE    InpOppMode       = OM_REVERSE;     // Opposite signal while in a trade

input group "S1b. Predict calibration"
input ENUM_ARM_MODE    InpArmMode       = AM_SQUARES;      // Predict arms on
input double            InpPredBuf       = 100;            // Predict buffer, pts (+ = past the cross, - = earlier)
input bool              InpCatchUp      = true;           // Catch missed crosses at candle close
input double            InpMaxChase      = 0;              // Catch-up: max chase from cross price, pts (0 = no limit)

input group "S1c. CONT entry"
input ENUM_CONT_ENTRY  InpContEntry     = CE_CLOSE;        // CONT entry timing
input double            InpContStopBuf   = 50;             // CONT stop buffer, pts past the candle
input int               InpContStopBars  = 3;              // CONT stop valid for N bars, then cancel

input group "S2. Exits"
input ENUM_EXIT_UNIT   InpExitUnit      = EU_POINTS;       // SL / TP / trail unit
input double            InpSlPts         = 7000;           // Stop loss, pts (Points mode)
input double            InpTpPts         = 50000;          // Take profit, pts (Points mode)
input int               InpExAtrLen      = 14;             // ATR length (ATR mode)
input double            InpSlAtrM        = 2.0;            // Stop loss, ATR mult (ATR mode)
input double            InpTpR           = 2.0;            // Take profit, R multiple of SL (ATR mode)
input bool              InpTrailOn       = true;           // Trailing stop
input double            InpTrActPts      = 1000;           // Trail activation, pts of profit (Points mode)
input double            InpTrDisPts      = 100;            // Trail distance, pts (Points mode)
input double            InpTrActAtr      = 4.0;            // Trail activation, ATR mult (ATR mode)
input double            InpTrDisAtr      = 0.2;            // Trail distance, ATR mult (ATR mode)
input int               InpTimeStop      = 0;              // Time stop, bars (0 = off)

input group "S3. Sizing"
input ENUM_QTY_MODE    InpQtyMode       = QM_RISK;        // Quantity
input double            InpQtyFixed      = 10;             // Fixed quantity (contracts = oz, 100 = 1 lot)
input double            InpRiskPct       = 1.0;            // Risk % of equity per trade (Risk mode)
input double            InpQtyMax        = 50;             // Max quantity
input double            InpQtyStep       = 0.001;          // Quantity step (rounds down)
input bool              InpMgnCap        = true;           // Cap quantity to available margin
input double            InpMgnPct        = 1.0;            // Margin % (match Properties -> Margin)

input group "S4. Loss reversal"
input bool              InpLossRevOn     = true;           // Open the opposite trade when a trade exits at a loss
input ENUM_REV_WHAT    InpLossRevWhat   = RW_ANY;         // Which exits count
input int               InpLossRevMax    = 1;              // Max reversals in a row (0 = unlimited)
input bool              InpLossRevTiny   = true;           // Also reverse on a tiny profit
input double            InpLossRevTinyPts = 1500;          // Max pts of tiny profit

input group "TDI"
input int               InpRsiLen       = 14;             // RSI length
input int               InpFastLen      = 2;              // Fast MA length
input int               InpSlowLen      = 7;              // Slow MA length
input bool              InpInvertFill   = true;           // Panel paints fast>slow as RED

input group "Areas"
input int               InpAreaLook     = 20;             // Area lookback
input double            InpLoFrac       = 0.20;           // LOW area: below this fraction
input double            InpHiFrac       = 0.67;           // HIGH area: above this fraction

input group "Label ALL opportunities"
input bool              InpAllOn        = true;           // Label ALL opportunities (ignore area + spacing)
input int               InpAllCtx       = 1;              // Context bars in ALL mode

input group "BOTTOM square (odd RED wedge, LOW area)"
input bool              InpBotOn        = true;           // Enable
input int               InpBotMinW      = 1;              // Min width
input int               InpBotMaxW      = 3;              // Max width
input int               InpBotCtxIn     = 2;              // Context bars
input bool              InpBotNeedLow   = true;           // Require LOW area
input int               InpBotSepIn     = 5;              // Min bars between squares

input group "TOP square (odd LIME wedge, HIGH area)"
input bool              InpTopOn        = true;           // Enable
input int               InpTopMinW      = 1;              // Min width
input int               InpTopMaxW      = 2;              // Max width
input int               InpTopCtxIn     = 3;              // Context bars
input bool              InpTopNeedHigh  = true;           // Require HIGH area
input int               InpTopSepIn     = 5;              // Min bars between squares

input group "Turn mark"
input bool              InpTurnOn       = true;           // Enable
input int               InpTurnMax      = 12;             // Max bars to wait after a square
input int               InpTurnHold     = 2;              // Bars the cross must hold

input group "Ticks"
input bool              InpTickOn       = true;           // Enable
input int               InpAtrLen       = 14;             // ATR length
input double            InpBotWickRange = 0.55;           // BOTTOM: min lower wick / range
input double            InpBotWickAtr   = 0.8;            // BOTTOM: min lower wick / ATR
input double            InpTopWickRange = 0.70;           // TOP: min upper wick / range
input double            InpTopWickAtr   = 1.20;           // TOP: min upper wick / ATR

input group "CONT (continuation, no cross)"
input bool              InpContOn       = true;           // Enable
input double            InpContBigAtr   = 1.0;            // Big candle: min body / ATR
input int               InpContLook     = 30;             // Max bars from big candle to CONT
input bool              InpContNeedRed  = true;           // Require the little RED area after the big candle
input int               InpContRedMax   = 12;             // Max bars of that little RED area
input double            InpContPinch    = 1.0;            // Pinch: max |fast-slow| where red flips to green (RSI pts)
input int               InpContAfter    = 6;              // Max bars after the flip for the green candle
input int               InpContSep      = 5;              // Min bars between CONT marks
input bool              InpContMirror   = true;           // Also detect the mirror (short) version: CONT down

input group "EA: execution"
input long              InpMagic         = 20261228;      // Magic number
input int               InpDeviationPts  = 20;           // Max slippage, points
input int               InpWarmupBars    = 0;            // Warm-up bars before the test start (0 = start fresh like TV)
input string            InpStartTime     = "";           // Ignore bars before this server time (YYYY.MM.DD HH:MM), empty = no limit
input bool              InpMirrorToMT5   = true;         // Mirror the simulated position to real MT5 orders
input bool              InpMirrorMarginCap = true;       // Cap mirrored lots to free margin
input bool              InpSafetyStop    = false;        // Also attach the virtual SL/TP to the mirrored position
input bool              InpAllowTrading  = true;         // Allow sending orders
input double            InpInitialCapital = 10000;       // Initial capital (sizing reference)
input double            InpCommissionPct = 0.01;         // Commission % per side (TV Properties: 0.01)
input bool              InpWriteLog      = true;         // Write trade/bar log to Common\Files
input bool              InpLogBars       = true;         // Write per-bar diagnostic log
input string            InpLogTag        = "";           // Optional suffix for the log file name
input bool              InpShowStatus    = true;         // Show status on chart

//====================================================================
// Structures
//====================================================================
struct SRma
{
   int    len;
   int    cnt;
   double sum;
   double val;
   bool   started;
};

struct SVPos
{
   int      side;          // 0 flat, +1 long, -1 short
   double   qty;           // contracts (abs)
   double   entry;
   datetime entryTime;
   int      entryBar;
   string   comment;
   double   entryComm;
   double   sl;
   double   tp;
   double   trailAct;
   double   trailOff;
   bool     useTrail;
   bool     trailActive;
   double   peak;
   double   trailStop;
};

struct SVPend
{
   bool     has;
   double   price;
   double   qty;
   double   reserved;
   string   comment;
};

struct SVClosed
{
   int      number;
   datetime entryTime;
   datetime exitTime;
   double   entryPrice;
   double   exitPrice;
   double   sizeContracts;   // signed
   double   gross;
   double   commission;
   double   net;
   string   entryComment;
   string   exitComment;
   int      entryBar;
   int      exitBar;
};

struct SAction
{
   ENUM_ACT_KIND kind;
   int            side;
   double         qty;
   double         reserved;
   double         price;
   string         comment;
};

//====================================================================
// Globals
//====================================================================
CTrade  trade;

// --- processed bar series ---
MqlRates g_rates[];
double   g_r[];
double   g_fast[];
double   g_slow[];
double   g_atr[];
double   g_exAtr[];
double   g_isRed[];
double   g_upR[];
double   g_dnR[];
double   g_chg[];
double   g_xPx[];
double   g_stopL[];
double   g_stopS[];
int      g_n = 0;

SRma g_rmaRsiUp, g_rmaRsiDn;
SRma g_rmaAtr, g_rmaExAtr;

// --- Pine persistent state ---
int  g_lastBotBar = -10000;
int  g_lastTopBar = -10000;
int  g_lastBotWedge = -10000;
int  g_lastTopWedge = -10000;
bool g_botArmed = false;
int  g_botArmBar = 0;
bool g_topArmed = false;
int  g_topArmBar = 0;
int  g_contSt[2];
int  g_contBigAt[2];
int  g_contFlipAt[2];
int  g_contOddCnt[2];
int  g_contLastSig[2];
int  g_contStopBar = -10000;
int  g_contStopDir = 0;
int  g_nSigL = 0;
int  g_nSigS = 0;

// --- virtual broker (TradingView 4-tick bar model) ---
SVPos    vPos;
SVPend   vPend[2];          // 0 = Long, 1 = Short
SVClosed vClosed[];
SVClosed vLastClosed;
int      vClosedCount = 0;
int      vLossRevSeen = 0;
int      vLossRevChain = 0;
int      vNLossRev = 0;
int      vNTinyRev = 0;
double   vCash = 0.0;
double   vRealizedNet = 0.0;
double   vMaxEquity = 0.0;
double   vMinEquity = 0.0;
SAction  vActions[];
int      vNActions = 0;
double   vExitSlTk = 0.0;
double   vExitTpTk = 0.0;
double   vExitTaTk = 0.0;
double   vExitTdTk = 0.0;
bool     vExitValid = false;
bool     vExitLinked[2];      // strategy.exit order currently linked to Long/Short (open trade or waiting entry)
bool     vPosExitLinked = false;
bool     vWaitingExit[2];     // dormant exit left by a pending entry that never filled (TV WaitingExitBroker)

// --- run state ---
bool     m_initialized = false;
datetime m_lastBarTime = 0;
datetime m_lastProcessedBarTime = 0;
datetime m_startTime = 0;
int      g_log = INVALID_HANDLE;
string   g_logName = "";
string   g_periodTag = "";

//====================================================================
// Small helpers
//====================================================================
bool IsNa(double v)
{
   return ((!MathIsValidNumber(v)) || v == EMPTY_VALUE);
}

string StrNum(double v, int digits)
{
   if(IsNa(v)) return "0";
   return DoubleToString(v, digits);
}

void RmaInit(SRma &s, int len)
{
   s.len = MathMax(len, 1);
   s.cnt = 0;
   s.sum = 0.0;
   s.val = 0.0;
   s.started = false;
}

double RmaUpdate(SRma &s, double v)
{
   if(IsNa(v))
      return EMPTY_VALUE;
   if(!s.started)
   {
      s.sum += v;
      s.cnt++;
      if(s.cnt >= s.len)
      {
         s.val = s.sum / (double)s.len;
         s.started = true;
         return s.val;
      }
      return EMPTY_VALUE;
   }
   s.val = (v + (double)(s.len - 1) * s.val) / (double)s.len;
   return s.val;
}

string SideText(int side)
{
   if(side > 0) return "LONG";
   if(side < 0) return "SHORT";
   return "-";
}

string PeriodToString(ENUM_TIMEFRAMES tf)
{
   string s = EnumToString(tf);
   StringReplace(s, "PERIOD_", "");
   return s;
}

string SigModeText()
{
   switch(InpSigMode)
   {
      case SIG_SQUARE: return "BOT/TOP square";
      case SIG_TURN:   return "Turn";
      case SIG_TICK:   return "BOT/TOP tick";
      case SIG_CONT:   return "CONT";
   }
   return "sig";
}

double ContractSize()
{
   return SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE);
}

double ContractsToLots(double contracts)
{
   double csize = ContractSize();
   double vstep = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(csize <= 0 || contracts <= 0)
      return 0.0;
   double lots = contracts / csize;
   if(vstep > 0)
      lots = MathFloor(lots / vstep + 1e-9) * vstep;
   if(lots < vmin - 1e-12)
      return 0.0;
   if(vmax > 0)
      lots = MathMin(lots, vmax);
   int digits = 2;
   if(vstep > 0)
   {
      digits = 0;
      double tmp = vstep;
      while(tmp < 1.0 - 1e-12 && digits < 8) { tmp *= 10.0; digits++; }
   }
   return NormalizeDouble(lots, digits);
}

double VirtualEquity(double price)
{
   double pnl = 0.0;
   if(vPos.side != 0)
      pnl = vPos.side * vPos.qty * (price - vPos.entry);
   return vCash + pnl;
}

double VirtualPosition()
{
   if(vPos.side == 0) return 0.0;
   return vPos.side * vPos.qty;
}

//====================================================================
// Logging
//====================================================================
void LogLine(string line)
{
   if(!InpWriteLog || g_log == INVALID_HANDLE)
      return;
   FileWriteString(g_log, line + "\r\n");
   FileFlush(g_log);
}

void LogEvent(string ev, int side, double price, double contracts, double lots, string comment, double pnl)
{
   string line = TimeToString(g_n > 0 ? g_rates[g_n - 1].time : TimeCurrent(), TIME_DATE | TIME_SECONDS) + "," + ev + "," +
                  SideText(side) + "," + StrNum(price, 2) + "," + StrNum(contracts, 4) + "," + StrNum(lots, 2) + "," +
                  comment + "," + StrNum(pnl, 2);
   LogLine(line);
}

void LogEventEx(string ev, int side, double price, double contracts, double lots, string comment, double pnl, int barIdx, string extra)
{
   string line = TimeToString(barIdx >= 0 && barIdx < g_n ? g_rates[barIdx].time : TimeCurrent(), TIME_DATE | TIME_SECONDS) + "," + ev + "," +
                  SideText(side) + "," + StrNum(price, 2) + "," + StrNum(contracts, 4) + "," + StrNum(lots, 2) + "," +
                  comment + "," + StrNum(pnl, 2) + "," + extra;
   LogLine(line);
}

void LogBar(int i, bool botOK, bool topOK, bool botTurn, bool topTurn, bool botTick, bool topTick,
             bool contUp, bool contDn, bool crossUpNow, bool crossDnNow, bool armL, bool armS,
             bool longSig, bool shortSig, bool enteredThisBar, double qt, double pos,
             double equity, double netProfit)
{
   if(!InpLogBars)
      return;
   string line = "BAR," + TimeToString(g_rates[i].time, TIME_DATE | TIME_SECONDS) + "," +
      StrNum(g_fast[i], 6) + "," + StrNum(g_slow[i], 6) + "," +
      StrNum(g_xPx[i], 2) + "," + StrNum(g_stopL[i], 2) + "," + StrNum(g_stopS[i], 2) + "," +
      IntegerToString(g_isRed[i] > 0.5 ? 1 : 0) + "," +
      IntegerToString(botOK ? 1 : 0) + "," + IntegerToString(topOK ? 1 : 0) + "," +
      IntegerToString(botTurn ? 1 : 0) + "," + IntegerToString(topTurn ? 1 : 0) + "," +
      IntegerToString(botTick ? 1 : 0) + "," + IntegerToString(topTick ? 1 : 0) + "," +
      IntegerToString(contUp ? 1 : 0) + "," + IntegerToString(contDn ? 1 : 0) + "," +
      IntegerToString(crossUpNow ? 1 : 0) + "," + IntegerToString(crossDnNow ? 1 : 0) + "," +
      IntegerToString(armL ? 1 : 0) + "," + IntegerToString(armS ? 1 : 0) + "," +
      IntegerToString(longSig ? 1 : 0) + "," + IntegerToString(shortSig ? 1 : 0) + "," +
      IntegerToString(enteredThisBar ? 1 : 0) + "," + StrNum(qt, 4) + "," +
      StrNum(pos, 4) + "," + StrNum(equity, 2) + "," + StrNum(netProfit, 2) + "," +
      IntegerToString(vClosedCount) + "," + IntegerToString(vLossRevChain) + "," +
      IntegerToString(vNLossRev) + "," + IntegerToString(vNTinyRev) + "," +
      IntegerToString(g_nSigL) + "," + IntegerToString(g_nSigS);
   LogLine(line);
}

void EnsureLogOpen()
{
   if(!InpWriteLog || g_log != INVALID_HANDLE)
      return;
   g_periodTag = PeriodToString(_Period);
   g_logName = "XPW_SM91_LOG_" + _Symbol + "_" + g_periodTag + (InpLogTag != "" ? "_" + InpLogTag : "") + ".csv";
   g_log = FileOpen(g_logName, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(g_log != INVALID_HANDLE)
   {
      FileWriteString(g_log, "time,event,side,price,contracts,lots,comment,pnl,extra\r\n");
      LogLine("CONFIG,symbol=" + _Symbol + ",period=" + g_periodTag + ",sigMode=" + IntegerToString((int)InpSigMode)
              + ",tradeDir=" + IntegerToString((int)InpTradeDir) + ",turnEntry=" + IntegerToString((int)InpTurnEntry)
              + ",exitUnit=" + IntegerToString((int)InpExitUnit) + ",slPts=" + DoubleToString(InpSlPts, 1)
              + ",tpPts=" + DoubleToString(InpTpPts, 1) + ",slAtrM=" + DoubleToString(InpSlAtrM, 3)
              + ",tpR=" + DoubleToString(InpTpR, 3) + ",trailOn=" + (InpTrailOn ? "true" : "false")
              + ",trActPts=" + DoubleToString(InpTrActPts, 1) + ",trDisPts=" + DoubleToString(InpTrDisPts, 1)
              + ",trActAtr=" + DoubleToString(InpTrActAtr, 4) + ",trDisAtr=" + DoubleToString(InpTrDisAtr, 4)
              + ",riskPct=" + DoubleToString(InpRiskPct, 3) + ",qtyMode=" + IntegerToString((int)InpQtyMode)
              + ",predBuf=" + DoubleToString(InpPredBuf, 1) + ",armMode=" + IntegerToString((int)InpArmMode)
              + ",oppMode=" + IntegerToString((int)InpOppMode) + ",failExit=" + (InpFailExit ? "true" : "false")
              + ",lossRevOn=" + (InpLossRevOn ? "true" : "false") + ",lossRevMax=" + IntegerToString(InpLossRevMax)
              + ",timeStop=" + IntegerToString(InpTimeStop) + ",contEntry=" + IntegerToString((int)InpContEntry)
              + ",maxChase=" + DoubleToString(InpMaxChase, 1) + ",catchUp=" + (InpCatchUp ? "true" : "false")
              + ",contPinch=" + DoubleToString(InpContPinch, 3) + ",contBigAtr=" + DoubleToString(InpContBigAtr, 3)
              + ",contAfter=" + IntegerToString(InpContAfter) + ",contLook=" + IntegerToString(InpContLook)
              + ",contRedMax=" + IntegerToString(InpContRedMax) + ",contSep=" + IntegerToString(InpContSep)
              + ",contMirror=" + (InpContMirror ? "true" : "false") + ",contOn=" + (InpContOn ? "true" : "false")
              + ",botMinW=" + IntegerToString(InpBotMinW) + ",botMaxW=" + IntegerToString(InpBotMaxW)
              + ",topMinW=" + IntegerToString(InpTopMinW) + ",topMaxW=" + IntegerToString(InpTopMaxW)
              + ",turnMax=" + IntegerToString(InpTurnMax) + ",turnHold=" + IntegerToString(InpTurnHold)
              + ",allOn=" + (InpAllOn ? "true" : "false") + ",allCtx=" + IntegerToString(InpAllCtx)
              + ",botWickRange=" + DoubleToString(InpBotWickRange, 3) + ",botWickAtr=" + DoubleToString(InpBotWickAtr, 3)
              + ",topWickRange=" + DoubleToString(InpTopWickRange, 3) + ",topWickAtr=" + DoubleToString(InpTopWickAtr, 3)
              + ",commissionPct=" + DoubleToString(InpCommissionPct, 4) + ",initialCapital=" + DoubleToString(InpInitialCapital, 2));
   }
}

//====================================================================
// Indicator engine: append one closed bar and compute its values
//====================================================================
bool AppendBar(const MqlRates &bar)
{
   int i = g_n;
   ArrayResize(g_rates, i + 1);
   g_rates[i] = bar;
   ArrayResize(g_r, i + 1);
   ArrayResize(g_fast, i + 1);
   ArrayResize(g_slow, i + 1);
   ArrayResize(g_atr, i + 1);
   ArrayResize(g_exAtr, i + 1);
   ArrayResize(g_isRed, i + 1);
   ArrayResize(g_upR, i + 1);
   ArrayResize(g_dnR, i + 1);
   ArrayResize(g_chg, i + 1);
   ArrayResize(g_xPx, i + 1);
   ArrayResize(g_stopL, i + 1);
   ArrayResize(g_stopS, i + 1);
   g_xPx[i] = EMPTY_VALUE;

   // change & Wilder RSI
   double chg = EMPTY_VALUE;
   double up = EMPTY_VALUE, dn = EMPTY_VALUE;
   if(i > 0)
   {
      chg = bar.close - g_rates[i - 1].close;
      up = MathMax(chg, 0.0);
      dn = MathMax(-chg, 0.0);
   }
   g_chg[i] = chg;
   double upR = RmaUpdate(g_rmaRsiUp, up);
   double dnR = RmaUpdate(g_rmaRsiDn, dn);
   g_upR[i] = upR;
   g_dnR[i] = dnR;
   double r = EMPTY_VALUE;
   if(!IsNa(upR) && !IsNa(dnR))
   {
      if(dnR == 0.0)
         r = 100.0;
      else
         r = 100.0 - 100.0 / (1.0 + upR / dnR);
   }
   g_r[i] = r;

   // SMA of r
   double fast = EMPTY_VALUE, slow = EMPTY_VALUE;
   if(i + 1 >= InpFastLen)
   {
      double s = 0.0;
      bool ok = true;
      for(int j = 0; j < InpFastLen; j++)
      {
         double v = g_r[i - j];
         if(IsNa(v)) { ok = false; break; }
         s += v;
      }
      if(ok) fast = s / (double)InpFastLen;
   }
   if(i + 1 >= InpSlowLen)
   {
      double s = 0.0;
      bool ok = true;
      for(int j = 0; j < InpSlowLen; j++)
      {
         double v = g_r[i - j];
         if(IsNa(v)) { ok = false; break; }
         s += v;
      }
      if(ok) slow = s / (double)InpSlowLen;
   }
   g_fast[i] = fast;
   g_slow[i] = slow;
   bool red = false;
   if(!IsNa(fast) && !IsNa(slow))
      red = InpInvertFill ? (fast > slow) : (fast < slow);
   g_isRed[i] = red ? 1.0 : 0.0;

   // ATR and exit ATR (RMA of True Range, TR[0] = high-low)
   double tr;
   if(i == 0)
      tr = bar.high - bar.low;
   else
      tr = MathMax(bar.high - bar.low, MathMax(MathAbs(bar.high - g_rates[i - 1].close), MathAbs(bar.low - g_rates[i - 1].close)));
   g_atr[i] = RmaUpdate(g_rmaAtr, tr);
   g_exAtr[i] = RmaUpdate(g_rmaExAtr, tr);

   // predicted cross price
   double xPx = EMPTY_VALUE;
   if(InpSlowLen > InpFastLen && !IsNa(upR) && !IsNa(dnR))
   {
      double sumF = 0.0, sumS = 0.0;
      bool okF = true, okS = true;
      if(InpFastLen > 1)
      {
         int lenF = MathMax(InpFastLen - 1, 1);
         if(i + 1 < lenF) okF = false;
         else
         {
            for(int j = 0; j < lenF; j++)
            {
               double v = g_r[i - j];
               if(IsNa(v)) { okF = false; break; }
               sumF += v;
            }
         }
      }
      int lenS = MathMax(InpSlowLen - 1, 1);
      if(i + 1 < lenS) okS = false;
      else
      {
         for(int j = 0; j < lenS; j++)
         {
            double v = g_r[i - j];
            if(IsNa(v)) { okS = false; break; }
            sumS += v;
         }
      }
      if(okF && okS)
      {
         double rStar = (sumS / (double)InpSlowLen - sumF / (double)InpFastLen) /
                         (1.0 / (double)InpFastLen - 1.0 / (double)InpSlowLen);
         if(rStar > 0.01 && rStar < 99.99)
         {
            double a = (double)InpRsiLen;
            double up1 = upR * (a - 1.0) / a;
            double dn1 = dnR * (a - 1.0) / a;
            double rs = rStar / (100.0 - rStar);
            double r0 = (up1 + dn1 > 0.0) ? 100.0 * up1 / (up1 + dn1) : 50.0;
            if(rStar >= r0)
               xPx = bar.close + a * (rs * dn1 - up1);
            else
               xPx = bar.close - a * (up1 / rs - dn1);
         }
      }
   }
   g_xPx[i] = xPx;
   if(IsNa(xPx))
   {
      g_stopL[i] = EMPTY_VALUE;
      g_stopS[i] = EMPTY_VALUE;
   }
   else
   {
      g_stopL[i] = MathCeil((xPx + InpPredBuf * _Point) / _Point) * _Point;
      g_stopS[i] = MathFloor((xPx - InpPredBuf * _Point) / _Point) * _Point;
   }
   g_n++;
   return true;
}

//====================================================================
// Pattern detectors
//====================================================================
bool IsRedAt(int j)
{
   if(j < 0 || j >= g_n) return false;
   return (g_isRed[j] > 0.5);
}

bool DetectWedge(int idx, bool wantRedWedge, int minW, int maxW, int ctx, int &outW)
{
   outW = 0;
   int wLo = MathMin(minW, maxW);
   int wHi = MathMax(minW, maxW);
   for(int w = wLo; w <= wHi; w++)
   {
      bool ok = true;
      for(int k = 0; k < ctx && ok; k++)
      {
         int j = idx - k;
         if(j < 0) { ok = false; break; }
         bool isRed = (g_isRed[j] > 0.5);
         bool v = wantRedWedge ? (!isRed) : isRed;
         if(!v) ok = false;
      }
      if(ok)
      {
         for(int k = 0; k < w && ok; k++)
         {
            int j = idx - (ctx + k);
            if(j < 0) { ok = false; break; }
            bool isRed = (g_isRed[j] > 0.5);
            bool v = wantRedWedge ? isRed : (!isRed);
            if(!v) ok = false;
         }
      }
      if(ok)
      {
         for(int k = 0; k < ctx && ok; k++)
         {
            int j = idx - (ctx + w + k);
            if(j < 0) { ok = false; break; }
            bool isRed = (g_isRed[j] > 0.5);
            bool v = wantRedWedge ? (!isRed) : isRed;
            if(!v) ok = false;
         }
      }
      if(ok)
      {
         outW = w;
         return true;
      }
   }
   return false;
}

bool ContDetect(int i, int idx, bool confirmed, int &outAge)
{
   int stIdx = idx;
   double close = g_rates[i].close, open = g_rates[i].open;
   double atrV = g_atr[i];
   double body = MathAbs(close - open);
   bool bigBar = false;
   if(!IsNa(atrV) && atrV > 0)
   {
      if(idx == 0) bigBar = (close > open && body >= InpContBigAtr * atrV);
      else          bigBar = (close < open && body >= InpContBigAtr * atrV);
   }
   bool inZone, oddClr, dirBar;
   if(idx == 0)
   {
      inZone = !IsRedAt(i);
      oddClr = IsRedAt(i);
      dirBar = (close > open);
   }
   else
   {
      inZone = IsRedAt(i);
      oddClr = !IsRedAt(i);
      dirBar = (close < open);
   }
   double gapNow = (!IsNa(g_fast[i]) && !IsNa(g_slow[i])) ? MathAbs(g_fast[i] - g_slow[i]) : EMPTY_VALUE;
   double gapPrev = (i > 0 && !IsNa(g_fast[i - 1]) && !IsNa(g_slow[i - 1])) ? MathAbs(g_fast[i - 1] - g_slow[i - 1]) : EMPTY_VALUE;

   bool ready = (g_contSt[stIdx] == 3 && inZone && dirBar && (i - g_contFlipAt[stIdx] <= InpContAfter) &&
                  (i - g_contLastSig[stIdx] >= InpContSep));
   bool fired = ready;

   if(confirmed)
   {
      if(ready)
      {
         g_contLastSig[stIdx] = i;
         g_contSt[stIdx] = 0;
      }
      else if(bigBar)
      {
         g_contSt[stIdx] = 1;
         g_contBigAt[stIdx] = i;
         g_contOddCnt[stIdx] = 0;
      }
      else if(g_contSt[stIdx] > 0 && i - g_contBigAt[stIdx] > InpContLook)
      {
         g_contSt[stIdx] = 0;
      }
      else if(g_contSt[stIdx] == 1)
      {
         if(oddClr)
         {
            g_contSt[stIdx] = 2;
            g_contOddCnt[stIdx] = 1;
         }
         else if(inZone && !InpContNeedRed)
         {
            g_contSt[stIdx] = 3;
            g_contFlipAt[stIdx] = i;
         }
      }
      else if(g_contSt[stIdx] == 2)
      {
         if(oddClr)
         {
            g_contOddCnt[stIdx] += 1;
            if(g_contOddCnt[stIdx] > InpContRedMax)
               g_contSt[stIdx] = 0;
         }
         else if(inZone)
         {
            double mn = gapNow;
            if(!IsNa(gapPrev) && (IsNa(mn) || gapPrev < mn))
               mn = gapPrev;
            if(!IsNa(mn) && mn <= InpContPinch)
            {
               g_contSt[stIdx] = 3;
               g_contFlipAt[stIdx] = i;
            }
            else
               g_contSt[stIdx] = 0;
         }
      }
      else if(g_contSt[stIdx] == 3)
      {
         if(oddClr)
         {
            g_contSt[stIdx] = 2;
            g_contOddCnt[stIdx] = 1;
         }
         else if(i - g_contFlipAt[stIdx] > InpContAfter)
            g_contSt[stIdx] = 0;
      }
   }
   outAge = (g_contBigAt[stIdx] > -10000) ? (i - g_contBigAt[stIdx]) : 0;
   return fired;
}

//====================================================================
// Virtual broker (TradingView broker emulator semantics)
//====================================================================
void QueueAction(ENUM_ACT_KIND kind, int side, double qty, double price, string comment)
{
   double reserved = qty;
   if(kind == ACT_MARKET || kind == ACT_STOP)
   {
      // TradingView reserves qty + the position it is expected to close.
      double expected = VirtualPosition();
      for(int k = 0; k < vNActions; k++)
      {
         if(vActions[k].kind == ACT_MARKET)
            expected = vActions[k].side * vActions[k].qty;
         else if(vActions[k].kind == ACT_CLOSE && expected * vActions[k].side > 0)
            expected = 0.0;
      }
      if(expected != 0.0 && ((expected > 0) != (side > 0)))
         reserved = qty + MathAbs(expected);
   }
   ArrayResize(vActions, vNActions + 1);
   vActions[vNActions].kind = kind;
   vActions[vNActions].side = side;
   vActions[vNActions].qty = qty;
   vActions[vNActions].reserved = reserved;
   vActions[vNActions].price = price;
   vActions[vNActions].comment = comment;
   vNActions++;
}

// Attach the latest strategy.exit parameters (in ticks) to the open virtual position.
void ApplyExitParamsToPos()
{
   if(vPos.side == 0)
      return;
   if(!vPosExitLinked)
   {
      vPos.sl = 0.0;
      vPos.tp = 0.0;
      vPos.trailAct = 0.0;
      vPos.trailOff = 0.0;
      vPos.useTrail = false;
      return;
   }
   double tk = _Point;
   vPos.sl = 0.0;
   vPos.tp = 0.0;
   vPos.trailAct = 0.0;
   vPos.trailOff = 0.0;
   vPos.useTrail = false;
   if(vExitValid)
   {
      if(!IsNa(vExitSlTk) && vExitSlTk > 0)
         vPos.sl = (vPos.side > 0) ? vPos.entry - vExitSlTk * tk : vPos.entry + vExitSlTk * tk;
      if(!IsNa(vExitTpTk) && vExitTpTk > 0)
         vPos.tp = (vPos.side > 0) ? vPos.entry + vExitTpTk * tk : vPos.entry - vExitTpTk * tk;
      if(InpTrailOn && !IsNa(vExitTaTk) && !IsNa(vExitTdTk) && vExitTdTk > 0)
      {
         vPos.trailAct = vExitTaTk * tk;
         vPos.trailOff = vExitTdTk * tk;
         vPos.useTrail = true;
      }
   }
}

void VOpen(int bar, int side, double qty, double price, string comment)
{
   vPos.side = side;
   vPos.qty = qty;
   vPos.entry = price;
   vPos.entryTime = g_rates[bar].time;
   vPos.entryBar = bar;
   vPos.comment = comment;
   vPos.entryComm = qty * price * InpCommissionPct / 100.0;
   vCash -= vPos.entryComm;
   vPos.trailActive = false;
   vPos.useTrail = false;
   vPos.peak = price;
   vPos.trailStop = 0.0;
   int exitIdx = (side > 0) ? 0 : 1;
   vPosExitLinked = vExitLinked[exitIdx];
   if(vWaitingExit[exitIdx])
   {
      vPosExitLinked = true;
      vWaitingExit[exitIdx] = false;
   }
   ApplyExitParamsToPos();
   LogEventEx("ENTRY", side, price, qty, qty / ContractSize(), comment, 0.0, bar,
               "entryBar=" + IntegerToString(bar) + ";equity=" + StrNum(VirtualEquity(price), 2));
}

void VClose(int bar, double price, string comment)
{
   if(vPos.side == 0)
      return;
   double gross = vPos.side * vPos.qty * (price - vPos.entry);
   double exitComm = vPos.qty * price * InpCommissionPct / 100.0;
   double net = gross - vPos.entryComm - exitComm;
   vCash += gross - exitComm;
   vRealizedNet += net;
   vClosedCount++;
   SVClosed c;
   c.number = vClosedCount;
   c.entryTime = vPos.entryTime;
   c.exitTime = g_rates[bar].time;
   c.entryPrice = vPos.entry;
   c.exitPrice = price;
   c.sizeContracts = vPos.side * vPos.qty;
   c.gross = gross;
   c.commission = vPos.entryComm + exitComm;
   c.net = net;
   c.entryComment = vPos.comment;
   c.exitComment = comment;
   c.entryBar = vPos.entryBar;
   c.exitBar = bar;
   ArrayResize(vClosed, vClosedCount);
   vClosed[vClosedCount - 1] = c;
   vLastClosed = c;
   double eq = VirtualEquity(price);
   LogEventEx("EXIT", vPos.side, price, vPos.qty, vPos.qty / ContractSize(), comment, net, bar,
               "trade=" + IntegerToString(c.number) + ";entryTime=" + TimeToString(c.entryTime, TIME_DATE | TIME_SECONDS) +
               ";entryPrice=" + StrNum(c.entryPrice, 2) + ";entryComment=" + c.entryComment +
               ";equity=" + StrNum(eq, 2));
   vPos.side = 0;
   vPos.qty = 0.0;
   vPos.entry = 0.0;
   vPos.entryBar = -1;
   vPos.comment = "";
   vPos.entryComm = 0.0;
   vPos.sl = 0.0;
   vPos.tp = 0.0;
   vPos.trailAct = 0.0;
   vPos.trailOff = 0.0;
   vPos.trailActive = false;
   vPos.useTrail = false;
   vPos.peak = 0.0;
   vPos.trailStop = 0.0;
}

// Check SL / TP / trail for the open virtual position at price p.
void VStepExits(int bar, double p, bool firstTick)
{
   if(vPos.side == 0)
      return;
   bool isLong = (vPos.side > 0);
   bool closed = false;
   // trailing stop (peak-based: the stop follows the best price since the exit was given)
   if(vPos.useTrail)
   {
      if(isLong)
      {
         if(p > vPos.peak) vPos.peak = p;
      }
      else
      {
         if(p < vPos.peak) vPos.peak = p;
      }
      double prof = isLong ? (vPos.peak - vPos.entry) : (vPos.entry - vPos.peak);
      if(prof >= vPos.trailAct - 1e-12)
      {
         vPos.trailActive = true;
         vPos.trailStop = isLong ? (vPos.peak - vPos.trailOff) : (vPos.peak + vPos.trailOff);
         if(isLong && p <= vPos.trailStop)
         {
            VClose(bar, vPos.trailStop, "trail");
            closed = true;
         }
         else if((!isLong) && p >= vPos.trailStop)
         {
            VClose(bar, vPos.trailStop, "trail");
            closed = true;
         }
      }
   }
   // stop loss
   if(!closed && vPos.sl > 0)
   {
      if(isLong && p <= vPos.sl)
      {
         double fill = (firstTick && p < vPos.sl) ? p : vPos.sl;
         VClose(bar, fill, "SL");
         closed = true;
      }
      else if((!isLong) && p >= vPos.sl)
      {
         double fill = (firstTick && p > vPos.sl) ? p : vPos.sl;
         VClose(bar, fill, "SL");
         closed = true;
      }
   }
   // take profit
   if(!closed && vPos.tp > 0)
   {
      if(isLong && p >= vPos.tp)
      {
         double fill = (firstTick && p > vPos.tp) ? p : vPos.tp;
         VClose(bar, fill, "TP");
      }
      else if((!isLong) && p <= vPos.tp)
      {
         double fill = (firstTick && p < vPos.tp) ? p : vPos.tp;
         VClose(bar, fill, "TP");
      }
   }
}

void VFillPending(int bar, int side, double fillPrice)
{
   int idx = (side > 0) ? 0 : 1;
   SVPend od = vPend[idx];
   vPend[idx].has = false;
   double left = (od.reserved > 0) ? od.reserved : od.qty;
   if(vPos.side != 0)
   {
      if(vPos.side == side)
         return;   // same direction, pyramiding = 0
      double oldQty = vPos.qty;
      VClose(bar, fillPrice, od.comment);
      left = MathMax(0.0, left - oldQty);
   }
   if(left > 0)
      VOpen(bar, side, left, fillPrice, od.comment);
}

// One price point of the bar's path: exits first, then pending stop entries.
void VStep(int bar, double p, bool firstTick)
{
   VStepExits(bar, p, firstTick);
   for(int idx = 0; idx < 2; idx++)
   {
      if(!vPend[idx].has)
         continue;
      int side = (idx == 0) ? 1 : -1;
      double stop = vPend[idx].price;
      bool triggered = (side > 0) ? (p >= stop) : (p <= stop);
      if(!triggered)
         continue;
      double fill;
      if(firstTick)
         fill = (side > 0) ? MathMax(p, stop) : MathMin(p, stop);
      else
         fill = stop;
      VFillPending(bar, side, fill);
      VStepExits(bar, p, false);
   }
}

void VWalkBar(int bar)
{
   double o = g_rates[bar].open, h = g_rates[bar].high, l = g_rates[bar].low, c = g_rates[bar].close;
   double path[4];
   if(MathAbs(h - o) <= MathAbs(o - l))
   {
      path[0] = o; path[1] = h; path[2] = l; path[3] = c;
   }
   else
   {
      path[0] = o; path[1] = l; path[2] = h; path[3] = c;
   }
   for(int k = 0; k < 4; k++)
      VStep(bar, path[k], k == 0);
}

bool VProtectiveSLDue(double price)
{
   if(vPos.side == 0 || vPos.sl <= 0)
      return false;
   return (vPos.side > 0 && price <= vPos.sl) || (vPos.side < 0 && price >= vPos.sl);
}

void VRunActions(int bar)
{
   double close = g_rates[bar].close;
   // TV rule: when flat and two opposing fresh entries are due at the closing tick, the buy fills first.
   if(vPos.side == 0 && vNActions > 1)
   {
      int bi = -1, si = -1;
      for(int k = 0; k < vNActions; k++)
      {
         SAction aa = vActions[k];
         bool due = (aa.kind == ACT_MARKET) ||
                     (aa.kind == ACT_STOP && ((aa.side > 0 && close >= aa.price) || (aa.side < 0 && close <= aa.price)));
         if(!due)
            continue;
         if(aa.side > 0 && bi < 0) bi = k;
         if(aa.side < 0 && si < 0) si = k;
      }
      if(bi >= 0 && si >= 0 && si < bi)
      {
         SAction tmp = vActions[bi];
         for(int k = bi; k > 0; k--)
            vActions[k] = vActions[k - 1];
         vActions[0] = tmp;
      }
   }
   for(int k = 0; k < vNActions; k++)
   {
      SAction a = vActions[k];
      if(a.kind == ACT_CANCEL)
      {
         vPend[a.side > 0 ? 0 : 1].has = false;
      }
      else if(a.kind == ACT_CLOSE)
      {
         if(vPos.side != 0 && vPos.side == a.side)
            VClose(bar, close, a.comment);
      }
      else if(a.kind == ACT_MARKET)
      {
         int idx = (a.side > 0) ? 0 : 1;
         vPend[idx].has = false;
         double left = a.reserved;
         if(vPos.side != 0)
         {
            if(vPos.side == a.side)
               continue;
            double oldQty = vPos.qty;
            VClose(bar, close, a.comment);
            left = MathMax(0.0, left - oldQty);
         }
         if(left > 0)
            VOpen(bar, a.side, left, close, a.comment);
      }
      else if(a.kind == ACT_STOP)
      {
         int idx = (a.side > 0) ? 0 : 1;
         bool marketable = (a.side > 0) ? (close >= a.price) : (close <= a.price);
         if(marketable)
         {
            vPend[idx].has = false;
            if(vPos.side != 0)
            {
               if(vPos.side == a.side)
                  continue;
               double oldQty = vPos.qty;
               // TV rule: at the post-callback close tick, when a protective stop and a fresh
               // reversing stop are both due, the protective close fills first and the
               // reversal keeps its full reserved size.
               if(vPosExitLinked && VProtectiveSLDue(close) && a.reserved > oldQty + 1e-12)
               {
                  VClose(bar, close, "SL");
                  VOpen(bar, a.side, a.reserved, close, a.comment);
                  continue;
               }
               VClose(bar, close, a.comment);
               a.reserved = MathMax(0.0, a.reserved - oldQty);
            }
            if(a.reserved > 0)
               VOpen(bar, a.side, a.reserved, close, a.comment);
         }
         else
         {
            vPend[idx].has = true;
            vPend[idx].price = a.price;
            vPend[idx].qty = a.qty;
            vPend[idx].reserved = a.reserved;
            vPend[idx].comment = a.comment;
         }
      }
   }
   vNActions = 0;
   // the script's strategy.exit call applies to the position open at the end of the bar
   if(vPos.side != 0)
      ApplyExitParamsToPos();
}

//====================================================================
// Mirroring the virtual position to real MT5 orders
//====================================================================
bool FindRealPosition(ulong &ticket, int &side, double &lots)
{
   ticket = 0;
   side = 0;
   lots = 0.0;
   for(int k = PositionsTotal() - 1; k >= 0; k--)
   {
      ulong tk = PositionGetTicket(k);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      ticket = tk;
      side = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
      lots = PositionGetDouble(POSITION_VOLUME);
      return true;
   }
   return false;
}

void CloseAllRealPositions()
{
   for(int k = PositionsTotal() - 1; k >= 0; k--)
   {
      ulong tk = PositionGetTicket(k);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      trade.PositionClose(tk);
   }
}

void MirrorToMT5()
{
   if(!InpMirrorToMT5 || !InpAllowTrading)
      return;
   ulong tk; int side; double lots;
   bool has = FindRealPosition(tk, side, lots);
   double targetLots = (vPos.side != 0) ? ContractsToLots(vPos.qty) : 0.0;
   double vstep = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(targetLots <= 0)
   {
      if(has)
         CloseAllRealPositions();
      return;
   }
   if(has && side == vPos.side && MathAbs(lots - targetLots) < vstep * 0.5)
      return;
   if(has)
      CloseAllRealPositions();
   // cap the mirrored lots to what free margin can carry (keeps the mirror alive when the
   // simulated (TV) equity and the real account equity diverge)
   if(InpMirrorMarginCap)
   {
      double price = (vPos.side > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
      double marginOne = 0.0;
      if(price > 0 && OrderCalcMargin(vPos.side > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, price, marginOne) && marginOne > 0)
      {
         double freeMargin = AccountInfoDouble(ACCOUNT_MARGIN_FREE);
         double maxLots = freeMargin * 0.95 / marginOne;
         if(maxLots < targetLots)
         {
            double vstep2 = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
            if(vstep2 > 0)
               maxLots = MathFloor(maxLots / vstep2 + 1e-9) * vstep2;
            double vmin2 = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
            if(maxLots < vmin2 - 1e-12)
            {
               LogEventEx("SKIP", vPos.side, price, vPos.qty, targetLots, "mirror: not enough free margin", 0.0, g_n - 1, "");
               return;
            }
            targetLots = maxLots;
         }
      }
   }
   double sl = 0.0, tp = 0.0;
   if(InpSafetyStop && vPos.side != 0)
   {
      sl = vPos.sl; tp = vPos.tp;
      double stopsLevel = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
      double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
      if(sl > 0 && stopsLevel > 0)
      {
         if(vPos.side > 0 && bid - sl < stopsLevel) sl = 0.0;
         if(vPos.side < 0 && sl - ask < stopsLevel) sl = 0.0;
      }
      if(tp > 0 && stopsLevel > 0)
      {
         if(vPos.side > 0 && tp - ask < stopsLevel) tp = 0.0;
         if(vPos.side < 0 && bid - tp < stopsLevel) tp = 0.0;
      }
   }
   bool ok;
   if(vPos.side > 0)
      ok = trade.Buy(targetLots, _Symbol, 0.0, sl, tp, "XPW " + vPos.comment);
   else
      ok = trade.Sell(targetLots, _Symbol, 0.0, sl, tp, "XPW " + vPos.comment);
   if(!ok)
      LogEventEx("ERROR", vPos.side, 0.0, vPos.qty, targetLots, "mirror order failed rc=" + IntegerToString(trade.ResultRetcode()), 0.0,
                  g_n - 1, "");
}

//====================================================================
// Pine script logic for one confirmed bar
//====================================================================
double CalcQty(double equity, double slTk, double close)
{
   double q = InpQtyFixed;
   if(InpQtyMode == QM_RISK)
   {
      double slPx = IsNa(slTk) ? EMPTY_VALUE : slTk * _Point;
      if(!IsNa(slPx) && slPx > 0)
         q = equity * InpRiskPct / 100.0 / slPx;
      else
         q = 0.0;
   }
   q = MathMin(q, InpQtyMax);
   if(InpMgnCap && close > 0)
      q = MathMin(q, 0.95 * equity / (close * 1.0 * InpMgnPct / 100.0));
   q = MathFloor(q / InpQtyStep) * InpQtyStep;
   if(q < 0) q = 0;
   return q;
}

void RunScript(int i, bool logIt)
{
   double close = g_rates[i].close, open = g_rates[i].open, high = g_rates[i].high, low = g_rates[i].low;
   double fast = g_fast[i], slow = g_slow[i];
   double atrV = g_atr[i];
   double stopL = g_stopL[i], stopS = g_stopS[i];

   // ---- areas ----
   double hiW = EMPTY_VALUE, loW = EMPTY_VALUE;
   bool hiOk = false, loOk = false;
   for(int j = i; j > i - InpAreaLook && j >= 0; j--)
   {
      double v = g_slow[j];
      if(IsNa(v)) continue;
      if(!hiOk || v > hiW) { hiW = v; hiOk = true; }
      if(!loOk || v < loW) { loW = v; loOk = true; }
   }
   double posW = 0.5;
   if(hiOk && loOk)
   {
      double rng = hiW - loW;
      posW = (rng > 0) ? ((slow - loW) / rng) : 0.5;
   }
   bool inLow = (posW <= InpLoFrac);
   bool inHigh = (posW >= InpHiFrac);

   int botCtx = InpAllOn ? InpAllCtx : InpBotCtxIn;
   int topCtx = InpAllOn ? InpAllCtx : InpTopCtxIn;
   int botSep = InpAllOn ? 0 : InpBotSepIn;
   int topSep = InpAllOn ? 0 : InpTopSepIn;
   bool botArea = InpAllOn || !InpBotNeedLow || inLow;
   bool topArea = InpAllOn || !InpTopNeedHigh || inHigh;

   int botWid = 0, topWid = 0;
   bool botRaw = DetectWedge(i, true, InpBotMinW, InpBotMaxW, botCtx, botWid);
   bool topRaw = DetectWedge(i, false, InpTopMinW, InpTopMaxW, topCtx, topWid);
   bool botOK = InpBotOn && botRaw && botArea && (i - g_lastBotBar >= botSep);
   bool topOK = InpTopOn && topRaw && topArea && (i - g_lastTopBar >= topSep);
   if(botOK)
   {
      g_lastBotBar = i;
      g_lastBotWedge = i - botCtx;
   }
   if(topOK)
   {
      g_lastTopBar = i;
      g_lastTopWedge = i - topCtx;
   }

   // ---- turn marks ----
   if(botOK) { g_botArmed = true; g_botArmBar = i; }
   if(topOK) { g_topArmed = true; g_topArmBar = i; }
   if(g_botArmed && i - g_botArmBar > InpTurnMax) g_botArmed = false;
   if(g_topArmed && i - g_topArmBar > InpTurnMax) g_topArmed = false;

   bool holdUp = true, holdDn = true;
   for(int j = 0; j <= InpTurnHold; j++)
   {
      int k = i - j;
      if(k < 0 || !(g_fast[k] > g_slow[k])) holdUp = false;
      if(k < 0 || !(g_fast[k] < g_slow[k])) holdDn = false;
   }
   bool crossedUpAt = false, crossedDnAt = false;
   int jAt = i - InpTurnHold;
   if(jAt >= 1)
   {
      double a0 = g_fast[jAt], b0 = g_slow[jAt], a1 = g_fast[jAt - 1], b1 = g_slow[jAt - 1];
      if(!IsNa(a0) && !IsNa(b0) && !IsNa(a1) && !IsNa(b1))
      {
         crossedUpAt = (a0 > b0 && a1 <= b1);
         crossedDnAt = (a0 < b0 && a1 >= b1);
      }
   }
   bool crossUpNow = false, crossDnNow = false;
   if(i >= 1)
   {
      double a0 = g_fast[i], b0 = g_slow[i], a1 = g_fast[i - 1], b1 = g_slow[i - 1];
      if(!IsNa(a0) && !IsNa(b0) && !IsNa(a1) && !IsNa(b1))
      {
         crossUpNow = (a0 > b0 && a1 <= b1);
         crossDnNow = (a0 < b0 && a1 >= b1);
      }
   }
   bool botCrossNow = InpTurnOn && g_botArmed && crossUpNow;
   bool topCrossNow = InpTurnOn && g_topArmed && crossDnNow;
   bool armEvery = (InpArmMode == AM_EVERY_CROSS);
   bool armL = InpTurnOn && (armEvery || g_botArmed);
   bool armS = InpTurnOn && (armEvery || g_topArmed);
   bool botTurn = InpTurnOn && g_botArmed && crossedUpAt && holdUp;
   bool topTurn = InpTurnOn && g_topArmed && crossedDnAt && holdDn;
   if(botTurn) g_botArmed = false;
   if(topTurn) g_topArmed = false;

   // ---- ticks ----
   double rngBar = high - low;
   double upWick = high - MathMax(open, close);
   double dnWick = MathMin(open, close) - low;
   bool botTick = (InpTickOn && rngBar > 0 && atrV > 0 &&
                    dnWick / rngBar >= InpBotWickRange && dnWick / atrV >= InpBotWickAtr);
   bool topTick = (InpTickOn && rngBar > 0 && atrV > 0 &&
                    upWick / rngBar >= InpTopWickRange && upWick / atrV >= InpTopWickAtr);

   // ---- CONT ----
   int ageUp = 0, ageDn = 0;
   bool contUpRaw = ContDetect(i, 0, true, ageUp);
   bool contDnRaw = ContDetect(i, 1, true, ageDn);
   bool contUp = InpContOn && contUpRaw;
   bool contDn = InpContOn && InpContMirror && contDnRaw;

   // ---- signals ----
   bool isTurn = (InpSigMode == SIG_TURN);
   bool isCont = (InpSigMode == SIG_CONT);
   bool turnPredict = isTurn && (InpTurnEntry == TE_PREDICT);
   bool turnAtCross = isTurn && (InpTurnEntry == TE_AT_CROSS);
   bool contStop = isCont && (InpContEntry == CE_STOP);

   bool longSig = false, shortSig = false;
   if(InpSigMode == SIG_SQUARE) { longSig = botOK; shortSig = topOK; }
   else if(isTurn)
   {
      if(turnAtCross) { longSig = botCrossNow; shortSig = topCrossNow; }
      else             { longSig = botTurn;    shortSig = topTurn; }
   }
   else if(isCont) { longSig = contUp; shortSig = contDn; }
   else             { longSig = botTick; shortSig = topTick; }

   if(turnPredict || contStop)
   {
      longSig = false;
      shortSig = false;
   }
   if(longSig && shortSig)
   {
      longSig = false;
      shortSig = false;
   }
   if(longSig) g_nSigL++;
   if(shortSig) g_nSigS++;

   bool canLong = (InpTradeDir != TD_SHORT);
   bool canShort = (InpTradeDir != TD_LONG);

   // ---- broker state at script time (before this bar's orders) ----
   double pos = VirtualPosition();
   int entryBar = (vPos.side != 0) ? vPos.entryBar : -1;
   int eOff = (vPos.side != 0) ? (int)MathMin((double)(i - entryBar), 499.0) : 0;
   if(eOff < 0) eOff = 0;
   double atrE = (i - eOff >= 0) ? g_exAtr[i - eOff] : EMPTY_VALUE;
   double slTk = EMPTY_VALUE, tpTk = EMPTY_VALUE, taTk = EMPTY_VALUE, tdTk = EMPTY_VALUE;
   if(InpExitUnit == EU_POINTS)
   {
      slTk = InpSlPts;
      tpTk = InpTpPts;
      taTk = InpTrActPts;
      tdTk = InpTrDisPts;
   }
   else if(!IsNa(atrE))
   {
      slTk = InpSlAtrM * atrE / _Point;
      tpTk = InpTpR * slTk;
      taTk = InpTrActAtr * atrE / _Point;
      tdTk = InpTrDisAtr * atrE / _Point;
   }
   bool exitOk = !IsNa(slTk);
   double equity = VirtualEquity(close);

   // ---- actions: queued in the same order as the Pine script ----
   // 1) market entries
   if(longSig)
   {
      double q = CalcQty(equity, slTk, close);
      if(pos < 0)
      {
         if(InpOppMode == OM_REVERSE && canLong && q > 0)
            QueueAction(ACT_MARKET, 1, q, 0.0, "L " + SigModeText());
         else if(InpOppMode != OM_IGNORE)
            QueueAction(ACT_CLOSE, -1, 0.0, 0.0, "opp signal");
      }
      else if(pos == 0 && canLong && q > 0)
         QueueAction(ACT_MARKET, 1, q, 0.0, "L " + SigModeText());
   }
   if(shortSig)
   {
      double q = CalcQty(equity, slTk, close);
      if(pos > 0)
      {
         if(InpOppMode == OM_REVERSE && canShort && q > 0)
            QueueAction(ACT_MARKET, -1, q, 0.0, "S " + SigModeText());
         else if(InpOppMode != OM_IGNORE)
            QueueAction(ACT_CLOSE, 1, 0.0, 0.0, "opp signal");
      }
      else if(pos == 0 && canShort && q > 0)
         QueueAction(ACT_MARKET, -1, q, 0.0, "S " + SigModeText());
   }

   // 2) CONT stop orders
   if(contStop)
   {
      double q = CalcQty(equity, slTk, close);
      bool allowL = (pos == 0) || (pos < 0 && InpOppMode == OM_REVERSE);
      bool allowS = (pos == 0) || (pos > 0 && InpOppMode == OM_REVERSE);
      if(pos != 0)
         g_contStopDir = 0;
      if(contUp && canLong && q > 0 && allowL)
      {
         QueueAction(ACT_CANCEL, -1, 0.0, 0.0, "");
         QueueAction(ACT_STOP, 1, q, high + InpContStopBuf * _Point, "L CONT stop");
         g_contStopBar = i;
         g_contStopDir = 1;
      }
      else if(contDn && canShort && q > 0 && allowS)
      {
         QueueAction(ACT_CANCEL, 1, 0.0, 0.0, "");
         QueueAction(ACT_STOP, -1, q, low - InpContStopBuf * _Point, "S CONT stop");
         g_contStopBar = i;
         g_contStopDir = -1;
      }
      else if(g_contStopDir != 0 && i - g_contStopBar >= InpContStopBars)
      {
         QueueAction(ACT_CANCEL, g_contStopDir > 0 ? 1 : -1, 0.0, 0.0, "");
         g_contStopDir = 0;
      }
      if(InpOppMode == OM_CLOSE_ONLY)
      {
         if(pos > 0 && contDn)
            QueueAction(ACT_CLOSE, 1, 0.0, 0.0, "opp signal");
         if(pos < 0 && contUp)
            QueueAction(ACT_CLOSE, -1, 0.0, 0.0, "opp signal");
      }
   }

   // 3) predict stops + catch-up
   bool enteredThisBar = ((vPos.side != 0 && vPos.entryBar == i) ||
                            (vClosedCount > 0 && vLastClosed.entryBar == i));
   if(turnPredict)
   {
      double q = CalcQty(equity, slTk, close);
      bool allowL = (pos <= 0) && (pos == 0 || InpOppMode == OM_REVERSE);
      bool allowS = (pos >= 0) && (pos == 0 || InpOppMode == OM_REVERSE);
      bool wantL = armL && (fast < slow) && canLong && q > 0 && !IsNa(stopL) && allowL;
      if(wantL)
         QueueAction(ACT_STOP, 1, q, stopL, "L predict");
      else
         QueueAction(ACT_CANCEL, 1, 0.0, 0.0, "");
      bool wantS = armS && (fast > slow) && canShort && q > 0 && !IsNa(stopS) && allowS;
      if(wantS)
         QueueAction(ACT_STOP, -1, q, stopS, "S predict");
      else
         QueueAction(ACT_CANCEL, -1, 0.0, 0.0, "");

      if(InpCatchUp && !enteredThisBar)
      {
         bool okChaseL = true, okChaseS = true;
         if(InpMaxChase > 0 && i > 0)
         {
            okChaseL = IsNa(g_stopL[i - 1]) || (close - g_stopL[i - 1] <= InpMaxChase * _Point);
            okChaseS = IsNa(g_stopS[i - 1]) || (g_stopS[i - 1] - close <= InpMaxChase * _Point);
         }
         if(crossUpNow && armL && canLong && q > 0 && okChaseL && (pos == 0 || (pos < 0 && InpOppMode == OM_REVERSE)))
            QueueAction(ACT_MARKET, 1, q, 0.0, "L cross");
         else if(crossDnNow && armS && canShort && q > 0 && okChaseS && (pos == 0 || (pos > 0 && InpOppMode == OM_REVERSE)))
            QueueAction(ACT_MARKET, -1, q, 0.0, "S cross");
      }
      if(InpOppMode == OM_CLOSE_ONLY)
      {
         if(pos < 0 && armL && crossUpNow)
            QueueAction(ACT_CLOSE, -1, 0.0, 0.0, "opp signal");
         if(pos > 0 && armS && crossDnNow)
            QueueAction(ACT_CLOSE, 1, 0.0, 0.0, "opp signal");
      }
   }

   // 4) strategy.exit parameters (SL / TP / trail)
   vExitSlTk = slTk;
   vExitTpTk = tpTk;
   vExitTaTk = taTk;
   vExitTdTk = tdTk;
   vExitValid = exitOk;
   // Linkage: TradingView attaches strategy.exit to a trade open under its entry ID or to a
   // waiting entry order with that ID; with neither it is dropped (important: loss reversal
   // is submitted AFTER strategy.exit, so its new trade has no exit until the next bar).
   {
      bool pendAfter[2];
      int  sideAfter = vPos.side;
      for(int k = 0; k < 2; k++) pendAfter[k] = vPend[k].has;
      for(int k = 0; k < vNActions; k++)
      {
         SAction aa = vActions[k];
         if(aa.kind == ACT_STOP)
            pendAfter[aa.side > 0 ? 0 : 1] = true;
         else if(aa.kind == ACT_CANCEL)
            pendAfter[aa.side > 0 ? 0 : 1] = false;
         else if(aa.kind == ACT_MARKET)
         {
            pendAfter[aa.side > 0 ? 0 : 1] = false;
            sideAfter = aa.side;
         }
         else if(aa.kind == ACT_CLOSE)
         {
            if(sideAfter == aa.side) sideAfter = 0;
         }
      }
      vExitLinked[0] = pendAfter[0] || (sideAfter > 0);
      vExitLinked[1] = pendAfter[1] || (sideAfter < 0);
      if(pendAfter[0] && !(sideAfter > 0))
         vWaitingExit[0] = true;
      if(pendAfter[1] && !(sideAfter < 0))
         vWaitingExit[1] = true;
      if(sideAfter > 0)
         vWaitingExit[0] = false;
      if(sideAfter < 0)
         vWaitingExit[1] = false;
      if(vPos.side != 0)
      {
         int pidx = (vPos.side > 0) ? 0 : 1;
         if(vExitLinked[pidx])
         {
            if(!vPosExitLinked)
            {
               vPosExitLinked = true;
               vPos.peak = close;
            }
         }
         else
            vPosExitLinked = false;
      }
      if(vPos.side != 0)
         ApplyExitParamsToPos();
   }

   // 5) fail exit / time stop
   if(InpFailExit && (turnPredict || turnAtCross) && pos != 0)
   {
      int held = i - entryBar;
      if(held <= InpTurnHold && !IsNa(fast) && !IsNa(slow))
      {
         if(pos > 0 && fast <= slow)
            QueueAction(ACT_CLOSE, 1, 0.0, 0.0, "cross failed");
         if(pos < 0 && fast >= slow)
            QueueAction(ACT_CLOSE, -1, 0.0, 0.0, "cross failed");
      }
   }
   if(InpTimeStop > 0 && pos != 0 && (i - entryBar) >= InpTimeStop)
      QueueAction(ACT_CLOSE, (pos > 0 ? 1 : -1), 0.0, 0.0, "time stop");

   // 6) loss reversal
   if (vClosedCount > vLossRevSeen)
   {
      vLossRevSeen = vClosedCount;
      double lastPnL = vLastClosed.net;
      double lastSize = vLastClosed.sizeContracts;
      string lastExit = vLastClosed.exitComment;
      string lastEntry = vLastClosed.entryComment;
      bool wasRev = (StringFind(lastEntry, "loss-rev") >= 0) || (StringFind(lastEntry, "tiny-rev") >= 0);
      double movePts = MathAbs(vLastClosed.exitPrice - vLastClosed.entryPrice) / _Point;
      bool tinyWin = InpLossRevTiny && lastPnL >= 0 && movePts <= InpLossRevTinyPts;
      bool wasLoss = (lastPnL < 0) || tinyWin;
      if(!wasLoss || !wasRev)
         vLossRevChain = 0;
      bool exitCounts = (InpLossRevWhat == RW_ANY) || (lastExit == "SL") || (lastExit == "trail");
      string revTag = tinyWin ? "tiny-rev" : "loss-rev";
      bool chainOK = (InpLossRevMax <= 0) || (vLossRevChain < InpLossRevMax);
      bool flatNow = (pos == 0) && !(longSig || shortSig);
      if(InpLossRevOn && wasLoss && exitCounts && chainOK && flatNow)
      {
         double q = CalcQty(equity, slTk, close);
         if(lastSize > 0 && canShort && q > 0)
         {
            QueueAction(ACT_MARKET, -1, q, 0.0, "S " + revTag);
            vLossRevChain++;
            vNLossRev++;
            if(tinyWin) vNTinyRev++;
         }
         else if(lastSize < 0 && canLong && q > 0)
         {
            QueueAction(ACT_MARKET, 1, q, 0.0, "L " + revTag);
            vLossRevChain++;
            vNLossRev++;
            if(tinyWin) vNTinyRev++;
         }
      }
   }

   // ---- diagnostics (values at script time, before this bar's orders) ----
   if(logIt)
   {
      double netProfit = vRealizedNet - ((vPos.side != 0) ? vPos.entryComm : 0.0);
      LogBar(i, botOK, topOK, botTurn, topTurn, botTick, topTick, contUp, contDn,
              crossUpNow, crossDnNow, armL, armS, longSig, shortSig, enteredThisBar,
              CalcQty(equity, slTk, close), pos, equity, netProfit);
   }
}

//====================================================================
// Warm-up / init
//====================================================================
void DoWarmup()
{
   if(InpWarmupBars <= 0)
      return;
   MqlRates rates[];
   int want = InpWarmupBars;
   int got = CopyRates(_Symbol, _Period, 1, want, rates);
   if(got <= 0)
      return;
   for(int k = 0; k < got; k++)
   {
      AppendBar(rates[k]);
      VWalkBar(k);
      RunScript(k, false);
      VRunActions(k);
      vLossRevSeen = vClosedCount;
   }
   m_lastProcessedBarTime = rates[got - 1].time;
}

int OnInit()
{
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpDeviationPts);
   trade.SetTypeFillingBySymbol(_Symbol);
   trade.LogLevel(LOG_LEVEL_ERRORS);

   RmaInit(g_rmaRsiUp, InpRsiLen);
   RmaInit(g_rmaRsiDn, InpRsiLen);
   RmaInit(g_rmaAtr, InpAtrLen);
   RmaInit(g_rmaExAtr, InpExAtrLen);
   for(int k = 0; k < 2; k++)
   {
      g_contSt[k] = 0;
      g_contBigAt[k] = -10000;
      g_contFlipAt[k] = -10000;
      g_contOddCnt[k] = 0;
      g_contLastSig[k] = -10000;
      vPend[k].has = false;
      vPend[k].price = 0.0;
      vPend[k].qty = 0.0;
      vPend[k].reserved = 0.0;
      vPend[k].comment = "";
      vExitLinked[k] = false;
      vWaitingExit[k] = false;
   }
   vPos.side = 0;
   vPos.qty = 0.0;
   vPos.entry = 0.0;
   vPos.entryBar = -1;
   vPos.comment = "";
   vPos.entryComm = 0.0;
   vPos.sl = 0.0;
   vPos.tp = 0.0;
   vPos.trailAct = 0.0;
   vPos.trailOff = 0.0;
   vPos.trailActive = false;
   vPos.peak = 0.0;
   vPos.trailStop = 0.0;
   vCash = InpInitialCapital;
   vMaxEquity = InpInitialCapital;
   vMinEquity = InpInitialCapital;
   if(InpStartTime != "")
      m_startTime = StringToTime(InpStartTime);
   EnsureLogOpen();
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   Comment("");
   if(g_log != INVALID_HANDLE)
   {
      // summary
      int wins = 0, losses = 0;
      double gp = 0.0, gl = 0.0, peak = 0.0, dd = 0.0, run = 0.0;
      for(int k = 0; k < vClosedCount; k++)
      {
         double p = vClosed[k].net;
         if(p > 0) { wins++; gp += p; } else { losses++; gl += -p; }
         run += p;
         if(run > peak) peak = run;
         if(peak - run > dd) dd = peak - run;
      }
      string line = "SUMMARY,trades=" + IntegerToString(vClosedCount) + ",wins=" + IntegerToString(wins) +
         ",losses=" + IntegerToString(losses) + ",net=" + StrNum(vRealizedNet, 2) +
         ",grossProfit=" + StrNum(gp, 2) + ",grossLoss=" + StrNum(gl, 2) +
         ",profitFactor=" + StrNum(gl > 0 ? gp / gl : 0.0, 4) +
         ",maxDD=" + StrNum(dd, 2) + ",finalCash=" + StrNum(vCash, 2) +
         ",nLossRev=" + IntegerToString(vNLossRev) + ",nTinyRev=" + IntegerToString(vNTinyRev);
      LogLine(line);
      FileClose(g_log);
      g_log = INVALID_HANDLE;
   }
}

void OnTick()
{
   if(!m_initialized)
   {
      DoWarmup();
      m_initialized = true;
      m_lastBarTime = iTime(_Symbol, _Period, 0);
   }

   datetime curBar = iTime(_Symbol, _Period, 0);
   if(curBar == 0)
      return;
   if(curBar != m_lastBarTime)
   {
      MqlRates r[];
      if(CopyRates(_Symbol, _Period, 1, 1, r) == 1)
      {
         if(r[0].time > m_lastProcessedBarTime)
         {
            m_lastProcessedBarTime = r[0].time;
            if(m_startTime == 0 || r[0].time >= m_startTime)
            {
               int bar = g_n;
               AppendBar(r[0]);
               VWalkBar(bar);
               RunScript(bar, true);
               VRunActions(bar);
               MirrorToMT5();
            }
         }
      }
      m_lastBarTime = curBar;
   }

   if(InpShowStatus && !MQLInfoInteger(MQL_TESTER))
   {
      Comment("XPW SM v0.9.1  mode=", SigModeText(), "  virtual pos=", DoubleToString(VirtualPosition(), 3),
              "  closed=", vClosedCount, "  net=", DoubleToString(vRealizedNet, 2));
   }
}
