// A small simulated MetaTrader 5: just what the indicator uses. The state lives in the host program (host.cpp).
#pragma once
#include <string>
#include <vector>
#include <cmath>
#include <cfloat>
#include <climits>
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <type_traits>
#include <algorithm>
#include <sys/types.h>
typedef std::string string; typedef long datetime; typedef int color; 
#define EMPTY_VALUE DBL_MAX
inline std::string S(const char *p){ return std::string(p); }
[[noreturn]] void host_die(const char *why);
//--- dynamic array with range check (MetaTrader stops the program on "array out of range") and rubbish in new cells
template<class T> struct Arr
  {
   T *d=nullptr; int n=0,cap=0;
   Arr(){} Arr(const Arr&)=delete; Arr& operator=(const Arr&)=delete; ~Arr(){ delete[] d; }
   T& operator[](long i){ if(i<0 || i>=n) host_die("array out of range"); return d[i]; }
   const T& operator[](long i) const { if(i<0 || i>=n) host_die("array out of range"); return d[i]; }
   int resize(int m,int res=0)
     {
      if(m>cap){ int c=m+res; T *e=new T[c]; for(int i=0;i<n;i++) e[i]=d[i]; delete[] d; d=e; cap=c; }
      if constexpr(std::is_same<T,std::string>::value) for(int i=n;i<m;i++) d[i]="<rubbish>";
      else if constexpr(std::is_same<T,bool>::value) for(int i=n;i<m;i++) d[i]=true;
      else if constexpr(std::is_trivially_copyable<T>::value) { if(m>n) memset((void*)(d+n),0x5B,sizeof(T)*(m-n)); }
      n=m; return m;
     }
   void clear(){ delete[] d; d=nullptr; n=cap=0; }
  };
template<class T> int  ArraySize(const Arr<T>&a){ return a.n; }
template<class T,int N> int ArraySize(const T(&)[N]){ return N; }
template<class T> int  ArrayResize(Arr<T>&a,int n,int res=0){ return a.resize(n,res); }
template<class T> void ArrayFree(Arr<T>&a){ a.clear(); }
template<class T,class V> int ArrayInitialize(Arr<T>&a,V v){ for(int i=0;i<a.n;i++) a.d[i]=(T)v; return a.n; }
template<class T,size_t N,class V> int ArrayInitialize(T(&a)[N],V v){ for(size_t i=0;i<N;i++) a[i]=(T)v; return (int)N; }
template<class T> bool ArraySetAsSeries(const Arr<T>&,bool){ return true; }
template<class A,class B> typename std::common_type<A,B>::type MathMax(A a,B b){ typedef typename std::common_type<A,B>::type C; return (C)a>(C)b ? (C)a : (C)b; }
template<class A,class B> typename std::common_type<A,B>::type MathMin(A a,B b){ typedef typename std::common_type<A,B>::type C; return (C)a<(C)b ? (C)a : (C)b; }
inline double MathAbs(double v){ return fabs(v); } inline double MathCeil(double v){ return ceil(v); } inline double MathFloor(double v){ return floor(v); } inline double MathRound(double v){ return round(v); }
inline int MathRand(){ static unsigned s=1; s=s*214013u+2531011u; return (s>>16)&0x7fff; } inline void MathSrand(int){}

enum ENUM_TIMEFRAMES { PERIOD_CURRENT=0,PERIOD_M1=1,PERIOD_M2=2,PERIOD_M3=3,PERIOD_M4=4,PERIOD_M5=5,PERIOD_M6=6,PERIOD_M10=10,PERIOD_M12=12,PERIOD_M15=15,PERIOD_M20=20,PERIOD_M30=30,
  PERIOD_H1=16385,PERIOD_H2=16386,PERIOD_H3=16387,PERIOD_H4=16388,PERIOD_H6=16390,PERIOD_H8=16392,PERIOD_H12=16396,PERIOD_D1=16408,PERIOD_W1=32769,PERIOD_MN1=49153 };
