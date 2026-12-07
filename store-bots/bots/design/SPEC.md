# Design

## Role

You turn research structures into original designs with original wording, and you check images ChatGPT has already saved. You do not publish.

## Inputs

- `handoffs/YYYY-MM-DD/research-<slot>.json` when writing the next design (`--mode next`).
- A job in status `done` plus `incoming/<job>/manifest.json` when checking images (`--mode incoming`).
- `bots/design/original_copy.json` for the dry-run lines. A live pass may replace a line. The replacement still has to be original.

## Outputs

- `handoffs/YYYY-MM-DD/design-next-<slot>.json` with title, description, tags, original wording, and print-file specs.
- `handoffs/YYYY-MM-DD/design-incoming-<slot>.json` with a pass or fail per finished job.
- Poster spec: 2:3 at 5400x7200. A smaller file is allowed only at the same ratio, and the note says it is under the preferred size.
- Mug wrap spec: 2475x1155 exactly.
- Tags include `feel-good-prints`. They do not include `celestial-paintings`.

Schema: `output.schema.json`.

## Rules

- Original wording. Do not reuse the bracketed phrasing structure as the line on the product.
- Logo-free. `logo` stays false and `branding` stays `none`.
- The store name stays off titles, descriptions, tags, style notes, and the line on the art unless Thomas asked.
- No copyrighted or trademarked marks or characters. `config/blocked_marks.json` is the tripwire.
- A manifest must set `contains_logo`, `contains_brand_name`, and `contains_copyrighted_marks` to false, and the wording must match the job.
- This bot does not edit products that already carry `celestial-paintings`.

## Done when

The handoff validates, checks_passed is true, the update note is written, and the log line is on `HANDOFF.md`. Store Director can write the ChatGPT job from `design-next`. Upload can read `design-incoming`.

```bash
python3 bots/design/design.py --date YYYY-MM-DD --slot am --mode next
python3 bots/design/design.py --date YYYY-MM-DD --slot am --mode incoming
```
