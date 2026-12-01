"""End-to-end tests of the Literature Screener with the REAL sample PDFs."""
import csv
import io
from pathlib import Path

import pytest

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
AREA = {"name": "Explainable AI for HCV", "description": "Interpretable machine learning for hepatitis C diagnosis",
        "keywords": ["hcv", "hepatitis c", "explainable ai", "shap", "machine learning"]}


def upload(client, area_id, name):
    return client.post(f"/api/areas/{area_id}/papers",
                       files={"file": (name, (SAMPLES / name).read_bytes(), "application/pdf")})


@pytest.fixture
def area_id(client):
    return client.post("/api/areas", json=AREA).json()["id"]


def test_create_and_list_areas(client):
    r = client.post("/api/areas", json=AREA)
    assert r.status_code == 201 and len(client.get("/api/areas").json()) == 1
    assert client.post("/api/areas", json={**AREA, "keywords": []}).status_code == 422


def test_upload_extracts_fields(client, area_id):
    r = upload(client, area_id, "sample_hcv_xai.pdf")
    assert r.status_code == 201
    body = r.json()
    assert body["title"].startswith("Explainable Machine Learning for Hepatitis C")
    assert body["year"] == 2024 and body["pub_type"] == "journal" and body["topic"] == "Hepatitis C (HCV)"
    assert "97.2%" in body["results"] and "limitation" in body["limitations"].lower()
    assert body["verdict"] == "High"


def test_papers_are_ranked_by_relevance(client, area_id):
    for name in ("sample_blockchain.pdf", "sample_tb_cnn.pdf", "sample_hcv_xai.pdf"):
        assert upload(client, area_id, name).status_code == 201
    papers = client.get(f"/api/areas/{area_id}/papers").json()
    assert [p["source_filename"] for p in papers][0] == "sample_hcv_xai.pdf"
    assert papers[-1]["source_filename"] == "sample_blockchain.pdf"
    assert papers[-1]["verdict"] == "Low"


def test_duplicate_and_bad_uploads(client, area_id):
    assert upload(client, area_id, "sample_tb_cnn.pdf").status_code == 201
    assert upload(client, area_id, "sample_tb_cnn.pdf").status_code == 409
    bad = client.post(f"/api/areas/{area_id}/papers", files={"file": ("x.pdf", b"not a pdf", "application/pdf")})
    assert bad.status_code == 422
    assert upload(client, 999, "sample_tb_cnn.pdf").status_code == 404


def test_csv_export_has_requested_columns(client, area_id):
    upload(client, area_id, "sample_hcv_xai.pdf")
    r = client.get(f"/api/areas/{area_id}/papers.csv")
    assert r.status_code == 200 and "text/csv" in r.headers["content-type"]
    rows = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))
    assert rows[0][:7] == ["Paper Title", "Topic", "Year", "Type", "Works", "Results", "Limitations/Future Works"]
    assert rows[1][2] == "2024"


def test_delete_literature(client, area_id):
    lit = upload(client, area_id, "sample_tb_cnn.pdf").json()
    assert client.delete(f"/api/literature/{lit['id']}").status_code == 204
    assert client.delete(f"/api/literature/{lit['id']}").status_code == 404
    assert client.get(f"/api/areas/{area_id}/papers").json() == []


def test_html_pages_and_multi_upload(client):
    r = client.post("/ui/areas", data={"name": "XAI", "description": "d", "keywords": "hcv, shap"},
                    follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/areas/1"
    assert client.get("/areas").status_code == 200
    files = [("files", (n, (SAMPLES / n).read_bytes(), "application/pdf"))
             for n in ("sample_hcv_xai.pdf", "sample_tb_cnn.pdf")]
    files.append(("files", ("bad.pdf", b"junk", "application/pdf")))
    page = client.post("/ui/areas/1/upload", files=files)
    assert page.status_code == 200
    assert "2 paper(s) screened" in page.text and "bad.pdf" in page.text and "sample_hcv_xai.pdf" in page.text
    assert client.post("/ui/areas", data={"name": "", "keywords": "x"}).status_code in (422,)
    assert client.post("/ui/literature/1/delete", data={"area_id": 1}, follow_redirects=False).status_code == 303