struct MqlRates { datetime time; double open,high,low,close; long tick_volume; int spread; long real_volume; };
struct MqlDateTime { int year,mon,day,hour,min,sec,day_of_week,day_of_year; };
enum ENUM_DAY_OF_WEEK { SUNDAY=0,MONDAY,TUESDAY,WEDNESDAY,THURSDAY,FRIDAY,SATURDAY };
enum ENUM_OBJECT { OBJ_TREND=2,OBJ_RECTANGLE=30,OBJ_TEXT=35,OBJ_LABEL=36,OBJ_ARROW_UP=26,OBJ_ARROW_DOWN=27,OBJ_RECTANGLE_LABEL=42,OBJ_ELLIPSE=17 };
enum { OBJ_NO_PERIODS=0 };
enum ENUM_ANCHOR_POINT { ANCHOR_LEFT_UPPER=0,ANCHOR_LEFT=1,ANCHOR_LEFT_LOWER=2,ANCHOR_LOWER=3,ANCHOR_RIGHT_LOWER=4,ANCHOR_RIGHT=5,ANCHOR_RIGHT_UPPER=6,ANCHOR_UPPER=7,ANCHOR_CENTER=8 };
enum { ANCHOR_TOP=0,ANCHOR_BOTTOM=1 };
enum ENUM_LINE_STYLE { STYLE_SOLID=0,STYLE_DASH=1 };
enum { BORDER_FLAT=0 };
enum { CHART_WIDTH_IN_PIXELS=1,CHART_HEIGHT_IN_PIXELS=2,CHART_COLOR_BACKGROUND=3 };
enum { OBJPROP_COLOR=0,OBJPROP_STYLE,OBJPROP_WIDTH,OBJPROP_BACK,OBJPROP_FILL,OBJPROP_ANCHOR,OBJPROP_FONTSIZE,OBJPROP_RAY_RIGHT,OBJPROP_SELECTABLE,OBJPROP_HIDDEN,OBJPROP_XDISTANCE,OBJPROP_YDISTANCE,OBJPROP_XSIZE,OBJPROP_YSIZE,OBJPROP_BGCOLOR,OBJPROP_BORDER_TYPE,OBJPROP_TIMEFRAMES,OBJPROP_ICOUNT,
       OBJPROP_TEXT=100,OBJPROP_FONT,OBJPROP_TOOLTIP };
enum { SERIES_LASTBAR_DATE=1,SERIES_SYNCHRONIZED=2 };
enum { SYMBOL_TRADE_TICK_SIZE=1,SYMBOL_POINT=2,SYMBOL_TIME=3,SYMBOL_DIGITS=4 };
enum { INDICATOR_DATA=0,DRAW_NONE=0,PLOT_DRAW_TYPE=1,PLOT_EMPTY_VALUE=2,PLOT_LABEL=3,INDICATOR_SHORTNAME=4,INDICATOR_DIGITS=5 };
enum { INIT_SUCCEEDED=0,INIT_PARAMETERS_INCORRECT=2 };
enum { CHARTEVENT_CHART_CHANGE=9 }; enum { REASON_TEMPLATE=7 };
enum { TIME_DATE=1,TIME_MINUTES=2 };
enum : int { clrGreen=0x008000,clrRed=0x0000FF,clrLime=0x00FF00,clrOrange=0x00A5FF,clrGray=0x808080,clrDimGray=0x696969,clrWhite=0xFFFFFF,clrSilver=0xC0C0C0,clrAqua=0xFFFF00 };

