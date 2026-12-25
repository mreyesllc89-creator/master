// The simulated terminal and the test driver: feeds the original and the copy the same events and compares picture and buffers after each one.
#include "shim.hpp"
#include <map>
#include <unordered_map>
#include <deque>
#include <functional>
#include <set>
#include <dlfcn.h>
#include <unistd.h>
#include <random>
#include <ctime>
using std::vector; using std::map;
void host_die(const char *why){ printf("STOPPED BY THE TERMINAL: %s\n",why); fflush(stdout); abort(); }

struct Obj { int type; long seq; long iv[OBJPROP_ICOUNT]; string text,font,tip; datetime t[2]; double p[2]; };
struct Prog;
struct Chart { long id; int period; int w=1259,h=542,bg=0; bool alive=true; vector<Prog*> list; std::unordered_map<string,Obj> obj; long redraws=0; std::deque<std::function<void()>> q; double stallUntil=0,refuseUntil=0; long refuseN=0; std::map<string,Obj> user; };
struct Counts { map<string,long> sync,async; void clear(){ sync.clear(); async.clear(); } long s()const{ long k=0; for(auto&x:sync) k+=x.second; return k; } long a()const{ long k=0; for(auto&x:async) k+=x.second; return k; } };
struct World { long cmds=0,unloadAt=-1; bool unloading=false; vector<Chart*> charts; Counts n; bool noReply=false; long timeouts=0; long asked=0,stallAt=-1,stallCalls=0; double stallMs=0,stallEnd=0; size_t maxQueue=0; };
World W[2]; World *w=nullptr; long g_seq=0;
//--- clock and symbol
long now_s=0; double now_ms=1000000; long quote_s=0; double px=0; int g_err=0; bool verbose=false;
struct Series { int tf; vector<MqlRates> r; };
map<int,Series> sym; string symname="XAUUSD"; double ticksz=0.01; int digits_=2; bool dataReady=true;
static long barStart(long t,int tf){ if(tf==PERIOD_MN1){ MqlDateTime d; TimeToStruct(t,d); d.day=1; d.hour=d.min=d.sec=0; return StructToTime(d); } if(tf==PERIOD_W1){ long day=t/86400; return (day-(day+4)%7)*86400; } long s= tf>=16384 ? (long)(tf-16384)*3600 : (long)tf*60; return t-t%s; }
static void feed(long t,double p,bool forceClose=false){ for(auto&x:sym){ auto &v=x.second.r; long b=barStart(t,x.first); if(v.empty() || v.back().time!=b){ MqlRates q; memset(&q,0,sizeof q); q.time=b; q.open=q.high=q.low=q.close=p; q.tick_volume=1; v.push_back(q); } else { auto &q=v.back(); q.high=std::max(q.high,p); q.low=std::min(q.low,p); q.close=p; q.tick_volume++; } } px=p; quote_s=t; if(now_s<t) now_s=t; }

//--- one running copy of a program
struct Prog { void *h=nullptr; int world; int period; string name="FlashGold_Direction_Filter_v1_2"; Arr<double>* buf[9]; Arr<double> own[9]; int calculated=0; long chartid; bool dead=false; string file; bool o122=false,unl=false,events=true; long unlIn=-1,cutAt=-1,nTell=0,nCreate=0,nAsk=0; string pre; double nextTimer=0; vector<std::pair<string,double>> in; int no=0;
  int (*init)(); int (*calc)(int,int,const Arr<datetime>&,const Arr<double>&,const Arr<double>&,const Arr<double>&,const Arr<double>&,const Arr<long>&,const Arr<long>&,const Arr<int>&); void (*timer)(); void (*event)(int); void (*deinit)(int); bool (*input)(const char*,double); int (*shades)(); int (*signals)(); int (*lastid)(); long (*chart)(); int (*ready)(); };
