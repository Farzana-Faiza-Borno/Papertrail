# PaperTrail - every part explained (for your understanding and viva)

## 1. The big picture
PaperTrail is a layered web application. Each layer has one job and only talks to the layer below it.

| Layer | Files | Job |
|-------|-------|-----|
| Web (HTTP) | `main.py`, `literature_api.py`, `conference_api.py`, `review_api.py`, `templates/` | receive requests, check the shape of the data (Pydantic), return JSON or HTML |
| Services (business rules) | `services.py`, `literature_service.py`, `conference_service.py`, `reminders.py` | the rules: valid status changes, duplicate checks, scoring, reminders |
| Repositories (storage) | `repositories.py`, `db.py` | the only place with SQL; talks to SQLite |
| Helpers / adapters | `pdf_reader.py`, `document_reader.py`, `section_parser.py`, `metadata.py`, `topics.py`, `relevance.py`, `extractors.py`, `review_parser.py`, `citation.py`, `notifiers.py`, `events.py` | small focused tools used by the services |
| Models | `models.py` | plain data classes (`Paper`, `Deadline`, `Task`, `ReviewComment`, `Conference`, `ResearchArea`, `Literature`) and the status rules |

Why layers? You can test business rules without a database or a browser, and you can change one part (for example the PDF library) without touching the others.

## 2. One request from start to end: "change a paper's status"
1. Browser sends `PATCH /api/papers/3/status` (or the HTML form posts to `/ui/papers/3/status`).
2. `main.py` validates the body (`StatusIn`) and calls `PaperService.change_status`.
3. The service loads the paper through `PaperRepository`, asks `can_transition(old, new)` (table `ALLOWED_TRANSITIONS` in `models.py`). If illegal it raises `InvalidTransitionError` (returned as HTTP 409).
4. If legal: the repository updates SQLite, and the service **publishes** a `STATUS_CHANGED` event on the `EventBus`.
5. The `NotificationObserver` receives the event and asks the `Notifier` (in-app) to store a message. The home page shows it.
The service never knows who is listening: that is the Observer pattern.

## 3. Part by part
**models.py** - data classes and rules. `PaperStatus` (idea, drafting, submitted, under_review, revision, accepted, rejected, dropped), `ALLOWED_TRANSITIONS` (what may follow what), `STATUS_GROUPS` (To work / In progress / Accepted / Rejected-dropped for the dashboard). Adding a status = edit this file only.

**db.py** - SQL `CREATE TABLE` statements and `get_connection`. Tables: papers, deadlines, tasks, reviews, conferences, reminder_log, research_areas, literature. SQLite stores everything in one file (persistent storage).

**repositories.py** - one class per table (`PaperRepository`, `DeadlineRepository`, ...). Services receive them in their constructors. In unit tests they are replaced by mocks.

**services.py** - `PaperService` (create/validate, status changes, summary counts), `DeadlineService` (add, upcoming, due items), `TaskService` (progress %), `ReviewService` (add, import, list). Custom errors (`NotFoundError`, `ValidationError`, `InvalidTransitionError`) become HTTP 404 / 422 / 409.

**events.py** - `EventBus`, `Observer`, event names. `publish(event)` calls `update(event)` on every subscriber.

**notifiers.py** - `Notifier` interface; `InAppNotifier` (stores messages), `EmailNotifier` (sends email through `EmailAdapter`), `NotifierFactory.create("inapp" | "email")`, and `NotificationObserver` (turns events into messages).

**citation.py** - Strategy pattern: `IEEEFormatter`, `APAFormatter`; `CitationExporter` uses whichever one it is given.

**reminders.py** - `DueItem` (one upcoming deadline), `ReminderService.due_soon` (list for the home page), `run` (publishes events, but only once per item per day using `ReminderLog`), `reminder_loop` (background task started when the app starts, repeating every hour).

**conference_service.py** - watchlist rules: needs a name and at least one deadline; abstract date cannot be after the paper date; `next_deadline`; `due_items` only for conferences marked "I want to participate".

**review_parser.py** - splits pasted text into one comment per reviewer using headers such as `Reviewer 1`, `Reviewer #2:`, `Meta-Reviewer`. If no header is found the whole text is one comment. A first paragraph before the reviewers (decision letter) is kept as "General / decision letter".

**document_reader.py** - turns `.txt`, `.docx` (read as a zip containing XML, no extra library) and `.pdf` (through the PDF adapter) into plain text.

