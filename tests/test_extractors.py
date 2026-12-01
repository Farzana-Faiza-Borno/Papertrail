from unittest.mock import Mock

from app.extractors import NOT_FOUND, HeuristicExtractor, LLMExtractor
from app.section_parser import Sections

SECTIONS = Sections(
    abstract="Cancer is deadly. We propose a CNN model for histopathology. The model achieved 96.5% accuracy.",
    conclusion="We built a classifier. A limitation is the small dataset. Future work will use more hospitals.",
)


def test_heuristic_extracts_works_results_limitations():
    info = HeuristicExtractor().extract(SECTIONS)
    assert "We propose a CNN model" in info.works
    assert "96.5% accuracy" in info.results
    assert "limitation" in info.limitations.lower()


def test_heuristic_prefers_explicit_limitations_section():
    s = Sections(abstract="We propose X.", limitations="Only one dataset was used.", future_work="Try Y next.")
    info = HeuristicExtractor().extract(s)
    assert info.limitations == "Only one dataset was used. Try Y next."


def test_heuristic_reports_not_found():
    info = HeuristicExtractor().extract(Sections())
    assert info.works == info.results == info.limitations == NOT_FOUND


def test_llm_extractor_uses_json_answer_and_short_prompt():
    complete = Mock(return_value='Sure! {"works": "W", "results": "R", "limitations": "L"} done')
    info = LLMExtractor(complete).extract(SECTIONS)
    assert (info.works, info.results, info.limitations) == ("W", "R", "L")
    prompt = complete.call_args.args[0]
    assert "ABSTRACT:" in prompt and "CONCLUSION:" in prompt
    assert LLMExtractor.estimate_tokens(prompt) < 1500  # token budget stays small


def test_llm_extractor_prompt_is_truncated_for_long_sections():
    long = Sections(abstract="word " * 2000, introduction="word " * 2000, conclusion="word " * 2000)
    assert LLMExtractor.estimate_tokens(LLMExtractor.build_prompt(long)) < 1200


def test_llm_extractor_falls_back_when_ai_fails():
    for bad in (Mock(side_effect=RuntimeError("network down")), Mock(return_value="not json"),
                Mock(return_value='{"works": "only works"}')):
        info = LLMExtractor(bad).extract(SECTIONS)
        assert "We propose a CNN model" in info.works  # heuristic fallback answer
