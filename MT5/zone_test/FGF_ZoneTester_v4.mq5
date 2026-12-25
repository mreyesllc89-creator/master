//+------------------------------------------------------------------+
//| FGF_ZoneTester_v4.mq5                                             |
//| Test tool for the Strategy Tester. It loads the compiled          |
//| FlashGold Direction Filter v1.2 indicator, reads its outputs on   |
//| every closed candle and trades the starts of its zones:           |
//|   buy at the open after the first candle of a BUY ZONE,           |
//|   sell at the open after the first candle of a SELL ZONE,         |
//|   stop = InpSlAtr x ATR, target = InpTpR x stop, both from the    |
//|   fill price, close at the open after InpMaxBars candles,         |
//|   one trade at a time (a zone start during a trade is skipped).   |
//| If the broker quotes gold before its trading session opens, every |
//| order waits for the first price inside the trading session.        |
//| Read the lines marked WARNING at the end of the test's Journal.   |
//| It is not a trading robot. It refuses to start outside the        |
//| Strategy Tester, so it cannot place an order on a real account.   |
//+------------------------------------------------------------------+
#property version   "4.00"
#property tester_indicator "FGF\\FlashGold_Direction_Filter_v1_2.ex5"
#include <Trade\Trade.mqh>

input group "Filter (every other input stays at the indicator's default)"
input bool   InpAgainst=false;        // Allow trading against the signal
input group "Exit"
input double InpSlAtr=3.0;            // Stop loss, ATR multiples
input double InpTpR=2.0;              // Target, multiples of the stop (0 = none)
input int    InpMaxBars=100;          // Max candles in a trade (0 = off)
input int    InpAtrLen=14;            // ATR length
input bool   InpAtrWilder=true;       // ATR: true = Wilder (TradingView), false = MetaTrader iATR
input group "Size"
input double InpRiskPct=0.5;          // Risk per trade, % of equity
input group "Output (common Files folder)"
input string InpTag="run";            // Tag in the output file names
input bool   InpWriteBars=true;       // Write every closed candle with the indicator's outputs

#define IND_NAME "FGF\\FlashGold_Direction_Filter_v1_2"
#define NBUF 8

CTrade   trade;
int      hInd=INVALID_HANDLE,hAtr=INVALID_HANDLE;
datetime g_bar=0;            // open time of the candle whose open is being handled
bool     g_pending=false;    // the candle that just closed is still to be read
bool     g_hadPos=false;     // a trade was open when that candle closed
bool     g_posLast=false;    // a trade was open after the last tick handled (v2)
int      g_tries=0,g_lateBars=0,g_gaveUp=0,g_barsSeen=0,g_edges=0,g_entries=0,g_skips=0,g_tooSmall=0,g_refused=0,g_against=0,g_noFile=0,g_cut=0,g_closed=0;
datetime g_entryBar=0;       // open time of the entry candle of the open trade
bool     g_timeUp=false;     // the open trade has lasted InpMaxBars candles and is still to be closed
int      fBars=INVALID_HANDLE,fSig=INVALID_HANDLE;
double   g_prevBuy=EMPTY_VALUE,g_prevSell=EMPTY_VALUE;   // outputs of the candle before the closed one, as read live
datetime g_prevTime=0;

string F(const string what){ return "fgf_"+InpTag+"_"+what+".csv"; }

//--- output file in the common data folder; says so when it cannot be written
int Out(const string what,const int mode)
  {
   ResetLastError();
   int h=FileOpen(F(what),FILE_WRITE|FILE_ANSI|FILE_COMMON|mode,',');
   if(h==INVALID_HANDLE)
     {
      g_noFile++;
      Print("FGF tester WARNING: cannot write ",F(what)," (error ",GetLastError(),"). Is it open in another program?");
     }
   return h;
  }

