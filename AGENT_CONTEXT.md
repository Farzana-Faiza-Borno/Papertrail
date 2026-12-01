# AGENT_CONTEXT.md – paste this into any AI assistant to continue the project

## Project
PaperTrail: research paper and deadline manager. University course project (CSE 3206 Software Engineering
Sessional, RUET). Python 3.12, FastAPI, SQLite (sqlite3, no ORM), Jinja2 templates, pytest, unittest.mock,
Selenium, GitHub Actions.

## Hard rules (grading)
- Keep ≥ 5 modules, persistent storage, easy extension.
- Keep patterns: Observer (`app/events.py`), Strategy (`app/citation.py`), Factory + Adapter (`app/notifiers.py`), Repository.
- TDD: write the failing test FIRST, then the code. Mock repositories/network/email in unit tests.
- Coverage must stay ≥ 85 % (CI enforces).
- OpenAPI is the self-learned tool: after any API change run `python scripts/export_openapi.py` and commit `docs/openapi.json`.
- The student must understand every line (viva). Explain changes simply, keep code readable, no clever tricks.
- Use Conventional Commit messages; one feature per branch (`feature/<name>`).

## Layout
```
app/models.py        dataclasses + PaperStatus + ALLOWED_TRANSITIONS
app/db.py            sqlite schema + connection
app/repositories.py  SQL only
app/services.py      business rules (take repos + bus via constructor)
app/events.py        EventBus / Observer
app/notifiers.py     Notifier, InAppNotifier, EmailAdapter, NotifierFactory, NotificationObserver
app/citation.py      Strategy (IEEE, APA)
app/main.py          create_app(db_path, extractor=None, pdf_reader=None): JSON API + HTML UI
app/pdf_reader.py    Adapter over pypdf
app/section_parser.py  keeps ONLY abstract/intro/conclusion/limitations/future work (size capped)
app/metadata.py      guess title / year / conference-or-journal
app/topics.py        TOPIC_KEYWORDS + detect_topic
app/extractors.py    Strategy: HeuristicExtractor (free) / LLMExtractor(complete_fn)
app/relevance.py     RelevanceScorer (keyword coverage + cosine similarity)
app/literature_service.py  screening pipeline;  app/literature_api.py routes + CSV
app/conference_service.py + app/conference_api.py   conference watchlist
app/reminders.py     DueItem, ReminderService (dedupes per day), reminder_loop (background task)
app/review_parser.py split review text per reviewer;  app/document_reader.py  .txt/.docx/.pdf -> text
app/review_api.py    review import + all-reviews listing
samples/             3 SYNTHETIC sample PDFs (scripts/make_sample_pdfs.py)
app/templates/       index.html, paper.html
tests/               unit (mocks), repositories (real sqlite), API, OpenAPI contract
tests/ui/            Selenium (skipped when Chrome missing)
```

## Commands
```
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
pytest --ignore=tests/ui --cov=app --cov-report=term-missing
python scripts/export_openapi.py
```

## Current state
All modules implemented (paper tracker, deadlines, tasks, reviews+import, notifications, citations, literature screener, conference watchlist, auto reminders); 141 tests pass (98 % coverage); CI workflow written; docs in `docs/`.

## Notes on module 7
- Default extraction uses NO AI. Keep AI prompts under ~1,500 tokens per paper (only selected sections).
- Extraction is approximate by design; say so in the UI/docs.

## Possible next tasks (pick with the student)
- UI buttons for "mark task done" and "mark review addressed" (API already exists)
- Let the user edit extracted fields in the UI
- Add more topics to TOPIC_KEYWORDS
- Add MLA citation style (new Strategy class + test first)
- Add `/api/papers/{id}` DELETE with tests
- Dockerfile (candidate for next-skill plan)
- Show upcoming deadlines on the home page

## Prompt template
"Read AGENT_CONTEXT.md. Task: <what you want>. Follow TDD: show the failing test first, then the minimal
code. Do not change existing public behaviour. Tell me which files change and why, in simple words."

## Update (module 8: documents + UI refresh)
- app/file_store.py, file_service.py, file_api.py, table `files`: save drafts/datasets/code per paper; screened PDFs are kept too ("Open PDF").
- Reviews are only shown for papers in REVIEW_STAGES (under_review, revision, accepted, rejected) - see app/models.py.
- Screener page shows full cards (Topic, Year, Type, Works, Results, Limitations) with Read first / Skim / Skip.
- Nav order: Literature screener, My papers, Conferences, Reviews. Blue background in base.html.
