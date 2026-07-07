import pytest
from pydantic import ValidationError

from models import AnalysisResult, LengthChoice


def valid_analysis_data() -> dict[str, object]:
    return {
        "job_title": "Business Analyst",
        "company_name": "Acme",
        "location": "Chicago, IL",
        "match_score": 84,
        "required_skills": ["Requirements gathering"],
        "preferred_skills": ["Dynamics 365"],
        "matching_skills": ["SQL"],
        "missing_skills": ["SAP"],
        "transferable_skills": ["Project coordination"],
        "relevant_experience": ["Supported UAT"],
        "important_keywords": ["UAT"],
        "recommended_emphasis": ["ERP implementation"],
        "potential_concerns": ["No SAP listed"],
    }


def test_analysis_model_accepts_valid_data() -> None:
    analysis = AnalysisResult.model_validate(valid_analysis_data())
    assert analysis.match_score == 84
    assert analysis.job_title == "Business Analyst"


@pytest.mark.parametrize("score", [-1, 101])
def test_analysis_model_rejects_out_of_range_score(score: int) -> None:
    data = valid_analysis_data()
    data["match_score"] = score
    with pytest.raises(ValidationError):
        AnalysisResult.model_validate(data)


def test_analysis_model_rejects_missing_field() -> None:
    data = valid_analysis_data()
    del data["missing_skills"]
    with pytest.raises(ValidationError):
        AnalysisResult.model_validate(data)


@pytest.mark.parametrize(
    ("choice", "expected"),
    [
        (LengthChoice.SHORT, (200, 275)),
        (LengthChoice.STANDARD, (300, 400)),
        (LengthChoice.DETAILED, (400, 500)),
    ],
)
def test_word_count_ranges(
    choice: LengthChoice,
    expected: tuple[int, int],
) -> None:
    assert choice.word_range == expected
