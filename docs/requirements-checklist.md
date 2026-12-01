# Requirements checklist - lab sheet vs this project

Legend: **DONE** = provided by the project (check it yourself) | **YOU** = you must do it | **CHECK** = provided but unverified by me.

## What the project must include
| # | Requirement from the lab sheet | Status | Evidence / where |
|---|--------------------------------|--------|------------------|
| 1 | Functional and non-functional requirements with user stories | DONE | `docs/requirements.md` (FR1-FR23, NFR1-NFR9, 14 user stories) |
| 1 | Simple prototype or mock-up | YOU | The running app is a working prototype; also draw 2 wireframes (home page, paper page) in Figma/Canva and save screenshots |
| 1 | Process model with short justification | DONE | `docs/requirements.md` section 7 (Incremental). Rewrite the justification in your own words |
| 2 | At least 3 patterns from at least 2 categories | DONE | Observer, Strategy (behavioral); Factory (creational); Adapter, Repository (structural) - `docs/design.md` |
| 2 | UML class diagram | DONE | Mermaid diagram in `docs/design.md`; render it (GitHub shows it, or mermaid.live) and export an image for the report |
| 2 | For each pattern: problem solved + one rejected alternative | DONE | Pattern tables in `docs/design.md` and `docs/literature-screener.md` |
| 3 | Unit tests written using TDD | YOU | 141 tests exist; the TDD evidence is **your commit order** (test commit before code commit) - see `docs/git-workflow.md` |
| 3 | Mocks to isolate external dependencies | DONE | Mocked repositories, event bus, `smtplib`, `pypdf`, AI function - `docs/testing.md` |
| 3 | Test coverage summary | DONE | 98 % - run `pytest --cov=app --cov-report=term-missing` and screenshot your own run |
| 4 | Feature branches with consistent naming | YOU | Plan and naming in `docs/git-workflow.md` |
| 4 | Pull requests with reviews (one accepted, one rejected/revised) | YOU | Plan in `docs/git-workflow.md` |
| 4 | At least one merge conflict + note on resolving it | YOU | Steps and note template in `docs/git-workflow.md` |
| 4 | Meaningful commit messages and a clear README | DONE (README) / YOU (commits) | `README.md`, `START_HERE.md`; write your own commit messages |
| 5 | One new tool/technique beyond the syllabus | DONE | OpenAPI/Swagger (listed under *Documentation* on the lab sheet) |
| 5 | Learn and apply it, not just demo | CHECK | Used for a contract test + CI drift check (`tests/test_openapi_contract.py`, `scripts/export_openapi.py`); you must really learn it and log it |
| 5 | Comparison with an alternative | DONE (draft) | `docs/learning-log.md` (OpenAPI vs Postman) - edit with your real reasons |

## Project properties
| Requirement | Status | Evidence |
|-------------|--------|----------|
| Non-trivial application, SDLC followed | DONE | requirements -> design -> implementation -> tests -> CI |
| At least 5 functional modules | DONE | 9: papers/status, deadlines, tasks, reviews (+import), notifications, citations, literature screener, conferences, reminders/dashboard |
| Data stored persistently | DONE | SQLite `papertrail.db` |
| Easy to extend with new features | DONE | Strategy / Factory / Repository; "Extending" section in `README.md` |

## What to submit
| Item | Status | Where |
|------|--------|-------|
| GitHub repository link | YOU | after `git push` |
| Project report (requirements, process model, UML, test report, Git screenshots) | YOU | outline in `docs/report-outline.md` |
| Learning log | YOU | template `docs/learning-log.md` |
| Reflection essay 500-700 words | YOU | guide `docs/reflection-essay.md` |
| Live demo and short viva (about 5 minutes) | YOU | demo script in `START_HERE.md` section 3; questions in `docs/code-walkthrough.md` |
| State AI use in the report | YOU | `docs/ai-usage.md` |

## Marking scheme (20 marks) - what covers it
| Criterion | Marks | Covered by | Your part |
|-----------|-------|------------|-----------|
| Use of sessional techniques (process model, patterns, TDD and mocks, Selenium, CI, Git workflow) | 5 | all present in the project | run them, show them, explain the Git workflow |
| New tool or technique | 4 | OpenAPI contract + CI check | learn it, compare with Postman, explain it |
| Self-directed learning (core CO4) | 5 | templates only | **entirely yours**: honest log, challenges, resource evaluation |
| Product quality, demo and Git evidence | 4 | working app, tests, CI file | green CI, clean PR history, viva |
| Future plan and presentation | 2 | essay guide, report outline | realistic next-skill plan (for example Docker) |

## Not verified by me - please check
* The 3 Selenium tests and the GitHub Actions workflow were written but could not be run where I built the project.
* PDF parsing was tested on synthetic PDFs only; try 2-3 real papers.
* Review import was tested on synthetic review text; real Microsoft CMT exports may be laid out differently. There is no CMT integration: copy the review text or save it as a document and import it.

## Checked against the lab manual and lab sheets you uploaded
| Source | What it says | Status here |
|--------|--------------|-------------|
| Lab 6 manual | project may be "C++ or another approved language" | **YOU**: get approval for Python (message your instructor) |
| Lab 6 manual | SRS before implementation, design document, mid-project review, final report and presentation | SRS = `docs/requirements.md`; design = `docs/design.md`; keep dates of your mid review |
| Lab 2 sheet | at least 10 functional and 8 non-functional requirements, 5 user stories, assumptions and constraints, compare 2 other process models | 23 FR, 9 NFR, 14 stories; **YOU**: add an "Assumptions and constraints" paragraph and one line each on why Waterfall and Scrum are less suitable (already drafted in section 7) |
| Lab 2 sheet | 3 feature branches, 3 pull requests, merged | **YOU** (plan in `docs/git-workflow.md`) |
| Lab 3 | pattern documentation format (15 points) and code review checklist | condensed in `docs/simple-guide.md` section 1; use the 15 headings in your report for your 3 main patterns |
| Lab 1 | init, commit, push, branch, merge, conflict, fork + pull request | **YOU**; optional: ask a friend to fork your repo and send you a PR (this is your "reviewed PR") |
| Lab 5 | normal, boundary and invalid tests; failed-test demonstration; screenshot of all tests passing | tests exist; demo steps in `docs/simple-guide.md` section 2.6; **YOU** take the screenshots |
