//--- random life of one to three charts with several copies. "ui" events belong to the terminal and can strike in the middle of a handler; "th" events are the programs' own handlers
struct Ev { double t; std::function<void()> f; };
static vector<Ev> ui,th; static vector<L*> all; static vector<Chart*> chs; static vector<string> logv; static bool g_say=false;
static void note(const string&s){ char b[40]; snprintf(b,sizeof b,"%.3f ",(now_ms-1.7e12)/1000); logv.push_back(b+s); if(g_say) printf("%s\n",(b+s).c_str()); }
static void post(vector<Ev>&q,double dt,std::function<void()> f){ q.push_back({now_ms+dt,f}); }
static int due(vector<Ev>&q){ int k=-1; for(int i=0;i<(int)q.size();i++) if(q[i].t<=now_ms && (k<0 || q[i].t<q[k].t)) k=i; return k; }
static void hookNow(){ if(g_hook){ auto f=g_hook; g_hook=nullptr; g_hookAt=-1; f(); } }
struct Tpl { std::unordered_map<string,Obj> obj; vector<std::pair<int,Ins>> ind; bool have=false; std::set<string> ids; }; static Tpl tpl;
static map<Chart*,map<string,string>> users; static string g_fail; static map<string,int> stat_; static bool g_midDamage=false,g_count=false; static long g_cmd1=0;
static void fail(const string&s){ if(g_fail=="") g_fail=s; note("!!! "+s); }
static void rememberUser(Chart*c){ auto &m=users[c]; m.clear(); for(auto&x:c->obj) if(!pre(x.first,"FGF12_") && setOf(x.first)=="" ) m[x.first]=canon(x.second); }
static bool usersFine(Chart*c,string&why){ for(auto&x:users[c]){ auto i=c->obj.find(x.first); if(i==c->obj.end()){ why="user's object lost: "+x.first; return false; } if(canon(i->second)!=x.second){ why="user's object changed: "+x.first; return false; } } return true; }
//--- a handler call with the check that it does not take away the drawings of another copy that is on the chart
template<class F> static void guarded(L*l,const char*what,F f)
  {
   if(l->kind==1) for(auto c:chs) flush(c);
   struct S { L*l; int n; }; vector<S> s; for(auto q:all) if(q!=l && !q->dead && listed(q) && q->kind==1 && q->on->alive) s.push_back({q,nset(q->on,"FGFset_"+q->id)});
   vector<S> s0; for(auto q:all) if(q!=l && !q->dead && listed(q) && q->kind==0 && q->on->alive) s0.push_back({q,nset(q->on,"FGF12_"+q->id)});
   long to=V().timeouts,ca=V().n.a(); g_midDamage=false; f(); if(l->kind==1 && g_count) g_cmd1+=V().n.a()-ca; bool timed=V().timeouts>to; if(g_midDamage || l->kind!=1) return;
   for(auto*z:{&s,&s0}) for(auto&x:*z) if(!x.l->dead && listed(x.l)) { int n=nset(x.l->on,(x.l->kind?"FGFset_":"FGF12_")+x.l->id); if(n<x.n){ string t=string("a running copy's drawings deleted by another copy (")+(x.l->kind?"1.23":"1.22")+") in "+what+(timed?", a question timed out":""); stat_[t]++; note(t+" "+std::to_string(x.n)+" -> "+std::to_string(n)); if(!timed) fail(t); } }
  }
struct Slot { int kind; Ins in; int gen=0; L*cur=nullptr; bool gone=false; }; static map<Chart*,vector<std::shared_ptr<Slot>>> slots;
static void removeCopy(L*l,double dUnl,int why=3){ if(l->unl) return; post(ui,dUnl,[=]{ if(l->unl || l->dead) return; bool m=running==l; unloadNow(l); detach(l); note(string("unloaded ")+l->id+(m?" in the middle of a handler":"")); post(th,0,[=]{ guarded(l,"OnDeinit",[&]{ doDeinit(l,why); }); note("deinit "+l->id); }); }); }
static void load1(std::shared_ptr<Slot> s,Chart*c,double dInit,double dList,double dCalc)
  {
   int gen=++s->gen;
   post(th,dInit,[=]{ if(!c->alive || s->gone && ri(0,1)) return; bool late=s->gen!=gen || s->gone; if(late && ri(0,1)) return;                                   // overtaken by the next click: not loaded at all, or loaded and thrown out again
      L*l=mk(s->kind,c->period,c,s->in); l->on=nullptr; all.push_back(l); if(!late) s->cur=l; guarded(l,"OnInit",[&]{ doInit(l); }); note("init "+l->id+(s->kind?" (1.23)":" (1.22)")+(late?" (already overtaken)":"")); l->tCalc=now_ms+dCalc;
      post(ui,dList,[=]{ if(l->dead || l->unl || !c->alive) return; attach(l,c,R()%4 ? -1 : 0); note("listed "+l->id); }); if(late) removeCopy(l,pick({0,1,30,700,5000})); });
  }
