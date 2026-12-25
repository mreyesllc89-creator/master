// prices come in, nobody touches the chart: how many chart events does an indicator get?
#property script_show_inputs
input string SymName="XAUUSD_R8"; input string TicksFile="fgf_xau_ticks_s.bin"; input int PerSecond=20; input int Seconds=60; input string OutTag="fgf_evtick";
string g_out=""; void Say(const string s){ g_out+=s+"\r\n"; Print(s); }
double G(const string k){ return GlobalVariableGet("e2_"+k); }
void OnStart()
  {
   MqlTick all[]; SymbolSelect(SymName,true); int f=FileOpen(TicksFile,FILE_READ|FILE_BIN|FILE_SHARE_READ); int nt=(int)FileReadArray(f,all,0,WHOLE_ARRAY); FileClose(f); int at=0;
   Say(StringFormat("%d prices in the file, from %s to %s",nt,TimeToString(all[0].time,TIME_DATE|TIME_SECONDS),TimeToString(all[nt-1].time,TIME_DATE|TIME_SECONDS)));
   ENUM_TIMEFRAMES tf[2]={PERIOD_M1,PERIOD_M15};
   for(int k=0; k<2; k++)
     {
      long c=ChartOpen(SymName,tf[k]); Sleep(1500); int h=iCustom(SymName,tf[k],"FGF\\EvLog2"); ChartIndicatorAdd(c,0,h); ChartSetInteger(c,CHART_AUTOSCROLL,true); ChartNavigate(c,CHART_END,0); Sleep(4000);
      string key[7]={"n","calc","bar","size","range","first","nothing"}; double a[7],b[7]; for(int i=0; i<7; i++) a[i]=G(key[i]);
      Sleep(6000); for(int i=0; i<7; i++) b[i]=G(key[i]); Say(StringFormat("%s, 6 seconds without prices: %.0f events",EnumToString(tf[k]),b[0]-a[0]));
      for(int i=0; i<7; i++) a[i]=b[i]; ulong t0=GetTickCount64(); int sent=0;
      while(GetTickCount64()-t0<(ulong)Seconds*1000 && at<nt){ int due=(int)((GetTickCount64()-t0)*PerSecond/1000); if(due>sent){ MqlTick p[]; int m=MathMin(due-sent,nt-at); ArrayCopy(p,all,0,at,m); CustomTicksAdd(SymName,p); at+=m; sent+=m; } Sleep(10); }
      Sleep(1500); for(int i=0; i<7; i++) b[i]=G(key[i]);
      Say(StringFormat("%s, %d prices in %d seconds: %.0f calculations, %.0f new candles, %.0f events (chart size changed %.0f, price range %.0f, first candle %.0f, nothing %.0f)",EnumToString(tf[k]),sent,Seconds,b[1]-a[1],b[2]-a[2],b[0]-a[0],b[3]-a[3],b[4]-a[4],b[5]-a[5],b[6]-a[6]));
      ChartClose(c); Sleep(500);
     }
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
