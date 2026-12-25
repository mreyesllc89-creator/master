// Tries the indicator the way a user plays with it: every timeframe, other settings, wrong settings, removing it.
#property script_show_inputs
input string SymName="XAUUSD_LW2";
input string OutTag="fgf_set2";
input bool   SkipClicks=true;      // leave out the timeframe clicks (part 1)
#define IND "FGF\\FlashGold_Direction_Filter_v1_2"
string g_out="";
void Say(const string s){ g_out+=s+"\r\n"; Print(s); int o=FileOpen(OutTag+"_log.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o);} }
string Cell(const long c,const int want)
  {
   for(int i=ObjectsTotal(c,0,OBJ_LABEL)-1; i>=0; i--)
     {
      string nm=ObjectName(c,i,0,OBJ_LABEL),p[]; int m=StringSplit(nm,'_',p);
      if(m>=3 && (int)StringToInteger(p[m-2])==want) return ObjectGetString(c,nm,OBJPROP_TEXT);
     }
   return "";
  }
string Box(const long c){ string s=""; int n=ObjectsTotal(c,0,OBJ_LABEL); for(int k=1; k<=n; k+=2) s+=(k>1 ? " || " : "")+Cell(c,k)+": "+Cell(c,k+1); return s; }
int WaitBox(const long c,const int maxMs){ ulong t0=GetTickCount64(); while(GetTickCount64()-t0<(ulong)maxMs){ if(ObjectsTotal(c,0,OBJ_LABEL)>0) return (int)(GetTickCount64()-t0); Sleep(20); } return -1; }
void Shot(const long c,const string n){ ChartRedraw(c); Sleep(250); ChartScreenShot(c,OutTag+"_"+n+".png",(int)ChartGetInteger(c,CHART_WIDTH_IN_PIXELS)+70,(int)ChartGetInteger(c,CHART_HEIGHT_IN_PIXELS,0),ALIGN_RIGHT); }
long Open(const ENUM_TIMEFRAMES tf)
  {
   long c=ChartOpen(SymName,tf); Sleep(600);
   ChartSetInteger(c,CHART_MODE,CHART_CANDLES); ChartSetInteger(c,CHART_SHOW_GRID,false); ChartSetInteger(c,CHART_SHIFT,true); ChartSetInteger(c,CHART_SCALE,3); ChartSetInteger(c,CHART_SHOW_VOLUMES,CHART_VOLUME_HIDE);
   return c;
  }
void Try(const string name,const ENUM_TIMEFRAMES tf,const int h)
  {
   if(h==INVALID_HANDLE){ Say(name+": NOT loaded, error "+IntegerToString(GetLastError())); ResetLastError(); return; }
   long c=Open(tf); bool a=ChartIndicatorAdd(c,0,h); int ms=WaitBox(c,12000);
   double z[1],l[1]; bool r=CopyBuffer(h,6,0,1,z)==1 && CopyBuffer(h,3,0,1,l)==1; int calc=BarsCalculated(h);
   Say(StringFormat("%s: added %d, status box after %d ms, %d objects, calculated %d of %d, zone %s | %s",name,a,ms,ObjectsTotal(c,0),calc,Bars(SymName,tf),r && z[0]!=EMPTY_VALUE ? DoubleToString(z[0],0) : "none",Box(c)));
   Shot(c,name); IndicatorRelease(h); ChartClose(c); Sleep(200);
  }
void OnStart()
  {
   long c0=ChartFirst(),l0[]; int n0=0;
   while(c0>=0){ if(c0!=ChartID()){ ArrayResize(l0,n0+1); l0[n0++]=c0; } c0=ChartNext(c0); }
   for(int i0=0; i0<n0; i0++) ChartClose(l0[i0]);
   SymbolSelect(SymName,true); MqlRates x[]; CopyRates(SymName,PERIOD_H1,0,1,x);
   //--- 1. one chart, the user clicks through the timeframes
   long c=-1; int h=INVALID_HANDLE,ms=-1; string nm="";
   if(!SkipClicks)
   {
   c=Open(PERIOD_M15); h=iCustom(SymName,PERIOD_M15,IND); ChartIndicatorAdd(c,0,h); ms=WaitBox(c,12000); IndicatorRelease(h);
   Say(StringFormat("1. fresh M15 chart: status box after %d ms, %d objects",ms,ObjectsTotal(c,0)));
   ENUM_TIMEFRAMES t[12]={PERIOD_M1,PERIOD_M5,PERIOD_M30,PERIOD_H1,PERIOD_H2,PERIOD_H4,PERIOD_H8,PERIOD_D1,PERIOD_W1,PERIOD_H1,PERIOD_M5,PERIOD_M15};
   for(int i=0; i<12; i++)
     {
      ChartSetSymbolPeriod(c,SymName,t[i]); ulong t0=GetTickCount64(); bool gone=false; int back=-1;
      while(GetTickCount64()-t0<12000){ bool on=ObjectsTotal(c,0,OBJ_LABEL)>0; if(!on) gone=true; if(on && ChartPeriod(c)==t[i] && (gone || GetTickCount64()-t0>1500)){ back=(int)(GetTickCount64()-t0); break; } Sleep(10); }
      Sleep(400);
      Say(StringFormat("   switched to %s: drawn after %d ms (old drawing seen going away %d), %d objects, indicators on the chart %d | %s",EnumToString(t[i]),back,gone,ObjectsTotal(c,0),ChartIndicatorsTotal(c,0),Cell(c,2)));
      if(t[i]==PERIOD_H4 || t[i]==PERIOD_D1 || t[i]==PERIOD_M1) Shot(c,"switch_"+EnumToString(t[i]));
     }
   nm=ChartIndicatorName(c,0,0); bool del=ChartIndicatorDelete(c,0,nm); Sleep(800);
   Say(StringFormat("   removed from the chart %d, objects left behind %d",del,ObjectsTotal(c,0))); ChartClose(c);
   }
   //--- 2. other settings: "",enable,filter timeframe,level,lasts,minutes,candles,check price on,band,against,buys,sells,shade,line,marks,box,position
   Try("2a_check_price_on_candle_close",PERIOD_M15,iCustom(SymName,PERIOD_M15,IND,"",true,PERIOD_H1,0,0,60,1,2));
   Try("2b_check_price_on_candle_open",PERIOD_M15,iCustom(SymName,PERIOD_M15,IND,"",true,PERIOD_H1,0,0,60,1,1));
   Try("2c_permission_lasts_120_minutes",PERIOD_M15,iCustom(SymName,PERIOD_M15,IND,"",true,PERIOD_H1,0,1,120,1,0));
   Try("2d_permission_lasts_3_candles",PERIOD_M15,iCustom(SymName,PERIOD_M15,IND,"",true,PERIOD_H1,0,2,60,3,0));
   Try("2e_filter_timeframe_H4",PERIOD_H4,iCustom(SymName,PERIOD_H4,IND,"",true,PERIOD_H4));
   Try("2f_filter_switched_off",PERIOD_M15,iCustom(SymName,PERIOD_M15,IND,"",false));
   Try("2g_no_sells",PERIOD_M15,iCustom(SymName,PERIOD_M15,IND,"",true,PERIOD_H1,0,0,60,1,0,0.25,true,true,false));
   Try("2h_box_bottom_left",PERIOD_M15,iCustom(SymName,PERIOD_M15,IND,"",true,PERIOD_H1,0,0,60,1,0,0.25,true,true,true,true,true,true,true,5));
   Try("2i_direction_score",PERIOD_M15,iCustom(SymName,PERIOD_M15,IND,"",true,PERIOD_H1,0,0,60,1,0,0.25,true,true,true,true,true,true,true,0,"",true));
   Try("2j_marks_and_shade_off",PERIOD_H4,iCustom(SymName,PERIOD_H4,IND,"",true,PERIOD_H1,0,0,60,1,0,0.25,true,true,true,false,true,false,true));
   //--- 3. settings that make no sense must be refused with a message
   Try("3a_band_below_zero",PERIOD_M15,iCustom(SymName,PERIOD_M15,IND,"",true,PERIOD_H1,0,0,60,1,0,-1.0));
   Try("3b_zero_minutes",PERIOD_M15,iCustom(SymName,PERIOD_M15,IND,"",true,PERIOD_H1,0,1,0,1,0));
   Try("3c_zero_candles",PERIOD_M15,iCustom(SymName,PERIOD_M15,IND,"",true,PERIOD_H1,0,2,60,0,0));
   //--- 4. two copies with different settings on one chart
   c=Open(PERIOD_M15); int a1=iCustom(SymName,PERIOD_M15,IND); int a2=iCustom(SymName,PERIOD_M15,IND,"",true,PERIOD_H1,0,0,60,1,0,0.25,false,true,true,true,true,true,true,5);
   ChartIndicatorAdd(c,0,a1); Sleep(1500); int o1=ObjectsTotal(c,0); ChartIndicatorAdd(c,0,a2); Sleep(2500); int o2=ObjectsTotal(c,0); IndicatorRelease(a1); IndicatorRelease(a2); Shot(c,"4_two_copies");
   nm=ChartIndicatorName(c,0,1); ChartIndicatorDelete(c,0,nm); Sleep(900); int o3=ObjectsTotal(c,0); nm=ChartIndicatorName(c,0,0); ChartIndicatorDelete(c,0,nm); Sleep(900);
   Say(StringFormat("4. two copies on one chart: objects %d with one, %d with two, %d after removing the second, %d after removing both",o1,o2,o3,ObjectsTotal(c,0))); ChartClose(c);
   //--- 5. left open for the restart test
   c=Open(PERIOD_H1); h=iCustom(SymName,PERIOD_H1,IND); ChartIndicatorAdd(c,0,h); ms=WaitBox(c,12000); Sleep(500); Say(StringFormat("5. H1 chart left open for the restart: box after %d ms, %d objects | %s",ms,ObjectsTotal(c,0),Cell(c,2)));
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
