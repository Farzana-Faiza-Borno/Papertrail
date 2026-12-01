"""Pick out ONLY the parts of a paper we need (saves tokens / time).

Abstract, Introduction, Conclusion, Limitations, Future work.
Everything else (methods, tables, references ...) is ignored.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# Maximum characters kept per section (about 4 characters = 1 token).
LIMITS = {"abstract": 1500, "introduction": 2000, "conclusion": 1500, "limitations": 1000, "future_work": 1000}


@dataclass
class Sections:
    abstract: str = ""
    introduction: str = ""
    conclusion: str = ""
    limitations: str = ""
    future_work: str = ""

    def combined(self) -> str:
        return " ".join(x for x in (self.abstract, self.introduction, self.conclusion,
                                    self.limitations, self.future_work) if x)


_HEADING = re.compile(
    r"^\s*(?:(?:[IVX]+|\d+(?:\.\d+)*)[.)]?\s+)?"
    r"(?P<name>abstract|introduction|"
    r"conclusions?(?:\s+and\s+future\s+(?:work|works|directions|scope))?|concluding\s+remarks|"
    r"limitations?(?:\s+and\s+future\s+(?:work|works|directions|scope))?|"
    r"future\s+(?:work|works|directions|scope)|"
    r"references|bibliography|acknowledg\w*|keywords?|index\s+terms)"
    r"\b(?P<sep>\s*[:.\u2014\u2013-]+)?\s*(?P<rest>.*)$",
    re.IGNORECASE,
)
_NUMBERED = re.compile(r"^\s*(?:[IVX]+|\d+(?:\.\d+)*)[.)]?\s+[A-Z][A-Za-z ,&\-/]{2,60}$")
_ALLCAPS = re.compile(r"^\s*[A-Z][A-Z ,&\-/]{3,50}$")


def _normalize(text: str) -> str:
    text = text.replace("\r", "")
    return re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # re-join words split across lines


def _section_key(name: str) -> str | None:
    n = re.sub(r"\s+", " ", name.lower())
    if n == "abstract":
        return "abstract"
    if n == "introduction":
        return "introduction"
    if n.startswith("conclusion") or n == "concluding remarks":
        return "conclusion"
    if n.startswith("limitation"):
        return "limitations"
    if n.startswith("future"):
        return "future_work"
    return None  # references / acknowledgements / keywords -> just ends the current section


def truncate(text: str, limit: int) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    last = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
    return cut[: last + 1] if last > limit // 2 else cut


def split_sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", text) if s.strip()]


def parse_sections(text: str) -> Sections:
    lines = _normalize(text).splitlines()
    buckets: dict[str, list[str]] = {k: [] for k in LIMITS}
    current: str | None = None
    ref_index: int | None = None

    for i, line in enumerate(lines):
        m = _HEADING.match(line)
        real = bool(m) and (m.group("sep") or not m.group("rest").strip()
                            or m.group("name").lower() == "abstract")
        if real:
            name = m.group("name").lower()
            if name in ("references", "bibliography"):
                ref_index = i
            key = _section_key(name)
            current = key if key and not buckets[key] else None
            rest = m.group("rest").strip()
            if current and rest:
                buckets[current].append(rest)
            continue
        if current and (_NUMBERED.match(line) or _ALLCAPS.match(line)):
            current = None  # a new, unrelated section started
            continue
        if current:
            buckets[current].append(line.strip())

    sections = Sections(**{k: truncate(" ".join(v), LIMITS[k]) for k, v in buckets.items()})

    # Fallbacks for papers whose headings could not be detected.
    non_empty = [ln for ln in lines if ln.strip()]
    if not sections.abstract:
        sections.abstract = truncate(" ".join(non_empty[2:]), LIMITS["abstract"])
    if not sections.conclusion:
        body = "\n".join(lines[:ref_index]) if ref_index else "\n".join(lines)
        sections.conclusion = truncate(re.sub(r"\s+", " ", body)[-LIMITS["conclusion"]:], LIMITS["conclusion"])
    return sections
