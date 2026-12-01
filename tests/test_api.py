"""End-to-end API tests through FastAPI's TestClient (real app, in-memory DB)."""
from datetime import date, timedelta
from pathlib import Path

PAPER = {"title": "Hepatitis C Prediction", "venue": "SPICSCON 2026", "year": 2026, "authors": ["A", "B"]}


def make_paper(client):
    return client.post("/api/papers", json=PAPER).json()


def test_create_and_get_paper(client):
    r = client.post("/api/papers", json=PAPER)
    assert r.status_code == 201 and r.json()["status"] == "idea"
    assert client.get(f"/api/papers/{r.json()['id']}").json()["title"] == PAPER["title"]
    assert len(client.get("/api/papers").json()) == 1


def test_validation_errors(client):
    assert client.post("/api/papers", json={**PAPER, "authors": []}).status_code == 422
    assert client.get("/api/papers/999").status_code == 404


def test_status_workflow_and_notification(client):
    pid = make_paper(client)["id"]
    ok = client.patch(f"/api/papers/{pid}/status", json={"status": "drafting"})
    assert ok.status_code == 200 and ok.json()["status"] == "drafting"
    bad = client.patch(f"/api/papers/{pid}/status", json={"status": "accepted"})
    assert bad.status_code == 409
    inbox = client.get("/api/notifications").json()
    assert len(inbox) == 1 and "drafting" in inbox[0]["message"]


def test_citation_endpoint(client):
    pid = make_paper(client)["id"]
    assert "Hepatitis C Prediction" in client.get(f"/api/papers/{pid}/citation?style=apa").json()["citation"]
    assert client.get(f"/api/papers/{pid}/citation?style=mla").status_code == 400


def test_deadlines_and_reminders(client):
    pid = make_paper(client)["id"]
    soon = (date.today() + timedelta(days=2)).isoformat()
    r = client.post(f"/api/papers/{pid}/deadlines", json={"label": "Full paper", "due_date": soon})
    assert r.status_code == 201
    assert len(client.get("/api/deadlines/upcoming?days=7").json()) == 1
    assert client.post("/api/deadlines/remind?days=7").json() == {"reminders_sent": 1}
    assert len(client.get(f"/api/papers/{pid}/deadlines").json()) == 1


def test_tasks_flow(client):
    pid = make_paper(client)["id"]
    t = client.post(f"/api/papers/{pid}/tasks", json={"title": "Write intro", "assignee": "Borno"}).json()
    assert client.post(f"/api/tasks/{t['id']}/done").json()["done"] is True
    assert client.get(f"/api/papers/{pid}/tasks").json()[0]["done"] is True
    assert client.post("/api/tasks/999/done").status_code == 404


def test_reviews_flow(client):
    pid = make_paper(client)["id"]
    r = client.post(f"/api/papers/{pid}/reviews", json={"reviewer": "R2", "comment": "More baselines"}).json()
    assert client.post(f"/api/reviews/{r['id']}/addressed").json()["addressed"] is True
    assert len(client.get(f"/api/papers/{pid}/reviews").json()) == 1


def test_html_pages(client):
    assert client.get("/").status_code == 200
    r = client.post("/ui/papers", data={"title": "UI Paper", "venue": "V", "year": 2026, "authors": "A, B"},
                    follow_redirects=False)
    assert r.status_code == 303
    page = client.get("/papers/1")
    assert page.status_code == 200 and "UI Paper" in page.text
    bad = client.post("/ui/papers", data={"title": " ", "venue": "V", "year": 2026, "authors": "A"})
    assert bad.status_code == 422


# ---------------- status groups / filters ----------------
def test_dropped_status_summary_and_filters(client):
    ids = [make_paper(client)["id"] for _ in range(3)]
    client.patch(f"/api/papers/{ids[0]}/status", json={"status": "drafting"})
    client.patch(f"/api/papers/{ids[1]}/status", json={"status": "dropped"})
    assert client.get("/api/papers/summary").json() == {"todo": 2, "progress": 0, "accepted": 0, "closed": 1, "total": 3}
    assert [p["id"] for p in client.get("/api/papers?group=closed").json()] == [ids[1]]
    assert [p["id"] for p in client.get("/api/papers?status=drafting").json()] == [ids[0]]
    assert client.patch(f"/api/papers/{ids[1]}/status", json={"status": "drafting"}).status_code == 200  # revive


# ---------------- conference watchlist + reminders ----------------
def conf_body(**over):
    soon = (date.today() + timedelta(days=3)).isoformat()
    later = (date.today() + timedelta(days=40)).isoformat()
    return {"name": "SPICSCON 2027", "abstract_deadline": soon, "paper_deadline": later, "interested": True, **over}


def test_conference_crud_and_validation(client):
    r = client.post("/api/conferences", json=conf_body())
    assert r.status_code == 201 and r.json()["next_deadline"] == "Abstract deadline" and r.json()["days_left"] == 3
    cid = r.json()["id"]
    assert client.post("/api/conferences", json={"name": "No dates"}).status_code == 422
    assert client.post(f"/api/conferences/{cid}/interest", json={"interested": False}).json()["interested"] is False
    assert len(client.get("/api/conferences").json()) == 1
    assert client.delete(f"/api/conferences/{cid}").status_code == 204
    assert client.delete(f"/api/conferences/{cid}").status_code == 404


