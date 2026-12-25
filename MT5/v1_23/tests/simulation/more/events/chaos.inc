//--- random sequences of events on one chart with several copies, then a calm phase and strict checks
enum { E_LOAD,E_REMOVE,E_TF,E_RESTART,E_SAVE,E_APPLY,E_OLDSET,E_USER,E_DELALL,E_DELTYPE,E_DELMARK,E_DELONE,E_REFUSE,E_STALL,E_SIZE,E_BACK,E_RECALC,E_GAP,E_INPUTS,E_N };
static const char*EN[E_N]={"load","remove","tf","restart","save","apply","oldset","user","delall","deltype","delmark","delone","refuse","stall","size","back","recalc","gap","inputs"};
struct Ev { int kind; double at; long in; unsigned seed; };
struct Slot { bool o122; vector<std::pair<string,double>> in; Prog*p; };
struct Cfg { unsigned seed=0; vector<Ev> ev; double speed=1,calm=90,more=600; int copies=1; bool with122=false,timers=true; bool plain=false; size_t len=20000; int tf=PERIOD_M15; };
typedef map<string,Obj> Snap;
struct Sim
  {
   Chart*K=nullptr; vector<Prog*> run,all; vector<Slot> slots; struct Task { double at; std::function<void()> f; }; vector<Task> tasks; double lastMs=0,pos=0,planned=0,speed=1; vector<Snap> saved,graves; map<string,string> viol; bool talk=false,timers=true; long oldId=700000; size_t M=0; double cPos=0; string stage="";
  };
static Sim*Z=nullptr;
static void bad(const string&k,const string&t){ if(!Z->viol.count(k)){ Z->viol[k]=t+" "+Z->stage; if(Z->talk) printf("      !! %s: %s\n",k.c_str(),t.c_str()); } }
static void say(const string&s){ if(Z->talk) printf("   %8.2f s  %s\n",(now_ms-1e9)/1000,s.c_str()); }
//--- market: price path inside the 1-minute bars
static double pathAt(const Bar1&b,double s){ int k=(int)(s/14); if(k>=3) return part(b,3); double f=(s-k*14)/14; return rnd2(part(b,k)+(part(b,k+1)-part(b,k))*f); }
static void goTo(double pos){ long a=(long)floor(Z->cPos),b=(long)floor(pos); for(long q=a+1;q<=b;q++){ long mi=q/60,s=q%60; const Bar1&B=m1[Z->M+mi]; if(s%14==0 && s<=42) feed((long)B.t+s,part(B,(int)(s/14))); } Z->cPos=pos; const Bar1&B=m1[Z->M+b/60]; feed((long)B.t+b%60,pathAt(B,b%60)); }
//--- instances
static Prog* loadX(bool o122,int world,long chartid,int period,const vector<std::pair<string,double>>&in)
  {
   static map<string,string> lib; static const char*cn=getenv("COPY"); string nm=o122 ? "/orig.so" : string("/")+(cn ? cn : "new")+".so"; if(!lib.count(nm)){ FILE*f=fopen((libdir+nm).c_str(),"rb"); if(!f) host_die("lib"); string d; char b[65536]; size_t k; while((k=fread(b,1,sizeof b,f))>0) d.append(b,k); fclose(f); lib[nm]=d; }
   Prog*p=new Prog; p->world=world; p->period=period; p->chartid=chartid; p->o122=o122; p->in=in; p->file=libdir+"/inst_"+std::to_string(getpid())+"_"+std::to_string(g_inst++)+".so";
   FILE*f=fopen(p->file.c_str(),"wb"); fwrite(lib[nm].data(),1,lib[nm].size(),f); fclose(f); p->h=dlopen(p->file.c_str(),RTLD_NOW|RTLD_LOCAL); if(!p->h){ printf("%s\n",dlerror()); host_die("dlopen"); } unlink(p->file.c_str());
   SYM(init,ind_init) SYM(calc,ind_calc) SYM(timer,ind_timer) SYM(event,ind_event) SYM(deinit,ind_deinit) SYM(input,ind_input) SYM(shades,ind_shades) SYM(signals,ind_signals) SYM(lastid,ind_lastid) SYM(chart,ind_chart) SYM(ready,ind_ready)
   for(auto&x:in) if(!p->input(x.first.c_str(),x.second)) host_die("input"); return p;
  }
