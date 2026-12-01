# PaperTrail

<<<<<<< HEAD
A research paper and deadline manager with My Works, Literature Screener, and Conferences.
=======
A research paper and deadline manager for personal research workflows and literature screening.
>>>>>>> origin/main
Built for **CSE 3206 – Software Engineering Sessional (Lab 6, CO4)**, RUET.

Track papers (author order, venue, status), conference deadlines, team tasks and reviewer comments in one place,
with automatic deadline reminders and citation export.

## Features (modules)
| # | Module | What it does |
|---|--------|--------------|
| 1 | Paper tracker | Papers with ordered authors and a validated status workflow (idea → drafting → submitted → under review → revision → accepted/rejected) |
| 2 | Deadline manager | Abstract / full paper / camera-ready dates, upcoming-deadline queries |
| 3 | Team tasks | Tasks per paper with assignees and progress % |
| 4 | Review log | Reviewer comments and whether each was addressed |
| 5 | Notifications | Observer-driven alerts for status changes, new reviews, near deadlines |
| 6 | Citation exporter | IEEE and APA formats (easy to add more) |
| 8 | **Dashboard, review import, conferences, reminders** | Status groups incl. *dropped* with counts; import reviews from text/.txt/.docx/.pdf; list all reviews of rejected papers; conference watchlist with a participate flag; "due soon" panel; automatic daily reminders ([guide](START_HERE.md)) |
| 7 | **Literature screener** | Upload PDFs; extracts topic, year, type, works, results, limitations from abstract/intro/conclusion/future-work only and scores fit to your planned research area ([details](docs/literature-screener.md)) |

**Start here:** [`START_HERE.md`](START_HERE.md) – setup, testing, Git work, demo and viva checklist.

Data is stored persistently in SQLite (`papertrail.db`).

## Tech stack
Python 3.12+ · FastAPI · pypdf · SQLite · Jinja2 · pytest + pytest-cov · unittest.mock · Selenium · GitHub Actions ·
**OpenAPI/Swagger (new self-learned tool)**

## Quick start
```bash
git clone <your-repo-url> && cd papertrail
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```
- Web UI: http://127.0.0.1:8000 (papers) and http://127.0.0.1:8000/areas (literature screener; try the PDFs in `samples/`)
- Swagger UI (interactive API docs): http://127.0.0.1:8000/docs
- OpenAPI spec: `docs/openapi.json`

## Run the tests
```bash
pytest --ignore=tests/ui                         # unit + API + contract tests
pytest --cov=app --cov-report=term-missing       # with coverage
pytest tests/ui -v                               # Selenium (needs Chrome installed)
python scripts/export_openapi.py                 # regenerate the API contract after API changes
```

## Design patterns used
| Pattern | Category | Where | Rejected alternative |
|---------|----------|-------|----------------------|
| Observer | Behavioral | `app/events.py` | Services calling the notifier directly (tight coupling) |
| Strategy | Behavioral | `app/citation.py` | if/else on citation style |
| Factory | Creational | `app/notifiers.py` | `if kind == ...` scattered across the code |
| Adapter | Structural | `EmailAdapter` | Calling `smtplib` directly inside the notifier |
| Repository | Structural/architectural | `app/repositories.py` | SQL inside services |
| Strategy (2nd use) | Behavioral | `app/extractors.py` (rule-based vs AI extractor) | mode flag with if/else |
| Adapter (2nd use) | Structural | `app/pdf_reader.py` (pypdf) | calling pypdf directly |

Details, UML and justification: [`docs/design.md`](docs/design.md).

## Project documentation
- [`START_HERE.md`](START_HERE.md) – step-by-step setup and workflow
- [`docs/requirements-checklist.md`](docs/requirements-checklist.md) – lab-sheet requirements vs evidence
- [`docs/simple-guide.md`](docs/simple-guide.md) – the short version: patterns, tests, new tool, failed-test demo
- [`docs/code-walkthrough.md`](docs/code-walkthrough.md) – every part explained (for the viva)
- [`docs/requirements.md`](docs/requirements.md) – requirements, user stories, process model
- [`docs/design.md`](docs/design.md) – architecture, UML class diagram, patterns
- [`docs/literature-screener.md`](docs/literature-screener.md) – module 7: how it works, scoring, limits
- [`docs/testing.md`](docs/testing.md) – TDD, mocks, coverage summary
- [`docs/git-workflow.md`](docs/git-workflow.md) – branching, PRs, merge-conflict note
- [`docs/learning-log.md`](docs/learning-log.md) – self-directed learning log (OpenAPI/Swagger)
- [`docs/reflection-essay.md`](docs/reflection-essay.md) – essay guide/draft
- [`docs/report-outline.md`](docs/report-outline.md) – final report structure
- [`docs/ai-usage.md`](docs/ai-usage.md) – AI-assistance disclosure

## Extending
Add a citation style → subclass `CitationFormatter` and register it in `FORMATTERS`.
Add a notification channel → subclass `Notifier` and add a branch in `NotifierFactory`.
Add a status → edit `PaperStatus` and `ALLOWED_TRANSITIONS` in `app/models.py`.

## License
Academic project – RUET CSE 3206.
