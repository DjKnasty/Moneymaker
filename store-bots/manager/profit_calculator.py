#!/usr/bin/env python3
"""Profit gate for a draft.

Subtracts Printify production, Printify shipping, and the Shopify fee
from the retail price. The draft clears the gate at $5 or more.

The numbers in config/pricing.example.json are placeholders. A local
config/pricing.local.json (gitignored) can replace them on the machine
that runs an apply. This script never reads a token.
"""

from __future__ import annotations

import argparse
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shared.runtime import PACKAGE_ROOT, load_json

MIN_PROFIT = Decimal("5.00")
CENTS = Decimal("0.01")


def money(value: str | Decimal) -> Decimal:
    return Decimal(str(value)).quantize(CENTS, rounding=ROUND_HALF_UP)


def load_pricing() -> dict:
    local = PACKAGE_ROOT / "config" / "pricing.local.json"
    path = local if local.exists() else PACKAGE_ROOT / "config" / "pricing.example.json"
    payload = load_json(path)
    payload["_path"] = str(path.relative_to(PACKAGE_ROOT))
    return payload


def quote(
    retail: Decimal,
    production: Decimal,
    shipping: Decimal,
    percent_fee: Decimal,
    fixed_fee: Decimal,
) -> dict:
    fees = (retail * percent_fee + fixed_fee).quantize(CENTS, rounding=ROUND_HALF_UP)
    profit = (retail - production - shipping - fees).quantize(CENTS, rounding=ROUND_HALF_UP)
    return {
        "shopify_fees": fees,
        "profit": profit,
        "passes_minimum": profit >= MIN_PROFIT,
    }


def evaluate_product(product_key: str, pricing: dict | None = None) -> dict:
    sheet = pricing if pricing is not None else load_pricing()
    row = sheet["products"][product_key]
    result = quote(
        money(row["retail_usd"]),
        money(row["printify_production_usd"]),
        money(row["printify_shipping_usd"]),
        Decimal(str(sheet["shopify_percent_fee"])),
        money(sheet["shopify_fixed_fee_usd"]),
    )
    result["product"] = product_key
    result["placeholder"] = bool(sheet.get("placeholder"))
    result["pricing_source"] = sheet.get("_path", "memory")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Check the $5 profit gate.")
    parser.add_argument("--product", choices=["poster", "mug_11oz"])
    parser.add_argument("--retail")
    parser.add_argument("--production")
    parser.add_argument("--shipping")
    parser.add_argument("--percent-fee")
    parser.add_argument("--fixed-fee")
    args = parser.parse_args()

    if args.retail or args.production or args.shipping or args.percent_fee or args.fixed_fee:
        if not all([args.retail, args.production, args.shipping, args.percent_fee, args.fixed_fee]):
            raise SystemExit("A manual quote needs retail, production, shipping, percent-fee, and fixed-fee.")
        result = quote(
            money(args.retail),
            money(args.production),
            money(args.shipping),
            Decimal(args.percent_fee),
            money(args.fixed_fee),
        )
        source = "manual"
        rows = [("manual", result, False)]
    else:
        sheet = load_pricing()
        keys = [args.product] if args.product else list(sheet["products"])
        rows = []
        for key in keys:
            result = evaluate_product(key, sheet)
            rows.append((key, result, result["placeholder"]))
        source = sheet["_path"]

    print(f"pricing_source: {source}")
    print("gate: at least 5.00 after production, shipping, and Shopify fees")
    for key, result, placeholder in rows:
        label = "pass" if result["passes_minimum"] else "fail"
        figures = "placeholder" if placeholder else "local"
        print(
            f"{key}: {label} profit {result['profit']} "
            f"fees {result['shopify_fees']} figures {figures}"
        )
    if any(not result["passes_minimum"] for _key, result, _placeholder in rows):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
