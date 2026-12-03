#!/usr/bin/env python3
"""Fetch 5m OHLCV for backtest sample. Polite: avoids the live scanner's :00/:15/:30/:45 windows."""
import json, time, random, urllib.request, datetime as dt
from pathlib import Path
B = Path(__file__).resolve().parent
C = B / "bt_cache"
UA = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}

def get(u):
    r = urllib.request.Request(u, headers=UA)
    return json.load(urllib.request.urlopen(r, timeout=30))

def guard():
    while True:
        m = dt.datetime.now().minute % 15
        s = dt.datetime.now().second
        if m in (14,) and s > 30 or m in (0, 1, 2):
            time.sleep(10); continue
        return

sample = json.load(open(B.parent / "early/sample_mints.json"))
random.seed(7)
passes = [s for s in sample if s["status"] == "pass" or s.get("ever_pass")]
others = [s for s in sample if s not in passes]
pick = passes + random.sample(others, min(130, len(others)))
mints = [s["mint"] for s in pick]
pairs = {}
for i in range(0, len(mints), 30):
    guard()
    d = get("https://api.dexscreener.com/tokens/v1/solana/" + ",".join(mints[i:i+30]))
    for p in d:
        m = p["baseToken"]["address"]
        liq = (p.get("liquidity") or {}).get("usd") or 0
        if m not in pairs or liq > pairs[m][1]:
            pairs[m] = (p["pairAddress"], liq, p.get("dexId"), p.get("pairCreatedAt"))
    time.sleep(1)
json.dump({"pick": pick, "pairs": pairs}, open(B / "bt_pick.json", "w"))
n = 0
for s in pick:
    m = s["mint"]
    if m not in pairs: continue
    out = C / f"{m}.json"
    if out.exists(): continue
    guard()
    try:
        d = get(f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{pairs[m][0]}/ohlcv/minute?aggregate=5&limit=1000&currency=usd")
        out.write_text(json.dumps(d["data"]["attributes"]["ohlcv_list"]))
        n += 1
    except Exception as e:
        print("err", m, e, flush=True)
        if "429" in str(e): time.sleep(30)
    time.sleep(2.4)
print("done", n, flush=True)