static void newSlot(int kind,const Ins&in,Chart*c,double a,double b,double d){ auto s=std::make_shared<Slot>(); s->kind=kind; s->in=in; slots[c].push_back(s); load1(s,c,a,b,d); }
static void newCopy(int kind,const Ins&in,Chart*,double dInit,double,double dCalc,bool)      // by an expert advisor: on no chart
  { post(th,dInit,[=]{ L*l=mk(kind,(int)PERIOD_M15,nullptr,in); l->ea=true; all.push_back(l); guarded(l,"OnInit",[&]{ doInit(l); }); note("init "+l->id+" by an EA"); l->tCalc=now_ms+dCalc; }); }
static vector<L*> on(Chart*c){ vector<L*> v; for(auto l:all) if(!l->dead && !l->unl && listed(l) && l->on==c) v.push_back(l); return v; }
static void click(Chart*c,int tf)
  {
   note("CLICK on chart "+std::to_string(c->id)+" -> "+std::to_string(PeriodSeconds((ENUM_TIMEFRAMES)tf)/60)+" min"+(running?" (during a handler)":"")); c->period=tf;
   for(auto&s:slots[c])
     {
      int mode=ri(0,4); double load=pick({1,20,150,800}),gap=pick({1,5,60,700,5000}); L*l=s->cur; s->cur=nullptr; load1(s,c,load,mode==4?ri(1,400):0,mode==1?0:ri(0,300)); if(!l || l->unl || l->dead) continue;
      if(mode==0 || mode==4) { detach(l); removeCopy(l,load+gap); }                               // off the list at once, unloaded later
      if(mode==1 || mode==2) { post(ui,load,[=]{ detach(l); }); removeCopy(l,load+gap); }          // replaced in the list when the new one is there
      if(mode==3) removeCopy(l,load+gap);                                                          // both listed for a while
     }
   for(auto l:on(c)) if(l->ea){ if(ri(0,1)) detach(l); else post(ui,ri(0,800),[=]{ detach(l); }); }   // an expert advisor still uses it: only taken off the chart
  }
static std::unordered_map<string,Obj> copyObj(Chart*c){ if(!V().noReply && !c->mute) flush(c); return c->obj; }
static vector<L*> takeAll(Chart*c){ vector<L*> v; for(auto&x:slots[c]){ x->gone=true; x->gen++; if(x->cur) v.push_back(x->cur); } slots[c].clear(); for(auto l:on(c)) if(std::find(v.begin(),v.end(),l)==v.end()) v.push_back(l); return v; }
static void applyTpl(Chart*c,bool lateDeinit)
  {
   note(string("TEMPLATE applied to chart ")+std::to_string(c->id)+(lateDeinit?", old copies' OnDeinit comes after its objects":"")); vector<L*> v=takeAll(c);
   auto put=[=]{ if(!c->alive) return; c->obj=tpl.obj; c->q.clear(); g_midDamage=true; rememberUser(c); note("template's objects are on the chart: "+sets(c)); for(auto&x:tpl.ind) newSlot(x.first,x.second,c,ri(0,200),ri(0,50),ri(0,300)); };
   for(auto l:v){ if(l->ea) detach(l); else { removeCopy(l,0,7); } }
   if(lateDeinit) put(); else { auto again=std::make_shared<std::function<void()>>(); *again=[=]{ for(auto l:v) if(!l->ea && !l->dead){ post(ui,30,*again); return; } put(); }; post(ui,30,*again); }
  }
static void restart(bool deinit)
  {
   note(string("RESTART of the terminal, ")+(deinit?"copies unloaded properly after the charts were saved":"no OnDeinit")); map<Chart*,std::unordered_map<string,Obj>> sv; for(auto c:chs) if(c->alive) sv[c]=copyObj(c);
   ui.clear(); th.clear(); g_hook=nullptr; g_hookAt=-1; for(auto l:all) if(!l->dead){ detach(l); if(deinit) doDeinit(l,9); else { l->dead=true; dlclose(l->p->h); } }
   V().noReply=false; V().stallAt=-1; now_ms+=8000; for(auto&x:sv){ Chart*c=x.first; c->mute=false; c->q.clear(); c->list.clear(); c->obj=x.second; rememberUser(c); for(auto&q:slots[c]) load1(q,c,ri(0,500),ri(0,200),ri(0,1000)); }
  }
