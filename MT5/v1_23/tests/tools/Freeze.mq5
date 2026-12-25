// When does a chart stop answering? Real prices come in all the time; the indicator is loaded with a template.
#property script_show_inputs
input string SymName="XAUUSD_N1";
input string Cases="1;2;3;4";
input int    Seconds=12;
input int    Rounds=8;               // case 8 and 9
input string TicksFile="fgf_xau_ticks_s.bin";
input string OutTag="fgf_frz";
string g_out=""; void Say(const string s){ g_out+=s+"\r\n"; Print(s); int o=FileOpen(OutTag+"_log.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o);} }
MqlTick all[]; int nt=0,sent=0; ulong t0=0; long base=0;
void Send(void){ long due=base+(long)(GetTickCount64()-t0); int e=sent; while(e<nt && all[e].time_msc<=due) e++; if(e>sent){ MqlTick part[]; ArrayCopy(part,all,0,sent,e-sent); CustomTicksAdd(SymName,part); sent=e; } }
void Run(const int ms){ ulong a=GetTickCount64(); while(GetTickCount64()-a<(ulong)ms){ Send(); Sleep(10); } }
bool Ask(const long c,double &ms){ ulong u=GetMicrosecondCount(); ResetLastError(); ObjectsTotal(c,0); int e=GetLastError(); ms=(GetMicrosecondCount()-u)/1000.0; return e!=4102 && ms<2500; }
ENUM_TIMEFRAMES TF[8]={PERIOD_M1,PERIOD_M5,PERIOD_M30,PERIOD_H1,PERIOD_H2,PERIOD_H4,PERIOD_D1,PERIOD_M15};
//--- the script asks as well
void One(const string name,const string tpl,const int pause,const int clickMs)
  {
   long c=ChartOpen(SymName,PERIOD_M15); Run(1200); if(tpl!="") ChartApplyTemplate(c,tpl); GlobalVariableSet("ask_rounds",0); Run(1000);
   ulong a=GetTickCount64(),next=a+300; long n=0; int silent=0,first=-1,k=0,clicks=0,atClick=-1; double worst=0,ms=0;
   while(GetTickCount64()-a<(ulong)Seconds*1000 && silent<4)
     {
      Send(); if(clickMs>0 && GetTickCount64()>next){ ChartSetSymbolPeriod(c,SymName,TF[k++%8]); clicks++; next=GetTickCount64()+clickMs; }
      n++; if(!Ask(c,ms)){ if(silent++==0){ first=(int)(GetTickCount64()-a); atClick=clicks; } } worst=MathMax(worst,ms); if(pause>0) Sleep(pause);
     }
   Say(StringFormat("%s: %I64d questions from the script, %.0f rounds of the asking indicator, %d clicks; no answer %d times (first after %d ms, after click %d), worst %.1f ms",name,n,GlobalVariableGet("ask_rounds"),clicks,silent,first,atClick,worst)); ChartClose(c); Run(1500);
  }
//--- nobody asks but the indicator itself; one question at the very end of each round
void Quiet(const string name,const string tpl)
  {
   int frozen=0,clicks=0; double ms=0,worst=0; MathSrand(GetTickCount()); string objs="";
   for(int r=0; r<Rounds; r++)
     {
      long c=ChartOpen(SymName,PERIOD_M15); Run(900); ChartApplyTemplate(c,tpl); Run(1500);
      for(int i=0; i<25; i++){ ChartSetSymbolPeriod(c,SymName,TF[MathRand()%8]); clicks++; Run(40+MathRand()%500); }
      Run(2500); bool ok=Ask(c,ms); worst=MathMax(worst,ms); if(!ok) frozen++; objs+=IntegerToString(ok ? ObjectsTotal(c,0) : -1)+" "; ChartClose(c); Run(500);
     }
   Say(StringFormat("%s: %d charts, %d quick clicks, nobody else asks: %d charts frozen, longest answer %.1f ms, objects at the end: %s",name,Rounds,clicks,frozen,worst,objs));
  }
void OnStart()
  {
   long c0=ChartFirst(),l0[]; int n0=0; while(c0>=0){ if(c0!=ChartID()){ ArrayResize(l0,n0+1); l0[n0++]=c0; } c0=ChartNext(c0); } for(int i0=0; i0<n0; i0++) ChartClose(l0[i0]);
   SymbolSelect(SymName,true); int f=FileOpen(TicksFile,FILE_READ|FILE_BIN|FILE_SHARE_READ); nt=(int)FileReadArray(f,all,0,WHOLE_ARRAY); FileClose(f); base=all[0].time_msc; t0=GetTickCount64(); Send();
   if(StringFind(Cases,"1")>=0) One("1 script alone","",0,0);
   if(StringFind(Cases,"2")>=0) One("2 script and asking indicator, questions only","ask_q.tpl",0,0);
   if(StringFind(Cases,"3")>=0) One("3 script and asking indicator, questions and commands","ask_qc.tpl",0,0);
   if(StringFind(Cases,"4")>=0) One("4 script and asking indicator, questions and commands, clicks","ask_qc.tpl",10,300);
   if(StringFind(Cases,"5")>=0) One("5 script and asking indicator, few questions, clicks","ask_few.tpl",10,300);
   if(StringFind(Cases,"6")>=0) One("6 script and version 1.23, clicks","fgf_n1.tpl",10,300);
   if(StringFind(Cases,"7")>=0) One("7 script and version 1.22, clicks","fgf_swa.tpl",10,300);
   for(int r=1; r<=3; r++)
     {
      if(StringFind(Cases,"a")>=0) One("a script asks without a pause, version 1.23, round "+IntegerToString(r),"fgf_n1.tpl",0,0);
      if(StringFind(Cases,"b")>=0) One("b script asks without a pause, version 1.22, round "+IntegerToString(r),"fgf_swa.tpl",0,0);
     }
   if(StringFind(Cases,"8")>=0) Quiet("8 version 1.23","fgf_n1.tpl");
   if(StringFind(Cases,"9")>=0) Quiet("9 version 1.22","fgf_swa.tpl");
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