static void ident(Prog*p){ size_t a=p->name.find('['),b=p->name.find(']'); p->pre=(p->o122 ? "FGF12_" : "FGFset_")+p->name.substr(a+1,b-a-1)+"_"; }
static string nm(Prog*p){ return string(p->o122 ? "1.22" : "1.23")+" copy "+std::to_string(p->no); }
static void later(double ms,std::function<void()> f){ Z->tasks.push_back({now_ms+ms,f}); }
static void unlist(Prog*p){ auto&l=Z->K->list; l.erase(std::remove(l.begin(),l.end(),p),l.end()); }
static void enlist(Prog*p){ Z->K->list.push_back(p); }
static void initX(Prog*p){ p->no=(int)Z->all.size()+1; Z->run.push_back(p); Z->all.push_back(p); if(p_init(p)!=0) host_die("init refused"); ident(p); p->nextTimer=now_ms+1000; }
static bool isFgf(const string&n){ return n.compare(0,7,"FGFset_")==0 || n.compare(0,6,"FGF12_")==0; }
static Snap snapOf(const string&pre){ Snap s; for(auto&x:Z->K->obj) if(x.first.compare(0,pre.size(),pre)==0 && !Z->K->user.count(x.first)) s[x.first]=x.second; return s; }
static void finish(Prog*p,int reason=3){ if(p->dead) return; if(Z->graves.size()<12){ Snap s=snapOf(p->pre); if(s.size()) Z->graves.push_back(s); } unlist(p); p_deinit(p,reason); auto&r=Z->run; r.erase(std::remove(r.begin(),r.end(),p),r.end()); say(nm(p)+" has ended"); }
//--- one callback; the copy may be unloaded in the middle of it
static void afterCb(Prog*p){ if(p->unl && !p->dead){ say(nm(p)+" was unloaded in the middle of a callback, "+std::to_string(p->nTell)+" commands sent so far"); int d=(int)(CR()%1500); later(d,[p]{ finish(p); }); } }
static void cbCalc(Prog*p,bool reset=false){ if(p->dead || p->unl) return; p_calc(p,reset); afterCb(p); }
static void cbTimer(Prog*p){ if(p->dead || p->unl) return; p_timer(p); afterCb(p); }
static void cbEvent(Prog*p){ if(p->dead || p->unl) return; p_event(p); afterCb(p); }
static void due(void){ if(!isStalled(Z->K)) flush(Z->K); for(bool again=true;again;){ again=false; for(size_t i=0;i<Z->tasks.size();i++) if(Z->tasks[i].at<=now_ms){ auto f=Z->tasks[i].f; Z->tasks.erase(Z->tasks.begin()+i); f(); again=true; break; } } }
static void step(double dt)
  {
   Z->planned=std::max(Z->planned+dt,now_ms); now_ms=Z->planned; Z->pos+=(now_ms-Z->lastMs)/1000*Z->speed; Z->lastMs=now_ms; goTo(Z->pos); due();
   vector<Prog*> r=Z->run; if(r.size()>1 && CR()%2) std::reverse(r.begin(),r.end());
   for(Prog*p:r) if(p->events) cbCalc(p); if(Z->timers) for(Prog*p:r) if(p->events && !p->dead && now_ms>=p->nextTimer){ cbTimer(p); p->nextTimer=std::max(p->nextTimer+1000,now_ms); } due();
  }
static const std::initializer_list<int> TFS={(int)PERIOD_M5,(int)PERIOD_M15,(int)PERIOD_M15,(int)PERIOD_M30,(int)PERIOD_H1,(int)PERIOD_H4,(int)PERIOD_H8,(int)PERIOD_D1};
static string tfn(int tf){ return std::to_string(PeriodSeconds((ENUM_TIMEFRAMES)tf)/60)+"min"; }
static Prog* fresh(Slot&s){ return loadX(s.o122,1,Z->K->id,Z->K->period,s.in); }
//--- a new instance takes the place of the old one; "more" = the next click comes while it is still in its first drawing
static void replace(Slot&s,int mode,bool more)
  {
   Prog*o=s.p,*n=fresh(s); s.p=n; int d=ri(0,5000); bool ev=ri(0,1); long cut= more ? ri(0,9000) : -1; bool never=more && ri(0,3)==0; if(o->unl || o->dead) mode=5;
   auto calcN=[=]{ if(never) return; n->unlIn=cut; cbCalc(n,true); };
   if(mode==0){ initX(n); unlist(o); enlist(n); finish(o); calcN(); }
   if(mode==1){ initX(n); unlist(o); enlist(n); calcN(); o->events=ev; later(d,[=]{ finish(o); }); }
   if(mode==2){ unlist(o); finish(o); initX(n); enlist(n); calcN(); }
   if(mode==3){ initX(n); enlist(n); calcN(); o->events=ev; later(d,[=]{ unlist(o); finish(o); }); }
   if(mode==4){ initX(n); calcN(); unlist(o); if(!n->unl) enlist(n); o->events=ev; later(d,[=]{ finish(o); }); }
   if(mode==5){ initX(n); enlist(n); calcN(); }
   say("  "+nm(n)+" replaces copy "+std::to_string(o->no)+", order "+std::to_string(mode)+(mode==1||mode==3||mode==4 ? ", old one ends "+std::to_string(d)+" ms later" : "")+(more ? (never ? ", new one never calculates" : ", next click after "+std::to_string(cut)+" chart calls of the new one") : ""));
  }
