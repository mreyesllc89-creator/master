// The answers of two versions of the indicator with default inputs, as a robot reads them (iCustom, all 9 buffers): over the whole history, then price by price.
#property script_show_inputs
input string SymName="XAUUSD_V1"; input string IndA="FGF\\FGF_120"; input string IndB="FGF\\FGF_123"; input string TicksFile="fgf_xau_ticks_ohlc.bin"; input int MaxTicks=20000; input int Step=1; input int Seconds=150; input string OutTag="fgf_c120";
string g_out=""; void Say(const string s){ g_out+=s+"\r\n"; Print(s); int o=FileOpen(OutTag+"_log.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); } }
ENUM_TIMEFRAMES tfs[6]={PERIOD_M1,PERIOD_M3,PERIOD_M5,PERIOD_M15,PERIOD_H1,PERIOD_H4};
string nm[9]={"active","buy allowed","sell allowed","level","signal","ended","zone","signal confirmed","score"};
bool Same(const double a,const double b){ return a==b || MathAbs(a-b)<1e-9; }
void OnStart()
  {
   { long c0=ChartFirst(),l0[]; int n0=0; while(c0>=0){ if(c0!=ChartID()){ ArrayResize(l0,n0+1); l0[n0++]=c0; } c0=ChartNext(c0); } for(int i0=0; i0<n0; i0++) ChartClose(l0[i0]); Sleep(3000); }
   SymbolSelect(SymName,true); int ha[6],hb[6]; for(int i=0;i<6;i++){ ha[i]=iCustom(SymName,tfs[i],IndA); hb[i]=iCustom(SymName,tfs[i],IndB); if(ha[i]==INVALID_HANDLE || hb[i]==INVALID_HANDLE) Say("no handle "+EnumToString(tfs[i])); }
   MqlTick t[]; int f=FileOpen(TicksFile,FILE_READ|FILE_BIN|FILE_SHARE_READ); int nt=(int)FileReadArray(f,t,0,WHOLE_ARRAY); FileClose(f); datetime last=iTime(SymName,PERIOD_M1,0); int p=0; while(p<nt && t[p].time<=last+59) p++;
   int from=p; ulong tr=GetTickCount64(); bool ready=false;
   while(!ready && GetTickCount64()-tr<100000)      // an invisible copy starts to calculate with a price
     {
      MqlTick one[]; ArrayCopy(one,t,0,p,1); CustomTicksAdd(SymName,one); p++; Sleep(400); ready=true;
      for(int i=0;i<6 && ready;i++){ int n=Bars(SymName,tfs[i]); ready=n>100 && BarsCalculated(ha[i])==n && BarsCalculated(hb[i])==n; if(ready){ double x[1],y[1]; ready=CopyBuffer(ha[i],0,0,1,x)==1 && CopyBuffer(hb[i],0,0,1,y)==1 && x[0]!=EMPTY_VALUE && y[0]!=EMPTY_VALUE; } }
     }
   Say(StringFormat("ready: %s after %.1f s and %d prices",ready ? "yes" : "NO",(GetTickCount64()-tr)/1000.0,p-from)); Sleep(1500);
   long all=0,bad=0;
   for(int i=0;i<6;i++)
     {
      int n=Bars(SymName,tfs[i]); long d=0; string first="";
      for(int b=0;b<9;b++){ double x[],y[]; int nx=CopyBuffer(ha[i],b,0,n,x),ny=CopyBuffer(hb[i],b,0,n,y); if(nx!=n || ny!=n){ Say(StringFormat("%s buffer %d: %d and %d of %d",EnumToString(tfs[i]),b,nx,ny,n)); continue; } int k0=0; for(int k=0;k<n;k++){ all++; if(!Same(x[k],y[k])){ d++; k0++; if(first=="") first=StringFormat("first: %s %s: %.5f / %.5f",nm[b],TimeToString(iTime(SymName,tfs[i],n-1-k)),x[k],y[k]); } } if(k0>0) first+=StringFormat(" | %s: %d",nm[b],k0); }
      bad+=d; Say(StringFormat("%s, whole history: %d candles, %d different values %s",EnumToString(tfs[i]),n,d,first));
     }
   Say(StringFormat("whole history: %I64d values, %I64d different",all,bad));
   //--- price by price
   double wa=0,wb=0,mxa=0,mxb=0; from=p; long looks=0,vals=0,wrong=0,late=0; long kind[6]; ArrayInitialize(kind,0); string firsts=""; ulong t0=GetTickCount64(); int sent=0; long sell=0,sig=0; double before=-9;
   for(; p<nt && sent<MaxTicks && GetTickCount64()-t0<(ulong)Seconds*1000; p+=Step)
     {
      MqlTick one[]; ArrayCopy(one,t,0,p,MathMin(Step,nt-p)); CustomTicksAdd(SymName,one); sent+=ArraySize(one); bool eq=false; ulong a=GetTickCount64(); int wrongTf=-1; string what="";
      while(!eq && GetTickCount64()-a<1500 && !IsStopped())
        {
         eq=true; for(int i=0;i<6 && eq;i++) for(int b=0;b<9 && eq;b++){ double x[3],y[3]; bool c1=iClose(SymName,tfs[i],0)==one[ArraySize(one)-1].bid; ulong u=GetMicrosecondCount(); int g1=CopyBuffer(ha[i],b,0,3,x); ulong ua=GetMicrosecondCount()-u; u=GetMicrosecondCount(); int g2=CopyBuffer(hb[i],b,0,3,y); ulong ub=GetMicrosecondCount()-u; wa+=ua/1e6; wb+=ub/1e6; mxa=MathMax(mxa,ua/1e6); mxb=MathMax(mxb,ub/1e6); if(!c1 || g1!=3 || g2!=3){ eq=false; wrongTf=i; what=StringFormat("no data: price there %d, A gave %d in %.1f ms, B gave %d in %.1f ms",c1,g1,ua/1000.0,g2,ub/1000.0); break; } for(int k=0;k<3;k++) if(!Same(x[k],y[k])){ eq=false; wrongTf=i; what=StringFormat("%s, candle %d back: %.5f / %.5f",nm[b],2-k,x[k],y[k]); break; } }
         if(!eq) Sleep(1);
        }
      looks++; vals+=6*9*3; if(GetTickCount64()-a>250) late++; if(!eq){ wrong++; if(wrongTf>=0) kind[wrongTf]++; if(wrong<=5) firsts+="   "+TimeToString(one[0].time,TIME_DATE|TIME_SECONDS)+" "+EnumToString(tfs[MathMax(0,wrongTf)])+" "+what+"\r\n"; }
      double z[1]; if(CopyBuffer(hb[0],2,0,1,z)==1){ if(z[0]==1) sell++; if(before>-9 && z[0]!=before) sig++; before=z[0]; }
     }
   Say(StringFormat("price by price from %s to %s: %d prices, %I64d looks at 6 timeframes (newest 3 candles, 9 buffers: %I64d values); not the same within 1.5 s: %I64d; needed more than 0.25 s: %I64d; sell allowed on M1 at %I64d of them, changed %I64d times",TimeToString(t[from].time),TimeToString(t[MathMin(p,nt-1)].time),sent,looks,vals,wrong,late,sell,sig)); if(firsts!="") Say(firsts); Say(StringFormat("time spent waiting for A (%s): %.1f s, longest %.3f s; for B (%s): %.1f s, longest %.3f s",IndA,wa,mxa,IndB,wb,mxb));
   for(int i=0;i<6;i++){ IndicatorRelease(ha[i]); IndicatorRelease(hb[i]); }
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
