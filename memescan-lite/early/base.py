import json,sys
from pathlib import Path
sys.argv=[sys.argv[0]]+sys.argv[1:]
import backtest as BT  # runs runner section; fine
import early_lane as EL
B=Path('.')
def outcome(c,i):
    t=c[i][0]+300;p=c[i][4]
    fut=[x for x in c[i+1:] if x[0]<t+6*3600]
    mx=max((x[2] for x in fut),default=p)/p-1
    hit50=next((x[0] for x in fut if x[2]>=1.5*p),None); stop=next((x[0] for x in fut if x[3]<=0.7*p),None)
    stop15=next((x[0] for x in fut if x[3]<=0.85*p),None); hit20=next((x[0] for x in fut if x[2]>=1.2*p),None)
    return mx>=1, (stop is not None and (hit50 is None or stop<hit50)), (stop15 is not None and (hit20 is None or stop15<hit20))
allc=[];allf={}
for f in (B/'bt_cache').glob('*.json'):
    c=sorted(json.loads(f.read_text()))
    if len(c)<3: continue
    t0=c[0][0]
    for i in range(len(c)):
        ft=BT.feats_at(c,i,t0)
        if ft['age_min']<EL.AGE_MIN_MIN or ft['age_min']>1440 or ft['vol_h1']<EL.VOL_H1_MIN: continue
        s,_=EL.pv_score(ft)
        allc.append((s,ft['age_min'])+outcome(c,i))
import collections
def summ(rows,label):
    n=len(rows); 
    if not n: print(label,'n=0'); return
    print(f"{label}: n={n} +100%/6h={sum(r[2] for r in rows)/n:.0%} stop30-first={sum(r[3] for r in rows)/n:.0%} stop15-before+20={sum(r[4] for r in rows)/n:.0%}")
summ(allc,'ALL eligible 5m points (base rate)')
for lo,hi in [(0,30),(30,45),(45,55),(55,65),(65,100)]:
    summ([r for r in allc if lo<=r[0]<hi],f'score {lo}-{hi}')
for a in [(10,60),(60,240),(240,1440)]:
    summ([r for r in allc if a[0]<=r[1]<a[1]],f'age {a}min')
    summ([r for r in allc if a[0]<=r[1]<a[1] and r[0]>=55],f'  age {a} & score>=55')
