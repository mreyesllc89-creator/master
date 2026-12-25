# the chart after quick timeframe clicks, with numbers and a short explanation. usage: two_boxes.py <chart picture 1300x620> <out.png>
import sys
from PIL import Image,ImageDraw,ImageFont
K=2; im=Image.open(sys.argv[1]).convert('RGB'); W,H=im.size; im=im.resize((W*K,H*K),Image.LANCZOS)
B='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; R='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; f=ImageFont.truetype; fb=f(B,32); fr=f(R,32); fn=f(B,34)
rows=[('1','Old box','Stuck: "buys allowed". It never changes again, not even after the indicator is removed.'),
      ('2','Real box','The answer right now: "do not buy".'),
      ('3','Old lines and texts','Left over from the other timeframes, several sets on top of each other. Old zone colours stay too.')]
pad=40; lh=62; top=150; c=Image.new('RGB',(W*K,top+H*K+pad*2+lh*len(rows)),'#ffffff'); d=ImageDraw.Draw(c); c.paste(im,(0,top))
d.text((pad,28),'After quick clicks on other timeframes: two boxes that contradict each other',font=f(B,46),fill='#111111'); d.text((pad,92),'Current version, ten clicks 1.5 seconds apart, then 40 seconds of waiting',font=f(R,32),fill='#555555')
def dot(x,y,t,r=27): d.ellipse((x-r,y-r,x+r,y+r),fill='#ffd400',outline='#000000',width=3); d.text((x,y),t,font=fn,fill='#000000',anchor='mm')
for (x,y),t in (((330,41),'1'),((907,41),'2'),((880,280),'3')): dot(x*K,top+y*K,t)
y=top+H*K+pad+lh//2
for n,h,t in rows: dot(pad+26,y,n); d.text((pad+76,y),h,font=fb,fill='#111111',anchor='lm'); d.text((pad+500,y),t,font=fr,fill='#333333',anchor='lm'); y+=lh
c.save(sys.argv[2]); print(c.size)