static Obj plainObj(int type){ Obj o; o.type=type; o.seq=++g_seq; for(auto&x:o.iv) x=-1; o.t[0]=o.t[1]=now_s; o.p[0]=o.p[1]=px; o.text="user"; return o; }
static bool sameObj(const Obj&a,const Obj&b){ return a.type==b.type && a.seq==b.seq && a.text==b.text && a.font==b.font && a.tip==b.tip && a.t[0]==b.t[0] && a.p[0]==b.p[0] && memcmp(a.iv,b.iv,sizeof a.iv)==0; }
static vector<string> pic(Chart*c,const string&pre,bool&order,double&top){ vector<string> v; long box=0,lab=LONG_MAX,over=0; top=1e300; for(auto&x:c->obj){ if(x.first.compare(0,pre.size(),pre)!=0 || x.second.type==OBJ_ELLIPSE) continue; const Obj&o=x.second; v.push_back(canon(o)); if(o.type==OBJ_RECTANGLE_LABEL) box=o.seq; else if(o.type==OBJ_LABEL) lab=std::min(lab,o.seq); else if(o.type==OBJ_RECTANGLE) top=std::min(top,o.p[1]); else over=std::max(over,o.seq); } std::sort(v.begin(),v.end()); order= box==0 || (lab>box && over<box); return v; }
static string g_missing;
static bool pictureOk(Prog*p,string&why)
  {
   Chart*K=Z->K; World keep=W[0]; W[0]=World(); Chart*c=new Chart; c->id=99; c->period=K->period; c->w=K->w; c->h=K->h; c->bg=K->bg; W[0].charts.push_back(c); Prog*r=loadX(true,0,99,p->period,p->in); p_init(r); c->list.push_back(r); p_calc(r,true); ident(r);
   bool oa,ob; double ta,tb; vector<string> a=pic(c,r->pre,oa,ta),b=pic(K,p->pre,ob,tb); map<string,int> miss,extra; string e1,e2; size_t i=0,j=0; while(i<a.size() || j<b.size()){ int s= i>=a.size() ? 1 : j>=b.size() ? -1 : a[i].compare(b[j]); if(s==0){ i++; j++; continue; } if(s<0){ if(e1=="") e1=a[i]; miss[kindOf(a[i++])]++; } else { if(e2=="") e2=b[j]; extra[kindOf(b[j++])]++; } }
   p_deinit(r,1); dlclose(r->h); delete r; delete c; W[0]=keep; why=""; for(auto&x:miss) why+=" missing "+std::to_string(x.second)+" "+x.first+";"; for(auto&x:extra) why+=" too many "+std::to_string(x.second)+" "+x.first+";"; g_missing=e1+" <> "+e2; if(!ob) why+=" status box not in the right layer;"; if(tb<px*2) why+=" shade too low;"; return why=="";
  }
static string kinds(const string&w){ string o; bool num=false; for(size_t i=0;i<w.size();i++){ if(isdigit((unsigned char)w[i])) continue; o+=w[i]; } return o; }
//--- strict look at the chart
static map<string,string> look(void)
  {
   map<string,string> v; Chart*K=Z->K; bool any122=false,any123=false; for(Prog*p:K->list){ any122=any122 || p->o122; any123=any123 || !p->o122; }
   for(Prog*p:K->list) if(!p->o122){ string why; if(!pictureOk(p,why)) v["picture of a running copy: "+kinds(why)]=nm(p)+":"+why+" e.g. "+g_missing.substr(0,300); auto m=K->obj.find(p->pre+"mark"); if(m==K->obj.end()){ if(snapOf(p->pre).size()) v["mark of a running copy is missing"]=nm(p); } else if(m->second.type!=OBJ_ELLIPSE || m->second.iv[OBJPROP_TIMEFRAMES]!=0 || m->second.iv[OBJPROP_HIDDEN]!=1) v["mark of a running copy is not right"]=nm(p); }
   map<string,int> left; if(any123) for(auto&x:K->obj){ if(K->user.count(x.first)){ if(!sameObj(x.second,K->user[x.first])) v["object of the user changed"]=x.first; continue; } bool own=false; for(Prog*p:K->list) own=own || x.first.compare(0,p->pre.size(),p->pre)==0; if(own) continue; if(any122 && x.first.compare(0,6,"FGF12_")==0) continue; left[x.first.substr(0,x.first.find('_',7))]++; }
   for(auto&x:left) v[x.first.compare(0,7,"FGFset_")==0 ? "1.23 drawings of a vanished copy left" : "1.22 drawings of a vanished copy left"]=x.first+": "+std::to_string(x.second)+" objects, mark "+(K->obj.count(x.first+"_mark") ? "there" : "not there");
   for(auto&x:K->user){ auto i=K->obj.find(x.first); if(i==K->obj.end()) v["object of the user is gone"]=x.first; else if(!sameObj(i->second,x.second)) v["object of the user changed"]=x.first; } return v;
  }
