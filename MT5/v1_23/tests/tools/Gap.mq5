// After a lost connection: the prices around a full hour are missing and are filled in later (CustomRatesUpdate). Does MetaTrader ask for a full
// calculation, and when does each version of the indicator show the same as on a symbol where nothing was missing? No trading.
#property script_show_inputs
input string SymFull="XAUUSD_G1";      // every price arrives
input string SymGap="XAUUSD_G2";       // prices from minute LostFrom to minute LostTo of the next hour arrive later, as candles
input string SymBatch="XAUUSD_G3";     // the last minutes of the hour and the first price of the next hour arrive at once
input string TicksFile="fgf_xau_ticks_ohlc.bin";
input string Inds="FGF\\FGF_123,FGF\\FlashGold_Direction_Filter_v1_2,FGF\\FGF_120";
input string Names="1.23,1.22,1.20";
input int    LostFrom=50;
input int    LostTo=2;
input int    BatchFrom=55;
input int    SkipHours=2;
input int    Hours=60;
input int    From=0;                  // begin with this hour of the price file
input int    Seconds=420;
input int    CalmStep=20;             // before the connection is lost only every 20th price (all three symbols)
input string Tfs="1,5,15,60,240";     // chart timeframes in minutes
input bool   Visible=true;             // 1.23 on two charts as well
input string Template="fgf_n1.tpl";
input string OutTag="fgf_gap";
int g_wait=20000; string g_out=""; void Say(const string s){ g_out+=s+"\r\n"; Print(s); int o=FileOpen(OutTag+"_log.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); } }
#define NT g_nt
int g_nt=0; ENUM_TIMEFRAMES tfs[6]; int g_last[3];
ENUM_TIMEFRAMES Tf(const int m){ return m<60 ? (ENUM_TIMEFRAMES)m : (ENUM_TIMEFRAMES)(16384+m/60); }
MqlTick t[]; int nt; string sy[3]; int h[3][4][6],ni,hp[3][6]; string nm[],id[];
int Until(const int from,const datetime when){ int p=from; while(p<nt && t[p].time<when) p++; return p; }
void Feed(const int s,const int a,const int b,const int step){ for(int p=a;p<b;p+=step){ MqlTick x[1]; x[0]=t[p]; CustomTicksAdd(sy[s],x); g_last[s]=p; } }
//--- wait until MetaTrader has worked through all prices sent and every copy has calculated
bool Settle(const int s,const int ms)
  {
   ulong a=GetTickCount64();
   while(GetTickCount64()-a<(ulong)ms)
     {
      MqlTick z=t[g_last[s]]; bool ok=iTime(sy[s],PERIOD_M1,0)==(datetime)(z.time/60*60) && MathAbs(iClose(sy[s],PERIOD_M1,0)-z.bid)<1e-9;
      for(int f=0;f<g_nt && ok;f++) for(int i=0;i<ni && ok;i++) ok=BarsCalculated(h[s][i][f])==Bars(sy[s],tfs[f]);
      if(ok){ Sleep(25); return true; }
      Sleep(2);
     }
   g_late++; if(g_late<=4){ MqlTick z=t[g_last[s]]; string b=""; for(int f=0;f<g_nt;f++) for(int i=0;i<ni;i++) b+=StringFormat(" %d/%d",BarsCalculated(h[s][i][f]),Bars(sy[s],tfs[f])); Say(StringFormat("not worked through after %d ms: %s, last price sent %s %.2f, newest candle %s %.2f, bid %.2f, calculated/candles:%s",ms,sy[s],TimeToString(z.time,TIME_DATE|TIME_SECONDS),z.bid,TimeToString(iTime(sy[s],PERIOD_M1,0)),iClose(sy[s],PERIOD_M1,0),SymbolInfoDouble(sy[s],SYMBOL_BID),b)); }
   return false;
  }
int g_late=0;
double Probe(const int s,const int f,const string what){ string k="pp"+IntegerToString(s)+"_"+IntegerToString(f)+"_"+what; return GlobalVariableCheck(k) ? GlobalVariableGet(k) : -1; }
bool Eq(const double a,const double b){ return a==b || MathAbs(a-b)<1e-9; }
//--- how many of the 9 values of the newest candles differ between the two symbols; -1 = not calculated yet
int Diff(const int i,const int f,const int s1,const int s2,const int depth,string &what)
  {
   int d=0; what="not calculated"; if(BarsCalculated(h[s1][i][f])!=Bars(sy[s1],tfs[f]) || BarsCalculated(h[s2][i][f])!=Bars(sy[s2],tfs[f])) return -1; what="";
   for(int b=0;b<9;b++)
     {
      double x[],y[]; if(CopyBuffer(h[s1][i][f],b,0,depth,x)!=depth || CopyBuffer(h[s2][i][f],b,0,depth,y)!=depth) return -1;
      for(int k=0;k<depth;k++) if(!Eq(x[k],y[k])){ d++; if(what=="") what=StringFormat("value %d, %d candles back: %s / %s",b,depth-1-k,x[k]==EMPTY_VALUE ? "none" : DoubleToString(x[k],2),y[k]==EMPTY_VALUE ? "none" : DoubleToString(y[k],2)); }
     }
   return d;
  }
//--- which candles and values are different, and are the prices of these candles the same on both symbols?
void Detail(const int i,const int step)
  {
   for(int f=0;f<g_nt;f++)
     {
      int c0=BarsCalculated(h[0][i][f]),b0=Bars(sy[0],tfs[f]),c1=BarsCalculated(h[1][i][f]),b1=Bars(sy[1],tfs[f]); string z=StringFormat("      version %s, %d prices after the filling, %s: calculated %d of %d and %d of %d;",nm[i],step,EnumToString(tfs[f]),c0,b0,c1,b1); int d=0;
      if(c0==b0 && c1==b1) for(int b=0;b<9;b++){ double x[],y[]; int n=60; if(CopyBuffer(h[0][i][f],b,0,n,x)!=n || CopyBuffer(h[1][i][f],b,0,n,y)!=n) continue; for(int k=0;k<n;k++) if(!Eq(x[k],y[k])){ d++; int back=n-1-k; if(d<=4) z+=StringFormat(" [candle %s/%s value %d: %s without gap, %s with gap; close %.2f/%.2f]",TimeToString(iTime(sy[0],tfs[f],back)),TimeToString(iTime(sy[1],tfs[f],back),TIME_MINUTES),b,x[k]==EMPTY_VALUE ? "none" : DoubleToString(x[k],2),y[k]==EMPTY_VALUE ? "none" : DoubleToString(y[k],2),iClose(sy[0],tfs[f],back),iClose(sy[1],tfs[f],back)); } }
      MqlRates a[],b[]; int n=CopyRates(sy[0],tfs[f],0,200,a),m=CopyRates(sy[1],tfs[f],0,200,b),e=0; string g=""; for(int k=0;k<MathMin(n,m);k++){ int q=n-1-k,w=m-1-k; if(a[q].time!=b[w].time || a[q].open!=b[w].open || a[q].high!=b[w].high || a[q].low!=b[w].low || a[q].close!=b[w].close){ e++; if(e<=2) g+=" "+TimeToString(a[q].time)+StringFormat(" O %.2f/%.2f H %.2f/%.2f L %.2f/%.2f C %.2f/%.2f",a[q].open,b[w].open,a[q].high,b[w].high,a[q].low,b[w].low,a[q].close,b[w].close); } }
      if(d>0 || e>0 || c0!=b0 || c1!=b1) Say(z+StringFormat(" %d values different; candles different: %d%s",d,e,g));
     }
  }
void Calm(const int ms){ ulong a=GetTickCount64(); while(GetTickCount64()-a<(ulong)ms) Sleep(5); }
void OnStart()
  {
   { long c0=ChartFirst(),l0[]; int n0=0; while(c0>=0){ if(c0!=ChartID()){ ArrayResize(l0,n0+1); l0[n0++]=c0; } c0=ChartNext(c0); } for(int i0=0; i0<n0; i0++) ChartClose(l0[i0]); Sleep(2500); }
   { string z[]; g_nt=StringSplit(Tfs,',',z); for(int i=0;i<g_nt;i++) tfs[i]=Tf((int)StringToInteger(z[i])); }
   GlobalVariablesDeleteAll("pp"); sy[0]=SymFull; sy[1]=SymGap; sy[2]=SymBatch; ni=StringSplit(Inds,',',id); StringSplit(Names,',',nm);
   ResetLastError(); int plain=iCustom(SymFull,PERIOD_M5,"FlashGold_Direction_Filter_v1_2"); Say(StringFormat("loading by the plain name, as the robot does (this copy has the file only in Indicators\\FGF): %s, error %d",plain==INVALID_HANDLE ? "not found" : "found",GetLastError())); if(plain!=INVALID_HANDLE) IndicatorRelease(plain);
   int f0=FileOpen(TicksFile,FILE_READ|FILE_BIN|FILE_SHARE_READ); nt=(int)FileReadArray(f0,t,0,WHOLE_ARRAY); FileClose(f0);
   for(int s=0;s<3;s++){ SymbolSelect(sy[s],true); for(int f=0;f<NT;f++){ for(int i=0;i<ni;i++) h[s][i][f]=iCustom(sy[s],tfs[f],id[i]); hp[s][f]=iCustom(sy[s],tfs[f],"FGF\\PrevProbe","pp"+IntegerToString(s)+"_"+IntegerToString(f)); } }
   for(int k=0;k<400;k++){ datetime e=iTime(SymFull,PERIOD_M1,0); if(e>0 && iTime(SymGap,PERIOD_M1,0)==e && iTime(SymBatch,PERIOD_M1,0)==e) break; Sleep(50); }
   datetime last=iTime(SymFull,PERIOD_M1,0); int p=Until(0,last+60),q=p; if(iTime(SymGap,PERIOD_M1,0)!=last || iTime(SymBatch,PERIOD_M1,0)!=last){ Say(StringFormat("the three symbols do not end at the same time: %s, %s, %s",TimeToString(last),TimeToString(iTime(SymGap,PERIOD_M1,0)),TimeToString(iTime(SymBatch,PERIOD_M1,0)))); return; }
   //--- the three symbols must have the same history, or the comparison means nothing
   { int e=0; for(int f=0;f<NT;f++){ MqlRates x[],y[]; int n=CopyRates(sy[0],tfs[f],0,1000,x); for(int s=1;s<3;s++){ int m=CopyRates(sy[s],tfs[f],0,1000,y); if(m!=n || n<1){ e++; continue; } for(int k=0;k<n;k++) if(x[k].time!=y[k].time || x[k].open!=y[k].open || x[k].high!=y[k].high || x[k].low!=y[k].low || x[k].close!=y[k].close) e++; } }
     Say(StringFormat("history of the three symbols at the start: %s (newest 1000 candles on each timeframe)",e==0 ? "the same" : IntegerToString(e)+" candles different, stopping")); if(e>0) return; }
   //--- first prices until all copies have calculated
   ulong a=GetTickCount64(); bool ready=false;
   while(!ready && GetTickCount64()-a<150000){ for(int s=0;s<3;s++) Feed(s,p,p+1,1); p++; Sleep(400); ready=true; for(int s=0;s<3 && ready;s++) for(int f=0;f<NT && ready;f++) for(int i=0;i<ni && ready;i++){ double x[1]; ready=BarsCalculated(h[s][i][f])==Bars(sy[s],tfs[f]) && CopyBuffer(h[s][i][f],0,0,1,x)==1 && x[0]!=EMPTY_VALUE; } }
   Say(StringFormat("ready: %s after %.1f s; the test starts at %s",ready ? "yes" : "NO",(GetTickCount64()-a)/1000.0,TimeToString(t[p].time)));
   long ch[2]={0,0}; if(Visible) for(int s=0;s<2;s++){ ch[s]=ChartOpen(sy[s],PERIOD_M15); Sleep(1200); ChartApplyTemplate(ch[s],Template); Sleep(800); }
   long trials=0,seen[4],bad0[4],right0[4],right1[4],later[4],never[4],full0[6],full1[6],fullNo[6],hist[4],batchBad[4],batchHours=0,batchSame=0,batchCalls=0,h1ok=0,h1no=0,h1old=0; double worst[4]; string ex[4],bex[4];
   ArrayInitialize(seen,0); ArrayInitialize(bad0,0); ArrayInitialize(right0,0); ArrayInitialize(right1,0); ArrayInitialize(later,0); ArrayInitialize(never,0); ArrayInitialize(full0,0); ArrayInitialize(full1,0); ArrayInitialize(fullNo,0); ArrayInitialize(hist,0); ArrayInitialize(batchBad,0); ArrayInitialize(worst,0); double calls=0; for(int i=0;i<4;i++){ ex[i]=""; bex[i]=""; }
   datetime H=(t[p].time/3600+1)*3600; if(From>0){ datetime G=(datetime)(t[0].time+From*3600); while(H<G){ int z=Until(p,H+3600); for(int s=0;s<3;s++){ Feed(s,p,z,CalmStep); Settle(s,g_wait); } p=z; H+=3600; } } ulong begin=GetTickCount64(); int tpl=0;
   while(trials<Hours && GetTickCount64()-begin<(ulong)Seconds*1000 && !IsStopped())
     {
      int hh=(int)((H/3600)%24),nn=Until(p,H); if(nn>=nt) break;
      if(t[nn].time>=H+3600 || hh==23){ int z=Until(p,H+3600); for(int s=0;s<3;s++){ Feed(s,p,z,CalmStep); Settle(s,g_wait); } p=z; H+=3600; continue; }   // the daily break
      int pl=Until(p,H+LostFrom*60),pb=Until(pl,H+BatchFrom*60),pe=Until(pb,H+3600),pt=Until(pe,H+3600+LostTo*60); if(pt+60>=nt) break;
      if(trials<1) Say(StringFormat("hour %s: prices %d, %d, %d, %d, %d; step %d; %.1f s",TimeToString(H),p,pl,pb,pe,pt,CalmStep,(GetTickCount64()-begin)/1000.0));
      for(int s=0;s<3;s++){ Feed(s,p,pl,CalmStep); Settle(s,g_wait); }
      Feed(0,pl,pe,1); Settle(0,g_wait); if(pt>pe){ Feed(0,pe,pt,1); Settle(0,g_wait); }                     // everything
      Feed(2,pl,pb,1); Settle(2,g_wait); calls=Probe(2,0,"calls");
      { MqlTick x[]; ArrayCopy(x,t,0,pb,pe+1-pb); CustomTicksAdd(sy[2],x); g_last[2]=pe; } Settle(2,g_wait); double cb=Probe(2,0,"calls")-calls; if(pt>pe+1){ Feed(2,pe+1,pt,1); Settle(2,g_wait); }
      for(int s=0;s<3;s++){ if(s==2 && pt==pe) continue; Feed(s,pt,pt+1,1); Settle(s,g_wait); }             // the connection is back: the first price
      batchHours++; batchCalls+=(long)cb; if(cb<pe+1-pb) batchSame++;
      string w; bool wrongNow[4][6]; int full[6]; for(int f=0;f<NT;f++) full[f]=(int)Probe(1,f,"full");
      for(int i=0;i<ni;i++){ bool any=false,anyB=false; for(int f=0;f<NT;f++){ int d=Diff(i,f,1,0,1,w); wrongNow[i][f]=d!=0; if(d!=0) any=true; int e=Diff(i,f,2,0,3,w); if(e!=0){ anyB=true; if(StringLen(bex[i])<700 && f==1) bex[i]+="      "+TimeToString(H+3600)+" "+EnumToString(tfs[f])+" "+w+"\r\n"; } } if(any) bad0[i]++; if(anyB) batchBad[i]++; }
      //--- the missing minutes are filled in
      MqlRates r[]; ResetLastError(); datetime ra=t[0].time,rb=(datetime)(H+3600+LostTo*60+59); int nr=CopyRates(SymFull,PERIOD_M1,ra,rb,r); ulong u=GetTickCount64(); int wrote=CustomRatesUpdate(SymGap,r); double t0[4]; ArrayInitialize(t0,-1); int fAt[6]; ArrayInitialize(fAt,-1);
      if(wrote<1 || nr<1){ Say(StringFormat("filling in failed: %d of %d, error %d; asked for %s to %s, newest candle %s, with gap %s, prices sent up to %s",wrote,nr,GetLastError(),TimeToString(ra,TIME_DATE|TIME_SECONDS),TimeToString(rb,TIME_DATE|TIME_SECONDS),TimeToString(iTime(SymFull,PERIOD_M1,0)),TimeToString(iTime(SymGap,PERIOD_M1,0)),TimeToString(t[pt].time,TIME_DATE|TIME_SECONDS))); break; }
      trials++; bool ok[4]; ArrayInitialize(ok,false); int step=0; int pp=pt+1;
      for(step=0; step<=40; step++)      // step 0 = no price at all, then one price after the other
        {
         if(step>0){ for(int s=0;s<3;s++) Feed(s,pp,pp+1,1); pp++; }
         ulong v=GetTickCount64(); bool all=false;
         while(!all && GetTickCount64()-v<(ulong)(step==0 ? 600 : 500))
           {
            all=true; for(int f=0;f<NT;f++) if(fAt[f]<0){ if((int)Probe(1,f,"full")>full[f]){ fAt[f]=step; double c1=Probe(1,f,"h1"); if(MathAbs(c1-iClose(SymFull,PERIOD_H1,1))<1e-9) h1ok++; else if(c1>0) h1old++; else h1no++; } }
            if(step==0) all=false; else for(int i=0;i<ni;i++) if(!ok[i]){ bool g=true; for(int f=0;f<NT && g;f++) g=Diff(i,f,1,0,60,w)==0; if(g){ ok[i]=true; double s1=(GetTickCount64()-u)/1000.0; worst[i]=MathMax(worst[i],s1); if(step==0) right0[i]++; else if(step==1) right1[i]++; else { later[i]++; if(StringLen(ex[i])<500) ex[i]+="      "+TimeToString(H+3600)+": right after "+IntegerToString(step)+" prices\r\n"; } } else all=false; }
            if(!all) Sleep(step==0 ? 20 : 3);
           }
         if(all && step>0) break;
         if(step==1 || step==4 || step==10) for(int i=0;i<ni;i++) if(!ok[i]){ if(step==1) Say("   "+TimeToString(H+3600)+" not right with the first price"); Detail(i,step); }
        }
      for(int f=0;f<NT;f++){ if(fAt[f]==0) full0[f]++; else if(fAt[f]>0) full1[f]++; else fullNo[f]++; }
      for(int i=0;i<ni;i++){ if(!ok[i]){ never[i]++; for(int f=0;f<NT;f++) if(Diff(i,f,1,0,60,w)!=0){ if(StringLen(ex[i])<900) ex[i]+="      "+TimeToString(H+3600)+" "+EnumToString(tfs[f])+": still different after 40 prices, "+w+"\r\n"; break; } } }
      if(Visible && trials%10==0 && tpl<6){ Calm(1500); for(int s=0;s<2;s++){ string fn=OutTag+"_"+IntegerToString(tpl)+(s==0 ? "_full" : "_gap")+".tpl"; FileDelete(fn); ChartSaveTemplate(ch[s],"\\Files\\"+fn); } tpl++; Calm(700); }
      p=pp; H+=3600*SkipHours;
     }
   Say(StringFormat("%I64d lost connections from minute %d to minute %d of the next hour, in %.0f s",trials,LostFrom,LostTo,(GetTickCount64()-begin)/1000.0));
   for(int f=0;f<NT;f++) Say(StringFormat("   %s: MetaTrader asked for a full calculation %I64d times directly after the filling, %I64d times with a later price, %I64d times not at all",EnumToString(tfs[f]),full0[f],full1[f],fullNo[f]));
   Say(StringFormat("   at these full calculations the last closed hour had its final price already %I64d times, still the old one %I64d times, was not available %I64d times",h1ok,h1old,h1no));
   for(int i=0;i<ni;i++) Say(StringFormat("   version %s: other answer than without a gap before the filling %I64d times; after the filling the same again with the first price %I64d times, later %I64d, not within 40 prices %I64d\r\n%s",nm[i],bad0[i],right1[i],later[i],never[i],ex[i]));
   Say(StringFormat("%I64d hours in which the prices from minute %d on and the first price of the next hour arrived at once (fewer calculations than prices in %I64d of them, %.1f calculations on average)",batchHours,BatchFrom,batchSame,batchHours>0 ? (double)batchCalls/batchHours : 0)); Say(StringFormat("prices not worked through within 20 s: %d times",g_late));
   for(int i=0;i<ni;i++) Say(StringFormat("   version %s: other values than with every price in %I64d of them\r\n%s",nm[i],batchBad[i],bex[i]));
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
