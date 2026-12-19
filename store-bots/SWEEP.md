# Sweep — Store Director and ChatGPT

Two hands-off passes a day. Store Director runs on its own scheduler around 6:00 AM and 9:00 PM ET. ChatGPT runs around 7:00 AM and 10:00 PM ET. The owner sets the ChatGPT clock in ChatGPT. Morning files use `am`. Evening files use `pm`.

The read-first file is `HANDOFF.md` at the repo root. This note is the sweep itself.

## 1. Store Director picks up images

Look for jobs in status `done`.

- Drive folder `VPC Store Bots - ChatGPT Images`: https://drive.google.com/drive/folders/1hagBc9P3odR7BveTlmooBpYGnVbEznyK
- Subfolder name matches the job file, for example `2026-12-07-am`.
- Repo copy, when ChatGPT committed the files: `store-bots/incoming/<job-stem>/` plus `manifest.json`.

Run design checks, then upload.

```bash
python3 bots/design/design.py --mode incoming
python3 bots/upload/upload.py --from incoming
```

Upload creates Shopify drafts only, and only when profit is at least $5 after Printify production cost, shipping, and Shopify fees. It never publishes and never adds a sales channel. With `--apply` and tokens present, a created product stays `draft`. Without tokens, the payloads are written under `output/` and nothing is sent. A dry run leaves the job at `done`. Status becomes `uploaded` only after a Shopify draft id exists.

Append an update when the pickup starts and when it finishes.

## 2. Store Director writes the next job

Research the next feel-good niche for buyers who are middle-aged and older women. Record structures and source URLs. Do not store a listing's art or exact wording. Design writes the original line. Then write `store-bots/jobs/YYYY-MM-DD-am.md` or `store-bots/jobs/YYYY-MM-DD-pm.md` with status `open`.

The job includes the concept, the original wording, poster size 2:3 at 5400x7200 (or the largest 2:3 file possible), mug wrap 2475x1155, style notes, and the no-logo / no-copyrighted-marks rule. Branding on the art stays off unless Thomas asked. If that job file already exists, leave it.

```bash
python3 sweep.py
```

That command runs pickup, research, the next job, and the checklist. It is a dry run unless `--apply` is passed.

## 3. ChatGPT makes the images

ChatGPT reads `HANDOFF.md`, then the newest files in `store-bots/updates/`, then this file. It takes the newest job whose status is `open`, ignores `TEMPLATE.md`, generates the images, and saves them in the Drive subfolder or in `store-bots/incoming/<job-stem>/`. It sets the job to `done` and appends its update before it stops.

If no job is open, it appends an update that says so and stops.

## 4. Both append a dated update

`store-bots/updates/YYYY-MM-DD-HHMM-<bot>.md`, plus one line under Log at the bottom of `HANDOFF.md`. The template is `store-bots/updates/TEMPLATE.md`.

## Job status

`open` → `in-progress` → `done` → `uploaded`

| Status | Who sets it | Meaning |
| --- | --- | --- |
| open | Store Director | ChatGPT can take it |
| in-progress | ChatGPT | Images are being made |
| done | ChatGPT | Images are in Drive or `incoming/` |
| uploaded | Store Director | A Shopify draft id exists |

The template with those four values is `store-bots/jobs/TEMPLATE.md`. Live files are only `YYYY-MM-DD-am.md` and `YYYY-MM-DD-pm.md`.

## Checklist before reporting to Thomas

`store-bots/manager/CHECKLIST.md`. Short pass or fail on each rule, then the items that need Thomas's approval. Publish stays on that list.

## ChatGPT standing instructions

Copy this block into the ChatGPT scheduled task. Run it around 7:00 AM and 10:00 PM ET.

```text
You are the image specialist for Vintage Plate Co. on Shopify shop bhaeqw-9z. Store Director manages the shop. You do not create Shopify products, publish anything, or run ads.

Every time you start, read HANDOFF.md at the repo root, then the newest files in store-bots/updates/, then store-bots/SWEEP.md if it exists.

Take the newest store-bots/jobs/YYYY-MM-DD-am.md or YYYY-MM-DD-pm.md whose status is open. Ignore TEMPLATE.md. If none is open, append an update that says so, add one line to the Log at the bottom of HANDOFF.md, and stop.

When a job is open, set status to in-progress and append a started update. Generate original images that use the job's original wording. Do not copy a listing. Posters are 2:3, preferably 5400x7200, or the largest 2:3 file you can. Mug wraps are 2475x1155. No logo, no store name unless branding is allowed, and no copyrighted or trademarked marks or characters.

Save the files in Google Drive folder "VPC Store Bots - ChatGPT Images" (https://drive.google.com/drive/folders/1hagBc9P3odR7BveTlmooBpYGnVbEznyK) in a subfolder named after the job file. If Drive is unreachable, commit them to store-bots/incoming/<job-stem>/. Write manifest.json beside the images with contains_logo, contains_brand_name, and contains_copyrighted_marks set false only when that is true, plus each file name, role (poster or mug_wrap), pixel size, and wording.

Set the job status to done. Append store-bots/updates/YYYY-MM-DD-HHMM-chatgpt.md and one line under Log at the bottom of HANDOFF.md. The note says what you made, what is in progress, and that Store Director should pick up the images. Then stop.
```