static void act(bool viaQueue,std::function<void()> f){ if(isStalled(Z->K) && viaQueue) Z->K->q.push_back(f); else f(); }
static void doEvent(const Ev&e)
  {
   R.seed(e.seed); Chart*K=Z->K; bool vq=ri(0,1); string mid= e.in>=0 ? " (after "+std::to_string(e.in)+" more chart calls)" : ""; auto side=[&](const string&what,std::function<void()> f){ say(what+mid); if(e.in>=0) hooks.push_back({e.in,[=]{ say("     now: "+what); act(vq,f); }}); else act(vq,f); };
   switch(e.kind)
     {
      case E_LOAD: { if(Z->slots.size()>=3) break; Slot s; s.o122=false; for(auto&x:Z->slots) if(x.o122) s.o122=false; randomInputs(); s.in=inputs; s.p=fresh(s); initX(s.p); say(nm(s.p)+" loaded"); enlist(s.p); cbCalc(s.p,true); Z->slots.push_back(s); break; }
      case E_REMOVE: { if(Z->slots.empty()) break; int k=ri(0,(int)Z->slots.size()-1); Prog*p=Z->slots[k].p; Z->slots.erase(Z->slots.begin()+k); say("the user removes "+nm(p)); if(ri(0,1)){ unlist(p); finish(p,1); } else { p->unlIn=ri(0,60); later(3000,[p]{ if(!p->unl) finish(p,1); }); } break; }
      case E_TF: { int clicks=pick({1,1,1,2,3,4}); for(int c=0;c<clicks;c++){ K->period=pick(TFS); say("timeframe click: "+tfn(K->period)); int mode=ri(0,4); for(auto&s:Z->slots) replace(s,mode,c+1<clicks); now_ms+=ri(1,900); due(); } break; }
      case E_RESTART: { say("MetaTrader is closed and started again"); K->stallUntil=0; flush(K); hooks.clear(); vector<Prog*> r=Z->run; int cut=pick({1,1,100,1000}); for(Prog*p:r){ p->cutAt=cut; p_deinit(p,9); unlist(p); } Z->run.clear(); K->list.clear(); Z->tasks.clear(); dataReady=true; K->q.clear(); K->refuseUntil=0; K->refuseN=0; now_ms+=ri(2000,60000); Z->planned=now_ms; for(auto&s:Z->slots){ s.p=fresh(s); initX(s.p); enlist(s.p); cbCalc(s.p,true); } break; }
      case E_SAVE: side("template saved",[=]{ Snap s; for(auto&x:K->obj) if(isFgf(x.first) && !K->user.count(x.first)) s[x.first]=x.second; Z->saved.push_back(s); say("     it holds "+std::to_string(s.size())+" objects of the indicator"); }); break;
      case E_APPLY: { if(Z->saved.empty()) break; Snap s=Z->saved[ri(0,(int)Z->saved.size()-1)]; int v=ri(0,2); bool wipe=ri(0,1); say("template applied: "+std::to_string(s.size())+" objects of the indicator in it, order "+std::to_string(v)+(wipe ? ", other objects removed" : "")); auto place=[=]{ if(wipe){ K->obj.clear(); K->user.clear(); } for(auto&x:s) K->obj[x.first]=x.second; }; if(!isStalled(K)) flush(K);
          vector<Prog*> old; for(auto&x:Z->slots){ old.push_back(x.p); unlist(x.p); } if(v==0){ place(); for(auto p:old) if(!p->unl) finish(p,7); } if(v==1){ for(auto p:old) if(!p->unl) finish(p,7); place(); } if(v==2){ place(); for(auto p:old){ p->events=ri(0,1); int d=ri(0,5000); if(!p->unl) later(d,[=]{ finish(p,7); }); } }
          for(auto&x:Z->slots){ x.p=fresh(x); initX(x.p); enlist(x.p); cbCalc(x.p,true); say("  "+nm(x.p)+" comes with it"); } break; }
      case E_OLDSET: { bool o=ri(0,1); Snap src; if(Z->graves.size() && ri(0,1)) src=Z->graves[ri(0,(int)Z->graves.size()-1)]; else if(Z->slots.size()) src=snapOf(Z->slots[0].p->pre); if(src.size()<3) for(int i=0;i<20;i++) src["FGF12_1_0_"+std::to_string(i)+"_30"]=plainObj(OBJ_RECTANGLE); string id=std::to_string(++Z->oldId)+"55512"; Snap d; for(auto&x:src){ size_t q=x.first.find('_',7); string rest=x.first.substr(q+1); if(rest!="mark") d[(o ? "FGF12_" : "FGFset_")+id+"_"+rest]=x.second; } if(!o){ Obj m=plainObj(OBJ_ELLIPSE); m.text=""; m.iv[OBJPROP_TIMEFRAMES]=0; d["FGFset_"+id+"_mark"]=m; }
          side("an old set appears: "+string(o ? "FGF12_" : "FGFset_")+id+", "+std::to_string(d.size())+" objects",[=]{ for(auto&x:d) K->obj[x.first]=x.second; }); break; }
      case E_USER: { static const std::pair<const char*,int> U[]={{"My ellipse",OBJ_ELLIPSE},{"FGFset_mark",OBJ_ELLIPSE},{"FGFset__mark",OBJ_ELLIPSE},{"FGFset_77_marks",OBJ_ELLIPSE},{"FGFset_77_note",OBJ_TEXT},{"FGF12",OBJ_TEXT},{"FGF line",OBJ_TREND},{"xFGFset_5_mark",OBJ_ELLIPSE},{"FGF13_1_0_0_30",OBJ_RECTANGLE},{"Trend 1",OBJ_TREND},{"Ellipse 12345_mark",OBJ_ELLIPSE}}; int a=ri(0,10),b=ri(0,10); side(string("the user draws ")+U[a].first+", "+U[b].first,[=]{ for(int q:{a,b}) if(!K->obj.count(U[q].first)){ Obj o=plainObj(U[q].second); K->obj[U[q].first]=o; K->user[U[q].first]=o; } }); break; }
      case E_DELALL: side("everything is deleted",[=]{ K->obj.clear(); K->user.clear(); }); break;
      case E_DELTYPE: { int t=pick({(int)OBJ_LABEL,(int)OBJ_TREND,(int)OBJ_TREND,(int)OBJ_TEXT,(int)OBJ_ARROW_UP,(int)OBJ_RECTANGLE,(int)OBJ_RECTANGLE_LABEL,(int)OBJ_ELLIPSE}); side("all objects of type "+std::to_string(t)+" are deleted",[=]{ for(auto i=K->obj.begin();i!=K->obj.end();) if(i->second.type==t){ K->user.erase(i->first); i=K->obj.erase(i); } else ++i; }); break; }
      case E_DELMARK: side("the marks are deleted",[=]{ for(auto i=K->obj.begin();i!=K->obj.end();) if(!K->user.count(i->first) && i->second.type==OBJ_ELLIPSE) i=K->obj.erase(i); else ++i; }); break;
      case E_DELONE: { unsigned q=R(); side("one object is deleted",[=]{ if(K->obj.empty()) return; vector<string> v; for(auto&x:K->obj) v.push_back(x.first); std::sort(v.begin(),v.end()); string n=v[q%v.size()]; say("     "+n); K->obj.erase(n); K->user.erase(n); }); break; }
      case E_REFUSE: { bool byTime=ri(0,1); int k=pick({1,1,3,20,500}),ms=pick({200,3000,20000}); side(byTime ? "ObjectCreate is refused for "+std::to_string(ms)+" ms" : "the next "+std::to_string(k)+" ObjectCreate are refused",[=]{ if(byTime) K->refuseUntil=now_ms+ms; else K->refuseN=k; }); break; }
      case E_STALL: { int ms=pick({400,2000,3300,4500,5500,8000,20000,60000,300000}); say("the chart stands still for "+std::to_string(ms)+" ms"+mid); auto f=[=]{ if(e.in>=0) say("     now: standstill"); K->stallUntil=std::max(K->stallUntil,now_ms+ms); }; if(e.in>=0) hooks.push_back({e.in,f}); else f(); break; }
      case E_SIZE: { int a=ri(300,1900),b=ri(200,1000); bool ev=ri(0,2)>0 || getenv("EVA"); side("size "+std::to_string(a)+" x "+std::to_string(b)+(ev ? "" : ", no event"),[=]{ K->w=a; K->h=b; if(ev) later(0,[=]{ vector<Prog*> r=K->list; for(auto p:r) cbEvent(p); }); }); break; }
      case E_BACK: { int c=pick({0,0xFFFFFF,0x303030,0x552211}); bool ev=ri(0,2)>0 || getenv("EVA"); side("background "+std::to_string(c)+(ev ? "" : ", no event"),[=]{ K->bg=c; if(ev) later(0,[=]{ vector<Prog*> r=K->list; for(auto p:r) cbEvent(p); }); }); break; }
      case E_RECALC: { bool cut=ri(0,1); say(cut ? "the first candles of the history go away" : "the terminal calculates everything again"); if(cut) for(auto&x:sym){ auto&v=x.second.r; if(v.size()>200){ long t=sym[(int)PERIOD_H1].r[std::min<size_t>(sym[(int)PERIOD_H1].r.size()/10,200)].time; size_t k=0; while(k<v.size()-60 && v[k].time<t) k++; v.erase(v.begin(),v.begin()+k); } } vector<Prog*> r=Z->run; for(auto p:r) if(p->events) cbCalc(p,true); break; }
      case E_GAP: { int ms=pick({500,5000,20000}); say("other timeframes missing for "+std::to_string(ms)+" ms"); dataReady=false; vector<Prog*> r=Z->run; for(auto p:r) if(p->events) cbCalc(p,true); later(ms,[]{ dataReady=true; say("data are back"); }); break; }
      case E_INPUTS: { if(Z->slots.empty()) break; Slot&s=Z->slots[ri(0,(int)Z->slots.size()-1)]; Prog*p=s.p; if(p->unl || p->dead) break; say(nm(p)+" gets other inputs"); p_deinit(p,5); p->dead=false; randomInputs(); vector<std::pair<string,double>> base={{"fgfAllowBuy",1},{"fgfAllowSell",1},{"fgfShowBg",1},{"fgfShowLv",1},{"fgfSigMark",1},{"fgfShowTbl",1},{"fgfOn",1},{"fgsShow",0},{"fgfLvMode",0},{"fgfBurstAtr",0.5},{"fgfUseZones",1}}; for(auto&x:inputs) base.push_back(x); for(auto&x:base) p->input(x.first.c_str(),x.second); s.in=p->in=base; if(p_init(p)!=0) host_die("init"); ident(p); cbCalc(p,true); break; }
     }
  }
