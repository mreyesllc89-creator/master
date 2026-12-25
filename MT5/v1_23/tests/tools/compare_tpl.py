# compares the drawings of two saved chart templates (1.22 and 1.23), every property, without the names. usage: compare_tpl.py <templates folder> <tag> <case ids>
import sys,re,collections
d,tag,ids=sys.argv[1:4]
def objs(p):
    t=open(p,encoding='utf-16').read().replace('\r',''); out=[]; marks=0
    for b in re.findall(r'(?s)<object>\n(.*?)</object>',t):
        x=dict(l.split('=',1) for l in b.strip().split('\n') if '=' in l); n=x.pop('name')
        if x['type']=='20' and float(x['value2'])>50000: x['value2']='far above the chart'
        if n.endswith('_mark') and n.startswith('FGFset_'): marks+=1; continue
        assert re.match(r'(FGF12_|FGFset_)\d+_',n),n
        out.append(tuple(sorted(x.items())))
    return out,marks
for i in ids.split(','):
    a,ma=objs(f'{d}/{tag}_{i}_old.tpl'); b,mb=objs(f'{d}/{tag}_{i}_new.tpl'); ca,cb=collections.Counter(a),collections.Counter(b); oa,ob=ca-cb,cb-ca
    print(f'{i}: {len(a)} drawings in 1.22, {len(b)} in 1.23 (+{mb} hidden mark), {sum(len(x) for x in a)} properties; only in 1.22: {sum(oa.values())}, only in 1.23: {sum(ob.values())}')
    for nm,o in (('1.22',oa),('1.23',ob)):
        for x in list(o)[:2]: print('     only',nm,dict(x))
