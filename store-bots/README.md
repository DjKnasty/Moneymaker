# Store bots — Vintage Plate Co.

Specialist bots for the print-on-demand line on Shopify `bhaeqw-9z`, fulfilled by Printify (Matte Vertical Posters and 11oz mugs). Store Director is the manager. It is an external assistant. This folder is the contract and the runnable dry-run. The read-first note is [HANDOFF.md](../HANDOFF.md) at the repo root. That file is what ChatGPT reads on `main`.

The existing celestial line (tag `celestial-paintings`) stays as it is. These bots create new feel-good drafts and do not edit that line. Nightlens is untouched.

## Architecture

```mermaid
flowchart TD
  director[Store Director]
  research[research]
  design[design checks and original wording]
  upload[upload drafts]
  chatgpt[ChatGPT images]
  job[jobs/YYYY-MM-DD-am or pm]
  images[Drive subfolder or incoming/job]
  drafts[Shopify drafts]

  director -->|6:00 AM and 9:00 PM ET| images
  images --> design
  design --> upload
  upload --> drafts
  director --> research
  research --> design
  design --> job
  job -->|about 7:00 AM and 10:00 PM ET| chatgpt
  chatgpt --> images
```

Research writes structures. Design turns one structure into original wording and checks images. Upload builds Shopify draft payloads. Store Director writes the ChatGPT job and applies the checklist in [manager/CHECKLIST.md](manager/CHECKLIST.md). ChatGPT makes the images. The twice-daily sweep is in [SWEEP.md](SWEEP.md).

## Schedule

America/New_York.

| Clock | Who | What |
| --- | --- | --- |
| 6:00 AM | Store Director | Morning sweep, then `jobs/YYYY-MM-DD-am.md` |
| about 7:00 AM | ChatGPT | Images for the open morning job. The owner sets this clock in ChatGPT |
| 9:00 PM | Store Director | Evening sweep, then `jobs/YYYY-MM-DD-pm.md` |
| about 10:00 PM | ChatGPT | Images for the open evening job |

## How to run

From this directory, with Python 3.11+. No packages to install. The default is a dry run. Missing tokens stay a dry run.

```bash
python3 bots/research/research.py --date 2026-12-07 --slot am
python3 bots/design/design.py --date 2026-12-07 --slot am --mode next
python3 bots/design/design.py --date 2026-12-07 --slot am --mode incoming
python3 bots/upload/upload.py --date 2026-12-07 --slot am --from incoming
python3 manager/profit_calculator.py
python3 manager/review.py --date 2026-12-07 --slot am
python3 sweep.py --date 2026-12-07 --slot am
python3 self_check.py
```

`sweep.py` is the Store Director pass: check images, dry-run upload, research, write the next open job, then the checklist. `--apply` asks upload to create drafts. The script still refuses a publish call. Without `SHOPIFY_ADMIN_TOKEN`, `PRINTIFY_API_TOKEN`, and `PRINTIFY_SHOP_ID`, `--apply` writes the payloads and sends nothing.

Copy `.env.example` to `.env` on the machine that applies. Real prices and Printify provider ids go in `config/pricing.local.json` and `config/catalog.local.json`. Both are gitignored. The committed pricing file is placeholder figures for the calculator.

An update note plus a line on the root `HANDOFF.md` log:

```bash
python3 append_update.py --bot chatgpt --phase finished \
  --did "Images for 2026-12-07-am are in Drive." \
  --in-progress "None." \
  --next "Store Director runs design checks and draft upload."
```

## Handoff

Each specialist writes `handoffs/YYYY-MM-DD/<bot>-<slot>.json` with status, inputs, outputs, file paths, and open questions. The cross-bot record that gets committed is the job file and the update note. JSON under `handoffs/` and payloads under `output/` stay untracked because a local price sheet can land there.

Store Director reads the checklist and leaves a verdict at `handoffs/YYYY-MM-DD/director-verdict-<slot>.json`. A sample verdict is in `examples/director-verdict.sample.json`. Pass or fail is one line per rule. Publish, branding, and a look at the pixels stay on Thomas's approval list even when the rules pass.

## Ads

Facebook placements only, on Business ad account `1125685287022520` (`config/ads.json`). No budget is stored here.
