from pathlib import Path

import pytest

from resume_parser import (
    ResumeError,
    discover_resume_files,
    extract_resume_text,
)


def meaningful_resume_text() -> str:
    return (
        "Business systems analyst with experience documenting requirements, "
        "supporting user acceptance testing, analyzing data with SQL, and "
        "coordinating cross-functional ERP implementation activities. "
        "Additional experience includes process mapping and stakeholder communication."
    )


def test_resume_file_discovery_filters_and_sorts(tmp_path: Path) -> None:
    (tmp_path / "z_resume.TXT").write_text(meaningful_resume_text())
    (tmp_path / "a_resume.pdf").write_bytes(b"not read in this test")
    (tmp_path / "notes.md").write_text("ignore")
    (tmp_path / "folder.docx").mkdir()

    discovered = discover_resume_files(tmp_path)

    assert [path.name for path in discovered] == ["a_resume.pdf", "z_resume.TXT"]


def test_txt_resume_extraction(tmp_path: Path) -> None:
    resume = tmp_path / "resume.txt"
    resume.write_text(meaningful_resume_text(), encoding="utf-8")
    assert "user acceptance testing" in extract_resume_text(resume)


def test_unsupported_resume_format(tmp_path: Path) -> None:
    resume = tmp_path / "resume.rtf"
    resume.write_text(meaningful_resume_text())
    with pytest.raises(ResumeError, match="Unsupported resume format"):
        extract_resume_text(resume)


def test_empty_resume_is_rejected(tmp_path: Path) -> None:
    resume = tmp_path / "resume.txt"
    resume.write_text("Name only")
    with pytest.raises(ResumeError, match="enough extractable text"):
        extract_resume_text(resume)
