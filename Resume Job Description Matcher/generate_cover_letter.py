"""Command-line entry point for Cover Letter Generator."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from dotenv import load_dotenv

import config
from ai_service import AIService, AIServiceError
from document_exporter import ExportError, save_cover_letter
from job_input import JobPostingError, collect_job_posting, load_job_posting
from models import AnalysisResult, LengthChoice
from resume_parser import (
    ResumeError,
    discover_resume_files,
    extract_resume_text,
    select_resume_file,
)

LOGGER = logging.getLogger(__name__)
SEPARATOR = "=" * 60

TONE_CHOICES = {
    "1": "professional",
    "2": "conversational",
    "3": "confident",
    "4": "concise",
    "5": "enthusiastic",
}

LENGTH_CHOICES = {
    "1": LengthChoice.SHORT,
    "2": LengthChoice.STANDARD,
    "3": LengthChoice.DETAILED,
}

EMPHASIS_CHOICES = {
    "1": "Business analysis",
    "2": "Technical skills",
    "3": "ERP and Dynamics 365",
    "4": "Project management",
    "5": "Leadership and coaching",
    "6": "Data analysis",
    "7": "General fit",
}


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        description=(
            "Compare a resume with a job posting and create a factual, "
            "customized cover letter."
        )
    )
    parser.add_argument(
        "--resume",
        type=Path,
        help="Path to a PDF, DOCX, or TXT resume.",
    )
    parser.add_argument(
        "--job-file",
        type=Path,
        help="Path to a plain-text job posting.",
    )
    parser.add_argument(
        "--tone",
        type=str.lower,
        choices=tuple(config.ALLOWED_TONES),
        help="Cover-letter tone.",
    )
    parser.add_argument(
        "--length",
        type=str.lower,
        choices=tuple(choice.value for choice in LengthChoice),
        help="Cover-letter length.",
    )
    parser.add_argument(
        "--emphasis",
        help="Experience or skills to emphasize.",
    )
    return parser


def prompt_menu(prompt: str, choices: dict[str, object]) -> object:
    """Prompt until the user enters one of the supplied menu keys."""
    while True:
        value = input(prompt).strip()
        if value in choices:
            return choices[value]
        print(f"Please enter one of: {', '.join(choices)}.")


def choose_tone(argument: str | None) -> str:
    """Use a CLI tone or prompt for one."""
    if argument:
        return argument
    print("\nChoose a tone:")
    print("1. Professional")
    print("2. Conversational")
    print("3. Confident")
    print("4. Concise")
    print("5. Enthusiastic")
    return str(prompt_menu("Selection: ", TONE_CHOICES))


def choose_length(argument: str | None) -> LengthChoice:
    """Use a CLI length or prompt for one."""
    if argument:
        return LengthChoice(argument)
    print("\nChoose a length:")
    print("1. Short — approximately 200 to 275 words")
    print("2. Standard — approximately 300 to 400 words")
    print("3. Detailed — approximately 400 to 500 words")
    selected = prompt_menu("Selection: ", LENGTH_CHOICES)
    if not isinstance(selected, LengthChoice):
        raise RuntimeError("Unexpected length selection.")
    return selected


def choose_emphasis(argument: str | None) -> str:
    """Use a CLI emphasis or prompt for one."""
    if argument and argument.strip():
        return argument.strip()

    print("\nWhat experience or skills should the letter emphasize?")
    print("1. Business analysis")
    print("2. Technical skills")
    print("3. ERP and Dynamics 365")
    print("4. Project management")
    print("5. Leadership and coaching")
    print("6. Data analysis")
    print("7. General fit")
    print("8. Custom emphasis")

    choices: dict[str, str] = {**EMPHASIS_CHOICES, "8": "custom"}
    selection = str(prompt_menu("Selection: ", choices))
    if selection != "custom":
        return selection

    while True:
        custom = input("Enter the custom emphasis: ").strip()
        if custom:
            return custom
        print("Custom emphasis cannot be empty.")


def load_resume(resume_argument: Path | None) -> tuple[Path, str]:
    """Resolve and extract the chosen resume."""
    if resume_argument is not None:
        resume_path = resume_argument.expanduser()
    else:
        files = discover_resume_files(config.RESUME_DIR)
        resume_path = select_resume_file(files, input_func=input)

    resume_text = extract_resume_text(resume_path)
    print(f"\nLoaded resume: {resume_path.resolve()}")
    return resume_path, resume_text


def display_list(title: str, items: list[str]) -> None:
    """Print a titled bullet list, including a clear empty state."""
    print(f"\n{title}:")
    if not items:
        print("- None identified")
        return
    for item in items:
        print(f"- {item}")


def display_analysis(analysis: AnalysisResult) -> None:
    """Print a readable resume-to-job comparison."""
    print(f"\n{SEPARATOR}")
    print("JOB ANALYSIS")
    print(SEPARATOR)
    print(f"\nPosition: {analysis.job_title or 'Not identified'}")
    print(f"Company: {analysis.company_name or 'Not identified'}")
    print(f"Location: {analysis.location or 'Not identified'}")
    print(f"\nEstimated Match Score: {analysis.match_score}/100")
    print("This is an internal estimate, not a guaranteed ATS score.")
    display_list("Required Qualifications", analysis.required_skills)
    display_list("Preferred Qualifications", analysis.preferred_skills)
    display_list("Strong Matches", analysis.matching_skills)
    display_list("Transferable Experience", analysis.transferable_skills)
    display_list(
        "Missing or Unsupported Qualifications",
        analysis.missing_skills,
    )
    display_list("Relevant Resume Evidence", analysis.relevant_experience)
    display_list("Recommended Emphasis", analysis.recommended_emphasis)
    display_list("Potential Concerns", analysis.potential_concerns)


def display_letter(letter: str) -> None:
    """Print the generated cover letter."""
    print(f"\n{SEPARATOR}")
    print("COVER LETTER")
    print(SEPARATOR)
    print(f"\n{letter}\n")


def revision_menu(
    service: AIService,
    letter: str,
    *,
    resume_text: str,
    job_posting: str,
    analysis: AnalysisResult,
    tone: str,
    length: LengthChoice,
    emphasis: str,
    additional_instructions: str,
) -> str | None:
    """Offer revisions until the user chooses save or cancel."""
    options = {
        "2": "Create a fresh variation of this letter using the same evidence and settings.",
        "3": "Make the existing letter shorter and more direct.",
        "4": "Make the existing letter more conversational while remaining professional.",
        "5": "Make the existing letter more professional without making it stiff.",
        "6": "Improve the opening while preserving the rest of the letter where possible.",
        "7": "Improve the closing while preserving the rest of the letter where possible.",
    }

    while True:
        print("What would you like to do?\n")
        print("1. Save the cover letter")
        print("2. Regenerate it")
        print("3. Make it shorter")
        print("4. Make it more conversational")
        print("5. Make it more professional")
        print("6. Improve the opening")
        print("7. Improve the closing")
        print("8. Enter custom revision instructions")
        print("9. Cancel")
        choice = input("Selection: ").strip()

        if choice == "1":
            return letter
        if choice == "9":
            return None
        if choice == "8":
            instruction = input("Enter revision instructions: ").strip()
            if not instruction:
                print("Revision instructions cannot be empty.\n")
                continue
        elif choice in options:
            instruction = options[choice]
        else:
            print("Please enter a number from 1 through 9.\n")
            continue

        print("\nRevising the cover letter...")
        letter = service.revise_cover_letter(
            existing_letter=letter,
            revision_instructions=instruction,
            resume_text=resume_text,
            job_posting=job_posting,
            analysis=analysis,
            tone=tone,
            length=length,
            emphasis=emphasis,
            additional_instructions=additional_instructions,
        )
        display_letter(letter)


def run(args: argparse.Namespace) -> int:
    """Run the complete application workflow."""
    load_dotenv()

    _, resume_text = load_resume(args.resume)
    if not config.get_api_key():
        raise AIServiceError(
            "OPENAI_API_KEY is not set. Copy .env.example to .env, add your "
            "API key, and run the program again."
        )

    job_posting = (
        load_job_posting(args.job_file)
        if args.job_file is not None
        else collect_job_posting(input_func=input)
    )
    tone = choose_tone(args.tone)
    length = choose_length(args.length)
    emphasis = choose_emphasis(args.emphasis)
    additional_instructions = input(
        "\nAre there any additional instructions for the letter?\n"
        "Press Enter to skip.\n> "
    ).strip()

    service = AIService(api_key=config.get_api_key(), model=config.get_model())
    print("\nAnalyzing the resume against the job posting...")
    analysis = service.analyze(resume_text, job_posting)
    display_analysis(analysis)

    print("\nGenerating the cover letter...")
    letter = service.generate_cover_letter(
        resume_text=resume_text,
        job_posting=job_posting,
        analysis=analysis,
        tone=tone,
        length=length,
        emphasis=emphasis,
        additional_instructions=additional_instructions,
    )
    display_letter(letter)

    final_letter = revision_menu(
        service,
        letter,
        resume_text=resume_text,
        job_posting=job_posting,
        analysis=analysis,
        tone=tone,
        length=length,
        emphasis=emphasis,
        additional_instructions=additional_instructions,
    )
    if final_letter is None:
        print("Canceled. No files were saved.")
        return 0

    txt_path, docx_path = save_cover_letter(
        final_letter,
        company_name=analysis.company_name,
        job_title=analysis.job_title,
        output_dir=config.OUTPUT_DIR,
    )
    print("\nCover letter saved successfully:")
    print(f"- {txt_path.resolve()}")
    print(f"- {docx_path.resolve()}")
    return 0


def main() -> int:
    """Parse arguments and translate expected errors into concise messages."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
    )
    parser = build_parser()
    args = parser.parse_args()
    try:
        return run(args)
    except (ResumeError, JobPostingError, AIServiceError, ExportError) as exc:
        LOGGER.error("%s", exc)
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nCanceled by user. No incomplete output was saved.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
