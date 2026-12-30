import re,itertools
exec(open('fin.py').read().split("T=show('30m pick'")[0])
B=dict(sl=1.5,tpR=5,off=1.5,part=.3,rev=False)
T=show('30m no reverse',B);p=T[:,3]*10;print(' top5 trades',np.sort(p)[-5:].round(),' avg R',round((T[:,3]/T[:,4]).mean(),3),' median hold h',np.median(T[:,1]-T[:,0])/3600)
m=pd.Series(p,index=pd.to_datetime(T[:,1],unit='s')).resample('MS').sum();print(' months+',(m>0).sum(),len(m),m.round().astype(int).tolist())
x=(T[:,1]-T[:,0])/86400;print(' nights held approx',round(x.sum()),' swap at $0.5/oz/night on 10oz =',round(x.sum()*5))
for c in(2,3): show(f'cost x{c}',{**B,'comm':.13*c,'slip':.05*c})
sh30=[]
for tf in(15,30,60):
  for sh in range(0,tf,max(5,tf//6)):
    D2=dict(D);s2=D['ss']+sh*60;D2['ss']=np.where(D['t']<s2,s2-tf*60,s2);show(f'{tf}m candles shifted {sh}',B,Mk(D2,tf))
show('4H zone',{**B,'F':240})
R=[]
M=Mk(D,30)
for sl,tp,off,bu,di in itertools.product((1,1.5,2,2.5),(3,4,5,6),(1,1.5,2.5,4),(.4,.5,.6,.75),(.1,.25,.4)):
    s=stats(M.run(sl=sl,tpR=tp,off=off,burst=bu,dist=di,part=.3,rev=False));R.append((sl,tp,off,bu,di,s['pf'],s['net']-s['net3'],s['net3'],s['pf3'],min(s['net0'],s['net1'],s['net2'])))
r=pd.DataFrame(R,columns='sl tp off burst dist pf tr ho pf3 worst'.split());print('neighbours',len(r),'train+',(r.tr>0).mean(),'holdout+',(r.ho>0).mean(),'med pf',r.pf.median(),'med pf3',r.pf3.median(),'all halves+',((r.worst>0)&(r.ho>0)).mean())
for c in('sl','tp','off','burst','dist'): print(r.groupby(c)[['pf','tr','ho','pf3']].median().round(2).T.to_string())
print('rank of B by train',int((r.tr>r[(r.sl==1.5)&(r.tp==5)&(r.off==1.5)&(r.burst==.5)&(r.dist==.25)].tr.iloc[0]).sum()),len(r))
