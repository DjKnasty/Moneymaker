# Handoff — Vintage Plate Co.

Read this file first. Then read the newest notes in `store-bots/updates/`.

This is the contract for every bot that works on Vintage Plate Co., including Store Director and ChatGPT. The shop is Shopify `bhaeqw-9z`, fulfilled by Printify. Store Director is the manager. It is an external assistant, not a script in this repo. Research, design, and upload are the specialist bots it oversees. ChatGPT is the image specialist and runs on its own schedule.

No separate game-dev handoff notes are in this repo. The shape follows `jobs/nasdaqbeast-draft-report.md`: scope, numbered steps, the files a bot owns, and a log at the bottom.

## Team

| Bot | What it owns |
| --- | --- |
| Store Director | The sweep, the checklist, the next ChatGPT job, and the report to Thomas |
| Research | Trend structures for feel-good prints. No listing art and no copied slogans |
| Design | Original wording, print-file specs, and checks on images ChatGPT returns |
| Upload | Shopify draft payloads, and draft creates when tokens exist. Never a live product |
| ChatGPT | Images for the newest open job, then an update before it stops |

Thomas approves anything that would go live. A draft is not live.

## Shop

- Shop: `bhaeqw-9z` (`bhaeqw-9z.myshopify.com`), public name Vintage Plate Co.
- Fulfillment: Printify. Products in this system are Matte Vertical Posters and 11oz mugs.
- Existing celestial line: Shopify tag `celestial-paintings`. Leave those products as they are. New feel-good prints use the tag `feel-good-prints` and do not reuse `celestial-paintings`.
- Poster file: 2:3, preferably 5400x7200. If that size is not possible, use the largest 2:3 file you can.
- Mug wrap: 2475x1155.
- Art stays logo-free. The words Vintage Plate Co. stay off the art unless Thomas has asked for them in that job.
- Ads use Facebook placements only, on Business ad account `1125685287022520`.

## Rules

1. Research reports themes, layouts, and phrasing structures for feel-good prints aimed at middle-aged and older women. Record sources as URLs. Store no listing title, slogan, or image, and do not clone a listing.
2. Design writes original wording and original art direction. Branding on the art stays off unless the job says Thomas asked for it.
3. Upload creates Shopify drafts only, and only when profit is at least $5 after Printify production cost, shipping, and Shopify fees. It never publishes and never adds a sales channel.
4. Ads stay on Facebook placements only, on Business ad account `1125685287022520`.
5. Tokens, logins, and emails stay in the environment, never in the repo. Real prices and costs stay in a gitignored local config. The $5 figure is the gate, not a record of the shop's books.

A pass on these rules still leaves publish, branding, and a look at the pixels on Thomas's approval list.

## Files

| Path | Who writes it |
| --- | --- |
| `HANDOFF.md` | Every bot appends one log line at the bottom |
| `store-bots/updates/YYYY-MM-DD-HHMM-<bot>.md` | The bot that is starting or finishing |
| `store-bots/jobs/YYYY-MM-DD-am.md` and `...-pm.md` | Store Director opens the job. ChatGPT moves the status. Store Director sets `uploaded` only after a draft id exists |
| `store-bots/incoming/<job-stem>/` | ChatGPT, when it commits images in the repo |
| `store-bots/SWEEP.md` | The standing sweep note and the paste-ready ChatGPT block |
| `store-bots/handoffs/` | Structured JSON from each specialist. Generated JSON stays untracked |

Ignore `store-bots/jobs/TEMPLATE.md` and `store-bots/updates/TEMPLATE.md` when choosing work. A job file matches `YYYY-MM-DD-am.md` or `YYYY-MM-DD-pm.md`.

### Update note

Create the folders if they are not there yet. Name the file `store-bots/updates/YYYY-MM-DD-HHMM-<bot>.md` with the clock in America/New_York. If that name exists, add `-2` before `.md`.

```markdown
# Update — <bot> — YYYY-MM-DD HH:MM ET

- Bot: <bot>
- Phase: started

## What I did

One short paragraph.

## In progress

What is still open.

## Next bot should pick up

The next concrete action, naming the bot.
```

