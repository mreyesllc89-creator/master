"""Repairs proposed by the separate reviewer, applied to the lighter copy. Compiles, not yet run in MetaTrader. usage: fix_copy.py <FGF_fast.mq5> <out.mq5>"""
import sys
s=open(sys.argv[1],encoding='utf-8-sig').read().replace('\r\n','\n')
def rep(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a[:90]); s=s.replace(a,b)
rep('bool     g_changed=false;      // something was sent to the chart\n','''bool     g_changed=false;      // something was sent to the chart
uint     g_rest=0;             // how long the last look at the chart stays valid (ms)
bool     g_redo=false;         // size, colour or objects changed behind our back
bool     g_lift=false;         // a new object lies over the status box
int      g_turn=0;             // which group is checked next
''')
i=s.index('long FgfDisplayChart(void)'); j=s.index('void FgfForget(void)')
s=s[:i]+'''long FgfDisplayChart(void)
  {
   ulong t=GetTickCount64();
   if(g_seenAt>0 && t-g_seenAt<g_rest)
      return g_found;
   ResetLastError();
   long id=FgfAttachedTo(g_chart) ? g_chart : -1;
   for(long c=ChartFirst(); c>=0 && id<0; c=ChartNext(c))
      if(c!=g_chart && FgfAttachedTo(c))
         id=c;
   bool silent=GetLastError()==ERR_CHART_NO_REPLY || GetTickCount64()-t>2500;
   g_seenAt=GetTickCount64();                 // after the look: a silent chart may take seconds
   if(id<0 && silent)                         // no answer does not mean "gone"
     {
      g_rest=10000;
      return g_found;
     }
   g_found=id;
   g_rest=id>0 ? 900 : 200;
   if(id>0 && id==g_chart && (FgfLook() || FgfMissing()))
      g_redo=true;
   return g_found;
  }

'''+s[j:]
i=s.index('//--- size and background of the chart; true = changed'); j=s.index('//--- mix a color into the chart background')
s=s[:i]+'''//--- size and background of the chart; true = changed
bool FgfLook(void)
  {
   ResetLastError();
   int w=(int)ChartGetInteger(g_chart,CHART_WIDTH_IN_PIXELS),h=(int)ChartGetInteger(g_chart,CHART_HEIGHT_IN_PIXELS,0),
       b=(int)ChartGetInteger(g_chart,CHART_COLOR_BACKGROUND);
   if(w<=0 || h<=0 || GetLastError()==ERR_CHART_NO_REPLY)
      return false;
   bool changed=w!=g_cw || h!=g_ch || b!=g_bg;
   g_cw=w; g_ch=h; g_bg=b;
   return changed;
  }

//--- has somebody deleted the drawings? One object per look, another group and slot each time
bool FgfMissing(void)
  {
   g_turn++;
   for(int k=0; k<6; k++)
     {
      int g=(g_turn+k)%6,m=ArraySize(g_slot[g].type);
      for(int q=0; q<m; q++)
        {
         int i=(int)(((long)g_turn*7919+q)%m);
         if(g_slot[g].type[i]<0)
            continue;
         ulong t=GetTickCount64();
         ResetLastError();
         if(ObjectFind(g_chart,FgfName(g,i,g_slot[g].type[i]))>=0 || GetLastError()==ERR_CHART_NO_REPLY || GetTickCount64()-t>2500)
            return false;                     // there, or no answer
         ObjectsDeleteAll(g_chart,g_prefix);
         FgfForget();
         return true;
        }
     }
   return false;
  }

'''+s[j:]
i=s.index('void FgfClearDrawings(void)'); j=s.index('//--- size and background of the chart; true = changed')
s=s[:i]+'''void FgfClearDrawings(void)
  {
   if(g_chart>0)
     {
      //--- One by one, because these commands are only sent off. ObjectsDeleteAll waits for an
      //--- answer and does nothing when the indicator is being unloaded in mid-drawing.
      for(int g=0; g<6; g++)
         for(int i=ArraySize(g_slot[g].type)-1; i>=0; i--)
            if(g_slot[g].type[i]>=0)
               ObjectDelete(g_chart,FgfName(g,i,g_slot[g].type[i]));
      if(!IsStopped())
         ObjectsDeleteAll(g_chart,g_prefix);
      ChartRedraw(g_chart);
     }
   FgfForget();
  }

'''+s[j:]
# FgfName is used before its definition: harmless in MQL5; the prototype is only for the C++ rig
rep('''      if(was>=0)
         ObjectDelete(g_chart,FgfName(group,slot,was));
      ObjectCreate(g_chart,name,type,0,0,0);
''','''      if(was>=0)
         ObjectDelete(g_chart,FgfName(group,slot,was));
      g_slot[group].type[slot]=-1; g_slot[group].sig[slot]="";
      if(!ObjectCreate(g_chart,name,type,0,0,0))
         return false;                        // refused: tried again at the next drawing
      if(group!=4 && group!=0)
         g_lift=true;
''')
rep('''   string name;
   if(FgfPut(4,0,OBJ_RECTANGLE_LABEL,''','''   string name;
   if(g_lift)                                 // the box goes on top again
      for(int i=0; i<ArraySize(g_slot[4].type); i++)
         if(g_slot[4].type[i]>=0)
           {
            ObjectDelete(g_chart,FgfName(4,i,g_slot[4].type[i]));
            g_slot[4].type[i]=-1; g_slot[4].sig[i]="";
           }
   g_lift=false;
   if(FgfPut(4,0,OBJ_RECTANGLE_LABEL,''')
rep('''   if(g_top<g_high[n-1]*10)
''','''   if(g_top<g_high[n-1]*10 || g_high[n-1]<=0)
''')
rep('''   g_changed=false;
   if(key!=g_drawKey)''','''   g_changed=false; g_redo=false;
   if(key!=g_drawKey)''')
rep('g_found=-1; g_seenAt=0; g_top=0;','g_found=-1; g_seenAt=0; g_top=0; g_rest=0; g_redo=false; g_lift=false;')
rep('if(id==CHARTEVENT_CHART_CHANGE && g_ready && g_chart>0 && FgfLook())\n      FgfRender();','''if(id!=CHARTEVENT_CHART_CHANGE || !g_ready)
      return;
   if(g_chart<=0)
      g_seenAt=0;                             // not shown so far: look now
   if(g_chart<=0 || FgfLook())
      FgfRender();''')
i=s.index('      if(FgfDisplayChart()!=g_chart)\n         FgfRender();'); j=s.index('      //--- The market shut while the last candle was forming.',i)
s=s[:i]+'''      if(FgfDisplayChart()!=g_chart || g_redo)
         FgfRender();
'''+s[j:]
open(sys.argv[2],'w',encoding='utf-8').write(s)
print('ok',s.count('\n'),'lines')