//--- Is the broker's trading session open at this moment? A symbol without any session table counts as open.
bool TradingOpen(void)
  {
   datetime from,to;
   MqlDateTime d;
   TimeToStruct(TimeCurrent(),d);
   int now=d.hour*3600+d.min*60+d.sec;
   for(uint k=0; SymbolInfoSessionTrade(_Symbol,(ENUM_DAY_OF_WEEK)d.day_of_week,k,from,to); k++)
      if(now>=(int)from && now<(int)to)
         return true;
   for(int day=0; day<7; day++)
      if(SymbolInfoSessionTrade(_Symbol,(ENUM_DAY_OF_WEEK)day,0,from,to))
         return false;
   return true;
  }

int OnInit(void)
  {
   if(!MQLInfoInteger(MQL_TESTER))
     {
      Alert("FGF tester: this tool only runs in the Strategy Tester. It places no orders on a chart.");
      return INIT_FAILED;
     }
   // The indicator's inputs in declaration order. Each "input group" heading takes a slot of its own in
   // iCustom (a string), so the list starts with one for the group "Direction filter":
   // [group], fgfOn, fgfTf, fgfLvMode, fgfLast, fgfMinutes, fgfBars, fgfCheck, fgfBandAtr, fgfAgainst
   hInd=iCustom(_Symbol,_Period,IND_NAME,"",true,PERIOD_H1,0,0,60,1,0,0.25,InpAgainst);
   hAtr=iATR(_Symbol,_Period,InpAtrLen);
   if(hInd==INVALID_HANDLE || hAtr==INVALID_HANDLE)
     {
      Print("FGF tester: indicator not loaded, error ",GetLastError());
      return INIT_FAILED;
     }
   trade.SetExpertMagicNumber(120122);
   trade.SetDeviationInPoints(0);
   trade.SetTypeFillingBySymbol(_Symbol);
   trade.LogLevel(LOG_LEVEL_ERRORS);
   if(InpWriteBars)
     {
      fBars=Out("bars",FILE_CSV);
      if(fBars!=INVALID_HANDLE)
         FileWrite(fBars,"time","open","high","low","close","tick_volume","spread","active","buy_ok","sell_ok","level",
                   "signal","ended","zone","confirmed","atr_wilder","atr_mt5","in_trade","tries","read_at");
     }
   fSig=Out("signals",FILE_CSV);
   if(fSig!=INVALID_HANDLE)
      FileWrite(fSig,"signal_candle","decided_at","side","action","atr","ask","bid","stop_dist","lots","equity",
                "fill_price","sl","tp","position","note");
   PrintFormat("FGF tester start: %s %s, against=%d, SL %.2f ATR, TP %.2fR, max %d candles, ATR %s(%d), risk %.2f%%, bars H4=%d H2=%d H1=%d M1=%d, first H1 %s, digits %d, tick %.5f, tick value %.5f, contract %.2f, swap mode %d long %.2f short %.2f, margin mode %d",
               _Symbol,EnumToString((ENUM_TIMEFRAMES)_Period),InpAgainst,InpSlAtr,InpTpR,InpMaxBars,InpAtrWilder ? "Wilder" : "MT5",InpAtrLen,InpRiskPct,
               Bars(_Symbol,PERIOD_H4),Bars(_Symbol,PERIOD_H2),Bars(_Symbol,PERIOD_H1),Bars(_Symbol,PERIOD_M1),
               TimeToString((datetime)SeriesInfoInteger(_Symbol,PERIOD_H1,SERIES_FIRSTDATE)),
               (int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS),SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE),
               SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE),SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE),
               (int)SymbolInfoInteger(_Symbol,SYMBOL_SWAP_MODE),SymbolInfoDouble(_Symbol,SYMBOL_SWAP_LONG),
               SymbolInfoDouble(_Symbol,SYMBOL_SWAP_SHORT),(int)AccountInfoInteger(ACCOUNT_MARGIN_MODE));
   if(MathAbs(SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE)-0.01)>1e-9)
      PrintFormat("FGF tester NOTE: the price step of %s is %g, not 0.01. The indicator's input \"Spread pts\" counts price steps, so its levels and zones differ from the published test.",
                  _Symbol,SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE));
   return INIT_SUCCEEDED;
  }

