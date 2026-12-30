//+------------------------------------------------------------------+
//|  XPW_SM91_RealTick.mq5                                           |
//|  XPW Shape Map v0.9.1 signals, traded on real ticks              |
//|                                                                  |
//|  The signals are the same code as XPW_SM91_Strategy.mq5 v1.10.   |
//|  The TradingView broker model is gone:                           |
//|   - entries, exits, trailing and profit use the account's own    |
//|     bid / ask, fills, commission and swap                        |
//|   - every order carries a stop loss at the broker                |
//|   - size comes from the real equity and the symbol's tick value  |
//|   - open trades are picked up again after a restart              |
//|   - trades whose costs are too large for their stop are skipped  |
//|  Use one chart per symbol, or give each chart its own InpMagic.  |
//|  Test with "Every tick based on real ticks".                     |
//+------------------------------------------------------------------+
#property copyright "XPW Shape Map v0.9.1 Strategy - MT5 EA, real tick execution"
#property version   "2.10"
#property description "XPW Shape Map v0.9.1 signals with real order execution. Not proven profitable: see the README."

#include <Trade/Trade.mqh>

//====================================================================
// Enums
//====================================================================
enum ENUM_SIG_MODE
{
   SIG_SQUARE = 0,   // BOT/TOP square
   SIG_TURN   = 1,   // Turn up/down
   SIG_TICK   = 2,   // BOT/TOP tick
   SIG_CONT   = 3,   // CONT up/down
   SIG_IMPULSE = 4   // Impulse candle (large body, follow it)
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
input ENUM_EXIT_UNIT   InpExitUnit      = EU_ATR;       // SL / TP / trail unit
input double            InpSlPts         = 7000;           // Stop loss, pts (Points mode)
input double            InpTpPts         = 50000;          // Take profit, pts (Points mode)
input int               InpExAtrLen      = 14;             // ATR length (ATR mode)
input double            InpSlAtrM        = 3.0;            // Stop loss, ATR mult (ATR mode)
input double            InpTpR           = 5.0;            // Take profit, R multiple of SL (ATR mode)
input bool              InpTrailOn       = true;           // Trailing stop
input double            InpTrActPts      = 1000;           // Trail activation, pts of profit (Points mode)
input double            InpTrDisPts      = 100;            // Trail distance, pts (Points mode)
input double            InpTrActAtr      = 3.0;            // Trail activation, ATR mult (ATR mode)
input double            InpTrDisAtr      = 3.0;            // Trail distance, ATR mult (ATR mode)
input int               InpTimeStop      = 0;              // Time stop, bars (0 = off)

input group "S3. Sizing"
input ENUM_QTY_MODE    InpQtyMode       = QM_RISK;        // Quantity
input double            InpQtyFixed      = 10;             // Fixed quantity (contracts = oz, 100 = 1 lot)
input double            InpRiskPct       = 0.25;            // Risk % of equity per trade (Risk mode)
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

input group "IMPULSE candle (signal 4)"
input double            InpImpBody       = 2.0;            // Min candle body, multiple of the ATR one candle earlier
input bool              InpImpTrend      = false;          // Only trade on the side of the average below
input int               InpImpSmaLen     = 200;            // Length of that average (closes)

input group "EA: execution"
input long              InpMagic         = 20261228;      // Magic number (one per chart)
input int               InpDeviationPts  = 500;          // Max slippage, points
input int               InpWarmupBars    = 500;          // Bars of history read before trading starts
input bool              InpAllowTrading  = true;         // Allow new trades
input double            InpCommissionPct = 0.01;         // Commission % per side, used to estimate costs
input double            InpMaxCostPct    = 15.0;         // Skip a trade if spread + commission exceed this % of the stop (0 = off)
input double            InpMaxSpreadPts  = 0;            // Skip a trade if the spread is wider, pts (0 = off)
input double            InpTrailCostMult = 1.0;          // Trail starts only once it locks in this many times the costs (0 = off)
input bool              InpWriteLog      = true;         // Write trades to Common folder
input bool              InpLogBars       = false;        // Write per-bar diagnostic log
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

struct SPos                  // the open position of this EA, as the broker reports it
{
   int      side;            // 0 flat, +1 long, -1 short
   double   lots;
   double   entry;
   int      entryBar;
   string   comment;
   long     id;
   ulong    ticket;
   double   sl;
   double   tp;
   double   trailAct;
   double   trailOff;
   bool     trailActive;
   double   peak;
};

struct SPend                 // a stop entry the EA is watching
{
   bool     has;
   bool     retry;
   double   price;
   string   comment;
};

struct SClosed
{
   int      side;
   int      entryBar;
   double   entryPrice;
   double   exitPrice;
   double   net;
   string   entryComment;
   string   exitComment;
};

struct SAction
{
   ENUM_ACT_KIND kind;
   int            side;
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

// --- account state ---
SPos     vPos;
SPend    vPend[2];           // 0 = long, 1 = short
SClosed  vLastClosed;
SAction  vActions[];
int      vNActions = 0;
int      vClosedCount = 0;
int      vLossRevSeen = 0;
int      vLossRevChain = 0;
int      vNLossRev = 0;
int      vNTinyRev = 0;
double   vRealizedNet = 0.0;
int      m_wins = 0;
int      m_skips = 0;
double   m_gp = 0.0;
double   m_gl = 0.0;
ulong    m_retryAt = 0;
ulong    m_waitUntil = 0;
ulong    m_goneSince = 0;
ulong    m_nextModify = 0;
int      m_newEntryBar = -1;
string   m_newComment = "";
string   m_closeWhy = "";
string   m_closeLater = "";

// --- run state ---
bool     m_initialized = false;
datetime m_lastBarTime = 0;
datetime m_lastProcessedBarTime = 0;
int      g_log = INVALID_HANDLE;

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
      case SIG_IMPULSE: return "Impulse";
   }
   return "sig";
}

