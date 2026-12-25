// 1.22 and 1.23 side by side on the same real prices: all buffer values are compared here, the drawings are saved with ChartSaveTemplate (every property) and compared by compare_tpl.py
#property script_show_inputs
input string SymName="XAUUSD_NC";
input string TicksFile="fgf_xau_ticks_lw1.bin";
input int    EverySec=20;            // one real price out of this many market seconds
input int    Prices=45;              // per case
input string Cases="012";
input string OutTag="fgf_c2a";
input bool   Swap=false;            // open the chart of 1.23 first
#define A_NAME "FGF\\FlashGold_Direction_Filter_v1_2"
#define B_NAME "FGF\\FGF_123"
string g_out="";
void Say(const string s){ g_out+=s+"\r\n"; Print(s); int o=FileOpen(OutTag+"_log.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o);} }
int Make(const string nm,const ENUM_TIMEFRAMES tf,const int k)
  {
   if(k==0) return iCustom(SymName,tf,nm);
   if(k==1) return iCustom(SymName,tf,nm,"",true,PERIOD_H1,0,0,60,1,0,0.25,false);
   if(k==2) return iCustom(SymName,tf,nm,"",true,PERIOD_H1,0,1,120,1,0);
   if(k==3) return iCustom(SymName,tf,nm,"",true,PERIOD_H1,0,2,60,2,2);
   if(k==4) return iCustom(SymName,tf,nm,"",true,PERIOD_H1,1,1,240,1,1,0.0,true,true,true,true,true,true,true,5,"",true,500,10);
   return iCustom(SymName,tf,nm,"",true,PERIOD_H4,0,2,60,3,0,0.5,true,true,false,false,true,true,true,7);
  }
void Compare(const string when,const long ca,const long cb,const int ha,const int hb,const ENUM_TIMEFRAMES tf,const string file)
  {
   int total=Bars(SymName,tf); double x[],y[]; int diff=0,cells=0; bool ok=true;
   for(int b=0; b<9 && ok; b++){ ok=CopyBuffer(ha,b,0,total,x)==total && CopyBuffer(hb,b,0,total,y)==total; for(int m=0; m<total && ok; m++){ cells++; if(x[m]!=y[m]) diff++; } }
   bool s=ChartSaveTemplate(ca,OutTag+"_"+file+"_old.tpl") && ChartSaveTemplate(cb,OutTag+"_"+file+"_new.tpl"); Sleep(700);
   long q[2]; q[0]=ca; q[1]=cb; string sz="";
   for(int i=0; i<2; i++)
     {
      string b=ObjectName(q[i],0,0,OBJ_RECTANGLE_LABEL); int w=(int)ChartGetInteger(q[i],CHART_WIDTH_IN_PIXELS),h=(int)ChartGetInteger(q[i],CHART_HEIGHT_IN_PIXELS,0),y=(int)ObjectGetInteger(q[i],b,OBJPROP_YDISTANCE),bh=(int)ObjectGetInteger(q[i],b,OBJPROP_YSIZE);
      sz+=StringFormat(" | %s: window %d x %d, box from y=%d to %d, %d pixels above the lower edge",i==0 ? "1.22" : "1.23",w,h,y,y+bh,h-y-bh);
     }
   Say(sz);
   Say(StringFormat("   %s: values read ok %d, %d compared, %d different; objects %d and %d; saved %d",when,ok,cells,diff,ObjectsTotal(ca,0),ObjectsTotal(cb,0),s));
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
   string nm[6]={"M15, default inputs","H4, trading against the signal off","M15, permission lasts 120 minutes","M5, permission lasts 2 candles, price at candle close","M15, level at signal close, 240 minutes, candle open, no band, box bottom left, score shown","H1, 4H filter, 3 candles, wide band, no sells, no shade, box bottom center"};
   ENUM_TIMEFRAMES tf[6]={PERIOD_M15,PERIOD_H4,PERIOD_M15,PERIOD_M5,PERIOD_M15,PERIOD_H1};
   for(int k=0; k<6; k++)
     {
      if(StringFind(Cases,IntegerToString(k))<0) continue; string id=IntegerToString(k);
      long ca=ChartOpen(SymName,tf[k]); Sleep(500); long cb=ChartOpen(SymName,tf[k]); Sleep(500); if(Swap){ long x=ca; ca=cb; cb=x; }
      int ha=Make(A_NAME,tf[k],k),hb=Make(B_NAME,tf[k],k); ChartApplyTemplate(ca,"fgf_c"+id+"o.tpl"); ChartApplyTemplate(cb,"fgf_c"+id+"n.tpl"); MqlTick one[1]; Sleep(1000);
      ulong t0=GetTickCount64(); while(GetTickCount64()-t0<40000 && (ObjectsTotal(ca,0)==0 || ObjectsTotal(cb,0)==0)) Sleep(100); Sleep(6500);
      Say(id+" "+nm[k]); Compare("after loading",ca,cb,ha,hb,tf[k],id+"a");
      int upTo=MathMin(ArraySize(use),pos+Prices); t0=GetTickCount64(); int late=0;
      while(pos<upTo && GetTickCount64()-t0<45000)
        {
         one[0]=use[pos++]; CustomTicksAdd(SymName,one);
         ulong a=GetTickCount64(); double lc[1]; bool there=false; while(GetTickCount64()-a<5000){ if(CopyClose(SymName,PERIOD_M1,0,1,lc)==1 && MathAbs(lc[0]-one[0].bid)<0.005){ there=true; break; } Sleep(1); } if(!there) late++;
        }
      int took=(int)(GetTickCount64()-t0); Sleep(7000); Compare(StringFormat("after prices until %s (%d ms, %d late)",TimeToString(use[pos-1].time,TIME_DATE|TIME_SECONDS),took,late),ca,cb,ha,hb,tf[k],id+"b");
      ChartRedraw(ca); ChartRedraw(cb); Sleep(300); int w=(int)ChartGetInteger(ca,CHART_WIDTH_IN_PIXELS),h=(int)ChartGetInteger(ca,CHART_HEIGHT_IN_PIXELS,0); ChartScreenShot(ca,OutTag+"_"+id+"_old.png",w,h,ALIGN_RIGHT); ChartScreenShot(cb,OutTag+"_"+id+"_new.png",w,h,ALIGN_RIGHT);
      IndicatorRelease(ha); IndicatorRelease(hb); ChartClose(ca); ChartClose(cb); Sleep(300);
     }
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
