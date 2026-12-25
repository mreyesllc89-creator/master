# two minutes after a signal: price at the edge of the band and the answer at every price. usage: minute_chart.py <ticks.bin> <out.png>
import sys,numpy as np,pandas as pd,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Patch
src,out=sys.argv[1:3]; EDGE,LEVEL,BUY=3685.46,3689.04,3692.62
for w in ('Regular','SemiBold','Medium'): fm.fontManager.addfont(f'/usr/share/fonts/opentype/inter/Inter-{w}.otf')
plt.rcParams.update({'font.family':'Inter','font.size':10})
tdt=np.dtype([('time','<i8'),('bid','<f8'),('ask','<f8'),('last','<f8'),('volume','<u8'),('time_msc','<i8'),('flags','<u4'),('volume_real','<f8')])
t=np.fromfile(src,tdt); h=int(pd.Timestamp('2026-12-21 03:00').timestamp()); t=t[(t['time']>=h)&(t['time']<h+120)]; x=(t['time_msc']-h*1000)/1000; b=t['bid']
z=np.where(b>BUY+.005,1,np.where(b<EDGE-.005,-1,0)); ch=np.flatnonzero(np.diff(z)!=0)+1; print('prices',len(t),'switches',len(ch),'first price',x[0],b[0])
INK,SEC,GRID,LINE,RED,GREY='#191919','#666666','#e4e4e4','#257de0','#dc3c3d','#c4c4c4'
fig,(a,s)=plt.subplots(2,1,figsize=(10,5.4),dpi=200,sharex=True,gridspec_kw={'height_ratios':[3.4,1.25],'hspace':.10}); fig.subplots_adjust(left=.165,right=.965,top=.80,bottom=.09)
a.step(np.r_[x,120],np.r_[b,b[-1]],where='post',color=LINE,lw=1.5,solid_joinstyle='round')
for y in (LEVEL,EDGE): a.axhline(y,color=SEC,lw=1.1,dashes=(6,4),zorder=1)
a.text(119.5,LEVEL+.12,f'Level of the new BUY signal: {LEVEL:.2f}',ha='right',va='bottom',color=INK,fontsize=9.5); a.text(119.5,EDGE-.24,f'Edge of the band: {EDGE:.2f}',ha='right',va='top',color=INK,fontsize=9.5)
a.set_ylabel('Gold price, USD',color=SEC); a.set_ylim(3683,3690.8); a.set_yticks(range(3684,3691,2)); a.set_yticklabels([f'{v:,}' for v in range(3684,3691,2)])
e=np.r_[0,x[ch],120]; v=np.r_[z[0],z[ch]]
for p,q,k in zip(e[:-1],e[1:],v): s.axvspan(p,q,ymin=.56,ymax=.96,color=RED if k<0 else GREY,lw=0)
s.axvspan(0,120,ymin=.06,ymax=.46,color=RED,lw=0)
s.set_ylim(0,1); s.set_yticks([.76,.26]); s.set_yticklabels(['Answer at every price\n(default setting)','Answer with\n"Candle close"'],color=INK,fontsize=9.5)
s.set_xticks(range(0,121,20)); s.set_xticklabels([f'03:0{v//60}:{v%60:02d}' for v in range(0,121,20)]); s.set_xlim(0,120)
for q in (a,s):
    q.tick_params(colors=SEC,length=0); [q.spines[k].set_visible(False) for k in ('top','right','left','bottom')]
s.tick_params(axis='y',colors=INK); a.grid(axis='y',color=GRID,lw=.8); a.set_axisbelow(True); a.tick_params(axis='x',labelbottom=False)
fig.text(.02,.945,f'After a new signal the answer can switch many times',fontproperties=fm.FontProperties(fname='/usr/share/fonts/opentype/inter/Inter-SemiBold.otf',size=15),color=INK)
fig.text(.02,.893,f'21 December 2026, the first two minutes after the BUY signal of 03:00: {len(ch)} switches between NO TRADE and SELL ZONE',color=SEC,fontsize=10.5)
fig.legend(handles=[Patch(fc=RED,label='SELL ZONE'),Patch(fc=GREY,label='NO TRADE')],loc='upper left',bbox_to_anchor=(.012,.875),ncol=2,frameon=False,handlelength=1,handleheight=1,fontsize=10,labelcolor=INK)
fig.savefig(out); print(out)
