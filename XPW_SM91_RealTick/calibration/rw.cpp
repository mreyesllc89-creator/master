#include <bits/stdc++.h>
struct T{int64_t ms;double p;};int main(){std::vector<T>t;T x;while(fread(&x,16,1,stdin))t.push_back(x);std::mt19937_64 g(7);double q=t[0].p,pv=q;for(size_t i=1;i<t.size();i++){double d=t[i].p/pv;pv=t[i].p;if(g()&1)d=1/d;q*=d;t[i].p=round(q*100)/100;}fwrite(t.data(),16,t.size(),stdout);fprintf(stderr,"%f\n",t.back().p);}
