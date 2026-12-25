
static size_t iLive; static int kLive;
static void nextPrice(double ms){ double was=now_ms; feed((long)m1[iLive].t+kLive*14,part(m1[iLive],kLive)); now_ms=was+ms; if(++kLive>3){ kLive=0; iLive++; } }
static void begin(int tf,vector<std::pair<string,double>> in,size_t m,size_t len){ inputs=in; seriesFor(need(tf)); history(m>len ? m-len : 0,m); iLive=m; kLive=0; for(int k=0;k<2;k++){ w=&W[k]; W[k]=World(); } w=nullptr; }
static int count(Chart*c,int type=-1){ int k=0; for(auto&x:c->obj) if(type<0 || x.second.type==type) k++; return k; }
static string boxAt(Chart*c){ for(auto&x:c->obj) if(x.second.type==OBJ_RECTANGLE_LABEL) return "box at x="+std::to_string(x.second.iv[OBJPROP_XDISTANCE])+" y="+std::to_string(x.second.iv[OBJPROP_YDISTANCE]); return "no box"; }
static void state(Rig&r,const char*when){ printf("   %-62s original %4d objects, %s | copy %4d objects, %s\n",when,count(r.c[0]),boxAt(r.c[0]).c_str(),count(r.c[1]),boxAt(r.c[1]).c_str()); }

static void live(Rig&r,double sec,bool timers=true);
//--- picture of both charts equal?
static string eq(Rig&r,int bars=300){ Diff d; bool ok=compare(r,d,"x",bars); if(ok && !d.badOver) return "same picture"; string s= ok ? "same objects, other stacking over the box" : "DIFFERENT:"; if(!ok) for(auto&x:d.kinds) if(x.first.find("over the box")==string::npos) s+=" "+std::to_string(x.second.first)+" x "+x.first; return s; }
//--- the user clicks through timeframes; the old and the new instance overlap in every possible order
static void t_switch(int seed)
  {
   R.seed(seed); inputs={}; begin(PERIOD_M15,{},250000,120000); for(int t:{(int)PERIOD_M5,(int)PERIOD_M15,(int)PERIOD_M30,(int)PERIOD_H1,(int)PERIOD_H2,(int)PERIOD_H4,(int)PERIOD_H8,(int)PERIOD_D1}) sym[t].tf=t; { long q=quote_s; vector<int> k; for(auto&x:sym) k.push_back(x.first); std::set<int> all(k.begin(),k.end()); seriesFor(all); history(130000,250000); }
   Rig r; r.charts(PERIOD_M15); r.loadBoth(); int bad=0,left=0,badOrder=0,looks=0; map<string,int> why; std::set<long> prefixes;
   for(int s=0;s<60;s++)
     {
      int tf=pick({(int)PERIOD_M5,(int)PERIOD_M15,(int)PERIOD_M30,(int)PERIOD_H1,(int)PERIOD_H2,(int)PERIOD_H4,(int)PERIOD_H8,(int)PERIOD_D1}); int mode=ri(0,4); Prog*old[2]={r.p[0],r.p[1]}; r.tf=tf; now_ms+=ri(1,30);
      for(int k=0;k<2;k++)
        {
         r.c[k]->period=tf; r.p[k]=load(k,tf,r.c[k]->id);
         if(mode==0){ p_init(r.p[k]); r.detach(k,old[k]); r.attach(k,r.p[k]); p_deinit(old[k],3); p_calc(r.p[k],true); }                 // new loaded, old removed, new calculated (most common in the journal)
         if(mode==1){ p_init(r.p[k]); r.detach(k,old[k]); r.attach(k,r.p[k]); p_calc(r.p[k],true); p_deinit(old[k],3); }                 // new drawn before the old one is removed
         if(mode==2){ r.detach(k,old[k]); p_deinit(old[k],3); p_init(r.p[k]); r.attach(k,r.p[k]); p_calc(r.p[k],true); }                 // old one goes first
         if(mode==3){ p_init(r.p[k]); r.attach(k,r.p[k]); p_calc(r.p[k],true); p_calc(old[k]); r.detach(k,old[k]); p_deinit(old[k],3); }  // both on the chart for a moment
         if(mode==4){ p_init(r.p[k]); p_calc(r.p[k],true); r.detach(k,old[k]); r.attach(k,r.p[k]); p_calc(old[k]); p_deinit(old[k],3); }  // new one calculated before the chart knows it
         dlclose(old[k]->h);
        }
      live(r,1.5); looks++; string e=eq(r,1000000); if(e.find("DIFF")!=string::npos){ bad++; why[e.substr(0,160)+" (order "+std::to_string(mode)+")"]++; } else if(e!="same picture") badOrder++;
     }
   printf("   seed %d: %d timeframe changes in 5 orders of loading and removing: %d with a different picture\n",seed,looks,bad); for(auto&x:why) printf("      %d x %s\n",x.second,x.first.c_str());
   for(int k=0;k<2;k++) p_deinit(r.p[k],1); printf("      objects left after removal: original %d, copy %d\n",count(r.c[0]),count(r.c[1]));
  }