def test_due_soon_includes_papers_and_interested_conferences_only(client):
    pid = make_paper(client)["id"]
    client.post(f"/api/papers/{pid}/deadlines",
                json={"label": "Full paper", "due_date": (date.today() + timedelta(days=2)).isoformat()})
    client.post("/api/conferences", json=conf_body())
    client.post("/api/conferences", json=conf_body(name="Not interested", interested=False))
    items = client.get("/api/due-soon?days=14").json()
    assert [(i["kind"], i["days_left"]) for i in items] == [("paper", 2), ("conference", 3)]


def test_reminders_run_once_per_day(client):
    client.post("/api/conferences", json=conf_body())
    assert client.post("/api/reminders/run?days=7").json() == {"reminders_sent": 1}
    assert client.post("/api/reminders/run?days=7").json() == {"reminders_sent": 0}  # no duplicate today
    inbox = client.get("/api/notifications").json()
    assert len(inbox) == 1 and "SPICSCON 2027 (conference)" in inbox[0]["subject"]


def test_background_scheduler_sends_reminders_on_startup():
    import time
    from fastapi.testclient import TestClient
    from app.main import create_app
    app = create_app(":memory:", reminder_interval=3600)
    client = TestClient(app)
    client.post("/api/conferences", json=conf_body())
    with client:  # entering the context starts the app lifespan -> scheduler runs immediately
        for _ in range(40):
            if client.get("/api/notifications").json():
                break
            time.sleep(0.05)
        assert len(client.get("/api/notifications").json()) == 1


# ---------------- review import ----------------
SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def test_import_pasted_reviews_and_list_rejected(client):
    pid = make_paper(client)["id"]
    text = (SAMPLES / "sample_reviews.txt").read_text(encoding="utf-8")
    r = client.post(f"/api/papers/{pid}/reviews/import", data={"text": text})
    assert r.status_code == 201
    assert [x["reviewer"] for x in r.json()] == ["General / decision letter", "Reviewer 1", "Reviewer 2",
                                                 "Reviewer 3", "Meta-reviewer"]
    assert client.post(f"/api/papers/{pid}/reviews/import", data={"text": text}).json() == []  # no duplicates
    # move the paper to rejected and read all rejected reviews in one place
    for status in ("drafting", "submitted", "under_review", "rejected"):
        client.patch(f"/api/papers/{pid}/status", json={"status": status})
    rejected = client.get("/api/reviews?paper_status=rejected").json()
    assert len(rejected) == 5 and rejected[0]["paper_title"] == PAPER["title"]
    assert client.get("/api/reviews?paper_status=accepted").json() == []


def test_import_docx_and_errors(client):
    pid = make_paper(client)["id"]
    docx = (SAMPLES / "sample_reviews.docx").read_bytes()
    r = client.post(f"/api/papers/{pid}/reviews/import", files={"file": ("reviews.docx", docx, "application/octet-stream")})
    assert r.status_code == 201 and len(r.json()) == 5
    bad = client.post(f"/api/papers/{pid}/reviews/import", files={"file": ("r.doc", b"x", "application/octet-stream")})
    assert bad.status_code == 422
    assert client.post(f"/api/papers/{pid}/reviews/import", data={"text": ""}).status_code == 422
    assert client.post("/api/papers/999/reviews/import", data={"text": "Reviewer 1\nhello there"}).status_code == 404


# ---------------- new HTML pages ----------------
def test_new_html_pages(client):
    pid = make_paper(client)["id"]
    assert client.get("/?group=todo").status_code == 200 and "To work (1)" in client.get("/").text
    r = client.post("/ui/conferences", data={"name": "ICCIT 2027", "paper_deadline": "2027-06-01",
                                             "interested": "1"}, follow_redirects=False)
    assert r.status_code == 303
    page = client.get("/conferences")
    assert "ICCIT 2027" in page.text and "Yes - click to stop" in page.text
    assert client.post("/ui/conferences/1/interest", data={"interested": "0"}, follow_redirects=False).status_code == 303
    bad = client.post("/ui/conferences", data={"name": "Bad", "abstract_deadline": "not-a-date"})
    assert bad.status_code == 422
    assert client.post("/ui/conferences", data={"name": "NoDate"}).status_code == 422
    assert client.post("/ui/conferences/1/delete", follow_redirects=False).status_code == 303
    # reviews: manual add, import, mark addressed, hub page
    assert client.post(f"/ui/papers/{pid}/reviews", data={"reviewer": "R1", "comment": "More data"},
                       follow_redirects=False).status_code == 303
    imp = client.post(f"/ui/papers/{pid}/reviews/import", data={"text": "Reviewer 2\nFix the abstract."},
                      follow_redirects=False)
    assert imp.status_code == 303
    assert client.post(f"/ui/papers/{pid}/reviews/import", data={"text": ""}, follow_redirects=False).status_code == 303
    assert "reviews-locked" in client.get(f"/papers/{pid}").text  # idea stage: reviews are hidden
    for status in ("drafting", "submitted", "under_review", "rejected"):
        client.patch(f"/api/papers/{pid}/status", json={"status": status})
    assert "Fix the abstract" in client.get(f"/papers/{pid}").text
    assert client.post("/ui/reviews/1/addressed", data={"paper_id": pid}, follow_redirects=False).status_code == 303
    assert "More data" in client.get("/reviews?status=all").text
    assert client.get("/reviews").status_code == 200  # default filter: rejected
    # tasks: done button
    client.post(f"/ui/papers/{pid}/tasks", data={"title": "Write", "assignee": "B"})
    assert client.post("/ui/tasks/1/done", data={"paper_id": pid}, follow_redirects=False).status_code == 303
