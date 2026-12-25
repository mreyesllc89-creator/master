// A robot's situation: the indicator is loaded invisibly (iCustom) for one symbol again and again, while charts of other symbols show it and prices come in everywhere. Does a chart stop answering?
#property script_show_inputs
input string Robot="XAUUSD_V3"; input string Shown="XAUUSD_V4,XAUUSD_V4,XAUUSD_V2"; input string Template="fgf_n1.tpl"; input string Ind="FGF\\FGF_123"; input string TicksFile="fgf_xau_ticks_ohlc.bin"; input int Seconds=150; input int Reload=10; input int CheckEvery=10; input string OutTag="fgf_robot";
string g_out=""; void Say(const string s){ g_out+=s+"\r\n"; Print(s); int o=FileOpen(OutTag+"_log.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); } }
MqlTick t[]; string sy[4]; int at[4],ns=0;
void AddSym(const string s){ for(int i=0;i<ns;i++) if(sy[i]==s) return; SymbolSelect(s,true); sy[ns]=s; datetime last=iTime(s,PERIOD_M1,0); int p=0; while(p<ArraySize(t) && t[p].time<=last+59) p++; at[ns++]=p; }
void Feed(void){ for(int i=0;i<ns;i++) if(at[i]<ArraySize(t)){ MqlTick one[]; ArrayCopy(one,t,0,at[i],1); CustomTicksAdd(sy[i],one); at[i]++; } }
void OnStart()
  {
   long c0=ChartFirst(),l0[]; int n0=0; while(c0>=0){ if(c0!=ChartID()){ ArrayResize(l0,n0+1); l0[n0++]=c0; } c0=ChartNext(c0); } for(int i0=0; i0<n0; i0++) ChartClose(l0[i0]);
   int f=FileOpen(TicksFile,FILE_READ|FILE_BIN|FILE_SHARE_READ); FileReadArray(f,t,0,WHOLE_ARRAY); FileClose(f);
   string sh[]; int k=StringSplit(Shown,',',sh); ENUM_TIMEFRAMES tf[3]={PERIOD_M15,PERIOD_H1,PERIOD_M5}; long c[3]; AddSym(Robot);
   for(int i=0;i<k;i++){ AddSym(sh[i]); c[i]=ChartOpen(sh[i],tf[i%3]); }
   Sleep(1500); for(int i=0;i<k;i++) ChartApplyTemplate(c[i],Template);
   ulong t0=GetTickCount64(),next=t0,lastLoad=0; int h=INVALID_HANDLE,loads=0,reads=0,none=0,prices=0; double worst=0,ready=0,rd=0; bool waiting=false; double silent[3]={-1,-1,-1}; int checks=0; ulong check=t0+(ulong)CheckEvery*1000;
   while(GetTickCount64()-t0<(ulong)Seconds*1000 && !IsStopped())
     {
      if(h==INVALID_HANDLE || GetTickCount64()-lastLoad>(ulong)Reload*1000){ if(h!=INVALID_HANDLE) IndicatorRelease(h); h=iCustom(Robot,PERIOD_M1,Ind); loads++; lastLoad=GetTickCount64(); waiting=true; }
      Feed(); prices++; double x[1]; ulong u=GetMicrosecondCount(); int g=BarsCalculated(h)>0 ? CopyBuffer(h,2,0,1,x) : -1; double ms=(GetMicrosecondCount()-u)/1000.0; worst=MathMax(worst,ms); if(g==1 && x[0]!=EMPTY_VALUE){ reads++; if(waiting){ waiting=false; double r=(GetTickCount64()-lastLoad)/1000.0; rd+=r; ready=MathMax(ready,r); } } else none++;
      if(CheckEvery>0 && GetTickCount64()>check){ checks++; for(int i=0;i<k;i++) if(silent[i]<0){ ResetLastError(); ObjectsTotal(c[i],0); if(GetLastError()==4102) silent[i]=(GetTickCount64()-t0)/1000.0; } check=GetTickCount64()+(ulong)CheckEvery*1000; next=MathMax(next,GetTickCount64()-200); }
      next+=200; while(GetTickCount64()<next) Sleep(5);
     }
   Say(StringFormat("%s: %d charts show it, %d prices on each of %d symbols in %d s; loaded invisibly %d times, first answer after %.2f s on average, longest %.2f s; read %d times, not ready %d times, longest wait %.1f ms",Ind,k,prices,ns,Seconds,loads,rd/MathMax(loads,1),ready,reads,none,worst));
   for(int i=0;i<k;i++) if(silent[i]>=0) Say(StringFormat("   chart %d %s %s stopped answering, noticed after %.0f s",i+1,sh[i],EnumToString(tf[i%3]),silent[i])); Say(StringFormat("   asked every %d s whether the charts still answer: %d times",CheckEvery,checks));
   if(h!=INVALID_HANDLE) IndicatorRelease(h); Sleep(1000);
   for(int i=0;i<k;i++){ ulong u=GetMicrosecondCount(); ResetLastError(); int n=ObjectsTotal(c[i],0); int e=GetLastError(); Say(StringFormat("   chart %d %s %s: %d objects, error %d, answered after %.1f ms",i+1,sh[i],EnumToString(tf[i%3]),n,e,(GetMicrosecondCount()-u)/1000.0)); }
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
