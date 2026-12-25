static const size_t MM=250000,LL=20000; static int g_nq=30;
struct Stat { int n=0,never=0; double worst=0,sum=0; string ex; void add(double v,const string&w){ n++; if(v<0){ never++; if(ex=="") ex=w; } else { worst=std::max(worst,v); sum+=v; } } string s(){ char b[200]; snprintf(b,sizeof b,"%d cases, right again after %.1f s on average, %.0f s at most, never %d",n,n>never ? sum/(n-never) : 0.0,worst,never); return b+(ex=="" ? string() : " e.g. "+ex); } };
static string kindsAsked(double a,double b,int cb=-1){ map<string,int> m; int n=0; for(auto&x:askLog) if(x.t>=a && x.t<b && (cb<0 || x.cb==cb)){ m[x.fn]++; n++; } string s=std::to_string(n)+" ("; for(auto&x:m) s+=x.first+" "+std::to_string(x.second)+" "; return s+")"; }
//--- questions per minute: calm, and at a price
static void m_count()
  {
   for(int copies=1;copies<=3;copies++){ My s(PERIOD_M15,MM,LL); logAsk=true; double t0=now_ms; for(int i=0;i<copies;i++) s.make({{"fgfTblPos",(double)i}}); s.go(1800); printf("%d cop%s: first 10 s %s\n",copies,copies>1 ? "ies" : "y",kindsAsked(t0,t0+10000).c_str());
      for(int k:{1,2,5,10,20,29}) printf("   minute %2d: %s, of these at a price %s\n",k,kindsAsked(t0+k*60000,t0+(k+1)*60000).c_str(),kindsAsked(t0+k*60000,t0+(k+1)*60000,0).c_str()); printf("   30 min: %s; at a price after the first drawing %s\n",kindsAsked(t0,1e300).c_str(),kindsAsked(t0+1000,1e300,0).c_str()); }
   { My s(PERIOD_M15,MM,LL); Prog*p=s.make({}); s.go(20); logAsk=true; s.timers=false; double t0=now_ms; s.go(600); printf("no timer events for 10 min: %s\n",kindsAsked(t0,1e300).c_str()); s.timers=true; askLog.clear(); t0=now_ms; s.go(600); printf("timer events again, 10 min: at a price %s, in all %s\n",kindsAsked(t0,1e300,0).c_str(),kindsAsked(t0,1e300).c_str()); }
   { My s(PERIOD_M15,MM,LL); logAsk=true; double t0=now_ms; Prog*p=s.make({},false); s.go(1800); printf("copy on no chart (iCustom), 30 min: %s; first minute %s; minute 10 to 20 %s\n",kindsAsked(t0,1e300).c_str(),kindsAsked(t0,t0+60000).c_str(),kindsAsked(t0+600000,t0+1200000).c_str()); }
  }
//--- timer events: missing, late, all at once
static void m_timers()
  {
   const char*nm[4]={"missing","each 0 to 4 s late","held back, then all at once","missing, prices missing too"};
   for(int kind=0;kind<4;kind++) for(int what=0;what<4;what++)
     {
      const char*wn[4]={"size with event","background without event","everything deleted","nothing"}; Stat after,during; string cnt; int ask=0,most=0; for(unsigned q=0;q<25;q++)
        {
         Q.seed(1000*kind+100*what+q); My s(PERIOD_M15,MM+q*3000,LL,q); s.K->w=1000; Prog*p=s.make({{"fgfTblPos",(double)qi(0,7)}}); s.go(qi(3,40)+qi(0,900)/1000.0); double D=qi(10,60); double t0=now_ms; auto act=[&]{ if(what==0) s.size(qi(300,1900),qi(200,1000)); if(what==1) s.K->bg=qp({0xFFFFFF,0x303030,0x552211}); if(what==2) eraseAll(s.K); };
         logAsk=true; askLog.clear(); double at=t0+qi(1,(int)D-2)*1000; later(at-now_ms,act); double done=-1;
         if(kind==0){ s.timers=false; s.go(D); s.timers=true; } if(kind==3){ s.timers=false; s.prices=false; s.go(D); s.timers=true; s.prices=true; s.nextPrice=now_ms; }
         if(kind==1){ s.timers=false; double e=now_ms+D*1000; while(now_ms<e){ s.go(1+qi(0,4000)/1000.0); cbKind=1; cbTimer(p); } s.timers=true; }
         if(kind==2){ s.timers=false; s.go(D); for(int k=0;k<(int)D;k++){ cbKind=1; cbTimer(p); } s.timers=true; }
         int n=0; for(auto&x:askLog) n++; most=std::max(most,(int)(n*60/D)); p->nextTimer=now_ms; string w; double r=s.until(p,400,&w); after.add(r,"seed "+std::to_string(q)+w); if(s.z.viol.size()) printf("  VIOL %s\n",s.z.viol.begin()->first.c_str());
        }
      printf("timer events %s for 10 to 60 s, meanwhile %s: picture after the end: %s; at most %d questions per minute\n",nm[kind],wn[what],after.s().c_str(),most);
     }
  }
