#include <bits/stdc++.h>
using std::string; typedef long long datetime; typedef unsigned long long mt_ulong;
#define ulong mt_ulong
template<class T> struct Arr{std::vector<T> v; T&operator[](int i){return v[i];}};
template<class T> int ArrayResize(Arr<T>&a,int n){a.v.resize(n);return n;}
struct MqlRates{datetime time;double open,high,low,close;};
const double EMPTY_VALUE=DBL_MAX; double _Point=0.01; string _Symbol="SYM"; enum ENUM_TIMEFRAMES{PERIOD_M5}; ENUM_TIMEFRAMES _Period=PERIOD_M5;
double g_csize=1, X_SPREAD=0; bool X_REALFILL=false, X_RANDOM=false; std::mt19937_64 X_rng(1);
void X_rand(bool&l,bool&s){ if(l||s){ bool u=X_rng()&1; l=u; s=!u; } }
#define MathMax(a,b) std::max<double>(a,b)
#define MathMin(a,b) std::min<double>(a,b)
#define MathAbs(a) fabs((double)(a))
#define MathFloor floor
#define MathCeil ceil
#define MathIsValidNumber(v) std::isfinite(v)
double NormalizeDouble(double v,int d){double p=pow(10,d);return round(v*p)/p;}
string DoubleToString(double v,int d){char b[64];snprintf(b,64,"%.*f",d,v);return b;}
string IntegerToString(long long v){return std::to_string(v);}
enum{TIME_DATE=1,TIME_SECONDS=4,TIME_MINUTES=2}; string TimeToString(datetime t,int){return std::to_string(t);} datetime StringToTime(string){return 0;}
string EnumToString(ENUM_TIMEFRAMES){return "PERIOD_M5";} void StringReplace(string&s,string a,string b){auto p=s.find(a);if(p!=string::npos)s.replace(p,a.size(),b);}
int StringFind(const string&s,const string&f){auto p=s.find(f);return p==string::npos?-1:(int)p;}
enum{SYMBOL_TRADE_CONTRACT_SIZE,SYMBOL_VOLUME_STEP,SYMBOL_VOLUME_MIN,SYMBOL_VOLUME_MAX,SYMBOL_ASK,SYMBOL_BID,SYMBOL_TRADE_STOPS_LEVEL,POSITION_SYMBOL,POSITION_MAGIC,POSITION_TYPE,POSITION_TYPE_BUY,POSITION_VOLUME,ACCOUNT_MARGIN_FREE,ORDER_TYPE_BUY,ORDER_TYPE_SELL,LOG_LEVEL_ERRORS,MQL_TESTER,INIT_SUCCEEDED};
double SymbolInfoDouble(string,int k){return k==SYMBOL_TRADE_CONTRACT_SIZE?g_csize:0.01;} long SymbolInfoInteger(string,int){return 0;}
int PositionsTotal(){return 0;} ulong PositionGetTicket(int){return 0;} string PositionGetString(int){return "";} long PositionGetInteger(int){return 0;} double PositionGetDouble(int){return 0;}
double AccountInfoDouble(int){return 0;} bool OrderCalcMargin(int,string,double,double,double&){return false;} int MQLInfoInteger(int){return 1;}
struct CTrade{void SetExpertMagicNumber(long){}void SetDeviationInPoints(int){}void SetTypeFillingBySymbol(string){}void LogLevel(int){}bool PositionClose(ulong){return true;}bool Buy(double,string,double,double,double,string){return true;}bool Sell(double,string,double,double,double,string){return true;}int ResultRetcode(){return 0;}};
const int INVALID_HANDLE=-1; enum{FILE_WRITE,FILE_TXT,FILE_ANSI,FILE_COMMON}; int FileOpen(string,int){return -1;} void FileWriteString(int,string){} void FileFlush(int){} void FileClose(int){}
datetime TimeCurrent(){return 0;} datetime iTime(string,int,int){return 0;} int CopyRates(string,int,int,int,Arr<MqlRates>&){return 0;}
template<class...A> void Comment(A...){}

struct T{int64_t ms;double p;}; T*X_t=nullptr; size_t X_n=0,X_i=0; int64_t X_DELAY=0,X_now=0,X_busy=0;
double X_late(double price){ if(X_DELAY<=0||!X_t) return price; int64_t g=X_now+X_DELAY; size_t k=X_i; while(k+1<X_n&&X_t[k+1].ms<=g)k++; X_busy=g; return X_t[k].p; }
