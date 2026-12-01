# Git & GitHub Workflow

Your Git history must show **your own work**, so make the commits yourself, in this order, as you build or
re-type each increment. Do not upload everything in one commit.

## Conventions
- Branches: `feature/<name>`, `fix/<name>`, `docs/<name>`, `test/<name>`
- Commits (Conventional Commits): `feat:`, `fix:`, `test:`, `refactor:`, `docs:`, `ci:`, `chore:`
  e.g. `test: add failing test for invalid status transition`
- `main` is protected: change it only through a Pull Request (PR) with a passing CI run.

## One-time setup
```bash
git init && git branch -M main
git add README.md .gitignore requirements*.txt pytest.ini
git commit -m "chore: initial project skeleton"
git remote add origin https://github.com/<you>/papertrail.git
git push -u origin main
```
GitHub → Settings → Branches → add a rule for `main`: require a PR and the CI check.

## Suggested branch / PR plan (files per PR keep every PR runnable and CI green)
The project was generated with AI help (state this in your report). To create an honest history, add the files
in this order, **tests first, then code**, run `pytest` after each commit, and write the commit messages yourself.
Files that contain several features (for example `models.py`) go in the first PR that needs them.

| PR | Branch | Add these files (tests first) | Review outcome |
|----|--------|-------------------------------|----------------|
| 1 | `feature/domain-core` | tests: `tests/__init__.py`, `test_models.py`, `test_paper_service.py`, `test_other_services.py`, `test_patterns.py`, `test_repositories.py`, `test_review_parser.py`, `test_reminders.py`; code: `app/__init__.py`, `models.py`, `db.py`, `events.py`, `reminders.py`, `review_parser.py`, `repositories.py`, `services.py`, `notifiers.py`, `citation.py` | Accepted |
| 2 | `feature/literature-screener` | tests: `test_pdf_reader.py`, `test_section_parser.py`, `test_metadata_topics.py`, `test_extractors.py`, `test_relevance.py`, `test_literature_service.py`, `samples/`, `scripts/make_sample_pdfs.py`; code: `pdf_reader.py`, `section_parser.py`, `metadata.py`, `topics.py`, `extractors.py`, `relevance.py`, `literature_service.py` | **Revised** (reviewer asks for a missing edge-case test; you add it) |
| 3 | `feature/conference-watchlist` | tests: `test_conference_service.py`; code: `conference_service.py` | Accepted |
| 4 | `feature/web-layer` | tests: `conftest.py`, `test_api.py`, `test_literature_api.py`, `test_document_reader.py`; code: `document_reader.py`, `main.py`, `literature_api.py`, `conference_api.py`, `review_api.py`, `templates/`, `scripts/make_sample_reviews.py`, `requirements.txt` update | **Rejected / closed** the first time (for example: missing validation on uploads), then reopened as `feature/web-layer-v2` and accepted |
| 5 | `ci/github-actions-openapi` | code: `scripts/export_openapi.py`, `docs/openapi.json`; tests: `test_openapi_contract.py`, `tests/ui/`; `.github/workflows/ci.yml` | Accepted (CI must be green) |
| 6 | `docs/project-documentation` | everything in `docs/`, `START_HERE.md`, `AGENT_CONTEXT.md` | Accepted |
| 7+ | `feature/<your-own-change>` | your own small improvements (see START_HERE.md section 4) | Accepted |

Use a second GitHub account, a friend or a classmate as reviewer. Leave real review comments (for example
"please add a test for a PDF with no abstract heading"), push a fix commit (that is the *revised* PR). For the
*rejected* PR, close it with a comment explaining the problem and open a corrected one.

## Creating and resolving one merge conflict (required)
1. Create two branches from the same `main` commit:
   ```bash
   git switch -c feature/citation-strategy main
   git switch -c fix/readme-features main
   ```
2. On `feature/citation-strategy` edit the *Features* table in `README.md` (change the Citation row text), commit, push, merge via PR.
3. On `fix/readme-features` edit the **same line** differently, commit, push, then open a PR. GitHub reports a conflict.
4. Resolve locally:
   ```bash
   git switch fix/readme-features
   git fetch origin && git merge origin/main      # conflict appears
   # open README.md, keep the correct wording between <<<<<<< ======= >>>>>>> markers, delete the markers
   git add README.md
   git commit -m "fix: resolve README conflict with citation-strategy branch"
   git push
   ```
5. Write the note below in your report (use your real details):

> **Conflict note** – Branches `feature/citation-strategy` and `fix/readme-features` both changed line N of
> `README.md`. Git could not merge automatically. I opened the file, compared both versions, kept the
> combined wording, removed the conflict markers, ran the tests, and committed the merge.
> What I learned: small, short-lived branches and pulling `main` often reduce conflicts.

## Evidence to screenshot for the report
- Branch list (`git branch -a`) and the network graph (Insights → Network)
- Accepted PR with review comments, and the revised/rejected one
- The merge conflict screen and your resolution commit
- `git log --oneline --graph` showing test-then-feature commits
- Green GitHub Actions run
