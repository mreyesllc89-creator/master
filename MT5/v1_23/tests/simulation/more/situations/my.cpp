// my own scenarios for what changed in 1.23 (second review)
#define main host_main
#include "my_host.cpp"
#undef main
struct Ask { double t; string fn; int cb; Prog*p; long id; };
static vector<Ask> askLog; static int cbKind=0; static bool logAsk=false;
static std::function<bool(const string&,Prog*)> failAsk; static long g_kill=0;
static std::mt19937 Q; static int qi(int a,int b){ return a+(int)(Q()%(unsigned)(b-a+1)); }
template<class T> static T qp(std::initializer_list<T> l){ return *(l.begin()+Q()%l.size()); }
static void hookAsk(){ g_onAsk=[](long id,const char*fn)->bool{ if(logAsk) askLog.push_back({now_ms,fn,cbKind,cur,id}); if(failAsk && failAsk(fn,cur)) return false; return true; }; }
typedef vector<std::pair<string,double>> InV;
struct My
  {
   Sim z; Chart*K; Chart*K2=nullptr; bool prices=true,timers=true; double priceEvery=500,nextPrice=0,lastT=0; vector<Prog*> ps; std::function<void(Prog*)> timerBy; double srv=0; map<Prog*,InV> ins;
   My(int tf,size_t M,size_t len,unsigned seed=1,double speed=1){ Z=&z; CH=true; g_us=0; g_seq=0; now_ms=1e9; now_s=0; quote_s=0; hooks.clear(); CR.seed(seed); W[0]=World(); W[1]=World(); dataReady=true; failAsk=nullptr; askLog.clear(); logAsk=false; hookAsk();
      g_unlisted=[](Prog*p){ unlist(p); }; g_removed=[](Chart*k,const string&n,Prog*by){ if(k->user.count(n)){ bad("object of the user deleted by the indicator",n); k->user.erase(n); return; } for(Prog*q:k->list) if(q!=by && n.compare(0,q->pre.size(),q->pre)==0) bad("drawings of a running copy deleted by another copy",n); };
      std::set<int> t; for(int x:TFS) t.insert(x); for(int x:{(int)PERIOD_H1,(int)PERIOD_H2,(int)PERIOD_H4,(int)PERIOD_M1}) t.insert(x); seriesFor(t); z.M=M; double keep=now_ms; history(M>len ? M-len : 0,M); now_ms=keep; z.cPos=-1; goTo(0); z.lastMs=z.planned=now_ms; z.speed=speed; K=z.K=new Chart; K->id=5000; K->period=tf; W[1].charts.push_back(K); nextPrice=now_ms+priceEvery; lastT=now_ms; }
   ~My(){ for(auto p:z.all){ dlclose(p->h); delete p; } delete K; if(K2) delete K2; CH=false; Z=nullptr; g_onAsk=nullptr; failAsk=nullptr; }
   Chart* second(int tf){ K2=new Chart; K2->id=5001; K2->period=tf; W[1].charts.push_back(K2); return K2; }
   Prog* make(const InV&in,bool list=true,bool o122=false){ Prog*p=loadX(o122,1,K->id,K->period,in); ins[p]=in; cbKind=3; initX(p); ps.push_back(p); if(list) enlist(p); cbKind=0; cbCalc(p,true); return p; }
   void drop(Prog*p){ ps.erase(std::remove(ps.begin(),ps.end(),p),ps.end()); }
   void clock(){ double d=(now_ms-lastT)/1000; lastT=now_ms; if(prices){ z.pos+=d*z.speed; } else { srv+=d; if(srv>=1){ now_s+=(long)srv; srv-=floor(srv); } } }
   void go(double sec,std::function<bool()> stop=nullptr)
     {
      double e=now_ms+sec*1000; while(now_ms<e)
        {
         double t=e; if(prices) t=std::min(t,nextPrice); if(timers) for(auto p:ps) if(!p->dead && !p->unl) t=std::min(t,p->nextTimer); for(auto&x:z.tasks) t=std::min(t,x.at); if(t>now_ms) now_ms=t; clock(); due();
         if(prices && now_ms>=nextPrice){ goTo(z.pos); nextPrice=std::max(nextPrice+priceEvery,now_ms+1); vector<Prog*> r=ps; for(auto p:r) if(!p->dead){ cbKind=0; cbCalc(p); } }
         if(timers){ vector<Prog*> r=ps; for(auto p:r) if(!p->dead && now_ms>=p->nextTimer){ p->nextTimer=std::max(p->nextTimer+1000,now_ms); cbKind=1; cbTimer(p); } }
         if(stop && stop()) return;
        }
     }
   void event(){ vector<Prog*> r=ps; for(auto p:r) if(!p->dead && std::find(K->list.begin(),K->list.end(),p)!=K->list.end()){ cbKind=2; cbEvent(p); } }
   void size(int a,int b,bool ev=true,double late=0){ K->w=a; K->h=b; if(ev){ if(late<=0) event(); else later(late,[this]{ event(); }); } }
   bool ok(Prog*p,string*w=nullptr){ if(!isStalled(z.K)) flush(z.K); string why; bool r=pictureOk(p,why); if(w) *w=why+" e.g. "+g_missing.substr(0,200); return r; }
   //--- seconds until the picture is right and stays right (looked at once a second); -1 = not within lim
   double until(Prog*p,double lim,string*w=nullptr){ double t0=now_ms; for(;;){ if(ok(p,w)) return (now_ms-t0)/1000; if(now_ms-t0>lim*1000) return -1; go(1); } }
   int left(){ int k=0; for(auto&x:K->obj){ if(K->user.count(x.first) || !isFgf(x.first)) continue; bool own=false; for(Prog*p:K->list) own=own || x.first.compare(0,p->pre.size(),p->pre)==0; if(!own) k++; } return k; }
  };
static void eraseAll(Chart*K){ flush(K); for(auto i=K->obj.begin();i!=K->obj.end();) if(!K->user.count(i->first)) i=K->obj.erase(i); else ++i; }
#include "my.inc"
int main(int argc,char**argv){ libdir=argv[1]; readM1(argv[2]); setvbuf(stdout,nullptr,_IOLBF,0); mine(argc,argv); return 0; }
