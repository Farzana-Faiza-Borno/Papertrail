# Testing

## Strategy
| Level | Files | Notes |
|-------|-------|-------|
| Unit (mocked) | `test_paper_service.py`, `test_other_services.py`, `test_patterns.py` | Repositories, event bus, notifier and `smtplib` are replaced with `unittest.mock` |
| Integration | `test_repositories.py` | Real in-memory SQLite |
| API / system | `test_api.py` | FastAPI `TestClient` |
| Unit (mocked) | `test_literature_service.py`, `test_extractors.py`, `test_pdf_reader.py` | pdf reader, repositories, extractor and scorer are mocked; AI function is a mock |
| Pure logic | `test_section_parser.py`, `test_metadata_topics.py`, `test_relevance.py` | headings, title/year/type guesses, topics, scoring |
| API (real PDFs) | `test_literature_api.py` | uses the synthetic PDFs in `samples/` |
| Unit (mocked) | `test_conference_service.py`, `test_reminders.py`, `test_review_parser.py`, `test_document_reader.py` | repository and event bus are mocks; the reminder loop is tested with a mocked service |
| API (new features) | `test_api.py` | status groups, review import (text and real .docx), conferences, reminder de-duplication, background scheduler |
| Contract | `test_openapi_contract.py` | Committed `docs/openapi.json` must match the app |
| UI | `tests/ui/test_selenium.py` | Headless Chrome via Selenium |

## TDD workflow used (Red → Green → Refactor)
1. Write one failing test (commit: `test: add failing test for <behaviour>`).
2. Write the smallest code that passes (commit: `feat: implement <behaviour>`).
3. Refactor with tests green (commit: `refactor: ...`).
Your Git history shows this order – that is your TDD evidence.

## What is mocked and why
| Dependency | Mock | Reason |
|------------|------|--------|
| pypdf | `patch("app.pdf_reader.PdfReader")` | test PDF errors and scanned files without real PDFs |
| AI model | `Mock(return_value='{...}')` passed to `LLMExtractor` | no network, test JSON parsing and fallback |
| Database | `Mock()` repositories in service tests | fast, no file/DB needed, tests only business logic |
| Email server | `patch("app.notifiers.smtplib.SMTP")` | no real network/mail in tests |
| Notifier / event bus | `Mock()` | verify that the right message is sent |

## Coverage summary
Run `pytest --cov=app --cov-report=term-missing` and paste the table here. Reference run:

| Module | Coverage |
|--------|----------|
| Most modules (events, models, notifiers, repositories, extractors, metadata, relevance, topics, pdf_reader, literature_service) | 100 % |
| literature_api.py / main.py / services.py / section_parser.py / citation.py | 93 - 99 % |
| **Total** | **98 %** (141 tests pass here; 3 Selenium tests run in CI) |

Replace with your own latest numbers and add a screenshot of the terminal and the green GitHub Actions run.

## Selenium tests
- add a paper and see it in the list
- change status and see the notification; add a deadline
CI installs Chrome automatically (preinstalled on GitHub's `ubuntu-latest`).
