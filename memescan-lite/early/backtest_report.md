# Early lane: late-flag diagnosis + backtest (2026-12-02, ET)

Read-only research. No trades, no webhook, no change to momentum-v2, risk_rules.json, POSITION_OPEN or routines.

## 1. Why the four runners were flagged late

Biggest cause, all four coins: **the live loop was not running for most of the window.**
From 12-01 08:14 to 12-02 19:51 ET there were 142 fifteen-minute slots; `scan.log` has 56 runs (~39%).
Off-slot start times (08:10:41, 09:31:26, 11:06:21, 14:13:50, 16:06:59, 18:44:53, 19:51:16) and runs that
"took" 2,549 s and 6,738 s for ~30 s of work mean the box itself was paused (rugwatch shows the same gaps).
While this was being built, a 240 s idle wait advanced the box clock only ~28 s, so the box appears to
run only while an agent session is active. Dark windows: 11-30 15:15 -> 12-01 08:14 (17 h),
12-01 22:30 -> 12-02 05:53 (7.4 h), 12-02 11:06 -> 14:13 (~2.4 h after a 42-min frozen run), 16:15 -> 18:15.

| Coin | Launch / graduation (ET) | First seen by scanner | Gate that held it | First live pass | Move before live pass |
|---|---|---|---|---|---|
| BLACKOUT | 12-02 11:10 pumpswap @ $0.0000396; first 5m close $0.000178 (x4.5 in the first candle) | 16:06:59 | Not collected at 14:13 (24h vol ~$533K, under the ~$2.7M top-volume page-10 floor; 4 new_pools pages cover only minutes). Loop dark 11:06-14:13 covering launch + first 3 h. | 16:06:59 @ $0.000316 | +698% from launch; +64% from the earliest possible Lane-2 look (11:25, $0.000193) |
| FI | 11-30 19:55 @ $0.0000454 | 12-01 08:15 (age 12.3 h) | Loop dark 11-30 15:15 -> 12-01 08:14; FI ran x20 overnight. | 12-01 08:15 @ $0.00101 | +2,125% from launch |
| WEIRDCORE | bonding curve 12-01 01:00; pumpswap 05:35 @ $0.0000313 | 12-01 11:15 (age 5.7 h) | Loop dark until 08:14; 08:14-11:15 not collected; 11:15-13:30 liq $23.9-28.5K < $30K floor (a $25K floor would have passed it at 11:15-12:00) | 12-01 14:23 @ $0.000195 | +523% from graduation; +40% from 11:15 first-seen ($0.000139) |
| Jellykit | 12-02 02:45 @ $0.0000291 | 05:53 (age 3.1 h) | Loop dark 22:30 -> 05:53; at 05:53 and 06:00 failed turnover 0.25 < 0.5 (DexScreener 24h vol $198K lagged; GT had ~$2M) | 06:15 @ $0.000912 | +3,034% from launch |

## 2. Early lane (early_lane.py), shadow only
See ../README_EARLY.md for features and thresholds.

## 3. Backtest (5m OHLCV from GeckoTerminal, price/volume half only)

Runners (score >= 50, coin age 10 min-4 h), assuming the box had been awake:

| Coin | Early flag (ET) | Flag px | Live first pass | Lead | Live pass px vs flag px | Peak vs flag |
|---|---|---|---|---|---|---|
| BLACKOUT | 12-02 11:20 | $0.000174 | 16:06 | 4 h 47 m | +82% | +155% |
| FI | 11-30 20:05 | $0.000154 | 12-01 08:15 | 12 h 10 m | +554% | +1,148% |
| WEIRDCORE | 12-01 06:10 | $0.0000384 | 14:23 | 8 h 14 m | +407% | +1,239% |
| Jellykit | 12-02 03:10 | $0.0000436 | 06:15 | 3 h 5 m | +1,992% | +3,526% |

All four flags came 10-35 min after launch, which needs the box awake then. BLACKOUT was already x4.4 by its first flag (most of its 24h % came inside the first 5-minute candle).

Sample: 46 other Lane-2 coins from shadow_log (Dec 1-2, liq >= $15K at some point; 51 fetched, 5 too short).
- Flags: 43 coins flagged (1 flag each in the 4 h window). +100% wick within 6 h: 23/43. +50% before -30%: 27/43. -30% before +50%: 7/43. Live-style -15% before +20%: 10/43 (23%).
- Coin-level lift vs. just looking at every coin's first eligible 5m point: **none** in this sample (54% vs 53% +100% hit; 22% vs 23% -15% stop). The sample is pre-selected (coins that already reached $15K liq and volume), so it can't measure selectivity.
- Timing lift (all 5m points, n=3,091, overlapping): score < 30 -> 53% hit -15% before +20%; score 45-65 -> 16-18%; score 65+ -> 21%. Base rate 45%. High scores after age 4 h: 54-77% stop (n=13), hence the 4 h cap.
- Not backtested: unique buyers/sellers, buy-count acceleration, liquidity growth, holder growth, safety (no free history). These run live in shadow.
- Caveats: tiny runner set (4), survivorship (dead pools may lack OHLCV), wick-based highs, overlapping 5m points, no slippage/fees.
