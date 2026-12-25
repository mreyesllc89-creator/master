// Which copy of the indicator does a program get when it loads it by its plain file name, as the robot does? No trading.
#property script_show_inputs
input string Name="FlashGold_Direction_Filter_v1_2"; input string OutTag="fgf_which";
void OnStart()
  {
   string s; ResetLastError(); int h=iCustom(_Symbol,PERIOD_M3,Name);
   if(h==INVALID_HANDLE) s=StringFormat("not found, error %d",GetLastError());
   else
     {
      long c=ChartOpen(_Symbol,PERIOD_M3); bool ok=false; for(int k=0;k<40 && !ok;k++){ Sleep(250); ok=ChartIndicatorAdd(c,0,h); }
      if(!ok) s=StringFormat("loaded, but not shown: error %d",GetLastError());
      else { Sleep(1500); s="loaded"; for(int i=0;i<ChartIndicatorsTotal(c,0);i++) s+=": "+ChartIndicatorName(c,0,i); }
      ChartClose(c); Sleep(1000);
     }
   Print(s); int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,s+"\r\n"); FileClose(o); }
  }
