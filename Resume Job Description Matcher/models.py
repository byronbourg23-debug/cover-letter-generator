"""Validated data models used by the application."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class LengthChoice(str, Enum):
    """Supported cover-letter lengths."""

    SHORT = "short"
    STANDARD = "standard"
    DETAILED = "detailed"

    @property
    def word_range(self) -> tuple[int, int]:
        """Return the requested inclusive word-count range."""
        return {
            LengthChoice.SHORT: (200, 275),
            LengthChoice.STANDARD: (300, 400),
            LengthChoice.DETAILED: (400, 500),
        }[self]


class AnalysisResult(BaseModel):
    """Structured resume-to-job comparison returned by the AI service."""

    model_config = ConfigDict(extra="forbid")

    job_title: str
    company_name: str
    location: str
    match_score: int = Field(ge=0, le=100)
    required_skills: list[str]
    preferred_skills: list[str]
    matching_skills: list[str]
    missing_skills: list[str]
    transferable_skills: list[str]
    relevant_experience: list[str]
    important_keywords: list[str]
    recommended_emphasis: list[str]
    potential_concerns: list[str]

    @field_validator(
        "required_skills",
        "preferred_skills",
        "matching_skills",
        "missing_skills",
        "transferable_skills",
        "relevant_experience",
        "important_keywords",
        "recommended_emphasis",
        "potential_concerns",
    )
    @classmethod
    def clean_list_items(cls, values: list[str]) -> list[str]:
        """Trim list items and reject blank or non-string entries."""
        cleaned: list[str] = []
        for value in values:
            if not isinstance(value, str):
                raise ValueError("All analysis list entries must be strings.")
            item = value.strip()
            if not item:
                raise ValueError("Analysis list entries cannot be blank.")
            cleaned.append(item)
        return cleaned

    @field_validator("job_title", "company_name", "location")
    @classmethod
    def clean_metadata(cls, value: str) -> str:
        """Trim extracted job metadata while allowing unknown empty fields."""
        return value.strip()
