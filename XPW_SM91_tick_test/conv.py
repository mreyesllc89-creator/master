import re
s=open('XPW_SM91_Strategy.mq5').read()
s=re.sub(r'^#(property|include).*$','',s,flags=re.M)
s=re.sub(r'^input group.*$','',s,flags=re.M)
names=re.findall(r'^input\s+(\w+)\s+(\w+)\s*=',s,flags=re.M)
s=re.sub(r'^input\s+','',s,flags=re.M)
s=re.sub(r'^(\s*)(\w+)(\s+)(\w+)\[\];',r'\1Arr<\2>\3\4;',s,flags=re.M)
def one(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a); s=s.replace(a,b)
# --- test hooks (all inactive by default) ---
one('vPos.entryComm = qty * price * InpCommissionPct / 100.0;','vPos.entryComm = qty * price * InpCommissionPct / 100.0 + qty * X_SPREAD;')
assert s.count('VClose(bar, vPos.trailStop, "trail");')==2
s=s.replace('VClose(bar, vPos.trailStop, "trail");','VClose(bar, X_REALFILL ? p : vPos.trailStop, "trail");')
one('   if(turnPredict || contStop)\n   {\n      longSig = false;','   if(X_RANDOM) X_rand(longSig, shortSig);\n   if(turnPredict || contStop)\n   {\n      longSig = false;')
one('{\n   vPos.side = side;\n   vPos.qty = qty;','{\n   price = X_late(price);\n   vPos.side = side;\n   vPos.qty = qty;')
one('   double gross = vPos.side * vPos.qty * (price - vPos.entry);','   price = X_late(price);\n   double gross = vPos.side * vPos.qty * (price - vPos.entry);')
cfg='void setInput(const string&k,const string&v){\n'+''.join(
 f'  if(k=="{n}"){{ {n} = '+('v' if t=='string' else '(v=="true"||v=="1")' if t=='bool' else f'({t})atof(v.c_str())')+'; return; }\n' for t,n in names)+'  fprintf(stderr,"unknown input %s\\n",k.c_str()); exit(1);}\n'
open('ea.inc','w').write(s+cfg); print(len(names),'inputs')
