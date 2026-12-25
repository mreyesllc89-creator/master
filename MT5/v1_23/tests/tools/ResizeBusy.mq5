// the window is resized while prices come in: how soon does the status box follow?
#property script_show_inputs
input string SymName="XAUUSD_R8"; input string Template="fgf_n1.tpl"; input string TicksFile="fgf_xau_ticks_s.bin"; input int PerSecond=5; input int Resizes=14; input bool WidthOnly=false; input string OutTag="fgf_rb";
string g_out=""; void Say(const string s){ g_out+=s+"\r\n"; Print(s); int o=FileOpen(OutTag+"_log.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); } }
MqlTick all[]; int nt=0,at=0; ulong t0=0; long c;
void Feed(void){ int due=(int)((GetTickCount64()-t0)*PerSecond/1000); if(due>at && at<nt){ MqlTick p[]; int m=MathMin(due-at,nt-at); ArrayCopy(p,all,0,at,m); CustomTicksAdd(SymName,p); at+=m; } }
void Run(const int ms){ ulong a=GetTickCount64(); while(GetTickCount64()-a<(ulong)ms){ Feed(); Sleep(10); } }
bool Right(int &x,int &bw,int &w){ x=-1; bw=0; w=(int)ChartGetInteger(c,CHART_WIDTH_IN_PIXELS); int n=ObjectsTotal(c,0,OBJ_RECTANGLE_LABEL); if(n!=1) return false; string o=ObjectName(c,0,0,OBJ_RECTANGLE_LABEL); x=(int)ObjectGetInteger(c,o,OBJPROP_XDISTANCE); bw=(int)ObjectGetInteger(c,o,OBJPROP_XSIZE); return MathMax(0,w-bw-6)==x; }
void Window(const int w,const int h){ ChartSetInteger(c,CHART_FLOAT_LEFT,60); ChartSetInteger(c,CHART_FLOAT_TOP,60); ChartSetInteger(c,CHART_FLOAT_RIGHT,60+w); ChartSetInteger(c,CHART_FLOAT_BOTTOM,60+h); }
void OnStart()
  {
   SymbolSelect(SymName,true); int f=FileOpen(TicksFile,FILE_READ|FILE_BIN|FILE_SHARE_READ); nt=(int)FileReadArray(f,all,0,WHOLE_ARRAY); FileClose(f); c=ChartOpen(SymName,PERIOD_M15); Sleep(1500); ChartSetInteger(c,CHART_IS_DOCKED,false); Sleep(500); Window(1200,700); ChartApplyTemplate(c,Template); t0=GetTickCount64(); Run(14000);
   int x,bw,w; Say(StringFormat("start: box right: %s",Right(x,bw,w) ? "yes" : "no")); Say(StringFormat("       x=%d, box %d wide, chart %d wide",x,bw,w)); double sum=0,mx=0; int ok=0;
   for(int k=0; k<Resizes; k++)
     {
      int nw=700+(k*317)%700,nh=WidthOnly ? 700 : 450+(k*211)%350; ulong a=GetTickCount64(); Window(nw,nh); Run(150); bool good=false; int steps=0; while(GetTickCount64()-a<30000){ if(Right(x,bw,w)){ good=true; break; } steps++; Run(200); }
      double s=(GetTickCount64()-a)/1000.0; if(good){ ok++; sum+=s; mx=MathMax(mx,s); } Say(StringFormat("resize %2d to %d x %d: chart %d wide, box right after %.1f s%s",k+1,nw,nh,w,s,good ? "" : "  NOT RIGHT")); Run(3000+(k*3571)%14000);
     }
   Say(StringFormat("%d of %d followed, %.1f s on average, longest %.1f s; %d prices sent",ok,Resizes,ok>0 ? sum/ok : 0,mx,at)); ChartClose(c);
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
