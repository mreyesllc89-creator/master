// test tool: an indicator that only asks its chart questions (and sends commands) from its own thread
#property indicator_chart_window
#property indicator_buffers 1
#property indicator_plots 1
input int Questions=200;   // per timer event
input int Commands=0;      // per timer event, mixed in
input int EveryMs=100;
double b[];
int OnInit(){ SetIndexBuffer(0,b,INDICATOR_DATA); PlotIndexSetInteger(0,PLOT_DRAW_TYPE,DRAW_NONE); IndicatorSetString(INDICATOR_SHORTNAME,"AskInd"); EventSetMillisecondTimer(EveryMs); return INIT_SUCCEEDED; }
int OnCalculate(const int n,const int p,const int s,const double &x[]){ return n; }
void OnTimer()
  {
   long c=ChartID(); static bool made=false; if(!made && Commands>0){ ObjectCreate(c,"ask",OBJ_LABEL,0,0,0); made=true; }
   ulong t=GetTickCount64(); int per=Questions>0 ? Commands/Questions : 0;
   for(int i=0; i<Questions && GetTickCount64()-t<2500; i++){ ObjectFind(c,"nope"); for(int k=0; k<per; k++) ObjectSetInteger(c,"ask",OBJPROP_XDISTANCE,i%50); }
   GlobalVariableSet("ask_rounds",GlobalVariableGet("ask_rounds")+1);
  }
void OnDeinit(const int r){ EventKillTimer(); }
