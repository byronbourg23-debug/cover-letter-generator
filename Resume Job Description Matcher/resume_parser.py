"""Resume discovery and extraction for PDF, DOCX, and TXT files."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from docx import Document
from pypdf import PdfReader

import config

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


class ResumeError(Exception):
    """Base error for expected resume problems."""


def discover_resume_files(resume_dir: Path) -> list[Path]:
    """Return supported resume files in stable name order."""
    if not resume_dir.exists():
        return []
    if not resume_dir.is_dir():
        raise ResumeError(f"Resume path is not a folder: {resume_dir}")
    return sorted(
        (
            path
            for path in resume_dir.iterdir()
            if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
        ),
        key=lambda path: path.name.lower(),
    )


def select_resume_file(
    files: list[Path],
    *,
    input_func: Callable[[str], str] = input,
) -> Path:
    """Return the sole resume or let the user select among multiple files."""
    if not files:
        raise ResumeError(
            f"No supported resume was found. Place one PDF, DOCX, or TXT "
            f"resume in: {config.RESUME_DIR}"
        )
    if len(files) == 1:
        return files[0]

    print("\nMultiple resumes were found:")
    for index, path in enumerate(files, start=1):
        print(f"{index}. {path.name}")
    while True:
        value = input_func("Select a resume: ").strip()
        if value.isdigit() and 1 <= int(value) <= len(files):
            return files[int(value) - 1]
        print(f"Please enter a number from 1 through {len(files)}.")


def _check_resume_file(path: Path) -> None:
    """Validate resume existence, format, and configured size limit."""
    if not path.exists():
        raise ResumeError(f"Resume file does not exist: {path}")
    if not path.is_file():
        raise ResumeError(f"Resume path is not a file: {path}")
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ResumeError(
            f"Unsupported resume format '{path.suffix or '(none)'}'. "
            "Use a PDF, DOCX, or TXT file."
        )
    max_bytes = config.MAX_RESUME_FILE_SIZE_MB * 1024 * 1024
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise ResumeError(f"Could not inspect resume file: {path}") from exc
    if size > max_bytes:
        raise ResumeError(
            f"Resume is larger than {config.MAX_RESUME_FILE_SIZE_MB} MB: {path}"
        )


def _extract_txt(path: Path) -> str:
    """Extract text from a plain-text resume."""
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        try:
            return path.read_text(encoding="cp1252")
        except (OSError, UnicodeError) as exc:
            raise ResumeError(f"Could not decode TXT resume: {path}") from exc
    except OSError as exc:
        raise ResumeError(f"Could not read TXT resume: {path}") from exc


def _extract_docx(path: Path) -> str:
    """Extract paragraph and table text from a Word resume."""
    try:
        document = Document(path)
        parts = [paragraph.text for paragraph in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                parts.append("\t".join(cell.text for cell in row.cells))
        return "\n".join(parts)
    except Exception as exc:
        raise ResumeError(
            f"Could not extract the DOCX resume. The file may be corrupted: {path}"
        ) from exc


def _extract_pdf(path: Path) -> str:
    """Extract text from all pages of a PDF resume."""
    try:
        reader = PdfReader(path)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception as exc:
        raise ResumeError(
            f"Could not extract the PDF resume. The file may be corrupted, "
            f"encrypted, or image-only: {path}"
        ) from exc


def extract_resume_text(path: Path) -> str:
    """Extract and validate meaningful text without modifying the source file."""
    path = path.expanduser()
    _check_resume_file(path)
    extractor = {
        ".txt": _extract_txt,
        ".docx": _extract_docx,
        ".pdf": _extract_pdf,
    }[path.suffix.lower()]
    text = extractor(path).strip()
    meaningful = "".join(character for character in text if character.isalnum())
    if len(meaningful) < config.MIN_EXTRACTED_RESUME_CHARACTERS:
        raise ResumeError(
            "The resume did not contain enough extractable text. If this is a "
            "scanned PDF, export it with OCR or use DOCX/TXT format."
        )
    return text