//--- prices missing, timers go on: how soon is the picture right without any price
static void m_noprice()
  {
   for(int what=0;what<5;what++)
     {
      const char*wn[5]={"size with event","background without event","everything deleted","one type deleted","one drawing deleted"}; Stat a; for(unsigned q=0;q<40;q++){ Q.seed(5000+100*what+q); My s(PERIOD_M15,MM+q*3000,LL,q); s.K->w=1000; Prog*p=s.make({{"fgfTblPos",(double)qi(0,7)}}); s.go(qi(8,60)+qi(0,900)/1000.0); s.prices=false; s.go(qi(0,30)); if(what==0) s.size(qi(300,1900),qi(200,1000)); if(what==1) s.K->bg=qp({0xFFFFFF,0x303030,0x552211}); if(what==2) eraseAll(s.K); vector<string> v; for(auto&x:s.K->obj) if(x.second.type!=OBJ_ELLIPSE) v.push_back(x.first); std::sort(v.begin(),v.end()); if(what==4) s.K->obj.erase(v[Q()%v.size()]); if(what==3){ int t=s.K->obj[v[Q()%v.size()]].type; for(auto&n:v) if(s.K->obj[n].type==t) s.K->obj.erase(n); }
         string w; a.add(s.until(p,700,&w),"seed "+std::to_string(q)+w); }
      printf("prices missing, %s: %s\n",wn[what],a.s().c_str());
     }
  }
//--- the size changed several times within a second, once more just after (or in the middle of) the timer's question; background without event at the same time
static void m_size()
  {
   for(int kind=0;kind<4;kind++)
     {
      const char*nm[4]={"1 to 8 sizes within a second, events at once","the same, events 0 to 1500 ms late","once more in the middle of the timer's questions (event after it)","background without event, 0 to 3 ms before or after one of the sizes"}; Stat a; int most=0; for(unsigned q=0;q<150;q++)
        {
         Q.seed(9000+1000*kind+q); My s(PERIOD_M15,MM+q*500,4000,q); s.K->w=1000; Prog*p=s.make({{"fgfTblPos",(double)qi(0,7)}}); s.go(qi(1,30)+qi(0,999)/1000.0); int n=qi(1,8); double last=0; for(int i=0;i<n;i++){ double at=qi(0,999); double lateBy= kind==1 ? qi(0,1500) : 0; later(at,[&s,lateBy]{ s.size(qi(300,1900),qi(200,1000),true,lateBy); }); last=std::max(last,at+lateBy); if(kind==3 && i==0) later(std::max(0.0,at+qi(-3,3)),[&s]{ s.K->bg=qp({0xFFFFFF,0x303030,0x552211}); }); }
         if(kind==2) later(qi(0,999),[&s,p]{ int in=qi(0,3); hooks.push_back({in,[&s]{ int a=qi(300,1900),b=qi(200,1000); s.K->w=a; s.K->h=b; if(qi(0,1)) s.K->bg=qp({0xFFFFFF,0x303030}); later(0,[&s]{ s.event(); }); }}); });
         s.go(last/1000+0.001); logAsk=true; askLog.clear(); while(!hooks.empty()) s.go(0.5); s.go(1.5); most=std::max(most,(int)askLog.size()); string w; a.add(s.until(p,400,&w),"seed "+std::to_string(q)+w);
        }
      printf("%s: 1.5 s after the last event: %s; at most %d questions in these 1.5 s\n",nm[kind],a.s().c_str(),most);
     }
  }
