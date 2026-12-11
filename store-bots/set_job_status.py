#!/usr/bin/env python3
"""Set status on one ChatGPT job file."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from shared.jobs import STATUSES, job_path, set_status  # noqa: E402
from shared.runtime import resolve_slot  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Move a job's status.")
    parser.add_argument("--date")
    parser.add_argument("--slot", choices=["am", "pm"])
    parser.add_argument("--status", required=True, choices=STATUSES)
    args = parser.parse_args()
    day, slot = resolve_slot(args.date, args.slot)
    path = job_path(day, slot)
    if not path.exists():
        raise SystemExit(f"missing {path.name}")
    set_status(path, args.status)
    print(f"{path.name} status {args.status}")


if __name__ == "__main__":
    main()
