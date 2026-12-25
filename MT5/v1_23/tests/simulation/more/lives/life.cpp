// My own driver: many copies (1.22 and 1.23) on the same charts, with list changes, unloads, templates, restarts, silences in the middle of a handler.
#include <memory>
#define main host_main
#include "lhost.cpp"
#undef main
typedef vector<std::pair<string,double>> Ins;
static const int TFS[8]={PERIOD_M5,PERIOD_M15,PERIOD_M30,PERIOD_H1,PERIOD_H2,PERIOD_H4,PERIOD_H8,PERIOD_D1};
struct L { Prog*p=nullptr; int kind=1; Chart*on=nullptr; bool unl=false,mid=false,dead=false,ea=false,timers=true; Ins in; string id; double tInit=0,tList=0,tCalc=0,tUnl=-1,tDein=-1; bool inited=false,calced=false; double nt=0; long calls=0; double worst=0; };
static Prog* loadK(int kind,int world,int period,long chartid,const Ins&in)
  {
   Prog*p=new Prog; p->world=world; p->period=period; p->chartid=chartid; p->file=libdir+"/linst_"+std::to_string(getpid())+"_"+std::to_string(g_inst++)+".so";
   static const char*nw=getenv("NEWSO"); string cmd="cp "+libdir+(kind ? string("/")+(nw?nw:"new")+".so " : string("/orig.so "))+p->file; if(system(cmd.c_str())) host_die("cp");
   p->h=dlopen(p->file.c_str(),RTLD_NOW|RTLD_LOCAL); if(!p->h){ printf("%s\n",dlerror()); host_die("dlopen"); } unlink(p->file.c_str());
   SYM(init,ind_init) SYM(calc,ind_calc) SYM(timer,ind_timer) SYM(event,ind_event) SYM(deinit,ind_deinit) SYM(input,ind_input) SYM(shades,ind_shades) SYM(signals,ind_signals) SYM(lastid,ind_lastid) SYM(chart,ind_chart) SYM(ready,ind_ready)
   for(auto&x:in) if(!p->input(x.first.c_str(),x.second)) host_die(("no input "+x.first).c_str());
   return p;
  }
