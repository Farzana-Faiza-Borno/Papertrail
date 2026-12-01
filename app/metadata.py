"""Guess title, year and publication type from the first page text."""
from __future__ import annotations

import html
import re
from datetime import date

_SKIP_TITLE = re.compile(
    r"journal|proceedings|conference|ieee|vol\.|doi|http|arxiv|www\.|copyright|©|issn|received|accepted|"
    r"@|^abstract", re.IGNORECASE)
_AUTHOR_LIKE = re.compile(r"\b[A-Z]\.\s*[A-Z]|\band\b|&|\bet al\b|\d")
_BAD_META_TITLE = re.compile(r"untitled|\.(pdf|docx?|tex)$|^microsoft word", re.IGNORECASE)

JOURNAL_WORDS = ("journal", "transactions", "letters", "magazine", "elsevier", "springer",
                 "sciencedirect", "issn", "vol.", "volume", "ieee access")
CONFERENCE_WORDS = ("proceedings", "conference", "symposium", "workshop", "conf.", "iccit", "spicscon",
                    "icml", "neurips", "cvpr", "iccv", "aaai", "acm")


def guess_title(text: str, pdf_title: str = "") -> str:
    pdf_title = html.unescape((pdf_title or "").strip())
    if len(pdf_title) > 8 and not _BAD_META_TITLE.search(pdf_title):
        return pdf_title
    lines = [html.unescape(ln.strip()) for ln in text.splitlines()[:12] if ln.strip()]
    candidates = [ln for ln in lines if len(ln) > 15 and not _SKIP_TITLE.search(ln)]
    if not candidates:
        return "Untitled paper"
    title = candidates[0]
    # Titles often wrap onto a second line (no comma = probably not an author list).
    if (len(candidates) > 1 and len(title) < 75 and "," not in candidates[1]
            and not _AUTHOR_LIKE.search(candidates[1]) and not title.endswith(".")):
        idx = lines.index(title)
        if idx + 1 < len(lines) and lines[idx + 1] == candidates[1]:
            title = f"{title} {candidates[1]}"
    return title


def guess_year(first_page_text: str, today: date | None = None, filename: str = "") -> int | None:
    today = today or date.today()
    max_year = today.year + 1
    # Prefer explicit header/copyright/published year on page 1, or year prefix in filename.
    header_hits = re.findall(
        r"(?:©|copyright|published|accepted|proceedings|vol\.|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[^\n]{0,30}\b(19[89]\d|20[0-4]\d)\b",
        first_page_text, re.IGNORECASE,
    )
    valid_header = [int(y) for y in header_hits if int(y) <= max_year]
    if valid_header:
        return max(valid_header)
    fn_years = [int(y) for y in re.findall(r"(?:^|[_\-\s])(19[89]\d|20[0-4]\d)(?:[_\-\s.]|$)", filename) if int(y) <= max_year]
    years = [int(y) for y in re.findall(r"\b(19[89]\d|20[0-4]\d)\b", first_page_text) if int(y) <= max_year]
    if fn_years:
        return max(fn_years)
    return max(years) if years else None


def guess_type(first_page_text: str) -> str:
    low = first_page_text.lower()
    journal = sum(low.count(w) for w in JOURNAL_WORDS)
    conference = sum(low.count(w) for w in CONFERENCE_WORDS)
    if journal > conference:
        return "journal"
    if conference > journal:
        return "conference"
    return "unknown"
