// Watches the FlashGold Direction Filter while prices come in. Reads the indicator's answer for the candle that is
// still forming on every price change, exactly as somebody looking at the chart sees it, and logs each change.
// Places no orders. For the Strategy Tester in this container.
#property version "1.01"
input bool   InpAgainst=true;       // Allow trading against the signal (the indicator's default is on)
input int    InpCheck=0;             // Check price on: 0 tick (the default), 1 candle open, 2 candle close
input string InpTag="watch";
#define IND_NAME "FGF\\FlashGold_Direction_Filter_v1_2"
int hInd=INVALID_HANDLE,f=INVALID_HANDLE,fc=INVALID_HANDLE;
datetime g_bar=0;
double last[7];
long ticks=0,empty=0,emptyAfter=0,changes=0,bars=0;
bool seen=false;
string N(const double x,const int d){ return x==EMPTY_VALUE ? "" : DoubleToString(x,d); }
bool Read(const int shift,double &v[])
  {
   double t[1];
   for(int b=0; b<8; b++){ if(b==5) continue; if(CopyBuffer(hInd,b,shift,1,t)!=1) return false; v[b>5 ? b-1 : b]=t[0]; }
   return true;
  }
int OnInit()
  {
   if(!MQLInfoInteger(MQL_TESTER)) return INIT_FAILED;
   hInd=iCustom(_Symbol,_Period,IND_NAME,"",true,PERIOD_H1,0,0,60,1,InpCheck,0.25,InpAgainst);
   f=FileOpen("fgf_"+InpTag+"_live.csv",FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON);
   fc=FileOpen("fgf_"+InpTag+"_closed.csv",FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON);
   if(hInd==INVALID_HANDLE || f==INVALID_HANDLE || fc==INVALID_HANDLE) return INIT_FAILED;
   FileWriteString(f,"time,bid,active,buy_ok,sell_ok,level,new_signal,zone,confirmed\r\n");
   FileWriteString(fc,"candle,active,buy_ok,sell_ok,level,new_signal,zone,confirmed\r\n");
   ArrayInitialize(last,-777);
   return INIT_SUCCEEDED;
  }
void OnTick()
  {
   ticks++;
   double v[7];
   datetime t0=iTime(_Symbol,_Period,0);
   if(t0!=g_bar)
     {
      if(g_bar!=0 && Read(1,v))
        {
         bars++;
         FileWriteString(fc,TimeToString(iTime(_Symbol,_Period,1),TIME_DATE|TIME_MINUTES)+","+N(v[0],0)+","+N(v[1],0)+","+N(v[2],0)+","+N(v[3],2)+","+N(v[4],0)+","+N(v[5],0)+","+N(v[6],0)+"\r\n");
        }
      g_bar=t0;
     }
   if(!Read(0,v) || v[0]==EMPTY_VALUE){ empty++; if(seen) emptyAfter++; v[0]=EMPTY_VALUE; }
   else seen=true;
   bool same=true;
   for(int i=0; i<7; i++) if(v[i]!=last[i]) same=false;
   if(same) return;
   ArrayCopy(last,v); changes++;
   FileWriteString(f,TimeToString(TimeCurrent(),TIME_DATE|TIME_SECONDS)+","+DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_BID),2)+","+N(v[0],0)+","+N(v[1],0)+","+N(v[2],0)+","+N(v[3],2)+","+N(v[4],0)+","+N(v[5],0)+","+N(v[6],0)+"\r\n");
  }
double OnTester()
  {
   PrintFormat("FGF watch end: prices %I64d, no answer on %I64d, of them after the first answer %I64d, changes logged %I64d, closed candles %I64d",ticks,empty,emptyAfter,changes,bars);
   return (double)changes;
  }
void OnDeinit(const int r){ if(f!=INVALID_HANDLE) FileClose(f); if(fc!=INVALID_HANDLE) FileClose(fc); }
