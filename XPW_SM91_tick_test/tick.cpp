#include <bits/stdc++.h>
// tick <pricecol0> <timecol0> <gold01>  stdin csv -> stdout (ms,price), dropping repeats except first trade of a minute
int main(int,char**a){int pc=atoi(a[1]),tc=atoi(a[2]);bool gold=a[3][0]=='1';char l[512];double last=-1;int64_t lm=-1;
 while(fgets(l,512,stdin)){if(!isdigit(l[0]))continue;char*p=l;double pr=0;int64_t t=0;for(int k=0;k<=std::max(pc,tc);k++){if(k==pc)pr=atof(p);if(k==tc)t=atoll(p);p=strchr(p,',');if(!p)break;p++;}
  if(t>100000000000000LL)t/=1000;
  if(gold){int64_t ny=t/1000-4*3600; int64_t d=ny/86400; int h=(ny%86400)/3600; int wd=(d+4)%7; if(h==17||wd==6||(wd==0&&h<18)||(wd==5&&h>=17))continue;}
  int64_t m=t/60000; if(pr==last&&m==lm)continue; last=pr;lm=m; struct{int64_t t;double p;}o{t,pr}; fwrite(&o,16,1,stdout);} }
