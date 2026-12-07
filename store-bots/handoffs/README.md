# Handoffs

Each specialist writes one JSON file per sweep:

`handoffs/YYYY-MM-DD/<bot>-<slot>.json`

`slot` is `am` or `pm`. The envelope is `handoff.schema.json`: bot, run date, slot, generated time, status, inputs, outputs, file paths, open questions, and the next bot.

| Bot key | Writer |
| --- | --- |
| `research` | research structures |
| `design-next` | original wording for the next ChatGPT job |
| `design-incoming` | checks on images already saved |
| `upload` | draft payloads and whether anything was sent |
| `director-verdict` | Store Director checklist |

These JSON files are gitignored. A local price can end up in a payload path they name. The notes that move between machines are `HANDOFF.md`, `store-bots/updates/`, and `store-bots/jobs/`.
