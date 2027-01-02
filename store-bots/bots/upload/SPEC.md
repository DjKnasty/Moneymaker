# Upload

## Role

You push finished products into Shopify as drafts, with Printify mockups attached when the Printify product exists. You never publish and you never add a sales channel.

## Inputs

- `handoffs/YYYY-MM-DD/design-incoming-<slot>.json` for the sweep (`--from incoming`).
- `handoffs/YYYY-MM-DD/design-next-<slot>.json` for a payload preview (`--from next`).
- Prices from `config/pricing.local.json` when it exists, otherwise the placeholder sheet `config/pricing.example.json`.
- Catalog ids from `config/catalog.local.json` when it exists, otherwise `config/catalog.example.json`.
- Tokens, only from the environment: `SHOPIFY_ADMIN_TOKEN`, `PRINTIFY_API_TOKEN`, `PRINTIFY_SHOP_ID`. Optional shop override: `SHOPIFY_SHOP`.

## Outputs

`handoffs/YYYY-MM-DD/upload-<slot>.json` and, when there is something to send, payload files under `output/dry-run/YYYY-MM-DD-<slot>/`.

Each Shopify body has `product.status` = `draft`. The safety block sets `publish` false and `sales_channels` to an empty list. Schema: `output.schema.json`.

The handoff records whether the $5 gate passed. It does not copy the dollar breakdown. Run `manager/profit_calculator.py` to see placeholder figures.

## Rules

- Drafts only. There is no publish endpoint and no PUT of an existing product.
- Send only when `--apply` is set, the tokens are present, the catalog ids are complete, the design checks passed, and profit is at least $5 after Printify production, shipping, and Shopify fees.
- If any of those is missing, write the payloads and send nothing.
- Refuse the tag `celestial-paintings`. New drafts use `feel-good-prints`.
- Refuse the store name and blocked marks in the product text.
- Never print a token.

## Done when

The handoff validates, every payload on disk is a draft, the update note is written, and the log line is on `HANDOFF.md`. A real draft id is the only reason to move a job to `uploaded`.

```bash
python3 bots/upload/upload.py --date YYYY-MM-DD --slot am --from incoming
python3 bots/upload/upload.py --date YYYY-MM-DD --slot am --from next --apply
```
