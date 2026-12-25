"""usage: robot_lines.py <folder of the run with 1.20> <folder of the run with 1.23>
Compares two Strategy Tester runs of the robot by its log (agent.log): every decision and every trade, line by line.
A run that was stopped early is compared up to the last time it reached."""
import sys,re
def rows(d):
    L=open(d+'/agent.log',encoding='utf-8',errors='replace').read().split('\n'); s=[i for i,l in enumerate(L) if 'testing of Experts\\FGF\\RobotCheck.ex5 from' in l][-1]
    ind=[l.split('\t')[-1].strip() for l in L[s:] if 'FGF_IndicatorName' in l]; out=[]; passed=any('Test passed' in l for l in L[s:])
    for l in L[s:]:
        p=l.split('\t'); m=re.match(r'(\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d)\s+(.*)',p[-1])
        if m and (p[-2].startswith('RobotCheck') or p[-2] in('Trade','Trades')): out.append((m.group(1),p[-2].split(' ')[0],m.group(2)))
    return ind[0].split('\\')[-1],out,passed
(ia,x,pa),(ib,y,pb)=rows(sys.argv[1]),rows(sys.argv[2]); ends=[z[-1][0] for z,p in ((x,pa),(y,pb)) if not p]; last=min(ends) if ends else '9'
x=[r for r in x if r[0]<last]; y=[r for r in y if r[0]<last]; dif=sum(p!=q for p,q in zip(x,y))+abs(len(x)-len(y))
trades=lambda z:sum(1 for r in z if r[1]=='Trade' and re.search(r'deal performed \[#\d+ sell',r[2])); stops=lambda z:sum('FlashGold filter does not allow' in r[2] for r in z)
print('from',x[0][0],'to',x[-1][0],'(one run was stopped early)' if ends else '')
for n,z in ((ia,x),(ib,y)): print(f"   {n}: {len(z)} lines, {trades(z)} trades, {stops(z)} times stopped by the filter")
print(f"   {dif} lines different")
