"""Paths, clocks, and the markdown update log."""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
PACKAGE_ROOT = Path(__file__).resolve().parents[1]


def work_root() -> Path:
    raw = os.environ.get("STORE_BOTS_WORK")
    return Path(raw).resolve() if raw else PACKAGE_ROOT


def now_et() -> datetime:
    return datetime.now(ET)


def resolve_slot(date: str | None, slot: str | None) -> tuple[str, str]:
    current = now_et()
    day = date or current.strftime("%Y-%m-%d")
    chosen = slot or ("am" if current.hour < 12 else "pm")
    if chosen not in ("am", "pm"):
        raise ValueError("slot must be am or pm")
    return day, chosen


def load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return data


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def rel(path: Path) -> str:
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(work_root()))
    except ValueError:
        return str(resolved)


def handoff_path(bot: str, day: str, slot: str) -> Path:
    return work_root() / "handoffs" / day / f"{bot}-{slot}.json"


def write_handoff(
    bot: str,
    day: str,
    slot: str,
    status: str,
    outputs: dict,
    file_paths: list[str],
    open_questions: list[str],
    inputs: dict | None = None,
    next_bot: str | None = None,
) -> Path:
    payload = {
        "bot": bot,
        "run_date": day,
        "slot": slot,
        "generated_at": now_et().isoformat(timespec="seconds"),
        "status": status,
        "inputs": inputs or {},
        "outputs": outputs,
        "file_paths": file_paths,
        "open_questions": open_questions,
        "next_bot": next_bot,
    }
    path = handoff_path(bot, day, slot)
    write_json(path, payload)
    return path


def one_line(text: str) -> str:
    compact = " ".join(text.split())
    if len(compact) > 180:
        return compact[:177] + "..."
    return compact


def handoff_file() -> Path:
    """The read-first note lives at the repo root, not under store-bots/."""
    override = os.environ.get("STORE_BOTS_HANDOFF")
    if override:
        return Path(override)
    return PACKAGE_ROOT.parent / "HANDOFF.md"


def append_log(line: str) -> None:
    path = handoff_file()
    bullet = f"- {line.strip()}\n"
    if path.exists():
        text = path.read_text(encoding="utf-8")
        if not text.endswith("\n"):
            text += "\n"
        path.write_text(text + bullet, encoding="utf-8")
        return
    path.write_text("# Handoff\n\n## Log\n\n" + bullet, encoding="utf-8")


def append_update(
    bot: str,
    phase: str,
    did: str,
    in_progress: str,
    next_step: str,
    when: datetime | None = None,
) -> Path:
    moment = when or now_et()
    stamp = moment.strftime("%Y-%m-%d-%H%M")
    directory = work_root() / "updates"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{stamp}-{bot}.md"
    suffix = 2
    while path.exists():
        path = directory / f"{stamp}-{bot}-{suffix}.md"
        suffix += 1
    clock = moment.strftime("%Y-%m-%d %H:%M ET")
    body = (
        f"# Update — {bot} — {clock}\n\n"
        f"- Bot: {bot}\n"
        f"- Phase: {phase}\n\n"
        f"## What I did\n\n{did.strip()}\n\n"
        f"## In progress\n\n{in_progress.strip()}\n\n"
        f"## Next bot should pick up\n\n{next_step.strip()}\n"
    )
    path.write_text(body, encoding="utf-8")
    append_log(f"{clock} — {bot} — {phase}: {one_line(did)}")
    return path