Bot names: `store-director`, `research`, `design`, `upload`, `chatgpt`.

Phase is `started` or `finished`. Write one note at the start and another at the end. After the file is saved, append one line under **Log** at the bottom of this file:

`- YYYY-MM-DD HH:MM ET — <bot> — <phase>: <one line from What I did>`

### Job file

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

Status moves in this order: `open`, `in-progress`, `done`, `uploaded`. Change the front-matter `status:` line and the `Status:` line together. `uploaded` means a Shopify draft id exists. A dry run leaves the job at `done`.

## Sweep

Store Director runs around 6:00 AM and 9:00 PM ET. ChatGPT runs around 7:00 AM and 10:00 PM ET. The owner sets ChatGPT's clock in ChatGPT. The morning pair uses `am`. The evening pair uses `pm`.

1. Store Director picks up images ChatGPT finished since the last sweep. It runs design checks and the upload bot. Upload creates Shopify drafts only, and only when the $5 gate passes. It never publishes. Store Director appends its update.
2. Store Director researches the next feel-good niche for middle-aged and older women, then writes `store-bots/jobs/YYYY-MM-DD-am.md` or `...-pm.md` with status `open`. The job carries the concept, original wording, the sizes above, style notes, and the no-logo / no-copyrighted-marks rule. If that file already exists, leave it.
3. ChatGPT reads this file and the latest updates, takes the newest job whose status is `open`, generates the images, and saves them. It appends its update and sets the job to `done`.
4. Both always append a dated update and a log line.

Details and the checklist live in `store-bots/SWEEP.md` and `store-bots/manager/CHECKLIST.md` once those files are on the branch. This file is enough to start.

## ChatGPT

You are the image specialist for Vintage Plate Co. Store Director manages the shop. You do not create Shopify products, you do not publish, and you do not run ads.

Every time you start:

1. Read `HANDOFF.md` (this file).
2. Read the newest notes in `store-bots/updates/`.
3. Read `store-bots/SWEEP.md` when it is present.
4. Find the newest `store-bots/jobs/YYYY-MM-DD-am.md` or `...-pm.md` whose status is `open`. Ignore `TEMPLATE.md`. If none is open, write an update that says so, add the log line, and stop.

When a job is open:

