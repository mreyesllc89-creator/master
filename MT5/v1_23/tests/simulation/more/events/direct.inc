//--- single situations, 1.22 and 1.23 each alone, long history, default inputs unless said otherwise
struct Solo
  {
   Sim z; Chart*K; typedef vector<std::pair<string,double>> In;
   Solo(int tf,size_t M,size_t len,double speed){ Z=&z; CH=true; g_us=0; g_seq=0; now_ms=1e9; now_s=0; quote_s=0; hooks.clear(); CR.seed(1); W[0]=World(); W[1]=World(); dataReady=true; g_unlisted=[](Prog*p){ unlist(p); }; g_removed=[](Chart*k,const string&n,Prog*by){ for(Prog*q:k->list) if(q!=by && n.compare(0,q->pre.size(),q->pre)==0) bad("other copy",n); };
      std::set<int> t; for(int x:TFS) t.insert(x); for(int x:{(int)PERIOD_H1,(int)PERIOD_H2,(int)PERIOD_H4}) t.insert(x); seriesFor(t); z.M=M; double keep=now_ms; history(M>len ? M-len : 0,M); now_ms=keep; z.cPos=-1; goTo(0); z.lastMs=z.planned=now_ms; z.speed=speed; K=z.K=new Chart; K->id=5000; K->period=tf; W[1].charts.push_back(K); }
   Prog* add(bool o122,const In&in){ Slot s; s.o122=o122; s.in=in; s.p=fresh(s); initX(s.p); enlist(s.p); cbCalc(s.p,true); z.slots.push_back(s); return s.p; }
   void run(double sec,double dt=500){ double e=now_ms+sec*1000; while(now_ms<e) step(dt); }
   ~Solo(){ for(auto p:z.all){ dlclose(p->h); delete p; } delete K; CH=false; Z=nullptr; }
  };
static int directMain(const string&which)
  {
   auto on=[&](const char*x){ return which=="" || which==x; }; typedef Solo::In In; size_t M=250000;
   if(on("coverage")) for(int cas=0;cas<5;cas++)
     {
      In in[5]={{},{{"fgfBandAtr",0}},{{"fgfLast",1}},{{"fgfLast",2},{"fgfBars",3}},{{"fgfTf",(double)PERIOD_H4}}}; const char*nmx[5]={"default inputs","no band","permission 60 minutes","permission 3 candles","filter 4H"};
      Solo s(PERIOD_M15,M,cas==4 ? 60000 : 200000,0.2); Prog*p=s.add(false,in[cas]); s.run(30); std::set<string> asked; g_askedNames=&asked; s.run(4*3600,1000); g_askedNames=nullptr; map<string,std::pair<int,int>> k; int all=0,seen=0; for(auto&x:s.K->obj) if(x.second.type!=OBJ_ELLIPSE){ string kd=kindOf(canon(x.second)); k[kd].first++; all++; if(asked.count(x.first)){ k[kd].second++; seen++; } } printf("%-24s after 4 hours of looking once a second: %d of %d drawings were ever looked at:",nmx[cas],seen,all); for(auto&x:k) printf(" %s %d/%d,",x.first.c_str(),x.second.second,x.second.first); printf("\n");
     }
   if(on("line")) for(int cas=0;cas<3;cas++) for(int v=0;v<2;v++)
     {
      Solo s(PERIOD_M15,M,200000,1); Prog*p=s.add(v==0,cas==2 ? In{{"fgfBandAtr",0}} : In{}); s.run(30); int was=0,gone=0; string newest; datetime b=0; for(auto&x:s.K->obj) if(x.second.type==OBJ_TREND){ was++; if(x.second.iv[OBJPROP_WIDTH]==2 && x.second.t[0]>b){ b=x.second.t[0]; newest=x.first; } }
      if(cas==0){ s.K->obj.erase(newest); gone=1; } else for(auto i=s.K->obj.begin();i!=s.K->obj.end();) if(i->second.type==OBJ_TREND){ i=s.K->obj.erase(i); gone++; } else ++i; double t0=now_ms,back=-1; long c0=(long)now_s; while(now_ms-t0<6*3600*1000.0){ s.run(5,500); int n=0; for(auto&x:s.K->obj) if(x.second.type==OBJ_TREND) n++; if(n>=was-3 && (cas>0 || s.K->obj.count(newest) || n>=was)){ back=(now_ms-t0)/1000; break; } }
      printf("%s, %s: %d deleted, ",v==0 ? "1.22" : "1.23",cas==0 ? "the newest signal's level line deleted (default inputs)" : cas==1 ? "all trend lines deleted (default inputs)" : "all trend lines deleted, band 0",gone); if(back<0) printf("NOT back after 6 hours\n"); else printf("back after %.0f s\n",back);
     }
   if(on("template")) for(int cas=0;cas<4;cas++) for(double h:{0.5,2.0,24.0,72.0})
     {
      In in[4]={{},{{"fgfLast",1}},{{"fgfLast",2}},{{"fgfTf",(double)PERIOD_M30}}}; const char*nmx[4]={"default inputs","permission 60 minutes","permission 1 candle","filter 30 min"}; int left=0,open=0,tries=0; string ex; map<string,int> kd;
      for(int q=0;q<6;q++){ Solo s(PERIOD_M15,M+q*9000,200000,1); Prog*p=s.add(false,in[cas]); s.run(30); Snap t=snapOf(p->pre); string pre=p->pre; s.z.speed=h*3600/300; s.run(300,2000); s.z.speed=1; s.run(5); for(auto&x:t) s.K->obj[x.first]=x.second; unlist(p); finish(p,7); s.z.slots.clear(); s.add(false,in[cas]); s.run(90); Snap r=snapOf(pre); tries++; if(r.size()) open++; left+=(int)r.size(); for(auto&x:r) kd[kindOf(canon(x.second))]++; }
      printf("%s, template saved and used again %.1f hours later on the same chart, same copy still running: something stays behind in %d of %d cases, %d objects in all:",nmx[cas],h,open,tries,left); for(auto&x:kd) printf(" %d %s,",x.second,x.first.c_str()); printf("\n");
     }
   if(on("names")) for(int other=0;other<2;other++) for(int ms:{3500,4500,5900,8000})
     {
      int hit=0,n=0; double worst=0; for(int in=0;in<40;in++){ Solo s(PERIOD_M15,M,60000,1); Prog*o=s.add(other==1,{{"fgfTf",(double)PERIOD_H4}}); s.run(1); Prog*p=s.add(false,{}); s.run(3); size_t full=snapOf(o->pre).size(); hooks.push_back({in,[&]{ s.K->stallUntil=now_ms+ms; },true}); double t0=now_ms; bool h=false; double back=-1; while(now_ms-t0<3600*1000.0){ s.run(1); if(!h && s.z.viol.size()){ h=true; } if(h && snapOf(o->pre).size()+3>=full){ back=(now_ms-t0)/1000; break; } if(!h && now_ms-t0>60000) break; } n++; if(h){ hit++; worst=std::max(worst,back<0 ? 3600 : back); } }
      printf("1.23 beside a running %s copy, standstill of %d ms beginning at each of the next %d chart calls of 1.23: %d times the drawings of the other copy are deleted; complete again after at most %.0f s\n",other ? "1.22" : "1.23",ms,n,hit,worst);
     }
   return 0;
  }
