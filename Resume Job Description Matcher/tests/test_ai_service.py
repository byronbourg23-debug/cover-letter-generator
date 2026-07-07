from types import SimpleNamespace
from unittest.mock import Mock

from ai_service import AIService
from models import AnalysisResult


def valid_analysis_data() -> dict[str, object]:
    return {
        "job_title": "Analyst",
        "company_name": "Acme",
        "location": "",
        "match_score": 75,
        "required_skills": ["SQL"],
        "preferred_skills": [],
        "matching_skills": ["SQL"],
        "missing_skills": [],
        "transferable_skills": [],
        "relevant_experience": ["Analyzed data with SQL"],
        "important_keywords": ["SQL"],
        "recommended_emphasis": ["Data analysis"],
        "potential_concerns": [],
    }


def test_analysis_retries_once_after_invalid_structured_response() -> None:
    client = Mock()
    client.responses.parse.side_effect = [
        SimpleNamespace(output_parsed=None, output_text='{"invalid": true}'),
        SimpleNamespace(
            output_parsed=AnalysisResult.model_validate(valid_analysis_data()),
            output_text="",
        ),
    ]
    service = AIService(api_key="test-key", model="test-model", client=client)

    result = service.analyze("resume", "posting")

    assert result.match_score == 75
    assert client.responses.parse.call_count == 2