int VirtualPosition()
{
   return vPos.side;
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

void LogEvent(string ev, int side, double price, double lots, string comment, double pnl)
{
   LogLine(TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS) + "," + ev + "," + SideText(side) + "," +
           StrNum(price, _Digits) + "," + StrNum(lots, 4) + "," + comment + "," + StrNum(pnl, 2) + "," +
           StrNum(AccountInfoDouble(ACCOUNT_EQUITY), 2));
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
   string name = "XPW_SM91_RT_" + _Symbol + "_" + PeriodToString(_Period) + (InpLogTag != "" ? "_" + InpLogTag : "") + ".csv";
   int flags = FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ;
   if(MQLInfoInteger(MQL_TESTER))
      flags = FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON;
   g_log = FileOpen(name, flags);
   if(g_log == INVALID_HANDLE)
      return;
   FileSeek(g_log, 0, SEEK_END);          // live: keep the old lines
   LogLine("time,event,side,price,lots,comment,net,equity");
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
// Real account layer: every price, fill and profit below comes from the broker
//====================================================================
ulong NowMs() { return GetTickCount64(); }

string GvName(string what)
{
   return "XPW91_" + _Symbol + "_" + IntegerToString(InpMagic) + "_" + what;
}

double GvGet(string what, double def)
{
   string n = GvName(what);
   return GlobalVariableCheck(n) ? GlobalVariableGet(n) : def;
}

void GvSet(string what, double v)
{
   GlobalVariableSet(GvName(what), v);
}

double NormPrice(double p)
{
   double ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(ts <= 0) ts = _Point;
   return NormalizeDouble(MathRound(p / ts) * ts, _Digits);
}

// Smallest distance the broker accepts between the price and a stop
double MinStopDist()
{
   double lv = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL);
   double fr = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_FREEZE_LEVEL);
   return (MathMax(lv, fr) + 1.0) * _Point;
}

// Cost of one round trip in price units: spread now + commission both ways
double RoundTripCost(double ask, double bid)
{
   return (ask - bid) + 2.0 * bid * InpCommissionPct / 100.0;
}

