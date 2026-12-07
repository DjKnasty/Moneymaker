# Update — <bot> — YYYY-MM-DD HH:MM ET

- Bot: <bot>
- Phase: started

## What I did

One short paragraph.

## In progress

What is still open. Write "Nothing else is in progress." when that is true.

## Next bot should pick up

The next concrete action, and which bot does it.

---

Save this as `store-bots/updates/YYYY-MM-DD-HHMM-<bot>.md` using the America/New_York clock. If that file name is taken, add `-2` before `.md`.

Then append one line under Log at the bottom of `HANDOFF.md`:

`- YYYY-MM-DD HH:MM ET — <bot> — <phase>: <one line from What I did>`

Bot names: `store-director`, `research`, `design`, `upload`, `chatgpt`.

Phase is `started` or `finished`. Write a note at the start and another at the end.

Or:

```bash
python3 store-bots/append_update.py --bot chatgpt --phase finished \
  --did "What you did." \
  --in-progress "Nothing else is in progress." \
  --next "What the next bot should pick up."
```
