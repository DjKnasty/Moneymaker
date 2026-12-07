# Store Director checklist

Apply this before reporting to Thomas. `manager/review.py` is the same list in code. The verdict is one pass or fail per rule, then the approval list. A sample is `examples/director-verdict.sample.json`.

## Rules

1. **ip_marks.** No copyrighted or trademarked marks or characters. The word list in `config/blocked_marks.json` is a tripwire. A clean scan is not a legal clearance. Look at the pixels.
2. **profit.** At least $5 after Printify production cost, shipping, and Shopify fees. Inputs come from `config/pricing.example.json` until a gitignored `config/pricing.local.json` replaces them. The example numbers are placeholders, not the shop's books. `manager/profit_calculator.py` prints the gate.
3. **facebook_ads.** Facebook placements only, on Business ad account `1125685287022520` (`config/ads.json`). An environment override that names a different account fails this rule.
4. **branding.** The store name stays off the art unless the job says `branding: allowed`.
5. **drafts_only.** Shopify status `draft`. No sales channel. No publish call. The `celestial-paintings` tag stays off new drafts. Those existing products are left alone.

## Needs Thomas's approval

- Publish any draft or add a sales channel.
- Put branding on the art.
- Look at the image pixels before publish.
- Clear a failed rule before another apply.

Overall `pass` means the five rules passed. It does not mean the product is live.
