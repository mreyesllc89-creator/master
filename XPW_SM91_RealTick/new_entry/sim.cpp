#include <cmath>
#include <algorithm>
// decisions at the close of bar b act on the first price of bar b+1. Prices are bid; ask = bid*(1+sp)
extern "C" int sim(const long*t,const double*x,const long*bs,int nb,const signed char*sig,const signed char*xl,const signed char*xs,const double*atr,
  double slm,double tpr,double trm,double sp,double cm,double fin,double maxcost,long t0,long t1,double*R,long*T,signed char*S,double*Hd){
  int n=0,side=0;double e=0,sl=0,tp=0,pk=0,d=0,tr=0;long et=0;
  auto close=[&](double p,long tm){ double net=side*(p-e)-(e+p)*cm-e*fin*(tm-et)/31536000.0;R[n]=net/d;T[n]=et;S[n]=side;Hd[n]=(tm-et)/3600.0;n++;side=0; };
  for(int b=0;b+1<nb;b++){
    long i=bs[b+1],j=bs[b+2]; if(t[i]>=t1){ break; }
    double o=x[4*i]; int s=sig[b];
    if(side&&((side>0?xl[b]:xs[b])||s==-side))close(o*(side<0?1+sp:1),t[i]);
    if(!side&&s&&t[i]>=t0&&atr[b]>0){ double dd=slm*atr[b]; if(o*(sp+2*cm)<=dd*maxcost){side=s;d=dd;e=o*(s>0?1+sp:1);et=t[i];sl=e-s*d;tp=tpr>0?e+s*tpr*d:0;tr=trm>0?trm*atr[b]:0;pk=e;} }
    for(long m=i;m<j&&side;m++){ const double*q=x+4*m; bool up=(q[1]-q[0])<=(q[0]-q[2]); double P[4]={q[0],up?q[1]:q[2],up?q[2]:q[1],q[3]};
      for(int k=0;k<4&&side;k++){ double p=P[k]*(side<0?1+sp:1); bool gap=k==0;
        if(tr>0){ if(side*(p-pk)>0)pk=p; double ts=pk-side*tr; if(side*(ts-sl)>0)sl=ts; }
        if(side*(p-sl)<=0)close(gap?p:sl,t[m]); else if(tp>0&&side*(p-tp)>=0)close(gap?p:tp,t[m]); } }
  }
  if(side){ long q=bs[nb]-1; if(t[q]>=t1)q=std::lower_bound(t,t+q,t1)-t-1; close(x[4*q+3]*(side<0?1+sp:1),t[q]); }
  return n; }