//--- one sequence; returns what is wrong at the end
static map<string,string> runSeq(const Cfg&c,bool talk=false)
  {
   Sim z; Z=&z; z.talk=talk; z.timers=c.timers; CH=true; g_us=0; now_ms=1e9; now_s=0; quote_s=0; g_seq=0; hooks.clear(); CR.seed(c.seed); W[0]=World(); W[1]=World(); dataReady=true; g_lateDelete=c.seed%2;
   g_unlisted=[](Prog*p){ unlist(p); }; g_removed=[](Chart*k,const string&n,Prog*by){ if(k->user.count(n)){ bad("object of the user deleted by the indicator",n+" by "+nm(by)); k->user.erase(n); return; } for(Prog*q:k->list) if(q!=by && n.compare(0,q->pre.size(),q->pre)==0){ bad(string("drawings of a running ")+(q->o122 ? "1.22" : "1.23")+" copy deleted by another copy",nm(by)+" deletes "+n+" of "+nm(q)); } };
   R.seed(c.seed); std::set<int> tf; for(int t:TFS) tf.insert(t); for(int t:{(int)PERIOD_H1,(int)PERIOD_H2,(int)PERIOD_H4}) tf.insert(t); seriesFor(tf); z.M=(size_t)ri(60000,(int)m1.size()-60000); double keep=now_ms; history(z.M-c.len,z.M); now_ms=keep; z.cPos=-1; z.pos=0; goTo(0); z.lastMs=z.planned=now_ms; z.speed=c.speed;
   Chart*K=z.K=new Chart; K->id=5000; K->period=c.tf; K->w=ri(300,1900); K->h=ri(200,1000); K->bg=pick({0,0,0xFFFFFF,0x202020}); W[1].charts.push_back(K);
   for(int i=0;i<c.copies;i++){ Slot s; s.o122=c.with122 && i==c.copies-1; R.seed(c.seed*31+i); if(c.plain) inputs.clear(); else randomInputs(); s.in=inputs; s.p=fresh(s); initX(s.p); enlist(s.p); cbCalc(s.p,true); z.slots.push_back(s); if(talk){ printf("   %s: chart %s, inputs",nm(s.p).c_str(),tfn(K->period).c_str()); for(auto&x:s.in) printf(" %s=%g",x.first.c_str(),x.second); printf(", %zu objects\n",snapOf(s.p->pre).size()); } step(ri(50,900)); }
   std::mt19937 tr(c.seed*7+1); auto dt=[&]{ return 100.0+tr()%800; }; double t0=now_ms; for(const Ev&e:c.ev){ while(now_ms-t0<e.at) step(dt()); doEvent(e); }
   //--- let everything come to an end, then calm
   { vector<Hook> h; h.swap(hooks); for(int i=0;i<4;i++) step(dt()); for(auto&x:h) x.f(); } while(!z.tasks.empty() || isStalled(K) || K->refuseUntil>now_ms) step(dt()); K->refuseN=0; for(int i=0;i<3;i++) step(dt()); z.speed=1; say("calm from here on"); double a=now_ms; while(now_ms-a<c.calm*500) step(dt()); map<Prog*,std::pair<long,long>> was; for(auto p:z.run) was[p]={p->nCreate,p->nTell}; long ticks=0; while(now_ms-a<c.calm*1000){ step(dt()); ticks++; }
   map<string,string> v=look(); for(auto p:z.run) if(was.count(p) && !p->o122){ long k=p->nCreate-was[p].first,m=p->nTell-was[p].second; if(k>90) v["creating again and again"]=nm(p)+": "+std::to_string(k)+" objects created in the second half of the calm phase"; else if(m>60*ticks) v["endless sending"]=nm(p)+": "+std::to_string(m)+" commands for "+std::to_string(ticks)+" prices"; }
   if(v.size() && c.more>0){ say("not right after the calm phase, "+std::to_string((int)c.more)+" s more"); a=now_ms; while(now_ms-a<c.more*600) step(dt()); was.clear(); for(auto p:z.run) was[p]={p->nCreate,p->nTell}; while(now_ms-a<c.more*1000) step(dt()); map<string,string> v2=look(); for(auto p:z.run) if(was.count(p) && !p->o122 && p->nCreate-was[p].first>150) v2["creating again and again"]=nm(p)+": "+std::to_string(p->nCreate-was[p].first)+" objects created in the last part of the longer calm phase"; map<string,string> o; for(auto&x:v) o[x.first+(v2.count(x.first) ? " (stays)" : " (late)")]= v2.count(x.first) ? v2[x.first] : x.second; v=o; }
   for(auto&x:z.viol) v[x.first]=x.second;
   //--- all removed: only the user's objects may stay
   { vector<Prog*> r=z.run; bool ok=false; for(auto p:K->list) ok=ok || !p->o122; ok=ok && v.empty(); z.viol.clear(); for(auto p:r) finish(p,1); flush(K); int k=0; string e; for(auto&x:K->obj) if(!K->user.count(x.first) && !(x.first.compare(0,6,"FGF12_")==0)){ k++; e=x.first; } if(ok && k) v["left after removing all copies"]=std::to_string(k)+" objects, e.g. "+e; }
   for(auto p:z.all){ dlclose(p->h); delete p; } delete K; CH=false; Z=nullptr; return v;
  }