static World &V(){ return W[1]; }
static string idOf(Prog*p){ size_t a=p->name.find('['),b=p->name.find(']'); return a==string::npos ? "" : p->name.substr(a+1,b-a-1); }
static bool listed(L*l){ return l->on && std::find(l->on->list.begin(),l->on->list.end(),l->p)!=l->on->list.end(); }
static void attach(L*l,Chart*c,int at=-1){ l->on=c; if(at<0 || at>(int)c->list.size()) c->list.push_back(l->p); else c->list.insert(c->list.begin()+at,l->p); }
static void detach(L*l){ if(!l->on) return; auto &v=l->on->list; v.erase(std::remove(v.begin(),v.end(),l->p),v.end()); }
//--- handler calls with the program's own "unloaded" flag; a hook may set it in the middle
static L*running=nullptr;
// mid = unloaded in the middle of a handler: no answers any more, in OnDeinit neither
template<class F> static void call(L*l,F f){ if(l->dead) return; running=l; V().unloading=l->mid; double t=now_ms; f(); if(now_ms-t>l->worst) l->worst=now_ms-t; l->calls++; V().unloading=false; running=nullptr; }
static void doInit(L*l){ call(l,[&]{ if(p_init(l->p)!=0) host_die("init"); }); l->inited=true; l->id=idOf(l->p); l->nt=now_ms+1000; }
static void doCalc(L*l,bool reset=false){ call(l,[&]{ p_calc(l->p,reset || !l->calced); }); l->calced=true; }
static void doTimer(L*l){ call(l,[&]{ p_timer(l->p); }); }
static void doEvent(L*l){ call(l,[&]{ p_event(l->p); }); }
static void doDeinit(L*l,int why){ if(l->dead) return; l->unl=true; call(l,[&]{ p_deinit(l->p,why); }); l->dead=true; dlclose(l->p->h); }
static void unloadNow(L*l){ l->unl=true; if(running==l){ l->mid=true; V().unloading=true; } }
static L* mk(int kind,int period,Chart*c,const Ins&in){ L*l=new L; l->kind=kind; l->in=in; l->p=loadK(kind,1,period,c ? c->id : 7777,in); return l; }
static Chart* mkChart(int period){ static long nid=5000; Chart*c=new Chart; c->id=nid++; c->period=period; V().charts.push_back(c); return c; }
static bool pre(const string&s,const char*p){ return s.compare(0,strlen(p),p)==0; }
static string setOf(const string&n){ for(const char*p:{"FGFset_","FGF12_"}) if(pre(n,p)){ size_t a=strlen(p),b=n.find('_',a); if(b!=string::npos) return n.substr(0,b); } return ""; }
static bool ourName(const string&n,const string&set){ return n.size()>set.size() && n[set.size()]=='_' && memcmp(n.data(),set.data(),set.size())==0; }
//--- the drawings of one set, without names; the upper edge of the shade left out
static string canonL(const Obj&o){ if(o.type!=OBJ_RECTANGLE) return canon(o); Obj q=o; q.p[1]=0; return canon(q); }
static vector<string> pic(Chart*c,const string&set){ vector<string> a; for(auto&x:c->obj) if(ourName(x.first,set) && x.second.type!=OBJ_ELLIPSE) a.push_back(canonL(x.second)); std::sort(a.begin(),a.end()); return a; }
//--- what an undisturbed copy would show now
static vector<string> refPic(int kind,int period,Chart*like,const Ins&in){ Chart*c=new Chart; c->id=999999; c->period=period; c->w=like->w; c->h=like->h; c->bg=like->bg; W[0].charts.assign(1,c); W[0].noReply=false; double t=now_ms; Prog*p=loadK(kind,0,period,c->id,in); p_init(p); c->list.push_back(p); p_calc(p,true); vector<string> a=pic(c,(kind ? "FGFset_" : "FGF12_")+idOf(p)); p_deinit(p,1); dlclose(p->h); W[0].charts.clear(); delete c; now_ms=t; return a; }
static string cmpPic(const vector<string>&a,const vector<string>&b){ if(a==b) return ""; size_t i=0,j=0; int x=0,y=0; string ex; while(i<a.size() || j<b.size()){ int s= i>=a.size() ? 1 : j>=b.size() ? -1 : a[i].compare(b[j]); if(s==0){ i++; j++; continue; } if(s<0){ if(x++==0) ex+=" missing: "+a[i].substr(0,120); i++; } else { if(y++==0) ex+=" too much: "+b[j].substr(0,120); j++; } } return std::to_string(x)+" missing, "+std::to_string(y)+" too much;"+ex; }
static void tickAll(vector<L*>&v,double ms){ nextPrice(ms); for(auto l:v) if(!l->dead && !l->unl && l->inited) doCalc(l); }
static void run(vector<L*>&v,double sec,bool timers=true){ double e=now_ms+sec*1000; while(now_ms<e){ tickAll(v,500); if(timers) for(auto l:v) if(!l->dead && !l->unl && l->inited && now_ms>=l->nt){ doTimer(l); l->nt=std::max(l->nt+1000,now_ms); } } }
static void fresh(size_t M,size_t len){ inputs.clear(); W[0]=World(); W[1]=World(); std::set<int> t(TFS,TFS+8); seriesFor(t); history(M>len ? M-len : 0,M); iLive=M; kLive=0; g_hook=nullptr; g_hookAt=-1; g_unErr=4102; g_unWait=0; dataReady=true; }
static int nset(Chart*c,const string&set){ int k=0; for(auto&x:c->obj) k+=ourName(x.first,set); return k; }
static string sets(Chart*c){ map<string,int> m; for(auto&x:c->obj){ string s=setOf(x.first); m[s==""?"(user)":s]++; } string r; for(auto&x:m){ string id=x.first.substr(x.first.find('_')+1); bool run=false; for(auto p:c->list) if(p->name.find("["+id+"]")!=string::npos) run=true; bool mark=c->obj.count(x.first+"_mark"); r+=(r==""?"":", ")+x.first+": "+std::to_string(x.second)+(x.first=="(user)"?"":run?" (running":" (GONE")+string(x.first=="(user)"?"":pre(x.first,"FGFset_")?mark?", mark)":", NO mark)":")"); } return r==""?"nothing":r; }
#include "target.inc"
#include "lfuzz.inc"
int main(int argc,char**argv)
  {
   libdir=argv[1]; readM1(argv[2]); setvbuf(stdout,nullptr,_IOLBF,0); string t=argv[3];
   if(t=="t") targeted(argc>4 ? argv[4] : "");
   if(t=="f") lifeFuzz(argc,argv);
   return 0;
  }
