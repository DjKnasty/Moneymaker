#!/usr/bin/env python3
"""Mechanical checklist Store Director applies before reporting.

The verdict is pass or fail per rule, plus items that still need
Thomas's approval. Publishing stays on that approval list even when
every rule passes.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shared.jobs import list_job_files, read_job  # noqa: E402
from shared.marks import find_marks, has_brand  # noqa: E402
from shared.runtime import (  # noqa: E402
    PACKAGE_ROOT,
    append_update,
    handoff_path,
    load_json,
    rel,
    resolve_slot,
    work_root,
    write_json,
)
from shared.validate import SchemaError, validate_schema  # noqa: E402

OWNER_AD_ACCOUNT_ID = "1125685287022520"
VERDICT_SCHEMA = PACKAGE_ROOT / "manager" / "verdict.schema.json"
FORBIDDEN_TAG = "celestial-paintings"
FORBIDDEN_PLACEMENTS = ("instagram", "audience_network", "messenger", "threads", "whatsapp")


def _load(day: str, slot: str, bot: str) -> dict | None:
    path = handoff_path(bot, day, slot)
    if not path.exists():
        return None
    return load_json(path)


def _product_texts(day: str, slot: str) -> list[str]:
    texts = []
    design = _load(day, slot, "design-next")
    if design:
        for item in design["outputs"].get("designs") or []:
            texts.extend([
                item.get("title", ""),
                item.get("original_wording", ""),
                item.get("description", ""),
                " ".join(item.get("tags") or []),
                item.get("style_notes", ""),
            ])
    for path in list_job_files():
        meta, _body = read_job(path)
        if meta.get("date") == day and meta.get("slot") == slot:
            texts.extend([
                meta.get("wording", ""),
                meta.get("title", ""),
                meta.get("description", ""),
            ])
    incoming = _load(day, slot, "design-incoming")
    if incoming:
        for item in incoming["outputs"].get("items") or []:
            texts.extend(item.get("problems") or [])
    return texts


def _payloads(day: str, slot: str) -> list[dict]:
    upload = _load(day, slot, "upload")
    found = []
    if not upload:
        return found
    for candidate in upload["outputs"].get("candidates") or []:
        path = work_root() / candidate["shopify_payload"]
        if path.exists():
            found.append(load_json(path))
    return found


def rule_ip(day: str, slot: str) -> tuple[str, str]:
    texts = _product_texts(day, slot)
    hits = find_marks("\n".join(texts))
    incoming = _load(day, slot, "design-incoming")
    problems = []
    if incoming:
        problems = list(incoming["outputs"].get("problems") or [])
    if hits:
        return "fail", "Blocked mark in the wording: " + ", ".join(hits)
    if problems:
        return "fail", "Incoming image check reported problems."
    if not texts and not (incoming and incoming["outputs"].get("items")):
        return "pass", "No product wording or images were waiting."
    return "pass", "No blocked mark in the wording. Pixel review is still on the approval list."


def rule_profit(day: str, slot: str) -> tuple[str, str]:
    upload = _load(day, slot, "upload")
    if not upload or not upload["outputs"].get("candidates"):
        return "pass", "No product was priced this sweep."
    failed = [
        item["design_id"]
        for item in upload["outputs"]["candidates"]
        if not item.get("profit_passes_minimum")
    ]
    if failed:
        return "fail", "Profit gate failed for " + ", ".join(failed)
    source = upload["outputs"]["candidates"][0].get("pricing_source", "pricing")
    kind = "Placeholder pricing" if upload["outputs"]["candidates"][0].get("figures_are_placeholders") else "Local pricing"
    return "pass", f"{kind} from {source} cleared the $5 gate."


def rule_ads() -> tuple[str, str]:
    ads = load_json(PACKAGE_ROOT / "config" / "ads.json")
    account = str(ads.get("ad_account_id", ""))
    env_account = os.environ.get("FACEBOOK_AD_ACCOUNT_ID", "").strip()
    placements = ads.get("placements") or []
    problems = []
    if account != OWNER_AD_ACCOUNT_ID:
        problems.append("config account id does not match the owner-named account")
    if env_account and env_account != OWNER_AD_ACCOUNT_ID:
        problems.append("FACEBOOK_AD_ACCOUNT_ID does not match the owner-named account")
    if not placements:
        problems.append("no placements configured")
    for placement in placements:
        if not str(placement).startswith("facebook_"):
            problems.append(f"{placement} is not a Facebook placement")
        if any(token in str(placement) for token in FORBIDDEN_PLACEMENTS):
            problems.append(f"{placement} is outside Facebook")
    if problems:
        return "fail", "; ".join(problems)
    return "pass", f"Facebook placements only, on Business ad account {OWNER_AD_ACCOUNT_ID}."


def rule_branding(day: str, slot: str) -> tuple[str, str]:
    texts = _product_texts(day, slot)
    branded = [text for text in texts if has_brand(text)]
    allowed = False
    for path in list_job_files():
        meta, _body = read_job(path)
        if meta.get("date") == day and meta.get("slot") == slot and meta.get("branding") == "allowed":
            allowed = True
    if branded and not allowed:
        return "fail", "Store name appears in product text while branding is off."
    return "pass", "Branding on the art is off."


def rule_drafts(day: str, slot: str) -> tuple[str, str]:
    upload = _load(day, slot, "upload")
    if upload and upload["outputs"].get("publish") is not False:
        return "fail", "Upload output set publish."
    if upload and upload["outputs"].get("sales_channels"):
        return "fail", "Upload output named a sales channel."
    payloads = _payloads(day, slot)
    if upload and upload["outputs"].get("candidates") and not payloads:
        return "fail", "A candidate pointed at a payload that is not on disk."
    for envelope in payloads:
        safety = envelope.get("safety") or {}
        product = (envelope.get("body") or {}).get("product") or {}
        if safety.get("publish") is not False or safety.get("sales_channels"):
            return "fail", "Payload safety asked to publish or add a channel."
        if product.get("status") != "draft":
            return "fail", "Payload product status is not draft."
        if "published_at" in product or "published_scope" in product:
            return "fail", "Payload includes a publish field."
        if FORBIDDEN_TAG in str(product.get("tags", "")):
            return "fail", f"Payload uses the {FORBIDDEN_TAG} tag."
    candidates = upload["outputs"].get("candidates", []) if upload else []
    for candidate in candidates:
        if candidate.get("sent") and candidate.get("shopify_status") != "draft":
            return "fail", "A sent product was not left in draft."
    if not payloads:
        return "pass", "Nothing was sent. No sales channel was added."
    return "pass", "Payloads are drafts with no sales channel."


def build_verdict(day: str, slot: str) -> dict:
    checks = [
        ("ip_marks", "No copyrighted or trademarked marks or characters.", rule_ip(day, slot)),
        ("profit", "At least $5 profit after Printify production cost, shipping, and Shopify fees.", rule_profit(day, slot)),
        ("facebook_ads", "Ads use Facebook placements only, on the owner-named Business ad account.", rule_ads()),
        ("branding", "No Vintage Plate Co. branding on the art unless this job allows it.", rule_branding(day, slot)),
        ("drafts_only", "Shopify drafts only. Nothing is published or added to a sales channel.", rule_drafts(day, slot)),
    ]
    rules = [
        {"id": rule_id, "rule": text, "result": result, "notes": notes}
        for rule_id, text, (result, notes) in checks
    ]
    overall = "pass" if all(item["result"] == "pass" for item in rules) else "fail"
    approval = [
        "Publish any draft or add a sales channel.",
        "Put branding on the art.",
        "Look at the image pixels before publish.",
    ]
    if overall == "fail":
        approval.append("Clear the failed checks before another apply.")
    verdict = {
        "reviewer": "Store Director",
        "run_date": day,
        "slot": slot,
        "rules": rules,
        "needs_thomas_approval": approval,
        "overall": overall,
    }
    try:
        validate_schema(verdict, VERDICT_SCHEMA)
    except SchemaError as exc:
        raise SystemExit(f"verdict failed schema: {exc}") from exc
    return verdict


def run(day: str, slot: str, quiet: bool) -> Path:
    verdict = build_verdict(day, slot)
    path = work_root() / "handoffs" / day / f"director-verdict-{slot}.json"
    write_json(path, verdict)
    for item in verdict["rules"]:
        print(f"{item['result']} {item['id']}")
    print(f"overall {verdict['overall']}")
    if not quiet:
        summary = ", ".join(f"{item['id']} {item['result']}" for item in verdict["rules"])
        append_update(
            "store-director",
            "finished",
            f"Checklist for {day} {slot}: {summary}. Overall {verdict['overall']}.",
            "Reporting is ready.",
            "Thomas reviews the needs-approval list before anything goes live.",
        )
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply the Store Director checklist.")
    parser.add_argument("--date")
    parser.add_argument("--slot", choices=["am", "pm"])
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()
    day, slot = resolve_slot(args.date, args.slot)
    path = run(day, slot, args.quiet)
    print(f"verdict: {rel(path)}")
    if load_json(path)["overall"] != "pass":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
