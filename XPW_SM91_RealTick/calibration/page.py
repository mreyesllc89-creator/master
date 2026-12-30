from ana import rd
import json,numpy as np
SG=['BOT/TOP square','Turn','BOT/TOP tick','CONT']; TF={300:'5m',900:'15m',1800:'30m',3600:'1h',7200:'2h',14400:'4h',28800:'8h',86400:'1D'}
pc=lambda x:round(float(np.expm1(x/100)*100),1)
O={}
for m,a,b,v in(('btc','rnd_btc.out','cand_btc_hold.out','cand_btc_val.out'),('xau','rnd_xau.out','cand_xau_val.out',None)):
    T={r[0]:r for r in rd(a)};H=rd(b);V={r[0]:r for r in rd(v)} if v else {}
    pts=[[T[r[0]][3],r[3],int(r[0].split('InpSigMode=')[1][0]),int(r[0].split('|')[0])] for r in H]
    grp=lambda f,ks,nm:[[nm(k),len(q),sum(r[1]>0 for r in q)] for k in ks for q in[[r for r in H if f(r[0])==k]] if len(q)>=15]
    top=[]
    for r in H[:10]:
        k=r[0];t=T[k];s=k.split('|')[1].replace(' InpExitUnit=1 InpRiskPct=0.25 InpQtyMax=1e9','').split(' ',2)
        top.append([TF[int(k.split('|')[0])],SG[int(s[0][-1])],pc(t[1]),t[2],t[3],pc(r[1]),r[2],r[3],s[2].replace('Inp','')]+([pc(V[k][1]),V[k][3]] if V else []))
    O[m]=dict(pts=pts,tf=grp(lambda k:int(k.split('|')[0]),TF,lambda k:TF[k]),sig=grp(lambda k:int(k.split('InpSigMode=')[1][0]),range(4),lambda k:SG[k]),top=top)