Prog *cur=nullptr;
ENUM_TIMEFRAMES host_period(){ return (ENUM_TIMEFRAMES)cur->period; } const string &host_symbol(){ return symname; }
int h_bars(int tf){ if(!dataReady && tf!=cur->period) return 0; return (int)sym[tf].r.size(); }
int h_copy(int tf,int st,int cnt,Arr<MqlRates>&x){ if(!dataReady && tf!=cur->period){ g_err=4401; return -1; } auto &v=sym[tf].r; int n=(int)v.size(); int c=std::min(cnt,n-st); if(c<1) return -1; x.resize(c); for(int i=0;i<c;i++) x[i]=v[n-st-c+i]; return c; }
long h_series(int tf,int what){ if(!dataReady && tf!=cur->period) return 0; if(what==SERIES_SYNCHRONIZED) return 1; auto &v=sym[tf].r; return v.empty() ? 0 : v.back().time; }
long h_now_server(){ return now_s; } long h_now_quote(){ return quote_s; }
bool h_session(int day,uint i,datetime &a,datetime &b){ if(day<1 || day>5 || i>0) return false; a=3600; b=86400; return true; }
double h_symd(int){ return ticksz; } long h_symi(int what){ return what==SYMBOL_DIGITS ? digits_ : quote_s; }
ulong g_us=0; ulong h_ms(){ return (ulong)now_ms; } ulong h_us(){ return (ulong)(now_ms*1000)+(g_us+=137); } long h_chartid(){ return cur->chartid; }
void h_buffer(int i,Arr<double>*b){ cur->buf[i]=b; } void h_shortname(const string&s){ cur->name=s; } int GetLastError(){ return g_err; } void ResetLastError(){ g_err=0; }
void h_print(const string&s){ if(verbose) printf("   [%s] %s\n",cur->world ? "copy" : "orig",s.c_str()); }
bool TextSetFont(const string&,int){ return true; }
bool TextGetSize(const string&t,uint &a,uint &b){ static const string narrow="ilI.,:;'|!()-/ "; a=0; for(char c:t) a+= narrow.find(c)!=string::npos ? 3 : (c>='A'&&c<='Z') ? 8 : 6; b=12; return true; }
//--- charts
static Chart* C(long id){ for(auto c:w->charts) if(c->id==id && c->alive) return c; return nullptr; }
static void flush(Chart*c){ while(!c->q.empty()){ auto f=c->q.front(); c->q.pop_front(); f(); } }
bool CH=false; struct Hook { long in; std::function<void()> f; bool only123=false; }; static vector<Hook> hooks; static bool inHook=false; static std::mt19937 CR; std::function<void(Prog*)> g_unlisted; std::function<void(Chart*,const string&,Prog*)> g_removed;
static void sideStep(){ if(inHook) return; for(size_t i=0;i<hooks.size();) if(hooks[i].only123 && cur->o122) i++; else if(hooks[i].in--<=0){ auto f=hooks[i].f; hooks.erase(hooks.begin()+i); inHook=true; World*ow=w; Prog*oc=cur; int oe=g_err; f(); w=ow; cur=oc; g_err=oe; inHook=false; } else i++; if(cur->unlIn>=0 && cur->unlIn--==0){ cur->unl=true; if(g_unlisted) g_unlisted(cur); } }
static bool isStalled(Chart*c){ return c->stallUntil>now_ms; }
//--- a question to a chart: false = no answer (wrong chart or time-out)
static bool gone(){ if(w->unloadAt>=0 && w->cmds++>=w->unloadAt) w->unloading=true; return w->unloading; }
bool IsStopped(){ return w->unloading; }
static bool stalled(){ if(w->stallAt>=0 && w->asked>=w->stallAt){ if(w->stallMs>0 && w->stallEnd==0) w->stallEnd=now_ms+w->stallMs; bool on= w->stallMs>0 ? now_ms<w->stallEnd : w->asked<w->stallAt+w->stallCalls; w->noReply=on; if(!on) w->stallAt=-1; } return w->noReply; }
static bool waitFor(Chart*c){ if(!isStalled(c)) return true; if(c->stallUntil-now_ms>3000){ now_ms+=3000+(CR()%200); w->timeouts++; g_err=4102; return false; } now_ms=c->stallUntil; return true; }
bool g_timerOk=true; struct Q { double t,ms; string fn; bool ok; long chart; const char*by; }; vector<Q> g_q; const char*g_by="?"; int g_badName=-1; bool g_symAsk=true;
static Chart* ask0(long id,const char*fn);
static Chart* ask(long id,const char*fn){ double t=now_ms; Chart*c=ask0(id,fn); if(w==&W[1]) g_q.push_back({t,now_ms-t,fn,c!=nullptr,id,g_by}); return c; }
static Chart* ask0(long id,const char*fn){ w->n.sync[fn]++; if(CH && w==&W[1]){ sideStep(); cur->nAsk++; Chart*c=C(id); if(!c){ g_err=4101; return nullptr; } if(cur->unl){ g_err=4102; return nullptr; } if(!waitFor(c)) return nullptr; flush(c); return c; } Chart*c=C(id); if(!c){ g_err=4101; return nullptr; } if(gone()){ g_err=4102; return nullptr; } stalled(); w->asked++; if(w->noReply){ now_ms+=3157; w->timeouts++; g_err=4102; return nullptr; } flush(c); return c; }
static bool tell(long id,const char*fn,std::function<void(Chart*)> f){ w->n.async[fn]++; if(CH && w==&W[1]){ sideStep(); cur->nTell++; Chart*c=C(id); if(!c){ g_err=4103; return false; } if(cur->cutAt>=0 && cur->cutAt--==0) cur->cutAt=0; if(cur->cutAt==0) return true; if(isStalled(c)){ c->q.push_back([=]{ f(c); }); return true; } flush(c); f(c); return true; } Chart*c=C(id); if(!c){ g_err=4103; return false; } gone(); if(w->noReply && w->stallMs>0 && now_ms>=w->stallEnd && w->stallEnd>0){ w->noReply=false; w->stallAt=-1; } if(w->noReply){ w->maxQueue=std::max(w->maxQueue,c->q.size()+1); c->q.push_back([=]{ f(c); }); return true; } flush(c); f(c); return true; }
int ChartIndicatorsTotal(long id,int){ Chart*c=ask(id,"ChartIndicatorsTotal"); return c ? (int)c->list.size() : 0; }
string ChartIndicatorName(long id,int,int i){ Chart*c=ask(id,"ChartIndicatorName"); if(c && i==g_badName){ g_err=4116; return string(); } return c && i<(int)c->list.size() ? c->list[i]->name : string(); }
int ChartWindowFind(long id,const string&n){ Chart*c=ask(id,"ChartWindowFind"); if(!c) return -1; for(auto p:c->list) if(p->name==n) return 0; g_err=4113; return -1; }
long ChartFirst(){ for(auto c:w->charts) if(c->alive) return c->id; return -1; }
long ChartNext(long id){ bool f=false; for(auto c:w->charts){ if(f && c->alive) return c->id; if(c->id==id) f=true; } return -1; }
long ChartGetInteger(long id,int what,int){ Chart*c=ask(id,"ChartGetInteger"); if(!c) return 0; return what==CHART_WIDTH_IN_PIXELS ? c->w : what==CHART_HEIGHT_IN_PIXELS ? c->h : c->bg; }
void ChartRedraw(long id){ tell(id,"ChartRedraw",[](Chart*c){ c->redraws++; }); }
string ChartSymbol(long id){ Chart*c=g_symAsk ? ask(id,"ChartSymbol") : C(id); return c ? symname : string(); } ENUM_TIMEFRAMES ChartPeriod(long id){ Chart*c=g_symAsk ? ask(id,"ChartPeriod") : C(id); return c ? (ENUM_TIMEFRAMES)c->period : PERIOD_CURRENT; }
long g_reloadAsked=0; bool ChartSetSymbolPeriod(long,const string&,ENUM_TIMEFRAMES){ g_reloadAsked++; return true; }
std::set<string> *g_askedNames=nullptr;
int ObjectFind(long id,const string&n){ if(g_askedNames && w==&W[1]) g_askedNames->insert(n); Chart*c=ask(id,"ObjectFind"); if(c && !c->obj.count(n)) g_err=4202; return c && c->obj.count(n) ? 0 : -1; }
int ObjectsTotal(long id,int,int type){ Chart*c=ask(id,"ObjectsTotal"); if(!c) return 0; int k=0; for(auto&x:c->obj) if(type<0 || x.second.type==type) k++; return k; }
string ObjectName(long id,int i,int,int type){ Chart*c=ask(id,"ObjectName"); if(!c) return ""; int k=0; for(auto&x:c->obj) if(type<0 || x.second.type==type){ if(k==i) return x.first; k++; } return ""; }
string ObjectGetString(long id,const string&n,int p){ if(g_askedNames && w==&W[1]) g_askedNames->insert(n); Chart*c=ask(id,"ObjectGetString"); if(!c) return ""; auto i=c->obj.find(n); if(i==c->obj.end()){ g_err=4203; return ""; } return p==OBJPROP_TEXT ? i->second.text : p==OBJPROP_FONT ? i->second.font : i->second.tip; }
bool g_lateDelete=true;
int ObjectsDeleteAll(long id,const string&p){ if(CH && w==&W[1]){ Prog*by=cur; sideStep(); cur->nAsk++; Chart*c=C(id); if(!c){ g_err=4103; return 0; } if(cur->unl || cur->cutAt==0){ g_err=4102; return 0; } auto f=[c,p,by]{ for(auto i=c->obj.begin();i!=c->obj.end();) if(i->first.compare(0,p.size(),p)==0){ if(g_removed) g_removed(c,i->first,by); i=c->obj.erase(i); } else ++i; }; double tq=now_ms; bool okq=waitFor(c); g_q.push_back({tq,now_ms-tq,"ObjectsDeleteAll",okq,id,g_by}); if(!okq){ if(g_lateDelete) c->q.push_back(f); return 0; } flush(c); int a=(int)c->obj.size(); f(); return a-(int)c->obj.size(); }
   w->n.sync["ObjectsDeleteAll"]++; Chart*c=C(id); if(!c){ g_err=4103; return 0; } if(gone()){ g_err=4102; return 0; } stalled(); w->asked++; auto f=[c,p]{ for(auto i=c->obj.begin();i!=c->obj.end();) if(i->first.compare(0,p.size(),p)==0) i=c->obj.erase(i); else ++i; }; if(w->noReply){ now_ms+=3157; w->timeouts++; g_err=4102; c->q.push_back(f); return 0; } flush(c); int a=(int)c->obj.size(); f(); return a-(int)c->obj.size(); }
