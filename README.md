[README.md](https://github.com/user-attachments/files/29765631/README.md)
# cover-letter-generator# Cover Letter Generator

Cover Letter Generator is a Python command-line application that compares a
saved resume with a full job posting, shows an evidence-based match analysis,
and creates a customized cover letter. It saves the approved letter as both a
plain-text file and a professionally formatted Word document.

The application supports PDF, DOCX, and TXT resumes. Candidate claims are
constrained to information found in the resume, including during revisions.

## Requirements

- Python 3.11 or newer
- An OpenAI API key with access to the configured model
- Internet access while generating a letter

## Setup

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

For Windows Command Prompt, activate with:

```bat
.venv\Scripts\activate.bat
```

## API configuration

Copy the example environment file:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and replace the placeholder:

```text
OPENAI_API_KEY=your_real_api_key
OPENAI_MODEL=gpt-5.4-mini
```

Do not commit `.env`. The `.gitignore` file excludes it. `OPENAI_MODEL` is
optional; if omitted, the default in `config.py` is used. Choose a model that
supports the Responses API and Structured Outputs.

## Add a resume

Place one resume in the `resume` folder:

```text
resume/Byron_Bourg_Resume.pdf
```

Supported extensions are `.pdf`, `.docx`, and `.txt`. If there are multiple
supported files, the program displays a numbered selection menu. The original
file is only read and is never modified. Scanned, image-only PDFs need OCR
before this program can extract their text.

The applicant name and other local defaults are editable in `config.py`.

## Run the interactive program

```bash
python generate_cover_letter.py
```

Paste the full job posting when prompted. Type `END` by itself on a new line to
finish. The program then asks for tone, length, emphasis, and optional
instructions. After showing the analysis and letter, it offers save, revision,
and cancel options.

## Command-line arguments

View all options:

```bash
python generate_cover_letter.py --help
```

Examples:

```bash
python generate_cover_letter.py --resume resume/my_resume.pdf
python generate_cover_letter.py --job-file job_posting.txt
python generate_cover_letter.py --tone confident
python generate_cover_letter.py --length standard
python generate_cover_letter.py --emphasis "Dynamics 365 and ERP implementation"
```

Arguments can be combined:

```bash
python generate_cover_letter.py \
  --resume resume/my_resume.docx \
  --job-file job_posting.txt \
  --tone conversational \
  --length short \
  --emphasis "SQL and UAT"
```

Any omitted workflow option is requested interactively. Additional letter
instructions are always requested and can be skipped by pressing Enter.

## Output

Approved letters are saved locally in `output`:

```text
output/Company_Job_Title_Cover_Letter.txt
output/Company_Job_Title_Cover_Letter.docx
```

Filenames are sanitized for macOS and Windows. Existing files are never
overwritten; a number is added to both new filenames.

## Tests

Tests do not make live API calls:

```bash
pytest
```

You can also run a syntax check:

```bash
python -m compileall -q .
```

## Privacy

Resume text and the pasted job posting are sent to the configured OpenAI API
model for analysis and letter generation. Review the provider's current data
and privacy policies before use with sensitive information.

The application:

- keeps resume files, generated documents, and configuration files local;
- does not use an external database;
- does not save the pasted job posting;
- does not log full resume, posting, or generated-letter content;
- does not hard-code or print the API key.

The `.gitignore` excludes `.env`, files placed in `resume`, and files generated
in `output`.

## Troubleshooting

### `OPENAI_API_KEY is not set`

Create `.env` from `.env.example`, add a valid API key, and run the command from
the project folder.

### Authentication or quota error

Confirm the key is active and that the API account has access and available
quota. ChatGPT subscriptions and API billing are separate.

### No resume found

Add a PDF, DOCX, or TXT file to `resume`, or pass its path with `--resume`.

### Not enough extracted resume text

The document may be empty, corrupted, or a scanned PDF. Run OCR on scanned
documents or export the resume to DOCX/TXT.

### Invalid structured analysis

The program automatically retries once. If both attempts fail, try again or set
a different Structured Outputs-capable model in `.env`.

### Network or rate-limit error

Check the network connection and retry later. For repeated quota or rate-limit
errors, inspect the API account limits.

### Word document cannot be saved

Close any open copy of the target document and verify write permissions and
free disk space in the project folder.

## Known limitations

- Match scores are internal estimates, not guaranteed ATS scores.
- Resume extraction does not perform OCR.
- The model can still produce imperfect prose; review every letter before use.
- The application cannot verify claims outside the supplied resume.
- Job-posting company, title, and location detection depends on the posting
  containing those details.
