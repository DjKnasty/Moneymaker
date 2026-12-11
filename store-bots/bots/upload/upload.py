#!/usr/bin/env python3
"""Upload specialist.

Builds Shopify draft payloads and Printify product payloads.
Default run is a dry run. --apply sends only when tokens and catalog
ids are present, and only as drafts. This script has no publish call.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from decimal import Decimal, ROUND_HALF_UP
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from manager.profit_calculator import evaluate_product  # noqa: E402
from shared.jobs import read_job  # noqa: E402
from shared.marks import find_marks, has_brand  # noqa: E402
from shared.runtime import (  # noqa: E402
    PACKAGE_ROOT,
    append_update,
    handoff_path,
    load_json,
    rel,
    resolve_slot,
    work_root,
    write_handoff,
    write_json,
)
from shared.validate import SchemaError, validate_schema  # noqa: E402

SCHEMA = Path(__file__).resolve().parent / "output.schema.json"
HANDOFF_SCHEMA = PACKAGE_ROOT / "handoffs" / "handoff.schema.json"
STORE = load_json(PACKAGE_ROOT / "config" / "store.json")
API_VERSION = "2024-10"
FORBIDDEN_TAG = STORE["lines"]["existing_celestial"]["tag"]


def load_catalog() -> dict:
    local = PACKAGE_ROOT / "config" / "catalog.local.json"
    path = local if local.exists() else PACKAGE_ROOT / "config" / "catalog.example.json"
    payload = load_json(path)
    payload["_path"] = str(path.relative_to(PACKAGE_ROOT))
    return payload


def catalog_ready(catalog: dict, product: str) -> bool:
    row = catalog.get(product) or {}
    return bool(row.get("blueprint_id") and row.get("print_provider_id") and row.get("variant_ids"))


def shop_domain() -> str:
    subdomain = os.environ.get("SHOPIFY_SHOP", "").strip() or STORE["shop_subdomain"]
    if "." in subdomain:
        return subdomain
    return f"{subdomain}.myshopify.com"


def designs_from_next(day: str, slot: str) -> list[dict]:
    path = handoff_path("design-next", day, slot)
    if not path.exists():
        raise SystemExit(f"missing {rel(path)}; run design --mode next first")
    payload = load_json(path)
    if not payload["outputs"].get("checks_passed"):
        raise SystemExit("design-next checks did not pass")
    return payload["outputs"]["designs"]


def designs_from_incoming(day: str, slot: str) -> list[dict]:
    path = handoff_path("design-incoming", day, slot)
    if not path.exists():
        raise SystemExit(f"missing {rel(path)}; run design --mode incoming first")
    report = load_json(path)["outputs"]
    designs = []
    if not report.get("checks_passed"):
        return designs
    for item in report.get("items") or []:
        if not item.get("checks_passed"):
            continue
        job_file = work_root() / "jobs" / item["job"]
        if not job_file.exists():
            continue
        meta, _body = read_job(job_file)
        products = [part.strip() for part in meta.get("products", "").split(",") if part.strip()]
        for product in products:
            sku_kind = "POSTER" if product == "poster" else "MUG"
            title = meta.get("title", "Untitled print")
            designs.append({
                "id": f"{job_file.stem}-{product}",
                "product": product,
                "title": title if product == "poster" else f"{title} Mug",
                "original_wording": meta.get("wording", ""),
                "description": meta.get("description", ""),
                "tags": ["feel-good-prints", "original", "poster" if product == "poster" else "mug"],
                "sku": f"FG-{day.replace('-', '')}-{slot.upper()}-{sku_kind}",
                "branding": "none",
                "logo": False,
            })
    return designs


def gate_copy(design: dict) -> list[str]:
    text = "\n".join([
        design["title"],
        design["original_wording"],
        design["description"],
        " ".join(design["tags"]),
    ])
    problems = []
    if has_brand(text):
        problems.append("store name in product text")
    hits = find_marks(text)
    if hits:
        problems.append("blocked mark: " + ", ".join(hits))
    if FORBIDDEN_TAG in design["tags"]:
        problems.append(f"refusing tag {FORBIDDEN_TAG}")
    return problems


def build_payloads(design: dict, catalog: dict, retail: str, folder: Path) -> tuple[Path, Path]:
    folder.mkdir(parents=True, exist_ok=True)
    product_type = "Poster" if design["product"] == "poster" else "Mug"
    shopify = {
        "safety": {
            "status": "draft",
            "publish": False,
            "sales_channels": [],
        },
        "endpoint": f"POST https://{shop_domain()}/admin/api/{API_VERSION}/products.json",
        "body": {
            "product": {
                "title": design["title"],
                "body_html": f"<p>{escape(design['description'])}</p>",
                "vendor": "Printify",
                "product_type": product_type,
                "tags": ", ".join(design["tags"]),
                "status": "draft",
                "variants": [
                    {
                        "price": retail,
                        "sku": design["sku"],
                        "requires_shipping": True,
                    }
                ],
            }
        },
    }
    row = catalog.get(design["product"]) or {}
    cents = int((Decimal(retail) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    variants = [
        {"id": variant_id, "price": cents, "is_enabled": True}
        for variant_id in row.get("variant_ids") or []
    ]
    printify = {
        "safety": {
            "publish": False,
            "sales_channels": [],
            "mockups": "Attach Printify mockups after the product exists. Do not publish.",
        },
        "endpoint": "POST https://api.printify.com/v1/shops/{PRINTIFY_SHOP_ID}/products.json",
        "body": {
            "title": design["title"],
            "description": design["description"],
            "blueprint_id": row.get("blueprint_id"),
            "print_provider_id": row.get("print_provider_id"),
            "variants": variants,
            "print_areas": [
                {
                    "variant_ids": list(row.get("variant_ids") or []),
                    "placeholders": [
                        {
                            "position": "front",
                            "images": [
                                {
                                    "note": "Printify mockup attaches here after upload.",
                                    "x": 0.5,
                                    "y": 0.5,
                                    "scale": 1,
                                    "angle": 0,
                                }
                            ],
                        }
                    ],
                }
            ],
        },
    }
    shopify_path = folder / f"{design['id']}-shopify.json"
    printify_path = folder / f"{design['id']}-printify.json"
    write_json(shopify_path, shopify)
    write_json(printify_path, printify)
    return shopify_path, printify_path


def post_json(url: str, headers: dict, body: dict) -> dict:
    if "publish.json" in url or url.rstrip("/").endswith("/publish"):
        raise RuntimeError("Refusing a publish request.")
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def send_drafts(design: dict, shopify_path: Path, printify_path: Path, catalog: dict) -> dict:
    token = os.environ.get("SHOPIFY_ADMIN_TOKEN", "").strip()
    printify_token = os.environ.get("PRINTIFY_API_TOKEN", "").strip()
    printify_shop = os.environ.get("PRINTIFY_SHOP_ID", "").strip()
    if not token or not printify_token or not printify_shop:
        return {"sent": False, "reason": "tokens_missing"}
    if not catalog_ready(catalog, design["product"]):
        return {"sent": False, "reason": "catalog_incomplete"}
    shopify_envelope = load_json(shopify_path)
    printify_envelope = load_json(printify_path)
    if shopify_envelope["body"]["product"]["status"] != "draft":
        return {"sent": False, "reason": "refusing_non_draft"}
    try:
        created = post_json(
            f"https://{shop_domain()}/admin/api/{API_VERSION}/products.json",
            {
                "X-Shopify-Access-Token": token,
                "Content-Type": "application/json",
            },
            shopify_envelope["body"],
        )
    except urllib.error.HTTPError as exc:
        return {"sent": False, "reason": f"shopify_http_{exc.code}"}
    status = (created.get("product") or {}).get("status")
    if status != "draft":
        return {"sent": False, "reason": "shopify_status_was_not_draft", "product_id": (created.get("product") or {}).get("id")}
    printify_body = printify_envelope["body"]
    try:
        posted = post_json(
            f"https://api.printify.com/v1/shops/{printify_shop}/products.json",
            {
                "Authorization": f"Bearer {printify_token}",
                "Content-Type": "application/json",
            },
            printify_body,
        )
    except urllib.error.HTTPError as exc:
        return {
            "sent": False,
            "reason": f"printify_http_{exc.code}",
            "shopify_product_id": created["product"]["id"],
            "shopify_status": "draft",
        }
    return {
        "sent": True,
        "reason": "draft_created",
        "shopify_product_id": created["product"]["id"],
        "shopify_status": "draft",
        "printify_product_id": posted.get("id"),
    }


def run(day: str, slot: str, source: str, apply: bool) -> Path:
    append_update(
        "upload",
        "started",
        f"Starting upload from {source} for {day} {slot}.",
        "Building draft payloads. Nothing is published during this step.",
        "This same pass writes the upload handoff.",
    )
    designs = designs_from_next(day, slot) if source == "next" else designs_from_incoming(day, slot)
    catalog = load_catalog()
    folder = work_root() / "output" / "dry-run" / f"{day}-{slot}"
    candidates = []
    any_sent = False
    blocked = False
    for design in designs:
        problems = gate_copy(design)
        priced = evaluate_product(design["product"])
        retail = load_json(PACKAGE_ROOT / priced["pricing_source"])["products"][design["product"]]["retail_usd"]
        shopify_path, printify_path = build_payloads(design, catalog, retail, folder)
        eligible = priced["passes_minimum"] and not problems
        send_result = {"sent": False, "reason": "dry_run"}
        if not eligible:
            blocked = True
            send_result = {"sent": False, "reason": "blocked"}
        elif apply:
            send_result = send_drafts(design, shopify_path, printify_path, catalog)
            any_sent = any_sent or bool(send_result.get("sent"))
            if not send_result.get("sent"):
                blocked = True
        candidates.append({
            "design_id": design["id"],
            "product": design["product"],
            "pricing_source": priced["pricing_source"],
            "figures_are_placeholders": priced["placeholder"],
            "profit_passes_minimum": priced["passes_minimum"],
            "eligible": eligible,
            "sent": bool(send_result.get("sent")),
            "reason": send_result.get("reason"),
            "shopify_payload": rel(shopify_path),
            "printify_payload": rel(printify_path),
            "shopify_status": send_result.get("shopify_status", "draft"),
        })
    if not candidates:
        reason = "nothing_waiting"
        status = "dry_run"
    elif any_sent:
        reason = "draft_created"
        status = "draft_created"
    elif apply:
        reason = candidates[0]["reason"]
        status = "not_sent"
    else:
        reason = "dry_run"
        status = "blocked" if blocked else "dry_run"
    outputs = {
        "mode": "applied" if any_sent else "dry_run",
        "source": source,
        "applied": any_sent,
        "reason": reason,
        "publish": False,
        "sales_channels": [],
        "candidates": candidates,
    }
    try:
        validate_schema(outputs, SCHEMA)
    except SchemaError as exc:
        raise SystemExit(f"upload output failed schema: {exc}") from exc
    questions = []
    if reason == "tokens_missing":
        questions.append("Tokens were absent, so the payloads were written and nothing was sent.")
    if reason == "catalog_incomplete":
        questions.append("Printify provider or variant ids are unset, so nothing was sent.")
    if reason == "nothing_waiting":
        questions.append("No finished image was waiting in incoming/.")
    path = write_handoff(
        "upload",
        day,
        slot,
        status=status,
        outputs=outputs,
        file_paths=[item["shopify_payload"] for item in candidates],
        open_questions=questions,
        inputs={"source": source, "apply": apply},
        next_bot="store-director",
    )
    try:
        validate_schema(load_json(path), HANDOFF_SCHEMA)
    except SchemaError as exc:
        raise SystemExit(f"upload handoff failed schema: {exc}") from exc
    append_update(
        "upload",
        "finished",
        f"Upload {status} for {day} {slot}. Payloads stay drafts. Nothing was published.",
        "No live product.",
        "Store Director reads the upload handoff before reporting.",
    )
    if apply and not any_sent and candidates:
        raise SystemExit(2)
    if blocked and not apply and any(not item["eligible"] for item in candidates):
        raise SystemExit(2)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Build or send Shopify drafts.")
    parser.add_argument("--date")
    parser.add_argument("--slot", choices=["am", "pm"])
    parser.add_argument("--from", dest="source", choices=["incoming", "next"], default="incoming")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    day, slot = resolve_slot(args.date, args.slot)
    path = run(day, slot, args.source, args.apply)
    print(f"upload handoff: {rel(path)}")


if __name__ == "__main__":
    main()
