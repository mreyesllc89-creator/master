//--- targeted scenarios, one per suspicion
static void targeted(const string&which)
  {
   auto on=[&](const char*x){ return which=="" || which==x; }; size_t M=250000;
   if(on("names")) for(int other=1;other>=0;other--)
     {
      //--- T1: one single question for the name of ANOTHER running copy is not answered in time, the ones before and after are
      printf("T1: two copies on one chart (1.23 and %s). In a sweep of the first copy one single question of the look times out, all others are answered\n",other ? "1.23" : "1.22"); int lost=0;
      for(int q=0;q<12;q++)
        {
         fresh(M,120000); Chart*c=mkChart(PERIOD_M15); vector<L*> v; L*a=mk(1,PERIOD_M15,c,{}); doInit(a); L*b=mk(other,PERIOD_M15,c,{{"fgfTf",(double)PERIOD_H4},{"fgfTblPos",3}}); doInit(b); attach(b,c); attach(a,c); v={a,b}; doCalc(b,true); doCalc(a,true); run(v,2.6); if(q==0) printf("   before: %s\n",sets(c).c_str());
         string sb=(other?"FGFset_":"FGF12_")+b->id; now_ms+=950; V().n.clear(); V().stallAt=V().asked+q; V().stallCalls=1; int n0=nset(c,sb); long as=V().asked; doTimer(a); V().noReply=false; V().stallAt=-1; int n1=nset(c,sb);
         if(n1<n0){ lost++; printf("   question %d of the look timed out: drawings of the running copy next to it: %d -> %d objects\n",q+1,n0,n1); double done=0; for(double s:{1.0,2.0,30.0,600.0,1800.0,5400.0}){ run(v,s-done); done=s; string d=cmpPic(refPic(other,PERIOD_M15,c,b->in),pic(c,sb)); printf("      %6.0f s later: %4d objects; %s\n",s,nset(c,sb),d==""?"picture complete":d.substr(0,110).c_str()); } }
         for(auto l:v){ detach(l); doDeinit(l,1); } if(c->obj.size()) printf("   left after removing both: %s\n",sets(c).c_str());
        }
      printf("   %d of 12 positions led to a loss\n",lost);
     }
   if(on("tpl"))
     {
      //--- T2: template saved with the drawings, prices go on, template applied to the SAME chart while the same copy still runs
      for(int cas=0;cas<4;cas++) for(int order=0;order<3;order++)
        {
         fresh(M,120000); Chart*c=mkChart(PERIOD_M15); vector<L*> v; Ins in; const char*nm="default inputs"; double wait=7200;
         if(cas==1){ wait=86400; nm="default inputs"; } if(cas==2){ in={{"fgfLast",1},{"fgfMinutes",60}}; nm="permission lasts 60 minutes"; } if(cas==3){ in={{"fgfLast",2},{"fgfBars",1},{"fgfCheck",2}}; nm="permission lasts 1 candle"; }
         L*a=mk(1,PERIOD_M15,c,in); doInit(a); attach(a,c); doCalc(a,true); v={a}; run(v,60);
         //--- for the cases with an end: wait until a permission is open, so the zone names are in the template
         if(cas>=2){ double e=now_ms+86400e3*4; auto open=[&]{ for(auto&x:c->obj) if(x.second.text.find("BUY ZONE")==0 && x.second.type==OBJ_TEXT) return true; return false; }; while(now_ms<e && !open()) { tickAll(v,14000); } }
         auto saved=c->obj; string sa="FGFset_"+a->id; for(double t=0;t<wait;t+=14) tickAll(v,14000);
         //--- applied: list emptied, objects replaced, old copy told to unload, new copy loaded
         L*n=mk(1,PERIOD_M15,c,in);
         if(order==0){ detach(a); doDeinit(a,7); c->obj=saved; doInit(n); attach(n,c); doCalc(n,true); }                // old copy has cleaned up before the template's objects are put on the chart
         if(order==1){ detach(a); c->obj=saved; doDeinit(a,7); doInit(n); attach(n,c); doCalc(n,true); }                // the template's objects are on the chart when the old copy's OnDeinit runs, then the new copy starts
         if(order==2){ detach(a); c->obj=saved; doInit(n); attach(n,c); doCalc(n,true); doDeinit(a,7); }                // the new copy sweeps first
         vector<L*> w2={n}; run(w2,130); int left=nset(c,sa); printf("T2: %-28s template %5.1f h old, order %d: old set left after 130 s: %d object(s)%s\n",nm,wait/3600,order,left,left?(c->obj.count(sa+"_mark")?" with mark":" WITHOUT mark"):""); int k=0; if(left && order==1) for(auto&x:c->obj) if(ourName(x.first,sa) && k++<6) printf("        %s  %s\n",x.first.c_str(),canonL(x.second).substr(0,60).c_str()); if(left && order==1) for(auto&x:c->obj) if(ourName(x.first,sa) && x.second.text!="") printf("        text \"%s\" at %s, price %.2f\n",x.second.text.c_str(),TimeToString(x.second.t[0]).c_str(),x.second.p[0]);
         detach(n); doDeinit(n,1); if(left) printf("        and after the indicator is removed: %s\n",sets(c).c_str());
        }
     }
  
   if(on("tpl22")) for(int kind=0;kind<2;kind++) for(int cas=0;cas<2;cas++)
     {
      //--- the same as T2 order 1 for 1.22 and for 1.23, without any second copy: what does the old copy itself leave of the template's drawings?
      fresh(M,120000); Chart*c=mkChart(PERIOD_M15); vector<L*> v; Ins in; if(cas==1) in={{"fgfLast",1},{"fgfMinutes",60}}; L*a=mk(kind,PERIOD_M15,c,in); doInit(a); attach(a,c); doCalc(a,true); v={a}; run(v,60);
      if(cas==1){ auto open=[&]{ for(auto&x:c->obj) if(x.second.text.find("BUY ZONE")==0 && x.second.type==OBJ_TEXT) return true; return false; }; for(int q=0;q<30000 && !open();q++) tickAll(v,14000); }
      auto saved=c->obj; for(double x=0;x<(cas?7200:86400);x+=14) tickAll(v,14000); detach(a); c->obj=saved; doDeinit(a,7);
      printf("T2b: %s, %s, template %d h old: the old copy's own OnDeinit leaves %d object(s) of the template\n",kind?"1.23":"1.22",cas?"permission lasts 60 minutes":"default inputs",cas?2:24,(int)c->obj.size());
     }
   if(on("unl"))
     {
      //--- T8: unloaded at a random call of any handler; what an unloaded copy gets back (error, time) is varied; is anything left, how long does it take?
      int left=0,n=0; double worst=0; R.seed(11); map<string,int> why; int errs[4]={4102,0,4101,4022};
      for(int q=0;q<160;q++)
        {
         fresh(M-ri(0,60000),60000); g_unErr=errs[q%4]; g_unWait= q%3==0 ? 3157 : 0; Chart*c=mkChart(PERIOD_M15); Chart*c2=mkChart(PERIOD_H1); L*a=mk(1,PERIOD_M15,c,{}); vector<L*> v={a}; doInit(a); int where=ri(0,3);
         if(where>0){ attach(a,c); doCalc(a,true); run(v,ri(1,40)); }
         g_hook=[&]{ detach(a); unloadNow(a); }; g_hookAt=g_ops+ri(1,where==0 ? 13000 : 25); if(where==0){ attach(a,c); doCalc(a,true); } else if(where==1){ now_ms+=950; doTimer(a); } else { now_ms+=950; run(v,3); }
         g_hook=nullptr; g_hookAt=-1; if(!a->unl){ detach(a); } double t=now_ms; doDeinit(a,3); worst=std::max(worst,now_ms-t); n++; if(c->obj.size()){ left++; why[sets(c)]++; }
        }
      printf("T8: %d unloads in the middle of a handler: %d with drawings left; longest OnDeinit %.0f ms\n",n,left,worst); for(auto&x:why) printf("     %d x %s\n",x.second,x.first.c_str());
     }
   if(on("close"))
     {
      //--- T7: the chart is closed at a random call while the copy draws; the copy lives on (an expert advisor uses it too); then the EA shows it on another chart
      int bad=0,n=0; double worst=0; long most=0; R.seed(12);
      for(int q=0;q<60;q++)
        {
         fresh(M-ri(0,60000),60000); Chart*c=mkChart(PERIOD_M15); Chart*c2=mkChart(PERIOD_H1); L*a=mk(1,PERIOD_M15,c,{}); vector<L*> v={a}; doInit(a); attach(a,c); if(q%2){ doCalc(a,true); run(v,20); }
         g_hook=[&]{ c->alive=false; detach(a); }; g_hookAt=g_ops+ri(1,q%2 ? 20 : 13000); V().n.clear(); double t=now_ms; if(q%2) run(v,3); else doCalc(a,true); if(c->alive){ c->alive=false; detach(a); } g_hook=nullptr; g_hookAt=-1;
         V().n.clear(); run(v,10); long cmds=V().n.a(); most=std::max(most,cmds); attach(a,c2); run(v,40); string d=cmpPic(refPic(1,PERIOD_M15,c2,a->in),pic(c2,"FGFset_"+a->id)); if(d!=""){ bad++; printf("     %s\n",d.substr(0,150).c_str()); } worst=std::max(worst,a->worst); detach(a); run(v,30); if(c2->obj.size()){ bad++; printf("     left on the second chart: %s\n",sets(c2).c_str()); } n++; doDeinit(a,1);
        }
      printf("T7: chart closed at a random call, %d runs: %d bad; most one-way commands in the 10 s after closing %ld; longest handler %.0f ms\n",n,bad,most,worst);
     }
   if(on("ea"))
     {
      //--- T5: used through iCustom only, or shown on a chart, while the charts do not answer for 5 minutes: how long is the program held up?
      for(int kind=0;kind<2;kind++) for(int shown=0;shown<2;shown++) for(int charts:{1,5})
        {
         fresh(M,60000); vector<Chart*> cs; for(int q=0;q<charts;q++) cs.push_back(mkChart(PERIOD_M15)); L*a=mk(kind,PERIOD_M15,cs[0],{}); vector<L*> v={a}; doInit(a); if(shown) attach(a,cs[charts-1]); doCalc(a,true); run(v,15); for(auto c:cs) c->mute=true;
         double e=now_ms+300000,held=0,wt=0; int prices=0; while(now_ms<e){ double b=now_ms; nextPrice(500); b=now_ms; doCalc(a); if(now_ms>=a->nt){ doTimer(a); a->nt=now_ms+1000; } held+=now_ms-b; wt=std::max(wt,now_ms-b); prices++; }
         for(auto c:cs) c->mute=false; { w=&V(); for(auto c:cs) flush(c); w=nullptr; } double t0=now_ms; run(v,40); string d= shown ? cmpPic(refPic(kind,PERIOD_M15,cs[charts-1],a->in),pic(cs[charts-1],(kind?"FGFset_":"FGF12_")+a->id)) : (cs[0]->obj.size()?"objects drawn":""); printf("T5: %s %-26s %d chart(s) silent for 300 s: %3d prices handled, held up %3.0f %% of the time, longest single hold-up %.1f s; 40 s after the silence: %s\n",kind?"1.23":"1.22",shown?"shown on a chart,":"through iCustom only,",charts,prices,held/3000,wt/1000,d==""?"right":d.substr(0,100).c_str()); doDeinit(a,1);
        }
     }
   if(on("ell"))
     {
      //--- T6: many ellipses of other programs on the chart
      for(int E:{0,100,1000,5000})
        {
         fresh(M,60000); Chart*c=mkChart(PERIOD_M15); for(int q=0;q<E;q++){ Obj o; o.type=OBJ_ELLIPSE; o.seq=++g_seq; for(auto&x:o.iv) x=-1; o.t[0]=o.t[1]=1; o.p[0]=o.p[1]=1; c->obj["other "+std::to_string(q)]=o; } L*a=mk(1,PERIOD_M15,c,{}); vector<L*> v={a}; doInit(a); attach(a,c); doCalc(a,true); V().n.clear(); run(v,60); long q1=V().n.s(); V().n.clear(); run(v,600); long q2=V().n.s();
         printf("T6: %5d ellipses of others: %7ld questions in the first minute (%.0f s of waiting at 1.5 ms), then %.0f a minute (%.1f s); others left untouched: %s\n",E,q1,q1*0.0015,q2/10.0,q2/10.0*0.0015,(int)c->obj.size()-nset(c,"FGFset_"+a->id)==E?"yes":"NO"); doDeinit(a,1); if((int)c->obj.size()!=E) printf("      left: %s\n",sets(c).c_str());
        }
     }
   if(on("odd"))
     {
      //--- the user's own objects with odd names, and two copies whose ids are prefixes of each other
      fresh(M,60000); Chart*c=mkChart(PERIOD_M15); string big(63,'x'); vector<string> nm={"FGFset_","FGFset__mark","FGFset_mark","fgfset_12_mark","XFGFset_12_mark","_mark","mark","FGF12","FGFset","FGF","FGFset_ mark","FGFset_12_marks","FGFset_12_Mark","[1]","a [500014382000137]\n","FGFSET_12_mark","FGF1_2_mark",big,"FGFset"+string("_")+string("mark")+"_","Ellipse 1"}; int k=0; for(int type:{(int)OBJ_ELLIPSE,(int)OBJ_TREND}) for(auto&x:nm){ Obj o; o.type=type; o.seq=++g_seq; for(auto&y:o.iv) y=k++; o.t[0]=o.t[1]=1; o.p[0]=o.p[1]=1; string n2= type==OBJ_ELLIPSE ? x : x+"~"; if(pre(n2,"FGF12_")) continue; c->obj[n2]=o; }
      map<string,string> was; for(auto&x:c->obj) was[x.first]=canon(x.second); auto same2=[&]{ for(auto&x:was){ auto i=c->obj.find(x.first); if(i==c->obj.end()){ printf("      LOST: '%s'\n",x.first.c_str()); return false; } if(canon(i->second)!=x.second){ printf("      CHANGED: '%s'\n",x.first.c_str()); return false; } } return true; };
      L*a=mk(1,PERIOD_M15,c,{}),*b=mk(1,PERIOD_M15,c,{{"fgfTf",(double)PERIOD_H4}}); vector<L*> v={a,b}; doInit(a); doInit(b); attach(a,c); attach(b,c); doCalc(a,true); doCalc(b,true); run(v,90); printf("odd names: %d objects of the user, all kept: %s; %s\n",(int)was.size(),same2()?"yes":"NO",sets(c).substr(0,400).c_str()); detach(a); doDeinit(a,1); detach(b); doDeinit(b,1); printf("   after removing the copies: %d objects, kept: %s\n",(int)c->obj.size(),same2()?"yes":"NO");
      //--- prefix ids: a vanished set "12" next to a running "123" and the other way round
      for(int cas=0;cas<2;cas++)
        {
         fresh(M,60000); Chart*c=mkChart(PERIOD_M15); L*a=mk(1,PERIOD_M15,c,{}); vector<L*> v={a}; doInit(a); attach(a,c); doCalc(a,true); string id=a->id,o= cas ? id+"7" : id.substr(0,id.size()-1); auto cp=c->obj; for(auto&x:cp) c->obj["FGFset_"+o+x.first.substr(7+id.size())]=x.second; printf("prefix ids: running %s, vanished %s: %s",id.c_str(),o.c_str(),sets(c).c_str()); run(v,3); printf(" -> %s, %s\n",sets(c).c_str(),cmpPic(refPic(1,PERIOD_M15,c,a->in),pic(c,"FGFset_"+id))==""?"picture complete":"PICTURE DAMAGED"); doDeinit(a,1); printf("      left: %s\n",sets(c).c_str());
        }
     }
  
   if(on("clash")) for(int kind=0;kind<2;kind++)
     {
      //--- T4: two copies with different inputs that got the same id (loaded within one step of GetTickCount64, same last three digits of the microseconds)
      fresh(M,60000); Chart*c=mkChart(PERIOD_M15); L*a=mk(kind,PERIOD_M15,c,{}),*b=mk(kind,PERIOD_M15,c,{{"fgfTf",(double)PERIOD_H4},{"fgfTblPos",3}}); vector<L*> v={a,b}; doInit(a); for(int q=0;q<999;q++) h_us(); doInit(b); attach(a,c); attach(b,c); doCalc(a,true); doCalc(b,true); printf("T4: %s: ids %s and %s; %s\n",kind?"1.23":"1.22",a->id.c_str(),b->id.c_str(),sets(c).c_str());
      string pre1=kind?"FGFset_":"FGF12_"; for(double s:{5.0,60.0}){ V().n.clear(); run(v,s); vector<string> p=pic(c,pre1+a->id); printf("   after %3.0f s more: %ld commands a second; against copy a: %s\n",s,(long)(V().n.a()/s),cmpPic(refPic(kind,PERIOD_M15,c,a->in),p).substr(0,60).c_str()); printf("                     against copy b: %s\n",cmpPic(refPic(kind,PERIOD_M15,c,b->in),p).substr(0,60).c_str()); }
      detach(a); doDeinit(a,1); v={b}; run(v,70); printf("   copy a removed, 70 s later: %s\n",cmpPic(refPic(kind,PERIOD_M15,c,b->in),pic(c,pre1+b->id))==""?"picture of b complete":"picture of b damaged"); detach(b); doDeinit(b,1); printf("   both removed: %s\n",sets(c).c_str());
     }
  }