//--- one question (or several in a row) without an answer at every possible place
static void m_mute()
  {
   for(int only=0;only<2;only++) for(int row:{1,2,4}) for(int what=0;what<4;what++)
     {
      const char*wn[4]={"nothing else","size changed (event) just before it","copy taken off the chart just before (an EA still uses it)","background without event just before"}; Stat a; double worstAt=0,worst=-1; map<string,std::pair<int,double>> byFn; int more=0;
      for(int k=0;k<45;k++)
        {
         My s(PERIOD_M15,MM,4000,k); s.K->w=1000; int seen=0,failed=0; string fnF; int cbF=0; bool changed=false; double tF=0; Prog*p=nullptr; int extra=0; int lastCbN=0; static long cbNo=0;
         auto change=[&]{ changed=true; if(what==1){ s.K->w=700; s.K->h=400; if(p) later(0,[&s]{ s.event(); }); } if(what==2 && p) unlist(p); if(what==3) s.K->bg=0xFFFFFF; };
         failAsk=[&](const string&f,Prog*q){ if(!p) p=q; if(only && f!="ChartWindowFind") return false; int i=seen++; if(i==k){ change(); fnF=f; tF=now_ms; } if(i>=k && i<k+row){ failed++; return true; } return false; };
         p=s.make({{"fgfTblPos",0}}); double e=now_ms+700*1000.0; while(failed<row && now_ms<e) s.go(1); if(failed<row) continue; double t0=now_ms; string w; double r;
         if(what==2){ r=-1; while(now_ms-t0<700*1000.0){ int n=0; for(auto&x:s.K->obj) n+=!s.K->user.count(x.first); if(n==0){ r=(now_ms-t0)/1000; break; } s.go(1); } } else { s.go(0.5); r=s.until(p,700,&w); }
         a.add(r,"question "+std::to_string(k+1)+" ("+fnF+")"+w); auto&b=byFn[fnF]; b.first++; b.second=std::max(b.second,r<0 ? 9999 : r);
        }
      printf("%s without an answer, %d in a row, %s: %s |",only ? "ChartWindowFind" : "any question",row,wn[what],a.s().c_str()); for(auto&x:byFn) printf(" %s %d x, at most %.0f s;",x.first.c_str(),x.second.first,x.second.second); printf("\n");
     }
  }
//--- used by an expert advisor: put on a chart later
static void m_ea()
  {
   for(int where=0;where<2;where++) for(double after:{0.3,5.0,60.0,600.0}) for(int ev=0;ev<2;ev++)
     {
      Stat a,off,again; int left=0; for(unsigned q=0;q<20;q++)
        {
         Q.seed(q); My s(PERIOD_M15,MM+q*2000,4000,q); Chart*K1=s.K; Chart*T=K1; if(where) T=s.second(PERIOD_M15); Prog*p=s.make({{"fgfTblPos",(double)qi(0,7)}},false); s.go(after+qi(0,999)/1000.0); T->list.push_back(p); s.z.K=T; Chart*kk=s.K; s.K=T; if(ev) s.event(); string w; a.add(s.until(p,400,&w),w);
         s.go(qi(5,200)); T->list.clear(); double t0=now_ms,r=-1; while(now_ms-t0<400e3){ if(T->obj.empty()){ r=(now_ms-t0)/1000; break; } s.go(1); } off.add(r,"");
         s.go(qi(1,120)); T->list.push_back(p); if(ev) s.event(); again.add(s.until(p,400,&w),w); s.K=kk; s.z.K=kk;
        }
      printf("copy of an EA put on %s chart %.1f s after it was created%s: %s | taken off, drawings gone: %s | put back: %s\n",where ? "ANOTHER" : "its",after,ev ? ", with a chart event" : ", no event",a.s().c_str(),off.s().c_str(),again.s().c_str());
     }
  }
//--- two copies, one is taken off
static void m_two()
  {
   for(int kind=0;kind<3;kind++) for(int which=0;which<2;which++)
     {
      const char*nm[3]={"removed by the user (OnDeinit)","taken off the list only, an EA still uses it","unloaded in the middle of a drawing, OnDeinit 1 s later"}; Stat a,g; int leftAll=0; for(unsigned q=0;q<(unsigned)g_nq;q++)
        {
         Q.seed(q+100*kind+1000*which); My s(PERIOD_M15,MM+q*2000,4000,q); Prog*p[2]; p[0]=s.make({{"fgfTblPos",0}}); s.go(qi(0,20)); p[1]=s.make({{"fgfTblPos",5}}); s.K->user["mine"]=plainObj(OBJ_ELLIPSE); s.K->obj["mine"]=s.K->user["mine"]; s.go(qi(1,120)+qi(0,999)/1000.0); Prog*x=p[which],*y=p[1-which]; if(kind==0){ s.drop(x); finish(x,1); } if(kind==1) unlist(x); if(kind==2){ x->unlIn=qi(0,5); eraseAll(s.K); s.go(12); if(x->unl) s.drop(x); later(1000,[x]{ if(!x->dead) finish(x,1); }); s.go(1.1); s.drop(x); }
         double t0=now_ms,r=-1; while(now_ms-t0<900e3){ int n=(int)snapOf(x->pre).size(); if(n==0){ r=(now_ms-t0)/1000; break; } s.go(1); } g.add(r,"seed "+std::to_string(q)); string w; a.add(s.until(y,700,&w),"seed "+std::to_string(q)+w); if(!s.K->obj.count("mine")) printf("  user's object lost\n"); leftAll+=s.left(); for(auto&v:s.z.viol) printf("  VIOL %s: %s\n",v.first.c_str(),v.second.c_str());
        }
      printf("two copies, the %s is %s: its drawings gone: %s | the other one's picture: %s | objects of vanished copies left %d\n",which ? "second" : "first",nm[kind],g.s().c_str(),a.s().c_str(),leftAll);
     }
  }
