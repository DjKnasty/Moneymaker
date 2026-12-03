# Early-mover lane (shadow only)

`early_lane.py` looks for young Solana meme pools whose flow is speeding up, before the 15-minute lite
scanner's lanes see them. It is **shadow only**: it writes `early_shadow.jsonl`, never POSTs the webhook,
never trades, never touches a wallet, and does not change momentum-v2, `risk_rules.json`, `POSITION_OPEN`
or any routine. Approved by Thomas 2026-12-02 ("go"); go-live only on his say-so after a shadow review.

## How it runs
- Separate loop with its own pid files: `start_early.sh` / `stop_early.sh` (`early_wrapper.pid`, `early_lane.pid`, log `early_lane.log`).
- Every 5 min at :02:30, :07:30, ... (offset so it never hits GeckoTerminal at the same time as scan_lite at :00/:15/:30/:45).
- Discovery: GeckoTerminal new_pools (6 pages), trending 5m and 1h (2 pages each), DexScreener latest boosts + profiles.
- Refresh: DexScreener tokens batch (price, liq, FDV, vol m5/h1/h6, price change, buy/sell counts) every cycle; history kept in `early_state.json`.
- Finalists (PV score >= 40, max 6 per cycle): GeckoTerminal holders count (holder growth/min) and unique buyers/sellers (15m), then the same safety stack as scan_lite (RugCheck + public RPC: mint/freeze revoked, LP >= 90% locked/burned, no honeypot/danger, tax < 5%, no live fee authority/transfer hook).

## Prefilter
Pool age 10 min-4 h; liquidity $12K-$3M; FDV $25K-$5M; 1h volume >= $10K; DEX in pumpswap/raydium/meteora/orca family.

## Score
Price/volume half (backtested):
- 5m volume vs hour average: >= 2.0x +15, >= 1.3x +9, >= 1.0x +4
- 1h volume vs 6h average (pools under 90 min: 1h vol >= $20K counts as 2.0x): >= 2.0x +15, >= 1.3x +8
- 1h volume: >= $40K +10, >= $15K +5
- momentum: h1 >= +20% and m15 >= +3% -> +15; h1 >= +5% -> +6
- at/near 1h high (within 3%) with m15 up: +10
- dumping now (m5 <= -12% or m15 <= -20%): -15; h1 > +500%: -5

Flow half (live only, shadow-validated):
- unique buyers/sellers 15m: >= 1.3 +8, >= 1.1 +4; lopsided (>= 50 buyers and > 8x sellers, bot/bundle-like) -5
- buy-count acceleration (5m x 12 vs 1h): >= 1.5x +8, >= 1.1x +4
- liquidity +15% over ~30 min: +6
- holders >= 2/min +8, >= 0.7/min +4

Alert (shadow): PV >= 50 and total >= 60 and safety passes. Dedupe 6 h. `safety_fail` finalists are also logged.

## Check it
    tail -5 /workspace/memescan/lite/early_lane.log            # one 'cycle ...' line every 5 min
    cat /workspace/memescan/lite/early_wrapper.pid /workspace/memescan/lite/early_lane.pid
    /usr/bin/python3 /workspace/memescan/lite/early_lane.py --eval   # each alert's max 1h/6h and min 6h after the flag

## Known limits
- The box appears to pause when no agent session is active; any loop (this one and scan_lite) is dark then.
- Backtest covers only the price/volume half; see `early/backtest_report.md`.
