#include "shim.h"
#include "ea.inc"
// usage: sim ticks.bin tfSeconds mode(tv|real) [X=..|Inp=..]...
int main(int c,char**a){
  int tf=atoi(a[2]); bool real=string(a[3])=="real"; bool dump=false; double rw=0; InpWriteLog=false; string tag;
  for(int i=4;i<c;i++){string s=a[i];auto e=s.find('=');string k=s.substr(0,e),v=s.substr(e+1);
    if(k=="spread")X_SPREAD=atof(v.c_str());else if(k=="realfill")X_REALFILL=v=="1";else if(k=="random"){X_RANDOM=v!="0";X_rng.seed(atoi(v.c_str()));}
    else if(k=="delay")X_DELAY=atoi(v.c_str());else if(k=="dump")dump=true; else if(k=="rw")rw=atof(v.c_str()); else setInput(k,v);}
  FILE*f=fopen(a[1],"rb");fseek(f,0,SEEK_END);size_t n=ftell(f)/sizeof(T);rewind(f);std::vector<T>t(n);if(fread(t.data(),sizeof(T),n,f)!=n)return 1;fclose(f);
  if(rw>0){ // same timestamps and same move sizes, each move's direction decided by a coin
    std::mt19937_64 g((uint64_t)rw); double prev=t[0].p,q=prev; for(size_t i=1;i<n;i++){double d=t[i].p/prev;prev=t[i].p; if(g()&1)d=1/d; q*=d; t[i].p=round(q*100)/100;} }
  int ms=0,mN=0;datetime mt=0;double me=0,mP=0,mC=0;
  OnInit(); if(real){X_t=t.data();X_n=n;}
  for(size_t i=0;i<n;){int64_t b=t[i].ms/1000/tf;size_t j=i;MqlRates r;r.time=b*tf;r.open=r.high=r.low=t[i].p;
    for(;j<n&&t[j].ms/1000/tf==b;j++){r.high=std::max(r.high,t[j].p);r.low=std::min(r.low,t[j].p);r.close=t[j].p;}
    int k=g_n;AppendBar(r);
    if(!real)VWalkBar(k);else for(size_t q=i;q<j;q++){X_i=q;X_now=t[q].ms; if(X_now<X_busy)continue; VStep(k,t[q].p,q==i||X_REALFILL);}
    if(real){X_i=j-1;X_now=std::max(X_busy,(b+1)*tf*1000);}
    RunScript(k,false);VRunActions(k);i=j;
    if(vPos.side!=ms||vPos.entryTime!=mt){double x=i<n?t[i].p:t[n-1].p; if(ms){mN++;mP+=ms*(x-me);mC+=(x+me)*InpCommissionPct/100;} ms=vPos.side;mt=vPos.entryTime;me=x;}}
  int w=0;double gp=0,gl=0,pts=0,run=0,pk=0,dd=0,hold0=0,com=0;std::map<string,int>ex;
  for(int k=0;k<vClosedCount;k++){auto&x=vClosed[k];if(x.net>0){w++;gp+=x.net;}else gl-=x.net;pts+=x.gross/fabs(x.sizeContracts);run+=x.net;pk=std::max(pk,run);dd=std::max(dd,pk-run);hold0+=x.exitBar-x.entryBar<=1;com+=x.commission;ex[x.exitComment=="trail"||x.exitComment=="SL"||x.exitComment=="TP"?x.exitComment:"rev"]++;
    if(dump)printf("%lld,%lld,%.2f,%.2f,%.3f,%.2f,%s,%s\n",x.entryTime,x.exitTime,x.entryPrice,x.exitPrice,x.sizeContracts,x.net,x.entryComment.c_str(),x.exitComment.c_str());}
  int N=std::max(vClosedCount,1);
  if(!dump)printf("bars=%d trades=%d net=%.0f gross/unit=%.3f win=%.1f%% PF=%.2f DD=%.0f trail=%d SL=%d TP=%d rev=%d finalEq=%.0f mirrorTrades=%d mirrorGross=%.0f mirrorNet=%.0f\n",g_n,vClosedCount,vRealizedNet,pts/N,100.0*w/N,gl>0?gp/gl:0,dd,ex["trail"],ex["SL"],ex["TP"],ex["rev"],vCash,mN,mP,mP-mC);
}