//--- something deletes everything every P seconds for ten minutes, then stops
static void m_deleter()
  {
   for(double P:{1.0,3.0,15.0,60.0}) for(int copies=1;copies<=2;copies++)
     {
      Stat a; long cmd=0,cr=0,ask=0; int n=0; double shown=0,looks=0; for(unsigned q=0;q<8;q++)
        {
         Q.seed(q); My s(PERIOD_M15,MM+q*2000,LL,q); vector<Prog*> v; for(int i=0;i<copies;i++) v.push_back(s.make({{"fgfTblPos",(double)i}})); s.go(qi(10,80)+qi(0,999)/1000.0); size_t full=s.K->obj.size(); long c0=0,k0=0,a0=0; for(auto p:v){ c0+=p->nTell; k0+=p->nCreate; a0+=p->nAsk; } double e=now_ms+600e3; double nx=now_ms; while(now_ms<e){ eraseAll(s.K); nx+=P*1000; while(now_ms<nx){ s.go(std::min(1.0,(nx-now_ms)/1000+0.0005)); looks++; shown+=s.K->obj.size()+10>=full; } } for(auto p:v){ cmd+=p->nTell; cr+=p->nCreate; ask+=p->nAsk; } cmd-=c0; cr-=k0; ask-=a0; n+=copies; string w; double r=0; for(auto p:v) r=std::max(r,s.until(p,700,&w)); a.add(r,"seed "+std::to_string(q)+w);
        }
      printf("everything deleted every %.0f s for 10 min, %d cop%s: per copy %ld commands, %ld objects created, %ld questions; picture there %.0f%% of the time; after the end: %s\n",P,copies,copies>1 ? "ies" : "y",cmd/n,cr/n,ask/n,100*shown/looks,a.s().c_str());
     }
  }
//--- the question for the new size itself stays without an answer
static void m_sizemute()
  {
   for(int kind=0;kind<3;kind++) for(int n:{1,2,3}) for(int stall=0;stall<2;stall++)
     {
      const char*nm[3]={"size changed","background changed in the properties dialog (event)","size changed while the chart stands still for 3.5 s from the timer's question on"}; if(kind==2 && (n>1 || stall)) continue; if(stall && n>1) continue; Stat a; string h; for(unsigned q=0;q<30;q++)
        {
         Q.seed(q); My s(PERIOD_M15,MM+q*1500,4000,q); s.K->w=1000; Prog*p=s.make({{"fgfTblPos",0}}); s.go(qi(12,320)+qi(0,999)/1000.0); int c=0; bool done=false; string b0=boxAt(s.K); if(kind==1) s.K->bg=0xFFFFFF; else { s.K->w=700; s.K->h=400; } s.event(); 
         if(kind==2){ failAsk=[&](const string&f,Prog*){ if(f=="ChartGetInteger" && !done){ done=true; s.K->stallUntil=now_ms+3500; } return false; }; }
         else failAsk=[&](const string&f,Prog*){ if(f!="ChartGetInteger" || done) return false; if(++c==n){ done=true; return true; } return false; };
         s.go(1.2); string w; double r=s.until(p,900,&w); a.add(r,"seed "+std::to_string(q)+w); if(q==0) h="box before: "+b0+", window now "+std::to_string(s.K->w)+" wide, after "+std::to_string((int)r)+" s: "+boxAt(s.K);
        }
      printf("%s, the %d. question about it without an answer: %s | %s\n",nm[kind],n,a.s().c_str(),h.c_str());
     }
  }
