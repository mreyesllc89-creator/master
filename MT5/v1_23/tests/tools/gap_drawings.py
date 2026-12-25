# the drawings of the chart where prices were missing against those of the chart where nothing was missing (saved by Gap.mq5 after every 10 interruptions). usage: gap_drawings.py <folder> <tag>
import sys,re,collections,os
D,tag=sys.argv[1:3]
def objs(p):
    t=open(p,encoding='utf-16').read().replace('\r',''); out=[]
    for b in re.findall(r'(?s)<object>\n(.*?)</object>',t):
        x=dict(l.split('=',1) for l in b.strip().split('\n') if '=' in l); n=x.pop('name')
        if x['type']=='20' and float(x['value2'])>50000: x['value2']='far above the chart'   # upper edge of the shading: 100 times the price at the moment of drawing
        if not n.endswith('_mark'): out.append(tuple(sorted(x.items())))
    return out
tot=diff=pics=0
for i in range(6):
    f=f'{D}/{tag}_{i}_full.tpl'; g=f'{D}/{tag}_{i}_gap.tpl'
    if not (os.path.exists(f) and os.path.exists(g)): break
    a,b=objs(f),objs(g); ca,cb=collections.Counter(a),collections.Counter(b); d=max(sum((ca-cb).values()),sum((cb-ca).values())); pics+=1; tot+=len(a); diff+=d
    print(f'   after {10*i+10} interruptions: {len(a)} drawings without a gap, {len(b)} with one, {d} different')
print(f'   together {tot} drawings on {pics} pairs of charts, {diff} different')
