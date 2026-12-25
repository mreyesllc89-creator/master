// Counts how often MetaTrader calls an indicator on this symbol and timeframe, and how often it asks for a full calculation (prev_calculated = 0).
#property indicator_chart_window
#property indicator_buffers 0
#property indicator_plots   0
input string Key="pp";
int OnInit(void){ GlobalVariableSet(Key+"_calls",0); GlobalVariableSet(Key+"_full",0); GlobalVariableSet(Key+"_at",0); return INIT_SUCCEEDED; }
int OnCalculate(const int rates_total,const int prev_calculated,const datetime &time[],const double &open[],const double &high[],const double &low[],const double &close[],const long &tick_volume[],const long &volume[],const int &spread[])
  {
   GlobalVariableSet(Key+"_calls",GlobalVariableGet(Key+"_calls")+1);
   if(prev_calculated==0)
     {
      GlobalVariableSet(Key+"_full",GlobalVariableGet(Key+"_full")+1); GlobalVariableSet(Key+"_at",(double)GetTickCount64());
      GlobalVariableSet(Key+"_h1",iClose(_Symbol,PERIOD_H1,1));   // did the last closed hour have its final price already?
     }
   return rates_total;
  }