//--- the chart stops answering for good from the k-th question on: how many more questions, how long is one handler busy
static void m_dead()
  {
   for(int sets:{0,1,6}) 
     {
      int worst=0,wk=0; string wfn; double block=0; double sum600=0; int cases=0; map<int,int> hist; string seq;
      for(int k=0;k<70;k++)
        {
         My s(PERIOD_M15,MM,4000,k); for(int i=0;i<sets;i++){ string id=std::to_string(800000+i)+"55512"; Obj m=plainObj(OBJ_ELLIPSE); m.text=""; m.iv[OBJPROP_TIMEFRAMES]=0; s.K->obj["FGFset_"+id+"_mark"]=m; for(int j=0;j<20;j++) s.K->obj["FGFset_"+id+"_0_"+std::to_string(j)+"_30"]=plainObj(OBJ_RECTANGLE); }
         int seen=0; double t0=-1; size_t i0=0; string fnF; failAsk=[&](const string&f,Prog*){ if(seen++==k){ t0=now_ms; i0=askLog.size()-1; fnF=f; s.K->stallUntil=1e18; } return false; };
         logAsk=true; Prog*p=s.make({}); double e=now_ms+400*1000.0; while(t0<0 && now_ms<e) s.go(1); if(t0<0) continue; cases++; s.go(5); int n=0; double last=t0,first=t0; string sq; for(size_t q=i0;q<askLog.size();q++){ auto&x=askLog[q]; if(x.t-last<3400){ n++; last=x.t; sq+=x.fn+" "; } } if(n>worst){ worst=n; wk=k; wfn=fnF; block=(last-t0+3157)/1000; seq=sq; } hist[n]++; s.go(600); int m=0; for(auto&x:askLog) m+=x.t>=t0 && x.t<t0+600e3; sum600+=m;
        }
      printf("%d old sets on the chart, dead for good from question 1..70 on: questions asked in a row without an answer (each about 3.2 s):",sets); for(auto&x:hist) printf(" %d in %d cases,",x.first,x.second); printf(" worst: question %d (%s): %d = about %.0f s [%s]; in the first 10 min %.0f questions on average\n",wk+1,wfn.c_str(),worst,block,seq.c_str(),sum600/cases);
     }
  }
static void m_chaos(int argc,char**argv)
  {
   unsigned a=atoi(argv[4]),b=atoi(argv[5]); std::set<int> off,only; int nEv=8,secs=50; bool sh=false; double calm=660,more=1500; for(int i=6;i<argc;i++){ string s=argv[i]; for(int k=0;k<E_N;k++){ if(s==string("-")+EN[k]) off.insert(k); if(s==string("+")+EN[k]) only.insert(k); } if(s.compare(0,2,"n=")==0) nEv=atoi(s.c_str()+2); if(s.compare(0,5,"secs=")==0) secs=atoi(s.c_str()+5); if(s=="shrink") sh=true; if(s.compare(0,5,"calm=")==0) calm=atof(s.c_str()+5); if(s.compare(0,5,"more=")==0) more=atof(s.c_str()+5); }
   time_t t0=time(nullptr); int n=0; map<string,int> k; for(unsigned s=a;s<b && time(nullptr)-t0<secs;s++){ Cfg c=makeCfg(s,off,only,nEv); c.calm=calm; c.more=more; n++; auto v=runSeq(c); for(auto&x:v){ printf("seed %u: %s: %s\n   %s\n",s,x.first.c_str(),x.second.substr(0,260).c_str(),cfgLine(c).c_str()); if(sh && k[x.first]++<1){ Cfg d=shrink(c,x.first); printf("        smallest: %s\n",cfgLine(d).c_str()); auto q=runSeq(d,true); for(auto&y:q) printf("      -> %s: %s\n",y.first.c_str(),y.second.substr(0,300).c_str()); } } }
   printf("%d sequences\n",n);
  }
