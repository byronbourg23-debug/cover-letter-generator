from pathlib import Path

from filename_utils import (
    build_output_stem,
    choose_available_output_paths,
    sanitize_filename_component,
)


def test_sanitize_filename_component_removes_cross_platform_characters() -> None:
    assert sanitize_filename_component(' ACME: Sales / "North"? ') == "ACME_Sales_North"


def test_sanitize_filename_component_handles_reserved_name() -> None:
    assert sanitize_filename_component("CON") == "_CON"


def test_build_output_stem_uses_fallbacks() -> None:
    assert (
        build_output_stem("", "")
        == "Unknown_Company_Unknown_Position_Cover_Letter"
    )


def test_duplicate_output_paths_use_same_increment(tmp_path: Path) -> None:
    (tmp_path / "Acme_Analyst_Cover_Letter.txt").write_text("existing")
    txt_path, docx_path = choose_available_output_paths(
        tmp_path, "Acme_Analyst_Cover_Letter"
    )
    assert txt_path.name == "Acme_Analyst_Cover_Letter_2.txt"
    assert docx_path.name == "Acme_Analyst_Cover_Letter_2.docx"
