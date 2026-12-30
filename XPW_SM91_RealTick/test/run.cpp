#include "broker.h"
struct EA{
#include "ea2.inc"
};
int main(int c,char**a){ // run2 ticks tf [k=v]
  g_tf=atoi(a[2]);FILE*f=fopen(a[1],"rb");fseek(f,0,SEEK_END);size_t n=ftell(f)/16;rewind(f);std::vector<T>t(n);if(fread(t.data(),16,n,f)!=n)return 1;fclose(f);
  B.t=t.data();B.n=n;B.now=t[0].ms;std::vector<std::pair<string,string>> in;int64_t restart=0,off=0;
  for(int i=3;i<c;i++){string s=a[i];auto e=s.find('=');string k=s.substr(0,e),v=s.substr(e+1);double d=atof(v.c_str());
   if(k=="spread")B.spread=d;else if(k=="delay")B.delay=d;else if(k=="reject")B.rejectP=d;else if(k=="stops")B.stops=d;else if(k=="csize")B.csize=d;else if(k=="restart")restart=d*3600000;else if(k=="off")off=d*60000;else in.push_back({k,v});}
  auto mk=[&](){EA*e=new EA();e->InpWriteLog=false;for(auto&p:in){e->setInput(p.first,p.second);if(p.first=="InpCommissionPct")B.commPct=atof(p.second.c_str());}if(e->OnInit()!=INIT_SUCCEEDED)exit(3);return e;};
  EA*e=mk();B.bar();int64_t nr=restart?B.now+restart:INT64_MAX;long naked=0,desync=0;int trades=0;
  do{ if(B.now>=nr){e->OnDeinit(0);trades+=e->vClosedCount;delete e;int64_t g=B.now+off;while(B.now<g&&B.step());e=mk();nr=B.now+restart;}
      e->OnTick(); for(auto&p:B.P)naked+=p.sl<=0; if(!e->m_goneSince&&(int)B.P.size()!=(e->vPos.side!=0)) { bool x=B.P.empty(); if(!x)desync++; }
  }while(B.step());
  e->OnDeinit(0);trades+=e->vClosedCount;long outs=0;double w=0,gp=0,gl=0;for(size_t id=1;id<B.byPos.size();id++){double s=0;bool o=false;for(int d:B.byPos[id]){s+=B.D[d].profit+B.D[d].comm;o|=B.D[d].entry==1;}if(o){outs++;if(s>0){w++;gp+=s;}else gl-=s;}}
  printf("trades=%ld eaCount=%d finalEq=%.0f PF=%.2f win=%.0f%% DD=%.1f%% skips=%d orders=%ld rejected=%ld invalid=%ld maxOpen=%ld nakedTicks=%ld desync=%ld eaNet=%.2f brokerNet=%.2f\n",outs,trades,B.eq(),gl>0?gp/gl:0,outs?100*w/outs:0,B.ddp*100,e->m_skips,B.sent,B.nRej,B.nInv,B.maxPos,naked,desync,e->vRealizedNet,gp-gl);
}
