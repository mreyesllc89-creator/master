"""Scratch experiment: the same indicator, but it only tells the chart what has changed. usage: make_fast.py <original.mq5> <out.mq5>"""
import sys
s=open(sys.argv[1],encoding='utf-8-sig').read().replace('\r\n','\n')
def rep(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a[:90]); s=s.replace(a,b)
def cut(start,end,new):                      # replace from the line "start" up to (not including) "end"
    global s
    assert s.count(start)==1,(s.count(start),start); i=s.index(start); j=s.index(end,i); s=s[:i]+new+s[j:]
rep('int      g_drawn[5];     // objects in use: shade, level, marks, zone names, table\n','''
//--- What is on the chart now, so that only changes are sent to it. Every
//--- question to a chart makes the indicator wait for that chart.
struct FgfSlots
  {
   int               type[];   // object type, -1 = none
   string            sig[];    // its properties as text
   bool              used[];
  };
FgfSlots g_slot[6];            // shade, level, marks, zone names, table, end marks
int      g_ord[],g_sigOrd[];   // number of the shaded stretch / signal a candle belongs to
long     g_found=-1;           // the chart found at the last look
ulong    g_seenAt=0;           // when that was (ms, 0 = never)
int      g_cw=0,g_ch=0,g_bg=0; // its size and background
double   g_top=0;              // upper edge of the shade
bool     g_changed=false;      // something was sent to the chart
''')
cut('//--- the chart that shows this very instance (-1: used through iCustom only)','//--- mix a color into the chart background','''//--- the chart that shows this very instance (-1: used through iCustom only);
//--- looked up once a second at most
long FgfDisplayChart(void)
  {
   if(g_seenAt>0 && GetTickCount64()-g_seenAt<900)
      return g_found;
   g_seenAt=GetTickCount64();
   g_found=-1;
   if(FgfAttachedTo(g_chart))
      g_found=g_chart;
   for(long id=ChartFirst(); id>=0 && g_found<0; id=ChartNext(id))
      if(FgfAttachedTo(id))
         g_found=id;
   return g_found;
  }

void FgfForget(void)
  {
   for(int i=0; i<6; i++)
     {
      ArrayFree(g_slot[i].type); ArrayFree(g_slot[i].sig); ArrayFree(g_slot[i].used);
     }
   g_drawKey="";
  }

void FgfClearDrawings(void)
  {
   if(g_chart>0)
     {
      ObjectsDeleteAll(g_chart,g_prefix);
      ChartRedraw(g_chart);
     }
   FgfForget();
  }

//--- size and background of the chart; true = changed
bool FgfLook(void)
  {
   int w=(int)ChartGetInteger(g_chart,CHART_WIDTH_IN_PIXELS),h=(int)ChartGetInteger(g_chart,CHART_HEIGHT_IN_PIXELS,0),
       b=(int)ChartGetInteger(g_chart,CHART_COLOR_BACKGROUND);
   bool changed=w!=g_cw || h!=g_ch || b!=g_bg;
   g_cw=w; g_ch=h; g_bg=b;
   return changed;
  }

''')
rep('int bg=(int)ChartGetInteger(g_chart,CHART_COLOR_BACKGROUND),fg=(int)c,out=0;','int bg=g_bg,fg=(int)c,out=0;')
cut('//--- name of the next object of a group, created when it does not exist','string FgfPrice(const double v)','''string FgfName(const int group,const int slot,const int type)
  {
   return g_prefix+IntegerToString(group)+"_"+IntegerToString(slot)+"_"+IntegerToString(type);
  }

//--- the object of a slot: true = new or changed, so its properties must be sent
bool FgfPut(const int group,const int slot,const ENUM_OBJECT type,const string sig,string &name)
  {
   int have=ArraySize(g_slot[group].type);
   if(slot>=have)
     {
      ArrayResize(g_slot[group].type,slot+1,512); ArrayResize(g_slot[group].sig,slot+1,512); ArrayResize(g_slot[group].used,slot+1,512);
      for(int i=have; i<=slot; i++) { g_slot[group].type[i]=-1; g_slot[group].sig[i]=""; g_slot[group].used[i]=false; }
     }
   g_slot[group].used[slot]=true;
   int was=g_slot[group].type[slot];
   if(was==(int)type && g_slot[group].sig[slot]==sig)
      return false;
   name=FgfName(group,slot,(int)type);
   if(was!=(int)type)
     {
      if(was>=0)
         ObjectDelete(g_chart,FgfName(group,slot,was));
      ObjectCreate(g_chart,name,type,0,0,0);
      ObjectSetInteger(g_chart,name,OBJPROP_SELECTABLE,false);
      ObjectSetInteger(g_chart,name,OBJPROP_HIDDEN,true);
      ObjectSetString(g_chart,name,OBJPROP_TOOLTIP,"\\n");
      g_slot[group].type[slot]=(int)type;
     }
   g_slot[group].sig[slot]=sig;
   g_changed=true;
   return true;
  }

//--- delete what a group no longer uses
void FgfTrim(const int group)
  {
   for(int i=ArraySize(g_slot[group].type)-1; i>=0; i--)
     {
      if(!g_slot[group].used[i] && g_slot[group].type[i]>=0)
        {
         ObjectDelete(g_chart,FgfName(group,i,g_slot[group].type[i]));
         g_slot[group].type[i]=-1; g_slot[group].sig[i]="";
         g_changed=true;
        }
      g_slot[group].used[i]=false;
     }
  }

void FgfText(const int group,const int slot,const datetime t,const double price,const string text,
             const color c,const ENUM_ANCHOR_POINT anchor)
  {
   string name;
   if(!FgfPut(group,slot,OBJ_TEXT,StringFormat("%I64d|%.10G|%d|%d|",(long)t,price,(int)c,(int)anchor)+text,name))
      return;
   ObjectMove(g_chart,name,0,t,price);
   ObjectSetString(g_chart,name,OBJPROP_TEXT,text);
   ObjectSetString(g_chart,name,OBJPROP_FONT,"Arial");
   ObjectSetInteger(g_chart,name,OBJPROP_FONTSIZE,8);
   ObjectSetInteger(g_chart,name,OBJPROP_COLOR,c);
   ObjectSetInteger(g_chart,name,OBJPROP_ANCHOR,anchor);
  }

void FgfLine(const int slot,const datetime t1,const datetime t2,const double price,
             const color c,const ENUM_LINE_STYLE style,const int width)
  {
   string name;
   if(!FgfPut(1,slot,OBJ_TREND,StringFormat("%I64d|%I64d|%.10G|%d|%d|%d",(long)t1,(long)t2,price,(int)c,(int)style,width),name))
      return;
   ObjectMove(g_chart,name,0,t1,price);
   ObjectMove(g_chart,name,1,t2,price);
   ObjectSetInteger(g_chart,name,OBJPROP_COLOR,c);
   ObjectSetInteger(g_chart,name,OBJPROP_STYLE,style);
   ObjectSetInteger(g_chart,name,OBJPROP_WIDTH,width);
   ObjectSetInteger(g_chart,name,OBJPROP_RAY_RIGHT,false);
  }

''')
cut('//--- shade, levels and marks: redrawn when a candle, signal or zone changes',"//--- a zone's edge as text",'''//--- shade, levels and marks. A stretch and a signal keep their slot for as
//--- long as they are shown, so an old one costs nothing.
void FgfDrawHistory(void)
  {
   int n=ArraySize(g_gate),count=0;
   datetime next=g_time[n-1]+PeriodSeconds();
   string name;
   if(g_top<g_high[n-1]*10)
      g_top=g_high[n-1]*100;
   color cBuy=FgfBlend(clrGreen,0.15),cSell=FgfBlend(clrRed,0.15),cNone=FgfBlend(clrGray,0.12);
   color cUp=FgfBlend(clrLime,0.6),cDn=FgfBlend(clrRed,0.6);

   //--- shade: one background rectangle per stretch of the same zone
   if(fgfShowBg && fgfOn)
      for(int e=n-1; e>=0 && count<FGF_MAXSHADE; )
        {
         int s=e;
         while(s>0 && g_gate[s-1].open==g_gate[e].open && g_gate[s-1].zone==g_gate[e].zone)
            s--;
         if(g_gate[e].open)
           {
            int z=g_gate[e].zone;
            datetime x2=e<n-1 ? g_time[e+1] : next;
            color c=z>0 ? cBuy : z<0 ? cSell : cNone;
            if(FgfPut(0,g_ord[e]%FGF_MAXSHADE,OBJ_RECTANGLE,StringFormat("%I64d|%I64d|%.10G|%d",(long)g_time[s],(long)x2,g_top,(int)c),name))
              {
               ObjectMove(g_chart,name,0,g_time[s],0);
               ObjectMove(g_chart,name,1,x2,g_top);
               ObjectSetInteger(g_chart,name,OBJPROP_COLOR,c);
               ObjectSetInteger(g_chart,name,OBJPROP_FILL,true);
               ObjectSetInteger(g_chart,name,OBJPROP_BACK,true);
              }
            count++;
           }
         e=s-1;
        }
   FgfTrim(0);

   //--- each signal's level, band edges and mark, newest first
   int signals=0;
   int to=n-1;                    // last candle of the signal being drawn
   for(int i=n-1; i>=0 && fgfOn && signals<FGF_MAXSIG; i--)
     {
      int slot=g_sigOrd[i]%FGF_MAXSIG;
      if(g_gate[i].expired)
         FgfText(5,slot,g_time[i],g_high[i],"x FGF end",clrOrange,ANCHOR_LOWER);
      if(!g_gate[i].p.at || (i>0 && g_gate[i-1].p.id==g_gate[i].p.id))
         continue;
      int stop=to;                // the last candle the permission was open
      while(stop>=i && !g_gate[stop].open)
         stop--;
      double lv=g_gate[i].p.px;
      bool buy=g_gate[i].p.side>0;
      color c=buy ? clrLime : clrRed;
      if(fgfShowLv && stop>=i)
        {
         datetime x2=stop==n-1 ? next : g_time[stop+1];
         FgfLine(slot*4,g_time[i],x2,lv,c,STYLE_SOLID,2);
         if(g_gate[i].band>0)
           {
            FgfLine(slot*4+1,g_time[i],x2,g_gate[i].upLv,cUp,STYLE_DASH,1);
            FgfLine(slot*4+2,g_time[i],x2,g_gate[i].dnLv,cDn,STYLE_DASH,1);
           }
         FgfText(1,slot*4+3,g_time[i],lv,(buy ? "BUY" : "SELL")+" signal "+g_tag+" @ "+FgfPrice(lv)+" ",c,ANCHOR_RIGHT);
        }
      if(fgfSigMark && g_gate[i].newSig)
        {
         double y=buy ? g_low[i] : g_high[i];
         if(FgfPut(2,slot,buy ? OBJ_ARROW_UP : OBJ_ARROW_DOWN,StringFormat("%I64d|%.10G|%d",(long)g_time[i],y,(int)c),name))
           {
            ObjectMove(g_chart,name,0,g_time[i],y);
            ObjectSetInteger(g_chart,name,OBJPROP_ANCHOR,buy ? ANCHOR_TOP : ANCHOR_BOTTOM);
            ObjectSetInteger(g_chart,name,OBJPROP_COLOR,c);
            ObjectSetInteger(g_chart,name,OBJPROP_WIDTH,2);
           }
        }
      signals++;
      to=i-1;
     }
   FgfTrim(1);
   FgfTrim(2);
   FgfTrim(5);
  }

''')
rep('''   int used=0;
   if(fgfShowLv && fgfOn && open && g.p.px!=FGF_NA)''','''   if(fgfShowLv && fgfOn && open && g.p.px!=FGF_NA)''')
