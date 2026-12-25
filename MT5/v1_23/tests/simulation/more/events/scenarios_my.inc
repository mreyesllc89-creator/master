//--- data
struct Bar1 { double t,o,h,l,c; };
vector<Bar1> m1; 
static void readM1(const char*f){ FILE*h=fopen(f,"rb"); if(!h) host_die("no m1 file"); Bar1 b; while(fread(&b,sizeof b,1,h)==1) m1.push_back(b); fclose(h); }
static double rnd2(double v){ return round(v*100)/100; }
//--- price k (0..3) of a 1-minute bar
static double part(const Bar1&b,int k){ bool up=b.c>=b.o; double x[4]={b.o,up ? b.l : b.h,up ? b.h : b.l,b.c}; return x[k]; }
static void seriesFor(std::set<int> tfs){ sym.clear(); for(int t:tfs) sym[t].tf=t; }
static void history(size_t a,size_t b){ for(size_t i=a;i<b;i++) for(int k=0;k<4;k++) feed((long)m1[i].t+k*14,part(m1[i],k)); now_ms=(double)now_s*1000; }

//--- both programs on a chart of their own
struct Rig
  {
   Prog*p[2]={nullptr,nullptr}; Chart*c[2]={nullptr,nullptr}; int tf=PERIOD_M15; static inline long nextId=5000;
   Rig(){ for(int k=0;k<2;k++){ W[k].charts.clear(); W[k].noReply=false; W[k].n.clear(); } g_reloadAsked=0; }
   void charts(int t,int w_=1259,int h_=542,int bg=0){ tf=t; for(int k=0;k<2;k++){ c[k]=new Chart; c[k]->id=nextId; c[k]->period=t; c[k]->w=w_; c[k]->h=h_; c[k]->bg=bg; W[k].charts.push_back(c[k]); } nextId++; }
   void attach(int k,Prog*q){ c[k]->list.push_back(q); }
   void detach(int k,Prog*q){ auto &l=c[k]->list; l.erase(std::remove(l.begin(),l.end(),q),l.end()); }
   void loadBoth(bool onChart=true){ for(int k=0;k<2;k++){ p[k]=load(k,tf,c[k]->id); if(p_init(p[k])!=0) host_die("init refused"); if(onChart) attach(k,p[k]); p_calc(p[k],true); } }
   void calc(){ for(int k=0;k<2;k++) p_calc(p[k]); }
   void timer(){ for(int k=0;k<2;k++) p_timer(p[k]); }
   void chartEvent(){ for(int k=0;k<2;k++) p_event(p[k]); }
   void resize(int w_,int h_,bool ev=true){ for(int k=0;k<2;k++){ c[k]->w=w_; c[k]->h=h_; } if(ev) chartEvent(); }
   void back(int bg,bool ev=true){ for(int k=0;k<2;k++) c[k]->bg=bg; if(ev) chartEvent(); }
   void erase(int type){ for(int k=0;k<2;k++) for(auto i=c[k]->obj.begin();i!=c[k]->obj.end();) if(type<0 || i->second.type==type) i=c[k]->obj.erase(i); else ++i; }
  };