//--- everything that changed, mixed at random; then: how long until the picture is right, does it stay right
struct MixEv { int kind; double at; int a,b; }; enum { M_TGAP,M_TLATE,M_TBUNCH,M_PGAP,M_SIZE,M_BACK,M_SIZEBACK,M_DELALL,M_DELTYPE,M_DELONE,M_FAIL,M_FAILN,M_STALL,M_REFUSE,M_OFF,M_ON,M_DATA,M_OLD,M_SPEED,M_N };
static const char*MN[M_N]={"timers missing","timers late","timers bunched","prices missing","size","background silently","size and background","all deleted","type deleted","one deleted","questions fail at random","next question(s) fail","standstill","create refused","off the chart","on the chart","data gap","old set","speed"};
static string mixText(const vector<MixEv>&v){ string s; for(auto&e:v){ char b[120]; snprintf(b,sizeof b," [%.1fs %s %d %d]",e.at,MN[e.kind],e.a,e.b); s+=b; } return s; }
static double mixRun(unsigned seed,int copies,const vector<MixEv>&ev,string&why,bool talk=false)
  {
   Q.seed(seed); My s(qp({(int)PERIOD_M15,(int)PERIOD_M5,(int)PERIOD_H1}),MM+(seed%40)*3000,8000,seed); s.z.talk=talk; s.K->w=1000; double pf=0,pfEnd=0; int failN=0; std::mt19937 fr(seed); vector<Prog*> v; for(int i=0;i<copies;i++) v.push_back(s.make({{"fgfTblPos",(double)(i*2)}})); s.K->user["mine"]=plainObj(OBJ_ELLIPSE); s.K->obj["mine"]=s.K->user["mine"];
   failAsk=[&](const string&f,Prog*){ if(failN>0){ failN--; return true; } if(pf>0 && now_ms<pfEnd && fr()%1000<pf*1000) return true; return false; };
   double t0=now_ms,tOn=0,pOn=0,lateUntil=0,end=0; bool bunch=false; int held=0; vector<bool> off(copies,false); vector<double> nt(copies);
   auto tick=[&](double sec){ double e=now_ms+sec*1000; while(now_ms<e){ s.go(std::min(0.25,(e-now_ms)/1000+0.0001)); if(!s.timers && now_ms>=tOn){ s.timers=true; for(auto p:v) p->nextTimer=now_ms+Q()%1000; if(bunch){ bunch=false; for(auto p:v) for(int k=0;k<20;k++){ cbKind=1; cbTimer(p); } } } if(s.timers && now_ms<lateUntil) for(auto p:v) p->nextTimer+=Q()%700; if(!s.prices && now_ms>=pOn){ s.prices=true; s.nextPrice=now_ms; } } };
   for(auto&e:ev){ while((now_ms-t0)/1000<e.at) tick(std::max(0.001,std::min(1.0,e.at-(now_ms-t0)/1000))); if(talk) say(string(MN[e.kind])+" "+std::to_string(e.a)+" "+std::to_string(e.b)); switch(e.kind){
      case M_TGAP: s.timers=false; tOn=std::max(tOn,now_ms+e.a*1000); break; case M_TLATE: lateUntil=now_ms+e.a*1000; break; case M_TBUNCH: s.timers=false; bunch=true; tOn=std::max(tOn,now_ms+e.a*1000); break; case M_PGAP: s.prices=false; pOn=std::max(pOn,now_ms+e.a*1000); break;
      case M_SIZE: s.size(300+e.a%1600,200+e.b%800,true,e.b%3 ? 0 : e.b%1500); break; case M_BACK: s.K->bg= e.a%2 ? 0xFFFFFF : 0x303030+e.b%16; break; case M_SIZEBACK: s.K->bg= e.a%2 ? 0xFFFFFF : 0x303030+e.b%16; s.size(300+e.a%1600,200+e.b%800); break;
      case M_DELALL: eraseAll(s.K); break; case M_DELTYPE: { flush(s.K); vector<int> t; for(auto&x:s.K->obj) if(!s.K->user.count(x.first)) t.push_back(x.second.type); if(t.size()){ std::sort(t.begin(),t.end()); int k=t[e.a%t.size()]; for(auto i=s.K->obj.begin();i!=s.K->obj.end();) if(i->second.type==k && !s.K->user.count(i->first)) i=s.K->obj.erase(i); else ++i; } break; }
      case M_DELONE: { flush(s.K); vector<string> t; for(auto&x:s.K->obj) if(!s.K->user.count(x.first)) t.push_back(x.first); if(t.size()){ std::sort(t.begin(),t.end()); s.K->obj.erase(t[e.a%t.size()]); } break; }
      case M_FAIL: pf=0.05+0.05*(e.b%8); pfEnd=now_ms+e.a*1000; break; case M_FAILN: failN=1+e.a%4; break; case M_STALL: s.K->stallUntil=now_ms+e.a*500; break; case M_REFUSE: s.K->refuseN=1+e.a*3; break;
      case M_OFF: { int k=e.a%copies; if(!off[k]){ off[k]=true; auto&l=s.K->list; l.erase(std::remove(l.begin(),l.end(),v[k]),l.end()); } break; } case M_ON: { int k=e.a%copies; if(off[k]){ off[k]=false; s.K->list.push_back(v[k]); if(e.b%2) s.event(); } break; }
      case M_DATA: dataReady=false; { vector<Prog*> r=v; for(auto p:r) cbCalc(p,true); } later(e.a*300,[]{ dataReady=true; }); break; case M_OLD: { string id=std::to_string(900000+e.a)+"55512"; Obj m=plainObj(OBJ_ELLIPSE); m.text=""; m.iv[OBJPROP_TIMEFRAMES]=0; s.K->obj["FGFset_"+id+"_mark"]=m; for(int j=0;j<20;j++) s.K->obj["FGFset_"+id+"_0_"+std::to_string(j)+"_30"]=plainObj(OBJ_RECTANGLE); break; }
      case M_SPEED: s.z.speed= e.a%2 ? 60 : 1; break; } }
   while(!s.timers || !s.prices || now_ms<lateUntil || (pf>0 && now_ms<pfEnd) || isStalled(s.K) || failN>0 || s.z.tasks.size()) tick(0.5); s.K->refuseN=0; s.z.speed=1; if(talk) say("quiet from here on");
   t0=now_ms; double worst=0; for(int k=0;k<copies;k++) if(!off[k]){ string w; double r=s.until(v[k],900,&w); if(r<0){ why="never: copy "+std::to_string(k+1)+w; return 9999; } if(r>=worst){ worst=r; } } for(int k=0;k<copies;k++) if(off[k]) while(snapOf(v[k]->pre).size()){ if(now_ms-t0>900e3){ why="drawings of a copy off the chart stay"; return 9999; } s.go(1); worst=std::max(worst,(now_ms-t0)/1000); } while(s.left()){ if(now_ms-t0>900e3){ why="old set stays"; return 9999; } s.go(1); worst=std::max(worst,(now_ms-t0)/1000); }
   for(int i=0;i<12;i++){ s.go(31); for(int k=0;k<copies;k++) if(!off[k]){ string w; if(!s.ok(v[k],&w)){ why="was right, then wrong again:"+w; return 8888; } } } if(!s.K->obj.count("mine") || !sameObj(s.K->obj["mine"],s.K->user["mine"])){ why="user's object"; return 7777; } if(s.z.viol.size()){ why=s.z.viol.begin()->first; return 7777; } why="late"; return worst;
  }
