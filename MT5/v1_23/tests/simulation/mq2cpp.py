"""Turns the indicator source (MQL5) into C++ that runs against the simulated terminal in shim.hpp. usage: mq2cpp.py <in.mq5> <out.cpp>"""
import re,sys
s=open(sys.argv[1],encoding='utf-8-sig').read().replace('\r\n','\n')
out=[]; inputs=[]
# --- line level: drop #property and input groups, collect inputs
for l in s.split('\n'):
    if l.startswith('#property') or l.startswith('input group'):
        out.append('//'+l); continue
    m=re.match(r'input\s+(\w+)\s+(\w+)\s*=\s*([^;]+);(.*)$',l)
    if m:
        inputs.append((m.group(1),m.group(2))); out.append('%s %s=%s;%s'%(m.group(1),m.group(2),m.group(3),m.group(4))); continue
    out.append(l)
s='\n'.join(out)
# --- colour literal
s=re.sub(r"C'(\d+),(\d+),(\d+)'",lambda m:'((color)%d)'%(int(m.group(1))|int(m.group(2))<<8|int(m.group(3))<<16),s)
# --- string literals become std::string, comments stay
def lits(t):
    r=[];i=0
    while i<len(t):
        if t.startswith('//',i):
            j=t.find('\n',i); j=len(t) if j<0 else j; r.append(t[i:j]); i=j; continue
        if t[i]=="'":
            j=i+1
            while t[j]!="'": j+=2 if t[j]=='\\' else 1
            r.append(t[i:j+1]); i=j+1; continue
        if t[i]=='"':
            j=i+1
            while t[j]!='"': j+=2 if t[j]=='\\' else 1
            r.append('S('+t[i:j+1]+')'); i=j+1; continue
        r.append(t[i]); i+=1
    return ''.join(r)
s=lits(s)
# --- dynamic arrays
s=re.sub(r'const\s+(\w+)\s*&(\w+)\[\]',r'const Arr<\1>& \2',s)
s=re.sub(r'(?m)^(\s*)(\w+)(\s+)(\w+\[\](?:\s*,\s*\w+\[\])*)\s*;',lambda m:'%sArr<%s>%s%s;'%(m.group(1),m.group(2),m.group(3),m.group(4).replace('[]','')),s)
assert '[]' not in re.sub(r'//.*','',s),[l for l in s.split('\n') if '[]' in re.sub(r'//.*','',l)][:5]
# --- prototypes used before their definition
key="//--- one timeframe's candles and TDI directions"
assert s.count(key)==1
s=s.replace(key,'datetime FgfBarEnd(const datetime start,const ENUM_TIMEFRAMES tf);\nbool FgfBuildScore(void);\n'+key)
setter='bool SetInput(const std::string &n,const double v)\n  {\n'+''.join('   if(n=="%s") { %s=(%s)%s; return true; }\n'%(b,b,a,'v' if a=='double' else '(int)v' if a!='bool' else '(v!=0)') for a,b in inputs)+'   return false;\n  }\n'
w='''#include "shim.hpp"
namespace mq {
%s
%s
}
extern "C" {
int  ind_init(void){ return mq::OnInit(); }
int  ind_calc(int total,int prev,const Arr<datetime>&t,const Arr<double>&o,const Arr<double>&h,const Arr<double>&l,const Arr<double>&c,const Arr<long>&tv,const Arr<long>&v,const Arr<int>&sp){ return mq::OnCalculate(total,prev,t,o,h,l,c,tv,v,sp); }
void ind_timer(void){ mq::OnTimer(); }
void ind_event(int id){ mq::OnChartEvent(id,0,0.0,std::string()); }
void ind_deinit(int r){ mq::OnDeinit(r); }
bool ind_input(const char *n,double v){ return mq::SetInput(n,v); }
int  ind_shades(void){ int k=0; for(int i=0;i<ArraySize(mq::g_gate);i++) if(mq::g_gate[i].open && (i==0 || !mq::g_gate[i-1].open || mq::g_gate[i-1].zone!=mq::g_gate[i].zone)) k++; return k; }
int  ind_signals(void){ int k=0; for(int i=0;i<ArraySize(mq::g_gate);i++) if(mq::g_gate[i].p.at>0 && (i==0 || mq::g_gate[i-1].p.id!=mq::g_gate[i].p.id)) k++; return k; }
int  ind_lastid(void){ int n=ArraySize(mq::g_gate); return n>0 ? mq::g_gate[n-1].p.id : -1; }
long ind_chart(void){ return mq::g_chart; }
int  ind_ready(void){ return mq::g_ready; }
}
'''%(s,setter)
open(sys.argv[2],'w').write(w)
print('inputs',len(inputs),'lines',w.count('\n'))