//--- Wilder ATR of the closed candles (seeded with a simple average, as TradingView's ta.atr)
double AtrWilder(const MqlRates &r[],const int n,const int len)
  {
   if(n<len)
      return 0;
   double atr=0;
   for(int k=0; k<n; k++)
     {
      double tr=r[k].high-r[k].low;
      if(k>0)
         tr=MathMax(tr,MathMax(MathAbs(r[k].high-r[k-1].close),MathAbs(r[k].low-r[k-1].close)));
      if(k<len)
        {
         atr+=tr;
         if(k==len-1)
            atr/=len;
        }
      else
         atr=(atr*(len-1)+tr)/len;
     }
   return atr;
  }

string Val(const double v,const int q)
  {
   return v==EMPTY_VALUE ? "" : DoubleToString(v,q==3 ? 5 : 0);
  }

bool HavePosition(void)
  {
   for(int i=PositionsTotal()-1; i>=0; i--)
      if(PositionGetSymbol(i)==_Symbol)
         return true;
   return false;
  }

double g_equityBefore=0;       // equity when the entry was decided

void Note(const datetime candle,const string side,const string action,const double atr,const double ask,const double bid,
          const double dist,const double lots,const double fill,const double sl,const double tp,const ulong pos,const string note)
  {
   if(fSig==INVALID_HANDLE)
      return;
   FileWrite(fSig,TimeToString(candle,TIME_DATE|TIME_MINUTES),TimeToString(TimeCurrent(),TIME_DATE|TIME_SECONDS),side,action,
             DoubleToString(atr,5),DoubleToString(ask,_Digits),DoubleToString(bid,_Digits),DoubleToString(dist,5),
             DoubleToString(lots,2),DoubleToString(g_equityBefore,2),DoubleToString(fill,_Digits),
             DoubleToString(sl,_Digits),DoubleToString(tp,_Digits),(string)pos,note);
  }

void Enter(const bool buy,const datetime candle,const double atr)
  {
   double tick=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK),bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   string side=buy ? "buy" : "sell";
   g_equityBefore=AccountInfoDouble(ACCOUNT_EQUITY);
   double dist=MathRound(InpSlAtr*atr/tick)*tick;
   if(atr<=0 || dist<=0)
     {
      g_skips++;
      Note(candle,side,"skip_no_atr",atr,ask,bid,dist,0,0,0,0,0,"");
      return;
     }
   double perLot=dist/tick*SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE);
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   double lots=MathFloor(g_equityBefore*InpRiskPct/100.0/perLot/step+1e-9)*step;
   double most=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   bool cut=lots>most;                     // the symbol does not allow an order this large
   lots=MathMin(lots,most);
   if(lots<SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN))
     {
      g_skips++;
      if(g_tooSmall++==0)
         PrintFormat("FGF tester: zone start of %s skipped, the smallest order would risk more than %.2f%% of %.2f. Use a larger deposit.",
                     TimeToString(candle,TIME_DATE|TIME_MINUTES),InpRiskPct,g_equityBefore);
      Note(candle,side,"skip_size",atr,ask,bid,dist,lots,0,0,0,0,"");
      return;
     }
   double px=buy ? ask : bid;
   double sl=NormalizeDouble(buy ? px-dist : px+dist,_Digits);
   double tp=InpTpR>0 ? NormalizeDouble(buy ? px+dist*InpTpR : px-dist*InpTpR,_Digits) : 0;
   bool ok=buy ? trade.Buy(lots,_Symbol,0,sl,tp,"FGF zone start") : trade.Sell(lots,_Symbol,0,sl,tp,"FGF zone start");
   if(!ok || (trade.ResultRetcode()!=TRADE_RETCODE_DONE && trade.ResultRetcode()!=TRADE_RETCODE_PLACED))
     {
      g_skips++;
      g_refused++;
      Note(candle,side,"order_failed",atr,ask,bid,dist,lots,0,sl,tp,0,(string)trade.ResultRetcode()+" "+trade.ResultRetcodeDescription());
      return;
     }
   double fill=trade.ResultPrice();
   ulong pos=0;
   string note="";
   if(PositionSelect(_Symbol))
     {
      pos=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
      fill=PositionGetDouble(POSITION_PRICE_OPEN);
      if(MathAbs(fill-px)>tick/2)      // filled elsewhere: keep the distances measured from the fill
        {
         sl=NormalizeDouble(buy ? fill-dist : fill+dist,_Digits);
         tp=InpTpR>0 ? NormalizeDouble(buy ? fill+dist*InpTpR : fill-dist*InpTpR,_Digits) : 0;
         note=trade.PositionModify(_Symbol,sl,tp) ? "levels moved to the fill" : "levels NOT moved";
        }
     }
   g_entries++;
   if(cut)
      g_cut++;
   g_entryBar=g_bar;
   Note(candle,side,"enter",atr,ask,bid,dist,lots,fill,sl,tp,pos,note);
  }

