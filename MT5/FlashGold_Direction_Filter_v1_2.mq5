// FlashGold Direction Filter v1.2 for MetaTrader 5.
// Single-file port of FlashGold_Direction_Filter_v1_2.pine: no custom include
// files are needed. Indicator only: no trading, files, DLLs, network or alerts.
//
// Data are the broker's candles of the attached symbol, so levels can differ
// from TradingView (other feed, other session / time zone, other tick size).
// Native MT5 timeframes only.
//
// Only CLOSED filter candles set a level, and every closed candle is always
// recalculated from final data, so what was shown live is what a reload shows.
//
// Buffers for iCustom / CopyBuffer:
//   0 active  1 buy allowed  2 sell allowed  3 level  4 signal (1 / -1)
//   5 ended   6 zone (1 buy, -1 sell, 0 no trade, 2 filter off)
//   7 signal confirmed  8 direction score, next candle
// EMPTY_VALUE in buffer 0 = still loading other timeframes: no answer yet.
//
// 1.23: same signals, zones, inputs and buffers as 1.22. The drawing is much
// faster, and old drawings no longer stay behind (quick timeframe changes,
// restart, template). Those left by earlier versions are removed as well.
#property version "1.23"
#property description "FlashGold Direction Filter v1.2: signal levels, ATR band, TDI zones and direction score."
#property indicator_chart_window
#property indicator_buffers 9
#property indicator_plots 9

enum FGF_LEVEL { FGF_ENTRY=0,      // Entry price
                 FGF_CLOSE=1 };    // Signal close
enum FGF_WINDOW { FGF_NEXT=0,      // Until next signal
                  FGF_MINUTES=1,   // Minutes
                  FGF_CANDLES=2 }; // Candles
enum FGF_CHECK { FGF_TICK=0,       // Tick
                 FGF_OPEN=1,       // Candle open
                 FGF_BAR_CLOSE=2 };// Candle close
enum FGF_UNIT { FGF_ATR=0,         // ATR
                FGF_POINTS=1 };    // Points
enum FGF_POSITION { FGF_TOP_RIGHT=0,     // Top right
                    FGF_MIDDLE_RIGHT=1,  // Middle right
                    FGF_BOTTOM_RIGHT=2,  // Bottom right
                    FGF_TOP_LEFT=3,      // Top left
                    FGF_MIDDLE_LEFT=4,   // Middle left
                    FGF_BOTTOM_LEFT=5,   // Bottom left
                    FGF_TOP_CENTER=6,    // Top center
                    FGF_BOTTOM_CENTER=7 };// Bottom center

input group "Direction filter"
input bool fgfOn=true;                         // Enable filter
input ENUM_TIMEFRAMES fgfTf=PERIOD_H1;          // Filter timeframe (current = chart)
input FGF_LEVEL fgfLvMode=FGF_ENTRY;            // Level: Entry price / Signal close
input FGF_WINDOW fgfLast=FGF_NEXT;              // Permission lasts
input int fgfMinutes=60;                       // Minutes
input int fgfBars=1;                           // Candles
input FGF_CHECK fgfCheck=FGF_TICK;              // Check price on
input double fgfBandAtr=0.25;                  // No-trade band, ATR mult
input bool fgfAgainst=true;                    // Allow trading against the signal
input bool fgfAllowBuy=true;                   // Allow buys
input bool fgfAllowSell=true;                  // Allow sells
input bool fgfShowBg=true;                     // Shade
input bool fgfShowLv=true;                     // Level line
input bool fgfSigMark=true;                    // Signal marks
input bool fgfShowTbl=true;                    // Status box
input FGF_POSITION fgfTblPos=FGF_TOP_RIGHT;     // Status box position
input group "Direction score"
input bool fgsShow=false;                      // Show the direction score
input int fgsWin=500;                          // Window, filter candles (0 = all history)
input int fgsH=10;                             // Longer horizon H, filter candles
input group "FlashGold signal: core"
input double fgfSpreadPts=25.0;                // Spread pts (modeled, in trade tick units)
input double fgfEntryDistPts=50.0;             // Entry distance pts (Points unit)
input int fgfHoldBars=0;                       // Entry hold bars
input double fgfHoldFavPts=5.0;                // Hold minimum favorable pts
input bool fgfOnePerBar=true;                  // One signal per bar
input group "FlashGold signal: burst / direction"
input FGF_UNIT fgfDistUnit=FGF_ATR;             // Burst / entry distance / hold unit
input double fgfBurstAtr=0.5;                  // Burst threshold ATR multiplier
input double fgfEntryDistAtr=0.25;             // Entry distance ATR multiplier
input double fgfHoldFavAtr=0.1;                // Hold favorable ATR multiplier
input double fgfBurstPts=172.0;                // Burst threshold pts
input bool fgfUseBurst=true;                   // Require burst gate
input bool fgfAnyCombo=false;                  // Allow any combo
input int fgfDriftBars=60;                     // Prior drift bars
input bool fgfUseDrift=false;                  // Use prior drift filter
input group "FlashGold signal: TDI trade zone"
input bool fgfUseZones=true;                   // Use TDI trade-zone filter
input ENUM_TIMEFRAMES fgfParentTf=PERIOD_H1;    // Parent obedience timeframe
input int fgfRsiLen=14;                        // TDI RSI length
input int fgfFastLen=2;                        // TDI white fast length
input int fgfMinAligned=2;                     // Minimum child zones aligned
input bool fgfFlatParent=false;                // Allow trade if parent is flat
input bool fgfIgnoreNa=true;                   // Ignore zones without data
input bool fgfHtfClosed=true;                  // Higher TF zones use last CLOSED bar
input bool fgfUseZ1=true;                      // Use child zone 1
input ENUM_TIMEFRAMES fgfZTf1=PERIOD_H1;        // Zone 1 timeframe
input bool fgfUseZ2=true;                      // Use child zone 2
input ENUM_TIMEFRAMES fgfZTf2=PERIOD_H2;        // Zone 2 timeframe
input bool fgfUseZ3=true;                      // Use child zone 3
input ENUM_TIMEFRAMES fgfZTf3=PERIOD_H4;        // Zone 3 timeframe
input bool fgfUseZ4=false;                     // Use child zone 4
input ENUM_TIMEFRAMES fgfZTf4=PERIOD_H8;        // Zone 4 timeframe
input bool fgfUseZ5=false;                     // Use child zone 5
input ENUM_TIMEFRAMES fgfZTf5=PERIOD_M1;        // Zone 5 timeframe
input bool fgfUseZ6=false;                     // Use child zone 6
input ENUM_TIMEFRAMES fgfZTf6=PERIOD_M2;        // Zone 6 timeframe

#define FGF_NA       EMPTY_VALUE
#define FGF_NODIR    99      // no TDI value on this candle
#define FGF_MAXSHADE 500     // shaded stretches kept on the chart
#define FGF_MAXSIG   160     // past signals kept on the chart
#define FGF_GROUPS   6       // shade, level, marks, zone names, status box, end marks

//--- names of the drawings: FGF_SET, the instance, "_", and the group or FGF_MARK
#define FGF_SET      "FGFset_"
#define FGF_MARK     "mark"
#define FGF_MARKTYPE OBJ_ELLIPSE   // a type hardly used, so the marks are found quickly
#define FGF_OLDSET   "FGF12_"      // the drawings of version 1.22 and before
#define FGF_OLDNAME  "FlashGold Direction Filter v1.2 ["

double bufActive[],bufBuy[],bufSell[],bufLevel[],bufSignal[],bufEnded[],bufZone[],bufConfirmed[],bufScore[];

//--- one timeframe's candles and TDI directions
class CFgfTf
  {
public:
   ENUM_TIMEFRAMES   tf;
   MqlRates          r[];
   int               dir[];

   int               Count(void) const { return ArraySize(r); }
   datetime          BarEnd(const int i) const { return FgfBarEnd(r[i].time,tf); }

   //--- something new on this timeframe since the last load?
   bool              Stale(void) const
     {
      int n=ArraySize(r);
      return n<1 || Bars(_Symbol,tf)!=n ||
             (datetime)SeriesInfoInteger(_Symbol,tf,SERIES_LASTBAR_DATE)!=r[n-1].time;
     }
   //--- load all candles; "changed" = closed history is not what it was
   bool              Load(bool &changed)
     {
      MqlRates x[];
      ArraySetAsSeries(x,false);
      int total=Bars(_Symbol,tf);
      if(total<1)
        {
         CopyRates(_Symbol,tf,0,1,x);   // starts the download
         return false;
        }
      int n=CopyRates(_Symbol,tf,0,total,x);
      if(n<1 || SeriesInfoInteger(_Symbol,tf,SERIES_SYNCHRONIZED)==0)
         return false;
      int old=ArraySize(r);
      if(old<1 || n<old)
         changed=true;
      for(int i=0; i<old-1 && !changed; i++)
         changed=x[i].time!=r[i].time || x[i].open!=r[i].open || x[i].high!=r[i].high ||
                 x[i].low!=r[i].low || x[i].close!=r[i].close;
      if(ArrayResize(r,n)!=n || ArrayResize(dir,n)!=n)
         return false;
      for(int i=0; i<n; i++)
         r[i]=x[i];
      return Tdi();
     }
   //--- last candle opened at or before t (-1 = none)
   int               OpenAt(const datetime t) const
     {
      int lo=0,hi=ArraySize(r)-1,ans=-1;
      while(lo<=hi)
        {
         int m=(lo+hi)/2;
         if(r[m].time<=t) { ans=m; lo=m+1; }
         else hi=m-1;
        }
      return ans;
     }
   //--- last candle closed at or before t (-1 = none)
   int               ClosedAt(const datetime t) const
     {
      int k=OpenAt(t);
      while(k>=0 && BarEnd(k)>t)
         k--;
      return k;
     }
   int               DirAt(const int k) const { return k<0 ? FGF_NODIR : dir[k]; }

private:
   //--- fast line = SMA of RSI (Wilder, seeded with a simple average, as Pine)
   bool              Tdi(void)
     {
      int n=ArraySize(r);
      double rsi[],fast[];
      if(ArrayResize(rsi,n)!=n || ArrayResize(fast,n)!=n)
         return false;
      double up=0,dn=0;
      for(int i=0; i<n; i++)
        {
         rsi[i]=FGF_NA; fast[i]=FGF_NA; dir[i]=0;
         if(i==0)
            continue;
         double ch=r[i].close-r[i-1].close,u=MathMax(ch,0),d=MathMax(-ch,0);
         if(i<=fgfRsiLen)
           {
            up+=u; dn+=d;
            if(i<fgfRsiLen)
               continue;
            up/=fgfRsiLen; dn/=fgfRsiLen;
           }
         else
           {
            up=(up*(fgfRsiLen-1)+u)/fgfRsiLen;
            dn=(dn*(fgfRsiLen-1)+d)/fgfRsiLen;
           }
         rsi[i]=dn==0 ? 100.0 : up==0 ? 0.0 : 100.0-100.0/(1.0+up/dn);
         if(i<fgfRsiLen+fgfFastLen-1)
            continue;
         double s=0;
         for(int j=i-fgfFastLen+1; j<=i; j++)
            s+=rsi[j];
         fast[i]=s/fgfFastLen;
         if(fast[i-1]!=FGF_NA)
           {
            double diff=fast[i]-fast[i-1];
            dir[i]=diff>1e-10 ? 1 : diff<-1e-10 ? -1 : 0;
           }
        }
      return true;
     }
  };

