// the inputs of every indicator on every chart, and where its status box is
#property script_show_inputs
input int WaitSeconds=8; input string OutTag="fgf_inp";
string g_out=""; void Say(const string s){ g_out+=s+"\r\n"; Print(s); }
void OnStart()
  {
   Sleep(WaitSeconds*1000);
   for(long c=ChartFirst(); c>=0; c=ChartNext(c))
     {
      if(c==ChartID()) continue;
      for(int i=0; i<ChartIndicatorsTotal(c,0); i++)
        {
         string name=ChartIndicatorName(c,0,i),v=""; int h=ChartIndicatorGet(c,0,name); ENUM_INDICATOR type; MqlParam p[]; int n=IndicatorParameters(h,type,p);
         for(int k=0; k<n; k++) v+=(p[k].type==TYPE_STRING ? p[k].string_value : p[k].type==TYPE_DOUBLE || p[k].type==TYPE_FLOAT ? DoubleToString(p[k].double_value,3) : IntegerToString(p[k].integer_value))+" ";
         string box=""; int boxes=ObjectsTotal(c,0,OBJ_RECTANGLE_LABEL); for(int b=0; b<boxes; b++){ string o=ObjectName(c,b,0,OBJ_RECTANGLE_LABEL); box+=StringFormat(" box at %d/%d",(int)ObjectGetInteger(c,o,OBJPROP_XDISTANCE),(int)ObjectGetInteger(c,o,OBJPROP_YDISTANCE)); }
         Say(StringFormat("%s %s | %s | %d objects,%s | %d inputs: %s",ChartSymbol(c),EnumToString(ChartPeriod(c)),StringSubstr(name,0,34),ObjectsTotal(c,0),box,n,v)); IndicatorRelease(h);
        }
     }
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
