// Plain chart, not the Strategy Tester: the compiled FlashGold Direction Filter is attached to an H4 chart of each
// symbol and everything it holds on the chart (8 outputs, every candle) is written to a file, for comparison with
// what it produced inside the tester. Two instances per symbol: "Allow trading against the signal" off and on.
#property script_show_inputs
input string Symbols="XAUUSD_2024,XAUUSD_2026";
input string OutTag="fgf_chartdump";
#define IND_NAME "FGF\\FlashGold_Direction_Filter_v1_2"
#define NBUF 8
string V(const double x,const int d){ return x==EMPTY_VALUE ? "" : DoubleToString(x,d); }
void OnStart()
  {
   string syms[]; int ns=StringSplit(Symbols,',',syms);
   string msg="";
   for(int s=0; s<ns; s++)
     {
      string sym=syms[s];
      SymbolSelect(sym,true);
      for(int ag=0; ag<2; ag++)
        {
         bool against=ag==1;
         long cid=ChartOpen(sym,PERIOD_H4);
         Sleep(2500);
         MqlRates pre[];                       // no ticks arrive in this offline terminal: load the timeframes first
         CopyRates(sym,PERIOD_H1,0,1,pre); CopyRates(sym,PERIOD_H2,0,1,pre); CopyRates(sym,PERIOD_H4,0,1,pre);
         int h=iCustom(sym,PERIOD_H4,IND_NAME,"",true,PERIOD_H1,0,0,60,1,0,0.25,against);
         bool added=h!=INVALID_HANDLE && ChartIndicatorAdd(cid,0,h);
         int total=Bars(sym,PERIOD_H4),calc=0;
         double z[1];
         for(int k=0; k<80; k++)
           {
            calc=BarsCalculated(h);
            if(calc>=total && CopyBuffer(h,6,1,1,z)==1 && z[0]!=EMPTY_VALUE) break;
            Sleep(500);
           }
         Sleep(3000);
         datetime tm[]; int cnt=CopyTime(sym,PERIOD_H4,0,total,tm);
         double A[][NBUF]; ArrayResize(A,cnt);
         double a[]; bool ok=cnt==total;
         for(int q=0; q<NBUF && ok; q++){ ok=CopyBuffer(h,q,0,cnt,a)==cnt; for(int x=0; x<cnt && ok; x++) A[x][q]=a[x]; }
         string fn=OutTag+"_"+sym+(against ? "_against_on" : "_against_off")+".csv";
         int f=FileOpen(fn,FILE_WRITE|FILE_TXT|FILE_ANSI);
         if(f!=INVALID_HANDLE)
           {
            FileWriteString(f,"time,active,buy_ok,sell_ok,level,signal,ended,zone,confirmed,score\r\n");
            for(int x=0; x<cnt && ok; x++)
               FileWriteString(f,StringFormat("%s,%s,%s,%s,%s,%s,%s,%s,%s\r\n",TimeToString(tm[x],TIME_DATE|TIME_MINUTES),V(A[x][0],0),V(A[x][1],0),V(A[x][2],0),V(A[x][3],5),V(A[x][4],0),V(A[x][5],0),V(A[x][6],0),V(A[x][7],0)));
            FileClose(f);
           }
         msg+=StringFormat("%s against=%d: on chart %d, calculated %d of %d, objects on the chart %d, rows written %d (read ok %d)\r\n",sym,against,added,calc,total,ObjectsTotal(cid,0),ok ? cnt : 0,ok);
         ChartClose(cid);
         IndicatorRelease(h);
        }
     }
   Print(msg);
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(o!=INVALID_HANDLE){ FileWriteString(o,msg); FileClose(o); }
  }