// SL, TP and trail distances in price units, from the ATR known at closed bar idx
bool ExitDistances(int idx, double &slD, double &tpD, double &actD, double &offD)
{
   slD = 0.0; tpD = 0.0; actD = 0.0; offD = 0.0;
   if(InpExitUnit == EU_POINTS)
   {
      slD = InpSlPts * _Point;
      tpD = InpTpPts * _Point;
      actD = InpTrActPts * _Point;
      offD = InpTrDisPts * _Point;
   }
   else
   {
      if(idx < 0 || idx >= g_n || IsNa(g_exAtr[idx]))
         return false;
      double a = g_exAtr[idx];
      slD = InpSlAtrM * a;
      tpD = InpTpR * slD;
      actD = InpTrActAtr * a;
      offD = InpTrDisAtr * a;
   }
   return (slD > 0.0);
}

// Lots so that a stop-out loses InpRiskPct of the real account equity (spread included)
double LotsFor(int side, double price, double slD, double spread)
{
   double vstep = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double csize = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE);
   if(vstep <= 0 || csize <= 0)
      return 0.0;
   ENUM_ORDER_TYPE ot = (side > 0) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   double lots = InpQtyFixed / csize;
   if(InpQtyMode == QM_RISK)
   {
      double loss = 0.0;
      double worst = (side > 0) ? price - slD - spread : price + slD + spread;
      if(!OrderCalcProfit(ot, _Symbol, 1.0, price, worst, loss) || loss >= 0.0)
         return 0.0;
      lots = AccountInfoDouble(ACCOUNT_EQUITY) * InpRiskPct / 100.0 / (-loss);
   }
   lots = MathMin(lots, InpQtyMax / csize);
   if(InpMgnCap)
   {
      double m1 = 0.0;
      if(OrderCalcMargin(ot, _Symbol, 1.0, price, m1) && m1 > 0.0)
         lots = MathMin(lots, 0.95 * AccountInfoDouble(ACCOUNT_MARGIN_FREE) / m1);
   }
   if(vmax > 0)
      lots = MathMin(lots, vmax);
   lots = MathFloor(lots / vstep + 1e-9) * vstep;
   if(lots < vmin - 1e-12)
      return 0.0;                         // never rounded up: that would exceed the risk
   return NormalizeDouble(lots, 8);
}

bool SelectMine(ulong &ticket)
{
   for(int k = PositionsTotal() - 1; k >= 0; k--)
   {
      ulong tk = PositionGetTicket(k);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      ticket = tk;
      return true;                        // the position stays selected
   }
   ticket = 0;
   return false;
}

int BarOfTime(datetime t)
{
   for(int k = g_n - 1; k >= 0; k--)
      if(g_rates[k].time <= t)
         return (k == g_n - 1 && t >= g_rates[k].time + PeriodSeconds(_Period)) ? g_n : k;
   return 0;
}

void ClearPos()
{
   vPos.side = 0;
   vPos.lots = 0.0;
   vPos.entry = 0.0;
   vPos.entryBar = -1;
   vPos.comment = "";
   vPos.id = 0;
   vPos.ticket = 0;
   vPos.sl = 0.0;
   vPos.tp = 0.0;
   vPos.trailAct = 0.0;
   vPos.trailOff = 0.0;
   vPos.trailActive = false;
   vPos.peak = 0.0;
}

