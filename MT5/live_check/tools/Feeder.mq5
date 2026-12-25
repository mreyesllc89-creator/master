// Only delivers real prices at true speed to a chart that holds the indicator (loaded with a template). It never asks the chart anything,
// so that everything that happens on the chart comes from MetaTrader, the indicator and the mouse.
#property script_show_inputs
input string SymName="XAUUSD_K1";
input string TicksFile="fgf_xau_ticks_s.bin";
input string Template="fgf_swa.tpl"; // chart template that holds the indicator
input int    StartAfter=20;          // seconds until the prices start
input int    Seconds=80;             // seconds with prices
input string OutTag="fgf_k1";
void OnStart()
  {
   long c0=ChartFirst(),l0[]; int n0=0;
   while(c0>=0){ if(c0!=ChartID()){ ArrayResize(l0,n0+1); l0[n0++]=c0; } c0=ChartNext(c0); }
   for(int i0=0; i0<n0; i0++) ChartClose(l0[i0]);
   SymbolSelect(SymName,true); MqlTick all[]; int f=FileOpen(TicksFile,FILE_READ|FILE_BIN|FILE_SHARE_READ); if(f==INVALID_HANDLE) return; int n=(int)FileReadArray(f,all,0,WHOLE_ARRAY),sent=1; FileClose(f);
   MqlTick one[1]; one[0]=all[0]; CustomTicksAdd(SymName,one); long c=ChartOpen(SymName,PERIOD_M15); Sleep(2000); ChartApplyTemplate(c,Template); Sleep(StartAfter*1000);
   int o=FileOpen(OutTag+"_go.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE) FileClose(o);
   long base=all[0].time_msc; ulong t0=GetTickCount64();
   while(GetTickCount64()-t0<(ulong)Seconds*1000)
     {
      long due=base+(long)(GetTickCount64()-t0); int e=sent; while(e<n && all[e].time_msc<=due) e++;
      if(e>sent){ MqlTick part[]; ArrayCopy(part,all,0,sent,e-sent); CustomTicksAdd(SymName,part); sent=e; }
      Sleep(10);
     }
   o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,StringFormat("%d prices sent in %d seconds\r\n",sent,Seconds)); FileClose(o); }
  }
