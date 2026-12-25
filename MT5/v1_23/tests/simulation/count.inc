//--- how many calls: first drawing, one price without a change of zone, one price with it, a new signal, a new candle
static void t_count(int tf,double against,size_t from,size_t mid)
  {
   seriesFor({tf,PERIOD_H1,PERIOD_H2,PERIOD_H4}); history(from,mid); inputs={{"fgfAgainst",against}}; Rig r; r.charts(tf); clr(); r.loadBoth();
   printf("chart %d min, against=%g: %d candles, shaded stretches in all %d, signals %d, objects %zu / %zu\n",PeriodSeconds((ENUM_TIMEFRAMES)tf)/60,against,(int)sym[tf].r.size(),r.p[0]->shades(),r.p[0]->signals(),r.c[0]->obj.size(),r.c[1]->obj.size());
   showCounts("first drawing"); int seen=0; bool pNew=false,pFlip=false,pSig=false;
   for(size_t i=mid;i<m1.size() && !(pNew && pFlip && pSig);i++) for(int k=0;k<4;k++)
     {
      int id0=r.p[0]->lastid(),z0=(int)r.p[0]->buf[6]->d[r.p[0]->buf[6]->n-1],b0=r.p[0]->buf[0]->n; feed((long)m1[i].t+k*14,part(m1[i],k)); now_ms+=2000; clr(); r.calc();
      int id1=r.p[0]->lastid(),z1=(int)r.p[0]->buf[6]->d[r.p[0]->buf[6]->n-1],b1=r.p[0]->buf[0]->n;
      if(id1!=id0 && !pSig){ pSig=true; showCounts("price that brings a new signal"); } else if(b1==b0 && id0==id1 && z0!=z1 && !pFlip){ pFlip=true; showCounts("price that changes the zone"); } else if(b1!=b0 && id0==id1 && !pNew){ pNew=true; showCounts("price that opens a candle"); }
      else if(b1==b0 && id0==id1 && z0==z1 && !seen){ seen=1; showCounts("ordinary price"); }
     }
  }