H='''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>XPW SM91 calibration results</title>
<meta name="claude:search" content="Calibration report for the XPW SM91 trading robot on BTC and gold. Scatter charts compare each of the best 1,000 settings in the period used to choose it with a later period. Bars by timeframe and signal, tables of the top settings, and an input-by-input summary.">
<meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Space+Grotesk:wght@600&display=swap">
<style>
:root{color-scheme:light dark;--bg:light-dark(#fff,#0a0d18);--ink:light-dark(#10131f,#e9ecf8);--mut:light-dark(#565c70,#a3aac2);--zone:light-dark(#eef2ff,#141a2e);--win:light-dark(#1240e0,#7d9bff);--lose:light-dark(#a3a8b8,#5b627a);--rule:light-dark(#cfd6ea,#2b3350)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip}
h1,h2,h3{font-family:"Space Grotesk",Inter,sans-serif;font-weight:600;line-height:1.1;margin:0}h1{font-size:clamp(32px,5vw,50px);max-width:20ch}h2{font-size:28px;margin-bottom:8px}h3{font-size:19px}
header{background:#1240e0;color:#fff}.w{max-width:1240px;margin:auto;padding:32px 20px}header p{max-width:68ch;margin:14px 0 0}
section p{max-width:70ch;margin:6px 0 18px;color:var(--mut)}.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:28px}
.z{background:var(--zone)}.big{font:600 40px/1 "Space Grotesk",sans-serif;display:block;margin:12px 0 2px;font-variant-numeric:tabular-nums}
svg{display:block;width:100%;height:380px}svg text{fill:var(--mut);font:13px Inter,sans-serif}
svg text{paint-order:stroke;stroke:var(--bg);stroke-width:4px}.r{display:grid;grid-template-columns:8.5em 1fr 7.5em;gap:10px;align-items:center;margin:9px 0;font-size:15px}.b{height:16px;position:relative;background:var(--rule);border-radius:0 4px 4px 0}.b i{display:block;height:100%;background:var(--win);border-radius:0 4px 4px 0}.b:after{content:"";position:absolute;left:50%;top:-4px;bottom:-4px;border-left:2px solid var(--ink)}.r span:last-child{text-align:right;color:var(--mut);font-variant-numeric:tabular-nums}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:15px;font-variant-numeric:tabular-nums}th,td{padding:9px 10px;border-bottom:1px solid var(--rule);text-align:right;white-space:nowrap}th{color:var(--mut);font-weight:600}.name{text-align:left}td.s{white-space:normal;text-align:left;font-size:13px;color:var(--mut);min-width:340px}
#tip{position:fixed;pointer-events:none;background:var(--ink);color:var(--bg);padding:6px 10px;border-radius:4px;font-size:13px;display:none;z-index:2;max-width:230px}
li{margin:6px 0;max-width:72ch}ul{padding-left:20px}
@media(max-width:600px){table{font-size:13px}.scroll .name{position:sticky;left:0;background:var(--bg)}.r{grid-template-columns:7em 1fr 6em}}
</style></head><body>
<header><div class="w"><h1>The best settings stopped working on later data</h1><p>40,000 random combinations of the XPW SM91 inputs were tested on BTC, and the same 40,000 on gold, with minute-by-minute prices and trading costs. The 1,000 best for each market were then run on later months that played no part in choosing them. Most lost money.</p></div></header>
<main><section class="w"><div class="two" id="sc"></div><p style="margin-top:16px">Each dot is one setting. Profit factor is money won divided by money lost, so above 1 is a profit. All 1,000 were profitable when chosen. If the settings had found something real, most dots would sit above the line. Values over 3 are drawn at the edge.</p></section>
<section class="z"><div class="w"><h2>No signal or timeframe stands out</h2><p>Share of the best 1,000 that still made money later. The black mark is half, about what a coin flip gives before costs. Groups under 15 settings are left out. Gold on 4h and 8h did slightly better than half, but over only four months, and BTC on the same timeframes did not.</p><div class="two" id="bars"></div></div></section>
<section class="w"><h2>The ten best settings per market</h2><p>Ranked by how steady the profit was in the period used to choose, with at least 60 trades there on BTC and 40 on gold. Risk 0.25% per trade.</p><h3>BTC</h3><div class="scroll"><table id="tb"></table></div><h3 style="margin-top:32px">Gold</h3><div class="scroll"><table id="tx"></table></div></section>
<section class="z"><div class="w"><h2>What single inputs did on BTC</h2><p>Each input was also changed on its own. Of 2,208 such settings, 39 made money in all three periods (2021–23, 2024 and 2025–26). Many of those are close copies of each other. These changes gave a better average profit factor than the starting settings in all three:</p><ul><li><b>CONT signal:</b> only very large candles (ContBigAtr 2) and a looser pinch (ContPinch 2).</li><li><b>Trailing stop:</b> off, or very wide (5 x ATR). Tight trailing was worse.</li><li><b>Turn signal:</b> enter at the cross instead of the predicted price.</li><li><b>TOP squares off</b>, and a slower RSI (21).</li></ul><p>They make the results less bad. None of them gives a reliable profit.</p></div></section>
<section class="w"><h2>How it was tested</h2><ul><li><b>BTC:</b> chosen on 2021–23, checked on January 2025 to November 2026. Binance prices, $10 spread.</li><li><b>Gold:</b> chosen on January–July 2026, checked on August–November 2026. Binance gold contract during normal gold market hours, $0.15 spread. This is a short history.</li><li><b>Both:</b> 0.01% commission per side, 8 timeframes from 5 minutes to 1 day. An earlier run on a gold token was dropped because its thin trading gave false profits.</li><li><b>Not covered:</b> Vantage's own prices, and the full set of possible combinations, which is too large to run.</li></ul></section></main><div id="tip"></div>
<script>{const D=__D__,TF={300:'5m',900:'15m',1800:'30m',3600:'1h',7200:'2h',14400:'4h',28800:'8h',86400:'1D'},SG=['BOT/TOP square','Turn','BOT/TOP tick','CONT'],tip=document.getElementById('tip'),N={btc:'BTC',xau:'Gold'};
const sc=document.getElementById('sc');sc.innerHTML=['btc','xau'].map(m=>{const w=D[m].pts.filter(p=>p[1]>1).length;return `<div><h3>${N[m]}</h3><span class="big">${D[m].later} of 1,000</span>still made money later<svg id="s-${m}" role="img" aria-label="${N[m]}: profit factor when chosen against later"></svg></div>`}).join('');
const draw=()=>{for(const m of['btc','xau']){const s=document.getElementById('s-'+m),W=s.clientWidth,H=380,l=38,b=44,t=12,x=v=>l+(Math.min(v,3)-1)/2*(W-l-12),y=v=>H-b-Math.min(v,3)/3*(H-b-t);let h='';
for(const v of[0,1,2,3])h+=`<line x1="${l}" x2="${W-12}" y1="${y(v)}" y2="${y(v)}" stroke="var(--${v==1?'ink':'rule'})" stroke-width="${v==1?2:1}"/><text x="${l-8}" y="${y(v)+4}" text-anchor="end">${v}</text>`;
for(const v of[1,1.5,2,2.5,3])h+=`<text x="${x(v)}" y="${H-b+18}" text-anchor="middle">${v}</text>`;
h+=`<text x="${(W+l)/2}" y="${H-6}" text-anchor="middle">Profit factor when chosen</text>`;
h+=D[m].pts.map((p,i)=>`<circle data-i="${i}" data-m="${m}" cx="${x(p[0]).toFixed(1)}" cy="${y(p[1]).toFixed(1)}" r="4" fill="var(--${p[1]>1?'win':'lose'})" fill-opacity=".6"/>`).join('');
h+=`<text x="${W-14}" y="${y(2.8)}" text-anchor="end" style="fill:var(--ink)">Later profit factor: above the line, profit</text><text x="${W-14}" y="${y(.12)}" text-anchor="end" style="fill:var(--ink)">below the line, loss</text>`;s.innerHTML=h}};
const ro=new ResizeObserver(draw);ro.observe(sc);
sc.addEventListener('pointermove',e=>{const c=e.target.closest('circle');if(!c){tip.style.display='none';return}const p=D[c.dataset.m].pts[c.dataset.i];tip.textContent=`${SG[p[2]]}, ${TF[p[3]]}: ${p[0].toFixed(2)} when chosen, ${p[1].toFixed(2)} later`;tip.style.display='block';tip.style.left=Math.min(e.clientX+12,innerWidth-240)+'px';tip.style.top=e.clientY+14+'px'});sc.addEventListener('pointerleave',()=>tip.style.display='none');
const rows=a=>a.map(r=>`<div class="r"><span>${r[0]}</span><div class="b"><i style="width:${100*r[2]/r[1]}%"></i></div><span>${r[2]} of ${r[1]}</span></div>`).join('');
document.getElementById('bars').innerHTML=['btc','xau'].map(m=>`<div><h3>${N[m]}</h3>${rows(D[m].sig)}<div style="height:14px"></div>${rows(D[m].tf)}</div>`).join('');
const f=v=>(v>0?'+':v<0?'−':'')+Math.abs(v).toFixed(1)+'%',c=(v,p,n)=>`<td>${f(v)}</td><td>${p.toFixed(2)}</td>`;
const tab=(id,m,A,B)=>{const v=m=='btc';document.getElementById(id).innerHTML=`<tr><th class="name">Setting</th><th>${A}</th><th>PF</th><th>Trades</th>${v?'<th>2024</th><th>PF</th>':''}<th>${B}</th><th>PF</th><th>Trades</th><th class="name">Inputs (others at default)</th></tr>`+D[m].top.map(r=>`<tr><td class="name">${r[1]}, ${r[0]}</td>${c(r[2],r[4])}<td>${r[3]}</td>${v?c(r[9],r[10]):''}${c(r[5],r[7])}<td>${r[6]}</td><td class="s">${r[8]}</td></tr>`).join('')};
tab('tb','btc','2021–23','2025–26');tab('tx','xau','Jan–Jul 2026','Aug–Nov 2026');}</script></body></html>'''
for m,b in(('btc','cand_btc_hold.out'),('xau','cand_xau_val.out')): O[m]['later']=sum(r[1]>0 for r in rd(b))
open('index.html','w').write(H.replace('__D__',json.dumps(O,separators=(',',':'))))
