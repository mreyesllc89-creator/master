#include "../ea/shim.h"
struct EA{
#include "ea3.inc"
};
// cal ticks.bin nproc < configs   (tf|k=v k=v ...) -> id|ret%|trades|PF|DD%|t
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>
int main(int c,char**a){
  FILE*f=fopen(a[1],"rb");fseek(f,0,SEEK_END);size_t n=ftell(f)/16;rewind(f);std::vector<T>t(n);if(fread(t.data(),16,n,f)!=n)return 1;
  int np=atoi(a[2]);bool minute=c>3;std::vector<string> L;string l;while(std::getline(std::cin,l))L.push_back(l);
  struct R{double ret,pf,dd,ts;int n;};R*r=(R*)mmap(0,sizeof(R)*(L.size()+1),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);
  auto*nx=new(mmap(0,64,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0))std::atomic<int>(0);
  for(int w=0;w<np;w++)if(!fork()){
    std::map<int,std::vector<std::array<size_t,2>>> idx; std::map<int,std::vector<MqlRates>> bars;
    for(int k;(k=(*nx)++)<(int)L.size();){
      auto P=L[k].find('|');int tf=atoi(L[k].c_str());auto&I=idx[tf];auto&Br=bars[tf];
      if(I.empty())for(size_t i=0;i<n;){int64_t b=t[i].ms/1000/tf;size_t j=i;MqlRates q;q.time=b*tf;q.open=q.high=q.low=t[i].p;for(;j<n&&t[j].ms/1000/tf==b;j++){q.high=std::max(q.high,t[j].p);q.low=std::min(q.low,t[j].p);q.close=t[j].p;}I.push_back({i,j});Br.push_back(q);i=j;}
      EA*e=new EA();e->InpWriteLog=false;X_SPREAD=0;X_REALFILL=true;std::stringstream ss(L[k].substr(P+1));string s;
      while(ss>>s){auto q=s.find('=');string K=s.substr(0,q),V=s.substr(q+1);if(K=="spread")X_SPREAD=atof(V.c_str());else if(K=="maxcost")e->X_MAXCOST=atof(V.c_str());else e->setInput(K,V);}
      e->OnInit();
      for(size_t b=0;b<I.size();b++){e->AppendBar(Br[b]);size_t j=I[b][1];
        if(e->vPos.side||e->vPend[0].has||e->vPend[1].has)for(size_t q=I[b][0];q<j;q++){bool gap=!minute||q%4==0;X_REALFILL=gap;e->VStep(b,t[q].p,gap);}
        e->RunScript(b,false);e->VRunActions(b);}
      double gp=0,gl=0,pk=1e4,eq=1e4,dd=0,m=0,v=0;int N=e->vClosedCount;std::vector<double> x;
      for(int q=0;q<N;q++){double y=e->vClosed[q].net;x.push_back(log(std::max(1e-9,(eq+y)/eq)));eq+=y;if(y>0)gp+=y;else gl-=y;pk=std::max(pk,eq);dd=std::max(dd,(pk-eq)/pk);if(eq<=1)break;}
      for(double y:x)m+=y;m/=std::max<size_t>(1,x.size());for(double y:x)v+=(y-m)*(y-m);v=x.size()>1?sqrt(v/(x.size()-1)):0;
      r[k]={log(std::max(eq,1.)/1e4)*100,gl>0?gp/gl:9.99,dd*100,v>0?m/v*sqrt((double)x.size()):0,N};delete e;}
    _exit(0);}
  while(wait(0)>0);
  for(size_t k=0;k<L.size();k++)printf("%s|%.3f|%d|%.3f|%.2f|%.2f\n",L[k].c_str(),r[k].ret,r[k].n,r[k].pf,r[k].dd,r[k].ts);
}