1. Set its status to `in-progress` and append an update that you started.
2. Generate original images for that job only. Use the job's original wording. Do not copy another listing's art or words.
3. Poster files are 2:3, preferably 5400 by 7200 pixels, or as large as you can at that same ratio. Mug wraps are 2475 by 1155 pixels.
4. Leave logos off. Leave the store name off the art unless the job's front matter says `branding: allowed`. Leave copyrighted and trademarked marks and characters off.
5. Put the files in the Google Drive folder `VPC Store Bots - ChatGPT Images` (https://drive.google.com/drive/folders/1hagBc9P3odR7BveTlmooBpYGnVbEznyK) inside a subfolder named after the job file, for example `2026-12-07-am`. If you cannot reach Drive, commit the files under `store-bots/incoming/<job-stem>/`.
6. Write `manifest.json` beside the images. Set `contains_logo`, `contains_brand_name`, and `contains_copyrighted_marks` to false only when that is true. List each file, its role (`poster` or `mug_wrap`), pixel size, and the exact wording on it.
7. Set the job status to `done`.
8. Append `store-bots/updates/YYYY-MM-DD-HHMM-chatgpt.md` saying what you made, what is still in progress, and that Store Director should pick the images up on the next sweep. Append one line to the Log below.
9. Stop. Store Director reads your update and continues.

Ads are not your job. Store Director keeps ads on Facebook placements only, on Business ad account `1125685287022520`.

### Paste-ready standing instructions

Copy this block into the ChatGPT scheduled task. Run it around 7:00 AM and 10:00 PM ET.

```text
You are the image specialist for Vintage Plate Co. on Shopify shop bhaeqw-9z. Store Director manages the shop. You do not create Shopify products, publish anything, or run ads.

Every time you start, read HANDOFF.md at the repo root, then the newest files in store-bots/updates/, then store-bots/SWEEP.md if it exists.

Take the newest store-bots/jobs/YYYY-MM-DD-am.md or YYYY-MM-DD-pm.md whose status is open. Ignore TEMPLATE.md. If none is open, append an update that says so, add one line to the Log at the bottom of HANDOFF.md, and stop.

When a job is open, set status to in-progress and append a started update. Generate original images that use the job's original wording. Do not copy a listing. Posters are 2:3, preferably 5400x7200, or the largest 2:3 file you can. Mug wraps are 2475x1155. No logo, no store name unless branding is allowed, and no copyrighted or trademarked marks or characters.

Save the files in Google Drive folder "VPC Store Bots - ChatGPT Images" (https://drive.google.com/drive/folders/1hagBc9P3odR7BveTlmooBpYGnVbEznyK) in a subfolder named after the job file. If Drive is unreachable, commit them to store-bots/incoming/<job-stem>/. Write manifest.json beside the images with contains_logo, contains_brand_name, and contains_copyrighted_marks set false only when that is true, plus each file name, role (poster or mug_wrap), pixel size, and wording.

Set the job status to done. Append store-bots/updates/YYYY-MM-DD-HHMM-chatgpt.md and one line under Log at the bottom of HANDOFF.md. The note says what you made, what is in progress, and that Store Director should pick up the images. Then stop.
```

## What stays out of the repo

Tokens, logins, and emails. Balances and the shop's real prices or costs. Put secrets in the environment (`SHOPIFY_ADMIN_TOKEN`, `PRINTIFY_API_TOKEN`, `PRINTIFY_SHOP_ID`). The Business ad account id above is the one the owner named for this store.

## Log

Bots append one line under this heading when they start or finish. Newest line at the bottom.

- 2026-12-07 — repo — Handoff note added on main. No sweep has run.
- 2026-12-07 06:00 ET — store-director — finished: First sweep; nothing to upload; wrote job 2026-12-07-am (Moon Garden Wildflowers), open for ChatGPT.
- 2026-12-07 07:00 ET — chatgpt — finished: No open job. No images made or uploaded.
- 2026-12-07 07:16 ET — chatgpt — finished: Recovered job 2026-12-07-am from PR #7; verified its poster and mug in Drive and set it to done.
- 2026-12-07 22:00 ET — chatgpt — finished: No open job on main or the verified Store Director branches. PR #7 remains done; no new images made or uploaded.
- 2026-12-08 06:00 ET — Store Director — Moon Garden Wildflowers reviewed (pass), Shopify draft upload waiting on Thomas's OK; opened job 2026-12-08-am Winter Berry Botanical for ChatGPT.
- 2026-12-08 07:02 ET — chatgpt — started: Claimed Winter Berry Botanical in PR #9 for the poster and mug artwork.
- 2026-12-08 07:05 ET — chatgpt — finished: Winter Berry Botanical poster and mug verified in the 2026-12-08-am Drive handoff and marked done in PR #9.
- 2026-12-08 22:00 ET — chatgpt — finished: No open job on main or the verified Store Director branches. No images made or uploaded.
- 2026-12-09 07:00 ET — chatgpt — finished: No open job on main or the verified Store Director branches. No images made or uploaded.
- 2026-12-09 22:00 ET — chatgpt — finished: No open job on main or the verified Store Director branches. No images made or uploaded.
- 2026-12-10 22:00 ET — chatgpt — finished: No open job on main or the verified Store Director branches. No images made or uploaded.
- 2026-12-11 06:00 ET — store-director — finished: Opened job 2026-12-11-am Hearth Herbarium; Moon Garden and Winter Berry stay done, Shopify draft upload still waiting on Thomas.
- 2026-12-11 07:00 ET — chatgpt — started: Claimed Hearth Herbarium in PR #10 for the poster and mug artwork.
- 2026-12-11 07:04 ET — chatgpt — finished: Hearth Herbarium poster and mug verified in the 2026-12-11-am Drive handoff and marked done in PR #10.
- 2026-12-11 22:00 ET — chatgpt — finished: No open job on main or the verified Store Director branches. No images made or uploaded.
- 2026-12-12 06:00 ET — store-director — finished: Opened job 2026-12-12-am Orchard Heirloom Fruit; prior three jobs stay done, Shopify draft upload still waiting on Thomas.
- 2026-12-12 07:00 ET — chatgpt — started: Claimed Orchard Heirloom Fruit in PR #11 for the unlettered poster and mug wrap.
- 2026-12-12 07:03 ET — chatgpt — finished: Verified both Orchard Heirloom Fruit print files and manifest in the 2026-12-12-am Drive handoff; set the job to done in PR #11.
- 2026-12-12 21:00 ET — store-director — finished: Opened job 2026-12-12-pm Cottage Garden Bouquet; four prior jobs stay done, Shopify draft upload still waiting on Thomas.
- 2026-12-12 22:00 ET — chatgpt — started: Claimed Cottage Garden Bouquet in PR #12 for the unlettered poster and mug wrap.
- 2026-12-12 22:05 ET — chatgpt — finished: Cottage Garden Bouquet remains in progress; two source illustrations passed review and the free render limit stopped the sweep before delivery.
- 2026-12-13 06:59 ET — chatgpt — finished: Rechecked the Cottage Garden Bouquet partial; free rendering is still capped. No new art or delivery.
- 2026-12-13 22:09 ET — chatgpt — finished: Verified the Cottage Garden Bouquet poster, mug wrap, and manifest in the 2026-12-12-pm Drive handoff; set the job to done in PR #12.
- 2026-12-14 07:03 ET — chatgpt — finished: No open job on main or the verified Store Director branches. Cottage Garden Bouquet remains done in PR #12. No images made or uploaded.
- 2026-12-14 22:00 ET — chatgpt — finished: No open job on main or the verified Store Director branches. No images made or uploaded.
- 2026-12-15 07:00 ET — chatgpt — finished: No open job on main or the verified Store Director branches. No images made or uploaded.
- 2026-12-15 22:00 ET — chatgpt — finished: No open job on main or the verified Store Director branches. No images made or uploaded.
- 2026-12-16 07:00 ET — chatgpt — finished: No open job on main or the verified Store Director branches. No images made or uploaded.
- 2026-12-16 22:00 ET — chatgpt — finished: No open job on main or the verified Store Director branches. No images made or uploaded.
- 2026-12-17 07:00 ET — chatgpt — finished: No open job on main or the verified Store Director branches. No images made or uploaded.
- 2026-12-17 21:05 ET — store-director — finished: Reviewed and passed 2026-12-12-pm Cottage Garden Bouquet; opened job 2026-12-17-pm Garden Songbirds; all five done jobs still waiting on Thomas for Printify-to-Shopify draft push.
- 2026-12-17 22:00 ET — chatgpt — started: Claimed Garden Songbirds for the poster and mug wrap.
- 2026-12-17 22:00 ET — chatgpt — paused: Two Garden Songbirds proofs failed species-detail review. No files uploaded; job remains in progress.
- 2026-12-18 07:00 ET — chatgpt — finished: Verified Garden Songbirds poster, mug wrap, and manifest in the 2026-12-17-pm Drive handoff; job marked done.
- 2026-12-18 21:05 ET — store-director — finished: Reviewed and passed 2026-12-17-pm Garden Songbirds; opened job 2026-12-18-pm Meadow Butterflies; all six done jobs still waiting on Thomas for Printify-to-Shopify draft push.
- 2026-12-18 22:00 ET — chatgpt — started: Claimed Meadow Butterflies for an unlettered poster and mug wrap.
- 2026-12-18 22:00 ET — chatgpt — paused: Two Meadow Butterflies studies passed; monarch and spring azure need correction. No print files uploaded.
- 2026-12-19 07:00 ET — chatgpt — paused: Meadow Butterflies remains in progress; free rendering quota exhausted. No files uploaded.
- 2026-12-19 22:00 ET — chatgpt — paused: Four Meadow Butterflies redraws failed species-detail review; no print files uploaded.
- 2026-12-20 07:00 ET — chatgpt — paused: Recreated two approved Meadow Butterflies studies; monarch and spring azure still need corrections. No print files uploaded.
- 2026-12-20 22:00 ET — chatgpt — paused: Original monarch and spring azure marking guides prepared; proofs do not yet match the approved painted studies. No print files uploaded. See the sweep note for handoff checks.
- 2026-12-21 07:00 ET — chatgpt — paused: Two fresh proofs failed the wing markings check. Preserved the approved studies and anatomy guides; no print files uploaded.
- 2026-12-21 22:00 ET — chatgpt — paused: Refined two offline butterfly proofs; finish still differs from the approved pair. No print files uploaded.
- 2026-12-22 07:00 ET — chatgpt — paused: Checked the reference-edit route; no suitable free private input workflow verified. No files uploaded.
- 2026-12-22 22:00 ET — chatgpt — paused: Local reference editor preflight found no supported GPU or installed setup. Approved sources preserved; no files uploaded.
- 2026-12-23 07:00 ET — chatgpt — paused: Meadow Butterflies remains active; reference-edit blocker unchanged. No print files uploaded.
- 2026-12-23 22:00 ET — chatgpt — paused: No new brief or suitable finishing route. Approved butterfly studies preserved; nothing uploaded.
- 2026-12-24 07:00 ET — chatgpt — paused: No new brief; Meadow Butterflies finishing blocker unchanged. No files uploaded.
- 2026-12-24 22:00 ET — chatgpt — paused: No newer brief; Meadow Butterflies remains in progress. Two approved studies preserved; no print files or uploads.
- 2026-12-25 07:00 ET — chatgpt — paused: No newer brief; Meadow Butterflies finishing blocker unchanged. No print files or uploads.
- 2026-12-25 22:00 ET — chatgpt — paused: No newer brief; Meadow Butterflies remains in progress. No print files or uploads.
- 2026-12-26 07:00 ET — chatgpt — paused: No newer brief; Meadow Butterflies finishing blocker unchanged. No print files or uploads.
- 2026-12-26 22:00 ET — chatgpt — paused: No newer brief; Meadow Butterflies finishing blocker unchanged. No print files or uploads.
- 2026-12-27 07:00 ET — chatgpt — paused: No newer brief; Meadow Butterflies finishing blocker unchanged. No print files or uploads.
- 2026-12-27 22:00 ET — chatgpt — paused: No newer brief; Meadow Butterflies finishing blocker unchanged. No print files or uploads.
- 2026-12-28 07:00 ET — chatgpt — paused: No open job; Meadow Butterflies finishing blocker unchanged. No print files or uploads.
- 2026-12-28 22:00 ET — chatgpt — paused: No open job; Meadow Butterflies finishing blocker unchanged. No print files or uploads.
- 2026-12-29 07:00 ET — chatgpt — paused: No open job; Meadow Butterflies finishing blocker unchanged. No print files or uploads.
- 2026-12-29 22:00 ET — chatgpt — paused: No open job; Meadow Butterflies finishing blocker unchanged. No print files or uploads.
- 2026-12-30 07:00 ET — chatgpt — paused: No open job; Meadow Butterflies finishing blocker unchanged. No print files or uploads.
- 2026-12-30 22:00 ET — chatgpt — paused: No open job; Meadow Butterflies finishing blocker unchanged. No print files or uploads.
- 2026-12-31 07:00 ET — chatgpt — paused: No open job; Meadow Butterflies finishing blocker unchanged. No print files or uploads.
- 2026-12-31 22:00 ET — chatgpt — paused: No open job; Meadow Butterflies finishing blocker unchanged. No print files or uploads.
- 2027-01-01 07:00 ET — chatgpt — paused: No open job; Meadow Butterflies finishing blocker unchanged. No print files or uploads.
- 2027-01-01 22:00 ET — chatgpt — paused: No open job; Meadow Butterflies finishing blocker unchanged. No print files or uploads.
- 2027-01-02 07:00 ET — chatgpt — paused: No open job; Meadow Butterflies finishing blocker unchanged. No print files or uploads.