static string cfgLine(const Cfg&c){ string s="seed="+std::to_string(c.seed)+" copies="+std::to_string(c.copies)+(c.with122 ? " (one of them 1.22)" : "")+" chart "+tfn(c.tf)+" speed x"+std::to_string((int)c.speed)+(c.timers ? "" : " no timer")+":"; for(auto&e:c.ev) s+=string(" ")+EN[e.kind]+(e.in>=0 ? "*" : ""); return s; }
static Cfg makeCfg(unsigned seed,const std::set<int>&off,const std::set<int>&only,int nEv)
  {
   std::mt19937 g(seed*2654435761u+17); auto r=[&](int a,int b){ return a+(int)(g()%(unsigned)(b-a+1)); }; Cfg c; c.seed=seed; c.copies=r(1,3); c.with122=c.copies>1 && r(0,3)==0; c.timers=r(0,5)>0; c.speed= r(0,2)==0 ? 30 : 1; c.len=(size_t)(r(0,3)==0 ? 55000 : r(0,1) ? 20000 : 4000); { const int T[8]={PERIOD_M5,PERIOD_M15,PERIOD_M15,PERIOD_M30,PERIOD_H1,PERIOD_H4,PERIOD_H8,PERIOD_D1}; c.tf=T[r(0,7)]; }
   int n=r(1,nEv); double t=0; for(int i=0;i<n;i++){ Ev e; do e.kind=r(0,E_N-1); while(off.count(e.kind) || (only.size() && !only.count(e.kind))); t+= r(0,2)==0 ? 0 : r(0,1) ? r(0,1500) : r(0,30000); e.at=t; e.in= r(0,1) ? -1 : r(0,1) ? r(0,60) : r(0,4000); e.seed=g(); c.ev.push_back(e); } return c;
  }