static void m_mix(int argc,char**argv)
  {
   unsigned a=atoi(argv[4]),b=atoi(argv[5]); int secs=50; double lim=160; std::set<int> off; int cop=0; for(int i=6;i<argc;i++){ string s=argv[i]; if(s.compare(0,5,"secs=")==0) secs=atoi(s.c_str()+5); if(s.compare(0,4,"lim=")==0) lim=atof(s.c_str()+4); if(s.compare(0,4,"off=")==0) off.insert(atoi(s.c_str()+4)); if(s.compare(0,4,"cop=")==0) cop=atoi(s.c_str()+4); } time_t t0=time(nullptr); int n=0,badN=0; map<int,int> h; double sum=0; map<string,int> seen;
   for(unsigned q=a;q<b && time(nullptr)-t0<secs;q++)
     {
      std::mt19937 g(q*7919u+13); auto r=[&](int x,int y){ return x+(int)(g()%(unsigned)(y-x+1)); }; int copies= cop ? cop : r(0,2)==0 ? 2 : 1; vector<MixEv> ev; int m=r(1,9); double t=r(0,30); for(int i=0;i<m;i++){ MixEv e; do e.kind=r(0,M_N-1); while(off.count(e.kind) || (copies>1 && (e.kind==M_DELTYPE || e.kind==M_DELONE)) || (e.kind==M_REFUSE && r(0,1))); t+= r(0,3)==0 ? 0 : r(0,1) ? r(0,1500)/1000.0 : r(0,40000)/1000.0; e.at=t; e.a=r(1,60); e.b=r(0,3000); if(e.kind==M_SIZE || e.kind==M_SIZEBACK || e.kind==M_DELONE || e.kind==M_DELTYPE) e.a=r(0,5000); ev.push_back(e); }
      string why; double x=mixRun(q,copies,ev,why); n++; sum+=x; h[x<=2 ? 2 : x<=12 ? 12 : x<=25 ? 25 : x<=60 ? 60 : x<=160 ? 160 : x<=330 ? 330 : 9999]++; if(x<=lim) continue; badN++; bool again=true; while(again){ again=false; for(size_t i=0;i<ev.size();i++){ auto d=ev; d.erase(d.begin()+i); string w2; double y=mixRun(q,copies,d,w2); if(y>lim){ ev=d; why=w2; x=y; again=true; i--; } } if(copies>1){ string w2; double y=mixRun(q,1,ev,w2); if(y>lim){ copies=1; why=w2; x=y; again=true; } } } printf("seed %u, %d cop., %.0f s, %s:%s\n",q,copies,x,why.substr(0,330).c_str(),mixText(ev).c_str());
     }
   printf("%d mixtures, %d over the limit of %.0f s; seconds until right:",n,badN,lim); for(auto&x:h) printf(" up to %d: %d,",x.first,x.second); printf("\n");
  }
//--- another chart is dead for good; the copy is taken off its own (healthy) chart, an EA still uses it
static void m_deadother()
  {
   for(int dead=0;dead<2;dead++){ Stat a; double blocked=0; int asked=0; for(unsigned q=0;q<10;q++){ Q.seed(q); My s(PERIOD_M15,MM+q*2000,4000,q); Chart*c2=s.second(PERIOD_H1); if(dead) c2->stallUntil=1e18; Prog*p=s.make({}); s.go(qi(10,90)); unlist(p); logAsk=true; askLog.clear(); double t0=now_ms,r=-1; long to=W[1].timeouts; while(now_ms-t0<3600e3){ if(s.K->obj.empty()){ r=(now_ms-t0)/1000; break; } s.go(1); } a.add(r,"after an hour still "+std::to_string(s.K->obj.size())+" drawings on the chart it left"); blocked+=(W[1].timeouts-to)*3.1; } printf("copy taken off its chart, another chart is %s: drawings gone: %s; waited %.0f s in that hour for the dead chart\n",dead ? "dead for good (4102)" : "healthy",a.s().c_str(),blocked/10); }
  }