//--- the state after one filter candle has closed
struct FgfPoint
  {
   datetime          at;        // close time of the signal candle (0 = no signal yet)
   int               bar;       // its index
   double            px;        // the level
   int               side;      // 1 BUY, -1 SELL
   int               id;        // counts the signals
   double            atr;       // ATR(14) of the signal candle
   int               parent,aligned,active;
   double            score[7];  // level 1/H, signal 1/H, reversed 1/H, calls
   int               index;     // this candle
   datetime          open,end;
  };

//--- the answer on one chart candle
struct FgfGate
  {
   FgfPoint          p;
   int               idx;       // filter candle the judging moment falls in
   datetime          clock;
   double            value;
   datetime          endAt;     // Minutes: when it ends (0 = no end)
   int               endBar;    // Candles: when it ends
   double            band,upLv,dnLv;
   bool              armed,open,onSig,inUp,inDn,sigOk,buyOk,sellOk,newSig,ended,expired;
   int               zone;
  };

//--- the drawings of one group, as they were last sent to the chart
struct FgfSlots
  {
   int               type[];    // object type, -1 = none
   string            sent[];    // its properties as text
   bool              used[];    // part of the drawing being made
  };

CFgfTf   g_tf[8];
int      g_slots=0,g_filterSlot=-1,g_parentSlot=-1,g_childSlot[6];
FgfPoint g_filter[];     // one per filter candle
FgfPoint g_pick[];       // the close-time pick of every chart candle
FgfGate  g_gate[];
datetime g_time[];       // chart candles, for the drawings
double   g_high[],g_low[];
double   g_tick=0;
int      g_digits=0,g_filterSec=0;
string   g_tag,g_prefix,g_shortName;
bool     g_ready=false;
bool     g_live=true;    // the last chart candle was still forming
datetime g_lastEnd=0;    // its close time
ulong    g_refreshAt=0;  // when a chart refresh was asked for (ms, 0 = not)
datetime g_now=0;        // server clock at the last calculation
long     g_chart=-1;
string   g_drawKey="";
FgfSlots g_slot[FGF_GROUPS];
int      g_stretchNo[];  // number of the shaded stretch each chart candle is in
int      g_signalNo[];   // number of its signal
double   g_top=0;        // upper edge of the shade
int      g_width=0,g_height=0,g_back=0;   // the chart's size and background
bool     g_marked=false; // something of ours is on the chart
bool     g_sent=false;   // something was sent since the last redraw
bool     g_refused=false;// the chart did not take an object
bool     g_boxUnder=false;   // a new object lies over the status box
bool     g_again=false;  // draw again without waiting for a tick
ulong    g_lookAt=0;     // when to look at the chart again (ms)
int      g_looks=0,g_sweeps=0,g_silent=0;    // looks and clean-ups so far, looks in a row without an answer
bool     g_mute=false;   // the chart left a question unanswered at this look
bool     g_sizeDue=false;// the chart's size must be asked
int      g_event=0;      // chart events: questions about its size still to be asked
ulong    g_eventAt=0;    // ... the next one not before (ms)
bool     g_wide=false;   // ... the last one was about the width
ulong    g_timerAt=0;    // the last timer event (ms)
ulong    g_priceAt=0;    // the last price (ms)
int      g_turn=0,g_type=0,g_repairs=0,g_checkIn=0;   // see FgfDamaged

//+------------------------------------------------------------------+
//| Helpers                                                          |
//+------------------------------------------------------------------+
datetime FgfBarEnd(const datetime start,const ENUM_TIMEFRAMES tf)
  {
   if(tf!=PERIOD_MN1)
      return start+PeriodSeconds(tf);
   MqlDateTime d;
   TimeToStruct(start,d);
   if(++d.mon>12) { d.mon=1; d.year++; }
   d.day=1; d.hour=0; d.min=0; d.sec=0;
   return StructToTime(d);
  }

string FgfTfLabel(const ENUM_TIMEFRAMES tf)
  {
   int s=PeriodSeconds(tf);
   if(s<3600) return IntegerToString(s/60)+"m";
   if(s<86400) return IntegerToString(s/3600)+"H";
   return tf==PERIOD_D1 ? "1D" : tf==PERIOD_W1 ? "1W" : "1M";
  }

int FgfAddTf(ENUM_TIMEFRAMES tf)
  {
   if(tf==PERIOD_CURRENT)
      tf=(ENUM_TIMEFRAMES)_Period;
   for(int i=0; i<g_slots; i++)
      if(g_tf[i].tf==tf)
         return i;
   g_tf[g_slots].tf=tf;
   return g_slots++;
  }

bool FgfValidate(string &error)
  {
   error="";
   if(fgfMinutes<1) error="Minutes must be 1 or more";
   else if(fgfBars<1) error="Candles must be 1 or more";
   else if(fgfBandAtr<0) error="No-trade band must be 0 or more";
   else if(fgsWin<0 || fgsWin>500) error="Score window must be 0 to 500";
   else if(fgsH<2 || fgsH>100) error="Longer horizon H must be 2 to 100";
   else if(fgfSpreadPts<0 || fgfEntryDistPts<0 || fgfHoldFavPts<0 || fgfBurstPts<0)
      error="Point distances must be 0 or more";
   else if(fgfBurstAtr<0 || fgfEntryDistAtr<0 || fgfHoldFavAtr<0)
      error="ATR multipliers must be 0 or more";
   else if(fgfHoldBars<0) error="Entry hold bars must be 0 or more";
   else if(fgfDriftBars<1) error="Prior drift bars must be 1 or more";
   else if(fgfRsiLen<2) error="TDI RSI length must be 2 or more";
   else if(fgfFastLen<1) error="TDI fast length must be 1 or more";
   else if(fgfMinAligned<0 || fgfMinAligned>6) error="Minimum child zones aligned must be 0 to 6";
   return error=="";
  }

//--- trade tick size; brokers can report 0 until the symbol is loaded
bool FgfLoadTick(void)
  {
   g_tick=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   if(g_tick<=0)
      g_tick=SymbolInfoDouble(_Symbol,SYMBOL_POINT);
   return g_tick>0;
  }

//--- is the broker quoting at this server time? (24:00 is reported as 0:00
//--- of the next day, so only the time of day is used)
bool FgfQuoting(const datetime t)
  {
   MqlDateTime d;
   TimeToStruct(t,d);
   int sec=d.hour*3600+d.min*60+d.sec;
   bool any=false;
   for(int day=0; day<7; day++)
     {
      datetime a,b;
      for(uint i=0; i<64 && SymbolInfoSessionQuote(_Symbol,(ENUM_DAY_OF_WEEK)day,i,a,b); i++)
        {
         any=true;
         int from=(int)((long)a%86400),to=(int)((long)b%86400);
         if(to<=from)
            to+=86400;
         if((day==d.day_of_week && sec>=from && sec<to) ||
            ((day+1)%7==d.day_of_week && sec+86400<to))
            return true;
        }
     }
   return !any;   // no session table: never assume the market is closed
  }

//--- time of this symbol's last quote. (TimeCurrent() can belong to another
//--- Market Watch symbol, such as a coin that trades at the weekend.)
datetime FgfQuoteTime(void)
  {
   datetime t=(datetime)SymbolInfoInteger(_Symbol,SYMBOL_TIME);
   return t>0 ? t : TimeCurrent();
  }

//--- the broker's own session table says the market is shut
bool FgfShut(void)
  {
   datetime server=TimeTradeServer();
   return server>FgfQuoteTime()+60 && !FgfQuoting(server);
  }