bool ObjectDelete(long id,const string&n){ Prog*by=cur; return tell(id,"ObjectDelete",[n,by](Chart*c){ if(CH && c->obj.count(n) && g_removed) g_removed(c,n,by); c->obj.erase(n); }); }
bool ObjectCreate(long id,const string&n,ENUM_OBJECT t,int,datetime t1,double p1){ if(CH && w==&W[1]){ cur->nCreate++; Chart*c=C(id); if(c && (c->refuseUntil>now_ms || (c->refuseN>0 && c->refuseN--))){ sideStep(); g_err=4200; return false; } } return tell(id,"ObjectCreate",[=](Chart*c){ if(c->obj.count(n)) return; Obj o; o.type=t; o.seq=++g_seq; for(auto&x:o.iv) x=-1; o.t[0]=o.t[1]=t1; o.p[0]=o.p[1]=p1; c->obj[n]=o; }); }
long g_lostSends[2];
static bool with(long id,const char*fn,const string&n,std::function<void(Obj&)> f){ World*ww=w; return tell(id,fn,[=](Chart*c){ auto i=c->obj.find(n); if(i==c->obj.end()){ g_lostSends[ww==&W[1]]++; return; } f(i->second); }); }
bool ObjectMove(long id,const string&n,int k,datetime t,double p){ return with(id,"ObjectMove",n,[=](Obj&o){ o.t[k]=t; o.p[k]=p; }); }
bool ObjectSetInteger(long id,const string&n,int p,long v){ return with(id,"ObjectSetInteger",n,[=](Obj&o){ o.iv[p]=v; }); }
bool ObjectSetString(long id,const string&n,int p,const string&v){ return with(id,"ObjectSetString",n,[=](Obj&o){ (p==OBJPROP_TEXT ? o.text : p==OBJPROP_FONT ? o.font : o.tip)= p==OBJPROP_TEXT ? v.substr(0,63) : v; }); }