// Read the result of a finished position from the account history
bool BookClosed()
{
   if(!HistorySelectByPosition(vPos.id))
      return false;
   double net = 0.0, vol = 0.0, val = 0.0;
   long reason = -1;
   int total = HistoryDealsTotal();
   for(int k = 0; k < total; k++)
   {
      ulong d = HistoryDealGetTicket(k);
      if(d == 0) continue;
      net += HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_COMMISSION) + HistoryDealGetDouble(d, DEAL_SWAP);
      if(HistoryDealGetInteger(d, DEAL_ENTRY) != DEAL_ENTRY_IN)
      {
         double v = HistoryDealGetDouble(d, DEAL_VOLUME);
         vol += v;
         val += v * HistoryDealGetDouble(d, DEAL_PRICE);
         reason = HistoryDealGetInteger(d, DEAL_REASON);
      }
   }
   if(vol < vPos.lots - 1e-9)
      return false;                       // closing deal not in the history yet
   string why = m_closeWhy;
   if(reason == DEAL_REASON_SL) why = vPos.trailActive ? "trail" : "SL";
   else if(reason == DEAL_REASON_TP) why = "TP";
   if(why == "") why = "closed outside the EA";
   vLastClosed.entryBar = vPos.entryBar;
   vLastClosed.entryPrice = vPos.entry;
   vLastClosed.exitPrice = val / vol;
   vLastClosed.side = vPos.side;
   vLastClosed.net = net;
   vLastClosed.entryComment = vPos.comment;
   vLastClosed.exitComment = why;
   vClosedCount++;
   vRealizedNet += net;
   if(net > 0) { m_wins++; m_gp += net; } else m_gl -= net;
   LogEvent("EXIT", vPos.side, vLastClosed.exitPrice, vPos.lots, why, net);
   return true;
}

// Bring vPos in line with the account
void SyncPosition()
{
   ulong tk = 0;
   bool has = SelectMine(tk);
   if(vPos.side != 0)
   {
      if(has && (long)PositionGetInteger(POSITION_IDENTIFIER) == vPos.id)
      {
         vPos.lots = PositionGetDouble(POSITION_VOLUME);
         vPos.sl = PositionGetDouble(POSITION_SL);
         vPos.tp = PositionGetDouble(POSITION_TP);
         return;
      }
      if(!BookClosed())
      {
         if(m_goneSince == 0) m_goneSince = NowMs();
         if(NowMs() - m_goneSince < 5000)
            return;                       // wait for the history, no new orders meanwhile
         LogEvent("WARN", vPos.side, 0.0, vPos.lots, "closing deal not found in history", 0.0);
      }
      m_goneSince = 0;
      m_closeWhy = "";
      ClearPos();
   }
   if(!has)
      return;
   m_waitUntil = 0;
   vPos.side = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
   vPos.lots = PositionGetDouble(POSITION_VOLUME);
   vPos.entry = PositionGetDouble(POSITION_PRICE_OPEN);
   vPos.id = (long)PositionGetInteger(POSITION_IDENTIFIER);
   vPos.ticket = tk;
   vPos.sl = PositionGetDouble(POSITION_SL);
   vPos.tp = PositionGetDouble(POSITION_TP);
   vPos.comment = PositionGetString(POSITION_COMMENT);
   vPos.trailActive = false;
   vPos.peak = vPos.entry;
   int ref = g_n - 1;                     // the closed bar whose ATR sets the exits
   if(m_newEntryBar >= 0)
   {
      vPos.entryBar = m_newEntryBar;      // opened by this run
      vPos.comment = m_newComment;
      m_newEntryBar = -1;
   }
   else
   {
      vPos.entryBar = BarOfTime((datetime)PositionGetInteger(POSITION_TIME));   // found after a restart
      ref = (int)MathMin(vPos.entryBar - 1, g_n - 1);
      if((long)GvGet("id", 0) == vPos.id)
         vPos.peak = GvGet("peak", vPos.entry);
      LogEvent("RESUME", vPos.side, vPos.entry, vPos.lots, vPos.comment, 0.0);
   }
   double slD, tpD, actD, offD;
   if(ExitDistances(ref, slD, tpD, actD, offD))
   {
      vPos.trailAct = actD;
      vPos.trailOff = offD;
   }
   GvSet("id", (double)vPos.id);
   GvSet("peak", vPos.peak);
}

bool SendOk(bool sent)
{
   uint rc = trade.ResultRetcode();
   return sent && (rc == TRADE_RETCODE_DONE || rc == TRADE_RETCODE_DONE_PARTIAL || rc == TRADE_RETCODE_PLACED);
}

