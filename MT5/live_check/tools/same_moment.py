# the status box of both versions at the same replay second. usage: same_moment.py <screen current version> <screen lighter copy> <out.png>
import sys
from PIL import Image,ImageDraw,ImageFont
B='/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'; R='/usr/share/fonts/opentype/inter/Inter-Regular.otf'; f=lambda p,s: ImageFont.truetype(p,s)
K=3; box=[Image.open(p).convert('RGB').crop((1048,242,1371,388)) for p in sys.argv[1:3]]; box=[b.resize((b.width*K,b.height*K),Image.LANCZOS) for b in box]; w,h=box[0].size; P=48; G=56
W=P*2+w*2+G; H=P+150+80+h+110+P-20; c=Image.new('RGB',(W,H),'#ffffff'); d=ImageDraw.Draw(c)
d.text((P,P-6),'The box can show an old answer',font=f(B,50),fill='#191919'); d.text((P,P+66),'About 7 seconds after the new BUY signal of 21 December, 03:00. Same prices at their real speed, three charts open.',font=f(R,34),fill='#666666')
y=P+150
for i,(t,n) in enumerate((('Current version','Still the old signal of 02:00: buys allowed'),('Lighter copy (test version)','Already the new signal of 03:00: no trade'))):
    x=P+i*(w+G); d.text((x,y),t,font=f(B,38),fill='#191919'); c.paste(box[i],(x,y+66)); d.text((x,y+66+h+24),n,font=f(R,34),fill='#191919')
c.save(sys.argv[3]); print(c.size)
