# numbered explanation of the indicator's display, made from a real MetaTrader screen. usage: annotate.py <screen.png> <out.png>
import sys
from PIL import Image,ImageDraw,ImageFont
src,out=sys.argv[1:3]; X0,Y0,X1,Y1=121,191,1429,788; K=2
im=Image.open(src).convert('RGB').crop((X0,Y0,X1,Y1)); W,H=im.size; im=im.resize((W*K,H*K),Image.LANCZOS)
B='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; R='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
rows=[('1','Arrow and thick line',"A new signal. It can only come at a full hour, when a 1-hour candle closes. The line is its price level."),
      ('2','Dashed lines','The edges around that level. Between them there is no trade.'),
      ('3','Background colour','What was allowed on each candle: green = BUY ZONE, red = SELL ZONE, grey = NO TRADE.'),
      ('4','Status box','The answer right now: which side is allowed, the last signal, the exact prices where that changes.'),
      ('5','Zone names','Where each zone starts, next to the price scale.')]
pad=36; lh=58; c=Image.new('RGB',(W*K,H*K+pad*2+lh*len(rows)),'#ffffff'); c.paste(im,(0,0)); d=ImageDraw.Draw(c); fb=ImageFont.truetype(B,30); fr=ImageFont.truetype(R,30); fn=ImageFont.truetype(B,32)
def dot(x,y,t,r=25): d.ellipse((x-r,y-r,x+r,y+r),fill='#ffd400',outline='#000000',width=3); d.text((x,y),t,font=fn,fill='#000000',anchor='mm')
def at(x,y): return ((x-X0)*K,(y-Y0)*K)
for (x,y),t in (((958,472),'1'),((722,486),'2'),((700,300),'3'),((1056,315),'4'),((1285,472),'5')): dot(*at(x,y),t)
def line(a,b): d.line((*at(*a),*at(*b)),fill='#ffd400',width=3)
line((712,477),(690,463)); line((712,495),(690,509))
y=H*K+pad+lh//2
for n,h,t in rows: dot(pad+25,y,n); d.text((pad+70,y),h,font=fb,fill='#111111',anchor='lm'); d.text((pad+470,y),t,font=fr,fill='#333333',anchor='lm'); y+=lh
c.save(out); print(c.size)