void Failed(string what, int side, double lots)
{
   m_retryAt = NowMs() + 3000;            // do not flood the broker
   LogEvent("ERROR", side, 0.0, lots, what + " rc=" + IntegerToString((long)trade.ResultRetcode()), 0.0);
}

bool CloseReal(string why)
{
   if(vPos.side == 0)
      return true;
   if(NowMs() < m_retryAt || m_goneSince != 0)
      return false;
   m_closeWhy = why;
   if(!SendOk(trade.PositionClose(vPos.ticket, (ulong)InpDeviationPts)))
   {
      Failed("close (" + why + ")", vPos.side, vPos.lots);
      return false;
   }
   SyncPosition();
   return (vPos.side == 0);
}

// Open a position at market with its stop loss and target attached. Reverses if needed.
bool Enter(int side, string comment, int entryBar)
{
   if(vPos.side == side)
      return true;
   if(!InpAllowTrading || NowMs() < m_retryAt || NowMs() < m_waitUntil)
      return false;
   MqlTick t;
   if(!SymbolInfoTick(_Symbol, t) || t.bid <= 0 || t.ask <= 0)
      return false;
   double slD, tpD, actD, offD;
   if(!ExitDistances(g_n - 1, slD, tpD, actD, offD))
      return false;
   double cost = RoundTripCost(t.ask, t.bid);
   bool tooDear = (InpMaxCostPct > 0 && cost > slD * InpMaxCostPct / 100.0) ||
                  (InpMaxSpreadPts > 0 && t.ask - t.bid > InpMaxSpreadPts * _Point);
   double price = (side > 0) ? t.ask : t.bid;
   double lots = tooDear ? 0.0 : LotsFor(side, price, slD, t.ask - t.bid);
   // the opposite trade is closed on this signal even if the new one is refused
   if(vPos.side != 0 && !CloseReal(comment))
      return false;
   if(tooDear || lots <= 0.0)
   {
      m_skips++;
      LogEvent("SKIP", side, price, lots, tooDear ? "costs " + DoubleToString(cost, _Digits) + " too high for a stop of " + DoubleToString(slD, _Digits)
                                                  : "size below the minimum lot or no free margin", 0.0);
      return true;                        // decision made, do not try again on every tick
   }
   if(!SymbolInfoTick(_Symbol, t))
      return false;
   price = (side > 0) ? t.ask : t.bid;
   double md = MinStopDist() + (t.ask - t.bid);
   slD = MathMax(slD, md);
   double sl = NormPrice(price - side * slD);
   double tp = (tpD > 0) ? NormPrice(price + side * MathMax(tpD, md)) : 0.0;
   m_newEntryBar = entryBar;
   m_newComment = comment;
   bool ok = (side > 0) ? trade.Buy(lots, _Symbol, 0.0, sl, tp, comment) : trade.Sell(lots, _Symbol, 0.0, sl, tp, comment);
   if(!SendOk(ok))
   {
      m_newEntryBar = -1;
      Failed("open " + comment, side, lots);
      return false;
   }
   m_waitUntil = NowMs() + 5000;          // no second order while the account updates
   SyncPosition();
   LogEvent("ENTRY", side, vPos.side != 0 ? vPos.entry : price, lots, comment, 0.0);
   return true;
}

