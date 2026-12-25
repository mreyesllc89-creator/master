// Clicks through the timeframes of one chart several times and checks after every click whether the indicator is still there.
#property script_show_inputs
input string SymName="XAUUSD_2026";
input string Ind="FGF\\FlashGold_Direction_Filter_v1_2";   // or "MA" for MetaTrader's own moving average, as a control
input bool   ByTemplate=true;        // attached through a chart template (as MetaTrader restores a chart), else added by the script
input int    WaitMs=8000;            // time between two clicks
input int    Rounds=1;
input int    MaxSeconds=240;
input string OutTag="fgf_sw";
string g_out="";
void Say(const string s){ g_out+=s+"\r\n"; Print(s); int o=FileOpen(OutTag+"_log.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o);} }
void Add(const long c,const ENUM_TIMEFRAMES tf)
  {
   if(ByTemplate){ ChartApplyTemplate(c,OutTag+".tpl"); return; }
   int h=Ind=="MA" ? iMA(SymName,tf,20,0,MODE_SMA,PRICE_CLOSE) : iCustom(SymName,tf,Ind); ChartIndicatorAdd(c,0,h); IndicatorRelease(h);
  }
void OnStart()
  {
   long c0=ChartFirst(),l0[]; int n0=0;
   while(c0>=0){ if(c0!=ChartID()){ ArrayResize(l0,n0+1); l0[n0++]=c0; } c0=ChartNext(c0); }
   for(int i0=0; i0<n0; i0++) ChartClose(l0[i0]);
   SymbolSelect(SymName,true);
   if(ByTemplate)
     {
      long c=ChartOpen(SymName,PERIOD_M15); Sleep(1500); int h=Ind=="MA" ? iMA(SymName,PERIOD_M15,20,0,MODE_SMA,PRICE_CLOSE) : iCustom(SymName,PERIOD_M15,Ind); bool a=ChartIndicatorAdd(c,0,h); Sleep(1000); bool sv=ChartSaveTemplate(c,OutTag); IndicatorRelease(h); ChartClose(c); Sleep(800);
      Say(StringFormat("template: added %d, saved %d",a,sv));
     }
   long c=ChartOpen(SymName,PERIOD_M15); Sleep(800); Add(c,PERIOD_M15); Sleep(WaitMs);
   Say(StringFormat("%s on M15: indicators %d, objects %d",Ind,ChartIndicatorsTotal(c,0),ObjectsTotal(c,0)));
   ENUM_TIMEFRAMES t[10]={PERIOD_M1,PERIOD_M5,PERIOD_M30,PERIOD_H1,PERIOD_H2,PERIOD_H4,PERIOD_H8,PERIOD_D1,PERIOD_H1,PERIOD_M15};
   ulong t0=GetTickCount64(); int clicks=0,lost=0,blank=0;
   for(int r=0; r<Rounds; r++)
      for(int i=0; i<10 && (GetTickCount64()-t0)/1000<(ulong)MaxSeconds; i++)
        {
         ChartSetSymbolPeriod(c,SymName,t[i]); ulong a=GetTickCount64(); clicks++; int first=-1;
         while(GetTickCount64()-a<(ulong)WaitMs){ if(first<0 && GetTickCount64()-a>200 && ChartPeriod(c)==t[i] && ChartIndicatorsTotal(c,0)>0 && (Ind=="MA" || ObjectsTotal(c,0)>0)) first=(int)(GetTickCount64()-a); Sleep(20); }
         int k=ChartIndicatorsTotal(c,0),ob=ObjectsTotal(c,0);
         Say(StringFormat("round %d, %s: indicators on the chart %d, objects %d, there after %d ms, chart period %s",r+1,EnumToString(t[i]),k,ob,first,EnumToString(ChartPeriod(c))));
         if(k==0){ lost++; Add(c,t[i]); Sleep(WaitMs); Say(StringFormat("   LOST; added again: indicators %d, objects %d",ChartIndicatorsTotal(c,0),ObjectsTotal(c,0))); }
         else if(ob==0 && Ind!="MA") blank++;
        }
   Say(StringFormat("SUMMARY %s, by template %d, %d ms between clicks: %d clicks, indicator lost %d times, there but nothing drawn %d times",Ind,ByTemplate,WaitMs,clicks,lost,blank));
   ChartClose(c);
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
