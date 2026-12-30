// A small MT5 broker: bid/ask from trade prices, order delay, stops level, rejects, broker-side SL/TP, deal history.
#include <bits/stdc++.h>
using std::string; typedef long long datetime; typedef unsigned long long mt_ulong;
#define ulong mt_ulong
typedef unsigned int uint;
template<class T> struct Arr{std::vector<T> v; T&operator[](int i){return v[i];}};
template<class T> int ArrayResize(Arr<T>&a,int n){a.v.resize(n);return n;}
struct MqlRates{datetime time;double open,high,low,close;}; struct MqlTick{double bid,ask;};
const double EMPTY_VALUE=DBL_MAX; double _Point=0.01; int _Digits=2; string _Symbol="SYM";
enum ENUM_TIMEFRAMES{PERIOD_X}; ENUM_TIMEFRAMES _Period=PERIOD_X; int g_tf=300; int PeriodSeconds(int){return g_tf;}
#define MathMax(a,b) std::max<double>(a,b)
#define MathMin(a,b) std::min<double>(a,b)
#define MathAbs(a) fabs((double)(a))
#define MathFloor floor
#define MathCeil ceil
#define MathRound round
#define MathIsValidNumber(v) std::isfinite(v)
double NormalizeDouble(double v,int d){double p=pow(10,d);return round(v*p)/p;}
string DoubleToString(double v,int d){char b[400];snprintf(b,400,"%.*f",d,v);return b;}
string IntegerToString(long long v){return std::to_string(v);}
enum{TIME_DATE=1,TIME_SECONDS=4,TIME_MINUTES=2};
string TimeToString(datetime t,int){time_t x=t;char b[32];strftime(b,32,"%Y.%m.%d %H:%M:%S",gmtime(&x));return b;}
string EnumToString(ENUM_TIMEFRAMES){return "PERIOD_"+std::to_string(g_tf/60);} void StringReplace(string&s,string a,string b){auto p=s.find(a);if(p!=string::npos)s.replace(p,a.size(),b);}
int StringFind(const string&s,const string&f){auto p=s.find(f);return p==string::npos?-1:(int)p;}
enum{SYMBOL_TRADE_CONTRACT_SIZE,SYMBOL_VOLUME_STEP,SYMBOL_VOLUME_MIN,SYMBOL_VOLUME_MAX,SYMBOL_TRADE_TICK_SIZE,SYMBOL_TRADE_STOPS_LEVEL,SYMBOL_TRADE_FREEZE_LEVEL};
enum{POSITION_SYMBOL,POSITION_COMMENT,POSITION_MAGIC,POSITION_TYPE,POSITION_IDENTIFIER,POSITION_TIME,POSITION_VOLUME,POSITION_PRICE_OPEN,POSITION_SL,POSITION_TP}; enum{POSITION_TYPE_BUY,POSITION_TYPE_SELL};
enum{ACCOUNT_EQUITY,ACCOUNT_MARGIN_FREE,LOG_LEVEL_ERRORS,MQL_TESTER,INIT_SUCCEEDED,INIT_PARAMETERS_INCORRECT};
enum ENUM_ORDER_TYPE{ORDER_TYPE_BUY,ORDER_TYPE_SELL};
enum{DEAL_PROFIT,DEAL_COMMISSION,DEAL_SWAP,DEAL_VOLUME,DEAL_PRICE,DEAL_ENTRY,DEAL_REASON}; enum{DEAL_ENTRY_IN,DEAL_ENTRY_OUT}; enum{DEAL_REASON_EXPERT=3,DEAL_REASON_SL=4,DEAL_REASON_TP=5};
enum{TRADE_RETCODE_REJECT=10006,TRADE_RETCODE_PLACED=10008,TRADE_RETCODE_DONE,TRADE_RETCODE_DONE_PARTIAL,TRADE_RETCODE_INVALID_STOPS=10016};
struct T{int64_t ms;double p;};
struct Deal{long pos;int entry,reason;double vol,price,profit,comm;}; struct Pos{long id;int side;double lots,open,sl,tp;datetime time;string comment;double comm;};
struct Broker{
  const T*t;size_t n,i=0;int64_t now=0; double spread=0,commPct=0.01,cash=10000,csize=1,vmin=0.01,vstep=0.01; int stops=0; int delay=0; double rejectP=0; std::mt19937 rng{5};
  std::vector<Pos> P; std::vector<Deal> D; std::vector<std::vector<int>> byPos{1}; long next=1; long sel=-1; long hist=0; std::vector<MqlRates> bars; // last = forming
  long nRej=0,nInv=0,maxPos=0,noSL=0,sent=0; std::map<string,double> gv; double peakEq=0,dd=0,ddp=0;
  double bid(){return t[i].p;} double ask(){return t[i].p+spread;}
  double eq(){double e=cash;for(auto&p:P)e+=p.side*(( p.side>0?bid():ask())-p.open)*p.lots*csize;return e;}
  void close(size_t k,double px,int reason){Pos p=P[k];double pr=p.side*(px-p.open)*p.lots*csize,c=-p.lots*csize*px*commPct/100;cash+=pr+c;byPos[p.id].push_back(D.size());D.push_back({p.id,DEAL_ENTRY_OUT,reason,p.lots,px,pr,c});P.erase(P.begin()+k);peakEq=std::max(peakEq,cash);dd=std::max(dd,peakEq-cash);ddp=std::max(ddp,(peakEq-cash)/peakEq);}
  void bar(){datetime b=now/1000/g_tf*g_tf;double p=t[i].p;if(bars.empty()||bars.back().time!=b)bars.push_back({b,p,p,p,p});else{auto&x=bars.back();x.high=std::max(x.high,p);x.low=std::min(x.low,p);x.close=p;}}
  void server(){for(size_t k=0;k<P.size();){Pos&p=P[k];double x=p.side>0?bid():ask();if(p.sl>0&&p.side*(x-p.sl)<=0)close(k,x,DEAL_REASON_SL);else if(p.tp>0&&p.side*(x-p.tp)>=0)close(k,p.tp,DEAL_REASON_TP);else k++;}}
  bool step(){if(i+1>=n)return false;i++;now=std::max(now,t[i].ms);bar();server();return true;}
  void travel(){int64_t g=now+delay;while(i+1<n&&t[i+1].ms<=g)step();now=std::max(now,g);} // market moves while the order is on its way
} B;
template<class A> double SymbolInfoDouble(A,int k){return k==SYMBOL_TRADE_CONTRACT_SIZE?B.csize:k==SYMBOL_VOLUME_STEP?B.vstep:k==SYMBOL_VOLUME_MIN?B.vmin:k==SYMBOL_VOLUME_MAX?1000:0.01;}
template<class A> long SymbolInfoInteger(A,int k){return k==SYMBOL_TRADE_STOPS_LEVEL?B.stops:0;}
bool SymbolInfoTick(const string&,MqlTick&x){x.bid=B.bid();x.ask=B.ask();return true;}
int PositionsTotal(){return B.P.size();} ulong PositionGetTicket(int k){B.sel=k;return B.P[k].id;}
string PositionGetString(int k){return k==POSITION_SYMBOL?_Symbol:B.P[B.sel].comment;}
long g_magic=0;
long PositionGetInteger(int k){auto&p=B.P[B.sel];return k==POSITION_MAGIC?g_magic:k==POSITION_TYPE?(p.side>0?0:1):k==POSITION_TIME?p.time:p.id;}
double PositionGetDouble(int k){auto&p=B.P[B.sel];return k==POSITION_VOLUME?p.lots:k==POSITION_PRICE_OPEN?p.open:k==POSITION_SL?p.sl:p.tp;}
bool HistorySelectByPosition(long id){B.hist=id;return true;} int HistoryDealsTotal(){return B.byPos[B.hist].size();} ulong HistoryDealGetTicket(int k){return B.byPos[B.hist][k]+1;}
double HistoryDealGetDouble(ulong d,int k){auto&x=B.D[d-1];return k==DEAL_PROFIT?x.profit:k==DEAL_COMMISSION?x.comm:k==DEAL_VOLUME?x.vol:k==DEAL_PRICE?x.price:0;}
long HistoryDealGetInteger(ulong d,int k){auto&x=B.D[d-1];return k==DEAL_ENTRY?x.entry:x.reason;}
double AccountInfoDouble(int k){double e=B.eq();if(k==ACCOUNT_EQUITY)return e;for(auto&p:B.P)e-=p.lots*B.csize*p.open*0.01;return e;}
bool OrderCalcProfit(int ot,string,double l,double a,double b,double&r){r=(ot==ORDER_TYPE_BUY?1:-1)*(b-a)*l*B.csize;return true;}
bool OrderCalcMargin(int,string,double l,double p,double&r){r=l*p*B.csize*0.01;return true;}
bool GlobalVariableCheck(string n){return B.gv.count(n);} double GlobalVariableGet(string n){return B.gv[n];} void GlobalVariableSet(string n,double v){B.gv[n]=v;}
ulong GetTickCount64(){return B.now;} datetime TimeCurrent(){return B.now/1000;} int MQLInfoInteger(int){return 1;}
datetime iTime(string,int,int s){int k=(int)B.bars.size()-1-s;return k<0?0:B.bars[k].time;}
int iBarShift(string,int,datetime x){int k=B.bars.size()-1;while(k>0&&B.bars[k].time>x)k--;return B.bars.size()-1-k;}
int CopyRates(string,int,int st,int c,Arr<MqlRates>&o){int e=(int)B.bars.size()-st;int b=std::max(0,e-c);if(e<=b)return -1;o.v.assign(B.bars.begin()+b,B.bars.begin()+e);return e-b;}
struct CTrade{uint rc=0; uint ResultRetcode(){return rc;}
  void SetExpertMagicNumber(long m){g_magic=m;}void SetDeviationInPoints(int){}void SetTypeFillingBySymbol(string){}void LogLevel(int){}
  bool rej(){B.sent++;B.travel();if(B.rejectP>0&&std::uniform_real_distribution<>()(B.rng)<B.rejectP){B.nRej++;rc=TRADE_RETCODE_REJECT;return true;}rc=TRADE_RETCODE_DONE;return false;}
  bool open(int s,double l,double sl,double tp,string c){if(rej())return false;double px=s>0?B.ask():B.bid(),x=s>0?B.bid():B.ask(),m=B.stops*_Point;
    if(l<B.vmin-1e-9||(sl>0&&s*(x-sl)<=m)||(tp>0&&s*(tp-x)<=m)){B.nInv++;rc=TRADE_RETCODE_INVALID_STOPS;return false;}
    double cm=-l*B.csize*px*B.commPct/100;B.cash+=cm;long id=B.next++;B.byPos.resize(B.next);B.byPos[id].push_back(B.D.size());B.D.push_back({id,DEAL_ENTRY_IN,3,l,px,0,cm});B.P.push_back({id,s,l,px,sl,tp,(datetime)(B.now/1000),c,cm});B.maxPos=std::max<long>(B.maxPos,B.P.size());if(sl<=0)B.noSL++;return true;}
  bool Buy(double l,string,double,double sl,double tp,string c){return open(1,l,sl,tp,c);} bool Sell(double l,string,double,double sl,double tp,string c){return open(-1,l,sl,tp,c);}
  bool PositionClose(ulong id,ulong=0){if(rej())return false;for(size_t k=0;k<B.P.size();k++)if((ulong)B.P[k].id==id){B.close(k,B.P[k].side>0?B.bid():B.ask(),3);return true;}rc=10036;return false;}
  bool PositionModify(ulong id,double sl,double tp){if(rej())return false;for(auto&p:B.P)if((ulong)p.id==id){double x=p.side>0?B.bid():B.ask();if(sl<=0||p.side*(x-sl)<=B.stops*_Point){B.nInv++;rc=TRADE_RETCODE_INVALID_STOPS;return false;}p.sl=sl;p.tp=tp;return true;}rc=10036;return false;}
};
const int INVALID_HANDLE=-1; enum{FILE_WRITE=1,FILE_TXT=2,FILE_ANSI=4,FILE_COMMON=8,FILE_READ=16,FILE_SHARE_READ=32,SEEK_END_=2}; FILE*g_f=nullptr;
int FileOpen(string n,int){g_f=fopen(n.c_str(),"a");return 1;} void FileWriteString(int,string s){fputs(s.c_str(),g_f);} void FileFlush(int){} void FileClose(int){fclose(g_f);} void FileSeek(int,int,int){}
template<class...A> void Comment(A...){} template<class...A> void Print(A...){fprintf(stderr,"EA refused inputs\n");}