// Runs on every tick
void ManagePosition(const MqlTick &t)
{
   if(vPos.side == 0)
      return;
   double px = (vPos.side > 0) ? t.bid : t.ask;      // the price this position can be closed at
   double slD, tpD, actD, offD;
   if(vPos.sl <= 0 && NowMs() >= m_retryAt)          // a position must never be without a stop
   {
      if(ExitDistances((int)MathMin(vPos.entryBar, g_n - 1), slD, tpD, actD, offD))
      {
         double want = NormPrice(vPos.entry - vPos.side * slD);
         if(vPos.side * (px - want) <= MinStopDist()) { CloseReal("SL"); return; }
         if(SendOk(trade.PositionModify(vPos.ticket, want, vPos.tp))) vPos.sl = want;
         else Failed("set missing stop", vPos.side, vPos.lots);
      }
   }
   if(!InpTrailOn || vPos.trailOff <= 0)
      return;
   if(vPos.side * (px - vPos.peak) > 0)
   {
      vPos.peak = px;
      GvSet("peak", px);
   }
   double off = MathMax(vPos.trailOff, MinStopDist());
   double act = vPos.trailAct;
   if(InpTrailCostMult > 0)                          // do not lock in less than the costs
      act = MathMax(act, off + InpTrailCostMult * RoundTripCost(t.ask, t.bid));
   if(!vPos.trailActive && vPos.side * (vPos.peak - vPos.entry) < act)
      return;
   vPos.trailActive = true;
   double stop = NormPrice(vPos.peak - vPos.side * off);
   if(vPos.side * (px - stop) <= 0)
   {
      CloseReal("trail");
      return;
   }
   // keep the broker's own stop close behind, so it also works when MT5 is off
   if(vPos.side * (px - stop) < MinStopDist() || NowMs() < m_nextModify || NowMs() < m_retryAt)
      return;
   bool better = (vPos.sl <= 0) || (vPos.side * (stop - vPos.sl) >= MathMax(off * 0.1, _Point));
   if(!better)
      return;
   m_nextModify = NowMs() + 1000;
   if(SendOk(trade.PositionModify(vPos.ticket, stop, vPos.tp)))
      vPos.sl = stop;
   else
      Failed("move trailing stop", vPos.side, vPos.lots);
}

// Watch the waiting stop entries on every tick. The chart price is the bid.
void CheckArmed(const MqlTick &t)
{
   for(int k = 0; k < 2; k++)
   {
      if(!vPend[k].has)
         continue;
      int side = (k == 0) ? 1 : -1;
      if(side * (t.bid - vPend[k].price) < 0)
         continue;
      if(Enter(side, vPend[k].comment, g_n))
         vPend[k].has = false;
   }
}

void QueueAction(ENUM_ACT_KIND kind, int side, double qty, double price, string comment)
{
   ArrayResize(vActions, vNActions + 1);
   vActions[vNActions].kind = kind;
   vActions[vNActions].side = side;
   vActions[vNActions].price = price;
   vActions[vNActions].comment = comment;
   vNActions++;
}

void RunActions(bool fresh)
{
   for(int k = 0; k < vNActions; k++)
   {
      SAction a = vActions[k];
      int idx = (a.side > 0) ? 0 : 1;
      if(a.kind == ACT_CANCEL)
         vPend[idx].has = false;
      else if(a.kind == ACT_CLOSE)
      {
         if(vPos.side != 0 && vPos.side == a.side && !CloseReal(a.comment))
            m_closeLater = a.comment;
      }
      else if(a.kind == ACT_STOP)
      {
         vPend[idx].has = fresh;
         vPend[idx].retry = false;
         vPend[idx].price = a.price;
         vPend[idx].comment = a.comment;
      }
      else if(a.kind == ACT_MARKET && fresh)
      {
         // a refused order is tried again by CheckArmed until the next bar
         vPend[idx].has = !Enter(a.side, a.comment, g_n - 1);
         vPend[idx].retry = true;
         vPend[idx].price = (a.side > 0) ? 0.0 : DBL_MAX;
         vPend[idx].comment = a.comment;
      }
   }
   vNActions = 0;
}

double CalcQty(double equity, double slTk, double close)
{
   return IsNa(slTk) ? 0.0 : 1.0;         // the real size is worked out when the order is sent
}

