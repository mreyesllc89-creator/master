#include "count.inc"
static std::mt19937 R; static int ri(int a,int b){ return a+(int)(R()%(unsigned)(b-a+1)); } static double rd(){ return (R()&0xffffff)/16777216.0; } template<class T> static T pick(std::initializer_list<T> l){ return *(l.begin()+R()%l.size()); }
struct Opt { bool order=true; double pResize=0,pResizeSilent=0,pBack=0,pBackSilent=0,pEraseAll=0,pEraseType=0,pReload=0,pNoReply=0; bool late=false; int ticks=6000; };
static string cfgText(int tf){ string s="chart "+std::to_string(PeriodSeconds((ENUM_TIMEFRAMES)tf)/60)+"min"; for(auto&x:inputs) s+=" "+x.first+"="+DoubleToString(x.second,2); return s; }
static void randomInputs(){ inputs.clear(); auto I=[&](const char*n,double v){ inputs.push_back({n,v}); };
   I("fgfTf",pick({(int)PERIOD_H1,(int)PERIOD_H1,(int)PERIOD_H1,(int)PERIOD_M30,(int)PERIOD_H4,(int)PERIOD_M15,0,(int)PERIOD_D1})); I("fgfLast",ri(0,2)); I("fgfMinutes",pick({5,20,60,120,240,600,3000})); I("fgfBars",pick({1,1,2,3,5,20})); I("fgfCheck",ri(0,2)); I("fgfBandAtr",pick({0.0,0.25,0.25,0.5,1.0})); I("fgfAgainst",ri(0,3)>0);
   if(ri(0,5)==0) I("fgfAllowBuy",0); else if(ri(0,5)==0) I("fgfAllowSell",0); if(ri(0,8)==0) I("fgfShowBg",0); if(ri(0,8)==0) I("fgfShowLv",0); if(ri(0,8)==0) I("fgfSigMark",0); if(ri(0,8)==0) I("fgfShowTbl",0); if(ri(0,25)==0) I("fgfOn",0); I("fgfTblPos",ri(0,7)); if(ri(0,5)==0) I("fgsShow",1); if(ri(0,3)==0) I("fgfLvMode",1);
   if(ri(0,2)==0) I("fgfBurstAtr",pick({0.05,0.2,1.0})); if(ri(0,3)==0) I("fgfUseZones",0); }
