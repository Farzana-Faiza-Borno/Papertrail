"""STRATEGY pattern (behavioral): two interchangeable ways to fill Works / Results / Limitations.

* HeuristicExtractor - free, offline, no AI tokens (default).
* LLMExtractor      - optional; sends ONLY the short selected sections (~1,000 tokens/paper)
                      to any AI you plug in as a plain function  prompt -> text.
"""
from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Callable

from app.section_parser import Sections, split_sentences, truncate

NOT_FOUND = "Not stated in the extracted sections."

WORK_CUES = ("we propose", "we present", "we develop", "we introduce", "we design", "we investigate",
             "we apply", "we evaluate", "we use", "this paper", "this study", "this work", "this article",
             "novel", "framework", "approach")
RESULT_CUES = ("accuracy", "achiev", "outperform", "f1", "auc", "precision", "recall", "improv",
               "result", "%", "sensitivity", "specificity")
LIMIT_CUES = ("limitation", "future work", "future research", "future studies", "in the future",
              "future direction", "further research", "further work", "we plan", "will explore",
              "could be extended", "not been", "lack", "small dataset", "limited", "only on", "remains")


@dataclass
class ExtractedInfo:
    works: str
    results: str
    limitations: str


class InfoExtractor(ABC):
    @abstractmethod
    def extract(self, sections: Sections) -> ExtractedInfo: ...


_CITATION_NOISE = re.compile(r"\bet\s+al\.\s*\[\d+\]|\[\d+\]\s+[A-Z]", re.IGNORECASE)


def _clean(sentences: list[str]) -> list[str]:
    return [s for s in sentences if len(s) >= 8 and not _CITATION_NOISE.search(s)]


def _pick(sentences: list[str], cues: tuple[str, ...], n: int, prefer_numbers: bool = False) -> list[str]:
    scored = []
    for idx, s in enumerate(_clean(sentences)):
        low = s.lower()
        hits = sum(c in low for c in cues)
        if hits:
            scored.append((-(prefer_numbers and bool(re.search(r"\d", s))), -hits, idx, s))
    scored.sort()
    chosen = sorted(scored[:n], key=lambda t: t[2])  # keep original reading order
    return [t[3] for t in chosen]


class HeuristicExtractor(InfoExtractor):
    def extract(self, sections: Sections) -> ExtractedInfo:
        abstract = split_sentences(sections.abstract)
        intro = split_sentences(sections.introduction)
        works = _pick(abstract, WORK_CUES, 2) or _pick(intro, WORK_CUES, 2) or abstract[:2]
        results = _pick(abstract + split_sentences(sections.conclusion), RESULT_CUES, 2, prefer_numbers=True)
        limit_pool = (_clean(split_sentences(sections.limitations)) + _clean(split_sentences(sections.future_work))
                      + _pick(split_sentences(sections.conclusion), LIMIT_CUES, 3))
        limitations = limit_pool[:3] if (sections.limitations or sections.future_work) else limit_pool
        return ExtractedInfo(
            works=" ".join(works) or NOT_FOUND,
            results=" ".join(results) or NOT_FOUND,
            limitations=" ".join(dict.fromkeys(limitations[:3])) or NOT_FOUND,
        )


class LLMExtractor(InfoExtractor):
    """`complete` is any function that takes a prompt string and returns the AI's text answer."""

    def __init__(self, complete: Callable[[str], str], fallback: InfoExtractor | None = None):
        self.complete = complete
        self.fallback = fallback or HeuristicExtractor()

    @staticmethod
    def build_prompt(sections: Sections) -> str:
        return (
            "You are helping screen research papers. Using ONLY the text below, return ONLY a JSON object "
            'with keys "works", "results", "limitations". Each value: at most 2 short sentences. '
            f'If something is not stated, write "{NOT_FOUND}"\n\n'
            f"ABSTRACT: {truncate(sections.abstract, 1200)}\n"
            f"INTRODUCTION: {truncate(sections.introduction, 1200)}\n"
            f"CONCLUSION: {truncate(sections.conclusion, 1200)}\n"
            f"LIMITATIONS: {truncate(sections.limitations, 600)}\n"
            f"FUTURE WORK: {truncate(sections.future_work, 600)}\n"
        )

    @staticmethod
    def estimate_tokens(prompt: str) -> int:
        return len(prompt) // 4

    def extract(self, sections: Sections) -> ExtractedInfo:
        try:
            raw = self.complete(self.build_prompt(sections))
            data = json.loads(raw[raw.index("{"): raw.rindex("}") + 1])
            return ExtractedInfo(works=str(data["works"]), results=str(data["results"]),
                                 limitations=str(data["limitations"]))
        except Exception:  # bad JSON, network error, missing key ... -> free fallback
            return self.fallback.extract(sections)