//--- v2: "in a trade" is judged at the close of the signal candle, i.e. as things stood after the last tick of that
//    candle. v1 looked at the first tick of the next candle, after the tester had already executed a stop or target
//    on that same tick, and so could enter a zone start it should have skipped (it happened once, 2026.06.15).
void OnTick(void)
  {
   Work();
   g_posLast=HavePosition();
  }

void Work(void)
  {
   datetime t0=iTime(_Symbol,_Period,0);
   if(t0==0)
      return;
   if(t0!=g_bar)
     {
      if(g_pending)                        // the last candle was never read
        {
         if(g_tries==0)
            g_closed++;                    // trading was closed all the time
         else
            g_gaveUp++;                    // the indicator had no values
        }
      g_bar=t0;
      g_pending=true;
      g_tries=0;
      g_hadPos=g_posLast;
      g_timeUp=HavePosition() && InpMaxBars>0 && g_entryBar>0 && iBarShift(_Symbol,_Period,g_entryBar,true)>=InpMaxBars;
     }
   if((g_timeUp || g_pending) && !TradingOpen())
      return;                              // v4: a quote before the trading session opens; an order would be refused
   //--- time stop: the trade has lasted InpMaxBars candles, close at this open
   if(g_timeUp)
     {
      g_timeUp=false;
      if(HavePosition() && !trade.PositionClose(_Symbol))
        {
         g_refused++;
         Print("FGF tester: time stop close failed ",trade.ResultRetcode());
        }
     }
   if(!g_pending)
      return;

   //--- the candle that just closed (shift 1) and the one before it
   g_tries++;
   double v[NBUF][2];
   double tmp[2];
   datetime tm[2];
   int total=Bars(_Symbol,_Period);
   bool ready=total>=3 && BarsCalculated(hInd)>=total && CopyTime(_Symbol,_Period,1,2,tm)==2 && tm[1]<t0;
   for(int b=0; b<NBUF && ready; b++)
     {
      ready=CopyBuffer(hInd,b,1,2,tmp)==2;
      v[b][0]=tmp[0]; v[b][1]=tmp[1];
     }
   if(ready && v[0][1]==EMPTY_VALUE)
      ready=false;                         // the indicator is still loading its timeframes
   if(!ready)
     {
      if(g_tries==1)
         g_lateBars++;
      return;
     }
   g_pending=false;
   g_barsSeen++;

   MqlRates r[];
   int n=CopyRates(_Symbol,_Period,1,total-1,r);      // closed candles, oldest first
   double atrW=AtrWilder(r,n,InpAtrLen),atrM=0;
   if(CopyBuffer(hAtr,0,1,1,tmp)==1 && tmp[0]!=EMPTY_VALUE)
      atrM=tmp[0];
   if(fBars!=INVALID_HANDLE && n>0)
      FileWrite(fBars,TimeToString(r[n-1].time,TIME_DATE|TIME_MINUTES),DoubleToString(r[n-1].open,_Digits),DoubleToString(r[n-1].high,_Digits),
                DoubleToString(r[n-1].low,_Digits),DoubleToString(r[n-1].close,_Digits),(string)r[n-1].tick_volume,(string)r[n-1].spread,
                v[0][1]==EMPTY_VALUE ? "" : DoubleToString(v[0][1],0),DoubleToString(v[1][1],0),DoubleToString(v[2][1],0),
                v[3][1]==EMPTY_VALUE ? "" : DoubleToString(v[3][1],5),DoubleToString(v[4][1],0),DoubleToString(v[5][1],0),
                DoubleToString(v[6][1],0),DoubleToString(v[7][1],0),DoubleToString(atrW,5),DoubleToString(atrM,5),
                g_hadPos ? "1" : "0",(string)g_tries,TimeToString(TimeCurrent(),TIME_DATE|TIME_SECONDS));

   if(!InpAgainst && (v[1][1]==1 || v[2][1]==1) && v[7][1]!=1)
      g_against++;                         // cannot happen while the indicator runs with the switch off

   //--- zone start = allowed on the closed candle, not allowed on the candle before (both as read at their own close)
   bool known=g_prevTime==tm[0] && g_prevBuy!=EMPTY_VALUE;
   bool buyEdge=known && v[1][1]==1 && g_prevBuy!=1;
   bool sellEdge=known && v[2][1]==1 && g_prevSell!=1;
   g_prevBuy=v[1][1]; g_prevSell=v[2][1]; g_prevTime=tm[1];
   if(!buyEdge && !sellEdge)
      return;
   g_edges++;
   double atr=InpAtrWilder ? atrW : atrM;
   if(g_hadPos)
     {
      g_skips++;
      g_equityBefore=AccountInfoDouble(ACCOUNT_EQUITY);
      Note(tm[1],buyEdge ? "buy" : "sell","skip_in_trade",atr,SymbolInfoDouble(_Symbol,SYMBOL_ASK),SymbolInfoDouble(_Symbol,SYMBOL_BID),0,0,0,0,0,0,"");
      return;
     }
   Enter(buyEdge,tm[1],atr);
  }

