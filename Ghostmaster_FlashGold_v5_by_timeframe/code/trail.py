import sys;from eng import *
import itertools
tf=int(sys.argv[1]);D=load5();M=Mk(D,tf);out=[];SL=[.1,.5,1,1.5,2,3];TP=[1,1.5,2,3,5];OF=[.5,1,1.5,2.5,4,6,8];R=[]
for F,p in itertools.product((0,240),(0.,.3)):
    A={}
    for (i,s),(j,t),(k,o) in itertools.product(enumerate(SL),enumerate(TP),enumerate(OF)):
        q=stats(M.run(sl=s,tpR=t,off=o,part=p,F=F));A[i,j,k]=q;q['w']=min(q['pf0'],q['pf1'],q['pf2'])
    for (i,j,k),q in A.items():
        nb=[v['w'] for (a,b,c),v in A.items() if abs(a-i)<=1 and abs(b-j)<=1 and abs(c-k)<=1]
        R.append(dict(tf=tf,F=F,part=p,sl=SL[i],tpR=TP[j],off=OF[k],sm=np.mean(nb),nbmin=min(nb),tr=q['net0']+q['net1']+q['net2'],**{z:q[z] for z in('n','net0','net1','net2','net3','n3','pf3','w','dd','win','net','pf','long','short')}))
r=pd.DataFrame(R);r.to_parquet(f'tr_{tf}.pq');s=f'\n== {tf}m'
for F in(0,240):
    x=r[r.F==F].sort_values('sm',ascending=False);s+=f'\nGM4H zone {"on" if F else "off"}\n'+x.head(3).drop(columns=['tf','F']).round(2).to_string(index=False)
    s+='\n'+r[(r.F==F)&(r.sl>=1)].groupby('off')[['w','tr','net3']].median().T.round(2).to_string()
s+='\nYOUR PIPS EXITS, only the runner trail changed (net $/10oz, train 18m | unseen 6m | trades):\n'
for o in(20,50,100,160,250,400,800):
    q=stats(M.run(unit='PIPS',sl=15,tpR=3,off=o)); s+=f"  {o}p {10*(q['net']-q['net3']):.0f} | {10*q['net3']:.0f} | {q['n']}\n"
for sl in (50,100,200,300):
    q=stats(M.run(unit='PIPS',sl=sl,tpR=3,off=400)); s+=f"  SL {sl}p trail 400p: {10*(q['net']-q['net3']):.0f} | {10*q['net3']:.0f}\n"
print(s,flush=True)
