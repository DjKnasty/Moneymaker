# Job template

Live jobs are named `YYYY-MM-DD-am.md` or `YYYY-MM-DD-pm.md`. This file is not a job. Status values are `open`, `in-progress`, `done`, and `uploaded`.

```markdown
---
status: open
date: YYYY-MM-DD
slot: am
audience: middle-aged and older women
branding: off
products: poster, mug_11oz
wording: The original line goes here.
title: Short original title
description: One original sentence for the product page.
---

# Feel-good print job YYYY-MM-DD-am

## Concept

Who it is for, the theme, and the layout. Original art only.

## Original wording

> The original line goes here.

## Sizes

- Poster: 2:3 at 5400x7200 pixels. If that exact size is not possible, make the largest 2:3 file you can. Keep the ratio.
- Mug wrap: 2475x1155 pixels.

## Style notes

Color, margins, and what stays off the sheet.

## Rules

- Original art, and the original wording above.
- No logo.
- Branding on the art is off unless `branding: allowed` is in the front matter.
- No copyrighted or trademarked marks or characters.
- Provenance URLs are a record of where structures came from. They are not a brief to trace a listing.

## Images

- Drive folder: VPC Store Bots - ChatGPT Images
- Drive: https://drive.google.com/drive/folders/1hagBc9P3odR7BveTlmooBpYGnVbEznyK
- Drive subfolder: YYYY-MM-DD-am
- Repo folder: store-bots/incoming/YYYY-MM-DD-am/

## Status

Status: open
```

Change `status:` and `Status:` together.

```bash
python3 store-bots/set_job_status.py --date YYYY-MM-DD --slot am --status in-progress
```