//--- nothing happens, no price: a damage check must never find anything
static void m_false()
  {
   long tot=0,ch=0; int bad_=0; for(unsigned q=0;q<60;q++){ R.seed(q+4000); randomInputs(); InV in=inputs; Q.seed(q); My s(qp({(int)PERIOD_M5,(int)PERIOD_M15,(int)PERIOD_M30,(int)PERIOD_H1,(int)PERIOD_H4,(int)PERIOD_D1}),MM+q*1500,LL,q); s.K->bg=qp({0,0xFFFFFF,0x303030}); Prog*p=s.make(in); s.go(20); s.prices=false; s.go(2); long c=p->nCreate,t=p->nTell; logAsk=true; askLog.clear(); s.go(3*3600); ch+=askLog.size(); if(p->nCreate!=c || p->nTell!=t){ bad_++; printf("   seed %u: %ld commands without any reason\n",q,p->nTell-t); } string w; if(!s.ok(p,&w)) printf("   seed %u: picture%s\n",q,w.c_str()); }
   printf("60 random set-ups, 3 hours without a price: false damage in %d, %ld questions in all\n",bad_,ch);
  }
//--- the chart lists the copy only some seconds after it was loaded
static void m_latelist()
  {
   for(int pr=0;pr<2;pr++) for(double d:{1.0,4.0,8.0,12.0,16.0,22.0,30.0}){ Stat a; for(unsigned q=0;q<15;q++){ Q.seed(q); My s(PERIOD_M15,MM+q*2000,4000,q); s.prices=pr; Prog*p=s.make({},false); s.go(d+qi(0,900)/1000.0); enlist(p); string w; a.add(s.until(p,300,&w),w); } printf("%s, chart lists the copy %.0f s after loading: picture %s\n",pr ? "prices" : "no prices",d,a.s().c_str()); }
  }
//--- one entry of the chart's indicator list answers with an error every time (4116, not a time-out)
static void m_badname()
  {
   My s(PERIOD_M15,MM,4000); logAsk=true; Prog*p=s.make({}); s.K->list.push_back(p); g_badName=1; double t0=now_ms; s.go(1800); printf("a name in the list that always gives an error: minute 10: %s; 30 min: %s\n",kindsAsked(t0+600e3,t0+660e3).c_str(),kindsAsked(t0,1e300).c_str()); g_badName=-1; s.K->list.pop_back();
  }
//--- loaded while the chart has no size (minimised), later shown; and minimised while running
static void m_min()
  {
   { My s(PERIOD_M15,MM,4000); s.K->w=0; s.K->h=0; logAsk=true; Prog*p=s.make({{"fgfTblPos",0}}); double t0=now_ms; s.go(600); printf("loaded on a chart of size 0: minute 5: %s\n",kindsAsked(t0+300e3,t0+360e3).c_str()); s.size(900,500); s.go(1.2); string w; printf("   shown: right again after %.0f s\n",s.until(p,400,&w)); }
   { My s(PERIOD_M15,MM,4000); Prog*p=s.make({{"fgfTblPos",0}}); s.go(30); s.size(0,0); logAsk=true; double t0=now_ms; s.go(600); printf("minimised while running: minute 5: %s\n",kindsAsked(t0+300e3,t0+360e3).c_str()); s.size(900,500); s.go(1.2); string w; printf("   shown: right again after %.0f s\n",s.until(p,400,&w)); }
  }
static void mine(int argc,char**argv)
  {
   string t=argc>3 ? argv[3] : ""; time_t t0=time(nullptr); auto on=[&](const char*x){ return t==x; }; if(argc>4) g_nq=atoi(argv[4]);
   if(on("count")) m_count(); if(on("timers")) m_timers(); if(on("noprice")) m_noprice(); if(on("size")) m_size(); if(on("mute")) m_mute(); if(on("sizemute")) m_sizemute(); if(on("dead")) m_dead(); if(on("chaos")) m_chaos(argc,argv); if(on("mix")) m_mix(argc,argv); if(on("deadother")) m_deadother(); if(on("false")) m_false(); if(on("latelist")) m_latelist(); if(on("badname")) m_badname(); if(on("min")) m_min(); if(on("ea")) m_ea(); if(on("two")) m_two(); if(on("deleter")) m_deleter();
   printf("(%ld s)\n",(long)(time(nullptr)-t0));
  }