//--- loading a program: every instance gets its own library file, so its own globals
static int g_inst=0; string libdir; vector<std::pair<string,double>> inputs;
Prog* load(int world,int period,long chartid)
  {
   Prog*p=new Prog; p->world=world; p->period=period; p->chartid=chartid; p->file=libdir+"/inst_"+std::to_string(getpid())+"_"+std::to_string(g_inst++)+".so";
   static const char*cn=getenv("COPY"); string cmd="cp "+libdir+(world ? string("/")+(cn ? cn : "fast")+".so " : string("/orig.so "))+p->file; if(system(cmd.c_str())) host_die("cp");
   p->h=dlopen(p->file.c_str(),RTLD_NOW|RTLD_LOCAL); if(!p->h){ printf("%s\n",dlerror()); host_die("dlopen"); } unlink(p->file.c_str());
   #define SYM(a,b) *(void**)&p->a=dlsym(p->h,#b); if(!p->a) host_die(#b);
   SYM(init,ind_init) SYM(calc,ind_calc) SYM(timer,ind_timer) SYM(event,ind_event) SYM(deinit,ind_deinit) SYM(input,ind_input) SYM(shades,ind_shades) SYM(signals,ind_signals) SYM(lastid,ind_lastid) SYM(chart,ind_chart) SYM(ready,ind_ready)
   for(auto&x:inputs) if(!p->input(x.first.c_str(),x.second)) host_die(("no input "+x.first).c_str());
   return p;
  }
