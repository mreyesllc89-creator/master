// How long does MetaTrader need for one new price: with empty charts, with the indicator, and with parts of its display switched off?
// Sends a block of real ticks and waits until the 1-minute candle holds the last one.
#property script_show_inputs
input string SymName="XAUUSD_LW4";
input string TicksFile="fgf_xau_ticks_lw1.bin";
input int    Block=200;
input string OutTag="fgf_speed";
#define IND "FGF\\FlashGold_Direction_Filter_v1_2"
string g_out="";
void Say(const string s){ g_out+=s+"\r\n"; Print(s); int o=FileOpen(OutTag+"_log.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o);} }
MqlTick all[]; int n=0,pos=0;
bool Caught(const int last,const int maxMs,ulong &us)
  {
   ulong a=GetMicrosecondCount(); double lc[1]; datetime lb[1];
   while(GetMicrosecondCount()-a<(ulong)maxMs*1000)
     {
      if(CopyClose(SymName,PERIOD_M1,0,1,lc)==1 && CopyTime(SymName,PERIOD_M1,0,1,lb)==1 && lb[0]==all[last].time-all[last].time%60 && MathAbs(lc[0]-all[last].bid)<0.005){ us=GetMicrosecondCount()-a; return true; }
      Sleep(1);
     }
   us=GetMicrosecondCount()-a; return false;
  }
//--- one block: ticks whose last price differs from the one before, so that "arrived" can be seen
void Run(const string name)
  {
   int e=pos+Block; while(e<n-1 && all[e-1].bid==all[e-2].bid) e++;
   MqlTick part[]; ArrayCopy(part,all,0,pos,e-pos); ulong us=0,t0=GetMicrosecondCount();
   int r=CustomTicksAdd(SymName,part); bool ok=Caught(e-1,60000,us); us=GetMicrosecondCount()-t0;
   Say(StringFormat("%-46s %d ticks sent, all in the candle after %.0f ms = %.1f ms per price%s",name,r,us/1000.0,us/1000.0/(e-pos),ok ? "" : "  (NOT within 60 s)"));
   pos=e; Sleep(300);
  }
long Chart(const ENUM_TIMEFRAMES tf,const int kind)   // 0 no indicator, 1 default, 2 no status box, 3 status box only, 4 the lighter copy
  {
   long c=ChartOpen(SymName,tf); Sleep(700); ChartSetInteger(c,CHART_SCALE,3);
   if(kind>0)
     {
      int h=kind==4 ? iCustom(SymName,tf,"FGF\\FGF_fast") : kind==1 ? iCustom(SymName,tf,IND) : kind==2 ? iCustom(SymName,tf,IND,"",true,PERIOD_H1,0,0,60,1,0,0.25,true,true,true,true,true,true,false) :
                      iCustom(SymName,tf,IND,"",true,PERIOD_H1,0,0,60,1,0,0.25,true,true,true,false,false,false,true);
      ChartIndicatorAdd(c,0,h); IndicatorRelease(h);
      for(int w=0; w<600; w++){ if(ObjectsTotal(c,0)>0) break; Sleep(50); }
     }
   Sleep(1200); return c;
  }
void OnStart()
  {
   long c0=ChartFirst(),l0[]; int n0=0;
   while(c0>=0){ if(c0!=ChartID()){ ArrayResize(l0,n0+1); l0[n0++]=c0; } c0=ChartNext(c0); }
   for(int i0=0; i0<n0; i0++) ChartClose(l0[i0]);
   SymbolSelect(SymName,true);
   int f=FileOpen(TicksFile,FILE_READ|FILE_BIN|FILE_SHARE_READ); if(f==INVALID_HANDLE){ Say("no ticks file"); return; }
   n=(int)FileReadArray(f,all,0,3000*10); FileClose(f);
   long a[3];
   Run("no gold chart open");
   a[0]=Chart(PERIOD_M15,0); Run("one M15 chart, no indicator"); Run("one M15 chart, no indicator (again)"); ChartClose(a[0]); Sleep(500);
   a[0]=Chart(PERIOD_M15,1); Run("one M15 chart, indicator with default inputs"); Run("one M15 chart, indicator (again)"); ChartClose(a[0]); Sleep(500);
   a[0]=Chart(PERIOD_M15,2); Run("one M15 chart, indicator without status box"); Run("   (again)"); ChartClose(a[0]); Sleep(500);
   a[0]=Chart(PERIOD_M15,3); Run("one M15 chart, status box only"); Run("   (again)"); ChartClose(a[0]); Sleep(500);
   //--- calculated through iCustom only, nothing drawn
   int h=iCustom(SymName,PERIOD_M15,IND); Sleep(2500); Run("calculated only, not on a chart"); IndicatorRelease(h); Sleep(500);
   a[0]=Chart(PERIOD_M5,1); a[1]=Chart(PERIOD_M15,1); a[2]=Chart(PERIOD_H4,1); Run("three charts with the indicator"); Run("   (again)");
   for(int i=0; i<3; i++) ChartClose(a[i]);
   Sleep(800);
   a[0]=Chart(PERIOD_M15,4); Run("one M15 chart, lighter copy"); Run("   (again)"); ChartClose(a[0]); Sleep(500);
   a[0]=Chart(PERIOD_M5,4); a[1]=Chart(PERIOD_M15,4); a[2]=Chart(PERIOD_H4,4); Run("three charts with the lighter copy"); Run("   (again)");
   for(int i=0; i<3; i++) ChartClose(a[i]);
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
