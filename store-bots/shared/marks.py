"""Tripwires for branding and well-known marks.

A clean scan is a first pass. Store Director still looks at the pixels
before anything leaves draft.
"""

from __future__ import annotations

import re

from shared.runtime import PACKAGE_ROOT, load_json

BRAND = "vintage plate co"


def blocked_terms() -> list[str]:
    payload = load_json(PACKAGE_ROOT / "config" / "blocked_marks.json")
    terms = payload.get("terms", [])
    if not isinstance(terms, list) or not terms:
        raise ValueError("config/blocked_marks.json needs a terms list")
    return [str(term) for term in terms]


def find_marks(text: str, terms: list[str] | None = None) -> list[str]:
    haystack = text.lower()
    hits = []
    for term in terms if terms is not None else blocked_terms():
        pattern = r"\b" + re.escape(term.lower()) + r"\b"
        if re.search(pattern, haystack):
            hits.append(term)
    return hits


def has_brand(text: str) -> bool:
    return BRAND in text.lower()
