// What stays on the chart after quick timeframe clicks? Real prices come in at true speed, the indicator is loaded with a template.
// Then: a calm minute, the indicator is removed, and (KeepOpen) the chart is left open for a restart of MetaTrader.
#property script_show_inputs
input string SymName="XAUUSD_L1";
input string TicksFile="fgf_xau_ticks_s.bin";
input string Template="fgf_swa.tpl"; // chart template that holds the indicator
input int    Clicks=10;
input int    WaitMs=1500;            // time between two clicks
input int    CalmSeconds=60;         // time without clicks afterwards
input bool   Remove=true;            // remove the indicator at the end
input bool   KeepOpen=false;
input string OutTag="fgf_lo1";
string g_out="";
void Say(const string s){ g_out+=s+"\r\n"; Print(s); int o=FileOpen(OutTag+"_log.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o);} }
MqlTick all[]; int n=0,sent=0; ulong t0=0; long base=0;
void Send(void)
  {
   long due=base+(long)(GetTickCount64()-t0); int e=sent; while(e<n && all[e].time_msc<=due) e++;
   if(e>sent){ MqlTick part[]; ArrayCopy(part,all,0,sent,e-sent); CustomTicksAdd(SymName,part); sent=e; }
  }
void Run(const int ms){ ulong a=GetTickCount64(); while(GetTickCount64()-a<(ulong)ms){ Send(); Sleep(10); } }
void Shot(const long c,const string what){ ChartRedraw(c); Run(1500); ChartScreenShot(c,OutTag+"_"+what+".png",1300,620); }
void OnStart()
  {
   long c0=ChartFirst(),l0[]; int n0=0;
   while(c0>=0){ if(c0!=ChartID()){ ArrayResize(l0,n0+1); l0[n0++]=c0; } c0=ChartNext(c0); }
   for(int i0=0; i0<n0; i0++) ChartClose(l0[i0]);
   SymbolSelect(SymName,true);
   int f=FileOpen(TicksFile,FILE_READ|FILE_BIN|FILE_SHARE_READ); if(f==INVALID_HANDLE){ Say("no ticks file"); return; } n=(int)FileReadArray(f,all,0,WHOLE_ARRAY); FileClose(f);
   MqlTick one[1]; one[0]=all[0]; CustomTicksAdd(SymName,one); sent=1; long c=ChartOpen(SymName,PERIOD_M15); Sleep(2000); ChartApplyTemplate(c,Template); ulong w0=GetTickCount64(); int first=-1;
   while(GetTickCount64()-w0<45000){ Sleep(500); if(ChartIndicatorsTotal(c,0)>0 && ObjectsTotal(c,0,OBJ_LABEL)>=18){ first=(int)(GetTickCount64()-w0); break; } }
   Sleep(4000); string name=ChartIndicatorName(c,0,0);
   Say(StringFormat("%s: drawn %d ms after loading; indicators %d, objects %d",name,first,ChartIndicatorsTotal(c,0),ObjectsTotal(c,0)));
   base=all[0].time_msc; t0=GetTickCount64(); Run(10000); Say(StringFormat("10 seconds of prices: indicators %d, objects %d",ChartIndicatorsTotal(c,0),ObjectsTotal(c,0)));
   ENUM_TIMEFRAMES t[10]={PERIOD_M1,PERIOD_M5,PERIOD_M30,PERIOD_H1,PERIOD_H2,PERIOD_H4,PERIOD_H8,PERIOD_D1,PERIOD_H1,PERIOD_M15};
   for(int i=0; i<Clicks; i++){ ChartSetSymbolPeriod(c,SymName,t[i%10]); Run(WaitMs); Say(StringFormat("click %d, %s: indicators %d, objects %d",i+1,EnumToString(t[i%10]),ChartIndicatorsTotal(c,0),ObjectsTotal(c,0))); }
   for(int s=10; s<=CalmSeconds; s+=10){ Run(10000); Say(StringFormat("calm for %d s: indicators %d, objects %d, status box parts %d, prices sent %d",s,ChartIndicatorsTotal(c,0),ObjectsTotal(c,0),ObjectsTotal(c,0,OBJ_LABEL),sent)); }
   Shot(c,"calm"); ChartSaveTemplate(c,OutTag+"_calm.tpl"); Run(3000);
   if(Remove)
     {
      for(int k=ChartIndicatorsTotal(c,0)-1; k>=0; k--){ string q=ChartIndicatorName(c,0,k); bool ok=ChartIndicatorDelete(c,0,q); Say(StringFormat("removed %s: %d",q,ok)); }
      Run(15000); Say(StringFormat("15 s after removing the indicator: indicators %d, objects %d, status box parts %d",ChartIndicatorsTotal(c,0),ObjectsTotal(c,0),ObjectsTotal(c,0,OBJ_LABEL)));
      Shot(c,"removed"); ChartSaveTemplate(c,OutTag+"_removed.tpl"); Run(3000);
     }
   if(!KeepOpen) ChartClose(c);
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
