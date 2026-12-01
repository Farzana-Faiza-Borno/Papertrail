from app.section_parser import parse_sections, split_sentences, truncate

IEEE = """Deep Learning for Something Useful
A. Author and B. Author
Abstract-We propose a new model. It achieves 95% accuracy.
Index Terms-deep learning, medical
I. INTRODUCTION
Diseases are common. Detection is hard.
II. RELATED WORK
Others did similar things.
V. CONCLUSION AND FUTURE WORK
We built a model. A limitation is the small dataset. Future work will add more data.
REFERENCES
[1] Somebody, 2020.
"""

ELSEVIER = """Some Title Here For The Paper
ABSTRACT
Background text of the abstract
continues on a second line.
1. Introduction
Intro sentence one.
2. Methods
Not needed.
5.2 Limitations
Only one hospital was used.
6. Conclusion
Final remarks are here.
References
"""


def test_ieee_sections_are_found_and_boundaries_respected():
    s = parse_sections(IEEE)
    assert s.abstract.startswith("We propose a new model")
    assert "Index Terms" not in s.abstract
    assert s.introduction == "Diseases are common. Detection is hard."
    assert "Others did similar" not in s.introduction
    assert s.conclusion.startswith("We built a model")
    assert "Somebody" not in s.conclusion


def test_numbered_headings_and_limitations_subsection():
    s = parse_sections(ELSEVIER)
    assert s.abstract == "Background text of the abstract continues on a second line."
    assert s.introduction == "Intro sentence one."
    assert s.limitations == "Only one hospital was used."
    assert s.conclusion == "Final remarks are here."
    assert "Not needed" not in s.combined()


def test_fallback_when_no_headings():
    text = "Title line of paper\nAuthors line here\n" + "Plain sentence about nothing. " * 20
    s = parse_sections(text)
    assert s.abstract and s.conclusion  # fallbacks filled


def test_sentence_starting_with_heading_word_is_not_a_heading():
    s = parse_sections("T\nA\nAbstract-X.\nIntroduction to deep learning is useful here.\nMore text.\n")
    assert s.introduction == ""  # that line was a normal sentence, not a heading


def test_hyphenated_line_breaks_are_joined():
    s = parse_sections("T\nA\nAbstract\nclassi-\nfication works well.\n")
    assert "classification works well." in s.abstract


def test_truncate_cuts_at_sentence_boundary():
    text = "First sentence here. Second sentence here. Third sentence here."
    assert truncate(text, 45) == "First sentence here. Second sentence here."
    assert truncate("short", 100) == "short"


def test_split_sentences():
    assert split_sentences("One. Two! Three? 4 is a number.") == ["One.", "Two!", "Three?", "4 is a number."]
    assert split_sentences("") == []