void FgfEmptyPoint(FgfPoint &p)
  {
   p.at=0; p.bar=-1; p.px=FGF_NA; p.side=0; p.id=0; p.atr=FGF_NA;
   p.parent=FGF_NODIR; p.aligned=-1; p.active=-1;
   for(int i=0; i<7; i++)
      p.score[i]=FGF_NA;
   p.index=-1; p.open=0; p.end=0;
  }

//+------------------------------------------------------------------+
//| The FlashGold signal, on the filter timeframe                    |
//+------------------------------------------------------------------+
bool FgfBuildFilter(void)
  {
   int n=g_tf[g_filterSlot].Count();
   if(n<1 || ArrayResize(g_filter,n)!=n)
      return false;
   int filterSec=PeriodSeconds(g_tf[g_filterSlot].tf);

   FgfPoint arm;
   FgfEmptyPoint(arm);
   double atr=0;
   bool holdActive=false,holdIsBuy=false;
   int holdBar=0;
   double holdMid=0;

   for(int k=0; k<n; k++)
     {
      MqlRates b=g_tf[g_filterSlot].r[k];
      datetime end=g_tf[g_filterSlot].BarEnd(k);
      double mid=b.close,half=fgfSpreadPts*g_tick*0.5;
      double prev=k>0 ? g_tf[g_filterSlot].r[k-1].close : 0;

      //--- ATR(14): Wilder, seeded with a simple average
      double tr=b.high-b.low;
      if(k>0)
         tr=MathMax(tr,MathMax(MathAbs(b.high-prev),MathAbs(b.low-prev)));
      atr=k<14 ? atr+tr : (atr*13+tr)/14;
      if(k==13)
         atr/=14;
      bool hasAtr=k>=13;

      //--- TDI trade zone: always the candles already closed at this close
      int parent=g_tf[g_parentSlot].DirAt(g_tf[g_parentSlot].ClosedAt(end));
      int side=parent==FGF_NODIR ? 0 : parent;
      int active=0,aligned=0;
      for(int z=0; z<6; z++)
        {
         int s=g_childSlot[z];
         if(s<0)
            continue;
         bool higher=PeriodSeconds(g_tf[s].tf)>filterSec;
         int at=fgfHtfClosed && higher ? g_tf[s].OpenAt(b.time)-1 : g_tf[s].ClosedAt(end);
         int d=g_tf[s].DirAt(at);
         if(fgfIgnoreNa && d==FGF_NODIR)
            continue;
         active++;
         if(side!=0 && d==side)
            aligned++;
        }
      bool flatOk=fgfFlatParent && side==0;
      bool zoneReady=active==0 || aligned>=MathMin(fgfMinAligned,active);
      bool zoneBuy=!fgfUseZones || ((side==1 || flatOk) && zoneReady);
      bool zoneSell=!fgfUseZones || ((side==-1 || flatOk) && zoneReady);

      //--- burst / prior drift
      bool unitOk=fgfDistUnit==FGF_POINTS || hasAtr;
      double burstThr=fgfDistUnit==FGF_ATR ? fgfBurstAtr*atr : fgfBurstPts*g_tick;
      double entryDist=fgfDistUnit==FGF_ATR ? fgfEntryDistAtr*atr : fgfEntryDistPts*g_tick;
      double holdFav=fgfDistUnit==FGF_ATR ? fgfHoldFavAtr*atr : fgfHoldFavPts*g_tick;
      double eps=g_tick*1e-7;
      bool burstBuy=k>0 && unitOk && mid-prev>=burstThr-eps;
      bool burstSell=k>0 && unitOk && mid-prev<=-burstThr+eps;
      double drift=k>=fgfDriftBars ? mid-g_tf[g_filterSlot].r[k-fgfDriftBars].close : 0;
      bool buyCand=(fgfAnyCombo ? zoneBuy && (!fgfUseBurst || burstBuy || side==1) : zoneBuy && burstBuy)
                   && (!fgfUseDrift || drift>eps);
      bool sellCand=(fgfAnyCombo ? zoneSell && (!fgfUseBurst || burstSell || side==-1) : zoneSell && burstSell)
                    && (!fgfUseDrift || drift<-eps);

      //--- entry hold. (A candle is evaluated once, at its close, so "One
      //--- signal per bar" always holds, as in the Pine.)
      bool sBuy=false,sSell=false;
      if(buyCand)
        {
         if(fgfHoldBars==0)
            sBuy=true;
         else if(!holdActive)
           { holdActive=true; holdIsBuy=true; holdBar=k; holdMid=mid; }
         else if(holdIsBuy && k-holdBar>=fgfHoldBars && unitOk && mid-holdMid>=holdFav-eps)
           { sBuy=true; holdActive=false; }
        }
      if(sellCand)
        {
         if(fgfHoldBars==0)
            sSell=true;
         else if(!holdActive)
           { holdActive=true; holdIsBuy=false; holdBar=k; holdMid=mid; }
         else if(!holdIsBuy && k-holdBar>=fgfHoldBars && unitOk && holdMid-mid>=holdFav-eps)
           { sSell=true; holdActive=false; }
        }
      if(holdActive && ((holdIsBuy && !zoneBuy) || (!holdIsBuy && !zoneSell)))
         holdActive=false;

      //--- a signal candle sets the level at its close
      if(sBuy || sSell)
        {
         arm.at=end;
         arm.bar=k;
         arm.side=sBuy ? 1 : -1;
         arm.px=fgfLvMode==FGF_CLOSE || !unitOk ? b.close : b.close+arm.side*(half+entryDist);
         arm.id++;
         arm.atr=hasAtr ? atr : FGF_NA;
        }
      arm.parent=parent; arm.aligned=aligned; arm.active=active;
      arm.index=k; arm.open=b.time; arm.end=end;
      g_filter[k]=arm;
     }
   return !fgsShow || FgfBuildScore();
  }

//--- how often each reading's direction was right, buys and sells averaged
bool FgfBuildScore(void)
  {
   int n=ArraySize(g_filter);
   int d[],hit[];   // hit: 0 none, 1 up wrong, 2 up right, 3 down wrong, 4 down right
   if(ArrayResize(d,n)!=n || ArrayResize(hit,n)!=n)
      return false;
   for(int rule=0; rule<3; rule++)
     {
      for(int k=0; k<n; k++)
        {
         double c=g_tf[g_filterSlot].r[k].close,lv=g_filter[k].px;
         if(rule>0)
            d[k]=rule==1 ? g_filter[k].side : -g_filter[k].side;
         else
            d[k]=lv==FGF_NA ? 0 : c>lv ? 1 : c<lv ? -1 : g_filter[k].bar==k ? g_filter[k].side : 0;
        }
      for(int far=0; far<2; far++)
        {
         int h=far==1 ? fgsH : 1;
         int cnt[5];
         ArrayInitialize(cnt,0);
         for(int k=0; k<n; k++)
           {
            hit[k]=0;
            if(k>=h && d[k-h]!=0)
              {
               double mv=g_tf[g_filterSlot].r[k].close-g_tf[g_filterSlot].r[k-h].close;
               if(mv!=0)
                  hit[k]=d[k-h]>0 ? (mv>0 ? 2 : 1) : (mv<0 ? 4 : 3);
              }
            cnt[hit[k]]++;
            if(fgsWin>0 && k>=fgsWin)
               cnt[hit[k-fgsWin]]--;
            int up=cnt[1]+cnt[2],dn=cnt[3]+cnt[4];
            g_filter[k].score[rule*2+far]=up>0 && dn>0 ? 0.5*((double)cnt[2]/up+(double)cnt[4]/dn) : FGF_NA;
            if(rule==0 && far==0)
               g_filter[k].score[6]=up+dn;
           }
        }
     }
   return true;
  }

