"""Regenerate docs/openapi.json from the live app."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.main import create_app  # noqa: E402

out = Path(__file__).resolve().parent.parent / "docs" / "openapi.json"
out.write_text(json.dumps(create_app(":memory:").openapi(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(f"Wrote {out}")
