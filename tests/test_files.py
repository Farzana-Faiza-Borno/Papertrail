"""Documents saved per paper + screened PDFs (real temp folder, in-memory DB)."""
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from app.file_service import FileService
from app.file_store import FileStore, clean_name
from app.services import NotFoundError, ValidationError

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def make_paper(client):
    return client.post("/api/papers", json={"title": "My paper", "venue": "ICCIT", "year": 2026,
                                            "authors": ["A"]}).json()["id"]


def test_clean_name_removes_folders_and_bad_characters():
    assert clean_name("../../etc/pass<wd>.pdf") == "pass_wd_.pdf"
    assert clean_name("") == "file"


def test_upload_list_download_delete(client):
    pid = make_paper(client)
    r = client.post(f"/api/papers/{pid}/files", files={"file": ("draft.txt", b"hello")}, data={"doc_type": "draft"})
    assert r.status_code == 201 and r.json()["doc_type"] == "draft"
    fid = r.json()["id"]
    assert [f["filename"] for f in client.get(f"/api/papers/{pid}/files").json()] == ["draft.txt"]
    assert client.get(f"/api/files/{fid}/download").content == b"hello"
    assert client.delete(f"/api/files/{fid}").status_code == 204
    assert client.get(f"/api/files/{fid}/download").status_code == 404


def test_api_rejects_bad_input(client):
    pid = make_paper(client)
    assert client.post(f"/api/papers/{pid}/files", files={"file": ("a.exe", b"x")}).status_code == 422
    assert client.post(f"/api/papers/{pid}/files", files={"file": ("a.txt", b"")}).status_code == 422
    assert client.post(f"/api/papers/{pid}/files", files={"file": ("a.txt", b"x")},
                       data={"doc_type": "nope"}).status_code == 422
    assert client.post("/api/papers/99/files", files={"file": ("a.txt", b"x")}).status_code == 404


def test_ui_upload_and_delete(client):
    pid = make_paper(client)
    r = client.post(f"/ui/papers/{pid}/files", files={"file": ("data.csv", b"a,b")}, data={"doc_type": "dataset"},
                    follow_redirects=False)
    assert r.status_code == 303 and "data.csv" in client.get(f"/papers/{pid}").text
    client.post(f"/ui/papers/{pid}/files", files={"file": ("bad.exe", b"x")}, follow_redirects=False)
    assert client.post("/ui/files/1/delete", data={"paper_id": pid}, follow_redirects=False).status_code == 303
    assert "No documents saved yet" in client.get(f"/papers/{pid}").text


def test_reviews_page_lists_only_review_stages(client):
    page = client.get("/reviews").text
    assert "revision" in page and "rejected" in page and "under_review" not in page and "drafting" not in page


def test_screened_pdf_is_saved_and_can_be_reopened(client):
    client.post("/ui/areas", data={"name": "XAI", "keywords": "hcv, shap"})
    pdf = (SAMPLES / "sample_hcv_xai.pdf").read_bytes()
    page = client.post("/ui/areas/1/upload", files=[("files", ("sample_hcv_xai.pdf", pdf, "application/pdf"))])
    assert "Open PDF" in page.text and "Read first" in page.text or "Skim" in page.text or "skip" in page.text
    assert client.get("/api/files/1/download").content == pdf
    assert "Open PDF" in client.get("/areas/1").text


def test_service_uses_mocked_repo_and_store():
    repo, store, papers = MagicMock(), MagicMock(), MagicMock()
    papers.get.return_value = object()
    store.save.return_value = "abc.pdf"
    FileService(repo, store, papers).add_to_paper(1, "p.pdf", b"x", "final")
    store.save.assert_called_once_with("p.pdf", b"x")
    repo.add.assert_called_once()
    papers.get.return_value = None
    with pytest.raises(NotFoundError):
        FileService(repo, store, papers).add_to_paper(1, "p.pdf", b"x")


def test_too_big_file_rejected():
    papers = MagicMock()
    svc = FileService(MagicMock(), MagicMock(), papers)
    with pytest.raises(ValidationError):
        svc.add_screened_pdf(1, "big.pdf", b"x" * (20 * 1024 * 1024 + 1))


def test_file_store_roundtrip(tmp_path):
    store = FileStore(tmp_path / "docs")
    name = store.save("a.txt", b"hi")
    assert store.path(name).read_bytes() == b"hi"
    store.delete(name)
    assert not store.path(name).exists()
