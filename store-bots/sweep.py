#!/usr/bin/env python3
"""One hands-off sweep: images in, then the next ChatGPT job.

Store Director runs this around 6:00 AM and 9:00 PM ET. ChatGPT runs
on its own schedule and does not execute this file.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from shared.jobs import job_path, write_job  # noqa: E402
from shared.runtime import (  # noqa: E402
    PACKAGE_ROOT,
    append_update,
    handoff_path,
    load_json,
    resolve_slot,
)

ROOT = PACKAGE_ROOT


def run_step(script: Path, args: list[str]) -> None:
    env = os.environ.copy()
    result = subprocess.run(
        [sys.executable, str(script), *args],
        cwd=ROOT,
        env=env,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"{script.name} exited {result.returncode}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run one Store Director sweep.")
    parser.add_argument("--date")
    parser.add_argument("--slot", choices=["am", "pm"])
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Ask upload to create drafts. Still refuses publish. Dry-run is the default.",
    )
    args = parser.parse_args()
    day, slot = resolve_slot(args.date, args.slot)
    common = ["--date", day, "--slot", slot]
    append_update(
        "store-director",
        "started",
        f"Starting the {day} {slot} sweep.",
        "Picking up finished images, then writing the next ChatGPT job.",
        "Research, design, and upload run inside this sweep.",
    )
    error = None
    job_note = "Job file was not written."
    try:
        run_step(ROOT / "bots" / "design" / "design.py", [*common, "--mode", "incoming"])
        upload_args = [*common, "--from", "incoming"]
        if args.apply:
            upload_args.append("--apply")
        run_step(ROOT / "bots" / "upload" / "upload.py", upload_args)
        run_step(ROOT / "bots" / "research" / "research.py", common)
        run_step(ROOT / "bots" / "design" / "design.py", [*common, "--mode", "next"])
        design = load_json(handoff_path("design-next", day, slot))
        research = load_json(handoff_path("research", day, slot))
        if not design["outputs"].get("checks_passed"):
            raise RuntimeError("design checks did not pass, so no job file was written")
        destination = job_path(day, slot)
        if destination.exists():
            job_note = f"Left the existing job {destination.name} in place."
        else:
            write_job(day, slot, research["outputs"], design["outputs"]["designs"])
            job_note = f"Wrote open job {destination.name} for ChatGPT."
        run_step(ROOT / "manager" / "review.py", [*common, "--quiet"])
    except Exception as exc:  # noqa: BLE001 — the director note should record the failure
        error = exc
    follow = job_note if error is None else f"Sweep stopped: {error}"
    append_update(
        "store-director",
        "finished",
        f"{day} {slot} sweep finished. {job_note}",
        "Nothing is published.",
        follow if error else "ChatGPT reads HANDOFF.md and picks up the newest open job.",
    )
    if error:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