struct Hist { size_t a,m; };
static double wSince=-1; static string wKind; static std::map<string,std::vector<double>> wLast; static long wSeen=0;
static void wrongTime(Diff&d,const string&when){ bool bad=d.badPic>wSeen; wSeen=d.badPic; if(bad && wSince<0) wSince=now_ms; if(when.find("resize")!=string::npos) wKind="window size changed"; if(when.find("background")!=string::npos) wKind="background changed"; if(!bad && wSince>=0){ wLast[wKind].push_back((now_ms-wSince)/1000); wSince=-1; } }
struct Cover { int n=0,sig160=0,shade500=0,multi=0,ends=0,noBox=0,minutes=0,candles=0; } cov;
static std::set<int> need(int tf){ std::set<int> t={tf,PERIOD_H1,PERIOD_H2,PERIOD_H4}; for(auto&x:inputs) if(x.first=="fgfTf" && x.second>0) t.insert((int)x.second); return t; }
//--- one random chart with random inputs over some days of real gold prices
static bool fuzz(unsigned seed,const Opt&o,Diff&all,bool say=false)
  {
   R.seed(seed); randomInputs(); int tf=pick({(int)PERIOD_M5,(int)PERIOD_M15,(int)PERIOD_M15,(int)PERIOD_M30,(int)PERIOD_H1,(int)PERIOD_H4,(int)PERIOD_H4,(int)PERIOD_H8,(int)PERIOD_D1,(int)PERIOD_W1});
   size_t live=(size_t)(o.ticks/4)+10; size_t m=ri(20000,(int)(m1.size()-live-1)); size_t len=pick({3000,20000,60000,200000,340000}); size_t a=m>len ? m-len : 0; if(tf==PERIOD_M5 && m-a>120000) a=m-120000;
   seriesFor(need(tf)); history(a,m); Rig r; r.charts(tf,ri(300,1900),ri(200,1000),pick({0,0,0xFFFFFF,0x202020})); Diff d; string cfg="seed "+std::to_string(seed)+" ["+cfgText(tf)+"]"; r.loadBoth(); compare(r,d,"after loading",1000000);
   double nextTimer=now_ms+1000; double silent=-1; wSeen=d.badPic; wSince=-1; long changes=0;
   for(size_t i=m;i<m+live;i++) for(int k=0;k<4;k++)
     {
      long t=(long)m1[i].t+k*14; double was=now_ms; feed(t,part(m1[i],k)); now_ms=std::max(now_ms+ri(5,2500),was+5); bool cmp=true;
      r.calc(); string when=ts()+" tick";
      if(o.pResize>0 && rd()<o.pResize){ r.resize(ri(300,1900),ri(200,1000)); r.timer(); when=ts()+" resize"; }
      if(o.pResizeSilent>0 && rd()<o.pResizeSilent){ r.resize(ri(300,1900),ri(200,1000),false); when=ts()+" resize whose event was dropped"; r.calc(); }
      if(o.pBack>0 && rd()<o.pBack){ r.back(pick({0,0xFFFFFF,0x303030,0x552211})); r.timer(); when=ts()+" new background"; }
      if(o.pBackSilent>0 && rd()<o.pBackSilent){ r.back(pick({0,0xFFFFFF,0x303030,0x552211}),false); when=ts()+" new background without event"; r.calc(); }
      if(o.pReload>0 && rd()<o.pReload){ size_t a2=ri(0,1) ? (a>5000 ? a-ri(0,5000) : 0) : std::min(a+ri(0,3000),m-2500); long q=quote_s; double ms=now_ms; seriesFor(need(tf)); for(size_t j=a2;j<=i;j++) for(int z=0;z<4 && !(j==i && z>k);z++) feed((long)m1[j].t+z*14,part(m1[j],z)); now_ms=ms; a=a2; for(int z=0;z<2;z++) p_calc(r.p[z],ri(0,0)==0); when=ts()+" history reloaded"; compare(r,d,when,1000000); }
      if(o.pEraseAll>0 && rd()<o.pEraseAll){ r.erase(-1); when=ts()+" everything deleted"; }
      if(o.pEraseType>0 && rd()<o.pEraseType){ r.erase(pick({(int)OBJ_LABEL,(int)OBJ_TREND,(int)OBJ_TEXT,(int)OBJ_ARROW_UP,(int)OBJ_RECTANGLE,(int)OBJ_RECTANGLE_LABEL})); when=ts()+" one type deleted"; }
      if(now_ms>=nextTimer){ r.timer(); nextTimer=now_ms+1000; }
      compare(r,d,when); wrongTime(d,when);
     }
   if(wSince>=0) printf("  %s: still wrong at the end, since %.1f s\n",cfg.c_str(),(now_ms-wSince)/1000);
   compare(r,d,ts()+" end",1000000); bool bad=d.badPic||d.badBuf||d.badOver||d.badTop; cov.n++; cov.sig160+=r.p[0]->signals()>160; cov.shade500+=r.p[0]->shades()>500; cov.multi+=r.p[0]->lastid()>r.p[0]->signals()+3; { bool e=false; for(auto&x:r.c[0]->obj) if(x.second.text=="x FGF end") e=true; cov.ends+=e; }
   for(int k=0;k<2;k++){ p_deinit(r.p[k],1); if(r.c[k]->obj.size()){ auto &e=all.kinds[string("left on the chart after removal, ")+(k ? "copy" : "original")]; if(e.first++==0) e.second=cfg; } }
   all.looks+=d.looks; all.badPic+=d.badPic; all.badBuf+=d.badBuf; all.badOver+=d.badOver; all.badTop+=d.badTop; all.overO+=d.overO; all.overC+=d.overC; for(auto&x:d.kinds){ auto &e=all.kinds[x.first]; if(e.first==0) e.second=cfg+" "+x.second.second; e.first+=x.second.first; }
   if(say || (d.badPic||d.badBuf||d.badTop)) printf("  %s: signals %d, stretches %d, looks %ld, picture different %ld, buffers %ld, order %ld\n",cfg.c_str(),r.p[0]->signals(),r.p[0]->shades(),d.looks,d.badPic,d.badBuf,d.badOver);
   for(int k=0;k<2;k++){ dlclose(r.p[k]->h); delete r.p[k]; delete r.c[k]; } return bad;
  }
#include "special.inc"
int main(int argc,char**argv)
  {
   libdir=argv[1]; readM1(argv[2]); string t=argv[3]; setvbuf(stdout,nullptr,_IOLBF,0);
   if(t=="countD"){ size_t n=m1.size(); t_count(PERIOD_D1,1,0,n-4); t_count(PERIOD_H8,1,0,n-4); }
   if(t=="count"){ size_t n=m1.size(); t_count(PERIOD_M15,1,0,n-9000); t_count(PERIOD_H4,0,0,n-9000); t_count(PERIOD_H4,1,0,n-9000); }
   if(t=="special") special(argc>4 ? argv[4] : "");
   if(t=="fuzz"){ int s0=atoi(argv[4]),s1=atoi(argv[5]); Opt o; for(int i=6;i<argc;i++){ string a=argv[i]; size_t q=a.find('='); double v=atof(a.c_str()+q+1); a=a.substr(0,q); if(a=="resize") o.pResize=v; if(a=="resizeSilent") o.pResizeSilent=v; if(a=="back") o.pBack=v; if(a=="backSilent") o.pBackSilent=v; if(a=="reload") o.pReload=v; if(a=="ticks") o.ticks=(int)v; if(a=="eraseAll") o.pEraseAll=v; if(a=="eraseType") o.pEraseType=v; }
     Diff all; time_t t0=time(nullptr); int done=0; for(int s=s0;s<s1 && time(nullptr)-t0<50;s++){ fuzz(s,o,all); done++; } printf("%d random set-ups (more signals than slots: %d, more stretches than slots: %d, several signals inside one chart candle: %d, with \"x FGF end\" marks: %d)\n",done,cov.sig160,cov.shade500,cov.multi,cov.ends); report("RESULT",all); for(auto&x:wLast){ auto v=x.second; std::sort(v.begin(),v.end()); double q=0; for(double z:v) q+=z; printf("picture late after: %s: %zu times, half of them at most %.1f s, on average %.1f s, 95 of 100 at most %.1f s, longest %.1f s\n",x.first.c_str(),v.size(),v[v.size()/2],q/v.size(),v[v.size()*95/100],v.back()); } }
   return 0;
  }
