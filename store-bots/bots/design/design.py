#!/usr/bin/env python3
"""Design specialist.

Turns research structures into original wording and print-file specs,
and checks images ChatGPT has already left in incoming/.
"""

from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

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
    write_handoff,
)
from shared.validate import SchemaError, validate_schema  # noqa: E402

HERE = Path(__file__).resolve().parent
COPY_PATH = HERE / "original_copy.json"
SCHEMA = HERE / "output.schema.json"
HANDOFF_SCHEMA = PACKAGE_ROOT / "handoffs" / "handoff.schema.json"
STORE = load_json(PACKAGE_ROOT / "config" / "store.json")
FORBIDDEN_TAG = STORE["lines"]["existing_celestial"]["tag"]
FEEL_GOOD_TAG = STORE["lines"]["feel_good"]["tag"]
POSTER = STORE["print_products"]["poster"]
MUG = STORE["print_products"]["mug_11oz"]


def _chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", 0)


def png_header(width: int, height: int) -> bytes:
    """Minimal PNG bytes whose IHDR carries the given size. Used by tests."""
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IEND", b"")


def image_size(path: Path) -> tuple[int, int] | None:
    data = path.read_bytes()
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    if data[:2] != b"\xff\xd8":
        return None
    index = 2
    while index + 9 < len(data):
        if data[index] != 0xFF:
            index += 1
            continue
        marker = data[index + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[index + 5 : index + 9])
            return width, height
        if marker in (0xD8, 0xD9):
            index += 2
            continue
        if index + 4 > len(data):
            break
        length = struct.unpack(">H", data[index + 2 : index + 4])[0]
        index += 2 + length
    return None


def poster_size_note(width: int, height: int) -> tuple[bool, str]:
    preferred_w = int(POSTER["width_px"])
    preferred_h = int(POSTER["height_px"])
    if width <= 0 or height <= 0:
        return False, "poster size is missing"
    # The brief asks for a 2:3 poster at 5400x7200. The accepted proportion is that pixel pair.
    drift = abs(width * preferred_h - height * preferred_w)
    if drift > 2 * max(width, preferred_w):
        return False, f"poster is {width}x{height}; keep the {preferred_w}x{preferred_h} proportion"
    if (width, height) != (preferred_w, preferred_h):
        return True, f"poster is {width}x{height}; preferred size is {preferred_w}x{preferred_h}"
    return True, ""


def mug_size_note(width: int, height: int) -> tuple[bool, str]:
    expected = (MUG["width_px"], MUG["height_px"])
    if (width, height) != expected:
        return False, f"mug wrap is {width}x{height}; it needs to be {expected[0]}x{expected[1]}"
    return True, ""


def scan_text(pieces: list[str]) -> list[str]:
    text = "\n".join(pieces)
    problems = []
    if has_brand(text):
        problems.append("store name appears in the design text")
    hits = find_marks(text)
    if hits:
        problems.append("blocked mark: " + ", ".join(hits))
    if FORBIDDEN_TAG in text:
        problems.append(f"tag {FORBIDDEN_TAG} is reserved for the existing line")
    return problems


def build_next(day: str, slot: str, structure_id: str | None) -> dict:
    research_path = handoff_path("research", day, slot)
    if not research_path.exists():
        raise SystemExit(f"missing research handoff {rel(research_path)}; run research first")
    research = load_json(research_path)["outputs"]
    structures = research["structures"]
    if structure_id:
        chosen = [item for item in structures if item["id"] == structure_id]
        if not chosen:
            raise SystemExit(f"unknown structure {structure_id}")
    else:
        chosen = structures[:1]
    library = load_json(COPY_PATH)
    designs = []
    problems = []
    for structure in chosen:
        copy = library.get(structure["id"])
        if not copy:
            problems.append(f"no original copy for {structure['id']}")
            continue
        if copy["wording"] == structure["phrasing_structure"]:
            problems.append(f"{structure['id']} wording repeats the phrasing structure")
        for product, spec in (("poster", POSTER), ("mug_11oz", MUG)):
            if product not in structure["products"]:
                continue
            sku_kind = "POSTER" if product == "poster" else "MUG"
            design = {
                "id": f"{structure['id']}-{product}",
                "structure_id": structure["id"],
                "product": product,
                "title": copy["title"] if product == "poster" else f"{copy['title']} Mug",
                "original_wording": copy["wording"],
                "description": copy["description"],
                "tags": [FEEL_GOOD_TAG, "original", "poster" if product == "poster" else "mug"],
                "style_notes": copy["style_notes"],
                "logo": False,
                "branding": "none",
                "sku": f"FG-{day.replace('-', '')}-{slot.upper()}-{sku_kind}",
                "print_file": {
                    "width_px": spec["width_px"],
                    "height_px": spec["height_px"],
                    "ratio": spec.get("ratio") or "fixed",
                    "smaller_same_ratio_allowed": bool(spec.get("smaller_same_ratio_allowed", False)),
                },
            }
            problems.extend(scan_text([
                design["title"],
                design["original_wording"],
                design["description"],
                " ".join(design["tags"]),
                design["style_notes"],
            ]))
            designs.append(design)
    outputs = {
        "mode": "dry_run",
        "role": "next_job",
        "logo": False,
        "branding": "none",
        "checks_passed": not problems,
        "source_research": rel(research_path),
        "designs": designs,
        "problems": problems,
        "items": [],
        "note": "",
    }
    return outputs