//+------------------------------------------------------------------+
//| The answer on one chart candle                                   |
//+------------------------------------------------------------------+
void FgfJudge(const int i,const datetime time,const double open,const double close,
              const double prevClose,const bool live)
  {
   datetime end=FgfBarEnd(time,(ENUM_TIMEFRAMES)_Period);
   int last=ArraySize(g_filter)-1;
   int fi=!live ? g_tf[g_filterSlot].ClosedAt(end) :
          g_filterSec<PeriodSeconds() ? last : g_tf[g_filterSlot].OpenAt(time);

   //--- fp = the latest filter candle this candle can see, fq = the one before
   FgfPoint fp,fq,was;
   FgfEmptyPoint(fp); FgfEmptyPoint(fq); FgfEmptyPoint(was);
   if(fi>=0) fp=g_filter[fi];
   if(fi>0) fq=g_filter[fi-1];
   if(i>0) was=g_pick[i-1];

   //--- the moment the candle is judged. The live clock never reaches the
   //--- close of the forming chart or filter candle.
   bool atOpen=fgfCheck==FGF_OPEN || (fgfCheck==FGF_BAR_CLOSE && live);
   datetime clockC=end;
   if(live)
     {
      clockC=MathMin(g_now,end-1);
      if(fi>=0)
         clockC=MathMin(clockC,fp.end-1);
      clockC=MathMax(time,clockC);
     }

   //--- the latest filter candle closed by that moment
   bool firstC=fi>=0 && clockC>=fp.end;
   if(firstC)
      g_pick[i]=fp;
   else
      g_pick[i]=fq;

   FgfGate g;
   if(!atOpen)
      g.p=g_pick[i];
   else if(fi>=0 && fp.end<=time)
      g.p=fp;
   else if(fi>0 && fq.end<=time)
      g.p=fq;
   else
      g.p=was;
   g.clock=atOpen ? time : clockC;
   g.idx=g.clock==g.p.end ? g.p.index : g.p.index+1;
   g.value=fgfCheck==FGF_OPEN ? open : fgfCheck==FGF_BAR_CLOSE && live ? prevClose : close;

   //--- permission window
   g.armed=g.p.at>0 && g.clock>=g.p.at;
   g.endAt=fgfLast==FGF_MINUTES && g.armed ? g.p.at+(datetime)((long)fgfMinutes*60) : 0;
   g.endBar=fgfLast==FGF_CANDLES && g.armed ? g.p.bar+fgfBars : 0;
   g.open=g.armed && (fgfLast==FGF_MINUTES ? g.clock<g.endAt :
                      fgfLast==FGF_CANDLES ? g.idx<g.endBar : true);

   //--- zones
   g.onSig=g.armed && g.idx==g.p.bar;
   g.band=g.p.atr==FGF_NA ? 0 : fgfBandAtr*g.p.atr;
   g.upLv=g.p.px; g.dnLv=g.p.px;
   g.inUp=false; g.inDn=false;
   if(g.p.px!=FGF_NA && g.value!=FGF_NA)
     {
      if(g.band>0)
        {
         g.upLv=MathCeil((g.p.px+g.band)/g_tick-1e-9)*g_tick;
         g.dnLv=MathFloor((g.p.px-g.band)/g_tick+1e-9)*g_tick;
         g.inUp=g.value>g.upLv+g_tick/2;
         g.inDn=g.value<g.dnLv-g_tick/2;
        }
      else
        {
         g.inUp=g.value>g.p.px || (g.onSig && g.p.side>0 && g.value>=g.p.px);
         g.inDn=g.value<g.p.px || (g.onSig && g.p.side<0 && g.value<=g.p.px);
        }
     }
   g.sigOk=g.armed && (g.p.side>0 ? g.inUp : g.p.side<0 ? g.inDn : false);
   g.buyOk=!fgfOn || (g.open && fgfAllowBuy && g.inUp && (fgfAgainst || g.p.side>0));
   g.sellOk=!fgfOn || (g.open && fgfAllowSell && g.inDn && (fgfAgainst || g.p.side<0));
   g.zone=!fgfOn ? 2 : g.buyOk ? 1 : g.sellOk ? -1 : 0;
   g.newSig=i>0 && g.p.id>g_gate[i-1].p.id;
   g.ended=g.armed && !g.open;
   g.expired=fgfOn && g.ended && i>0 && !g_gate[i-1].ended;
   g_gate[i]=g;
  }

//+------------------------------------------------------------------+
//| Drawings                                                         |
//+------------------------------------------------------------------+
//--- Asking a chart anything (a property, an object, its indicators) makes the
//--- indicator wait, and a chart that two programs ask at the same moment can stop
//--- answering, sometimes for good; each question then waits 3 seconds. Commands
//--- are only sent off and do no harm. So the indicator remembers what it has
//--- drawn and sends changes only. Once drawn, it asks one thing every 5 seconds,
//--- and in timer events: at a price, other programs are busy with the chart.

//--- was the question answered? (ResetLastError before it)
bool FgfAnswered(void)
  {
   if(GetLastError()!=ERR_CHART_NO_REPLY)
      return true;
   g_mute=true;      // this chart is not asked again until the next look
   return false;
  }

//--- does a chart show this copy?
bool FgfListed(const long chart)
  {
   ResetLastError();
   bool found=ChartWindowFind(chart,g_shortName)>=0;
   return FgfAnswered() && found;
  }

string FgfName(const int group,const int slot,const int type)
  {
   return g_prefix+IntegerToString(group)+"_"+IntegerToString(slot)+"_"+IntegerToString(type);
  }

//--- One by one, because these are commands. ObjectsDeleteAll is a question, and
//--- gets no answer when the indicator is unloaded in the middle of a drawing.
void FgfDrop(const int group)
  {
   for(int i=ArraySize(g_slot[group].type)-1; i>=0; i--)
      if(g_slot[group].type[i]>=0)
        {
         ObjectDelete(g_chart,FgfName(group,i,g_slot[group].type[i]));
         g_slot[group].type[i]=-1;
        }
  }

void FgfClearDrawings(const bool keepMark=false)
  {
   if(g_chart>0 && g_marked)
     {
      for(int g=0; g<FGF_GROUPS; g++)
         FgfDrop(g);
      if(!keepMark)
         ObjectDelete(g_chart,g_prefix+FGF_MARK);
      ChartRedraw(g_chart);
     }
   g_marked=false;
   g_drawKey="";
  }

//--- the hidden object that marks a copy's drawings: always there, sent first
void FgfMark(void)
  {
   string name=g_prefix+FGF_MARK;
   g_marked=ObjectCreate(g_chart,name,FGF_MARKTYPE,0,0,0) || g_marked;
   ObjectSetInteger(g_chart,name,OBJPROP_TIMEFRAMES,OBJ_NO_PERIODS);
   ObjectSetInteger(g_chart,name,OBJPROP_SELECTABLE,false);
   ObjectSetInteger(g_chart,name,OBJPROP_HIDDEN,true);
  }

//--- Remove the drawings of copies that no longer run on this chart: left behind
//--- by version 1.22 and before, or brought back by a restart or a template.
void FgfSweep(void)
  {
   string copy[];
   string names="";
   int n=0,gone=0;
   bool own=false;
   ResetLastError();
   for(int i=ObjectsTotal(g_chart,0,FGF_MARKTYPE)-1; i>=0 && GetLastError()==0; i--)
     {
      string name=ObjectName(g_chart,i,0,FGF_MARKTYPE);
      int a=StringLen(FGF_SET),b=StringLen(name)-StringLen(FGF_MARK)-1;
      own=own || name==g_prefix+FGF_MARK;
      if(b<=a || StringFind(name,FGF_SET)!=0 || StringSubstr(name,b)!="_"+FGF_MARK || name==g_prefix+FGF_MARK)
         continue;
      ArrayResize(copy,n+1);
      copy[n++]=StringSubstr(name,a,b-a);
     }
   if(!FgfAnswered())
      return;
   if(g_marked && !own)
      FgfMark();   // deleted by something else
   //--- the copies that do run here (asked last: a copy is listed before it draws)
   ResetLastError();
   for(int i=ChartIndicatorsTotal(g_chart,0)-1; i>=0 && GetLastError()==0; i--)
      names+=ChartIndicatorName(g_chart,0,i)+"\n";
   if(!FgfAnswered())
      return;
   bool complete=GetLastError()==0 && StringFind(names,g_shortName)>=0;
   for(int i=0; i<=n && complete && !g_mute; i++)   // the last one: version 1.22 and before
      if(StringFind(names,i<n ? "["+copy[i]+"]" : FGF_OLDNAME)<0)
        {
         ResetLastError();
         int deleted=ObjectsDeleteAll(g_chart,i<n ? FGF_SET+copy[i]+"_" : FGF_OLDSET);
         if(FgfAnswered() && deleted>0)
            gone+=deleted;
        }
   if(!g_mute)
      g_sweeps++;
   if(gone>0)
     {
      Print("FlashGold filter: removed ",gone," old drawings that were left on this chart");
      ChartRedraw(g_chart);
     }
  }

//--- size and background of the chart; true = changed
bool FgfSize(void)
  {
   int w=0,h=0,bg=0;
   g_sizeDue=false;
   ResetLastError();
   w=(int)ChartGetInteger(g_chart,CHART_WIDTH_IN_PIXELS);
   if(w>0 && GetLastError()==0)
      h=(int)ChartGetInteger(g_chart,CHART_HEIGHT_IN_PIXELS,0);
   if(h>0 && GetLastError()==0)
      bg=(int)ChartGetInteger(g_chart,CHART_COLOR_BACKGROUND);
   if(!FgfAnswered())
      g_sizeDue=true;   // asked again at the next look
   if(GetLastError()!=0 || w<=0 || h<=0)
      return false;
   bool changed=w!=g_width || h!=g_height || bg!=g_back;
   g_width=w; g_height=h; g_back=bg;
   return changed;
  }

//--- is a drawing on the chart, with the text that was sent? (no answer = yes)
bool FgfThere(const int group,const int slot)
  {
   int type=g_slot[group].type[slot];
   string name=FgfName(group,slot,type);
   bool there;
   ResetLastError();
   if(type==OBJ_TEXT || type==OBJ_LABEL)
     {
      string text=ObjectGetString(g_chart,name,OBJPROP_TEXT),sent=g_slot[group].sent[slot];   // "sent" ends with it
      StringTrimRight(text); StringTrimRight(sent);
      int at=StringLen(sent)-StringLen(text);
      there=text!="" && at>=0 && StringSubstr(sent,at)==text;
     }
   else
      there=ObjectFind(g_chart,name)>=0;
   int error=GetLastError();   // 4100 to 4199: no answer, or the chart was closed
   return !FgfAnswered() || there || (error>=4100 && error<4200);
  }

//--- the number of drawings of a type (-1: all), and one of them by chance
int FgfCount(const int type,int &group,int &slot)
  {
   int count=0;
   for(int g=0; g<FGF_GROUPS; g++)
      for(int i=ArraySize(g_slot[g].type)-1; i>=0; i--)
         if(g_slot[g].type[i]>=0 && (type<0 || g_slot[g].type[i]==type))
           {
            count++;
            if(MathRand()%count==0)   // so each of them has the same chance
              {
               group=g; slot=i;
              }
           }
   return count;
  }

