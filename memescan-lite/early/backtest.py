#!/usr/bin/env python3
"""Backtest the early lane's price/volume half on 5m OHLCV (GeckoTerminal).
Runners: BLACKOUT, FI, WEIRDCORE, Jellykit. Sample: other Lane-2 coins from shadow_log Dec 1-2.
Flow half (buyers/holders/liq growth) has no free history -> not backtested."""
import json, sys, datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo
B = Path(__file__).resolve().parent
sys.path.insert(0, str(B.parent))
import early_lane as EL
ET = ZoneInfo("America/New_York")
PV = int(sys.argv[1]) if len(sys.argv) > 1 else EL.PV_MIN
VERBOSE = "-v" in sys.argv

def feats_at(c, i, t0):
    t = c[i][0]; close = c[i][4]
    def vsum(sec): return sum(x[5] for x in c[: i + 1] if x[0] > t - sec)
    def px_ago(sec):
        prev = [x for x in c[: i + 1] if x[0] <= t - sec]
        return prev[-1][4] if prev else c[0][1]
    prior_hi = [x[2] for x in c[:i] if x[0] > t - 3600]
    pc = lambda sec: (close / px_ago(sec) - 1) * 100 if px_ago(sec) else 0
    f = {"age_min": (t + 300 - t0) / 60, "vol_m5": c[i][5], "vol_m15": vsum(900), "vol_h1": vsum(3600),
         "vol_h6": vsum(21600), "pc_m5": pc(300), "pc_m15": pc(900), "pc_h1": pc(3600)}
    f["breakout"] = (close >= 0.97 * max(prior_hi) if prior_hi else True) and f["pc_m15"] > 0
    return f

def run_coin(c, t_from=None, t_to=None):
    c = sorted(c); t0 = c[0][0]; flags = []; last = -1e18
    for i in range(len(c)):
        t = c[i][0] + 300  # decision at candle close
        if t_from and t < t_from: continue
        if t_to and t > t_to: break
        f = feats_at(c, i, t0)
        if f["age_min"] < EL.AGE_MIN_MIN or f["age_min"] > EL.AGE_MAX_H * 60 or f["vol_h1"] < EL.VOL_H1_MIN:
            continue
        s, why = EL.pv_score(f)
        if s >= PV and t - last >= EL.DEDUPE_H * 3600:
            last = t; p = c[i][4]
            fut = [x for x in c[i + 1:] if x[0] < t + 6 * 3600]
            mx = max((x[2] for x in fut), default=p) / p - 1
            hit50 = next((x[0] for x in fut if x[2] >= 1.5 * p), None)
            stop = next((x[0] for x in fut if x[3] <= 0.7 * p), None)
            fp = stop is not None and (hit50 is None or stop < hit50)
            stop15 = next((x[0] for x in fut if x[3] <= 0.85 * p), None)
            hit20 = next((x[0] for x in fut if x[2] >= 1.2 * p), None)
            fp15 = stop15 is not None and (hit20 is None or stop15 < hit20)
            flags.append({"t": t, "px": p, "score": s, "why": why, "max6h": mx * 100, "fp": fp, "fp15": fp15,
                          "hit50": hit50 is not None and not fp})
    return flags

def fmt(t): return dt.datetime.fromtimestamp(t, ET).strftime("%m-%d %H:%M")

R = json.load(open(B / "ohlcv5m.json"))
RUN = {"BLACKOUT": ("BLACKOUT:34joAtqzBMyA5vN4jAcUxGvL26GJMcn2UoDNsxZDz3VF", "2026-12-02T16:06:59"),
       "FI": ("FI:T8Mb3thRLA6TrrVfV1FKpBvKs2pYiuhkvCjY3Y7gxSZ", "2026-12-01T08:15:00"),
       "WEIRDCORE": ("WEIRDCORE:8EmchvSN2vfDemuPvAvvrEyDdkpkR5QNXdiBPZgiNNKZ", "2026-12-01T14:23:55"),
       "Jellykit": ("Jellykit:uGJxymSRLaYrFMk2PKM4x9Q2oCFmYt3cKaQDvtcjwBU", "2026-12-02T06:15:00")}
print(f"== PV threshold {PV}")
for s, (k, alert) in RUN.items():
    c = sorted(R[k]); ta = dt.datetime.fromisoformat(alert).replace(tzinfo=ET).timestamp()
    pa = [x for x in c if x[0] + 300 <= ta][-1][4]
    peak = max(x[2] for x in c)
    fl = run_coin(c)
    f1 = fl[0] if fl else None
    if f1:
        lead = (ta - f1["t"]) / 60
        print(f"{s}: launch {fmt(c[0][0])} @{c[0][1]:.3g}; early flag {fmt(f1['t'])} @{f1['px']:.3g} (score {f1['score']}: {', '.join(f1['why'])}); "
              f"live alert {fmt(ta)} @{pa:.3g}; lead {lead:.0f} min; alert px vs flag px {((pa/f1['px'])-1)*100:+.0f}%; "
              f"peak {peak:.3g} = {((peak/f1['px'])-1)*100:+.0f}% from flag; max6h {f1['max6h']:+.0f}% FP={f1['fp']}")
    else:
        print(f"{s}: no flag")
    if VERBOSE:
        for x in fl[1:]: print("   reflag", fmt(x["t"]), round(x["max6h"]), x["fp"])

pick = json.load(open(B / "bt_pick.json"))
names = {p["mint"]: p for p in pick["pick"]}
coins = flags = hit100 = hit50 = fp = fp15n = 0; flagged_coins = 0; rows = []
for f in (B / "bt_cache").glob("*.json"):
    m = f.stem
    c = json.loads(f.read_text())
    if len(c) < 3: continue
    coins += 1
    fl = run_coin(c)
    if fl: flagged_coins += 1
    for x in fl:
        flags += 1; hit100 += x["max6h"] >= 100; hit50 += x["hit50"]; fp += x["fp"]; fp15n += x["fp15"]
        rows.append((names.get(m, {}).get("symbol"), fmt(x["t"]), x["score"], round(x["max6h"]), x["fp"]))
print(f"sample coins={coins} flagged_coins={flagged_coins} flags={flags} hit+100%/6h={hit100} hit+50%-before-stop={hit50} "
      f"stop(-30% first)={fp} neither={flags-hit50-fp} | live-style: -15% before +20% = {fp15n}/{flags}")
if VERBOSE:
    for r in sorted(rows, key=lambda r: -r[3]): print("  ", r)
