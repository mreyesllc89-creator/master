// 1.20 and 1.23 loaded the way the robot does it with FGF_PassInputs switched on: does the parent timeframe make a difference? No trading.
#property script_show_inputs
input string SymName="XAUUSD_V4"; input string IndA="FGF\\FGF_120"; input string IndB="FGF\\FGF_123"; input string TicksFile="fgf_xau_ticks_ohlc.bin"; input int Prices=1500; input int Step=1; input int Seconds=200; input string OutTag="fgf_parent";
string g_out=""; void Say(const string s){ g_out+=s+"\r\n"; Print(s); int o=FileOpen(OutTag+"_log.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); } }
int Get(const string ind,const ENUM_TIMEFRAMES tf,const ENUM_TIMEFRAMES parent)
  {
   return iCustom(SymName,tf,ind,"",true,PERIOD_H1,0,0,60,1,0,0.25,true,true,true,false,false,false,false,0,"",false,500,10,"",25.0,50.0,0,5.0,true,"",0,0.5,0.25,0.1,172.0,true,false,60,false,"",true,parent,14,2,2,false,true,true,true,PERIOD_H1,true,PERIOD_H2,true,PERIOD_H4,false,PERIOD_H8,false,PERIOD_M1,false,PERIOD_M2);
  }
void OnStart()
  {
   { long c0=ChartFirst(),l0[]; int n0=0; while(c0>=0){ if(c0!=ChartID()){ ArrayResize(l0,n0+1); l0[n0++]=c0; } c0=ChartNext(c0); } for(int i0=0; i0<n0; i0++) ChartClose(l0[i0]); Sleep(2500); }
   SymbolSelect(SymName,true); ENUM_TIMEFRAMES tf=PERIOD_M3,pt[4]={PERIOD_H1,PERIOD_H2,PERIOD_H4,PERIOD_D1}; int a[4],b[4]; for(int i=0;i<4;i++){ a[i]=Get(IndA,tf,pt[i]); b[i]=Get(IndB,tf,pt[i]); }
   MqlTick t[]; int f=FileOpen(TicksFile,FILE_READ|FILE_BIN|FILE_SHARE_READ); int nt=(int)FileReadArray(f,t,0,WHOLE_ARRAY); FileClose(f); for(int k=0;k<200 && iTime(SymName,PERIOD_M1,0)==0;k++) Sleep(50); datetime last=iTime(SymName,PERIOD_M1,0); int p=0; while(p<nt && t[p].time<=last+59) p++;
   ulong t0=GetTickCount64(); bool ready=false; int sent=0; while(!ready && GetTickCount64()-t0<120000){ MqlTick x[1]; x[0]=t[p++]; CustomTicksAdd(SymName,x); sent++; Sleep(400); ready=true; for(int i=0;i<4 && ready;i++){ int n=Bars(SymName,tf); ready=BarsCalculated(a[i])==n && BarsCalculated(b[i])==n; } }
   Say(StringFormat("ready: %s after %d prices, now %s",ready ? "yes" : "NO",sent,TimeToString(t[p-1].time)));
   for(int i=0;i<4;i++)
     {
      int n=Bars(SymName,tf); long d=0,sell=0,lv=0; string first=""; double sa[],sb[],la[],lb[]; if(CopyBuffer(a[i],2,0,n,sa)!=n || CopyBuffer(b[i],2,0,n,sb)!=n || CopyBuffer(a[i],3,0,n,la)!=n || CopyBuffer(b[i],3,0,n,lb)!=n){ Say("no values"); continue; }
      for(int k=0;k<n;k++){ if(sa[k]!=sb[k]) sell++; if(MathAbs(la[k]-lb[k])>1e-9){ lv++; if(first=="") first=TimeToString(iTime(SymName,tf,n-1-k))+StringFormat(" level %.2f / %.2f",la[k],lb[k]); } }
      Say(StringFormat("parent %s, finished candles: %d candles M3, 'sell allowed' different on %I64d (%.1f %%), level different on %I64d (%.1f %%) %s",EnumToString(pt[i]),n,sell,100.0*sell/n,lv,100.0*lv/n,first));
     }
   long looks=0,ds[4],dl[4]; ArrayInitialize(ds,0); ArrayInitialize(dl,0); t0=GetTickCount64();
   long hours=0,hs[4],hl[4]; ArrayInitialize(hs,0); ArrayInitialize(hl,0); bool xs[4],xl[4]; ArrayInitialize(xs,false); ArrayInitialize(xl,false); string firsts="";
   for(int k=0;k<Prices && p<nt-1 && GetTickCount64()-t0<(ulong)Seconds*1000;k++,p++)
     {
      //--- with Step>1: every Step-th price, and always the last price of an hour and the first of the next one
      if(Step>1){ int q=0; while(q<Step-1 && p<nt-1 && t[p].time/3600==t[p+1].time/3600 && (p==0 || t[p-1].time/3600==t[p].time/3600)){ p++; q++; } }
      MqlTick x[1]; x[0]=t[p]; CustomTicksAdd(SymName,x); ulong w=GetTickCount64(); while(MathAbs(iClose(SymName,tf,0)-x[0].bid)>1e-9 && GetTickCount64()-w<500) Sleep(1); Sleep(60); looks++; bool newHour=p>0 && t[p].time/3600!=t[p-1].time/3600; if(newHour){ hours++; for(int i=0;i<4;i++){ if(xs[i]) hs[i]++; if(xl[i]) hl[i]++; } ArrayInitialize(xs,false); ArrayInitialize(xl,false); }
      for(int i=0;i<4;i++){ double u[1],v[1],y[1],z[1]; if(CopyBuffer(a[i],2,0,1,u)==1 && CopyBuffer(b[i],2,0,1,v)==1 && CopyBuffer(a[i],3,0,1,y)==1 && CopyBuffer(b[i],3,0,1,z)==1){ if(u[0]!=v[0]){ ds[i]++; xs[i]=true; if(StringLen(firsts)<500) firsts+="      "+TimeToString(x[0].time,TIME_DATE|TIME_SECONDS)+" parent "+EnumToString(pt[i])+StringFormat(": sell allowed %.0f / %.0f, level %.2f / %.2f\r\n",u[0],v[0],y[0],z[0]); } if(MathAbs(y[0]-z[0])>1e-9){ dl[i]++; xl[i]=true; } } }
     }
   for(int i=0;i<4;i++) Say(StringFormat("parent %s, price by price up to %s: %I64d prices, 'sell allowed' different at %I64d, level different at %I64d; hours with a different level: %I64d of %I64d, with a different 'sell allowed': %I64d",EnumToString(pt[i]),TimeToString(t[p-1].time),looks,ds[i],dl[i],hl[i],hours,hs[i])); if(firsts!="") Say(firsts);
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
