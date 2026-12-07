#!/usr/bin/env python3
"""Research specialist.

Writes phrasing structures, layouts, and themes for feel-good prints.
It does not fetch listing pages and does not store slogans or art.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from shared.runtime import (  # noqa: E402
    PACKAGE_ROOT,
    append_update,
    load_json,
    rel,
    resolve_slot,
    write_handoff,
)
from shared.validate import SchemaError, validate_schema  # noqa: E402

BOT = "research"
SEED = Path(__file__).resolve().parent / "seed_structures.json"
SCHEMA = Path(__file__).resolve().parent / "output.schema.json"
HANDOFF_SCHEMA = PACKAGE_ROOT / "handoffs" / "handoff.schema.json"


def build_outputs() -> dict:
    outputs = load_json(SEED)
    for item in outputs["structures"]:
        pattern = item["phrasing_structure"]
        if "[" not in pattern or "]" not in pattern:
            raise SystemExit(f"{item['id']} phrasing_structure needs placeholders in brackets")
    try:
        validate_schema(outputs, SCHEMA)
    except SchemaError as exc:
        raise SystemExit(f"research output failed schema: {exc}") from exc
    return outputs


def run(day: str, slot: str) -> Path:
    outputs = build_outputs()
    append_update(
        BOT,
        "started",
        f"Starting the {day} {slot} research pass from the structure seed.",
        "Reading the seed of layouts and phrasing structures.",
        "This same pass finishes with a handoff for design.",
    )
    path = write_handoff(
        BOT,
        day,
        slot,
        status="dry_run",
        outputs=outputs,
        file_paths=[rel(SEED)],
        open_questions=[
            "A live pass still needs to open the source URLs and replace the seed observation with structures from that reading."
        ],
        inputs={"seed": rel(SEED), "live_fetch": False},
        next_bot="design",
    )
    try:
        validate_schema(load_json(path), HANDOFF_SCHEMA)
    except SchemaError as exc:
        raise SystemExit(f"research handoff failed schema: {exc}") from exc
    append_update(
        BOT,
        "finished",
        f"Wrote structures for {day} {slot}. No listing text or art was stored.",
        "Nothing else in research.",
        f"Design should read {rel(path)} and write original wording.",
    )
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Research feel-good print structures.")
    parser.add_argument("--date")
    parser.add_argument("--slot", choices=["am", "pm"])
    args = parser.parse_args()
    day, slot = resolve_slot(args.date, args.slot)
    path = run(day, slot)
    print(f"research handoff: {rel(path)}")


if __name__ == "__main__":
    main()
