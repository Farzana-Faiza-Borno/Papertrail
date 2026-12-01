"""STRATEGY pattern (behavioral): swappable citation formats."""
from __future__ import annotations

from abc import ABC, abstractmethod

from app.models import Paper


def _join_authors(authors: list[str], last_sep: str) -> str:
    if not authors:
        return "Unknown"
    if len(authors) == 1:
        return authors[0]
    return ", ".join(authors[:-1]) + f"{last_sep}{authors[-1]}"


class CitationFormatter(ABC):
    @abstractmethod
    def format(self, paper: Paper) -> str: ...


class IEEEFormatter(CitationFormatter):
    def format(self, paper: Paper) -> str:
        return f'{_join_authors(paper.authors, ", and ")}, "{paper.title}," {paper.venue}, {paper.year}.'


class APAFormatter(CitationFormatter):
    def format(self, paper: Paper) -> str:
        return f"{_join_authors(paper.authors, ', & ')} ({paper.year}). {paper.title}. {paper.venue}."


FORMATTERS: dict[str, type[CitationFormatter]] = {"ieee": IEEEFormatter, "apa": APAFormatter}


def get_formatter(style: str) -> CitationFormatter:
    try:
        return FORMATTERS[style.lower()]()
    except KeyError:
        raise ValueError(f"Unknown citation style: {style}")


class CitationExporter:
    """Context: uses whichever strategy it is given."""

    def __init__(self, formatter: CitationFormatter):
        self.formatter = formatter

    def set_formatter(self, formatter: CitationFormatter) -> None:
        self.formatter = formatter

    def export(self, paper: Paper) -> str:
        return self.formatter.format(paper)
