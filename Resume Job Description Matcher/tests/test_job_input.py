from pathlib import Path

import pytest

from job_input import JobPostingError, load_job_posting, validate_job_posting


def full_job_posting() -> str:
    return (
        "Acme seeks a Business Systems Analyst to gather requirements, map "
        "business processes, analyze data, support user acceptance testing, "
        "and partner with cross-functional teams. Qualified candidates should "
        "have SQL experience, clear communication skills, and experience "
        "documenting functional requirements for enterprise applications."
    )


def test_validate_job_posting_accepts_meaningful_text() -> None:
    assert validate_job_posting(full_job_posting()).startswith("Acme seeks")


def test_validate_job_posting_rejects_short_text() -> None:
    with pytest.raises(JobPostingError, match="too short"):
        validate_job_posting("Analyst needed.")


def test_load_job_posting_from_text_file(tmp_path: Path) -> None:
    path = tmp_path / "posting.txt"
    path.write_text(full_job_posting(), encoding="utf-8")
    assert "user acceptance testing" in load_job_posting(path)
