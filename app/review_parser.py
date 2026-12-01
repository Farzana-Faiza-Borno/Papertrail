"""Split a block of review text into one comment per reviewer.

Understands headers such as:  "Reviewer 1", "Reviewer #2:", "Review 3 - text...", "Meta-Reviewer", "Referee 2".
If no header is found the whole text becomes one comment from "Reviewer".
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_HEADER = re.compile(
    r"^\s*(?P<name>(?:meta[\s-]?)?review(?:er)?|referee)\s*(?:#|no\.?)?\s*(?P<num>\d+)?\s*"
    r"(?:[:\-\u2013\u2014]\s*(?P<rest>.*))?$",
    re.IGNORECASE,
)


@dataclass
class ParsedReview:
    reviewer: str
    comment: str


def _label(name: str, num: str | None) -> str:
    if name.lower().startswith("meta"):
        return "Meta-reviewer"
    base = "Referee" if name.lower() == "referee" else "Reviewer"
    return f"{base} {num}" if num else base


def parse_reviews(text: str) -> list[ParsedReview]:
    text = (text or "").replace("\r", "").strip()
    if not text:
        return []
    results: list[ParsedReview] = []
    label: str | None = None
    buffer: list[str] = []
    preface: list[str] = []

    def flush():
        body = "\n".join(buffer).strip()
        if label and len(body) >= 3:
            results.append(ParsedReview(label, body))

    for line in text.split("\n"):
        m = _HEADER.match(line)
        if m:
            flush()
            label = _label(m.group("name"), m.group("num"))
            buffer = [m.group("rest").strip()] if m.group("rest") else []
        elif label is None:
            preface.append(line)
        else:
            buffer.append(line)
    flush()

    if not results:  # no headers at all (or only empty ones)
        return [ParsedReview("Reviewer", text)]
    intro = "\n".join(preface).strip()
    if len(intro) >= 30:  # e.g. the decision letter before the reviews
        results.insert(0, ParsedReview("General / decision letter", intro))
    return results
