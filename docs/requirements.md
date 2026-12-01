# Requirements & Process Model

## 1. Problem statement
Student research teams track papers, deadlines, author order and reviewer feedback in chat groups and
spreadsheets, so deadlines get missed and review comments get lost. PaperTrail centralises this.

## 2. Users
- **Team lead / publication secretary** – creates papers, sets deadlines, moves status.
- **Team member** – sees tasks, updates progress.
- **Supervisor (read-mostly)** – checks status and review responses.

## 3. Functional requirements
| ID | Requirement |
|----|-------------|
| FR1 | The system shall create a paper with title, venue, year and an ordered author list. |
| FR2 | The system shall reject papers with a blank title/venue, no authors, or an invalid year. |
| FR3 | The system shall move a paper through a fixed status workflow and reject illegal transitions. |
| FR4 | The system shall store deadlines (label + date) per paper. |
| FR5 | The system shall list deadlines due within N days. |
| FR6 | The system shall send reminders for upcoming deadlines. |
| FR7 | The system shall store tasks with assignee and completion state, and show progress %. |
| FR8 | The system shall store reviewer comments and mark each as addressed. |
| FR9 | The system shall notify the team on status change, new review comment and near deadline. |
| FR10 | The system shall export a citation in IEEE or APA style. |
| FR11 | The system shall persist all data between runs. |
| FR12 | The system shall provide a web UI and a documented REST API. |
| FR13 | The system shall let a team define a research area (name, description, keywords). |
| FR14 | The system shall accept PDF papers and extract only the abstract, introduction, conclusion, limitations and future-work sections. |
| FR15 | The system shall record for each paper: title, topic, year, type (conference/journal), works, results, limitations/future work. |
| FR16 | The system shall score each paper's relevance (0-100, High/Medium/Low) to the research area and show the matched keywords. |
| FR17 | The system shall rank screened papers by relevance and export them as CSV. |
| FR18 | The system shall support a *dropped* status and show papers grouped as To work / In progress / Accepted / Rejected-dropped with counts and filters. |
| FR19 | The system shall import reviewer comments from pasted text or a .txt/.docx/.pdf document, one comment per reviewer, without duplicates. |
| FR20 | The system shall list review comments of all papers in one place, filterable by paper status (e.g. rejected). |
| FR21 | The system shall keep a conference watchlist (abstract / full-paper / event dates) with a "I want to participate" flag. |
| FR22 | The system shall show a "due soon" list of paper deadlines and wanted conferences on the home page. |
| FR23 | The system shall run reminders automatically in the background, at most once per item per day. |

## 4. Non-functional requirements
| ID | Requirement | How verified |
|----|-------------|--------------|
| NFR1 | Performance: pages/API respond in < 500 ms for up to 1,000 papers | manual timing / TestClient |
| NFR2 | Extensibility: new citation style or notifier needs no change to existing classes | design review (Strategy/Factory) |
| NFR3 | Reliability: invalid input returns a clear 4xx error, never a crash | API tests |
| NFR4 | Maintainability: ≥ 85 % test coverage, CI must pass before merge | `--cov-fail-under=85` in CI |
| NFR5 | Usability: core actions reachable in ≤ 3 clicks | UI walkthrough |
| NFR6 | Documentation: API auto-documented with OpenAPI | `/docs`, contract test |
| NFR7 | Low cost: paper screening works offline with zero AI tokens; an optional AI extractor uses at most about 1,500 tokens per paper | `tests/test_extractors.py` token-budget tests |
| NFR8 | Robustness: non-PDF, scanned or duplicate files give a clear error, never a crash | `tests/test_literature_api.py` |
| NFR9 | Privacy: PDFs and review documents are processed locally and never sent to a third party (an optional AI extractor is off by default) | design review |

## 5. User stories (with acceptance criteria)
1. **As a lead, I want to add a paper with its authors in order** so that author order is recorded correctly.
   *Given* valid data *when* I submit *then* the paper appears with status "idea".
2. **As a lead, I want illegal status jumps blocked** so the history stays honest.
   *Given* a paper in "idea" *when* I set "accepted" *then* I get an error and nothing changes.
3. **As a lead, I want deadline reminders** so we never miss a submission.
   *Given* a deadline in 3 days *when* reminders run *then* the team gets a notification.
4. **As a member, I want to see task progress** so I know how close we are.
5. **As a lead, I want to log reviewer comments and mark them addressed** so the rebuttal is complete.
6. **As a student, I want a ready IEEE/APA citation** so I can reuse it in other papers.
7. **As a supervisor, I want to see all papers and their status on one page**.
8. **As a developer, I want a documented API** so other tools can integrate.
9. **As a team member, I want to upload papers and see which ones fit our planned research area**, so I read the most relevant ones first.
   *Given* an area with keywords *when* I upload a PDF *then* I get its topic, year, type, works, results, limitations and a High/Medium/Low fit.
10. **As a team member, I want a CSV of screened papers** so I can share a literature table.
11. **As a lead, I want to see which papers are to-do, in progress, accepted or dropped at a glance** so I can plan the next work.
12. **As a lead, I want to import the reviews from a document or pasted text** so all comments are in one place, even after a rejection.
13. **As a lead, I want a conference watchlist with a participate flag** so I never miss the next deadline of a conference we plan to join.
14. **As a lead, I want reminders to appear automatically** so I do not have to remember to check.

## 6. Prototype / mock-up
Create wireframes in Figma or Canva (free) for: (a) paper list + add form, (b) paper detail page with status
dropdown, deadlines, tasks, reviews, notifications. Save screenshots in `docs/mockups/`.
The running UI in `app/templates/` is the working prototype.

## 7. Process model: Incremental (Agile-style, one module per increment)
**Why:** requirements are clear but the system is naturally split into independent modules, and I wanted a
working, tested product after every increment. A solo student project with a short deadline benefits from
small deliverables.
**Why not Waterfall:** a late mistake in design would be found only at the end; no time to redo everything.
**Why not full Scrum:** no team, no product owner, no ceremonies needed.

| Increment | Content |
|-----------|---------|
| 1 | Paper tracker + status workflow |
| 2 | Deadline manager + reminders (Observer) |
| 3 | Tasks + review log |
| 4 | Notifications (Factory/Adapter) + citation (Strategy) |
| 5 | Literature screener (PDF -> key sections -> info -> relevance) |
| 6 | Dashboard (status groups, due soon), review import, conference watchlist, automatic reminders |
| 7 | UI polish, Selenium tests, CI, OpenAPI contract, documentation |