static Ins someInputs(){ Ins in; if(ri(0,2)==0) in.push_back({"fgfTf",(double)pick({(int)PERIOD_H4,(int)PERIOD_M30,(int)PERIOD_H2})}); if(ri(0,3)==0){ in.push_back({"fgfLast",(double)ri(1,2)}); in.push_back({"fgfMinutes",60}); } in.push_back({"fgfTblPos",(double)ri(0,7)}); if(ri(0,5)==0) in.push_back({"fgfShowTbl",0}); if(ri(0,8)==0) in.push_back({"fgfShowBg",0}); return in; }
static void addUser(Chart*c,int n){ static int k=0; const char*nm[6]={"Ellipse ","FGFset_","line ","FGF12x","_mark ","FGFset_mark"}; for(int i=0;i<n;i++){ Obj o; o.type=pick({(int)OBJ_ELLIPSE,(int)OBJ_ELLIPSE,(int)OBJ_TREND,(int)OBJ_TEXT}); o.seq=++g_seq; for(auto&y:o.iv) y=ri(0,9); o.t[0]=o.t[1]=1; o.p[0]=o.p[1]=2; o.text="mine"; c->obj[string(nm[ri(0,5)])+std::to_string(k++)]=o; } rememberUser(c); }
struct LO { int acts=14; bool slow=false; bool tplSame=false,timers=true,oneout=true,kind0=true,silent=true,strong=true; };
static bool lifeOne(unsigned seed,const LO&o,bool say)
  {
   for(auto l:all) delete l; all.clear(); chs.clear(); slots.clear(); ui.clear(); th.clear(); users.clear(); tpl=Tpl(); logv.clear(); g_fail=""; g_say=say; R.seed(seed); fresh(250000+ri(-60000,60000),pick({15000,40000,60000})); g_unErr=pick({4102,4102,0,4101}); g_unWait=pick({0,0,3157});
   int nc=ri(1,3); for(int i=0;i<nc;i++){ Chart*c=mkChart(TFS[ri(0,7)]); chs.push_back(c); addUser(c,ri(0,30)); int k=ri(1,3); for(int q=0;q<k;q++) newSlot(o.kind0 && ri(0,5)==0 ? 0 : 1,someInputs(),c,ri(0,300),ri(0,100),ri(0,200)); }
   if(ri(0,3)==0) newCopy(1,someInputs(),nullptr,10,0,10,true);
   int acts=0; double nextAct=now_ms+pick({300,2000,9000}),end=0; int phase=0; double muteEnd=0; long cmd0=0; int ticks=0; bool timersOn=o.timers;
   while(true)
     {
      if(phase==0 && acts>=o.acts && ui.empty() && th.empty() && !g_hook){ phase=1; dataReady=true; V().noReply=false; V().stallAt=-1; for(auto c:chs) c->mute=false; end=now_ms+330000; note("--- calm from here"); }
      if(phase==1 && now_ms>=end) break; if(phase==1 && now_ms>=end-30000 && !g_count){ g_count=true; g_cmd1=0; ticks=0; }
      if(phase==0 && now_ms>=nextAct && acts<o.acts)
        {
         acts++; nextAct=now_ms+pick({5,40,300,1500,6000,25000}); if(o.slow && ri(0,2)==0) nextAct=now_ms+3600e3*ri(1,16); vector<Chart*> al; for(auto c:chs) if(c->alive) al.push_back(c); Chart*c=al[ri(0,(int)al.size()-1)]; int a=ri(0,99);
         if(a<38) post(ui,0,[=]{ click(c,TFS[ri(0,7)]); });
         else if(a<44){ auto &v=slots[c]; if(v.size()>1 || (v.size() && ri(0,1))){ int k=ri(0,(int)v.size()-1); auto q=v[k]; v.erase(v.begin()+k); q->gone=true; q->gen++; note("REMOVE "+(q->cur?q->cur->id:string("(pending)"))); if(q->cur) removeCopy(q->cur,0); } }
         else if(a<51) { if(slots[c].size()<4) newSlot(o.kind0 && ri(0,4)==0 ? 0 : 1,someInputs(),c,ri(0,300),ri(0,300),ri(0,300)); }
         else if(a<57) post(ui,0,[=]{ tpl=Tpl(); tpl.obj=copyObj(c); for(auto&q:slots[c]) tpl.ind.push_back({q->kind,q->in}); for(auto l:all) if(!l->dead) tpl.ids.insert(l->id); tpl.have=tpl.ind.size()>0; note("template saved: "+sets(c)); });
         else if(a<66) { if(tpl.have) post(ui,0,[=]{ bool same=false; for(auto l:all) if(!l->dead && tpl.ids.count(l->id) && l->on==c) same=true; applyTpl(c,same ? o.tplSame : ri(0,1)); }); }
         else if(a<70) { if(!running && ui.empty() && th.empty() && !g_hook) { bool d=ri(0,1); restart(d); } }
         else if(a<75 && o.silent){ double s=pick({3500,10000,40000}); bool one=ri(0,1); note("SILENT for "+std::to_string((int)s/1000)+" s"+(one?" (one chart)":" (all)")); if(one) c->mute=true; else V().noReply=true; muteEnd=now_ms+s; }
         else if(a<80 && o.oneout){ V().stallAt=V().asked+ri(0,25); V().stallCalls=ri(1,3); V().stallMs=0; note("a few questions will time out"); }
         else if(a<84){ int k=ri(0,2); g_midDamage=true; note(string("OTHERS DELETE ")+(k==0?"everything":k==1?"all labels":"all lines")); flush(c); for(auto i=c->obj.begin();i!=c->obj.end();) if(k==0 || i->second.type==(k==1?OBJ_LABEL:OBJ_TREND)) i=c->obj.erase(i); else ++i; rememberUser(c); }
         else if(a<87){ if(al.size()>1){ post(ui,0,[=]{ int open=0; for(auto q:chs) open+=q->alive; if(open<2 || !c->alive) return; note("CLOSE chart "+std::to_string(c->id)); vector<L*> v=takeAll(c); c->alive=false; for(auto l:v){ if(l->ea) detach(l); else removeCopy(l,ri(0,50)); } }); } else if(chs.size()<6){ Chart*n=mkChart(TFS[ri(0,7)]); chs.push_back(n); note("OPEN chart"); if(tpl.have) applyTpl(n,false); else newSlot(1,someInputs(),n,0,0,0); } }
         else if(a<93){ L*e=nullptr; for(auto l:all) if(l->ea && !l->dead && l->inited) e=l; if(e){ if(listed(e)){ note("EA takes its copy "+e->id+" off the chart"); detach(e); } else { note("EA puts its copy "+e->id+" on chart "+std::to_string(c->id)); attach(e,c); } } else newCopy(1,someInputs(),nullptr,10,0,10,true); }
         else if(a<96){ dataReady=!dataReady; note(dataReady?"data back":"data missing"); }
         else { c->w=ri(300,1900); c->h=ri(200,1000); if(ri(0,1)) c->bg=pick({0,0xFFFFFF,0x303030}); note("size/background"); if(ri(0,1)) for(auto l:on(c)) if(l->calced) guarded(l,"OnChartEvent",[&]{ doEvent(l); }); }
        }
      if(muteEnd>0 && now_ms>=muteEnd){ muteEnd=0; V().noReply=false; for(auto c:chs) c->mute=false; note("answers again"); }
      if(phase==0 && !dataReady && ri(0,40)==0){ dataReady=true; note("data back"); }
      //--- terminal events that are due: between handlers or in the middle of the next one
      for(int k;(k=due(ui))>=0;){ auto f=ui[k].f; ui.erase(ui.begin()+k); if(!g_hook && ri(0,1)){ g_hook=[=]{ g_midDamage=true; f(); }; g_hookAt=g_ops+pick({ri(1,20),ri(1,60),ri(1,600),ri(1,13000)}); break; } f(); }
      for(int k;(k=due(th))>=0;){ auto f=th[k].f; th.erase(th.begin()+k); f(); }
      bool price=phase==1 || ri(0,3)>0; double dt=phase==1 ? 500 : o.slow && ui.empty() && th.empty() && nextAct-now_ms>60000 ? 14000 : pick({3,15,100,500,1200}); if(price) nextPrice(dt); else now_ms+=dt; ticks++;
      vector<L*> v=all; std::shuffle(v.begin(),v.end(),R);
      for(auto l:v)
        {
         if(!l->inited || l->unl || l->dead) continue; Chart*home=l->on; if(!l->calced ? now_ms>=l->tCalc : price) { guarded(l,"OnCalculate",[&]{ doCalc(l); }); }
         if(l->unl || l->dead) continue; if(timersOn && now_ms>=l->nt){ l->nt=now_ms+1000; guarded(l,"OnTimer",[&]{ doTimer(l); }); }
        }
      if(ri(0,3)==0) hookNow();
      if(phase==1) hookNow();
     }
   //--- the end: everything as it should be?
   long cmds=g_cmd1; g_count=false; int runs=0; for(auto l:all) runs+=!l->dead && l->kind==1; double perTick=ticks>0 && runs>0 ? (double)cmds/ticks/runs : 0; for(auto c:chs) if(c->alive)
     {
      flush(c); string why; if(!usersFine(c,why)) fail(why); vector<L*> v=on(c); bool has1=false,has0=false; for(auto l:v) (l->kind?has1:has0)=true; std::set<string> ok; for(auto l:v) ok.insert((l->kind?"FGFset_":"FGF12_")+l->id);
      map<string,int> m; for(auto&x:c->obj){ string s=setOf(x.first); if(s!="" && !ok.count(s) && !users[c].count(x.first)) m[s]++; }
      for(auto&x:m){ bool is0=pre(x.first,"FGF12_"); if(is0 && has0){ stat_["sets of 1.22 that stay because a 1.22 runs there"]++; continue; } if(!has1){ stat_["sets that stay because no 1.23 runs there"]++; continue; } fail("old drawings left: "+x.first+" "+std::to_string(x.second)+(c->obj.count(x.first+"_mark")?" with mark":" WITHOUT mark")); }
      for(auto l:v) if(l->kind==1){ string d=cmpPic(refPic(1,l->p->period,c,l->in),pic(c,"FGFset_"+l->id)); if(d!="") fail("picture of "+l->id+": "+d); if(!c->obj.count("FGFset_"+l->id+"_mark")) fail("no mark of "+l->id); }
     }
   for(auto c:chs) if(c->alive) for(auto&q:slots[c]) if(!q->cur || q->cur->dead || !listed(q->cur)) host_die("driver: a slot without a copy");
   if(perTick>60) fail("draws on and on: "+std::to_string(perTick)+" commands per price and copy"); static double most=0; most=std::max(most,perTick); stat_["(most commands per price and copy in the calm part, x10)"]=(int)(most*10);
   //--- a last timeframe click for everybody, then all are removed
   std::set<Chart*> had1; for(auto l:all) if(!l->dead && !l->unl && l->kind==1 && listed(l)) had1.insert(l->on);
   for(auto l:all) if(!l->dead && !l->unl){ detach(l); doDeinit(l,1); } for(auto c:chs) if(c->alive){ flush(c); string why; if(!usersFine(c,why)) fail(why+" (at the end)"); for(auto&x:c->obj){ string s=setOf(x.first); if(pre(s,"FGFset_") && !users[c].count(x.first)){ bool was=false; for(auto l:all) if("FGFset_"+l->id==s) was=true; bool had=had1.count(c); if(g_fail=="" && had){ stat_["1.23 set left after the last removal"]++; fail("left after the last removal: "+sets(c)); } break; } } }
   for(auto c:V().charts) delete c; V().charts.clear(); bool bad=g_fail!=""; return bad;
  }