//====================================================================
// Pine script logic for one confirmed bar
//====================================================================
// Impulse: the body of closed bar i is larger than InpImpBody x the ATR known before that bar opened.
void ImpulseSignal(int i, bool &up, bool &dn)
{
   up = false;
   dn = false;
   if(i < 1 || IsNa(g_atr[i - 1]) || g_atr[i - 1] <= 0)
      return;
   double body = g_rates[i].close - g_rates[i].open;
   double need = InpImpBody * g_atr[i - 1];
   up = (body > need);
   dn = (-body > need);
   if(!InpImpTrend || (!up && !dn))
      return;
   if(InpImpSmaLen < 1 || i + 1 < InpImpSmaLen)
   {
      up = false;
      dn = false;
      return;
   }
   double sum = 0.0;
   for(int k = i - InpImpSmaLen + 1; k <= i; k++)
      sum += g_rates[k].close;
   double avg = sum / InpImpSmaLen;
   up = up && g_rates[i].close > avg;
   dn = dn && g_rates[i].close < avg;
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
   else if(InpSigMode == SIG_IMPULSE)
      ImpulseSignal(i, longSig, shortSig);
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
   int pos = VirtualPosition();
   int entryBar = (vPos.side != 0) ? vPos.entryBar : -1;
   int eOff = (vPos.side != 0) ? (int)MathMin((double)(i - entryBar), 499.0) : 0;
   if(eOff < 0) eOff = 0;
   double atrE = (i - eOff >= 0) ? g_exAtr[i - eOff] : EMPTY_VALUE;
   double slTk = EMPTY_VALUE;
   if(InpExitUnit == EU_POINTS)
   {
      slTk = InpSlPts;
   }
   else if(!IsNa(atrE))
   {
      slTk = InpSlAtrM * atrE / _Point;
   }
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);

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
      int lastSize = vLastClosed.side;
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
      double netProfit = vRealizedNet;
      LogBar(i, botOK, topOK, botTurn, topTurn, botTick, topTick, contUp, contDn,
              crossUpNow, crossDnNow, armL, armS, longSig, shortSig, enteredThisBar,
              CalcQty(equity, slTk, close), pos, equity, netProfit);
   }
}

//====================================================================
// Start, bars and ticks
//====================================================================
void DropRetries()
{
   for(int k = 0; k < 2; k++)
      if(vPend[k].retry)
         vPend[k].has = false;
}

// Read history so that RSI, ATR and the pattern states are settled. No orders.
bool DoWarmup()
{
   MqlRates rates[];
   int need = MathMax(InpRsiLen, MathMax(InpAtrLen, InpExAtrLen)) + InpSlowLen + InpAreaLook + 5;
   if(InpSigMode == SIG_IMPULSE && InpImpTrend)
      need = MathMax(need, InpImpSmaLen + 5);
   int got = CopyRates(_Symbol, _Period, 1, MathMax(InpWarmupBars, need), rates);
   if(got < need)
      return false;                       // history still loading
   for(int k = 0; k < got; k++)
   {
      AppendBar(rates[k]);
      RunScript(k, false);
      vNActions = 0;
   }
   g_contStopDir = 0;
   m_lastProcessedBarTime = rates[got - 1].time;
   m_lastBarTime = iTime(_Symbol, _Period, 0);
   return true;
}

void ProcessNewBars()
{
   datetime curBar = iTime(_Symbol, _Period, 0);
   if(curBar == 0 || curBar == m_lastBarTime)
      return;
   int missed = iBarShift(_Symbol, _Period, m_lastProcessedBarTime) - 1;
   if(missed <= 0)
      return;
   MqlRates r[];
   int got = CopyRates(_Symbol, _Period, 1, missed, r);
   if(got != missed)
      return;                             // try again on the next tick
   // after a lost connection old signals must not open trades late
   bool fresh = (TimeCurrent() - curBar <= (long)MathMax(60, PeriodSeconds(_Period) / 10));
   for(int k = 0; k < got; k++)
   {
      bool last = (k == got - 1);
      int chain = vLossRevChain;
      DropRetries();
      AppendBar(r[k]);
      RunScript(g_n - 1, last);
      m_lastProcessedBarTime = r[k].time;
      if(last)
      {
         m_lastBarTime = curBar;
         RunActions(fresh);
      }
      else
         vNActions = 0;
      if(vLossRevChain != chain)
         GvSet("chain", vLossRevChain);
   }
}

