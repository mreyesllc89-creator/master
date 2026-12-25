//--- my own loop: one queue of events like the terminal's (prices, timer, chart events and what the user does), each at its own time; a program that waits for the chart delays everything behind it
struct My
  {
   Solo s; Prog*p=nullptr; int pos=2; std::mt19937 g; double tickMean=400,timerPeriod=1000,jitter=0; bool ticks=true,timers=true; double evMean=0; std::function<bool(double)> timerGone;
   struct Q1 { double t; long n; std::function<void()> f; bool operator<(const Q1&o)const{ return t>o.t || (t==o.t && n>o.n); } }; std::vector<Q1> q; long cnt=0; double t0=0,nextTick=0,nextTimer=0,nextEv=1e300; long ticksDone=0,timersDone=0,eventsDone=0; int bgNow=0; double lag=0; double lastEv=-1e12;
   My(unsigned seed,bool o122,const MIn&in,int tf=PERIOD_M15,size_t len=20000):s(tf,150000+(seed%97)*1500,len,1),g(seed*7919+3){ g_q.clear(); g_by="load"; p=s.add(o122,in); for(auto&x:in) if(x.first=="fgfTblPos") pos=(int)x.second; t0=now_ms; nextTick=now_ms; nextTimer=now_ms+timerPeriod; }
   double u(double a,double b){ return a+(b-a)*(g()%1000003)/1000003.0; } int i(int a,int b){ return a+(int)(g()%(unsigned)(b-a+1)); }
   void at(double t,std::function<void()> f){ q.push_back({t,cnt++,f}); std::push_heap(q.begin(),q.end()); }
   void ev(double t){ at(t,[this]{ g_by="event"; eventsDone++; lastEv=now_ms; cbEvent(p); }); }
   void market(){ double d=(now_ms-s.z.lastMs)/1000; s.z.pos+=d; s.z.lastMs=now_ms; goTo(s.z.pos); }
   void size(int w,int h){ s.K->w=w; s.K->h=h; }
   std::function<void()> watch;
   //--- one step of the queue; false = nothing before "end"
   bool one(double end)
     {
      double a=q.empty() ? 1e300 : q.front().t,b=ticks ? nextTick : 1e300,c=nextTimer,d=evMean>0 ? nextEv : 1e300,m=std::min(std::min(a,b),std::min(c,d)); if(m>end){ now_ms=std::max(now_ms,end); return false; }
      if(!isStalled(s.K)) flush(s.K); double plan=m; now_ms=std::max(now_ms,m); lag=now_ms-plan;
      if(m==a){ auto f=q.front().f; std::pop_heap(q.begin(),q.end()); q.pop_back(); f(); }
      else if(m==b){ market(); g_by="tick"; ticksDone++; cbCalc(p); nextTick=std::max(nextTick,now_ms)+std::min(20000.0,-log(1-u(0,0.999999))*tickMean)+1; }
      else if(m==c){ market(); if(timers && !(timerGone && timerGone(now_ms))){ g_by="timer"; timersDone++; cbTimer(p); } double base=nextTimer+timerPeriod; while(base<now_ms) base+=timerPeriod; nextTimer=base+(jitter>0 ? u(-jitter,jitter) : 0); }
      else { nextEv=std::max(nextEv,now_ms)-log(1-u(0,0.999999))*evMean+5; g_by="event"; eventsDone++; lastEv=now_ms; cbEvent(p); }
      if(!isStalled(s.K)) flush(s.K); if(watch) watch(); return true;
     }
   void run(double ms){ double e=now_ms+ms; while(one(e)); }
   void until(double t){ while(one(t)); }
   void events(double mean){ evMean=mean; nextEv=now_ms+u(0,mean); }
   //--- is the box where it belongs, are the shades in the right colours?
   bool boxOk(string*why=nullptr)
     {
      for(auto&x:s.K->obj) if(x.second.type==OBJ_RECTANGLE_LABEL && x.first.compare(0,p->pre.size(),p->pre)==0){ const long*v=x.second.iv; int w=s.K->w,h=s.K->h,bw=v[OBJPROP_XSIZE],bh=v[OBJPROP_YSIZE],x0=6,y0=20; if(pos<=2) x0=w-bw-6; else if(pos>=6) x0=(w-bw)/2; if(pos==1 || pos==4) y0=(h-bh)/2; else if(pos==2 || pos==5 || pos==7) y0=h-bh-6; x0=std::max(0,x0); y0=std::max(0,y0); if(why){ char b[200]; snprintf(b,sizeof b,"chart %dx%d, box at %ld,%ld, belongs at %d,%d",w,h,v[OBJPROP_XDISTANCE],v[OBJPROP_YDISTANCE],x0,y0); *why=b; } return v[OBJPROP_XDISTANCE]==x0 && v[OBJPROP_YDISTANCE]==y0; }
      if(why) *why="no box"; return false;
     }
   static int blend(int c,double share,int back){ int o=0; for(int k=0;k<24;k+=8){ double v=((c>>k)&255)*share+((back>>k)&255)*(1.0-share); o|=((int)round(v))<<k; } return o; }
   bool colOk(string*why=nullptr){ int bg=s.K->bg,a=blend(clrGreen,0.15,bg),b=blend(clrRed,0.15,bg),c=blend(clrGray,0.12,bg); int n=0,wr=0; for(auto&x:s.K->obj) if(x.second.type==OBJ_RECTANGLE){ long v=x.second.iv[OBJPROP_COLOR]; n++; if(v!=a && v!=b && v!=c) wr++; } if(why){ char t[100]; snprintf(t,sizeof t,"%d of %d shades in the wrong colour",wr,n); *why=t; } return n>0 && wr==0; }
   int asked(double a,double b,const char*by=nullptr){ int n=0; for(auto&x:g_q) if(x.t>=a && x.t<b && (!by || !strcmp(x.by,by))) n++; return n; }
   int worstMinute(double from){ int best=0; size_t j=0; vector<double> t; for(auto&x:g_q) if(x.t>=from) t.push_back(x.t); for(size_t k=0;k<t.size();k++){ while(t[k]-t[j]>60000) j++; best=std::max(best,(int)(k-j+1)); } return best; }
  };
static string secs(double ms){ char b[40]; snprintf(b,sizeof b,"%.1f",ms/1000); return b; }
static void logq(My&m,double from,double to,int max=60){ int k=0; for(auto&x:g_q) if(x.t>=from && x.t<=to && k++<max) printf("        %8.2f s  %-6s %-20s %s%s\n",(x.t-m.t0)/1000,x.by,x.fn.c_str(),x.ok ? "answered" : "NO ANSWER",x.ms>50 ? (" after "+secs(x.ms)+" s").c_str() : ""); }
#include "my_main.inc"
