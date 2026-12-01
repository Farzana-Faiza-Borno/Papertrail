"""OpenAPI CONTRACT test (our new tool): the committed docs/openapi.json must match the live app."""
import json
from pathlib import Path

from app.main import create_app

SPEC_PATH = Path(__file__).resolve().parent.parent / "docs" / "openapi.json"


def test_spec_documents_every_api_route():
    spec = create_app(":memory:").openapi()
    paths = spec["paths"]
    for required in ["/api/papers", "/api/papers/{paper_id}/status", "/api/deadlines/upcoming",
                     "/api/papers/{paper_id}/tasks", "/api/papers/{paper_id}/reviews"]:
        assert required in paths


def test_every_operation_declares_a_success_response():
    spec = create_app(":memory:").openapi()
    for path, ops in spec["paths"].items():
        for method, op in ops.items():
            assert any(code.startswith("2") for code in op["responses"]), f"{method} {path}"


def test_committed_spec_is_up_to_date():
    """If this fails, run: python scripts/export_openapi.py  and commit the result."""
    live = create_app(":memory:").openapi()
    committed = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    assert live == committed