rep('FgfText(3,used,t,g.upLv,','FgfText(3,0,t,g.upLv,'); rep('FgfText(3,used,t,g.dnLv,','FgfText(3,1,t,g.dnLv,'); rep('FgfText(3,used,t,g.p.px,','FgfText(3,2,t,g.p.px,')
rep('''   FgfTrim(3,used);

   used=0;
''','''   FgfTrim(3);

''')
rep('''      FgfTrim(4,used);
      return;''','''      FgfTrim(4);
      return;''')
rep('int cw=(int)ChartGetInteger(g_chart,CHART_WIDTH_IN_PIXELS),ch=(int)ChartGetInteger(g_chart,CHART_HEIGHT_IN_PIXELS,0);','int cw=g_cw,ch=g_ch;')
cut('   string box=FgfObject(4,used,OBJ_RECTANGLE_LABEL);','void FgfRender(void)','''   string name;
   if(FgfPut(4,0,OBJ_RECTANGLE_LABEL,StringFormat("%d|%d|%d|%d",x,y,boxW,boxH),name))
     {
      ObjectSetInteger(g_chart,name,OBJPROP_XDISTANCE,x);
      ObjectSetInteger(g_chart,name,OBJPROP_YDISTANCE,y);
      ObjectSetInteger(g_chart,name,OBJPROP_XSIZE,boxW);
      ObjectSetInteger(g_chart,name,OBJPROP_YSIZE,boxH);
      ObjectSetInteger(g_chart,name,OBJPROP_BGCOLOR,C'20,20,20');
      ObjectSetInteger(g_chart,name,OBJPROP_BORDER_TYPE,BORDER_FLAT);
      ObjectSetInteger(g_chart,name,OBJPROP_COLOR,clrDimGray);
     }
   for(int i=0; i<g_rows*2; i++)
     {
      int lx=x+6+(i%2)*(wa+12),ly=y+4+(i/2)*rowH;
      if(!FgfPut(4,i+1,OBJ_LABEL,StringFormat("%d|%d|%d|",lx,ly,(int)g_cellColor[i])+g_cell[i],name))
         continue;
      ObjectSetInteger(g_chart,name,OBJPROP_XDISTANCE,lx);
      ObjectSetInteger(g_chart,name,OBJPROP_YDISTANCE,ly);
      ObjectSetString(g_chart,name,OBJPROP_FONT,"Arial");
      ObjectSetInteger(g_chart,name,OBJPROP_FONTSIZE,8);
      ObjectSetInteger(g_chart,name,OBJPROP_COLOR,g_cellColor[i]);
      ObjectSetString(g_chart,name,OBJPROP_TEXT,g_cell[i]);
     }
   FgfTrim(4);
  }

''')
rep('''      FgfClearDrawings();
      g_chart=id;
     }''','''      FgfClearDrawings();
      g_chart=id;
      if(id>0)
         FgfLook();
     }''')
