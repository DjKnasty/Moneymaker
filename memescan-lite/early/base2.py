import json,sys
from pathlib import Path
sys.argv=[sys.argv[0],'50']
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import backtest as BT
import early_lane as EL
from base import outcome
fe=[];ff=[];same=0
for f in Path('bt_cache').glob('*.json'):
    c=sorted(json.loads(f.read_text()))
    if len(c)<3: continue
    t0=c[0][0]; first=None; flag=None
    for i in range(len(c)):
        ft=BT.feats_at(c,i,t0)
        if ft['age_min']<10 or ft['age_min']>240 or ft['vol_h1']<10000: continue
        if first is None: first=i
        if EL.pv_score(ft)[0]>=50: flag=i; break
    if first is not None: fe.append(outcome(c,first))
    if flag is not None: ff.append(outcome(c,flag)); same+= flag==first
def s(r,l): n=len(r); print(f"{l}: n={n} +100%/6h={sum(x[0] for x in r)/n:.0%} stop30-first={sum(x[1] for x in r)/n:.0%} stop15-before+20={sum(x[2] for x in r)/n:.0%}")
s(fe,'first eligible point per coin (no score)'); s(ff,'first score>=50 flag per coin'); print('flag==first eligible:',same)