//--- Is everything still there that was sent? One question: is one of the drawings
//--- there (in turn a text of the status box and any), or, every second time, are
//--- there enough objects of a type (the next one)? true = no: all is drawn again
bool FgfDamaged(void)
  {
   if(!g_marked || --g_checkIn>0)
      return false;
   int types[7]={OBJ_LABEL,OBJ_RECTANGLE,OBJ_TREND,OBJ_TEXT,OBJ_ARROW_UP,OBJ_ARROW_DOWN,OBJ_RECTANGLE_LABEL};
   int type=0,count=0,group=0,slot=0;
   bool bad=false;
   g_turn++;
   if(g_turn%2==0)
     {
      if((g_turn%4==0 && FgfCount(OBJ_LABEL,group,slot)>0) || FgfCount(-1,group,slot)>0)
         bad=!FgfThere(group,slot);
     }
   else
     {
      for(int k=0; k<7 && count==0; k++)
        {
         type=types[g_type];
         g_type=(g_type+1)%7;
         count=FgfCount(type,group,slot);
        }
      if(count==0)
         return false;   // nothing drawn
      ResetLastError();
      int shown=ObjectsTotal(g_chart,0,type);
      bad=FgfAnswered() && GetLastError()==0 && shown<count;
     }
   //--- something else may delete them again and again: then look less often
   g_repairs=bad ? MathMin(g_repairs+6,24) : MathMax(g_repairs-1,0);
   g_checkIn=g_repairs>18 ? 10 : 1;
   if(bad)
     {
      for(int g=0; g<FGF_GROUPS; g++)
         FgfDrop(g);
      FgfMark();
      g_drawKey="";
     }
   return bad;
  }

//--- The chart that shows this very instance (-1: used through iCustom only); in
//--- between two looks the last answer holds. One question every 5 seconds, in
//--- turn: is the copy still shown, is everything drawn still there, what is the
//--- background, is everything there. Old drawings and the chart's size as well,
//--- four times at the start and then every 5 minutes.
long FgfDisplayChart(void)
  {
   if(GetTickCount64()<g_lookAt)
      return g_chart;
   int turn=++g_looks%4;
   bool all=g_chart<=0 || g_sweeps<4 || g_looks%60==0;
   long id=g_chart,own=g_chart>0 ? g_chart : ChartID();
   g_mute=false;
   if(all || turn==0 || g_silent>0)   // after no answer this is asked first
     {
      id=FgfListed(own) ? own : g_mute ? g_chart : -1;   // no answer does not mean "gone"
      if(id<0 && !g_mute && (g_chart>0 || g_looks%3==0))   // a program may have put it on another chart
         for(long c=ChartFirst(); c>=0 && id<0; c=ChartNext(c))
            if(c!=own && FgfListed(c))
               id=c;
     }
   if(id>0 && id==g_chart && !g_mute)
     {
      if(all)
         FgfSweep();
      else if(turn==2)
        {
         ResetLastError();
         int back=(int)ChartGetInteger(g_chart,CHART_COLOR_BACKGROUND);
         if(FgfAnswered() && GetLastError()==0 && back!=g_back)
            g_sizeDue=true;
        }
      if(all || g_width<=0)
         g_sizeDue=true;
      if((all || turn%2==1) && !g_mute && FgfDamaged())
         g_again=true;
     }
   int wait=id>0 ? (g_sweeps<3 ? 900 : 4900) : g_looks<10 ? 200 : g_looks<20 ? 900 : 29900;
   g_silent=g_mute ? MathMin(g_silent+1,6) : 0;
   g_lookAt=GetTickCount64()+(g_mute ? 2000*g_silent*g_silent : wait);
   return id;
  }

//--- find the chart and take it over; false = there is nothing to draw on
bool FgfOnChart(const bool timer=false)
  {
   if(timer)
      g_timerAt=GetTickCount64();
   else if(g_chart>0 && GetTickCount64()-g_timerAt<5000)
      return true;      // the timer asks
   long id=FgfDisplayChart();
   if(id!=g_chart)
     {
      FgfClearDrawings();
      g_chart=id;
      g_width=0; g_height=0; g_sweeps=0;
      if(id>0)
        {
         FgfSweep();
         g_sizeDue=true;
         g_again=true;
        }
     }
   //--- A chart event can mean a new size. Moving prices cause such events, too, at
   //--- times every second: then one question every 5 seconds, about what the status
   //--- box depends on (width and height in turn if it depends on both).
   if(id>0 && g_event>0 && !g_mute && GetTickCount64()>=g_eventAt)
     {
      bool calm=GetTickCount64()>g_eventAt+10000;
      bool onWidth=fgfTblPos<=FGF_BOTTOM_RIGHT || fgfTblPos>=FGF_TOP_CENTER;
      bool onHeight=fgfTblPos!=FGF_TOP_RIGHT && fgfTblPos!=FGF_TOP_LEFT && fgfTblPos!=FGF_TOP_CENTER;
      g_event=calm ? 0 : g_event-1;
      g_eventAt=GetTickCount64()+4900;
      g_wide=onWidth && !(onHeight && g_wide);
      ResetLastError();
      int size=calm ? 0 : (int)ChartGetInteger(g_chart,g_wide ? CHART_WIDTH_IN_PIXELS : CHART_HEIGHT_IN_PIXELS);
      if(calm || !FgfAnswered() || (GetLastError()==0 && size>0 && size!=(g_wide ? g_width : g_height)))
         g_sizeDue=true;
     }
   if(id>0 && g_sizeDue && !g_mute && FgfSize())
     {
      g_again=true;
      g_eventAt=0;      // the window is being changed: follow it closely
     }
   return id>0;
  }

//--- mix a color into the chart background (MT5 objects have no opacity)
color FgfBlend(const color c,const double share)
  {
   int fg=(int)c,out=0;
   for(int s=0; s<24; s+=8)
     {
      double v=((fg>>s)&255)*share+((g_back>>s)&255)*(1.0-share);
      out|=((int)MathRound(v))<<s;
     }
   return (color)out;
  }

//--- The object of a slot. true = new or changed: its properties must be sent.
//--- "want" holds these properties as text, and ends with the object's text.
bool FgfPut(const int group,const int slot,const ENUM_OBJECT type,const string want,string &name)
  {
   int have=ArraySize(g_slot[group].type);
   if(slot>=have)
     {
      ArrayResize(g_slot[group].type,slot+1,512);
      ArrayResize(g_slot[group].sent,slot+1,512);
      ArrayResize(g_slot[group].used,slot+1,512);
      for(int i=have; i<=slot; i++)
        {
         g_slot[group].type[i]=-1; g_slot[group].sent[i]=""; g_slot[group].used[i]=false;
        }
     }
   g_slot[group].used[slot]=true;
   int was=g_slot[group].type[slot];
   if(was==(int)type && g_slot[group].sent[slot]==want)
      return false;
   name=FgfName(group,slot,(int)type);
   if(was!=(int)type)
     {
      if(was>=0)
         ObjectDelete(g_chart,FgfName(group,slot,was));
      g_slot[group].type[slot]=-1;
      if(!g_marked)
         FgfMark();
      if(!g_marked || !ObjectCreate(g_chart,name,type,0,0,0))
        {
         g_refused=true;
         g_boxUnder=true;   // the missing part must not come to lie over the rest
         return false;
        }
      ObjectSetInteger(g_chart,name,OBJPROP_SELECTABLE,false);
      ObjectSetInteger(g_chart,name,OBJPROP_HIDDEN,true);
      ObjectSetString(g_chart,name,OBJPROP_TOOLTIP,"\n");
      g_slot[group].type[slot]=(int)type;
      if(group!=0 && group!=4)
         g_boxUnder=true;   // new objects lie over older ones
     }
   g_slot[group].sent[slot]=want;
   g_sent=true;
   return true;
  }

//--- delete what the drawing just made no longer uses
void FgfTrim(const int group)
  {
   for(int i=ArraySize(g_slot[group].type)-1; i>=0; i--)
     {
      if(!g_slot[group].used[i] && g_slot[group].type[i]>=0)
        {
         ObjectDelete(g_chart,FgfName(group,i,g_slot[group].type[i]));
         g_slot[group].type[i]=-1;
         g_sent=true;
        }
      g_slot[group].used[i]=false;
     }
  }

void FgfText(const int group,const int slot,const datetime t,const double price,const string text,
             const color c,const ENUM_ANCHOR_POINT anchor)
  {
   string name;
   if(!FgfPut(group,slot,OBJ_TEXT,StringFormat("%I64d|%.15G|%d|%d|",(long)t,price,(int)c,(int)anchor)+text,name))
      return;
   ObjectMove(g_chart,name,0,t,price);
   ObjectSetString(g_chart,name,OBJPROP_TEXT,text);
   ObjectSetString(g_chart,name,OBJPROP_FONT,"Arial");
   ObjectSetInteger(g_chart,name,OBJPROP_FONTSIZE,8);
   ObjectSetInteger(g_chart,name,OBJPROP_COLOR,c);
   ObjectSetInteger(g_chart,name,OBJPROP_ANCHOR,anchor);
  }

void FgfLine(const int slot,const datetime t1,const datetime t2,const double price,
             const color c,const ENUM_LINE_STYLE style,const int width)
  {
   string name;
   if(!FgfPut(1,slot,OBJ_TREND,StringFormat("%I64d|%I64d|%.15G|%d|%d|%d",(long)t1,(long)t2,price,(int)c,(int)style,width),name))
      return;
   ObjectMove(g_chart,name,0,t1,price);
   ObjectMove(g_chart,name,1,t2,price);
   ObjectSetInteger(g_chart,name,OBJPROP_COLOR,c);
   ObjectSetInteger(g_chart,name,OBJPROP_STYLE,style);
   ObjectSetInteger(g_chart,name,OBJPROP_WIDTH,width);
   ObjectSetInteger(g_chart,name,OBJPROP_RAY_RIGHT,false);
  }

