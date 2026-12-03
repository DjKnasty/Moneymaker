#!/usr/bin/env python3
"""Early-mover lane for Solana meme coins (SHADOW ONLY).

Goal: flag young coins whose flow is accelerating BEFORE the main lite scanner sees them.
- Read-only. Never signs, never trades, never touches a wallet, never POSTs a webhook.
- Writes alerts to early_shadow.jsonl and state to early_state.json only.
- Live momentum-v2 rules, risk_rules.json, POSITION_OPEN and routines are untouched.
- Free public APIs only: GeckoTerminal, DexScreener, RugCheck, public Solana RPC (via scan_lite helpers).

Usage:
  early_lane.py --once           one cycle
  early_lane.py --loop           every 5 minutes at :02:30/:07:30/... (offset from scan_lite slots)
  early_lane.py --eval           score past alerts against what price did afterwards
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import signal
import sys
import time
import traceback
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import scan_lite as SL  # noqa: E402  (helpers only: rugcheck_report, onchain_mint, hidden_fee, antirug)

ET = ZoneInfo("America/New_York")
GT = "https://api.geckoterminal.com/api/v2/networks/solana"
DEX_TOKENS_V1 = "https://api.dexscreener.com/tokens/v1/solana/"
DEX_BOOSTS = "https://api.dexscreener.com/token-boosts/latest/v1"
DEX_PROFILES = "https://api.dexscreener.com/token-profiles/latest/v1"
UA = {"User-Agent": "Mozilla/5.0 (memescan-early)", "Accept": "application/json"}

SHADOW = BASE / "early_shadow.jsonl"
STATE = BASE / "early_state.json"
LOG = BASE / "early_lane.log"
PID = BASE / "early_lane.pid"
STOP = BASE / "EARLY_STOP"

# ---- prefilters (wider than live lanes on purpose: this lane is about being early)
AGE_MIN_MIN = 10            # minutes since pool creation
AGE_MAX_H = 4              # backtest: high scores after 4h stopped out 77% of the time (n=13) vs 15-39% under 4h
LIQ_MIN = 12_000            # live lanes use $30K; WEIRDCORE sat at $24-28K for 3h before passing
LIQ_MAX = 3_000_000
FDV_MIN = 25_000
FDV_MAX = 5_000_000
VOL_H1_MIN = 10_000
WATCH_DROP_LIQ = 5_000      # drop from watchlist after 30m if liq stays under this
OK_DEX = {"pumpswap", "raydium", "raydium-clmm", "raydium-cp", "meteora", "meteora-damm-v2",
          "meteora-dlmm", "orca", "launchlab", "raydium-launchlab", "boop", "moonshot"}

# ---- score thresholds (see README_EARLY.md and early/backtest_report.md)
PV_MIN = 50                 # price/volume half (backtested on 5m OHLCV, see early/backtest_report.md)
TOTAL_MIN = 60              # PV + flow half (buyers/holders/liquidity: live-only, shadow-validated)
PRESCORE_FOR_CHECKS = 40    # only pools at/above this PV get holders + safety lookups
MAX_CHECKS_PER_CYCLE = 6
DEDUPE_H = 6
GT_SPACING_S = 2.2
NEW_POOL_PAGES = 6        # ~20 pools/page; Solana makes ~200 new pools per 5 min, so this samples the newest few minutes
INTERVAL_MIN = 5
OFFSET_S = 150              # run at hh:m2:30 / hh:m7:30 so we never collide with scan_lite at :00/:15/:30/:45

_stop = False
_last_gt = 0.0


def now_et():
    return dt.datetime.now(ET)


def log(msg):
    line = f"{now_et().isoformat(timespec='seconds')} {msg}"
    with open(LOG, "a") as f:
        f.write(line + "\n")
    if sys.stdout.isatty():
        print(line, flush=True)


def fnum(v, d=0.0):
    try:
        return float(v) if v not in (None, "") else d
    except (TypeError, ValueError):
        return d


def http_json(url, tries=2, timeout=25):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as f:
                raw = f.read()
                return json.loads(raw) if raw else None
        except Exception as e:
            last = e
            if "429" in str(e):
                time.sleep(20)
            elif i < tries - 1:
                time.sleep(2)
    raise last


def gt(path):
    global _last_gt
    wait = GT_SPACING_S - (time.time() - _last_gt)
    if wait > 0:
        time.sleep(wait)
    try:
        return http_json(GT + path)
    finally:
        _last_gt = time.time()


# ------------------------------------------------------------------ state
def load_state():
    try:
        return json.loads(STATE.read_text())
    except Exception:
        return {"watch": {}, "holders": {}, "alerted": {}, "safety": {}}


def save_state(st):
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(st))
    tmp.replace(STATE)


# ------------------------------------------------------------------ discovery
def _pool_rec(p, src):
    a = p.get("attributes") or {}
    rel = p.get("relationships") or {}
    tok = ((rel.get("base_token") or {}).get("data") or {}).get("id", "").split("_", 1)[-1]
    dex = ((rel.get("dex") or {}).get("data") or {}).get("id")
    if not tok or tok in SL.SKIP_MINTS:
        return None
    sym = (a.get("name") or "?").split("/")[0].strip()
    if sym.upper() in SL.SKIP_SYMS:
        return None
    return {"pool": a.get("address"), "mint": tok, "symbol": sym, "dex": dex,
            "created": a.get("pool_created_at"), "src": src}


def discover(st):
    """Add fresh / trending pools to the watchlist. Returns count added."""
    found = []
    for page in range(1, NEW_POOL_PAGES + 1):
        try:
            d = gt(f"/new_pools?page={page}")
        except Exception as e:
            log(f"new_pools p{page} fail: {e}")
            break
        for p in (d or {}).get("data") or []:
            r = _pool_rec(p, "new")
            if r and r["dex"] in OK_DEX:
                found.append(r)
    for dur, pages in (("5m", 2), ("1h", 2)):
        for page in range(1, pages + 1):
            try:
                d = gt(f"/trending_pools?duration={dur}&page={page}")
            except Exception as e:
                log(f"trending {dur} p{page} fail: {e}")
                break
            for p in (d or {}).get("data") or []:
                r = _pool_rec(p, f"trend_{dur}")
                if r and r["dex"] in OK_DEX:
                    found.append(r)
    # DexScreener boosts + profiles (mint only) -> best pair
    mints = []
    for url in (DEX_BOOSTS, DEX_PROFILES):
        try:
            d = http_json(url)
            for x in d if isinstance(d, list) else []:
                if str(x.get("chainId")).lower() == "solana" and x.get("tokenAddress"):
                    mints.append(x["tokenAddress"])
        except Exception as e:
            log(f"dex list fail: {e}")
    mints = [m for m in dict.fromkeys(mints) if not any(w.get("mint") == m for w in st["watch"].values())]
    for i in range(0, len(mints), 30):
        try:
            d = http_json(DEX_TOKENS_V1 + ",".join(mints[i:i + 30]))
        except Exception as e:
            log(f"dex tokens fail: {e}")
            continue
        best = {}
        for p in d or []:
            m = (p.get("baseToken") or {}).get("address")
            liq = fnum((p.get("liquidity") or {}).get("usd"))
            if m and (m not in best or liq > best[m][0]):
                best[m] = (liq, p)
        for m, (_, p) in best.items():
            if p.get("dexId") in OK_DEX and p.get("pairCreatedAt"):
                c = dt.datetime.fromtimestamp(p["pairCreatedAt"] / 1000, dt.timezone.utc).isoformat()
                found.append({"pool": p["pairAddress"], "mint": m, "symbol": (p.get("baseToken") or {}).get("symbol") or "?",
                              "dex": p.get("dexId"), "created": c, "src": "dex_list"})
    added = 0
    now = time.time()
    for r in found:
        if not r.get("pool") or not r.get("created"):
            continue
        try:
            age_h = (now - dt.datetime.fromisoformat(r["created"].replace("Z", "+00:00")).timestamp()) / 3600
        except Exception:
            continue
        if age_h > AGE_MAX_H:
            continue
        w = st["watch"].get(r["pool"])
        if w is None:
            st["watch"][r["pool"]] = {**r, "added": now, "snaps": []}
            added += 1
        elif r["src"] not in w["src"]:
            w["src"] = w["src"] + "," + r["src"]
    return added


# ------------------------------------------------------------------ refresh + features
def refresh(st):
    """Snapshot every watched pool via DexScreener (300 req/min free; GeckoTerminal is kept for discovery)."""
    by_mint = {}
    for pool, w in st["watch"].items():
        by_mint.setdefault(w["mint"], []).append(pool)
    mints = list(by_mint)
    now = time.time()
    for i in range(0, len(mints), 30):
        chunk = mints[i:i + 30]
        try:
            d = http_json(DEX_TOKENS_V1 + ",".join(chunk))
        except Exception as e:
            log(f"dex refresh fail: {e}")
            continue
        for p in d or []:
            w = st["watch"].get(p.get("pairAddress"))
            if not w:
                continue
            tx = p.get("txns") or {}
            snap = {
                "t": now,
                "px": fnum(p.get("priceUsd")),
                "liq": fnum((p.get("liquidity") or {}).get("usd")),
                "fdv": fnum(p.get("fdv")),
                "mc": fnum(p.get("marketCap")),
                "vol": {k: fnum((p.get("volume") or {}).get(k)) for k in ("m5", "h1", "h6", "h24")},
                "pc": {k: fnum((p.get("priceChange") or {}).get(k)) for k in ("m5", "h1", "h6", "h24")},
                "tx": {k: {kk: int(fnum((tx.get(k) or {}).get(kk))) for kk in ("buys", "sells")} for k in ("m5", "h1")},
            }
            w["symbol"] = (p.get("baseToken") or {}).get("symbol") or w.get("symbol")
            w["snaps"] = (w.get("snaps") or [])[-23:] + [snap]
        time.sleep(0.3)
    # prune
    for pool in list(st["watch"]):
        w = st["watch"][pool]
        try:
            age_h = (now - dt.datetime.fromisoformat(w["created"].replace("Z", "+00:00")).timestamp()) / 3600
        except Exception:
            age_h = 99
        last = (w.get("snaps") or [{}])[-1]
        if age_h > AGE_MAX_H or (age_h > 0.5 and fnum(last.get("liq")) < WATCH_DROP_LIQ):
            del st["watch"][pool]


def gt_unique_traders(pool):
    """Unique buyers/sellers for one finalist pool (GeckoTerminal)."""
    try:
        d = gt(f"/pools/{pool}")
        tx = (((d or {}).get("data") or {}).get("attributes") or {}).get("transactions") or {}
        return {k: {kk: int(fnum((tx.get(k) or {}).get(kk))) for kk in ("buyers", "sellers")} for k in ("m5", "m15", "h1")}
    except Exception as e:
        log(f"gt pool {pool[:6]} fail: {e}")
        return None


def pv_score(f):
    """Price/volume half (max ~70). Inputs available both live and from 5m OHLCV (backtest)."""
    s, why = 0, []
    v5, vh1, vh6 = f["vol_m5"], f["vol_h1"], f["vol_h6"]
    base5 = max(vh1 / 12.0, 1.0)
    va5 = v5 / base5
    if va5 >= 2.0:
        s += 15; why.append(f"5m vol {va5:.1f}x hour avg")
    elif va5 >= 1.3:
        s += 9; why.append(f"5m vol {va5:.1f}x")
    elif va5 >= 1.0:
        s += 4
    if f["age_min"] >= 90 and vh6 > 0:
        vah = vh1 / max(vh6 / 6.0, 1.0)
    else:
        vah = 2.0 if vh1 >= 20_000 else 1.0   # brand-new pool: no 6h baseline, judge by absolute flow
    if vah >= 2.0:
        s += 15; why.append(f"1h vol {vah:.1f}x 6h avg")
    elif vah >= 1.3:
        s += 8
    if vh1 >= 40_000:
        s += 10; why.append(f"1h vol ${vh1/1000:.0f}K")
    elif vh1 >= 15_000:
        s += 5
    if f["pc_h1"] >= 20 and f["pc_m15"] >= 3:
        s += 15; why.append(f"h1 +{f['pc_h1']:.0f}%, m15 +{f['pc_m15']:.0f}%")
    elif f["pc_h1"] >= 5:
        s += 6
    if f.get("breakout"):
        s += 10; why.append("at/near 1h high")
    if f["pc_m5"] <= -12 or f["pc_m15"] <= -20:
        s -= 15; why.append("dumping now")
    if f["pc_h1"] > 500:
        s -= 5; why.append("very extended")
    return s, why


def flow_score(f):
    """Flow half (max 30): unique buyers vs sellers (GT, 15m), buy-count acceleration (DexScreener),
    liquidity growth over ~30m, holder growth per minute. Live-only (no free history to backtest)."""
    s, why = 0, []
    b15, s15 = f.get("buyers_m15"), f.get("sellers_m15")
    if b15 is not None and s15 is not None and b15 >= 50 and b15 > 8 * max(s15, 1):
        s -= 5; why.append(f"lopsided buyers/sellers {b15}/{s15} (bot/bundle-like)")
    elif b15 is not None and s15:
        r = b15 / s15
        if r >= 1.3:
            s += 8; why.append(f"unique buyers/sellers 15m {b15}/{s15}")
        elif r >= 1.1:
            s += 4
    elif f.get("sells_h1"):
        if f["buys_h1"] / f["sells_h1"] >= 1.2:
            s += 4; why.append(f"buys/sells 1h {f['buys_h1']}/{f['sells_h1']}")
    if f.get("buys_h1"):
        acc = (f.get("buys_m5") or 0) * 12 / f["buys_h1"]
        if acc >= 1.5:
            s += 8; why.append(f"buy-count accel {acc:.1f}x")
        elif acc >= 1.1:
            s += 4
    lg = f.get("liq_growth")
    if lg and lg >= 1.15:
        s += 6; why.append(f"liq +{(lg-1)*100:.0f}% /30m")
    hr = f.get("holders_per_min")
    if hr is not None:
        if hr >= 2.0:
            s += 8; why.append(f"holders +{hr:.1f}/min")
        elif hr >= 0.7:
            s += 4
    return s, why


def features(w):
    snaps = w.get("snaps") or []
    if not snaps:
        return None
    c = snaps[-1]
    created = dt.datetime.fromisoformat(w["created"].replace("Z", "+00:00")).timestamp()
    age_min = (c["t"] - created) / 60
    prev = [s for s in snaps[:-1] if s["px"]]
    hist_px = [s["px"] for s in prev if c["t"] - s["t"] <= 3600]
    ago15 = [s for s in prev if 600 <= c["t"] - s["t"] <= 1500]
    pc_m15 = (c["px"] / ago15[-1]["px"] - 1) * 100 if ago15 else c["pc"]["m5"]
    if hist_px:
        breakout = c["px"] >= 0.97 * max(hist_px) and pc_m15 > 0
    else:
        breakout = c["pc"]["m5"] > 0 and c["pc"]["h1"] >= c["pc"]["m5"]
    old = [s for s in prev if 1500 <= c["t"] - s["t"] <= 2700]
    liq_growth = (c["liq"] / old[0]["liq"]) if old and old[0]["liq"] else None
    return {
        "age_min": age_min, "px": c["px"], "liq": c["liq"], "fdv": c["fdv"] or c["mc"],
        "vol_m5": c["vol"]["m5"], "vol_h1": c["vol"]["h1"], "vol_h6": c["vol"]["h6"],
        "pc_m5": c["pc"]["m5"], "pc_m15": pc_m15, "pc_h1": c["pc"]["h1"], "pc_h24": c["pc"]["h24"],
        "buys_m5": c["tx"]["m5"]["buys"], "buys_h1": c["tx"]["h1"]["buys"], "sells_h1": c["tx"]["h1"]["sells"],
        "breakout": breakout, "liq_growth": liq_growth,
    }


def prefilter(f):
    r = []
    if f["age_min"] < AGE_MIN_MIN:
        r.append("too fresh")
    if f["age_min"] > AGE_MAX_H * 60:
        r.append("too old")
    if not (LIQ_MIN <= f["liq"] <= LIQ_MAX):
        r.append(f"liq {f['liq']:.0f}")
    if not (FDV_MIN <= (f["fdv"] or 0) <= FDV_MAX):
        r.append(f"fdv {f['fdv']:.0f}")
    if f["vol_h1"] < VOL_H1_MIN:
        r.append(f"vol_h1 {f['vol_h1']:.0f}")
    return r


# ------------------------------------------------------------------ holders + safety
def holders_rate(st, mint):
    try:
        d = gt(f"/tokens/{mint}/info")
        cnt = ((((d or {}).get("data") or {}).get("attributes") or {}).get("holders") or {}).get("count")
    except Exception as e:
        log(f"holders {mint[:6]} fail: {e}")
        return None, None
    if cnt is None:
        return None, None
    h = st["holders"].setdefault(mint, [])
    now = time.time()
    h.append([now, cnt])
    st["holders"][mint] = h[-12:]
    prev = [x for x in h if now - x[0] >= 240]
    if not prev:
        return cnt, None
    t0, c0 = prev[-1]
    return cnt, (cnt - c0) / max((now - t0) / 60, 1)


def safety(st, mint, pool):
    cache = st["safety"].get(mint)
    if cache and time.time() - cache["t"] < 1800:
        return cache["fails"], cache["checks"]
    try:
        rc = SL.rugcheck_report(mint, pool)
    except Exception as e:
        return [f"rugcheck error {str(e)[:60]}"], {}
    try:
        oc = SL.onchain_mint(mint)
    except Exception:
        oc = None
    hf = SL.hidden_fee(rc, oc)
    fails, checks = SL.antirug({"pool": pool}, rc, oc, hf)
    checks["holders_rc"] = rc.get("totalHolders")
    st["safety"][mint] = {"t": time.time(), "fails": fails, "checks": checks}
    return fails, checks


def live_scanner_seen(mint):
    """Has the main lite scanner already passed this mint (alerted.json)?"""
    try:
        a = json.loads((BASE / "alerted.json").read_text())
        return mint in json.dumps(a)
    except Exception:
        return None


# ------------------------------------------------------------------ cycle
def cycle():
    t0 = time.time()
    st = load_state()
    added = discover(st)
    refresh(st)
    scored = []
    for pool, w in st["watch"].items():
        f = features(w)
        if not f:
            continue
        pre = prefilter(f)
        pv, why = pv_score(f)
        if pre:
            continue
        scored.append((pv, pool, w, f, why))
    scored.sort(key=lambda x: -x[0])
    checks_done = alerts = 0
    now = time.time()
    st["alerted"] = {m: t for m, t in st["alerted"].items() if now - t < DEDUPE_H * 3600}
    for pv, pool, w, f, why in scored:
        if pv < PRESCORE_FOR_CHECKS or checks_done >= MAX_CHECKS_PER_CYCLE:
            break
        mint = w["mint"]
        if mint in st["alerted"]:
            continue
        checks_done += 1
        cnt, rate = holders_rate(st, mint)
        f["holders"], f["holders_per_min"] = cnt, rate
        ut = gt_unique_traders(pool)
        if ut:
            f["buyers_m15"], f["sellers_m15"] = ut["m15"]["buyers"], ut["m15"]["sellers"]
        fl, why2 = flow_score(f)
        total = pv + fl
        status = "watch"
        fails, chk = [], {}
        if pv >= PV_MIN and total >= TOTAL_MIN:
            fails, chk = safety(st, mint, pool)
            status = "alert" if not fails else "safety_fail"
        rec = {
            "ts": now_et().isoformat(timespec="seconds"), "status": status, "mint": mint, "pool": pool,
            "symbol": w["symbol"], "dex": w["dex"], "src": w["src"], "age_min": round(f["age_min"], 1),
            "px": f["px"], "liq": round(f["liq"]), "fdv": round(f["fdv"] or 0), "vol_h1": round(f["vol_h1"]),
            "pc_m15": round(f["pc_m15"], 1), "pc_h1": f["pc_h1"], "buyers_m15": f.get("buyers_m15"), "sellers_m15": f.get("sellers_m15"), "pc_h24": f["pc_h24"], "holders": cnt,
            "holders_per_min": None if rate is None else round(rate, 2),
            "score_pv": pv, "score_flow": fl, "score": total, "why": why + why2,
            "safety_fails": fails, "checks": chk, "live_scanner_alerted": live_scanner_seen(mint),
            "mode": "shadow",
        }
        if status == "alert":
            st["alerted"][mint] = now
            alerts += 1
        if status in ("alert", "safety_fail"):
            with open(SHADOW, "a") as fh:
                fh.write(json.dumps(rec) + "\n")
    save_state(st)
    log(f"cycle watch={len(st['watch'])} added={added} eligible={len(scored)} checked={checks_done} "
        f"alerts={alerts} top={[(round(x[0]), x[2]['symbol']) for x in scored[:5]]} runtime_s={time.time()-t0:.1f}")


# ------------------------------------------------------------------ eval
def evaluate():
    """For each past alert, what did price do over the next 1h/6h (GeckoTerminal 5m OHLCV)?"""
    if not SHADOW.exists():
        print("no alerts yet")
        return
    rows = [json.loads(l) for l in SHADOW.read_text().splitlines() if l.strip()]
    rows = [r for r in rows if r["status"] == "alert"]
    out = []
    for r in rows:
        t = dt.datetime.fromisoformat(r["ts"]).timestamp()
        try:
            d = gt(f"/pools/{r['pool']}/ohlcv/minute?aggregate=5&limit=1000&currency=usd")
            c = sorted(d["data"]["attributes"]["ohlcv_list"])
        except Exception as e:
            print("eval fail", r["symbol"], e)
            continue
        after = [x for x in c if x[0] >= t]
        if not after:
            continue
        p = r["px"]
        def mx(h):
            xs = [x[2] for x in after if x[0] <= t + h * 3600]
            return (max(xs) / p - 1) * 100 if xs else None
        def mn(h):
            xs = [x[3] for x in after if x[0] <= t + h * 3600]
            return (min(xs) / p - 1) * 100 if xs else None
        out.append((r["ts"][5:16], r["symbol"], r["score"], mx(1), mx(6), mn(6)))
    for o in out:
        print(o[0], o[1], o[2], "max1h %s max6h %s min6h %s" % tuple(None if v is None else f"{v:+.0f}%" for v in o[3:]))
    hits = sum(1 for o in out if o[4] is not None and o[4] >= 100)
    print(f"alerts={len(out)} hit(+100% within 6h)={hits}")


# ------------------------------------------------------------------ loop
def _sig(signum, frame):
    global _stop
    _stop = True


def loop():
    signal.signal(signal.SIGTERM, _sig)
    signal.signal(signal.SIGINT, _sig)
    PID.write_text(str(os.getpid()))
    log(f"early lane loop started pid={os.getpid()} (shadow only)")
    try:
        while not _stop:
            n = time.time()
            period = INTERVAL_MIN * 60
            nxt = (n - OFFSET_S) // period * period + period + OFFSET_S
            while not _stop and time.time() < nxt:
                time.sleep(min(5, max(0.1, nxt - time.time())))
            if _stop:
                break
            if STOP.exists():
                break
            try:
                cycle()
            except Exception:
                log("cycle error:\n" + traceback.format_exc())
    finally:
        try:
            if PID.read_text().strip() == str(os.getpid()):
                PID.unlink()
        except Exception:
            pass
        log("early lane loop stopped")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--loop", action="store_true")
    ap.add_argument("--eval", action="store_true")
    a = ap.parse_args()
    if a.eval:
        evaluate()
    elif a.loop:
        loop()
    else:
        cycle()


if __name__ == "__main__":
    main()
