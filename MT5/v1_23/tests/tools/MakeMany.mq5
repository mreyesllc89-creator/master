// Creates one custom gold symbol from a binary file of 1-minute bars (MqlRates) in MQL5\Files.
// Test tool for this container only: gives the offline terminal a gold history to run on.
#property script_show_inputs
input string List="XAUUSD_N1:fgf_xau_m1_t3.bin";   // name:file, separated by commas
string SymName,RatesFile;
input int    Digits_=2;
input bool   WithSwap=false;              // longs -6.5 %/yr, shorts +1.5 %/yr, triple on Wednesday
input string DoneFile="fgf_makegold_done.txt";

void Fail(const string why){ Print("MakeGold FAILED: ",why," err=",GetLastError()); int h=FileOpen(DoneFile,FILE_WRITE|FILE_TXT|FILE_ANSI); if(h!=INVALID_HANDLE){ FileWriteString(h,"FAILED "+why+"\r\n"); FileClose(h);} }

void One()
  {
   ResetLastError();
   bool existed=!CustomSymbolCreate(SymName,"FGF",NULL);
   int e0=GetLastError();
   double pt=MathPow(10.0,-Digits_);
   bool ok=true; string bad="";
   if(!CustomSymbolSetInteger(SymName,SYMBOL_DIGITS,Digits_)){ ok=false; bad+="SYMBOL_DIGITS("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetDouble(SymName,SYMBOL_POINT,pt)){ ok=false; bad+="SYMBOL_POINT("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetDouble(SymName,SYMBOL_TRADE_TICK_SIZE,pt)){ ok=false; bad+="SYMBOL_TRADE_TICK_SIZE("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetDouble(SymName,SYMBOL_TRADE_CONTRACT_SIZE,100.0)){ ok=false; bad+="SYMBOL_TRADE_CONTRACT_SIZE("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetDouble(SymName,SYMBOL_TRADE_TICK_VALUE,100.0*pt)){ ok=false; bad+="SYMBOL_TRADE_TICK_VALUE("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetDouble(SymName,SYMBOL_VOLUME_MIN,0.01)){ ok=false; bad+="SYMBOL_VOLUME_MIN("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetDouble(SymName,SYMBOL_VOLUME_STEP,0.01)){ ok=false; bad+="SYMBOL_VOLUME_STEP("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetDouble(SymName,SYMBOL_VOLUME_MAX,500.0)){ ok=false; bad+="SYMBOL_VOLUME_MAX("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetString(SymName,SYMBOL_CURRENCY_BASE,"USD")){ ok=false; bad+="SYMBOL_CURRENCY_BASE("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetString(SymName,SYMBOL_CURRENCY_PROFIT,"USD")){ ok=false; bad+="SYMBOL_CURRENCY_PROFIT("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetString(SymName,SYMBOL_CURRENCY_MARGIN,"USD")){ ok=false; bad+="SYMBOL_CURRENCY_MARGIN("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetString(SymName,SYMBOL_DESCRIPTION,"Gold spot, Dukascopy bid, NY+7 clock")){ ok=false; bad+="SYMBOL_DESCRIPTION("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetInteger(SymName,SYMBOL_TRADE_CALC_MODE,SYMBOL_CALC_MODE_CFDLEVERAGE)){ ok=false; bad+="SYMBOL_TRADE_CALC_MODE("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetInteger(SymName,SYMBOL_TRADE_MODE,SYMBOL_TRADE_MODE_FULL)){ ok=false; bad+="SYMBOL_TRADE_MODE("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetInteger(SymName,SYMBOL_TRADE_EXEMODE,SYMBOL_TRADE_EXECUTION_MARKET)){ ok=false; bad+="SYMBOL_TRADE_EXEMODE("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetInteger(SymName,SYMBOL_FILLING_MODE,SYMBOL_FILLING_FOK|SYMBOL_FILLING_IOC)){ ok=false; bad+="SYMBOL_FILLING_MODE("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetInteger(SymName,SYMBOL_SPREAD_FLOAT,true)){ ok=false; bad+="SYMBOL_SPREAD_FLOAT("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetInteger(SymName,SYMBOL_TRADE_STOPS_LEVEL,0)){ ok=false; bad+="SYMBOL_TRADE_STOPS_LEVEL("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetInteger(SymName,SYMBOL_TRADE_FREEZE_LEVEL,0)){ ok=false; bad+="SYMBOL_TRADE_FREEZE_LEVEL("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetInteger(SymName,SYMBOL_SWAP_MODE,WithSwap ? SYMBOL_SWAP_MODE_INTEREST_CURRENT : SYMBOL_SWAP_MODE_DISABLED)){ ok=false; bad+="SYMBOL_SWAP_MODE("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetDouble(SymName,SYMBOL_SWAP_LONG,WithSwap ? -6.5 : 0.0)){ ok=false; bad+="SYMBOL_SWAP_LONG("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetDouble(SymName,SYMBOL_SWAP_SHORT,WithSwap ? 1.5 : 0.0)){ ok=false; bad+="SYMBOL_SWAP_SHORT("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   if(!CustomSymbolSetInteger(SymName,SYMBOL_SWAP_ROLLOVER3DAYS,WEDNESDAY)){ ok=false; bad+="SYMBOL_SWAP_ROLLOVER3DAYS("+IntegerToString(GetLastError())+") "; ResetLastError(); }
   int se=0;
   for(int d=1; d<=5; d++)               // Mon-Fri 01:00-24:00 server time
     {
      if(!CustomSymbolSetSessionQuote(SymName,(ENUM_DAY_OF_WEEK)d,0,(datetime)3600,(datetime)86400)) se++;
      if(!CustomSymbolSetSessionTrade(SymName,(ENUM_DAY_OF_WEEK)d,0,(datetime)3600,(datetime)86400)) se++;
     }
   string sess="";
   for(int d=0; d<7; d++)
     {
      datetime a=0,b=0;
      for(uint i=0; i<4 && SymbolInfoSessionTrade(SymName,(ENUM_DAY_OF_WEEK)d,i,a,b); i++)
         sess+=StringFormat("d%d:%d-%d ",d,(int)a,(int)b);
     }
   int h=FileOpen(RatesFile,FILE_READ|FILE_BIN);
   if(h==INVALID_HANDLE){ Fail("cannot open "+RatesFile); return; }
   MqlRates r[];
   uint n=FileReadArray(h,r,0,WHOLE_ARRAY);
   FileClose(h);
   if(n<1){ Fail("no bars read"); return; }
   CustomRatesDelete(SymName,0,D'2099.01.01');
   ResetLastError();
   int w=CustomRatesReplace(SymName,r[0].time,r[n-1].time,r);
   int e1=GetLastError();
   SymbolSelect(SymName,true);
   Sleep(1200);
   MqlRates chk[]; int got=CopyRates(SymName,PERIOD_H4,0,3,chk);
   datetime qa=0,qb=0; SymbolInfoSessionQuote(SymName,MONDAY,0,qa,qb);
   string msg=StringFormat("symbol=%s existed=%d createErr=%d propsOk=%d bad=[%s] sessions=[%s] sessionErrs=%d read=%u wrote=%d writeErr=%d first=%s last=%s H4bars=%d H1bars=%d digits=%d tick=%.5f tickValue=%.3f contract=%.0f swapMode=%d swapLong=%.2f swapShort=%.2f monSession=%d-%d lastH4=%s close=%.2f",
                           SymName,existed,e0,ok,bad,sess,se,n,w,e1,TimeToString(r[0].time),TimeToString(r[n-1].time),
                           Bars(SymName,PERIOD_H4),Bars(SymName,PERIOD_H1),(int)SymbolInfoInteger(SymName,SYMBOL_DIGITS),
                           SymbolInfoDouble(SymName,SYMBOL_TRADE_TICK_SIZE),SymbolInfoDouble(SymName,SYMBOL_TRADE_TICK_VALUE),
                           SymbolInfoDouble(SymName,SYMBOL_TRADE_CONTRACT_SIZE),(int)SymbolInfoInteger(SymName,SYMBOL_SWAP_MODE),
                           SymbolInfoDouble(SymName,SYMBOL_SWAP_LONG),SymbolInfoDouble(SymName,SYMBOL_SWAP_SHORT),(int)qa,(int)qb,
                           got>0 ? TimeToString(chk[got-1].time) : "none",got>0 ? chk[got-1].close : 0.0);
   Print(msg); g_all+=SymName+": "+IntegerToString(w)+" bars, last "+TimeToString(r[n-1].time)+", close "+DoubleToString(got>0 ? chk[got-1].close : 0,2)+", properties "+(ok ? "ok" : bad)+"\r\n";
  }
string g_all="";
void OnStart()
  {
   string p[],q[]; int n=StringSplit(List,',',p);
   for(int i=0; i<n; i++){ StringSplit(p[i],':',q); SymName=q[0]; RatesFile=q[1]; CustomTicksDelete(SymName,0,LONG_MAX); One(); }
   int h=FileOpen(DoneFile,FILE_WRITE|FILE_TXT|FILE_ANSI); if(h!=INVALID_HANDLE){ FileWriteString(h,g_all); FileClose(h); }
  }