string FgfPrice(const double v) { return v==FGF_NA ? "-" : DoubleToString(v,g_digits); }

//--- Shade, levels and marks: gone through when a candle, signal or zone changes.
//--- A stretch and a signal keep their slot while shown, so old ones cost nothing.
void FgfDrawHistory(void)
  {
   int n=ArraySize(g_gate),stretches=0;
   datetime next=g_time[n-1]+PeriodSeconds();
   string name;
   if(g_top<g_high[n-1]*10 || g_high[n-1]<=0)
      g_top=g_high[n-1]*100;      // upper edge of the shade, far above the chart
   color cBuy=FgfBlend(clrGreen,0.15),cSell=FgfBlend(clrRed,0.15),cNone=FgfBlend(clrGray,0.12);
   color cUp=FgfBlend(clrLime,0.6),cDn=FgfBlend(clrRed,0.6);

   //--- shade: one background rectangle per stretch of the same zone
   if(fgfShowBg && fgfOn)
      for(int e=n-1; e>=0 && stretches<FGF_MAXSHADE; )
        {
         int s=e;
         while(s>0 && g_gate[s-1].open==g_gate[e].open && g_gate[s-1].zone==g_gate[e].zone)
            s--;
         if(g_gate[e].open)
           {
            int z=g_gate[e].zone;
            color c=z>0 ? cBuy : z<0 ? cSell : cNone;
            datetime x2=e<n-1 ? g_time[e+1] : next;
            if(FgfPut(0,g_stretchNo[e]%FGF_MAXSHADE,OBJ_RECTANGLE,StringFormat("%I64d|%I64d|%.15G|%d",(long)g_time[s],(long)x2,g_top,(int)c),name))
              {
               ObjectMove(g_chart,name,0,g_time[s],0);
               ObjectMove(g_chart,name,1,x2,g_top);
               ObjectSetInteger(g_chart,name,OBJPROP_COLOR,c);
               ObjectSetInteger(g_chart,name,OBJPROP_FILL,true);
               ObjectSetInteger(g_chart,name,OBJPROP_BACK,true);
              }
            stretches++;
           }
         e=s-1;
        }
   FgfTrim(0);

   //--- each signal's level, band edges and mark, newest first
   int signals=0;
   int to=n-1;                    // last candle of the signal being drawn
   for(int i=n-1; i>=0 && fgfOn && signals<FGF_MAXSIG; i--)
     {
      int slot=g_signalNo[i]%FGF_MAXSIG;
      if(g_gate[i].expired)
         FgfText(5,slot,g_time[i],g_high[i],"x FGF end",clrOrange,ANCHOR_LOWER);
      if(!g_gate[i].p.at || (i>0 && g_gate[i-1].p.id==g_gate[i].p.id))
         continue;
      int stop=to;                // the last candle the permission was open
      while(stop>=i && !g_gate[stop].open)
         stop--;
      double lv=g_gate[i].p.px;
      bool buy=g_gate[i].p.side>0;
      color c=buy ? clrLime : clrRed;
      if(fgfShowLv && stop>=i)
        {
         datetime x2=stop==n-1 ? next : g_time[stop+1];
         FgfLine(slot*4,g_time[i],x2,lv,c,STYLE_SOLID,2);
         if(g_gate[i].band>0)
           {
            FgfLine(slot*4+1,g_time[i],x2,g_gate[i].upLv,cUp,STYLE_DASH,1);
            FgfLine(slot*4+2,g_time[i],x2,g_gate[i].dnLv,cDn,STYLE_DASH,1);
           }
         FgfText(1,slot*4+3,g_time[i],lv,(buy ? "BUY" : "SELL")+" signal "+g_tag+" @ "+FgfPrice(lv)+" ",c,ANCHOR_RIGHT);
        }
      if(fgfSigMark && g_gate[i].newSig)
        {
         double y=buy ? g_low[i] : g_high[i];
         if(FgfPut(2,slot,buy ? OBJ_ARROW_UP : OBJ_ARROW_DOWN,StringFormat("%I64d|%.15G|%d",(long)g_time[i],y,(int)c),name))
           {
            ObjectMove(g_chart,name,0,g_time[i],y);
            ObjectSetInteger(g_chart,name,OBJPROP_ANCHOR,buy ? ANCHOR_TOP : ANCHOR_BOTTOM);
            ObjectSetInteger(g_chart,name,OBJPROP_COLOR,c);
            ObjectSetInteger(g_chart,name,OBJPROP_WIDTH,2);
           }
        }
      signals++;
      to=i-1;
     }
   FgfTrim(1);
   FgfTrim(2);
   FgfTrim(5);
  }

//--- a zone's edge as text (the last price that is not allowed, or the first
//--- that is on the signal candle with no band)
string FgfEdge(const FgfGate &g,const bool up)
  {
   if(g.p.px==FGF_NA)
      return "-";
   bool incl=g.band==0 && g.onSig && (up ? g.p.side>0 : g.p.side<0);
   double edge=up ? g.upLv : g.dnLv,k=edge/g_tick;
   if(g.band<=0)
      edge=(up!=incl ? MathFloor(k+1e-9) : MathCeil(k-1e-9))*g_tick;
   return (up ? (incl ? ">= " : "> ") : (incl ? "<= " : "< "))+FgfPrice(edge);
  }

string FgfRefText(void)
  {
   int m=g_filterSec/60;
   if(m<=2) return "1m: level 50/50  signal 50/49  reversed 50/51";
   if(m<=10) return "5m: level 51/51  signal 49/49  reversed 51/51";
   if(m<=22) return "15m: level 51/51  signal 48/48  reversed 52/52";
   if(m<=45) return "30m: level 51/52  signal 49/48  reversed 51/52";
   if(m<=90) return "1H: level 50/49  signal 48/50  reversed 52/50";
   if(m<=180) return "2H: level 49/52  signal 49/48  reversed 51/52";
   if(m<=360) return "4H: level 49/53  signal 49/48  reversed 51/52";
   if(m<=720) return "8H: level 51/48  signal 48/51  reversed 52/49";
   if(m>=1080 && m<=2880) return "1D: level 49/57  signal 53/43  reversed 47/57";
   return "-";
  }

string FgfPct(const double a,const double b)
  {
   return (a==FGF_NA ? "-" : DoubleToString(a*100,0)+"%")+" / "+(b==FGF_NA ? "-" : DoubleToString(b*100,0)+"%");
  }

string g_cell[28];
color  g_cellColor[28];
int    g_rows=0;
void FgfRow(const string a,const string b,const color cb,const color ca=clrWhite)
  {
   g_cell[g_rows*2]=a; g_cell[g_rows*2+1]=b;
   g_cellColor[g_rows*2]=ca; g_cellColor[g_rows*2+1]=cb;
   g_rows++;
  }

