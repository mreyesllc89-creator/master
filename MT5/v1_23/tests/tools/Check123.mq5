// What a user does with the indicator, step by step, on real charts, with a check after each step. The indicator always comes with a chart template.
#property script_show_inputs
input string SymName="XAUUSD_N1";
input string TicksFile="fgf_xau_ticks_s.bin";
input string Parts="T";              // T templates, C two copies, D damage, Q quick clicks, U drawings of 1.22 in a template
input string OutTag="fgf_chk";
string g_out=""; int g_bad=0,g_good=0;
void Say(const string s){ g_out+=s+"\r\n"; Print(s); int o=FileOpen(OutTag+"_log.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o);} }
void Check(const bool ok,const string s){ if(ok) g_good++; else g_bad++; Say((ok ? "   ok    " : "   FAIL  ")+s); }
MqlTick all[]; int n=0,sent=0; ulong t0=0; long base=0;
void Send(void)
  {
   long due=base+(long)(GetTickCount64()-t0); int e=sent; while(e<n && all[e].time_msc<=due) e++;
   if(e>sent){ MqlTick part[]; ArrayCopy(part,all,0,sent,e-sent); CustomTicksAdd(SymName,part); sent=e; }
  }
void Run(const int ms){ ulong a=GetTickCount64(); while(GetTickCount64()-a<(ulong)ms){ Send(); Sleep(10); } }
//--- the sets of drawings on a chart
struct Sets { int total,other,sets,running,gone,maxCount,boxes; string text; };
int g_types[200];   // objects of each type
//--- One command instead of thousands of questions: the chart is saved as a template and the file is read. (Questions from two programs at one moment can freeze a chart.)
void Look(const long c,Sets &r)
  {
   string names="",set[],answer[]; int cnt[],m=0; r.other=0; r.boxes=0; r.running=0; r.gone=0; r.maxCount=0; r.text=""; r.total=0; ArrayInitialize(g_types,0); r.sets=0;
   string fn=OutTag+"_look.tpl"; FileDelete(fn); if(!ChartSaveTemplate(c,"\\Files\\"+fn)){ r.text="not saved"; r.total=-1; return; }
   ulong a=GetTickCount64(); int h=INVALID_HANDLE; long size=-1; while(GetTickCount64()-a<6000){ Run(60); if(!FileIsExist(fn)) continue; h=FileOpen(fn,FILE_READ|FILE_TXT|FILE_UNICODE|FILE_SHARE_READ|FILE_SHARE_WRITE); if(h==INVALID_HANDLE) continue; long z=(long)FileSize(h); if(z>0 && z==size) break; size=z; FileClose(h); h=INVALID_HANDLE; }
   if(h==INVALID_HANDLE){ r.text="no file"; r.total=-1; return; }
   bool in=false; string o="",d=""; int type=0;
   while(!FileIsEnding(h))
     {
      string l=FileReadString(h);
      if(l=="<object>"){ in=true; o=""; d=""; type=0; continue; }
      if(!in) continue;
      if(StringFind(l,"name=")==0) o=StringSubstr(l,5); else if(StringFind(l,"type=")==0) type=(int)StringToInteger(StringSubstr(l,5)); else if(StringFind(l,"descr=")==0) d=StringSubstr(l,6);
      if(l!="</object>") continue;
      in=false; r.total++; if(type>=0 && type<200) g_types[type]++; string p[]; int k=StringSplit(o,'_',p);
      if(k<3 || StringFind(o,"FGF")!=0){ r.other++; continue; }
      int q=0; while(q<m && set[q]!=p[0]+"_"+p[1]) q++;
      if(q==m){ m++; ArrayResize(set,m); ArrayResize(cnt,m); ArrayResize(answer,m); set[q]=p[0]+"_"+p[1]; cnt[q]=0; answer[q]="-"; }
      cnt[q]++; if(k>=5 && p[2]=="4" && p[3]=="1") r.boxes++; /* first text of the box: its background is not saved in templates */ if(k>=5 && p[2]=="4" && p[3]=="2") answer[q]=d;
     }
   FileClose(h);
   for(int i=ChartIndicatorsTotal(c,0)-1; i>=0; i--) names+=ChartIndicatorName(c,0,i)+"; ";
   r.sets=m;
   for(int q=0; q<m; q++){ string id=StringSubstr(set[q],StringFind(set[q],"_")+1); bool run=StringFind(names,"["+id+"]")>=0; if(run) r.running++; else r.gone++; r.maxCount=MathMax(r.maxCount,cnt[q]); r.text+=StringFormat("%s%s %d (%s)",q>0 ? ", " : "",run ? "running" : "GONE",cnt[q],answer[q]); }
   if(m==0) r.text="nothing";
  }
int g_full=0;   // objects of a complete picture
void Expect(const long c,const string what,const int sets,const int boxes)
  {
   Sets r; Look(c,r); Check(r.sets==sets && r.gone==0 && r.boxes==boxes && (sets==0 || r.maxCount>=1000),what+": "+r.text);
   if(sets==1 && r.maxCount>g_full) g_full=r.maxCount;
  }
//--- wait until exactly these sets are there; how long did it take?
int Until(const long c,const int sets,const int minCount,const int maxMs)
  {
   ulong a=GetTickCount64(); Sets r;
   while(GetTickCount64()-a<(ulong)maxMs){ Look(c,r); if(r.sets==sets && r.gone==0 && (sets==0 || r.maxCount>=minCount)) return (int)(GetTickCount64()-a); Run(250); }
   Say("      (waited in vain: "+r.text+")"); return -1;
  }
long Open(const ENUM_TIMEFRAMES tf,const string tpl){ long c=ChartOpen(SymName,tf); Run(1200); ChartApplyTemplate(c,tpl); return c; }
void Shot(const long c,const string what){ ChartRedraw(c); Run(500); ChartScreenShot(c,OutTag+"_"+what+".png",(int)ChartGetInteger(c,CHART_WIDTH_IN_PIXELS),(int)ChartGetInteger(c,CHART_HEIGHT_IN_PIXELS,0),ALIGN_RIGHT); }
void Templates(const string tpl,const bool box)
  {
   Say(StringFormat("Chart template with the drawings in it, status box %s",box ? "on" : "off")); int b=box ? 1 : 0; string full=OutTag+(box ? "_full.tpl" : "_fulloff.tpl");
   long c=Open(PERIOD_M15,tpl); int t=Until(c,1,1000,20000); Check(t>=0,StringFormat("indicator loaded, everything drawn after %d ms",t)); Run(1500); Expect(c,"new chart",1,b);
   Check(ChartSaveTemplate(c,full),"template saved with the drawings"); Run(1500);
   ChartApplyTemplate(c,full); Run(400); t=Until(c,1,1000,15000); Check(t>=0,StringFormat("applied to the same chart: clean after %d ms",t+400)); Run(3000); Expect(c,"same chart, 3 s later",1,b);
   long d=ChartOpen(SymName,PERIOD_H1); Run(1200); ChartApplyTemplate(d,full); Run(300); t=Until(d,1,1000,15000); Check(t>=0,StringFormat("applied to a new chart (H1): clean after %d ms",t+300)); Run(3000); Expect(d,"new chart, 3 s later",1,b);
   ChartSetSymbolPeriod(d,SymName,PERIOD_M30); Run(200); t=Until(d,1,1000,15000); Check(t>=0,StringFormat("timeframe click: clean after %d ms",t+200)); Run(2000); Expect(d,"after the click",1,b);
   ChartClose(c); ChartClose(d); Run(500);
  }
void OldDrawings(void)
  {
   Say("Template saved with version 1.22 and all its drawings, now used with 1.23");
   long c=ChartOpen(SymName,PERIOD_M15); Run(1200); ChartApplyTemplate(c,"fgf_oldset.tpl"); Sleep(150); Sets r; Look(c,r); Say("   directly after applying: "+r.text); int t=Until(c,1,1000,20000); Check(t>=0,StringFormat("clean after %d ms",t+150)); Run(3000); Expect(c,"3 s later",1,1); Shot(c,"oldset"); ChartClose(c); Run(300);
  }
void Copies(void)
  {
   Say("Two copies of 1.23 on one chart (1H and 4H filter)");
   long c=Open(PERIOD_M15,"fgf_n2.tpl"); int t=Until(c,2,1000,20000); Check(t>=0,StringFormat("both drawn after %d ms",t)); Run(12000); Sets r; Look(c,r); int both=r.total; Check(r.sets==2 && r.running==2 && r.boxes==2,"12 s later: "+r.text); Shot(c,"two");
   string nm=ChartIndicatorName(c,0,0); ChartIndicatorDelete(c,0,nm); Run(1500); Look(c,r); Check(r.sets==1 && r.gone==0 && r.boxes==1,"one of them removed: "+r.text); Run(4000); Look(c,r); Check(r.sets==1 && r.gone==0 && r.boxes==1,"4 s later: "+r.text);
   nm=ChartIndicatorName(c,0,0); ChartIndicatorDelete(c,0,nm); Run(1500); Look(c,r); Check(r.total==0,StringFormat("the other one removed too: %d objects left",r.total)); ChartClose(c); Run(300);
  }
void OldAndNew(void)
  {
   Say("1.23 together with a copy of 1.22 on one chart"); Sets r; string nm;
   long c=Open(PERIOD_M15,"fgf_n1o1.tpl"); int t=Until(c,2,1000,40000); Check(t>=0,StringFormat("both drawn after %d ms",t)); Run(12000); Look(c,r); Check(r.sets==2 && r.running==2 && r.boxes==2,"12 s later: "+r.text);
   for(int i=ChartIndicatorsTotal(c,0)-1; i>=0; i--){ nm=ChartIndicatorName(c,0,i); if(StringFind(nm,"v1.23")>=0) ChartIndicatorDelete(c,0,nm); } Run(2500); Look(c,r); Check(r.sets==1 && r.gone==0 && r.boxes==1,"1.23 removed, 1.22 stays: "+r.text); ChartClose(c); Run(300);
  }
void Damage(void)
  {
   Say("Drawings deleted by something else, background and size changed");
   long c=Open(PERIOD_M15,"fgf_n1.tpl"); Until(c,1,1000,20000); Run(3000); Sets r; Look(c,r); int full=r.total; Check(full>=1000,"start: "+r.text);
   ObjectsDeleteAll(c); int t=Until(c,1,full-3,15000); Look(c,r); Check(t>=0,StringFormat("everything deleted: back after %d ms, %d of %d objects",t,r.total,full));
   Run(2500); ObjectsDeleteAll(c,0,OBJ_LABEL); t=Until(c,1,full-3,40000); Look(c,r); Check(t>=0,StringFormat("text of the status box deleted: back after %d ms, %d of %d objects",t,r.total,full));
   Run(2500); ObjectsDeleteAll(c,0,OBJ_TREND); t=Until(c,1,full-3,90000); Look(c,r); Check(t>=0,StringFormat("all level lines deleted: back after %d ms, %d of %d objects",t,r.total,full));
   //--- background: the shade is mixed with it
   string s=ObjectName(c,0,0,OBJ_RECTANGLE); long was=ObjectGetInteger(c,s,OBJPROP_COLOR); ulong a=GetTickCount64(); ChartSetInteger(c,CHART_COLOR_BACKGROUND,clrWhite); long now=was; while(now==was && GetTickCount64()-a<40000){ Run(500); now=ObjectGetInteger(c,ObjectName(c,0,0,OBJ_RECTANGLE),OBJPROP_COLOR); } Check(now!=was,StringFormat("background white: shade changed from %06X to %06X after %d ms",(int)was,(int)now,(int)(GetTickCount64()-a))); Shot(c,"white");
   //--- size: the box stays at the right edge
   string b=ObjectName(c,0,0,OBJ_RECTANGLE_LABEL); long x0=ObjectGetInteger(c,b,OBJPROP_XDISTANCE); int w0=(int)ChartGetInteger(c,CHART_WIDTH_IN_PIXELS);
   ChartSetInteger(c,CHART_IS_DOCKED,false); ChartSetInteger(c,CHART_FLOAT_LEFT,100); ChartSetInteger(c,CHART_FLOAT_TOP,100); ChartSetInteger(c,CHART_FLOAT_RIGHT,900); ChartSetInteger(c,CHART_FLOAT_BOTTOM,600); Run(1500);
   int w1=(int)ChartGetInteger(c,CHART_WIDTH_IN_PIXELS); b=ObjectName(c,0,0,OBJ_RECTANGLE_LABEL); long x1=ObjectGetInteger(c,b,OBJPROP_XDISTANCE),bw=ObjectGetInteger(c,b,OBJPROP_XSIZE); Check(w1!=w0 && x1==MathMax(0,w1-bw-6),StringFormat("window from %d to %d pixels wide: box from x=%I64d to x=%I64d, box width %I64d",w0,w1,x0,x1,bw)); Shot(c,"small");
   //--- removed
   ChartIndicatorDelete(c,0,ChartIndicatorName(c,0,0)); Run(1500); Look(c,r); Check(r.total==0,StringFormat("indicator removed: %d objects left",r.total)); ChartClose(c); Run(300);
  }
void Mark(void)
  {
   Say("The hidden mark deleted by something else"); int t; Sets r;
   long c=Open(PERIOD_M15,"fgf_n1.tpl"); Until(c,1,1000,20000); Run(9000);
   Run(2500); ObjectsDeleteAll(c,0,OBJ_ELLIPSE); Run(300); ulong z=GetTickCount64(); do { Run(4000); Look(c,r); } while(GetTickCount64()-z<340000 && g_types[OBJ_ELLIPSE]<1); t=(int)(GetTickCount64()-z); Check(g_types[OBJ_ELLIPSE]==1,StringFormat("hidden mark deleted: back after about %d s",t/1000));
   ChartIndicatorDelete(c,0,ChartIndicatorName(c,0,0)); Run(1500); Look(c,r); Check(r.total==0,StringFormat("indicator removed: %d objects left",r.total)); ChartClose(c); Run(300);
  }
void Clicks(void)
  {
   ENUM_TIMEFRAMES t[10]={PERIOD_M1,PERIOD_M5,PERIOD_M30,PERIOD_H1,PERIOD_H2,PERIOD_H4,PERIOD_H8,PERIOD_D1,PERIOD_H1,PERIOD_M15};
   int gap[6]={10,20,50,150,400,1500},many[6]={43,40,40,30,20,8};
   long c=Open(PERIOD_M15,"fgf_n1.tpl"); Until(c,1,1000,20000); Run(2000); Sets r; int worst=0;
   for(int q=0; q<6; q++)
     {
      if(StringFind(Parts,IntegerToString(q))<0) continue; worst=0; for(int i=0; i<many[q]; i++){ ChartSetSymbolPeriod(c,SymName,t[i%10]); Run(gap[q]); }
      int k=Until(c,1,300,20000); Look(c,r); Check(k>=0 && r.boxes==1,EnumToString(ChartPeriod(c))+StringFormat(" (last asked for %s): ",EnumToString(t[(many[q]-1)%10]))+StringFormat("%d timeframe clicks, one every %d ms: clean %d ms after the last one: %s",many[q],gap[q],k,r.text)); Run(1500); Look(c,r); Check(r.sets==1 && r.gone==0 && r.boxes==1,"   1.5 s later: "+r.text);
     }
   Shot(c,"clicked"); ChartIndicatorDelete(c,0,ChartIndicatorName(c,0,0)); Run(1500); Look(c,r); Check(r.total==0,StringFormat("indicator removed: %d objects left",r.total)); ChartClose(c); Run(300);
  }
void OnStart()
  {
   long c0=ChartFirst(),l0[]; int n0=0;
   while(c0>=0){ if(c0!=ChartID()){ ArrayResize(l0,n0+1); l0[n0++]=c0; } c0=ChartNext(c0); }
   for(int i0=0; i0<n0; i0++) ChartClose(l0[i0]);
   SymbolSelect(SymName,true);
   int f=FileOpen(TicksFile,FILE_READ|FILE_BIN|FILE_SHARE_READ); if(f==INVALID_HANDLE){ Say("no ticks file"); return; } n=(int)FileReadArray(f,all,0,WHOLE_ARRAY); FileClose(f);
   MqlTick one[1]; one[0]=all[0]; CustomTicksAdd(SymName,one); sent=1; base=all[0].time_msc; Sleep(500); t0=GetTickCount64();
   if(StringFind(Parts,"T")>=0){ Templates("fgf_n1.tpl",true); Templates("fgf_n1off.tpl",false); }
   if(StringFind(Parts,"U")>=0) OldDrawings();
   if(StringFind(Parts,"C")>=0) Copies();
   if(StringFind(Parts,"O")>=0) OldAndNew();
   if(StringFind(Parts,"D")>=0) Damage();
   if(StringFind(Parts,"M")>=0) Mark();
   if(StringFind(Parts,"Q")>=0) Clicks();
   Say(StringFormat("%d checks ok, %d FAILED; %d prices sent",g_good,g_bad,sent));
   int o=FileOpen(OutTag+"_done.txt",FILE_WRITE|FILE_TXT|FILE_ANSI); if(o!=INVALID_HANDLE){ FileWriteString(o,g_out); FileClose(o); }
  }
