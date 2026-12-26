"""ChatGPT job files: store-bots/jobs/YYYY-MM-DD-am|pm.md."""

from __future__ import annotations

import re
from pathlib import Path

from shared.runtime import PACKAGE_ROOT, load_json, work_root

JOB_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}-(am|pm)\.md$")
STATUSES = ("open", "in-progress", "done", "uploaded")


def jobs_dir() -> Path:
    return work_root() / "jobs"


def job_path(day: str, slot: str) -> Path:
    return jobs_dir() / f"{day}-{slot}.md"


def list_job_files() -> list[Path]:
    directory = jobs_dir()
    if not directory.exists():
        return []
    files = [path for path in directory.iterdir() if JOB_NAME.match(path.name)]
    return sorted(files)


def split_front(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        raise ValueError("job file needs YAML-style front matter")
    end = text.find("\n---\n", 4)
    if end < 0:
        raise ValueError("job front matter is unclosed")
    meta: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if not line.strip():
            continue
        if ":" not in line:
            raise ValueError(f"job front matter line has no key: {line}")
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip()
    return meta, text[end + 5 :]


def read_job(path: Path) -> tuple[dict[str, str], str]:
    return split_front(path.read_text(encoding="utf-8"))


def newest_with_status(status: str) -> Path | None:
    matches = []
    for path in list_job_files():
        meta, _body = read_job(path)
        if meta.get("status") == status:
            matches.append(path)
    return matches[-1] if matches else None


def set_status(path: Path, status: str) -> None:
    if status not in STATUSES:
        raise ValueError(f"status must be one of {STATUSES}")
    text = path.read_text(encoding="utf-8")
    meta, _body = split_front(text)
    if "status" not in meta:
        raise ValueError("job has no status field")
    lines = text.splitlines(keepends=True)
    in_front = True
    replaced_front = False
    for index, line in enumerate(lines):
        if in_front and line.strip() == "---" and index > 0:
            in_front = False
        if in_front and line.startswith("status:"):
            lines[index] = f"status: {status}\n"
            replaced_front = True
            break
    if not replaced_front:
        raise ValueError("could not replace status in front matter")
    updated = "".join(lines)
    updated = re.sub(
        r"(?m)^Status: .+$",
        f"Status: {status}",
        updated,
        count=1,
    )
    path.write_text(updated, encoding="utf-8")


def write_job(day: str, slot: str, research: dict, designs: list[dict]) -> Path:
    """Create the ChatGPT job. Leave an existing file for that slot alone."""
    path = job_path(day, slot)
    if path.exists():
        return path
    if not designs:
        raise ValueError("a job needs at least one design")
    wording = designs[0]["original_wording"]
    title = designs[0]["title"]
    description = designs[0]["description"]
    for design in designs:
        if design["original_wording"] != wording:
            raise ValueError("poster and mug in one job share one original line")
    style = designs[0]["style_notes"]
    theme = research["structures"][0]["theme"]
    layout = research["structures"][0]["layout_pattern"]
    drive = load_json(PACKAGE_ROOT / "config" / "drive.json")
    stem = f"{day}-{slot}"
    sources = "\n".join(f"- {item['url']}" for item in research["sources"])
    products = ", ".join(design["product"] for design in designs)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(
            [
                "---",
                "status: open",
                f"date: {day}",
                f"slot: {slot}",
                "audience: middle-aged and older women",
                "branding: off",
                f"products: {products}",
                f"wording: {wording}",
                f"title: {title}",
                f"description: {description}",
                "---",
                "",
                f"# Feel-good print job {stem}",
                "",
                "## Concept",
                "",
                f"Audience: middle-aged and older women. Theme: {theme}.",
                f"Layout: {layout}.",
                "Use the original wording below on the poster and on the mug. Keep the art original.",
                "",
                "## Original wording",
                "",
                f"> {wording}",
                "",
                "## Sizes",
                "",
                "- Poster: 2:3 at 5400x7200 pixels. If that exact size is not possible, make the largest 2:3 file you can. Keep the ratio.",
                "- Mug wrap: 2475x1155 pixels.",
                "",
                "## Style notes",
                "",
                style,
                "",
                "## Rules",
                "",
                "- Original art, and the original wording above.",
                "- No logo.",
                "- Branding on the art is off for this job.",
                "- No copyrighted or trademarked marks or characters.",
                "- The provenance URLs are a record of category and trend pages. They are not a brief to trace a listing.",
                "",
                "## Provenance",
                "",
                sources,
                "",
                "## Images",
                "",
                f"- Drive folder: {drive['folder_name']}",
                f"- Drive: {drive['folder_url']}",
                f"- Drive subfolder: {stem}",
                f"- Repo folder: store-bots/incoming/{stem}/",
                "",
                "## Status",
                "",
                "Status: open",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return path