//--- every deal of the test, then what the indicator says about the whole history at the end
double OnTester(void)
  {
   int h=Out("deals",FILE_CSV);
   int deals=0;
   if(h!=INVALID_HANDLE && HistorySelect(0,TimeCurrent()+86400))
     {
      FileWrite(h,"ticket","time","type","entry","reason","position","volume","price","sl","tp","profit","swap","commission","fee","comment");
      for(int i=0; i<HistoryDealsTotal(); i++)
        {
         ulong t=HistoryDealGetTicket(i);
         if(t==0)
            continue;
         deals++;
         FileWrite(h,(string)t,TimeToString((datetime)HistoryDealGetInteger(t,DEAL_TIME),TIME_DATE|TIME_SECONDS),
                   EnumToString((ENUM_DEAL_TYPE)HistoryDealGetInteger(t,DEAL_TYPE)),EnumToString((ENUM_DEAL_ENTRY)HistoryDealGetInteger(t,DEAL_ENTRY)),
                   EnumToString((ENUM_DEAL_REASON)HistoryDealGetInteger(t,DEAL_REASON)),(string)HistoryDealGetInteger(t,DEAL_POSITION_ID),
                   DoubleToString(HistoryDealGetDouble(t,DEAL_VOLUME),2),DoubleToString(HistoryDealGetDouble(t,DEAL_PRICE),_Digits),
                   DoubleToString(HistoryDealGetDouble(t,DEAL_SL),_Digits),DoubleToString(HistoryDealGetDouble(t,DEAL_TP),_Digits),
                   DoubleToString(HistoryDealGetDouble(t,DEAL_PROFIT),2),DoubleToString(HistoryDealGetDouble(t,DEAL_SWAP),2),
                   DoubleToString(HistoryDealGetDouble(t,DEAL_COMMISSION),2),DoubleToString(HistoryDealGetDouble(t,DEAL_FEE),2),
                   HistoryDealGetString(t,DEAL_COMMENT));
        }
     }
   if(h!=INVALID_HANDLE)
      FileClose(h);

   //--- (a) the outputs as the running instance keeps them, (b) a second, fresh instance that calculates the whole
   //--- history in one go, as a chart does after a reload. Same inputs; only "Shade" differs so that it is a new instance.
   int total=Bars(_Symbol,_Period);
   int h2=iCustom(_Symbol,_Period,IND_NAME,"",true,PERIOD_H1,0,0,60,1,0,0.25,InpAgainst,true,true,false);
   int calc2=0;
   for(int k=0; k<200 && h2!=INVALID_HANDLE; k++)
     {
      double one[1];
      calc2=BarsCalculated(h2);
      if(calc2>=total && CopyBuffer(h2,0,1,1,one)==1 && one[0]!=EMPTY_VALUE)
         break;
      Sleep(50);
     }
   h=Out("final",FILE_TXT);
   datetime tm[];
   int n=CopyTime(_Symbol,_Period,0,total,tm);
   int same=0,rows=0;
   bool okA=true,okB=h2!=INVALID_HANDLE;
   if(h!=INVALID_HANDLE && n>0)
     {
      FileWriteString(h,"time,kept_active,kept_buy_ok,kept_sell_ok,kept_level,kept_signal,kept_ended,kept_zone,kept_confirmed,"
                      "fresh_active,fresh_buy_ok,fresh_sell_ok,fresh_level,fresh_signal,fresh_ended,fresh_zone,fresh_confirmed\r\n");
      double a[][NBUF],b[][NBUF],x[];
      ArrayResize(a,n); ArrayResize(b,n);
      for(int q=0; q<NBUF; q++)
        {
         if(CopyBuffer(hInd,q,0,n,x)==n) { for(int i=0; i<n; i++) a[i][q]=x[i]; }
         else okA=false;
         if(okB && CopyBuffer(h2,q,0,n,x)==n) { for(int i=0; i<n; i++) b[i][q]=x[i]; }
         else okB=false;
        }
      for(int i=0; i<n; i++)
        {
         string line=TimeToString(tm[i],TIME_DATE|TIME_MINUTES);
         bool eq=okA && okB;
         for(int q=0; q<NBUF; q++)
            line+=","+(okA ? Val(a[i][q],q) : "");
         for(int q=0; q<NBUF; q++)
           {
            line+=","+(okB ? Val(b[i][q],q) : "");
            if(okA && okB && a[i][q]!=b[i][q])
               eq=false;
           }
         FileWriteString(h,line+"\r\n");
         rows++;
         if(eq)
            same++;
        }
     }
   if(h!=INVALID_HANDLE)
      FileClose(h);
   PrintFormat("FGF tester final: candles %d, running instance handle %d read ok %d, fresh instance handle %d read ok %d, identical rows %d",rows,hInd,okA,h2,okB,same);
   PrintFormat("FGF tester end: candles read %d, read late %d, never read %d, zone starts %d, entries %d, skipped %d, deals %d",
               g_barsSeen,g_lateBars,g_gaveUp,g_edges,g_entries,g_skips,deals);
   if(g_gaveUp>0 || (g_barsSeen==0 && g_closed==0))
      PrintFormat("FGF tester WARNING: the indicator gave no values for %d candles. The result is not complete. Do not use the price model \"Open prices only\", and leave a few weeks of history before the start date.",g_gaveUp);
   if(g_closed>0)
      PrintFormat("FGF tester WARNING: %d candles could not be used, because trading was closed during the whole next candle. The result is not complete.",g_closed);
   if(g_refused>0)
      PrintFormat("FGF tester WARNING: %d orders were refused (see order_failed in the signals file, or 'time stop close failed' in this Journal). The result is not complete.",g_refused);
   if(g_cut>0)
      PrintFormat("FGF tester WARNING: %d orders were cut to the symbol's largest size (%.2f lots). The account percentages are wrong. Use a smaller deposit.",g_cut,SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX));
   if(g_against>0)
      PrintFormat("FGF tester WARNING: the indicator allowed %d candles against its signal although the switch is off. It did not receive the intended inputs; the result is wrong.",g_against);
   if(g_noFile>0)
      PrintFormat("FGF tester WARNING: %d result files could not be written. Older files with the same names may still be there.",g_noFile);
   if(g_tooSmall>0)
      PrintFormat("FGF tester WARNING: %d zone starts were skipped because the deposit is too small for the smallest order. The result is not complete.",g_tooSmall);
   return (double)g_entries;
  }

void OnDeinit(const int reason)
  {
   if(fBars!=INVALID_HANDLE) FileClose(fBars);
   if(fSig!=INVALID_HANDLE) FileClose(fSig);
  }