**Literature screener**
`pdf_reader.py` (Adapter over pypdf) -> `section_parser.py` (keeps only abstract, introduction, conclusion, limitations, future work, with size caps) -> `metadata.py` (guess title, year, conference/journal) -> `extractors.py` (Strategy: free rule-based extractor or optional AI) -> `topics.py` (keyword topic detection) -> `relevance.py` (score) -> `literature_service.py` (puts the pipeline together) -> saved in table `literature`.
Score = 65 % keyword coverage + 35 % cosine similarity of the research-area text and the paper's key sections, +10 if a keyword is in the title. Verdict: High >= 60, Medium >= 30, Low otherwise. The matched keywords explain the score.

**main.py** - `create_app()` is the "composition root": it creates the connection, repositories, services, event bus and routes, and injects them (dependency injection). It also starts the reminder loop. Because everything is passed in, tests can create an app with an in-memory database.

**templates/** - Jinja2 HTML pages (home, paper, conferences, reviews, literature areas). Elements have ids (`add-paper`, `status-select`) so Selenium can find them.

## 4. The five design patterns in plain words
| Pattern | Category | Where | Problem solved | Rejected alternative |
|---------|----------|-------|----------------|----------------------|
| Observer | Behavioral | `events.py`, `NotificationObserver` | many reactions to one change without coupling | services calling the notifier directly |
| Strategy | Behavioral | `citation.py`, `extractors.py` | swap an algorithm (citation style, extraction method) without editing the caller | if/else on a mode flag |
| Factory | Creational | `NotifierFactory` | create the right notifier by name | `EmailNotifier()` scattered everywhere |
| Adapter | Structural | `EmailAdapter`, `PdfTextReader` | hide an awkward library behind one simple method so it can be mocked | calling smtplib/pypdf inside the logic |
| Repository | Structural | `repositories.py` | keep SQL in one place | SQL inside services |

## 5. Testing explained
* **TDD**: write a failing test (red), write the smallest code to pass (green), clean up (refactor). Your commits should show test first.
* **Mock**: a fake object that records calls, so a unit test needs no database, network or file. Examples: `Mock()` repositories in `test_paper_service.py`; `patch("app.notifiers.smtplib.SMTP")` so no email is sent; `patch("app.pdf_reader.PdfReader")` so no real PDF is needed; a mock AI function in `test_extractors.py`.
* **Types of tests here**: unit (mocked), integration (real in-memory SQLite in `test_repositories.py`), API (FastAPI `TestClient`, real sample PDFs and a real `.docx`), contract (`test_openapi_contract.py`), UI (Selenium, headless Chrome).
* **Coverage**: percent of code lines run by the tests (`pytest --cov=app`). CI fails below 85 %. Current: 98 %.

## 6. Git and CI explained
* Feature branch = a separate line of work (`feature/<name>`); a Pull Request asks to merge it into `main` after review.
* Merge conflict = two branches changed the same lines; Git cannot choose, so you edit the file, keep the right text, commit.
* `.github/workflows/ci.yml` is run by GitHub on each push: install, run tests with coverage, check the OpenAPI file is up to date, run Selenium.

## 7. The new tool: OpenAPI / Swagger
FastAPI builds an OpenAPI description (JSON) of every endpoint from the Pydantic models. Swagger UI (`/docs`) shows it and lets you try requests. We went further than a demo: `scripts/export_openapi.py` saves the spec to `docs/openapi.json`, `tests/test_openapi_contract.py` fails if the saved spec differs from the real API, and CI re-checks it. So the documentation can never silently go out of date. Alternative compared: Postman (hand-maintained collections).

## 8. Likely viva questions (short answers)
1. *Why layers?* Testability and easy change; each layer has one job.
2. *How does a status change reach a notification?* Service publishes an event; the observer subscribed to the bus sends a notification.
3. *Why do services take repositories in the constructor?* Dependency injection: in tests we pass mocks.
4. *Show a mock.* `test_change_status_updates_and_publishes_event`: repo and bus are `Mock`; assertions check calls.
5. *How do you avoid duplicate reminders?* `ReminderLog` stores a key per item per day; `run` skips keys already sent.
6. *How are reviews split?* Regular expression for header lines; fallback: one comment.
7. *How is relevance computed and why is it explainable?* Keyword coverage + cosine similarity; matched keywords are shown.
8. *What does the screener not do?* Scanned PDFs (no OCR), perfect section detection, true summarisation, any Microsoft CMT integration.
9. *How would you add a new citation style?* New `CitationFormatter` subclass + register in `FORMATTERS` + test first.
10. *What was your own contribution and what did AI help with?* Answer honestly using `docs/ai-usage.md`.

## 9. Honest limitations
Rule-based extraction is approximate; title, year and type are guesses; topic list is a small keyword table; review splitting depends on clear reviewer headers; Selenium tests and CI were not run by the author of the generated code; only synthetic samples were tested.
