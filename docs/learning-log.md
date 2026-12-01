# Self-Directed Learning Log – OpenAPI / Swagger

**Tool chosen:** OpenAPI specification + Swagger UI (listed under *Documentation* in the lab sheet).
**Alternative compared:** Postman collections.

## Why OpenAPI over Postman
| Criterion | OpenAPI/Swagger | Postman |
|-----------|-----------------|---------|
| Source of truth | Generated from code (FastAPI) – cannot drift | Collection maintained by hand |
| Testing in CI | Contract test compares spec with the app | Needs Newman + paid features for teams |
| Learning curve | Moderate (schema concepts) | Low (GUI) |
| Cost | Free, open standard | Free tier limited |
Decision: OpenAPI, because the spec doubles as documentation **and** as a contract my tests enforce.

## How it is used in the project (real use, not a demo)
- Every endpoint has Pydantic request/response models, so the spec describes real shapes.
- `scripts/export_openapi.py` writes `docs/openapi.json`.
- `tests/test_openapi_contract.py` fails if the committed spec differs from the live API.
- CI re-exports the spec and fails if `git diff` is not empty.

## Daily log (fill with YOUR real dates, time, sources and struggles)
| Date | Time spent | What I learned / did | Resource used | Problem hit | How I solved it |
|------|-----------|----------------------|---------------|-------------|-----------------|
| | | Read what OpenAPI is (paths, schemas, responses) | | | |
| | | Opened `/docs`, tried every endpoint | | | |
| | | Added Pydantic models and examples | | | |
| | | Wrote the export script | | | |
| | | Wrote contract tests; made one fail on purpose | | | |
| | | Added the CI drift check | | | |

## Resource evaluation (be honest – this earns marks)
| Resource | Type | Helpful? (1–5) | Why / why not |
|----------|------|----------------|---------------|
| FastAPI docs (OpenAPI sections) | Official docs | | |
| OpenAPI specification site | Spec | | |
| A YouTube tutorial (name it) | Video | | |
| An AI assistant (state which) | AI | | what it explained, what I verified myself |

## Challenges (examples to adapt only if they really happened)
- Spec in Git kept differing from the app until I made CI check it.
- Understanding the difference between request and response models.
- Sorting keys so the exported JSON is stable between runs.