struct In { Prog*o; World*ow; In(Prog*p){ o=cur; ow=w; cur=p; w=&W[p->world]; } ~In(){ cur=o; w=ow; } };
int p_init(Prog*p){ In a(p); return p->init(); }
void p_calc(Prog*p,bool reset=false)
  {
   In a(p); auto &v=sym[p->period].r; int n=(int)v.size(); static Arr<datetime> t; static Arr<double> o,h,l,c; static Arr<long> tv,vv; static Arr<int> sp; t.resize(n,4000); o.resize(n,4000); h.resize(n,4000); l.resize(n,4000); c.resize(n,4000);
   for(int i=0;i<n;i++){ t.d[i]=v[i].time; o.d[i]=v[i].open; h.d[i]=v[i].high; l.d[i]=v[i].low; c.d[i]=v[i].close; }
   for(int b=0;b<9;b++) p->buf[b]->resize(n,4000);
   p->calculated=p->calc(n,reset ? 0 : p->calculated,t,o,h,l,c,tv,vv,sp);
  }
void p_timer(Prog*p){ In a(p); p->timer(); } void p_event(Prog*p){ In a(p); p->event(CHARTEVENT_CHART_CHANGE); } void p_deinit(Prog*p,int r){ In a(p); p->deinit(r); p->dead=true; }

//--- the picture: every object as text, without its name
static string canon(const Obj&o)
  {
   char b[900]; const long*i=o.iv; bool box=o.type==OBJ_LABEL || o.type==OBJ_RECTANGLE_LABEL; bool two=o.type==OBJ_TREND || o.type==OBJ_RECTANGLE;
   snprintf(b,sizeof b,"%s|t0=%ld p0=%.6f|t1=%ld p1=%.6f|col=%06lx|style=%ld w=%ld|back=%ld fill=%ld|anc=%ld fs=%ld ray=%ld sel=%ld hid=%ld|xy=%ld,%ld %ldx%ld bg=%lx bt=%ld|%s|%s|tip%zu",
     o.type==OBJ_TREND ? "LINE" : o.type==OBJ_RECTANGLE ? "SHADE" : o.type==OBJ_TEXT ? "TEXT" : o.type==OBJ_LABEL ? "LABEL" : o.type==OBJ_ARROW_UP ? "UP" : o.type==OBJ_ARROW_DOWN ? "DOWN" : "BOX",
     box ? 0 : o.t[0],box ? 0 : o.p[0],two ? o.t[1] : 0,o.type==OBJ_TREND ? o.p[1] : 0.0,i[0],i[1],i[2],i[3],i[4],i[5],i[6],i[7],i[8],i[9],i[10],i[11],i[12],i[13],i[14],i[15],o.font.c_str(),o.text.c_str(),o.tip.size());
   return b;
  }
static void picture(Chart*c,vector<string>&a,std::set<string>&over,double &shadeTop){ a.clear(); over.clear(); shadeTop=1e300; long box=0; for(auto&x:c->obj) if(x.second.type==OBJ_RECTANGLE_LABEL) box=std::max(box,x.second.seq); for(auto&x:c->obj){ if(x.second.type==OBJ_ELLIPSE) continue; string s=canon(x.second); a.push_back(s); if(x.second.type==OBJ_RECTANGLE) shadeTop=std::min(shadeTop,x.second.p[1]); if(box && x.second.seq>box && x.second.type!=OBJ_LABEL && x.second.type!=OBJ_RECTANGLE && x.second.type!=OBJ_RECTANGLE_LABEL) over.insert(s); } std::sort(a.begin(),a.end()); }
#include "scenarios_my.inc"