static void lifeFuzz(int argc,char**argv)
  {
   int s0=atoi(argv[4]),s1=atoi(argv[5]); LO o; bool say=false; for(int i=6;i<argc;i++){ string a=argv[i]; size_t q=a.find('='); double v=atof(a.c_str()+q+1); a=a.substr(0,q); if(a=="acts") o.acts=(int)v; if(a=="tplSame") o.tplSame=v; if(a=="timers") o.timers=v; if(a=="oneout") o.oneout=v; if(a=="kind0") o.kind0=v; if(a=="silent") o.silent=v; if(a=="say") say=v; if(a=="slow") o.slow=v; }
   time_t t0=time(nullptr); int n=0,bad=0; map<string,std::pair<int,int>> kinds; for(int s=s0;s<s1 && time(nullptr)-t0<55;s++){ bool b=lifeOne(s,o,say); n++; if(b){ bad++; string k=g_fail.substr(0,g_fail.find_first_of("0123456789")); auto &e=kinds[k]; if(e.first++==0) e.second=s; if(bad<=12) printf("  seed %d: %s\n",s,g_fail.substr(0,260).c_str()); } }
   printf("%d random lives, %d with a fault\n",n,bad); for(auto&x:kinds) printf("   %d x %s (first seed %d)\n",x.second.first,x.first.c_str(),x.second.second); for(auto&x:stat_) printf("   note: %d x %s\n",x.second,x.first.c_str());
  }
