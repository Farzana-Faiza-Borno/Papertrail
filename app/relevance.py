"""How well does a paper fit our planned research area? (score 0-100, explainable)

score = 65 % keyword coverage + 35 % text similarity (+ small bonus if a keyword is in the title).
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field

from app.models import ResearchArea
from app.topics import count_keyword

STOPWORDS = set("""the and for with that this from are was were have has had not but can may will our their its
into using use used based such also than then these those which while where when what how been being more most
other some any all each between over under through both only very paper study work approach results method""".split())


@dataclass
class RelevanceResult:
    score: float
    verdict: str
    matched_keywords: list[str] = field(default_factory=list)


def tokenize(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z][a-z0-9\-]{2,}", text.lower()) if w not in STOPWORDS]


def cosine(a: Counter, b: Counter) -> float:
    if not a or not b:
        return 0.0
    dot = sum(a[t] * b[t] for t in a.keys() & b.keys())
    norm = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return dot / norm if norm else 0.0


class RelevanceScorer:
    def __init__(self, high: float = 60.0, medium: float = 30.0):
        self.high, self.medium = high, medium

    def verdict(self, score: float) -> str:
        return "High" if score >= self.high else "Medium" if score >= self.medium else "Low"

    def score(self, area: ResearchArea, text: str, title: str = "") -> RelevanceResult:
        keywords = [k.strip().lower() for k in area.keywords if k.strip()]
        hits = {k: count_keyword(f"{title} {text}", k) for k in keywords}
        matched = sorted((k for k, n in hits.items() if n > 0), key=lambda k: -hits[k])
        coverage = len(matched) / len(keywords) if keywords else 0.0
        area_text = f"{area.name} {area.description} {' '.join(keywords)}"
        similarity = min(1.0, cosine(Counter(tokenize(area_text)), Counter(tokenize(f"{title} {text}"))) / 0.25)
        # When user enters only 1-2 keywords, rely more on area name/description similarity so
        # relevant papers aren't penalized for missing one specific term.
        kw_weight = 0.65 if len(keywords) >= 3 else 0.45
        score = 100 * (kw_weight * coverage + (1.0 - kw_weight) * similarity)
        if any(count_keyword(title, k) for k in keywords):
            score += 10
        score = round(min(100.0, score), 1)
        return RelevanceResult(score=score, verdict=self.verdict(score), matched_keywords=matched)
