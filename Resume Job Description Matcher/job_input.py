"""Job-posting input and validation."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import config


class JobPostingError(Exception):
    """Error raised for missing or unusable job-posting content."""


def validate_job_posting(text: str) -> str:
    """Return stripped posting text after basic length validation."""
    cleaned = text.strip()
    if not cleaned:
        raise JobPostingError("The job posting is empty.")
    if (
        len(cleaned) < config.MIN_JOB_POSTING_CHARACTERS
        or len(cleaned.split()) < config.MIN_JOB_POSTING_WORDS
    ):
        raise JobPostingError(
            "The job posting is too short to analyze reliably. Paste the full "
            "posting, including responsibilities and qualifications."
        )
    return cleaned


def collect_job_posting(
    *,
    input_func: Callable[[str], str] = input,
) -> str:
    """Read terminal lines until END appears alone on a line."""
    print("\nPaste the complete job posting below.")
    print("When finished, type END on a new line.")
    lines: list[str] = []
    while True:
        line = input_func("")
        if line.strip() == "END":
            break
        lines.append(line)
    return validate_job_posting("\n".join(lines))


def load_job_posting(path: Path) -> str:
    """Read and validate a job posting from a UTF-8 or cp1252 text file."""
    path = path.expanduser()
    if not path.exists():
        raise JobPostingError(f"Job-posting file does not exist: {path}")
    if not path.is_file():
        raise JobPostingError(f"Job-posting path is not a file: {path}")
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = path.read_text(encoding="cp1252")
        except (OSError, UnicodeError) as exc:
            raise JobPostingError(
                f"Could not decode job-posting file: {path}"
            ) from exc
    except OSError as exc:
        raise JobPostingError(f"Could not read job-posting file: {path}") from exc
    return validate_job_posting(text)
