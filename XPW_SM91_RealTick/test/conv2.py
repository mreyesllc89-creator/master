import re
s=open('../XPW_SM91_RealTick.mq5').read()
s=re.sub(r'^#(property|include).*$','',s,flags=re.M); s=re.sub(r'^input group.*$','',s,flags=re.M)
n=re.findall(r'^input\s+(\w+)\s+(\w+)\s*=',s,flags=re.M); s=re.sub(r'^input\s+','',s,flags=re.M)
s=re.sub(r'^(\s*)(\w+)(\s+)(\w+)\[\];',r'\1Arr<\2>\3\4;',s,flags=re.M)
s+='void setInput(const string&k,const string&v){\n'+''.join(f'  if(k=="{b}"){{ {b} = '+('v' if t=='string' else '(v=="true"||v=="1")' if t=='bool' else f'({t})atof(v.c_str())')+'; return; }\n' for t,b in n)+'  fprintf(stderr,"unknown input %s\\n",k.c_str()); exit(1);}\n'
open('ea2.inc','w').write(s)
