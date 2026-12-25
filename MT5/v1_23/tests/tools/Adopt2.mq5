// A chart with two sets of old drawings of 1.22 and no indicator (the user has removed it): does adding 1.23 once clean the chart, and is it empty after removing 1.23 again?
#property script_show_inputs
input string SymName="XAUUSD_R7"; input string Template="fgf_left.tpl"; input string NewInd="FGF\\FGF_123"; input string TicksFile="fgf_xau_ticks_s.bin"; input string OutTag="fgf_adopt2";
string g_out=""; void Say(const string s){ g_out+=s+"\r\n"; Print(s); int o=FileOpen(OutTag+"_log.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); } }
long c; MqlTick all_[]; int nt=0,at=0;
void Feed(void){ if(at<nt){ MqlTick p[1]; p[0]=all_[at++]; CustomTicksAdd(SymName,p); } }
void Run(const int ms){ ulong a=GetTickCount64(); while(GetTickCount64()-a<(ulong)ms){ Feed(); Sleep(250); } }
void Count(int &old,int &all,int &boxes){ old=0; all=ObjectsTotal(c); boxes=ObjectsTotal(c,0,OBJ_RECTANGLE_LABEL); for(int i=0;i<all;i++) if(StringFind(ObjectName(c,i),"FGF12_")==0) old++; }
void OnStart()
  {
   SymbolSelect(SymName,true); int old,all,boxes; int f=FileOpen(TicksFile,FILE_READ|FILE_BIN|FILE_SHARE_READ); nt=(int)FileReadArray(f,all_,0,WHOLE_ARRAY); FileClose(f);
   for(int r=0;r<2;r++)
     {
      c=ChartOpen(SymName,r==0 ? PERIOD_M15 : PERIOD_H1); Run(1500); ChartApplyTemplate(c,Template); Run(8000);
      Count(old,all,boxes); Say(StringFormat("%s, no indicator on the chart (%d): %d objects, %d of them old drawings, %d status boxes",EnumToString(ChartPeriod(c)),ChartIndicatorsTotal(c,0),all,old,boxes));
      int h=iCustom(SymName,ChartPeriod(c),NewInd); ulong a=GetTickCount64(); bool ok=h!=INVALID_HANDLE && ChartIndicatorAdd(c,0,h); double clean=-1; while(GetTickCount64()-a<60000){ Run(400); Count(old,all,boxes); if(old==0 && boxes==1 && all>50){ clean=(GetTickCount64()-a)/1000.0; break; } }
      Run(3000); Count(old,all,boxes); Say(StringFormat("   1.23 added (%s): clean after %.1f s; %d objects, %d old drawings, %d status box",ok ? "yes" : "NO",clean,all,old,boxes));
      for(int i=ChartIndicatorsTotal(c,0)-1;i>=0;i--) ChartIndicatorDelete(c,0,ChartIndicatorName(c,0,i)); IndicatorRelease(h); Run(4000); Count(old,all,boxes); Say(StringFormat("   1.23 removed again: %d objects, %d old drawings, %d status boxes",all,old,boxes));
      ChartClose(c); Run(1000);
     }
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
