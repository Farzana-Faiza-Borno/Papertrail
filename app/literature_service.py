"""Literature screening pipeline: PDF -> key sections -> info + topic -> relevance to our research area."""
from __future__ import annotations

from datetime import date
from typing import Callable

from app.metadata import guess_title, guess_type, guess_year
from app.models import Literature, ResearchArea
from app.section_parser import parse_sections
from app.services import NotFoundError, ValidationError
from app.topics import detect_topic


class DuplicateError(Exception):
    pass


class LiteratureService:
    def __init__(self, area_repo, lit_repo, pdf_reader, extractor, scorer,
                 today: Callable[[], date] = date.today):
        self.area_repo, self.lit_repo = area_repo, lit_repo
        self.pdf_reader, self.extractor, self.scorer = pdf_reader, extractor, scorer
        self.today = today

    # ---- research areas ----
    def create_area(self, name: str, description: str, keywords: list[str]) -> ResearchArea:
        name, description = name.strip(), description.strip()
        keywords = list(dict.fromkeys(k.strip().lower() for k in keywords if k.strip()))
        if not name:
            raise ValidationError("Area name is required")
        if not keywords:
            raise ValidationError("At least one keyword is required")
        return self.area_repo.add(ResearchArea(name=name, description=description, keywords=keywords))

    def get_area(self, area_id: int) -> ResearchArea:
        area = self.area_repo.get(area_id)
        if area is None:
            raise NotFoundError(f"Research area {area_id} not found")
        return area

    def list_areas(self) -> list[ResearchArea]:
        return self.area_repo.list_all()

    # ---- screening ----
    def analyze_text(self, area_id: int, filename: str, text: str, pdf_title: str = "") -> Literature:
        area = self.get_area(area_id)
        if self.lit_repo.exists_filename(area_id, filename):
            raise DuplicateError(f"'{filename}' was already screened for this area")
        sections = parse_sections(text)
        first_page = text[:3000]
        title = guess_title(text, pdf_title)
        info = self.extractor.extract(sections)
        key_text = f"{title} {sections.combined()}"
        result = self.scorer.score(area, key_text, title)
        return self.lit_repo.add(Literature(
            area_id=area_id, title=title, topic=detect_topic(key_text),
            year=guess_year(first_page, self.today(), filename), pub_type=guess_type(first_page),
            works=info.works, results=info.results, limitations=info.limitations,
            relevance=result.score, verdict=result.verdict,
            matched_keywords=result.matched_keywords, source_filename=filename,
        ))

    def analyze_pdf(self, area_id: int, filename: str, data: bytes) -> Literature:
        self.get_area(area_id)  # fail fast before reading the file
        content = self.pdf_reader.read(data)
        return self.analyze_text(area_id, filename, content.text, content.title)

    def ranked(self, area_id: int) -> list[Literature]:
        self.get_area(area_id)
        return self.lit_repo.list_for_area(area_id)

    def delete(self, lit_id: int) -> None:
        if self.lit_repo.get(lit_id) is None:
            raise NotFoundError(f"Literature {lit_id} not found")
        self.lit_repo.delete(lit_id)
