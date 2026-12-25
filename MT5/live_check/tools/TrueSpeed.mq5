// Real gold prices at the speed they really came. How far do the candles and the status box lag behind, and when does a new signal show up?
#property script_show_inputs
input string SymName="XAUUSD_T1";
input string TicksFile="fgf_xau_ticks_t3.bin";
input string Ind="FGF\\FlashGold_Direction_Filter_v1_2";
input string ChartList="M15";            // timeframes, separated by commas; the first one is on top
input string FeedTo="2026.12.21 03:01";
input string ShotAt="02:59:58;03:00:04;03:00:20;03:00:50";
input string OutTag="fgf_ts1";
#define MAXC 4
string g_out="";
void Say(const string s){ g_out+=s+"\r\n"; Print(s); int o=FileOpen(OutTag+"_log.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o);} }
ENUM_TIMEFRAMES Tf(const string s){ if(s=="M1") return PERIOD_M1; if(s=="M5") return PERIOD_M5; if(s=="M15") return PERIOD_M15; if(s=="M30") return PERIOD_M30; if(s=="H1") return PERIOD_H1; if(s=="H4") return PERIOD_H4; return PERIOD_D1; }
long cid[MAXC]; int nc=0; ENUM_TIMEFRAMES tf[MAXC]; string cellPrice[MAXC],cellSignal[MAXC];
//--- names of the two labels that hold the price and the signal text
void FindCells(const int k)
  {
   cellPrice[k]=""; cellSignal[k]="";
   for(int i=ObjectsTotal(cid[k],0,OBJ_LABEL)-1; i>=0; i--)
     {
      string nm=ObjectName(cid[k],i,0,OBJ_LABEL),tx=ObjectGetString(cid[k],nm,OBJPROP_TEXT),p[]; int m=StringSplit(nm,'_',p); if(m<3) continue;
      int slot=(int)StringToInteger(p[m-2]); string next=StringSubstr(nm,0,StringLen(nm)-StringLen(p[m-2])-StringLen(p[m-1])-1)+IntegerToString(slot+1)+"_"+p[m-1];
      if(tx=="Price now") cellPrice[k]=next; if(StringFind(tx,"Signal (server")==0) cellSignal[k]=next;
     }
  }
MqlTick all[]; ulong sentAt[]; int n=0,sent=0;
//--- milliseconds since the price x was sent (the latest sending of it); -1 = never sent
double Age(const double x,const ulong now){ for(int i=sent-1; i>=0 && i>sent-4000; i--) if(MathAbs(all[i].bid-x)<0.005) return (double)(now-(i+1<sent ? sentAt[i+1] : now)); return -1; }
void Stat(const string nm,double &a[])
  {
   int m=ArraySize(a); if(m<1){ Say(nm+": no samples"); return; } double b[]; ArrayCopy(b,a); ArraySort(b); int over1=0,over5=0; for(int i=0; i<m; i++){ if(b[i]>1000) over1++; if(b[i]>5000) over5++; }
   Say(StringFormat("%s: %d looks, half of them at most %.0f ms behind, 95 of 100 at most %.0f ms, worst %.0f ms; more than 1 s behind in %.0f %%, more than 5 s in %.0f %%",nm,m,b[m/2],b[(int)(m*0.95)],b[m-1],100.0*over1/m,100.0*over5/m));
  }
void OnStart()
  {
   long c0=ChartFirst(),l0[]; int n0=0;
   while(c0>=0){ if(c0!=ChartID()){ ArrayResize(l0,n0+1); l0[n0++]=c0; } c0=ChartNext(c0); }
   for(int i0=0; i0<n0; i0++) ChartClose(l0[i0]);
   SymbolSelect(SymName,true);
   int f=FileOpen(TicksFile,FILE_READ|FILE_BIN|FILE_SHARE_READ); if(f==INVALID_HANDLE){ Say("no ticks file"); return; }
   n=(int)FileReadArray(f,all,0,WHOLE_ARRAY); FileClose(f); long to=(long)StringToTime(FeedTo)*1000; while(n>0 && all[n-1].time_msc>=to) n--; ArrayResize(sentAt,n);
   string p[]; nc=MathMin(MAXC,StringSplit(ChartList,',',p));
   for(int k=nc-1; k>=0; k--)
     {
      tf[k]=Tf(p[k]); cid[k]=ChartOpen(SymName,tf[k]); Sleep(700); ChartSetInteger(cid[k],CHART_SCALE,3); ChartSetInteger(cid[k],CHART_SHOW_GRID,false); ChartSetInteger(cid[k],CHART_SHIFT,true); ChartSetInteger(cid[k],CHART_AUTOSCROLL,true); ChartSetInteger(cid[k],CHART_SHOW_VOLUMES,CHART_VOLUME_HIDE);
      int h=iCustom(SymName,tf[k],Ind); ChartIndicatorAdd(cid[k],0,h); IndicatorRelease(h);
     }
   ulong w0=GetTickCount64(); for(int k=0; k<nc; k++) while(GetTickCount64()-w0<60000 && ObjectsTotal(cid[k],0,OBJ_LABEL)<18) Sleep(100);
   Sleep(1500); for(int k=0; k<nc; k++) FindCells(k);
   Say(StringFormat("%s on %d chart(s) %s, ready after %d ms; sending %d real prices from %s to %s at true speed",Ind,nc,ChartList,(int)(GetTickCount64()-w0),n,TimeToString(all[0].time,TIME_DATE|TIME_SECONDS),TimeToString(all[n-1].time,TIME_DATE|TIME_SECONDS)));
   string st[]; int ns=StringSplit(ShotAt,';',st),shot=0; string day=TimeToString(all[0].time,TIME_DATE)+" ";
   double lagC[],lagB[MAXC*8000]; int nb[MAXC]; ArrayInitialize(nb,0); string sig[MAXC]; for(int k=0; k<nc; k++) sig[k]=ObjectGetString(cid[k],cellSignal[k],OBJPROP_TEXT);
   datetime hour=(datetime)((long)StringToTime(FeedTo)/3600*3600); ulong hourAt=0; bool told[MAXC]; ArrayInitialize(told,false);
   ulong t0=GetTickCount64(),look=t0; long base=all[0].time_msc;
   while((sent<n || GetTickCount64()-look<1) && !IsStopped())
     {
      ulong now=GetTickCount64(); long due=base+(long)(now-t0); int e=sent; while(e<n && all[e].time_msc<=due) e++;
      if(e>sent)
        {
         MqlTick part[]; ArrayCopy(part,all,0,sent,e-sent); CustomTicksAdd(SymName,part);
         for(int i=sent; i<e; i++){ sentAt[i]=now; if(hourAt==0 && all[i].time>=hour) hourAt=now; } sent=e;
        }
      if(now-look>=200)
        {
         look=now; double c[1];
         if(CopyClose(SymName,PERIOD_M1,0,1,c)==1){ double a=Age(c[0],GetTickCount64()); if(a>=0){ int m=ArraySize(lagC); ArrayResize(lagC,m+1,4000); lagC[m]=a; } }
         int k=(int)((now/200)%nc);
         for(int q=0; q<nc; q++) if(cellPrice[q]=="" && ObjectsTotal(cid[q],0,OBJ_LABEL)>=18){ FindCells(q); if(hourAt==0) sig[q]=ObjectGetString(cid[q],cellSignal[q],OBJPROP_TEXT); Say(StringFormat("%s: status box first seen %d ms after the first price",EnumToString(tf[q]),(int)(now-t0))); }
         double x=cellPrice[k]=="" ? 0 : StringToDouble(ObjectGetString(cid[k],cellPrice[k],OBJPROP_TEXT)); double a=x>0 ? Age(x,GetTickCount64()) : -1; if(a>=0 && nb[k]<8000) lagB[k*8000+nb[k]++]=a;
         for(int q=0; q<nc; q++) if(hourAt>0 && !told[q] && cellSignal[q]!=""){ string s=ObjectGetString(cid[q],cellSignal[q],OBJPROP_TEXT); if(s!=sig[q] && s!=""){ told[q]=true; Say(StringFormat("%s: new signal on the chart %d ms after the first price of the new hour: %s  (before: %s)",EnumToString(tf[q]),(int)(GetTickCount64()-hourAt),s,sig[q])); } }
        }
      if(shot<ns && all[MathMax(0,sent-1)].time>=StringToTime(day+st[shot])) { for(int k=0; k<nc; k++) ChartScreenShot(cid[k],StringFormat("%s_%s_%d.png",OutTag,EnumToString(tf[k]),shot+1),(int)ChartGetInteger(cid[k],CHART_WIDTH_IN_PIXELS)+70,(int)ChartGetInteger(cid[k],CHART_HEIGHT_IN_PIXELS,0),ALIGN_RIGHT); shot++; }
      Sleep(5);
     }
   ulong end=GetTickCount64(); double c[1]; int caught=-1; while(GetTickCount64()-end<90000){ if(CopyClose(SymName,PERIOD_M1,0,1,c)==1 && MathAbs(c[0]-all[n-1].bid)<0.005){ caught=(int)(GetTickCount64()-end); break; } Sleep(5); }
   Say(StringFormat("all prices sent in %.1f s; the candles had the last one %d ms later",(end-t0)/1000.0,caught));
   Stat("candles",lagC); for(int k=0; k<nc; k++){ double b[]; ArrayResize(b,nb[k]); for(int i=0; i<nb[k]; i++) b[i]=lagB[k*8000+i]; Stat("status box "+EnumToString(tf[k]),b); }
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