//--- comparison
struct Diff { unsigned long lastPic=0,lastOver=0; long looks=0,badPic=0,badOver=0,badBuf=0,badTop=0,overO=0,overC=0; map<string,std::pair<long,string>> kinds; string first; };
static string kindOf(const string&s){ string k=s.substr(0,s.find('|')); size_t a=s.find("Arial|"); if(k=="TEXT" && a!=string::npos){ string t=s.substr(a+6); k+= t.find("signal")!=string::npos ? " level text" : t.find("FGF end")!=string::npos ? " end mark" : " zone name"; } if(k=="LINE") k+= s.find("w=2|")!=string::npos ? " level" : " band"; return k; }
static unsigned long hs(const string&s,unsigned long h){ for(char c:s) h=(h^(unsigned char)c)*1099511628211ul; return h; }
static unsigned long hob(const Obj&o){ bool box=o.type==OBJ_LABEL || o.type==OBJ_RECTANGLE_LABEL,two=o.type==OBJ_TREND || o.type==OBJ_RECTANGLE; unsigned long h=1469598103934665603ul+o.type; auto m=[&](unsigned long v){ h=(h^v)*1099511628211ul; h^=h>>29; }; for(long v:o.iv) m((unsigned long)v); if(!box){ m(o.t[0]); m((unsigned long)llround(o.p[0]*1e6)); } if(two) m(o.t[1]); if(o.type==OBJ_TREND) m((unsigned long)llround(o.p[1]*1e6)); h=hs(o.text,h); h=hs(o.font,h); m(o.tip.size()); return h; }
static unsigned long kPic=0,kOver=0;
static bool same(Rig&r){ unsigned long a[2]={0,0},b[2]={0,0}; for(int k=0;k<2;k++){ long box=0; for(auto&x:r.c[k]->obj) if(x.second.type==OBJ_RECTANGLE_LABEL) box=std::max(box,x.second.seq); for(auto&x:r.c[k]->obj){ if(x.second.type==OBJ_ELLIPSE) continue; unsigned long h=hob(x.second); a[k]+=h; if(box && x.second.seq>box && x.second.type!=OBJ_LABEL && x.second.type!=OBJ_RECTANGLE && x.second.type!=OBJ_RECTANGLE_LABEL) b[k]+=h; } } kPic=a[0]-a[1]; kOver=b[0]-b[1]; return a[0]==a[1] && b[0]==b[1]; }
static bool compare(Rig&r,Diff&d,const string&when,int lastBars=300)
  {
   static vector<string> a,b; static std::set<string> oa,ob; double ta,tb; d.looks++; for(int k=0;k<2;k++) if(!W[k].noReply) flush(r.c[k]);
   bool ok=true,eq=same(r);
   if(!eq && kPic==d.lastPic && kOver==d.lastOver){ if(kPic) d.badPic++; if(kOver) d.badOver++; d.overO+=0; return kPic==0; } bool newPic=kPic!=d.lastPic,newOver=kOver!=d.lastOver; d.lastPic=kPic; d.lastOver=kOver;
   if(eq && d.looks%50){ a.clear(); b.clear(); oa.clear(); ob.clear(); ta=tb=1; } else { picture(r.c[0],a,oa,ta); picture(r.c[1],b,ob,tb); if(eq && a!=b) host_die("hash"); }
   if(a!=b)
     {
      ok=false; d.badPic++; size_t i=0,j=0; while(i<a.size() || j<b.size()){ int s= i>=a.size() ? 1 : j>=b.size() ? -1 : a[i].compare(b[j]); if(s==0){ i++; j++; continue; } string who= s<0 ? "only original: " : "only copy:     "; const string&x= s<0 ? a[i++] : b[j++]; auto &e=d.kinds[who+kindOf(x)]; if(e.first++==0) e.second=when+"  "+x; }
      if(d.first=="") d.first=when;
     }
   if(oa.size()) d.overO++; if(ob.size()) d.overC++;
   if(oa!=ob){ d.badOver++; for(auto&x:ob) if(!oa.count(x)){ auto &e=d.kinds["over the box only in the copy:     "+kindOf(x)]; if(e.first++==0) e.second=when+"  "+x; } for(auto&x:oa) if(!ob.count(x)){ auto &e=d.kinds["over the box only in the original: "+kindOf(x)]; if(e.first++==0) e.second=when+"  "+x; } }
   int n=r.p[0]->buf[0]->n; if(tb<px*2 && ta>px*2) d.badTop++;
   for(int q=0;q<9;q++) for(int i=std::max(0,n-lastBars);i<n;i++) if(r.p[0]->buf[q]->d[i]!=r.p[1]->buf[q]->d[i]){ d.badBuf++; auto &e=d.kinds["buffer "+std::to_string(q)]; if(e.first++==0) e.second=when; ok=false; }
   return ok;
  }
static void report(const char*nm,Diff&d){ printf("%s: %ld looks, picture different %ld, buffers different %ld, shade too low only in copy %ld, something over the status box: original %ld, copy %ld, not the same %ld\n",nm,d.looks,d.badPic,d.badBuf,d.badTop,d.overO,d.overC,d.badOver); for(auto&k:d.kinds) printf("     %6ld x %s   first: %s\n",k.second.first,k.first.c_str(),k.second.second.c_str()); }
static string ts(){ return TimeToString(now_s); }
static void showCounts(const char*nm){ for(int k=0;k<2;k++){ printf("  %-34s %s: waiting calls %5ld, one-way commands %6ld   (",nm,k ? "copy    " : "original",W[k].n.s(),W[k].n.a()); for(auto&x:W[k].n.sync) printf("%s %ld  ",x.first.c_str(),x.second); printf("| "); for(auto&x:W[k].n.async) printf("%s %ld  ",x.first.c_str(),x.second); printf(")\n"); } }
static void clr(){ W[0].n.clear(); W[1].n.clear(); }
#include "tests_my.inc"
