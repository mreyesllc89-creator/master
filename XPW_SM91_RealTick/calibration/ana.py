import sys,numpy as np
def rd(fn):
    R=[]
    for l in open(fn):
        a=l.strip().split('|'); R.append((a[0]+'|'+a[1],float(a[2]),int(a[3]),float(a[4]),float(a[5]),float(a[6])))
    return R
ok=lambda r:r[2]>=60
if __name__=='__main__':
    for m in('btc','pax'):
        A=[r for r in rd(f'rnd_{m}.out')]; N=rd(f'null_{m}.out')
        for nm,R in(('real first20k',A[:20000]),('scrambled',N)):
            t=np.array([r[5] for r in R if ok(r)]); p=np.array([r[1] for r in R if ok(r)])
            print(m,nm,'n>=60:',len(t),'profitable %.1f%%'%(100*(p>0).mean()),'best t %.2f'%t.max(),'top-100 mean t %.2f'%np.sort(t)[-100:].mean(),'t>2: %d'%(t>2).sum(),'best ret %.1f'%p.max())
        q=sorted((r for r in A if ok(r) and r[1]>0),key=lambda r:-r[5])[:1000]
        open(f'cand_{m}.txt','w').write(''.join(r[0]+'\n' for r in q))
