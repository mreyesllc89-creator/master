// opens charts with the indicator, clicks through timeframes, leaves them open; MetaTrader is closed afterwards and saves them in its profile
#property script_show_inputs
input string SymName="XAUUSD_N1";
input string Template="fgf_swa.tpl";
input int    Charts=2;
input int    Clicks=6;
input int    GapMs=1500;
input int    Calm=12;
input string TicksFile="fgf_xau_ticks_s.bin";
input string OutTag="fgf_prep";
MqlTick all[]; int nt=0,sent=0; ulong t0=0; long base=0;
void Send(void){ long due=base+(long)(GetTickCount64()-t0); int e=sent; while(e<nt && all[e].time_msc<=due) e++; if(e>sent){ MqlTick part[]; ArrayCopy(part,all,0,sent,e-sent); CustomTicksAdd(SymName,part); sent=e; } }
void Run(const int ms){ ulong a=GetTickCount64(); while(GetTickCount64()-a<(ulong)ms){ Send(); Sleep(10); } }
void OnStart()
  {
   long c0=ChartFirst(),l0[]; int n0=0; while(c0>=0){ if(c0!=ChartID()){ ArrayResize(l0,n0+1); l0[n0++]=c0; } c0=ChartNext(c0); } for(int i0=0; i0<n0; i0++) ChartClose(l0[i0]);
   SymbolSelect(SymName,true); int f=FileOpen(TicksFile,FILE_READ|FILE_BIN|FILE_SHARE_READ); nt=(int)FileReadArray(f,all,0,WHOLE_ARRAY); FileClose(f); base=all[0].time_msc; t0=GetTickCount64(); Send();
   ENUM_TIMEFRAMES tf[7]={PERIOD_M5,PERIOD_M30,PERIOD_H1,PERIOD_H4,PERIOD_M1,PERIOD_H1,PERIOD_M15}; long c[8]; string s="";
   for(int i=0; i<Charts; i++){ c[i]=ChartOpen(SymName,PERIOD_M15); Run(1000); ChartApplyTemplate(c[i],Template); } Run(9000);
   for(int k=0; k<Clicks; k++) for(int i=0; i<Charts; i++){ ChartSetSymbolPeriod(c[i],SymName,tf[(k+i)%7]); Run(GapMs/Charts); }
   Run(Calm*1000); for(int i=0; i<Charts; i++) s+=StringFormat("chart %d: %d objects, %d status boxes; ",i+1,ObjectsTotal(c[i],0),ObjectsTotal(c[i],0,OBJ_RECTANGLE_LABEL));
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,s+"\r\n"); FileClose(o); }
  }