static Cfg shrink(Cfg c,const string&key)
  {
   auto fails=[&](const Cfg&d){ return runSeq(d).count(key)>0; }; for(bool again=true;again;){ again=false; for(size_t i=0;i<c.ev.size();i++){ Cfg d=c; d.ev.erase(d.ev.begin()+i); if(fails(d)){ c=d; again=true; i--; } } while(c.copies>1){ Cfg d=c; d.copies--; if(d.copies<2) d.with122=false; if(!fails(d)) break; c=d; again=true; } if(c.with122){ Cfg d=c; d.with122=false; if(fails(d)){ c=d; again=true; } } if(c.speed>1){ Cfg d=c; d.speed=1; if(fails(d)){ c=d; again=true; } } if(!c.plain){ Cfg d=c; d.plain=true; if(fails(d)){ c=d; again=true; } } for(auto&e:c.ev) if(e.in>=0){ Cfg d=c; d.ev[&e-&c.ev[0]].in=-1; if(fails(d)){ c=d; again=true; break; } } } return c;
  }
static int chaosMain(int argc,char**argv)
  {
   unsigned a=atoi(argv[4]),b=atoi(argv[5]); std::set<int> off,only; int nEv=8,secs=50,show=0; bool noShrink=false; double calm=90,more=600; for(int i=6;i<argc;i++){ string s=argv[i]; for(int k=0;k<E_N;k++){ if(s==string("-")+EN[k]) off.insert(k); if(s==string("+")+EN[k]) only.insert(k); } if(s.compare(0,2,"n=")==0) nEv=atoi(s.c_str()+2); if(s.compare(0,5,"secs=")==0) secs=atoi(s.c_str()+5); if(s=="show") show=1; if(s=="raw") noShrink=true; if(s.compare(0,5,"calm=")==0) calm=atof(s.c_str()+5); if(s.compare(0,5,"more=")==0) more=atof(s.c_str()+5); }
   map<string,vector<unsigned>> found; map<string,string> ex; time_t t0=time(nullptr); int n=0; long evs=0; map<int,long> used; for(unsigned s=a;s<b && time(nullptr)-t0<secs;s++){ Cfg c=makeCfg(s,off,only,nEv); c.calm=calm; c.more=more; if(getenv("ONE") && c.copies>1) continue; n++; evs+=c.ev.size(); for(auto&e:c.ev) used[e.kind]++; if(show){ printf("%s\n",cfgLine(c).c_str()); } auto v=runSeq(c,show); for(auto&x:v){ found[x.first].push_back(s); if(!ex.count(x.first)) ex[x.first]=x.second; } if(show) for(auto&x:v) printf("   RESULT %s: %s\n",x.first.c_str(),x.second.c_str()); }
   printf("%d sequences with %ld events in %ld s (events:",n,evs,(long)(time(nullptr)-t0)); for(auto&x:used) printf(" %s %ld",EN[x.first],x.second); printf(")\n"); if(found.empty()) printf("nothing wrong\n");
   for(auto&x:found){ printf("%5zu x %s\n        e.g. %s\n",x.second.size(),x.first.c_str(),ex[x.first].substr(0,420).c_str()); if(noShrink || show) continue; Cfg c=makeCfg(x.second[0],off,only,nEv); c.calm=calm; c.more=more; for(size_t q=1;q<x.second.size() && q<6;q++){ Cfg d=makeCfg(x.second[q],off,only,nEv); d.calm=calm; d.more=more; if(d.ev.size()<c.ev.size()) c=d; } c=shrink(c,x.first); printf("        smallest: %s\n",cfgLine(c).c_str()); auto v=runSeq(c,true); for(auto&y:v) printf("      -> %s: %s\n",y.first.c_str(),y.second.substr(0,500).c_str()); }
   return 0;
  }
