// After MetaTrader was closed and started again: is the indicator back on the chart, with its drawings?
#property script_show_inputs
input string OutTag="fgf_restart2";
void OnStart()
  {
   string s=""; ulong t0=GetTickCount64();
   for(long c=ChartFirst(); c>=0; c=ChartNext(c))
     {
      if(c==ChartID()) continue;
      int ms=-1; ulong t1=GetTickCount64(); while(GetTickCount64()-t1<45000){ if(ObjectsTotal(c,0,OBJ_LABEL)>0){ ms=(int)(GetTickCount64()-t1); break; } Sleep(50); }
      Sleep(500);
      s+=StringFormat("%s %s: indicators %d (%s), status box after %d ms, %d objects, title row %s\r\n",ChartSymbol(c),EnumToString(ChartPeriod(c)),ChartIndicatorsTotal(c,0),ChartIndicatorName(c,0,0),ms,ObjectsTotal(c,0),ObjectsTotal(c,0,OBJ_LABEL)>0 ? ObjectGetString(c,ObjectName(c,1,0,OBJ_LABEL),OBJPROP_TEXT) : "-");
      ChartRedraw(c); ChartScreenShot(c,OutTag+".png",(int)ChartGetInteger(c,CHART_WIDTH_IN_PIXELS),(int)ChartGetInteger(c,CHART_HEIGHT_IN_PIXELS,0),ALIGN_RIGHT); Sleep(300);
     }
   Print(s); int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,s); FileClose(o); }
  }
