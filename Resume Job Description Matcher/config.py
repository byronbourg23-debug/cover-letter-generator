"""Local application configuration."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
RESUME_DIR = BASE_DIR / "resume"
OUTPUT_DIR = BASE_DIR / "output"

APPLICANT_NAME = "Byron Bourg"
DEFAULT_TONE = "professional"
DEFAULT_LENGTH = "standard"
DEFAULT_MODEL = "gpt-5.4-mini"
MAX_RESUME_FILE_SIZE_MB = 10
MIN_EXTRACTED_RESUME_CHARACTERS = 100
MIN_JOB_POSTING_CHARACTERS = 100
MIN_JOB_POSTING_WORDS = 20

ALLOWED_TONES = (
    "professional",
    "conversational",
    "confident",
    "concise",
    "enthusiastic",
)


def get_api_key() -> str:
    """Return the configured API key without logging or displaying it."""
    return os.getenv("OPENAI_API_KEY", "").strip()


def get_model() -> str:
    """Return the configured model name."""
    return os.getenv("OPENAI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
