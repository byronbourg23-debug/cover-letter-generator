"""Plain-text and professionally formatted Word export."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_LINE_SPACING
from docx.shared import Inches, Pt

from filename_utils import build_output_stem, choose_available_output_paths


class ExportError(Exception):
    """User-facing output creation error."""


def _write_docx(letter: str, path: Path) -> None:
    """Write a simple, professional Word document."""
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)

    normal = document.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(11)
    paragraph_format = normal.paragraph_format
    paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    paragraph_format.space_before = Pt(0)
    paragraph_format.space_after = Pt(11)

    paragraphs = [
        paragraph.strip()
        for paragraph in letter.replace("\r\n", "\n").split("\n\n")
        if paragraph.strip()
    ]
    for block in paragraphs:
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(11)
        lines = block.splitlines()
        for index, line in enumerate(lines):
            if index:
                paragraph.add_run().add_break()
            run = paragraph.add_run(line.strip())
            run.font.name = "Arial"
            run.font.size = Pt(11)
    document.save(path)


def save_cover_letter(
    letter: str,
    *,
    company_name: str,
    job_title: str,
    output_dir: Path,
) -> tuple[Path, Path]:
    """Save a letter to unique TXT and DOCX paths."""
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise ExportError(f"Could not create output folder: {output_dir}") from exc

    stem = build_output_stem(company_name, job_title)
    txt_path, docx_path = choose_available_output_paths(output_dir, stem)
    try:
        txt_path.write_text(f"{letter.strip()}\n", encoding="utf-8")
        _write_docx(letter.strip(), docx_path)
    except Exception as exc:
        for partial_path in (txt_path, docx_path):
            try:
                partial_path.unlink(missing_ok=True)
            except OSError:
                pass
        raise ExportError(
            "Could not save both output files. Check folder permissions and "
            "available disk space."
        ) from exc
    return txt_path, docx_path
