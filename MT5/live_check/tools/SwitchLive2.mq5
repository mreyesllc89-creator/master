// Clicks through the timeframes of one chart while real prices come in at true speed. MetaTrader itself loads the indicator with a chart
// template, as it does for a user, and the clicks start only when it is drawn. Is it still there after every click?
#property script_show_inputs
input string SymName="XAUUSD_S1";
input string TicksFile="fgf_xau_ticks_s.bin";
input string Ind="FGF\\FlashGold_Direction_Filter_v1_2";   // or "MA" for MetaTrader's own moving average, as a control
input string Template="fgf_swa.tpl"; // chart template that holds the indicator
input int    WaitMs=4000;            // time between two clicks
input int    MaxSeconds=100;
input string OutTag="fgf_sl1";
string g_out="";
void Say(const string s){ g_out+=s+"\r\n"; Print(s); int o=FileOpen(OutTag+"_log.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o);} }
MqlTick all[]; int n=0,sent=0; ulong t0=0; long base=0; ulong longest=0;
void Send(void)
  {
   long due=base+(long)(GetTickCount64()-t0); int e=sent; while(e<n && all[e].time_msc<=due) e++;
   if(e>sent){ MqlTick part[]; ArrayCopy(part,all,0,sent,e-sent); CustomTicksAdd(SymName,part); sent=e; }
  }
//--- wait and keep the prices coming; returns after how many ms the indicator was there with its drawings (-1 = never)
int Wait(const long c,const ENUM_TIMEFRAMES tf,const int ms)
  {
   ulong a=GetTickCount64(); int first=-1;
   while(GetTickCount64()-a<(ulong)ms)
     {
      Send();
      if(first<0 && GetTickCount64()-a>200)
        {
         ulong q=GetTickCount64(); bool ok=ChartPeriod(c)==tf && ChartIndicatorsTotal(c,0)>0 && (Ind=="MA" || ObjectsTotal(c,0,OBJ_LABEL)>=18); q=GetTickCount64()-q; longest=MathMax(longest,q);
         if(ok) first=(int)(GetTickCount64()-a);
        }
      Sleep(10);
     }
   return first;
  }
void OnStart()
  {
   long c0=ChartFirst(),l0[]; int n0=0;
   while(c0>=0){ if(c0!=ChartID()){ ArrayResize(l0,n0+1); l0[n0++]=c0; } c0=ChartNext(c0); }
   for(int i0=0; i0<n0; i0++) ChartClose(l0[i0]);
   SymbolSelect(SymName,true);
   int f=FileOpen(TicksFile,FILE_READ|FILE_BIN|FILE_SHARE_READ); if(f==INVALID_HANDLE){ Say("no ticks file"); return; } n=(int)FileReadArray(f,all,0,WHOLE_ARRAY); FileClose(f);
   //--- one price, so that the chart is alive; then the template; then wait until the drawing is there
   MqlTick one[1]; one[0]=all[0]; CustomTicksAdd(SymName,one); sent=1; long c=ChartOpen(SymName,PERIOD_M15); Sleep(2000); bool sv=ChartApplyTemplate(c,Template); ulong w0=GetTickCount64(); int first=-1;
   while(GetTickCount64()-w0<45000){ Sleep(500); if(ChartIndicatorsTotal(c,0)>0 && (Ind=="MA" || ObjectsTotal(c,0,OBJ_LABEL)>=18)){ first=(int)(GetTickCount64()-w0); break; } }
   Sleep(4000); Say(StringFormat("%s on M15 by template %d: drawn %d ms after loading; indicators %d, objects %d",Ind,sv,first,ChartIndicatorsTotal(c,0),ObjectsTotal(c,0)));
   base=all[0].time_msc; t0=GetTickCount64(); first=Wait(c,PERIOD_M15,10000); Say(StringFormat("10 seconds of prices: indicators %d, objects %d, prices sent %d",ChartIndicatorsTotal(c,0),ObjectsTotal(c,0),sent));
   ENUM_TIMEFRAMES t[10]={PERIOD_M1,PERIOD_M5,PERIOD_M30,PERIOD_H1,PERIOD_H2,PERIOD_H4,PERIOD_H8,PERIOD_D1,PERIOD_H1,PERIOD_M15};
   ulong b=GetTickCount64(); int clicks=0,lost=0,blank=0,sum=0,worst=0;
   for(int i=0; (GetTickCount64()-b)/1000<(ulong)MaxSeconds; i++)
     {
      ENUM_TIMEFRAMES p=t[i%10]; ulong q=GetTickCount64(); ChartSetSymbolPeriod(c,SymName,p); clicks++; first=Wait(c,p,WaitMs); int k=ChartIndicatorsTotal(c,0),ob=ObjectsTotal(c,0);
      Say(StringFormat("click %d, %s: indicators %d, objects %d, box there after %d ms, step took %d ms, prices sent %d",clicks,EnumToString(p),k,ob,first,(int)(GetTickCount64()-q),sent));
      if(k==0){ lost++; ChartApplyTemplate(c,Template); first=Wait(c,p,WaitMs+4000); Say(StringFormat("   LOST; added again: indicators %d, objects %d, box after %d ms",ChartIndicatorsTotal(c,0),ObjectsTotal(c,0),first)); }
      else if(first<0) blank++; else { sum+=first; worst=MathMax(worst,first); }
     }
   int good=clicks-lost-blank;
   Say(StringFormat("SUMMARY %s, prices coming in, %d ms between clicks: %d clicks, indicator lost %d times, there but without its box within the time %d times, else box after %d ms on average, worst %d ms; longest wait for one question to the chart %d ms",Ind,WaitMs,clicks,lost,blank,good>0 ? sum/good : -1,worst,(int)longest));
   ChartClose(c);
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
