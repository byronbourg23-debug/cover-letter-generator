from pathlib import Path

from docx import Document

from document_exporter import save_cover_letter


def test_save_cover_letter_creates_txt_and_formatted_docx(
    tmp_path: Path,
) -> None:
    letter = (
        "A strong opening grounded in resume evidence.\n\n"
        "A concise paragraph connecting that evidence to the role.\n\n"
        "Sincerely,\n\nByron Bourg"
    )

    txt_path, docx_path = save_cover_letter(
        letter,
        company_name="Acme",
        job_title="Analyst",
        output_dir=tmp_path,
    )

    assert txt_path.read_text(encoding="utf-8").strip() == letter
    assert docx_path.exists()

    document = Document(docx_path)
    section = document.sections[0]
    assert round(section.top_margin.inches, 2) == 1.0
    assert round(section.left_margin.inches, 2) == 1.0
    assert document.styles["Normal"].font.name == "Arial"
    assert document.styles["Normal"].font.size.pt == 11


def test_save_cover_letter_does_not_overwrite_existing_pair(
    tmp_path: Path,
) -> None:
    first = save_cover_letter(
        "First letter",
        company_name="Acme",
        job_title="Analyst",
        output_dir=tmp_path,
    )
    second = save_cover_letter(
        "Second letter",
        company_name="Acme",
        job_title="Analyst",
        output_dir=tmp_path,
    )

    assert first != second
    assert second[0].stem.endswith("_2")
    assert second[1].stem.endswith("_2")