rep('(int)g_gate[n-1].open,ChartGetInteger(id,CHART_COLOR_BACKGROUND));','(int)g_gate[n-1].open,(long)g_bg);')
rep('''   if(key!=g_drawKey)
     {
      FgfDrawHistory();
      g_drawKey=key;
     }
   FgfDrawStatus();
   ChartRedraw(id);''','''   g_changed=false;
   if(key!=g_drawKey)
     {
      FgfDrawHistory();
      g_drawKey=key;
     }
   FgfDrawStatus();
   if(g_changed)
      ChartRedraw(id);''')
rep('''g_chart=-1; g_drawKey="";
   ArrayInitialize(g_drawn,0);''','''g_chart=-1; g_drawKey=""; g_found=-1; g_seenAt=0; g_top=0;
   FgfForget();''')
rep('''   if(ArrayResize(g_gate,rates_total,1000)!=rates_total ||''','''   if(ArrayResize(g_ord,rates_total,1000)!=rates_total || ArrayResize(g_sigOrd,rates_total,1000)!=rates_total ||
      ArrayResize(g_gate,rates_total,1000)!=rates_total ||''')
rep('''      bufActive[i]=fgfOn && g_gate[i].open ? 1 : 0;''','''      g_ord[i]=(i>0 ? g_ord[i-1] : 0)+(g_gate[i].open && (i==0 || !g_gate[i-1].open || g_gate[i-1].zone!=g_gate[i].zone) ? 1 : 0);
      g_sigOrd[i]=(i>0 ? g_sigOrd[i-1] : 0)+(g_gate[i].p.at>0 && (i==0 || g_gate[i-1].p.id!=g_gate[i].p.id) ? 1 : 0);
      bufActive[i]=fgfOn && g_gate[i].open ? 1 : 0;''')
rep('''   if(id==CHARTEVENT_CHART_CHANGE && g_ready)
      FgfRender();''','''   if(id==CHARTEVENT_CHART_CHANGE && g_ready && g_chart>0 && FgfLook())
      FgfRender();''')
rep('''      if(FgfDisplayChart()!=g_chart)
         FgfRender();''','''      if(FgfDisplayChart()!=g_chart)
         FgfRender();
      //--- somebody deleted the drawings: draw them again
      if(g_chart>0 && fgfShowTbl && fgfOn && ArraySize(g_slot[4].type)>0 && ObjectFind(g_chart,FgfName(4,0,(int)OBJ_RECTANGLE_LABEL))<0)
        {
         FgfClearDrawings();
         FgfRender();
        }''')
assert 'g_drawn' not in s, [l for l in s.split('\n') if 'g_drawn' in l]
open(sys.argv[2],'w',encoding='utf-8').write(s)