//--- the zone names at the last candle and the status box: every tick
void FgfDrawStatus(void)
  {
   int n=ArraySize(g_gate);
   FgfGate g=g_gate[n-1];
   int side=g.p.side;
   //--- Tick + Minutes: the box also ends the permission by the real clock
   bool open=g.open && !(fgfCheck==FGF_TICK && fgfLast==FGF_MINUTES && g_now>=g.endAt);
   bool upOn=fgfAllowBuy && (fgfAgainst || side>0),dnOn=fgfAllowSell && (fgfAgainst || side<0);

   if(fgfShowLv && fgfOn && open && g.p.px!=FGF_NA)
     {
      datetime t=g_time[n-1]+3*PeriodSeconds();
      FgfText(3,0,t,g.upLv,(upOn ? "BUY ZONE " : "NO TRADE ")+FgfEdge(g,true),upOn ? clrLime : clrGray,ANCHOR_LEFT_LOWER);
      FgfText(3,1,t,g.dnLv,(dnOn ? "SELL ZONE " : "NO TRADE ")+FgfEdge(g,false),dnOn ? clrRed : clrGray,ANCHOR_LEFT_UPPER);
      if(g.band>0)
         FgfText(3,2,t,g.p.px,"NO TRADE (band)",clrGray,ANCHOR_LEFT);
     }
   FgfTrim(3);

   if(!fgfShowTbl || !fgfOn)
     {
      FgfTrim(4);
      return;
     }
   bool buy=open && g.buyOk,sell=open && g.sellOk,conf=open && g.sigOk;
   bool sideOn=side>0 ? fgfAllowBuy : fgfAllowSell;
   string act=side>0 ? "buy" : "sell";
   string why=!g.armed ? "waiting for a signal" : !open ? "permission ended" :
              !(g.inUp || g.inDn) ? "price at the level (band)" :
              g.inUp && !fgfAgainst && side<0 ? "above a SELL signal (against it)" :
              g.inDn && !fgfAgainst && side>0 ? "below a BUY signal (against it)" : "that side is switched off";
   string sig=!g.armed ? "-" : !open ? "- (permission ended)" :
              !conf ? "NOT CONFIRMED - do not "+act :
              sideOn ? "CONFIRMED - "+act+"s allowed" : "CONFIRMED - but "+act+"s are switched off";
   string left="-";
   if(open && fgfLast==FGF_MINUTES)
     {
      long s=MathMax(0,(long)g.endAt-(long)(fgfCheck==FGF_TICK ? g_now : g.clock));
      left=StringFormat("%02d:%02d",(int)(s/60),(int)(s%60));
     }
   else if(open && fgfLast==FGF_CANDLES)
      left=IntegerToString(g.endBar-g.idx)+(g.endBar-g.idx==1 ? " candle " : " candles ")+g_tag;
   else if(open)
      left="until next signal";
   string off=!g.armed ? "NO TRADE (no signal yet)" : !open ? "NO TRADE (permission ended)" : "NO TRADE there";
   bool upOk=open && upOn,dnOk=open && dnOn;
   string par=g.p.parent==FGF_NODIR ? "-" : g.p.parent>0 ? "BUY" : g.p.parent<0 ? "SELL" : "FLAT";
   string zones=g.p.active<0 ? "-" : IntegerToString(g.p.aligned)+"/"+IntegerToString(g.p.active);

   g_rows=0;
   FgfRow("FG filter "+g_tag,buy ? "BUY ZONE - buys allowed, no sells" : sell ? "SELL ZONE - sells allowed, no buys" : "NO TRADE - "+why,
          buy ? clrLime : sell ? clrRed : clrOrange);
   FgfRow("Signal (server time)",g.p.at==0 ? "-" : (side>0 ? "BUY " : "SELL ")+TimeToString(g.p.at,TIME_DATE|TIME_MINUTES)+" @ "+FgfPrice(g.p.px),
          side>0 ? clrLime : side<0 ? clrRed : clrWhite);
   FgfRow("Signal direction",sig,!g.armed ? clrWhite : conf && sideOn ? (side>0 ? clrLime : clrRed) : clrOrange);
   FgfRow("BUY ZONE  "+FgfEdge(g,true),buy ? "ALLOWED (now)" : upOk ? "allowed there" : off,buy ? clrLime : upOk ? clrSilver : clrOrange);
   FgfRow("SELL ZONE "+FgfEdge(g,false),sell ? "ALLOWED (now)" : dnOk ? "allowed there" : off,sell ? clrRed : dnOk ? clrSilver : clrOrange);
   FgfRow("NO TRADE band",g.p.px==FGF_NA ? "-" : g.band>0 ? FgfPrice(g.dnLv)+" - "+FgfPrice(g.upLv) :
          fgfBandAtr>0 && g.armed && g.p.atr==FGF_NA ? "off (no ATR yet at the signal)" : "off",clrWhite);
   FgfRow(fgfCheck==FGF_OPEN ? "Candle open" : fgfCheck==FGF_BAR_CLOSE ? "Last close" : "Price now",FgfPrice(g.value),clrWhite);
   FgfRow("Left",left,clrWhite);
   FgfRow("Last "+g_tag+" parent / zones",par+" / "+zones+" aligned",par=="BUY" ? clrLime : par=="SELL" ? clrRed : clrWhite);
   if(fgsShow)
     {
      string calls=g.p.score[6]==FGF_NA ? "-" : DoubleToString(g.p.score[6],0);
      FgfRow("Score ("+(fgsWin>0 ? "last "+IntegerToString(fgsWin) : "all")+", "+calls+" level calls)",
             "next 1 / "+IntegerToString(fgsH)+" "+g_tag+"  (50% = coin flip)",clrSilver,clrSilver);
      FgfRow("Level side (bare level)",FgfPct(g.p.score[0],g.p.score[1]),clrAqua,clrAqua);
      FgfRow("Signal direction",FgfPct(g.p.score[2],g.p.score[3]),clrSilver,clrSilver);
      FgfRow("Signal reversed",FgfPct(g.p.score[4],g.p.score[5]),clrSilver,clrSilver);
      FgfRow("BTC 2025-26 (1/10)",FgfRefText(),clrSilver,clrSilver);
     }

   //--- layout
   TextSetFont("Arial",-80);
   uint w=0,h=0;
   int wa=0,wb=0,rowH=0;
   for(int i=0; i<g_rows*2; i++)
     {
      TextGetSize(g_cell[i],w,h);
      if(i%2==0) wa=MathMax(wa,(int)w);
      else wb=MathMax(wb,(int)w);
      rowH=MathMax(rowH,(int)h+3);
     }
   int boxW=wa+wb+24,boxH=g_rows*rowH+8;
   int cw=g_width,ch=g_height;
   int x=6,y=20;   // below the symbol title
   if(fgfTblPos<=FGF_BOTTOM_RIGHT) x=cw-boxW-6;
   else if(fgfTblPos>=FGF_TOP_CENTER) x=(cw-boxW)/2;
   if(fgfTblPos==FGF_MIDDLE_RIGHT || fgfTblPos==FGF_MIDDLE_LEFT) y=(ch-boxH)/2;
   else if(fgfTblPos==FGF_BOTTOM_RIGHT || fgfTblPos==FGF_BOTTOM_LEFT || fgfTblPos==FGF_BOTTOM_CENTER) y=ch-boxH-6;
   x=MathMax(0,x); y=MathMax(0,y);

   if(g_boxUnder)
      FgfDrop(4);   // sent again as a whole, so it lies on top
   g_boxUnder=false;
   string name;
   if(FgfPut(4,0,OBJ_RECTANGLE_LABEL,StringFormat("%d|%d|%d|%d",x,y,boxW,boxH),name))
     {
      ObjectSetInteger(g_chart,name,OBJPROP_XDISTANCE,x);
      ObjectSetInteger(g_chart,name,OBJPROP_YDISTANCE,y);
      ObjectSetInteger(g_chart,name,OBJPROP_XSIZE,boxW);
      ObjectSetInteger(g_chart,name,OBJPROP_YSIZE,boxH);
      ObjectSetInteger(g_chart,name,OBJPROP_BGCOLOR,C'20,20,20');
      ObjectSetInteger(g_chart,name,OBJPROP_BORDER_TYPE,BORDER_FLAT);
      ObjectSetInteger(g_chart,name,OBJPROP_COLOR,clrDimGray);
     }
   for(int i=0; i<g_rows*2; i++)
     {
      int cx=x+6+(i%2)*(wa+12),cy=y+4+(i/2)*rowH;
      if(!FgfPut(4,i+1,OBJ_LABEL,StringFormat("%d|%d|%d|",cx,cy,(int)g_cellColor[i])+g_cell[i],name))
         continue;
      ObjectSetInteger(g_chart,name,OBJPROP_XDISTANCE,cx);
      ObjectSetInteger(g_chart,name,OBJPROP_YDISTANCE,cy);
      ObjectSetString(g_chart,name,OBJPROP_FONT,"Arial");
      ObjectSetInteger(g_chart,name,OBJPROP_FONTSIZE,8);
      ObjectSetInteger(g_chart,name,OBJPROP_COLOR,g_cellColor[i]);
      ObjectSetString(g_chart,name,OBJPROP_TEXT,g_cell[i]);
     }
   FgfTrim(4);
  }

void FgfRender(void)
  {
   if(!FgfOnChart())
      return;   // used through iCustom only: buffers, no drawings
   g_again=false; g_refused=false;
   int n=ArraySize(g_gate);
   string key=StringFormat("%d|%I64d|%d|%d|%d|%I64d",n,(long)g_time[n-1],g_gate[n-1].p.id,g_gate[n-1].zone,
                           (int)g_gate[n-1].open,(long)g_back);
   if(g_gate[n-1].newSig || g_gate[n-1].expired)   // its mark follows the forming candle
      key+="|"+DoubleToString(g_high[n-1],g_digits)+"|"+DoubleToString(g_low[n-1],g_digits);
   if(key!=g_drawKey)
     {
      FgfDrawHistory();
      g_drawKey=key;
     }
   FgfDrawStatus();
   if(g_refused)      // try again at the next tick or second
     {
      g_drawKey="";
      g_again=true;
     }
   if(g_sent)
      ChartRedraw(g_chart);
   g_sent=false;
  }

