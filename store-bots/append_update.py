#!/usr/bin/env python3
"""Append one update note and one line on the repo-root HANDOFF log."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from shared.runtime import append_update, rel  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Write a store-bot update note.")
    parser.add_argument("--bot", required=True)
    parser.add_argument("--phase", choices=["started", "finished"], required=True)
    parser.add_argument("--did", required=True)
    parser.add_argument("--in-progress", default="Nothing else is in progress.")
    parser.add_argument("--next", dest="next_step", required=True)
    args = parser.parse_args()
    path = append_update(args.bot, args.phase, args.did, args.in_progress, args.next_step)
    print(rel(path))


if __name__ == "__main__":
    main()
