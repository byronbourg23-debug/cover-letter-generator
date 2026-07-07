"""Cross-platform output filename helpers."""

from __future__ import annotations

import re
from pathlib import Path

WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{number}" for number in range(1, 10)),
    *(f"LPT{number}" for number in range(1, 10)),
}


def sanitize_filename_component(value: str, fallback: str = "Unknown") -> str:
    """Return a safe macOS/Windows filename component."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", value)
    cleaned = re.sub(r"\s+", "_", cleaned.strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip(" ._")
    if not cleaned:
        cleaned = fallback
    if cleaned.upper() in WINDOWS_RESERVED_NAMES:
        cleaned = f"_{cleaned}"
    return cleaned[:80].rstrip(" ._") or fallback


def build_output_stem(company_name: str, job_title: str) -> str:
    """Build the base output stem from available job metadata."""
    company = sanitize_filename_component(company_name, "Unknown_Company")
    title = sanitize_filename_component(job_title, "Unknown_Position")
    return f"{company}_{title}_Cover_Letter"


def choose_available_output_paths(
    output_dir: Path,
    stem: str,
) -> tuple[Path, Path]:
    """Choose paired TXT/DOCX paths without overwriting either format."""
    counter = 1
    while True:
        suffix = "" if counter == 1 else f"_{counter}"
        candidate_stem = f"{stem}{suffix}"
        txt_path = output_dir / f"{candidate_stem}.txt"
        docx_path = output_dir / f"{candidate_stem}.docx"
        if not txt_path.exists() and not docx_path.exists():
            return txt_path, docx_path
        counter += 1
