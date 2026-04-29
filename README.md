# Submission Copilot

Submission Copilot is a local-first toolkit for checking journal submission requirements and generating common submission files such as title pages, cover letters, highlights, and author lists.

## Features

- Route manuscript, figure, table, supplementary, and author-information files.
- Extract structured content from local manuscript folders.
- Validate submissions against journal-specific rules.
- Generate submission documents from local templates.
- Keep reusable author profiles in a local author database.

## Privacy Model

Real manuscripts and author information should stay local. Do not commit generated submission packages, author databases, manifests, validation reports, or local cache directories.

The repository intentionally ignores:

- `.submission_cache/`
- `.claude/`
- `Submission_Ready/`
- `files_manifest.json`
- `validation_report.json`
- `author_info*.json`
- generated `.docx` outputs
- local `config.json` files

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Basic Usage

Scan a submission folder:

```bash
python scripts/file_router.py --dir path\to\submission_folder
```

Manage the local author database:

```bash
python scripts/author_db.py list
python scripts/author_db.py add --json "{\"name\":\"First Author\",\"email\":\"author@example.com\",\"affiliations\":[\"Department, University, Country\"]}"
```

Generate a submission package:

```bash
python scripts/submission_wizard.py --help
```

## Repository Hygiene

Before publishing or pushing changes, run a local privacy check for real names, emails, absolute paths, and API keys. If you create submission files locally, keep them outside Git unless they are fully anonymized examples.

## License

No license has been selected yet. Add a `LICENSE` file before publishing if you want others to reuse, modify, or distribute this project.