int OnInit()
{
   if(InpRsiLen < 1 || InpFastLen < 1 || InpSlowLen <= InpFastLen || InpAtrLen < 1 || InpExAtrLen < 1 || InpQtyMax <= 0 ||
      (InpExitUnit == EU_POINTS && InpSlPts <= 0) || (InpExitUnit == EU_ATR && InpSlAtrM <= 0))
   {
      Print("XPW: a length, the stop loss or the maximum quantity is not valid");
      return(INIT_PARAMETERS_INCORRECT);
   }
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpDeviationPts);
   trade.SetTypeFillingBySymbol(_Symbol);
   trade.LogLevel(LOG_LEVEL_ERRORS);

   g_n = 0;
   RmaInit(g_rmaRsiUp, InpRsiLen);
   RmaInit(g_rmaRsiDn, InpRsiLen);
   RmaInit(g_rmaAtr, InpAtrLen);
   RmaInit(g_rmaExAtr, InpExAtrLen);
   g_lastBotBar = -10000; g_lastTopBar = -10000;
   g_lastBotWedge = -10000; g_lastTopWedge = -10000;
   g_botArmed = false; g_topArmed = false;
   g_contStopDir = 0; g_contStopBar = -10000;
   g_nSigL = 0; g_nSigS = 0;
   for(int k = 0; k < 2; k++)
   {
      g_contSt[k] = 0;
      g_contBigAt[k] = -10000;
      g_contFlipAt[k] = -10000;
      g_contOddCnt[k] = 0;
      g_contLastSig[k] = -10000;
      vPend[k].has = false;
      vPend[k].retry = false;
      vPend[k].price = 0.0;
      vPend[k].comment = "";
   }
   ClearPos();
   vNActions = 0;
   vClosedCount = 0; vLossRevSeen = 0; vNLossRev = 0; vNTinyRev = 0;
   vRealizedNet = 0.0; m_wins = 0; m_skips = 0; m_gp = 0.0; m_gl = 0.0;
   m_retryAt = 0; m_waitUntil = 0; m_goneSince = 0; m_nextModify = 0;
   m_newEntryBar = -1; m_closeWhy = ""; m_closeLater = "";
   m_initialized = false;
   vLossRevChain = (int)GvGet("chain", 0);
   EnsureLogOpen();
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   Comment("");
   LogLine("SUMMARY,trades=" + IntegerToString(vClosedCount) + ",wins=" + IntegerToString(m_wins) +
           ",net=" + StrNum(vRealizedNet, 2) + ",profitFactor=" + StrNum(m_gl > 0 ? m_gp / m_gl : 0.0, 3) +
           ",skipped=" + IntegerToString(m_skips) + ",equity=" + StrNum(AccountInfoDouble(ACCOUNT_EQUITY), 2));
   if(g_log != INVALID_HANDLE)
   {
      FileClose(g_log);
      g_log = INVALID_HANDLE;
   }
}

void OnTick()
{
   MqlTick t;
   if(!SymbolInfoTick(_Symbol, t) || t.bid <= 0 || t.ask <= 0)
      return;
   if(!m_initialized)
   {
      if(!DoWarmup())
         return;
      m_initialized = true;
   }
   SyncPosition();
   if(m_goneSince != 0)
      return;                             // a trade has just closed, its result is not in yet
   ManagePosition(t);
   ProcessNewBars();
   if(m_closeLater != "" && (vPos.side == 0 || CloseReal(m_closeLater)))
      m_closeLater = "";
   CheckArmed(t);

   if(InpShowStatus && !MQLInfoInteger(MQL_TESTER))
      Comment("XPW SM v0.9.1 real tick  mode=", SigModeText(), "  position=", SideText(vPos.side), " ", DoubleToString(vPos.lots, 2),
              "  closed=", vClosedCount, "  net=", DoubleToString(vRealizedNet, 2), "  skipped=", m_skips);
}
