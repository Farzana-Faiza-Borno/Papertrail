# Module 7 - Literature Screener

**Purpose:** a team describes the research area it plans to work on, uploads candidate papers (PDF), and the
system extracts the key information and scores **how well each paper fits that area**, so the team reads the
right papers first.

## How to use it
1. Open http://127.0.0.1:8000/areas and create a research area:
   - Name: `Explainable AI for HCV`
   - Description: one sentence about the planned work
   - Keywords: `hcv, hepatitis c, explainable ai, shap, machine learning`
2. Open the area, choose one or more PDFs (try the files in `samples/`) and press **Screen papers**.
3. Read the ranked table: fit score (0-100) and verdict (High / Medium / Low), topic, year, type, and a
   details drop-down with **Works / Results / Limitations-future work / matched keywords**.
4. **Download CSV** for Excel. Columns: Paper Title, Topic, Year, Type, Works, Results,
   Limitations/Future Works, Relevance, Verdict, Matched Keywords, File.
The same features exist as API endpoints (see `/docs`, tag *literature*).

## Pipeline (what happens to one PDF)
```
PDF bytes --PdfTextReader (Adapter over pypdf)--> text
text --section_parser--> ONLY: abstract, introduction, conclusion, limitations, future work (size-capped)
text --metadata--> title, year, conference/journal
sections --InfoExtractor (Strategy)--> works, results, limitations
title + sections --topics--> topic (HCV, tuberculosis, computer vision, cyber security, ...)
title + sections + research area --RelevanceScorer--> score, verdict, matched keywords
--> saved in SQLite (table literature)
```

## Why it saves tokens
* The parser keeps at most about 1,500 chars of abstract, 2,000 of introduction, 1,500 of conclusion and
  1,000 each of limitations/future work (about 1,500 tokens maximum per paper, usually far less).
* The **default extractor uses no AI at all** (rules and cue phrases), so it costs 0 tokens and works offline.
* The optional `LLMExtractor` sends only a ~1,000-token prompt per paper, never the full paper.
  A test checks that the prompt stays under the budget.

## Relevance score (explainable)
`score = 65 % keyword coverage + 35 % text similarity (+10 if a keyword appears in the title)`, capped at 100.
* keyword coverage = share of your area keywords found in the title/abstract/intro/conclusion
* text similarity = cosine similarity between your area description+keywords and the paper's key sections
* verdict: High >= 60, Medium >= 30, otherwise Low (change in `RelevanceScorer`)
The matched keywords are shown so you can see **why** a paper got its score.

## Plugging in an AI (optional)
`LLMExtractor` accepts any function `prompt -> text`. Example shape (ask any free assistant to write the
provider call for you):
```python
from app.extractors import LLMExtractor
def my_ai(prompt: str) -> str:
    ...  # call Gemini / OpenAI / a local model here and return its text
app = create_app(extractor=LLMExtractor(my_ai))
```
If the AI fails or returns bad JSON, the free rule-based extractor is used automatically.

## Honest limitations
* Section detection relies on common headings (Abstract, Introduction, Conclusion ...). Unusual layouts fall
  back to the beginning/end of the text.
* Two-column PDFs can mix lines; scanned PDFs have no text and are rejected (they need OCR first).
* Rule-based "Works/Results/Limitations" are the most informative sentences, not a true summary.
  Treat the output as a screening aid and check details before citing.
* Topic detection uses the keyword list in `app/topics.py` (extend it for your own fields).
* Title, year and type are guesses from the first page; they can be wrong.
* The sample PDFs in `samples/` are **synthetic** (made by `scripts/make_sample_pdfs.py`), not real papers.

## Design patterns in this module
| Pattern | Where | Problem solved | Rejected alternative |
|---------|-------|----------------|----------------------|
| Strategy | `InfoExtractor` -> `HeuristicExtractor` / `LLMExtractor` | Free rules now, AI later, without changing the pipeline | if/else on a "mode" flag inside one big function |
| Adapter | `PdfTextReader` over pypdf | Isolate the PDF library so tests can mock it | calling pypdf directly in the service |
| Repository | `AreaRepository`, `LiteratureRepository` | SQL in one place | SQL inside the service |
