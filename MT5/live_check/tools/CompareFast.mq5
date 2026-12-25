// Original and lighter copy side by side: are all values and all drawn objects the same, after loading and after prices have come in?
#property script_show_inputs
input string SymName="XAUUSD_LW5";
input string TicksFile="fgf_xau_ticks_lw1.bin";
input int    EverySec=20;            // one real price out of this many market seconds
input int    Prices=500;             // how many
input string OutTag="fgf_cmp";
#define A_NAME "FGF\\FlashGold_Direction_Filter_v1_2"
#define B_NAME "FGF\\FGF_fast"
string g_out="";
void Say(const string s){ g_out+=s+"\r\n"; Print(s); int o=FileOpen(OutTag+"_log.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o);} }
int Make(const string nm,const ENUM_TIMEFRAMES tf,const int k)
  {
   if(k==0) return iCustom(SymName,tf,nm);
   if(k==1) return iCustom(SymName,tf,nm,"",true,PERIOD_H1,0,0,60,1,0,0.25,false);
   if(k==2) return iCustom(SymName,tf,nm,"",true,PERIOD_H1,0,1,120,1,0);
   return iCustom(SymName,tf,nm,"",true,PERIOD_H1,0,2,60,2,2);
  }
//--- every drawn object as one line of text, without its name
int Objects(const long c,string &a[])
  {
   int n=ObjectsTotal(c,0); ArrayResize(a,n);
   for(int i=0; i<n; i++)
     {
      string o=ObjectName(c,i,0); int t=(int)ObjectGetInteger(c,o,OBJPROP_TYPE);
      string s=StringFormat("%d|%I64d|",t,ObjectGetInteger(c,o,OBJPROP_COLOR));
      if(t==OBJ_RECTANGLE_LABEL || t==OBJ_LABEL) s+=StringFormat("%I64d|%I64d|%I64d|%I64d|",ObjectGetInteger(c,o,OBJPROP_XDISTANCE),ObjectGetInteger(c,o,OBJPROP_YDISTANCE),t==OBJ_LABEL ? 0 : ObjectGetInteger(c,o,OBJPROP_XSIZE),t==OBJ_LABEL ? 0 : ObjectGetInteger(c,o,OBJPROP_YSIZE));
      else s+=StringFormat("%I64d|%.5f|",ObjectGetInteger(c,o,OBJPROP_TIME,0),ObjectGetDouble(c,o,OBJPROP_PRICE,0));
      if(t==OBJ_TREND || t==OBJ_RECTANGLE) s+=StringFormat("%I64d|",ObjectGetInteger(c,o,OBJPROP_TIME,1));
      if(t==OBJ_TREND) s+=StringFormat("%.5f|%I64d|%I64d",ObjectGetDouble(c,o,OBJPROP_PRICE,1),ObjectGetInteger(c,o,OBJPROP_STYLE),ObjectGetInteger(c,o,OBJPROP_WIDTH));
      if(t==OBJ_TEXT || t==OBJ_LABEL) s+=ObjectGetString(c,o,OBJPROP_TEXT)+StringFormat("|%I64d|%I64d",ObjectGetInteger(c,o,OBJPROP_ANCHOR),ObjectGetInteger(c,o,OBJPROP_FONTSIZE));
      if(t==OBJ_ARROW_UP || t==OBJ_ARROW_DOWN) s+=StringFormat("%I64d|%I64d",ObjectGetInteger(c,o,OBJPROP_ANCHOR),ObjectGetInteger(c,o,OBJPROP_WIDTH));
      a[i]=s;
     }
   // simple sort
   for(int g=n/2; g>0; g/=2) for(int i=g; i<n; i++){ string x=a[i]; int j=i; while(j>=g && StringCompare(a[j-g],x)>0){ a[j]=a[j-g]; j-=g; } a[j]=x; }
   return n;
  }
void Compare(const string when,const long ca,const long cb,const int ha,const int hb,const ENUM_TIMEFRAMES tf)
  {
   int total=Bars(SymName,tf); double x[],y[]; int diff=0,cells=0; bool ok=true;
   for(int b=0; b<9 && ok; b++){ ok=CopyBuffer(ha,b,0,total,x)==total && CopyBuffer(hb,b,0,total,y)==total; for(int m=0; m<total && ok; m++){ cells++; if(x[m]!=y[m]) diff++; } }
   string p[],q[]; int n1=Objects(ca,p),n2=Objects(cb,q); int i=0,j=0,only1=0,only2=0; string ex="";
   while(i<n1 || j<n2)
     {
      int c=i>=n1 ? 1 : j>=n2 ? -1 : StringCompare(p[i],q[j]);
      if(c==0){ i++; j++; } else if(c<0){ if(only1++<2) ex+="  only original: "+p[i]; i++; } else { if(only2++<2) ex+="  only copy: "+q[j]; j++; }
     }
   Say(StringFormat("   %s: values read ok %d, %d compared, %d different | objects %d and %d, only in the original %d, only in the copy %d%s",when,ok,cells,diff,n1,n2,only1,only2,ex));
  }
void OnStart()
  {
   long c0=ChartFirst(),l0[]; int n0=0;
   while(c0>=0){ if(c0!=ChartID()){ ArrayResize(l0,n0+1); l0[n0++]=c0; } c0=ChartNext(c0); }
   for(int i0=0; i0<n0; i0++) ChartClose(l0[i0]);
   SymbolSelect(SymName,true);
   int f=FileOpen(TicksFile,FILE_READ|FILE_BIN|FILE_SHARE_READ); if(f==INVALID_HANDLE){ Say("no ticks file"); return; }
   MqlTick all[],use[]; int n=(int)FileReadArray(f,all,0,WHOLE_ARRAY); FileClose(f); ArrayResize(use,0,n);
   long last=-1; for(int i=0; i<n; i++){ long q=all[i].time_msc/(1000*(long)EverySec); if(q!=last){ int m=ArraySize(use); ArrayResize(use,m+1,n); use[m]=all[i]; last=q; } }
   int pos=0;
   string nm[4]={"M15, default inputs","H4, trading against the signal off","M15, permission lasts 120 minutes","M5, permission lasts 2 candles, price at candle close"};
   ENUM_TIMEFRAMES tf[4]={PERIOD_M15,PERIOD_H4,PERIOD_M15,PERIOD_M5};
   for(int k=0; k<4; k++)
     {
      long ca=ChartOpen(SymName,tf[k]); Sleep(600); long cb=ChartOpen(SymName,tf[k]); Sleep(600);
      int ha=Make(A_NAME,tf[k],k),hb=Make(B_NAME,tf[k],k); ChartIndicatorAdd(ca,0,ha); ChartIndicatorAdd(cb,0,hb);
      ulong t0=GetTickCount64(); while(GetTickCount64()-t0<40000 && (ObjectsTotal(ca,0)==0 || ObjectsTotal(cb,0)==0)) Sleep(100); Sleep(3000);
      Say(nm[k]); Compare("after loading",ca,cb,ha,hb,tf[k]);
      int upTo=MathMin(ArraySize(use),pos+Prices/4); t0=GetTickCount64(); int late=0;
      while(pos<upTo && GetTickCount64()-t0<75000)
        {
         MqlTick one[1]; one[0]=use[pos++]; CustomTicksAdd(SymName,one);
         ulong a=GetTickCount64(); double lc[1]; bool there=false; while(GetTickCount64()-a<5000){ if(CopyClose(SymName,PERIOD_M1,0,1,lc)==1 && MathAbs(lc[0]-one[0].bid)<0.005){ there=true; break; } Sleep(1); } if(!there) late++;
        }
      Sleep(3500); Compare(StringFormat("after prices until %s (%d s, %d late)",TimeToString(use[pos-1].time,TIME_DATE|TIME_SECONDS),(int)((GetTickCount64()-t0)/1000),late),ca,cb,ha,hb,tf[k]);
      if(k==0){ ChartRedraw(ca); ChartRedraw(cb); Sleep(300); int w=(int)ChartGetInteger(ca,CHART_WIDTH_IN_PIXELS),h=(int)ChartGetInteger(ca,CHART_HEIGHT_IN_PIXELS,0); ChartScreenShot(ca,OutTag+"_original.png",w,h,ALIGN_RIGHT); ChartScreenShot(cb,OutTag+"_copy.png",w,h,ALIGN_RIGHT); }
      IndicatorRelease(ha); IndicatorRelease(hb); ChartClose(ca); ChartClose(cb); Sleep(500);
     }
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