//--- what lies over the status box with default inputs, after each new signal
static void t_order(const char*nm,int tf,int ftf,size_t M,size_t len,int days,int posn)
  {
   begin(tf,{{"fgfTf",ftf},{"fgfTblPos",posn}},M,len); Rig r; r.charts(tf); r.loadBoth(); int id=r.p[0]->lastid(),n=0; long o[2][2]={{0,0},{0,0}}; int first=r.p[0]->signals();
   size_t e=std::min(m1.size()-1,M+(size_t)days*1380); double boxT[2]; 
   while(iLive<e)
     {
      nextPrice(2000); r.calc(); if(r.p[0]->lastid()!=id){ id=r.p[0]->lastid(); n++; }
     }
   vector<string> a; std::set<string> ov; double t; printf("   %-58s signals at loading %d, new signals since %d; now over the box:",nm,first,n);
   for(int k=0;k<2;k++){ picture(r.c[k],a,ov,t); int fresh=0; map<string,int> kinds; datetime recent=0; for(auto&x:ov){ size_t q=x.find("t0="); long tt=atol(x.c_str()+q+3); string kd=kindOf(x); kinds[kd]++; } printf("  %s",k ? "| copy:" : " original:"); if(ov.empty()) printf(" nothing"); for(auto&x:kinds) printf(" %d %s,",x.second,x.first.c_str()); }
   printf("\n");
   //--- the newest signal's own line: behind or over the box?
   for(int k=0;k<2;k++){ long box=0; for(auto&x:r.c[k]->obj) if(x.second.type==OBJ_RECTANGLE_LABEL) box=x.second.seq; datetime best=0; long sq=0; for(auto&x:r.c[k]->obj) if(x.second.type==OBJ_TREND && x.second.iv[OBJPROP_WIDTH]==2 && x.second.t[0]>best){ best=x.second.t[0]; sq=x.second.seq; } printf("      %s: the newest signal's line lies %s the status box\n",k ? "copy    " : "original",sq>box ? "OVER" : "behind"); }
  }
