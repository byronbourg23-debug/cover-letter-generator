"""OpenAI Responses API integration."""

from __future__ import annotations

import logging
from typing import Any

from openai import (
    APIConnectionError,
    APIError,
    APITimeoutError,
    AuthenticationError,
    OpenAI,
    RateLimitError,
)
from pydantic import ValidationError

from models import AnalysisResult, LengthChoice
from prompts import (
    ANALYSIS_SYSTEM_PROMPT,
    COVER_LETTER_SYSTEM_PROMPT,
    build_analysis_input,
    build_cover_letter_input,
    build_repair_input,
    build_revision_input,
)

LOGGER = logging.getLogger(__name__)


class AIServiceError(Exception):
    """User-facing error raised for AI configuration or request failures."""


class InvalidStructuredResponseError(AIServiceError):
    """Raised after both structured analysis attempts fail validation."""


class AIService:
    """Perform analysis and writing requests using the OpenAI SDK."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        client: Any | None = None,
    ) -> None:
        if not api_key:
            raise AIServiceError("OPENAI_API_KEY is missing.")
        self.model = model
        self.client = client if client is not None else OpenAI(api_key=api_key)

    def _translate_api_error(self, exc: Exception) -> AIServiceError:
        """Convert SDK exceptions to concise, actionable errors."""
        if isinstance(exc, AuthenticationError):
            return AIServiceError(
                "OpenAI authentication failed. Check OPENAI_API_KEY in your "
                ".env file."
            )
        if isinstance(exc, RateLimitError):
            return AIServiceError(
                "The OpenAI rate limit or account quota was reached. Wait and "
                "try again, or review your API account limits."
            )
        if isinstance(exc, (APIConnectionError, APITimeoutError)):
            return AIServiceError(
                "Could not reach OpenAI. Check your internet connection and "
                "try again."
            )
        if isinstance(exc, APIError):
            return AIServiceError(
                "The OpenAI API could not complete the request. Try again later."
            )
        return AIServiceError("The AI request failed unexpectedly.")

    def _parse_analysis_response(self, response: Any) -> AnalysisResult:
        """Validate parsed SDK output, with a raw-text compatibility fallback."""
        parsed = getattr(response, "output_parsed", None)
        if isinstance(parsed, AnalysisResult):
            return parsed
        if parsed is not None:
            return AnalysisResult.model_validate(parsed)

        output_text = getattr(response, "output_text", "")
        if not output_text:
            raise ValueError("The model returned no structured analysis.")
        return AnalysisResult.model_validate_json(output_text)

    def _analysis_request(self, input_text: str) -> AnalysisResult:
        """Make one structured analysis request."""
        response = self.client.responses.parse(
            model=self.model,
            instructions=ANALYSIS_SYSTEM_PROMPT,
            input=input_text,
            text_format=AnalysisResult,
        )
        return self._parse_analysis_response(response)

    def analyze(self, resume_text: str, job_posting: str) -> AnalysisResult:
        """Analyze resume fit, retrying once for an invalid structured result."""
        first_input = build_analysis_input(resume_text, job_posting)
        try:
            return self._analysis_request(first_input)
        except (ValidationError, ValueError, TypeError) as first_error:
            LOGGER.warning(
                "Structured analysis validation failed; retrying once."
            )
            reason = type(first_error).__name__
        except Exception as exc:
            raise self._translate_api_error(exc) from exc

        repair_input = build_repair_input(
            resume_text,
            job_posting,
            failure_reason=reason,
        )
        try:
            return self._analysis_request(repair_input)
        except (ValidationError, ValueError, TypeError) as exc:
            raise InvalidStructuredResponseError(
                "OpenAI returned invalid structured analysis twice. No letter "
                "was generated. Try again or choose another OPENAI_MODEL."
            ) from exc
        except Exception as exc:
            raise self._translate_api_error(exc) from exc

    @staticmethod
    def _clean_letter(text: str) -> str:
        """Remove accidental code fences while leaving prose unchanged."""
        cleaned = text.strip()
        if cleaned.startswith("```") and cleaned.endswith("```"):
            lines = cleaned.splitlines()
            if len(lines) >= 3:
                cleaned = "\n".join(lines[1:-1]).strip()
        if not cleaned:
            raise AIServiceError("OpenAI returned an empty cover letter.")
        return cleaned

    def _text_request(self, input_text: str) -> str:
        """Make one plain-text writing request."""
        try:
            response = self.client.responses.create(
                model=self.model,
                instructions=COVER_LETTER_SYSTEM_PROMPT,
                input=input_text,
            )
        except Exception as exc:
            raise self._translate_api_error(exc) from exc
        return self._clean_letter(getattr(response, "output_text", ""))

    def generate_cover_letter(
        self,
        *,
        resume_text: str,
        job_posting: str,
        analysis: AnalysisResult,
        tone: str,
        length: LengthChoice,
        emphasis: str,
        additional_instructions: str,
    ) -> str:
        """Generate the initial cover letter from validated analysis."""
        return self._text_request(
            build_cover_letter_input(
                resume_text=resume_text,
                job_posting=job_posting,
                analysis=analysis,
                tone=tone,
                length=length,
                emphasis=emphasis,
                additional_instructions=additional_instructions,
            )
        )

    def revise_cover_letter(
        self,
        *,
        existing_letter: str,
        revision_instructions: str,
        resume_text: str,
        job_posting: str,
        analysis: AnalysisResult,
        tone: str,
        length: LengthChoice,
        emphasis: str,
        additional_instructions: str,
    ) -> str:
        """Revise the current letter without relaxing factual safeguards."""
        return self._text_request(
            build_revision_input(
                existing_letter=existing_letter,
                revision_instructions=revision_instructions,
                resume_text=resume_text,
                job_posting=job_posting,
                analysis=analysis,
                tone=tone,
                length=length,
                emphasis=emphasis,
                additional_instructions=additional_instructions,
            )
        )
