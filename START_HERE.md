# START HERE - PaperTrail setup, testing and workflow (Windows / VS Code)

Read this file first. Do the steps in order. Everything is free.

## Read this first
For the simple version (design patterns, tests, new tool) read `docs/simple-guide.md`. Before you invest more time, ask your instructor to approve **Python** (the manual mentions C++ and GTest; see the guide, section 0).

## 0. What you have
PaperTrail has these features: paper tracker (idea -> drafting -> submitted -> under review -> revision -> accepted / rejected / dropped),
dashboard with counts and "due soon", deadlines, tasks, review log with **import from text / .txt / .docx / .pdf**,
"all reviews of rejected papers" page, **conference watchlist** with a participate flag, **automatic daily reminders**,
notifications, IEEE/APA citations and the **Literature Screener** (upload PDFs, extract info, score fit to your research area).

## 1. Setup (about 10 minutes)
1. Unzip `papertrail.zip`, then in VS Code use File > Open Folder and choose the `papertrail` folder.
2. Open the terminal (Terminal > New Terminal) and run:
```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
```
   * If `py` does not work, use the full path of your python.org Python (not the MSYS2 one in `C:\msys64`).
   * If activation is blocked: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then try again.
3. Prompt should start with `(.venv)`.

## 2. Test it
```powershell
pytest --ignore=tests/ui                          # expect: 141 passed
pytest --ignore=tests/ui --cov=app --cov-report=term-missing    # coverage table (take a screenshot)
pytest tests/ui -v                                # Selenium; needs Google Chrome installed; expect 3 passed
```
* Selenium tests are skipped automatically if Chrome is missing. I could not run them where I built the project,
  so if one fails, copy the error into a free AI assistant together with `AGENT_CONTEXT.md`.

## 3. Run it and try every feature (demo script)
```powershell
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000 and follow this order (it is also your 5-minute demo):
1. **Papers**: add a paper, open it, change its status (idea -> drafting). Back on the home page see the counts and the notification.
2. **Deadlines**: on the paper page add a deadline 3 days from today. Go home: it appears under *Due soon*.
3. **Reviews**: on the paper page open *Import reviews*, upload `samples/sample_reviews.docx` (or paste `sample_reviews.txt`).
   Move the paper to submitted -> under review -> **rejected**, then open the **Reviews** page: all comments of rejected papers are there.
4. **Conferences**: add a conference with a deadline in 5 days and tick *I want to participate*. See it in *Due soon*; a notification is created automatically by the background reminder.
5. **Literature screener**: open *Literature screener*, create an area (keywords `hcv, hepatitis c, explainable ai, shap`), upload the three PDFs in `samples/`, see ranking and download the CSV.
6. **API docs**: open http://127.0.0.1:8000/docs (Swagger = your new tool).
Stop the server with Ctrl+C. The database file `papertrail.db` is created next to the project (it is ignored by Git).
Reminders run when the app starts and then every hour. Change with `$env:PAPERTRAIL_REMIND_EVERY=60` (seconds) before starting.

## 4. GitHub and Git work (this is where the marks are)
Your Git history must show **your** work. Rules: feature branches, meaningful commits, test first and code second.

One-time setup:
```powershell
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
git init
git branch -M main
git add README.md START_HERE.md .gitignore requirements.txt requirements-dev.txt pytest.ini
git commit -m "chore: initial project skeleton and README"
git remote add origin https://github.com/<your-username>/papertrail.git
git push -u origin main
```
Then work through the pull requests in `docs/git-workflow.md` (files per PR are listed there so CI stays green).
For each PR:
```powershell
git switch -c feature/<name>
git add <test files>
git commit -m "test: ..."       # tests first
git add <code files>
git commit -m "feat: ..."        # then the code
git push -u origin feature/<name>
```
Open the Pull Request on GitHub, ask a friend to review, merge. You also need **one rejected or revised PR** and **one merge conflict**
(exact steps are in `docs/git-workflow.md`).

**Make real contributions of your own** (this is what the viva checks). Small ideas, each on its own branch, test first:
add an MLA citation style, add a "withdrawn" label, show conference days-left in red when < 3, add a new topic to `app/topics.py`,
add a DELETE endpoint for papers. Even a small, real change that you understand beats a big one you cannot explain.

## 5. CI (GitHub Actions)
The file `.github/workflows/ci.yml` runs automatically on every push and pull request:
tests, coverage (>= 85 %), the OpenAPI spec check and the Selenium tests. After your first push open the *Actions* tab.
Fix red runs until they are green and screenshot a green run. If the OpenAPI check fails run
`python scripts/export_openapi.py` and commit `docs/openapi.json`.

## 6. Learning log, report and essay
1. Fill `docs/learning-log.md` as you go (dates, problems, resources, honest 1-5 ratings).
2. Write the essay from `docs/reflection-essay.md` in your own words (500-700 words).
3. Build the report following `docs/report-outline.md` (copy the `docs/*.md` content into Word/Google Docs, add screenshots).
4. Write which parts AI helped with in `docs/ai-usage.md` and copy it into the report.
5. Use `docs/requirements-checklist.md` as the final tick-list before submission.

## 7. Viva preparation
Read `docs/code-walkthrough.md` (every part explained with likely questions). Be ready to:
* draw the layers (routes -> services -> repositories -> SQLite) and the Observer flow;
* show a test that uses a mock and explain why;
* break the OpenAPI contract on purpose and show the test failing;
* explain what is approximate (PDF extraction, review splitting) and why.

## 8. Timeline for limited time
* Day 1: steps 1-3 (setup, tests, demo) + GitHub repo + first PRs.
* Day 2: remaining PRs, conflict, rejected/revised PR, green CI.
* Day 3: learning log, screenshots, mock-up wireframes (Figma or Canva).
* Day 4: report, essay, rehearse demo.

## 9. When you get stuck (free assistants)
Paste `AGENT_CONTEXT.md` + the error message + the file involved, and ask for the smallest fix with a failing test first.

## 10. Troubleshooting
| Problem | Fix |
|---------|-----|
| `venv` / pip errors | use `py -m venv .venv` (not MSYS2 Python) |
| `ModuleNotFoundError` | activate the venv, run `pip install -r requirements-dev.txt` |
| Port 8000 busy | `uvicorn app.main:app --port 8001` |
| Selenium skipped | install Google Chrome |
| Old `papertrail.db` causes errors after an update | stop the app, delete `papertrail.db`, start again (new tables are added automatically, but delete if unsure) |
| Scanned PDF rejected | needs OCR first; use text-based PDFs |