//--- both live on for some seconds: a price every 500 ms, a timer event every second (if timers work), until the original has redrawn everything at least once
static void live(Rig&r,double sec,bool timers){ double e=now_ms+sec*1000,nt=now_ms+1000; while(now_ms<e){ nextPrice(500); r.calc(); if(timers && now_ms>=nt){ r.timer(); nt+=1000; } } }
static void special(const string&which)
  {
   size_t M=250000; auto on=[&](const char*x){ return which=="" || which==x; };
   if(on("delete")) for(int cas=0;cas<6;cas++)
     {
      const char*nm[6]={"everything deleted, status box on, timer works","everything deleted, status box on, no timer events (as measured in this terminal)","everything deleted, status box off, timer works","only the labels deleted (OBJ_LABEL), box on, timer works","only the lines deleted (OBJ_TREND), box on, timer works","only the texts deleted (OBJ_TEXT), box on, timer works"};
      begin(PERIOD_M15,{{"fgfShowTbl",cas==2 ? 0 : 1}},M,200000); Rig r; r.charts(PERIOD_M15); r.loadBoth(); live(r,5); printf("%s\n",nm[cas]); state(r,"before"); r.erase(cas<3 ? -1 : cas==3 ? OBJ_LABEL : cas==4 ? OBJ_TREND : OBJ_TEXT); state(r,"deleted by the user or another program"); live(r,3,cas!=1); state(r,"3 seconds later"); live(r,1200,cas!=1); state(r,"20 minutes and several candles later"); live(r,7200,cas!=1); state(r,"2 hours later");
     }
   if(on("load"))
     {
      printf("first questions of a fresh instance stay without an answer (time-out), then the chart answers again\n");
      for(int at=0;at<6;at++){ begin(PERIOD_M15,{},M,200000); Rig r; r.charts(PERIOD_M15,1259,542,0xFFFFFF); for(int k=0;k<2;k++){ W[k].stallAt=at; W[k].stallCalls=3; } r.loadBoth(); char b[100]; snprintf(b,sizeof b,"questions %d to %d unanswered: right after loading",at+1,at+3); state(r,b); live(r,3); state(r,"3 seconds later"); Diff d; compare(r,d,"x"); live(r,1800); state(r,"30 minutes later, no chart event"); Diff e; compare(r,e,"x"); printf("      same picture after 3 s: %s, after 30 min: %s\n",d.badPic ? "NO" : "yes",e.badPic ? "NO" : "yes"); if(e.badPic) for(auto&x:e.kinds) if(x.first.find("over the box")==string::npos) printf("        %ld x %s %s\n",x.second.first,x.first.c_str(),x.second.second.substr(0,150).c_str()); r.chartEvent(); Diff f; compare(r,f,"x"); printf("      after the next chart event (scroll, resize): %s\n",f.badPic ? "NO" : "yes"); }
     }
   if(on("stall"))
     {
      printf("a running chart stands still for 295 s (no question is answered), prices go on\n");
      for(int k=0;k<2;k++)
        {
         begin(PERIOD_M15,{},M,200000); Rig r; r.charts(PERIOD_M15); r.loadBoth(); live(r,5); W[k].n.clear(); int was=count(r.c[k]); W[k].noReply=true; double e=now_ms+295000,nt=now_ms+1000; int prices=0,timers=0; while(now_ms<e){ nextPrice(500); p_calc(r.p[k]); prices++; if(now_ms>=nt){ p_timer(r.p[k]); timers++; nt=now_ms+1000; } }
         size_t q=r.c[k]->q.size(); long creates=W[k].n.async["ObjectCreate"]; printf("   %s: %d prices and %d timer events handled, %ld questions timed out, %zu commands waiting for the chart, %ld objects created again\n",k ? "copy    " : "original",prices,timers,W[k].timeouts,q,creates);
         W[k].noReply=false; { w=&W[k]; flush(r.c[k]); } printf("      objects before %d, after the queue is worked off %d\n",was,count(r.c[k])); live(r,3); printf("      3 s later %d\n",count(r.c[k]));
        }
     }
   if(on("first"))
     {
      printf("the chart stops answering in the middle of the first drawing (as after H1 -> H2) and does not come back\n");
      for(int k=0;k<2;k++){ begin(PERIOD_M15,{},M,200000); Rig r; r.charts(PERIOD_M15); r.p[k]=load(k,PERIOD_M15,r.c[k]->id); p_init(r.p[k]); r.attach(k,r.p[k]); W[k].stallAt=k ? 2 : 363; W[k].stallMs=1e12; double t0=now_ms; p_calc(r.p[k],true); printf("   %s: the first calculation ends after %.0f s (%.1f h), %ld time-outs\n",k ? "copy    " : "original",(now_ms-t0)/1000,(now_ms-t0)/3.6e6,W[k].timeouts); }
     }
   if(on("switch")) for(int q=1;q<=4;q++) t_switch(q);
   if(on("inputs"))
     {
      printf("same instance, inputs changed in the dialog (removed and initialised again)\n");
      begin(PERIOD_M15,{},M,120000); Rig r; r.charts(PERIOD_M15); r.loadBoth(); live(r,5); int bad=0,cnt=0; R.seed(5);
      for(int q=0;q<25;q++){ randomInputs(); for(auto&x:inputs) if(x.first=="fgfTf") x.second=pick({(int)PERIOD_H1,(int)PERIOD_H4,(int)PERIOD_H2}); for(int k=0;k<2;k++){ p_deinit(r.p[k],5); for(auto&x:inputs) r.p[k]->input(x.first.c_str(),x.second); if(p_init(r.p[k])!=0) host_die("init"); p_calc(r.p[k],true); } live(r,3); cnt++; string e=eq(r,1000000); if(e.find("DIFF")!=string::npos){ bad++; printf("      %s\n",e.c_str()); } }
      printf("   %d changes, %d with a different picture\n",cnt,bad);
     }
   if(on("gap"))
     {
      printf("other timeframes missing for a while (reconnect), the window is resized meanwhile\n");
      begin(PERIOD_M15,{},M,120000); Rig r; r.charts(PERIOD_M15); r.loadBoth(); live(r,5); state(r,"before"); dataReady=false; for(int q=0;q<3;q++){ for(int k=0;k<2;k++) p_calc(r.p[k],true); nextPrice(500); } state(r,"data missing"); r.resize(700,400); dataReady=true; live(r,5); state(r,"data back, window was resized to 700 x 400 in between"); live(r,1800); state(r,"30 minutes later"); 
     }
   if(on("order"))
     {
      t_order("M15, filter 1H (default), full year of history",PERIOD_M15,PERIOD_H1,250000,250000,5,0); t_order("M15, filter 4H, 3 months of history",PERIOD_M15,PERIOD_H4,250000,85000,10,0); t_order("H1, filter 1D, full history",PERIOD_H1,PERIOD_D1,250000,250000,20,0); t_order("M15, filter 1H, one week of history (new symbol)",PERIOD_M15,PERIOD_H1,250000,7000,3,0);
     }
   if(on("probe"))
     {
      printf("one single question of the timer check stays without an answer (chart busy), nothing was deleted\n");
      begin(PERIOD_M15,{},M,120000); Rig r; r.charts(PERIOD_M15); r.loadBoth(); live(r,5); now_ms+=100; { In a(r.p[1]); } W[1].n.clear(); W[1].stallAt=W[1].asked; W[1].stallCalls=1; 
      //--- the look-up is still cached, so the check itself meets the busy chart
      p_calc(r.p[1]); W[1].noReply=false; W[1].stallAt=-1; now_ms+=1000; p_calc(r.p[1]); W[1].n.clear(); W[1].stallAt=W[1].asked; W[1].stallCalls=1; now_ms+=100; p_timer(r.p[1]); printf("   copy: timer event sent %ld one-way commands, %ld objects created again\n",W[1].n.a(),W[1].n.async["ObjectCreate"]);
     }
   if(on("share")) for(int tf:{(int)PERIOD_M5,(int)PERIOD_M15,(int)PERIOD_H4})
     {
      begin(tf,{},200000,tf==PERIOD_M5 ? 120000 : 200000); Rig r; r.charts(tf); r.loadBoth(); int id=r.p[0]->lastid(),n=0; int over[2]={0,0},only[2]={0,0}; size_t e=iLive+(tf==PERIOD_M5 ? 20000 : 40000);
      while(iLive<e){ nextPrice(2000); r.calc(); if(r.p[0]->lastid()==id) continue; id=r.p[0]->lastid(); n++; bool v[2]; for(int k=0;k<2;k++){ long box=0,sq=0; datetime best=0; for(auto&x:r.c[k]->obj) if(x.second.type==OBJ_RECTANGLE_LABEL) box=x.second.seq; for(auto&x:r.c[k]->obj) if((x.second.type==OBJ_ARROW_UP || x.second.type==OBJ_ARROW_DOWN) && x.second.t[0]>best){ best=x.second.t[0]; sq=x.second.seq; } v[k]=sq>box; over[k]+=v[k]; } if(v[0]!=v[1]) only[v[1]]++; }
      printf("   chart %d min, default inputs: %d new signals; the newest arrow lies over the status box: original %d, copy %d; only original %d, only copy %d\n",PeriodSeconds((ENUM_TIMEFRAMES)tf)/60,n,over[0],over[1],only[0],only[1]);
     }
   if(on("negative"))
     {
      vector<Bar1> keep=m1; double sh=keep[M].c; auto top=[&](Chart*c){ double lo=1e300,hi=-1e300; int k=0; for(auto&x:c->obj) if(x.second.type==OBJ_RECTANGLE){ lo=std::min(lo,x.second.p[1]); hi=std::max(hi,x.second.p[1]); k++; } char b[120]; snprintf(b,sizeof b,"%d shades from 0 to %.0f..%.0f",k,lo,hi); return string(b); };
      for(int cas=0;cas<2;cas++){ m1=keep; for(auto&b:m1){ double d= cas==0 ? sh+500 : sh+15; b.o-=d; b.h-=d; b.l-=d; b.c-=d; } begin(PERIOD_M15,{},M,30000); Rig r; r.charts(PERIOD_M15); r.loadBoth(); live(r,600); printf("   price now %.2f: original %s | copy %s\n",px,top(r.c[0]).c_str(),top(r.c[1]).c_str()); }
      m1=keep;
     }
   if(on("unload"))
     {
      printf("the next click comes while the instance is still in its first drawing (it is unloaded: no answers any more, one-way commands still go through)\n");
      for(int k=0;k<2;k++) for(double part:{0.02,0.3,0.7,1.0})
        {
         begin(PERIOD_M15,{},M,200000); Rig r; r.charts(PERIOD_M15); r.p[k]=load(k,PERIOD_M15,r.c[k]->id); p_init(r.p[k]); r.attach(k,r.p[k]); long total= k==0 ? 15871 : 12407; W[k].unloadAt= part<1 ? (long)(total*part) : -1; p_calc(r.p[k],true); r.detach(k,r.p[k]); int drawn=count(r.c[k]); string b=boxAt(r.c[k]); p_deinit(r.p[k],3); W[k].unloading=false; W[k].unloadAt=-1; flush(r.c[k]);
         printf("   %s  unloaded after %3.0f %% of the drawing: %4d objects drawn, %s; left on the chart after OnDeinit: %d\n",k ? "copy    " : "original",part*100,drawn,b.c_str(),count(r.c[k]));
        }
     }
   if(on("late"))
     {
      printf("calculated first, put on the chart later (iCustom + ChartIndicatorAdd, template)\n");
      for(int cas=0;cas<3;cas++)
        {
         begin(PERIOD_M15,{},M,200000); Rig r; r.charts(PERIOD_M15); r.loadBoth(false); Diff d0; compare(r,d0,"x",1000000); now_ms+=50; for(int k=0;k<2;k++) r.attach(k,r.p[k]); double t0=now_ms; double first[2]={-1,-1}; 
         for(int s=0;s<100;s++){ if(cas==0){ nextPrice(100); r.calc(); } else now_ms+=100; if(cas==1 && s%10==9) r.timer(); if(cas==2 && s%10==4) r.chartEvent(); for(int k=0;k<2;k++) if(first[k]<0 && count(r.c[k])>0) first[k]=now_ms-t0; }
         printf("   %-88s first drawn after: original %.0f ms, copy %.0f ms (buffers equal without a chart: %s)\n",cas==0 ? "a price every 100 ms, no timer:" : cas==1 ? "market closed, timer works:" : "market closed, no timer events (as measured in this terminal), user scrolls every second:",first[0],first[1],d0.badBuf ? "NO" : "yes");
         if(cas==0){ for(int k=0;k<2;k++) r.detach(k,r.p[k]); double t1=now_ms; double gone[2]={-1,-1}; for(int s=0;s<100;s++){ nextPrice(100); r.calc(); for(int k=0;k<2;k++) if(gone[k]<0 && count(r.c[k])==0) gone[k]=now_ms-t1; } printf("   %-88s drawings gone after:  original %.0f ms, copy %.0f ms\n","taken off the chart while another program still uses it:",gone[0],gone[1]); }
        }
     }
  }