//+------------------------------------------------------------------+
//| Events                                                           |
//+------------------------------------------------------------------+
int OnInit(void)
  {
   string error;
   if(!FgfValidate(error))
     {
      Print("FlashGold filter inputs: ",error);
      return INIT_PARAMETERS_INCORRECT;
     }
   g_slots=0; g_ready=false; g_live=true; g_refreshAt=0; g_chart=-1; g_drawKey="";
   g_top=0; g_marked=false; g_sent=false; g_boxUnder=false; g_again=false;
   g_lookAt=0; g_looks=0; g_sweeps=0; g_silent=0; g_mute=false; g_sizeDue=false; g_timerAt=0;
   g_event=0; g_eventAt=0; g_priceAt=0;
   g_repairs=0; g_checkIn=0;
   g_filterSlot=FgfAddTf(fgfTf);
   g_parentSlot=FgfAddTf(fgfParentTf);
   bool use[6]={false,false,false,false,false,false};
   use[0]=fgfUseZ1; use[1]=fgfUseZ2; use[2]=fgfUseZ3; use[3]=fgfUseZ4; use[4]=fgfUseZ5; use[5]=fgfUseZ6;
   ENUM_TIMEFRAMES ztf[6];
   ztf[0]=fgfZTf1; ztf[1]=fgfZTf2; ztf[2]=fgfZTf3; ztf[3]=fgfZTf4; ztf[4]=fgfZTf5; ztf[5]=fgfZTf6;
   for(int z=0; z<6; z++)
      g_childSlot[z]=use[z] ? FgfAddTf(ztf[z]) : -1;
   g_filterSec=PeriodSeconds(g_tf[g_filterSlot].tf);
   g_tag=FgfTfLabel(g_tf[g_filterSlot].tf);
   g_digits=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);

   SetIndexBuffer(0,bufActive,INDICATOR_DATA);
   SetIndexBuffer(1,bufBuy,INDICATOR_DATA);
   SetIndexBuffer(2,bufSell,INDICATOR_DATA);
   SetIndexBuffer(3,bufLevel,INDICATOR_DATA);
   SetIndexBuffer(4,bufSignal,INDICATOR_DATA);
   SetIndexBuffer(5,bufEnded,INDICATOR_DATA);
   SetIndexBuffer(6,bufZone,INDICATOR_DATA);
   SetIndexBuffer(7,bufConfirmed,INDICATOR_DATA);
   SetIndexBuffer(8,bufScore,INDICATOR_DATA);
   string labels[9]={"FGF active","FGF buy allowed","FGF sell allowed","FGF level",
                     "FGF signal (1 buy, -1 sell)","FGF ended","FGF zone (1 buy, -1 sell, 0 no trade, 2 off)",
                     "FGF signal confirmed","FGF score (next candle)"};
   for(int i=0; i<9; i++)
     {
      PlotIndexSetInteger(i,PLOT_DRAW_TYPE,DRAW_NONE);
      PlotIndexSetDouble(i,PLOT_EMPTY_VALUE,EMPTY_VALUE);
      PlotIndexSetString(i,PLOT_LABEL,labels[i]);
     }
   //--- a name of its own: chart, moment of loading, a few more digits, and what
   //--- differs between two copies loaded on one chart at the same moment
   string instance=IntegerToString(ChartID()%1000000)+IntegerToString((long)(GetTickCount64()%100000000))+
                   IntegerToString((long)(GetMicrosecondCount()%1000))+
                   IntegerToString(g_filterSec/60)+IntegerToString((int)fgfTblPos);
   g_prefix=FGF_SET+instance+"_";
   g_shortName="FlashGold Direction Filter v1.23 ["+instance+"]";
   IndicatorSetString(INDICATOR_SHORTNAME,g_shortName);
   IndicatorSetInteger(INDICATOR_DIGITS,g_digits);
   if(EventSetTimer(1))
      g_timerAt=GetTickCount64();
   else
      Print("FlashGold filter: no display timer (error ",GetLastError(),"), drawings update on ticks only");
   return INIT_SUCCEEDED;
  }

//--- data missing: show nothing rather than an old answer
int FgfNotReady(void)
  {
   g_ready=false;
   ArrayInitialize(bufActive,EMPTY_VALUE); ArrayInitialize(bufBuy,EMPTY_VALUE);
   ArrayInitialize(bufSell,EMPTY_VALUE); ArrayInitialize(bufLevel,EMPTY_VALUE);
   ArrayInitialize(bufSignal,EMPTY_VALUE); ArrayInitialize(bufEnded,EMPTY_VALUE);
   ArrayInitialize(bufZone,EMPTY_VALUE); ArrayInitialize(bufConfirmed,EMPTY_VALUE);
   ArrayInitialize(bufScore,EMPTY_VALUE);
   FgfClearDrawings();
   return 0;
  }

int OnCalculate(const int rates_total,const int prev_calculated,const datetime &time[],
                const double &open[],const double &high[],const double &low[],const double &close[],
                const long &tick_volume[],const long &volume[],const int &spread[])
  {
   ArraySetAsSeries(time,false); ArraySetAsSeries(open,false); ArraySetAsSeries(high,false);
   ArraySetAsSeries(low,false); ArraySetAsSeries(close,false);
   g_priceAt=GetTickCount64();
   if(rates_total<1)
      return 0;
   if(g_tick<=0 && !FgfLoadTick())
      return FgfNotReady();

   //--- The last candle counts as forming until the next one opens, or until
   //--- the market is shut and its close time is a minute past.
   bool shut=FgfShut();
   g_now=shut ? TimeTradeServer() : FgfQuoteTime();
   g_lastEnd=FgfBarEnd(time[rates_total-1],(ENUM_TIMEFRAMES)_Period);
   bool live=!(shut && g_now>=g_lastEnd+60);
   g_live=live;

   //--- Only closed filter candles are used, so the signal needs a new
   //--- calculation only when a candle opened (or the last ones just closed).
   bool reset=!g_ready || prev_calculated<=0 || prev_calculated>rates_total;
   bool load=reset || !live;
   for(int i=0; i<g_slots && !load; i++)
      load=g_tf[i].Stale();
   int start=reset ? 0 : prev_calculated-1;
   if(load)
     {
      bool changed=false;
      for(int i=0; i<g_slots; i++)
         if(!g_tf[i].Load(changed))
            return FgfNotReady();
      if(!FgfBuildFilter())
         return FgfNotReady();
      if(changed)
         start=0;
      //--- chart candles since the last closed filter candles are judged again
      datetime from=g_filter[MathMax(0,ArraySize(g_filter)-3)].open;
      while(start>0 && time[start]>from)
         start--;
     }
   if(ArrayResize(g_gate,rates_total,1000)!=rates_total || ArrayResize(g_pick,rates_total,1000)!=rates_total ||
      ArrayResize(g_time,rates_total,1000)!=rates_total || ArrayResize(g_high,rates_total,1000)!=rates_total ||
      ArrayResize(g_low,rates_total,1000)!=rates_total || ArrayResize(g_stretchNo,rates_total,1000)!=rates_total ||
      ArrayResize(g_signalNo,rates_total,1000)!=rates_total)
     {
      Print("FlashGold filter: not enough memory for the chart history");
      return FgfNotReady();
     }
   if(start==0 || load)
      g_drawKey="";      // candles judged again: all drawings are gone through

   for(int i=start; i<rates_total; i++)
     {
      g_time[i]=time[i]; g_high[i]=high[i]; g_low[i]=low[i];
      FgfJudge(i,time[i],open[i],close[i],i>0 ? close[i-1] : FGF_NA,live && i==rates_total-1);
      bool first=i==0;
      g_stretchNo[i]=(first ? 0 : g_stretchNo[i-1])+
                     (g_gate[i].open && (first || !g_gate[i-1].open || g_gate[i-1].zone!=g_gate[i].zone) ? 1 : 0);
      g_signalNo[i]=(first ? 0 : g_signalNo[i-1])+(g_gate[i].p.at>0 && (first || g_gate[i-1].p.id!=g_gate[i].p.id) ? 1 : 0);
      bufActive[i]=fgfOn && g_gate[i].open ? 1 : 0;
      bufBuy[i]=g_gate[i].buyOk ? 1 : 0;
      bufSell[i]=g_gate[i].sellOk ? 1 : 0;
      bufLevel[i]=g_gate[i].p.px;
      bufSignal[i]=g_gate[i].newSig ? g_gate[i].p.side : 0;
      bufEnded[i]=g_gate[i].expired ? 1 : 0;
      bufZone[i]=g_gate[i].zone;
      bufConfirmed[i]=fgfOn && g_gate[i].open && g_gate[i].sigOk ? 1 : 0;
      bufScore[i]=fgsShow ? g_gate[i].p.score[0] : FGF_NA;
     }
   g_ready=true;
   g_refreshAt=0;
   FgfRender();
   return rates_total;
  }

void OnTimer(void)
  {
   //--- (before the data are complete, too: old drawings must not stay)
   bool shown=FgfOnChart(true);
   if(g_ready)
     {
      //--- attached to a chart after the calculation, or changed there: draw now
      if(shown && g_again)
         FgfRender();
      //--- The market shut while the last candle was forming. No tick will
      //--- finish it, so calculate again, as a reload would.
      if(!g_live || !FgfShut() || TimeTradeServer()<g_lastEnd+60)
         return;
     }
   //--- Or other timeframes were still loading: with the market closed no tick
   //--- would ever retry, so ask the chart for a new calculation once the data
   //--- are there. Asked again after 30 seconds if nothing came of it.
   if(g_refreshAt>0 && GetTickCount64()-g_refreshAt<30000)
      return;
   bool ok=g_tick>0 || FgfLoadTick();
   for(int i=0; i<g_slots; i++)
     {
      MqlRates x[];
      if(CopyRates(_Symbol,g_tf[i].tf,0,1,x)<1 || SeriesInfoInteger(_Symbol,g_tf[i].tf,SERIES_SYNCHRONIZED)==0)
         ok=false;
     }
   if(!ok || g_chart<=0 || g_mute)
      return;
   string symbol=ChartSymbol(g_chart);
   ENUM_TIMEFRAMES tf=symbol!="" ? ChartPeriod(g_chart) : PERIOD_CURRENT;
   g_refreshAt=GetTickCount64();
   if(tf!=PERIOD_CURRENT)   // the chart answered
      ChartSetSymbolPeriod(g_chart,symbol,tf);
  }

void OnChartEvent(const int id,const long &lparam,const double &dparam,const string &sparam)
  {
   if(id!=CHARTEVENT_CHART_CHANGE)
      return;
   g_event=2;         // the timer asks for the size, or this event if no timer runs
   if(GetTickCount64()-g_timerAt>=5000 && GetTickCount64()-g_priceAt>=5000)
      g_eventAt=0;    // neither timer events nor prices: nothing else would ask later
   if(g_chart<=0 && !g_mute)
      g_lookAt=0;     // perhaps just put on this chart
   if(FgfOnChart() && g_ready && g_again)
      FgfRender();
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   //--- A template saved with this copy brings back its drawings of that time,
   //--- even those it no longer knows: the mark lets the next copy remove them.
   FgfClearDrawings(reason==REASON_TEMPLATE);
  }
//+------------------------------------------------------------------+