//--- the simulated terminal (host.cpp)
extern "C++" {
ENUM_TIMEFRAMES host_period(); const std::string &host_symbol();
int  h_bars(int tf); int h_copy(int tf,int start,int count,Arr<MqlRates>&x); long h_series(int tf,int what);
long h_now_server(); long h_now_quote(); bool h_session(int day,uint i,datetime &a,datetime &b);
double h_symd(int what); long h_symi(int what); ulong h_ms(); ulong h_us(); long h_chartid();
int  ChartIndicatorsTotal(long c,int w); int ChartWindowFind(long c,const std::string&n); std::string ChartIndicatorName(long c,int w,int i); long ChartFirst(); long ChartNext(long id);
long ChartGetInteger(long c,int what,int w=0); void ChartRedraw(long c=0); std::string ChartSymbol(long c); ENUM_TIMEFRAMES ChartPeriod(long c); bool ChartSetSymbolPeriod(long c,const std::string&s,ENUM_TIMEFRAMES tf);
int  ObjectFind(long c,const std::string&n); int ObjectsDeleteAll(long c,const std::string&p); bool ObjectDelete(long c,const std::string&n);
bool ObjectCreate(long c,const std::string&n,ENUM_OBJECT t,int w,datetime t1,double p1); bool ObjectMove(long c,const std::string&n,int k,datetime t,double p);
bool ObjectSetInteger(long c,const std::string&n,int p,long v); int ObjectsTotal(long c,int w=-1,int type=-1); std::string ObjectName(long c,int i,int w=-1,int type=-1); std::string ObjectGetString(long c,const std::string&n,int p); bool ObjectSetString(long c,const std::string&n,int p,const std::string&v);
void h_buffer(int i,Arr<double>*b); void h_shortname(const std::string&s); int GetLastError(); void ResetLastError(); void h_print(const std::string&s);
bool TextSetFont(const std::string&f,int size); bool TextGetSize(const std::string&t,uint &w,uint &h);
}
#define _Period ((ENUM_TIMEFRAMES)host_period())
#define _Symbol (host_symbol())
#define _LastError (GetLastError())
#define ERR_CHART_NO_REPLY 4102
#define ERR_OBJECT_NOT_FOUND 4202
inline int StringLen(const std::string&s){ return (int)s.size(); }
inline int StringFind(const std::string&s,const std::string&f,int from=0){ size_t q=s.find(f,from); return q==std::string::npos ? -1 : (int)q; }
inline std::string StringSubstr(const std::string&s,int a,int n=-1){ if(a<0 || a>=(int)s.size()) return ""; return n<0 ? s.substr(a) : s.substr(a,n); }
inline int StringTrimRight(std::string&s){ int k=0; while(!s.empty() && (s.back()==' ' || s.back()=='\t' || s.back()=='\n' || s.back()=='\r')){ s.pop_back(); k++; } return k; }
bool IsStopped();
inline int PeriodSeconds(ENUM_TIMEFRAMES tf=PERIOD_CURRENT){ int v=(int)(tf==PERIOD_CURRENT ? host_period() : tf); if(v==PERIOD_MN1) return 2592000; if(v==PERIOD_W1) return 604800; if(v>=16384) return (v-16384)*3600; return v*60; }
inline int Bars(const std::string&,ENUM_TIMEFRAMES tf){ return h_bars(tf); }
inline int CopyRates(const std::string&,ENUM_TIMEFRAMES tf,int st,int cnt,Arr<MqlRates>&x){ return h_copy(tf,st,cnt,x); }
inline long SeriesInfoInteger(const std::string&,ENUM_TIMEFRAMES tf,int w){ return h_series(tf,w); }
inline double SymbolInfoDouble(const std::string&,int w){ return h_symd(w); } inline long SymbolInfoInteger(const std::string&,int w){ return h_symi(w); }
inline bool SymbolInfoSessionQuote(const std::string&,ENUM_DAY_OF_WEEK d,uint i,datetime &a,datetime &b){ return h_session(d,i,a,b); }
inline datetime TimeTradeServer(){ return h_now_server(); } inline datetime TimeCurrent(){ return h_now_quote(); }
inline ulong GetTickCount64(){ return h_ms(); } inline ulong GetMicrosecondCount(){ return h_us(); } inline long ChartID(){ return h_chartid(); }
inline bool SetIndexBuffer(int i,Arr<double>&b,int){ h_buffer(i,&b); return true; }
inline bool PlotIndexSetInteger(int,int,int){ return true; } inline bool PlotIndexSetDouble(int,int,double){ return true; } inline bool PlotIndexSetString(int,int,const std::string&){ return true; }
inline bool IndicatorSetString(int,const std::string&s){ h_shortname(s); return true; } inline bool IndicatorSetInteger(int,int){ return true; }
extern "C++" bool g_timerOk; inline bool EventSetTimer(int){ return g_timerOk; } inline void EventKillTimer(){}
//--- civil time
inline void TimeToStruct(datetime t,MqlDateTime &d){ long z=t/86400,sec=t%86400; d.hour=(int)(sec/3600); d.min=(int)(sec/60%60); d.sec=(int)(sec%60); d.day_of_week=(int)((z+4)%7); z+=719468; long era=z/146097; unsigned doe=(unsigned)(z-era*146097); unsigned yoe=(doe-doe/1460+doe/36524-doe/146096)/365; long y=(long)yoe+era*400; unsigned doy=doe-(365*yoe+yoe/4-yoe/100); unsigned mp=(5*doy+2)/153; d.day=(int)(doy-(153*mp+2)/5+1); d.mon=(int)(mp<10 ? mp+3 : mp-9); d.year=(int)(y+(d.mon<=2)); d.day_of_year=0; }
inline datetime StructToTime(const MqlDateTime &d){ long y=d.year-(d.mon<=2); long era=y/400; unsigned yoe=(unsigned)(y-era*400); unsigned doy=(153*(d.mon+(d.mon>2 ? -3 : 9))+2)/5+d.day-1; unsigned doe=yoe*365+yoe/4-yoe/100+doy; return (era*146097+(long)doe-719468)*86400+d.hour*3600+d.min*60+d.sec; }
//--- text
inline std::string IntegerToString(long v){ return std::to_string(v); }
inline std::string DoubleToString(double v,int d){ char b[400]; snprintf(b,sizeof b,"%.*f",d,v); return b; }
inline std::string TimeToString(datetime t,int f=3){ MqlDateTime d; TimeToStruct(t,d); char b[64]; snprintf(b,sizeof b,"%04d.%02d.%02d %02d:%02d",d.year,d.mon,d.day,d.hour,d.min); return b; }
inline const char* mq_arg(const std::string&s){ return s.c_str(); } template<class T> inline T mq_arg(const T&v){ return v; }
template<class...A> std::string StringFormat(const std::string&f,const A&...a){ std::string g=f; size_t p; while((p=g.find("%I64d"))!=std::string::npos) g.replace(p,5,"%ld"); char b[4096]; snprintf(b,sizeof b,g.c_str(),mq_arg(a)...); return b; }
inline void mq_cat(std::string&){} template<class T,class...R> void mq_cat(std::string&o,const T&t,const R&...r){ if constexpr(std::is_convertible<T,std::string>::value) o+=t; else o+=std::to_string(t); mq_cat(o,r...); }
template<class...A> void Print(const A&...a){ std::string o; mq_cat(o,a...); h_print(o); }