def check_manifest(folder: Path, expected_wording: str) -> dict:
    manifest_path = folder / "manifest.json"
    problems = []
    notes = []
    if not manifest_path.exists():
        return {
            "folder": rel(folder) if folder.exists() else str(folder),
            "checks_passed": False,
            "problems": ["manifest.json is missing"],
            "notes": [],
        }
    manifest = load_json(manifest_path)
    for flag in ("contains_logo", "contains_brand_name", "contains_copyrighted_marks"):
        if manifest.get(flag) is not False:
            problems.append(f"{flag} must be false")
    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        problems.append("manifest files list is empty")
        files = []
    for item in files:
        wording = str(item.get("wording", ""))
        if wording != expected_wording:
            problems.append(f"{item.get('file')} wording does not match the job")
        problems.extend(scan_text([wording, str(item.get("file", ""))]))
        image = folder / str(item.get("file", ""))
        if not image.exists():
            problems.append(f"missing image {item.get('file')}")
            continue
        size = image_size(image)
        if size is None:
            problems.append(f"could not read size of {image.name}")
            continue
        width, height = size
        if item.get("width_px") not in (None, width) or item.get("height_px") not in (None, height):
            problems.append(f"{image.name} manifest size does not match the file")
        role = item.get("role")
        if role == "poster":
            ok, note = poster_size_note(width, height)
        elif role == "mug_wrap":
            ok, note = mug_size_note(width, height)
        else:
            ok, note = False, f"unknown role {role}"
        if not ok:
            problems.append(note)
        elif note:
            notes.append(note)
    return {
        "folder": rel(folder),
        "checks_passed": not problems,
        "problems": problems,
        "notes": notes,
    }


def build_incoming(day: str, slot: str) -> dict:
    items = []
    for path in list_job_files():
        meta, _body = read_job(path)
        if meta.get("status") != "done":
            continue
        folder = work_root() / "incoming" / path.stem
        items.append({
            "job": path.name,
            **check_manifest(folder, meta.get("wording", "")),
        })
    waiting = [item for item in items if item["job"].startswith(f"{day}-")]
    checked = waiting or items
    if not checked:
        note = "No job in status done had images in incoming/."
        passed = True
    else:
        note = "Checked repo incoming folders for jobs in status done."
        passed = all(item["checks_passed"] for item in checked)
    return {
        "mode": "dry_run",
        "role": "incoming",
        "logo": False,
        "branding": "none",
        "checks_passed": passed,
        "source_research": None,
        "designs": [],
        "problems": [problem for item in checked for problem in item.get("problems", [])],
        "items": checked,
        "note": note,
    }


def run(day: str, slot: str, mode: str, structure_id: str | None) -> Path:
    append_update(
        "design",
        "started",
        f"Starting design {mode} for {day} {slot}.",
        "Checking wording, marks, and print sizes.",
        "This same pass writes the design handoff.",
    )
    if mode == "next":
        outputs = build_next(day, slot, structure_id)
        bot_name = "design-next"
        next_bot = "store-director"
        follow = "Store Director writes the ChatGPT job from this handoff when the checks pass."
    elif mode == "incoming":
        outputs = build_incoming(day, slot)
        bot_name = "design-incoming"
        next_bot = "upload"
        follow = "Upload reads this handoff and builds Shopify draft payloads."
    else:
        raise SystemExit("mode must be next or incoming")
    try:
        validate_schema(outputs, SCHEMA)
    except SchemaError as exc:
        raise SystemExit(f"design output failed schema: {exc}") from exc
    questions = []
    if outputs["problems"]:
        questions.append("Design checks found problems. Leave the job unsent until they are cleared.")
    if mode == "incoming" and not outputs.get("items"):
        questions.append(
            "If ChatGPT saved images only in Drive, review that subfolder before upload. This script sees incoming/ in the repo."
        )
    path = write_handoff(
        bot_name,
        day,
        slot,
        status="dry_run" if outputs["checks_passed"] else "blocked",
        outputs=outputs,
        file_paths=[rel(COPY_PATH)] if mode == "next" else [],
        open_questions=questions,
        inputs={"mode": mode},
        next_bot=next_bot,
    )
    try:
        validate_schema(load_json(path), HANDOFF_SCHEMA)
    except SchemaError as exc:
        raise SystemExit(f"design handoff failed schema: {exc}") from exc
    state = "passed" if outputs["checks_passed"] else "blocked"
    append_update(
        "design",
        "finished",
        f"Design {mode} for {day} {slot} {state}.",
        "Nothing else in design.",
        follow,
    )
    if not outputs["checks_passed"]:
        raise SystemExit(2)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Original wording and design checks.")
    parser.add_argument("--date")
    parser.add_argument("--slot", choices=["am", "pm"])
    parser.add_argument("--mode", choices=["next", "incoming"], required=True)
    parser.add_argument("--structure")
    args = parser.parse_args()
    day, slot = resolve_slot(args.date, args.slot)
    path = run(day, slot, args.mode, args.structure)
    print(f"design handoff: {rel(path)}")


if __name__ == "__main__":
    main()
