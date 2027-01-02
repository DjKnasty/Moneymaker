#!/usr/bin/env python3
"""Run the sweep and the profit gate without tokens.

Working files go to a temp directory. The repo-root HANDOFF.md is left as it
is on main.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
sys.path.insert(0, str(ROOT))

from bots.design.design import check_manifest, image_size, mug_size_note, png_header, poster_size_note  # noqa: E402
from manager.profit_calculator import evaluate_product, load_pricing, money, quote  # noqa: E402
from shared.validate import validate_schema  # noqa: E402


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run(args: list[str], env: dict, expect: int) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, *args],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != expect:
        sys.stdout.write(result.stdout)
        sys.stderr.write(result.stderr)
        raise SystemExit(f"{args} exited {result.returncode}, expected {expect}")
    return result


def main() -> None:
    handoff = REPO / "HANDOFF.md"
    before = _sha(handoff)
    env = os.environ.copy()
    for key in ("SHOPIFY_ADMIN_TOKEN", "PRINTIFY_API_TOKEN", "PRINTIFY_SHOP_ID", "FACEBOOK_AD_ACCOUNT_ID"):
        env.pop(key, None)

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        log = work / "HANDOFF.md"
        log.write_text("# Handoff\n\n## Log\n\n- seed\n", encoding="utf-8")
        env["STORE_BOTS_WORK"] = str(work)
        env["STORE_BOTS_HANDOFF"] = str(log)
        common = ["--date", "2026-12-07", "--slot", "am"]
        _run(["sweep.py", *common], env, 0)
        job = (work / "jobs" / "2026-12-07-am.md").read_text(encoding="utf-8")
        if "status: open" not in job or "The morning can be gentle." not in job:
            raise SystemExit("job file is missing the open status or the original line")
        if "5400x7200" not in job or "2475x1155" not in job:
            raise SystemExit("job file is missing print sizes")
        if "Vintage Plate Co" in job:
            raise SystemExit("job file put the store name in the art brief")
        _run(["bots/upload/upload.py", *common, "--from", "next"], env, 0)
        payload_path = next((work / "output").rglob("*poster-shopify.json"))
        payload = json.loads(payload_path.read_text(encoding="utf-8"))
        product = payload["body"]["product"]
        if product["status"] != "draft" or payload["safety"]["publish"] is not False:
            raise SystemExit("shopify payload is not a draft")
        if payload["safety"]["sales_channels"]:
            raise SystemExit("shopify payload names a sales channel")
        if "celestial-paintings" in product["tags"] or "Vintage Plate Co" in product["title"]:
            raise SystemExit("draft payload uses the celestial tag or the store name")
        _run(["bots/upload/upload.py", *common, "--from", "next", "--apply"], env, 2)
        log_text = log.read_text(encoding="utf-8")
        for bot in ("store-director", "research", "design", "upload"):
            if bot not in log_text:
                raise SystemExit(f"temp handoff log is missing {bot}")
        if not list((work / "updates").glob("*.md")):
            raise SystemExit("no update notes were written")

    low = quote(money("10"), money("8"), money("5"), Decimal("0.029"), money("0.30"))
    if low["passes_minimum"]:
        raise SystemExit("a losing example cleared the $5 gate")
    sheet = load_pricing()
    if sheet.get("placeholder") is not True:
        raise SystemExit("default pricing must stay the placeholder sheet")
    for key in sheet["products"]:
        if not evaluate_product(key, sheet)["passes_minimum"]:
            raise SystemExit(f"placeholder pricing failed the gate for {key}")

    folder = Path(tempfile.mkdtemp())
    try:
        poster = folder / "poster.png"
        poster.write_bytes(png_header(5400, 7200))
        if image_size(poster) != (5400, 7200):
            raise SystemExit("png size reader missed 5400x7200")
        ok, note = poster_size_note(5400, 7200)
        if not ok or note:
            raise SystemExit("preferred poster size should pass cleanly")
        ok, _note = poster_size_note(100, 100)
        if ok:
            raise SystemExit("a square file passed the poster ratio check")
        ok, _note = mug_size_note(2475, 1155)
        if not ok:
            raise SystemExit("the mug wrap size should pass")
        (folder / "manifest.json").write_text(
            json.dumps({
                "contains_logo": False,
                "contains_brand_name": False,
                "contains_copyrighted_marks": False,
                "files": [{
                    "file": "poster.png",
                    "role": "poster",
                    "width_px": 5400,
                    "height_px": 7200,
                    "wording": "Mickey Mouse",
                }],
            }),
            encoding="utf-8",
        )
        checked = check_manifest(folder, "The morning can be gentle.")
        if checked["checks_passed"]:
            raise SystemExit("a blocked mark passed the design check")
    finally:
        shutil.rmtree(folder)

    sample = json.loads((ROOT / "examples" / "director-verdict.sample.json").read_text(encoding="utf-8"))
    validate_schema(sample, ROOT / "manager" / "verdict.schema.json")
    if _sha(handoff) != before:
        raise SystemExit("repo-root HANDOFF.md changed during the dry run")
    print("self_check ok")


if __name__ == "__main__":
    main()
